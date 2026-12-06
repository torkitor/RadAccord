"""E2-P: prospective state prediction for every planned E2 slot (REVISION_PROTOCOL.md Section 7.1).

Computed before any E2 extraction, for every slot planned by e2_plans.py in the seven E2 plan sets (E2a, E2b, E2c,
E2c_full, E2d, E2e_hippocampus, E2e_prostate). Slots listed in a set's <set>_not_planned.json are carried over with
the final state given there and no prediction. For every planned slot, one fresh worker process in the engine's
environment (PyRadiomics: ENV_PYR; MIRP: ENV_MIRP_B):
  0. records the NIfTI header data types of the image and the mask (datatype, bitpix, scl_slope, scl_inter), read
     from the header only, before anything is decoded;
  1. builds the retained source exactly as the revision harness will: revision_harness.load_pair on the plan input
     and the plan's private input manifest (file SHA-256 checked), then
       PyRadiomics: the steps audit_pyradiomics takes before execute() (radaccord/pyradiomics.py lines 130-162):
         the resolved extractor settings with the plan's ROI label, the image/mask grid comparison, frame_from_sitk
         with that label and the engine version check;
       MIRP: revision_harness.mirp_objects (label 1) or mirp_label_objects (binary mask from mask == label), the
         copies the harness passes to audit_mirp, and the audit_mirp import path (radaccord/mirp.py lines 262-300);
  2. derives the declarations with the frozen adapters: declare_pyradiomics and the feature-input crop to the
     bounding box of the nominal expected mask (pyradiomics.py lines 153-161); declare_mirp through MIRP's import
     path;
  3. runs bounds.analyse() (Appendix A, verbatim; op = radaccord.operators, nm = radaccord.numerics) once for every
     distinct declared checkpoint grid, with numerics._gradient_limits memoized within each call
     (gradient_limits_memo): the memo matches only by object identity of both arguments, returns a copy of the
     value of the first call for the same two objects and calls the helper unchanged otherwise; the original helper
     is restored when the call ends, also on an exception. After analyse() returns, the helper is called once more on
     every memoized pair and must return a bit-identical value; otherwise the slot is failed with reason code
     memo_verification_failed. analyse(), the helper and numerics._image_interval are unchanged.
Predicted checkpoint state: indeterminate if the source-only ambiguous ROI voxels (amb_roi) or ambiguous intensity
voxels (amb_int = hl | ai) on that grid are more than 0, otherwise satisfied. PyRadiomics feature_input:original is
unavailable if the loaded_input ambiguous ROI count is more than 0 (blanket rule, pyradiomics.py lines 181-182). A
declaration the adapter refuses (with the exceptions it catches) predicts every checkpoint unavailable, as the adapter
records it. Predicted pair state: unavailable > indeterminate > satisfied; violated is never predicted. The
candidate-dependent criteria of the checker (compatible & ~stable, violated checks, the PyRadiomics bounding-box
comparison, changed settings, the MIRP feature-ROI agreement) are not predicted. The source-only conditions under
which numerics.verify_native_operation abstains are recorded per grid as flags; they do not change the prediction.

Secondary (PyRadiomics; Section 7.1 and report [03 5.2]): the arithmetic tie-plane rule, per axis, on the
loaded_input grid. b = target/source spacing as exact rationals of the declared binary64 values (the source spacing
is the column norm of the retained frame affine, as declare_pyradiomics computes it, so a float32 header spacing is
taken literally as stored; the target is resolved as declare_pyradiomics resolves it). With b = P/Q in lowest terms,
output plane m of the corner-aligned grid has its centre on a source-voxel face if and only if b(2m+1) is an even
integer, that is, if and only if P is even (Q is then odd), on every Q-th plane (m = (Q-1)/2 modulo Q). The tie
planes inside the declared grid are counted and compared per slot with the tie planes analyse() marks and with the
predicted loaded_input ROI ambiguity.

Memory (E2P_READINGS, E2P-R06): estimated peak = MEMORY_BASELINE_MIB[engine] + MEMORY_RETAINED_BYTES_PER_VOXEL
[engine][bits] x source voxels + 1.15 x modelled analyse() bytes + 256 MiB, the maximum over the declared grids of the
slot; modelled bytes come from the per-voxel terms of MEMORY_COEFFICIENTS (analyse_bytes). Source voxels and the data
item size come from the NIfTI header (bits: bitpix, or 32 when the header scaling turns integer data into float32, as
SimpleITK reads it), the grids from the declarations; the measured working set is never used. A slot whose estimate
exceeds 12,288 MiB is not_attempted ("predicted to exceed host memory") and analyse() is not run; the work plan lists
the decision of every identity grid from the header alone. The baseline and retained terms were measured by the
calibration part of selftest_e2p.py (--parts K) on synthetic sources (MEMORY_CONSTANTS_CALIBRATED; a study launch
refuses while it is False). Every worker also runs under the runtime watchdog of the revision harness
(MemoryWatchdog, 12,288 MiB); an exceedance is failed with reason code memory_cap.

Execution (Section 1.5, E2P-R08): no automatic retry; one native thread; the plan's per-pair timeout (Section 1.5
item 4: 1,800 s for full-volume and context-series slots, 300 s otherwise). Concurrency by memory class: an item runs
alone ('serial') if its source has at least 16,000,000 voxels by the header_dimensions of its plan unit, if it belongs
to a full-volume or context-series plan and has no header dimensions, or if its header-only estimate exceeds
4,096 MiB; every other item runs in a pool of up to 6 workers, longest modelled time first (source voxels x
candidate-grid blocks from the header; ties in work-plan order). The start order is recorded in the work plan and
reused by a technical retry; the plan's max_concurrent_workers and serial flag are recorded per item. A failure of a
gate that does not depend on the source (SYSTEMIC_GATE_FAILURES) or a change of the worker code stops the launch: no
further worker starts, running workers end within their limits and the remaining items stay unstarted
(systemic_gate_failure). Final states: completed, failed (with reason code), timeout, started_without_record,
unstarted, not_attempted, not_constructible. A technical retry (--technical-retry REASON) runs only the items without
a final record in any earlier attempt (missing, unstarted, started_without_record); every other item keeps the record
of the earliest attempt that has one (worker-record SHA-256 verified), predictions.json is assembled from the union
and each slot names its attempt.

Before anything is written the launcher checks (a refusal is recorded privately in REVPRIV/E2P_refusals/): the
interpreter (-I -B -X utf8, PYTHONDONTWRITEBYTECODE=1, no other PYTHON* variable), the roots manifest bound in the
revision freeze, the analysis cut-off of the revision freeze (a first attempt and a technical retry alike), no other
revision launcher, harness or worker on the host (e2_plans.other_revision_processes; sampled every 5 s during the run
and recorded only), the pre-execution amendment in the HEAD blob of DEVIATIONS.md (SHA-256 of E2P_READINGS and every
reading line verbatim, e2_plans.amendment_recorded; working file equal to HEAD), that SHA-256 in the section 'E2 —
Coverage extension (Section 7)' of the HEAD blob of CLARIFICATIONS.md (e2_plans.clarification_section), both files
pushed (e2_plans.pushed), the run records of E5, E6b, E3 and E4 (e2_plans.d6_prerequisites, D6) or a DEVIATIONS.md
entry per missing item (--order-exception ITEM=D<k>), the E2 code equal to every earlier passed E2 record
(e2_plans.e2_freeze_state; --deviation D<k>), the newest selftest_e2p.py summary covering parts A to H and M with no
failure and no note for the current code, calibrated memory constants, preflight() (freeze, checker files, ENV_PYR
and ENV_MIRP_B inventories, committed code), every plan set verified with e2_plans.verify_plan_set with its public plan
files committed (a set without plan index only when named with --absent-set SET=D<k> or SET=<reason code>), no E2 run
folder, no predictions.json and a work plan with at least one item.

Outputs:
  public, path-free:  results/revision_2026_12/E2P/predictions.json, written once, after every slot has its final
                      state: slot descriptors, per-checkpoint predicted states and counts, pair states, the secondary
                      tie-plane check, per-slot attempt, power_compromised, concurrency, memo records and header data
                      types, code, plan, work-plan, protocol-file and self-test SHA-256 values and the Section 0.2
                      label. The public text is checked on a skeleton (every slot unstarted) before the first worker.
                      If the assembly fails after the workers, the run record says assembly_failed and --reassemble N
                      rebuilds predictions.json from that attempt's verified records without starting a worker. It is
                      committed before the first E2 worker starts (the E2 launcher checks it).
  private:            REVPRIV/E2P/attempt_<n>/ (work plan with paths, worker records and logs, journal of final
                      states, run record, reassembly record).

    python -I -B -X utf8 scripts/revision_2026_12/predict_states.py --roots <REVPRIV/roots.json> [--dry-run]
        [--workers N] [--absent-set SET=D<k>|SET=<reason code> ...] [--order-exception ITEM=D<k> ...]
        [--deviation D<k> ...] [--technical-retry REASON]
    python -I -B -X utf8 scripts/revision_2026_12/predict_states.py --roots <REVPRIV/roots.json> --reassemble N
        [--deviation D<k> ...]
    python -I -B -X utf8 scripts/revision_2026_12/predict_states.py --print-amendment | --print-clarification
The launcher imports revision_harness for its memory watchdog and power records, so it needs numpy and SimpleITK;
it is run with ENV_PYR. The launcher reads the NIfTI headers of the inputs only; it decodes no image.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction
import gc
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys
import threading
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def interpreter_gate(flags=None, environ=None):
    """Section 1.2: the unmet interpreter conditions (an empty list when all are met)."""
    flags = sys.flags if flags is None else flags
    environ = os.environ if environ is None else environ
    unmet = [name for name, value in (('-I', flags.isolated), ('-B', flags.dont_write_bytecode),
                                      ('-X utf8', flags.utf8_mode)) if not value]
    if environ.get('PYTHONDONTWRITEBYTECODE') != '1':
        unmet.append('PYTHONDONTWRITEBYTECODE=1')
    if any(key.upper().startswith('PYTHON') and key.upper() != 'PYTHONDONTWRITEBYTECODE' for key in environ):
        unmet.append('no other PYTHON* variable')
    return unmet


# Run as a script, the module refuses before any repository module is imported, so that a non-compliant
# interpreter writes no __pycache__ into the repository.
if __name__ == '__main__' and interpreter_gate():
    print(json.dumps({'completed': False, 'reason_code': 'interpreter_gate', 'unmet': interpreter_gate()}), flush=True)
    raise SystemExit(2)

THREAD_VARIABLES = ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                    'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS')
for _variable in THREAD_VARIABLES:
    os.environ[_variable] = '1'

PROTOCOL_ID = 'radaccord-revision-2026-12'
LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
EXPERIMENT = 'E2P'
PROTOCOL_SECTION = '7.1'
RESULTS = 'results/revision_2026_12'
PREDICTIONS = f'{RESULTS}/E2P/predictions.json'
CODE_DIRECTORY = 'scripts/revision_2026_12'
REVISION_FREEZE = 'protocol/revision_2026-12/revision_freeze.json'
REVISION_FREEZE_SHA256 = 'e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be'
DEVIATIONS = 'protocol/revision_2026-12/DEVIATIONS.md'
ANALYSE_TEXT_SHA256 = '227089ecd07fb5d618b2257f5449fe3650d4dbd500a369377987a7c21ac2044c'
SCHEMA_PREDICTIONS = 'radaccord-revision-e2p-predictions-1'
SCHEMA_WORK_PLAN = 'radaccord-revision-e2p-work-plan-1'
SCHEMA_RECORD = 'radaccord-revision-e2p-worker-record-1'
SCHEMA_RUN = 'radaccord-revision-e2p-run-record-1'
SCHEMA_REFUSAL = 'radaccord-revision-e2p-refusal-1'
SCHEMA_INDEX = 'radaccord-revision-e2-plan-index-1'
SCHEMA_NOT_PLANNED = 'radaccord-revision-e2-not-planned-1'
SCHEMA_PLANS_PRIVATE = 'radaccord-revision-e2-plans-private-1'
# The plan sets and folders of e2_plans.py (checked against e2_plans.PLAN_SETS and ARM_FOLDER at launch).
PLAN_SETS = ('E2a', 'E2b', 'E2c', 'E2c_full', 'E2d', 'E2e_hippocampus', 'E2e_prostate')
ARM_FOLDER = {'E2a': 'E2a', 'E2b': 'E2b', 'E2c': 'E2c', 'E2c_full': 'E2c', 'E2d': 'E2d', 'E2e_hippocampus': 'E2e',
              'E2e_prostate': 'E2e'}
ENGINE_ENVIRONMENTS = {'pyradiomics': 'ENV_PYR', 'mirp': 'ENV_MIRP_B'}
CONTROLLER_ENVIRONMENT = 'ENV_PYR'
# (checkpoint name as the adapter records it, key of its declaration in report.declarations)
CHECKPOINTS = {
    'pyradiomics': (('loaded_input', 'loaded_input'), ('shape_dispatch', 'shape_dispatch'),
                    ('feature_input:original', 'feature_input:original')),
    'mirp': (('original_feature_input', 'original_feature_input'),
             ('original_image_export_after_extraction', 'original_image_export')),
}
GRID_METHODS = ('GetSize', 'GetSpacing', 'GetOrigin', 'GetDirection')
DECLARATION_REFUSED = 'source_or_configuration_outside_native_profile'
BASIS_AMBIGUITY = 'source_only_ambiguity'
BASIS_BLANKET = 'pyradiomics_blanket_rule_loaded_input_ambiguous_roi'
BASIS_REFUSED = 'declaration_refused_by_adapter'
FINAL_STATES = ('completed', 'failed', 'timeout', 'started_without_record', 'unstarted', 'not_attempted',
                'not_constructible')
MEMORY_CAP_MIB = 12288
MEMORY_REASON = 'not_attempted: predicted to exceed host memory'
MAX_WORKERS = 6
POLL_SECONDS = 0.1
HOST_PROCESS_POLL_SECONDS = 5.0
# Code each worker imports; its SHA-256 values are bound in the work plan and checked before and after the imports.
WORKER_CODE = ('predict_states.py', 'bounds.py', 'revision_harness.py')
# Code of the launcher in addition; all of it must be committed before E2-P starts (Section 1.4).
RUN_CODE = WORKER_CODE+('e2_plans.py', 'preflight.py')
PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/|file:')
RETRY_REASON = re.compile(r'[a-z][a-z0-9_]{0,39}')
REASON_CODE = re.compile(r'[a-z0-9_]{1,80}')
DEVIATION_ID = re.compile(r'D[1-9][0-9]*')
ATTEMPT_FOLDER = re.compile(r'attempt_([1-9][0-9]*)')
CLARIFICATIONS = 'protocol/revision_2026-12/CLARIFICATIONS.md'
E2_SECTION_HEADING = '## E2 — Coverage extension (Section 7)'
READINGS_TITLE = 'E2-P pre-execution amendment: interpretations bound before execution'
# e2_plans.OUTCOME_PARTLY (cross-component contract 2); selftest_e2p.py Part A checks that both are equal.
OUTCOME_PARTLY = ('partly. Section 3 items 1, 2 and 4 of REVISION_PROTOCOL.md disclose E2 exposures from before this '
                  'protocol: the la_014 PyRadiomics full-volume identity probe (pair state, checkpoint states and '
                  'ambiguity counts), the la_005 timing-only full-volume probes, and geometry-only facts (tie-plane '
                  'counts of the frozen declarations, crop-versus-full grid offsets and Lung full-volume voxel counts). '
                  'No E2 preparation, plan, E2-P prediction or E2 extraction had been run on study data.')
# Section 4 as amended by D6: E2-P starts only after these experiments have their run records (E2P-R10).
D6_ITEMS = ('E5', 'E6b', 'E3', 'E4')
# The committed-code gate of the E2 preparers (E2_REQUIRED_FILES, same order) and the pattern of every other E2 file;
# 'E2 files' of the freeze comparison = these files plus every tracked file matching the pattern.
E2_FILES = tuple(f'{CODE_DIRECTORY}/{name}' for name in (
    'e2_prepare_crops.py', 'selftest_e2_prepare_crops.py', 'e2e_prepare.py', 'selftest_e2e_prepare.py', 'e2_plans.py',
    'selftest_e2_plans.py', 'predict_states.py', 'selftest_e2p.py', 'run_e2.py', 'selftest_e2_launcher.py',
    'analysis/e2_analysis.py', 'selftest_e2_analysis.py', 'preflight.py', 'revision_harness.py'))
E2_FILE_PATTERN = re.compile(r'scripts/revision_2026_12/(?:analysis/)?(?:selftest_)?(?:e2|run_e2|predict_states)'
                             r'[A-Za-z0-9_.-]*')
# The selftest_e2p.py summary a study launch requires (E2P-R10): every part, no failure, no note, current code.
SELFTEST_SUMMARY_SCHEMA = 'radaccord-revision-e2p-selftest-summary-1'
SELFTEST_PARTS = 'ABCDEFGHM'
SELFTEST_CODE = ('predict_states.py', 'selftest_e2p.py', 'e2_plans.py', 'selftest_e2_plans.py', 'run_e2.py',
                 'analysis/e2_analysis.py', 'bounds.py', 'revision_harness.py')
SCHEMA_REASSEMBLY = 'radaccord-revision-e2p-reassembly-1'
# Time limits: the plans' per-pair timeouts (Section 1.5 item 4), required in a study work plan.
TIMEOUT_FULL_OR_CONTEXT_SECONDS = 1800
TIMEOUT_OTHER_SECONDS = 300
PLAN_SERIAL_KINDS = ('full_volume', 'context_crop')
# Concurrency by memory class (E2P-R08).
SERIAL_VOXEL_THRESHOLD = 16_000_000
POOL_ESTIMATE_LIMIT_MIB = 4096
BLOCK_VOXELS = 131072            # candidate voxels per block of analyse() (operators.base._blocks)
PYRADIOMICS_PAD_VOXELS = 5       # padDistance of the frozen PyRadiomics configuration (resampled grids)
MEMO_FAILED = 'memo_verification_failed'

# Memory model of analyse() (E2P-R06): bytes per voxel of each array analyse() and the frozen helpers it calls keep
# or create, read from radaccord/operators.py and radaccord/numerics.py. The transient terms were set from peak
# working sets measured on synthetic sources of 2.4 to 9.6 megavoxels (both engines, every declaration type), so
# that every modelled phase is at least the measured per-voxel slope; selftest_e2p.py checks measured peaks against
# the estimate. ns: source voxels; np: source voxels after the 12-voxel edge padding of a cubic declaration with
# boundary "nearest" (MIRP), otherwise ns; nc: candidate-grid voxels.
MEMORY_COEFFICIENTS = {
    'validate': 3,               # Frame.validate temporaries (mask as int16, comparisons), per ns
    'prepare_plain': 9,          # operators._prepare: ROI as float64 and its comparison, per ns
    'prepare_antialias': 48,     # operators._prepare: Gaussian stages of image and mask (float32), per ns
    'coefficients': 16,          # operators._coefficients: cubic solve (two float64 arrays), per np
    'envelope_antialias': 100,   # numerics._gaussian_envelope of the image (arrays of the previous axis still held)
    'quantised_bounds': 16,      # CT: lo0 and hi0 of the nearest-even stage, held until analyse() returns, per ns
    'envelope_cubic': 56,        # numerics._coefficient_envelope, per np
    'mask_envelope': 110,        # numerics._mask_fields with a Gaussian mask stage, per ns
    'gradient': 24,              # numerics._gradient_limits beyond the field (two np.take and their sum), per field voxel
    'candidate': 48,             # analyse() A (12 boolean) and F (4 float64) arrays and the summary temporaries, per nc
}
MEMORY_SAFETY_FACTOR = 1.15
MEMORY_ALLOWANCE_MIB = 256      # per-block arrays (131,072 voxels), the interpreter launcher process and libraries
# Fixed per-engine terms of the estimate (E2P-R06): the worker baseline (interpreter, libraries, gates) and the
# retained source (image, mask and ROI arrays held before analyse(), and the copies the adapters keep), in bytes per
# source voxel by the bits per voxel of the image as SimpleITK reads it.
# CALIBRATED on 2026-12-06 by the calibration part of selftest_e2p.py (--parts K, ENV_PYR; 10, 30 and 60 megavoxel
# int16 and float32 synthetic loads per engine; 12 loads, 14 checks passed): baseline = largest working set after the
# imports, rounded up to 64 MiB; retained term = largest (working set with the retained source and declarations minus
# the working set after the imports) per source voxel and data type, rounded up to 0.5 B, with 8 and 64 bits from the
# line through the int16 and float32 values. The 30.1-megavoxel PyRadiomics identity worker peaked at 2,754 MiB
# against an estimate of 3,848 MiB with these constants. A study launch refuses while MEMORY_CONSTANTS_CALIBRATED is
# False (--dry-run reports it).
MEMORY_CONSTANTS_CALIBRATED = True
MEMORY_BASELINE_MIB = {'pyradiomics': 128, 'mirp': 128}
MEMORY_RETAINED_BYTES_PER_VOXEL = {
    'pyradiomics': {8: 2.5, 16: 3.5, 32: 5.5, 64: 9.5},
    'mirp': {8: 2.5, 16: 3.5, 32: 5.5, 64: 9.5},
}
MEMORY_RULE = ('estimated peak = per-engine baseline (MEMORY_BASELINE_MIB) + per-engine retained-source term '
               '(MEMORY_RETAINED_BYTES_PER_VOXEL, by the bits per voxel of the image as SimpleITK reads its header) x '
               'source voxels + 1.15 x modelled analyse() bytes + 256 MiB, the maximum over the declared grids of the '
               'slot; modelled bytes = the largest phase of analyse() from the per-voxel terms of MEMORY_COEFFICIENTS, '
               'with source voxels and data item size from the header and the candidate grid from the declaration; the '
               'measured working set is not used; a slot is attempted if and only if the estimate is at most 12,288 '
               'MiB, otherwise not_attempted ("predicted to exceed host memory")')
CONCURRENCY_RULE = ('serial (alone, with no other worker) if the source has at least 16,000,000 voxels by the '
                    'header_dimensions of its plan unit, or the item belongs to a full-volume or context-series plan '
                    'and its unit has no header dimensions, or its header-only memory estimate exceeds 4,096 MiB; '
                    'otherwise in the pool of up to 6 workers')
START_ORDER_RULE = ('pool items first, longest modelled time first (source voxels x ceil(candidate-grid voxels / '
                    '131,072) from the header, the candidate grid of a resampled declaration bounded from the header '
                    'spacing; ties in work-plan order), then the serial items in work-plan order; no pool item starts '
                    'while a serial item runs and a serial item starts only when no other worker runs')
TIME_LIMIT_RULE = ('the plan per-pair timeout (Section 1.5 item 4): 1,800 s for the slots of full-volume and '
                   'context-series plans, 300 s for the others')

MEMO_READING = (
    'Within each analyse() call, numerics._gradient_limits is replaced by a memo that matches only by object identity '
    'of both arguments (the array and the radius, which may be None), keeps references to them for the whole call, '
    'stores the vector the helper returns on the first call and returns a copy of it on every later call with the same '
    'two objects, and calls the helper unchanged on any other call; the original helper is restored when the call '
    'ends, also on an exception. analyse() runs with numerics._gradient_limits memoized within each call as described; '
    'the helper\'s code, analyse() and numerics._image_interval are unchanged; the memo returns the value of the first '
    'call for the same two array objects; after analyse() returns the helper is called once more on each memoized pair '
    'and must return an identical value, otherwise the slot is failed (memo_verification_failed); the self-test runs '
    'every grid with and without the memo and requires identical A, F and meta; this removes the dominant repeated '
    'whole-source computation and changes no value. The memo calls, hits, entries and the verification result are '
    'recorded per grid.')

E2P_READINGS = (
    {'id': 'E2P-R01', 'sections': '7.1, 1.5', 'rule': (
        'Slots: every slot of the seven E2 plan sets (E2a, E2b, E2c, E2c_full, E2d, E2e_hippocampus, E2e_prostate) '
        'as the revision harness enumerates it (planned_slots of each created plan), from plan sets verified with '
        'e2_plans.verify_plan_set whose public plan files are committed; no E2 run folder may exist. Slots listed '
        'in <set>_not_planned.json are carried over with their final state, reason and rule, and get no prediction. '
        'A plan set without a plan index is recorded as absent only when the operator names it with --absent-set '
        'SET=D<k> (a committed DEVIATIONS.md entry that names the set) or SET=<reason code>, and its index does not '
        'exist; an absent set is recorded with its reason or entry and is not launchable. A work plan without any '
        'item is refused.')},
    {'id': 'E2P-R02', 'sections': '7.1 step 1, 7.6', 'rule': (
        'Retained source: revision_harness.load_pair on the plan input with the plan private input manifest '
        '(manifest SHA-256 checked against the plan index, file SHA-256 checked by load_pair); then, for '
        'PyRadiomics, copies of the two images (the harness arms receive copies) and the steps of audit_pyradiomics '
        'before execute() (radaccord/pyradiomics.py lines 130-162: extractor settings resolved from the frozen '
        'configuration with label = the plan ROI label, the image/mask grid comparison, frame_from_sitk with that '
        'label, the engine version check); for MIRP, revision_harness.mirp_objects (label 1) or mirp_label_objects '
        '(binary mask from mask == label, label 2 in E2e), deep copies as the harness passes them, and the '
        'audit_mirp import path with label 1 on the selected binary mask (radaccord/mirp.py lines 262-300). If the '
        'harness input construction raises (distinct image and mask grids) the slot is not_constructible (the '
        'harness slot fails before any extraction).')},
    {'id': 'E2P-R03', 'sections': '7.1 step 2', 'rule': (
        'Declarations: PyRadiomics declare_pyradiomics (loaded_input = shape_dispatch) and the '
        'feature_input:original crop of that grid to the bounding box of the nominal expected mask (pyradiomics.py '
        'lines 153-161); MIRP declare_mirp with native_spacing from the retained image (one declaration for '
        'original_feature_input and original_image_export_after_extraction). A declaration the adapter refuses (the '
        'exception classes it catches: PyRadiomics ValueError, TypeError, RuntimeError, KeyError; MIRP also '
        'AttributeError) predicts every checkpoint unavailable with the adapter reason code '
        'source_or_configuration_outside_native_profile, and the pair unavailable.')},
    {'id': 'E2P-R04', 'sections': '7.1 step 3', 'rule': (
        'analyse() of bounds.py (Appendix A, text SHA-256 verified) with op = radaccord.operators and nm = '
        'radaccord.numerics is run once per distinct declared grid (declarations with equal canonical digest share '
        'one run), also on the PyRadiomics feature-input grid when the blanket rule predicts it unavailable. If '
        'analyse() raises on a grid (for example a TypeError in numerics._gradient_limits for an integer-typed '
        'source on a nearest-neighbour or linear grid) the slot is failed with reason code analyse_raised and gets '
        'no prediction. No rule depends on the data type of a source; the header data types of the image and the '
        'mask (datatype, bitpix, scl_slope, scl_inter) are recorded per slot, read from the header only. Within '
        'each analyse() call, numerics._gradient_limits is replaced by a memo that matches only by object identity '
        'of both arguments (the array and the radius, which may be None), keeps references to them for the whole '
        'call, stores the vector the helper returns on the first call and returns a copy of it on every later call '
        'with the same two objects, and calls the helper unchanged on any other call; the original helper is '
        'restored when the call ends, also on an exception. analyse() runs with numerics._gradient_limits memoized '
        'within each call as described; the helper\'s code, analyse() and numerics._image_interval are unchanged; '
        'the memo returns the value of the first call for the same two array objects; after analyse() returns the '
        'helper is called once more on each memoized pair and must return an identical value, otherwise the slot is '
        'failed (memo_verification_failed); the self-test runs every grid with and without the memo and requires '
        'identical A, F and meta; this removes the dominant repeated whole-source computation and changes no value. '
        'The memo calls, hits, entries and the verification result are recorded per grid.')},
    {'id': 'E2P-R05', 'sections': '7.1', 'rule': (
        'Predicted checkpoint state: indeterminate if count(amb_roi) > 0 or count(amb_int) > 0 on its grid (amb_int '
        '= hl | ai), otherwise satisfied; PyRadiomics feature_input:original unavailable if count(amb_roi) on the '
        'loaded_input grid > 0; predicted pair state unavailable if any checkpoint is predicted unavailable, '
        'otherwise indeterminate if any is predicted indeterminate, otherwise satisfied; violated is never '
        'predicted. The source-only abstention conditions of numerics.verify_native_operation (world_map not the '
        'identity, gain or offset not unit, weighted integer output, non-finite, subnormal or larger than 1e100 '
        'source values, coordinate radius above the boundary band) are recorded per grid as flags and do not change '
        'the predicted state. Candidate-dependent outcomes are not predicted.')},
    {'id': 'E2P-R06', 'sections': '7.1, 7.2, B.4', 'rule': (
        'Memory: estimated peak = a fixed per-engine baseline + a per-engine retained-source term (bytes per source '
        'voxel by header bitpix, taken as 32 when the header scaling makes SimpleITK read integer data as float32) '
        'x source voxels + 1.15 x modelled analyse() bytes + 256 MiB, the maximum over the declared grids of the '
        'slot. Modelled bytes are the largest phase of analyse() from the per-voxel terms of MEMORY_COEFFICIENTS, '
        'with the source voxels and the data item size of the header and the candidate grid of the declaration. The '
        'baseline and retained terms are constants measured on synthetic sources before these readings were '
        'recorded, and the work plan lists them. The estimate depends only on the header and the declarations, '
        'never on the measured working set. A slot is attempted if and only if the estimate is at most 12,288 MiB; '
        'otherwise it is not_attempted (\'predicted to exceed host memory\'). The work plan lists the decision for '
        'every identity grid from header dimensions alone. Every worker runs under revision_harness.MemoryWatchdog '
        'at 12,288 MiB; a cap exceedance found while it runs, in the final sample or in the worker\'s own peak '
        'working set is failed (memory_cap).')},
    {'id': 'E2P-R07', 'sections': '7.1, [03 5.2]', 'rule': (
        'Secondary tie-plane rule, PyRadiomics slots, loaded_input grid, per axis: b = t/s as exact rationals of '
        'the declared binary64 values (s = column norm of the retained frame affine as in declare_pyradiomics, so a '
        'float32 header spacing is taken literally as stored; t resolved as in declare_pyradiomics: zero or a '
        'one-voxel ROI extent gives s; an identity grid gives b = 1); b = P/Q in lowest terms; tie planes are the '
        'declared output planes m (corner-aligned index counted from the uncropped resampling grid) with b(2m+1) an '
        'even integer, present if and only if P is even, every Q-th plane. Reported per slot: rule and analyse() '
        'tie planes per axis, whether they are equal, and agreement of "rule tie planes > 0" with "predicted '
        'loaded_input ambiguous ROI > 0" (categories: ties with ROI ambiguity, no ties and no ROI ambiguity, ties '
        'without ROI ambiguity, ROI ambiguity without ties). If the stored header spacing differs from the declared '
        'spacing, the rule from the header spacing is also reported.')},
    {'id': 'E2P-R08', 'sections': '1.5, 1.4, 0.4', 'rule': (
        'Execution:'
        '\n    - One fresh worker process per slot in the engine environment (ENV_PYR, ENV_MIRP_B), with one native '
        'thread.'
        '\n    - Time limit per work item: the plan per-pair timeout of Section 1.5 item 4, 1,800 s for the slots '
        'of full-volume and context-series plans and 300 s for the others; a slot that reaches it is timeout.'
        '\n    - Concurrency by memory class: an item runs alone, with no other worker, if its source has at least '
        '16,000,000 voxels by the header_dimensions of its plan unit, if it belongs to a full-volume or '
        'context-series plan and its unit has no header dimensions, or if its header-only E2P-R06 estimate (the '
        'candidate grid of a resampled declaration bounded from the header spacing) exceeds 4,096 MiB. Every other '
        'item runs in a pool of up to 6 workers, longest modelled time first (source voxels x candidate-grid blocks '
        'of 131,072 voxels, from the header; ties in work-plan order); no pool item starts while a serial item '
        'runs. The start order is recorded in the work plan, and a technical retry uses the same order. Section 1.5 '
        'item 5 governs extraction slots; E2-P items are not extractions, are deterministic and have no timing '
        'endpoint, and the largest items run alone because of their memory. The plan concurrency '
        '(max_concurrent_workers and its serial flag) is recorded per item. E2-P durations are descriptive only; '
        'the number of concurrent workers is recorded per item.'
        '\n    - Worker gates as in the revision harness (revision freeze and roots manifest, checker files, frozen '
        'helper scripts, environment inventory, import locations), plus the Appendix A text hash and the SHA-256 of '
        'the E2-P worker code.'
        '\n    - A failure of a gate that does not depend on the source (interpreter_gate, '
        'work_plan_sha256_differs, item_not_in_work_plan, worker_gate_failed, worker_gate_error, '
        'plan_sha256_differs, slot_differs_from_work_plan, run_settings_differ_from_work_plan, '
        'input_manifest_sha256_differs, worker_code_differs, worker_code_import_failed), or a change of the worker '
        'code, stops the launch: no further worker starts, running workers end within their limits, the remaining '
        'items stay unstarted (systemic_gate_failure) and the attempt is interrupted. Source-dependent failures '
        '(input_hash_differs, input_not_in_manifest, input_read_failed, analyse_raised, memo_verification_failed) '
        'are final states of their slot.'
        '\n    - No automatic retry; final states of Section 1.5.'
        '\n    - Technical retry (--technical-retry <reason code>): only for an infrastructure failure, after every '
        'earlier attempt has its run record (close-out first) and before the cut-off. The work plan is identical to '
        'the first one except for its time and attempt number, and the retry uses a new attempt folder. It runs '
        'only the items without a final record in any earlier attempt (missing, unstarted, started_without_record). '
        'Every other item keeps the record of the earliest attempt that has one, with its SHA-256 verified. '
        'predictions.json is assembled from the union, each slot labelled with its attempt; earlier attempts are '
        'kept and reported.'
        '\n    - Other revision processes seen during the run are recorded (sampled every 5 s); they do not stop '
        'the run.')},
    {'id': 'E2P-R09', 'sections': '7.1, 13', 'rule': (
        'Outputs:'
        '\n    - results/revision_2026_12/E2P/predictions.json is written once, only by an attempt in which every '
        'slot reached its final state, or by --reassemble of such an attempt. It is path-free and carries the '
        'Section 0.2 label; the code, plan and work-plan SHA-256 values; the SHA-256 of DEVIATIONS.md, '
        'CLARIFICATIONS.md and the self-test summary at launch. Per slot it gives the attempt, the worker wall time '
        'with power_compromised (AC line not online at the worker\'s start or end, or unknown), the number of '
        'concurrent workers, the memo record of every grid (memo_calls, memo_hits, memo_entries, memo_verified) and '
        'the header data types. It is committed before the first E2 worker.'
        '\n    - The public text is checked on a skeleton (every slot unstarted) before the first worker.'
        '\n    - If assembly fails after the workers, the run record is written with status assembly_failed and no '
        'predictions.json. --reassemble <attempt> rebuilds predictions.json from that attempt\'s journal and worker '
        'records (SHA-256 verified against the journal) without starting any worker.'
        '\n    - Private records go to REVPRIV/E2P/.'
        '\n    - The Section 3 flags of the plans (la_014, la_005, la_026) and the Hippocampus status label are '
        'carried into every slot record.')},
    {'id': 'E2P-R10', 'sections': '1.4, 4, 0.4; D6', 'rule': (
        'Launch: E2-P starts only if all of the following hold:'
        '\n    - DEVIATIONS.md, committed and pushed, holds an entry with this SHA-256 and every line above '
        'verbatim;'
        '\n    - CLARIFICATIONS.md, committed and pushed, holds the section \'E2 — Coverage extension (Section 7)\' '
        'with this SHA-256;'
        '\n    - E5, E6b, E3 and E4 have their run records, or each missing one is named by a DEVIATIONS.md entry;'
        '\n    - no other revision launcher, harness or worker runs on the host;'
        '\n    - the cut-off has not passed;'
        '\n    - every E2 file equals every earlier passed E2 record, unless a DEVIATIONS.md entry is named;'
        '\n    - the newest selftest_e2p.py summary covers parts A to H and M with no failure and no note, for the '
        'current SHA-256 of predict_states.py, selftest_e2p.py, e2_plans.py, selftest_e2_plans.py, run_e2.py, '
        'analysis/e2_analysis.py, bounds.py and revision_harness.py.')},
)


# ---------------------------------------------------------------------------------------------
# General helpers
# ---------------------------------------------------------------------------------------------

class E2PError(ValueError):
    """A launcher check failed; the launch is refused before any output is written."""


class GateFailure(Exception):
    """A worker gate or input check failed; args: (reason code[, exception type])."""


class NotConstructible(Exception):
    """The retained source of the slot cannot be constructed as the harness constructs it."""


class AnalyseFailure(Exception):
    """analyse() raised on one grid; args: (grid index, exception type)."""


class MemoVerificationFailure(Exception):
    """A memoized numerics._gradient_limits value differs from a fresh call after analyse() returned; args: (grid
    index, memo records of the grids analysed so far)."""


def require(condition, message):
    if not condition:
        raise E2PError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8*1024*1024), b''):
            value.update(block)
    return value.hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False, ensure_ascii=False)


def readings_sha256():
    """SHA-256 of the canonical JSON of E2P_READINGS (bound in the work plan and recorded in DEVIATIONS.md)."""
    return sha256_bytes(canonical(list(E2P_READINGS)).encode('utf-8'))


def plain(value):
    """JSON form of a record value: numpy scalars and arrays as Python values, non-finite floats as None."""
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        return value if value == value and value not in (float('inf'), float('-inf')) else None
    if isinstance(value, dict):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    if hasattr(value, 'tolist'):
        return plain(value.tolist())
    if hasattr(value, 'item'):
        return plain(value.item())
    return repr(value)


def public_text(value):
    text = json.dumps(plain(value), indent=1, sort_keys=True, allow_nan=False)+'\n'
    require(not PATH_PATTERN.search(text), 'A public E2-P record would contain a path.')
    return text


def read_document(path):
    """(parsed JSON, SHA-256) of one read of the file bytes."""
    data = Path(path).read_bytes()
    try:
        return json.loads(data.decode('utf-8')), sha256_bytes(data)
    except ValueError:
        raise E2PError(f'{Path(path).name} is not valid JSON.') from None


def write_new(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(text)
    return sha256_bytes(text.encode('utf-8'))


def replace_with_retry(temporary, target, attempts=10, pause=0.1):
    """os.replace, retried for about one second while the target is briefly held (PermissionError on Windows); a
    file-system operation, not a retry of a slot."""
    for attempt in range(attempts):
        try:
            Path(temporary).replace(target)
            return
        except PermissionError:
            if attempt == attempts-1:
                raise
            time.sleep(pause)


def write_record(path, record):
    """Atomic write of a JSON record; a record that cannot be serialised is replaced by a minimal failure record."""
    try:
        text = json.dumps(plain(record), sort_keys=True, allow_nan=False)+'\n'
    except Exception as error:  # noqa: BLE001
        traceback.print_exc()
        minimal = {key: record.get(key) for key in ('schema', 'item', 'index', 'worker_started_utc')}
        minimal.update(completed=False, reason_code='record_serialisation_failed', exception_type=type(error).__name__)
        text = json.dumps(minimal, sort_keys=True, default=str)+'\n'
    temporary = Path(str(path)+'.tmp')
    temporary.write_text(text, encoding='utf-8')
    replace_with_retry(temporary, path)


def emit(handle, value, sync=False):
    handle.write(json.dumps(plain(value), sort_keys=True, allow_nan=False)+'\n')
    handle.flush()
    if sync:
        os.fsync(handle.fileno())


def worker_code_sha256():
    out = {}
    for name in WORKER_CODE:
        try:
            out[name] = sha256_file(HERE/name)
        except OSError:
            out[name] = None
    return out


# Hashed when the module is loaded, before any repository module is imported (worker code gate, Section 1.4).
CODE_SHA256_AT_IMPORT = worker_code_sha256()


# ---------------------------------------------------------------------------------------------
# Pre-execution amendment and clarification texts
# ---------------------------------------------------------------------------------------------

def next_entry_number(deviations_text):
    numbers = [int(value) for value in re.findall(r'^### D(\d+):', deviations_text or '', re.MULTILINE)]
    return max(numbers, default=0)+1


def recorded_entry_number(deviations_text):
    """The number of the DEVIATIONS.md entry that records the readings SHA-256, or None."""
    current = None
    for line in (deviations_text or '').splitlines():
        match = re.match(r'^### D(\d+):', line)
        if match:
            current = int(match.group(1))
        elif readings_sha256() in line and current is not None:
            return current
    return None


def reading_line(entry):
    """The DEVIATIONS.md line of one reading (a multi-line rule keeps its nested bullets)."""
    return f"  - {entry['id']} (Section {entry['sections']}): {entry['rule']}"


def amendment_entry(deviations_text, utc=None):
    """The DEVIATIONS.md entry (format of that file, cross-component contract 2) binding E2P_READINGS before execution;
    path-free."""
    stamp = utc or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    lines = [f'### D{next_entry_number(deviations_text)}: {READINGS_TITLE}',
             f'- UTC time: {stamp}',
             f'- Outcome of the affected arm seen before the change: {OUTCOME_PARTLY}',
             '- Reason: Section 7.1 leaves the following open, or E2-P applies a stricter reading than its literal text. '
             'They are fixed before execution as a versioned amendment (Section 14). The E2-P work plan binds them with '
             f'SHA-256 {readings_sha256()} (canonical JSON of the list below, predict_states.E2P_READINGS); the launcher '
             'refuses to start unless this file records that SHA-256 with every line below.']
    lines += [reading_line(entry) for entry in E2P_READINGS]
    lines += ['- Changed files: none of the protocol files; the interpretations are implemented in '
              'scripts/revision_2026_12/predict_states.py (its workers import bounds.py and revision_harness.py, its '
              'launcher e2_plans.py and preflight.py), committed before E2-P starts (Section 1.4), whose SHA-256 values '
              'results/revision_2026_12/E2P/predictions.json lists.',
              '- Results affected: E2-P (results/revision_2026_12/E2P/predictions.json, T-E2.5); no other experiment.']
    text = '\n'.join(lines)+'\n'
    require(not PATH_PATTERN.search(text), 'The amendment entry must be path-free.')
    return text


def amendment_blocks(text):
    """{D<k>: block text} of every '### D<k>:' entry; a block ends at the next heading of level 1 to 3."""
    starts = list(re.finditer(r'^### (D[0-9]+):', text or '', re.MULTILINE))
    blocks = {}
    for position, match in enumerate(starts):
        following = re.compile(r'^#{1,3} ', re.MULTILINE).search(text, match.end())
        blocks.setdefault(match.group(1), []).append(text[match.start():following.start() if following else len(text)])
    return blocks


def amendment_recorded_locally(text):
    """The D<k> of the single entry that records the readings SHA-256 and every reading verbatim as whole lines (a
    multi-line reading as those consecutive whole lines), or None (the rule of e2_plans.amendment_recorded, which the
    launch gate uses; this copy serves the printed texts and tests)."""
    digest = readings_sha256()
    found = []
    for name, blocks in amendment_blocks(text).items():
        if len(blocks) != 1 or digest not in blocks[0]:
            continue
        lines = '\n'+'\n'.join(blocks[0].splitlines())+'\n'
        if all(f'\n{reading_line(entry)}\n' in lines for entry in E2P_READINGS):
            found.append(name)
    return found[0] if len(found) == 1 else None


def number_text(value):
    return f'{float(value):g}'


def memory_constants_text():
    """The baseline and retained terms as the clarification states them."""
    parts = []
    for engine, name in (('pyradiomics', 'PyRadiomics'), ('mirp', 'MIRP')):
        retained = MEMORY_RETAINED_BYTES_PER_VOXEL[engine]
        parts.append(f'{name} {MEMORY_BASELINE_MIB[engine]} MiB and '
                     f"{'/'.join(number_text(retained[bits]) for bits in (8, 16, 32, 64))} bytes per source voxel for "
                     '8/16/32/64-bit data')
    return '; '.join(parts)


def clarification_readings():
    """The ten items of the E2-P block of the section 'E2 — Coverage extension (Section 7)'."""
    return (
        '**Slots.** Every slot the revision harness enumerates from the created plans of the seven E2 plan sets, after '
        '`e2_plans.verify_plan_set` and with the plan files committed. Slots of `<set>_not_planned.json` are carried '
        'over with their final state and no prediction. A set without a plan index is absent only when named with a '
        '`DEVIATIONS.md` entry or a reason code; it is then not launchable.',
        '**Source and declarations exactly as the harness builds them.** `revision_harness.load_pair` with the plan\'s '
        'private manifest. PyRadiomics: the steps of `audit_pyradiomics` before `execute()`, with the plan\'s ROI label. '
        'MIRP: `mirp_objects` or `mirp_label_objects` (mask == label), then the `audit_mirp` import path. An adapter '
        'refusal predicts every checkpoint unavailable. A harness input construction that raises makes the slot not '
        'constructible.',
        '**analyse() once per distinct declared grid**, also on the PyRadiomics feature-input grid under the blanket '
        'rule. If it raises, the slot is failed (`analyse_raised`) without a prediction. No rule depends on the data '
        'type; the header data types are recorded. Within each call, `numerics._gradient_limits` is memoized by the '
        'identity of its two array arguments; after the call the helper is called once more on every memoized pair and '
        'must return an identical value, otherwise the slot is failed (`memo_verification_failed`). This departs from '
        'running the frozen helpers literally, because `analyse()` recomputes that helper over the whole source for '
        'every 131,072-voxel block of the candidate grid: identity time grew with source voxels times candidate '
        'voxels, and most large Lung identity slots could not have finished within the plan time limit. The memo '
        'changes no value; the self-test runs every grid with and without it and requires identical results. The '
        'whole-source `np.abs(data)` of `numerics._image_interval` is still recomputed per block, so identity time '
        'still grows with source size times blocks, with a much smaller constant.',
        '**States.** A grid is indeterminate if any source-only ambiguous ROI or intensity voxel exists on it, '
        'otherwise satisfied. PyRadiomics `feature_input:original` is unavailable if `loaded_input` has an ambiguous '
        'ROI voxel. Pair state: U > I > S; violated is never predicted. The source-only abstention conditions of the '
        'checker are flags only.',
        '**Memory.** The estimate depends only on the headers and the declarations. It is a fixed per-engine baseline '
        f'and retained-source term, measured on synthetic sources ({memory_constants_text()}), plus 1.15 × the '
        'modelled `analyse()` bytes plus 256 MiB. A slot above 12,288 MiB is not attempted. Every worker runs under the '
        'harness memory watchdog at 12,288 MiB (`memory_cap`).',
        '**Secondary.** The tie-plane rule per axis, with exact rationals of the declared binary64 spacings (a float32 '
        'header spacing is taken literally). It is compared with the tie planes `analyse()` marks and with the '
        'predicted ROI ambiguity.',
        '**Time limit and order.**'
        '\n   - Time limit: the plan\'s per-pair timeout of Section 1.5 item 4, 1,800 s for full-volume and '
        'context-series slots and 300 s for the others.'
        '\n   - Slots whose source has at least 16,000,000 header voxels (in practice the Lung full volumes), '
        'full-volume and context-series slots without header dimensions, and slots whose header-only memory estimate '
        'exceeds 4,096 MiB run one at a time, with no other worker. All other slots (in practice the Heart full '
        'volumes, the context crops, the E2d crops and the E2e volumes) run up to 6 at once, longest first. The order '
        'is recorded in the work plan and reused by a technical retry.'
        '\n   - Why not one at a time for every full-volume and context-series slot: Section 1.5 item 5 governs '
        'extraction slots. E2-P items are not extractions, are deterministic and have no timing endpoint; the largest '
        'items run alone because of memory. E2-P durations are descriptive only, with the number of concurrent workers '
        'recorded per slot.',
        '**Launch.** E2-P starts only when all of these hold:'
        '\n   - the amendment and this section are committed and pushed;'
        '\n   - E5, E6b, E3 and E4 are recorded (D6);'
        '\n   - no other revision process runs on the host;'
        '\n   - the cut-off has not passed;'
        '\n   - the E2 code equals every earlier E2 record;'
        '\n   - a self-test summary of parts A–H and M, with no failure and no note, exists for the current code.'
        '\n   A failure of a gate that does not depend on the source stops the launch. Source-dependent failures stay '
        'final states of their slots.',
        '**Retry and assembly.** A technical retry runs only the items without a final record in any earlier attempt. '
        'Every other item keeps its earliest record, and each slot names its attempt. If assembling `predictions.json` '
        'fails, the attempt is recorded as `assembly_failed`; a re-assembly from its verified records starts no worker.',
        '**Worker check on the frozen slots** (`selftest_e2p.py` Part H). It runs after this section is committed and '
        'before the first E2 preparation, and writes only under `REVPRIV/selftest/`. On the 144 frozen slots, the E2-P '
        'worker must reproduce the retained-frame SHA-256 and every declaration digest of the frozen ledger (144/144), '
        'and the source-only ambiguous ROI and intensity counts of the u03 recomputation (72/72 resampled slots); every '
        'grid is also analysed without the memo, and A, F and meta must be identical. The predicted states on these '
        'slots are recorded and reported, and are not a pass criterion. If a criterion fails, no E2 preparation starts '
        'until the cause is fixed.',
    )


CLARIFICATION_PREDICTIONS = (
    '**E2-P** (Section 7.1):'
    '\n  - PyRadiomics and MIRP identity grids are integral translations of the source grid. Every identity slot with '
    'a floating-point source is therefore predicted satisfied, except MIRP identity slots whose ROI touches a face of '
    'the volume: MIRP\'s constant mask boundary makes those ROI voxels ambiguous, so they are indeterminate.'
    '\n  - If a source is integer-typed, its PyRadiomics identity and linear slots and its MIRP identity slots get no '
    'prediction (`analyse_raised`), and its PyRadiomics resampled slots carry the flag `weighted_integer_output`.'
    '\n  - The data types were not inspected when this section was recorded. A header-only census is recorded in a '
    'later section before E2-P runs.'
    '\n  - The memory estimate excludes at least lung_073 × PyRadiomics × identity. With the memo, every other planned '
    'identity slot is expected to complete within the 1,800 s limit.',
    '**E2-P endpoint** (Section 7.1): a predicted S / observed I disagreement can arise from the candidate-dependent '
    'criterion. Every observed V is reported individually with its evidence.',
)


def clarification_block(deviations_text):
    """The E2-P block of the CLARIFICATIONS.md section 'E2 — Coverage extension (Section 7)' (cross-component contract
    2): a bold lead line with the D<n> and the readings SHA-256, the ten items and the E2-P predictions; no '## ' line;
    path-free."""
    number = amendment_recorded_locally(deviations_text) or f'D{next_entry_number(deviations_text)}'
    lines = [f'**E2-P (scripts/revision_2026_12/predict_states.py).** The readings are bound with SHA-256 '
             f'`{readings_sha256()}` in {number} (outcome seen: partly, Section 3 items 1, 2 and 4); the launcher refuses '
             'to start unless DEVIATIONS.md and this section record it.']
    lines += [f'{index}. {text}' for index, text in enumerate(clarification_readings(), start=1)]
    lines += ['', '**Predictions stated in advance (E2-P)**']
    lines += [f'- {text}' for text in CLARIFICATION_PREDICTIONS]
    text = '\n'.join(lines)+'\n'
    require(not PATH_PATTERN.search(text), 'The clarification text must be path-free.')
    require(not any(line.startswith('## ') for line in text.splitlines()), 'The clarification block has no heading.')
    return text


# ---------------------------------------------------------------------------------------------
# Prediction rules (pure functions)
# ---------------------------------------------------------------------------------------------

def pair_state(states):
    """Section 7.1: U > I > S over the predicted checkpoint states (evidence.overall_status without violated)."""
    states = list(states)
    if not states or 'unavailable' in states:
        return 'unavailable'
    if 'indeterminate' in states:
        return 'indeterminate'
    return 'satisfied' if all(state == 'satisfied' for state in states) else 'unavailable'


def checkpoint_predictions(engine, grids, declaration_grid):
    """Predicted checkpoint states; grids: summaries with ambiguous counts; declaration_grid: declaration key -> grid."""
    out, loaded_roi = [], None
    for checkpoint, key in CHECKPOINTS[engine]:
        grid = grids[declaration_grid[key]]
        roi, intensity = grid['ambiguous_roi_voxels'], grid['ambiguous_intensity_voxels']
        if engine == 'pyradiomics' and checkpoint == 'loaded_input':
            loaded_roi = roi
        if engine == 'pyradiomics' and checkpoint.startswith('feature_input:') and loaded_roi:
            state, basis = 'unavailable', BASIS_BLANKET
        else:
            state, basis = ('indeterminate' if roi > 0 or intensity > 0 else 'satisfied'), BASIS_AMBIGUITY
        out.append({'checkpoint': checkpoint, 'declaration_key': key, 'grid': declaration_grid[key],
                    'predicted_state': state, 'basis': basis, 'ambiguous_roi_voxels': roi,
                    'ambiguous_intensity_voxels': intensity,
                    'ambiguous_intensity_support_face_voxels': grid.get('ambiguous_intensity_on_support_face_or_tie')})
    return out


def refused_checkpoints(engine, reason_code):
    return [{'checkpoint': checkpoint, 'declaration_key': key, 'grid': None, 'predicted_state': 'unavailable',
             'basis': BASIS_REFUSED, 'reason_code': reason_code, 'ambiguous_roi_voxels': None,
             'ambiguous_intensity_voxels': None, 'ambiguous_intensity_support_face_voxels': None, 'declaration': None}
            for checkpoint, key in CHECKPOINTS[engine]]


def tie_planes_in_range(numerator, denominator, start, stop):
    """Planes m in [start, stop] with b(2m+1) an even integer, b = numerator/denominator in lowest terms."""
    if numerator % 2 or stop < start:
        return 0
    residue = (denominator-1)//2
    first = start+((residue-start) % denominator)
    return 0 if first > stop else 1+(stop-first)//denominator


def tie_rule_axis(source_spacing, target_spacing, scale, offset, size):
    """Arithmetic tie-plane rule on one axis of a corner-aligned PyRadiomics grid (E2P-R07).

    The declared grid maps candidate index i to source index q = scale*i + offset with scale = t/s and
    offset = (t-s)/(2s) + m0*t/s (declare_pyradiomics lines 84-87), so q = b(m + 1/2) - 1/2 with m = m0 + i.
    """
    ratio = Fraction(target_spacing)/Fraction(source_spacing)
    numerator, denominator = ratio.numerator, ratio.denominator
    start_real = (offset+.5)/scale-.5
    start = int(round(start_real))
    aligned = abs(start_real-start) <= 1e-6
    stop = start+int(size)-1
    planes = tie_planes_in_range(numerator, denominator, start, stop) if aligned else None
    return {'source_spacing': source_spacing, 'target_spacing': target_spacing,
            'ratio': f'{numerator}/{denominator}', 'ratio_numerator_even': numerator % 2 == 0,
            'tie_plane_period': denominator if numerator % 2 == 0 else None,
            'ratio_equals_declared_scale': target_spacing/source_spacing == scale,
            'grid_planes': [start, stop], 'grid_corner_aligned': aligned, 'tie_planes_rule': planes}


def tie_category(rule_ties, ambiguous):
    if rule_ties and ambiguous:
        return 'ties_with_roi_ambiguity'
    if not rule_ties and not ambiguous:
        return 'no_ties_no_roi_ambiguity'
    return 'ties_without_roi_ambiguity' if rule_ties else 'roi_ambiguity_without_ties'


def analyse_bytes(features, coefficients=None):
    """Modelled bytes analyse() adds above the working set before it starts (largest phase) and every phase."""
    c = MEMORY_COEFFICIENTS if coefficients is None else coefficients
    ns, npad, nc = features['source_voxels'], features['padded_voxels'], features['candidate_voxels']
    antialias, cubic, mask_aa = features['antialias'], features['bspline'], features['mask_antialias']
    a = features['antialias_itemsize'] if antialias else 0
    mask_bounds = 16 if mask_aa else 0
    field_voxels = npad if cubic else ns
    field_itemsize = 8 if cubic else (features['antialias_itemsize'] if antialias else features['source_itemsize'])
    prepared = (a+8+mask_bounds)*ns+(8*npad if cubic else 0)
    after_error = prepared+(8+a+(c['quantised_bounds'] if features['quantised'] else 0))*ns
    after_cubic = after_error+(8*npad if cubic else 0)
    after_mask = after_cubic+(16 if mask_aa else 8)*ns
    phases = {
        'validate': c['validate']*ns,
        'prepare': max((c['prepare_antialias'] if antialias else c['prepare_plain'])*ns,
                       ((a+8+mask_bounds)*ns+8*ns+c['coefficients']*npad) if cubic else 0),
        'image_envelope': prepared+(c['envelope_antialias'] if antialias else 8)*ns,
        'cubic_envelope': (after_error+8*ns+c['envelope_cubic']*npad) if cubic else 0,
        'mask_fields': after_cubic+(c['mask_envelope'] if mask_aa else 9)*ns,
        'mask_gradient': after_mask+16*ns,
        'block_loop': after_mask+(field_itemsize+c['gradient'])*field_voxels+c['candidate']*nc,
        'summary': c['candidate']*nc,
    }
    return max(phases.values()), phases


def product(values):
    out = 1
    for value in values:
        out *= int(value)
    return out


# NIfTI data type codes (nifti1.h) of the integer and floating-point voxel types.
NIFTI_INTEGER_TYPES = {2: 'uint8', 4: 'int16', 8: 'int32', 256: 'int8', 512: 'uint16', 768: 'uint32', 1024: 'int64',
                       1280: 'uint64'}
NIFTI_FLOAT_TYPES = {16: 'float32', 64: 'float64', 1536: 'float128'}
HEADER_FIELDS = ('datatype', 'bitpix', 'scl_slope', 'scl_inter')
_HEADER_CACHE = {}


def finite_or_none(value):
    value = float(value)
    return value if math.isfinite(value) else None


def parse_nifti_header(data):
    """Header-only record of NIfTI-1 or NIfTI-2 header bytes (either byte order); raises ValueError."""
    for order in '<>':
        size = struct.unpack(order+'i', data[:4])[0] if len(data) >= 4 else None
        if size == 348 and len(data) >= 348 and data[344:347] in (b'n+1', b'ni1'):
            dim = struct.unpack(order+'8h', data[40:56])
            datatype, bitpix = struct.unpack(order+'2h', data[70:74])
            pixdim = struct.unpack(order+'8f', data[76:108])
            slope, inter = struct.unpack(order+'2f', data[112:120])
            form = 'nifti1'
            break
        if size == 540 and len(data) >= 540 and data[4:7] in (b'n+2', b'ni2'):
            datatype, bitpix = struct.unpack(order+'2h', data[12:16])
            dim = struct.unpack(order+'8q', data[16:80])
            pixdim = struct.unpack(order+'8d', data[104:168])
            slope, inter = struct.unpack(order+'2d', data[176:192])
            form = 'nifti2'
            break
    else:
        raise ValueError('not_a_nifti_header')
    rank = int(dim[0])
    if not 1 <= rank <= 7 or any(int(value) < 1 for value in dim[1:rank+1]):
        raise ValueError('nifti_dimensions_invalid')
    dimensions = [int(dim[axis]) if axis <= rank else 1 for axis in (1, 2, 3)]
    header = {'format': form, 'dimensions': dimensions, 'voxels': product(dim[1:rank+1]),
              'spacing': [abs(float(pixdim[axis])) if axis <= rank else 1. for axis in (1, 2, 3)],
              'datatype': int(datatype), 'bitpix': int(bitpix), 'scl_slope': finite_or_none(slope),
              'scl_inter': finite_or_none(inter)}
    header['datatype_name'] = NIFTI_INTEGER_TYPES.get(header['datatype']) or NIFTI_FLOAT_TYPES.get(header['datatype'])
    header['scaled'] = header_scaled(header)
    header['integer_type'] = header['datatype'] in NIFTI_INTEGER_TYPES and not header['scaled']
    header['bits_as_read'] = bits_as_read(header)
    return header


def nifti_header(path):
    """Header-only record of a NIfTI file (gzip by extension): dimensions, spacing, datatype, bitpix, scl_slope and
    scl_inter. Reads the first 540 header bytes only and decodes no voxel; cached per file. Raises ValueError or
    OSError."""
    key = str(Path(path))
    if key not in _HEADER_CACHE:
        opener = gzip.open if key.lower().endswith('.gz') else open
        with opener(key, 'rb') as stream:
            data = stream.read(540)
        _HEADER_CACHE[key] = parse_nifti_header(data)
    return deepcopy(_HEADER_CACHE[key])


def header_scaled(header):
    """NIfTI scaling applies when scl_slope is finite and non-zero and the scaling is not the identity."""
    slope, inter = header.get('scl_slope'), header.get('scl_inter')
    if slope is None or slope == 0.:
        return False
    return slope != 1. or (inter is not None and inter != 0.)


def bits_as_read(header):
    """Bits per voxel of the image data as SimpleITK reads the file: bitpix, or 32 (64 for binary64 data) when the
    header scaling applies, because the reader then returns floating-point data."""
    bitpix = int(header['bitpix'])
    if header_scaled(header):
        return 64 if bitpix == 64 else 32
    return bitpix


def public_header(header):
    """The header data types of one file as predictions.json records them (E2P-R04)."""
    if not isinstance(header, dict):
        return None
    return {**{key: header.get(key) for key in HEADER_FIELDS}, 'datatype_name': header.get('datatype_name'),
            'integer_type': header.get('integer_type')}


def workflow_geometry(engine, config):
    """(interpolation, target spacing per axis or None) of a frozen workflow configuration."""
    config = config or {}
    if engine == 'pyradiomics':
        setting = config.get('setting') or {}
        spacing = setting.get('resampledPixelSpacing')
        if not spacing:
            return 'identity', None
        kind = {'sitkLinear': 'linear', 'sitkBSpline': 'bspline3', 'sitkNearestNeighbor': 'nearest'}.get(
            setting.get('interpolator', 'sitkBSpline'), 'other')
        return kind, [float(value) for value in spacing]
    spacing = config.get('new_spacing')
    if spacing is None:
        return 'identity', None
    kind = {0: 'nearest', 1: 'linear', 3: 'bspline3'}.get(config.get('spline_order', 3), 'other')
    values = list(spacing) if isinstance(spacing, (list, tuple)) else [spacing]*3
    return kind, [float(value) for value in values]


def header_grid_features(engine, config, modality, header):
    """Header-only features of the largest declared grid of a slot (PyRadiomics loaded_input; the MIRP grid): exact for
    an identity grid; for a resampled grid the candidate grid is bounded from the header spacing (ceil(n x s / t) + 1
    planes per axis, plus 2 x padDistance for PyRadiomics, whose grid is the padded ROI box)."""
    dims = [int(value) for value in header['dimensions']]
    spacing = [float(value) for value in header['spacing']]
    ns = product(dims)
    kind, target = workflow_geometry(engine, config)
    if kind == 'identity':
        nc = ns
    else:
        pad = PYRADIOMICS_PAD_VOXELS if engine == 'pyradiomics' else 0
        nc = product(math.ceil(n*s/(t if t > 0 else s))+1+2*pad for n, s, t in zip(dims, spacing, target))
    cubic = kind == 'bspline3'
    antialias = engine == 'mirp' and kind != 'identity' and bool((config or {}).get('anti_aliasing'))
    bits = bits_as_read(header)
    return {'source_voxels': ns, 'padded_voxels': product(n+24 for n in dims) if engine == 'mirp' and cubic else ns,
            'candidate_voxels': nc, 'candidate_from_header_bound': kind != 'identity', 'source_itemsize': bits//8,
            'source_bits': bits, 'antialias': antialias, 'antialias_itemsize': 8 if antialias else 4,
            'mask_antialias': antialias, 'quantised': antialias and modality == 'ct', 'bspline': cubic,
            'interpolation': kind, 'from_header': True}


def retained_bytes_per_voxel(engine, bits, table=None):
    values = (MEMORY_RETAINED_BYTES_PER_VOXEL if table is None else table)[engine]
    return float(values.get(int(bits), values[64]))


def memory_estimate(engine, features_list, cap_mib=MEMORY_CAP_MIB, coefficients=None, baseline_mib=None, retained=None):
    """E2P-R06: estimated peak working set of the worker for the grids of one slot, from the header and the
    declarations only."""
    baseline = MEMORY_BASELINE_MIB[engine] if baseline_mib is None else baseline_mib
    table = (MEMORY_RETAINED_BYTES_PER_VOXEL if retained is None else retained)[engine]
    grids = []
    for features in features_list:
        modelled, phases = analyse_bytes(features, coefficients)
        per_voxel = retained_bytes_per_voxel(engine, features['source_bits'], {engine: table})
        retained_bytes = per_voxel*features['source_voxels']
        estimate = baseline*2**20+retained_bytes+MEMORY_SAFETY_FACTOR*modelled+MEMORY_ALLOWANCE_MIB*2**20
        grids.append({'features': features, 'modelled_bytes': int(modelled), 'largest_phase': max(phases, key=phases.get),
                      'phases_bytes': {key: int(value) for key, value in phases.items()},
                      'retained_bytes': int(retained_bytes), 'estimated_peak_bytes': int(math.ceil(estimate))})
    peak = max((grid['estimated_peak_bytes'] for grid in grids), default=(baseline+MEMORY_ALLOWANCE_MIB)*2**20)
    return {'rule': MEMORY_RULE, 'engine': engine, 'cap_mib': cap_mib, 'baseline_mib': baseline,
            'retained_bytes_per_voxel': dict(table), 'constants_calibrated': MEMORY_CONSTANTS_CALIBRATED,
            'grids': grids, 'estimated_peak_bytes': peak, 'estimated_peak_mib': peak/2**20,
            'attempted': peak <= cap_mib*2**20}


def memory_class(unit_voxels, plan_serial, header_estimate_mib):
    """E2P-R08 concurrency by memory class of one item."""
    if unit_voxels is not None and unit_voxels >= SERIAL_VOXEL_THRESHOLD:
        reason = 'source_voxels_at_least_16000000'
    elif unit_voxels is None and plan_serial:
        reason = 'full_volume_or_context_series_without_header_dimensions'
    elif header_estimate_mib is not None and header_estimate_mib > POOL_ESTIMATE_LIMIT_MIB:
        reason = 'header_estimate_above_4096_mib'
    else:
        reason = None
    return {'serial': reason is not None, 'class': 'serial' if reason else 'pool', 'reason': reason or 'pool',
            'unit_voxels': unit_voxels, 'header_estimate_mib': header_estimate_mib}


def order_key(features):
    """Modelled time of an item from the header: source voxels x candidate-grid blocks of 131,072 voxels."""
    if not features:
        return 0
    return int(features['source_voxels'])*math.ceil(int(features['candidate_voxels'])/BLOCK_VOXELS)


def start_order(items):
    """E2P-R08: pool items longest modelled time first (ties in work-plan order), then serial items in work-plan
    order; item names."""
    pool = sorted((item for item in items if not item['serial']), key=lambda item: (-int(item.get('order_key') or 0),
                                                                                    item['index']))
    return [item['item'] for item in pool]+[item['item'] for item in items if item['serial']]


# ---------------------------------------------------------------------------------------------
# numerics._gradient_limits memoized within one analyse() call (E2P-R04)
# ---------------------------------------------------------------------------------------------

class GradientLimitsMemo:
    """Replaces numerics._gradient_limits for one analyse() call. A call whose array and radius are the very objects
    of an earlier call (identity, radius may be None) returns a copy of the value of that earlier call; any other call
    goes to the original helper unchanged and its value is stored. References to the arguments are kept for the whole
    call, so an object identity cannot be reused. verify() calls the original once more on every stored pair and
    requires a bit-identical value."""

    def __init__(self, original):
        self.original = original
        self.entries = []
        self.calls = 0
        self.hits = 0
        self.verified = None
        self.mismatches = []

    def __call__(self, array, radius=None):
        import numpy as np
        self.calls += 1
        for stored_array, stored_radius, value in self.entries:
            if stored_array is array and stored_radius is radius:
                self.hits += 1
                return value.copy()
        value = self.original(array, radius)
        self.entries.append((array, radius, np.array(value, copy=True)))
        return value

    def verify(self):
        import numpy as np
        mismatches = []
        for position, (array, radius, value) in enumerate(self.entries):
            fresh = np.asarray(self.original(array, radius))
            if not (fresh.dtype == value.dtype and fresh.shape == value.shape and fresh.tobytes() == value.tobytes()):
                mismatches.append(position)
        self.mismatches = mismatches
        self.verified = not mismatches
        return self.verified

    def record(self):
        return {'memo_calls': self.calls, 'memo_hits': self.hits, 'memo_entries': len(self.entries),
                'memo_verified': self.verified}

    def release(self):
        self.entries = []


@contextmanager
def gradient_limits_memo(numerics):
    """numerics._gradient_limits is the memo inside the block and the original helper again after it, also when the
    block raises."""
    original = numerics._gradient_limits
    if isinstance(original, GradientLimitsMemo):
        raise RuntimeError('gradient_limits_memo is already active')
    memo = GradientLimitsMemo(original)
    numerics._gradient_limits = memo
    try:
        yield memo
    finally:
        numerics._gradient_limits = original


def analyse_with_memo(bounds, operators, numerics, source, spec, position=0, hooks=None):
    """bounds.analyse() with numerics._gradient_limits memoized within the call, then verified with the original
    helper restored. Returns (p, A, F, meta, memo record); raises AnalyseFailure if analyse() raises and
    MemoVerificationFailure if a memoized value differs from a fresh call."""
    hooks = hooks or {}
    with gradient_limits_memo(numerics) as memo:
        try:
            p, A, F, meta = bounds.analyse(operators, numerics, source, spec)
        except Exception as error:  # noqa: BLE001  (recorded with the grid; no prediction for the slot)
            traceback.print_exc()
            raise AnalyseFailure(position, type(error).__name__) from error
    if hooks.get('memo_mutate_input') and memo.entries:
        # Self-test only (selftest_hooks): an input changed between the memoized call and the verification. The
        # change exceeds every voxel difference plus radius, so every per-axis limit of a non-singleton axis changes.
        import numpy as np
        array, radius, value = memo.entries[0]
        step = 4.*(float(np.nanmax(np.abs(array)))+(float(np.nanmax(np.abs(radius))) if radius is not None else 0.)+1.)
        if not array.flags.writeable:
            array = np.array(array, copy=True)
            memo.entries[0] = (array, radius, value)
        array.flat[0] = array.flat[0]+step
    memo.verify()
    record = dict(memo.record(), grid=position)
    memo.release()
    if not record['memo_verified']:
        raise MemoVerificationFailure(position, [record])
    return p, A, F, meta, record


# ---------------------------------------------------------------------------------------------
# Plan sets and the E2-P work plan (launcher)
# ---------------------------------------------------------------------------------------------

def import_launcher_modules():
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import e2_plans  # noqa: E402  (standard library only)
    import preflight  # noqa: E402  (standard library only)
    require(tuple(e2_plans.PLAN_SETS) == PLAN_SETS and e2_plans.ARM_FOLDER == ARM_FOLDER,
            'The E2 plan sets of e2_plans.py differ from this script.')
    return e2_plans, preflight


def parse_absent_sets(values):
    """--absent-set SET=D<k> | SET=<reason code> (E2P-R01): {SET: {'reason', 'deviation'}}; refuses with E2PError."""
    out = {}
    for value in values or ():
        name, separator, given = str(value).partition('=')
        require(separator == '=' and name in PLAN_SETS,
                f'--absent-set takes SET=D<k> or SET=<reason code>, SET one of {", ".join(PLAN_SETS)}.')
        require(name not in out, f'{name} is named twice with --absent-set.')
        if DEVIATION_ID.fullmatch(given):
            out[name] = {'reason': None, 'deviation': given}
        else:
            require(REASON_CODE.fullmatch(given) is not None,
                    f'--absent-set {name}: give D<k> or a reason code ([a-z0-9_]{{1,80}}).')
            out[name] = {'reason': given, 'deviation': None}
    return out


def absent_records(absent):
    """{SET: {'reason', 'deviation'}} from a mapping (--absent-set) or a sequence of set names (self-test worlds)."""
    if isinstance(absent, dict):
        return {name: {'reason': value.get('reason'), 'deviation': value.get('deviation')}
                for name, value in absent.items()}
    return {name: {'reason': 'named_absent', 'deviation': None} for name in absent}


def collect_plan_sets(roots, clone, verify=None, absent=()):
    """Read every plan set once (index, not-planned record, private record, plans, input manifests) and check each
    SHA-256 against the index. verify(plan_set) returns the e2_plans.verify_plan_set summary (study) or None. absent:
    the sets named with --absent-set (a mapping of parse_absent_sets, or set names)."""
    clone = Path(clone)
    revpriv = Path(roots['roots']['REVPRIV'])
    absent = absent_records(absent)
    sets = {}
    for plan_set in PLAN_SETS:
        folder = f'{RESULTS}/{ARM_FOLDER[plan_set]}/plans'
        index_file = f'{folder}/{plan_set}_plan_index.json'
        if plan_set in absent:
            require(not (clone/index_file).exists(), f'{plan_set} is named absent but its plan index exists.')
            sets[plan_set] = {'status': 'absent', **absent[plan_set]}
            continue
        require((clone/index_file).is_file(), f'The plan index of {plan_set} is missing; generate and commit the plans '
                                              'first, or name the set with --absent-set.')
        verification = verify(plan_set) if verify is not None else None
        index, index_sha = read_document(clone/index_file)
        require(isinstance(index, dict) and index.get('schema') == SCHEMA_INDEX and index.get('plan_set') == plan_set
                and index.get('protocol_id') == PROTOCOL_ID, f'{plan_set}: plan index schema or set.')
        require(verification is None or verification.get('index_sha256') == index_sha,
                f'{plan_set}: the plan index changed after its verification.')
        record = index['not_planned_record']
        require(record['file'] == f'{folder}/{plan_set}_not_planned.json', f'{plan_set}: not-planned record name.')
        not_planned, not_planned_sha = read_document(clone/record['file'])
        require(not_planned_sha == record['sha256'] and not_planned.get('schema') == SCHEMA_NOT_PLANNED and
                not_planned.get('plan_set') == plan_set, f'{plan_set}: the not-planned record differs from the index.')
        private_path = revpriv/plan_set/'plans'/f'{plan_set}_plans_private.json'
        private, private_sha = read_document(private_path)
        require(private.get('schema') == SCHEMA_PLANS_PRIVATE and private.get('plan_set') == plan_set and
                private.get('public_index_sha256') == index_sha, f'{plan_set}: the private plan record does not bind '
                                                                 'the index.')
        require(verification is None or verification.get('private_record_sha256') == private_sha,
                f'{plan_set}: the private plan record changed after its verification.')
        stored = {entry['plan_id']: entry for entry in private.get('plans', [])}
        plans = []
        for entry in index['plans']:
            if not entry.get('created'):
                continue
            name = entry['plan_id']
            plan_file = f'{folder}/{name}_plan.json'
            require(entry.get('plan') == plan_file and entry.get('freeze') == f'{folder}/{name}_freeze.json',
                    f'{name}: plan file names differ from the convention.')
            plan, plan_sha = read_document(clone/plan_file)
            require(plan_sha == entry['plan_sha256'], f'{name}: the plan differs from the index.')
            manifest = revpriv/plan_set/'plans'/f'{name}_inputs.json'
            require(name in stored and stored[name].get('harness_input_manifest') == str(manifest) and
                    stored[name].get('harness_input_manifest_sha256') == entry['harness_input_manifest_sha256'],
                    f'{name}: the private record names another input manifest.')
            require(manifest.is_file() and sha256_file(manifest) == entry['harness_input_manifest_sha256'],
                    f'{name}: the input manifest differs from the index.')
            revision = plan.get('revision') or {}
            require(revision.get('plan_id') == name and revision.get('plan_set') == plan_set and
                    revision.get('run_settings') == entry['run_settings'] and
                    plan.get('timeout_seconds_per_pair') == entry['run_settings']['timeout_seconds_per_pair'],
                    f'{name}: the plan run settings differ from the index.')
            plans.append({'entry': entry, 'plan': plan, 'plan_file': plan_file, 'plan_path': str((clone/plan_file).resolve()),
                          'manifest_path': str(manifest)})
        sets[plan_set] = {'status': 'present', 'index': index, 'index_file': index_file, 'index_sha256': index_sha,
                          'not_planned': not_planned, 'not_planned_file': record['file'],
                          'not_planned_sha256': not_planned_sha, 'private_record_sha256': private_sha,
                          'verification': verification, 'plans': plans}
    return sets


CARRIED_FIELDS = ('plan_set', 'plan_id', 'engine', 'workflow', 'input_id', 'source_id', 'collection', 'selection_rank',
                  'source_basename', 'extent', 'context_mm', 'roi_label')


def execution_fields(engine, modality, settings, unit, config, locations):
    """Header-derived fields of one work item (E2P-R04, E2P-R06, E2P-R08): the header data types of image and mask,
    the header-only memory estimate of its largest grid, the memory class and the modelled time (order key). Reads
    NIfTI headers only."""
    headers, errors = {}, {}
    for key in ('image', 'mask'):
        try:
            headers[key] = nifti_header((locations or {})[key])
        except Exception as error:  # noqa: BLE001  (recorded; a study work plan requires every header)
            headers[key], errors[key] = None, type(error).__name__
    image = headers['image']
    features = header_grid_features(engine, config, modality, image) if image else None
    estimate = memory_estimate(engine, [features]) if features else None
    dimensions = unit.get('header_dimensions')
    voxels = product(dimensions) if dimensions else None
    plan_serial = settings['max_concurrent_workers'] == 1
    klass = memory_class(voxels, plan_serial, estimate['estimated_peak_mib'] if estimate else None)
    return {'plan_serial': plan_serial, 'max_concurrent_workers': settings['max_concurrent_workers'],
            'unit_header_dimensions': dimensions, 'source_header': headers, 'source_header_errors': errors,
            'workflow_interpolation': workflow_geometry(engine, config)[0], 'header_features': features,
            'header_estimate_mib': estimate['estimated_peak_mib'] if estimate else None,
            'header_attempted': estimate['attempted'] if estimate else None, 'memory_class': klass,
            'serial': klass['serial'], 'order_key': order_key(features)}


def enumerate_slots(sets, planned_slots):
    """(items, carried): one work item per planned slot, in plan-set, index and slot order, and the carried slots."""
    items, carried = [], []
    for plan_set in PLAN_SETS:
        value = sets[plan_set]
        if value['status'] != 'present':
            continue
        index = value['index']
        planned_total = 0
        for plan_value in value['plans']:
            entry, plan = plan_value['entry'], plan_value['plan']
            engine, settings = entry['engine'], entry['run_settings']
            require(engine in ENGINE_ENVIRONMENTS and settings['environment'] == ENGINE_ENVIRONMENTS[engine] and
                    settings['engine'] == engine, f"{entry['plan_id']}: engine and environment.")
            slots = planned_slots(plan, engine)
            require(len(slots) == entry['planned_slots'], f"{entry['plan_id']}: planned slots differ from the index.")
            units = {unit['input_id']: unit for unit in plan['revision']['units']}
            configs = {flow['id']: (flow.get('configs') or {}).get(engine) for flow in plan.get('workflows') or []}
            try:
                manifest = json.loads(Path(plan_value['manifest_path']).read_text(encoding='utf-8'))
            except (OSError, ValueError):
                manifest = {}
            for slot in slots:
                unit = units[slot['input_id']]
                flags = [flag['flag'] for flag in plan['revision'].get('flags') or []
                         if flag['input_id'] == slot['input_id'] and
                         (flag['workflows'] is None or slot['workflow'] in flag['workflows'])]
                item = {
                    'item': f"{entry['plan_id']}:{slot['slot']:05d}", 'plan_set': plan_set,
                    'plan_id': entry['plan_id'], 'engine': engine, 'environment': settings['environment'],
                    'slot': slot['slot'], 'slot_descriptor': slot, 'input_id': slot['input_id'],
                    'source_id': unit['source_id'], 'collection': slot['collection'], 'modality': slot['modality'],
                    'workflow': slot['workflow'], 'roi_label': settings['roi_label'], 'context_mm': unit.get('context_mm'),
                    'extent': unit.get('extent'), 'kind': entry['kind'], 'selection_rank': unit.get('selection_rank'),
                    'source_basename': unit.get('source_basename'), 'order': slot['order'],
                    'config_sha256': slot['config_sha256'], 'timeout_seconds': settings['timeout_seconds_per_pair'],
                    'memory_cap_mib': MEMORY_CAP_MIB, 'flags': flags, 'status_label': index.get('status_label'),
                    'plan_file': plan_value['plan_file'], 'plan_path': plan_value['plan_path'],
                    'plan_sha256': entry['plan_sha256'], 'manifest_path': plan_value['manifest_path'],
                    'manifest_sha256': entry['harness_input_manifest_sha256']}
                item.update(execution_fields(engine, slot['modality'], settings, unit, configs.get(slot['workflow']),
                                             manifest.get(slot['input_id'])))
                items.append(item)
            planned_total += len(slots)
        denominators = index['denominators']
        rows = value['not_planned']['slots']
        require(planned_total == denominators['planned_pairs'] and len(rows) == denominators['not_planned_pairs'] and
                planned_total+len(rows) == denominators['intention_to_evaluate_pairs'],
                f'{plan_set}: planned and not-planned slots do not add up to the index denominators.')
        for row in rows:
            require(row.get('plan_set') == plan_set and row.get('final_state') in ('not_attempted', 'not_constructible'),
                    f'{plan_set}: a not-planned slot has another set or final state.')
            carried.append({**{key: row.get(key) for key in CARRIED_FIELDS},
                            'modality': str(row['workflow']).rsplit('_', 1)[-1], 'flags': list(row.get('flags') or []),
                            'status_label': index.get('status_label'),
                            'carried_over': {'record': value['not_planned_file'], 'final_state': row['final_state'],
                                             'reason': row.get('reason'), 'rule': row.get('rule'),
                                             'reason_code': row.get('reason_code'),
                                             'source_eligible': row.get('source_eligible'),
                                             'detailed_reason_codes': row.get('detailed_reason_codes'),
                                             **{key: row[key] for key in ('source_mvox', 'predicted_peak_mib',
                                                                         'slope_mib_per_mvox', 'cap_mib',
                                                                         'header_dimensions') if key in row}}})
    for position, item in enumerate(items):
        item['index'] = position
    require(len({item['item'] for item in items}) == len(items), 'Duplicate E2-P item names.')
    return items, carried


def plan_set_records(sets):
    """Public, path-free record of the plan sets the predictions are bound to."""
    out = {}
    for plan_set in PLAN_SETS:
        value = sets[plan_set]
        if value['status'] != 'present':
            out[plan_set] = {'status': 'absent', 'reason': value.get('reason'), 'deviation': value.get('deviation'),
                             'launchable': False,
                             'note': 'no plan index existed when E2-P ran (--absent-set SET=D<k> or SET=<reason code>)'}
            continue
        index = value['index']
        out[plan_set] = {
            'status': 'present', 'index': value['index_file'], 'index_sha256': value['index_sha256'],
            'not_planned_record': value['not_planned_file'], 'not_planned_sha256': value['not_planned_sha256'],
            'private_plan_record_sha256': value['private_record_sha256'], 'status_label': index.get('status_label'),
            'verified_with_e2_plans_verify_plan_set': value['verification'] is not None,
            'denominators': {key: index['denominators'][key] for key in (
                'intention_to_evaluate_pairs', 'planned_pairs', 'not_planned_pairs', 'not_attempted_pairs',
                'not_constructible_pairs')},
            'plans': [{'plan_id': plan['entry']['plan_id'], 'engine': plan['entry']['engine'],
                       'plan': plan['plan_file'], 'plan_sha256': plan['entry']['plan_sha256'],
                       'freeze': plan['entry']['freeze'], 'freeze_sha256': plan['entry']['freeze_sha256'],
                       'harness_input_manifest_sha256': plan['entry']['harness_input_manifest_sha256'],
                       'planned_slots': plan['entry']['planned_slots'],
                       'timeout_seconds_per_pair': plan['entry']['run_settings']['timeout_seconds_per_pair'],
                       'max_concurrent_workers': plan['entry']['run_settings']['max_concurrent_workers'],
                       'roi_label': plan['entry']['run_settings']['roi_label']} for plan in value['plans']]}
    return out


def header_decisions(items):
    """E2P-R06: the memory decision of every identity grid from the header alone (exact for identity grids)."""
    out = []
    for item in items:
        if item.get('workflow_interpolation') != 'identity':
            continue
        features = item.get('header_features') or {}
        image = (item.get('source_header') or {}).get('image') or {}
        out.append({'item': item['item'], 'plan_set': item['plan_set'], 'plan_id': item['plan_id'],
                    'engine': item['engine'], 'input_id': item['input_id'], 'workflow': item['workflow'],
                    'header_dimensions': image.get('dimensions'),
                    'source_voxels': features.get('source_voxels'), 'source_bits': features.get('source_bits'),
                    'estimated_peak_mib': item.get('header_estimate_mib'), 'attempted': item.get('header_attempted')})
    return out


def memory_constants():
    return {'cap_mib': MEMORY_CAP_MIB, 'rule': MEMORY_RULE, 'coefficients': MEMORY_COEFFICIENTS,
            'safety_factor': MEMORY_SAFETY_FACTOR, 'allowance_mib': MEMORY_ALLOWANCE_MIB,
            'baseline_mib': dict(MEMORY_BASELINE_MIB),
            'retained_bytes_per_voxel': {engine: {str(bits): value for bits, value in table.items()}
                                         for engine, table in MEMORY_RETAINED_BYTES_PER_VOXEL.items()},
            'constants_calibrated': MEMORY_CONSTANTS_CALIBRATED}


def execution_record(order):
    return {'time_limit_rule': TIME_LIMIT_RULE,
            'time_limits': {'full_volume_and_context_series_seconds': TIMEOUT_FULL_OR_CONTEXT_SECONDS,
                            'other_seconds': TIMEOUT_OTHER_SECONDS},
            'concurrency_rule': CONCURRENCY_RULE, 'serial_voxel_threshold': SERIAL_VOXEL_THRESHOLD,
            'pool_estimate_limit_mib': POOL_ESTIMATE_LIMIT_MIB, 'pool_workers': MAX_WORKERS,
            'start_order_rule': START_ORDER_RULE, 'start_order': order}


def build_work_plan(mode, sets, items, carried, code, roots_path, roots_sha256, attempt, hooks=None):
    """The E2-P work plan (private: it holds paths). hooks: self-test settings per item name (mode selftest only)."""
    require(mode in ('study', 'selftest'), 'Unknown work-plan mode.')
    items = deepcopy(items)
    if mode == 'selftest':
        for item in items:
            if hooks and item['item'] in hooks:
                item['selftest'] = deepcopy(hooks[item['item']])
    else:
        require(not hooks, 'Self-test settings are not allowed in a study work plan.')
    require(items, 'The work plan has no item: E2-P is not launched without a planned slot (E2P-R01).')
    if mode == 'study':
        wrong = [item['item'] for item in items if item['timeout_seconds'] != (
            TIMEOUT_FULL_OR_CONTEXT_SECONDS if item['plan_serial'] else TIMEOUT_OTHER_SECONDS)]
        require(not wrong, f'{len(wrong)} work items have a plan time limit other than 1,800 s (full-volume and '
                           'context-series plans) or 300 s (other plans) of Section 1.5 item 4.')
        unread = [item['item'] for item in items if item['source_header_errors'] or item['header_features'] is None]
        require(not unread, f'The NIfTI headers of {len(unread)} work items cannot be read.')
    order = start_order(items)
    return {'schema': SCHEMA_WORK_PLAN, 'protocol_id': PROTOCOL_ID, 'label': LABEL, 'experiment': EXPERIMENT,
            'protocol_section': PROTOCOL_SECTION, 'mode': mode, 'created_utc': now(), 'attempt': attempt,
            'readings_sha256': readings_sha256(), 'code': code, 'roots_manifest': str(roots_path),
            'roots_manifest_sha256': roots_sha256,
            'memory': memory_constants(), 'memory_decisions_from_headers': header_decisions(items),
            'execution': execution_record(order), 'plan_set_records': plan_set_records(sets), 'items': items,
            'carried': carried}


def work_plan_identity(plan):
    """The work plan without its time, attempt number and commit: a technical retry needs identical inputs, code
    (SHA-256 of every file) and configuration (Section 1.5 item 2), not an identical commit."""
    value = {key: item for key, item in plan.items() if key not in ('created_utc', 'attempt')}
    value['code'] = {key: item for key, item in (value.get('code') or {}).items() if key != 'commit'}
    return value


def code_identity(commit=None, e2_files=None):
    out = {'commit': commit, 'worker_code_sha256': worker_code_sha256(),
           'run_code_sha256': {f'{CODE_DIRECTORY}/{name}': sha256_file(HERE/name) for name in RUN_CODE},
           'analyse_text_sha256': ANALYSE_TEXT_SHA256, 'readings_sha256': readings_sha256()}
    if e2_files is not None:
        out['e2_files_sha256'] = dict(e2_files)
    return out


# ---------------------------------------------------------------------------------------------
# Windows helpers (launcher)
# ---------------------------------------------------------------------------------------------

class AttemptLock:
    """An exclusive lock on REVPRIV/E2P/attempt.lock, held from before the work plan is written until the run record
    is written; the operating system releases it when the holding process ends."""

    def __init__(self, folder):
        self.path = Path(folder)/'attempt.lock'
        self.handle = None

    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(self.path, 'a+b')
        try:
            handle.seek(0)
            if sys.platform == 'win32':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False
        self.handle = handle
        return True

    def release(self):
        if self.handle is None:
            return
        try:
            self.handle.seek(0)
            if sys.platform == 'win32':
                import msvcrt
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            self.handle.close()
            self.handle = None


class WorkerJob:
    """A Windows job object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE: every worker (and its child processes) ends when
    the launcher ends, also on a hard termination, so no orphaned worker keeps writing records."""

    def __init__(self):
        self.handle, self.kernel, self.assigned, self.errors = None, None, 0, []
        if sys.platform != 'win32':
            self.errors.append('not_windows')
            return
        try:
            import ctypes
            from ctypes import wintypes
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.CreateJobObjectW.restype = wintypes.HANDLE
            kernel.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
            kernel.SetInformationJobObject.restype = wintypes.BOOL
            kernel.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
            kernel.AssignProcessToJobObject.restype = wintypes.BOOL
            kernel.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
            kernel.CloseHandle.argtypes = (wintypes.HANDLE,)

            class BasicLimit(ctypes.Structure):
                _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64),
                            ('LimitFlags', wintypes.DWORD), ('MinimumWorkingSetSize', ctypes.c_size_t),
                            ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', wintypes.DWORD),
                            ('Affinity', ctypes.c_size_t), ('PriorityClass', wintypes.DWORD),
                            ('SchedulingClass', wintypes.DWORD)]

            class IoCounters(ctypes.Structure):
                _fields_ = [(name, ctypes.c_uint64) for name in (
                    'ReadOperationCount', 'WriteOperationCount', 'OtherOperationCount', 'ReadTransferCount',
                    'WriteTransferCount', 'OtherTransferCount')]

            class ExtendedLimit(ctypes.Structure):
                _fields_ = [('BasicLimitInformation', BasicLimit), ('IoInfo', IoCounters),
                            ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                            ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]

            handle = kernel.CreateJobObjectW(None, None)
            if not handle:
                self.errors.append(f'CreateJobObjectW:{ctypes.get_last_error()}')
                return
            info = ExtendedLimit()
            info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not kernel.SetInformationJobObject(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
                self.errors.append(f'SetInformationJobObject:{ctypes.get_last_error()}')
                kernel.CloseHandle(handle)
                return
            self.handle, self.kernel = handle, kernel
        except (OSError, AttributeError, ValueError) as error:
            self.errors.append(type(error).__name__)

    def assign(self, process):
        if self.handle is None:
            return False
        if self.kernel.AssignProcessToJobObject(self.handle, int(process._handle)):
            self.assigned += 1
            return True
        self.errors.append('AssignProcessToJobObject')
        return False

    def close(self):
        if self.handle is not None:
            self.kernel.CloseHandle(self.handle)
            self.handle = None

    def record(self):
        return {'kill_on_launcher_exit': self.assigned > 0, 'workers_assigned': self.assigned,
                'errors': self.errors[:20]}


def hold_awake():
    """Keep the host from sleeping while workers run (SetThreadExecutionState on the launcher thread)."""
    if sys.platform != 'win32':
        return {'held': False, 'reason': 'not Windows'}
    try:
        import ctypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.SetThreadExecutionState.restype = ctypes.c_uint32
        kernel.SetThreadExecutionState.argtypes = (ctypes.c_uint32,)
        previous = kernel.SetThreadExecutionState(0x80000000 | 0x00000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        return {'held': previous != 0, 'api': 'SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)'}
    except (OSError, AttributeError) as error:
        return {'held': False, 'reason': type(error).__name__}


def release_awake():
    if sys.platform == 'win32':
        try:
            import ctypes
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.SetThreadExecutionState.restype = ctypes.c_uint32
            kernel.SetThreadExecutionState.argtypes = (ctypes.c_uint32,)
            kernel.SetThreadExecutionState(0x80000000)  # ES_CONTINUOUS
        except (OSError, AttributeError):
            pass


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    for variable in THREAD_VARIABLES:
        environment[variable] = '1'
    return environment


def guarded(function):
    """Power records (Section 1.5 item 7) never stop the scheduler: an error gives a minimal record."""
    def call():
        try:
            state = function()
        except Exception as error:  # noqa: BLE001
            return {'utc': now(), 'available': False, 'error': type(error).__name__}
        return state if isinstance(state, dict) else {'utc': now(), 'available': False, 'error': 'no_record'}
    return call


# ---------------------------------------------------------------------------------------------
# Scheduler (launcher)
# ---------------------------------------------------------------------------------------------

CODE_CHANGED = 'worker_code_changed_during_run'
WORKER_CODE_FAILURES = ('worker_code_differs', 'worker_code_import_failed')
# Gates that do not depend on the source (E2P-R08): a failure stops the launch.
SYSTEMIC_GATE_FAILURES = WORKER_CODE_FAILURES+(
    'interpreter_gate', 'work_plan_sha256_differs', 'item_not_in_work_plan', 'worker_gate_failed', 'worker_gate_error',
    'plan_sha256_differs', 'slot_differs_from_work_plan', 'run_settings_differ_from_work_plan',
    'input_manifest_sha256_differs')
# Failures that depend on the source stay final states of their slot.
SOURCE_DEPENDENT_FAILURES = ('input_hash_differs', 'input_not_in_manifest', 'input_read_failed', 'analyse_raised',
                             MEMO_FAILED)
SYSTEMIC_STOP = 'systemic_gate_failure'
# Journal states without a final record (E2P-R08): a technical retry runs these items again.
RETRYABLE_STATES = ('unstarted', 'started_without_record')


def watchdog_cap(work_plan, item):
    hooks = item.get('selftest') if work_plan.get('mode') == 'selftest' else None
    return (hooks or {}).get('watchdog_cap_mib', item['memory_cap_mib'])


def read_worker_record(path, name):
    if not Path(path).is_file():
        return None, None
    try:
        data = Path(path).read_bytes()
        record = json.loads(data.decode('utf-8'))
    except (OSError, ValueError):
        return None, None
    if not isinstance(record, dict) or record.get('item') != name:
        return None, None
    return record, sha256_bytes(data)


def systemic_code(reason):
    """The gate code of a failure that does not depend on the source (a worker_code_differs reason carries the
    differing files after a colon), or None."""
    base = str(reason or '').split(':', 1)[0]
    return base if base in SYSTEMIC_GATE_FAILURES else None


def classify_worker_end(record, cause, cap_exceeded):
    """(final state, reason code) of one collected worker, in E2-P terms (Section 1.5 item 1)."""
    if cap_exceeded:
        return 'failed', 'memory_cap'
    if cause == 'timeout':
        return 'timeout', 'worker_timeout'
    if record is None:
        return 'started_without_record', 'worker_interrupted' if cause == 'interrupted' else 'worker_record_unavailable'
    if record.get('completed'):
        return 'completed', None
    reason = record.get('reason_code') or 'worker_failed'
    hint = record.get('final_state_hint')
    return (hint if hint in ('not_attempted', 'not_constructible') else 'failed'), reason


def process_name(value):
    text = str(value or '')
    return text.replace('\\', '/').rsplit('/', 1)[-1] or None


class HostProcessSampler:
    """Samples the other revision processes on the host every HOST_PROCESS_POLL_SECONDS in a background thread, so
    that a slow process listing never delays the scheduler (E2P-R08: recorded only; the run is not stopped).
    listing() returns [{'pid', 'name', 'reason'}] or None (listing unavailable); exclude() gives the process ids of
    this launcher and its workers."""

    def __init__(self, listing, exclude, period=HOST_PROCESS_POLL_SECONDS):
        self.listing, self.exclude, self.period = listing, exclude, period
        self.lock = threading.Lock()
        self.samples, self.unavailable, self.seen = 0, 0, {}
        self.halt = threading.Event()
        self.thread = None

    def start(self):
        if self.listing is not None:
            self.thread = threading.Thread(target=self.loop, name='e2p-host-processes', daemon=True)
            self.thread.start()
        return self

    def sample(self):
        try:
            found = self.listing()
        except Exception:  # noqa: BLE001  (an unavailable listing is recorded as such)
            found = None
        stamp = now()
        try:
            excluded = set(self.exclude())
        except Exception:  # noqa: BLE001
            excluded = set()
        with self.lock:
            self.samples += 1
            if found is None:
                self.unavailable += 1
                return
            for value in found:
                pid = value.get('pid')
                if pid in excluded:
                    continue
                key = (pid, process_name(value.get('name') or value.get('script')), str(value.get('reason')))
                entry = self.seen.setdefault(key, {'pid': pid, 'name': key[1], 'reason': key[2], 'first_utc': stamp,
                                                   'samples': 0})
                entry['last_utc'] = stamp
                entry['samples'] += 1

    def loop(self):
        self.sample()
        while not self.halt.wait(self.period):
            self.sample()

    def stop(self):
        self.halt.set()
        if self.thread is not None:
            self.thread.join(timeout=60)
        with self.lock:
            seen = sorted(self.seen.values(), key=lambda value: (value['first_utc'], str(value['pid'])))
            return {'sampled': self.listing is not None, 'period_seconds': self.period, 'samples': self.samples,
                    'unavailable_samples': self.unavailable, 'processes_seen': len(seen), 'seen': seen[:200]}


def run_items(work_plan, work_plan_path, work_plan_sha256, folders, interpreters, harness, *, max_workers=MAX_WORKERS,
              power_state=None, log=print, code_drift=None, run_names=None, host_listing=None, attempt=None):
    """Run the work items of run_names (every item if None) once, in the start order of the work plan; return the
    final entries of these items in work-plan order, the interruption reason or None, the job record, the launch stop
    record, the worker records, the host-process record and the names of the items run."""
    require(1 <= max_workers <= MAX_WORKERS, 'At most 6 concurrent workers are allowed.')
    items = work_plan['items']
    wanted = {item['item'] for item in items} if run_names is None else set(run_names)
    by_name = {item['item']: item for item in items}
    require(wanted <= set(by_name), 'An item to run is not in the work plan.')
    names = (work_plan.get('execution') or {}).get('start_order') or start_order(items)
    require(sorted(names) == sorted(by_name), 'The start order of the work plan does not list every item once.')
    order = [by_name[name] for name in names if name in wanted]
    power_state = guarded(power_state or harness.power_state)
    if code_drift is None:
        def code_drift():
            current = worker_code_sha256()
            expected = work_plan['code']['worker_code_sha256']
            return sorted(name for name in WORKER_CODE if current.get(name) != expected.get(name))
    finals, records, hashes, running, stop = {}, {}, {}, {}, {}
    started_pids = [os.getpid()]
    sampler = HostProcessSampler(host_listing, lambda: list(started_pids)).start()
    environment = child_environment()
    job = WorkerJob()
    interrupted = None
    journal = Path(folders['journal']).open('x', encoding='utf-8', newline='\n')
    starts = Path(folders['starts']).open('x', encoding='utf-8', newline='\n')
    journal_failures = []

    def finish(item, state, reason=None, extra=None):
        name = item['item']
        entry = {'item': name, 'index': item['index'], 'attempt': attempt, 'final_state': state, 'reason_code': reason,
                 'record_sha256': hashes.get(name), **(extra or {})}
        finals[name] = entry
        try:
            emit(journal, entry, sync=True)
        except OSError as error:
            journal_failures.append(type(error).__name__)
        log(json.dumps({'done': len(finals), 'of': len(order), 'item': name, 'final_state': state,
                        'reason_code': reason}))
        return entry

    def launch(item):
        index = item['index']
        result = Path(folders['records'])/f'{index:05d}.json'
        window = {'utc_start': now(), 'power_before': power_state()}
        emit(starts, {'event': 'launch', 'item': item['item'], 'index': index, 'utc': window['utc_start']}, sync=True)
        handle = None
        try:
            command = [str(interpreters[item['environment']]), '-I', '-B', '-X', 'utf8', str(HERE/'predict_states.py'),
                       '--worker', '--work-plan', str(work_plan_path), '--work-plan-sha256', work_plan_sha256,
                       '--item', item['item'], '--result', str(result)]
            watchdog = harness.MemoryWatchdog(watchdog_cap(work_plan, item))
            handle = (Path(folders['logs'])/f'{index:05d}.log').open('wb')
            process = subprocess.Popen(command, cwd=folders['run_cwd'], env=environment, stdout=handle,
                                       stderr=subprocess.STDOUT)
        except Exception as error:  # noqa: BLE001  (one item that cannot start never stops the others)
            if handle is not None:
                handle.close()
            emit(starts, {'event': 'launch_failed', 'item': item['item'], 'index': index,
                          'exception_type': type(error).__name__, 'utc': now()}, sync=True)
            window.update(utc_end=now(), wall_seconds=0., power_after=power_state())
            finish(item, 'failed', 'worker_launch_failed', {'window': window, 'exception_type': type(error).__name__,
                                                            'concurrency': {'workers_at_start': None,
                                                                            'workers_max': None}})
            return
        job.assign(process)
        started_pids.append(process.pid)
        running[item['item']] = {'item': item, 'process': process, 'handle': handle, 'watchdog': watchdog,
                                 't0': time.perf_counter(), 'window': window, 'result': result,
                                 'workers_at_start': len(running)+1, 'workers_max': len(running)+1}

    def collect(name, cause=None):
        run = running.pop(name)
        process, watchdog, item = run['process'], run['watchdog'], run['item']
        try:
            exit_code = process.wait(timeout=60)
        except subprocess.TimeoutExpired:
            process.kill()
            exit_code = process.wait()
        watchdog.release()
        run['handle'].close()
        wall = time.perf_counter()-run['t0']
        end = now()
        window = dict(run['window'], utc_end=end, wall_seconds=wall, power_after=power_state())
        # A host suspend shows as a gap between the UTC interval and the monotonic worker time (Section 1.5 item 7).
        window['utc_interval_minus_wall_seconds'] = (datetime.fromisoformat(end) -
                                                     datetime.fromisoformat(run['window']['utc_start'])).total_seconds()-wall
        record, digest = read_worker_record(run['result'], name)
        if record is not None:
            records[name], hashes[name] = record, digest
            if cause is None:
                watchdog.check_reported_peak(record)
        extra = {'window': window, 'worker_exit_code': exit_code, 'memory_watchdog': dict(watchdog.record),
                 'concurrency': {'workers_at_start': run['workers_at_start'], 'workers_max': run['workers_max']}}
        state, reason = classify_worker_end(record, cause, watchdog.record['cap_exceeded'])
        code = systemic_code(reason) if state == 'failed' else None
        if code is not None and not stop:
            # A gate that does not depend on the source failed in the worker: no further worker starts (E2P-R08).
            stop.update(reason=SYSTEMIC_STOP, code=code, item=name, detected='poll', via='worker_record',
                        worker_reason=reason, utc=now())
            log(json.dumps({'launch_stopped': SYSTEMIC_STOP, 'code': code, 'item': name}))
        return finish(item, state, reason, extra)

    def code_unchanged():
        try:
            differs = list(code_drift())
        except Exception as error:  # noqa: BLE001  (an unreadable file is a difference)
            differs = [f'code_check_error:{type(error).__name__}']
        if differs and not stop:
            stop.update(reason=SYSTEMIC_STOP, code=CODE_CHANGED, item=None, detected='poll',
                        via='code_check_before_worker_start', files=differs, utc=now())
            log(json.dumps({'launch_stopped': SYSTEMIC_STOP, 'code': CODE_CHANGED, 'files': differs}))
        return not differs

    pending = list(order)
    try:
        while pending or running:
            for name in list(running):
                run = running[name]
                process, watchdog = run['process'], run['watchdog']
                if process.poll() is None:
                    if watchdog.sample(process.pid):
                        watchdog.record.update(terminated=True, cap_exceeded=True, cap_check='sample_during_run')
                        watchdog.terminate_tree(process, watchdog.held)
                        collect(name, 'memory_cap')
                    elif time.perf_counter()-run['t0'] >= run['item']['timeout_seconds']:
                        watchdog.terminate_tree(process, watchdog.held)
                        collect(name, 'timeout')
                else:
                    watchdog.final_sample()
                    collect(name)
            for run in running.values():
                run['workers_max'] = max(run['workers_max'], len(running))
            if stop:
                if not running:
                    break
                time.sleep(POLL_SECONDS)
                continue
            while pending:
                item = pending[0]
                serial_running = any(run['item']['serial'] for run in running.values())
                if item['serial'] and running:
                    break
                if not item['serial'] and (serial_running or len(running) >= max_workers):
                    break
                if not code_unchanged():
                    break
                pending.pop(0)
                launch(item)
                if item['serial']:
                    break
            for run in running.values():
                run['workers_max'] = max(run['workers_max'], len(running))
            time.sleep(POLL_SECONDS)
        if stop:
            interrupted = stop['reason']
            for item in pending:
                finish(item, 'unstarted', SYSTEMIC_STOP)
            pending = []
    except BaseException as error:
        # Interruption (for example Ctrl+C or a launcher fault): running workers are stopped and keep their state;
        # nothing is retried; every item not started is unstarted.
        interrupted = type(error).__name__
        traceback.print_exc()
        for name in list(running):
            run = running.get(name)
            try:
                run['watchdog'].terminate_tree(run['process'], run['watchdog'].held)
                collect(name, 'interrupted')
            except BaseException:  # noqa: BLE001
                running.pop(name, None)
                if name not in finals:
                    try:
                        run['process'].kill()
                    except OSError:
                        pass
                    finish(run['item'], 'started_without_record', 'worker_interrupted')
        for item in pending:
            if item['item'] not in finals:
                finish(item, 'unstarted', 'launcher_interrupted')
        pending = []
    finally:
        try:
            for name in list(running):
                run = running.pop(name)
                try:
                    run['process'].kill()
                except OSError:
                    pass
                if name not in finals:
                    finish(run['item'], 'started_without_record', 'worker_interrupted')
            for item in order:
                if item['item'] not in finals:
                    finish(item, 'unstarted', 'launcher_interrupted')
        finally:
            journal.close()
            starts.close()
            job.close()
            host = sampler.stop()
    ledger = [finals[item['item']] for item in items if item['item'] in wanted]
    return {'ledger': ledger, 'interrupted': interrupted, 'job': job.record(), 'stop': dict(stop) if stop else None,
            'records': records, 'journal_write_failures': len(journal_failures), 'host_processes': host,
            'items_run': [item['item'] for item in order]}


# ---------------------------------------------------------------------------------------------
# predictions.json (launcher)
# ---------------------------------------------------------------------------------------------

# The eleven fields of the harness slot descriptor (revision_harness.planned_slots), which the E2 launcher matches.
DESCRIPTOR_FIELDS = ('slot', 'mode', 'input_id', 'source_kind', 'modality', 'engine', 'workflow', 'collection', 'repeat',
                     'order', 'config_sha256')
SLOT_FIELDS = ('plan_set', 'plan_id', 'roi_label', 'item', 'index', 'environment', 'source_id', 'context_mm', 'extent',
               'kind', 'selection_rank', 'source_basename', 'timeout_seconds', 'serial', 'plan_serial',
               'max_concurrent_workers', 'flags', 'status_label')
LAYOUT = ('plans: one object per created plan of every present plan set (plan_id, plan_set, engine, roi_label, '
          'plan_sha256, planned_slots, slots); its slots hold one entry per predicted slot: planned true, the eleven '
          'fields of the harness slot descriptor, plan_set, plan_id, roi_label, attempt, final_state completed, '
          'predicted_pair_state and prediction (pair_state; checkpoints with checkpoint, predicted_state, basis, '
          'source-only ambiguous ROI, intensity and support-face counts and declaration; grids with their memo record; '
          'the retained source frame; header; tie_rule for PyRadiomics), and per slot the worker wall time, '
          'power_compromised, concurrency, memory class, memo records and header data types (source_header). '
          'unpredicted_slots: the planned slots whose E2-P final state is not completed (planned true, descriptor, '
          'attempt, final state, reason code, prediction null). not_planned_slots: the slots of the not-planned records '
          '(planned false), carried over with their final state and no prediction.')


def power_compromised(window):
    """AF-01: the AC line was not online at the worker's start or end, or unknown; None if no worker started."""
    if not window:
        return None
    return any((window.get(key) or {}).get('ac_line') != 'online' for key in ('power_before', 'power_after'))


