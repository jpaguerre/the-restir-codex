// Stage 0 stores the cell key, the confidence, and the weight of each pixel. Stage 1 sums the confidences of the cell of each pixel.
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
    RWStructuredBuffer<float2> cellSums;    // sum of confidences, number of pixels
    RWStructuredBuffer<float4> positions;   // stage 2 only
    RWStructuredBuffer<float4> normals;     // w: distance to the camera
#if USE_CONTROL_VARIATES
    RWStructuredBuffer<float4> albedos;
#endif
    void run(uint2 pixel)
    {
        const uint idx = params.linearizePixel(pixel);
        if (stage == 2)
        {
            const HitInfo hit = HitInfo(vbuffer[pixel]); float4 p = 0.f, n = 0.f;
            if (hit.isValid() && hit.getType() == HitType::Triangle) { const VertexData v = gScene.getVertexData(hit.getTriangleHit()); p = float4(v.posW, 1.f); n = float4(v.normalW, length(v.posW - gScene.camera.getPosition()));
#if USE_CONTROL_VARIATES
                const ShadingData sd = loadShadingData(hit, gScene.camera.getPosition(), normalize(v.posW - gScene.camera.getPosition()));
                let mi = gScene.materials.getMaterialInstance(sd, ExplicitLodTextureSampler(0), getMaterialInstanceHints(hit, true));
                const BSDFProperties b = mi.getProperties(sd);
                albedos[idx] = float4(b.diffuseReflectionAlbedo + b.diffuseTransmissionAlbedo + b.specularReflectionAlbedo + b.specularTransmissionAlbedo, 0.f);
#endif
            }
            positions[idx] = p; normals[idx] = n;
        }
        else if (stage == 0)
        {
            CellPixel c; c.instance = 0xffffffff; c.normalKey = 0;
            PathReservoir r = reservoirs[idx]; c.confidence = r.confidence; c.weight = luminance(r.integrand) > 0.f ? r.totalWeight : 0.f;
            if (!(c.weight < 1e30f)) c.weight = 0.f;
            const HitInfo hit = HitInfo(vbuffer[pixel]);
            if (hit.isValid() && hit.getType() == HitType::Triangle)
            {
                const TriangleHit th = hit.getTriangleHit(); VertexData v = gScene.getVertexData(th);
                c.instance = th.instanceID.index; c.normalKey = packNormal(v.normalW);
            }
            cellPixels[idx] = c;
        }
        else
        {
            const CellPixel c = cellPixels[idx]; float2 s = 0.f; const uint2 t = pixel / kTile * kTile;
            for (uint i = 0; i < kTile * kTile; i++)
            {
                const uint2 q = t + uint2(i % kTile, i / kTile); if (any(q >= params.frameDim)) continue;
                const CellPixel o = cellPixels[params.linearizePixel(q)]; if (o.instance == c.instance && o.normalKey == c.normalKey) s += float2(o.confidence, 1.f);
            }
            cellSums[idx] = s;
        }
    }
};
cbuffer CB { CreateReuseCells gCreateReuseCells; }
[shader("raygeneration")]
void rayGen() { gCreateReuseCells.run(DispatchRaysIndex().xy); }
