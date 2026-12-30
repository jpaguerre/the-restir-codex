// Pairwise spatial reuse, as in SpatialResampling.rt.slang, with two alternative choices of the neighbors, reimplemented from the publications.
// Mode 1: compatibility-guided neighbor selection [Junkins et al. 2026, Algorithm 1].
// Mode 3: uniform selection with rejection, and control variates [Shi et al. 2026].
// Mode 2: histogram stratification with four antithetic neighbors [Salaun et al. 2025]. Pinhole camera only.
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
static const uint kMaxNeighbors = 4;
struct GuidedSpatialResampling
{
    PathTracerParams params;
    uint mode, neighborCount, poolSize, frame;
    float gatherRadius;
    Texture1D<float2> neighborOffsets;
    StructuredBuffer<ReconnectionData> prevReconnectionData;
    StructuredBuffer<PathReservoir> prevReservoirs;
    RWStructuredBuffer<ReconnectionData> currReconnectionData;
    RWStructuredBuffer<PathReservoir> currReservoirs;
    StructuredBuffer<float4> positions;     // primary hit position; w = 0 if there is no surface
    StructuredBuffer<float4> normals;
    StructuredBuffer<uint> sortedPixels;
    StructuredBuffer<uint2> clusters;
#if USE_CONTROL_VARIATES
    float centralImportance;
    StructuredBuffer<float4> albedos;
    StructuredBuffer<float4> cvPrev;
    RWStructuredBuffer<float4> cvCurr;
#endif

