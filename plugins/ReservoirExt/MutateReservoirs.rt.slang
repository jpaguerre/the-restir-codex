// Markov chain mutations of the samples after temporal reuse [Sawhney et al. 2024, Algorithm 3], for a pinhole
// camera. Reimplementation from the publication: the second vertex moves, and all others stay fixed (Section 4.3).
#include "Utils/Math/MathConstants.slangh"
#include "Scene/SceneDefines.slangh"
#include "RaytracingCommon.slang"
import Utils.Color.ColorHelpers;
import Utils.Math.MathHelpers;
import Rendering.Lights.EmissiveLightSamplerHelpers;
import Rendering.Lights.EmissiveLightSamplerInterface;
import LoadShadingData;
import PathTracer;
import ReconnectionData;
import Reservoir;
import Params;
import ShiftOptions;
import ShiftMapping;

// Range of the perturbation of the random numbers, as proposed by Kelemen et al.
static const float kMinStep = 1.f / 1024.f;
static const float kMaxStep = 1.f / 64.f;

/// Contribution of a path, as a density over the first direction and over what follows it.
struct Contribution
{
    float value;     // luminance; 0 if the path is invalid
    float3 radiance;
    float pdf;       // density of the BSDF for the direction at the first vertex
    float side;      // side of the third vertex, 0 if unknown

    bool isValid()
    {
        return value > 0.f && pdf > 0.f;
    }
};

struct MutateReservoirs
{
    PathTracerParams params;
    uint mutationCount;
    Texture2D<PackedHitInfo> vbuffer;
    RWStructuredBuffer<PathReservoir> reservoirs;
    RWStructuredBuffer<ReconnectionData> reconnectionData;

    float3 getPosition(const HitInfo hit, const float3 origin)
    {
        return loadShadingData(hit, origin, float3(0.f, 0.f, 1.f)).posW; // independent of the direction
    }

    /// Density of light sampling at a surface point for a hit on an emitter.
    float getLightPdf(const float3 position, const float3 normal, const HitInfo hit, const ShadingData light)
    {
        if (hit.getType() != HitType::Triangle)
            return 0.f;
        const TriangleHit triangle = hit.getTriangleHit();
        TriangleLightHit lightHit;
        lightHit.triangleIndex = gScene.lightCollection.getTriangleIndex(triangle.instanceID, triangle.primitiveIndex);
        lightHit.posW = light.posW;
        lightHit.normalW = light.getOrientedFaceNormal();
        const float selection = gPathTracer.getEmissiveSelectionProbability();
        return selection * gPathTracer.emissiveSampler.evalPdf(position, normal, true, lightHit);
    }

    float3 getEmission(const HitInfo hit, const ShadingData sd)
    {
        const uint hints = getMaterialInstanceHints(hit, false);
        let mi = gScene.materials.getMaterialInstance(sd, ExplicitLodTextureSampler(0), hints);
        return mi.getProperties(sd).emission;
    }

    void updateEnvironmentLight(inout ReconnectionData path)
    {
        const float3 w = asfloat(path.secondHit.data.yzw);
        path.irradiance = gPathTracer.envMapSampler.eval(w);
        const float selection = gPathTracer.getEnvMapSelectionProbability();
        path.lightPdf = selection * gPathTracer.envMapSampler.evalPdf(w);
    }

    /// Recomputes the light of a path whose second vertex is an emitter.
    void updateEmitter(inout ReconnectionData path, const PathState primary, const ShadingData light)
    {
        const ShadingData first = loadShadingData(primary.hit, primary.origin, primary.dir);
        const float3 v = light.posW - first.posW;
        const float squared = dot(v, v);
        const float area = getLightPdf(first.posW, first.faceN, path.secondHit, light);
        path.irradiance = getEmission(path.secondHit, light);
        path.lightPdf = area * abs(dot(light.faceN, v)) / (squared * sqrt(squared));
    }

