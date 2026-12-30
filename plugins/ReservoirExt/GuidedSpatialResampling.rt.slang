// Pairwise spatial reuse as in SpatialResampling.rt.slang, with other selections of the neighbors, for a pinhole
// camera. Reimplementations from the publications; the constants kMode... name them.
#include "Utils/Math/MathConstants.slangh"
#include "Scene/SceneDefines.slangh"
#include "RaytracingCommon.slang"
import Utils.Color.ColorHelpers;
import LoadShadingData;
import PathTracer;
import ReconnectionData;
import Reservoir;
import Params;
import ShiftOptions;
import ShiftMapping;

static const uint kModeCompatible = 1; // compatibility-guided selection [Junkins et al. 2026, Algorithm 1]
static const uint kModeHistogram = 2;  // histogram stratification, four antithetic neighbors [Salaun et al. 2025]
static const uint kModeSimilar = 3;    // uniform with rejection, for control variates [Shi et al. 2026]
static const uint kMaxNeighbors = 4;

struct NeighborList
{
    uint count;
    uint pixels[kMaxNeighbors]; // linear indices

    [mutating]
    void add(const uint pixel)
    {
        pixels[count] = pixel;
        count++;
    }
};

struct GuidedSpatialResampling
{
    PathTracerParams params;
    uint mode;
    uint neighborCount;
    uint poolSize; // candidates of the compatibility-guided selection
    uint frame;
    float gatherRadius;
    Texture1D<float2> neighborOffsets;

    StructuredBuffer<ReconnectionData> prevReconnectionData;
    StructuredBuffer<PathReservoir> prevReservoirs;
    RWStructuredBuffer<ReconnectionData> currReconnectionData;
    RWStructuredBuffer<PathReservoir> currReservoirs;
    StructuredBuffer<float4> positions; // w: 0 if there is no surface
    StructuredBuffer<float4> normals;   // w: distance to the camera
    StructuredBuffer<uint> sortedPixels;
    StructuredBuffer<uint2> clusters;
#if USE_CONTROL_VARIATES
    float centralImportance;
    StructuredBuffer<float4> albedos;
    StructuredBuffer<float4> cvPrev;
    RWStructuredBuffer<float4> cvCurr;
#endif

    /// Shifts a path to another pixel. Invalid results have zero radiance.
    ShiftedPathData shift(
        inout SampleGenerator sg,
        ReconnectionData path,
        const PathReservoir reservoir,
        const uint2 pixel,
        out float jacobian
    )
    {
        const float2 position = float2(pixel) + reservoir.subPixel;
        ShiftedPathData shifted = gatherLensVertexCopyShift(sg, path, path.time, position, path.lensSample);
        jacobian = shifted.secondaryPathJacobian / path.secondaryPathJacobian;
        if (!(luminance(shifted.radiance) * jacobian < 1e30f))
        {
            shifted.radiance = 0.f;
            jacobian = 1.f;
        }
        return shifted;
    }

    int2 getNeighbor(const uint2 pixel, const uint i)
    {
        const float2 offset = neighborOffsets[i % kSpatialNeighborSamples];
        return int2(round(float2(pixel) + gatherRadius * offset));
    }

    /// Compatibility of the surfaces of two pixels, between 0 and 1.
    float getCompatibility(const uint a, const uint b, const float scale)
    {
        const float4 pa = positions[a], pb = positions[b];
        if (pa.w == 0.f || pb.w == 0.f)
            return pa.w == pb.w ? 1.f : 0.f;
        const float cosine = max(dot(normals[a].xyz, normals[b].xyz), 0.f);
        return exp(-length(pa.xyz - pb.xyz) / scale) * pow(cosine, 8.f);
    }

    /// Weighted sampling without replacement (A-ES) from a pool of candidates.
    NeighborList selectCompatible(inout SampleGenerator sg, const uint2 pixel, const uint idx)
    {
        const float distance = length(positions[idx].xyz - gScene.camera.getPosition());
        const float scale = sqrt(0.05f / M_PI) * distance;
        const uint start = sampleNext1D(sg) * kSpatialNeighborSamples;
        NeighborList list = {};
        float keys[kMaxNeighbors];
        uint compatible = 0;
        for (uint i = 0; i < poolSize; i++)
        {
            const int2 neighbor = getNeighbor(pixel, start + i);
            const float u = max(sampleNext1D(sg), 1e-9f);
            if (!params.validateIntegerPixelBounds(neighbor) || all(neighbor == int2(pixel)))
                continue;
            const uint neighborIdx = params.linearizePixel(neighbor);
            const float weight = getCompatibility(idx, neighborIdx, scale);
            if (weight <= 0.f)
                continue;

            const float key = log(u) / weight;
            if (list.count < neighborCount)
            {
                keys[list.count] = key;
                list.add(neighborIdx);
            }
            else
            {
                uint lowest = 0;
                for (uint k = 1; k < list.count; k++)
                    lowest = keys[k] < keys[lowest] ? k : lowest;
                if (key > keys[lowest])
                {
                    keys[lowest] = key;
                    list.pixels[lowest] = neighborIdx;
                }
            }
            if (weight > 0.5f && ++compatible > neighborCount)
                break;
        }
        return list;
    }

