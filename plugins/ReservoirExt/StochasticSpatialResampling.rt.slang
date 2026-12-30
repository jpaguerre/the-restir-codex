// Spatial reuse with stochastic pairwise MIS [Hedstrom et al. 2026, Algorithm 2], for a pinhole camera.
// Reimplementation from the publication.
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
import ReuseCells;

struct StochasticSpatialResampling
{
    PathTracerParams params;
    uint candidateCount;   // N, paths shifted to this pixel
    uint canonicalCount;   // N_c, pixels used to estimate the canonical weight
    uint searchIterations;
    float gatherRadius;

    StructuredBuffer<ReconnectionData> prevReconnectionData;
    StructuredBuffer<PathReservoir> prevReservoirs;
    RWStructuredBuffer<ReconnectionData> currReconnectionData;
    RWStructuredBuffer<PathReservoir> currReservoirs;
    StructuredBuffer<CellPixel> cellPixels;
    StructuredBuffer<float2> cellSums;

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

    /// Selects a pixel from a cell, either uniformly or proportionally to confidence times weight.
    bool sampleCell(
        inout SampleGenerator sg,
        const uint2 cellPixel,
        const bool useWeights,
        out uint2 selected,
        out float probability
    )
    {
        const CellPixel cell = cellPixels[params.linearizePixel(cellPixel)];
        float sum = 0.f;
        float selectedWeight = 0.f;
        selected = cellPixel;
        for (uint i = 0; i < kTilePixels; i++)
        {
            const uint2 pixel = getTilePixel(cellPixel, i);
            if (any(pixel >= params.frameDim))
                continue;
            const CellPixel other = cellPixels[params.linearizePixel(pixel)];
            const float weight = useWeights ? other.confidence * other.weight : 1.f;
            if (!cell.isSameCell(other) || weight <= 0.f)
                continue;
            sum += weight;
            if (sampleNext1D(sg) * sum < weight)
            {
                selected = pixel;
                selectedWeight = weight;
            }
        }
        probability = sum > 0.f ? selectedWeight / sum : 0.f;
        return probability > 0.f;
    }

    /// Selects a neighbor cell in proportion to its confidence, with a growing radius (Section 5.1).
    bool findCell(inout SampleGenerator sg, const uint2 pixel, out uint2 selected)
    {
        const CellPixel cell = cellPixels[params.linearizePixel(pixel)];
        const float3 normal = unpackNormal(cell.normalKey);
        float weightSum = 0.f;
        float radius = gatherRadius;
        selected = pixel;
        for (uint i = 0; i < searchIterations; i++, radius *= 1.25f)
        {
            const float2 u = sampleNext2D(sg);
            const float selection = sampleNext1D(sg);
            const float phi = 2.f * M_PI * u.y;
            const float2 offset = sqrt(u.x) * radius * float2(cos(phi), sin(phi));
            const int2 neighbor = int2(round(float2(pixel) + offset));
            if (!params.validateIntegerPixelBounds(neighbor))
                continue;
            const uint idx = params.linearizePixel(neighbor);
            const CellPixel other = cellPixels[idx];
            if (other.instance != cell.instance || dot(unpackNormal(other.normalKey), normal) < 0.7f)
                continue;
            const float weight = cellSums[idx].x;
            weightSum += weight;
            if (selection * weightSum < weight)
                selected = neighbor;
        }
        return weightSum > 0.f;
    }

    void run(const uint2 pixel)
    {
        const uint frameSeed = kNumRenderPasses * (params.frameCount + params.seed);
        SampleGenerator sg = SampleGenerator(pixel, (params.useFixedSeed > 0 ? params.fixedSeed : frameSeed) + 7);
        const uint idx = params.linearizePixel(pixel);
        const PathReservoir canonical = prevReservoirs[idx];
        const ReconnectionData canonicalPath = prevReconnectionData[idx];
        const float canonicalConfidence = canonical.confidence;

        uint2 cell;
        float2 cellSum = 0.f;
        if (findCell(sg, pixel, cell))
            cellSum = cellSums[params.linearizePixel(cell)];
        const float scale = cellSum.y > 0.f ? min(1.f, candidateCount / cellSum.y) : 0.f; // Section 4.3
        const float cellConfidence = cellSum.x * scale;
        const float total = cellConfidence + canonicalConfidence;

        // Canonical weight (Eq. 18)
        const float canonicalTarget = luminance(canonical.integrand);
        float canonicalMIS = cellConfidence > 0.f && total > 0.f ? canonicalConfidence / total : 1.f;
        if (cellConfidence > 0.f && canonicalTarget > 0.f)
        {
            const float own = canonicalConfidence * canonicalTarget;
            for (uint i = 0; i < canonicalCount; i++)
            {
                uint2 neighbor;
                float probability, jacobian;
                if (!sampleCell(sg, cell, false, neighbor, probability))
                    continue;
                const float3 radiance = shift(sg, canonicalPath, canonical, neighbor, jacobian).radiance;
                const float sum = cellConfidence * luminance(radiance) * jacobian + own;
                const float confidence = cellPixels[params.linearizePixel(neighbor)].confidence * scale;
                if (sum > 0.f)
                    canonicalMIS += confidence / total * own / sum / (probability * canonicalCount);
            }
        }

        // Reused paths (Eq. 16)
        PathReservoir result = PathReservoir();
        ReconnectionData resultPath = ReconnectionData();
        if (cellConfidence > 0.f)
        {
            for (uint i = 0; i < candidateCount; i++)
            {
                uint2 neighbor;
                float probability, jacobian;
                if (!sampleCell(sg, cell, true, neighbor, probability))
                    break;
                const uint neighborIdx = params.linearizePixel(neighbor);
                const PathReservoir reservoir = prevReservoirs[neighborIdx];
                ReconnectionData path = prevReconnectionData[neighborIdx];
                const ShiftedPathData shifted = shift(sg, path, reservoir, pixel, jacobian);
                const float target = luminance(shifted.radiance);
                const float a = cellConfidence * luminance(reservoir.integrand);
                const float b = canonicalConfidence * target * jacobian;
                if (target <= 0.f || a + b <= 0.f)
                    continue;
                const float mis = reservoir.confidence * scale / total * a / (a + b) / (probability * candidateCount);
                path.update(shifted);
                if (result.addSampleFromReservoir(sg, mis, shifted.radiance, jacobian, reservoir))
                    resultPath = path;
            }
        }
        if (result.addSampleFromReservoir(sg, canonicalMIS, canonical.integrand, 1.f, canonical))
            resultPath = canonicalPath;
        result.confidence = min(total, PathReservoir::confidenceCap); // independent of the selected samples
        currReservoirs[idx] = result;
        currReconnectionData[idx] = resultPath;
    }
};

cbuffer CB
{
    StochasticSpatialResampling gStochasticSpatialResampling;
}

[shader("raygeneration")]
void rayGen()
{
    gStochasticSpatialResampling.run(DispatchRaysIndex().xy);
}