def slot_entry(item, entry, record):
    """One planned slot: the harness slot descriptor, its E2-P final state and, when completed, its prediction."""
    record = record or {}
    watchdog = entry.get('memory_watchdog') or {}
    estimate = record.get('memory') or {}
    window = entry.get('window') or {}
    headers = record.get('source_header') if isinstance(record.get('source_header'), dict) else \
        (item.get('source_header') or {})
    out = {key: deepcopy(item['slot_descriptor'][key]) for key in DESCRIPTOR_FIELDS}
    out.update({key: deepcopy(item.get(key)) for key in SLOT_FIELDS})
    out.update(planned=True, attempt=entry.get('attempt'), final_state=entry['final_state'],
               reason_code=entry['reason_code'], exception_type=record.get('exception_type'),
               analyse_failure=record.get('analyse_failure'), memo_failure=record.get('memo_failure'),
               memory={'cap_mib': item['memory_cap_mib'], 'estimated_peak_mib': estimate.get('estimated_peak_mib'),
                       'header_estimate_mib': item.get('header_estimate_mib'),
                       'watchdog_peak_mib': watchdog['peak_working_set_bytes']/2**20
                       if watchdog.get('peak_working_set_bytes') is not None else None},
               memory_class=deepcopy(item.get('memory_class')),
               wall_seconds=window.get('wall_seconds'), power_compromised=power_compromised(window),
               concurrency=deepcopy(entry.get('concurrency')),
               source_header={key: public_header(headers.get(key)) for key in ('image', 'mask')},
               memo=deepcopy(record.get('memo')), worker_record_sha256=entry.get('record_sha256'))
    if entry['final_state'] == 'completed':
        out.update(predicted_pair_state=record['prediction']['pair_state'], prediction=deepcopy(record['prediction']))
    else:
        out['prediction'] = None
    return out


