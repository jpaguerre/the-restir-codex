// Spatial reuse with stochastic pairwise MIS [Hedstrom et al. 2026, Algorithm 2]. Pinhole camera only.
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
    uint candidateCount;        // N, paths shifted to this pixel
    uint canonicalCount;        // N_c, pixels used to estimate the canonical weight
    uint searchIterations;
    float gatherRadius;
    StructuredBuffer<ReconnectionData> prevReconnectionData;
    StructuredBuffer<PathReservoir> prevReservoirs;
    RWStructuredBuffer<ReconnectionData> currReconnectionData;
    RWStructuredBuffer<PathReservoir> currReservoirs;
    StructuredBuffer<CellPixel> cellPixels;
    StructuredBuffer<float2> cellSums;

    /// Target function of the path of pixel 'from', shifted to pixel 'to'; J is the Jacobian determinant of the shift.
    ShiftedPathData shift(inout SampleGenerator sg, ReconnectionData d, const PathReservoir r, const uint2 to, out float J)
    {
        ShiftedPathData s = gatherLensVertexCopyShift(sg, d, d.time, float2(to) + r.subPixel, d.lensSample);
        J = s.secondaryPathJacobian / d.secondaryPathJacobian;
        const float v = luminance(s.radiance) * J;
        if (!(v < 1e30f)) { s.radiance = 0.f; J = 1.f; }
        return s;
    }
    /// Pixel of the cell of 'rep' chosen uniformly (byWeight = false) or proportionally to c * pHat * W. Returns the probability in P.
    bool sampleCell(inout SampleGenerator sg, const uint2 rep, const bool byWeight, out uint2 z, out float P)
    {
        const CellPixel c = cellPixels[params.linearizePixel(rep)]; const uint2 t = rep / kTile * kTile; float sum = 0.f, sel = 0.f; z = rep; P = 0.f;
        for (uint i = 0; i < kTile * kTile; i++)
        {
            const uint2 q = t + uint2(i % kTile, i / kTile); if (any(q >= params.frameDim)) continue;
            const CellPixel o = cellPixels[params.linearizePixel(q)]; if (o.instance != c.instance || o.normalKey != c.normalKey) continue;
            const float w = byWeight ? o.confidence * o.weight : 1.f; if (w <= 0.f) continue;
            sum += w; if (sampleNext1D(sg) * sum < w) { z = q; sel = w; }
        }
        P = sum > 0.f ? sel / sum : 0.f; return P > 0.f;
    }
    void run(uint2 pixel)
    {
        SampleGenerator sg = SampleGenerator(pixel, (params.useFixedSeed > 0) ? params.fixedSeed + 7 : kNumRenderPasses * (params.frameCount + params.seed) + 7);
        const uint idx = params.linearizePixel(pixel);
        const PathReservoir cr = prevReservoirs[idx]; const ReconnectionData cd = prevReconnectionData[idx]; const CellPixel me = cellPixels[idx];
        PathReservoir dst = PathReservoir(); ReconnectionData dstD = ReconnectionData();

        // Selection of one neighbor cell in proportion to its confidence, with a growing radius (Section 5.1)
        uint2 rep = pixel; float wsum = 0.f, radius = gatherRadius;
        for (uint i = 0; i < searchIterations; i++, radius *= 1.25f)
        {
            const float2 u = sampleNext2D(sg); const float r = sqrt(u.x) * radius, phi = 2.f * M_PI * u.y; const float us = sampleNext1D(sg);
            const int2 q = int2(round(float2(pixel) + r * float2(cos(phi), sin(phi)))); if (!params.validateIntegerPixelBounds(q)) continue;
            const uint qi = params.linearizePixel(q); const CellPixel o = cellPixels[qi];
            if (o.instance != me.instance || dot(unpackNormal(o.normalKey), unpackNormal(me.normalKey)) < 0.7f) continue;
            const float w = cellSums[qi].x; wsum += w; if (us * wsum < w) rep = q;
        }
        float cc = cr.confidence; const float2 cs = wsum > 0.f ? cellSums[params.linearizePixel(rep)] : float2(0.f);
        const float scale = cs.y > 0.f ? min(1.f, candidateCount / cs.y) : 0.f; const float S = cs.x * scale;   // Section 4.3
        const float total = S + cc;

        // Canonical weight (Eq. 18)
        float mc = (S > 0.f && total > 0.f) ? cc / total : 1.f;
        const float pc = luminance(cr.integrand);
        if (S > 0.f && pc > 0.f)
        {
            for (uint j = 0; j < canonicalCount; j++)
            {
                uint2 z; float P; if (!sampleCell(sg, rep, false, z, P)) continue;
                float J; const ShiftedPathData s = shift(sg, cd, cr, z, J); const float pz = luminance(s.radiance) * J;
                const float cz = cellPixels[params.linearizePixel(z)].confidence * scale; const float den = S * pz + cc * pc;
                if (den > 0.f) mc += cz / total * cc * pc / den / (P * canonicalCount);
            }
        }
        // Reused paths (Eq. 16)
        if (S > 0.f)
        {
            for (uint j = 0; j < candidateCount; j++)
            {
                uint2 z; float P; if (!sampleCell(sg, rep, true, z, P)) break;
                const uint zi = params.linearizePixel(z); const PathReservoir zr = prevReservoirs[zi]; ReconnectionData zd = prevReconnectionData[zi];
                float J; const ShiftedPathData s = shift(sg, zd, zr, pixel, J); const float py = luminance(s.radiance);
                const float a = S * luminance(zr.integrand), b = cc * py * J; if (py <= 0.f || a + b <= 0.f) continue;
                const float m = zr.confidence * scale / total * a / (a + b) / (P * candidateCount);
                zd.update(s); if (dst.addSampleFromReservoir(sg, m, s.radiance, J, zr)) dstD = zd;
            }
        }
        if (dst.addSampleFromReservoir(sg, mc, cr.integrand, 1.f, cr)) dstD = cd;
        dst.confidence = min(total, PathReservoir::confidenceCap);  // independent of the selected samples
        currReservoirs[idx] = dst; currReconnectionData[idx] = dstD;
    }
};
cbuffer CB { StochasticSpatialResampling gStochasticSpatialResampling; }
[shader("raygeneration")]
void rayGen() { gStochasticSpatialResampling.run(DispatchRaysIndex().xy); }
