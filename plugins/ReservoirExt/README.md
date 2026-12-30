# ReservoirExt

Falcor 8.0 render pass with our reimplementations of six methods. It is a modified copy of the `ReservoirSplatting` pass of
[Reservoir Splatting](https://github.com/Jebbly/Reservoir-Splatting) (Liu et al. 2025), and each method changes one component of its
backward-projection ("Gather") configuration. The copyright notices and the [licence](LICENSE.md) of the original code apply.

| Method | Options, in addition to `temporalReuse='GatherOnly', gatherOption='Clamped'` | Main shader |
|---|---|---|
| MCMC mutations | `mutations=1` | `MutateReservoirs.rt.slang` |
| Histogram stratification | `neighborSelection=2` | `GuidedSpatialResampling.rt.slang` |
| ReSTIR PG | `pathGuiding=True` | `Guiding.slang`, `SplatGuiding.rt.slang`, `FitGuiding.cs.slang` |
| Stochastic pairwise MIS | `stochasticPairwise=True` | `StochasticSpatialResampling.rt.slang` |
| Compatibility-guided selection | `neighborSelection=1, poolSize=32, neighborCount=1` | `GuidedSpatialResampling.rt.slang` |
| ReSTCV | `neighborSelection=3, neighborCount=3, gatherRadius=20.0` | `GuidedSpatialResampling.rt.slang` |

Without any of these options the pass is identical in function to the original (`EXT0` in `tools/run.py`), which serves as a check.
`python tools/setup.py` copies this folder into `methods/Reservoir-Splatting/Source/RenderPasses`.