def not_planned_entry(row):
    out = {key: deepcopy(row.get(key)) for key in CARRIED_FIELDS+('modality', 'flags', 'status_label')}
    out.update(planned=False, final_state=row['carried_over']['final_state'],
               reason_code=row['carried_over']['reason_code'], carried_over=deepcopy(row['carried_over']))
    return out


def summarise_slots(entries):
    final, groups, secondary = {}, {}, {}
    for slot in entries:
        counts = final.setdefault(slot['plan_set'], {state: 0 for state in FINAL_STATES})
        counts[slot['final_state']] += 1
        key = (slot['plan_set'], slot['engine'], slot['collection'], slot['workflow'], slot['roi_label'],
               slot['context_mm'])
        group = groups.setdefault(key, {'plan_set': key[0], 'engine': key[1], 'collection': key[2], 'workflow': key[3],
                                        'roi_label': key[4], 'context_mm': key[5], 'slots': 0, 'not_planned': 0,
                                        'planned': 0, 'predicted_satisfied': 0, 'predicted_indeterminate': 0,
                                        'predicted_unavailable': 0, 'planned_without_prediction': 0})
        group['slots'] += 1
        if not slot['planned']:
            group['not_planned'] += 1
            continue
        group['planned'] += 1
        state = slot.get('predicted_pair_state')
        if state is None:
            group['planned_without_prediction'] += 1
            continue
        group['predicted_'+state] += 1
        tie = (slot.get('prediction') or {}).get('tie_rule')
        if tie is not None:
            value = secondary.setdefault((slot['plan_set'], slot['workflow']), {
                'plan_set': slot['plan_set'], 'workflow': slot['workflow'], 'slots': 0, 'agree': 0,
                'tie_planes_equal_analyse': 0, 'ties_with_roi_ambiguity': 0, 'no_ties_no_roi_ambiguity': 0,
                'ties_without_roi_ambiguity': 0, 'roi_ambiguity_without_ties': 0})
            value['slots'] += 1
            value['agree'] += bool(tie['agreement'])
            value['tie_planes_equal_analyse'] += bool(tie['tie_planes_equal_analyse'])
            value[tie['category']] += 1
    return {'final_states_by_plan_set': final,
            'pair_state_summary': sorted(groups.values(), key=lambda value: (
                PLAN_SETS.index(value['plan_set']), value['engine'], value['collection'], value['workflow'],
                value['roi_label'], str(value['context_mm']))),
            'secondary_tie_rule': sorted(secondary.values(), key=lambda value: (
                PLAN_SETS.index(value['plan_set']), value['workflow']))}


