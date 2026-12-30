// Maximization step of ReSTIR PG [Zeng et al. 2025]. The statistics of previous frames decay by a constant factor.
import Guiding;
cbuffer CB { float decay; }
RWStructuredBuffer<int> stats;
RWStructuredBuffer<GuideStats> history;
RWStructuredBuffer<GuideModel> models;
StructuredBuffer<uint> keys;
[numthreads(256, 1, 1)]
void main(uint3 id: SV_DispatchThreadID)
{
    const uint slot = id.x; if (keys[slot] == 0) return;
    GuideStats h = history[slot]; GuideModel m; float total = 0.f;
    for (uint k = 0; k < 4; k++)
    {
        float4 v; for (uint j = 0; j < 4; j++) { v[j] = stats[16 * slot + 4 * k + j] / kGuideScale; stats[16 * slot + 4 * k + j] = 0; }
        h.sum[k] = h.sum[k] * decay + v; total += h.sum[k].w;
    }
    history[slot] = h;
    m.pi = 0.f;
    if (total >= 32.f)
    {
        for (uint k = 0; k < 4; k++)
        {
            const float4 s = h.sum[k]; const float l = length(s.xyz);
            // The prior of a weak lobe avoids a degenerate concentration
            const float r = clamp(l / (s.w + 1.f), 0.02f, 0.99f); m.pi[k] = (s.w + 0.25f) / (total + 1.f);
            m.lobe[k] = float4(l > 1e-6f ? s.xyz / l : float3(0.f, 1.f, 0.f), r * (3.f - r * r) / (1.f - r * r));
        }
    }
    else for (uint k = 0; k < 4; k++) m.lobe[k] = float4(0.f, 1.f, 0.f, 1.f);
    models[slot] = m;
}
