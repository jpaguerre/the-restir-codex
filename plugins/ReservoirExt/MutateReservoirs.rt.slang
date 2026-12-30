// Markov chain mutations of the reservoir samples after temporal reuse [Sawhney et al. 2024, Algorithm 3], reimplementation from the
// publication. The reconnection vertex is mutated, and all other vertices remain fixed (Section 4.3). The publication perturbs the random
// numbers of the scattering direction. Here, the direction is perturbed by the angle r / sqrt(pdf), with r distributed as proposed by
// Kelemen et al. This is the same perturbation to first order, and the ratio of the transition densities is 1 if the reverse step lies in
// the range of r, and 0 otherwise. Pinhole camera only.
#include "Utils/Math/MathConstants.slangh"
#include "Scene/SceneDefines.slangh"
#include "RaytracingCommon.slang"
import Utils.Color.ColorHelpers;
import Utils.Math.MathHelpers;
import Rendering.Lights.EmissiveLightSamplerHelpers;
import Rendering.Lights.EmissiveLightSamplerInterface;
import LoadShadingData;
import PathTracer;
import ReconnectionData;
import Reservoir;
import Params;
import ShiftOptions;
import ShiftMapping;

struct MutateReservoirs
{
    PathTracerParams params;
    uint mutationCount;
    Texture2D<PackedHitInfo> vbuffer;
    RWStructuredBuffer<PathReservoir> reservoirs;
    RWStructuredBuffer<ReconnectionData> reconnectionData;

    float lightPdfAt(const float3 p, const float3 n, const HitInfo h, const ShadingData sd)
    {
        if (h.getType() != HitType::Triangle) return 0.f;
        const TriangleHit t = h.getTriangleHit(); TriangleLightHit l;
        l.triangleIndex = gScene.lightCollection.getTriangleIndex(t.instanceID, t.primitiveIndex); l.posW = sd.posW; l.normalW = sd.getOrientedFaceNormal();
        return gPathTracer.getEmissiveSelectionProbability() * gPathTracer.emissiveSampler.evalPdf(p, n, true, l);
    }
    float3 emissionAt(const HitInfo h, const ShadingData sd)
    {
        let mi = gScene.materials.getMaterialInstance(sd, ExplicitLodTextureSampler(0), getMaterialInstanceHints(h, false));
        return mi.getProperties(sd).emission;
    }

    /** Contribution of a path as a density over the direction at the first vertex and the positions (or the directions) that follow.
        All quantities that depend on the second vertex are recomputed. 'side' is the side of the third vertex, 0 if unknown.
    */
    float evaluate(inout ReconnectionData d, const PathState primary, const float3 o, const bool testVisibility, inout float side, out float3 radiance, out float pdf)
    {
        radiance = 0.f; pdf = 0.f;
        const uint L = d.pathLength; float measure = 1.f; PathState path = primary;
        if (L == 2 && d.lightIsDistant)
        {
            const float3 w = asfloat(d.secondHit.data.yzw);
            d.irradiance = gPathTracer.envMapSampler.eval(w); d.lightPdf = gPathTracer.getEnvMapSelectionProbability() * gPathTracer.envMapSampler.evalPdf(w);
        }
        else
        {
            const float3 x2 = loadShadingData(d.secondHit, o, float3(0.f, 0.f, 1.f)).posW; const float3 v = x2 - o; const float d2 = dot(v, v); const float3 w = v / sqrt(d2);
            const ShadingData sd2 = loadShadingData(d.secondHit, o, w); const float c2 = abs(dot(sd2.faceN, w)); if (c2 < 1e-6f) return 0.f;
            measure = d2 / c2;
            if (L == 2)
            {
                const ShadingData sd1 = loadShadingData(primary.hit, primary.origin, primary.dir); const float3 u = sd2.posW - sd1.posW; const float u2 = dot(u, u);
                d.irradiance = emissionAt(d.secondHit, sd2);
                d.lightPdf = lightPdfAt(sd1.posW, sd1.faceN, d.secondHit, sd2) * abs(dot(sd2.faceN, u)) / (u2 * sqrt(u2));
            }
            else
            {
                const float3 o2 = sd2.computeRayOrigin(); float tMax = kRayTMax; ShadingData sd3 = {};
                const bool distant3 = L == 3 && d.lightIsDistant;
                if (!distant3)
                {
                    const float3 x3 = loadShadingData(d.thirdHit, o2, float3(0.f, 0.f, 1.f)).posW; const float3 q = x3 - o2; const float q2 = dot(q, q);
                    d.secondWo = q / sqrt(q2); sd3 = loadShadingData(d.thirdHit, o2, d.secondWo);
                    measure *= abs(dot(sd3.faceN, d.secondWo)) / q2; tMax = sqrt(q2) * 0.999f;
                }
                if (dot(sd2.getOrientedFaceNormal(), d.secondWo) <= 0.f) return 0.f;   // Reflection only
                if (testVisibility && !gPathTracer.traceVisibilityRay(Ray(o2, d.secondWo, 0.f, tMax))) return 0.f;
                if (L == 3)
                {
                    if (!distant3) { d.irradiance = emissionAt(d.thirdHit, sd3); d.lightPdf = lightPdfAt(sd2.posW, sd2.faceN, d.thirdHit, sd3); }
                    if (d.lightIsNEE) measure *= d.lightPdf;
                }
                else
                {
                    const float s = sd3.frontFacing ? 1.f : -1.f; if (side == 0.f) side = s; if (s != side) return 0.f;
                    let mi = gScene.materials.getMaterialInstance(sd3, ExplicitLodTextureSampler(0), getMaterialInstanceHints(d.thirdHit, false));
                    SampleGenerator sg = primary.sg; sd3.mtl.setLobeMask(0xF); const float total = mi.evalPdf(sd3, d.thirdWo, true);
                    if (L == 4 && d.lightIsNEE) d.thirdWeight = mi.eval(sd3, d.thirdWo, sg) * PathTracer::evalMIS(1, d.lightPdf, 1, total);
                    else
                    {
                        sd3.mtl.setLobeMask(1 << d.thirdBSDFComponentType); const float p = mi.evalPdf(sd3, d.thirdWo, true); if (!(p > 0.f)) return 0.f;
                        d.thirdWeight = mi.eval(sd3, d.thirdWo, sg) / p * (L == 4 ? PathTracer::evalMIS(1, total, 1, d.lightPdf) : 1.f); measure *= p;
                    }
                }
            }
        }
        float J; radiance = pathReconnectionShift(d, path, J); pdf = path.totalPdf; d.secondaryPathJacobian = J;
        const float v = luminance(radiance) * J * measure; return v < 1e30f ? v : 0.f;
    }

