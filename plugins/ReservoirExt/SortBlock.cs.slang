// Histogram stratification [Salaun et al. 2025], reimplementation from the publication.
// The pixels of each block of 16 x 16 pixels are sorted by object and by the luminance of their estimate.
import Scene.HitInfo;
import Utils.Color.ColorHelpers;
import Reservoir;
import Params;

static const uint kBlock = 16;
static const uint kBlockPixels = kBlock * kBlock;
static const uint kInvalid = 0xffffffff;
static const uint kNoObject = 0xfffffffe;

cbuffer CB
{
    PathTracerParams params;
}

Texture2D<PackedHitInfo> vbuffer;
StructuredBuffer<PathReservoir> reservoirs;
RWStructuredBuffer<uint> sortedPixels; // linear indices of the pixels; the list of block b starts at b * 256
RWStructuredBuffer<uint2> clusters;    // first position and length of the cluster of each pixel

groupshared uint gObjects[kBlockPixels];
groupshared float gLuminances[kBlockPixels];
groupshared uint gPixels[kBlockPixels];

bool isAfter(const uint a, const uint b)
{
    if (gObjects[a] != gObjects[b])
        return gObjects[a] > gObjects[b];
    if (gLuminances[a] != gLuminances[b])
        return gLuminances[a] > gLuminances[b];
    return gPixels[a] > gPixels[b];
}

void swapEntries(const uint a, const uint b)
{
    const uint object = gObjects[a];
    gObjects[a] = gObjects[b];
    gObjects[b] = object;

    const float value = gLuminances[a];
    gLuminances[a] = gLuminances[b];
    gLuminances[b] = value;

    const uint pixel = gPixels[a];
    gPixels[a] = gPixels[b];
    gPixels[b] = pixel;
}

void loadEntry(const uint2 pixel, const uint i)
{
    gObjects[i] = kInvalid;
    gLuminances[i] = 0.f;
    gPixels[i] = kInvalid;
    if (any(pixel >= params.frameDim))
        return;

    gPixels[i] = params.linearizePixel(pixel);
    const HitInfo hit = HitInfo(vbuffer[pixel]);
    const bool isTriangle = hit.isValid() && hit.getType() == HitType::Triangle;
    gObjects[i] = isTriangle ? hit.getTriangleHit().instanceID.index : kNoObject;
    const PathReservoir reservoir = reservoirs[gPixels[i]];
    gLuminances[i] = luminance(reservoir.integrand) > 0.f ? reservoir.totalWeight : 0.f;
}

[numthreads(16, 16, 1)]
void main(uint3 id: SV_DispatchThreadID, uint3 group: SV_GroupID, uint i: SV_GroupIndex)
{
    loadEntry(id.xy, i);
    GroupMemoryBarrierWithGroupSync();

    // Bitonic sort
    for (uint size = 2; size <= kBlockPixels; size <<= 1)
    {
        for (uint distance = size >> 1; distance > 0; distance >>= 1)
        {
            const uint partner = i ^ distance;
            const bool isAscending = (i & size) == 0;
            if (partner > i && isAfter(i, partner) == isAscending)
                swapEntries(i, partner);
            GroupMemoryBarrierWithGroupSync();
        }
    }

    const uint blocksPerRow = (params.frameDim.x + kBlock - 1) / kBlock;
    const uint base = (group.y * blocksPerRow + group.x) * kBlockPixels;
    sortedPixels[base + i] = gPixels[i];
    if (gPixels[i] == kInvalid)
        return;

    // A cluster contains all pixels of the block that show the same object
    uint first = i, last = i;
    while (first > 0 && gObjects[first - 1] == gObjects[i])
        first--;
    while (last + 1 < kBlockPixels && gObjects[last + 1] == gObjects[i])
        last++;
    clusters[gPixels[i]] = uint2(base + first, last - first + 1);
}
