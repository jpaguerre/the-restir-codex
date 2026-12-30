// Expectation step of ReSTIR PG [Zeng et al. 2025]: the incident directions of the resampled paths are added to the cells of their vertices.
// The reservoirs of this code base store the first two surface vertices, hence later vertices do not contribute. The last segment, which
// is covered by next-event estimation, is excluded, because the publication guides the indirect illumination only.
#include "Scene/SceneDefines.slangh"
#include "RaytracingCommon.slang"
import LoadShadingData;
import PathTracer;
import ReconnectionData;
import Reservoir;
import Params;
import ShiftMapping;
import Guiding;
struct SplatGuiding
{
    PathTracerParams params;
    StructuredBuffer<PathReservoir> reservoirs;
    StructuredBuffer<ReconnectionData> reconnectionData;
    RWStructuredBuffer<uint> keys;
    RWStructuredBuffer<int> stats;      // per cell: 4 x (sum of directions, sum of responsibilities)
    void add(const ShadingData sd, const float3 w)
    {
        if (!all(isfinite(w))) return;
        const float3 n = sd.getOrientedFaceNormal(); uint slot, check; guideCell(sd.posW, n, sd.materialID, gScene.camera.getPosition(), slot, check);
        for (uint i = 0; i < 8; i++, slot = (slot + 1) & (kGuideSlots - 1))
        {
            uint old; InterlockedCompareExchange(keys[slot], 0u, check, old); if (old != 0 && old != check) continue;
            GuideModel m = gPathTracer.guideModels[slot]; if (dot(m.pi, float4(1.f)) <= 0.f) m = guideStart(n);
            float g[4]; float s = 0.f; for (uint k = 0; k < 4; k++) { g[k] = m.pi[k] > 0.f ? m.pi[k] * vmfPdf(w, m.lobe[k]) : 0.f; s += g[k]; }
            if (!(s > 1e-20f)) { g[0] = g[1] = g[2] = g[3] = 0.25f; s = 1.f; }
            for (uint k = 0; k < 4; k++)
            {
                const int4 v = int4(round(float4(w, 1.f) * (g[k] / s * kGuideScale)));
                InterlockedAdd(stats[16 * slot + 4 * k], v.x); InterlockedAdd(stats[16 * slot + 4 * k + 1], v.y); InterlockedAdd(stats[16 * slot + 4 * k + 2], v.z); InterlockedAdd(stats[16 * slot + 4 * k + 3], v.w);
            }
            return;
        }
    }
    void run(uint2 pixel)
    {
        const uint idx = params.linearizePixel(pixel); const PathReservoir r = reservoirs[idx]; const ReconnectionData d = reconnectionData[idx];
        if (!any(r.integrand > 0.f) || d.pathLength < 3) return;
        const float3 c = gScene.camera.getPosition(); const float3 x1 = loadShadingData(d.firstHit, c, float3(0.f, 0.f, 1.f)).posW;
        const ShadingData sd1 = loadShadingData(d.firstHit, c, normalize(x1 - c)); const float3 x2 = loadShadingData(d.secondHit, x1, float3(0.f, 0.f, 1.f)).posW;
        const float3 w = normalize(x2 - x1); add(sd1, w);
        if (d.pathLength > 3) add(loadShadingData(d.secondHit, x1, w), d.secondWo);
    }
};
cbuffer CB { SplatGuiding gSplatGuiding; }
[shader("raygeneration")]
void rayGen() { gSplatGuiding.run(DispatchRaysIndex().xy); }
