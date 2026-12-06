"""E2 analysis: coverage extension (REVISION_PROTOCOL.md Sections 7, 12 and 13; Appendix B.2 and B.4).

Runs in ENV_TOOLS once every E2 arm has finished or been closed (Section 4, step 11). The readings that fix what
Sections 7, 12 and 13 leave open are ANALYSIS_READINGS (E2-AN01 to E2-AN08), recorded before execution as a
pre-execution amendment (Section 14): the analysis refuses to run unless the committed and pushed DEVIATIONS.md holds
that entry (e2_plans.amendment_recorded: the SHA-256 of the canonical JSON of the list and every reading verbatim) and
the E2 section of the committed and pushed CLARIFICATIONS.md holds the SHA-256, both in commits whose committer time
(read-only git log) is earlier than the first E2 worker start. --print-amendment prints that entry and
--print-clarification the block for the E2 section. Inputs, each verified before use (a failed integrity check stops
the analysis before anything is written):
  * the plan sets of e2_plans.py (E2a, E2b, E2c, E2c_full, E2d, E2e_hippocampus, E2e_prostate):
    results/revision_2026_12/<arm>/plans/<set>_plan_index.json, its not-planned record and every plan and
    freeze it lists, each equal to the SHA-256 the index records; the frozen plan functions (e2_plans.load_harness:
    validate_plan and planned_slots of scripts/run_operational_benchmark.py) recompute the planned slots here. The
    generator SHA-256 of each index is reported next to the current e2_plans.py (the code check below decides). A plan
    set without an index is reported with its protocol denominator as not executed, for the reason given with
    --not-executed SET=REASON (required for such a set, refused for a set with an index), with the outcome of its
    preparation record where one exists;
  * the harness runs at the output folders named by the index (results/revision_2026_12/<arm>/<plan_id>/) and, for
    a technical retry of the launcher, at results/revision_2026_12/<arm>/<set>_technical_retry_<n>/<plan_id>/ (vectors
    under REVPRIV/<set>/technical_retry_<n>/vectors/<plan_id>/), each verified in the same way: run_metadata.json
    bound to the plan, the freeze and the harness of the index and to the run settings of the index (ROI label, memory
    cap, vector retention, timeout); planned_slots.json equal to the frozen planned slots; attempt starts and ledger
    records that each match one planned slot once (a record needs a start), read like run_e2.read_jsonl but more
    strictly: a final line cut short (no newline, or a NUL-filled tail) is reported (truncated_final_line) and not
    used, so its slot is started_without_record, and an unreadable line before the final one stops the analysis;
    completed records with the checker source hashes and engine version of the freeze (the checks of the frozen
    aggregator, scripts/build_prospective_plans.py). A slot takes the ledger row of the first attempt where one
    exists, otherwise that of the earliest technical retry that has one, labelled with its attempt. The run records of
    run_e2.py (<arm>/<set>_run/run_record.json; <arm>/<set>_technical_retry_<n>/run/run_record.json), written after
    every controller of the attempt ended or by its close-out, confirm that a run without summary.json was
    interrupted; an attempt whose run record is interrupted or was written by close-out gives its slots the label
    run_interrupted. Their final-state tallies use the frozen aggregator's terms used here, and any disagreement is
    listed and footnoted in the table concerned. A first-attempt launcher folder without its run record means the
    launcher may still run: the analysis refuses unless every created plan of the set is named with --interrupted-run,
    which is also the only way to analyse a run without summary.json in a set without a launcher record (a technical
    retry needs its run record). A set with an index and no attempt stops the analysis before the cut-off of the
    revision freeze; after it, the set is 'pre-specified, not executed (time)';
  * the native vectors kept for E2a, E2b and E2c (REVPRIV/<set>/vectors/<plan_id>/NNNNN.json): file SHA-256 equal
    to the ledger, identity equal to the slot, and both arms' digests, recomputed here with the frozen
    radaccord.evidence.feature_digest, equal to the ledger digests. E2d and E2e keep digests only; none of their
    feature values is read (Section 7.5);
  * E0b ("from E0", Section 5.1): gate.json equal to the committed record (144/144 reproduced), its ledgers, and
    the vectors of the slots the gate marks as usable spread units;
  * the frozen crop receipt (10-mm crop boxes) and the E2c public prepared receipt (30- and 60-mm boxes), bound by
    SHA-256, for the analytic grid offsets;
  * the E2-P predictions, results/revision_2026_12/E2P/predictions.json (schema below). They are scored only if
    read-only git commands (without optional index locks) show that the analysed content was committed before the
    first E2 worker started and is unchanged since (versions replaced before that commit are listed), and every run
    metadata and run record of the launcher records its SHA-256; otherwise T-E2.5 reads 'not evaluable: predictions
    not shown prospective';
  * Section 1.4: this file and e2_plans.py must equal their HEAD blobs and the SHA-256 that every passed E2 preflight
    or run record binds (radaccord-revision-preflight-1 and radaccord-revision-run-record-1 records under the E2 result
    folders, also when embedded in a preparation record), at least one passed record must list each, and the ENV_TOOLS
    inventory must equal the revision freeze; otherwise the analysis refuses unless --deviation names a committed
    DEVIATIONS.md entry (e2_plans.cited_deviation) dated after those records that names E2 and lists the observed
    SHA-256 of both files and those the records bind. The E2 file SHA-256 values of every E2 record are compared with
    the current E2 files through e2_plans.e2_freeze_state and reported (no refusal).
Other folders in the arm result folders are listed and not analysed; JSON files under the E2 result folders that
cannot be parsed are listed (files_not_parsed).

Slots and states (Section 1.5 item 1), in the terms of the frozen aggregator. Every intention-to-evaluate slot of a
planned set keeps one final state: completed; failed, with its reason code, for every recorded ledger row that did not
complete (memory_cap, worker_incomplete and worker_record_unavailable included; reason_code_missing for a row without a
code); timeout (worker_timeout); started_without_record (attempt_start_without_ledger_row); unstarted (not_started; the
stop reason of an interrupted run; run_not_started for a created plan whose run never started; not_executed_time for a
set not started by the cut-off); not_attempted or not_constructible (from the not-planned record: memory rule, source
eligibility, label eligibility, preparation failure). Completion is counted against the intention-to-evaluate
denominator; exact preservation among completed pairs. Each group carries the fields of the frozen aggregate group
record (selected, source-eligible, prepared, native-planned, attempted, recorded, completed, preserved, failed,
started-without-record and unstarted slots, source or preparation outcomes, relationship and checkpoint outcomes,
reported coverage and reuse obligations), counted as the frozen aggregator counts them, with the checkpoints lacking
each obligation field counted as "field absent". Nothing is pooled across arms, collections, extents or labels
(Section 7).

Endpoints:
  * E2a (T-E2.1): exact equality of every feature, crop (E0b slot of the same source, engine and workflow) versus
    full volume, in each completed slot: PyRadiomics' 107 values, MIRP's feature columns (Section 1.5 item 8
    prefixes). Equality is bitwise on the stored values: same feature names, same value type (a 0-d array keeps its
    dtype and shape), float64 bit patterns equal (so -0.0 differs from 0.0), NaN at the same positions. Both arms
    are compared (observed B and direct A); a slot is equal only if both are. Every non-equal feature is listed with
    its arm, family, kind (compared in this order: type, NaN position, signed zero, value), |difference|, relative
    difference and |difference| / IQR of its E0b identity group. Also completion, preservation, full-volume states and
    their paired agreement with the crop states, peak memory (worker PeakWorkingSetSize; watchdog tree peak),
    single-run durations (worker wall time; audited arm, report.elapsed_seconds) flagged when the AC line was not
    online before and after the worker (or its state is unknown) and then excluded from the duration summaries
    (Section 1.5 item 7), the not-attempted slots and the Section 3 flags of the plans (la_014 x PyRadiomics; la_026
    shares its image with la_005).
  * E2b and E2c (T-E2.2), per collection x engine x workflow x extent (10-mm crops from E0b, reused; 30 and 60 mm;
    full volume): completion, preservation, states and their paired agreement with the 10-mm crop (and, for 30 and
    60 mm, with the full volume), coverage obligations, |f_X - f_R| / IQR_f per feature with R the 10-mm crop and,
    for 30 and 60 mm, the full volume (observed arm B; IQR = Q3 - Q1 over the usable E0b spread units of the same
    collection x engine x workflow, numpy.percentile(method="linear")): a missing or nonfinite value or spread
    excludes the pair, a zero IQR excludes it and a non-zero difference with zero IQR is flagged; median and maximum
    over (slot, feature) pairs. Next to each slot: the analytic per-axis grid offset against the 10-mm crop and the full
    volume, from the declarations recorded in the two reports (PyRadiomics loaded_input, MIRP original_feature_input;
    E2-P declarations for a slot without report) and the crop boxes: offset = ((c_X + lower_X) - (c_R + lower_R))
    folded to [-b/2, b/2], in target voxels and in mm (x target spacing). Support-face ambiguous intensity voxels (M4)
    of PyRadiomics checkpoints: the candidate planes within the declared band of a source support face are computed
    from the recorded declaration and source shape as the checker computes them; M4 = 0 exactly when there is no such
    plane or no ambiguous intensity voxel; otherwise the E2-P support-face count when it is given on the same declared
    grid (equal declarations, a count within the face positions, a source-only quantity contained in the observed
    count), else not determinable with the upper bound min(face positions, observed ambiguous voxels). At the 10-mm
    level (E0b slots, which E2-P does not predict) only that upper bound is reported, marked as an upper bound. The
    predictions of absence are 'confirmed' (every evaluated slot M4 = 0), 'not confirmed' (any slot M4 > 0) or 'not
    determinable', with the counts behind each verdict: Section 7.3 on the PyRadiomics cubic full volumes (linear
    reported alongside), Section 7.4 on PyRadiomics linear and cubic at 30 mm, 60 mm and full volume.
  * E2d (T-E2.3) and E2e (T-E2.4): the Table 3 format (Complete / planned, Exact / complete, S/V/I/U, Not
    completed with reasons) by collection x engine x workflow (E2e also x label), the obligations in the ESM Table
    A1 format, the sources with eligibility and reason codes, the E2-P score; la_005 is flagged; Hippocampus rows
    carry the development-exposed label.
  * E2-P (T-E2.5): agreement n/N of predicted and observed pair states, N = completed slots with a valid
    prediction, by plan set x collection x extent x label (never pooled) and in confusion matrices by
    plan set x collection x extent x label x engine x workflow, with columns S, V, I, U and "not completed".
    Every disagreement is listed with its checkpoint evidence (predicted and observed states and counts, checks,
    violations, reason codes, coverage, reuse, bounding box) and its Section 3 flags. A predicted-S / observed-I
    disagreement is attributed to the candidate-dependent criterion (compatible & ~stable, numerics.py line 356) only
    if, at every observed indeterminate checkpoint, the prediction was satisfied, ROI, position and shape checks hold,
    only the intensity check is unresolved, no voxel violates, the bounding box and the declared settings agree, the
    observed and predicted declarations are equal, the E2-P support-face count (when given) does not exceed the face
    positions, and the observed ambiguous intensity count exceeds the source-only count (the source-only set is
    contained in the observed one because both are computed from the same source on the same declared grid, which is
    why equal declarations are required); otherwise it is "not attributable from the checkpoint evidence". Every
    observed V is listed individually. The predictions are checked for coverage of the planned slots and for their
    own rules (pair state U > I > S from the checkpoint states; indeterminate iff source-only ambiguous ROI or
    intensity voxels > 0; PyRadiomics feature_input:original unavailable iff loaded_input has ambiguous ROI voxels).
    The E2-P work items are summarised in E2-P terms (final state and reason code, memo_verification_failed included;
    attempt; memo counts per grid; concurrent workers per item; header data types), descriptively.
    Tie-plane rule (Section 7.1, [03 5.2]), for every PyRadiomics slot with a declaration: per axis the scale
    b = t/s is reconstructed as P/Q (denominator at most 65,536, within 4 ulp) and compared with the exact rational
    of the declared binary64 spacings that E2-P records (E2P-R07); a slot where they differ is listed and the exact
    rational is used. With the PyRadiomics anchor new_lower from the offset, the rule's tie planes (P even, Q odd,
    Q | 2(k + new_lower) + 1) are counted and compared with the planes the checker condition finds on the declared
    grid; the slot-level rule (any tie plane) is cross-tabulated with the source-only ROI ambiguity of the full
    prediction; slots discordant with the prediction or with the observed report are listed.
  * F-E2 (optional): pair-level states by extent and collection (E2a-E2c with the 10-mm reference), stacked counts
    with hatch patterns, 174 mm wide, every character at least 8 pt.

Predictions file (results/revision_2026_12/E2P/predictions.json, written by predict_states.py), as read here; unknown
keys are ignored. Layout of predict_states.py: "plans" maps each plan id to an object whose "slots" list holds the
predicted slots; the top-level "unpredicted_slots" (planned slots that E2-P did not complete, prediction null, with
their E2-P final state and reason code) and "not_planned_slots" (the carried-over slots of the not-planned records,
planned false) are read with them. A slot entry names its slot by "plan_id" (or "plan_set" and "roi_label"),
"engine", "input_id", "workflow" and "slot" (the harness index, checked), carries "planned", its E2-P "final_state"
and, where recorded, "attempt", "power_compromised", "source_header", "flags", "concurrency" and the memo fields
(memo_calls, memo_hits, memo_entries, memo_verified, per grid), and nests the prediction: "pair_state" (equal to the
entry's "predicted_pair_state" when that is given), "checkpoints" (each with "checkpoint", "predicted_state", the
source-only "ambiguous_roi_voxels" and "ambiguous_intensity_voxels", "ambiguous_intensity_support_face_voxels",
"grid" and the "declaration" object), "grids" (per-grid summaries with "interpolation" and "declaration_sha256") and,
for PyRadiomics, "tie_rule" (E2-P's own tie-plane check with the exact rationals, summarised next to the independent
one). A support-face count is used only for a grid not sampled by nearest neighbour (there analyse() edge also holds
the tie planes). Also read: one list of slot entries under "slots" or "predictions", or lists nested under
"plan_sets" by plan set; flat entries that give the pair state under one of "predicted_pair_state", "predicted_state"
or "pair_state" and the checkpoints under "checkpoints", "predicted_checkpoints" or "checkpoint_predictions" (a list,
or an object keyed by checkpoint name), with the count synonyms "amb_roi", "source_only_ambiguous_roi_voxels",
"amb_int", "amb_int_source_only", "source_only_ambiguous_intensity_voxels" and "amb_int_support_face"; states in any
letter case, or S, I and U. An entry without checkpoints counts for the agreement and is listed as lacking them.
Checkpoint names are those of the declarations or of the reports (MIRP original_image_export and
original_image_export_after_extraction are one grid). These entries give their slot no valid prediction and are
listed: an entry that names a key twice, has an unknown state or predicts V; an entry that contradicts its own rules;
a completed entry with a grid whose memo_verified is not true; and two entries for one slot.

Outputs (public, path-free, each labelled; nonfinite numbers are written as the strings 'nan', 'inf' or '-inf'; null
means not applicable): results/revision_2026_12/E2_analysis/: T-E2.1 to T-E2.5 (JSON and CSV, with slot, feature,
source, obligation, confusion, disagreement and tie-plane CSVs), E2_slots.csv (every intention-to-evaluate slot, its
final state and attempt), E2_tables.md, F-E2 (PDF, PNG, caption) and analysis_record.json (readings binding, input
hashes, checks, code, freeze-state and environment records, output hashes). They are written to a staging folder,
checked for path-like text and for the label, and only then renamed; on any failure the staging folder is removed and
nothing is renamed.

    python -I -B -X utf8 scripts/revision_2026_12/analysis/e2_analysis.py --roots <REVPRIV/roots.json>
        [--interrupted-run PLAN_ID ...] [--not-executed SET=REASON ...] [--deviation D<n>]
    python -I -B -X utf8 scripts/revision_2026_12/analysis/e2_analysis.py --print-amendment
    python -I -B -X utf8 scripts/revision_2026_12/analysis/e2_analysis.py --print-clarification
"""
import json
import os
import sys


def interpreter_unmet(flags=None, environ=None):
    """Section 1.2: the unmet interpreter conditions (python -I -B -X utf8, PYTHONDONTWRITEBYTECODE=1)."""
    flags = sys.flags if flags is None else flags
    environ = os.environ if environ is None else environ
    unmet = [name for name, value in (('-I', flags.isolated), ('-B', flags.dont_write_bytecode),
                                      ('-X utf8', flags.utf8_mode)) if not value]
    if environ.get('PYTHONDONTWRITEBYTECODE') != '1':
        unmet.append('PYTHONDONTWRITEBYTECODE=1')
    return unmet


# Run as a script, the analysis refuses before any repository module is imported, so that no __pycache__ is
# written next to e2_plans.py or radaccord.
if __name__ == '__main__' and interpreter_unmet():
    print(json.dumps({'completed': False, 'reason': 'interpreter', 'unmet': interpreter_unmet()}), flush=True)
    raise SystemExit(2)

import argparse  # noqa: E402
import ast  # noqa: E402
from collections import Counter  # noqa: E402
import csv  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from fractions import Fraction  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import math  # noqa: E402
from pathlib import Path  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import struct  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
ROOT = HERE.parents[2]
for _location in (str(ROOT), str(SCRIPTS)):
    if _location not in sys.path:
        sys.path.insert(0, _location)
import e2_plans as plans  # noqa: E402  (plan-set constants and the frozen plan functions; standard library only)
from radaccord.evidence import config_digest, feature_digest  # noqa: E402  (frozen digest functions)

PROTOCOL_ID = 'radaccord-revision-2026-12'
LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
FREEZE_SHA256 = 'e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be'
LABEL_FULL = (LABEL + ' (designed after peer review and after the frozen results were known; prespecified in the '
              f'revision protocol, SHA-256 {FREEZE_SHA256}, before its own execution; author-run)')
SCHEMA_RECORD = 'radaccord-revision-e2-analysis-record-1'
RESULTS = 'results/revision_2026_12'
OUTPUT = f'{RESULTS}/E2_analysis'
ANALYSIS_FILE = 'scripts/revision_2026_12/analysis/e2_analysis.py'
PLANS_FILE = 'scripts/revision_2026_12/e2_plans.py'
ANALYSIS_CODE = (ANALYSIS_FILE, PLANS_FILE)
PREDICTIONS_FILE = f'{RESULTS}/E2P/predictions.json'
E2_RESULT_FOLDERS = ('E2a', 'E2b', 'E2c', 'E2d', 'E2e', 'E2P')
CODE_RECORD_SCHEMAS = ('radaccord-revision-preflight-1', 'radaccord-revision-run-record-1')
LAUNCHER_RUN_RECORD = 'radaccord-revision-run-record-1'
LAUNCHER_METADATA = 'radaccord-revision-e2-run-metadata-1'
DEVIATIONS_FILE = 'protocol/revision_2026-12/DEVIATIONS.md'
CLARIFICATIONS_FILE = 'protocol/revision_2026-12/CLARIFICATIONS.md'
REVISION_FREEZE_FILE = 'protocol/revision_2026-12/revision_freeze.json'
# 'analysis_cutoff'.'utc' of the revision freeze, read as run_e4.analysis_cutoff reads it.
CUTOFF_FORMAT = '%Y-%m-%d %H:%M UTC'
DEVIATION_UTC_FORMAT = '%Y-%m-%dT%H:%M:%SZ'
REASON_CODE = re.compile(r'[a-z0-9_]{1,80}')
DEVIATION_ID = re.compile(r'D[1-9][0-9]*')
FIRST_ATTEMPT = 'first'
# Technical retries of run_e2.py: results/revision_2026_12/<arm>/<set>_technical_retry_<n>/ (run/ and one folder per
# rerun plan) and REVPRIV/<set>/technical_retry_<n>/ (vectors/<plan_id>/).
RETRY_FOLDER = re.compile(r'(?P<set>[A-Za-z0-9_]+?)_technical_retry_(?P<number>[1-9][0-9]*)')
TIME_KEYS = ('checked_utc', 'created_utc', 'recorded_before_first_worker_utc', 'started_utc', 'finished_utc',
             'closed_out_utc')
# The table that shows each plan set (E2-AN01: a launcher disagreement is footnoted in the table concerned).
TABLE_OF_SET = {'E2a': 'T-E2.1', 'E2b': 'T-E2.2', 'E2c': 'T-E2.2', 'E2c_full': 'T-E2.2', 'E2d': 'T-E2.3',
                'E2e_hippocampus': 'T-E2.4', 'E2e_prostate': 'T-E2.4'}
# E2-P work items, in E2-P terms (E2P_READINGS; memo_verification_failed: the memo of numerics._gradient_limits did
# not verify). The codes named here are counted under their state; any other valid code is counted and listed. The
# failed codes are the source-dependent failures, memory_cap, the worker failures (an exception in the worker, a
# worker that could not be launched, a MIRP ROI name that disagrees with the label, a record that could not be
# serialised) and the gates that do not depend on the source (E2P-R08: the item whose gate failed is failed with that
# code and the launch stops); not_constructible is a harness input construction that raised (E2P-R02).
E2P_REASON_CODES = {
    'failed': ('memory_cap', 'analyse_raised', 'input_hash_differs', 'input_not_in_manifest', 'input_read_failed',
               'memo_verification_failed', 'worker_failed', 'worker_launch_failed',
               'mirp_roi_name_disagrees_with_label', 'record_serialisation_failed', 'worker_code_differs',
               'worker_code_import_failed', 'interpreter_gate', 'work_plan_sha256_differs', 'item_not_in_work_plan',
               'worker_gate_failed', 'worker_gate_error', 'plan_sha256_differs', 'slot_differs_from_work_plan',
               'run_settings_differ_from_work_plan', 'input_manifest_sha256_differs'),
    'timeout': ('worker_timeout',),
    'started_without_record': ('worker_interrupted', 'worker_record_unavailable'),
    'unstarted': ('launcher_interrupted', 'systemic_gate_failure'),
    'not_attempted': ('predicted_to_exceed_host_memory',),
    'not_constructible': ('harness_input_construction_failed',)}
MEMO_KEYS = ('memo_calls', 'memo_hits', 'memo_entries', 'memo_verified')
NOT_PROSPECTIVE = 'not evaluable: predictions not shown prospective'
NOT_EXECUTED_TIME = 'pre-specified, not executed (time)'
# results/revision_2026_12/E0b/gate.json exactly as committed with the E0b results (144/144 slots reproduced).
E0B_GATE_SHA256 = 'e1113aee0a35f8a1a3d3ffdabe1ccfe0ffa0bc62873bdf6f2f2a1a5bbb95dde2'
E0B_SLOTS = 144
CROP_RECEIPT = 'protocol/sources/heldout_clinical/crop_receipt.json'
CROP_RECEIPT_SHA256 = plans.FROZEN_SHA256[plans.CROP_RECEIPT]
VECTOR_SCHEMA = 'radaccord-revision-native-vectors-1'
HARNESS_SCHEMA = 'operational-benchmark-1'
ENGINES = ('pyradiomics', 'mirp')
ENGINE_NAMES = {'pyradiomics': 'PyRadiomics', 'mirp': 'MIRP'}
STATES = ('satisfied', 'violated', 'indeterminate', 'unavailable')
LETTER = {'satisfied': 'S', 'violated': 'V', 'indeterminate': 'I', 'unavailable': 'U'}
PREDICTED_STATES = ('satisfied', 'indeterminate', 'unavailable')
STATE_ALIASES = {**{state: state for state in STATES}, **{letter: state for state, letter in LETTER.items()}}
NOT_COMPLETED = 'not completed'
FINAL_STATES = ('completed', 'failed', 'timeout', 'started_without_record', 'unstarted', 'not_attempted',
                'not_constructible')
MIRP_PREFIXES = ('morph_', 'loc_', 'stat_', 'ivh_', 'ih_', 'cm_', 'rlm_', 'szm_', 'dzm_', 'ngt_', 'ngl_')
PYRADIOMICS_FAMILIES = ('shape', 'firstorder', 'glcm', 'glrlm', 'glszm', 'gldm', 'ngtdm')
EXPECTED_FEATURES = {'pyradiomics': 107, 'mirp': 177}
NATIVE_SPREAD_UNITS = 12
# Section 7 and Appendix B.4 intention-to-evaluate and planned pairs (e2_plans.py enforces the same totals);
# Prostate: 12 x the training pairs listed in the downloaded dataset.json (read from the index).
EXPECTED_TOTALS = {'E2a': (48, 44), 'E2b': (48, 48), 'E2c': (96, None), 'E2c_full': (48, 28), 'E2d': (354, None),
                   'E2e_hippocampus': (288, None), 'E2e_prostate': (None, None)}
PROTOCOL_DENOMINATOR_TEXT = {'E2a': '48 slots (44 attempted)', 'E2b': '48 slots', 'E2c': '96 slots',
                             'E2c_full': '48 slots (28 attempted)', 'E2d': '354 slots', 'E2e_hippocampus': '288 slots',
                             'E2e_prostate': '12 x the training pairs of the downloaded dataset.json'}
TARGET_SPACING_MM = {'linear_1p5_mr': 1.5, 'linear_1p5_ct': 1.5, 'cubic_2_mr': 2.0, 'cubic_2_ct': 2.0}
WORKFLOW_ORDER = {'identity_mr': 0, 'linear_1p5_mr': 1, 'cubic_2_mr': 2, 'identity_ct': 0, 'linear_1p5_ct': 1,
                  'cubic_2_ct': 2}
WORKFLOW_NAMES = {'identity_mr': 'Identity', 'identity_ct': 'Identity', 'linear_1p5_mr': 'Linear 1.5 mm',
                  'linear_1p5_ct': 'Linear 1.5 mm', 'cubic_2_mr': 'Cubic 2 mm', 'cubic_2_ct': 'Cubic 2 mm'}
COLLECTION_ORDER = {'Task02_Heart': 0, 'Task06_Lung': 1, 'Task04_Hippocampus': 2, 'Task05_Prostate': 3}
COLLECTION_NAMES = {'Task02_Heart': 'Heart MRI', 'Task06_Lung': 'Lung CT',
                    'Task04_Hippocampus': 'Hippocampus MRI (development-exposed)', 'Task05_Prostate': 'Prostate MRI (T2)'}
SET_ORDER = {name: index for index, name in enumerate(plans.PLAN_SETS)}
# The grid passed to feature calculation: PyRadiomics loaded_input (feature_input:original is a box of the same
# lattice), MIRP original_feature_input.
FEATURE_GRID = {'pyradiomics': 'loaded_input', 'mirp': 'original_feature_input'}
# MIRP declares one grid for both checkpoints; the report names the second one after the export.
CHECKPOINT_DECLARATION = {'original_image_export_after_extraction': 'original_image_export'}
PYRADIOMICS_CROP_CHECKPOINT = 'feature_input:original'
MIB = 2**20
RATIONAL_DENOMINATOR = 65536
PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/|file:')
FIGURE_WIDTH_MM, MAX_FIGURE_HEIGHT_MM = 174., 234.
VALUE_CONVENTION = "nonfinite numbers are written as the strings 'nan', 'inf' or '-inf'; null means not applicable"
NOT_POOLED = ('Not pooled: rows are never combined across E2 arms, collections, extents or labels, nor with the frozen '
              '24-source results (Section 7).')
CANDIDATE_DEPENDENT = ('candidate-dependent criterion (compatible & ~stable, numerics.py line 356), which source-only '
                       'prediction cannot see (Section 7.1)')
TIMING_RULE = ('durations recorded while the AC line was not online before and after the worker, or with an unknown '
               'power state, are flagged and excluded from the duration summaries (Section 1.5 item 7)')
PREDICTION_CONTAINERS = ('slots', 'predictions')
PAIR_STATE_KEYS = ('predicted_pair_state', 'predicted_state', 'pair_state')
CHECKPOINT_CONTAINERS = ('checkpoints', 'predicted_checkpoints', 'checkpoint_predictions')
NESTED_CONTAINERS = ('plans', 'plan_sets')
# Top-level lists of predict_states.py next to "plans": planned slots that E2-P did not complete, and the slots of
# the not-planned records carried over.
EXTRA_CONTAINERS = ('unpredicted_slots', 'not_planned_slots')
CHECKPOINT_NAME_KEYS = ('checkpoint', 'name')
CHECKPOINT_STATE_KEYS = ('predicted_state', 'state', 'status')
ROI_KEYS = ('ambiguous_roi_voxels', 'amb_roi', 'source_only_ambiguous_roi_voxels')
INTENSITY_KEYS = ('ambiguous_intensity_voxels', 'amb_int', 'amb_int_source_only',
                  'source_only_ambiguous_intensity_voxels')