    /// Recomputes the scattering at the third vertex. Returns false if the path is invalid.
    bool updateThirdVertex(
        inout ReconnectionData path,
        SampleGenerator sg,
        ShadingData third,
        inout float side,
        inout float measure
    )
    {
        const float currentSide = third.frontFacing ? 1.f : -1.f;
        if (side == 0.f)
            side = currentSide;
        if (currentSide != side)
            return false;

        const uint hints = getMaterialInstanceHints(path.thirdHit, false);
        let mi = gScene.materials.getMaterialInstance(third, ExplicitLodTextureSampler(0), hints);
        third.mtl.setLobeMask(0xF);
        const float totalPdf = mi.evalPdf(third, path.thirdWo, true);
        const bool isLast = path.pathLength == 4;
        if (isLast && path.lightIsNEE)
        {
            const float mis = PathTracer::evalMIS(1, path.lightPdf, 1, totalPdf);
            path.thirdWeight = mi.eval(third, path.thirdWo, sg) * mis;
            return true;
        }
        third.mtl.setLobeMask(1 << path.thirdBSDFComponentType);
        const float pdf = mi.evalPdf(third, path.thirdWo, true);
        if (!(pdf > 0.f))
            return false;
        const float mis = isLast ? PathTracer::evalMIS(1, totalPdf, 1, path.lightPdf) : 1.f;
        path.thirdWeight = mi.eval(third, path.thirdWo, sg) / pdf * mis;
        measure *= pdf;
        return true;
    }

    /// Recomputes the segment after the second vertex. Returns false if the path is invalid.
    bool updateSecondSegment(
        inout ReconnectionData path,
        const PathState primary,
        const ShadingData second,
        const bool testVisibility,
        inout float side,
        inout float measure
    )
    {
        const float3 origin = second.computeRayOrigin();
        const bool endsAtEnvironment = path.pathLength == 3 && path.lightIsDistant;
        ShadingData third = {};
        float tMax = kRayTMax;
        if (!endsAtEnvironment)
        {
            const float3 v = getPosition(path.thirdHit, origin) - origin;
            const float squared = dot(v, v);
            path.secondWo = v / sqrt(squared);
            third = loadShadingData(path.thirdHit, origin, path.secondWo);
            measure *= abs(dot(third.faceN, path.secondWo)) / squared;
            tMax = sqrt(squared) * 0.999f;
        }
        if (dot(second.getOrientedFaceNormal(), path.secondWo) <= 0.f)
            return false; // reflection only
        if (testVisibility && !gPathTracer.traceVisibilityRay(Ray(origin, path.secondWo, 0.f, tMax)))
            return false;
        if (path.pathLength > 3)
            return updateThirdVertex(path, primary.sg, third, side, measure);

        if (!endsAtEnvironment)
        {
            path.irradiance = getEmission(path.thirdHit, third);
            path.lightPdf = getLightPdf(second.posW, second.faceN, path.thirdHit, third);
        }
        if (path.lightIsNEE)
            measure *= path.lightPdf;
        return true;
    }

    /// Recomputes all quantities that depend on the second vertex, and evaluates the path.
    Contribution evaluate(
        inout ReconnectionData path,
        const PathState primary,
        const float3 origin,
        const bool testVisibility,
        const float side
    )
    {
        Contribution result = {};
        result.side = side;
        float measure = 1.f; // conversion to the density over positions and directions
        if (path.pathLength == 2 && path.lightIsDistant)
        {
            updateEnvironmentLight(path);
        }
        else
        {
            const float3 v = getPosition(path.secondHit, origin) - origin;
            const float squared = dot(v, v);
            const float3 w = v / sqrt(squared);
            const ShadingData second = loadShadingData(path.secondHit, origin, w);
            const float cosine = abs(dot(second.faceN, w));
            if (cosine < 1e-6f)
                return result;
            measure = squared / cosine;
            if (path.pathLength == 2)
                updateEmitter(path, primary, second);
            else if (!updateSecondSegment(path, primary, second, testVisibility, result.side, measure))
                return result;
        }
        PathState shifted = primary;
        float jacobian;
        result.radiance = pathReconnectionShift(path, shifted, jacobian);
        result.pdf = shifted.totalPdf;
        path.secondaryPathJacobian = jacobian;
        const float value = luminance(result.radiance) * jacobian * measure;
        result.value = value < 1e30f ? value : 0.f;
        return result;
    }