    void run(uint2 pixel)
    {
        const uint idx = params.linearizePixel(pixel); PathReservoir r = reservoirs[idx]; ReconnectionData d = reconnectionData[idx];
        if (!(luminance(r.integrand) > 0.f) || !(r.totalWeight > 0.f) || d.pathLength < 2 || d.transmissionEvent) return;
        SampleGenerator sg = SampleGenerator(pixel, 0x40000000u + kNumRenderPasses * (params.frameCount + params.seed));

        PathState primary = {}; gPathTracer.generatePathWithParameters(primary, asuint(sampleNext1D(sg)), d.time, float2(pixel) + r.subPixel, d.lensSample);
        gPathTracer.nextHit(primary); if (!primary.isHit()) return;
        const ShadingData sd1 = loadShadingData(primary.hit, primary.origin, primary.dir); const float3 o = sd1.computeRayOrigin(), n = sd1.getOrientedFaceNormal();

        const bool distant = d.pathLength == 2 && d.lightIsDistant;
        float side = 0.f, pdf; float3 radiance; float f = evaluate(d, primary, o, false, side, radiance, pdf); bool changed = false;
        if (!(f > 0.f) || !(pdf > 0.f)) return;
        // A path whose recomputed contribution differs from the stored one involves an effect that is not handled above (e.g. absorption).
        if (abs(luminance(radiance) - luminance(r.integrand)) > 0.02f * luminance(r.integrand)) return;

        const float s1 = 1.f / 1024.f, s2 = 1.f / 64.f;
        for (uint i = 0; i < mutationCount; i++)
        {
            const float2 u = sampleNext2D(sg); const float a = sampleNext1D(sg);
            const float3 w = distant ? asfloat(d.secondHit.data.yzw) : normalize(loadShadingData(d.secondHit, o, float3(0.f, 0.f, 1.f)).posW - o);
            const float theta = s2 * exp(-log(s2 / s1) * u.x) / sqrt(pdf), phi = 2.f * M_PI * u.y; if (theta >= M_PI) continue;
            const float3 t = perp_stark(w), b = cross(w, t); const float3 v = normalize(cos(theta) * w + sin(theta) * (cos(phi) * t + sin(phi) * b));
            if (dot(v, n) <= 0.f) continue;
            PathState q = primary; q.origin = o; q.dir = v; gPathTracer.nextHit(q); if (q.isHit() == distant) continue;
            ReconnectionData e = d; if (distant) { e.secondHit.data.x = 0; e.secondHit.data.yzw = asuint(v); } else e.secondHit = q.hit;
            float side2 = side, pdf2; float3 radiance2; const float g = evaluate(e, primary, o, true, side2, radiance2, pdf2);
            if (!(g > 0.f) || !(pdf2 > 0.f)) continue;
            const float back = theta * sqrt(pdf2); if (back < s1 || back > s2) continue;
            if (a * f < g) { d = e; f = g; radiance = radiance2; pdf = pdf2; changed = true; }
        }
        if (!changed) return;
        r.integrand = radiance;     // The sum of the resampling weights remains the same (Equation 17)
        reservoirs[idx] = r; reconnectionData[idx] = d;
    }
};
cbuffer CB { MutateReservoirs gMutateReservoirs; }
[shader("raygeneration")]
void rayGen() { gMutateReservoirs.run(DispatchRaysIndex().xy); }
