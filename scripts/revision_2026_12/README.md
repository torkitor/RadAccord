# Revision-stage code (protocol `radaccord-revision-2026-12`)

All code of the revision protocol lives here (`protocol/revision_2026-12/REVISION_PROTOCOL.md`, Section 1.4). Nothing here is placed under `radaccord/`, and the evaluated checker files are never edited: every run verifies their SHA-256 against the revision freeze record.

| File | Role |
|---|---|
| `revision_harness.py` | Copy of `scripts/run_operational_benchmark.py` with only the changes allowed by Section 1.4. `revision_harness.diff` is the complete diff against the frozen harness. |
| `revision_harness.diff` | Unified diff of the revision harness against the frozen harness (published as Section 1.4 requires). |
| `preflight.py` | Checks run by every launcher before the first worker: frozen freeze record and private roots manifest, completed public freeze (tag and RFC 3161 tokens), evaluated checker files, environment inventories re-recorded against the freeze, and committed experiment code. |
| `selftest_revision_harness.py` | Self-test on synthetic inputs only (no study image): lossless storage of native outputs, one synthetic slot end to end, and the refusals of the harness. |
| `run_e0b.py` | E0b launcher (Section 5.1). |
| `analysis/e0b_gate.py` | E0b gate: comparison with the frozen ledgers and frozen private worker records, and checks of the stored native vectors. |
| `run_e6a.py` | E6a launcher (Section 11.1): `git archive` export of v1.2.0rc3 for E6a-0, this repository for E6a-1, MIRP 2.4.1 and 2.4.2. |
| `e6a_regression_launcher.py` | The `-I` launcher that runs the frozen `scripts/reproduce_mirp_nifti_regression.py` unchanged after checking where `radaccord` and `mirp` are imported from. |
| `analysis/e6a_compare.py` | E6a comparison with the stored 1.2.0rc3 records (T-E6.1). |

Each experiment's execution code and analysis script is committed before that experiment starts; its run record lists the commit and the SHA-256 of every file in this folder.

Run every script with `python -I -B -X utf8`. Launchers and analyses take the private roots manifest (`--roots`), which maps the protocol's symbolic roots to local folders and is bound by SHA-256 in the revision freeze record; it is never published.
