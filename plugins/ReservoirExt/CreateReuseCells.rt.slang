// Prepares the buffers of spatial reuse. Stage 0: cell and weight of each pixel; stage 1: sums over the cells;
// stage 2: position, normal and, for control variates, albedo of the primary hits.
#include "Scene/SceneDefines.slangh"
#include "RaytracingCommon.slang"
import Utils.Color.ColorHelpers;
import LoadShadingData;
import PathTracer;
import Reservoir;
import Params;
import ShiftMapping;
import ReuseCells;

struct CreateReuseCells
{
    PathTracerParams params;
    uint stage;
    Texture2D<PackedHitInfo> vbuffer;
    StructuredBuffer<PathReservoir> reservoirs;
    RWStructuredBuffer<CellPixel> cellPixels;
    RWStructuredBuffer<float2> cellSums;  // sum of confidences, number of pixels
    RWStructuredBuffer<float4> positions; // w: 0 if there is no surface
    RWStructuredBuffer<float4> normals;   // w: distance to the camera
#if USE_CONTROL_VARIATES
    RWStructuredBuffer<float4> albedos;
#endif

    void storeCell(const uint2 pixel, const uint idx)
    {
        const PathReservoir reservoir = reservoirs[idx];
        CellPixel cell;
        cell.instance = 0xffffffff;
        cell.normalKey = 0;
        cell.confidence = reservoir.confidence;
        cell.weight = luminance(reservoir.integrand) > 0.f ? reservoir.totalWeight : 0.f;
        if (!(cell.weight < 1e30f))
            cell.weight = 0.f;

        const HitInfo hit = HitInfo(vbuffer[pixel]);
        if (hit.isValid() && hit.getType() == HitType::Triangle)
        {
            const TriangleHit triangleHit = hit.getTriangleHit();
            cell.instance = triangleHit.instanceID.index;
            cell.normalKey = packNormal(gScene.getVertexData(triangleHit).normalW);
        }
        cellPixels[idx] = cell;
    }

    void sumCell(const uint2 pixel, const uint idx)
    {
        const CellPixel cell = cellPixels[idx];
        float2 sum = 0.f;
        for (uint i = 0; i < kTilePixels; i++)
        {
            const uint2 other = getTilePixel(pixel, i);
            if (any(other >= params.frameDim))
                continue;
            const CellPixel otherCell = cellPixels[params.linearizePixel(other)];
            if (cell.isSameCell(otherCell))
                sum += float2(otherCell.confidence, 1.f);
        }
        cellSums[idx] = sum;
    }

    void storeSurface(const uint2 pixel, const uint idx)
    {
        positions[idx] = 0.f;
        normals[idx] = 0.f;
        const HitInfo hit = HitInfo(vbuffer[pixel]);
        if (!hit.isValid() || hit.getType() != HitType::Triangle)
            return;

        const VertexData vertex = gScene.getVertexData(hit.getTriangleHit());
        const float3 fromCamera = vertex.posW - gScene.camera.getPosition();
        positions[idx] = float4(vertex.posW, 1.f);
        normals[idx] = float4(vertex.normalW, length(fromCamera));
#if USE_CONTROL_VARIATES
        const ShadingData sd = loadShadingData(hit, gScene.camera.getPosition(), normalize(fromCamera));
        const uint hints = getMaterialInstanceHints(hit, true);
        let mi = gScene.materials.getMaterialInstance(sd, ExplicitLodTextureSampler(0), hints);
        const BSDFProperties bsdf = mi.getProperties(sd);
        const float3 diffuse = bsdf.diffuseReflectionAlbedo + bsdf.diffuseTransmissionAlbedo;
        albedos[idx] = float4(diffuse + bsdf.specularReflectionAlbedo + bsdf.specularTransmissionAlbedo, 0.f);
#endif
    }

    void run(const uint2 pixel)
    {
        const uint idx = params.linearizePixel(pixel);
        if (stage == 0)
            storeCell(pixel, idx);
        else if (stage == 1)
            sumCell(pixel, idx);
        else
            storeSurface(pixel, idx);
    }
};

cbuffer CB
{
    CreateReuseCells gCreateReuseCells;
}

[shader("raygeneration")]
void rayGen()
{
    gCreateReuseCells.run(DispatchRaysIndex().xy);
}
