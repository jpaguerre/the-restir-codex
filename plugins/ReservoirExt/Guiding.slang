// Path guiding from resampled paths [Zeng et al. 2025], reimplementation from the publication: a spatial hash grid whose resolution follows
// the viewing distance, and a mixture of four von Mises-Fisher lobes per cell that is fitted by expectation maximization.
#include "Utils/Math/MathConstants.slangh"
import Utils.Math.MathHelpers;
static const uint kGuideSlots = 1u << 18;
static const float kGuideScale = 4096.f;    // fixed-point scale of the accumulated statistics
struct GuideModel { float4 lobe[4]; float4 pi; };       // mean direction and concentration; mixture weights, all 0 if there is no model
struct GuideStats { float4 sum[4]; };                   // sum of directions and of responsibilities
uint guideHash(uint a) { a ^= a >> 16; a *= 0x7feb352du; a ^= a >> 15; a *= 0x846ca68bu; a ^= a >> 16; return a; }
/// Slot and check value of the cell of a surface point.
void guideCell(const float3 p, const float3 n, const uint material, const float3 camera, out uint slot, out uint check)
{
    const int level = int(floor(log2(max(length(p - camera), 1e-6f) * 0.05f))); const int3 q = int3(floor(p * exp2(float(-level))));
    const float3 a = abs(n); const uint face = a.x > a.y && a.x > a.z ? (n.x > 0 ? 0 : 1) : a.y > a.z ? (n.y > 0 ? 2 : 3) : (n.z > 0 ? 4 : 5);
    uint h = 0x9e3779b9u; uint g = 0x85ebca6bu; const uint k[6] = { uint(q.x), uint(q.y), uint(q.z), uint(level + 64), face, material };
    for (uint i = 0; i < 6; i++) { h = guideHash(h ^ k[i]); g = guideHash((g + 0x9e3779b9u) ^ (k[i] * 0xcc9e2d51u)); }
    slot = h & (kGuideSlots - 1); check = g | 1u;
}
float vmfPdf(const float3 w, const float4 l) { const float k = l.w; return k / (2.f * M_PI * (1.f - exp(-2.f * k))) * exp(k * (dot(w, l.xyz) - 1.f)); }
float guidePdf(const GuideModel m, const float3 w) { float s = 0.f; for (uint i = 0; i < 4; i++) if (m.pi[i] > 0.f) s += m.pi[i] * vmfPdf(w, m.lobe[i]); return s; }
float3 guideSample(const GuideModel m, float u, const float2 v)
{
    uint i = 0; for (uint k = 0; k < 4; k++) { if (m.pi[k] <= 0.f) continue; i = k; if (u < m.pi[k]) break; u -= m.pi[k]; }
    const float k = m.lobe[i].w; const float c = clamp(1.f + log(v.x + (1.f - v.x) * exp(-2.f * k)) / k, -1.f, 1.f), s = sqrt(max(0.f, 1.f - c * c)), phi = 2.f * M_PI * v.y;
    const float3 mu = m.lobe[i].xyz, t = perp_stark(mu), b = cross(mu, t); return normalize(c * mu + s * (cos(phi) * t + sin(phi) * b));
}
/// Lobes from which the fit of a new cell starts.
GuideModel guideStart(const float3 n)
{
    GuideModel m; const float3 t = perp_stark(n), b = cross(n, t);
    for (uint i = 0; i < 4; i++) { const float a = (i + 0.5f) * 0.5f * M_PI; m.lobe[i] = float4(normalize(n + cos(a) * t + sin(a) * b), 2.f); }
    m.pi = 0.25f; return m;
}
