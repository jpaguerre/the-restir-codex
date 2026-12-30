// Denoisers for stored frame sequences, called from Python: OptiX 8.0 and a port of Falcor's SVGFPass.
// The SVGF part is derived from Falcor and is subject to the following licence.
/***************************************************************************
 # Copyright (c) 2015-23, NVIDIA CORPORATION. All rights reserved.
 #
 # Redistribution and use in source and binary forms, with or without
 # modification, are permitted provided that the following conditions
 # are met:
 #  * Redistributions of source code must retain the above copyright
 #    notice, this list of conditions and the following disclaimer.
 #  * Redistributions in binary form must reproduce the above copyright
 #    notice, this list of conditions and the following disclaimer in the
 #    documentation and/or other materials provided with the distribution.
 #  * Neither the name of NVIDIA CORPORATION nor the names of its
 #    contributors may be used to endorse or promote products derived
 #    from this software without specific prior written permission.
 #
 # THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS "AS IS" AND ANY
 # EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 # IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR
 # PURPOSE ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR
 # CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
 # EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
 # PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
 # PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY
 # OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
 # (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
 # OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
 **************************************************************************/
#include <cuda_runtime.h>
#include <cuda.h>
#include <optix.h>
#include <optix_function_table_definition.h>
#include <optix_stubs.h>
#include <algorithm>
#include <cstdio>

#define API extern "C" __declspec(dllexport)

