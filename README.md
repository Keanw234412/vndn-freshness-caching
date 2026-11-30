# Freshness-Bounded Caching for Vehicular NDN (ndnSIM)

Code, patches, raw data and analysis scripts for the paper
*Stale Cache Hits in Vehicular Named Data Networking: Freshness-Bounded Caching and a Freshness-Aware Evaluation in ndnSIM*.

In NFD, the FreshnessPeriod of a Data packet restarts at every node that caches it, so a copy whose
information has already expired can keep answering `MustBeFresh` Interests. In dense vehicular scenarios
this made up to 22.8% of successful requests receive stale data. Freshness-bounded caching limits each
cached copy's freshness to the remaining validity of the observation (no packet-format change); in our
paired evaluation it removes practically all stale deliveries.

## Layout

| Path | Contents |
|---|---|
| `experiments/src/vndn/` | ndnSIM scenario (`vndn.cc`) and the defer/suppress forwarding strategy |
| `experiments/patches/` | ndn-cxx/NFD build fixes and `nfd-freshness-bounded-caching.patch` (enabled with `--freshBound=1`; `0` = stock NFD behaviour) |
| `experiments/mobility/gen_mobility.py` | SUMO grid mobility generator (traces are not committed; regenerate them, ~107 MB) |
| `experiments/run_batch.py` | batch runner for all experiments (E0–E5) |
| `experiments/data/` | merged CSVs per experiment and per-run raw CSVs (`raw/`) |
| `experiments/analyze*.py`, `tables*.md`, `tests_holm.csv`, `plots/` | statistics (paired t, 95% CI, Holm) and tables/plots |
| `paper_src/` | scripts that compute every number in the paper from the CSVs (`analyze.py` → `results.json`) and build the docx (`content.py`, `build.py`) |
| `video/render_video.py` | renders the explanatory simulation video |

## Reproducing

Full build and run instructions (Ubuntu 24.04, ndnSIM 2.9, SUMO 1.18) are in
[`experiments/README.md`](experiments/README.md). Those instructions were written for the original working
directory `~/vndn-research/output/experiments/`; replace that prefix with the `experiments/` folder of this
repository. Building the paper also needs the official IEEE conference template
(`IEEE_conference_template_A4.docx`, available from IEEE), which is not redistributed here.

Typical E5 run:

```bash
python3 experiments/run_batch.py fresh --seeds 10 --duration 120
python3 paper_src/analyze.py experiments/data paper_src
```

## License

Code and patches: GPL-3.0 (see `LICENSE`), matching ndnSIM/NFD.
Data (`experiments/data/`): CC BY 4.0.