FACE_KEYS = ('ambiguous_intensity_support_face_voxels', 'amb_int_support_face')
# Readings of Sections 7, 12 and 13 that this analysis applies, fixed before execution as a pre-execution amendment
# (Sections 0.4 and 14). analysis_record.json binds them with readings_sha256(); run_analysis refuses unless the
# committed and pushed DEVIATIONS.md records the entry (--print-amendment) and the E2 section of the committed and pushed
# CLARIFICATIONS.md holds the SHA-256 (--print-clarification), both committed before the first E2 worker started.
READINGS_TITLE = 'E2 analysis pre-execution amendment: readings bound before execution'
ANALYSIS_READINGS = (
    {'id': 'E2-AN01', 'sections': '1.5 item 1, 12', 'rule': (
        'Final states in the terms of the frozen aggregator (scripts/build_prospective_plans.py lines 288-289):'
        '\n    - failed, with its reason code: every recorded ledger row that did not complete (memory_cap, '
        'worker_incomplete and worker_record_unavailable included; a row without a reason code is '
        'reason_code_missing);'
        '\n    - timeout: worker_timeout;'
        '\n    - started_without_record: an attempt start without a ledger row (attempt_start_without_ledger_row);'
        '\n    - unstarted: a planned slot without an attempt start (not_started, or the stop reason of an interrupted '
        'run), also in a created plan whose run never started (run_not_started);'
        '\n    - the slots of the not-planned record keep not_attempted or not_constructible.'
        "\n    The launcher's run-record tallies use the same terms (E2-L08). Any disagreement is listed and footnoted in "
        'the table concerned (T-E2.1 to T-E2.4).')},
    {'id': 'E2-AN02', 'sections': '0.4, 1.5 item 2', 'rule': (
        'Records: a slot takes the ledger row of the first attempt where one exists, otherwise that of the earliest '
        'technical retry that has one (E2-L06), labelled with its attempt. A ledger whose final line is cut short (no '
        'newline, or a NUL-filled tail) is read up to that line; the line is reported (truncated_final_line) and its '
        'slot is started_without_record. An unreadable line before the final one stops the analysis before anything is '
        'written. JSON files that cannot be parsed are listed (files_not_parsed).')},
    {'id': 'E2-AN03', 'sections': '4', 'rule': (
        'An arm whose run record is interrupted, or was written by close-out, is analysed with the label '
        "run_interrupted. A plan set not started by the cut-off is 'pre-specified, not executed (time)' (its slots are "
        'unstarted, not_executed_time); before the cut-off, a plan set with a plan index and no attempt stops the '
        'analysis. A plan set without a plan index is reported with its protocol denominator, as not executed for the '
        'reason given with --not-executed SET=REASON (refused if the set has an index).')},
    {'id': 'E2-AN04', 'sections': '7.1, 4 step 4', 'rule': (
        'E2-P is scored only if predictions.json was committed before the first E2 worker started (git history, '
        'read-only), is unchanged since, and has the SHA-256 recorded in every E2 run metadata and run record. '
        "Otherwise T-E2.5 is 'not evaluable: predictions not shown prospective'. Some entries give their slot no valid "
        'prediction and are listed: an entry that names a key twice, has an unknown state, predicts V, contradicts its '
        'own rules (pair state from the checkpoint states; indeterminate if and only if source-only ambiguity; the '
        'blanket rule), duplicates another entry for its slot, or is completed with a grid whose memo of '
        'numerics._gradient_limits is not shown verified (memo_verified not true). The E2-P work items are reported in '
        'E2-P terms (final state with reason code, memo_verification_failed included; attempt; memo counts per grid; '
        'concurrent workers per item), descriptively.')},
    {'id': 'E2-AN05', 'sections': '7.1, negative result', 'rule': (
        'A predicted-S / observed-I disagreement is attributed to the candidate-dependent criterion (compatible & '
        '~stable, numerics.py line 356) only if all of the following hold at every observed indeterminate checkpoint:'
        '\n    - the prediction was satisfied;'
        '\n    - the ROI, position and shape checks hold, and only the intensity check is unresolved;'
        '\n    - no voxel violates;'
        '\n    - the bounding box and the declared settings agree;'
        '\n    - the observed and predicted declarations are equal;'
        '\n    - the E2-P support-face count, when given, does not exceed the face positions;'
        '\n    - the observed ambiguous intensity count exceeds the source-only count.'
        "\n    Otherwise the disagreement is 'not attributable from the checkpoint evidence'. The source-only set is "
        'contained in the observed one because both are computed from the same source on the same declared grid, so '
        'containment is assumed only when the declarations are equal.')},
    {'id': 'E2-AN06', 'sections': '7.1 secondary, [03 5.2]', 'rule': (
        'Tie-plane rule: per axis, b = t/s is rebuilt as P/Q with denominator at most 65,536, within 4 ulp of the '
        'declared values. For float32 header spacings whose exact ratio has a denominator of at most 65,536 this equals '
        'the exact rational of the declared binary64 values that E2-P uses and records (E2P-R07). A slot where the two '
        'differ is listed, and the exact rational is used.')},
    {'id': 'E2-AN07', 'sections': '7.3, 7.4', 'rule': (
        'M4 (support-face ambiguous intensity voxels of PyRadiomics checkpoints):'
        '\n    - M4 is 0 exactly when no candidate plane lies within the declared band of a source support face, or when '
        'no ambiguous intensity voxel exists;'
        '\n    - otherwise it is the E2-P support-face count on the same declared grid;'
        '\n    - otherwise it is not determinable, with the upper bound min(face positions, observed ambiguous voxels).'
        '\n    At the 10-mm level (E0b slots, which E2-P does not predict) only that upper bound is reported, marked as an '
        "upper bound. A prediction that M4 is absent is 'confirmed' if every evaluated slot has M4 = 0, 'not confirmed' "
        "if any slot has M4 > 0, and 'not determinable' otherwise; the counts behind each verdict are given. T-E2.2 "
        'shows M4 voxels and grid offsets against the 10-mm crop and the full volume.')},
    {'id': 'E2-AN08', 'sections': '3, 7.6, 13', 'rule': (
        'Flags:'
        '\n    - la_014 x PyRadiomics (Section 3 item 1) in T-E2.1 and T-E2.5;'
        '\n    - la_005 (Section 3 item 2) in T-E2.3;'
        '\n    - la_026 (image identical to la_005) in T-E2.1 and T-E2.2;'
        '\n    - the development-exposed label on every Hippocampus row (T-E2.4).'
        '\n    A non-equal feature in T-E2.1 is classified with the value type compared first (type, then NaN position, '
        'signed zero, value).')},
)
FINAL_STATES_NOTE = (
    'Final states (Section 1.5 item 1), in the terms of the frozen aggregator (scripts/build_prospective_plans.py '
    'lines 288-289; E2-AN01): completed; failed, with its reason code, for every recorded ledger row that did not '
    'complete (memory_cap, worker_incomplete and worker_record_unavailable included; reason_code_missing for a row '
    'without a code); timeout (worker_timeout); started_without_record, an attempt start without a ledger row '
    '(attempt_start_without_ledger_row); unstarted, a planned slot without an attempt start (not_started, the stop '
    'reason of an interrupted run, run_not_started for a created plan whose run never started, not_executed_time for a '
    'set not started by the cut-off); not_attempted and not_constructible from the not-planned record. A slot takes the '
    'ledger row of the first attempt, otherwise that of the earliest technical retry (E2-AN02).')


class AnalysisError(ValueError):
    """An input failed an integrity check; nothing is written."""


class PredictionError(ValueError):
    """A prediction entry does not follow the predictions schema."""


def require(condition, message):
    if not condition:
        raise AnalysisError(message)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8*1024*1024), b''):
            value.update(block)
    return value.hexdigest()


def parse_json(data, label='A JSON input'):
    """A JSON document; a document that cannot be parsed stops the analysis."""
    try:
        return json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, ValueError, RecursionError) as error:
        raise AnalysisError(f'{label} cannot be parsed ({type(error).__name__}).') from None


def parse_lines(data, label='A ledger'):
    """Strict JSON lines (the E0b ledgers, bound by the E0b gate record): every line must parse."""
    records = []
    for number, line in enumerate(data.split(b'\n'), start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line.decode('utf-8')))
        except (UnicodeDecodeError, ValueError, RecursionError):
            raise AnalysisError(f'{label}: line {number} cannot be parsed.') from None
    return records


def read_jsonl(data, label):
    """The lines of a harness ledger or attempt-start file, read as run_e2.read_jsonl reads them but more strictly
    (E2-AN02): a line before the final one that cannot be parsed stops the analysis; a final line cut short (no
    newline, or a NUL-filled tail, which bytes.strip() keeps) is reported as truncated_final_line and not used as a
    record (info['truncated_record'] holds it when it parses). Returns (records, info)."""
    info = {'exists': data is not None, 'records': 0, 'truncated_final_line': False, 'truncated_record': None}
    if data is None:
        return [], info
    lines = data.split(b'\n')
    tail = lines.pop()
    records = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line.decode('utf-8')))
        except (UnicodeDecodeError, ValueError, RecursionError):
            raise AnalysisError(f'{label}: line {number} cannot be parsed and is not the final line.') from None
    if tail.strip():
        info['truncated_final_line'] = True
        try:
            info['truncated_record'] = json.loads(tail.decode('utf-8'))
        except (UnicodeDecodeError, ValueError, RecursionError):
            info['truncated_record'] = None
    info['records'] = len(records)
    return records, info


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def finite(value):
    return number(value) and math.isfinite(value)


def count(value):
    return type(value) is int and value >= 0


def distribution(values):
    """Median (numpy.percentile, linear), minimum and maximum of the finite values; the others are counted."""
    finite_values = [float(value) for value in values if finite(value)]
    record = {'n': len(finite_values), 'n_missing_or_nonfinite': len(values)-len(finite_values)}
    if finite_values:
        record.update(median=float(np.percentile(finite_values, 50, method='linear')), minimum=min(finite_values),
                      maximum=max(finite_values))
    else:
        record.update(median=None, minimum=None, maximum=None)
    return record


def quartiles(values):
    q1, q3 = np.percentile(np.asarray(values, dtype=float), [25, 75], method='linear')
    return float(q1), float(q3)


def mib(value):
    return value/MIB if count(value) else None


def symbolic(root, revpriv, value):
    """A repository-relative path, or REVPRIV/..., resolved inside its root."""
    require(isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*', value) is not None
            and '..' not in value.split('/'), f'{value!r} is not a symbolic relative path.')
    if value.startswith('REVPRIV/'):
        return Path(revpriv)/value[len('REVPRIV/'):]
    return Path(root)/value


# ---------------------------------------------------------------------------------------------
# Stored native values
# ---------------------------------------------------------------------------------------------

def canonical(value):
    """Hashable form of a stored value for bitwise equality (Section 12): type, dtype and shape of 0-d arrays,
    float64 bit patterns (so -0.0 differs from 0.0), all NaNs equal (identical NaN positions)."""
    if isinstance(value, dict):
        if set(value) == {'nonfinite'}:
            name = value['nonfinite']
            require(name in ('nan', 'inf', '-inf'), 'A stored nonfinite value has an unknown form.')
            return ('nan',) if name == 'nan' else ('float', struct.pack('>d', float(name)).hex())
        if 'ndarray' in value:
            return ('ndarray', str(value.get('ndarray')), tuple(value.get('shape') or ()), canonical(value.get('values')))
        if 'unsupported_type' in value:
            return ('unsupported', str(value.get('unsupported_type')), str(value.get('repr')))
        raise AnalysisError('A stored native value has an unknown form.')
    if isinstance(value, list):
        return ('list', tuple(canonical(item) for item in value))
    if value is None:
        return ('none',)
    if isinstance(value, bool):
        return ('bool', value)
    if isinstance(value, int):
        return ('int', value)
    if isinstance(value, float):
        return ('nan',) if math.isnan(value) else ('float', struct.pack('>d', value).hex())
    if isinstance(value, str):
        return ('str', value)
    raise AnalysisError('A stored native value has an unknown type.')


def scalar(value):
    """Float of a stored value (0-d arrays unwrapped); NaN for a value that is not a real number."""
    if isinstance(value, dict):
        if set(value) == {'nonfinite'}:
            return float(value['nonfinite'])
        if 'ndarray' in value:
            return scalar(value.get('values'))
        return math.nan
    if isinstance(value, bool) or value is None or isinstance(value, (str, list)):
        return math.nan
    if isinstance(value, (int, float)):
        return float(value)
    return math.nan


def decode(value):
    """revision_harness.decode_value, re-implemented: the values that the ledger digests bind."""
    if isinstance(value, dict):
        if 'nonfinite' in value:
            return float(value['nonfinite'])
        if 'ndarray' in value:
            return decode(value['values'])
        raise AnalysisError('A stored native value has an unsupported type.')
    if isinstance(value, list):
        return [decode(item) for item in value]
    return value


def payload_digest(arm):
    """The ledger digest (feature_comparison) recomputed from one stored arm."""
    if arm.get('kind') == 'mapping':
        return feature_digest({key: decode(item) for key, item in arm['entries']})
    position = {name: index for index, name in enumerate(arm['columns'])}
    return feature_digest({name: decode(arm['rows'][0][position[name]]) for name in arm['digest_columns']})


def feature_entries(arm):
    """name -> stored value: PyRadiomics' non-diagnostic entries; MIRP's columns with the 11 feature prefixes."""
    if arm.get('kind') == 'mapping':
        names = [str(key) for key, _ in arm['entries']]
        require(len(set(names)) == len(names), 'A stored PyRadiomics output repeats a feature name.')
        return {str(key): value for key, value in arm['entries'] if not str(key).startswith('diagnostics_')}
    require(arm.get('kind') == 'table' and len(arm.get('rows') or []) == 1, 'A stored MIRP table does not hold one row.')
    columns = [str(name) for name in arm['columns']]
    require(len(set(columns)) == len(columns) and len(arm['rows'][0]) == len(columns),
            'A stored MIRP table repeats a column name or has a row of another length.')
    return {name: arm['rows'][0][index] for index, name in enumerate(columns) if name.startswith(MIRP_PREFIXES)}


def family(engine, name):
    if engine == 'pyradiomics':
        part = name.split('_')[1] if name.count('_') >= 2 else 'other'
        return part if part in PYRADIOMICS_FAMILIES else 'other'
    for prefix in MIRP_PREFIXES:
        if name.startswith(prefix):
            return prefix[:-1]
    return 'other'


def load_vector(vector_dir, record, label):
    """The stored native outputs of one completed ledger record, or (None, reason) when the harness kept none."""
    info = record.get('native_vectors')
    if not isinstance(info, dict) or info.get('completed') is not True:
        return None, 'native_vectors_not_kept' if not isinstance(info, dict) else \
            f"native_vectors_{info.get('reason_code') or 'not_completed'}"
    require(isinstance(info.get('file'), str) and re.fullmatch(r'\d{5}\.json', info['file']) is not None,
            f'{label}: the ledger names a native-vector file that is not a slot file.')
    path = Path(vector_dir)/info['file']
    require(path.is_file(), f'{label}: the stored native vector {info["file"]} is missing.')
    data = path.read_bytes()
    require(sha256_bytes(data) == info.get('sha256'), f'{label}: a stored native vector differs from its ledger SHA-256.')
    payload = parse_json(data)
    require(payload.get('schema') == VECTOR_SCHEMA and all(payload.get(key) == record.get(key) for key in (
        'engine', 'slot', 'input_id', 'workflow', 'config_sha256')), f'{label}: a stored native vector names another slot.')
    arms = payload.get('arms') or {}
    require(set(arms) == {'A', 'B'} and arms['A'].get('role') == 'direct' and arms['B'].get('role') == 'audited',
            f'{label}: a stored native vector does not hold the direct (A) and audited (B) arms.')
    require(payload_digest(arms['A']) == record.get('baseline_values') and
            payload_digest(arms['B']) == record.get('observed_values'),
            f'{label}: the digests recomputed from a stored native vector differ from the ledger.')
    return payload, None


# ---------------------------------------------------------------------------------------------
# Feature comparisons
# ---------------------------------------------------------------------------------------------

def value_class(value):
    number_value = scalar(value)
    if math.isnan(number_value):
        return 'nan' if canonical(value) == ('nan',) or (isinstance(value, dict) and 'ndarray' in value and
                                                          canonical(value.get('values')) == ('nan',)) else 'not_real'
    return 'finite' if math.isfinite(number_value) else 'infinite'


def value_type(value):
    """The stored value type compared first (E2-AN08): 0-d arrays by dtype and shape; a stored nonfinite number and a
    float are both float."""
    if isinstance(value, dict):
        if set(value) == {'nonfinite'}:
            return ('float',)
        if 'ndarray' in value:
            return ('ndarray', str(value.get('ndarray')), tuple(value.get('shape') or ()))
        if 'unsupported_type' in value:
            return ('unsupported', str(value.get('unsupported_type')))
        return ('object',)
    if value is None:
        return ('none',)
    if isinstance(value, bool):
        return ('bool',)
    if isinstance(value, int):
        return ('int',)
    if isinstance(value, float):
        return ('float',)
    if isinstance(value, str):
        return ('str',)
    if isinstance(value, list):
        return ('list',)
    return ('other', type(value).__name__)


def difference_kind(crop, full):
    """Kind of a non-equal feature, compared in this order: value type, NaN position, signed zero, value."""
    if value_type(crop) != value_type(full):
        return 'type'
    a, b = scalar(crop), scalar(full)
    if math.isnan(a) != math.isnan(b):
        return 'nan_position'
    if not math.isnan(a) and a == b:
        return 'signed_zero' if a == 0.0 else 'value'
    return 'value'


def iqr_of(iqr, name):
    entry = (iqr or {}).get(name)
    return entry['iqr'] if entry and entry['status'] == 'ok' else None


def compare_equal(engine, full_payload, crop_payload, iqr):
    """E2a: bitwise equality of every feature, crop versus full volume, in both arms (Section 7.2)."""
    arms, differing = {}, []
    for arm in ('B', 'A'):
        full, crop = feature_entries(full_payload['arms'][arm]), feature_entries(crop_payload['arms'][arm])
        unmatched = sorted(set(full) ^ set(crop))
        names = sorted(set(full) & set(crop))
        found = [name for name in names if canonical(full[name]) != canonical(crop[name])]
        for name in found:
            a, b = scalar(crop[name]), scalar(full[name])
            absolute = abs(b-a) if math.isfinite(a) and math.isfinite(b) else math.nan
            scale = iqr_of(iqr, name)
            differing.append({'arm': arm, 'feature': name, 'family': family(engine, name),
                              'kind': difference_kind(crop[name], full[name]),
                              'crop_value_class': value_class(crop[name]), 'full_value_class': value_class(full[name]),
                              'absolute_difference': absolute,
                              'relative_difference': absolute/abs(a) if math.isfinite(absolute) and a != 0 else None,
                              'difference_over_iqr': absolute/scale if scale and math.isfinite(absolute) else None})
        arms[arm] = {'features_full': len(full), 'features_crop': len(crop), 'features_compared': len(names),
                     'unmatched_names': unmatched, 'non_equal': len(found),
                     'feature_count_as_expected': len(full) == len(crop) == EXPECTED_FEATURES[engine],
                     'equal': not unmatched and not found}
    return {'equal': all(value['equal'] for value in arms.values()), 'arms': arms, 'non_equal_features': differing}


def compare_ratios(engine, extent_payload, reference_payload, iqr):
    """|f_X - f_R| / IQR_f per feature, observed arm B (Sections 7.3 and 7.4)."""
    x = {name: scalar(value) for name, value in feature_entries(extent_payload['arms']['B']).items()}
    r = {name: scalar(value) for name, value in feature_entries(reference_payload['arms']['B']).items()}
    rows, ratios, excluded, flagged = [], [], Counter(), []
    for name in sorted(set(x) | set(r)):
        row = {'feature': name, 'family': family(engine, name), 'absolute_difference': None, 'iqr': None,
               'ratio': None, 'status': 'ok'}
        if name not in x or name not in r:
            row['status'] = 'missing_value'
        elif not (math.isfinite(x[name]) and math.isfinite(r[name])):
            row['status'] = 'nonfinite_value'
        else:
            difference = abs(x[name]-r[name])
            row['absolute_difference'] = difference
            entry = (iqr or {}).get(name)
            if entry is None or entry['status'] in ('missing', 'nonfinite'):
                row['status'] = 'spread_missing_or_nonfinite'
            elif entry['status'] == 'zero':
                row.update(iqr=0.0, status='zero_iqr')
                if difference > 0:
                    row['status'] = 'zero_iqr_nonzero_difference'
                    flagged.append(name)
            else:
                row.update(iqr=entry['iqr'], ratio=difference/entry['iqr'])
                ratios.append(row['ratio'])
        if row['status'] != 'ok':
            excluded[row['status']] += 1
        rows.append(row)
    summary = distribution(ratios)
    return {'features': len(rows), 'ratios': len(ratios), 'median': summary['median'], 'maximum': summary['maximum'],
            'excluded': dict(sorted(excluded.items())), 'zero_iqr_nonzero_difference': flagged, 'rows': rows}


# ---------------------------------------------------------------------------------------------
# Declared grids: grid offsets, support faces, tie planes
# ---------------------------------------------------------------------------------------------

def diagonal(declaration):
    """(scale b, offset c, candidate shape, band) of an axis-aligned declaration, or None."""
    if not isinstance(declaration, dict):
        return None
    try:
        matrix = np.asarray(declaration['index_map'], dtype=float)
        shape = [int(value) for value in declaration['candidate_shape']]
    except (KeyError, TypeError, ValueError):
        return None
    if matrix.shape != (4, 4) or len(shape) != 3 or np.any(matrix[:3, :3]-np.diag(np.diag(matrix[:3, :3])) != 0):
        return None
    band = declaration.get('index_boundary_atol', 1e-9)
    return np.diag(matrix)[:3].copy(), matrix[:3, 3].copy(), shape, float(band) if finite(band) else 1e-9


def axis_positions(scale, offset, size):
    """Source coordinates of the candidate planes of one axis, as the checker computes them (float64)."""
    return np.float64(scale)*np.arange(size, dtype=np.float64)+np.float64(offset)


def grid_offset(declaration_x, lower_x, declaration_r, lower_r, target_mm):
    """Analytic per-axis offset of two lattices of the same source spacing, in full-volume source index units:
    ((c_X + lower_X) - (c_R + lower_R)) folded to [-b/2, b/2]; in target voxels and in mm."""
    x, r = diagonal(declaration_x), diagonal(declaration_r)
    if x is None or r is None or lower_x is None or lower_r is None:
        return {'available': False, 'reason': 'declaration_or_crop_box_unavailable'}
    if not np.allclose(x[0], r[0], rtol=1e-12, atol=0.0):
        return {'available': False, 'reason': 'declared_scales_differ'}
    scale = x[0]
    delta = (x[1]+np.asarray(lower_x, dtype=float))-(r[1]+np.asarray(lower_r, dtype=float))
    folded = delta-scale*np.round(delta/scale)
    fraction = folded/scale
    # One target voxel is target_mm on every axis: the frozen eligibility (3-D extent) excludes the one-voxel ROI extent
    # for which PyRadiomics would keep the source spacing on an axis.
    millimetres = [float(value*target_mm) if target_mm is not None else None for value in fraction]
    absolute = [abs(value) for value in millimetres if value is not None]
    return {'available': True, 'offset_target_voxels': [float(value) for value in fraction],
            'offset_mm': millimetres, 'max_abs_offset_mm': max(absolute) if absolute else None,
            'norm_mm': float(math.sqrt(sum(value*value for value in absolute))) if absolute else None}


def support_faces(declaration, source_shape):
    """Candidate planes within the declared band of a source support face (boundary 'sitk', numerics.py lines
    340-346) per axis, and the candidate voxels on them."""
    grid = diagonal(declaration)
    if grid is None or not isinstance(source_shape, list) or len(source_shape) != 3:
        return None
    if declaration.get('boundary') != 'sitk':
        return {'face_planes': [0, 0, 0], 'face_positions': 0, 'boundary': declaration.get('boundary')}
    scale, offset, shape, band = grid
    planes = []
    for axis in range(3):
        q = axis_positions(scale[axis], offset[axis], shape[axis])
        planes.append(int(np.count_nonzero((np.abs(q+.5) <= band) | (np.abs(q-(source_shape[axis]-.5)) <= band))))
    inner = math.prod(size-face for size, face in zip(shape, planes, strict=True))
    return {'face_planes': planes, 'face_positions': int(math.prod(shape)-inner), 'boundary': 'sitk'}


def rule_tie_planes(p, q, new_lower, size):
    """Tie planes of the rule on one axis: P even, Q odd and Q | 2(k + new_lower) + 1, k = 0 .. size - 1."""
    if p % 2 or not q % 2:
        return 0
    return sum(1 for k in range(size) if (2*(k+new_lower)+1) % q == 0)


def tie_rule_axis(scale, offset, size, band, exact=None):
    """One axis of the tie-plane rule [03 5.2] against the declared grid (Section 7.1, secondary; E2-AN06). The scale
    b = t/s is rebuilt as P/Q (denominator at most 65,536, within 4 ulp); exact is the exact rational of the declared
    binary64 spacings recorded by E2-P (E2P-R07), used instead when the two differ."""
    q = axis_positions(scale, offset, size)
    declared = int(np.count_nonzero(np.abs(q-(np.floor(q)+.5)) <= band))
    record = {'scale': float(scale), 'declared_tie_planes': declared, 'P': None, 'Q': None, 'new_lower': None,
              'rule_ties': None, 'rule_tie_planes': None, 'commensurate': None, 'agree': None,
              'reconstructed_ratio': None, 'exact_ratio': None, 'reconstruction_equals_exact': None, 'ratio_used': None}
    if exact is not None:
        if abs(float(exact)-float(scale)) <= 4*math.ulp(float(scale)):
            record['exact_ratio'] = f'{exact.numerator}/{exact.denominator}'
        else:
            # A rational of another grid explains nothing about this one.
            record['exact_ratio_not_the_declared_scale'] = f'{exact.numerator}/{exact.denominator}'
            exact = None
    anchor = (offset-.5*(scale-1.))/scale
    new_lower = int(round(anchor))
    if abs(anchor-new_lower) > 1e-6:
        record['reason'] = 'offset_not_anchored_as_pyradiomics_declares'
        return record
    record['new_lower'] = new_lower
    ratio = Fraction(float(scale)).limit_denominator(RATIONAL_DENOMINATOR)
    rebuilt = ratio if abs(float(ratio)-float(scale)) <= 4*math.ulp(float(scale)) else None
    record['reconstructed_ratio'] = None if rebuilt is None else f'{rebuilt.numerator}/{rebuilt.denominator}'
    if exact is not None:
        record['reconstruction_equals_exact'] = rebuilt == exact
    used = exact if exact is not None else rebuilt
    if used is not None:
        p, qd = used.numerator, used.denominator
        record.update(P=p, Q=qd, commensurate=qd <= RATIONAL_DENOMINATOR, rule_ties=p % 2 == 0 and qd % 2 == 1,
                      rule_tie_planes=rule_tie_planes(p, qd, new_lower, size),
                      ratio_used='exact' if exact is not None else 'reconstructed')
    elif new_lower+size-1 < RATIONAL_DENOMINATOR//2:
        # Lowest-terms denominator above 65,536: the first possible tie plane, (Q - 1) / 2, lies beyond the grid.
        record.update(commensurate=False, rule_ties=False, rule_tie_planes=0, ratio_used='none_up_to_65536')
    else:
        record['reason'] = 'grid_extends_beyond_the_reconstruction_limit'
        return record
    record['agree'] = record['rule_tie_planes'] == declared
    return record


def tie_rule(declaration, exact=None):
    grid = diagonal(declaration)
    if grid is None:
        return None
    scale, offset, shape, band = grid
    exact = exact if exact is not None and len(exact) == 3 else [None]*3
    axes = [tie_rule_axis(scale[axis], offset[axis], shape[axis], band, exact[axis]) for axis in range(3)]
    complete = all(axis['agree'] is not None for axis in axes)
    compared = [axis['reconstruction_equals_exact'] for axis in axes if axis['reconstruction_equals_exact'] is not None]
    return {'axes': axes, 'complete': complete,
            'rule_any_tie_plane': any(axis['rule_tie_planes'] for axis in axes) if complete else None,
            'declared_any_tie_plane': any(axis['declared_tie_planes'] for axis in axes),
            'axes_agree': all(axis['agree'] for axis in axes) if complete else None,
            'exact_ratios_compared': len(compared),
            'reconstruction_differs_from_exact': any(value is False for value in compared)}


def exact_ratios(e2p_rule):
    """The exact rationals t/s per axis that E2-P records in its tie-plane check (E2P-R07): from source_spacing and
    target_spacing (binary64 values taken literally), otherwise from 'ratio' ('P/Q'); None when not recorded."""
    axes = [axis for axis in (e2p_rule or {}).get('axes') or [] if isinstance(axis, dict)] \
        if isinstance(e2p_rule, dict) else []
    if len(axes) != 3:
        return None
    out = []
    for axis in axes:
        value = None
        source, target = axis.get('source_spacing'), axis.get('target_spacing')
        if finite(source) and finite(target) and source > 0:
            value = Fraction(float(target))/Fraction(float(source))
        elif isinstance(axis.get('ratio'), str) and re.fullmatch(r'[1-9][0-9]*/[1-9][0-9]*', axis['ratio']):
            numerator, denominator = axis['ratio'].split('/')
            value = Fraction(int(numerator), int(denominator))
        out.append(value)
    return out


# ---------------------------------------------------------------------------------------------
# Plan sets and runs
# ---------------------------------------------------------------------------------------------

def read_file(path, label):
    require(Path(path).is_file(), f'{label} is missing.')
    return Path(path).read_bytes()


RUN_FILES = ('run_metadata.json', 'planned_slots.json', 'attempt_starts.jsonl', 'cases.jsonl', 'summary.json')


def load_run(folder, plan_id, closed, label=None):
    """The public run files of one plan attempt (None when the run never started). closed: the launcher's run record
    (or the operator, with --interrupted-run) confirms that no controller of the attempt runs. The ledger and the
    attempt starts are read with read_jsonl (E2-AN02)."""
    folder = Path(folder)
    label = label or plan_id
    if not folder.exists():
        return None
    if not (folder/'summary.json').is_file() and not closed:
        raise AnalysisError(f'{label}: summary.json is missing and the launcher has written no run record, so the '
                            'controller may still run. Close the attempt out with run_e2.py --close-out, or name the plan '
                            'with --interrupted-run once it is confirmed that it is not running.')
    data = {name: (folder/name).read_bytes() if (folder/name).is_file() else None for name in RUN_FILES}
    hashes = {name: sha256_bytes(value) for name, value in data.items() if value is not None}
    if data['run_metadata.json'] is None:
        require(closed, f'{label}: run_metadata.json is missing.')
        return {'metadata': None, 'planned_slots': None, 'starts': [], 'cases': [], 'summary': None, 'hashes': hashes,
                'interrupted_confirmed': True, 'truncated': {}}
    require(data['planned_slots.json'] is not None, f'{label}: planned_slots.json is missing.')
    starts, starts_info = read_jsonl(data['attempt_starts.jsonl'], f'{label}: attempt_starts.jsonl')
    cases, cases_info = read_jsonl(data['cases.jsonl'], f'{label}: cases.jsonl')
    if isinstance(starts_info['truncated_record'], dict):
        # The start of a worker whose line was cut short still records that the attempt started.
        starts.append(starts_info['truncated_record'])
    return {'metadata': parse_json(data['run_metadata.json'], f'{label}: run_metadata.json'),
            'planned_slots': parse_json(data['planned_slots.json'], f'{label}: planned_slots.json'),
            'starts': starts, 'cases': cases,
            'summary': None if data['summary.json'] is None else parse_json(data['summary.json'], f'{label}: summary.json'),
            'hashes': hashes, 'interrupted_confirmed': data['summary.json'] is None,
            'truncated': {name: True for name, info in (('attempt_starts.jsonl', starts_info), ('cases.jsonl', cases_info))
                          if info['truncated_final_line']}}


def retry_attempts(root, arm, plan_set):
    """The technical retries of run_e2.py for one plan set (results/revision_2026_12/<arm>/<set>_technical_retry_<n>/),
    oldest first: [(n, 'technical_retry_<n>')]."""
    base = Path(root)/RESULTS/arm
    found = []
    for child in sorted(base.iterdir()) if base.is_dir() else []:
        match = RETRY_FOLDER.fullmatch(child.name)
        if child.is_dir() and match is not None and match.group('set') == plan_set:
            found.append((int(match.group('number')), f"technical_retry_{match.group('number')}"))
    return sorted(found)


def launcher_folder(arm, plan_set, attempt):
    return f'{RESULTS}/{arm}/{plan_set}_run' if attempt == FIRST_ATTEMPT else f'{RESULTS}/{arm}/{plan_set}_{attempt}/run'


def recorded_predictions_sha256(record):
    """The SHA-256 of predictions.json that a launcher record names ('predictions_sha256', or 'predictions'.'sha256');
    'inconsistent' when the two differ."""
    values = {value for value in (record.get('predictions_sha256'), (record.get('predictions') or {}).get('sha256')
                                  if isinstance(record.get('predictions'), dict) else None) if value is not None}
    return None if not values else values.pop() if len(values) == 1 else 'inconsistent'


def launcher_record(root, arm, plan_set, attempt=FIRST_ATTEMPT):
    """The run metadata and run record of run_e2.py for one attempt of a set (<arm>/<set>_run/ for the first attempt,
    <arm>/<set>_technical_retry_<n>/run/ for a retry). The run record, written after every controller of the attempt
    ended or by its close-out, confirms that no controller of the attempt runs."""
    relative = launcher_folder(arm, plan_set, attempt)
    folder = Path(root)/relative
    out = {'attempt': attempt, 'folder': relative, 'run_folder_present': folder.is_dir(), 'metadata_present': False,
           'metadata_file': None, 'metadata_sha256': None, 'metadata_predictions_sha256': None, 'present': False,
           'file': None, 'sha256': None, 'interrupted': None, 'exit': None, 'status': None, 'finished_utc': None,
           'closed_out_utc': None, 'closed_out_by': None, 'stop_reason': None, 'run_interrupted': False,
           'final_state_counts': None, 'attempt_final_state_counts': None, 'predictions_sha256': None}
    path = folder/'run_metadata.json'
    if path.is_file():
        data = path.read_bytes()
        metadata = parse_json(data, f'{relative}/run_metadata.json')
        require(isinstance(metadata, dict) and metadata.get('schema') == LAUNCHER_METADATA and
                metadata.get('plan_set') == plan_set and metadata.get('protocol_id') == PROTOCOL_ID and
                metadata.get('attempt') in (None, attempt),
                f'{plan_set} ({attempt}): the launcher run metadata name another schema, plan set, protocol or attempt.')
        out.update(metadata_present=True, metadata_file=f'{relative}/run_metadata.json', metadata_sha256=sha256_bytes(data),
                   metadata_predictions_sha256=recorded_predictions_sha256(metadata))
    path = folder/'run_record.json'
    if path.is_file():
        data = path.read_bytes()
        record = parse_json(data, f'{relative}/run_record.json')
        require(isinstance(record, dict) and record.get('schema') == LAUNCHER_RUN_RECORD and
                record.get('plan_set') == plan_set and record.get('protocol_id') == PROTOCOL_ID and
                record.get('attempt') in (None, attempt),
                f'{plan_set} ({attempt}): the launcher run record names another schema, plan set, protocol or attempt.')
        stop = record.get('stop') if isinstance(record.get('stop'), dict) else \
            record.get('launch_stop') if isinstance(record.get('launch_stop'), dict) else {}
        reasons = [value for value in (stop.get('reason'), record.get('interrupted'))
                   if isinstance(value, str) and REASON_CODE.fullmatch(value)]
        interrupted = bool(record.get('interrupted')) or record.get('status') == 'interrupted' or \
            record.get('exit') == 'interrupted' or record.get('closed_out_utc') is not None or \
            record.get('closed_out_by') is not None
        out.update(present=True, file=f'{relative}/run_record.json', sha256=sha256_bytes(data),
                   interrupted=record.get('interrupted'), exit=record.get('exit'), status=record.get('status'),
                   finished_utc=record.get('finished_utc'), closed_out_utc=record.get('closed_out_utc'),
                   closed_out_by=record.get('closed_out_by') is not None, run_interrupted=interrupted,
                   stop_reason=(reasons[0] if reasons else 'launcher_interrupted') if interrupted else None,
                   final_state_counts=record.get('final_state_counts'),
                   attempt_final_state_counts=record.get('attempt_final_state_counts'),
                   predictions_sha256=recorded_predictions_sha256(record))
    return out