def limits_record():
    return {'serial_item_seconds': TIMEOUT_FULL_OR_CONTEXT_SECONDS,
            'serial_item_seconds_scope': ('the per-pair timeout of full-volume and context-series plans (plan serial '
                                          'flag); E2-P concurrency follows the memory class'),
            'full_volume_and_context_series_item_seconds': TIMEOUT_FULL_OR_CONTEXT_SECONDS,
            'other_item_seconds': TIMEOUT_OTHER_SECONDS, 'time_limit_rule': TIME_LIMIT_RULE,
            'memory_cap_mib': MEMORY_CAP_MIB, 'memory_baseline_mib': dict(MEMORY_BASELINE_MIB),
            'retained_bytes_per_voxel': memory_constants()['retained_bytes_per_voxel'],
            'memory_constants_calibrated': MEMORY_CONSTANTS_CALIBRATED,
            'serial_voxel_threshold': SERIAL_VOXEL_THRESHOLD, 'pool_estimate_limit_mib': POOL_ESTIMATE_LIMIT_MIB,
            'pool_workers': MAX_WORKERS, 'concurrency_rule': CONCURRENCY_RULE}


def assemble_predictions(work_plan, work_plan_sha256, result, run_info, preflight_public, attempts, extras=None,
                         reassembled=False):
    """predictions.json from the final entries of every planned item (result['ledger']: the items of this attempt
    and the items carried from earlier attempts, each with its attempt) and their worker records."""
    extras = extras or {}
    finals = {entry['item']: entry for entry in result['ledger']}
    require(set(finals) == {item['item'] for item in work_plan['items']},
            'Every planned item needs exactly one final entry before predictions.json is assembled.')
    plans, unpredicted, not_planned, entries = {}, [], [], []
    for plan_set in PLAN_SETS:
        record = work_plan['plan_set_records'][plan_set]
        for plan in record.get('plans') or []:
            plans[plan['plan_id']] = {'plan_id': plan['plan_id'], 'plan_set': plan_set, 'engine': plan['engine'],
                                      'roi_label': plan['roi_label'], 'plan_sha256': plan['plan_sha256'],
                                      'planned_slots': plan['planned_slots'], 'slots': []}
    for item in work_plan['items']:
        slot = slot_entry(item, finals[item['item']], result['records'].get(item['item']))
        entries.append(slot)
        if slot['final_state'] == 'completed':
            plans[item['plan_id']]['slots'].append(slot)
        else:
            unpredicted.append(slot)
    for row in work_plan['carried']:
        slot = not_planned_entry(row)
        entries.append(slot)
        not_planned.append(slot)
    predicted = sum(len(plan['slots']) for plan in plans.values())
    execution = work_plan.get('execution') or execution_record(start_order(work_plan['items']))
    return {
        'schema': SCHEMA_PREDICTIONS, 'protocol_id': PROTOCOL_ID, 'label': LABEL, 'experiment': 'E2-P',
        'protocol_section': PROTOCOL_SECTION, 'created_utc': now(), 'mode': work_plan['mode'], 'layout': LAYOUT,
        'prediction_rule': {
            'checkpoint': ('indeterminate if the source-only ambiguous ROI voxels (amb_roi) or ambiguous intensity voxels '
                           '(amb_int = hl | ai) of analyse() on the checkpoint grid are more than 0, otherwise satisfied'),
            'pyradiomics_feature_input': ('unavailable if the loaded_input ambiguous ROI count is more than 0 (blanket '
                                          'rule, radaccord/pyradiomics.py lines 181-182)'),
            'declaration_refused': 'every checkpoint unavailable, as the adapter records it',
            'pair': 'unavailable > indeterminate > satisfied; violated is never predicted',
            'not_predicted': ('candidate-dependent outcomes: compatible & ~stable intensity ambiguity, violated checks, '
                              'the PyRadiomics bounding-box comparison, changed settings, the MIRP feature-ROI agreement, '
                              'native failures'),
            'gradient_limits_memo': MEMO_READING},
        'secondary_rule': next(entry['rule'] for entry in E2P_READINGS if entry['id'] == 'E2P-R07'),
        'readings': {'sha256': readings_sha256(), 'entries': [entry['id'] for entry in E2P_READINGS],
                     'recorded_in': 'protocol/revision_2026-12/DEVIATIONS.md (pre-execution amendment)'},
        'code': work_plan['code'], 'work_plan_sha256': work_plan_sha256, 'preflight': preflight_public,
        'protocol_files': extras.get('protocol_files'), 'selftest': extras.get('selftest'),
        'launch_gates': extras.get('launch_gates'), 'limits': limits_record(),
        'execution': {key: execution[key] for key in execution if key != 'start_order'},
        'start_order': execution.get('start_order'), 'reassembled': bool(reassembled),
        'plan_set_records': work_plan['plan_set_records'],
        'memory': {key: value for key, value in work_plan['memory'].items()},
        'memory_decisions_from_headers': work_plan.get('memory_decisions_from_headers'), 'run': run_info,
        'attempts': attempts,
        'denominators': {'slots': len(entries), 'planned_slots': len(work_plan['items']), 'predicted_slots': predicted,
                         'unpredicted_planned_slots': len(unpredicted), 'not_planned_slots': len(not_planned)},
        **summarise_slots(entries), 'plans': plans, 'unpredicted_slots': unpredicted, 'not_planned_slots': not_planned}