    NeighborList selectSimilar(inout SampleGenerator sg, const uint2 pixel, const uint idx)
    {
        const float4 normal = normals[idx];
        const uint start = sampleNext1D(sg) * kSpatialNeighborSamples;
        NeighborList list = {};
        for (uint i = 0; i < neighborCount; i++)
        {
            const int2 neighbor = getNeighbor(pixel, start + i);
            if (!params.validateIntegerPixelBounds(neighbor))
                continue;
            const uint neighborIdx = params.linearizePixel(neighbor);
            const float4 other = normals[neighborIdx];
            const bool isSurface = normal.w != 0.f && other.w != 0.f;
            const bool isParallel = dot(normal.xyz, other.xyz) >= 0.5f;
            const bool isClose = abs(normal.w - other.w) <= 0.1f * normal.w;
            if (isSurface && isParallel && isClose)
                list.add(neighborIdx);
        }
        return list;
    }

    /// Second dimension of the Sobol sequence.
    static uint sobol2(uint i)
    {
        uint result = 0;
        for (uint v = 1u << 31; i != 0; i >>= 1, v ^= v >> 1)
        {
            if (i & 1)
                result ^= v;
        }
        return result;
    }

    /// A low-discrepancy sequence over the frames, scrambled by a different number in each pixel.
    float2 getSequence(const uint2 pixel)
    {
        SampleGenerator generator = SampleGenerator(pixel, 0x5a17u);
        const uint2 scramble = uint2(generator.next(), generator.next());
        return float2(uint2(reversebits(frame), sobol2(frame)) ^ scramble) * 2.3283064365386963e-10f; // 2^-32
    }

    /// Four antithetic positions in the sorted list of the pixels that show the same object.
    NeighborList selectFromHistogram(const uint idx, const float u)
    {
        const uint2 cluster = clusters[idx];
        const float a = 0.25f * u;
        const float quantiles[4] = { a, 0.5f - a, 0.5f + a, 1.f - a };
        NeighborList list = {};
        for (uint i = 0; i < 4; i++)
            list.add(sortedPixels[cluster.x + min(uint(quantiles[i] * cluster.y), cluster.y - 1)]);
        return list;
    }

    void run(const uint2 pixel)
    {
        const uint frameSeed = kNumRenderPasses * (params.frameCount + params.seed);
        SampleGenerator sg = SampleGenerator(pixel, (params.useFixedSeed > 0 ? params.fixedSeed : frameSeed) + 7);
        const uint idx = params.linearizePixel(pixel);
        float selection = sampleNext1D(sg);
        NeighborList neighbors;
        if (mode == kModeCompatible)
            neighbors = selectCompatible(sg, pixel, idx);
        else if (mode == kModeSimilar)
            neighbors = selectSimilar(sg, pixel, idx);
        else
        {
            const float2 u = getSequence(pixel);
            neighbors = selectFromHistogram(idx, u.x);
            selection = min(u.y, 0.99999994f);
        }
        resample(sg, pixel, idx, neighbors, selection);
    }