def load_plan_sets(root, revpriv, interrupted=()):
    """Every plan set of e2_plans.py with its index, not-planned record, plans, freezes and every attempt of its runs
    (first attempt and technical retries of run_e2.py), hash-checked."""
    sets = {}
    for plan_set in plans.PLAN_SETS:
        arm = plans.ARM_FOLDER[plan_set]
        index_path = Path(root)/RESULTS/arm/'plans'/f'{plan_set}_plan_index.json'
        if not index_path.is_file():
            record_path = Path(root)/RESULTS/arm/'prepare_record.json'
            preparation = None
            if plan_set in ('E2c', 'E2d') and record_path.is_file():
                record = parse_json(record_path.read_bytes(), f'{RESULTS}/{arm}/prepare_record.json')
                preparation = {'file': f'{RESULTS}/{arm}/prepare_record.json', 'sha256': sha256_file(record_path),
                               'outcome': record.get('outcome') if isinstance(record, dict) else None,
                               'stop': record.get('stop') if isinstance(record, dict) else None}
            sets[plan_set] = {'index': None, 'preparation_record': preparation}
            continue
        index_bytes = index_path.read_bytes()
        index = parse_json(index_bytes, f'The {plan_set} plan index')
        require(isinstance(index, dict) and index.get('schema') == plans.SCHEMA_INDEX and
                index.get('plan_set') == plan_set and index.get('protocol_id') == PROTOCOL_ID and
                index.get('label') == LABEL, f'{plan_set}: the plan index has another schema, set, protocol or label.')
        record = index['not_planned_record']
        not_planned_bytes = read_file(symbolic(root, revpriv, record['file']), f'{plan_set} not-planned record')
        require(sha256_bytes(not_planned_bytes) == record['sha256'],
                f'{plan_set}: the not-planned record differs from the SHA-256 in the index.')
        not_planned = parse_json(not_planned_bytes, f'The {plan_set} not-planned record')
        require(isinstance(not_planned, dict) and not_planned.get('schema') == plans.SCHEMA_NOT_PLANNED and
                not_planned.get('plan_set') == plan_set, f'{plan_set}: the not-planned record has another schema or set.')
        first = launcher_record(root, arm, plan_set, FIRST_ATTEMPT)
        retries = retry_attempts(root, arm, plan_set)
        launchers = [first]+[launcher_record(root, arm, plan_set, name) for _, name in retries]
        for launcher in launchers[1:]:
            require(launcher['present'], f"{plan_set}: the technical retry {launcher['attempt']} has no launcher run "
                                         'record, so it may still run; close it out with run_e2.py --close-out.')
        require(not retries or first['present'], f'{plan_set}: a technical retry exists, but the first attempt has no '
                                                 'launcher run record; close it out with run_e2.py --close-out.')
        created = {entry['plan_id'] for entry in index['plans'] if entry.get('created')}
        # A launcher folder without its run record: the launcher may still run (a plan not yet started has no folder,
        # and a finished one has summary.json), so the set is analysed only when every created plan is named.
        require(first['present'] or not first['run_folder_present'] or created <= set(interrupted),
                f'{plan_set}: the launcher has started but written no run record, so it may still run. Close the '
                'attempt out with run_e2.py --close-out, or name every created plan of the set with --interrupted-run.')
        loaded = {}
        for entry in index['plans']:
            plan_id = entry['plan_id']
            require(plan_id not in loaded, f'{plan_set}: plan {plan_id} is listed twice.')
            if not entry.get('created'):
                loaded[plan_id] = {'entry': entry, 'plan': None, 'freeze': None, 'run': None, 'vector_dir': None,
                                   'attempts': []}
                continue
            plan_bytes = read_file(symbolic(root, revpriv, entry['plan']), f'{plan_id} plan')
            freeze_bytes = read_file(symbolic(root, revpriv, entry['freeze']), f'{plan_id} freeze')
            require(sha256_bytes(plan_bytes) == entry['plan_sha256'] and sha256_bytes(freeze_bytes) == entry['freeze_sha256'],
                    f'{plan_id}: the plan or freeze differs from the SHA-256 in the index.')
            outputs = entry['outputs']
            require(outputs['public'] == f'{RESULTS}/{arm}/{plan_id}', f'{plan_id}: unexpected run folder in the index.')
            vector_dir = symbolic(root, revpriv, outputs['native_vectors']) if outputs.get('native_vectors') else None
            # With the launcher's run record, every controller of the attempt has ended: a run without summary.json was
            # interrupted. Without it, the operator confirms each such plan with --interrupted-run.
            attempts = [{'attempt': FIRST_ATTEMPT, 'public': outputs['public'], 'launcher': first,
                         'operator_confirmed': plan_id in interrupted and not first['present'],
                         'run': load_run(symbolic(root, revpriv, outputs['public']), plan_id,
                                         first['present'] or plan_id in interrupted, plan_id),
                         'vector_dir': vector_dir}]
            for (number, name), launcher in zip(retries, launchers[1:], strict=True):
                public = f'{RESULTS}/{arm}/{plan_set}_{name}/{plan_id}'
                attempts.append({'attempt': name, 'public': public, 'launcher': launcher, 'operator_confirmed': False,
                                 'run': load_run(Path(root)/public, plan_id, True, f'{plan_id} ({name})'),
                                 'vector_dir': None if vector_dir is None else
                                 Path(revpriv)/plan_set/name/'vectors'/plan_id})
            loaded[plan_id] = {'entry': entry, 'plan': parse_json(plan_bytes, f'{plan_id} plan'),
                               'freeze': parse_json(freeze_bytes, f'{plan_id} freeze'), 'run': attempts[0]['run'],
                               'vector_dir': vector_dir, 'attempts': attempts}
        attempted = first['run_folder_present'] or bool(retries) or any(
            attempt['run'] is not None for value in loaded.values() for attempt in value['attempts'])
        sets[plan_set] = {'index': index, 'index_sha256': sha256_bytes(index_bytes), 'not_planned': not_planned,
                          'plans': loaded, 'launcher': first, 'launchers': launchers,
                          'retries': [name for _, name in retries], 'attempted': attempted}
    return sets


def attempt_state(attempt_data, slot):
    """The state of one planned slot in one attempt alone: its ledger row, its start, or nothing."""
    if slot in attempt_data['records']:
        return record_state(attempt_data['records'][slot])
    if slot in attempt_data['starts']:
        return 'started_without_record', 'attempt_start_without_ledger_row'
    return None


def launcher_comparison(sets, slots):
    """The final-state tallies of each launcher run record (first attempt and technical retries) against this
    analysis, in the same terms (E2-AN01): final_state_counts against the tally of the slots through that attempt
    (precedence across attempts); attempt_final_state_counts against that attempt alone, for information."""
    out = {}
    for name, data in sets.items():
        if not data.get('index'):
            continue
        own = [slot for slot in slots if slot['plan_set'] == name]
        attempts = []
        for position, launcher in enumerate(data.get('launchers') or [data.get('launcher') or {'present': False}]):
            through, alone = {state: 0 for state in FINAL_STATES}, {state: 0 for state in FINAL_STATES}
            for slot in own:
                states = slot.get('_attempt_states')
                if states is None:
                    through[slot['final_state']] += 1
                    alone[slot['final_state']] += 1
                    continue
                window = states[:position+1]
                row = next((value for value in window if value is not None and value[0] != 'started_without_record'),
                           None)
                started = any(value is not None for value in window)
                through[row[0] if row else 'started_without_record' if started else 'unstarted'] += 1
                value = states[position] if position < len(states) else None
                alone[value[0] if value else 'unstarted'] += 1
            # run_e2.py: final_state_counts counts every slot of the set once by the precedence across attempts (for a
            # first attempt, its own counts); attempt_final_state_counts counts the plans the attempt ran, alone. The
            # first is compared and footnoted; the second is compared for information only, because an attempt that
            # reruns some plans does not count the others.
            recorded = launcher.get('final_state_counts') if launcher.get('present') else None
            recorded_alone = launcher.get('attempt_final_state_counts') if launcher.get('present') else None
            agree = all(recorded.get(state, 0) == through[state] for state in FINAL_STATES) \
                if isinstance(recorded, dict) else None
            attempts.append({**{key: value for key, value in launcher.items()
                                if key not in ('final_state_counts', 'attempt_final_state_counts')},
                             'launcher_final_state_counts': recorded,
                             'launcher_attempt_final_state_counts': recorded_alone,
                             'analysis_final_state_counts_through_attempt': through,
                             'analysis_final_state_counts_attempt_alone': alone, 'agree': agree,
                             'basis': None if agree is None else 'through_attempt',
                             'attempt_alone_agree': all(recorded_alone.get(state, 0) == alone[state]
                                                        for state in FINAL_STATES)
                             if isinstance(recorded_alone, dict) else None})
        out[name] = {'table': TABLE_OF_SET[name], 'attempts': attempts,
                     'agree': None if all(value['agree'] is None for value in attempts)
                     else all(value['agree'] is not False for value in attempts)}
    return out


def expected_sources(freeze, engine):
    files = freeze.get('files') or {}
    names = ('evidence', 'operators', 'numerics', engine, 'physical_contracts', 'sampling_contracts')
    return {name: files.get(('software/' if name.endswith('_contracts') else 'radaccord/')+name+'.py') for name in names}


def same_number(a, b):
    if a is None or b is None:
        return a is None and b is None
    return number(a) and number(b) and float(a) == float(b)


def verify_run(plan_set, index, entry, plan, freeze, run, planned, label=None):
    """The checks of the frozen aggregator and the E2 run settings for one attempt of a plan (label names the plan and,
    for a technical retry, the attempt in messages); slot -> (start, record)."""
    plan_id, engine = label or entry['plan_id'], entry['engine']
    if run is None:
        return {}, {}, {'run_present': False, 'summary_present': False, 'interrupted_confirmed': False,
                        'truncated': []}
    state = {'run_present': True, 'summary_present': run['summary'] is not None,
             'interrupted_confirmed': run['interrupted_confirmed'], 'truncated': sorted(run.get('truncated') or {})}
    if run['metadata'] is None:
        return {}, {}, state
    metadata = run['metadata']
    require(metadata.get('schema_version') == HARNESS_SCHEMA and metadata.get('mode') == 'coverage' and
            metadata.get('engine') == engine and metadata.get('planned') == len(planned),
            f'{plan_id}: the run metadata name another schema, mode, engine or number of slots.')
    require(metadata.get('plan_sha256') == entry['plan_sha256'] and metadata.get('freeze_sha256') == entry['freeze_sha256'],
            f'{plan_id}: the run is not bound to the plan and freeze of the index.')
    revision = metadata.get('revision') or {}
    require(revision.get('protocol_id') == PROTOCOL_ID and revision.get('label') == LABEL and
            revision.get('revision_freeze_sha256') == FREEZE_SHA256 and
            revision.get('harness_sha256') == index['harness']['sha256'],
            f'{plan_id}: the run metadata name another protocol, label, revision freeze or harness than the index.')
    settings = entry['run_settings']
    options = revision.get('options')
    if options is None:
        # A harness without the Section 1.4 options can only have run label 1 without the watchdog.
        require(settings['roi_label'] == 1 and settings['memory_cap_mib'] is None,
                f'{plan_id}: the run records no ROI label or memory cap, but the plan needs them.')
    else:
        require(options.get('label') == settings['roi_label'] and same_number(options.get('memory_cap_mib'),
                                                                           settings['memory_cap_mib']) and
                options.get('perturbation') is None and options.get('e4_session') in (False, None),
                f'{plan_id}: the run used another ROI label, memory cap or option than the run settings of the index.')
    require(revision.get('native_vectors_retained') is bool(settings['retain_native_vectors']) and
            same_number(revision.get('timeout_seconds_per_pair'), settings['timeout_seconds_per_pair']),
            f'{plan_id}: the run kept vectors or used a timeout other than the run settings of the index.')
    require(run['planned_slots'] == planned, f'{plan_id}: planned_slots.json differs from the frozen planned slots.')
    maps = []
    for rows, name in ((run['starts'], 'attempt start'), (run['cases'], 'ledger record')):
        found = {}
        for row in rows:
            slot = row.get('slot')
            require(type(slot) is int and 0 <= slot < len(planned) and slot not in found and
                    all(row.get(field) == value for field, value in planned[slot].items()),
                    f'{plan_id}: an {name} is duplicated or differs from its planned slot.')
            found[slot] = row
        maps.append(found)
    starts, records = maps
    require(set(records) <= set(starts), f'{plan_id}: a ledger record has no attempt start.')
    sources = expected_sources(freeze, engine)
    version = ((freeze.get('environments') or {}).get(engine) or {}).get('packages', {}).get(engine)
    for slot, record in records.items():
        require(type(record.get('completed')) is bool, f'{plan_id}: slot {slot} has no explicit completion value.')
        if settings['roi_label'] != 1:
            require(record.get('revision_label') == settings['roi_label'], f'{plan_id}: slot {slot} names another label.')
        if record['completed']:
            report = record.get('report') or {}
            checker = report.get('checker') or {}
            require(report.get('status') in STATES and type(record.get('native_values_unchanged')) is bool and
                    checker.get('source_sha256') == sources and
                    checker.get('implementation_sha256') == config_digest(sources),
                    f'{plan_id}: completed slot {slot} lacks valid frozen implementation evidence.')
            require(report.get('engine') == {'name': engine, 'version': version},
                    f'{plan_id}: completed slot {slot} used an unexpected engine version.')
    if run['summary'] is not None:
        require(run['summary'].get('records_sha256') == run['hashes'].get('cases.jsonl'),
                f'{plan_id}: the ledger differs from the SHA-256 in summary.json.')
    return starts, records, state


def record_state(record):
    if record.get('completed') is True:
        return 'completed', None
    code = record.get('reason_code')
    if code == 'worker_timeout':
        return 'timeout', code
    return 'failed', code or 'reason_code_missing'


def slot_flags(flags, input_id, workflow):
    return [flag['flag'] for flag in flags if flag.get('input_id') == input_id and
            (flag.get('workflows') is None or workflow in flag['workflows'])]


def build_slots(sets, planned_slots, expected_totals):
    """Every intention-to-evaluate slot of the planned sets, with its final state (Section 1.5 item 1) and the attempt
    whose record it takes (E2-AN02: the first attempt's ledger row, otherwise the earliest technical retry's)."""
    slots, runs = [], {}
    for plan_set in plans.PLAN_SETS:
        data = sets.get(plan_set) or {}
        index = data.get('index')
        if index is None:
            continue
        status = index.get('status_label')
        not_executed_time = data.get('not_executed_time') is True
        by_plan = {}
        for entry in data['not_planned']['slots']:
            by_plan.setdefault(entry['plan_id'], []).append(entry)
        require(set(by_plan) <= {entry['plan_id'] for entry in index['plans']},
                f'{plan_set}: the not-planned record names a plan that is not in the index.')
        launchers = [value for value in data.get('launchers') or [] if value.get('present')]
        for entry in index['plans']:
            plan_id, engine = entry['plan_id'], entry['engine']
            loaded = data['plans'][plan_id]
            excluded = by_plan.get(plan_id, [])
            require(len(excluded) == entry['not_planned_pairs'], f'{plan_id}: not-planned slots differ from the index.')
            common = {'plan_set': plan_set, 'arm': plans.ARM_FOLDER[plan_set], 'plan_id': plan_id, 'engine': engine,
                      'collection': entry['collection'], 'roi_label': entry['roi_label'], 'status_label': status}
            if loaded['plan'] is not None:
                plan = loaded['plan']
                require(plan['revision']['plan_id'] == plan_id and plan['revision']['run_settings'] == entry['run_settings'],
                        f'{plan_id}: the plan names another plan id or run settings than the index.')
                planned = planned_slots(plan, engine)
                require(len(planned) == entry['planned_pairs'] == entry.get('planned_slots'),
                        f'{plan_id}: the frozen planned slots differ from the index.')
                units = {unit['input_id']: unit for unit in plan['revision']['units']}
                attempts = loaded.get('attempts') or [{'attempt': FIRST_ATTEMPT, 'run': loaded['run'], 'launcher': {},
                                                       'vector_dir': loaded['vector_dir'], 'operator_confirmed': False}]
                verified = []
                for attempt in attempts:
                    label = plan_id if attempt['attempt'] == FIRST_ATTEMPT else f"{plan_id} ({attempt['attempt']})"
                    starts, records, state = verify_run(plan_set, index, entry, plan, loaded['freeze'], attempt['run'],
                                                        planned, label)
                    launcher = attempt.get('launcher') or {}
                    interrupted = bool(launcher.get('run_interrupted')) or (
                        bool(attempt.get('operator_confirmed')) and state['run_present'] and not state['summary_present'])
                    verified.append({'attempt': attempt['attempt'], 'starts': starts, 'records': records, 'state': state,
                                     'vector_dir': attempt.get('vector_dir'), 'launcher': launcher,
                                     'run_interrupted': interrupted, 'run': attempt['run']})
                first = verified[0]
                runs[plan_id] = dict(first['state'], plan_set=plan_set, planned=len(planned), started=len(first['starts']),
                                     recorded=len(first['records']), hashes=(first['run'] or {}).get('hashes', {}),
                                     attempts=[{'attempt': value['attempt'], 'run_present': value['state']['run_present'],
                                                'summary_present': value['state']['summary_present'],
                                                'started': len(value['starts']), 'recorded': len(value['records']),
                                                'truncated_final_line': sorted((value['run'] or {}).get('truncated') or {}),
                                                'run_interrupted': value['run_interrupted'],
                                                'hashes': (value['run'] or {}).get('hashes', {})} for value in verified])
                for planned_slot in planned:
                    position = planned_slot['slot']
                    unit = units[planned_slot['input_id']]
                    taken = next((value for value in verified if position in value['records']), None)
                    started = next((value for value in verified if position in value['starts']), None)
                    record = None
                    if taken is not None:
                        record = taken['records'][position]
                        final, code = record_state(record)
                    elif started is not None:
                        taken = started
                        final, code = 'started_without_record', 'attempt_start_without_ledger_row'
                    else:
                        final = 'unstarted'
                        ran = [value for value in verified if value['state']['run_present']]
                        if ran:
                            taken = ran[-1]
                            code = (taken['launcher'].get('stop_reason') if taken['run_interrupted'] else None) or \
                                'not_started'
                        elif not_executed_time:
                            code = 'not_executed_time'
                        else:
                            stopped = [value for value in launchers if value.get('run_interrupted')]
                            code = (stopped[-1].get('stop_reason') if stopped and stopped[-1] is launchers[-1]
                                    else None) or 'run_not_started'
                    interrupted = taken['run_interrupted'] if taken is not None else \
                        bool(launchers) and bool(launchers[-1].get('run_interrupted'))
                    slots.append(dict(common, workflow=planned_slot['workflow'], input_id=planned_slot['input_id'],
                                      source_id=unit['source_id'], extent=unit['extent'], context_mm=unit['context_mm'],
                                      selection_rank=unit.get('selection_rank'), harness_slot=position,
                                      final_state=final, reason_code=code, reason=None, rule=None, source_eligible=True,
                                      detailed_reason_codes=None,
                                      flags=slot_flags(plan['revision'].get('flags') or [], planned_slot['input_id'],
                                                       planned_slot['workflow']),
                                      released_image_shared_with=unit.get('released_image_shared_with'),
                                      labels=unit.get('labels'), started=started is not None,
                                      attempt=None if taken is None else taken['attempt'],
                                      run_label='run_interrupted' if interrupted else None,
                                      _record=record, _vector_dir=None if taken is None else taken['vector_dir'],
                                      _unit=unit,
                                      _attempt_states=[attempt_state(value, position) for value in verified]))
            else:
                require(entry['planned_pairs'] == 0, f'{plan_id}: a plan that was not created has planned pairs.')
            for item in excluded:
                require(item['final_state'] in ('not_attempted', 'not_constructible'),
                        f'{plan_id}: a not-planned slot has the final state {item["final_state"]}.')
                slots.append(dict(common, workflow=item['workflow'], input_id=item['input_id'], source_id=item['source_id'],
                                  extent=item['extent'], context_mm=item['context_mm'],
                                  selection_rank=item.get('selection_rank'), harness_slot=None,
                                  final_state=item['final_state'], reason_code=item.get('reason_code'),
                                  reason=item.get('reason'), rule=item.get('rule'),
                                  source_eligible=item.get('source_eligible'),
                                  detailed_reason_codes=item.get('detailed_reason_codes'), flags=item.get('flags') or [],
                                  released_image_shared_with=None, labels=None, started=False, attempt=None,
                                  run_label=None, _record=None, _vector_dir=None, _unit=None, _attempt_states=None,
                                  memory_rule={key: item[key] for key in ('source_mvox', 'predicted_peak_mib',
                                                                         'slope_mib_per_mvox', 'cap_mib')
                                               if key in item} or None))
        own = [slot for slot in slots if slot['plan_set'] == plan_set]
        totals = index['denominators']
        require(len(own) == totals['intention_to_evaluate_pairs'] and
                sum(slot['harness_slot'] is not None for slot in own) == totals['planned_pairs'],
                f'{plan_set}: the slots do not add up to the denominators of the index.')
        intention, planned_total = expected_totals.get(plan_set, (None, None))
        if plan_set == 'E2e_prostate' and intention is None and (index.get('prepared') or {}).get('training_pairs_listed'):
            intention = 12*index['prepared']['training_pairs_listed']
        require((intention is None or totals['intention_to_evaluate_pairs'] == intention) and
                (planned_total is None or totals['planned_pairs'] == planned_total),
                f'{plan_set}: the denominators differ from Section 7 and Appendix B.4.')
    keys = [(slot['plan_set'], slot['engine'], slot['input_id'], slot['workflow'], slot['roi_label']) for slot in slots]
    require(len(set(keys)) == len(keys), 'Two intention-to-evaluate slots have the same identity.')
    return slots, runs


# ---------------------------------------------------------------------------------------------
# E0b reference
# ---------------------------------------------------------------------------------------------

def verify_e0b(gate_bytes, ledger_bytes, expected_gate_sha256=E0B_GATE_SHA256, expected_slots=E0B_SLOTS):
    require(sha256_bytes(gate_bytes) == expected_gate_sha256, 'The E0b gate record differs from the committed record.')
    gate = parse_json(gate_bytes)
    require(gate.get('protocol_gate_pass') == expected_slots and gate.get('slots_total') == expected_slots,
            'The E0b gate record does not pass every slot.')
    for engine, data in ledger_bytes.items():
        require(sha256_bytes(data) == gate['engines'][engine]['e0b_cases_sha256'],
                'An E0b ledger differs from the SHA-256 recorded in the E0b gate record.')
    return gate


def e0b_reference(gate, ledgers, vector_dir):
    """(engine, input_id, workflow) -> E0b slot (gate row, record, vector of a usable spread unit) and the spread
    groups (engine|collection|workflow -> realised arm-B values of the usable spread units)."""
    slots, groups = {}, {}
    for row in gate['slots']:
        record = ledgers[row['engine']].get(row['slot'])
        require(record is not None and (record.get('slot'), record.get('input_id'), record.get('workflow')) ==
                (row['slot'], row['input_id'], row['workflow']), 'An E0b ledger row does not belong to its gate row.')
        payload = None
        if row.get('usable_spread_unit'):
            payload, reason = load_vector(Path(vector_dir)/row['engine'], record, f"E0b {row['engine']} slot {row['slot']}")
            require(payload is not None, 'An E0b usable spread unit has no stored vector.')
        slots[(row['engine'], row['input_id'], row['workflow'])] = {'row': row, 'record': record, 'payload': payload}
        group = groups.setdefault(f"{row['engine']}|{row['collection']}|{row['workflow']}",
                                  {'planned': 0, 'usable': [], 'unusable': [], 'values': {}})
        group['planned'] += 1
        if payload is None:
            group['unusable'].append(row['input_id'])
            continue
        group['usable'].append(row['input_id'])
        for name, value in feature_entries(payload['arms']['B']).items():
            group['values'].setdefault(name, []).append(scalar(value))
    return slots, groups


def group_iqr(group):
    """feature -> {'iqr', 'q1', 'q3', 'n', 'status'}; status 'ok', 'zero', 'nonfinite' or 'missing'."""
    out = {}
    for name in sorted(group['values']):
        values = group['values'][name]
        if len(values) != len(group['usable']):
            out[name] = {'iqr': None, 'n': len(values), 'status': 'missing'}
        elif not all(math.isfinite(value) for value in values):
            out[name] = {'iqr': None, 'n': len(values), 'status': 'nonfinite'}
        else:
            q1, q3 = quartiles(values)
            out[name] = {'iqr': q3-q1, 'q1': q1, 'q3': q3, 'n': len(values), 'status': 'ok' if q3-q1 > 0 else 'zero'}
    return out


# ---------------------------------------------------------------------------------------------
# Slot views
# ---------------------------------------------------------------------------------------------

def report_of(slot):
    record = slot.get('_record')
    return (record or {}).get('report') if record and record.get('completed') else None


def pair_state(slot):
    report = report_of(slot)
    return report.get('status') if report else None


def checkpoints_of(report):
    return list((report or {}).get('checkpoints') or [])


def checkpoint_key(name):
    return CHECKPOINT_DECLARATION.get(name, name)


def ac_online(record):
    """True if the AC line was online before and after the worker, False if it was not, None if unknown."""
    window = (record or {}).get('revision_worker_window') or {}
    states = [((window.get(key) or {}).get('ac_line') if (window.get(key) or {}).get('available') else None)
              for key in ('power_before', 'power_after')]
    if any(value == 'offline' for value in states):
        return False
    return True if all(value == 'online' for value in states) else None


def memory_record(record):
    record = record or {}
    watchdog = record.get('revision_memory_watchdog') or {}
    return {'worker_peak_mib': mib((record.get('pair_peak_memory_after') or {}).get('bytes')),
            'watchdog_tree_peak_mib': mib(watchdog.get('peak_working_set_bytes')),
            'watchdog_cap_exceeded': watchdog.get('cap_exceeded') if watchdog else None}


def timing_record(record):
    record = record or {}
    report = record.get('report') if record.get('completed') else None
    return {'worker_wall_seconds': record.get('worker_wall_seconds') if finite(record.get('worker_wall_seconds')) else None,
            'audited_arm_seconds': (report or {}).get('elapsed_seconds') if finite((report or {}).get('elapsed_seconds'))
            else None, 'ac_line_online_throughout': ac_online(record) if record else None}


def obligation_counts(checkpoints):
    """The counts of the frozen aggregator, with the checkpoints lacking each field counted as field absent."""
    coverage = Counter((row['coverage'].get('status', 'unavailable') if isinstance(row['coverage'], dict)
                        else 'unavailable') for row in checkpoints if 'coverage' in row)
    reuse = Counter((row['feature_reuse'].get('decision', 'unavailable') if isinstance(row['feature_reuse'], dict)
                     else 'unavailable') for row in checkpoints if 'feature_reuse' in row)
    return {'checkpoint_count': len(checkpoints),
            'checkpoint_outcomes': {state: sum(row.get('status') == state for row in checkpoints) for state in STATES},
            'reported_coverage_obligations': dict(sorted(coverage.items())),
            'coverage_field_absent': sum('coverage' not in row for row in checkpoints),
            'reported_reuse_obligations': dict(sorted(reuse.items())),
            'reuse_field_absent': sum('feature_reuse' not in row for row in checkpoints)}


def reason_label(slot):
    reason = slot['reason_code'] or slot['rule']
    return f"{slot['final_state']} ({reason})" if reason else slot['final_state']


def source_outcome(slot):
    """The source or preparation outcome of one slot, in the terms of the frozen aggregate."""
    if slot['harness_slot'] is not None:
        return 'prepared_and_verified' if slot['extent'] in ('crop', 'context_crop') else 'input_ready'
    return {'source_eligibility': 'source_excluded', 'preparation_failure': 'preparation_failed',
            'label_eligibility': 'label_ineligible', 'memory_rule_appendix_B4': 'input_ready'}.get(slot['rule'], 'other')


def group_summary(slots):
    """The group record of the frozen aggregate (scripts/build_prospective_plans.py summarize), with the E2 final
    states and the checkpoints that lack each obligation field."""
    complete = [slot for slot in slots if slot['final_state'] == 'completed']
    recorded = [slot for slot in slots if slot.get('_record') is not None]
    checkpoints = [row for slot in complete for row in checkpoints_of(report_of(slot))]
    not_completed = Counter(reason_label(slot) for slot in slots if slot['final_state'] != 'completed')
    outcomes = Counter(source_outcome(slot) for slot in slots)
    return {'intention_to_evaluate_pairs': len(slots),
            'selected_volume_slots': len(slots),
            'source_eligible_volume_slots': sum(slot['source_eligible'] is True for slot in slots),
            'prepared_volume_slots': outcomes.get('prepared_and_verified', 0)+outcomes.get('input_ready', 0),
            'source_or_preparation_outcomes': dict(sorted(outcomes.items())),
            'native_planned_pairs': sum(slot['harness_slot'] is not None for slot in slots),
            'not_native_planned_pairs': sum(slot['harness_slot'] is None for slot in slots),
            'attempted_pairs': sum(bool(slot['started']) for slot in slots),
            'recorded_pairs': len(recorded),
            'completed_pairs': len(complete),
            'exact_preservation_pairs': sum((slot['_record'] or {}).get('native_values_unchanged') is True for slot in complete),
            'failed_recorded_pairs': len(recorded)-len(complete),
            'started_without_record_pairs': sum(slot['final_state'] == 'started_without_record' for slot in slots),
            'unstarted_pairs': sum(slot['final_state'] == 'unstarted' for slot in slots),
            'final_states': {state: sum(slot['final_state'] == state for slot in slots) for state in FINAL_STATES},
            'not_completed': sum(not_completed.values()), 'not_completed_reasons': dict(sorted(not_completed.items())),
            'slots_by_attempt': dict(sorted(Counter(slot.get('attempt') or 'none' for slot in slots).items())),
            'run_interrupted_pairs': sum(slot.get('run_label') == 'run_interrupted' for slot in slots),
            'relationship_outcomes': {state: sum(pair_state(slot) == state for slot in complete) for state in STATES},
            **obligation_counts(checkpoints)}


def state_counts(outcomes):
    return '/'.join(str(outcomes.get(state, 0)) for state in STATES)


def counts_text(mapping):
    return '; '.join(f'{key}: {value}' for key, value in mapping.items()) if mapping else 'none'


def sort_key(slot):
    return (SET_ORDER.get(slot['plan_set'], 99), COLLECTION_ORDER.get(slot['collection'], 9), slot.get('context_mm') or 0,
            slot['roi_label'], ENGINES.index(slot['engine']), WORKFLOW_ORDER.get(slot['workflow'], 9),
            slot.get('selection_rank') or 0, slot['input_id'])


