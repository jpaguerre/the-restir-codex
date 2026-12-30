// Maximization step of ReSTIR PG [Zeng et al. 2025]: fits the lobes of each cell to its statistics.
import Guiding;

static const float kMinSamples = 32.f; // a cell with fewer samples has no model

cbuffer CB
{
    float decay; // factor for the statistics of previous frames
}

RWStructuredBuffer<int> stats;
RWStructuredBuffer<GuideStats> history;
RWStructuredBuffer<GuideModel> models;
StructuredBuffer<uint> keys;

/// Reads and resets the statistics of one lobe in the current frame.
float4 takeStats(const uint slot, const uint lobe)
{
    float4 value;
    for (uint i = 0; i < 4; i++)
    {
        const uint address = 16 * slot + 4 * lobe + i;
        value[i] = stats[address] / kGuideScale;
        stats[address] = 0;
    }
    return value;
}

[numthreads(256, 1, 1)]
void main(uint3 id: SV_DispatchThreadID)
{
    const uint slot = id.x;
    if (keys[slot] == 0)
        return;

    GuideStats accumulated = history[slot];
    float total = 0.f;
    for (uint k = 0; k < 4; k++)
    {
        accumulated.sum[k] = accumulated.sum[k] * decay + takeStats(slot, k);
        total += accumulated.sum[k].w;
    }
    history[slot] = accumulated;

    GuideModel model;
    model.pi = 0.f;
    for (uint k = 0; k < 4; k++)
    {
        model.lobe[k] = float4(0.f, 1.f, 0.f, 1.f);
        if (total < kMinSamples)
            continue;
        const float4 sum = accumulated.sum[k];
        const float len = length(sum.xyz);
        // The prior of a weak lobe avoids a degenerate concentration
        const float r = clamp(len / (sum.w + 1.f), 0.02f, 0.99f);
        const float concentration = r * (3.f - r * r) / (1.f - r * r);
        model.lobe[k] = float4(len > 1e-6f ? sum.xyz / len : float3(0.f, 1.f, 0.f), concentration);
        model.pi[k] = (sum.w + 0.25f) / (total + 1.f);
    }
    models[slot] = model;
}