    /// Resamples the canonical path and the paths of the neighbors with pairwise MIS weights.
    void resample(
        inout SampleGenerator sg,
        const uint2 pixel,
        const uint idx,
        const NeighborList neighbors,
        const float selection
    )
    {
        const uint count = neighbors.count;
        const PathReservoir canonical = prevReservoirs[idx];
        const ReconnectionData canonicalPath = prevReconnectionData[idx];
        const float canonicalUCW = canonical.computeUCW();
        const float canonicalTarget = luminance(canonical.integrand) * canonical.confidence;
        const float pairs = max(count, 1u);

        float weights[kMaxNeighbors + 1]; // the last one belongs to the canonical path
        float3 radiances[kMaxNeighbors];
        ReconnectionData paths[kMaxNeighbors];
        float canonicalMIS = 1.f;
        float total = 0.f;
        float confidence = canonical.confidence;
#if USE_CONTROL_VARIATES
        const float3 ownEstimate = canonical.integrand * canonicalUCW;
        float3 controlVariate = centralImportance * cvPrev[idx].xyz;
#endif

        for (uint i = 0; i < count; i++)
        {
            const uint neighborIdx = neighbors.pixels[i];
            const uint2 neighbor = uint2(neighborIdx % params.frameDim.x, neighborIdx / params.frameDim.x);
            const PathReservoir reservoir = prevReservoirs[neighborIdx];
            const float ucw = reservoir.computeUCW();
            paths[i] = prevReconnectionData[neighborIdx];
            radiances[i] = 0.f;
            weights[i] = 0.f;
            confidence += reservoir.confidence;

            // Share of the canonical path in this pair
            float3 shiftedCanonical = 0.f;
            float canonicalShare = 1.f;
            if (canonicalTarget > 0.f)
            {
                float jacobian;
                shiftedCanonical = shift(sg, canonicalPath, canonical, neighbor, jacobian).radiance * jacobian;
                const float target = luminance(shiftedCanonical) * reservoir.confidence;
                canonicalShare = 1.f - target / (target + canonicalTarget / pairs);
            }
            canonicalMIS += 1.f;
            canonicalMIS -= 1.f - canonicalShare;

            // Path of the neighbor
            float jacobian = 1.f;
            float neighborShare = 1.f;
            if (luminance(reservoir.integrand) > 0.f)
            {
                const ShiftedPathData shifted = shift(sg, paths[i], reservoir, pixel, jacobian);
                const float shiftedTarget = luminance(shifted.radiance) * jacobian;
                const float target = luminance(reservoir.integrand) * reservoir.confidence;
                const float pairSum = target + shiftedTarget * canonical.confidence / pairs;
                const float share = target > 0.f ? target / pairSum : 0.f;
                weights[i] = share * shiftedTarget * ucw;
                radiances[i] = shifted.radiance;
                paths[i].update(shifted);
                if (shiftedTarget > 0.f)
                    neighborShare = share;
            }
            total += weights[i];

#if USE_CONTROL_VARIATES
            // Value of the neighbor, scaled by the albedos, plus an estimate of the difference of the pixels
            float3 ratio = albedos[idx].xyz / albedos[neighborIdx].xyz;
            ratio = all(isfinite(ratio)) ? min(ratio, float3(2.f)) : float3(1.f);
            float3 there = cvPrev[neighborIdx].xyz - neighborShare * reservoir.integrand * ucw;
            there -= canonicalShare * shiftedCanonical * canonicalUCW;
            const float3 here = neighborShare * radiances[i] * jacobian * ucw + canonicalShare * ownEstimate;
            const float3 estimate = ratio * there + here;
            controlVariate += all(isfinite(estimate)) ? estimate : cvPrev[idx].xyz;
#endif
        }
        weights[count] = luminance(canonical.integrand) > 0.f ? canonicalMIS * canonical.totalWeight : 0.f;
        total += weights[count];

        PathReservoir result = PathReservoir();
        ReconnectionData resultPath = ReconnectionData();
        result.confidence = min(confidence, PathReservoir::confidenceCap);
        if (total > 0.f)
        {
            const uint selected = select(weights, count, selection * total);
            result.totalWeight = total / (count + 1);
            if (selected == count)
            {
                result.integrand = canonical.integrand;
                result.subPixel = canonical.subPixel;
                resultPath = canonicalPath;
            }
            else
            {
                result.integrand = radiances[selected];
                result.subPixel = prevReservoirs[neighbors.pixels[selected]].subPixel;
                resultPath = paths[selected];
            }
        }
#if USE_CONTROL_VARIATES
        cvCurr[idx] = float4(controlVariate / (count + centralImportance), 0.f);
#endif
        currReservoirs[idx] = result;
        currReconnectionData[idx] = resultPath;
    }

    /// Index of the entry in which the cumulative weight exceeds the threshold.
    static uint select(const float weights[kMaxNeighbors + 1], const uint last, const float threshold)
    {
        uint selected = 0;
        float sum = 0.f;
        for (uint i = 0; i <= last; i++)
        {
            if (weights[i] <= 0.f)
                continue;
            selected = i;
            sum += weights[i];
            if (threshold < sum)
                break;
        }
        return selected;
    }
};

cbuffer CB
{
    GuidedSpatialResampling gGuidedSpatialResampling;
}

[shader("raygeneration")]
void rayGen()
{
    gGuidedSpatialResampling.run(DispatchRaysIndex().xy);
}
