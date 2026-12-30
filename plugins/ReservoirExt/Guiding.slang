// Path guiding from resampled paths [Zeng et al. 2025], reimplementation from the publication.
// Each cell of a spatial hash grid stores a mixture of four von Mises-Fisher (vMF) lobes.
#include "Utils/Math/MathConstants.slangh"
import Utils.Math.MathHelpers;

static const uint kGuideSlots = 1u << 18;
static const uint kGuideProbes = 8;      // slots that are searched for a cell
static const float kGuideScale = 4096.f; // fixed-point scale of the accumulated statistics
static const uint kGuidedComponent = 4;  // component type of the directions sampled from the mixture with the BSDF

struct GuideModel
{
    float4 lobe[4]; // mean direction and concentration
    float4 pi;      // mixture weights, all 0 if there is no model

    bool isValid()
    {
        return dot(pi, float4(1.f)) > 0.f;
    }
};

struct GuideStats
{
    float4 sum[4]; // sum of directions and of responsibilities
};

uint guideHash(uint a)
{
    a ^= a >> 16;
    a *= 0x7feb352du;
    a ^= a >> 15;
    a *= 0x846ca68bu;
    a ^= a >> 16;
    return a;
}

/// Index of the face of a cube that a direction points to.
uint getCubeFace(const float3 n)
{
    const float3 a = abs(n);
    if (a.x > a.y && a.x > a.z)
        return n.x > 0 ? 0 : 1;
    if (a.y > a.z)
        return n.y > 0 ? 2 : 3;
    return n.z > 0 ? 4 : 5;
}

/// Slot and check value of the cell of a surface point. The size of the cells follows the viewing distance.
void guideCell(
    const float3 position,
    const float3 normal,
    const uint material,
    const float3 camera,
    out uint slot,
    out uint check
)
{
    const float size = max(length(position - camera), 1e-6f) * 0.05f;
    const int level = int(floor(log2(size)));
    const int3 cell = int3(floor(position * exp2(float(-level))));
    const uint keys[6] = { uint(cell.x), uint(cell.y), uint(cell.z), uint(level + 64), getCubeFace(normal), material };
    uint h = 0x9e3779b9u;
    uint g = 0x85ebca6bu;
    for (uint i = 0; i < 6; i++)
    {
        h = guideHash(h ^ keys[i]);
        g = guideHash((g + 0x9e3779b9u) ^ (keys[i] * 0xcc9e2d51u));
    }
    slot = h & (kGuideSlots - 1);
    check = g | 1u;
}

uint nextGuideSlot(const uint slot)
{
    return (slot + 1) & (kGuideSlots - 1);
}

float vmfPdf(const float3 w, const float4 lobe)
{
    const float k = lobe.w;
    return k / (2.f * M_PI * (1.f - exp(-2.f * k))) * exp(k * (dot(w, lobe.xyz) - 1.f));
}

float guidePdf(const GuideModel model, const float3 w)
{
    float pdf = 0.f;
    for (uint i = 0; i < 4; i++)
    {
        if (model.pi[i] > 0.f)
            pdf += model.pi[i] * vmfPdf(w, model.lobe[i]);
    }
    return pdf;
}

/// Samples a direction. u selects the lobe, and v the direction within the lobe.
float3 guideSample(const GuideModel model, float u, const float2 v)
{
    uint selected = 0;
    for (uint i = 0; i < 4; i++)
    {
        if (model.pi[i] <= 0.f)
            continue;
        selected = i;
        if (u < model.pi[i])
            break;
        u -= model.pi[i];
    }
    const float k = model.lobe[selected].w;
    const float cosTheta = clamp(1.f + log(v.x + (1.f - v.x) * exp(-2.f * k)) / k, -1.f, 1.f);
    const float sinTheta = sqrt(max(0.f, 1.f - cosTheta * cosTheta));
    const float phi = 2.f * M_PI * v.y;
    const float3 mean = model.lobe[selected].xyz;
    const float3 t = perp_stark(mean);
    const float3 b = cross(mean, t);
    return normalize(cosTheta * mean + sinTheta * (cos(phi) * t + sin(phi) * b));
}

/// Lobes from which the fit of a new cell starts.
GuideModel guideStart(const float3 normal)
{
    const float3 t = perp_stark(normal);
    const float3 b = cross(normal, t);
    GuideModel model;
    for (uint i = 0; i < 4; i++)
    {
        const float phi = (i + 0.5f) * 0.5f * M_PI;
        model.lobe[i] = float4(normalize(normal + cos(phi) * t + sin(phi) * b), 2.f);
    }
    model.pi = 0.25f;
    return model;
}