    /// Direction from the first to the second vertex.
    float3 getDirection(const ReconnectionData path, const float3 origin)
    {
        if (path.pathLength == 2 && path.lightIsDistant)
            return asfloat(path.secondHit.data.yzw);
        return normalize(getPosition(path.secondHit, origin) - origin);
    }

    float3 rotate(const float3 w, const float theta, const float phi)
    {
        const float3 t = perp_stark(w);
        const float3 b = cross(w, t);
        return normalize(cos(theta) * w + sin(theta) * (cos(phi) * t + sin(phi) * b));
    }

    /// Replaces the second vertex by the hit in a new direction. Returns false if there is no suitable hit.
    bool moveSecondVertex(inout ReconnectionData path, const PathState primary, const float3 origin, const float3 w)
    {
        const bool isEnvironment = path.pathLength == 2 && path.lightIsDistant;
        PathState ray = primary;
        ray.origin = origin;
        ray.dir = w;
        gPathTracer.nextHit(ray);
        if (ray.isHit() == isEnvironment)
            return false;
        if (isEnvironment)
        {
            path.secondHit.data.x = 0;
            path.secondHit.data.yzw = asuint(w);
        }
        else
        {
            path.secondHit = ray.hit;
        }
        return true;
    }

    void run(const uint2 pixel)
    {
        const uint idx = params.linearizePixel(pixel);
        PathReservoir reservoir = reservoirs[idx];
        ReconnectionData path = reconnectionData[idx];
        const float stored = luminance(reservoir.integrand);
        if (!(stored > 0.f) || !(reservoir.totalWeight > 0.f) || path.pathLength < 2 || path.transmissionEvent)
            return;

        SampleGenerator sg =
            SampleGenerator(pixel, 0x40000000u + kNumRenderPasses * (params.frameCount + params.seed));
        const float2 position = float2(pixel) + reservoir.subPixel;
        PathState primary = {};
        const uint pathSeed = asuint(sampleNext1D(sg));
        gPathTracer.generatePathWithParameters(primary, pathSeed, path.time, position, path.lensSample);
        gPathTracer.nextHit(primary);
        if (!primary.isHit())
            return;
        const ShadingData first = loadShadingData(primary.hit, primary.origin, primary.dir);
        const float3 origin = first.computeRayOrigin();
        const float3 normal = first.getOrientedFaceNormal();

        // A different recomputed value indicates an effect that is not handled above, for example absorption
        Contribution current = evaluate(path, primary, origin, false, 0.f);
        if (!current.isValid() || abs(luminance(current.radiance) - stored) > 0.02f * stored)
            return;

        bool isChanged = false;
        for (uint i = 0; i < mutationCount; i++)
        {
            const float2 u = sampleNext2D(sg);
            const float acceptance = sampleNext1D(sg);
            // To first order, an angle of step / sqrt(pdf) corresponds to the perturbation of the random numbers
            const float step = kMaxStep * exp(-log(kMaxStep / kMinStep) * u.x);
            const float theta = step / sqrt(current.pdf);
            if (theta >= M_PI)
                continue;
            const float3 w = rotate(getDirection(path, origin), theta, 2.f * M_PI * u.y);
            ReconnectionData proposedPath = path;
            if (dot(w, normal) <= 0.f || !moveSecondVertex(proposedPath, primary, origin, w))
                continue;
            const Contribution proposed = evaluate(proposedPath, primary, origin, true, current.side);
            if (!proposed.isValid())
                continue;
            // The transition densities are equal if the reverse step lies in the same range
            const float reverseStep = theta * sqrt(proposed.pdf);
            if (reverseStep < kMinStep || reverseStep > kMaxStep)
                continue;
            if (acceptance * current.value < proposed.value)
            {
                path = proposedPath;
                current = proposed;
                isChanged = true;
            }
        }
        if (!isChanged)
            return;
        reservoir.integrand = current.radiance; // the sum of the resampling weights remains the same (Eq. 17)
        reservoirs[idx] = reservoir;
        reconnectionData[idx] = path;
    }
};

cbuffer CB
{
    MutateReservoirs gMutateReservoirs;
}

[shader("raygeneration")]
void rayGen()
{
    gMutateReservoirs.run(DispatchRaysIndex().xy);
}