def public_slot(slot):
    return {key: value for key, value in slot.items() if not key.startswith('_')}


# ---------------------------------------------------------------------------------------------
# Predictions (E2-P)
# ---------------------------------------------------------------------------------------------

def one_of(mapping, keys, what, required=True):
    given = [key for key in keys if key in mapping]
    if len(given) > 1:
        raise PredictionError(f'{what} is given more than once ({", ".join(given)}).')
    if not given:
        if required:
            raise PredictionError(f'{what} is missing.')
        return None
    return mapping[given[0]]


def predicted_state(value, what):
    state = None
    if isinstance(value, str):
        text = value.strip()
        state = STATE_ALIASES.get(text) or STATE_ALIASES.get(text.lower()) or             (STATE_ALIASES.get(text.upper()) if len(text) == 1 else None)
    if state is None:
        raise PredictionError(f'{what} is not a state.')
    if state == 'violated':
        raise PredictionError(f'{what} predicts a violation, which E2-P never predicts.')
    return state


def predicted_count(entry, keys, what):
    value = one_of(entry, keys, what, required=False)
    if value is not None and not count(value):
        raise PredictionError(f'{what} is not a non-negative integer.')
    return value


def parse_prediction(entry, plan_info):
    """One prediction entry: its slot key and its predicted states and counts."""
    if not isinstance(entry, dict):
        raise PredictionError('a prediction entry is not an object.')
    plan_id = entry.get('plan_id')
    if plan_id is not None:
        if plan_id not in plan_info:
            raise PredictionError(f'plan_id {plan_id!r} is not a plan of any index.')
        info = plan_info[plan_id]
        for key, value in (('plan_set', info['plan_set']), ('engine', info['engine'])):
            if key in entry and entry[key] != value:
                raise PredictionError(f'{key} differs from the plan {plan_id}.')
        label = one_of(entry, ('roi_label', 'label'), 'roi_label', required=False)
        if label is not None and label != info['roi_label']:
            raise PredictionError(f'roi_label differs from the plan {plan_id}.')
        plan_set, engine, label = info['plan_set'], info['engine'], info['roi_label']
    else:
        plan_set, engine = entry.get('plan_set'), entry.get('engine')
        if plan_set not in plans.PLAN_SETS or engine not in ENGINES:
            raise PredictionError('the entry names neither a plan_id nor a known plan_set and engine.')
        label = one_of(entry, ('roi_label', 'label'), 'roi_label', required=False)
        if label is None:
            if plan_set.startswith('E2e'):
                raise PredictionError('an E2e entry without plan_id must give roi_label.')
            label = 1
    input_id, workflow = entry.get('input_id'), entry.get('workflow')
    if not isinstance(input_id, str) or not isinstance(workflow, str):
        raise PredictionError('input_id or workflow is missing.')
    slot = entry.get('slot')
    if slot is not None and type(slot) is not int:
        raise PredictionError('slot is not an integer.')
    identity = (plan_set, engine, input_id, workflow, label)
    grids, tie = {}, entry.get('tie_plane_rule')
    if 'prediction' in entry or 'planned' in entry:
        # The layout of predict_states.py: a slot entry with "planned" and "final_state", and its prediction nested.
        if entry.get('planned') is False:
            return {'key': identity, 'kind': 'carried_over', 'final_state': entry.get('final_state'),
                    'harness_slot': slot}
        body = entry.get('prediction')
        if body is None:
            return {'key': identity, 'kind': 'not_predicted', 'final_state': entry.get('final_state'),
                    'reason_code': entry.get('reason_code'), 'harness_slot': slot}
        if not isinstance(body, dict):
            raise PredictionError('the prediction is not an object.')
        if 'predicted_pair_state' in entry and entry['predicted_pair_state'] != body.get('pair_state'):
            raise PredictionError('predicted_pair_state differs from the pair state of the prediction.')
        entry = body
        for grid in body.get('grids') or []:
            if isinstance(grid, dict) and type(grid.get('grid')) is int:
                grids[grid['grid']] = grid
        tie = body.get('tie_rule')
    pair = predicted_state(one_of(entry, PAIR_STATE_KEYS, 'the predicted pair state'), 'the predicted pair state')
    container = one_of(entry, CHECKPOINT_CONTAINERS, 'the predicted checkpoints', required=False)
    items = []
    if container is None:
        # Only the pair state is predicted: the agreement is computed, the entry is listed as lacking its checkpoints.
        items = []
    elif isinstance(container, dict):
        items = [(name, value) for name, value in container.items()]
    elif isinstance(container, list):
        for value in container:
            if not isinstance(value, dict):
                raise PredictionError('a predicted checkpoint is not an object.')
            items.append((one_of(value, CHECKPOINT_NAME_KEYS, 'a checkpoint name'), value))
    else:
        raise PredictionError('the predicted checkpoints are neither a list nor an object.')
    checkpoints = {}
    for name, value in items:
        if not isinstance(name, str):
            raise PredictionError('a checkpoint name is not a string.')
        key = checkpoint_key(name)
        if key in checkpoints:
            raise PredictionError(f'checkpoint {name} is predicted twice.')
        if isinstance(value, str):
            value = {'state': value}
        if not isinstance(value, dict):
            raise PredictionError(f'checkpoint {name} is neither a state nor an object.')
        declaration = value.get('declaration')
        face = predicted_count(value, FACE_KEYS, f'the support-face count of {name}')
        grid = grids.get(value.get('grid')) if type(value.get('grid')) is int else None
        # analyse() amb_int & edge is a support-face count only when the image is not sampled by nearest neighbour;
        # with nearest neighbour, edge also holds the tie planes.
        declared = value.get('declaration') if isinstance(value.get('declaration'), dict) else {}
        interpolation = (grid or {}).get('interpolation') or declared.get('interpolation')
        if interpolation == 'nearest':
            face = None
        elif grid is not None and face is None and interpolation is not None:
            face = grid.get('ambiguous_intensity_on_support_face_or_tie')
            if face is not None and not count(face):
                raise PredictionError(f'the support-face count of {name} is not a non-negative integer.')
        sha = (grid or {}).get('declaration_sha256') or value.get('declaration_sha256')
        checkpoints[key] = {
            'name': name, 'state': predicted_state(one_of(value, CHECKPOINT_STATE_KEYS, f'the state of {name}'),
                                                   f'the state of {name}'),
            'ambiguous_roi_voxels': predicted_count(value, ROI_KEYS, f'the ambiguous ROI count of {name}'),
            'ambiguous_intensity_voxels': predicted_count(value, INTENSITY_KEYS, f'the ambiguous intensity count of {name}'),
            'support_face_ambiguous_intensity_voxels': face,
            'declaration': declaration if isinstance(declaration, dict) else None,
            'declaration_sha256': sha if isinstance(sha, str) and re.fullmatch('[0-9a-f]{64}', sha) else None}
    return {'key': identity, 'kind': 'prediction', 'pair_state': pair, 'checkpoints': checkpoints, 'harness_slot': slot,
            'tie_plane_rule': tie}


def aggregate_predicted(states):
    for state in ('unavailable', 'indeterminate'):
        if state in states:
            return state
    return 'satisfied' if states and all(state == 'satisfied' for state in states) else 'unavailable'


def prediction_consistency(engine, prediction):
    """The Section 7.1 rules applied to the prediction's own counts."""
    checkpoints = prediction['checkpoints']
    if not checkpoints:
        return ['checkpoints_missing']
    problems = []
    if aggregate_predicted([value['state'] for value in checkpoints.values()]) != prediction['pair_state']:
        problems.append('pair_state_does_not_follow_checkpoint_states')
    loaded = checkpoints.get('loaded_input', {})
    blanket = engine == 'pyradiomics' and (loaded.get('ambiguous_roi_voxels') or 0) > 0
    for key, value in checkpoints.items():
        if engine == 'pyradiomics' and key.startswith('feature_input:'):
            expected = 'unavailable' if blanket else None
            if blanket and value['state'] != 'unavailable':
                problems.append(f'{key}_not_unavailable_under_the_blanket_rule')
            if expected is not None:
                continue
        roi, intensity = value['ambiguous_roi_voxels'], value['ambiguous_intensity_voxels']
        if roi is None or intensity is None:
            if value['state'] != 'unavailable':
                problems.append(f'{key}_counts_missing')
            continue
        expected = 'indeterminate' if roi > 0 or intensity > 0 else 'satisfied'
        if value['state'] != expected:
            problems.append(f'{key}_state_does_not_follow_its_counts')
    return problems


def prediction_entries(document, plan_info):
    """The slot entries of the file: one list under "slots" or "predictions", or lists nested by plan or plan set
    under "plans" or "plan_sets" (the outer key then gives plan_id or plan_set unless the entry gives it)."""
    container = one_of(document, PREDICTION_CONTAINERS, 'the list of slot predictions', required=False)
    if container is not None:
        # predict_states.py also writes a "plan_sets" object of per-set records; the slot list is read alone.
        if not isinstance(container, list):
            raise PredictionError('the slot predictions are not a list.')
        return container
    nested = one_of(document, NESTED_CONTAINERS, 'the predictions by plan', required=False)
    if not isinstance(nested, dict):
        raise PredictionError('the list of slot predictions is missing.')
    entries = []
    for key, value in nested.items():
        items = one_of(value, PREDICTION_CONTAINERS, f'the slot predictions of {key}') if isinstance(value, dict) else value
        if not isinstance(items, list):
            raise PredictionError(f'the slot predictions of {key} are not a list.')
        name = 'plan_id' if key in plan_info else 'plan_set' if key in plans.PLAN_SETS else None
        if name is None:
            raise PredictionError(f'{key} is neither a plan nor a plan set.')
        for item in items:
            entries.append(dict(item, **{name: item.get(name, key)}) if isinstance(item, dict) else item)
    for name in EXTRA_CONTAINERS:
        items = document.get(name)
        if items is None:
            continue
        if not isinstance(items, list):
            raise PredictionError(f'{name} is not a list.')
        entries += items
    return entries


def memo_records(entry):
    """The memo records of numerics._gradient_limits in one E2-P slot entry (decision 7, E2P-R04) and the number of
    grids its prediction declares: one record per grid where every grid summary of the prediction holds one (on the
    summary or under its 'memo' key), otherwise the entry's own memo records ('memo': a list of per-grid records or one
    object), otherwise every object of the entry that holds memo_calls, memo_hits, memo_entries or memo_verified."""
    def holds(value):
        return isinstance(value, dict) and any(key in value for key in MEMO_KEYS)

    def own(grid):
        return grid if holds(grid) else grid.get('memo') if holds(grid.get('memo')) else None
    body = entry.get('prediction') if isinstance(entry.get('prediction'), dict) else entry
    grids = [grid for grid in body['grids'] if isinstance(grid, dict)] if isinstance(body.get('grids'), list) else []
    on_grids = [own(grid) for grid in grids]
    if grids and all(record is not None for record in on_grids):
        return on_grids, len(grids)
    memo = entry.get('memo')
    listed = [value for value in (memo if isinstance(memo, list) else [memo]) if holds(value)]
    if listed:
        return listed, len(grids)
    found, stack = [], [entry]
    while stack:
        value = stack.pop()
        if isinstance(value, dict):
            if holds(value):
                found.append(value)
            stack.extend(item for key, item in value.items() if key not in ('declaration', 'declarations'))
        elif isinstance(value, list):
            stack.extend(value)
    return found, len(grids)


def concurrent_workers(entry):
    """The concurrent E2-P workers recorded for one item (decision 2): an integer, or the first count of a concurrency
    object (workers_max, concurrent_workers, workers, observed_concurrent_workers, max_concurrent_workers,
    workers_at_start); None when none is recorded."""
    concurrency = entry.get('concurrency')
    if count(concurrency):
        return concurrency
    if isinstance(concurrency, dict):
        return next((concurrency[key] for key in ('workers_max', 'concurrent_workers', 'workers',
                                                  'observed_concurrent_workers', 'max_concurrent_workers',
                                                  'workers_at_start') if count(concurrency.get(key))), None)
    return None


def memo_status(entry):
    """E2-AN04: 'verified' when every memo record of the entry has memo_verified true and every grid of the prediction
    has one; 'not_verified' when a record does not or a grid has none; 'not_recorded' when the prediction declares
    grids and the entry holds no memo record; 'no_grid' when it declares no grid and holds no memo record (a
    prediction without grid summaries, whose memo cannot be shown either way)."""
    found, grids = memo_records(entry)
    if not found:
        return 'not_recorded' if grids else 'no_grid'
    if any(record.get('memo_verified') is not True for record in found) or len(found) < grids:
        return 'not_verified'
    return 'verified'


def e2p_work_items(document):
    """The E2-P work items of the predictions file in E2-P terms (E2P_READINGS; decision 2 and 7): final state and
    reason code (memo_verification_failed included), attempt, memo counts per grid, concurrent workers and the serial
    flag per item, power, and the header data types of the sources. Descriptive only."""
    entries = []
    for container in ('plans', 'plan_sets'):
        value = document.get(container) if isinstance(document, dict) else None
        if isinstance(value, dict):
            for item in value.values():
                items = item.get('slots') if isinstance(item, dict) else item
                entries += [entry for entry in items or [] if isinstance(entry, dict)] if isinstance(items, list) else []
    for container in PREDICTION_CONTAINERS+('unpredicted_slots',):
        value = document.get(container) if isinstance(document, dict) else None
        if isinstance(value, list):
            entries += [entry for entry in value if isinstance(entry, dict)]
    planned = [entry for entry in entries if entry.get('planned') is not False]
    states, outside, attempts, workers, datatypes = Counter(), Counter(), Counter(), Counter(), Counter()
    memo = {'items_with_memo_records': 0, 'grids': 0, 'memo_calls': 0, 'memo_hits': 0, 'memo_entries': 0,
            'grids_not_verified': 0, 'items_not_recorded': 0}
    serial = power = 0
    for entry in planned:
        state, code = entry.get('final_state'), entry.get('reason_code')
        label = str(state) if state is not None else 'final state not recorded'
        states[f'{label} ({code})' if code else label] += 1
        # A gate code may carry the differing files after a colon (predict_states.systemic_code).
        if state in E2P_REASON_CODES and code is not None and str(code).split(':', 1)[0] not in E2P_REASON_CODES[state]:
            outside[f'{state} ({code})'] += 1
        attempts[str(entry.get('attempt')) if entry.get('attempt') is not None else 'not recorded'] += 1
        value = concurrent_workers(entry)
        workers[str(value) if value is not None else 'not recorded'] += 1
        concurrency = entry.get('concurrency')
        serial += entry.get('serial') is True or (isinstance(concurrency, dict) and concurrency.get('serial') is True)
        power += entry.get('power_compromised') is True
        header = entry.get('source_header') if isinstance(entry.get('source_header'), dict) else {}
        image = header.get('image') if isinstance(header.get('image'), dict) else {}
        datatype = image.get('datatype_name') if image.get('datatype_name') is not None else image.get('datatype')
        datatypes[str(datatype) if datatype is not None else 'not recorded'] += 1
        found, _ = memo_records(entry)
        if not found:
            memo['items_not_recorded'] += 1
            continue
        memo['items_with_memo_records'] += 1
        for record in found:
            memo['grids'] += 1
            memo['grids_not_verified'] += record.get('memo_verified') is not True
            for key in ('memo_calls', 'memo_hits', 'memo_entries'):
                memo[key] += record.get(key) if count(record.get(key)) else 0
    return {'terms': 'E2-P terms, not the harness final states', 'planned_items': len(planned),
            'final_state_and_reason': dict(sorted(states.items())),
            'reason_codes_outside_the_e2p_terms': dict(sorted(outside.items())),
            'memo_verification_failed': sum(entry.get('reason_code') == 'memo_verification_failed' for entry in planned),
            'attempts': dict(sorted(attempts.items())), 'memo': memo, 'concurrent_workers': dict(sorted(workers.items())),
            'serial_items': serial, 'power_compromised_items': power,
            'source_image_datatypes': dict(sorted(datatypes.items())),
            'predictions_attempts': document.get('attempts') if isinstance(document, dict) else None}


def read_predictions(document, slots, plan_info):
    """slot key -> valid prediction; with the problems of the file (Section 7.1, E2-AN04). An entry that breaks its
    own rules, a completed entry whose memo is not shown verified, a duplicated slot and an entry naming another
    harness slot give no valid prediction and are listed."""
    result = {'schema_valid': False, 'invalid_entries': [], 'duplicate_keys': [], 'unmatched_entries': [],
              'not_planned_slot_predictions': 0, 'planned_slots_without_prediction': [], 'inconsistent': [],
              'memo_not_verified': [], 'without_checkpoints': [], 'harness_slot_mismatch': [],
              'carried_over_entries': 0, 'carried_over_entries_of_planned_slots': [],
              'planned_slots_not_predicted_by_e2p': [], 'predictions': {}, 'e2p_work_items': None}
    if not isinstance(document, dict):
        result['schema_problem'] = 'the predictions file is not a JSON object'
        return result
    try:
        container = prediction_entries(document, plan_info)
    except PredictionError as error:
        result['schema_problem'] = str(error)
        return result
    result['schema_valid'] = True
    result['e2p_work_items'] = e2p_work_items(document)
    by_key = {(slot['plan_set'], slot['engine'], slot['input_id'], slot['workflow'], slot['roi_label']): slot
              for slot in slots}
    parsed = {}
    for position, entry in enumerate(container):
        try:
            prediction = parse_prediction(entry, plan_info)
        except PredictionError as error:
            result['invalid_entries'].append({'position': position, 'problem': str(error)})
            continue
        if prediction['kind'] == 'prediction':
            prediction['memo'] = memo_status(entry)
        key = prediction['key']
        if key in parsed:
            result['duplicate_keys'].append(list(key))
            parsed[key] = None
            continue
        parsed[key] = prediction
    for key, prediction in parsed.items():
        slot = by_key.get(key)
        if prediction is None:
            continue
        if slot is None:
            result['unmatched_entries'].append(list(key))
            continue
        if prediction['kind'] == 'carried_over':
            if slot['harness_slot'] is None:
                result['carried_over_entries'] += 1
            else:
                result['carried_over_entries_of_planned_slots'].append(list(key))
            continue
        if slot['harness_slot'] is None:
            result['not_planned_slot_predictions'] += 1
            continue
        if prediction['kind'] == 'not_predicted':
            # E2-P did not complete this slot: covered without prediction (its E2-P final state is listed).
            result['planned_slots_not_predicted_by_e2p'].append({'slot': list(key), 'final_state': prediction['final_state'],
                                                                 'reason_code': prediction['reason_code']})
            continue
        if prediction['harness_slot'] is not None and prediction['harness_slot'] != slot['harness_slot']:
            result['harness_slot_mismatch'].append(list(key))
            continue
        if prediction['memo'] not in ('verified', 'no_grid'):
            # A completed prediction with a grid whose memo of numerics._gradient_limits is not shown verified.
            result['memo_not_verified'].append({'slot': list(key), 'memo': prediction['memo']})
            continue
        problems = prediction_consistency(slot['engine'], prediction)
        prediction['consistency_problems'] = problems
        if problems == ['checkpoints_missing']:
            # Only the pair state is predicted: it counts for the agreement and is listed as lacking checkpoints.
            result['without_checkpoints'].append(list(key))
        elif problems:
            result['inconsistent'].append({'slot': list(key), 'problems': problems})
            continue
        result['predictions'][key] = prediction
    result['planned_slots_without_prediction'] = [
        list(key) for key, slot in sorted(by_key.items(), key=lambda item: sort_key(item[1]))
        if slot['harness_slot'] is not None and key not in result['predictions']]
    return result


def slot_key(slot):
    return (slot['plan_set'], slot['engine'], slot['input_id'], slot['workflow'], slot['roi_label'])


def checkpoint_evidence(slot, prediction):
    """Predicted and observed checkpoint evidence of one slot (Section 7.1, negative result)."""
    report = report_of(slot)
    predicted = (prediction or {}).get('checkpoints') or {}
    observed = {checkpoint_key(row.get('checkpoint')): row for row in checkpoints_of(report)}
    rows = []
    for key in list(dict.fromkeys(list(observed)+list(predicted))):
        row, value = observed.get(key) or {}, predicted.get(key) or {}
        rows.append({
            'checkpoint': row.get('checkpoint') or value.get('name'), 'predicted_state': value.get('state'),
            'predicted_ambiguous_roi_voxels': value.get('ambiguous_roi_voxels'),
            'predicted_ambiguous_intensity_voxels': value.get('ambiguous_intensity_voxels'),
            'predicted_support_face_ambiguous_intensity_voxels': value.get('support_face_ambiguous_intensity_voxels'),
            'observed_state': row.get('status'), 'observed_ambiguous_roi_voxels': row.get('ambiguous_roi_voxels'),
            'observed_ambiguous_intensity_voxels': row.get('ambiguous_intensity_voxels'),
            'violating_roi_voxels': row.get('violating_roi_voxels'),
            'violating_intensity_voxels': row.get('violating_intensity_voxels'),
            'nominal_mismatched_roi_voxels': row.get('nominal_mismatched_roi_voxels'),
            'nominal_mismatched_intensity_voxels': row.get('nominal_mismatched_intensity_voxels'),
            'checks': row.get('checks'), 'reason_code': row.get('reason_code'), 'reason': row.get('reason'),
            'bounding_box_status': row.get('bounding_box_status'),
            'coverage_status': (row.get('coverage') or {}).get('status') if isinstance(row.get('coverage'), dict) else None,
            'reuse_decision': (row.get('feature_reuse') or {}).get('decision')
            if isinstance(row.get('feature_reuse'), dict) else None,
            'changed_declared_setting_keys': row.get('changed_declared_setting_keys'),
            'missing_declared_setting_keys': row.get('missing_declared_setting_keys'),
            'declaration_equal_to_prediction': declaration_equal(report, key, value.get('declaration'),
                                                                 value.get('declaration_sha256'))})
    return rows


def declaration_equal(report, key, predicted, predicted_sha256=None):
    """The observed declaration of a checkpoint against the predicted one (object or config_digest); None if either
    is unknown."""
    if not report or (predicted is None and predicted_sha256 is None):
        return None
    observed = (report.get('declarations') or {}).get(key)
    if observed is None:
        return None
    return config_digest(observed) == (config_digest(predicted) if predicted is not None else predicted_sha256)


def candidate_dependent(slot, prediction):
    """Section 7.1 (E2-AN05): whether a predicted-S / observed-I slot is explained by the candidate-dependent
    criterion. The source-only ambiguous set is contained in the observed one only because both are computed from
    the same source on the same declared grid; containment is therefore assumed only when the observed and predicted
    declarations are equal (declaration_equal True), and a support-face count above the face positions of that grid
    shows that the counts do not belong to it."""
    report = report_of(slot)
    rows = checkpoints_of(report)
    reasons = []
    if any(row.get('status') in ('violated', 'unavailable') for row in rows):
        return False, ['an observed checkpoint is violated or unavailable']
    unresolved = [row for row in rows if row.get('status') == 'indeterminate']
    if not unresolved:
        return False, ['no observed checkpoint is indeterminate']
    shape = ((report or {}).get('source') or {}).get('shape')
    for row in unresolved:
        name = row.get('checkpoint')
        key = checkpoint_key(name)
        value = prediction['checkpoints'].get(key) or {}
        checks = row.get('checks') or {}
        source_only = value.get('ambiguous_intensity_voxels')
        face_count = value.get('support_face_ambiguous_intensity_voxels')
        faces = support_faces(((report or {}).get('declarations') or {}).get(key), shape)
        conditions = {
            'predicted satisfied': value.get('state') == 'satisfied',
            'ROI check holds with no ambiguous ROI voxel': checks.get('roi') is True and row.get('ambiguous_roi_voxels') == 0,
            'position and shape checks hold': checks.get('position') is True and checks.get('candidate_shape') is True,
            'only the intensity check is unresolved': checks.get('intensity') is None,
            'no violating voxel': row.get('violating_roi_voxels') == 0 and row.get('violating_intensity_voxels') == 0,
            'bounding box agrees': row.get('bounding_box_status') in (None, 'satisfied'),
            'declared settings unchanged': not row.get('changed_declared_setting_keys')
            and not row.get('missing_declared_setting_keys'),
            'observed and predicted declarations equal':
                declaration_equal(report, key, value.get('declaration'), value.get('declaration_sha256')) is True,
            'support-face count within the face positions where given':
                face_count is None or (faces is not None and face_count <= faces['face_positions']),
            'observed ambiguous intensity count exceeds the source-only count':
                count(row.get('ambiguous_intensity_voxels')) and count(source_only)
                and row['ambiguous_intensity_voxels'] > source_only}
        reasons += [f'{name}: {text}' for text, holds in conditions.items() if not holds]
    return not reasons, reasons


def evaluate_predictions(slots, predictions):
    """Agreement cells, confusion matrices, disagreements and observed violations (Section 7.1)."""
    cells, disagreements, violations = {}, [], []
    for slot in sorted(slots, key=sort_key):
        if slot['harness_slot'] is None:
            continue
        prediction = predictions.get(slot_key(slot)) if predictions is not None else None
        observed = pair_state(slot)
        key = (slot['plan_set'], slot['collection'], slot['extent'], slot['context_mm'], slot['roi_label'],
               slot['engine'], slot['workflow'])
        cell = cells.setdefault(key, {'matrix': {row: {column: 0 for column in (*STATES, NOT_COMPLETED)}
                                                 for row in (*PREDICTED_STATES, 'no valid prediction')},
                                      'agree': 0, 'N': 0, 'planned': 0, 'status_label': slot['status_label']})
        cell['planned'] += 1
        row = prediction['pair_state'] if prediction else 'no valid prediction'
        column = observed if observed else NOT_COMPLETED
        cell['matrix'][row][column] += 1
        if prediction and observed:
            cell['N'] += 1
            cell['agree'] += prediction['pair_state'] == observed
        if observed == 'violated':
            violations.append({**{name: slot[name] for name in ('plan_set', 'plan_id', 'engine', 'collection', 'workflow',
                                                                'roi_label', 'input_id', 'source_id', 'harness_slot')},
                               'status_label': slot['status_label'], 'predicted_state': row,
                               'retained_evidence': f"{RESULTS}/{slot['arm']}/{slot['plan_id']}/cases.jsonl, slot "
                                                    f"{slot['harness_slot']}; private worker record and log of the slot",
                               'checkpoints': checkpoint_evidence(slot, prediction)})
        if prediction and observed and prediction['pair_state'] != observed:
            category = f"predicted {LETTER[prediction['pair_state']]} / observed {LETTER[observed]}"
            attribution, reasons = None, []
            if prediction['pair_state'] == 'satisfied' and observed == 'indeterminate':
                attributed, reasons = candidate_dependent(slot, prediction)
                attribution = CANDIDATE_DEPENDENT if attributed else 'not attributable from the checkpoint evidence'
            elif observed == 'violated':
                attribution = 'sampling violation (listed individually)'
            disagreements.append({**{name: slot[name] for name in ('plan_set', 'plan_id', 'engine', 'collection',
                                                                   'workflow', 'roi_label', 'input_id', 'source_id',
                                                                   'harness_slot')},
                                  'status_label': slot['status_label'], 'predicted_state': prediction['pair_state'],
                                  'observed_state': observed, 'category': category, 'attribution': attribution,
                                  'attribution_conditions_not_met': reasons,
                                  'predicted_declarations_given': any(
                                      value.get('declaration') is not None or value.get('declaration_sha256')
                                      for value in prediction['checkpoints'].values()),
                                  'prediction_consistency_problems': prediction.get('consistency_problems') or [],
                                  'checkpoints': checkpoint_evidence(slot, prediction)})
    return cells, disagreements, violations


def tie_rule_rows(slots, predictions):
    """Section 7.1 secondary: the tie-plane rule for every PyRadiomics slot with a declared loaded_input grid."""
    rows = []
    for slot in sorted(slots, key=sort_key):
        if slot['engine'] != 'pyradiomics' or slot['harness_slot'] is None:
            continue
        report = report_of(slot)
        prediction = (predictions or {}).get(slot_key(slot))
        declaration, origin = None, None
        if report is not None and (report.get('declarations') or {}).get('loaded_input'):
            declaration, origin = report['declarations']['loaded_input'], 'report'
        elif prediction and (prediction['checkpoints'].get('loaded_input') or {}).get('declaration'):
            declaration, origin = prediction['checkpoints']['loaded_input']['declaration'], 'prediction'
        if declaration is None:
            continue
        e2p = (prediction or {}).get('tie_plane_rule')
        e2p = e2p if isinstance(e2p, dict) else None
        e2p_axes = [axis for axis in (e2p or {}).get('axes') or [] if isinstance(axis, dict)]
        # E2-AN06: the exact rationals of the declared binary64 spacings that E2-P records (E2P-R07) are used where the
        # rebuilt P/Q differs from them.
        rule = tie_rule(declaration, exact_ratios(e2p))
        if rule is None:
            continue
        predicted_roi = ((prediction or {}).get('checkpoints', {}).get('loaded_input') or {}).get('ambiguous_roi_voxels')
        observed = {row.get('checkpoint'): row for row in checkpoints_of(report)}.get('loaded_input') or {}
        rows.append({**{name: slot[name] for name in ('plan_set', 'plan_id', 'collection', 'extent', 'context_mm',
                                                      'roi_label', 'workflow', 'input_id', 'source_id')},
                     'status_label': slot['status_label'], 'declaration_from': origin, **rule,
                     'predicted_ambiguous_roi_voxels': predicted_roi,
                     'observed_ambiguous_roi_voxels': observed.get('ambiguous_roi_voxels'),
                     'rule_agrees_with_full_prediction':
                         None if rule['rule_any_tie_plane'] is None or predicted_roi is None
                         else rule['rule_any_tie_plane'] == (predicted_roi > 0),
                     'rule_agrees_with_observed_report':
                         None if rule['rule_any_tie_plane'] is None or not count(observed.get('ambiguous_roi_voxels'))
                         else rule['rule_any_tie_plane'] == (observed['ambiguous_roi_voxels'] > 0),
                     # E2-P's own check (predict_states.py: exact rationals of the source spacing, against analyse()).
                     'e2p_rule_ties': None if e2p is None else e2p.get('rule_ties'),
                     'e2p_agreement_with_roi_ambiguity': None if e2p is None else e2p.get('agreement'),
                     'e2p_tie_planes_equal_analyse': None if e2p is None else e2p.get('tie_planes_equal_analyse'),
                     'e2p_category': None if e2p is None else e2p.get('category'),
                     'e2p_axes': [{key: axis.get(key) for key in ('ratio', 'source_spacing', 'target_spacing',
                                                                  'tie_planes_rule', 'tie_planes_analyse')}
                                  for axis in e2p_axes] or None,
                     'rule_planes_equal_to_e2p':
                         None if len(e2p_axes) != 3 or not rule['complete'] else all(
                             axis['rule_tie_planes'] == other.get('tie_planes_rule')
                             for axis, other in zip(rule['axes'], e2p_axes, strict=True))})
    return rows