# ---------------------------------------------------------------------------------------------
# Worker
# ---------------------------------------------------------------------------------------------

def import_worker_modules():
    for path in (str(ROOT), str(HERE)):
        if path not in sys.path:
            sys.path.insert(0, path)
    import revision_harness as harness  # noqa: E402  (inserts ROOT and ROOT/scripts; one SimpleITK thread)
    import bounds  # noqa: E402  (verifies the Appendix A function text at import)
    return harness, bounds


def code_gate(work_plan):
    """Section 1.4: the code the worker imported equals the code bound in the work plan, hashed when this module was
    loaded and again now."""
    expected = (work_plan.get('code') or {}).get('worker_code_sha256') or {}
    current = worker_code_sha256()
    differs = sorted(name for name in WORKER_CODE
                     if not (expected.get(name) and CODE_SHA256_AT_IMPORT[name] == current[name] == expected[name]))
    return {'expected': expected, 'at_import': CODE_SHA256_AT_IMPORT, 'at_gate': current, 'differs': differs,
            'passed': bool(expected) and not differs}


def module_inside(module, directory):
    path = Path(module.__file__).resolve()
    inside = directory in path.parents
    return {'inside': inside, 'relative_path': path.relative_to(ROOT).as_posix() if inside else None}


def worker_gates(work_plan, item, harness, bounds):
    """The gates of the revision harness worker, the Appendix A text hash and the environment of the item."""
    gates = {}
    freeze = harness.revision_freeze_record(harness.REVISION_FREEZE)
    if work_plan['mode'] == 'study':
        gates['roots_manifest_sha256_frozen'] = \
            sha256_file(work_plan['roots_manifest']) == freeze['private_roots_manifest']['sha256'] == \
            work_plan['roots_manifest_sha256']
    else:
        gates['roots_manifest_sha256_frozen'] = None  # self-test: synthetic roots
    try:
        gates['checker'] = harness.checker_hash_gate(harness.REVISION_FREEZE)
    except ValueError:
        gates['checker'] = {'all_equal': False}
    try:
        gates['frozen_helpers'] = harness.frozen_helper_gate(harness.REVISION_FREEZE)
    except ValueError:
        gates['frozen_helpers'] = {'all_equal': False}
    try:
        gates['environment'] = dict(harness.revision_environment_gate(harness.REVISION_FREEZE, item['engine']),
                                    equal_to_freeze=True)
    except ValueError:
        gates['environment'] = {'equal_to_freeze': False}
    try:
        gates['imports'] = harness.import_locations()
        imports = True
    except ValueError:
        gates['imports'], imports = {}, False
    gates['modules'] = {'bounds': module_inside(bounds, HERE), 'revision_harness': module_inside(harness, HERE)}
    gates['analyse_text_sha256'] = bounds.analyse_text_sha256()
    gates['environment_name'] = item['environment'] == ENGINE_ENVIRONMENTS[item['engine']] == \
        harness.ENGINE_ENVIRONMENTS[item['engine']]
    gates['passed'] = bool(gates['roots_manifest_sha256_frozen'] is not False and gates['checker'].get('all_equal')
                           and gates['frozen_helpers'].get('all_equal') and gates['environment']['equal_to_freeze']
                           and imports and all(value['inside'] for value in gates['modules'].values())
                           and gates['analyse_text_sha256'] == ANALYSE_TEXT_SHA256 == bounds.ANALYSE_TEXT_SHA256
                           and gates['environment_name'])
    return gates


def library_versions(engine):
    from importlib.metadata import version
    names = ['numpy', 'SimpleITK'] + (['pyradiomics'] if engine == 'pyradiomics' else ['mirp', 'scipy', 'pandas'])
    return {name: version(name) for name in names}


def selftest_hooks(work_plan, item, work_plan_path):
    """Self-test settings of an item; accepted only in a self-test work plan stored in a selftest folder outside the
    repository."""
    mode = work_plan.get('mode')
    if mode == 'study':
        return {}
    path = Path(work_plan_path).resolve()
    if mode != 'selftest' or 'selftest' not in [part.lower() for part in path.parts] or ROOT in path.parents:
        raise GateFailure('work_plan_mode_not_allowed')
    return dict(item.get('selftest') or {})