// Returns the error code from the calling function if the expression fails.
#define CHECK(expression)                                                                   \
    do                                                                                      \
    {                                                                                       \
        const int code = (int)(expression);                                                 \
        if (code)                                                                           \
        {                                                                                   \
            fprintf(stderr, "%s:%d %s -> %d\n", __FILE__, __LINE__, #expression, code);     \
            return code;                                                                    \
        }                                                                                   \
    } while (0)

static int width, height;
static size_t pixelCount;

static void setSize(int w, int h)
{
    width = w;
    height = h;
    pixelCount = (size_t)w * h;
}

template<class T>
static cudaError_t allocate(T*& pointer)
{
    return cudaMalloc((void**)&pointer, pixelCount * sizeof(T));
}

template<class T>
static cudaError_t clear(T* image)
{
    return cudaMemset(image, 0, pixelCount * sizeof(T));
}

template<class T>
static cudaError_t upload(T* image, const float* source)
{
    return cudaMemcpy(image, source, pixelCount * sizeof(T), cudaMemcpyHostToDevice);
}

static cudaError_t download(float* target, const float4* image)
{
    return cudaMemcpy(target, image, pixelCount * sizeof(float4), cudaMemcpyDeviceToHost);
}

// Measures the GPU time between its construction and stop().
struct Timer
{
    cudaEvent_t begin, end;

    Timer()
    {
        cudaEventCreate(&begin);
        cudaEventCreate(&end);
        cudaDeviceSynchronize();
        cudaEventRecord(begin);
    }

    cudaError_t stop(float* milliseconds)
    {
        cudaEventRecord(end);
        const cudaError_t error = cudaEventSynchronize(end);
        cudaEventElapsedTime(milliseconds, begin, end);
        cudaEventDestroy(begin);
        cudaEventDestroy(end);
        return error;
    }
};

// ---------------- Temporal denoiser of OptiX

namespace optix
{
OptixDeviceContext context;
OptixDenoiser denoiser;
CUdeviceptr state, scratch, intensity;
size_t stateSize, scratchSize, internalPixelSize;
float4 *color, *albedo, *normal, *output, *previousOutput;
float2* flow;
void *previousInternal, *internal; // guide layers that the network passes to the next frame
} // namespace optix

static OptixImage2D describe(void* data, int pixelSize, OptixPixelFormat format)
{
    OptixImage2D image;
    image.data = (CUdeviceptr)data;
    image.width = width;
    image.height = height;
    image.rowStrideInBytes = width * pixelSize;
    image.pixelStrideInBytes = pixelSize;
    image.format = format;
    return image;
}

static OptixImage2D describe(float4* data)
{
    return describe(data, sizeof(float4), OPTIX_PIXEL_FORMAT_FLOAT4);
}

API int ox_init(int w, int h)
{
    using namespace optix;
    setSize(w, h);
    CHECK(cudaFree(0)); // creates the CUDA context
    CHECK(optixInit());
    OptixDeviceContextOptions contextOptions = {};
    CHECK(optixDeviceContextCreate(0, &contextOptions, &context));

    OptixDenoiserOptions options = {};
    options.guideAlbedo = 1;
    options.guideNormal = 1;
    CHECK(optixDenoiserCreate(context, OPTIX_DENOISER_MODEL_KIND_TEMPORAL, &options, &denoiser));

    OptixDenoiserSizes sizes = {};
    CHECK(optixDenoiserComputeMemoryResources(denoiser, width, height, &sizes));
    stateSize = sizes.stateSizeInBytes;
    scratchSize = sizes.withoutOverlapScratchSizeInBytes;
    internalPixelSize = sizes.internalGuideLayerPixelSizeInBytes;
    CHECK(cudaMalloc((void**)&state, stateSize));
    CHECK(cudaMalloc((void**)&scratch, scratchSize));
    CHECK(cudaMalloc((void**)&intensity, sizeof(float)));

    for (float4** image : {&color, &albedo, &normal, &output, &previousOutput})
        CHECK(allocate(*image));
    CHECK(allocate(flow));
    if (internalPixelSize)
    {
        CHECK(cudaMalloc(&previousInternal, pixelCount * internalPixelSize));
        CHECK(cudaMalloc(&internal, pixelCount * internalPixelSize));
    }
    CHECK(optixDenoiserSetup(denoiser, 0, width, height, state, stateSize, scratch, scratchSize));
    return 0;
}

API int ox_run(
    const float* colorData,
    const float* albedoData,
    const float* normalData,
    const float* flowData,
    float* result,
    int isFirst,
    float* milliseconds
)
{
    using namespace optix;
    CHECK(upload(color, colorData));
    CHECK(upload(albedo, albedoData));
    CHECK(upload(normal, normalData));
    CHECK(upload(flow, flowData));
    if (isFirst)
        CHECK(clear(flow));

    OptixDenoiserGuideLayer guides = {};
    guides.albedo = describe(albedo);
    guides.normal = describe(normal);
    guides.flow = describe(flow, sizeof(float2), OPTIX_PIXEL_FORMAT_FLOAT2);
    OptixDenoiserLayer layer = {};
    layer.input = describe(color);
    layer.previousOutput = describe(isFirst ? color : previousOutput);
    layer.output = describe(output);

    Timer timer;
    CHECK(optixDenoiserComputeIntensity(denoiser, 0, &layer.input, intensity, scratch, scratchSize));
    OptixDenoiserParams parameters = {};
    parameters.hdrIntensity = intensity;
    parameters.temporalModeUsePreviousLayers = isFirst ? 0 : 1;
    if (internalPixelSize)
    {
        if (isFirst)
            CHECK(cudaMemset(previousInternal, 0, pixelCount * internalPixelSize));
        const auto format = OPTIX_PIXEL_FORMAT_INTERNAL_GUIDE_LAYER;
        guides.previousOutputInternalGuideLayer = describe(previousInternal, (int)internalPixelSize, format);
        guides.outputInternalGuideLayer = describe(internal, (int)internalPixelSize, format);
    }
    CHECK(optixDenoiserInvoke(
        denoiser, 0, &parameters, state, stateSize, &guides, &layer, 1, 0, 0, scratch, scratchSize
    ));
    CHECK(timer.stop(milliseconds));

    CHECK(download(result, output));
    std::swap(output, previousOutput);
    std::swap(internal, previousInternal);
    return 0;
}

// ---------------- SVGF: port of SVGFPass in Falcor 8.0 with its default parameters

constexpr int kFilterIterations = 4;
constexpr int kFeedbackIteration = 1; // its result is the color history of the next frame
constexpr float kPhiColor = 10.f;
constexpr float kPhiNormal = 128.f;
constexpr float kAlpha = .05f;
constexpr float kAlphaMoments = .2f;
constexpr float kMaxHistory = 32.f;

#define DEVICE __device__ __forceinline__

DEVICE float3 xyz(float4 a)
{
    return make_float3(a.x, a.y, a.z);
}

DEVICE float luminance(float3 color)
{
    return color.x * .2126f + color.y * .7152f + color.z * .0722f;
}

DEVICE float4 operator*(float s, float4 a)
{
    return make_float4(s * a.x, s * a.y, s * a.z, s * a.w);
}

DEVICE float4 operator+(float4 a, float4 b)
{
    return make_float4(a.x + b.x, a.y + b.y, a.z + b.z, a.w + b.w);
}

DEVICE float2 operator*(float s, float2 a)
{
    return make_float2(s * a.x, s * a.y);
}

DEVICE float2 operator+(float2 a, float2 b)
{
    return make_float2(a.x + b.x, a.y + b.y);
}

DEVICE float2 octahedronWrap(float2 v)
{
    return make_float2(
        (1 - fabsf(v.y)) * (v.x >= 0 ? 1.f : -1.f),
        (1 - fabsf(v.x)) * (v.y >= 0 ? 1.f : -1.f)
    );
}

DEVICE float2 encodeNormal(float3 n)
{
    const float s = 1 / (fabsf(n.x) + fabsf(n.y) + fabsf(n.z));
    const float2 p = make_float2(n.x * s, n.y * s);
    return n.z < 0 ? octahedronWrap(p) : p;
}

DEVICE float3 decodeNormal(float a, float b)
{
    float3 n = make_float3(a, b, 1 - fabsf(a) - fabsf(b));
    if (n.z < 0)
    {
        const float2 wrapped = octahedronWrap(make_float2(n.x, n.y));
        n.x = wrapped.x;
        n.y = wrapped.y;
    }
    const float s = 1 / sqrtf(n.x * n.x + n.y * n.y + n.z * n.z);
    return make_float3(n.x * s, n.y * s, n.z * s);
}

struct Buffers
{
    int width, height;
    float4 *color, *albedo, *emission, *normal;
    float2 *depth, *motion, *fwidth;
    float4 *geometry, *previousGeometry; // depth, its derivative, and encoded normal
    float4 *illumination;                // color divided by albedo, and variance
    float4 *history;                     // filtered illumination of the previous frame
    float2 *moments, *previousMoments;
    float *length, *previousLength; // number of accumulated frames
    float4* output;
};

static Buffers buffers;
static float4* filtered[2];

DEVICE bool isInside(const Buffers& b, int x, int y)
{
    return x >= 0 && y >= 0 && x < b.width && y < b.height;
}

DEVICE float3 normalOf(float4 geometry)
{
    return decodeNormal(geometry.z, geometry.w);
}

// As for a texture, reads outside of the image return zero.
template<class T>
DEVICE T load(const Buffers& b, const T* image, int x, int y)
{
    if (!isInside(b, x, y))
        return T{};
    return image[(size_t)y * b.width + x];
}

// Edge-stopping function for depth, normal and luminance.
DEVICE float edgeWeight(
    float4 center,
    float4 neighbor,
    float3 centerNormal,
    float phiDepth,
    float centerLuminance,
    float neighborLuminance,
    float phiLuminance
)
{
    const float3 n = centerNormal, m = normalOf(neighbor);
    const float cosine = fminf(fmaxf(n.x * m.x + n.y * m.y + n.z * m.z, 0.f), 1.f);
    const float normalWeight = powf(cosine, kPhiNormal);
    const float depth = phiDepth == 0 ? 0 : fabsf(center.x - neighbor.x) / phiDepth;
    const float luminance = fabsf(centerLuminance - neighborLuminance) / phiLuminance;
    return expf(-fmaxf(luminance, 0.f) - fmaxf(depth, 0.f)) * normalWeight;
}

// Index of the pixel (x, y) of the current thread; threads outside of the image return.
#define GET_PIXEL                                                    \
    const int x = blockIdx.x * blockDim.x + threadIdx.x;             \
    const int y = blockIdx.y * blockDim.y + threadIdx.y;             \
    if (x >= b.width || y >= b.height)                               \
        return;                                                      \
    const size_t i = (size_t)y * b.width + x;

__global__ void packGeometry(Buffers b)
{
    GET_PIXEL
    const float2 normal = encodeNormal(xyz(b.normal[i]));
    b.geometry[i] = make_float4(b.depth[i].x, b.depth[i].y, normal.x, normal.y);
}

DEVICE float3 demodulate(float3 color, float3 emission, float3 albedo)
{
    const float3 result = make_float3(
        (color.x - emission.x) / fmaxf(albedo.x, .001f),
        (color.y - emission.y) / fmaxf(albedo.y, .001f),
        (color.z - emission.z) / fmaxf(albedo.z, .001f)
    );
    const bool isInvalid = isnan(result.x) || isnan(result.y) || isnan(result.z);
    return isInvalid ? make_float3(0, 0, 0) : result;
}

// Whether a pixel of the previous frame shows the same surface.
DEVICE bool isConsistent(const Buffers& b, int x, int y, float4 current, float4 previous, float normalFwidth)
{
    if (x < 1 || y < 1 || x > b.width - 1 || y > b.height - 1)
        return false;
    if (fabsf(previous.x - current.x) / (current.y + 1e-2f) > 10)
        return false;
    const float3 n = normalOf(current), m = normalOf(previous);
    const float dx = n.x - m.x, dy = n.y - m.y, dz = n.z - m.z;
    return !(sqrtf(dx * dx + dy * dy + dz * dz) / (normalFwidth + 1e-2f) > 16);
}

struct History
{
    float4 illumination;
    float2 moments;
    float length;
    bool isValid;
};

DEVICE History loadHistory(const Buffers& b, int x, int y, size_t i)
{
    const float4 current = b.geometry[i];
    const float normalFwidth = b.fwidth[i].y;
    const float motionX = b.motion[i].x * b.width, motionY = b.motion[i].y * b.height;
    const float previousX = x + motionX, previousY = y + motionY;
    const int nearestX = (int)(x + motionX + .5f), nearestY = (int)(y + motionY + .5f);
    History history = {};

    // Bilinear interpolation between the consistent pixels
    const float fx = previousX - floorf(previousX), fy = previousY - floorf(previousY);
    const float bilinear[4] = {(1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy};
    float weight = 0;
    for (int k = 0; k < 4; k++)
    {
        const int px = (int)previousX + (k & 1), py = (int)previousY + (k >> 1);
        const float4 previous = load(b, b.previousGeometry, px, py);
        if (!isConsistent(b, nearestX, nearestY, current, previous, normalFwidth))
            continue;
        history.illumination = history.illumination + bilinear[k] * load(b, b.history, px, py);
        history.moments = history.moments + bilinear[k] * load(b, b.previousMoments, px, py);
        weight += bilinear[k];
    }
    history.isValid = weight >= .01f;

    // Otherwise, mean of the consistent pixels in a window of 3 x 3 pixels
    if (!history.isValid)
    {
        history = {};
        weight = 0;
        for (int dy = -1; dy <= 1; dy++)
        {
            for (int dx = -1; dx <= 1; dx++)
            {
                const int px = nearestX + dx, py = nearestY + dy;
                const float4 previous = load(b, b.previousGeometry, px, py);
                if (!isConsistent(b, nearestX, nearestY, current, previous, normalFwidth))
                    continue;
                history.illumination = history.illumination + load(b, b.history, px, py);
                history.moments = history.moments + load(b, b.previousMoments, px, py);
                weight += 1;
            }
        }
        history.isValid = weight > 0;
    }
    if (!history.isValid)
        return {};
    history.illumination = (1 / weight) * history.illumination;
    history.moments = (1 / weight) * history.moments;
    history.length = load(b, b.previousLength, nearestX, nearestY);
    return history;
}

// Blends the new frame with the reprojected history.
__global__ void accumulate(Buffers b)
{
    GET_PIXEL
    const float3 current = demodulate(xyz(b.color[i]), xyz(b.emission[i]), xyz(b.albedo[i]));
    const History history = loadHistory(b, x, y, i);
    const float length = fminf(kMaxHistory, history.isValid ? history.length + 1 : 1);
    const float alpha = history.isValid ? fmaxf(kAlpha, 1 / length) : 1;
    const float alphaMoments = history.isValid ? fmaxf(kAlphaMoments, 1 / length) : 1;

    const float l = luminance(current);
    const float2 old = history.moments;
    const float2 moments = make_float2(old.x + (l - old.x) * alphaMoments, old.y + (l * l - old.y) * alphaMoments);
    const float4 past = history.illumination;
    b.illumination[i] = make_float4(
        past.x + (current.x - past.x) * alpha,
        past.y + (current.y - past.y) * alpha,
        past.z + (current.z - past.z) * alpha,
        fmaxf(0.f, moments.y - moments.x * moments.x)
    );
    b.moments[i] = moments;
    b.length[i] = length;
}

// Estimates the variance from the neighborhood where the history is short.
__global__ void estimateVariance(Buffers b, float4* output)
{
    GET_PIXEL
    const float4 center = b.geometry[i];
    const float length = b.length[i];
    if (!(length < 4) || center.x < 0)
    {
        output[i] = b.illumination[i];
        return;
    }
    const float3 normal = normalOf(center);
    const float centerLuminance = luminance(xyz(b.illumination[i]));
    const float phiDepth = fmaxf(center.y, 1e-8f) * 3;
    float weightSum = 0;
    float3 sum = {};
    float2 moments = {};
    for (int dy = -3; dy <= 3; dy++)
    {
        for (int dx = -3; dx <= 3; dx++)
        {
            if (!isInside(b, x + dx, y + dy))
                continue;
            const size_t j = (size_t)(y + dy) * b.width + x + dx;
            const float4 color = b.illumination[j];
            const float distance = sqrtf((float)(dx * dx + dy * dy));
            const float weight = edgeWeight(
                center, b.geometry[j], normal, phiDepth * distance, centerLuminance, luminance(xyz(color)), kPhiColor
            );
            weightSum += weight;
            sum.x += color.x * weight;
            sum.y += color.y * weight;
            sum.z += color.z * weight;
            moments = moments + weight * b.moments[j];
        }
    }
    weightSum = fmaxf(weightSum, 1e-6f);
    moments = (1 / weightSum) * moments;
    const float variance = (moments.y - moments.x * moments.x) * 4 / length;
    output[i] = make_float4(sum.x / weightSum, sum.y / weightSum, sum.z / weightSum, variance);
}

DEVICE float blurredVariance(const Buffers& b, const float4* image, int x, int y)
{
    float sum = 0;
    for (int dy = -1; dy <= 1; dy++)
    {
        for (int dx = -1; dx <= 1; dx++)
        {
            const float weight = dx && dy ? 1 / 16.f : dx || dy ? 1 / 8.f : 1 / 4.f;
            sum += load(b, image, x + dx, y + dy).w * weight;
        }
    }
    return sum;
}

// One iteration of the edge-avoiding wavelet filter.
__global__ void filterImage(Buffers b, const float4* input, float4* output, int step)
{
    GET_PIXEL
    const float kernel[3] = {1, 2 / 3.f, 1 / 6.f};
    const float4 center = b.geometry[i];
    if (center.x < 0)
    {
        output[i] = input[i];
        return;
    }
    const float3 normal = normalOf(center);
    const float centerLuminance = luminance(xyz(input[i]));
    const float phiLuminance = kPhiColor * sqrtf(fmaxf(0.f, 1e-10f + blurredVariance(b, input, x, y)));
    const float phiDepth = fmaxf(center.y, 1e-8f) * step;
    float weightSum = 1;
    float4 sum = input[i];
    for (int dy = -2; dy <= 2; dy++)
    {
        for (int dx = -2; dx <= 2; dx++)
        {
            const int px = x + dx * step, py = y + dy * step;
            if ((!dx && !dy) || !isInside(b, px, py))
                continue;
            const size_t j = (size_t)py * b.width + px;
            const float4 color = input[j];
            const float distance = sqrtf((float)(dx * dx + dy * dy));
            const float edge = edgeWeight(
                center, b.geometry[j], normal, phiDepth * distance, centerLuminance, luminance(xyz(color)), phiLuminance
            );
            const float weight = edge * kernel[abs(dx)] * kernel[abs(dy)];
            weightSum += weight;
            sum.x += weight * color.x;
            sum.y += weight * color.y;
            sum.z += weight * color.z;
            sum.w += weight * weight * color.w;
        }
    }
    const float s = weightSum;
    output[i] = make_float4(sum.x / s, sum.y / s, sum.z / s, sum.w / (s * s));
}

__global__ void modulate(Buffers b, const float4* illumination)
{
    GET_PIXEL
    const float4 albedo = b.albedo[i], emission = b.emission[i], light = illumination[i];
    b.output[i] = make_float4(
        albedo.x * light.x + emission.x, albedo.y * light.y + emission.y, albedo.z * light.z + emission.z, 1
    );
}

API int sv_init(int w, int h)
{
    setSize(w, h);
    Buffers& b = buffers;
    b.width = w;
    b.height = h;
    for (float4** image : {&b.color, &b.albedo, &b.emission, &b.normal, &b.geometry, &b.previousGeometry})
        CHECK(allocate(*image));
    for (float4** image : {&b.illumination, &b.history, &b.output, &filtered[0], &filtered[1]})
        CHECK(allocate(*image));
    for (float2** image : {&b.depth, &b.motion, &b.fwidth, &b.moments, &b.previousMoments})
        CHECK(allocate(*image));
    for (float** image : {&b.length, &b.previousLength})
        CHECK(allocate(*image));
    return 0;
}

API int sv_run(
    const float* color,
    const float* albedo,
    const float* emission,
    const float* normal,
    const float* depth,
    const float* motion,
    const float* fwidth,
    float* result,
    int isFirst,
    float* milliseconds
)
{
    Buffers& b = buffers;
    CHECK(upload(b.color, color));
    CHECK(upload(b.albedo, albedo));
    CHECK(upload(b.emission, emission));
    CHECK(upload(b.normal, normal));
    CHECK(upload(b.depth, depth));
    CHECK(upload(b.motion, motion));
    CHECK(upload(b.fwidth, fwidth));
    if (isFirst)
    {
        CHECK(clear(b.previousGeometry));
        CHECK(clear(b.history));
        CHECK(clear(b.previousMoments));
        CHECK(clear(b.previousLength));
    }

    Timer timer;
    const dim3 block(8, 8), grid((width + 7) / 8, (height + 7) / 8);
    packGeometry<<<grid, block>>>(b);
    accumulate<<<grid, block>>>(b);
    estimateVariance<<<grid, block>>>(b, filtered[0]);
    for (int k = 0; k < kFilterIterations; k++)
    {
        filterImage<<<grid, block>>>(b, filtered[0], filtered[1], 1 << k);
        if (k == kFeedbackIteration)
            CHECK(cudaMemcpyAsync(b.history, filtered[1], pixelCount * sizeof(float4), cudaMemcpyDeviceToDevice));
        std::swap(filtered[0], filtered[1]);
    }
    modulate<<<grid, block>>>(b, filtered[0]);
    CHECK(timer.stop(milliseconds));
    CHECK(cudaGetLastError());

    CHECK(download(result, b.output));
    std::swap(b.moments, b.previousMoments);
    std::swap(b.length, b.previousLength);
    std::swap(b.geometry, b.previousGeometry);
    return 0;
}