def tie_rule_summary(rows):
    groups = {}
    for row in rows:
        key = (row['plan_set'], row['collection'], row['extent'], row['context_mm'], row['roi_label'], row['workflow'])
        group = groups.setdefault(key, {'slots': 0, 'rule_complete': 0, 'axes_checked': 0, 'axes_agree': 0,
                                        'e2p_checks': 0, 'e2p_agreement_with_roi_ambiguity': 0,
                                        'e2p_tie_planes_equal_analyse': 0, 'rule_planes_equal_to_e2p': 0,
                                        'rule_planes_compared_with_e2p': 0,
                                        'rule_ties_and_predicted_roi_ambiguity': {'rule ties, ambiguity': 0,
                                                                                   'rule ties, none': 0,
                                                                                   'no rule tie, ambiguity': 0,
                                                                                   'no rule tie, none': 0,
                                                                                   'not evaluable': 0},
                                        'discordant_with_full_prediction': [], 'discordant_with_observed_report': [],
                                        'axis_disagreements': [], 'exact_ratios_compared': 0,
                                        'reconstruction_differs_from_exact': [],
                                        'status_label': row['status_label']})
        group['slots'] += 1
        group['rule_complete'] += bool(row['complete'])
        group['exact_ratios_compared'] += bool(row.get('exact_ratios_compared'))
        if row.get('reconstruction_differs_from_exact'):
            group['reconstruction_differs_from_exact'].append(row['input_id'])
        if row['e2p_rule_ties'] is not None:
            group['e2p_checks'] += 1
            group['e2p_agreement_with_roi_ambiguity'] += row['e2p_agreement_with_roi_ambiguity'] is True
            group['e2p_tie_planes_equal_analyse'] += row['e2p_tie_planes_equal_analyse'] is True
        if row['rule_planes_equal_to_e2p'] is not None:
            group['rule_planes_compared_with_e2p'] += 1
            group['rule_planes_equal_to_e2p'] += row['rule_planes_equal_to_e2p']
        for axis, value in enumerate(row['axes']):
            if value['agree'] is not None:
                group['axes_checked'] += 1
                group['axes_agree'] += bool(value['agree'])
                if not value['agree']:
                    group['axis_disagreements'].append({'input_id': row['input_id'], 'axis': 'xyz'[axis],
                                                        'rule_tie_planes': value['rule_tie_planes'],
                                                        'declared_tie_planes': value['declared_tie_planes']})
        predicted = row['predicted_ambiguous_roi_voxels']
        if row['rule_any_tie_plane'] is None or predicted is None:
            group['rule_ties_and_predicted_roi_ambiguity']['not evaluable'] += 1
        else:
            name = ('rule ties' if row['rule_any_tie_plane'] else 'no rule tie')+(', ambiguity' if predicted > 0 else ', none')
            group['rule_ties_and_predicted_roi_ambiguity'][name] += 1
            if row['rule_agrees_with_full_prediction'] is False:
                group['discordant_with_full_prediction'].append(row['input_id'])
        if row['rule_agrees_with_observed_report'] is False:
            group['discordant_with_observed_report'].append(row['input_id'])
    return [{'plan_set': key[0], 'collection': key[1], 'extent': key[2], 'context_mm': key[3], 'roi_label': key[4],
             'workflow': key[5], **value} for key, value in sorted(groups.items(), key=lambda item: (
                 SET_ORDER.get(item[0][0], 99), COLLECTION_ORDER.get(item[0][1], 9), item[0][3] or 0, item[0][4],
                 WORKFLOW_ORDER.get(item[0][5], 9)))]


# ---------------------------------------------------------------------------------------------
# Endpoints by arm
# ---------------------------------------------------------------------------------------------

def slot_vector(slot):
    record = slot.get('_record')
    if not record or not record.get('completed') or slot.get('_vector_dir') is None:
        return None, 'no_vector_for_this_slot'
    return load_vector(slot['_vector_dir'], record, f"{slot['plan_id']} slot {slot['harness_slot']}")


def m4_record(engine, report, prediction, checkpoint='loaded_input', reference=False):
    """Support-face ambiguous intensity voxels (M4) at one PyRadiomics checkpoint (Sections 7.3 and 7.4, E2-AN07). M4
    is 0 exactly when no candidate plane lies within the declared band of a source support face or no ambiguous
    intensity voxel exists; otherwise the E2-P support-face count on the same declared grid (equal declarations, a
    count within the face positions and contained in the observed ambiguous count); otherwise not determinable, with
    the upper bound min(face positions, observed ambiguous voxels). reference: an E0b 10-mm slot, which E2-P does not
    predict, so only that upper bound is reported (status 'upper_bound_only')."""
    if engine != 'pyradiomics':
        return {'status': 'not_applicable', 'reason': 'the MIRP declarations have no support-face boundary'}
    if report is None:
        return {'status': 'not_observed'}
    declaration = (report.get('declarations') or {}).get(checkpoint)
    observed = {row.get('checkpoint'): row for row in checkpoints_of(report)}.get(checkpoint) or {}
    faces = support_faces(declaration, (report.get('source') or {}).get('shape'))
    ambiguous = observed.get('ambiguous_intensity_voxels')
    predicted = ((prediction or {}).get('checkpoints', {}).get(checkpoint) or {})
    face_count = predicted.get('support_face_ambiguous_intensity_voxels')
    record = {'checkpoint': checkpoint, 'face_planes': None if faces is None else faces['face_planes'],
              'face_positions': None if faces is None else faces['face_positions'],
              'observed_ambiguous_intensity_voxels': ambiguous, 'predicted_support_face_ambiguous': face_count,
              'max_storage_interval_width': ((observed.get('numerical_envelope') or {}).get('max_storage_interval_width')),
              'candidate_voxels_outside_source_support': observed.get('candidate_voxels_outside_source_support'),
              'm4_voxels': None, 'upper_bound': None, 'upper_bound_only': bool(reference), 'status': 'undetermined'}
    if faces is None or not count(ambiguous):
        record['status'] = 'not_evaluable'
        return record
    if faces['face_positions'] == 0 or ambiguous == 0:
        record.update(m4_voxels=0, upper_bound=0, upper_bound_only=False, status='absent')
        return record
    record['upper_bound'] = min(faces['face_positions'], ambiguous)
    if reference:
        record['status'] = 'upper_bound_only'
        return record
    # The source-only split applies only to the observed grid: equal declarations (declaration_equal True), the same
    # source-only ROI count, a support-face count within the face positions and a source-only intensity count
    # contained in the observed one.
    consistent = count(face_count) and count(predicted.get('ambiguous_intensity_voxels')) and \
        face_count <= faces['face_positions'] and face_count <= predicted['ambiguous_intensity_voxels'] <= ambiguous and \
        predicted.get('ambiguous_roi_voxels') == observed.get('ambiguous_roi_voxels') and \
        declaration_equal(report, checkpoint, predicted.get('declaration'), predicted.get('declaration_sha256')) is True
    record['predicted_split_consistent'] = bool(consistent) if face_count is not None else None
    if consistent:
        record.update(m4_voxels=face_count, status='present' if face_count else 'absent')
    return record


def lower_index(slot, crop_boxes, context_boxes):
    if slot['extent'] in ('full_volume', 'full_released_volume'):
        return [0, 0, 0]
    if slot.get('context_mm') == 10 or slot['extent'] == 'reference_crop':
        return (crop_boxes.get(slot['source_id']) or {}).get('lower_index')
    return (context_boxes.get(slot['input_id']) or {}).get('lower_index')


def feature_declaration(slot, predictions):
    report = report_of(slot)
    grid = FEATURE_GRID[slot['engine']]
    if report is not None and (report.get('declarations') or {}).get(grid):
        return report['declarations'][grid], 'report'
    prediction = (predictions or {}).get(slot_key(slot)) if slot.get('harness_slot') is not None else None
    declaration = ((prediction or {}).get('checkpoints', {}).get(grid) or {}).get('declaration')
    return (declaration, 'prediction') if declaration else (None, None)


def shapes_consistent(slot, crop_boxes, context_boxes):
    """The source shape in a report equals the crop or full-volume shape of the crop records."""
    report = report_of(slot)
    shape = (report or {}).get('source', {}).get('shape') if report else None
    if shape is None:
        return None
    if slot['extent'] == 'full_volume':
        box = crop_boxes.get(slot['source_id']) or {}
        return shape == box.get('original_shape')
    box = (crop_boxes.get(slot['source_id']) if slot['extent'] == 'reference_crop'
           else context_boxes.get(slot['input_id'])) or {}
    return shape == box.get('crop_shape')


def reference_slots(e0b_slots, collection, workflows, gate_rows):
    """Pseudo-slots of the 10-mm E0b crops (reused, not re-run; Section 7.4)."""
    out = []
    for row in gate_rows:
        if row['collection'] != collection or row['workflow'] not in workflows:
            continue
        item = e0b_slots[(row['engine'], row['input_id'], row['workflow'])]
        record = item['record']
        out.append({'plan_set': 'E0b', 'arm': 'E0b', 'plan_id': f"E0b_{row['engine']}", 'engine': row['engine'],
                    'collection': collection, 'roi_label': 1, 'status_label': None, 'workflow': row['workflow'],
                    'input_id': row['input_id'], 'source_id': row['input_id'], 'extent': 'reference_crop',
                    'context_mm': 10, 'selection_rank': None, 'harness_slot': row['slot'],
                    'final_state': record_state(record)[0], 'reason_code': record_state(record)[1], 'reason': None,
                    'rule': None, 'source_eligible': True, 'flags': [], 'started': True, '_record': record,
                    '_payload': item['payload'], '_unit': None, '_vector_dir': None})
    return out


def iqr_for(groups_iqr, engine, collection, workflow):
    return groups_iqr.get(f'{engine}|{collection}|{workflow}')


def e2a_endpoints(slots, e0b_slots, groups_iqr):
    rows, details = [], []
    e2a = sorted([slot for slot in slots if slot['plan_set'] == 'E2a'], key=sort_key)
    for slot in e2a:
        crop = e0b_slots.get((slot['engine'], slot['source_id'], slot['workflow']))
        crop_state = pair_state({'_record': crop['record']}) if crop else None
        detail = {**public_slot(slot), 'crop_state': crop_state, 'full_state': pair_state(slot),
                  'equality': None, 'equality_status': None, **memory_record(slot['_record']),
                  **timing_record(slot['_record'])}
        if slot['final_state'] == 'completed':
            payload, reason = slot_vector(slot)
            if payload is None:
                detail['equality_status'] = f'not evaluable: {reason}'
            elif crop is None or crop['payload'] is None:
                detail['equality_status'] = 'not evaluable: no usable E0b crop vector'
            else:
                comparison = compare_equal(slot['engine'], payload, crop['payload'],
                                           iqr_for(groups_iqr, slot['engine'], slot['collection'], slot['workflow']))
                detail['equality'] = comparison
                detail['equality_status'] = 'equal' if comparison['equal'] else 'not equal'
        details.append(detail)
    for collection in sorted({slot['collection'] for slot in e2a}, key=COLLECTION_ORDER.get):
        for engine in ENGINES:
            group = [detail for detail in details if detail['collection'] == collection and detail['engine'] == engine]
            if not group:
                continue
            members = [slot for slot in e2a if slot['collection'] == collection and slot['engine'] == engine]
            summary = group_summary(members)
            completed = [detail for detail in group if detail['final_state'] == 'completed']
            paired = [detail for detail in completed if detail['crop_state'] is not None]
            table = Counter(f"{LETTER.get(detail['crop_state'], '-')}->{LETTER.get(detail['full_state'], '-')}"
                            for detail in paired)
            timed = [detail for detail in completed if detail['ac_line_online_throughout'] is True]
            rows.append({
                'collection': collection, 'engine': engine, 'workflow': group[0]['workflow'], **summary,
                'attempted_planned': f"{summary['native_planned_pairs']}/{summary['intention_to_evaluate_pairs']}",
                'equality_evaluable': sum(detail['equality'] is not None for detail in completed),
                'equality_equal': sum(detail['equality_status'] == 'equal' for detail in completed),
                'equality_n_completed': f"{sum(detail['equality_status'] == 'equal' for detail in completed)}/"
                                        f"{len(completed)}",
                'equality_not_evaluable': [detail['source_id'] for detail in completed if detail['equality'] is None],
                'non_equal_slots': [detail['source_id'] for detail in completed if detail['equality_status'] == 'not equal'],
                # Counted in the observed arm (B), one count per slot and feature.
                'non_equal_features_by_family': dict(sorted(Counter(
                    item['family'] for detail in completed if detail['equality']
                    for item in detail['equality']['non_equal_features'] if item['arm'] == 'B').items())),
                'non_equal_features_by_kind': dict(sorted(Counter(
                    item['kind'] for detail in completed if detail['equality']
                    for item in detail['equality']['non_equal_features'] if item['arm'] == 'B').items())),
                'not_attempted': [{'source_id': detail['source_id'], 'reason': detail['reason'],
                                   'memory_rule': detail.get('memory_rule')} for detail in group
                                  if detail['final_state'] == 'not_attempted'],
                'paired_states_crop_to_full': dict(sorted(table.items())),
                'paired_states_agree': f"{sum(detail['crop_state'] == detail['full_state'] for detail in paired)}/"
                                       f"{len(paired)}",
                'worker_peak_mib': distribution([detail['worker_peak_mib'] for detail in group
                                                 if detail['worker_peak_mib'] is not None]),
                'watchdog_tree_peak_mib': distribution([detail['watchdog_tree_peak_mib'] for detail in group
                                                        if detail['watchdog_tree_peak_mib'] is not None]),
                'worker_wall_seconds_on_ac': distribution([detail['worker_wall_seconds'] for detail in timed]),
                'audited_arm_seconds_on_ac': distribution([detail['audited_arm_seconds'] for detail in timed]),
                'durations_flagged_not_on_ac_or_unknown': [detail['source_id'] for detail in completed
                                                          if detail['ac_line_online_throughout'] is not True],
                'flags': sorted({flag for detail in group for flag in detail['flags']}),
                'flagged_sources': sorted({detail['source_id'] for detail in group if detail['flags']})})
    return rows, details


def e2bc_endpoints(slots, e0b_slots, gate_rows, groups_iqr, crop_boxes, context_boxes, predictions):
    """T-E2.2 rows, slot details and feature rows (Sections 7.3 and 7.4)."""
    chosen = [slot for slot in slots if slot['plan_set'] in ('E2b', 'E2c', 'E2c_full')]
    references = []
    if any(slot['plan_set'] == 'E2b' for slot in chosen):
        references += reference_slots(e0b_slots, 'Task02_Heart', ('linear_1p5_mr', 'cubic_2_mr'), gate_rows)
    if any(slot['plan_set'] in ('E2c', 'E2c_full') for slot in chosen):
        references += reference_slots(e0b_slots, 'Task06_Lung', ('linear_1p5_ct', 'cubic_2_ct'), gate_rows)
    everything = references+chosen
    by_source = {}
    for slot in everything:
        extent = 'full' if slot['extent'] == 'full_volume' else f"{slot['context_mm']}"
        by_source[(slot['engine'], slot['source_id'], slot['workflow'], extent)] = slot
    payloads, details, feature_rows = {}, [], []

    def payload(slot):
        if id(slot) not in payloads:
            if slot['plan_set'] == 'E0b':
                payloads[id(slot)] = slot['_payload']
            else:
                payloads[id(slot)] = slot_vector(slot)[0] if slot['final_state'] == 'completed' else None
        return payloads[id(slot)]

    for slot in sorted(everything, key=lambda value: (sort_key(value), value['plan_set'] != 'E0b')):
        extent = 'full' if slot['extent'] == 'full_volume' else f"{slot['context_mm']}"
        prediction = (predictions or {}).get(slot_key(slot)) if slot['plan_set'] != 'E0b' else None
        report = report_of(slot)
        detail = {**public_slot(slot), 'extent_label': extent_label(slot), 'pair_state': pair_state(slot),
                  'source_shape_consistent_with_crop_records': shapes_consistent(slot, crop_boxes, context_boxes),
                  'coverage': obligation_counts(checkpoints_of(report)) if report else None,
                  'm4': m4_record(slot['engine'], report, prediction, reference=slot['plan_set'] == 'E0b'),
                  **memory_record(slot['_record']),
                  **timing_record(slot['_record']), 'comparisons': {}}
        references_for = [] if extent == '10' else [('10', 'vs_10mm')]+([('full', 'vs_full')] if extent in ('30', '60')
                                                                           else [])
        for other, name in references_for:
            reference = by_source.get((slot['engine'], slot['source_id'], slot['workflow'], other))
            comparison = {'reference_state': pair_state(reference) if reference else None, 'paired_state': None,
                          'grid_offset': None, 'ratios': None, 'status': None}
            if reference is None:
                comparison['status'] = 'no reference slot'
            else:
                if pair_state(slot) and pair_state(reference):
                    comparison['paired_state'] = f'{LETTER[pair_state(reference)]}->{LETTER[pair_state(slot)]}'
                decl_x, origin_x = feature_declaration(slot, predictions)
                decl_r, origin_r = feature_declaration(reference, predictions)
                consistent = [value for value in (shapes_consistent(slot, crop_boxes, context_boxes),
                                                  shapes_consistent(reference, crop_boxes, context_boxes))
                              if value is not None]
                if all(consistent):
                    offset = grid_offset(decl_x, lower_index(slot, crop_boxes, context_boxes), decl_r,
                                         lower_index(reference, crop_boxes, context_boxes),
                                         TARGET_SPACING_MM.get(slot['workflow']))
                    offset['declarations_from'] = [origin_x, origin_r]
                else:
                    offset = {'available': False, 'reason': 'source shape differs from the crop records'}
                comparison['grid_offset'] = offset
                px, pr = payload(slot), payload(reference)
                if px is None or pr is None:
                    comparison['status'] = 'not evaluable: a vector is unavailable (slot not completed or not kept)'
                else:
                    ratios = compare_ratios(slot['engine'], px, pr,
                                            iqr_for(groups_iqr, slot['engine'], slot['collection'], slot['workflow']))
                    comparison['status'] = 'evaluated'
                    for row in ratios.pop('rows'):
                        feature_rows.append({'plan_set': slot['plan_set'], 'engine': slot['engine'],
                                             'collection': slot['collection'], 'workflow': slot['workflow'],
                                             'extent': extent_label(slot), 'comparison': name,
                                             'source_id': slot['source_id'], **row})
                    comparison['ratios'] = ratios
            detail['comparisons'][name] = comparison
        details.append(detail)
    rows = []
    keys = sorted({(detail['collection'], detail['engine'], detail['workflow'], detail['extent_label'], detail['plan_set'])
                   for detail in details}, key=lambda key: (COLLECTION_ORDER.get(key[0], 9), ENGINES.index(key[1]),
                                                            WORKFLOW_ORDER.get(key[2], 9), EXTENT_ORDER.get(key[3], 9)))
    for collection, engine, workflow, extent, plan_set in keys:
        members = [detail for detail in details if (detail['collection'], detail['engine'], detail['workflow'],
                                                    detail['extent_label'], detail['plan_set']) ==
                   (collection, engine, workflow, extent, plan_set)]
        member_slots = [slot for slot in everything if (slot['collection'], slot['engine'], slot['workflow'],
                                                        extent_label(slot), slot['plan_set']) ==
                        (collection, engine, workflow, extent, plan_set)]
        summary = group_summary(member_slots)
        row = {'arm': 'E2b' if collection == 'Task02_Heart' else 'E2c', 'source': plan_set, 'collection': collection,
               'engine': engine, 'workflow': workflow, 'extent': extent,
               'reference_note': 'E0b re-extraction of the frozen 10-mm crops, reused and not re-run'
               if plan_set == 'E0b' else None, **summary,
               'm4': m4_summary([detail['m4'] for detail in members if detail['final_state'] == 'completed']),
               'worker_peak_mib': distribution([detail['worker_peak_mib'] for detail in members
                                                if detail['worker_peak_mib'] is not None]),
               'watchdog_tree_peak_mib': distribution([detail['watchdog_tree_peak_mib'] for detail in members
                                                       if detail['watchdog_tree_peak_mib'] is not None]),
               'flags': sorted({flag for detail in members for flag in detail.get('flags') or []}),
               'flagged_sources': sorted({detail['source_id'] for detail in members if detail.get('flags')})}
        for name in ('vs_10mm', 'vs_full'):
            comparisons = [detail['comparisons'][name] for detail in members if name in detail['comparisons']]
            if not comparisons:
                continue
            evaluated = [value['ratios'] for value in comparisons if value['ratios'] is not None]
            all_ratios = [row_value['ratio'] for row_value in feature_rows if row_value['comparison'] == name and
                          (row_value['collection'], row_value['engine'], row_value['workflow'], row_value['extent'],
                           row_value['plan_set']) == (collection, engine, workflow, extent, plan_set)
                          and row_value['ratio'] is not None]
            excluded = Counter()
            for value in evaluated:
                excluded.update(value['excluded'])
            pooled = distribution(all_ratios)
            offsets = [value['grid_offset'] for value in comparisons if (value['grid_offset'] or {}).get('available')]
            paired = [value['paired_state'] for value in comparisons if value['paired_state']]
            row[name] = {
                'slots': len(comparisons), 'slots_evaluated': len(evaluated), 'pairs': len(all_ratios),
                'median_ratio': pooled['median'], 'maximum_ratio': pooled['maximum'],
                'excluded_pairs': dict(sorted(excluded.items())),
                'zero_iqr_nonzero_difference': sorted({name_value for value in evaluated
                                                       for name_value in value['zero_iqr_nonzero_difference']}),
                'paired_states': dict(sorted(Counter(paired).items())),
                'paired_states_agree': f"{sum(value.split('->')[0] == value.split('->')[1] for value in paired)}/"
                                       f"{len(paired)}",
                'grid_offset_slots': len(offsets),
                'grid_offset_max_abs_mm': distribution([value['max_abs_offset_mm'] for value in offsets]),
                'grid_offset_abs_mm_by_axis': [distribution([abs(value['offset_mm'][axis]) for value in offsets
                                                             if value['offset_mm'][axis] is not None])
                                               for axis in range(3)]}
        rows.append(row)
    predictions_m4 = m4_prediction_checks(details)
    return rows, details, feature_rows, predictions_m4


EXTENT_ORDER = {'10 mm (E0b)': 0, '10 mm': 0, '30 mm': 1, '60 mm': 2, 'full volume': 3, 'full released volume': 3}


def extent_label(slot):
    if slot['extent'] == 'reference_crop':
        return '10 mm (E0b)'
    if slot['extent'] == 'full_volume':
        return 'full volume'
    if slot['extent'] == 'full_released_volume':
        return 'full released volume'
    return f"{slot['context_mm']} mm"


def m4_summary(records):
    evaluated = [record for record in records if record.get('status') not in ('not_applicable', 'not_observed')]
    determined = [record['m4_voxels'] for record in evaluated if record.get('m4_voxels') is not None]
    return {'slots': len(evaluated), 'absent': sum(record['status'] == 'absent' for record in evaluated),
            'present': sum(record['status'] == 'present' for record in evaluated),
            'undetermined': sum(record['status'] == 'undetermined' for record in evaluated),
            'upper_bound_only': sum(record['status'] == 'upper_bound_only' for record in evaluated),
            'not_evaluable': sum(record['status'] == 'not_evaluable' for record in evaluated),
            'voxels_determined': distribution(determined),
            'upper_bound_max': max([record['upper_bound'] for record in evaluated
                                    if record.get('upper_bound') is not None], default=None),
            # The upper bound min(face positions, observed ambiguous voxels) where M4 is not determined (E2-AN07).
            'upper_bound_max_not_determined': max([record['upper_bound'] for record in evaluated
                                                   if record['status'] in ('undetermined', 'upper_bound_only')
                                                   and record.get('upper_bound') is not None], default=None)}


M4_PREDICTIONS = (
    # Section 7.3 names the PyRadiomics cubic support-face ambiguity; the linear workflow is reported alongside.
    ('Section 7.3: PyRadiomics cubic M4 absent at full volume (Heart)', 'Task02_Heart', ('full volume',), ('cubic_2_mr',),
     True),
    ('Section 7.3, reported alongside: PyRadiomics linear M4 at full volume (Heart)', 'Task02_Heart', ('full volume',),
     ('linear_1p5_mr',), False),
    ('Section 7.4: M4 absent at 30 mm or more (Lung, PyRadiomics linear and cubic)', 'Task06_Lung',
     ('30 mm', '60 mm', 'full volume'), ('linear_1p5_ct', 'cubic_2_ct'), True))


def m4_verdict(absent, present, open_records, completed):
    """E2-AN07: 'confirmed' if every evaluated slot has M4 = 0, 'not confirmed' if any slot has M4 > 0, 'not
    determinable' otherwise (no completed slot, or a slot where M4 could not be determined)."""
    if present:
        return 'not confirmed'
    if completed and absent == completed:
        return 'confirmed'
    return 'not determinable'


def m4_prediction_checks(details):
    """Section 7.3 (absent at full volume, Heart) and 7.4 (absent at 30 mm or more, Lung), PyRadiomics; the verdicts of
    E2-AN07 with the counts behind each."""
    checks = []
    for name, collection, extents, workflows, stated in M4_PREDICTIONS:
        records = [detail['m4'] for detail in details if detail['engine'] == 'pyradiomics' and
                   detail['collection'] == collection and detail['extent_label'] in extents and
                   detail['workflow'] in workflows and detail['final_state'] == 'completed']
        planned = [detail for detail in details if detail['engine'] == 'pyradiomics' and detail['collection'] == collection
                   and detail['extent_label'] in extents and detail['workflow'] in workflows]
        absent = sum(record['status'] == 'absent' for record in records)
        present = sum(record['status'] == 'present' for record in records)
        open_records = len(records)-absent-present
        voxels = [record['m4_voxels'] for record in records if record.get('m4_voxels')]
        bounds = [record['upper_bound'] for record in records if record['status'] not in ('absent', 'present')
                  and record.get('upper_bound') is not None]
        verdict = m4_verdict(absent, present, open_records, len(records))
        if verdict == 'not confirmed':
            wording = (f'M4 > 0 in {present} of {len(records)} completed slots (maximum {max(voxels)} voxels); '
                       f'M4 = 0 in {absent}; not determinable in {open_records}')
        elif verdict == 'confirmed':
            wording = f'M4 = 0 in all {len(records)} completed slots'
        elif not records:
            wording = f'no completed slot of {len(planned)} planned'
        else:
            wording = (f'M4 = 0 in {absent} of {len(records)} completed slots; not determinable in {open_records}'
                       + (f' (upper bound at most {max(bounds)} voxels)' if bounds else ''))
        checks.append({'prediction': name, 'stated_in_the_protocol': stated, 'pyradiomics_slots_planned': len(planned),
                       'completed': len(records), 'absent': absent, 'present': present,
                       'undetermined_or_not_evaluable': open_records, 'maximum_m4_voxels': max(voxels, default=None),
                       'maximum_upper_bound_of_undetermined': max(bounds, default=None),
                       'verdict': verdict, 'wording': wording})
    return checks


def prepared_tables(slots, plan_set_names, label_split, prediction_cells, scored=True):
    """Table 3 rows, Table A1 rows and source rows of E2d or E2e (Sections 7.5 and 7.6); scored: E2-P is evaluated
    (E2-AN04), otherwise the agreement column reads 'not evaluable'."""
    chosen = sorted([slot for slot in slots if slot['plan_set'] in plan_set_names], key=sort_key)
    rows, obligations, sources = [], [], []
    groups = {}
    for slot in chosen:
        key = (slot['plan_set'], slot['collection'], slot['roi_label'] if label_split else None, slot['engine'],
               slot['workflow'])
        groups.setdefault(key, []).append(slot)
    for key, members in groups.items():
        summary = group_summary(members)
        agree = N = 0
        for cell_key, cell in prediction_cells.items():
            if (cell_key[0], cell_key[1], cell_key[5], cell_key[6]) == (key[0], key[1], key[3], key[4]) and \
                    (not label_split or cell_key[4] == key[2]):
                agree, N = agree+cell['agree'], N+cell['N']
        rows.append({'plan_set': key[0], 'collection': key[1], 'roi_label': key[2], 'engine': key[3], 'workflow': key[4],
                     'status_label': members[0]['status_label'],
                     'complete_planned': f"{summary['completed_pairs']}/{summary['intention_to_evaluate_pairs']}",
                     'exact_complete': f"{summary['exact_preservation_pairs']}/{summary['completed_pairs']}",
                     'states_svIu': state_counts(summary['relationship_outcomes']), 'not_completed': summary['not_completed'],
                     'not_completed_reasons': summary['not_completed_reasons'],
                     'e2p_agreement': f'{agree}/{N}' if scored else 'not evaluable', **summary,
                     'flags': sorted({flag for slot in members for flag in slot['flags']})})
    phases = {}
    for slot in chosen:
        phases.setdefault((slot['plan_set'], slot['collection'], slot['roi_label'] if label_split else None), []).append(slot)
    for key, members in list(groups.items())+[((phase[0], phase[1], phase[2], None, None), value)
                                              for phase, value in phases.items()]:
        summary = group_summary(members)
        obligations.append({'plan_set': key[0], 'collection': key[1], 'roi_label': key[2], 'engine': key[3],
                            'workflow': key[4], 'level': 'collection' if key[3] is None else 'engine x workflow',
                            'status_label': members[0]['status_label'],
                            'observed_checkpoints': summary['checkpoint_count'],
                            'coverage_obligation_counts': counts_text(summary['reported_coverage_obligations']),
                            'reuse_obligation_counts': counts_text(summary['reported_reuse_obligations']),
                            'checkpoints_without_coverage_field': summary['coverage_field_absent'],
                            'checkpoints_without_reuse_field': summary['reuse_field_absent'],
                            'checkpoint_outcomes': summary['checkpoint_outcomes']})
    seen = {}
    for slot in chosen:
        key = (slot['plan_set'], slot['source_id'], slot['roi_label'] if label_split else None)
        entry = seen.setdefault(key, {'plan_set': slot['plan_set'], 'collection': slot['collection'],
                                      'source_id': slot['source_id'], 'input_id': slot['input_id'],
                                      'selection_rank': slot['selection_rank'],
                                      'roi_label': slot['roi_label'] if label_split else None,
                                      'status_label': slot['status_label'], 'source_eligible': slot['source_eligible'],
                                      'slots': 0, 'completed': 0, 'not_planned_reasons': [], 'detailed_reason_codes': [],
                                      'label_eligibility': None, 'flags': set(), 'released_image_shared_with': None})
        entry['slots'] += 1
        entry['completed'] += slot['final_state'] == 'completed'
        if slot['harness_slot'] is None and slot['reason'] and slot['reason'] not in entry['not_planned_reasons']:
            entry['not_planned_reasons'].append(slot['reason'])
        for code in slot.get('detailed_reason_codes') or []:
            if code not in entry['detailed_reason_codes']:
                entry['detailed_reason_codes'].append(code)
        if slot['source_eligible'] is False:
            entry['source_eligible'] = False
        if label_split and slot.get('labels'):
            entry['label_eligibility'] = slot['labels'].get(str(slot['roi_label']))
        entry['flags'] |= set(slot['flags'])
        if slot.get('released_image_shared_with'):
            entry['released_image_shared_with'] = slot['released_image_shared_with']
    for entry in seen.values():
        entry['flags'] = sorted(entry['flags'])
        sources.append(entry)
    return rows, obligations, sources


# ---------------------------------------------------------------------------------------------
# Outputs
# ---------------------------------------------------------------------------------------------

def clean(value):
    """JSON-ready copy; nonfinite numbers become the strings 'nan', 'inf' or '-inf' (Section 12)."""
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (float, np.floating)):
        value = float(value)
        if math.isfinite(value):
            return value
        return 'nan' if math.isnan(value) else ('inf' if value > 0 else '-inf')
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, dict):
        return {str(key): clean(item) for key, item in value.items() if not str(key).startswith('_')}
    if isinstance(value, (list, tuple, set)):
        return [clean(item) for item in value]
    return value


def write_json(path, value):
    Path(path).write_text(json.dumps(clean(value), indent=1, sort_keys=True, allow_nan=False)+'\n', encoding='utf-8')


def write_csv(path, rows, columns, notes=()):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator='\n')
    writer.writerow(columns)
    for row in rows:
        row = clean(row)
        writer.writerow([json.dumps(row.get(column), sort_keys=True, allow_nan=False)
                         if isinstance(row.get(column), (dict, list)) else row.get(column) for column in columns])
    # Footnotes (Section 0.2 label, then the notes of the table), written as comment lines after the table body.
    Path(path).write_text(buffer.getvalue()+''.join(f'# {text}\n' for text in (LABEL, *notes)), encoding='utf-8')


def present(value, kind='ratio'):
    """Presentation rounding only (Section 12): 3 decimals; smaller non-zero values with 3 significant digits."""
    if value is None:
        return 'n/a'
    if isinstance(value, str):
        return value
    if not math.isfinite(value):
        return 'nan' if math.isnan(value) else ('inf' if value > 0 else '-inf')
    if value != 0 and abs(value) < 0.001:
        return f'{value:.3g}'
    return f'{value:.3f}'


