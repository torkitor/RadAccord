# Revision-stage results (protocol `radaccord-revision-2026-12`)

> **Revision-stage, post hoc relative to the original frozen evaluation.** These analyses were designed after peer review and after the frozen results were known. Each was prespecified in the revision protocol (`protocol/revision_2026-12/REVISION_PROTOCOL.md`; freeze record SHA-256 `e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be`, publicly timestamped on 2026-12-02 before any of these experiments ran) and is author-run.

Nothing in this folder replaces, re-scores or is pooled with the frozen results in `results/prospective_coverage/`, `results/prospective_timing/` and `results/prospective_aggregate.json` (protocol Section 0.3). Departures from the protocol are listed in `protocol/revision_2026-12/DEVIATIONS.md`.

The records here are public and path-free: study identifiers, hashes, states and derived values. Worker logs, full native feature vectors, regenerated images and manifests with absolute paths are kept privately (protocol Section 1.5 item 6) and are bound here by SHA-256.

## Contents

| Folder | Experiment | Protocol section |
|---|---|---|
| `E0b/` | Realised native feature vectors of the 144 frozen coverage slots, digest-gated against the frozen ledgers | 5.1 |
| `E6a/` | MIRP writer regression re-run: E6a-0 under the historical checker 1.2.0rc3 (environment gate) and E6a-1 under the evaluated checker 1.3.0rc1, MIRP 2.4.1 and 2.4.2 | 11.1 |
| `E1/` | Feature instability under unresolved states, first attempt. A host shutdown on 2026-12-03 interrupted it after 2,565 of 2,647 items; it was closed out (`run_record.json`) and is kept and reported, not analysed | 6 |
| `E1_technical_retry_1/` | E1 technical retry 1 (Section 1.5 item 2): byte-identical plan, code and configuration; all 2,647 items reached a final state. It reproduced every one of the 2,262 extractions completed in the first attempt (identical vector SHA-256). The host ran on battery during this attempt (recorded for every worker, Section 1.5 item 7); E1 has no AC-power requirement and no timing endpoint. Endpoints in `analysis/` | 6 |
| `E5/` | Standalone validation versus runtime interception, first attempt: 1,224 planned pairs (17 harness controllers × 72 slots; MIRP 576, PyRadiomics 648) and 72 standalone-validation units, all completed; the P0 gate reproduced 72/72 slots per engine. The host-wide process monitor (1,984 samples; E5-I07) recorded two Python processes outside E5 whose command line could not be read; the stricter reading counts them as revision processes, so the recorded host-wide peak is 7. `spv/` holds the standalone-validation records. Endpoints in `analysis/` | 10 |
| `E3/` | Faults produced by misuse of unmodified third-party libraries. Calibration (65 units on 5 phantoms) completed and was committed before any clinical unit ran. The clinical phase was interrupted by an operator shutdown of the host on 2026-12-05 at 20:36:18 UTC after 227 of 600 records (one unit started without a record); those records were committed before technical retry 1 (Section 1.5 item 2), which ran the 373 planned units without a record under identical code, inputs and configuration (`cases_retry_1.jsonl`, `technical_retry_1.json`). Final states: 539 completed, 48 not declarable, 13 not constructible. Endpoints in `tables/` | 8 |

Every experiment folder holds `preflight.json` (checks made before the first worker), `run_record.json` (code commit and file hashes, inputs, environments, execution times) and the analysis outputs listed in its protocol section.
