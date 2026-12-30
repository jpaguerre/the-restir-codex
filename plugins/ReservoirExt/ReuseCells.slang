// Stochastic pairwise MIS [Hedstrom et al. 2026], reimplementation from the publication. Data shared by cell construction and reuse.
struct CellPixel
{
    uint instance;      // object identifier, 0xffffffff if there is no surface
    uint normalKey;     // quantized normal
    float confidence;
    float weight;       // pHat(X) * W_X
};
static const uint kTile = 8;
uint packNormal(float3 n) { int3 q = int3(round(n * 2.f)) + 2; return uint(q.x + 5 * q.y + 25 * q.z); }
float3 unpackNormal(uint k) { return normalize(float3(int3(k % 5, (k / 5) % 5, k / 25) - 2) + 1e-6f); }
