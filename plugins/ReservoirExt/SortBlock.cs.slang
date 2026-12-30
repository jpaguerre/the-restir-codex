// Histogram stratification [Salaun et al. 2025]: the pixels of each block of 16x16 pixels are sorted by object and by the luminance of
// their estimate. Reimplementation from the publication.
import Scene.HitInfo;
import Utils.Color.ColorHelpers;
import Reservoir;
import Params;
static const uint kBlock = 16, kN = 256;
cbuffer CB { PathTracerParams params; }
Texture2D<PackedHitInfo> vbuffer;
StructuredBuffer<PathReservoir> reservoirs;
RWStructuredBuffer<uint> sortedPixels;      // linear index of the pixel at each position; the list of block b starts at b * 256
RWStructuredBuffer<uint2> clusters;         // first position and length of the cluster of each pixel
groupshared uint gId[kN]; groupshared float gKey[kN]; groupshared uint gPix[kN];
bool after(uint a, uint b) { return gId[a] != gId[b] ? gId[a] > gId[b] : (gKey[a] != gKey[b] ? gKey[a] > gKey[b] : gPix[a] > gPix[b]); }
[numthreads(16, 16, 1)]
void main(uint3 id: SV_DispatchThreadID, uint3 group: SV_GroupID, uint l: SV_GroupIndex)
{
    const bool inside = all(id.xy < params.frameDim); gId[l] = 0xffffffff; gKey[l] = 0.f; gPix[l] = 0xffffffff;
    if (inside)
    {
        gPix[l] = params.linearizePixel(id.xy); const HitInfo h = HitInfo(vbuffer[id.xy]);
        gId[l] = h.isValid() && h.getType() == HitType::Triangle ? h.getTriangleHit().instanceID.index : 0xfffffffe;
        const PathReservoir r = reservoirs[gPix[l]]; gKey[l] = luminance(r.integrand) > 0.f ? r.totalWeight : 0.f;
    }
    GroupMemoryBarrierWithGroupSync();
    for (uint k = 2; k <= kN; k <<= 1)
        for (uint j = k >> 1; j > 0; j >>= 1)
        {
            const uint o = l ^ j;
            if (o > l)
            {
                const bool up = (l & k) == 0;
                if (after(l, o) == up)
                {
                    const uint a = gId[l]; gId[l] = gId[o]; gId[o] = a; const float b = gKey[l]; gKey[l] = gKey[o]; gKey[o] = b; const uint c = gPix[l]; gPix[l] = gPix[o]; gPix[o] = c;
                }
            }
            GroupMemoryBarrierWithGroupSync();
        }
    const uint blocksX = (params.frameDim.x + kBlock - 1) / kBlock; const uint base = (group.y * blocksX + group.x) * kN;
    sortedPixels[base + l] = gPix[l];
    if (gPix[l] != 0xffffffff)
    {
        uint first = l, last = l; while (first > 0 && gId[first - 1] == gId[l]) first--; while (last + 1 < kN && gId[last + 1] == gId[l]) last++;
        clusters[gPix[l]] = uint2(base + first, last - first + 1);
    }
}