def median_range(record):
    if not record or record.get('n', 0) == 0:
        return 'n/a'
    return f"{present(record['median'])} ({present(record['minimum'])}-{present(record['maximum'])})"


def markdown_table(header, rows):
    """A pipe table; a vertical bar inside a header or a cell is escaped."""
    lines = ['| '+' | '.join('**'+str(name).replace('|', '\\|')+'**' for name in header)+' |', '|'+'----|'*len(header)]
    lines += ['| '+' | '.join(str(value).replace('|', '\\|') for value in row)+' |' for row in rows]
    return lines


def row_name(row, label=False):
    parts = [COLLECTION_NAMES.get(row['collection'], row['collection'])]
    if label and row.get('roi_label') is not None:
        parts.append(f"label {row['roi_label']}")
    parts += [ENGINE_NAMES.get(row['engine'], row['engine']), WORKFLOW_NAMES.get(row['workflow'], row['workflow'])]
    return ' '.join(parts)


def short_sources(names):
    return ', '.join(name.split('_', 2)[-1] for name in names) or 'none'


def count_range(record):
    """Median (range) of voxel counts, written as counts (a median between two counts keeps its .5)."""
    def text(value):
        return str(int(value)) if float(value).is_integer() else f'{value:g}'
    if not record or record.get('n', 0) == 0:
        return 'n/a'
    return f"{text(record['median'])} ({text(record['minimum'])}-{text(record['maximum'])})"


def m4_cell(row):
    """The M4 voxels of a T-E2.2 row (E2-AN07): median (range) where determined; '≤ n', the largest upper bound
    where not (the only value at the 10-mm level)."""
    if row['engine'] == 'mirp':
        return 'n/a'
    m4 = row['m4']
    parts = [count_range(m4['voxels_determined'])] if m4['voxels_determined']['n'] else []
    if m4.get('upper_bound_max_not_determined') is not None:
        parts.append(f"≤ {m4['upper_bound_max_not_determined']}")
    return '; '.join(parts) or 'n/a'


def tables_markdown(t1, t2, t3, t4, t5, figure_record, missing_sets, folders_not_analysed=()):
    lines = ['# E2 coverage extension: tables T-E2.1 to T-E2.5', '', f'> {LABEL_FULL}', '', NOT_POOLED, '']
    if folders_not_analysed:
        lines += ['Folders in the E2 result folders that are neither plan runs nor launcher attempts of a plan set, '
                  'listed and not analysed: '+', '.join(folders_not_analysed)+'.', '']
    if missing_sets:
        lines += ['Plan sets without a plan index (pre-specified, not executed, for the reason given; the denominators are '
                  'those of Section 7): '
                  + '; '.join(f"{entry['plan_set']} ({entry['protocol_denominator']}; reason "
                              f"{entry.get('not_executed_reason') or 'not given'}"
                              + (f", preparation outcome {entry['preparation_outcome']}" if entry.get('preparation_outcome')
                                 else '')+')' for entry in missing_sets)+'.', '']
    lines += ['## T-E2.1. E2a: full-volume identity, crop versus full equality', '']
    lines += markdown_table(['Collection', 'Engine', 'Attempted / planned', 'Complete / attempted', 'Exact / complete',
                             'Crop = full / complete', 'S/V/I/U', 'Paired states agree', 'Not attempted',
                             'Other not completed', 'Peak memory, MiB', 'Flagged sources'],
                            [[COLLECTION_NAMES.get(row['collection'], row['collection']), ENGINE_NAMES[row['engine']],
                              row['attempted_planned'], f"{row['completed_pairs']}/{row['native_planned_pairs']}",
                              f"{row['exact_preservation_pairs']}/{row['completed_pairs']}", row['equality_n_completed'],
                              state_counts(row['relationship_outcomes']), row['paired_states_agree'],
                              ', '.join(item['source_id'].split('_', 2)[-1] for item in row['not_attempted']) or 'none',
                              counts_text({key: value for key, value in row['not_completed_reasons'].items()
                                           if not key.startswith('not_attempted')}),
                              median_range(row['worker_peak_mib']), short_sources(row.get('flagged_sources') or [])]
                             for row in t1['rows']])
    durations = [f"{COLLECTION_NAMES.get(row['collection'], row['collection'])} {ENGINE_NAMES[row['engine']]}: worker "
                 f"{median_range(row['worker_wall_seconds_on_ac'])} s, audited arm "
                 f"{median_range(row['audited_arm_seconds_on_ac'])} s (n = {row['worker_wall_seconds_on_ac']['n']} on AC"
                 + (f"; flagged: {', '.join(name.split('_', 2)[-1] for name in row['durations_flagged_not_on_ac_or_unknown'])}"
                    if row['durations_flagged_not_on_ac_or_unknown'] else '')+')' for row in t1['rows']]
    lines += ['', 'Single-run durations, median (range): '+('; '.join(durations) if durations else 'none')+'.']
    findings = [f"{COLLECTION_NAMES.get(row['collection'], row['collection'])} {ENGINE_NAMES[row['engine']]}: "
                f"{', '.join(name.split('_', 2)[-1] for name in row['non_equal_slots'])} (by family "
                f"{counts_text(row['non_equal_features_by_family'])}; by kind "
                f"{counts_text(row['non_equal_features_by_kind'])})" for row in t1['rows'] if row['non_equal_slots']]
    lines += ['', 'Slots with a non-equal feature (observed arm; every feature in T-E2.1_slots.csv): '+
              ('; '.join(findings) if findings else 'none')+'.']
    lines += ['', *[f'- {text}' for text in t1['footnotes']], '']
    lines += ['## T-E2.2. E2b and E2c: resampled extraction by extent', '']
    body = []
    for row in t2['rows']:
        versus10, versus_full = row.get('vs_10mm') or {}, row.get('vs_full') or {}
        coverage = counts_text(row['reported_coverage_obligations'])+f"; absent: {row['coverage_field_absent']}"
        m4 = row['m4']
        undetermined = m4['undetermined']+m4['not_evaluable']+m4.get('upper_bound_only', 0)
        body.append([COLLECTION_NAMES.get(row['collection'], row['collection']), ENGINE_NAMES[row['engine']],
                     WORKFLOW_NAMES.get(row['workflow'], row['workflow']), row['extent'],
                     f"{row['completed_pairs']}/{row['intention_to_evaluate_pairs']}",
                     f"{row['exact_preservation_pairs']}/{row['completed_pairs']}", state_counts(row['relationship_outcomes']),
                     versus10.get('paired_states_agree', 'reference') if versus10 else 'reference',
                     coverage, 'n/a' if row['engine'] == 'mirp' else f"{m4['present']}/{m4['absent']}/{undetermined}",
                     m4_cell(row),
                     (f"{present(versus10.get('median_ratio'))}; {present(versus10.get('maximum_ratio'))}"
                      if versus10 else 'reference'),
                     (f"{present(versus_full.get('median_ratio'))}; {present(versus_full.get('maximum_ratio'))}"
                      if versus_full else 'n/a'),
                     median_range(versus10.get('grid_offset_max_abs_mm')) if versus10 else 'reference',
                     median_range(versus_full.get('grid_offset_max_abs_mm')) if versus_full else 'n/a',
                     short_sources(row.get('flagged_sources') or [])])
    lines += markdown_table(['Collection', 'Engine', 'Workflow', 'Extent', 'Complete / planned', 'Exact / complete',
                             'S/V/I/U', 'States agree with 10 mm', 'Coverage obligations',
                             'M4 slots present/absent/undetermined', 'M4 voxels',
                             '|Δf|/IQR vs 10 mm (median; max)', '|Δf|/IQR vs full (median; max)',
                             'Grid offset vs 10 mm, max axis, mm', 'Grid offset vs full, max axis, mm',
                             'Flagged sources'], body)
    m4 = [f"{check['prediction']}: {check['verdict']} ({check['wording']})" for check in t2.get('m4_checks') or []]
    if m4:
        lines += ['', 'M4 predictions (E2-AN07): '+'; '.join(m4)+'.']
    lines += ['', *[f'- {text}' for text in t2['footnotes']], '']
    for table, title in ((t3, 'T-E2.3. E2d: never-used extension cohort (Table 3 format)'),
                         (t4, 'T-E2.4. E2e: multi-label ROIs (Table 3 format)')):
        lines += [f'## {title}', '']
        header = ['Collection'] + (['Label'] if table is t4 else []) + ['Engine', 'Workflow', 'Complete / planned',
                                                                         'Exact / complete', 'S/V/I/U', 'Not completed',
                                                                         'E2-P agreement']
        lines += markdown_table(header, [[COLLECTION_NAMES.get(row['collection'], row['collection'])] +
                                         ([row['roi_label']] if table is t4 else []) +
                                         [ENGINE_NAMES[row['engine']], WORKFLOW_NAMES.get(row['workflow'], row['workflow']),
                                          row['complete_planned'], row['exact_complete'], row['states_svIu'],
                                          row['not_completed'], row['e2p_agreement']]
                                         for row in table['rows']])
        reasons = [f"{row_name(row, table is t4)}: {counts_text(row['not_completed_reasons'])}"
                   for row in table['rows'] if row['not_completed']]
        lines += ['', 'Not completed, by final state and reason: '+('; '.join(reasons) if reasons else 'none')+'.']
        lines += ['', 'Obligations (ESM Table A1 format):', '']
        lines += markdown_table(['Collection'] + (['Label'] if table is t4 else []) + ['Level', 'Observed checkpoints',
                                                                                       'Coverage obligation counts',
                                                                                       'Reuse obligation counts',
                                                                                       'Without coverage / reuse field'],
                                [[COLLECTION_NAMES.get(row['collection'], row['collection'])] +
                                 ([row['roi_label']] if table is t4 else []) +
                                 [row['level'] if row['engine'] is None else
                                  f"{ENGINE_NAMES[row['engine']]} {WORKFLOW_NAMES.get(row['workflow'], row['workflow'])}",
                                  row['observed_checkpoints'], row['coverage_obligation_counts'],
                                  row['reuse_obligation_counts'],
                                  f"{row['checkpoints_without_coverage_field']} / {row['checkpoints_without_reuse_field']}"]
                                 for row in table['obligations']])
        lines += ['', *[f'- {text}' for text in table['footnotes']], '']
    lines += ['## T-E2.5. E2-P: agreement of predicted and observed pair states', '']
    status = t5.get('status', 'evaluated')
    if status == 'evaluated':
        lines += markdown_table(['Plan set', 'Collection', 'Extent', 'Label', 'Agreement n/N', 'Planned',
                                 'Without valid prediction', 'Not completed', 'Flagged'],
                                [[row['plan_set'], COLLECTION_NAMES.get(row['collection'], row['collection']),
                                  row['extent'], row['roi_label'], f"{row['agree']}/{row['N']}", row['planned'],
                                  row['without_valid_prediction'], row['not_completed'],
                                  'yes' if row.get('flags') else 'no'] for row in t5['summary_rows']])
        lines += ['', 'Confusion (rows predicted S/I/U and no valid prediction; columns observed S/V/I/U and not '
                      'completed):', '']
        lines += markdown_table(['Plan set', 'Collection', 'Extent', 'Label', 'Engine', 'Workflow', 'n/N', 'Predicted S',
                                 'Predicted I', 'Predicted U', 'No valid prediction'],
                                [[row['plan_set'], COLLECTION_NAMES.get(row['collection'], row['collection']),
                                  row['extent'], row['roi_label'], ENGINE_NAMES[row['engine']],
                                  WORKFLOW_NAMES.get(row['workflow'], row['workflow']), f"{row['agree']}/{row['N']}",
                                  *['/'.join(str(row['matrix'][predicted][column]) for column in (*STATES, NOT_COMPLETED))
                                    for predicted in (*PREDICTED_STATES, 'no valid prediction')]]
                                 for row in t5['confusion_rows']])
        lines += ['', 'Disagreements (checkpoint evidence in T-E2.5_disagreements.csv):', '']
        lines += markdown_table(['Plan', 'Input', 'Workflow', 'Predicted', 'Observed', 'Attribution'],
                                [[item['plan_id'], item['input_id'], item['workflow'],
                                  LETTER.get(item['predicted_state'], '-'), LETTER.get(item['observed_state'], '-'),
                                  item['attribution'] or 'none'] for item in t5['disagreements']]
                                or [['none', '', '', '', '', '']])
    else:
        lines += [f'Agreement, confusion and disagreements: {status}.']
    lines += ['', 'Observed V, each a sampling violation with retained evidence:', '']
    lines += markdown_table(['Plan', 'Input', 'Workflow', 'Predicted', 'Retained evidence'],
                            [[item['plan_id'], item['input_id'], item['workflow'], LETTER.get(item['predicted_state'], '-'),
                              item['retained_evidence']] for item in t5['observed_violations']] or [['none', '', '', '', '']])
    lines += ['', 'Tie-plane rule (PyRadiomics), per plan set x collection x extent x label x workflow:', '']
    lines += markdown_table(['Plan set', 'Collection', 'Extent', 'Label', 'Workflow', 'Slots', 'Axes agree / checked',
                             'Rule ties, ambiguity', 'Rule ties, none', 'No rule tie, ambiguity', 'No rule tie, none',
                             'Not evaluable', 'Discordant with the report', 'E2-P check: agree / tie planes = analyse / n',
                             'Rule planes equal to E2-P', 'P/Q differs from the exact rational'],
                            [[row['plan_set'], COLLECTION_NAMES.get(row['collection'], row['collection']),
                              extent_label({'extent': row['extent'], 'context_mm': row['context_mm']}), row['roi_label'],
                              WORKFLOW_NAMES.get(row['workflow'], row['workflow']), row['slots'],
                              f"{row['axes_agree']}/{row['axes_checked']}",
                              *[row['rule_ties_and_predicted_roi_ambiguity'][name] for name in (
                                  'rule ties, ambiguity', 'rule ties, none', 'no rule tie, ambiguity', 'no rule tie, none',
                                  'not evaluable')],
                              ', '.join(row['discordant_with_observed_report']) or 'none',
                              f"{row['e2p_agreement_with_roi_ambiguity']} / {row['e2p_tie_planes_equal_analyse']} / "
                              f"{row['e2p_checks']}",
                              f"{row['rule_planes_equal_to_e2p']}/{row['rule_planes_compared_with_e2p']}",
                              f"{', '.join(row.get('reconstruction_differs_from_exact') or []) or 'none'} "
                              f"({row.get('exact_ratios_compared', 0)} compared)"]
                             for row in t5['tie_rows']] or [['none']+['']*15])
    checks = t5.get('file_checks')
    if checks:
        lines += ['', 'Predictions file checks. '+'; '.join(f'{name}: {value}' for name, value in checks.items())+'.']
    items = t5.get('work_items')
    if items:
        lines += ['', f"E2-P work items ({items['terms']}; descriptive): {items['planned_items']} planned; final state "
                      f"and reason: {counts_text(items['final_state_and_reason'])}; memo_verification_failed: "
                      f"{items['memo_verification_failed']}; attempts: {counts_text(items['attempts'])}; memo: "
                      f"{items['memo']['grids']} grid records, {items['memo']['memo_calls']} calls, "
                      f"{items['memo']['memo_hits']} hits, {items['memo']['grids_not_verified']} grids not verified; "
                      f"concurrent workers per item: {counts_text(items['concurrent_workers'])}; serial items: "
                      f"{items['serial_items']}; power compromised: {items['power_compromised_items']}; source image "
                      f"data types: {counts_text(items['source_image_datatypes'])}"
                      + (f"; reason codes outside the E2-P terms: {counts_text(items['reason_codes_outside_the_e2p_terms'])}"
                         if items['reason_codes_outside_the_e2p_terms'] else '')+'.']
    lines += ['', *[f'- {text}' for text in t5['footnotes']], '']
    if figure_record:
        lines += ['## F-E2', '', figure_record['caption'], '']
    return '\n'.join(lines)+'\n'