def working_set():
    """(current working set, peak working set) of this process in bytes."""
    if sys.platform != 'win32':
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
        return peak, peak
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                    *[(name, ctypes.c_size_t) for name in (
                        'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage',
                        'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        return None, None
    return int(counters.WorkingSetSize), int(counters.PeakWorkingSetSize)


def pyradiomics_declarations(pair, config, label):
    """The steps audit_pyradiomics takes before execute() (radaccord/pyradiomics.py lines 130-166), on copies of the
    images as the harness passes them (revision_harness.native_callbacks)."""
    from importlib.metadata import version
    import numpy as np
    import SimpleITK as sitk
    from radiomics import featureextractor
    from radaccord import pyradiomics as adapter
    from radaccord.evidence import frame_from_sitk, frame_record, read_sitk
    from radaccord.operators import expected_mask
    image, mask = (sitk.Image(value) for value in pair)
    extractor = featureextractor.RadiomicsFeatureExtractor(deepcopy(config))
    settings = deepcopy(extractor.settings)
    settings['label'] = label
    engine_version = version('pyradiomics')
    out = {'engine': 'pyradiomics', 'settings': settings, 'label': label, 'source': None, 'source_record': None,
           'declarations': None, 'refused': None}
    try:
        retained_image, retained_mask = read_sitk(image), read_sitk(mask)
        if any(getattr(retained_image, method)() != getattr(retained_mask, method)() for method in GRID_METHODS):
            raise ValueError('distinct_source_image_and_mask_grids')
        source = frame_from_sitk(retained_image, retained_mask, label)
        out['source'], out['source_record'] = source, frame_record(source)
        if engine_version not in adapter.TESTED_VERSIONS:
            raise ValueError('unverified_engine_version')
        initial = adapter.declare_pyradiomics(source, settings)
        selected = expected_mask(source, initial)
        roi_lower, roi_upper = adapter._bbox(selected, True)
        del selected
        crop = np.eye(4)
        crop[:3, 3] = roi_lower
        last = deepcopy(initial)
        last['index_map'] = (np.asarray(initial['index_map']) @ crop).tolist()
        last['candidate_shape'] = (roi_upper-roi_lower+1).tolist()
        out['declarations'] = {'loaded_input': initial, 'shape_dispatch': initial, 'feature_input:original': last}
    except (ValueError, TypeError, RuntimeError, KeyError) as error:
        out['refused'] = {'reason_code': DECLARATION_REFUSED, 'exception_type': type(error).__name__}
    return out


def mirp_declarations(pair, modality, identity, config, label, harness):
    """revision_harness.mirp_objects or mirp_label_objects, the copies prepare() passes to audit_mirp, and the
    audit_mirp import path with label 1 on the selected binary mask (radaccord/mirp.py lines 258-303)."""
    import inspect
    from importlib.metadata import version
    import numpy as np
    from mirp._data_import.read_data import read_image_and_masks
    from mirp._masks.base_mask import BaseMask
    from mirp.data_import.import_image_and_mask import import_image_and_mask
    from mirp.settings.import_config_parameters import import_configuration_settings
    from radaccord import mirp as adapter
    from radaccord.evidence import frame_record
    try:
        objects = harness.mirp_objects(pair, modality, identity) if label == 1 else \
            harness.mirp_label_objects(pair, modality, identity, label)
    except Exception as error:  # noqa: BLE001  (the harness worker records this slot as failed before extraction)
        raise NotConstructible('harness_input_construction_failed', type(error).__name__) from error
    image, mask = deepcopy(objects[0]), deepcopy(objects[1])
    del objects
    options = deepcopy(config or {})
    if not isinstance(mask, BaseMask):
        if 'roi_name' in options and options['roi_name'] != '1':
            raise GateFailure('mirp_roi_name_disagrees_with_label')
        options['roi_name'] = '1'
    engine_version = version('mirp')
    out = {'engine': 'mirp', 'settings': None, 'label': label, 'source': None, 'source_record': None,
           'declarations': None, 'refused': None, 'modality': None}
    try:
        settings = import_configuration_settings(compute_features=True, **options)
        if len(settings) != 1 or engine_version not in adapter.TESTED_VERSIONS:
            raise ValueError('unverified_engine_or_multiple_configurations')
        import_keys = inspect.signature(import_image_and_mask).parameters
        source_options = {key: deepcopy(value) for key, value in options.items() if key in import_keys}
        inputs = import_image_and_mask(image=deepcopy(image), mask=deepcopy(mask), **source_options)
        if len(inputs) != 1:
            raise ValueError('multiple_input_images')
        retained_image, retained_masks = read_image_and_masks(
            inputs[0], to_numpy=False, pet_suv_conversion=settings[0].post_process.suv_conversion_type)
        if len(retained_masks) != 1:
            raise ValueError('multiple_or_missing_selected_masks')
        source = adapter._frame(retained_image, retained_masks[0].roi)
        out['source'], out['source_record'] = source, frame_record(source)
        out['modality'] = retained_image.modality
        if not np.array_equal(retained_image.get_affine_matrix(), retained_masks[0].roi.get_affine_matrix()):
            raise ValueError('distinct_source_image_and_roi_grids_not_covered')
        declaration = adapter.declare_mirp(source, settings[0], retained_image.modality,
                                           native_spacing=retained_image.image_spacing[::-1])
        out['declarations'] = {'original_feature_input': declaration, 'original_image_export': declaration}
    except (ValueError, TypeError, RuntimeError, KeyError, AttributeError) as error:
        out['refused'] = {'reason_code': DECLARATION_REFUSED, 'exception_type': type(error).__name__}
    return out


def memory_features(operators, source, spec, header=None):
    """Features of one declared grid for the memory estimate (E2P-R06): the candidate grid and the stages from the
    declaration (operators._parse, the first step of analyse()); source voxels and data item size from the NIfTI
    header of the image (from the retained source only when no header is available, as in the worker-level
    self-tests)."""
    import numpy as np
    p = operators._parse(source, deepcopy(spec))
    shape = tuple(int(value) for value in source.data.shape)
    if header is not None:
        dims, bits = [int(value) for value in header['dimensions']], bits_as_read(header)
    else:
        dims, bits = list(shape), int(source.data.dtype.itemsize)*8
    cubic = p['interpolation'] == 'bspline3'
    ns = product(dims)
    npad = product(value+24 for value in dims) if cubic and p['boundary'] == 'nearest' else ns
    return {'source_voxels': ns, 'padded_voxels': npad,
            'candidate_voxels': int(np.prod(p['candidate_shape'], dtype=np.int64)),
            'source_itemsize': bits//8, 'source_bits': bits, 'source_dtype': str(source.data.dtype),
            'from_header': header is not None,
            'source_voxels_equal_retained': ns == int(np.prod(shape, dtype=np.int64)),
            'antialias': p['antialias_sigma'] is not None,
            'antialias_itemsize': int(np.dtype(p['antialias_dtype']).itemsize),
            'mask_antialias': p['mask_antialias_sigma'] is not None and not p['mask_skip'],
            'quantised': p['antialias_sigma'] is not None and p['antialias_quantisation'] is not None,
            'bspline': cubic, 'interpolation': p['interpolation'], 'boundary': p['boundary']}


def bbox_fast(mask):
    """Inclusive bounding box of a boolean XYZ array without listing its voxels, or None if it is empty."""
    import numpy as np
    lower, upper = [], []
    for axis in range(3):
        present = np.flatnonzero(mask.any(axis=tuple(other for other in range(3) if other != axis)))
        if not present.size:
            return None
        lower.append(int(present[0]))
        upper.append(int(present[-1]))
    return [lower, upper]


def abstention_flags(p, source, meta):
    """Source-only conditions under which numerics.verify_native_operation abstains (lines 273-308 and 331-334)."""
    import numpy as np
    exact = (p['interpolation'] == 'nearest' and p['antialias_sigma'] is None
             and (p['mask_skip'] or (p['mask_antialias_sigma'] is None and p['mask_interpolation'] == 'nearest')))
    flags = []
    if not np.array_equal(p['world_map'], np.eye(4)):
        flags.append('world_map_not_identity')
    if p['intensity_gain'] != 1. or p['intensity_offset'] != 0.:
        flags.append('intensity_gain_or_offset_not_unit')
    if not exact:
        if p['output_dtype'] not in ('float32', 'float64'):
            flags.append('weighted_integer_output')
        data = source.data
        if data.dtype.kind == 'f':
            if not bool(np.isfinite(data).all()):
                flags.append('nonfinite_source_values')
            else:
                if max(abs(float(data.max())), abs(float(data.min()))) > 1e100:
                    flags.append('source_magnitude_above_1e100')
                if data.dtype.itemsize >= 8:
                    magnitude = np.abs(data)
                    if bool(np.any((magnitude > 0.) & (magnitude < np.finfo(np.float64).tiny))):
                        flags.append('subnormal_binary64_source_values')
                    del magnitude
    if meta['coord_max'] > p['index_boundary_atol']:
        flags.append('coordinate_radius_exceeds_boundary_band')
    return flags


def grid_summary(operators, source, p, A, F, meta):
    """Counts of one analyse() run (definitions of bounds.summarise, without copying the arrays)."""
    import numpy as np
    count = np.count_nonzero
    nominal, ambiguous_roi, ambiguous_int = A['nominal_roi'], A['amb_roi'], A['amb_int']
    n_nominal, n_roi, n_int = int(count(nominal)), int(count(ambiguous_roi)), int(count(ambiguous_int))
    n_nominal_ambiguous = int(count(nominal & ambiguous_roi))
    lower = nominal & ~ambiguous_roi
    box_lower = bbox_fast(lower)
    del lower
    upper = nominal | ambiguous_roi
    box_upper = bbox_fast(upper)
    del upper
    matrix = np.asarray(p['index_map'])[:3, :3]
    diagonal = bool(count(matrix-np.diag(np.diag(matrix))) == 0)
    planes = [int(count(A[key].any(axis=tuple(other for other in range(3) if other != axis))))
              for axis, key in enumerate(('tie_x', 'tie_y', 'tie_z'))] if diagonal else None
    coverage = operators._coverage(source, p)
    width = float(np.max(F['hi'][ambiguous_int]-F['lo'][ambiguous_int])) if n_int else 0.
    return {'candidate_shape': [int(value) for value in p['candidate_shape']],
            'candidate_voxels': int(np.prod(p['candidate_shape'], dtype=np.int64)),
            'interpolation': p['interpolation'], 'mask_interpolation': p['mask_interpolation'],
            'boundary': p['boundary'], 'output_dtype': p['output_dtype'],
            'antialias': p['antialias_sigma'] is not None, 'mask_skip': bool(p['mask_skip']),
            'ambiguous_roi_voxels': n_roi, 'ambiguous_intensity_voxels': n_int,
            'nominal_roi_voxels': n_nominal, 'L_voxels': n_nominal-n_nominal_ambiguous,
            'U_voxels': n_nominal+n_roi-n_nominal_ambiguous, 'bbox_L': box_lower, 'bbox_U': box_upper,
            'bbox_L_equals_bbox_U': box_lower == box_upper,
            'ambiguous_roi_outside_nominal': n_roi-n_nominal_ambiguous,
            'ambiguous_intensity_on_support_face_or_tie': int(count(ambiguous_int & A['edge'])),
            'ambiguous_intensity_inside_nominal_roi': int(count(ambiguous_int & nominal)),
            'ambiguous_intensity_max_width': width,
            'candidate_voxels_outside_source_support': int(count(A['outside'])),
            'tie_planes': planes,
            'coverage_source_only': {key: coverage[key] for key in (
                'status', 'source_roi_voxels', 'source_roi_outside_candidate_fov',
                'source_roi_definitely_outside_candidate_fov', 'source_roi_centres_near_fov_boundary')},
            'coordinate_radius_max': float(meta['coord_max']), 'index_boundary_atol': float(meta['band']),
            'intensity_atol': float(meta['atol']), 'itk_tail_max': float(meta['tail_max']),
            'abstention_flags': abstention_flags(p, source, meta)}


def tie_rule_record(source, settings, label, declaration, header_spacing, analyse_planes, loaded_ambiguous_roi):
    """E2P-R07 for one PyRadiomics slot (loaded_input grid)."""
    import numpy as np
    from radaccord import pyradiomics as adapter
    spacing = np.linalg.norm(source.affine[:3, :3], axis=0)  # declare_pyradiomics line 62
    index_map = np.asarray(declaration['index_map'], dtype=float)
    shape = [int(value) for value in declaration['candidate_shape']]
    diagonal = bool(np.count_nonzero(index_map[:3, :3]-np.diag(np.diag(index_map[:3, :3]))) == 0)
    resampled = not np.array_equal(np.diag(index_map)[:3], np.ones(3))
    if resampled:
        target = np.asarray(settings['resampledPixelSpacing'], dtype=float)
        target = np.where(target == 0, spacing, target)
        lower, upper = adapter._bbox(source.mask, label)
        target = np.where(upper-lower+1 == 1, spacing, target)
    else:
        target = spacing.copy()
    axes = []
    for axis in range(3):
        record = tie_rule_axis(float(spacing[axis]), float(target[axis]), float(index_map[axis, axis]),
                               float(index_map[axis, 3]), shape[axis])
        header = float(header_spacing[axis])
        record.update(header_spacing=header, header_spacing_equals_declared=header == float(spacing[axis]),
                      tie_planes_analyse=None if analyse_planes is None else analyse_planes[axis])
        if not record['header_spacing_equals_declared']:
            record['tie_planes_rule_header_spacing'] = tie_rule_axis(
                header, float(target[axis]), float(index_map[axis, axis]), float(index_map[axis, 3]),
                shape[axis])['tie_planes_rule']
        axes.append(record)
    rule_ties = any((axis['tie_planes_rule'] or 0) > 0 for axis in axes)
    ambiguous = bool(loaded_ambiguous_roi)
    return {'grid': 'loaded_input', 'diagonal_index_map': diagonal, 'resampled': resampled, 'axes': axes,
            'rule_ties': rule_ties, 'loaded_input_ambiguous_roi': ambiguous, 'agreement': rule_ties == ambiguous,
            'category': tie_category(rule_ties, ambiguous),
            'tie_planes_equal_analyse': analyse_planes is not None and all(
                axis['tie_planes_rule'] == axis['tie_planes_analyse'] for axis in axes),
            'ratio_equals_declared_scale': all(axis['ratio_equals_declared_scale'] for axis in axes)}


def predict_declared(engine, declared, header, bounds, cap_mib=MEMORY_CAP_MIB, hooks=None, source_header=None):
    """Prediction for one slot from its retained source and declarations (steps 2-3 of Section 7.1). source_header:
    the NIfTI header records of image and mask (memory estimate from the header, E2P-R06)."""
    from radaccord import numerics, operators
    from radaccord.evidence import config_digest
    hooks = hooks or {}
    source = declared['source']
    image_header = (source_header or {}).get('image')
    prediction = {'engine': engine, 'roi_label': declared['label'], 'source': declared['source_record'],
                  'header': header, 'declaration_status': 'derived', 'refusal': None, 'grids': [],
                  'checkpoints': [], 'pair_state': None, 'tie_rule': None}
    if declared['declarations'] is None:
        prediction.update(declaration_status='refused_by_adapter', refusal=declared['refused'],
                          checkpoints=refused_checkpoints(engine, declared['refused']['reason_code']),
                          pair_state='unavailable')
        return {'completed': True, 'prediction': prediction, 'memory': None, 'memo': [],
                'private_declarations': None}
    grids, declaration_grid = [], {}
    for _, key in CHECKPOINTS[engine]:
        spec = declared['declarations'][key]
        digest = config_digest(spec)
        found = next((position for position, grid in enumerate(grids) if grid['declaration_sha256'] == digest), None)
        if found is None:
            grids.append({'declaration_sha256': digest, 'spec': spec, 'declarations': [key]})
            found = len(grids)-1
        elif key not in grids[found]['declarations']:
            grids[found]['declarations'].append(key)
        declaration_grid[key] = found
    features = []
    for position, grid in enumerate(grids):
        try:
            # operators._parse is the first step of analyse(); a declaration it refuses fails like analyse() itself.
            features.append(memory_features(operators, source, grid['spec'], image_header))
        except Exception as error:  # noqa: BLE001
            traceback.print_exc()
            raise AnalyseFailure(position, type(error).__name__) from error
    estimate_cap = int(hooks.get('estimate_cap_mib', cap_mib))
    memory = memory_estimate(engine, features, estimate_cap)
    # Descriptive only: the decision above uses the header and the declarations, not the working set.
    memory['working_set_before_bytes'], memory['peak_working_set_before_bytes'] = working_set()
    private = {key: declared['declarations'][key] for key in declared['declarations']}
    if not memory['attempted']:
        return {'completed': False, 'final_state_hint': 'not_attempted', 'reason_code': 'predicted_to_exceed_host_memory',
                'reason': MEMORY_REASON, 'memory': memory, 'prediction': None, 'memo': [],
                'private_declarations': private}
    summaries, memo_records = [], []
    for position, grid in enumerate(grids):
        started = time.perf_counter()
        try:
            p, A, F, meta, memo = analyse_with_memo(bounds, operators, numerics, source, deepcopy(grid['spec']),
                                                    position, hooks)
        except MemoVerificationFailure as error:
            raise MemoVerificationFailure(position, memo_records+list(error.args[1])) from None
        memo_records.append(memo)
        summary = grid_summary(operators, source, p, A, F, meta)
        del p, A, F, meta
        gc.collect()
        summary.update(grid=position, declarations=grid['declarations'], declaration_sha256=grid['declaration_sha256'],
                       analyse_seconds=time.perf_counter()-started, working_set_after_bytes=working_set()[0],
                       memo={key: memo[key] for key in ('memo_calls', 'memo_hits', 'memo_entries', 'memo_verified')})
        summaries.append(summary)
    checkpoints = checkpoint_predictions(engine, summaries, declaration_grid)
    for checkpoint in checkpoints:
        # The declaration (path-free numbers) lets the analysis rebuild the grid without the observed report.
        checkpoint['declaration'] = plain(deepcopy(declared['declarations'][checkpoint['declaration_key']]))
    prediction.update(grids=summaries, checkpoints=checkpoints,
                      pair_state=pair_state([checkpoint['predicted_state'] for checkpoint in checkpoints]))
    if engine == 'pyradiomics':
        loaded = summaries[declaration_grid['loaded_input']]
        prediction['tie_rule'] = tie_rule_record(source, declared['settings'], declared['label'],
                                                 declared['declarations']['loaded_input'], header['spacing'],
                                                 loaded['tie_planes'], loaded['ambiguous_roi_voxels'])
    memory['observed_peak_working_set_bytes'] = working_set()[1]
    return {'completed': True, 'prediction': prediction, 'memory': memory, 'memo': memo_records,
            'private_declarations': private}


def read_source_headers(locations):
    """The NIfTI header records of the image and the mask of one input, read before anything is decoded (E2P-R04);
    a header that cannot be read is recorded with its exception type."""
    headers, errors = {}, {}
    for key in ('image', 'mask'):
        try:
            headers[key] = nifti_header(locations[key])
        except Exception as error:  # noqa: BLE001
            headers[key], errors[key] = None, type(error).__name__
    if errors:
        headers['errors'] = errors
    return headers


def predict_item(work_plan, item, harness, bounds, hooks=None, record=None):
    """Load the slot's plan and input exactly as the harness does, build the source and declarations, predict.
    record: the worker record, which receives the header data types before the input is decoded."""
    started = time.perf_counter()
    plan_bytes = Path(item['plan_path']).read_bytes()
    if sha256_bytes(plan_bytes) != item['plan_sha256']:
        raise GateFailure('plan_sha256_differs')
    plan = harness.validate_plan(json.loads(plan_bytes.decode('utf-8')))
    slots = harness.planned_slots(plan, item['engine'])
    if not 0 <= item['slot'] < len(slots) or canonical(slots[item['slot']]) != canonical(item['slot_descriptor']):
        raise GateFailure('slot_differs_from_work_plan')
    settings = (plan.get('revision') or {}).get('run_settings') or {}
    if settings.get('roi_label') != item['roi_label'] or settings.get('engine') != item['engine'] or \
            settings.get('environment') != item['environment'] or \
            settings.get('timeout_seconds_per_pair') != item['timeout_seconds'] or \
            plan.get('timeout_seconds_per_pair') != item['timeout_seconds']:
        raise GateFailure('run_settings_differ_from_work_plan')
    manifest = Path(item['manifest_path'])
    manifest_bytes = manifest.read_bytes()
    if sha256_bytes(manifest_bytes) != item['manifest_sha256']:
        raise GateFailure('input_manifest_sha256_differs')
    slot = slots[item['slot']]
    plan_input = next(value for value in plan['inputs'] if value['id'] == slot['input_id'])
    workflow = next(value for value in plan['workflows'] if value['id'] == slot['workflow'])
    config = deepcopy(workflow['configs'][item['engine']])
    label = item['roi_label']
    locations = json.loads(manifest_bytes.decode('utf-8')).get(plan_input['id'])
    if not isinstance(locations, dict) or not {'image', 'mask'} <= set(locations):
        raise GateFailure('input_not_in_manifest')
    source_header = read_source_headers(locations)
    if record is not None:
        record['source_header'] = source_header
    try:
        pair = harness.load_pair(plan_input, manifest)
    except KeyError as error:
        raise GateFailure('input_not_in_manifest', type(error).__name__) from error
    except ValueError as error:
        raise GateFailure('input_hash_differs', type(error).__name__) from error
    except Exception as error:  # noqa: BLE001
        raise GateFailure('input_read_failed', type(error).__name__) from error
    loaded = time.perf_counter()
    header = {'spacing': [float(value) for value in pair[0].GetSpacing()], 'size': [int(value) for value in pair[0].GetSize()],
              'image_pixel_type': pair[0].GetPixelIDTypeAsString(), 'mask_pixel_type': pair[1].GetPixelIDTypeAsString()}
    if item['engine'] == 'pyradiomics':
        declared = pyradiomics_declarations(pair, config, label)
    else:
        declared = mirp_declarations(pair, plan_input['modality'], plan_input['id'], config, label, harness)
    del pair
    gc.collect()
    declared_at = time.perf_counter()
    result = predict_declared(item['engine'], declared, header, bounds, item['memory_cap_mib'], hooks, source_header)
    result['timing'] = {'load_seconds': loaded-started, 'source_and_declaration_seconds': declared_at-loaded,
                        'prediction_seconds': time.perf_counter()-declared_at}
    result['private'] = {'image': locations['image'], 'mask': locations['mask'], 'manifest': str(manifest),
                         'plan': item['plan_path'], 'declarations': result.pop('private_declarations', None)}
    return result


def worker_main(args):
    record = {'schema': SCHEMA_RECORD, 'item': args.item, 'completed': False, 'worker_started_utc': now()}
    harness = None
    try:
        if interpreter_gate():
            raise GateFailure('interpreter_gate')
        data = Path(args.work_plan).read_bytes()
        if sha256_bytes(data) != args.work_plan_sha256:
            raise GateFailure('work_plan_sha256_differs')
        work_plan = json.loads(data.decode('utf-8'))
        item = next((value for value in work_plan.get('items', []) if value.get('item') == args.item), None)
        if item is None:
            raise GateFailure('item_not_in_work_plan')
        record.update({key: item[key] for key in ('index', 'plan_set', 'plan_id', 'slot', 'engine', 'environment',
                                                  'input_id', 'workflow')})
        record['mode'] = work_plan.get('mode')
        hooks = selftest_hooks(work_plan, item, args.work_plan)
        if hooks.get('crash_before_record'):
            os._exit(3)
        try:
            harness, bounds = import_worker_modules()
        except Exception as error:  # noqa: BLE001  (a file caught mid-edit still leaves a failure record)
            traceback.print_exc()
            record['import_failure'] = type(error).__name__
            raise GateFailure('worker_code_import_failed', type(error).__name__) from error
        record['code_gate'] = code_gate(work_plan)
        if not record['code_gate']['passed']:
            raise GateFailure('worker_code_differs:'+','.join(record['code_gate']['differs'] or ['unbound']))
        try:
            record['gates'] = worker_gates(work_plan, item, harness, bounds)
            record['libraries'] = library_versions(item['engine'])
        except Exception as error:  # noqa: BLE001
            traceback.print_exc()
            raise GateFailure('worker_gate_error', type(error).__name__) from error
        if not record['gates']['passed']:
            raise GateFailure('worker_gate_failed')
        if hooks.get('force_gate_failure') in SYSTEMIC_GATE_FAILURES:
            # Self-test only: a gate that does not depend on the source fails in this worker.
            raise GateFailure(hooks['force_gate_failure'], 'selftest')
        if hooks.get('sleep_seconds'):
            time.sleep(float(hooks['sleep_seconds']))
        record.update(predict_item(work_plan, item, harness, bounds, hooks, record))
    except NotConstructible as error:
        record.update(reason_code=error.args[0], final_state_hint='not_constructible',
                      exception_type=error.args[1] if len(error.args) > 1 else None)
    except AnalyseFailure as error:
        record.update(reason_code='analyse_raised', exception_type=error.args[1],
                      analyse_failure={'grid': error.args[0], 'exception_type': error.args[1]})
    except MemoVerificationFailure as error:
        record.update(reason_code=MEMO_FAILED, memo=list(error.args[1]), memo_failure={'grid': error.args[0]})
    except GateFailure as error:
        record.update(reason_code=error.args[0], exception_type=error.args[1] if len(error.args) > 1 else None)
    except Exception as error:  # noqa: BLE001
        traceback.print_exc()
        record.update(reason_code='worker_failed', exception_type=type(error).__name__)
    record['worker_finished_utc'] = now()
    if harness is not None:
        try:
            record['pair_peak_memory_after'] = harness.peak_memory()
        except Exception:  # noqa: BLE001
            pass
    write_record(args.result, record)
    return 0


# ---------------------------------------------------------------------------------------------
# Launcher
# ---------------------------------------------------------------------------------------------

def attempt_numbers(base):
    numbers = []
    if Path(base).is_dir():
        for path in Path(base).iterdir():
            match = ATTEMPT_FOLDER.fullmatch(path.name)
            if match and path.is_dir():
                numbers.append(int(match.group(1)))
    return sorted(numbers)


def read_journal(path):
    entries = []
    if Path(path).is_file():
        for line in Path(path).read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue
    return entries


def journal_counts(entries):
    counts = {}
    for entry in entries:
        counts[entry.get('final_state')] = counts.get(entry.get('final_state'), 0)+1
    return counts


def attempt_summary(folder):
    """State of an earlier attempt: its run record (and its SHA-256), work plan and journal (SHA-256 values and
    final-state counts)."""
    folder = Path(folder)
    run_path, plan_path, journal_path = folder/'run_record.json', folder/'work_plan.json', folder/'journal.jsonl'
    run, run_sha = read_document(run_path) if run_path.is_file() else (None, None)
    return {'attempt': int(ATTEMPT_FOLDER.fullmatch(folder.name).group(1)), 'run_record': run,
            'run_record_sha256': run_sha,
            'work_plan_sha256': sha256_file(plan_path) if plan_path.is_file() else None,
            'journal_sha256': sha256_file(journal_path) if journal_path.is_file() else None,
            'final_state_counts_in_journal': journal_counts(read_journal(journal_path))}


def close_out(folder, by_attempt):
    """An attempt that ended without a run record (host restart, power loss) is closed as interrupted from its
    journal; nothing is resumed."""
    summary = attempt_summary(folder)
    record = {'schema': SCHEMA_RUN, 'protocol_id': PROTOCOL_ID, 'label': LABEL, 'attempt': summary['attempt'],
              'status': 'interrupted', 'closed_out_utc': now(), 'closed_out_before_attempt': by_attempt,
              'interruption': 'launcher ended without its run record', 'work_plan_sha256': summary['work_plan_sha256'],
              'journal_sha256': summary['journal_sha256'],
              'final_state_counts_in_journal': summary['final_state_counts_in_journal']}
    write_new(Path(folder)/'run_record.json', json.dumps(record, indent=1, sort_keys=True)+'\n')
    return record


def attempt_plan(base, work_plan, technical_retry):
    """Section 1.5 item 2: (number of the new attempt, summaries of the earlier attempts). The first attempt needs no
    earlier one; a technical retry needs an infrastructure reason, earlier attempts that were all interrupted, and a
    work plan identical to the first attempt's (time, attempt number and commit aside; the start order included). An
    attempt whose assembly failed is rebuilt with --reassemble, never retried. Every check is read-only; only then is
    an earlier attempt without run record closed out as interrupted. Refuses with E2PError."""
    base = Path(base)
    existing = attempt_numbers(base)
    if not existing:
        require(technical_retry is None, 'There is no earlier E2-P attempt to retry.')
        return 1, []
    require(technical_retry is not None, 'An E2-P attempt exists; a technical retry (--technical-retry) follows an '
                                         'interrupted attempt.')
    require(RETRY_REASON.fullmatch(technical_retry) is not None,
            'Give the infrastructure failure as a reason code ([a-z][a-z0-9_]{0,39}).')
    number = max(existing)+1
    first = base/f'attempt_{existing[0]}'/'work_plan.json'
    require(first.is_file(), 'The first E2-P attempt has no work plan.')
    require(canonical(work_plan_identity(read_document(first)[0])) == canonical(work_plan_identity(plain(work_plan))),
            'The work plan differs from the first attempt; a technical retry needs identical inputs, code and '
            'configuration.')
    summaries = [attempt_summary(base/f'attempt_{value}') for value in existing]
    for summary in summaries:
        status = (summary['run_record'] or {}).get('status')
        require(status != 'assembly_failed', f"attempt_{summary['attempt']} ended with assembly_failed; rebuild "
                                             f"predictions.json with --reassemble {summary['attempt']}, not with a "
                                             'technical retry.')
        require(summary['run_record'] is None or status == 'interrupted',
                f"attempt_{summary['attempt']} was not interrupted; there is nothing to retry.")
    earlier = []
    for summary in summaries:
        folder = base/f"attempt_{summary['attempt']}"
        if summary['run_record'] is None:
            close_out(folder, number)
            summary = attempt_summary(folder)
        earlier.append(summary)
    return number, earlier


def verified_record(folder, item, entry, label):
    """The worker record of one journal entry, its bytes checked against the SHA-256 the journal recorded; None if the
    journal recorded none. Refuses with E2PError."""
    if entry.get('record_sha256') is None:
        return None
    path = Path(folder)/'records'/f"{item['index']:05d}.json"
    require(path.is_file(), f"{label}: the worker record of {item['item']} is missing.")
    data = path.read_bytes()
    require(sha256_bytes(data) == entry['record_sha256'],
            f"{label}: the worker record of {item['item']} differs from the SHA-256 in the journal.")
    try:
        record = json.loads(data.decode('utf-8'))
    except ValueError:
        raise E2PError(f"{label}: the worker record of {item['item']} is not valid JSON.") from None
    require(isinstance(record, dict) and record.get('item') == item['item'],
            f"{label}: the worker record of {item['item']} names another item.")
    return record


def journal_entries(folder, items, label, number=None):
    """{item: final journal entry} of one attempt folder; refuses an unknown item, an item listed twice, another index
    or an unknown final state."""
    out = {}
    for entry in read_journal(Path(folder)/'journal.jsonl'):
        name = entry.get('item')
        require(name in items and name not in out, f'{label}: its journal lists an unknown item or an item twice.')
        require(entry.get('final_state') in FINAL_STATES, f'{label}: {name} has an unknown final state in its journal.')
        require(entry.get('index') == items[name]['index'], f'{label}: {name} has another index in its journal.')
        out[name] = entry if number is None else dict(entry, attempt=number)
    return out


def retry_selection(base, earlier, work_plan):
    """E2P-R08: (names of the items a technical retry runs, in the start order of the work plan; {item: {'attempt',
    'entry', 'record'}} of the items it carries). An item keeps the final entry of the earliest earlier attempt whose
    journal gives it a final record (a final state other than unstarted and started_without_record), with its worker
    record verified against the SHA-256 in that journal; every other item (missing from every journal, unstarted,
    started_without_record) runs again. Refuses with E2PError."""
    base = Path(base)
    items = {item['item']: item for item in work_plan['items']}
    carried = {}
    for summary in sorted(earlier, key=lambda value: value['attempt']):
        number = summary['attempt']
        folder, label = base/f'attempt_{number}', f'attempt_{number}'
        for name, entry in journal_entries(folder, items, label, number).items():
            if entry['final_state'] in RETRYABLE_STATES or name in carried:
                continue
            record = verified_record(folder, items[name], entry, label)
            require(entry['final_state'] != 'completed' or record is not None,
                    f'{label}: {name} is completed without a worker record.')
            carried[name] = {'attempt': number, 'entry': entry, 'record': record}
    order = (work_plan.get('execution') or {}).get('start_order') or start_order(work_plan['items'])
    return [name for name in order if name not in carried], carried


def skeleton_check(work_plan, preflight_public, extras=None):
    """E2P-R09: predictions.json assembled with every slot unstarted must pass the public-text check before the first
    worker starts; refuses with E2PError (nothing has been created then)."""
    attempt = work_plan.get('attempt')
    ledger = [{'item': item['item'], 'index': item['index'], 'attempt': attempt, 'final_state': 'unstarted',
               'reason_code': 'launcher_interrupted', 'record_sha256': None} for item in work_plan['items']]
    try:
        public_text(assemble_predictions(work_plan, '0'*64, {'ledger': ledger, 'records': {}},
                                         {'attempt': attempt, 'skeleton': True}, preflight_public,
                                         [{'attempt': attempt, 'status': 'skeleton'}], extras))
    except E2PError as error:
        raise E2PError(f'The predictions.json skeleton fails before any worker starts: {error}') from None
    except Exception as error:  # noqa: BLE001
        traceback.print_exc()
        raise E2PError(f'The predictions.json skeleton cannot be assembled ({type(error).__name__}); no worker was '
                       'started.') from None


def earlier_attempt_entry(summary, used):
    run = summary['run_record'] or {}
    counts = summary['final_state_counts_in_journal']
    return {'attempt': summary['attempt'], 'status': run.get('status'), 'run_record_sha256': summary['run_record_sha256'],
            'items_run': sum(counts.values())-counts.get('unstarted', 0), 'items_used': used.get(summary['attempt'], 0),
            'work_plan_sha256': summary['work_plan_sha256'], 'journal_sha256': summary['journal_sha256'],
            'final_state_counts_in_journal': counts, 'technical_retry': (run.get('run') or {}).get('technical_retry')}


def execute_attempt(work_plan, base, attempt, interpreters, harness, *, max_workers, preflight_public, earlier,
                    technical_retry, public_path, log=print, power_state=None, extras=None, host_listing=None):
    """One attempt: the retry selection (a technical retry) and the skeleton check, before anything is created; then
    the work plan, the items to run, predictions.json from the union of this attempt's final entries and the carried
    entries (only if the attempt was not interrupted) and the run record. If the assembly fails after the workers,
    the run record says assembly_failed and keeps what --reassemble needs. Returns (exit code, run record)."""
    base = Path(base)
    folder = base/f'attempt_{attempt}'
    require(not folder.exists(), f'The attempt folder attempt_{attempt} already exists.')
    require(not Path(public_path).exists(), 'predictions.json already exists; it is written once.')
    work_plan = dict(work_plan, attempt=attempt)
    to_run, carried = retry_selection(base, earlier, work_plan) if earlier else (None, {})
    skeleton_check(work_plan, preflight_public, extras)
    folders = {'records': folder/'records', 'logs': folder/'logs', 'run_cwd': folder/'run_cwd',
               'journal': folder/'journal.jsonl', 'starts': folder/'attempt_starts.jsonl'}
    for key in ('records', 'logs', 'run_cwd'):
        folders[key].mkdir(parents=True, exist_ok=False)
    work_plan_path = folder/'work_plan.json'
    work_plan_sha256 = write_new(work_plan_path, json.dumps(plain(work_plan), indent=1, sort_keys=True)+'\n')
    started = now()
    write_new(folder/'run_metadata.json', json.dumps(plain({
        'schema': SCHEMA_RUN, 'protocol_id': PROTOCOL_ID, 'attempt': attempt, 'started_utc': started,
        'work_plan_sha256': work_plan_sha256, 'interpreters': {key: str(value) for key, value in interpreters.items()},
        'controller': {'executable': sys.executable, 'python': platform.python_version()},
        'max_workers': max_workers, 'technical_retry': technical_retry, 'preflight': preflight_public,
        'items_to_run': len(work_plan['items']) if to_run is None else len(to_run),
        'items_carried': {name: {'attempt': value['attempt'], 'record_sha256': value['entry'].get('record_sha256')}
                          for name, value in sorted(carried.items())},
        'launch_gates': (extras or {}).get('launch_gates')}), indent=1, sort_keys=True)+'\n')
    awake = hold_awake()
    try:
        result = run_items(work_plan, work_plan_path, work_plan_sha256, folders, interpreters, harness,
                           max_workers=max_workers, power_state=power_state, log=log, run_names=to_run,
                           host_listing=host_listing, attempt=attempt)
    finally:
        release_awake()
    stray = sorted(path.relative_to(folders['run_cwd']).as_posix() for path in folders['run_cwd'].rglob('*'))
    windows = [entry.get('window') or {} for entry in result['ledger']]
    run_info = {'attempt': attempt, 'started_utc': started, 'finished_utc': now(), 'technical_retry': technical_retry,
                'controller_python': platform.python_version(), 'max_workers': max_workers,
                'interrupted': result['interrupted'], 'launch_stop': result['stop'], 'job_object': result['job'],
                'host_kept_awake': bool(awake.get('held')), 'stray_files_in_worker_folder': len(stray),
                'journal_write_failures': result['journal_write_failures'],
                'items_run': len(result['items_run']), 'items_carried': len(carried),
                'host_processes': result['host_processes'],
                'workers_with_ac_line_not_online': sum(bool(power_compromised(window)) for window in windows if window)}
    finals = {entry['item']: entry for entry in result['ledger']}
    finals.update({name: value['entry'] for name, value in carried.items()})
    ledger = [finals[item['item']] for item in work_plan['items'] if item['item'] in finals]
    records = dict(result['records'])
    records.update({name: value['record'] for name, value in carried.items() if value['record'] is not None})
    record = {'schema': SCHEMA_RUN, 'protocol_id': PROTOCOL_ID, 'label': LABEL, 'attempt': attempt,
              'work_plan_sha256': work_plan_sha256, 'run': run_info, 'final_state_counts': journal_counts(ledger),
              'final_state_counts_in_journal': journal_counts(result['ledger']), 'stray_files_in_worker_folder': stray,
              'items_run': result['items_run'], 'protocol_files': (extras or {}).get('protocol_files'),
              'selftest': (extras or {}).get('selftest'), 'launch_gates': (extras or {}).get('launch_gates'),
              'ledger': [{**entry, 'record_file': f"attempt_{entry.get('attempt') or attempt}/records/{entry['index']:05d}.json",
                          'log_file': f"attempt_{entry.get('attempt') or attempt}/logs/{entry['index']:05d}.log"}
                         for entry in ledger]}
    if result['interrupted']:
        record.update(status='interrupted', predictions_written=False,
                      journal_sha256=sha256_file(folders['journal']) if folders['journal'].is_file() else None)
        write_new(folder/'run_record.json', json.dumps(plain(record), indent=1, sort_keys=True)+'\n')
        return 3, record
    journal_sha256 = sha256_file(folders['journal'])
    used = {}
    for entry in ledger:
        used[entry.get('attempt')] = used.get(entry.get('attempt'), 0)+1
    attempts = [earlier_attempt_entry(summary, used) for summary in earlier]
    attempts.append({'attempt': attempt, 'status': 'completed', 'run_record_sha256': None,
                     'items_run': len(result['items_run']), 'items_used': used.get(attempt, 0),
                     'work_plan_sha256': work_plan_sha256, 'journal_sha256': journal_sha256,
                     'final_state_counts_in_journal': journal_counts(result['ledger']),
                     'technical_retry': technical_retry,
                     'note': 'the run record of this attempt is written after predictions.json'})
    record.update(journal_sha256=journal_sha256, assembly_inputs=plain({
        'run_info': run_info, 'attempts': attempts, 'preflight_public': preflight_public, 'extras': extras,
        'carried': {name: {'attempt': value['attempt'], 'index': value['entry']['index'],
                           'record_sha256': value['entry'].get('record_sha256')}
                    for name, value in sorted(carried.items())}}))
    try:
        predictions = assemble_predictions(work_plan, work_plan_sha256, {'ledger': ledger, 'records': records}, run_info,
                                           preflight_public, attempts, extras)
        digest = write_new(public_path, public_text(predictions))
    except Exception as error:  # noqa: BLE001  (the workers' records stay; --reassemble rebuilds predictions.json)
        traceback.print_exc()
        record.update(status='assembly_failed', predictions_written=False, assembly_error_type=type(error).__name__)
        write_new(folder/'run_record.json', json.dumps(plain(record), indent=1, sort_keys=True)+'\n')
        log(json.dumps({'assembly_failed': type(error).__name__, 'attempt': attempt,
                        'next': f'--reassemble {attempt}'}))
        return 3, record
    record.update(status='completed', predictions_written=True, predictions_sha256=digest)
    write_new(folder/'run_record.json', json.dumps(plain(record), indent=1, sort_keys=True)+'\n')
    return 0, record


def reassemble(base, attempt, public_path, code=None, e2_freeze=None):
    """--reassemble N (E2P-R09): predictions.json from attempt N, whose assembly failed, built from its work plan, its
    journal and worker records (SHA-256 values checked against its run record and journal) and the carried entries
    of earlier attempts (checked against their journals); no worker starts. Writes predictions.json once and
    attempt_N/reassembly_record.json. Returns (exit code, reassembly record); refuses with E2PError."""
    base = Path(base)
    folder, label = base/f'attempt_{attempt}', f'attempt_{attempt}'
    run_path = folder/'run_record.json'
    require(run_path.is_file(), f'{label} has no run record; there is nothing to reassemble.')
    run, run_sha256 = read_document(run_path)
    require(run.get('status') == 'assembly_failed' or (run.get('status') == 'completed' and
                                                        run.get('predictions_written') is False),
            f'{label} did not end with assembly_failed; there is nothing to reassemble.')
    require(not Path(public_path).exists(), 'predictions.json already exists; it is written once.')
    require(not (folder/'reassembly_record.json').exists(), f'{label} has already been reassembled.')
    work_plan, work_plan_sha256 = read_document(folder/'work_plan.json')
    require(work_plan_sha256 == run.get('work_plan_sha256'), f'{label}: the work plan differs from its run record.')
    journal_sha256 = sha256_file(folder/'journal.jsonl') if (folder/'journal.jsonl').is_file() else None
    require(journal_sha256 is not None and journal_sha256 == run.get('journal_sha256'),
            f'{label}: the journal differs from its run record.')
    inputs = run.get('assembly_inputs')
    require(isinstance(inputs, dict), f'{label}: the run record keeps no assembly inputs.')
    items = {item['item']: item for item in work_plan['items']}
    finals, records = {}, {}
    for name, entry in journal_entries(folder, items, label).items():
        require(entry.get('attempt') == attempt, f'{label}: {name} names another attempt in its journal.')
        require(entry['final_state'] not in RETRYABLE_STATES, f'{label}: {name} has no final record.')
        finals[name] = entry
        record = verified_record(folder, items[name], entry, label)
        require(entry['final_state'] != 'completed' or record is not None, f'{label}: {name} is completed without a '
                                                                           'worker record.')
        if record is not None:
            records[name] = record
    carried = inputs.get('carried') or {}
    for name, value in sorted(carried.items()):
        require(name in items and name not in finals, f'{label}: a carried item is unknown or also run in {label}.')
        number = value.get('attempt')
        require(isinstance(number, int) and 0 < number < attempt, f'{label}: {name} is carried from another attempt.')
        earlier_label = f'attempt_{number}'
        entry = journal_entries(base/earlier_label, items, earlier_label, number).get(name)
        require(entry is not None and entry['final_state'] not in RETRYABLE_STATES and
                entry.get('record_sha256') == value.get('record_sha256'),
                f'{label}: the carried entry of {name} differs from the journal of {earlier_label}.')
        finals[name] = entry
        record = verified_record(base/earlier_label, items[name], entry, earlier_label)
        if record is not None:
            records[name] = record
    require(set(finals) == set(items), f'{label}: its journal and the carried entries do not give every item exactly '
                                       'one final entry.')
    ledger = [finals[item['item']] for item in work_plan['items']]
    predictions = assemble_predictions(work_plan, work_plan_sha256, {'ledger': ledger, 'records': records},
                                       inputs.get('run_info'), inputs.get('preflight_public'), inputs.get('attempts'),
                                       inputs.get('extras'), reassembled=True)
    digest = write_new(public_path, public_text(predictions))
    reassembly = {'schema': SCHEMA_REASSEMBLY, 'protocol_id': PROTOCOL_ID, 'label': LABEL, 'attempt': attempt,
                  'reassembled_utc': now(), 'run_record_sha256': run_sha256, 'work_plan_sha256': work_plan_sha256,
                  'journal_sha256': journal_sha256, 'assembly_error_type_of_attempt': run.get('assembly_error_type'),
                  'items': len(items), 'items_carried': len(carried), 'worker_records_verified': len(records),
                  'predictions_sha256': digest, 'code': code, 'e2_freeze': e2_freeze,
                  'note': 'no worker was started; predictions.json was assembled from the verified records'}
    write_new(folder/'reassembly_record.json', json.dumps(plain(reassembly), indent=1, sort_keys=True)+'\n')
    return 0, reassembly


# ---------------------------------------------------------------------------------------------
# Launch gates (E2P-R10)
# ---------------------------------------------------------------------------------------------

def git_output(clone, *arguments):
    """Standard output (bytes) of one read-only git call in clone (GIT_OPTIONAL_LOCKS=0, no prompt, no PYTHON*
    variable, never a fetch); None if git fails."""
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment.update(GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    try:
        process = subprocess.run(['git', '-C', str(clone), *arguments], capture_output=True, env=environment,
                                 timeout=120, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return process.stdout if process.returncode == 0 else None


def head_file(clone, relative, git=None):
    """The HEAD blob of a repository file and whether the working file equals it byte for byte."""
    git = git or git_output
    listing = [value for value in (git(clone, 'ls-tree', '-z', 'HEAD', '--', relative) or b'').split(b'\0') if value]
    blob = None
    if len(listing) == 1:
        meta, _, name = listing[0].partition(b'\t')
        fields = meta.split()
        if name == relative.encode('utf-8') and len(fields) == 3 and fields[1] == b'blob':
            blob = git(clone, 'cat-file', 'blob', fields[2].decode('ascii', 'replace'))
    try:
        working = (Path(clone)/relative).read_bytes()
    except OSError:
        working = None
    return {'blob': blob, 'head_sha256': None if blob is None else sha256_bytes(blob),
            'working_sha256': None if working is None else sha256_bytes(working),
            'working_equals_head': blob is not None and working == blob}


def gate_call(name, function, *arguments, **keywords):
    """(record, refusals) of one gate; a gate that raises refuses with its exception type (no exception text, which
    may hold private paths)."""
    try:
        return function(*arguments, **keywords)
    except Exception as error:  # noqa: BLE001
        traceback.print_exc()
        return {'passed': False, 'error_type': type(error).__name__}, [f'{name}: the gate could not be evaluated '
                                                                         f'({type(error).__name__})']


def cited_record(value):
    return {key: value.get(key) for key in ('id', 'heading', 'utc', 'entry_sha256', 'file_sha256')} \
        if isinstance(value, dict) else value


def analysis_cutoff(freeze):
    """The analysis cut-off of the revision freeze record (Section 4) as an aware UTC time."""
    value = ((freeze or {}).get('analysis_cutoff') or {}).get('utc')
    require(isinstance(value, str), 'The revision freeze record gives no analysis cut-off.')
    try:
        return datetime.strptime(value, '%Y-%m-%d %H:%M UTC').replace(tzinfo=timezone.utc)
    except ValueError:
        raise E2PError('The analysis cut-off of the revision freeze record cannot be read.') from None


def cutoff_gate(freeze, clock=None):
    """E2P-R10: a first attempt and a technical retry alike start before the analysis cut-off."""
    moment = (clock or (lambda: datetime.now(timezone.utc)))()
    cutoff = analysis_cutoff(freeze)
    record = {'cutoff_utc': cutoff.isoformat(), 'checked_utc': moment.isoformat(), 'passed': moment < cutoff}
    return record, [] if record['passed'] else [f'the analysis cut-off ({cutoff.isoformat()}) has passed; E2-P is not '
                                                'launched (Section 4)']


def host_process_gate(e2_plans, listing=None, own_pid=None):
    """E2P-R10: no other revision launcher, harness or worker on the host (e2_plans.other_revision_processes; a
    process whose command line cannot be read counts as one; an unavailable listing refuses)."""
    found = e2_plans.other_revision_processes(listing=listing, own_pid=own_pid)
    if found is None:
        return {'listing_available': False, 'count': None, 'processes': [], 'passed': False}, [
            'the host process listing is unavailable, so it cannot be shown that no other revision launcher, harness or '
            'worker runs']
    processes = [{'pid': value.get('pid'), 'name': process_name(value.get('name') or value.get('script')),
                  'reason': value.get('reason')} for value in found]
    record = {'listing_available': True, 'count': len(processes), 'processes': processes, 'passed': not processes}
    return record, [] if not processes else [
        f'{len(processes)} other revision process(es) run on the host ('
        + ', '.join(f"{value['name']} (pid {value['pid']})" for value in processes)
        + '); E2-P starts only when no other revision launcher, harness or worker runs']


def protocol_files_gate(e2_plans, clone, git=None):
    """E2P-R10 items 1 and 2, on the HEAD blobs (working files equal to HEAD): DEVIATIONS.md holds a single entry with
    the readings SHA-256 and every reading line verbatim (e2_plans.amendment_recorded); CLARIFICATIONS.md records that
    SHA-256 in its section E2_SECTION_HEADING (e2_plans.clarification_section); both files pushed (e2_plans.pushed).
    Returns (path-free record, refusals)."""
    git = git or git_output
    digest = readings_sha256()
    record, refusals, texts = {'readings_sha256': digest}, [], {}
    for key, relative in (('deviations', DEVIATIONS), ('clarifications', CLARIFICATIONS)):
        state = head_file(clone, relative, git)
        record.update({f'{key}_file': relative, f'{key}_sha256': state['head_sha256'],
                       f'{key}_working_sha256': state['working_sha256'],
                       f'{key}_working_equals_head': state['working_equals_head']})
        texts[key] = None
        if state['blob'] is None:
            refusals.append(f'{relative} is not committed at HEAD')
            continue
        if not state['working_equals_head']:
            refusals.append(f'{relative}: the working file differs from HEAD; commit it first')
        try:
            texts[key] = state['blob'].decode('utf-8')
        except UnicodeDecodeError:
            refusals.append(f'{relative} is not UTF-8')
    entry = e2_plans.amendment_recorded(texts['deviations'], E2P_READINGS, digest) if texts['deviations'] else None
    record['readings_entry'] = entry
    if entry is None:
        refusals.append(f'the committed DEVIATIONS.md holds no single entry with the E2-P readings SHA-256 {digest} and '
                        'every reading line verbatim; print it with --print-amendment, append it, commit and push it')
    section = e2_plans.clarification_section(texts['clarifications']) if texts['clarifications'] else None
    record['clarification_section_found'] = section is not None
    record['clarification_records_readings_sha256'] = bool(section) and digest in section
    if not record['clarification_records_readings_sha256']:
        refusals.append(f"the committed CLARIFICATIONS.md does not record the readings SHA-256 in its section "
                        f"'{E2_SECTION_HEADING[len('## '):]}'; print the block with --print-clarification, add it, "
                        'commit and push it')
    record['pushed'] = {key: bool(e2_plans.pushed(clone, relative))
                        for key, relative in (('deviations', DEVIATIONS), ('clarifications', CLARIFICATIONS))}
    refusals += [f'{relative}: its last commit is not pushed' for key, relative in
                 (('deviations', DEVIATIONS), ('clarifications', CLARIFICATIONS)) if not record['pushed'][key]]
    commit = (git(clone, 'rev-parse', 'HEAD') or b'').decode('ascii', 'replace').strip()
    record['commit'] = commit if re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', commit) else None
    record['passed'] = not refusals
    return record, refusals


def parse_order_exceptions(values):
    """--order-exception ITEM=D<k> (E2P-R10, D6): {ITEM: D<k>}; refuses with E2PError."""
    out = {}
    for value in values or ():
        item, separator, identifier = str(value).partition('=')
        require(separator == '=' and item in D6_ITEMS and DEVIATION_ID.fullmatch(identifier) is not None,
                f'--order-exception takes ITEM=D<k>, ITEM one of {", ".join(D6_ITEMS)}.')
        require(item not in out, f'{item} is named twice with --order-exception.')
        out[item] = identifier
    return out


def d6_gate(e2_plans, clone, exceptions):
    """E2P-R10 (Section 4 as amended by D6): the run records of E5, E6b, E3 and E4 (e2_plans.d6_prerequisites), or for
    each missing one a committed DEVIATIONS.md entry named with --order-exception ITEM=D<k> that names the item
    (e2_plans.cited_deviation). Returns (record, refusals)."""
    found = e2_plans.d6_prerequisites(clone)
    record, refusals = {}, []
    for item in D6_ITEMS:
        value = found.get(item) or {'status': 'missing', 'problems': ['not reported by e2_plans.d6_prerequisites']}
        entry = {'file': value.get('file'), 'sha256': value.get('sha256'), 'status': value.get('status'),
                 'problems': list(value.get('problems') or [])}
        if value.get('status') == 'run_record':
            if item in exceptions:
                refusals.append(f'--order-exception {item}: {item} has its run record; no exception applies')
        elif item in exceptions:
            try:
                cited = e2_plans.cited_deviation(clone, exceptions[item], must_name=(item,),
                                                 readings_digests=(readings_sha256(),))
            except Exception as error:  # noqa: BLE001  (e2_plans.PlanError)
                refusals.append(f'--order-exception {item}={exceptions[item]}: {error}')
            else:
                entry.update(status='exception', deviation=cited_record(cited))
        else:
            refusals.append(f'{item} has no run record ({"; ".join(entry["problems"][:3])}); E2-P starts after E5, E6b, '
                            f'E3 and E4 (D6) unless a DEVIATIONS.md entry is named with --order-exception {item}=D<k>')
        record[item] = entry
    record['rule'] = 'Section 4 as amended by D6'
    record['passed'] = not refusals
    return record, refusals


def parse_deviations(values):
    """--deviation D<k> (E2P-R10): DEVIATIONS.md entries that cover a change of an E2 file; refuses with E2PError."""
    out = []
    for value in values or ():
        require(DEVIATION_ID.fullmatch(str(value)) is not None, '--deviation takes D<k>.')
        require(value not in out, f'{value} is named twice with --deviation.')
        out.append(str(value))
    return out


def e2_files_from(code_files):
    """{repository file: SHA-256} of the E2 files (E2_FILES and every tracked file matching E2_FILE_PATTERN) among the
    tracked code files preflight() hashed."""
    return {path: value for path, value in sorted((code_files or {}).items())
            if path in E2_FILES or E2_FILE_PATTERN.fullmatch(path)}


def e2_files_current(clone, git=None):
    """{repository file: SHA-256 of the working file, or None} of the E2 files: E2_FILES and every tracked file
    matching E2_FILE_PATTERN."""
    git = git or git_output
    tracked = [value.decode('utf-8', 'replace') for value in
               (git(clone, 'ls-files', '-z', '--', CODE_DIRECTORY) or b'').split(b'\0') if value]
    names = set(E2_FILES) | {name for name in tracked if E2_FILE_PATTERN.fullmatch(name)}
    return {name: sha256_file(Path(clone)/name) if (Path(clone)/name).is_file() else None for name in sorted(names)}


def freeze_gate(e2_plans, clone, current, deviations):
    """E2P-R10: every E2 file equals every earlier passed E2 record unless the entries named with --deviation cover
    each difference (e2_plans.e2_freeze_state). Returns (record, refusals)."""
    state = e2_plans.e2_freeze_state(clone, current, list(deviations))
    record = {'records': [{key: value.get(key) for key in ('file', 'sha256', 'kind', 'utc', 'e2_files_differing')}
                          for value in state.get('records') or []],
              'differing': state.get('differing'), 'covered_by': state.get('covered_by'),
              'deviations': [cited_record(value) for value in state.get('deviations') or []],
              'problems': list(state.get('problems') or []), 'passed': bool(state.get('passed')),
              'e2_files_sha256': dict(current)}
    if record['passed']:
        return record, []
    uncovered = sorted(path for path, entries in (record['covered_by'] or {}).items() if not entries)
    return record, ['the E2 code differs from an earlier passed E2 record (' +
                    '; '.join(record['problems'][:3] + ([f'not covered: {", ".join(uncovered)}'] if uncovered else []))
                    + '); name a DEVIATIONS.md entry with --deviation D<k>']


def absent_set_gate(e2_plans, clone, absent):
    """E2P-R01: a set named --absent-set SET=D<k> needs a committed DEVIATIONS.md entry that names the set."""
    record, refusals = {}, []
    for name, value in sorted(absent.items()):
        entry = {'reason': value.get('reason'), 'deviation': value.get('deviation')}
        if value.get('deviation'):
            try:
                entry['cited'] = cited_record(e2_plans.cited_deviation(clone, value['deviation'], must_name=(name,),
                                                                       readings_digests=(readings_sha256(),)))
            except Exception as error:  # noqa: BLE001  (e2_plans.PlanError)
                refusals.append(f'--absent-set {name}={value["deviation"]}: {error}')
        record[name] = entry
    return {'sets': record, 'passed': not refusals}, refusals


def selftest_code_sha256():
    """SHA-256 of the files a selftest_e2p.py summary binds (E2P-R10), by name relative to scripts/revision_2026_12."""
    return {name: sha256_file(HERE/name) if (HERE/name).is_file() else None for name in SELFTEST_CODE}


def newest_selftest_summary(revpriv):
    """(summary, SHA-256, folder name) of the newest selftest_e2p.py summary (largest 'utc') in REVPRIV/selftest/*/,
    or (None, None, None)."""
    best = (None, None, None)
    folder = Path(revpriv)/'selftest'
    for path in sorted(folder.glob('*/summary.json')) if folder.is_dir() else []:
        try:
            document, digest = read_document(path)
        except (OSError, E2PError):
            continue
        if not isinstance(document, dict) or document.get('schema') != SELFTEST_SUMMARY_SCHEMA or \
                not isinstance(document.get('utc'), str):
            continue
        if best[0] is None or document['utc'] > best[0]['utc']:
            best = (document, digest, path.parent.name)
    return best


def selftest_gate(revpriv, current=None):
    """E2P-R10: the newest selftest_e2p.py summary covers parts A to H and M with no failure and no note, for the
    current SHA-256 of the files it binds. Returns (record, refusals)."""
    current = selftest_code_sha256() if current is None else current
    summary, digest, name = newest_selftest_summary(revpriv)
    record = {'summary_sha256': digest, 'folder': name, 'utc': None, 'parts': None, 'checks': None, 'failed': None,
              'notes': None, 'code_equal': False, 'part_h': None, 'part_m': None}
    refusals = []
    if summary is None:
        refusals.append('no selftest_e2p.py summary exists under REVPRIV/selftest/; run every part (A to H and M) on the '
                        'committed code')
    else:
        record.update({key: summary.get(key) for key in ('utc', 'parts', 'checks', 'failed', 'notes', 'part_h',
                                                         'part_m')})
        record['code_equal'] = summary.get('code_sha256') == current
        missing = ''.join(part for part in SELFTEST_PARTS if part not in str(summary.get('parts') or ''))
        if missing:
            refusals.append(f'the newest selftest_e2p.py summary does not cover parts {missing}')
        if summary.get('failed') != 0:
            refusals.append('the newest selftest_e2p.py summary records a failure')
        if summary.get('notes') != []:
            refusals.append('the newest selftest_e2p.py summary records notes')
        if not record['code_equal']:
            differing = sorted(key for key in current if (summary.get('code_sha256') or {}).get(key) != current[key])
            refusals.append(f'the newest selftest_e2p.py summary was written for other code ({", ".join(differing)})')
    record['passed'] = not refusals
    return record, refusals


def record_refusal(revpriv, refusals, preflight_public=None):
    folder = Path(revpriv)/'E2P_refusals'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    write_new(path, json.dumps({'schema': SCHEMA_REFUSAL, 'protocol_id': PROTOCOL_ID, 'experiment': EXPERIMENT,
                                'refused_utc': now(), 'refusals': refusals, 'preflight': preflight_public,
                                'note': 'No E2-P output was written and no worker was started.'},
                               indent=1, sort_keys=True, default=str)+'\n')
    return path


def plan_files_committed(preflight, sets):
    """Every public plan file of the present sets is tracked and unmodified at HEAD."""
    problems = []
    for plan_set in PLAN_SETS:
        value = sets[plan_set]
        if value['status'] != 'present':
            continue
        folder = f'{RESULTS}/{ARM_FOLDER[plan_set]}/plans'
        required = {value['index_file'], value['not_planned_file']}
        for plan in value['plans']:
            required |= {plan['plan_file'], plan['entry']['freeze']}
        status = preflight.git('status', '--porcelain', '--untracked-files=all', '--', folder)
        tracked = set(preflight.git('ls-files', '--', folder).splitlines())
        if status or not required <= tracked:
            problems.append(f'{plan_set}: public plan files are not all committed and unmodified')
    return problems


def run_folders_absent(roots, sets):
    """No E2 run folder exists yet: predictions precede the first E2 worker (Section 4)."""
    problems = []
    revpriv = Path(roots['roots']['REVPRIV'])
    for plan_set in PLAN_SETS:
        value = sets[plan_set]
        if value['status'] != 'present':
            continue
        for plan in value['plans']:
            name = plan['entry']['plan_id']
            for folder in (ROOT/RESULTS/ARM_FOLDER[plan_set]/name, revpriv/plan_set/'logs_private'/name,
                           revpriv/plan_set/'vectors'/name):
                if folder.exists():
                    problems.append(f'{name}: an E2 run folder already exists')
                    break
    return problems


def image_type(header):
    """'integer' (integer voxels as read), 'float', 'other' or 'unknown' (no readable header) of one image header."""
    if not isinstance(header, dict):
        return 'unknown'
    if header.get('integer_type'):
        return 'integer'
    if header.get('datatype') in NIFTI_FLOAT_TYPES or (header.get('datatype') in NIFTI_INTEGER_TYPES and
                                                       header.get('scaled')):
        return 'float'
    return 'other'


def expected_analyse_raised(item):
    """E2P-R04 and the stated E2-P predictions: an integer-typed source makes analyse() raise on the PyRadiomics
    identity and linear grids and on the MIRP identity grid."""
    image = (item.get('source_header') or {}).get('image')
    if image_type(image) != 'integer':
        return False
    kind = item.get('workflow_interpolation')
    return kind in ('identity', 'linear') if item['engine'] == 'pyradiomics' else kind == 'identity'


def dry_run_summary(work_plan):
    """Per plan set: slots, memory classes, engines, the header-only data-type census (image data types; slots
    expected to be analyse_raised; scaled headers) and the memory decisions of the identity grids from the headers."""
    def group(plan_set):
        return summary.setdefault(plan_set, {
            'planned_slots': 0, 'serial': 0, 'pool': 0, 'pyradiomics': 0, 'mirp': 0, 'carried_over': 0,
            'image_types': {'integer': 0, 'float': 0, 'other': 0, 'unknown': 0}, 'image_data_types': {},
            'mask_data_types': {}, 'scaled_image_headers': 0, 'expected_analyse_raised': 0,
            'identity_attempted_from_header': 0, 'identity_not_attempted_from_header': 0,
            'largest_header_estimate_mib': None})
    summary = {}
    for item in work_plan['items']:
        value = group(item['plan_set'])
        value['planned_slots'] += 1
        value['serial' if item['serial'] else 'pool'] += 1
        value[item['engine']] += 1
        headers = item.get('source_header') or {}
        image, mask = headers.get('image'), headers.get('mask')
        value['image_types'][image_type(image)] += 1
        for key, header in (('image_data_types', image), ('mask_data_types', mask)):
            name = (header or {}).get('datatype_name') or ('unknown' if header is None else f"code_{header['datatype']}")
            value[key][name] = value[key].get(name, 0)+1
        value['scaled_image_headers'] += bool((image or {}).get('scaled'))
        value['expected_analyse_raised'] += expected_analyse_raised(item)
        if item.get('workflow_interpolation') == 'identity' and item.get('header_attempted') is not None:
            value['identity_attempted_from_header' if item['header_attempted'] else
                  'identity_not_attempted_from_header'] += 1
        if item.get('header_estimate_mib') is not None:
            value['largest_header_estimate_mib'] = max(value['largest_header_estimate_mib'] or 0,
                                                       round(item['header_estimate_mib'], 1))
    for row in work_plan['carried']:
        group(row['plan_set'])['carried_over'] += 1
    return summary


# ---------------------------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------------------------

def refuse(revpriv, refusals, preflight_public=None):
    record_refusal(revpriv, refusals, preflight_public)
    print(json.dumps({'completed': False, 'refusals': refusals}, indent=1), flush=True)
    return 2


def launch(args, clock=None):
    """Study launch: every check in memory, then the attempt (Sections 1.2-1.5, 4 and 7.1; E2P-R10)."""
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    require(not interpreter_gate(), 'Run with python -I -B -X utf8, PYTHONDONTWRITEBYTECODE=1 and no other PYTHON* '
                                    'variable.')
    require(1 <= args.workers <= MAX_WORKERS, 'At most 6 concurrent workers are allowed.')
    if args.technical_retry is not None:
        require(RETRY_REASON.fullmatch(args.technical_retry) is not None,
                'Give the infrastructure failure as a reason code ([a-z][a-z0-9_]{0,39}).')
    absent = parse_absent_sets(args.absent_set)
    exceptions = parse_order_exceptions(args.order_exception)
    deviations = parse_deviations(args.deviation)
    roots_path = Path(args.roots).resolve()
    roots_bytes = roots_path.read_bytes()
    roots = json.loads(roots_bytes.decode('utf-8'))
    revpriv = Path(roots['roots']['REVPRIV'])
    refusals, preflight_public, gates = [], None, {}
    try:
        e2_plans, preflight = import_launcher_modules()
        harness, _ = import_worker_modules()
        freeze_path = ROOT/REVISION_FREEZE
        require(sha256_file(freeze_path) == REVISION_FREEZE_SHA256 == harness.REVISION_FREEZE_SHA256,
                'The revision freeze record differs from the frozen record.')
        freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
        require(sha256_bytes(roots_bytes) == freeze['private_roots_manifest']['sha256'],
                'The roots manifest differs from the one bound in the revision freeze record.')
        require(Path(roots['roots']['CLONE']).resolve() == ROOT, 'The roots manifest names another repository.')
        interpreters = {name: Path(roots['environments'][name]) for name in ENGINE_ENVIRONMENTS.values()}
        for name, function, arguments in (
                ('cutoff', cutoff_gate, (freeze, clock)),
                ('host_processes', host_process_gate, (e2_plans,)),
                ('protocol_files', protocol_files_gate, (e2_plans, ROOT)),
                ('d6', d6_gate, (e2_plans, ROOT, exceptions)),
                ('selftest', selftest_gate, (revpriv,)),
                ('absent_sets', absent_set_gate, (e2_plans, ROOT, absent))):
            gates[name], problems = gate_call(name, function, *arguments)
            refusals += problems
        gates['memory_constants'] = {'calibrated': MEMORY_CONSTANTS_CALIBRATED, 'baseline_mib': dict(MEMORY_BASELINE_MIB),
                                     'retained_bytes_per_voxel': memory_constants()['retained_bytes_per_voxel']}
        if not MEMORY_CONSTANTS_CALIBRATED and not args.dry_run:
            refusals.append('the memory constants are placeholders (MEMORY_CONSTANTS_CALIBRATED is False); run the '
                            'calibration part of selftest_e2p.py and set them first (E2P-R06)')
        required = sorted({HERE/name for name in RUN_CODE} | {ROOT/relative for relative in E2_FILES})
        passed, preflight_public, _ = preflight.preflight(roots_path, 'E2P', list(ENGINE_ENVIRONMENTS.values()), required)
        if not passed:
            refusals.append('preflight failed: '+', '.join(sorted(key for key, value in preflight_public['checks'].items()
                                                                  if not value)))
        current = e2_files_from(preflight_public.get('code_files_sha256'))
        gates['e2_freeze'], problems = gate_call('e2_freeze', freeze_gate, e2_plans, ROOT, current, deviations)
        refusals += problems
        require(not (ROOT/PREDICTIONS).exists(), f'{PREDICTIONS} already exists; it is written once.')
        base = revpriv/'E2P'
        existing = attempt_numbers(base)
        if existing and args.technical_retry is None:
            refusals.append('an E2-P attempt exists; a technical retry (--technical-retry) follows an interrupted attempt')
        if not existing and args.technical_retry is not None:
            refusals.append('there is no earlier E2-P attempt to retry')
        # The plan sets are verified (every input file hashed) only once every earlier check has passed.
        if not refusals:
            sets = collect_plan_sets(roots, ROOT, verify=lambda plan_set: e2_plans.verify_plan_set(
                plan_set, roots_path)['summary'], absent=absent)
            refusals += plan_files_committed(preflight, sets)
            refusals += run_folders_absent(roots, sets)
        if not refusals:
            ctx = e2_plans.Context(ROOT)
            items, carried = enumerate_slots(sets, ctx.harness['planned_slots'])
            work_plan = build_work_plan('study', sets, items, carried,
                                        code_identity(preflight_public.get('code_commit'), current), roots_path,
                                        sha256_bytes(roots_bytes), attempt=(max(existing, default=0)+1))
    except E2PError as error:
        refusals.append(str(error))
    except Exception as error:  # noqa: BLE001  (refused; no exception text, which may hold private paths)
        traceback.print_exc()
        refusals.append(f'unexpected_error:{type(error).__name__}')
    if refusals:
        return refuse(revpriv, refusals, preflight_public)
    extras = {'protocol_files': gates['protocol_files'], 'selftest': gates['selftest'],
              'launch_gates': {key: value for key, value in gates.items() if key not in ('protocol_files', 'selftest')}}
    if args.dry_run:
        print(json.dumps(plain({'completed': True, 'dry_run': True, 'work_items': len(work_plan['items']),
                                'carried_over': len(work_plan['carried']), 'by_plan_set': dry_run_summary(work_plan),
                                'readings_sha256': readings_sha256(),
                                'memory_constants_calibrated': MEMORY_CONSTANTS_CALIBRATED,
                                'start_order_first_items': work_plan['execution']['start_order'][:10],
                                'gates': {key: (value or {}).get('passed') for key, value in gates.items()}}),
                         indent=1, sort_keys=True), flush=True)
        return 0
    lock = AttemptLock(base)
    if not lock.acquire():
        return refuse(revpriv, ['another process holds the E2-P attempt lock'], preflight_public)
    try:
        attempt, earlier = attempt_plan(base, work_plan, args.technical_retry)
        work_plan['attempt'] = attempt
        code, record = execute_attempt(work_plan, base, attempt, interpreters, harness,
                                       max_workers=args.workers, preflight_public=preflight_public, earlier=earlier,
                                       technical_retry=args.technical_retry, public_path=ROOT/PREDICTIONS,
                                       extras=extras, host_listing=lambda: e2_plans.other_revision_processes(
                                           own_pid=os.getpid()))
        print(json.dumps({'completed': code == 0, 'attempt': record['attempt'], 'status': record['status'],
                          'final_state_counts': record['final_state_counts'],
                          'predictions_sha256': record.get('predictions_sha256')}, indent=1, sort_keys=True),
              flush=True)
        return code
    except E2PError as error:
        return refuse(revpriv, [str(error)], preflight_public)
    finally:
        lock.release()


def reassemble_command(args):
    """--reassemble N: the checks of a launch that bind the code (interpreter, revision freeze, roots manifest,
    committed code, E2 code freeze), then reassemble()."""
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    require(not interpreter_gate(), 'Run with python -I -B -X utf8, PYTHONDONTWRITEBYTECODE=1 and no other PYTHON* '
                                    'variable.')
    require(args.reassemble >= 1, '--reassemble takes an attempt number.')
    deviations = parse_deviations(args.deviation)
    roots_path = Path(args.roots).resolve()
    roots_bytes = roots_path.read_bytes()
    roots = json.loads(roots_bytes.decode('utf-8'))
    revpriv = Path(roots['roots']['REVPRIV'])
    refusals, preflight_public, freeze_record, current = [], None, None, None
    try:
        e2_plans, preflight = import_launcher_modules()
        harness, _ = import_worker_modules()
        require(sha256_file(ROOT/REVISION_FREEZE) == REVISION_FREEZE_SHA256 == harness.REVISION_FREEZE_SHA256,
                'The revision freeze record differs from the frozen record.')
        freeze = json.loads((ROOT/REVISION_FREEZE).read_text(encoding='utf-8'))
        require(sha256_bytes(roots_bytes) == freeze['private_roots_manifest']['sha256'],
                'The roots manifest differs from the one bound in the revision freeze record.')
        require(Path(roots['roots']['CLONE']).resolve() == ROOT, 'The roots manifest names another repository.')
        required = sorted({HERE/name for name in RUN_CODE} | {ROOT/relative for relative in E2_FILES})
        passed, preflight_public, _ = preflight.preflight(roots_path, 'E2P', list(ENGINE_ENVIRONMENTS.values()), required)
        if not passed:
            refusals.append('preflight failed: '+', '.join(sorted(key for key, value in preflight_public['checks'].items()
                                                                  if not value)))
        current = e2_files_from(preflight_public.get('code_files_sha256'))
        freeze_record, problems = gate_call('e2_freeze', freeze_gate, e2_plans, ROOT, current, deviations)
        refusals += problems
        require(not (ROOT/PREDICTIONS).exists(), f'{PREDICTIONS} already exists; it is written once.')
    except E2PError as error:
        refusals.append(str(error))
    except Exception as error:  # noqa: BLE001
        traceback.print_exc()
        refusals.append(f'unexpected_error:{type(error).__name__}')
    if refusals:
        return refuse(revpriv, refusals, preflight_public)
    base = revpriv/'E2P'
    lock = AttemptLock(base)
    if not lock.acquire():
        return refuse(revpriv, ['another process holds the E2-P attempt lock'], preflight_public)
    try:
        code, record = reassemble(base, args.reassemble, ROOT/PREDICTIONS,
                                  code=code_identity(preflight_public.get('code_commit'), current), e2_freeze=freeze_record)
        print(json.dumps({'completed': code == 0, 'reassembled_attempt': args.reassemble,
                          'predictions_sha256': record.get('predictions_sha256')}, indent=1, sort_keys=True), flush=True)
        return code
    except E2PError as error:
        return refuse(revpriv, [str(error)], preflight_public)
    finally:
        lock.release()


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--roots', type=Path, help='private roots manifest (REVPRIV/roots.json)')
    parser.add_argument('--dry-run', action='store_true', help='every check and the header-only census; nothing is '
                                                               'written and no worker starts')
    parser.add_argument('--workers', type=int, default=MAX_WORKERS, help='workers of the pool (1-6)')
    parser.add_argument('--absent-set', action='append', default=[], metavar='SET=D<k>|SET=<reason code>',
                        help='a plan set without plan index at E2-P time, with its DEVIATIONS.md entry or reason code')
    parser.add_argument('--order-exception', action='append', default=[], metavar='ITEM=D<k>',
                        help='a D6 prerequisite (E5, E6b, E3, E4) without run record, with its DEVIATIONS.md entry')
    parser.add_argument('--deviation', action='append', default=[], metavar='D<k>',
                        help='a DEVIATIONS.md entry that covers a change of an E2 file since an earlier E2 record')
    parser.add_argument('--technical-retry', metavar='REASON', help='infrastructure reason code of a technical retry')
    parser.add_argument('--reassemble', type=int, metavar='N', help='rebuild predictions.json from attempt N, whose '
                                                                    'assembly failed; no worker starts')
    parser.add_argument('--print-amendment', action='store_true', help='print the DEVIATIONS.md entry to append')
    parser.add_argument('--print-clarification', action='store_true', help='print the E2-P block of the CLARIFICATIONS.md '
                                                                           'section')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--work-plan', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--work-plan-sha256', help=argparse.SUPPRESS)
    parser.add_argument('--item', help=argparse.SUPPRESS)
    parser.add_argument('--result', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.worker:
        if not (args.work_plan and args.work_plan_sha256 and args.item and args.result):
            parser.error('A worker needs --work-plan, --work-plan-sha256, --item and --result.')
        return worker_main(args)
    if args.print_amendment or args.print_clarification:
        if not MEMORY_CONSTANTS_CALIBRATED:
            # The readings state the measured memory constants; texts printed with placeholders must not be recorded.
            print(json.dumps({'completed': False, 'reason_code': 'memory_constants_not_calibrated',
                              'note': 'run the calibration part of selftest_e2p.py (--parts K), set '
                                      'MEMORY_BASELINE_MIB and MEMORY_RETAINED_BYTES_PER_VOXEL and '
                                      'MEMORY_CONSTANTS_CALIBRATED = True, then print the texts'}), flush=True)
            return 2
        deviations = (ROOT/DEVIATIONS).read_text(encoding='utf-8')
        print(amendment_entry(deviations) if args.print_amendment else clarification_block(deviations), end='')
        return 0
    if args.roots is None:
        parser.error('--roots is required.')
    if args.reassemble is not None:
        if args.dry_run or args.technical_retry or args.absent_set or args.order_exception:
            parser.error('--reassemble takes only --roots and --deviation.')
        return reassemble_command(args)
    return launch(args)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except E2PError as error:
        # A refusal of the command line itself (arguments, interpreter); nothing was written.
        print(json.dumps({'completed': False, 'refusals': [str(error)]}), flush=True)
        raise SystemExit(2) from None
    except Exception as error:  # noqa: BLE001
        # As in the harness: no exception text, which may hold private paths.
        print(json.dumps({'completed': False, 'reason_code': 'unexpected_error',
                          'exception_type': type(error).__name__}), flush=True)
        raise SystemExit(1) from None