    ShiftedPathData shift(inout SampleGenerator sg, ReconnectionData d, const PathReservoir r, const uint2 to, out float J)
    {
        ShiftedPathData s = gatherLensVertexCopyShift(sg, d, d.time, float2(to) + r.subPixel, d.lensSample);
        J = s.secondaryPathJacobian / d.secondaryPathJacobian; const float v = luminance(s.radiance) * J; if (!(v < 1e30f)) { s.radiance = 0.f; J = 1.f; }
        return s;
    }
    static uint sobol2(uint i) { uint r = 0; for (uint v = 1u << 31; i != 0; i >>= 1, v ^= v >> 1) if (i & 1) r ^= v; return r; }
    void run(uint2 pixel)
    {
        SampleGenerator sg = SampleGenerator(pixel, (params.useFixedSeed > 0) ? params.fixedSeed + 7 : kNumRenderPasses * (params.frameCount + params.seed) + 7);
        const uint idx = params.linearizePixel(pixel); uint chosen[kMaxNeighbors]; uint count = 0; float uFinal = sampleNext1D(sg);
        if (mode == 1)
        {
            const float4 p = positions[idx]; const float3 n = normals[idx].xyz; const float s = sqrt(0.05f / M_PI) * length(p.xyz - gScene.camera.getPosition());
            const uint start = sampleNext1D(sg) * kSpatialNeighborSamples; uint good = 0; float sum = 0.f; float keys[kMaxNeighbors];
            for (uint i = 0; i < poolSize; i++)
            {
                const int2 q = int2(round(float2(pixel) + gatherRadius * neighborOffsets[(start + i) % kSpatialNeighborSamples])); const float u = max(sampleNext1D(sg), 1e-9f);
                if (!params.validateIntegerPixelBounds(q) || all(q == int2(pixel))) continue;
                const uint qi = params.linearizePixel(q); const float4 pq = positions[qi]; float h = 0.f;
                if (p.w == 0.f || pq.w == 0.f) h = p.w == pq.w ? 1.f : 0.f;
                else h = exp(-length(p.xyz - pq.xyz) / s) * pow(max(dot(n, normals[qi].xyz), 0.f), 8.f);
                if (h <= 0.f) continue;
                // Weighted reservoir sampling without replacement (A-ES)
                const float key = log(u) / h; uint at = count;
                if (count < neighborCount) count++; else { at = 0; for (uint k = 1; k < count; k++) if (keys[k] < keys[at]) at = k; if (key <= keys[at]) at = count; }
                if (at < neighborCount) { keys[at] = key; chosen[at] = qi; }
                if (h > 0.5f && ++good > neighborCount) break;
            }
        }
        else if (mode == 3)
        {
            const float4 n = normals[idx]; const uint start = sampleNext1D(sg) * kSpatialNeighborSamples;
            for (uint i = 0; i < neighborCount; i++)
            {
                const int2 q = int2(round(float2(pixel) + gatherRadius * neighborOffsets[(start + i) % kSpatialNeighborSamples]));
                if (!params.validateIntegerPixelBounds(q)) continue;
                const uint qi = params.linearizePixel(q); const float4 m = normals[qi];
                if (n.w == 0.f || m.w == 0.f || dot(n.xyz, m.xyz) < 0.5f || abs(n.w - m.w) > 0.1f * n.w) continue;
                chosen[count++] = qi;
            }
        }
        else
        {
            SampleGenerator pg = SampleGenerator(pixel, 0x5a17u); const uint2 scramble = uint2(pg.next(), pg.next());
            float2 u = float2(uint2(reversebits(frame), sobol2(frame)) ^ scramble) * 2.3283064365386963e-10f; if ((poolSize & 1) == 0) uFinal = min(u.y, 0.99999994f);     // poolSize is unused in this mode; its bits replace the sequence by independent numbers
            if ((poolSize & 2) != 0) u.x = sampleNext1D(sg);
            const uint2 c = clusters[idx]; const float a = 0.25f * u.x; const float t[4] = { a, 0.5f - a, 0.5f + a, 1.f - a };
            for (uint i = 0; i < 4; i++) chosen[count++] = sortedPixels[c.x + min(uint(t[i] * c.y), c.y - 1)];
        }

        const PathReservoir cr = prevReservoirs[idx]; const ReconnectionData cd = prevReconnectionData[idx]; const float pc = luminance(cr.integrand) * cr.confidence;
        const float M = max(count, 1u); float w[kMaxNeighbors + 1]; float3 value[kMaxNeighbors]; ReconnectionData data[kMaxNeighbors]; float mc = 1.f, total = 0.f, confidence = cr.confidence;
#if USE_CONTROL_VARIATES
        float3 cv = centralImportance * cvPrev[idx].xyz; const float3 own = cr.integrand * cr.computeUCW();
#endif
        for (uint i = 0; i < count; i++)
        {
            const uint zi = chosen[i]; const uint2 z = uint2(zi % params.frameDim.x, zi / params.frameDim.x); const PathReservoir zr = prevReservoirs[zi]; ReconnectionData zd = prevReconnectionData[zi];
            confidence += zr.confidence; float J; mc += 1.f; w[i] = 0.f; value[i] = 0.f;
            float3 toNeighbor = 0.f; float local = 1.f, mi = 1.f; J = 1.f;
            if (pc > 0.f)
            {
                toNeighbor = shift(sg, cd, cr, z, J).radiance * J; const float m1 = luminance(toNeighbor) * zr.confidence; local = 1.f - m1 / (m1 + pc / M); mc -= 1.f - local;
            }
            if (luminance(zr.integrand) > 0.f)
            {
                const ShiftedPathData s = shift(sg, zd, zr, pixel, J); const float py = luminance(s.radiance) * J, m2 = luminance(zr.integrand) * zr.confidence;
                w[i] = m2 > 0.f ? m2 / (m2 + py * cr.confidence / M) * py * zr.computeUCW() : 0.f; value[i] = s.radiance; zd.update(s);
                if (py > 0.f) mi = m2 > 0.f ? m2 / (m2 + py * cr.confidence / M) : 0.f;
            }
#if USE_CONTROL_VARIATES
            const float Wz = zr.computeUCW(); float3 ratio = albedos[idx].xyz / albedos[zi].xyz; ratio = all(isfinite(ratio)) ? min(ratio, float3(2.f)) : float3(1.f);
            const float3 term = ratio * (cvPrev[zi].xyz - mi * zr.integrand * Wz - local * toNeighbor * cr.computeUCW()) + mi * value[i] * J * Wz + local * own;
            cv += all(isfinite(term)) ? term : cvPrev[idx].xyz;
#endif
            data[i] = zd; total += w[i];
        }
        w[count] = mc * cr.totalWeight; if (!(luminance(cr.integrand) > 0.f)) w[count] = 0.f; total += w[count];

        PathReservoir dst = PathReservoir(); ReconnectionData dstD = ReconnectionData(); dst.confidence = min(confidence, PathReservoir::confidenceCap);
        if (total > 0.f)
        {
            uint k = 0; float acc = 0.f; for (uint i = 0; i <= count; i++) { if (w[i] <= 0.f) continue; k = i; acc += w[i]; if (uFinal * total < acc) break; }
            dst.totalWeight = total / (count + 1);
            if (k == count) { dst.integrand = cr.integrand; dst.subPixel = cr.subPixel; dstD = cd; }
            else { dst.integrand = value[k]; dst.subPixel = prevReservoirs[chosen[k]].subPixel; dstD = data[k]; }
        }
#if USE_CONTROL_VARIATES
        cvCurr[idx] = float4(cv / (count + centralImportance), 0.f);
#endif
        currReservoirs[idx] = dst; currReconnectionData[idx] = dstD;
    }
};
cbuffer CB { GuidedSpatialResampling gGuidedSpatialResampling; }
[shader("raygeneration")]
void rayGen() { gGuidedSpatialResampling.run(DispatchRaysIndex().xy); }
