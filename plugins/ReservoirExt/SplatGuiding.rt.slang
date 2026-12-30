// Expectation step of ReSTIR PG [Zeng et al. 2025]: adds the directions of the resampled paths to the cells.
// Only the first two vertices are stored. The last segment is excluded: guiding is for indirect light.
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
    RWStructuredBuffer<int> stats; // per cell: 4 x (sum of directions, sum of responsibilities)

    /// Finds the slot of a cell, or occupies an empty one.
    bool claimSlot(const ShadingData sd, const float3 normal, out uint slot)
    {
        uint check;
        guideCell(sd.posW, normal, sd.materialID, gScene.camera.getPosition(), slot, check);
        for (uint i = 0; i < kGuideProbes; i++)
        {
            uint old;
            InterlockedCompareExchange(keys[slot], 0u, check, old);
            if (old == 0 || old == check)
                return true;
            slot = nextGuideSlot(slot);
        }
        return false;
    }

    void addStats(const uint slot, const uint lobe, const float4 value)
    {
        const int4 v = int4(round(value * kGuideScale));
        for (uint i = 0; i < 4; i++)
            InterlockedAdd(stats[16 * slot + 4 * lobe + i], v[i]);
    }

    void addDirection(const ShadingData sd, const float3 w)
    {
        if (!all(isfinite(w)))
            return;
        const float3 normal = sd.getOrientedFaceNormal();
        uint slot;
        if (!claimSlot(sd, normal, slot))
            return;

        GuideModel model = gPathTracer.guideModels[slot];
        if (!model.isValid())
            model = guideStart(normal);
        float4 responsibility;
        float sum = 0.f;
        for (uint k = 0; k < 4; k++)
        {
            responsibility[k] = model.pi[k] > 0.f ? model.pi[k] * vmfPdf(w, model.lobe[k]) : 0.f;
            sum += responsibility[k];
        }
        if (!(sum > 1e-20f))
        {
            responsibility = 0.25f;
            sum = 1.f;
        }
        for (uint k = 0; k < 4; k++)
            addStats(slot, k, float4(w, 1.f) * (responsibility[k] / sum));
    }

    void run(const uint2 pixel)
    {
        const uint idx = params.linearizePixel(pixel);
        const ReconnectionData path = reconnectionData[idx];
        if (!any(reservoirs[idx].integrand > 0.f) || path.pathLength < 3)
            return;

        const float3 anyDirection = float3(0.f, 0.f, 1.f); // sufficient to obtain the position
        const float3 camera = gScene.camera.getPosition();
        const float3 x1 = loadShadingData(path.firstHit, camera, anyDirection).posW;
        const float3 x2 = loadShadingData(path.secondHit, x1, anyDirection).posW;
        const float3 w = normalize(x2 - x1);
        addDirection(loadShadingData(path.firstHit, camera, normalize(x1 - camera)), w);
        if (path.pathLength > 3)
            addDirection(loadShadingData(path.secondHit, x1, w), path.secondWo);
    }
};

cbuffer CB
{
    SplatGuiding gSplatGuiding;
}

[shader("raygeneration")]
void rayGen()
{
    gSplatGuiding.run(DispatchRaysIndex().xy);
}
