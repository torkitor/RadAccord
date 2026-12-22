# Programs of the tie experiments

The protocol is [`protocol/ties_2026-12/PROTOCOL.md`](../../protocol/ties_2026-12/PROTOCOL.md). Every program explains its arguments in its first lines.

| Step | Program | Environment |
|---|---|---|
| 1. Unpack the zone masks of the prostate scans | `decode_masks.py` | analysis, with pydicom |
| 2. Run experiments A and B | `launch.py <config> <stage>`, which starts `worker_pyradiomics.py` and `worker_mirp.py` once per job; stages `prostate_pyradiomics`, `prostate_mirp`, `sources_pyradiomics` and `sources_mirp` | Python 3.10 with PyRadiomics; Python 3.13 with MIRP |
| 3. Compare the row order of dcm2niix | `check_converter.py` | analysis |
| 4. Run experiment C | `prepare_labels.py`, then `run_libraries.sh`, which starts `worker_libraries.py` | Linux, one environment per library version |
| 5. Run experiment D | `survey.py` | analysis, with pandas and pyarrow |
| 6. Write the public records and the results of A to C | `collect.py`, then `analyze.py` | analysis |

`admissible.py` holds the reference for the resampled masks, `sources.py` reads the images, and `../../tools/plan_spacing.py` finds the ties.

The configuration of `launch.py` is a JSON file with the keys `pyradiomics_python`, `mirp_python`, `prostate`, `primary`, `remaining`, `run`, `processes` and, for a repeat, `repeat`. It holds local folders and is not published.

`python -m pytest scripts/ties_2026_12` runs the tests on invented data in about one minute.