def figure(details_e2a, details_e2bc, path_pdf, path_png):
    """F-E2: pair-level states by extent and collection, stacked counts with hatch patterns (Section 12)."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    from matplotlib.text import Text
    plt.rcParams.update({'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8, 'xtick.labelsize': 8,
                         'ytick.labelsize': 8, 'legend.fontsize': 8, 'pdf.fonttype': 42, 'ps.fonttype': 42,
                         'font.family': 'DejaVu Sans', 'axes.formatter.use_mathtext': False, 'hatch.linewidth': 0.6})
    categories = (('satisfied', 'S', '#ffffff', ''), ('violated', 'V', '#404040', 'xx'),
                  ('indeterminate', 'I', '#bdbdbd', '////'), ('unavailable', 'U', '#7f7f7f', '...'),
                  (NOT_COMPLETED, 'not completed', '#ffffff', '\\\\\\'))
    bars = {}
    for detail in details_e2a:
        crop = detail.get('crop_state')
        key_full = (detail['collection'], detail['engine'], detail['workflow'], 'full volume')
        bars.setdefault(key_full, []).append(detail['full_state'] or NOT_COMPLETED)
        key_crop = (detail['collection'], detail['engine'], detail['workflow'], '10 mm (E0b)')
        bars.setdefault(key_crop, []).append(crop or NOT_COMPLETED)
    for detail in details_e2bc:
        key = (detail['collection'], detail['engine'], detail['workflow'], detail['extent_label'])
        bars.setdefault(key, []).append(detail['pair_state'] or NOT_COMPLETED)
    collections = sorted({key[0] for key in bars}, key=lambda value: COLLECTION_ORDER.get(value, 9))
    if not collections:
        return None
    fig, axes = plt.subplots(len(collections), 1, figsize=(FIGURE_WIDTH_MM/25.4, 2.35*len(collections)+.45),
                             squeeze=False)
    letters = 'abcd'
    short = {'10 mm (E0b)': '10', '30 mm': '30', '60 mm': '60', 'full volume': 'F'}
    panels = []
    for number_panel, (axis, collection) in enumerate(zip(axes[:, 0], collections, strict=True)):
        keys = sorted([key for key in bars if key[0] == collection],
                      key=lambda key: (ENGINES.index(key[1]), WORKFLOW_ORDER.get(key[2], 9), EXTENT_ORDER.get(key[3], 9)))
        positions, labels, clusters, x = [], [], [], 0.
        previous = None
        for key in keys:
            if previous is not None and key[1:3] != previous:
                x += .7
            if not clusters or clusters[-1][0] != key[1:3]:
                clusters.append([key[1:3], x, x])
            clusters[-1][2] = x
            positions.append(x)
            labels.append(short.get(key[3], key[3]))
            previous = key[1:3]
            x += 1.
        for position, key in zip(positions, keys, strict=True):
            counts = Counter(bars[key])
            bottom = 0
            for state, _, colour, hatch in categories:
                value = counts.get(state, 0)
                if value:
                    axis.bar(position, value, bottom=bottom, width=.8, color=colour, edgecolor='black',
                             hatch=hatch, linewidth=.6)
                    bottom += value
        axis.set_xticks(positions)
        axis.set_xticklabels(labels)
        axis.set_xlim(-.7, x-.3)
        axis.set_ylabel('slots')
        top = max(len(value) for key, value in bars.items() if key[0] == collection)
        axis.set_ylim(0, top*1.05)
        for (engine, workflow), start, end in clusters:
            axis.text((start+end)/2, -0.30, f"{ENGINE_NAMES[engine]}\n{WORKFLOW_NAMES.get(workflow, workflow)}",
                      transform=axis.get_xaxis_transform(), ha='center', va='top', fontsize=8)
        axis.text(-.07, 1.02, letters[number_panel], transform=axis.transAxes, fontsize=8, fontweight='bold',
                  va='bottom', ha='right')
        panels.append({'letter': letters[number_panel], 'collection': collection})
    handles = [Patch(facecolor=colour, edgecolor='black', hatch=hatch, label=label)
               for _, label, colour, hatch in categories]
    fig.legend(handles=handles, loc='upper center', ncol=5, frameon=False, bbox_to_anchor=(.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, .93))
    fig.subplots_adjust(hspace=.95)
    fig.savefig(path_pdf, metadata={'Title': 'F-E2', 'Subject': LABEL})
    fig.savefig(path_png, dpi=300, metadata={'Title': 'F-E2', 'Description': LABEL})
    texts = [text for text in fig.findobj(Text) if text.get_visible() and text.get_text().strip()]
    size = fig.get_size_inches().tolist()
    record = {'width_mm': size[0]*25.4, 'height_mm': size[1]*25.4, 'maximum_height_mm': MAX_FIGURE_HEIGHT_MM,
              'minimum_font_pt_measured': min(text.get_fontsize() for text in texts) if texts else None,
              'mathtext_labels': any(text.get_text().count('$') >= 2 for text in texts), 'panels': panels,
              'bars': len(bars)}
    plt.close(fig)
    panel_text = ' '.join(f"({panel['letter']}) {COLLECTION_NAMES.get(panel['collection'], panel['collection'])}."
                          for panel in panels)
    record['caption'] = (f'{LABEL} Pair-level sampling states of the E2a to E2c slots by extent, engine and workflow: '
                         '10 = the 10-mm crops (E0b re-extraction, reused), 30 and 60 = context crops, F = full volume. '
                         'Each bar stacks the slots of one source group (planned slots, including those not attempted '
                         'or not completed); states are distinguished by pattern as well as shade: S open, V cross-'
                         'hatched, I diagonal hatching, U dotted, not completed backward hatching. Nothing is pooled '
                         f'across collections. {panel_text}')
    return record


# ---------------------------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------------------------

def flag_footnotes(slots, only=None):
    """The Section 3 flags of the slots a table shows (E2-AN08): one footnote per flag text, naming its slots."""
    found = {}
    for slot in sorted(slots, key=lambda value: (sort_key(value), value['plan_set'] != 'E0b')):
        for flag in slot.get('flags') or []:
            if only is None or flag.startswith(only):
                name = (f"{slot['input_id']} ({ENGINE_NAMES.get(slot['engine'], slot['engine'])}, "
                        f"{WORKFLOW_NAMES.get(slot['workflow'], slot['workflow'])})")
                names = found.setdefault(flag, [])
                if name not in names:
                    names.append(name)
    return [f"Flagged ({'; '.join(names)}): {flag}" for flag, names in found.items()]


def run_footnotes(plan_set_names, sets, runs, launchers, slots, cutoff):
    """The footnotes of one table on its runs: cut final lines (E2-AN02), launcher tallies that differ (E2-AN01),
    run_interrupted slots, records from a technical retry and sets not executed by the cut-off (E2-AN03)."""
    notes = []
    for plan_id, run in sorted(runs.items()):
        if run['plan_set'] not in plan_set_names:
            continue
        for attempt in run.get('attempts') or []:
            if attempt['truncated_final_line']:
                notes.append(f"{plan_id} ({attempt['attempt']}): the final line of "
                             f"{' and '.join(attempt['truncated_final_line'])} was cut short and is not used as a record "
                             '(truncated_final_line); a slot whose ledger row was on it is started_without_record '
                             '(E2-AN02).')
    for name in plan_set_names:
        for attempt in (launchers.get(name) or {}).get('attempts') or []:
            if attempt['agree'] is False:
                recorded = attempt['launcher_final_state_counts'] or {}
                analysed = attempt['analysis_final_state_counts_through_attempt']
                differing = [f'{state} {recorded.get(state, 0)} vs {analysed[state]}' for state in FINAL_STATES
                             if recorded.get(state, 0) != analysed[state]]
                notes.append(f"The final-state tallies of the launcher run record of {name} ({attempt['attempt']}) "
                             f"differ from this analysis (launcher vs analysis: {'; '.join(differing)}); see "
                             'analysis_record.json, launcher_run_records (E2-AN01).')
    interrupted = sorted({f"{slot['plan_set']} ({slot.get('attempt') or 'never started'})" for slot in slots
                          if slot['plan_set'] in plan_set_names and slot.get('run_label') == 'run_interrupted'})
    if interrupted:
        notes.append('run_interrupted: the slots of an interrupted run (run record interrupted or written by close-out, '
                     'or a run confirmed with --interrupted-run) carry this label: '+', '.join(interrupted)+' (E2-AN03).')
    retried = Counter(f"{slot['plan_set']} {slot['attempt']}" for slot in slots if slot['plan_set'] in plan_set_names
                      and slot.get('attempt') not in (None, FIRST_ATTEMPT) and slot.get('started'))
    if retried:
        notes.append('Slots whose ledger row or attempt start comes from a technical retry, because no earlier attempt '
                     'has a ledger row for them (E2-AN02): '
                     + ', '.join(f'{name}: {value}' for name, value in sorted(retried.items()))+'.')
    late = [name for name in plan_set_names if (sets.get(name) or {}).get('not_executed_time')]
    if late:
        notes.append(f"{', '.join(late)}: {NOT_EXECUTED_TIME}; not started by the cut-off ({cutoff}), so every planned "
                     'slot is unstarted (not_executed_time) (E2-AN03).')
    return notes


def launcher_predictions_check(sets, predictions_sha256):
    """E2-AN04: every run metadata and run record of the launcher (every attempt of every set with a plan index)
    records the SHA-256 of the analysed predictions.json, and at least one run metadata exists."""
    records, problems = [], []
    for name, data in sets.items():
        if not data.get('index'):
            continue
        for launcher in data.get('launchers') or []:
            for kind, present, value, file in (
                    ('run_metadata', launcher.get('metadata_present'), launcher.get('metadata_predictions_sha256'),
                     launcher.get('metadata_file')),
                    ('run_record', launcher.get('present'), launcher.get('predictions_sha256'), launcher.get('file'))):
                if not present:
                    continue
                records.append({'file': file, 'kind': kind, 'predictions_sha256': value,
                                'equal': value == predictions_sha256})
                if value != predictions_sha256:
                    problems.append(f"{file} records {'no' if value is None else 'another'} SHA-256 of predictions.json")
    metadata = sum(record['kind'] == 'run_metadata' for record in records)
    if not metadata:
        problems.append('no E2 run metadata records the SHA-256 of predictions.json')
    return {'records': records, 'run_metadata': metadata, 'problems': problems, 'passed': not problems}


def prospective_check(predictions_input, sets):
    """E2-AN04: whether the predictions are shown prospective (committed before the first E2 worker and unchanged
    since, and named by every launcher record)."""
    commit = predictions_input.get('commit_check') or {}
    launchers = launcher_predictions_check(sets, predictions_input.get('sha256'))
    problems = []
    if commit.get('committed_before_first_worker') is not True:
        problems.append(f"not shown committed before the first E2 worker (commit check: {commit.get('verdict')})")
    if commit.get('unchanged_since_commit') is not True:
        problems.append('not shown unchanged since that commit')
    problems += launchers['problems']
    return {'passed': not problems, 'problems': problems, 'commit_check_verdict': commit.get('verdict'),
            'launcher_records': launchers}


def t5_status(predictions_input, read, prospective):
    """The scoring status of T-E2.5 (Section 7.1, E2-AN04)."""
    if predictions_input is None:
        return 'not evaluable: predictions file absent'
    if predictions_input.get('document') is None:
        return 'not evaluable: predictions file cannot be parsed'
    if not (read or {}).get('schema_valid'):
        return 'not evaluable: predictions file does not follow the schema'
    if not (prospective or {}).get('passed'):
        return NOT_PROSPECTIVE
    return 'evaluated'


def run_analysis(inputs, output_dir, make_figure=True):
    """All endpoints from verified inputs. Refuses unless the analysis readings are bound before execution (PF-02,
    inputs['readings_binding']). The public outputs are written to a staging folder, checked (path-free, labelled) and
    renamed; on any exception the staging folder is removed and nothing is renamed."""
    output_dir = Path(output_dir)
    staging = output_dir.with_name(output_dir.name+'.staging')
    if output_dir.exists() or staging.exists():
        raise AnalysisError('The E2 analysis folder or its staging folder already exists.')
    binding = inputs.get('readings_binding') or {}
    digest = readings_sha256()
    if binding.get('passed') is not True or binding.get('readings_sha256') != digest:
        raise AnalysisError(f'The analysis readings (ANALYSIS_READINGS, SHA-256 {digest}) are not bound before execution: '
                            + ('; '.join(binding.get('problems') or []) or 'no binding of these readings') +
                            '. DEVIATIONS.md needs the entry printed by --print-amendment and the E2 section of '
                            'CLARIFICATIONS.md the block printed by --print-clarification, committed and pushed before '
                            'the first E2 worker started (PF-02).')
    sets = inputs['sets']
    slots, runs = build_slots(sets, inputs['planned_slots'], inputs.get('expected_totals', EXPECTED_TOTALS))
    gate, e0b_ledgers = inputs['e0b_gate'], inputs['e0b_ledgers']
    e0b_slots, spread = e0b_reference(gate, e0b_ledgers, inputs['e0b_vector_dir'])
    groups_iqr = {name: group_iqr(group) for name, group in spread.items()}
    spread_summary = {name: {'planned': group['planned'], 'usable': len(group['usable']), 'unusable': group['unusable'],
                             'shortfall_from_12': max(inputs.get('spread_units', NATIVE_SPREAD_UNITS)-len(group['usable']), 0),
                             'features': len(groups_iqr[name]),
                             'iqr_status_counts': dict(Counter(value['status'] for value in groups_iqr[name].values()))}
                      for name, group in sorted(spread.items())}
    plan_info = {entry['plan_id']: {'plan_set': plan_set, 'engine': entry['engine'], 'roi_label': entry['roi_label']}
                 for plan_set, data in sets.items() if data.get('index') for entry in data['index']['plans']}
    # E2-AN04: valid prediction entries feed M4 and the tie-plane check; agreement is scored only when the predictions
    # are shown prospective.
    predictions_input = inputs.get('predictions')
    read = predictions = prospective = None
    if predictions_input is not None:
        read = read_predictions(predictions_input.get('document'), slots, plan_info)
        if read['schema_valid']:
            predictions = read['predictions']
            prospective = prospective_check(predictions_input, sets)
    status = t5_status(predictions_input, read, prospective)
    scored = status == 'evaluated'
    cells, disagreements, violations = evaluate_predictions(slots, predictions if scored else None)
    if not scored:
        cells, disagreements = {}, []
        for item in violations:
            item['predicted_state'] = None
    tie_rows = tie_rule_rows(slots, predictions)
    crop_boxes, context_boxes = inputs['crop_boxes'], inputs['context_boxes']
    t1_rows, t1_details = e2a_endpoints(slots, e0b_slots, groups_iqr)
    t2_rows, t2_details, t2_features, m4_checks = e2bc_endpoints(slots, e0b_slots, gate['slots'], groups_iqr,
                                                                 crop_boxes, context_boxes, predictions)
    t3_rows, t3_obligations, t3_sources = prepared_tables(slots, ('E2d',), False, cells, scored)
    t4_rows, t4_obligations, t4_sources = prepared_tables(slots, ('E2e_hippocampus', 'E2e_prostate'), True, cells,
                                                          scored)
    not_executed = inputs.get('not_executed') or {}
    cutoff = inputs.get('cutoff') or {}
    missing_sets = [{'plan_set': name, 'protocol_section': plans.SECTION[name],
                     'protocol_denominator': PROTOCOL_DENOMINATOR_TEXT[name],
                     'not_executed_reason': not_executed.get(name),
                     'state': f"pre-specified, not executed ({not_executed.get(name) or 'no plan index'})",
                     'preparation_outcome': ((sets.get(name) or {}).get('preparation_record') or {}).get('outcome'),
                     'preparation_stop': ((sets.get(name) or {}).get('preparation_record') or {}).get('stop')}
                    for name in plans.PLAN_SETS if (sets.get(name) or {}).get('index') is None]
    launchers = launcher_comparison(sets, slots)
    executed = {name: {'runs_present': sum(run['run_present'] for run in runs.values() if run['plan_set'] == name),
                       'runs_without_summary': sorted(plan_id for plan_id, run in runs.items()
                                                      if run['plan_set'] == name and run['run_present']
                                                      and not run['summary_present']),
                       'plans_created': sum(run['plan_set'] == name for run in runs.values()),
                       'attempts': [FIRST_ATTEMPT]+list(sets[name].get('retries') or []),
                       'run_interrupted': any(slot['plan_set'] == name and slot.get('run_label') == 'run_interrupted'
                                              for slot in slots)}
                for name in plans.PLAN_SETS if (sets.get(name) or {}).get('index') is not None}

    def set_state(name):
        data = sets.get(name) or {}
        if data.get('index') is None:
            return next(entry['state'] for entry in missing_sets if entry['plan_set'] == name)
        return NOT_EXECUTED_TIME if data.get('not_executed_time') else 'planned'

    def notes(names):
        return run_footnotes(names, sets, runs, launchers, slots, cutoff.get('utc'))
    of_sets = {names: [slot for slot in slots if slot['plan_set'] in names]
               for names in (('E2a',), ('E2b', 'E2c', 'E2c_full'), ('E2d',), ('E2e_hippocampus', 'E2e_prostate'))}
    t1_footnotes = [
        LABEL, NOT_POOLED,
        'Planned = intention-to-evaluate slots (12 sources per collection x engine); attempted = slots the Appendix B.4 '
        'memory rule admits; Complete / attempted counts completed pairs; Exact = exact native-output preservation.',
        'Crop = full: every feature bitwise equal (Section 12: same names and value types, float64 bit patterns, '
        'identical NaN positions; -0.0 differs from 0.0), crop (E0b slot of the same source, engine and workflow) '
        'versus full volume, in the observed and the direct arm; PyRadiomics 107 values, MIRP the columns with the '
        'Section 1.5 item 8 prefixes. Any non-equal feature is a finding and is listed in T-E2.1_slots.csv, classified '
        'with the value type compared first (type, then NaN position, signed zero, value; E2-AN08).',
        'Paired states: crop state -> full-volume state of the same source. S/V/I/U: completed pair-level states.',
        f'Peak memory: worker PeakWorkingSetSize, median (range); durations: {TIMING_RULE}.',
        FINAL_STATES_NOTE, *notes(('E2a',)), *flag_footnotes(of_sets[('E2a',)])]
    t2_footnotes = [
        LABEL, NOT_POOLED,
        '10 mm (E0b): the E0b re-extraction of the frozen 10-mm crops, reused and not re-run (Section 7.4). Planned = '
        'intention-to-evaluate slots, including slots not attempted under the memory rule.',
        '|Δf|/IQR: |f_X - f_R| over the IQR of the usable E0b spread units of the same collection x engine x workflow '
        '(observed arm, numpy.percentile linear); median and maximum over (slot, feature) pairs; missing or nonfinite '
        'values or spreads and zero IQRs are excluded and counted (a non-zero difference with zero IQR is flagged).',
        'Grid offset: analytic, from the declared grids and the crop boxes, folded to half a target voxel; the maximum '
        'over axes per slot, median (range) over slots, in mm, against the 10-mm crop and against the full volume. '
        'Equality is not expected (Section 7.3).',
        'Coverage obligations: as counted by the frozen aggregator; "absent" = checkpoints without the field.',
        'M4 (E2-AN07): support-face ambiguous intensity voxels of PyRadiomics loaded_input; slots present/absent/'
        'undetermined (undetermined includes not evaluable and upper bound only). M4 voxels: median (range) over the '
        'slots where M4 is determined; "≤ n" is the largest upper bound min(face positions, observed ambiguous voxels) '
        'over the slots where it is not. At the 10-mm level (E0b slots, which E2-P does not predict) only that upper '
        'bound is reported, marked "≤"; it is an upper bound, not a count.',
        FINAL_STATES_NOTE, *notes(('E2b', 'E2c', 'E2c_full')), *flag_footnotes(of_sets[('E2b', 'E2c', 'E2c_full')])]
    prepared_footnotes = [
        LABEL, NOT_POOLED,
        'Complete / planned: completed pairs over intention-to-evaluate slots; ineligible sources and failed '
        'preparations stay in the denominator with their reason codes (not_attempted: ineligible; not_constructible: '
        'preparation failed). Exact = exact native-output preservation. S/V/I/U: completed pair-level states.',
        'Feature values: only digests are kept and no feature value is analysed (Section 7.5).',
        'Obligations: coverage and reuse obligation counts over the observed checkpoints of completed pairs, with '
        'the checkpoints that do not emit the field counted separately; they are not added to pair denominators.',
        'E2-P agreement: predicted versus observed pair state, completed slots with a valid prediction (T-E2.5); '
        f"{'scored' if scored else status}."]
    t3_footnotes = prepared_footnotes+[FINAL_STATES_NOTE, *notes(('E2d',)), *flag_footnotes(of_sets[('E2d',)])]
    t4_footnotes = prepared_footnotes+[plans.DEVELOPMENT_EXPOSED, plans.LABEL_IMPLEMENTATION,
                                       'Per-label eligibility: at least 8 voxels and a bounding-box extent of at least 2 '
                                       'on each axis (Section 7.6); label-ineligible slots are not attempted.',
                                       FINAL_STATES_NOTE, *notes(('E2e_hippocampus', 'E2e_prostate')),
                                       *flag_footnotes(of_sets[('E2e_hippocampus', 'E2e_prostate')])]
    # E2-AN08: T-E2.5 carries the Section 3 item 1 flag (la_014 x PyRadiomics) of the slots it shows.
    t5_flag = 'Section 3 item 1'
    cell_flags = {}
    for slot in slots:
        if slot['harness_slot'] is None:
            continue
        key = (slot['plan_set'], slot['collection'], slot['extent'], slot['context_mm'], slot['roi_label'],
               slot['engine'], slot['workflow'])
        for flag in slot.get('flags') or []:
            if flag.startswith(t5_flag) and flag not in cell_flags.setdefault(key, []):
                cell_flags[key].append(flag)
    summary_rows, confusion_rows = [], []
    summaries = {}
    for key, cell in sorted(cells.items(), key=lambda item: (SET_ORDER.get(item[0][0], 99),
                                                             COLLECTION_ORDER.get(item[0][1], 9), item[0][3] or 0,
                                                             item[0][4], ENGINES.index(item[0][5]),
                                                             WORKFLOW_ORDER.get(item[0][6], 9))):
        plan_set, collection, extent, context, label, engine, workflow = key
        extent_text = extent_label({'extent': extent, 'context_mm': context})
        confusion_rows.append({'plan_set': plan_set, 'collection': collection, 'extent': extent_text, 'roi_label': label,
                               'engine': engine, 'workflow': workflow, 'status_label': cell['status_label'],
                               'agree': cell['agree'], 'N': cell['N'], 'planned': cell['planned'],
                               'matrix': cell['matrix'], 'flags': cell_flags.get(key, [])})
        summary = summaries.setdefault((plan_set, collection, extent_text, label),
                                       {'agree': 0, 'N': 0, 'planned': 0, 'without_valid_prediction': 0,
                                        'not_completed': 0, 'status_label': cell['status_label'], 'flags': []})
        summary['agree'] += cell['agree']
        summary['N'] += cell['N']
        summary['planned'] += cell['planned']
        summary['without_valid_prediction'] += sum(cell['matrix']['no valid prediction'].values())
        summary['not_completed'] += sum(cell['matrix'][row][NOT_COMPLETED] for row in cell['matrix'])
        summary['flags'] += [flag for flag in cell_flags.get(key, []) if flag not in summary['flags']]
    for (plan_set, collection, extent_text, label), value in summaries.items():
        summary_rows.append({'plan_set': plan_set, 'collection': collection, 'extent': extent_text, 'roi_label': label,
                             **value})
    prediction_file = None
    if predictions_input is not None:
        prediction_file = {key: value for key, value in predictions_input.items() if key != 'document'}
        prediction_file.update({key: value for key, value in (read or {}).items() if key != 'predictions'})
        prediction_file['valid_predictions'] = len((read or {}).get('predictions') or {})
    tie_summary = tie_rule_summary(tie_rows)
    differing_exact = [f"{row['plan_set']} {row['input_id']} ({WORKFLOW_NAMES.get(row['workflow'], row['workflow'])})"
                       for row in tie_rows if row.get('reconstruction_differs_from_exact')]
    attributed = sum(item['attribution'] == CANDIDATE_DEPENDENT for item in disagreements)
    t5_footnotes = [
        LABEL, NOT_POOLED, f'E2-P scoring: {status} (E2-AN04).',
        'Agreement n/N: N = completed slots with a valid prediction; slots not completed and slots without a valid '
        'prediction are shown in the confusion matrices and never counted as agreement. Predicted states are S, I or '
        'U (U > I > S; V is never predicted). An entry that breaks its own rules, is duplicated, or is completed '
        'with a memo of numerics._gradient_limits not shown verified gives its slot no valid prediction and is listed.',
        f'Disagreements are listed with their checkpoint evidence in T-E2.5_disagreements.csv; {attributed} predicted-S / '
        f'observed-I disagreement(s) are attributed to the {CANDIDATE_DEPENDENT} (E2-AN05); the others are not '
        'attributable from the checkpoint evidence.',
        f'Observed V (sampling violations), listed individually: {len(violations)}.',
        'Tie-plane rule (PyRadiomics): ties iff target/source spacing = P/Q in lowest terms with P even and Q odd, '
        'checked per axis against the planes of the declared grid and per slot against the source-only ROI '
        'ambiguity of the full prediction (T-E2.5_tie_plane_rule.csv). P/Q is rebuilt from the declared scale '
        '(denominator at most 65,536, within 4 ulp) and compared with the exact rational of the declared spacings '
        'that E2-P records; where they differ the exact rational is used (E2-AN06). Slots where they differ: '
        + ('; '.join(differing_exact) if differing_exact else 'none')
        + f" ({sum(bool(row.get('exact_ratios_compared')) for row in tie_rows)} slots compared).",
        *flag_footnotes([slot for slot in slots if slot['harness_slot'] is not None], only=t5_flag)]
    if predictions_input is not None and predictions_input.get('document') is None:
        t5_footnotes.append('The predictions file cannot be parsed; it is listed under files_not_parsed (AF-02).')
    elif predictions_input is not None and (read or {}).get('schema_valid') is False:
        t5_footnotes.append(f"The predictions file does not follow the expected schema ({read.get('schema_problem')}).")
    if prospective is not None and not prospective['passed']:
        t5_footnotes.append('The predictions are not shown prospective: '+'; '.join(prospective['problems'])+'.')
    work_items = (read or {}).get('e2p_work_items')
    staging.mkdir(parents=True)
    try:
        tables = {
            'T-E2.1': {'label': LABEL, 'label_full': LABEL_FULL, 'protocol_section': '7.2',
                       'content': 'E2a: per collection x engine, attempted/planned, completed, preserved, crop-versus-full '
                                  'equality n/completed, full-volume S/V/I/U, not-attempted slots', 'rows': t1_rows,
                       'slots': t1_details, 'spread_units': spread_summary, 'footnotes': t1_footnotes,
                       'value_convention': VALUE_CONVENTION},
            'T-E2.2': {'label': LABEL, 'label_full': LABEL_FULL, 'protocol_section': '7.3, 7.4',
                       'content': 'E2b/E2c: per collection x engine x workflow x extent, states, coverage obligations, M4 '
                                  'voxels, median and maximum |Δf|/IQR, grid offsets against the 10-mm crop and the full '
                                  'volume', 'rows': t2_rows, 'slots': t2_details,
                       'm4_prediction_checks': m4_checks, 'spread_units': spread_summary, 'footnotes': t2_footnotes,
                       'value_convention': VALUE_CONVENTION},
            'T-E2.3': {'label': LABEL, 'label_full': LABEL_FULL, 'protocol_section': '7.5',
                       'content': 'E2d in the Table 3 format (Heart 8, Lung 51 separately) plus obligations and the E2-P '
                                  'score', 'rows': t3_rows, 'obligations': t3_obligations, 'sources': t3_sources,
                       'footnotes': t3_footnotes,
                       'source_summary': (sets.get('E2d') or {}).get('not_planned', {}).get('sources')
                       if (sets.get('E2d') or {}).get('index') else None, 'value_convention': VALUE_CONVENTION},
            'T-E2.4': {'label': LABEL, 'label_full': LABEL_FULL, 'protocol_section': '7.6',
                       'content': 'E2e per collection x label x engine x workflow in the Table 3 format', 'rows': t4_rows,
                       'obligations': t4_obligations, 'sources': t4_sources, 'footnotes': t4_footnotes,
                       'status_labels': {'Task04_Hippocampus': plans.DEVELOPMENT_EXPOSED},
                       'value_convention': VALUE_CONVENTION},
            'T-E2.5': {'label': LABEL, 'label_full': LABEL_FULL, 'protocol_section': '7.1',
                       'content': 'E2-P agreement and confusion', 'status': status, 'prospective': prospective,
                       'summary_rows': summary_rows, 'confusion_rows': confusion_rows, 'disagreements': disagreements,
                       'observed_violations': violations,
                       'tie_plane_rule': {'summary': tie_summary, 'slots': len(tie_rows),
                                          'reconstruction_differs_from_exact': differing_exact},
                       'e2p_work_items': work_items, 'predictions_file': prediction_file, 'footnotes': t5_footnotes,
                       'value_convention': VALUE_CONVENTION}}
        for name, table in tables.items():
            write_json(staging/f'{name}.json', table)
        write_csv(staging/'T-E2.1.csv', t1_rows, ['collection', 'engine', 'workflow', 'attempted_planned',
                                                  'completed_pairs', 'exact_preservation_pairs', 'equality_n_completed',
                                                  'equality_evaluable', 'non_equal_slots', 'non_equal_features_by_family',
                                                  'non_equal_features_by_kind', 'relationship_outcomes',
                                                  'paired_states_agree', 'not_attempted', 'not_completed_reasons',
                                                  'slots_by_attempt', 'run_interrupted_pairs', 'worker_peak_mib',
                                                  'watchdog_tree_peak_mib', 'worker_wall_seconds_on_ac',
                                                  'audited_arm_seconds_on_ac', 'durations_flagged_not_on_ac_or_unknown',
                                                  'flagged_sources', 'flags'])
        write_csv(staging/'T-E2.1_slots.csv', [dict(detail, non_equal_features=(detail['equality'] or {}).get(
            'non_equal_features')) for detail in t1_details],
            ['collection', 'engine', 'workflow', 'source_id', 'input_id', 'harness_slot', 'attempt', 'run_label',
             'final_state', 'reason_code', 'reason', 'crop_state', 'full_state', 'equality_status', 'non_equal_features',
             'worker_peak_mib', 'watchdog_tree_peak_mib', 'watchdog_cap_exceeded', 'worker_wall_seconds',
             'audited_arm_seconds', 'ac_line_online_throughout', 'flags'])
        write_csv(staging/'T-E2.2.csv', t2_rows, ['arm', 'source', 'collection', 'engine', 'workflow', 'extent',
                                                  'intention_to_evaluate_pairs', 'completed_pairs',
                                                  'exact_preservation_pairs', 'relationship_outcomes',
                                                  'reported_coverage_obligations', 'coverage_field_absent',
                                                  'reported_reuse_obligations', 'm4', 'vs_10mm', 'vs_full',
                                                  'not_completed_reasons', 'slots_by_attempt', 'run_interrupted_pairs',
                                                  'worker_peak_mib', 'flagged_sources', 'flags'])
        write_csv(staging/'T-E2.2_slots.csv', t2_details,
                  ['plan_set', 'collection', 'engine', 'workflow', 'extent_label', 'source_id', 'input_id',
                   'harness_slot', 'attempt', 'run_label', 'final_state', 'reason_code', 'pair_state', 'coverage', 'm4',
                   'comparisons', 'worker_peak_mib', 'watchdog_tree_peak_mib', 'worker_wall_seconds',
                   'audited_arm_seconds', 'ac_line_online_throughout', 'source_shape_consistent_with_crop_records',
                   'flags'])
        write_csv(staging/'T-E2.2_features.csv', t2_features, ['plan_set', 'collection', 'engine', 'workflow', 'extent',
                                                               'comparison', 'source_id', 'feature', 'family',
                                                               'absolute_difference', 'iqr', 'ratio', 'status'])
        for name, rows, obligations, sources in (('T-E2.3', t3_rows, t3_obligations, t3_sources),
                                                 ('T-E2.4', t4_rows, t4_obligations, t4_sources)):
            write_csv(staging/f'{name}.csv', rows, ['plan_set', 'collection', 'roi_label', 'engine', 'workflow',
                                                    'status_label', 'complete_planned', 'exact_complete', 'states_svIu',
                                                    'not_completed', 'not_completed_reasons', 'slots_by_attempt',
                                                    'run_interrupted_pairs', 'e2p_agreement', 'checkpoint_count',
                                                    'checkpoint_outcomes', 'flags'])
            write_csv(staging/f'{name}_obligations.csv', obligations,
                      ['plan_set', 'collection', 'roi_label', 'level', 'engine', 'workflow', 'status_label',
                       'observed_checkpoints', 'coverage_obligation_counts', 'reuse_obligation_counts',
                       'checkpoints_without_coverage_field', 'checkpoints_without_reuse_field', 'checkpoint_outcomes'])
            write_csv(staging/f'{name}_sources.csv', sources,
                      ['plan_set', 'collection', 'selection_rank', 'source_id', 'input_id', 'roi_label', 'status_label',
                       'source_eligible', 'label_eligibility', 'slots', 'completed', 'not_planned_reasons',
                       'detailed_reason_codes', 'released_image_shared_with', 'flags'])
        write_csv(staging/'T-E2.5.csv', summary_rows, ['plan_set', 'collection', 'extent', 'roi_label', 'status_label',
                                                       'agree', 'N', 'planned', 'without_valid_prediction',
                                                       'not_completed', 'flags'], notes=(f'E2-P scoring: {status}',))
        write_csv(staging/'T-E2.5_confusion.csv', [dict(row, **{f'predicted_{predicted}': row['matrix'][predicted]
                                                                for predicted in (*PREDICTED_STATES,
                                                                                  'no valid prediction')})
                                                   for row in confusion_rows],
                  ['plan_set', 'collection', 'extent', 'roi_label', 'engine', 'workflow', 'status_label', 'agree', 'N',
                   'planned', *[f'predicted_{predicted}' for predicted in (*PREDICTED_STATES, 'no valid prediction')],
                   'flags'], notes=(f'E2-P scoring: {status}',))
        write_csv(staging/'T-E2.5_disagreements.csv', disagreements+[dict(item, category='observed V')
                                                                     for item in violations],
                  ['plan_set', 'plan_id', 'engine', 'collection', 'workflow', 'roi_label', 'input_id', 'source_id',
                   'harness_slot', 'status_label', 'predicted_state', 'observed_state', 'category', 'attribution',
                   'attribution_conditions_not_met', 'prediction_consistency_problems', 'retained_evidence',
                   'checkpoints'], notes=(f'E2-P scoring: {status}',))
        write_csv(staging/'T-E2.5_tie_plane_rule.csv', tie_rows,
                  ['plan_set', 'plan_id', 'collection', 'extent', 'context_mm', 'roi_label', 'workflow', 'input_id',
                   'source_id', 'status_label', 'declaration_from', 'complete', 'rule_any_tie_plane',
                   'declared_any_tie_plane', 'axes_agree', 'axes', 'exact_ratios_compared',
                   'reconstruction_differs_from_exact', 'predicted_ambiguous_roi_voxels', 'observed_ambiguous_roi_voxels',
                   'rule_agrees_with_full_prediction', 'rule_agrees_with_observed_report', 'e2p_rule_ties',
                   'e2p_agreement_with_roi_ambiguity', 'e2p_tie_planes_equal_analyse', 'e2p_category', 'e2p_axes',
                   'rule_planes_equal_to_e2p'])
        write_csv(staging/'E2_slots.csv', [dict(public_slot(slot), pair_state=pair_state(slot),
                                                exact_preservation=(slot['_record'] or {}).get('native_values_unchanged')
                                                if slot['final_state'] == 'completed' else None)
                                           for slot in sorted(slots, key=sort_key)],
                  ['plan_set', 'arm', 'plan_id', 'engine', 'collection', 'workflow', 'roi_label', 'status_label',
                   'input_id', 'source_id', 'extent', 'context_mm', 'selection_rank', 'harness_slot', 'attempt',
                   'run_label', 'final_state', 'reason_code', 'reason', 'rule', 'source_eligible', 'pair_state',
                   'exact_preservation', 'flags'])
        figure_record = None
        if make_figure:
            figure_record = figure(t1_details, t2_details, staging/'F-E2.pdf', staging/'F-E2.png')
            if figure_record is not None:
                (staging/'F-E2_caption.txt').write_text(figure_record['caption']+'\n', encoding='utf-8')
        file_checks = None
        if prediction_file is not None:
            launcher_records = ((prospective or {}).get('launcher_records') or {}).get('records') or []
            file_checks = {'SHA-256': prediction_file.get('sha256'), 'schema valid': prediction_file.get('schema_valid'),
                           'valid predictions of planned slots': prediction_file.get('valid_predictions'),
                           'planned slots without a valid prediction':
                               len(prediction_file.get('planned_slots_without_prediction') or []),
                           'invalid entries': len(prediction_file.get('invalid_entries') or []),
                           'duplicated slots': len(prediction_file.get('duplicate_keys') or []),
                           'entries naming no E2 slot': len(prediction_file.get('unmatched_entries') or []),
                           'entries for slots not planned': prediction_file.get('not_planned_slot_predictions'),
                           'entries breaking their own rules': len(prediction_file.get('inconsistent') or []),
                           'completed entries with a memo not shown verified':
                               len(prediction_file.get('memo_not_verified') or []),
                           'entries predicting the pair state only': len(prediction_file.get('without_checkpoints') or []),
                           'commit check': ((prediction_file.get('commit_check') or {}).get('verdict')),
                           'launcher records naming its SHA-256':
                               f"{sum(record['equal'] for record in launcher_records)}/{len(launcher_records)}",
                           'E2 records naming its SHA-256': len(prediction_file.get('sha256_recorded_in') or [])}
        markdown = tables_markdown({'rows': t1_rows, 'footnotes': t1_footnotes},
                                   {'rows': t2_rows, 'footnotes': t2_footnotes, 'm4_checks': m4_checks},
                                   {'rows': t3_rows, 'obligations': t3_obligations, 'footnotes': t3_footnotes},
                                   {'rows': t4_rows, 'obligations': t4_obligations, 'footnotes': t4_footnotes},
                                   {'status': status, 'summary_rows': summary_rows, 'confusion_rows': confusion_rows,
                                    'footnotes': t5_footnotes, 'disagreements': disagreements,
                                    'observed_violations': violations, 'tie_rows': tie_summary,
                                    'file_checks': file_checks, 'work_items': work_items},
                                   figure_record, missing_sets, inputs.get('folders_not_analysed', []))
        (staging/'E2_tables.md').write_text(markdown, encoding='utf-8')
        record = {'schema': SCHEMA_RECORD, 'label': LABEL, 'label_full': LABEL_FULL, 'protocol_id': PROTOCOL_ID,
                  'protocol_section': '7', 'analysed_utc': datetime.now(timezone.utc).isoformat(),
                  'inputs': inputs.get('hashes', {}), 'checks': inputs.get('checks', {}),
                  'readings': {'readings_sha256': digest, 'title': READINGS_TITLE,
                               'entries': [reading['id'] for reading in ANALYSIS_READINGS],
                               'deviations_entry': binding.get('entry'),
                               'deviations_entry_sha256': binding.get('entry_sha256'), 'binding': binding},
                  'code_check': inputs.get('code_check'), 'environment': inputs.get('environment'),
                  'analysis_code_sha256': sha256_file(Path(__file__)),
                  'plans_code_sha256': sha256_file(Path(plans.__file__)),
                  'freeze_state': inputs.get('freeze_state'), 'cutoff': cutoff, 'not_executed': not_executed,
                  'plan_sets': {name: {'state': set_state(name), **executed.get(name, {})} for name in plans.PLAN_SETS},
                  'plan_sets_without_index': missing_sets, 'runs': runs,
                  'folders_not_analysed': inputs.get('folders_not_analysed', []),
                  'files_not_parsed': sorted(inputs.get('files_not_parsed') or []),
                  'launcher_run_records': launchers,
                  'interrupted_runs_confirmed': sorted(plan_id for plan_id, run in runs.items()
                                                       if run.get('interrupted_confirmed') and run['run_present']),
                  'final_state_counts': dict(Counter(slot['final_state'] for slot in slots)),
                  'slots_by_attempt': dict(sorted(Counter(slot.get('attempt') or 'none' for slot in slots).items())),
                  'intention_to_evaluate_slots': len(slots), 'predictions_file': prediction_file,
                  'e2p_scoring': {'status': status, 'prospective': prospective},
                  'figure': None if figure_record is None else {key: value for key, value in figure_record.items()
                                                                if key != 'caption'},
                  'value_convention': VALUE_CONVENTION, 'not_pooled': NOT_POOLED,
                  'outputs_sha256': {path.name: sha256_file(path) for path in sorted(staging.iterdir())}}
        write_json(staging/'analysis_record.json', record)
        leaked = [path.name for path in staging.iterdir() if path.suffix in ('.json', '.csv', '.txt', '.md')
                  and PATH_PATTERN.search(path.read_text(encoding='utf-8'))]
        if leaked:
            raise AnalysisError(f'An analysis output contains a path-like string ({", ".join(sorted(leaked))}); nothing '
                                'is published.')
        unlabelled = [path.name for path in staging.iterdir() if path.suffix in ('.json', '.csv', '.txt', '.md')
                      and LABEL not in path.read_text(encoding='utf-8')]
        if unlabelled:
            raise AnalysisError(f'An analysis output lacks the Section 0.2 label ({", ".join(sorted(unlabelled))}).')
        staging.rename(output_dir)
    except BaseException:
        # E2AN-04: nothing half-written is left behind or published.
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return {'slots': slots, 'runs': runs, 'T-E2.1': tables['T-E2.1'], 'T-E2.2': tables['T-E2.2'],
            'T-E2.3': tables['T-E2.3'], 'T-E2.4': tables['T-E2.4'], 'T-E2.5': tables['T-E2.5'], 'tie_rows': tie_rows,
            'features': t2_features, 'figure': figure_record, 'record': record}


# ---------------------------------------------------------------------------------------------
# Readings bound before execution (Sections 0.4 and 14): DEVIATIONS.md entry, CLARIFICATIONS.md block, binding gate
# ---------------------------------------------------------------------------------------------

CLARIFICATION_ITEMS = (
    "1. **Final states in the frozen aggregator's terms.** Every recorded row that did not complete is failed with its "
    'reason code (memory_cap, worker_incomplete and worker_record_unavailable included). An attempt start without a row '
    'is started_without_record. A planned slot without a start is unstarted. The launcher tallies use the same terms; '
    'any difference is footnoted.',
    '2. **First attempt first.** A slot takes the row of the first attempt, otherwise that of the earliest technical '
    'retry, labelled. A ledger line cut short at the end is reported and its slot is started_without_record. A damaged '
    'line before the end stops the analysis.',
    '3. **Interrupted and not executed.** An interrupted arm is analysed and labelled run_interrupted. A plan set not '
    "started by the cut-off is 'pre-specified, not executed (time)'. A set without a plan index is reported with its "
    'protocol denominator and the reason given.',
    '4. **E2-P is scored only if it is shown to be prospective.** `predictions.json` must have been committed before the '
    'first E2 worker, be unchanged since, and be named by every E2 run metadata and run record. Otherwise T-E2.5 reads '
    "'not evaluable: predictions not shown prospective'. Duplicate, self-inconsistent or invalid entries give no valid "
    'prediction, and so does a completed entry whose memo of `numerics._gradient_limits` is not shown verified. The '
    'E2-P work items are reported in E2-P terms (`memo_verification_failed` included), descriptively.',
    '5. **Predicted S / observed I.** A disagreement is attributed to the candidate-dependent criterion only on the same '
    'declared grid (equal declarations) and with the support-face count within the face positions. Otherwise it is '
    "'not attributable from the checkpoint evidence'.",
    '6. **Tie planes.** The analysis rebuilds b = P/Q with denominators up to 65,536, within 4 ulp. Where the exact ratio '
    'of the declared spacings has a denominator of at most 65,536, this equals the exact rationals of E2-P. Any slot '
    'where it does not is listed, and the exact value is used.',
    '7. **M4.** M4 is zero exactly when no candidate plane lies within the band of a source face, or when no ambiguous '
    'intensity voxel exists. Otherwise it is the E2-P support-face count on the same grid. Otherwise it is not '
    'determinable, with an upper bound. At the 10-mm level (E0b slots, without E2-P counts) only the upper bound is '
    "reported, marked as such. A prediction of absence is 'confirmed' only if every evaluated slot has M4 = 0, 'not "
    "confirmed' if any slot has M4 > 0, and 'not determinable' otherwise.",
    '8. **Flags.** They are carried into every table that shows those slots: la_014 × PyRadiomics (T-E2.1, T-E2.5), '
    'la_005 (T-E2.3), la_026 (T-E2.1, T-E2.2) and the development-exposed Hippocampus label (T-E2.4).',
)


def readings_sha256():
    """SHA-256 of the canonical JSON of ANALYSIS_READINGS (the rule shared by the four E2 readings amendments)."""
    return plans.readings_sha256(ANALYSIS_READINGS)


def amendment_text(deviations_text, utc=None):
    """The DEVIATIONS.md entry (format of that file) that records ANALYSIS_READINGS before execution: exactly one
    '### D<next>:' block (--print-amendment)."""
    stamp = utc or datetime.now(timezone.utc).strftime(DEVIATION_UTC_FORMAT)
    lines = [f'### D{plans.next_entry_number(deviations_text)}: {READINGS_TITLE}',
             f'- UTC time: {stamp}',
             f'- Outcome of the affected arm seen before the change: {plans.OUTCOME_PARTLY}',
             '- Reason: Sections 7, 12 and 13 leave the following open, or the E2 analysis applies a stricter reading '
             'than their literal text. They are fixed before execution as a versioned amendment (Section 14). '
             f'analysis_record.json binds them with SHA-256 {readings_sha256()} (canonical JSON of the list below, '
             'e2_analysis.ANALYSIS_READINGS); analysis/e2_analysis.py refuses to run unless this file and the E2 section '
             'of CLARIFICATIONS.md recorded that SHA-256 in pushed commits made before the first E2 worker started.',
             *plans.reading_lines(ANALYSIS_READINGS),
             '- Changed files: none of the protocol files; the readings are implemented in '
             'scripts/revision_2026_12/analysis/e2_analysis.py (with e2_plans.py), committed before the first E2 '
             'preparation (Section 1.4), whose SHA-256 values analysis_record.json lists.',
             '- Results affected: the E2 analysis (T-E2.1 to T-E2.5, E2_slots.csv, F-E2); no other experiment.']
    text = '\n'.join(lines)+'\n'
    require(not PATH_PATTERN.search(text), 'The amendment entry must be path-free.')
    return text


def clarification_block(deviations_text):
    """The block of the CLARIFICATIONS.md section e2_plans.E2_SECTION_HEADING that summarises ANALYSIS_READINGS: a
    bold lead naming the component, its DEVIATIONS.md entry and the SHA-256, then the summary items; no '## ' line
    (--print-clarification)."""
    digest = readings_sha256()
    number = plans.amendment_recorded(deviations_text, ANALYSIS_READINGS, digest) or \
        f'D{plans.next_entry_number(deviations_text)}'
    lines = ['**Analysis (scripts/revision_2026_12/analysis/e2_analysis.py).** Summary of the readings E2-AN01 to '
             f'E2-AN08; {number} in `DEVIATIONS.md` has the exact text. They are bound with SHA-256 `{digest}` '
             '(canonical JSON of `e2_analysis.ANALYSIS_READINGS`), and the analysis refuses to run unless '
             '`DEVIATIONS.md` and this section recorded that value in pushed commits made before the first E2 worker '
             'started.', *CLARIFICATION_ITEMS]
    text = '\n'.join(lines)+'\n'
    require(not PATH_PATTERN.search(text) and not any(line.startswith('## ') for line in lines),
            'The clarification block must be path-free and hold no section heading.')
    return text


def file_history(root, relative):
    """Read-only git (GIT_OPTIONAL_LOCKS=0, e2_plans.git_bytes): the commits reachable from HEAD that touch one
    repository file, oldest first, each with its committer time and the UTF-8 text of the file in that commit (None
    when the commit removes it); None when git cannot be read."""
    output = plans.git_bytes(root, 'log', '--reverse', '--format=%H %cI', 'HEAD', '--', relative)
    if output is None:
        return None
    history = []
    for line in output.decode('utf-8', 'replace').splitlines():
        commit, _, when = line.strip().partition(' ')
        if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', commit):
            continue
        blob = plans.git_bytes(root, 'show', f'{commit}:{relative}')
        try:
            text = None if blob is None else blob.decode('utf-8')
        except UnicodeDecodeError:
            text = None
        history.append({'commit': commit, 'committed_utc': when, 'text': text})
    return history


def binding_commit(history, holds):
    """The first commit of the final run of commits whose version of the file satisfies holds (the run that reaches
    HEAD); None when the HEAD version does not."""
    if not history or not holds(history[-1]['text']):
        return None
    start = len(history)-1
    while start > 0 and holds(history[start-1]['text']):
        start -= 1
    return history[start]


def readings_binding(deviations, clarifications, first_worker_utc, digest=None):
    """PF-02: ANALYSIS_READINGS are bound before execution. deviations and clarifications: {'history' (file_history),
    'committed' (working file equal to its HEAD blob), 'pushed' (e2_plans.pushed)}. Passes only if HEAD of
    DEVIATIONS.md holds the entry (e2_plans.amendment_recorded: the SHA-256 and every reading line verbatim), the E2
    section of CLARIFICATIONS.md (e2_plans.clarification_section) holds the SHA-256, both working files equal HEAD,
    both last commits are pushed, and the commit from which each file has recorded them without interruption has a
    committer time earlier than the first E2 worker start (vacuous when no E2 worker has started)."""
    digest = digest or readings_sha256()
    start = plans.parse_utc(first_worker_utc) if first_worker_utc is not None else None
    problems = []
    if first_worker_utc is not None and start is None:
        problems.append(f'the first E2 worker start {first_worker_utc!r} cannot be read')

    def recorded(text):
        return text is not None and plans.amendment_recorded(text, ANALYSIS_READINGS, digest) is not None

    def in_section(text):
        section = plans.clarification_section(text) if text is not None else None
        return section is not None and digest in section
    record = {'readings_sha256': digest, 'first_worker_utc': first_worker_utc, 'entry': None, 'entry_sha256': None}
    for name, value, holds, relative in (('deviations', deviations, recorded, DEVIATIONS_FILE),
                                         ('clarifications', clarifications, in_section, CLARIFICATIONS_FILE)):
        value = value or {}
        history = value.get('history')
        record[name] = {'file': relative, 'commit': None, 'committed_utc': None, 'pushed': value.get('pushed') is True,
                        'working_file_equal_to_head': value.get('committed') is True}
        if history is None:
            problems.append(f'the git history of {relative} cannot be read')
            continue
        if value.get('committed') is not True:
            problems.append(f'{relative} differs from its HEAD blob, or HEAD does not hold it')
        commit = binding_commit(history, holds)
        if commit is None:
            problems.append(f'the HEAD version of {relative} does not record the analysis readings with SHA-256 {digest}'
                            + (' (the entry printed by --print-amendment)' if name == 'deviations' else
                               ' in its E2 section (the block printed by --print-clarification)'))
            continue
        record[name].update(commit=commit['commit'], committed_utc=commit['committed_utc'])
        if value.get('pushed') is not True:
            problems.append(f'the last commit of {relative} is not on the pushed branch')
        moment = plans.parse_utc(commit['committed_utc'])
        if start is not None and (moment is None or not moment < start):
            problems.append(f"{relative} recorded the readings in a commit of {commit['committed_utc']}, not before the "
                            f'first E2 worker started ({first_worker_utc})')
    head = (deviations or {}).get('history') or []
    text = head[-1]['text'] if head else None
    if text is not None:
        entry = plans.amendment_recorded(text, ANALYSIS_READINGS, digest)
        block = plans.deviation_block(text, entry) if entry else None
        record.update(entry=entry, entry_sha256=None if block is None else sha256_bytes(block.encode('utf-8')))
    record.update(problems=problems, passed=not problems)
    return record


def study_binding(root, first_worker_utc):
    """readings_binding on the repository (read-only git)."""
    values = {name: {'history': file_history(root, relative),
                     'committed': plans.committed_text(root, relative) is not None,
                     'pushed': plans.pushed(root, relative)}
              for name, relative in (('deviations', DEVIATIONS_FILE), ('clarifications', CLARIFICATIONS_FILE))}
    return readings_binding(values['deviations'], values['clarifications'], first_worker_utc)


# ---------------------------------------------------------------------------------------------
# Inputs, code and environment checks
# ---------------------------------------------------------------------------------------------

def crop_box_map(receipt):
    """Frozen 10-mm crops: source id -> lower index, crop shape and original shape."""
    require(receipt.get('schema_version') == 'clinical-crop-receipt-1', 'The crop receipt has another schema.')
    return {record['id']: {'lower_index': record['lower_index'], 'crop_shape': record['crop_shape'],
                           'original_shape': record['original_shape']} for record in receipt['records']
            if record.get('status') == 'prepared_and_verified'}


def context_box_map(receipt):
    """E2c context crops: input id -> lower index, crop shape and original shape (verification.crop)."""
    boxes = {}
    for source in (receipt or {}).get('sources') or []:
        crop = ((source.get('verification') or {}).get('crop') or {})
        if source.get('eligible') and crop.get('status') == 'prepared_and_verified':
            boxes[source['id']] = {'lower_index': crop.get('lower_index'), 'crop_shape': crop.get('crop_shape'),
                                   'original_shape': crop.get('original_shape')}
    return boxes


def earliest_start(sets):
    """The first E2 worker start: the earliest attempt_started_utc over the attempt starts of every attempt (first
    attempt and technical retries) of every plan set."""
    times = [row.get('attempt_started_utc') for data in sets.values() if data.get('index')
             for value in data['plans'].values() for attempt in value.get('attempts') or []
             if attempt['run'] for row in attempt['run']['starts']]
    moments = [(plans.parse_utc(value), value) for value in times if isinstance(value, str)]
    moments = [item for item in moments if item[0] is not None]
    return min(moments)[1] if moments else None


def analysis_cutoff(root=None):
    """Section 4: the analysis cut-off of the revision freeze ('analysis_cutoff'.'utc', 'YYYY-MM-DD hh:mm UTC'), as an
    aware UTC time."""
    freeze = json.loads((Path(root or ROOT)/REVISION_FREEZE_FILE).read_text(encoding='utf-8'))
    return datetime.strptime(freeze['analysis_cutoff']['utc'], CUTOFF_FORMAT).replace(tzinfo=timezone.utc)


def load_inputs(root, revpriv, interrupted=(), expected=None, not_executed=None, now=None, cutoff=None):
    """Every input of the analysis from a repository root and a private root (hash-checked). not_executed: {plan set
    without a plan index: reason code} (--not-executed, E2-AN03); now and cutoff: injectable clock and cut-off."""
    expected = dict({'e0b_gate_sha256': E0B_GATE_SHA256, 'e0b_slots': E0B_SLOTS, 'crop_receipt_sha256': CROP_RECEIPT_SHA256,
                     'expected_totals': EXPECTED_TOTALS, 'spread_units': NATIVE_SPREAD_UNITS}, **(expected or {}))
    root, revpriv = Path(root), Path(revpriv)
    sets = load_plan_sets(root, revpriv, interrupted)
    unknown = sorted(set(interrupted)-{plan_id for data in sets.values() if data.get('index')
                                       for plan_id in data['plans']})
    require(not unknown, f'--interrupted-run names plans that are not in any index: {unknown}.')
    not_executed = dict(not_executed or {})
    require(set(not_executed) <= set(plans.PLAN_SETS),
            f'--not-executed names sets that are not E2 plan sets: {sorted(set(not_executed)-set(plans.PLAN_SETS))}.')
    require(all(isinstance(value, str) and REASON_CODE.fullmatch(value) for value in not_executed.values()),
            '--not-executed needs a reason code of the form [a-z0-9_]{1,80} for each set.')
    indexed = sorted(name for name in not_executed if sets[name].get('index'))
    require(not indexed, f'--not-executed names a plan set that has a plan index: {indexed} (E2-AN03).')
    missing = sorted(name for name in plans.PLAN_SETS if not sets[name].get('index') and name not in not_executed)
    require(not missing, f'Each plan set without a plan index needs its reason with --not-executed SET=REASON: {missing} '
                         '(E2-AN03).')
    cutoff = analysis_cutoff(root if (root/REVISION_FREEZE_FILE).is_file() else ROOT) if cutoff is None else cutoff
    now = datetime.now(timezone.utc) if now is None else now
    after_cutoff = now > cutoff
    for name, data in sets.items():
        if data.get('index') and not data['attempted']:
            require(after_cutoff, f'{name}: the plan set has a plan index but no attempt, and the cut-off '
                                  f'({cutoff.strftime(CUTOFF_FORMAT)}) has not passed; the analysis runs once every E2 '
                                  'arm has finished or been closed (Section 4, step 11; E2-AN03).')
            data['not_executed_time'] = True
    e0b = root/RESULTS/'E0b'
    gate_bytes = read_file(e0b/'gate.json', 'The E0b gate record')
    ledger_bytes = {engine: read_file(e0b/engine/'cases.jsonl', f'The E0b {engine} ledger') for engine in ENGINES}
    gate = verify_e0b(gate_bytes, ledger_bytes, expected['e0b_gate_sha256'], expected['e0b_slots'])
    ledgers = {engine: {row['slot']: row for row in parse_lines(data, f'The E0b {engine} ledger')}
               for engine, data in ledger_bytes.items()}
    receipt_bytes = read_file(root/CROP_RECEIPT, 'The frozen crop receipt')
    require(sha256_bytes(receipt_bytes) == expected['crop_receipt_sha256'], 'The frozen crop receipt differs.')
    context_receipt, context_hash = None, None
    if (sets.get('E2c') or {}).get('index'):
        prepared = sets['E2c']['index']['prepared']
        context_bytes = read_file(symbolic(root, revpriv, prepared['receipt']), 'The E2c prepared receipt')
        require(sha256_bytes(context_bytes) == prepared['receipt_sha256'],
                'The E2c prepared receipt differs from the SHA-256 in its plan index.')
        context_receipt, context_hash = parse_json(context_bytes, 'The E2c prepared receipt'), sha256_bytes(context_bytes)
    predictions, files_not_parsed = None, []
    path = root/PREDICTIONS_FILE
    if path.is_file():
        data = path.read_bytes()
        try:
            document = parse_json(data, PREDICTIONS_FILE)
        except AnalysisError:
            document = None
            files_not_parsed.append(PREDICTIONS_FILE)
        predictions = {'file': PREDICTIONS_FILE, 'sha256': sha256_bytes(data), 'document': document}
    attempts_sha256 = {}
    for data in sets.values():
        for plan_id, value in (data.get('plans') or {}).items():
            for attempt in value.get('attempts') or []:
                if attempt['run'] is not None:
                    attempts_sha256.setdefault(plan_id, {})[attempt['attempt']] = attempt['run']['hashes']
    hashes = {'plan_indexes_sha256': {name: data['index_sha256'] for name, data in sets.items() if data.get('index')},
              'not_planned_records_sha256': {name: data['index']['not_planned_record']['sha256']
                                             for name, data in sets.items() if data.get('index')},
              'plans_sha256': {plan_id: value['entry'].get('plan_sha256') for data in sets.values() if data.get('index')
                               for plan_id, value in data['plans'].items()},
              'runs_sha256': attempts_sha256,
              'launcher_records_sha256': {name: {launcher['attempt']: {'run_metadata': launcher['metadata_sha256'],
                                                                       'run_record': launcher['sha256']}
                                                 for launcher in data.get('launchers') or []}
                                          for name, data in sets.items() if data.get('index')},
              'e0b_gate_sha256': sha256_bytes(gate_bytes),
              'e0b_ledgers_sha256': {engine: sha256_bytes(data) for engine, data in ledger_bytes.items()},
              'crop_receipt_sha256': sha256_bytes(receipt_bytes), 'e2c_prepared_receipt_sha256': context_hash,
              'predictions_sha256': None if predictions is None else predictions['sha256']}
    # Folders of the arms that are neither plan runs nor launcher attempts of a set with a plan index are listed, never
    # analysed (a technical retry is analysed with its set, E2-AN02).
    known = set()
    for name, data in sets.items():
        arm = plans.ARM_FOLDER[name]
        known.add(f'{arm}/{name}_run')
        if data.get('index'):
            known |= {f'{arm}/{name}_{retry}' for retry in data['retries']}
            known |= {f"{arm}/{value['entry']['outputs']['public'].rsplit('/', 1)[-1]}" for value in data['plans'].values()
                      if value['entry'].get('created')}
    other_folders = sorted(f'{arm}/{child.name}' for arm in ('E2a', 'E2b', 'E2c', 'E2d', 'E2e')
                           if (root/RESULTS/arm).is_dir() for child in (root/RESULTS/arm).iterdir()
                           if child.is_dir() and child.name != 'plans' and f'{arm}/{child.name}' not in known)
    for name, data in sets.items():
        arm = plans.ARM_FOLDER[name]
        created = {value['entry']['plan_id'] for value in (data.get('plans') or {}).values() if value['entry'].get('created')}
        for retry in data.get('retries') or []:
            folder = root/RESULTS/arm/f'{name}_{retry}'
            other_folders += sorted(f'{arm}/{name}_{retry}/{child.name}' for child in folder.iterdir()
                                    if child.name != 'run' and child.name not in created)
    return {'sets': sets, 'e0b_gate': gate, 'e0b_ledgers': ledgers, 'e0b_vector_dir': revpriv/'E0b'/'vectors',
            'folders_not_analysed': sorted(other_folders),
            'crop_boxes': crop_box_map(parse_json(receipt_bytes, 'The frozen crop receipt')),
            'context_boxes': context_box_map(context_receipt), 'predictions': predictions, 'hashes': hashes,
            'expected_totals': expected['expected_totals'], 'spread_units': expected['spread_units'],
            'first_worker_utc': earliest_start(sets), 'not_executed': not_executed,
            'cutoff': {'utc': cutoff.strftime(CUTOFF_FORMAT), 'now_utc': now.isoformat(), 'passed': after_cutoff,
                       'plan_sets_not_executed_time': sorted(name for name, data in sets.items()
                                                             if data.get('not_executed_time'))},
            'files_not_parsed': files_not_parsed}


def git_history(root, relative):
    """Read-only: commits that touch one file (oldest first) with the SHA-256 of the file in each, and whether the
    working tree equals HEAD for it. GIT_OPTIONAL_LOCKS=0, so no index lock is taken."""
    environment = {key: value for key, value in os.environ.items()}
    environment['GIT_OPTIONAL_LOCKS'] = '0'

    def git(*arguments, text=True):
        return subprocess.run(['git', '-C', str(root), *arguments], capture_output=True, text=text, env=environment,
                              check=True, **({'encoding': 'utf-8'} if text else {})).stdout
    lines = git('log', '--reverse', '--format=%H %cI', '--', relative).splitlines()
    history = []
    for line in lines:
        commit, when = line.split(' ', 1)
        try:
            blob = git('show', f'{commit}:{relative}', text=False)
            digest = sha256_bytes(blob)
        except subprocess.CalledProcessError:
            digest = None
        history.append({'commit': commit, 'committed_utc': when, 'sha256': digest})
    clean_tree = git('status', '--porcelain', '--untracked-files=all', '--', relative).strip() == ''
    return history, clean_tree


def commit_check(history, worktree_clean, file_sha256, first_worker_utc):
    """Section 7.1: the analysed predictions were committed locally before the first E2 worker started and have not
    changed since. The commit that matters is the first of the final run of commits holding the analysed bytes;
    versions committed and replaced before that are listed, and any change of the content afterwards is not allowed."""
    if not history:
        return {'committed': False, 'committed_before_first_worker': False, 'verdict': 'not committed'}
    start = len(history)
    while start > 0 and history[start-1]['sha256'] == file_sha256:
        start -= 1
    if start == len(history) or not worktree_clean:
        return {'committed': True, 'commits_touching_file': len(history), 'first_worker_utc': first_worker_utc,
                'committed_before_first_worker': False, 'unchanged_since_commit': False,
                'verdict': 'the analysed file differs from its last commit'}
    commit = history[start]
    before = None if first_worker_utc is None else \
        datetime.fromisoformat(commit['committed_utc']) < datetime.fromisoformat(first_worker_utc)
    return {'committed': True, 'commit': commit['commit'], 'committed_utc': commit['committed_utc'],
            'commits_touching_file': len(history), 'earlier_versions_replaced': start,
            'first_worker_utc': first_worker_utc, 'committed_before_first_worker': before, 'unchanged_since_commit': True,
            'verdict': ('no E2 worker has started' if before is None else
                        'committed before the first E2 worker and unchanged since' if before else
                        'the analysed content was committed after the first E2 worker started')}


def json_documents(root, files_not_parsed=None):
    """(repository-relative file, document) of every JSON file under the E2 result folders, outside the analysis
    output; a file that cannot be parsed is added to files_not_parsed (AF-02) and skipped."""
    for folder in E2_RESULT_FOLDERS:
        base = Path(root)/RESULTS/folder
        for path in sorted(base.rglob('*.json')) if base.is_dir() else []:
            relative = path.relative_to(root).as_posix()
            if relative.startswith(OUTPUT):
                continue
            try:
                document = parse_json(path.read_bytes(), relative)
            except (AnalysisError, OSError):
                if files_not_parsed is not None and relative not in files_not_parsed:
                    files_not_parsed.append(relative)
                continue
            yield relative, document


def records_naming(root, value, files_not_parsed=None):
    """E2 result files (outside the analysis output) that hold a given string, for example a SHA-256, as a value."""
    found = []
    for relative, document in json_documents(root, files_not_parsed):
        if relative == PREDICTIONS_FILE:
            continue
        stack = [document]
        while stack:
            item = stack.pop()
            if item == value:
                found.append(relative)
                break
            if isinstance(item, dict):
                stack.extend(item.values())
            elif isinstance(item, list):
                stack.extend(item)
    return found


def record_time(value):
    """The latest UTC time a record names (TIME_KEYS), as text; None if it names none."""
    times = [(plans.parse_utc(value.get(key)), value.get(key)) for key in TIME_KEYS if isinstance(value.get(key), str)]
    times = [item for item in times if item[0] is not None]
    return max(times)[1] if times else None


def code_records(root, files_not_parsed=None):
    """Preflight and run records of the E2 arms that bind code SHA-256 values (Section 1.4)."""
    found = []

    def walk(value, path):
        if isinstance(value, dict):
            if value.get('schema') in CODE_RECORD_SCHEMAS and isinstance(value.get('code_files_sha256'), dict):
                # A preflight that did not pass started nothing; a run record names its preflight's result.
                passed = value.get('passed') if value['schema'] == CODE_RECORD_SCHEMAS[0] else \
                    value.get('preflight_passed', True)
                found.append({'file': path, 'schema': value['schema'], 'experiment': value.get('experiment'),
                              'code_commit': value.get('code_commit'), 'passed': passed is True, 'utc': record_time(value),
                              'values': {relative: value['code_files_sha256'].get(relative) for relative in ANALYSIS_CODE}})
            for item in value.values():
                walk(item, path)
        elif isinstance(value, list):
            for item in value:
                walk(item, path)
    for relative, document in json_documents(root, files_not_parsed):
        walk(document, relative)
    return found


def code_check(root, sets, deviation=None, cite=None, head=None, readings_digests=None):
    """Section 1.4 (PF-03): the analysis code (this file and e2_plans.py, which it runs) must equal its HEAD blobs and
    the SHA-256 bound before the E2 runs: every passed E2 preflight or run record that lists a file must give its
    SHA-256 now, and at least one passed record must list each file. Otherwise the analysis refuses unless deviation
    names a committed DEVIATIONS.md entry (e2_plans.cited_deviation) dated after those records that names E2, lists
    the observed SHA-256 of both files and those the records bind, and is no readings amendment. Records of refused
    preflights are listed but bind nothing. The generator SHA-256 of each plan index is reported (no refusal). cite
    and head replace e2_plans.cited_deviation and e2_plans.head_blob (tests)."""
    root = Path(root)
    head = head or (lambda relative: plans.head_blob(root, relative))
    observed = {relative: sha256_file(root/relative) for relative in ANALYSIS_CODE}
    files_not_parsed = []
    records = code_records(root, files_not_parsed)
    committed = {}
    head_problems = []
    for relative in ANALYSIS_CODE:
        blob = head(relative)
        committed[relative] = None if blob is None else sha256_bytes(blob)
        if committed[relative] != observed[relative]:
            head_problems.append(f'{relative} differs from its HEAD blob, or HEAD does not hold it')
    problems = []
    for relative in ANALYSIS_CODE:
        listed = [record for record in records if record['passed'] and record['values'].get(relative)]
        if not listed:
            problems.append(f'no passed E2 preflight or run record lists {relative}')
        problems += [f"{record['file']} binds another {relative}" for record in listed
                     if record['values'][relative] != observed[relative]]
    bound = sorted({record['values'][relative] for record in records if record['passed'] for relative in ANALYSIS_CODE
                    if record['values'].get(relative) and record['values'][relative] != observed[relative]})
    times = [(plans.parse_utc(record['utc']), record['utc']) for record in records if record['utc']]
    times = [item for item in times if item[0] is not None]
    newest = max(times)[1] if times else None
    entry, entry_problem = None, None
    if problems and deviation:
        if readings_digests is None:
            try:
                readings_digests = tuple(sorted(set(plans.known_readings_digests(root)) | {readings_sha256()}))
            except Exception:  # noqa: BLE001  (the own digest is always refused)
                readings_digests = (readings_sha256(),)
        try:
            entry = (cite or plans.cited_deviation)(root, deviation, after_utc=newest, must_name=('E2',),
                                                    must_list_sha256=tuple(sorted(set(observed.values()) | set(bound))),
                                                    readings_digests=tuple(readings_digests))
        except (plans.PlanError, AnalysisError) as error:
            entry_problem = str(error)
    generators = {name: data['index']['generator']['sha256'] for name, data in sets.items() if data.get('index')}
    return {'observed_sha256': observed, 'head_sha256': committed, 'records': records, 'bound_other_sha256': bound,
            'newest_record_utc': newest, 'problems': head_problems+problems, 'head_problems': head_problems,
            'deviation': deviation if problems else None, 'deviation_recorded': entry is not None,
            'deviation_entry': entry, 'deviation_problem': entry_problem,
            'plan_index_generators_sha256': generators,
            'plan_index_generators_equal_current': {name: value == observed[PLANS_FILE]
                                                    for name, value in generators.items()},
            'files_not_parsed': files_not_parsed,
            'passed': not head_problems and (not problems or entry is not None)}


def freeze_state(root):
    """F2 (report only): the E2 file SHA-256 values that every earlier E2 record binds (preparation preflights, plan
    indexes, predictions.json, launcher run metadata) against the current E2 files (E2_REQUIRED_FILES and the tracked
    files matching E2_FILE_PATTERN), through e2_plans.e2_freeze_state; never a refusal."""
    try:
        gate = plans.e2_gate(root)
        required = list(gate['E2_REQUIRED_FILES']) if gate else []
        pattern = gate['E2_FILE_PATTERN'] if gate else plans.E2_FILE_PATTERN_DEFAULT
        tracked = (plans.git_bytes(root, 'ls-files', '-z') or b'').decode('utf-8', 'replace').split('\0')
        files = sorted(set(required) | {path for path in tracked if path and re.fullmatch(pattern, path)})
        current = {path: sha256_file(Path(root)/path) if (Path(root)/path).is_file() else None for path in files}
        state = plans.e2_freeze_state(root, current, gate=gate)
        return {'available': True, 'current_e2_files_sha256': current, **state}
    except Exception as error:  # noqa: BLE001  (report only; the reason is recorded path-free)
        text = str(error) if isinstance(error, plans.PlanError) else ''
        return {'available': False, 'reason': type(error).__name__ +
                (f': {text}' if text and not PATH_PATTERN.search(text) else '')}


def preflight_probes(root, files_not_parsed=None):
    found = []
    for _, document in json_documents(root, files_not_parsed):
        stack = [document]
        while stack:
            value = stack.pop()
            if isinstance(value, dict):
                if value.get('schema') == 'radaccord-revision-preflight-1':
                    found.append({'inventory_probe_sha256': value.get('inventory_probe_sha256')})
                stack.extend(value.values())
            elif isinstance(value, list):
                stack.extend(value)
    return found


def inventory_probe():
    """INVENTORY_PROBE of revision_harness.py, read without importing it (as preflight.py reads it)."""
    for node in ast.parse((SCRIPTS/'revision_harness.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id == 'INVENTORY_PROBE':
            return ast.literal_eval(node.value)
    raise AnalysisError('INVENTORY_PROBE is missing from revision_harness.py.')


def environment_check(records):
    """Section 1.3 for ENV_TOOLS: the inventory, re-recorded now, equals the revision freeze; the probe equals the one
    the E2 preflight records name."""
    freeze_path = ROOT/'protocol'/'revision_2026-12'/'revision_freeze.json'
    probe = inventory_probe()
    probe_sha256 = sha256_bytes(probe.encode('utf-8'))
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory(prefix='radaccord_inventory_') as cwd:
        process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-c', probe], cwd=cwd, check=True,
                                 capture_output=True, text=True, encoding='utf-8')
    inventory = json.loads(process.stdout)
    expected = freeze['environment_inventories_at_freeze']['ENV_TOOLS']
    named = sorted({record.get('inventory_probe_sha256') for record in records if record.get('inventory_probe_sha256')})
    return {'environment': 'ENV_TOOLS', 'python': inventory['python'], 'inventory_sha256': inventory['inventory_sha256'],
            'inventory_probe_sha256': probe_sha256, 'probes_named_by_e2_records': named,
            'inventory_probe_equal_to_runs': all(value == probe_sha256 for value in named),
            'revision_freeze_sha256_equal': sha256_file(freeze_path) == FREEZE_SHA256,
            'equal_to_freeze': inventory['python'] == expected['python']
            and inventory['inventory_sha256'] == expected['inventory_sha256']}


def study_inputs(roots, roots_bytes, interrupted=(), not_executed=None):
    """The study inputs: revision freeze and roots manifest, then every input with its checks, the readings binding
    (PF-02), the commit check of the predictions file and the E2 freeze state (report only)."""
    freeze_path = ROOT/REVISION_FREEZE_FILE
    require(sha256_file(freeze_path) == FREEZE_SHA256, 'The revision freeze record differs from its frozen SHA-256.')
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    require(sha256_bytes(roots_bytes) == freeze['private_roots_manifest']['sha256'],
            'The roots manifest differs from the SHA-256 bound in the revision freeze.')
    require(Path(roots['roots']['CLONE']).resolve() == ROOT, 'The roots manifest names another repository.')
    inputs = load_inputs(ROOT, Path(roots['roots']['REVPRIV']), interrupted, not_executed=not_executed)
    try:
        inputs['planned_slots'] = plans.load_harness(ROOT)['planned_slots']
    except plans.PlanError as error:
        raise AnalysisError(f'The frozen plan functions could not be loaded: {error}') from None
    inputs['readings_binding'] = study_binding(ROOT, inputs['first_worker_utc'])
    if inputs['predictions'] is not None:
        history, worktree_clean = git_history(ROOT, PREDICTIONS_FILE)
        inputs['predictions']['commit_check'] = commit_check(history, worktree_clean, inputs['predictions']['sha256'],
                                                             inputs['first_worker_utc'])
        inputs['predictions']['sha256_recorded_in'] = records_naming(ROOT, inputs['predictions']['sha256'],
                                                                     inputs['files_not_parsed'])
    inputs['freeze_state'] = freeze_state(ROOT)
    inputs['checks'] = {'revision_freeze_sha256_frozen': True, 'roots_manifest_sha256_frozen': True}
    return inputs


def not_executed_argument(values):
    """--not-executed SET=REASON (repeatable) -> {set: reason}."""
    out = {}
    for value in values:
        name, separator, reason = value.partition('=')
        require(separator == '=' and name in plans.PLAN_SETS and REASON_CODE.fullmatch(reason) is not None,
                f'--not-executed {value!r} is not SET=REASON with an E2 plan set and a reason code [a-z0-9_]{{1,80}}.')
        require(name not in out, f'--not-executed names {name} twice.')
        out[name] = reason
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description='E2 analysis (REVISION_PROTOCOL.md Section 7).')
    parser.add_argument('--roots', type=Path)
    parser.add_argument('--interrupted-run', action='append', default=[],
                        help='plan id of a first-attempt run whose controller did not finish (no summary.json) while the '
                             'launcher wrote no run record; the operator confirms that it is not running')
    parser.add_argument('--not-executed', action='append', default=[], metavar='SET=REASON',
                        help='a plan set without a plan index and the reason code it was not executed (E2-AN03)')
    parser.add_argument('--deviation', help='D<n> of the committed DEVIATIONS.md entry recording a change of the analysis '
                                            'code after the E2 records bound it')
    parser.add_argument('--print-amendment', action='store_true',
                        help='print the DEVIATIONS.md entry that records ANALYSIS_READINGS and exit')
    parser.add_argument('--print-clarification', action='store_true',
                        help='print the block of the E2 section of CLARIFICATIONS.md and exit')
    args = parser.parse_args(argv)
    if args.print_amendment or args.print_clarification:
        path = ROOT/DEVIATIONS_FILE
        text = path.read_text(encoding='utf-8') if path.is_file() else ''
        sys.stdout.write(amendment_text(text) if args.print_amendment else clarification_block(text))
        return
    if args.roots is None:
        parser.error('--roots is required unless --print-amendment or --print-clarification is given')
    not_executed = not_executed_argument(args.not_executed)
    roots_bytes = args.roots.read_bytes()
    roots = parse_json(roots_bytes, 'The roots manifest')
    inputs = study_inputs(roots, roots_bytes, set(args.interrupted_run), not_executed)
    probes_unparsed = []
    environment = environment_check(preflight_probes(ROOT, probes_unparsed))
    if not (environment['equal_to_freeze'] and environment['inventory_probe_equal_to_runs']
            and environment['revision_freeze_sha256_equal']):
        raise AnalysisError('The analysis environment differs from ENV_TOOLS at the revision freeze, or the inventory '
                            'probe differs from the one the E2 records name.')
    code = code_check(ROOT, inputs['sets'], args.deviation)
    if not code['passed']:
        raise AnalysisError('The analysis code is not bound by the E2 records: '+'; '.join(code['problems']) +
                            ('' if not code['deviation_problem'] else f" ({args.deviation}: {code['deviation_problem']})") +
                            '. Commit the analysis code, or record a deviation in DEVIATIONS.md and name it with '
                            '--deviation.')
    inputs['code_check'], inputs['environment'] = code, environment
    inputs['files_not_parsed'] = sorted(set(inputs['files_not_parsed']) | set(code['files_not_parsed']) |
                                        set(probes_unparsed))
    output = ROOT/OUTPUT
    if output.exists():
        raise AnalysisError('The E2 analysis folder already exists.')
    result = run_analysis(inputs, output)
    print(json.dumps({'intention_to_evaluate_slots': result['record']['intention_to_evaluate_slots'],
                      'final_state_counts': result['record']['final_state_counts'],
                      'plan_sets': result['record']['plan_sets']}, indent=1))


if __name__ == '__main__':
    try:
        main()
    except AnalysisError as error:
        print(json.dumps({'completed': False, 'reason': str(error)}), flush=True)
        raise SystemExit(2) from None
