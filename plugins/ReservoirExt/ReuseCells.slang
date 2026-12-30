// Data of stochastic pairwise MIS [Hedstrom et al. 2026], shared by the construction and the reuse of cells.
// A cell contains the pixels of a tile that show the same object with a similar normal.

struct CellPixel
{
    uint instance;    // object identifier, 0xffffffff if there is no surface
    uint normalKey;   // quantized normal
    float confidence;
    float weight;     // target function times unbiased contribution weight

    bool isSameCell(const CellPixel other)
    {
        return instance == other.instance && normalKey == other.normalKey;
    }
};

static const uint kTile = 8;
static const uint kTilePixels = kTile * kTile;

/// Pixel i of the tile that contains the given pixel.
uint2 getTilePixel(const uint2 pixel, const uint i)
{
    return pixel / kTile * kTile + uint2(i % kTile, i / kTile);
}

uint packNormal(const float3 normal)
{
    const int3 q = int3(round(normal * 2.f)) + 2;
    return uint(q.x + 5 * q.y + 25 * q.z);
}

float3 unpackNormal(const uint key)
{
    const int3 q = int3(key % 5, (key / 5) % 5, key / 25) - 2;
    return normalize(float3(q) + 1e-6f);
}
