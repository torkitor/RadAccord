"""E2 input preparation: E2c Lung context-series crops and the E2d never-used cohort.

REVISION_PROTOCOL.md Sections 7.4 and 7.5, Appendix B.2, C.2 and C.3. Runs in ENV_ORACLE (NumPy, NiBabel) as
python -I -B -X utf8; other flags, or another interpreter, are refused before anything is written.
Neither RadAccord nor a native feature extractor is imported.

    python -I -B -X utf8 scripts/revision_2026_12/e2_prepare_crops.py e2c --roots <REVPRIV/roots.json>
    python -I -B -X utf8 scripts/revision_2026_12/e2_prepare_crops.py e2d --roots <REVPRIV/roots.json>
    python -I -B -X utf8 scripts/revision_2026_12/e2_prepare_crops.py check {e2c,e2d} --roots <REVPRIV/roots.json>
  options of e2c and e2d:
    --technical-retry-of <SHA-256 of the previous attempt's public preflight record> --retry-reason <code>
    --record-unavailable-sources

e2c (Section 7.4). The frozen 10-mm crops were made by prepare() of scripts/prepare_clinical_crops.py
(SHA-256 58316ab3...) from the frozen private ledger PRIV/selected_inputs.jsonl (SHA-256 78972bf7...).
This command copies the 12 Lung rows of that ledger unchanged (selection ranks 1-12) into a new ledger
and runs prepare_contexts(), which is prepare() with context_mm as a parameter. Every step calls the
frozen function unchanged: digest() of both released files against their bound SHA-256 immediately
before use, nib.load, _validate_pair(), spacing as the column norms of the image affine, crop_bounds()
of label 1 on the decoded mask, crop_object(), nib.save, verify_crop() of the reread crop (exact decoded
values and dtype, every label-1 voxel retained, corner error <= 0.0001 mm) and digest() of the crop.
Receipt states, atomic receipt updates, the stop on a changed source and the continuation after any
other failure are those of prepare(). Only context_mm differs (30 and 60 mm); the identifier carries the
context (Task06_Lung_lung_037_ctx30).
Replication guard (an addition of this code to Section 7.4, stated here before execution). Before any 30-
or 60-mm crop is written, prepare_contexts() runs with the frozen 10 mm on the same ledger rows under the
identifiers TASK_BASENAME_replica10, so that its crops and path manifest cannot be taken for the frozen
ones; the replicas are never used as inputs. Each replica is compared with the source's record in the
frozen crop_receipt.json. A replica that was prepared must equal that record in every deterministic field
(bounds, shapes, label, source hashes, eligibility fields, status, decoded-value, dtype and ROI-retention
results); a difference, or a replica that failed for any reason other than an operating-system or memory
error, stops the run before a 30- or 60-mm crop is written as frozen_10mm_replication_differs (the procedure
would not be the frozen one; no technical retry). A replica that failed with such an error is a technical
failure, not a difference: for a source that was available at launch it stops the run before a 30- or
60-mm crop as frozen_10mm_replication_not_established, an infrastructure stop that admits a technical retry,
so that every prepared context crop carries a reproduced frozen record; for a source recorded as unavailable
at launch (--record-unavailable-sources) it is recorded only, and that source's context crops then fail in
prepare() as well. The run also stops as frozen_10mm_replication_not_established if no replica could be
compared at all. Whether the replica bytes and corner errors are identical is recorded, not required.

e2d (Section 7.5, Appendix B.2). The 8 Heart (selection ranks 13-20) and 51 Lung (ranks 13-63) training
pairs in the frozen hash order of selection_order.json; no new selection decision is made. Eligibility
is assessed without RadAccord in the way main() of the frozen selector scripts/select_msd_validation.py
(SHA-256 e619e7b3..., the implementation of protocol/new_cohort_selection.md) assesses it: its inspect(),
and the SHA-256 of both files, here taken immediately before inspect(); a file whose SHA-256 cannot be read
adds <kind>:source_hash_unavailable and its ledger hash is null, as in the frozen selector. The resulting
ledger is passed to the frozen prepare() unchanged (10-mm context and its verification). Ineligible sources
and failed preparations stay in the manifest with their reason codes; la_005 is flagged (Section 3 item 2).

Source hashes. The SHA-256 of every released image and label comes from Appendix C.3, read from both
REVISION_PROTOCOL.md and revision_protocol.json, which must agree (e2c: also crop_receipt.json,
selected_source_eligibility.json and the frozen ledger). Before anything is written, every source file of
the arm is hashed. A file whose SHA-256 differs from its bound value, or that lies outside its collection
folder, refuses the launch before any source is decoded (prepare() stops on a changed source). Every bound
file was verified at the freeze, so a file that is missing or unreadable at launch also refuses the launch,
so that the bound file can be restored first; with --record-unavailable-sources the launch instead applies
the frozen per-unit rule ("unreadable inputs ... remain recorded against their original slots",
new_cohort_selection.md): e2d, the frozen selector's codes (the unit is source_excluded); e2c,
preparation_failed in prepare(). After the launch, a file that becomes missing or unreadable is always
handled by that per-unit rule. Each file is hashed again immediately before it is decoded; a difference at
that point is recorded in the receipt and stops the run, as in prepare().

Checks before anything is written. The roots manifest must have the SHA-256 bound in revision_freeze.json
(whose own SHA-256 is checked) and the interpreter must be ENV_ORACLE, run with -I -B -X utf8; otherwise
the command is refused and writes nothing. Host processes (E2-PR07): in study mode (e2c, e2d and check), after
these two checks, nothing else is read while another revision launcher, harness or worker runs on the host, as
listed by other_revision_processes() of e2_plans.py (imported lazily: standard library, same folder; a process
whose command line cannot be read counts as one, and a listing that is unavailable or cannot be obtained refuses
too). Such a run is refused before any record, source, attempt or code is read and before any output of the arm is
written: the processes found are recorded path-free (count; process id, name and reason of each) in the printed
refusal and, for e2c and e2d, in a private refusal record in REVPRIV/<arm>/preparation_refusals/ ('check' writes
nothing); the empty listing of a run that starts is recorded in its preflight record. Then the frozen code, the
records, every source hash and the revision preflight (preflight.py: freeze record, roots manifest, tag and
timestamp files, checker files, ENV_ORACLE inventory, committed code) are checked in memory. Committed code
(Section 1.4, stricter reading: this preparation is the first step of E2, so all E2 code is committed before it):
every file of E2_REQUIRED_FILES (the two preparers, e2_plans.py, predict_states.py, run_e2.py and
analysis/e2_analysis.py, each with its self-test, preflight.py and revision_harness.py: 14 files) is tracked and
unmodified, the list contains every file of the launcher list E2_CODE of run_e2.py (read from its syntax tree), at
least one E2 analysis script (E2_ANALYSIS_PATTERN) is committed, no E2 file under scripts/revision_2026_12/
(E2_FILE_PATTERN) is untracked, and e2e_prepare.py defines the identical gate (the same files in the same order),
so that no E2 preparation of either preparer can start before all E2 code exists and is committed; from the first
E2 preparation on, a change to any E2 file is a deviation. Pre-execution amendment (Sections 0.4 and 14): the
readings of the E2 preparation are listed in E2_PREPARATION_READINGS of e2_plans.py (read from its syntax tree).
The committed DEVIATIONS.md must hold exactly one '### D<n>:' entry with their SHA-256 and every reading line
verbatim (print it with e2_plans.py --print-amendment), and the committed CLARIFICATIONS.md must record the same
SHA-256 inside its section headed exactly '## E2 \u2014 Coverage extension (Section 7)' (E2_SECTION_HEADING, one
such line; the section runs to the next line that equals '---' or starts with '## ', and later sections are never
searched). If any check fails, the launch is refused before any output of the arm is written: the checks are
recorded privately in REVPRIV/<arm>/preparation_refusals/, and the first attempt can still start once the cause is
removed (as in the E1 launcher).

Attempts (Section 1.5 item 2). There is no automatic retry. Once the checks pass, the attempt's folder and
public preflight are written and the attempt counts. If it ends without a manifest because of an
infrastructure failure unrelated to any unit (no run record, as after a host restart or power loss; a stop
recorded as an operating-system, memory or keyboard-interrupt error, for example a PermissionError from a file
briefly held by another process during the frozen receipt write, which this code does not change; or the stop
frozen_10mm_replication_not_established), a technical retry may be started with --technical-retry-of (the
SHA-256 of the previous attempt's public preflight record) and --retry-reason (a short lower-case code such
as host_restart). It requires the same code, records and configuration (SHA-256 equal to those of the
previous attempt), leaves every file of earlier attempts unchanged, writes its own records under
attempt-specific names (preparation_attempt<N>/, prepare_preflight_attempt<N>.json,
prepare_record_attempt<N>.json) and records the attempt number, the reason and the hashes of the previous
attempt's records. A stop for any other reason (a changed source, a replication difference, a failed final
check, a code error) admits no technical retry. Partial final outputs: when an attempt stops or is interrupted
after it wrote prepared_receipt.json (written first) or prepared_manifest.json (written last, the signal that the
preparation completed), each of them is renamed to <stem>_attempt<N><suffix> (prepared_receipt_attempt<N>.json,
prepared_manifest_attempt<N>.json; content unchanged) and listed with its SHA-256 in the attempt's run records, so
that a technical retry starts from clean canonical names. A receipt left without its manifest by an attempt that
ended without a run record (as after a power loss) is renamed in the same way by the technical retry, once its
checks have passed and before it writes anything, and listed in its technical-retry record.

Outputs. Nothing is overwritten. Every file is written once, to a temporary name in its folder that is
renamed only when its content is on disk, so a final name never holds partial content.
  REVPRIV/<arm>/prepared_manifest.json                  interface radaccord-revision-e2-prepared-1 (with paths)
  results/revision_2026_12/<arm>/prepared_receipt.json  the same content without the image and mask paths
  results/revision_2026_12/<arm>/prepare_preflight.json checks made before the first source was decoded
  results/revision_2026_12/<arm>/prepare_record.json    outcome (completed or stopped, with the stop code),
                                                        times, code and the SHA-256 of every output and
                                                        private record of the attempt
  REVPRIV/<arm>/preparation/                            crops, frozen-format crop receipt (crop_receipt.json),
                                                        path manifest (cropped_inputs.json), ledger, e2d
                                                        eligibility record, e2c 10-mm replication record and
                                                        replicas, private preflight and run record (with the
                                                        traceback of an unexpected exception)
  a technical retry N: preparation_attempt<N>/, prepare_preflight_attempt<N>.json, prepare_record_attempt<N>.json
  a stopped attempt N: prepared_receipt_attempt<N>.json and REVPRIV/<arm>/prepared_manifest_attempt<N>.json, the
                       final outputs it had written, renamed (see Attempts)
The manifest and the public receipt are written only when every planned entry has a final state; the
public receipt first, the manifest last.

Manifest entries. eligible is true only for a prepared and verified crop. reason_code is a status category,
as in the frozen scripts/build_prospective_plans.py: null, source_excluded (frozen eligibility rules not met;
every frozen code is in verification.eligibility.exclusion_reasons) or preparation_or_verification_failed
(exception type in verification.crop). source_image_sha256 and source_mask_sha256 are the SHA-256 values of
the released files bound in Appendix C.3; whether each file was found equal or unavailable is in
verification.source_sha256 (the private ledger, crop receipt and eligibility record keep the frozen
selector's null for a hash that could not be read). labels is null (label 1 only). verification carries the
Section 0.2 label, the protocol id and section, the mode (study or selftest) and the attempt number, the
source hash states, the crop bounds and verification results (e2c: the 10-mm replication outcome), flags
(Appendix B.2) and shared_source_bytes (other released files whose Appendix C.3 SHA-256 is the same).

'check' applies the host check (study mode), then verifies the frozen code and records and runs the revision
preflight; it opens no source file and writes nothing. Exit 0: records consistent, preflight passed and no output or
attempt of the arm exists; 3: records consistent but not ready (preflight not passed, or outputs exist; both are
listed); 2: refused (another revision process on the host included).
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    # Section 1.2: isolated mode and no __pycache__, checked before any module of this folder is imported.
    print('{"refused": "interpreter_flags", "detail": "run with python -I -B -X utf8"}', flush=True)
    raise SystemExit(2)
sys.dont_write_bytecode = True

import os  # noqa: E402

for _variable in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                  'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS'):
    os.environ[_variable] = '1'

import argparse  # noqa: E402
import ast  # noqa: E402
import builtins  # noqa: E402
from collections import Counter  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
from pathlib import Path, PurePosixPath  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import secrets  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

import nibabel  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import preflight as revision_preflight  # noqa: E402

PROTOCOL_ID = 'radaccord-revision-2026-12'
LABEL = revision_preflight.LABEL
MANIFEST_SCHEMA = 'radaccord-revision-e2-prepared-1'
PREFLIGHT_SCHEMA = 'radaccord-revision-e2-preparation-preflight-1'
REFUSAL_SCHEMA = 'radaccord-revision-e2-preparation-refusal-1'
RUN_RECORD_SCHEMA = 'radaccord-revision-e2-preparation-record-1'
PUBLIC_RECORD_SCHEMA = 'radaccord-revision-e2-preparation-public-record-1'
REPLICATION_SCHEMA = 'radaccord-revision-e2c-frozen-10mm-replication-1'
ARMS = {'e2c': 'E2c', 'e2d': 'E2d'}
PROTOCOL_SECTIONS = {'E2c': '7.4', 'E2d': '7.5'}
ORACLE = 'ENV_ORACLE'
# revision_freeze.json and its SHA-256 (results/revision_2026_12/README.md); it binds the roots manifest.
REVISION_FREEZE = ('protocol/revision_2026-12/revision_freeze.json',
                   'e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be')

COLLECTIONS = {'Task02_Heart': 'mr', 'Task06_Lung': 'ct'}       # as in scripts/build_prospective_plans.py
DATASET_MODALITY = {'Task02_Heart': 'MRI', 'Task06_Lung': 'CT'}
SELECTION_PREFIX = 'RadAccord-new-cohort-v1'
SELECTED_PER_COLLECTION = 12
TRAINING_PAIRS = {'Task02_Heart': 20, 'Task06_Lung': 63}         # Appendix C.3
E2C_COLLECTION = 'Task06_Lung'
E2C_CONTEXTS_MM = (30, 60)
FROZEN_CONTEXT_MM = 10.0
REPLICA_SUFFIX = '_replica10'
E2D_CONTEXT_MM = 10
E2D_COUNTS = {'Task02_Heart': 8, 'Task06_Lung': 51}              # Appendix B.2
LABEL_VALUE = 1
CORNER_TOLERANCE_MM = 1e-4
FINAL_STATES = ('prepared_and_verified', 'preparation_failed', 'source_excluded')

FROZEN_CODE = {
    'crops': ('scripts/prepare_clinical_crops.py', '58316ab3cb29addb366b44fd109ab91484f77a9837489e65a4ca85c043119f99'),
    'selector': ('scripts/select_msd_validation.py', 'e619e7b32c58f6a1ead5dbdaaccbbab1666c613c83ccbe488e18ba9a9d21a304'),
}
# Appendix C.1 values; REVISION_PROTOCOL.md and revision_protocol.json are those bound in revision_freeze.json.
PUBLIC_RECORDS = {
    'protocol_md': ('protocol/revision_2026-12/REVISION_PROTOCOL.md',
                    '36a487de43183fd0a0bd66da45f43834a08c466ce6bb44829b128e0556662b9a'),
    'protocol_json': ('protocol/revision_2026-12/revision_protocol.json',
                      '3ba9f915448a584dcd068ca7a58fece01a01176fbc682062ff101f4fe111f68b'),
    'cohort_rules': ('protocol/new_cohort_selection.md',
                     'b039bf2361e520ab1e45b4b3226be8bbdcefcc142352ce9f80fa16a2e00ac25c'),
    'selection_order': ('protocol/sources/heldout_clinical/selection_order.json',
                        '4d205d8edb72289f4eb50c708e15203b942b057b8a11ebc01b9a6dbb2cadd593'),
    'crop_receipt': ('protocol/sources/heldout_clinical/crop_receipt.json',
                     '9756050d585e1e0b0502c95526955ddddf66d98c180a8777c70acc97d8001387'),
    'eligibility': ('protocol/sources/heldout_clinical/selected_source_eligibility.json',
                    '78c5aa0e30137144963eb40ff1039985ec527eef32840e826c40bfe249d36040'),
}
# Appendix C.2 and C.3 private records; load_inputs() also requires both protocol files to list these values.
PRIVATE_RECORDS = {
    'selected_inputs': ('PRIV/selected_inputs.jsonl', '78972bf7680a7ff32f5d6e9e84896706a0d6141934c4a401868acf52c43f92d8'),
    'dataset:Task02_Heart': ('PRIV/Task02_Heart/dataset.json',
                             'c5fb2c1219a7ceff5db87447c7e29b352a66b5902d0928297cced12718639f0e'),
    'dataset:Task06_Lung': ('PRIV/Task06_Lung/dataset.json',
                            '931339c241e22fe43c9daa48b046670fe47c5ac6b50c6826bfc0c5be249e89cd'),
}
CODE_FILES = ('scripts/revision_2026_12/e2_prepare_crops.py', 'scripts/revision_2026_12/preflight.py')
# Section 1.4, stricter reading: this preparation is the first step of E2, so all E2 code is committed before it:
# the two preparers, e2_plans.py, predict_states.py, run_e2.py and analysis/e2_analysis.py, each with its self-test,
# preflight.py and revision_harness.py (predict_states.py is named in Section 1.4; revision_harness.py runs the E2
# plans). The files of E2_REQUIRED_FILES must be tracked and unmodified, the list must contain every file of the
# launcher list E2_CODE of run_e2.py (read from its syntax tree), at least one tracked file must match
# E2_ANALYSIS_PATTERN and no untracked file may match E2_FILE_PATTERN. These three literals are identical, character
# for character and in this order, in e2e_prepare.py (E2_GATE_PEER; cross-component contract item 1), which
# e2_code_rule() checks at run time and e2_plans.study_gate compares.
E2_REQUIRED_FILES = (
    'scripts/revision_2026_12/e2_prepare_crops.py', 'scripts/revision_2026_12/selftest_e2_prepare_crops.py',
    'scripts/revision_2026_12/e2e_prepare.py', 'scripts/revision_2026_12/selftest_e2e_prepare.py',
    'scripts/revision_2026_12/e2_plans.py', 'scripts/revision_2026_12/selftest_e2_plans.py',
    'scripts/revision_2026_12/predict_states.py', 'scripts/revision_2026_12/selftest_e2p.py',
    'scripts/revision_2026_12/run_e2.py', 'scripts/revision_2026_12/selftest_e2_launcher.py',
    'scripts/revision_2026_12/analysis/e2_analysis.py', 'scripts/revision_2026_12/selftest_e2_analysis.py',
    'scripts/revision_2026_12/preflight.py', 'scripts/revision_2026_12/revision_harness.py')
E2_ANALYSIS_PATTERN = r'scripts/revision_2026_12/analysis/e2[A-Za-z0-9_]*\.py'
E2_FILE_PATTERN = r'scripts/revision_2026_12/(?:analysis/)?(?:selftest_)?(?:e2|run_e2|predict_states)[A-Za-z0-9_.-]*'
E2_GATE_NAMES = ('E2_REQUIRED_FILES', 'E2_ANALYSIS_PATTERN', 'E2_FILE_PATTERN')
E2_GATE_PEER = 'scripts/revision_2026_12/e2e_prepare.py'
E2_LAUNCHER = 'scripts/revision_2026_12/run_e2.py'
# Pre-execution amendment (Sections 0.4 and 14): E2_PREPARATION_READINGS of e2_plans.py (read from its syntax tree)
# must be recorded before a study-mode attempt starts: in the committed DEVIATIONS.md by one '### D<n>:' entry with
# its SHA-256 and every reading line verbatim, and in the committed CLARIFICATIONS.md by the same SHA-256 inside the
# section headed E2_SECTION_HEADING (cross-component contract item 2; the heading of e2_plans.E2_SECTION_HEADING).
READINGS_SOURCE = 'scripts/revision_2026_12/e2_plans.py'
READINGS_NAME = 'E2_PREPARATION_READINGS'
DEVIATIONS_FILE = 'protocol/revision_2026-12/DEVIATIONS.md'
CLARIFICATIONS_FILE = 'protocol/revision_2026-12/CLARIFICATIONS.md'
E2_SECTION_HEADING = '## E2 ' + chr(0x2014) + ' Coverage extension (Section 7)'
# Host processes (E2-PR07; cross-component contract item 6): other_revision_processes() of e2_plans.py, imported
# lazily, lists the revision launchers, harnesses and workers outside this process tree; a study-mode run or check
# is refused before anything else is read while it lists any, or when the listing is unavailable.
HOST_RULE = ('E2-PR07: no E2 preparation step starts in study mode while another revision launcher, harness or worker '
             'runs on the host (e2_plans.other_revision_processes; a process whose command line cannot be read counts '
             'as one, and an unavailable listing refuses too)')
PROCESS_FIELDS = ('pid', 'script', 'name', 'reason')
PARTIAL_OUTPUT_RULE = ('final outputs written by an attempt that did not complete are renamed to '
                       '<stem>_attempt<N><suffix> (content unchanged), so that a technical retry starts from clean '
                       'canonical names')
E2C_HASH_BINDINGS = ('REVISION_PROTOCOL.md Appendix C.3', 'revision_protocol.json appendix_C_input_hashes C.3',
                     'protocol/sources/heldout_clinical/crop_receipt.json',
                     'protocol/sources/heldout_clinical/selected_source_eligibility.json', 'PRIV/selected_inputs.jsonl')
E2D_HASH_BINDINGS = ('REVISION_PROTOCOL.md Appendix C.3', 'revision_protocol.json appendix_C_input_hashes C.3')
INSPECTION_SCOPE = ('Source headers, finite values and selected-label occupancy only; no transformations, '
                    'RadAccord decisions or native feature outcomes.')
FLAG_REFERENCE = 'REVISION_PROTOCOL.md Section 3 item 2 and Section 7.5; Appendix B.2'
# Source states before any output: these refuse the launch; the unavailable ones only without
# --record-unavailable-sources.
BLOCKING_SOURCE_STATES = ('sha256_mismatch', 'outside_collection_folder')
UNAVAILABLE_SOURCE_STATES = ('missing', 'unreadable')
# Exception types of an infrastructure failure: the built-in OSError subclasses, gzip.BadGzipFile (an OSError),
# MemoryError and KeyboardInterrupt. A replica that failed with one of them is a technical failure; a run that
# ended with one of them admits a technical retry.
INFRASTRUCTURE_EXCEPTIONS = frozenset(
    {name for name, value in vars(builtins).items() if isinstance(value, type) and issubclass(value, OSError)}
    | {'BadGzipFile', 'MemoryError', 'KeyboardInterrupt'})
RETRYABLE_STOP_CODES = ('frozen_10mm_replication_not_established',)
RETRY_REASON = re.compile(r'[a-z][a-z0-9_]{0,39}')
TECHNICAL_RETRY_RULE = ('REVISION_PROTOCOL.md Section 1.5 item 2: technical retry after an infrastructure failure '
                        'unrelated to the unit, with identical inputs, code and configuration; earlier attempts are '
                        'retained')
ATTEMPT_FOLDER = re.compile(r'preparation(?:_attempt([2-9]|[1-9][0-9]+))?')
ATTEMPT_PUBLIC = re.compile(r'prepare_(?:preflight|record)(?:_attempt([2-9]|[1-9][0-9]+))?\.json')

IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}')
BASENAME = re.compile(r'[A-Za-z][A-Za-z0-9]*_[0-9]+\.nii\.gz')
HEX64 = re.compile(r'[0-9a-f]{64}')
PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/|file:')     # as run_e2.PATH_PATTERN
C3_ROW = re.compile(r'\| (Task[0-9]{2}_[A-Za-z0-9]+) \| ([0-9]+) \| ([A-Za-z][A-Za-z0-9]*_[0-9]+) \| (yes|no) \| '
                    r'`([0-9a-f]{64})` \| `([0-9a-f]{64})` \|')
C2_ROW = re.compile(r'\| (Task[0-9]{2}_[A-Za-z0-9]+_[A-Za-z][A-Za-z0-9]*_[0-9]+) \| `([0-9a-f]{64})` \| '
                    r'`([0-9a-f]{64})` \|')
TABLE_DATA_ROW = re.compile(r'\| Task[0-9]{2}_')
PRIVATE_RECORD_ROW = re.compile(r'`(PRIV/[A-Za-z0-9_./-]+)` `([0-9a-f]{64})`')
B2_LINE = re.compile(r'- \*\*(Heart|Lung) \(([0-9]+)\):\*\* (.+)')
B2_FLAG = chr(0x2020)                                            # the dagger that marks a flagged unit in Appendix B.2
B2_ITEM = re.compile('([0-9]+) ([A-Za-z][A-Za-z0-9]*_[0-9]+)(' + B2_FLAG + '?)')
B2_COLLECTIONS = {'Heart': 'Task02_Heart', 'Lung': 'Task06_Lung'}
TWIN_B2_COLLECTIONS = {'heart': 'Task02_Heart', 'lung': 'Task06_Lung'}

REPLICATION_FIELDS = ('id', 'task', 'selection_rank', 'source_image_sha256', 'source_mask_sha256', 'source_eligible',
                      'exclusion_reasons', 'status', 'lower_index', 'upper_index_exclusive', 'context_mm',
                      'original_shape', 'crop_shape', 'label')
REPLICATION_VERIFICATION_FIELDS = {
    'image_verification': ('decoded_array_equal', 'decoded_dtype_equal', 'geometry_tolerance_mm'),
    'mask_verification': ('decoded_array_equal', 'decoded_dtype_equal', 'geometry_tolerance_mm',
                          'selected_roi_voxels_before', 'selected_roi_voxels_after', 'selected_roi_completely_retained'),
}
REPLICATION_SUMMARY = ('outcome', 'record_fields_equal', 'record_identical', 'image_sha256_equal', 'mask_sha256_equal')
CROP_FIELDS = ('status', 'lower_index', 'upper_index_exclusive', 'context_mm', 'original_shape', 'crop_shape', 'label',
               'image_verification', 'mask_verification', 'exception_type', 'reason_code')
ENTRY_KEYS = ('id', 'collection', 'source_basename', 'modality', 'selection_rank', 'context_mm', 'image', 'mask',
              'image_sha256', 'mask_sha256', 'source_image_sha256', 'source_mask_sha256', 'eligible', 'reason_code',
              'labels', 'verification')
_MISSING = object()


class Refusal(Exception):
    """A required check failed or the run had to stop; code is a short public reason code, detail is path-free;
    record, if given, is a path-free dictionary printed with the refusal (the processes of a host refusal)."""

    def __init__(self, code, detail=None, record=None):
        super().__init__(code if detail is None else f'{code}: {detail}')
        self.code, self.detail, self.record = code, detail, record


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def json_safe(value):
    """Plain JSON types; NumPy scalars become Python numbers, non-finite floats become their repr."""
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return repr(value)
    return value


def _rename_new(temporary, path, attempts=40):
    """os.rename to a name that does not exist yet (on Windows it refuses an existing name). A PermissionError
    from a file briefly held by another process, such as a virus scanner, is waited out; the file is unchanged."""
    for attempt in range(attempts):
        try:
            os.rename(temporary, path)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(0.25)


def write_new_text(path, text):
    """Write once and never in place: the text goes to a new temporary file in the same folder, is flushed to disk
    and is then renamed, so the final name only ever holds complete content. An existing file is refused."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(f'{path.name} already exists')
    temporary = path.with_name(f'{path.name}.{os.getpid()}.{secrets.token_hex(4)}.partial')
    with temporary.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    _rename_new(temporary, path)


def write_new_json(path, value):
    write_new_text(path, json.dumps(value, indent=1, allow_nan=False) + '\n')


def refusal_record(refusal):
    return {'code': refusal.code, 'detail': refusal.detail}


def inside(path, root):
    return Path(path).resolve().is_relative_to(Path(root).resolve())


def power_state():
    """Section 1.5 item 7 fields (preflight.power_state); descriptive only, never a reason to stop."""
    try:
        return revision_preflight.power_state()
    except Exception as error:
        return {'utc': now(), 'available': False, 'error_type': type(error).__name__}


def mode(config):
    return 'study' if config['real'] else 'selftest'


def source_labels(config, attempt):
    """Carried in every source's verification, since the shared manifest has exactly five top-level keys."""
    return {'label': LABEL, 'protocol_id': PROTOCOL_ID, 'protocol_section': PROTOCOL_SECTIONS[config['arm']],
            'mode': mode(config), 'preparation_attempt': attempt}


# Configuration --------------------------------------------------------------------------------------------------

def make_config(arm, *, real, priv, records, private_base, public_dir, e2d_counts, training_pairs, write_roots,
                run_preflight, private_markers=(), technical_retry=None, record_unavailable_sources=False,
                host_processes=None):
    """records: {key: {'name': symbolic name, 'path': Path, 'sha256': expected}} for every key of
    PUBLIC_RECORDS and PRIVATE_RECORDS. write_roots: {'private': root of private outputs, 'public': root of
    public outputs, 'forbidden': roots no private output may enter}. run_preflight() returns
    (passed, public record, private record). technical_retry: None, or {'of_preflight_sha256': SHA-256 of the
    previous attempt's public preflight record, 'reason': short lower-case code}. record_unavailable_sources:
    sources missing or unreadable at launch are handled per unit by the frozen rules instead of refusing.
    host_processes: None (no host check; self-test), or a callable returning the other revision processes on the
    host (a list of dictionaries) or None when the listing is unavailable; study mode always has one."""
    if arm not in PROTOCOL_SECTIONS or set(records) != set(PUBLIC_RECORDS) | set(PRIVATE_RECORDS):
        raise ValueError('Unknown arm or incomplete record list.')
    if host_processes is not None and not callable(host_processes):
        raise ValueError('host_processes must be None or callable.')
    if real and host_processes is None:
        raise ValueError('A study configuration requires the host process check.')
    if technical_retry is not None and (
            not isinstance(technical_retry, dict) or set(technical_retry) != {'of_preflight_sha256', 'reason'} or
            not isinstance(technical_retry['of_preflight_sha256'], str) or
            not HEX64.fullmatch(technical_retry['of_preflight_sha256']) or
            not isinstance(technical_retry['reason'], str) or not RETRY_REASON.fullmatch(technical_retry['reason'])):
        raise Refusal('technical_retry_arguments', 'a SHA-256 and a short lower-case reason code are required')
    return {'arm': arm, 'real': bool(real), 'priv': Path(priv), 'records': records,
            'private_base': Path(private_base), 'public_dir': Path(public_dir), 'e2d_counts': dict(e2d_counts),
            'training_pairs': dict(training_pairs), 'write_roots': write_roots, 'run_preflight': run_preflight,
            'private_markers': [str(Path(marker)) for marker in private_markers],
            'technical_retry': None if technical_retry is None else dict(technical_retry),
            'record_unavailable_sources': bool(record_unavailable_sources), 'host_processes': host_processes}


def real_config(arm, roots_path, technical_retry=None, record_unavailable_sources=False):
    """The study configuration: frozen records in this repository, sources and records in PRIV, outputs in
    REVPRIV/<arm> and results/revision_2026_12/<arm>. Refused before anything is written unless the interpreter
    is ENV_ORACLE, run with -I -B -X utf8, and the roots manifest has the SHA-256 bound in revision_freeze.json
    (itself checked), so that every destination comes from the frozen roots manifest."""
    if not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
        raise Refusal('interpreter_flags', 'run with python -I -B -X utf8')
    roots_path = Path(roots_path).resolve()
    try:
        freeze_bytes = (ROOT / REVISION_FREEZE[0]).read_bytes()
        roots_bytes = roots_path.read_bytes()
    except OSError as error:
        raise Refusal('roots_or_freeze_unreadable', type(error).__name__) from None
    if sha256_bytes(freeze_bytes) != REVISION_FREEZE[1]:
        raise Refusal('revision_freeze_sha256_differs')
    try:
        bound = json.loads(freeze_bytes.decode('utf-8'))['private_roots_manifest']['sha256']
    except (ValueError, KeyError, TypeError) as error:
        raise Refusal('revision_freeze_unreadable', type(error).__name__) from None
    if sha256_bytes(roots_bytes) != bound:
        raise Refusal('roots_manifest_sha256_differs_from_freeze')
    try:
        roots = json.loads(roots_bytes.decode('utf-8'))
        named = {key: Path(value) for key, value in roots['roots'].items()}
        oracle = roots['environments'][ORACLE]
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise Refusal('roots_manifest_unreadable', type(error).__name__) from None
    if named.get('CLONE') is None or named['CLONE'].resolve() != ROOT:
        raise Refusal('roots_clone_is_not_this_repository')
    if any(key not in named for key in ('PRIV', 'REVPRIV')):
        raise Refusal('roots_manifest_incomplete')
    try:
        interpreter = os.path.samefile(sys.executable, oracle)
    except (OSError, TypeError, ValueError):
        interpreter = False
    if not interpreter:
        raise Refusal('interpreter_is_not_ENV_ORACLE')
    priv = named['PRIV']
    records = {key: {'name': relative, 'path': ROOT / relative, 'sha256': expected}
               for key, (relative, expected) in PUBLIC_RECORDS.items()}
    records.update({key: {'name': symbolic, 'path': priv.joinpath(*PurePosixPath(symbolic).parts[1:]),
                          'sha256': expected} for key, (symbolic, expected) in PRIVATE_RECORDS.items()})
    public_dir = ROOT / 'results' / 'revision_2026_12' / arm
    forbidden = [named[key] for key in ('CLONE', 'PRIV', 'UPG', 'VAL', 'REPO', 'INTL', 'REVENV') if key in named]
    return make_config(arm, real=True, priv=priv, records=records, private_base=named['REVPRIV'] / arm,
                       public_dir=public_dir, e2d_counts=E2D_COUNTS, training_pairs=TRAINING_PAIRS,
                       write_roots={'private': named['REVPRIV'], 'public': public_dir, 'forbidden': forbidden},
                       run_preflight=lambda: real_preflight(roots_path, arm, oracle),
                       private_markers=list(named.values()), technical_retry=technical_retry,
                       record_unavailable_sources=record_unavailable_sources,
                       host_processes=e2_plans_revision_processes)


def gate_constants(path):
    """The literals of E2_GATE_NAMES in a preparer, read from its syntax tree (the file is not imported); None if
    the file cannot be read or does not define each of them once as a literal."""
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    except (OSError, SyntaxError, ValueError):
        return None
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in E2_GATE_NAMES:
            if node.targets[0].id in values:
                return None
            try:
                values[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError, RecursionError):
                return None
    return values if set(values) == set(E2_GATE_NAMES) else None


def launcher_code(path):
    """E2_CODE of run_e2.py, read from its syntax tree (not imported): a literal list of repository-relative files,
    or tuple(f'{CODE_DIRECTORY}/{name}' for name in (...)) with CODE_DIRECTORY a literal; None otherwise."""
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    except (OSError, SyntaxError, ValueError):
        return None
    assigned = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            assigned.setdefault(node.targets[0].id, []).append(node.value)

    def literal(node):
        try:
            return ast.literal_eval(node)
        except (ValueError, TypeError, SyntaxError, RecursionError):
            return None
    if len(assigned.get('E2_CODE', [])) != 1:
        return None
    value = assigned['E2_CODE'][0]
    files = literal(value)
    if isinstance(files, (list, tuple)) and files and all(isinstance(item, str) for item in files):
        return tuple(files)
    if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == 'tuple' and
            len(value.args) == 1 and not value.keywords and isinstance(value.args[0], ast.GeneratorExp) and
            len(value.args[0].generators) == 1):
        return None
    loop, element = value.args[0].generators[0], value.args[0].elt
    names = literal(loop.iter)
    if loop.ifs or loop.is_async or not isinstance(loop.target, ast.Name) or not isinstance(names, (list, tuple)) or \
            not names or not all(isinstance(item, str) for item in names) or \
            not (isinstance(element, ast.JoinedStr) and len(element.values) == 3):
        return None
    first, middle, last = element.values
    if not (isinstance(first, ast.FormattedValue) and isinstance(first.value, ast.Name) and first.conversion == -1 and
            first.format_spec is None and isinstance(middle, ast.Constant) and middle.value == '/' and
            isinstance(last, ast.FormattedValue) and isinstance(last.value, ast.Name) and
            last.value.id == loop.target.id and last.conversion == -1 and last.format_spec is None):
        return None
    directory = assigned.get(first.value.id, [])
    directory = literal(directory[0]) if len(directory) == 1 else None
    if not isinstance(directory, str):
        return None
    return tuple(f'{directory}/{name}' for name in names)


def e2_code_rule(public, peer=None, launcher=None):
    """Section 1.4, stricter reading (E2_REQUIRED_FILES), from the tracked and untracked file lists of the
    revision preflight record; the same gate in e2e_prepare.py and every file of the launcher list run_e2.E2_CODE
    among E2_REQUIRED_FILES (peer, launcher: other files, for the self-test)."""
    public = public if isinstance(public, dict) else {}
    tracked = public.get('code_files_sha256')
    tracked = set(tracked) if isinstance(tracked, dict) else set()
    untracked = public.get('untracked_files_not_part_of_this_run')
    untracked = [str(path) for path in untracked] if isinstance(untracked, list) else []
    missing = sorted(set(E2_REQUIRED_FILES) - tracked)
    analysis = sorted(path for path in tracked if re.fullmatch(E2_ANALYSIS_PATTERN, path))
    uncommitted = sorted(path for path in untracked if re.fullmatch(E2_FILE_PATTERN, path))
    own = {'E2_REQUIRED_FILES': E2_REQUIRED_FILES, 'E2_ANALYSIS_PATTERN': E2_ANALYSIS_PATTERN,
           'E2_FILE_PATTERN': E2_FILE_PATTERN}
    same = gate_constants(ROOT / E2_GATE_PEER if peer is None else peer) == own
    listed = launcher_code(ROOT / E2_LAUNCHER if launcher is None else launcher)
    outside = None if listed is None else sorted(set(listed) - set(E2_REQUIRED_FILES))
    return {'reading': 'REVISION_PROTOCOL.md Section 1.4, stricter reading: this preparation is the first step of '
                       'E2, so all E2 code (the two preparers, e2_plans.py, predict_states.py, run_e2.py and '
                       'analysis/e2_analysis.py, each with its self-test, preflight.py and revision_harness.py) is '
                       'committed before it',
            'required_files': list(E2_REQUIRED_FILES), 'required_files_not_committed': missing,
            'analysis_scripts_committed': analysis, 'e2_files_not_committed': uncommitted,
            'same_gate_as': E2_GATE_PEER, 'same_gate': same,
            'launcher_code_files': None if listed is None else list(listed),
            'launcher_code_files_not_required': outside,
            'passed': not missing and bool(analysis) and not uncommitted and same and outside == []}


def preparation_readings(path=None):
    """E2_PREPARATION_READINGS of e2_plans.py, read from its syntax tree (not imported); None if unreadable."""
    try:
        tree = ast.parse(Path(ROOT / READINGS_SOURCE if path is None else path).read_text(encoding='utf-8'))
    except (OSError, SyntaxError, ValueError):
        return None
    values = [node.value for node in tree.body if isinstance(node, ast.Assign) and len(node.targets) == 1
              and isinstance(node.targets[0], ast.Name) and node.targets[0].id == READINGS_NAME]
    if len(values) != 1:
        return None
    try:
        readings = ast.literal_eval(values[0])
    except (ValueError, TypeError, SyntaxError, RecursionError):
        return None
    if not isinstance(readings, tuple) or not readings or not all(
            isinstance(entry, dict) and set(entry) == {'id', 'sections', 'rule'} and
            all(isinstance(value, str) for value in entry.values()) for entry in readings):
        return None
    return readings


def readings_sha256(readings):
    """SHA-256 of the canonical JSON of the readings (cross-component contract item 2, as e2_plans.readings_sha256)."""
    text = json.dumps(list(readings), sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return sha256_bytes(text.encode('utf-8'))


def reading_lines(readings):
    """The line of each reading in its DEVIATIONS.md entry, as e2_plans.py --print-amendment prints it."""
    return [f"  - {entry['id']} (Section {entry['sections']}): {entry['rule']}" for entry in readings]


def deviation_block(text, identifier):
    """The text of the single '### D<k>:' entry of DEVIATIONS.md (up to the next heading of level 1 to 3, as
    e2_plans.deviation_block), or None."""
    starts = [match for match in re.finditer(r'^### (D[0-9]+):', text, re.MULTILINE) if match.group(1) == identifier]
    if len(starts) != 1:
        return None
    following = re.compile(r'^#{1,3} ', re.MULTILINE).search(text, starts[0].end())
    return text[starts[0].start():following.start() if following else len(text)]


def amendment_recorded(text, readings, digest):
    """The D<n> of the single '### D<n>:' entry of DEVIATIONS.md that contains digest and every reading verbatim as
    whole lines (a reading whose rule has sub-bullets as those consecutive whole lines; cross-component contract item
    2, as e2_plans.amendment_recorded); None otherwise."""
    text = text or ''
    expected = reading_lines(readings)
    found = []
    for identifier in dict.fromkeys(re.findall(r'^### (D[0-9]+):', text, re.MULTILINE)):
        block = deviation_block(text, identifier)
        if block is not None and digest in block:
            lines = '\n' + '\n'.join(block.splitlines()) + '\n'
            if all(f'\n{line}\n' in lines for line in expected):
                found.append(identifier)
    return found[0] if len(found) == 1 else None


def clarification_section(text):
    """The E2 section of CLARIFICATIONS.md (cross-component contract item 2, as e2_plans.clarification_section): the
    lines from the single line equal to E2_SECTION_HEADING to the next line that equals '---' or starts with '## '
    (not included); None unless exactly one line equals the heading. Later sections are never searched."""
    lines = (text or '').splitlines()
    starts = [index for index, line in enumerate(lines) if line == E2_SECTION_HEADING]
    if len(starts) != 1:
        return None
    end = next((index for index in range(starts[0] + 1, len(lines))
                if lines[index] == '---' or lines[index].startswith('## ')), len(lines))
    return '\n'.join(lines[starts[0]:end]) + '\n'


def read_deviations():
    """The committed DEVIATIONS.md (preflight requires the protocol folder to equal HEAD)."""
    try:
        return (ROOT / DEVIATIONS_FILE).read_text(encoding='utf-8')
    except OSError:
        return ''


def read_clarifications():
    """The committed CLARIFICATIONS.md (preflight requires the protocol folder to equal HEAD)."""
    try:
        return (ROOT / CLARIFICATIONS_FILE).read_text(encoding='utf-8')
    except OSError:
        return ''


def readings_rule(deviations_text, path=None):
    """Pre-execution amendment (Sections 0.4 and 14): DEVIATIONS.md holds exactly one '### D<n>:' entry with the
    SHA-256 of E2_PREPARATION_READINGS and every reading line verbatim (e2_plans.py --print-amendment)."""
    readings = preparation_readings(path)
    digest = None if readings is None else readings_sha256(readings)
    recorded = None if readings is None else amendment_recorded(deviations_text, readings, digest)
    return {'reading': 'E2_PREPARATION_READINGS of e2_plans.py, recorded in DEVIATIONS.md as a pre-execution amendment: '
                       'one entry with their SHA-256 and every reading line verbatim (print it with e2_plans.py '
                       '--print-amendment)',
            'readings_sha256': digest, 'entries': None if readings is None else [entry['id'] for entry in readings],
            'file': DEVIATIONS_FILE, 'recorded_in': recorded, 'passed': recorded is not None}


def clarifications_rule(clarifications_text, path=None):
    """Pre-execution amendment (Sections 0.4 and 14): the SHA-256 of E2_PREPARATION_READINGS lies inside the section
    of CLARIFICATIONS.md headed E2_SECTION_HEADING (clarification_section)."""
    readings = preparation_readings(path)
    digest = None if readings is None else readings_sha256(readings)
    section = clarification_section(clarifications_text)
    return {'reading': 'the SHA-256 of E2_PREPARATION_READINGS inside the section of CLARIFICATIONS.md headed exactly '
                       f"'{E2_SECTION_HEADING}' (one such line; the section runs to the next line that equals '---' or "
                       "starts with '## ')",
            'readings_sha256': digest, 'file': CLARIFICATIONS_FILE, 'section_heading': E2_SECTION_HEADING,
            'section_found': section is not None,
            'passed': digest is not None and section is not None and digest in section}


def real_preflight(roots_path, arm, oracle):
    """preflight.py checks (freeze, roots manifest, tag and RFC 3161 timestamp files, checker files, ENV_ORACLE
    inventory, committed code with E2_REQUIRED_FILES; tracked protocol files equal to HEAD), the E2 code rule, the
    pre-execution amendment (DEVIATIONS.md holds the entry with the SHA-256 of E2_PREPARATION_READINGS and every
    reading line, and the E2 section of CLARIFICATIONS.md holds that SHA-256) and that this process runs in
    ENV_ORACLE. Git runs read-only, without optional index locks."""
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    try:
        passed, public, private = revision_preflight.preflight(roots_path, f'{arm}-preparation', [ORACLE],
                                                               [ROOT / relative for relative in E2_REQUIRED_FILES])
    except Exception as error:
        passed, public, private = False, {'error_type': type(error).__name__}, {'error': traceback.format_exc()}
    try:
        interpreter = os.path.samefile(sys.executable, oracle)
    except OSError:
        interpreter = False
    rule = e2_code_rule(public)
    readings = readings_rule(read_deviations())
    clarifications = clarifications_rule(read_clarifications())
    return (bool(passed) and interpreter and rule['passed'] and readings['passed'] and clarifications['passed'],
            {'checks': public, 'interpreter_is_ENV_ORACLE': interpreter, 'e2_code_rule': rule,
             'preparation_readings': readings, 'preparation_clarifications': clarifications},
            {'checks': private, 'interpreter': sys.executable})


# Host processes (E2-PR07) --------------------------------------------------------------------------------------

def e2_plans_revision_processes(listing=None, own_pid=None):
    """other_revision_processes() of e2_plans.py, imported lazily (standard library, same folder; cross-component
    contract item 6): the revision launchers, harnesses and workers outside this process tree, a process whose
    command line cannot be read included; None if the host process listing is unavailable."""
    import e2_plans  # noqa: PLC0415  (lazy: only a study-mode run or check lists the host processes)
    return e2_plans.other_revision_processes(listing=listing, own_pid=own_pid)


def process_entry(item):
    """A path-free record of one listed process: its process id and the script, name and reason fields the listing
    gives, each reduced to its last path component."""
    item = item if isinstance(item, dict) else {}
    pid = item.get('pid')
    entry = {'pid': pid if isinstance(pid, int) and not isinstance(pid, bool) else None}
    for key in PROCESS_FIELDS[1:]:
        value = item.get(key)
        if isinstance(value, str):
            value = re.split(r'[\\/]', value)[-1][:120]
            entry[key] = 'withheld' if PATH_PATTERN.search(value) else value
    return entry


def host_check(config):
    """None when the configuration has no host check (a self-test without an injected listing); otherwise the
    path-free record {'checked', 'passed', 'code', 'count', 'processes', ...}. Refusal codes: other_revision_processes,
    host_process_listing_unavailable, host_process_check_unavailable (the listing could not be obtained, for example
    e2_plans.py could not be imported)."""
    provider = config.get('host_processes')
    if provider is None:
        return None
    base = {'checked': True, 'rule': HOST_RULE, 'utc': now()}
    try:
        listing = provider()
    except Exception as error:  # noqa: BLE001  (any failure to list the host processes refuses)
        return {**base, 'passed': False, 'code': 'host_process_check_unavailable', 'error_type': type(error).__name__,
                'count': None, 'processes': None}
    if listing is None:
        return {**base, 'passed': False, 'code': 'host_process_listing_unavailable', 'error_type': None,
                'count': None, 'processes': None}
    if not isinstance(listing, (list, tuple)):
        return {**base, 'passed': False, 'code': 'host_process_check_unavailable',
                'error_type': type(listing).__name__, 'count': None, 'processes': None}
    processes = [process_entry(item) for item in listing]
    return {**base, 'passed': not processes, 'code': 'other_revision_processes' if processes else None,
            'error_type': None, 'count': len(processes), 'processes': processes}


def host_detail(host):
    """The path-free detail of a host refusal."""
    if host['code'] == 'other_revision_processes':
        listed = ', '.join(f"{entry.get('script') or entry.get('name') or 'unknown'} (pid {entry.get('pid')})"
                           for entry in host['processes'])
        return f'other revision processes run on the host: {listed}; E2 preparation starts only when none runs'
    if host['code'] == 'host_process_listing_unavailable':
        return 'the host process listing is unavailable, so no other revision process can be excluded'
    return f"the host processes could not be listed ({host.get('error_type')})"


def host_printed(host):
    """The path-free fields of a host refusal that the command prints."""
    return {'host_processes': {key: host[key] for key in ('count', 'processes', 'error_type', 'rule')},
            'arm_outputs_written': False}


def refuse_host(config, host):
    """A study-mode run refused at the host check, before any record, source, attempt or code was read: the path-free
    refusal record goes to REVPRIV/<arm>/preparation_refusals/; no output of the arm is written, so the first attempt
    (or the technical retry) can still start once no other revision process runs."""
    arm = config['arm']
    paths = destinations(config)
    guard_destinations(config, paths)
    detail = host_detail(host)
    record = {'schema': REFUSAL_SCHEMA, 'protocol_id': PROTOCOL_ID, 'arm': arm, 'protocol_section': PROTOCOL_SECTIONS[arm],
              'label': LABEL, 'selftest': not config['real'], 'mode': mode(config), 'checked_utc': host['utc'],
              'host_processes': host, 'checks': {'no_other_revision_process_at_start': False}, 'passed': False,
              'not_checked': 'records, sources, attempts, code and the revision preflight (refused at the host check, '
                             'before any of them was read)',
              'refused': {'code': host['code'], 'detail': detail}}
    ensure_path_free(record, config)
    paths['refusals'].mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    name = f'refused_{stamp}_{os.getpid()}.json'
    write_new_json(paths['refusals'] / name, record)
    print(json.dumps({'arm': arm, 'refused': host['code'], 'detail': detail, **host_printed(host),
                      'record': f"{paths['refusals'].name}/{name}"}), flush=True)
    return 2


def attempt_names(attempt):
    """(private folder, public preflight record, public run record) of an attempt."""
    if attempt == 1:
        return 'preparation', 'prepare_preflight.json', 'prepare_record.json'
    return (f'preparation_attempt{attempt}', f'prepare_preflight_attempt{attempt}.json',
            f'prepare_record_attempt{attempt}.json')


def destinations(config, attempt=1):
    folder, preflight_name, record_name = attempt_names(attempt)
    return {'preparation': config['private_base'] / folder,
            'manifest': config['private_base'] / 'prepared_manifest.json',
            'refusals': config['private_base'] / 'preparation_refusals',
            'public_receipt': config['public_dir'] / 'prepared_receipt.json',
            'public_preflight': config['public_dir'] / preflight_name,
            'public_record': config['public_dir'] / record_name}


def guard_destinations(config, paths):
    """Private outputs inside the private root and outside every forbidden root; public outputs inside the
    public root. Writes nothing."""
    roots = config['write_roots']
    for key in ('preparation', 'manifest', 'refusals'):
        if not inside(paths[key], roots['private']) or any(inside(paths[key], root) for root in roots['forbidden']):
            raise Refusal('private_destination_not_allowed', key)
    for key in ('public_receipt', 'public_preflight', 'public_record'):
        if not inside(paths[key], roots['public']):
            raise Refusal('public_destination_not_allowed', key)


def check_destinations(config, attempt=1, renaming=()):
    """guard_destinations(); none of the attempt's outputs and neither final output may exist yet, apart from the
    final outputs of the previous attempt that a technical retry renames before it writes anything (renaming)."""
    paths = destinations(config, attempt)
    guard_destinations(config, paths)
    existing = sorted(key for key, path in paths.items()
                      if key != 'refusals' and key not in renaming and path.exists())
    if existing:
        raise Refusal('outputs_exist', ','.join(existing))
    return paths


def attempt_labelled(path, attempt):
    """<stem>_attempt<N><suffix>: the name a final output written by attempt N keeps when the attempt did not
    complete."""
    path = Path(path)
    return path.with_name(f'{path.stem}_attempt{attempt}{path.suffix}')


def rename_partial_outputs(paths, attempt):
    """After an attempt that did not complete: every final output under its canonical name (none existed when the
    attempt started, so each was written by it) is renamed to <stem>_attempt<N><suffix>, content unchanged.
    Returns the path-free list of the renames; a rename that fails is listed with its error type."""
    renamed = []
    for key in ('public_receipt', 'manifest'):
        path, target = paths[key], attempt_labelled(paths[key], attempt)
        if not path.exists():
            continue
        entry = {'output': path.name, 'renamed_to': target.name, 'sha256': None, 'error_type': None}
        try:
            entry['sha256'] = sha256_file(path)
            if target.exists():
                raise FileExistsError(target.name)
            _rename_new(path, target)
        except OSError as error:
            entry['renamed_to'], entry['error_type'] = None, type(error).__name__
        renamed.append(entry)
    return renamed


def rename_previous_partial_outputs(renames):
    """A technical retry, after its checks passed and before it writes anything: the final outputs the previous
    attempt left under their canonical names (planned by resolve_attempt) are renamed; a failure refuses the retry."""
    for source, target in renames:
        try:
            if target.exists():
                raise FileExistsError(target.name)
            _rename_new(source, target)
        except OSError as error:
            raise Refusal('partial_output_rename_failed', f'{Path(source).name}: {type(error).__name__}') from None


def existing_attempts(config):
    """Numbers of the attempts whose private folder or public records exist; they must run 1, 2, ... without gap."""
    numbers = set()
    for folder, pattern in ((config['private_base'], ATTEMPT_FOLDER), (config['public_dir'], ATTEMPT_PUBLIC)):
        if folder.is_dir():
            for path in folder.iterdir():
                match = pattern.fullmatch(path.name)
                if match:
                    numbers.add(int(match[1]) if match[1] else 1)
    ordered = sorted(numbers)
    if ordered != list(range(1, len(ordered) + 1)):
        raise Refusal('attempt_records_not_contiguous', ','.join(map(str, ordered)))
    return ordered


def retryable(stop):
    return (stop.get('code') == 'unexpected_exception' and stop.get('detail') in INFRASTRUCTURE_EXCEPTIONS) or \
        stop.get('code') in RETRYABLE_STOP_CODES


def resolve_attempt(config):
    """(attempt number, public technical-retry record or None, previous attempt's code, records, configuration and
    planned renames, or None). A first attempt requires that no attempt and no final output exists. A technical retry
    requires an unfinished previous attempt (no manifest, the signal of completion) whose public preflight record has
    the given SHA-256 and passed, whose folder is kept, and whose end was an infrastructure failure: no run record,
    or a retryable stop. A public receipt that this attempt left without its manifest (it ended before it could
    rename it, as after a power loss) is planned to be renamed to prepared_receipt_attempt<N>.json."""
    attempts = existing_attempts(config)
    current = destinations(config)
    final = [key for key in ('manifest', 'public_receipt') if current[key].exists()]
    retry = config['technical_retry']
    if retry is None:
        if attempts or final:
            raise Refusal('outputs_exist', ','.join(final + [f'attempt{number}' for number in attempts]))
        return 1, None, None
    if 'manifest' in final:
        raise Refusal('technical_retry_not_allowed', 'preparation_completed')
    if not attempts:
        raise Refusal('technical_retry_not_allowed', 'no_previous_attempt')
    previous = attempts[-1]
    paths = destinations(config, previous)
    try:
        data = paths['public_preflight'].read_bytes()
    except OSError:
        raise Refusal('technical_retry_not_allowed', 'previous_preflight_record_missing') from None
    if sha256_bytes(data) != retry['of_preflight_sha256']:
        raise Refusal('technical_retry_hash_differs', paths['public_preflight'].name)
    if not paths['preparation'].is_dir():
        raise Refusal('technical_retry_not_allowed', 'previous_attempt_folder_missing')
    record_path = paths['preparation'] / 'preparation_record.json'
    try:
        preflight = json.loads(data.decode('utf-8'))
        record = json.loads(record_path.read_text(encoding='utf-8')) if record_path.exists() else None
        public_record = json.loads(paths['public_record'].read_text(encoding='utf-8')) \
            if paths['public_record'].exists() else None
    except (OSError, ValueError) as error:
        raise Refusal('technical_retry_not_allowed', 'previous_records_unreadable_' + type(error).__name__) from None
    if not isinstance(preflight, dict) or preflight.get('passed') is not True or preflight.get('arm') != config['arm'] \
            or preflight.get('attempt') != previous or preflight.get('selftest') != (not config['real']):
        raise Refusal('technical_retry_not_allowed', 'previous_preflight_not_passed')
    if record is None:
        if public_record is not None:
            raise Refusal('technical_retry_not_allowed', 'previous_private_run_record_missing')
        outcome, stop = 'no_run_record', None
    else:
        outcome = record.get('outcome') if isinstance(record, dict) else None
        stop = record.get('stop') if isinstance(record, dict) and isinstance(record.get('stop'), dict) else {}
        public_stop = public_record.get('stop') if isinstance(public_record, dict) else None
        if outcome != 'stopped' or record.get('attempt') != previous or not retryable(stop) or (
                public_record is not None and (
                    not isinstance(public_record, dict) or public_record.get('outcome') != outcome or
                    not isinstance(public_stop, dict) or public_stop.get('code') != stop.get('code'))):
            raise Refusal('technical_retry_not_allowed', f"previous_outcome_{outcome}_{stop.get('code')}")
    renames, renamed = [], []
    if final:
        # Only the public receipt (written first) exists: the previous attempt ended between its two final writes.
        source = current['public_receipt']
        target = attempt_labelled(source, previous)
        if target.exists():
            raise Refusal('technical_retry_not_allowed', 'partial_output_rename_target_exists')
        try:
            digest = sha256_file(source)
        except OSError as error:
            raise Refusal('technical_retry_not_allowed', 'partial_output_unreadable_' + type(error).__name__) from None
        renames.append((source, target))
        renamed.append({'output': source.name, 'renamed_to': target.name, 'sha256': digest, 'of_attempt': previous})
    public = {'of_attempt': previous, 'of_preflight_record': paths['public_preflight'].name,
              'of_preflight_sha256': retry['of_preflight_sha256'],
              'of_run_record_sha256': sha256_file(record_path) if record is not None else None,
              'of_public_run_record_sha256': sha256_file(paths['public_record']) if public_record is not None else None,
              'of_outcome': outcome, 'of_stop': stop, 'reason': retry['reason'], 'rule': TECHNICAL_RETRY_RULE,
              'partial_outputs_renamed': renamed, 'partial_output_rule': PARTIAL_OUTPUT_RULE}
    internal = {'code_sha256': preflight.get('code_sha256'), 'records_sha256': preflight.get('records_sha256'),
                'record_unavailable_sources': preflight.get('record_unavailable_sources'), 'renames': renames}
    return previous + 1, public, internal


def ensure_path_free(value, config):
    text = json.dumps(value, allow_nan=False)
    folded = text.casefold()
    markers = [json.dumps(marker)[1:-1].casefold() for marker in config['private_markers']]
    if PATH_PATTERN.search(text) or any(marker and marker in folded for marker in markers):
        raise Refusal('public_record_contains_a_path')


# Frozen code and records ----------------------------------------------------------------------------------------

def load_frozen_code(arm):
    """Compile each frozen file from the bytes whose SHA-256 was checked; the files are never edited or copied."""
    modules = {}
    for key, (relative, expected) in FROZEN_CODE.items():
        if key == 'selector' and arm != 'E2d':
            continue
        path = ROOT / relative
        data = path.read_bytes()
        if sha256_bytes(data) != expected:
            raise Refusal('frozen_code_sha256_mismatch', relative)
        spec = importlib.util.spec_from_file_location(f'e2_frozen_{path.stem}', path)
        module = importlib.util.module_from_spec(spec)
        exec(compile(data, str(path), 'exec', dont_inherit=True), module.__dict__)
        modules[key] = module
    return modules


def code_hashes(arm):
    files = list(CODE_FILES) + [FROZEN_CODE['crops'][0]] + ([FROZEN_CODE['selector'][0]] if arm == 'E2d' else [])
    return {relative: sha256_file(ROOT / relative) for relative in files}


def record_hashes(config):
    observed = {}
    for record in config['records'].values():
        try:
            observed[record['name']] = sha256_file(record['path'])
        except OSError:
            observed[record['name']] = None
    return observed


def read_record(config, key):
    record = config['records'][key]
    try:
        data = Path(record['path']).read_bytes()
    except OSError:
        raise Refusal('record_unreadable', record['name']) from None
    if sha256_bytes(data) != record['sha256']:
        raise Refusal('record_sha256_mismatch', record['name'])
    return data


def markdown_section(text, prefix):
    lines = text.splitlines()
    starts = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(starts) != 1:
        raise Refusal('protocol_section_not_unique', prefix.strip())
    start = starts[0]
    end = next((index for index in range(start + 1, len(lines))
                if lines[index].startswith('## ') or lines[index].startswith('### ')), len(lines))
    return lines[start + 1:end]


def appendix_c3(twin, markdown, config):
    """Appendix C.3 rows {(task, source): {rank, frozen_selected, image_sha256, label_sha256}}; both files agree."""
    section = markdown_section(markdown, '### C.3 ')
    from_markdown = {}
    data_rows = [line for line in section if TABLE_DATA_ROW.match(line)]
    for line in data_rows:
        match = C3_ROW.fullmatch(line)
        if not match or (match[1], match[3]) in from_markdown:
            raise Refusal('appendix_c3_markdown_row', line[:40])
        from_markdown[(match[1], match[3])] = {'rank': int(match[2]), 'frozen_selected': match[4] == 'yes',
                                               'image_sha256': match[5], 'label_sha256': match[6]}
    from_twin = {}
    for row in twin['appendix_C_input_hashes']['C.3_heart_lung_training_pairs']['pairs_list']:
        key = (row['task'], row['source'])
        if key in from_twin or type(row['rank']) is not int or type(row['frozen_selected']) is not bool or \
                not all(HEX64.fullmatch(str(row[field])) for field in ('image_sha256', 'label_sha256')):
            raise Refusal('appendix_c3_twin_row', f'{key[0]}_{key[1]}')
        from_twin[key] = {field: row[field] for field in ('rank', 'frozen_selected', 'image_sha256', 'label_sha256')}
    if from_markdown != from_twin:
        raise Refusal('appendix_c3_markdown_and_twin_differ')
    if dict(Counter(task for task, _ in from_twin)) != config['training_pairs'] or \
            sum(row['frozen_selected'] for row in from_twin.values()) != SELECTED_PER_COLLECTION * len(COLLECTIONS):
        raise Refusal('appendix_c3_counts')
    return from_twin


def appendix_c2(twin, markdown):
    """Appendix C.2 frozen crop hashes {crop id: (image_sha256, mask_sha256)}; both files agree."""
    section = markdown_section(markdown, '### C.2 ')
    from_markdown = {}
    for line in section:
        if TABLE_DATA_ROW.match(line):
            match = C2_ROW.fullmatch(line)
            if not match or match[1] in from_markdown:
                raise Refusal('appendix_c2_markdown_row', line[:40])
            from_markdown[match[1]] = (match[2], match[3])
    from_twin = {}
    for row in twin['appendix_C_input_hashes']['C.2_frozen_crops']['crops']:
        if row['source'] in from_twin:
            raise Refusal('appendix_c2_twin_row', row['source'])
        from_twin[row['source']] = (row['image_sha256'], row['mask_sha256'])
    if from_markdown != from_twin:
        raise Refusal('appendix_c2_markdown_and_twin_differ')
    return from_twin


def protocol_private_records(twin, markdown):
    """Private record hashes listed under Appendix C.2 and C.3 {symbolic path: sha256}; both files agree."""
    from_markdown = {}
    for prefix in ('### C.2 ', '### C.3 '):
        for path, value in PRIVATE_RECORD_ROW.findall('\n'.join(markdown_section(markdown, prefix))):
            if from_markdown.setdefault(path, value) != value:
                raise Refusal('private_record_conflict', path)
    from_twin = {}
    hashes = twin['appendix_C_input_hashes']
    for section in ('C.2_frozen_crops', 'C.3_heart_lung_training_pairs'):
        for row in hashes[section].get('private_records', []):
            if from_twin.setdefault(row['path'], row['sha256']) != row['sha256']:
                raise Refusal('private_record_conflict', row['path'])
    if from_markdown != from_twin:
        raise Refusal('private_records_markdown_and_twin_differ')
    return from_twin


def appendix_b2(twin, markdown):
    """Appendix B.2 lists {task: [(rank, source)]} and flagged sources {(task, source): reason}; both files agree."""
    from_markdown, flagged_markdown = {}, set()
    for line in markdown_section(markdown, '### B.2 '):
        match = B2_LINE.fullmatch(line)
        if not match:
            continue
        task = B2_COLLECTIONS[match[1]]
        listed = []
        for item in match[3].rstrip('.').split(', '):
            part = B2_ITEM.fullmatch(item.strip())
            if not part:
                raise Refusal('appendix_b2_markdown_item', item[:40])
            listed.append((int(part[1]), part[2]))
            if part[3]:
                flagged_markdown.add((task, part[2]))
        if task in from_markdown or len(listed) != int(match[2]):
            raise Refusal('appendix_b2_markdown_count', task)
        from_markdown[task] = listed
    block = twin['appendix_B_unit_lists']['B.2_E2d_extension_cohort']
    from_twin, flagged_twin = {}, {}
    for name, task in TWIN_B2_COLLECTIONS.items():
        listed = [(row['rank'], row['source']) for row in block[name]['by_rank']]
        if len(listed) != block[name]['count']:
            raise Refusal('appendix_b2_twin_count', task)
        from_twin[task] = listed
        if 'flagged' in block[name]:
            flagged_twin[(task, block[name]['flagged']['source'])] = block[name]['flagged']['reason']
    if from_markdown != from_twin or flagged_markdown != set(flagged_twin):
        raise Refusal('appendix_b2_markdown_and_twin_differ')
    return from_twin, flagged_twin


def safe_relative(value):
    """The frozen selector's release-path rule, checked lexically (no file is touched)."""
    relative = PurePosixPath(value)
    if not isinstance(value, str) or relative.is_absolute() or '..' in relative.parts or '\\' in value or \
            ':' in value or not relative.parts:
        raise Refusal('unsafe_release_path')
    return relative


def selection_rows(order, config):
    """selection_order.json: header, recomputed selection hashes, frozen hash order, ranks and selected flags."""
    if order.get('schema') != 'radaccord-new-clinical-selection-1' or order.get('prefix') != SELECTION_PREFIX or \
            order.get('requested_per_collection') != SELECTED_PER_COLLECTION or \
            order.get('selected_slots') != SELECTED_PER_COLLECTION * len(COLLECTIONS):
        raise Refusal('selection_order_header')
    rows = {}
    for row in order['all_ranked_training']:
        task, basename, rank = row['task'], row['source_basename'], row['selection_rank']
        if task not in COLLECTIONS or type(rank) is not int or rank < 1 or not isinstance(basename, str) or \
                not BASENAME.fullmatch(basename) or (task, rank) in rows:
            raise Refusal('selection_order_row', f'{task}:{rank}')
        key = hashlib.sha256(f'{SELECTION_PREFIX}|{task}|{basename}'.encode('utf-8')).hexdigest()
        if row['selection_hash'] != key:
            raise Refusal('selection_hash_differs', f'{task}:{basename}')
        safe_relative(row['image_relative'])
        safe_relative(row['mask_relative'])
        if PurePosixPath(row['image_relative']).name != basename or \
                type(row['selected']) is not bool or row['selected'] != (rank <= SELECTED_PER_COLLECTION):
            raise Refusal('selection_order_row', f'{task}:{rank}')
        rows[(task, rank)] = row
    for task in COLLECTIONS:
        ranked = sorted((row for (owner, _), row in rows.items() if owner == task), key=lambda row: row['selection_rank'])
        if [row['selection_rank'] for row in ranked] != list(range(1, config['training_pairs'][task] + 1)):
            raise Refusal('selection_order_ranks', task)
        if ranked != sorted(ranked, key=lambda row: (row['selection_hash'], row['source_basename'])) or \
                len({row['source_basename'] for row in ranked}) != len(ranked):
            raise Refusal('selection_order_not_frozen_hash_order', task)
    return rows


def dataset_check(document, task, selection, config):
    """Released dataset.json: label 1 declared, modality, and exactly the ranked training pairs."""
    if '1' not in document.get('labels', {}) or document.get('modality', {}).get('0') != DATASET_MODALITY[task]:
        raise Refusal('dataset_json_labels_or_modality', task)
    training = [(row['image'], row['label']) for row in document['training']]
    expected = {(row['image_relative'], row['mask_relative']) for (owner, _), row in selection.items() if owner == task}
    if len(training) != config['training_pairs'][task] or set(training) != expected:
        raise Refusal('dataset_json_training_pairs', task)


def make_unit(config, row, pair):
    task, basename = row['task'], row['source_basename']
    stem = basename[:-len('.nii.gz')]
    collection = config['priv'] / task
    return {'task': task, 'stem': stem, 'basename': basename, 'rank': row['selection_rank'], 'id': f'{task}_{stem}',
            'selection_row': row,
            'image_path': collection.joinpath(*PurePosixPath(row['image_relative']).parts),
            'mask_path': collection.joinpath(*PurePosixPath(row['mask_relative']).parts),
            'image_sha256': pair['image_sha256'], 'mask_sha256': pair['label_sha256'],
            'flags': [], 'shared_source_bytes': []}


def e2c_units(twin, markdown, selection, pairs, data, config):
    """The 12 frozen Lung sources, with their frozen ledger lines and frozen crop records, cross-checked."""
    task = E2C_COLLECTION
    crop_hashes = appendix_c2(twin, markdown)
    receipt = json.loads(data['crop_receipt'].decode('utf-8'))
    eligibility = json.loads(data['eligibility'].decode('utf-8'))
    if receipt.get('schema_version') != 'clinical-crop-receipt-1' or \
            eligibility.get('schema') != 'radaccord-new-clinical-eligibility-1' or \
            eligibility.get('selection_sha256') != sha256_bytes(data['selection_order']):
        raise Refusal('e2c_frozen_records_header')
    frozen, checked, ledger = {}, {}, {}
    for record in receipt['records']:
        if record['task'] == task:
            if record['selection_rank'] in frozen:
                raise Refusal('e2c_frozen_receipt_duplicate')
            frozen[record['selection_rank']] = record
    for record in eligibility['records']:
        if record['task'] == task:
            if record['selection_rank'] in checked:
                raise Refusal('e2c_frozen_eligibility_duplicate')
            checked[record['selection_rank']] = record
    for line in data['selected_inputs'].decode('utf-8').splitlines():
        if line.strip():
            row = json.loads(line)
            if row['task'] == task:
                if row['selection_rank'] in ledger:
                    raise Refusal('e2c_frozen_ledger_duplicate')
                ledger[row['selection_rank']] = (line, row)
    ranks = list(range(1, SELECTED_PER_COLLECTION + 1))
    if sorted(frozen) != ranks or sorted(checked) != ranks or sorted(ledger) != ranks:
        raise Refusal('e2c_frozen_records_incomplete')
    units = []
    for rank in ranks:
        row = selection[(task, rank)]
        pair = pairs[(task, row['source_basename'][:-len('.nii.gz')])]
        unit = make_unit(config, row, pair)
        record, check, (line, entry) = frozen[rank], checked[rank], ledger[rank]
        expected = (unit['image_sha256'], unit['mask_sha256'])
        conditions = (
            row['selected'] is True and pair['frozen_selected'] is True,
            record['id'] == unit['id'] and record['status'] == 'prepared_and_verified' and
            record['source_eligible'] is True and record['exclusion_reasons'] == [] and
            record['context_mm'] == FROZEN_CONTEXT_MM and record['label'] == LABEL_VALUE and
            (record['source_image_sha256'], record['source_mask_sha256']) == expected and
            (record['image_sha256'], record['mask_sha256']) == crop_hashes.get(unit['id']),
            check['source_basename'] == unit['basename'] and check['source_eligible'] is True and
            check['exclusion_reasons'] == [] and (check['image_sha256'], check['mask_sha256']) == expected and
            check['image_relative'] == row['image_relative'] and check['mask_relative'] == row['mask_relative'],
            set(entry) == set(check) | {'image', 'mask'} and all(entry[key] == check[key] for key in check),
        )
        if not all(conditions):
            raise Refusal('e2c_frozen_records_disagree', unit['id'])
        # The frozen ledger row is used unchanged, so its paths must be the released files under PRIV.
        for kind in ('image', 'mask'):
            if os.path.normcase(os.path.abspath(entry[kind])) != os.path.normcase(os.path.abspath(unit[kind + '_path'])):
                raise Refusal('e2c_frozen_ledger_path_differs', unit['id'])
        unit.update(ledger_line=line, frozen_record=record)
        units.append(unit)
    return units


def e2d_units(twin, markdown, selection, pairs, config):
    """Appendix B.2 order: Heart ranks 13-20, then Lung ranks 13-63."""
    listed, flagged = appendix_b2(twin, markdown)
    units = []
    for task in COLLECTIONS:
        ranks = list(range(SELECTED_PER_COLLECTION + 1, config['training_pairs'][task] + 1))
        if [rank for rank, _ in listed[task]] != ranks or len(ranks) != config['e2d_counts'][task]:
            raise Refusal('e2d_units_differ_from_ranks', task)
        for rank, stem in listed[task]:
            row = selection[(task, rank)]
            pair = pairs[(task, stem)]
            if row['source_basename'] != stem + '.nii.gz' or row['selected'] or pair['frozen_selected']:
                raise Refusal('e2d_unit_differs_from_selection_order', f'{task}_{stem}')
            unit = make_unit(config, row, pair)
            if (task, stem) in flagged:
                unit['flags'].append({'code': 'appendix_b2_flagged', 'reason': flagged[(task, stem)],
                                      'reference': FLAG_REFERENCE})
            units.append(unit)
    if set(flagged) - {(unit['task'], unit['stem']) for unit in units}:
        raise Refusal('appendix_b2_flag_outside_cohort')
    return units


def shared_source_bytes(pairs, unit):
    """Released files of other training pairs with the same SHA-256 as this source's image or label."""
    found = []
    for (task, stem), pair in sorted(pairs.items(), key=lambda item: (item[0][0], item[1]['rank'])):
        if (task, stem) == (unit['task'], unit['stem']):
            continue
        for kind, value in (('image', unit['image_sha256']), ('mask', unit['mask_sha256'])):
            for other_kind, other in (('image', pair['image_sha256']), ('mask', pair['label_sha256'])):
                if value == other:
                    found.append({'kind': kind, 'equal_to': f'{task}_{stem}', 'equal_to_kind': other_kind,
                                  'equal_to_selection_rank': pair['rank'],
                                  'equal_to_frozen_selected': pair['frozen_selected']})
    return found


def load_inputs(config):
    """Read every record of the arm (SHA-256 checked) and cross-check them; no source file is touched."""
    data = {key: read_record(config, key) for key in config['records']}
    markdown = data['protocol_md'].decode('utf-8')
    twin = json.loads(data['protocol_json'].decode('utf-8'))
    pairs = appendix_c3(twin, markdown, config)
    listed = protocol_private_records(twin, markdown)
    for key in PRIVATE_RECORDS:
        record = config['records'][key]
        if listed.get(record['name']) != record['sha256']:
            raise Refusal('private_record_not_bound_by_protocol', record['name'])
    selection = selection_rows(json.loads(data['selection_order'].decode('utf-8')), config)
    if len(pairs) != len(selection):
        raise Refusal('appendix_c3_differs_from_selection_order')
    for (task, rank), row in selection.items():
        pair = pairs.get((task, row['source_basename'][:-len('.nii.gz')]))
        if pair is None or pair['rank'] != rank or pair['frozen_selected'] != row['selected']:
            raise Refusal('appendix_c3_differs_from_selection_order', f'{task}:{rank}')
    for task in COLLECTIONS:
        dataset_check(json.loads(data['dataset:' + task].decode('utf-8')), task, selection, config)
    if config['arm'] == 'E2c':
        units = e2c_units(twin, markdown, selection, pairs, data, config)
    else:
        units = e2d_units(twin, markdown, selection, pairs, config)
    for unit in units:
        unit['shared_source_bytes'] = shared_source_bytes(pairs, unit)
    return {'units': units, 'selection_sha256': sha256_bytes(data['selection_order'])}


def planned_entries(inputs, arm):
    if arm == 'E2c':
        return [f"{unit['id']}_ctx{context}" for unit in inputs['units'] for context in E2C_CONTEXTS_MM]
    return [unit['id'] for unit in inputs['units']]


def verify_sources(config, units):
    """SHA-256 of every released file of the arm against its bound value; nothing is decoded. States: equal,
    sha256_mismatch, outside_collection_folder, missing, unreadable."""
    rows = []
    for unit in units:
        row = {'id': unit['id']}
        collection = config['priv'] / unit['task']
        for kind in ('image', 'mask'):
            path = unit[kind + '_path']
            try:
                if not path.is_file():
                    status = 'missing'
                elif not inside(path, collection):
                    status = 'outside_collection_folder'
                else:
                    status = 'equal' if sha256_file(path) == unit[kind + '_sha256'] else 'sha256_mismatch'
            except OSError:
                status = 'unreadable'
            row[kind] = status
        rows.append(row)
    return rows


# Preparation ----------------------------------------------------------------------------------------------------

def prepare_contexts(crops, selected_inputs, output, public_receipt, private_manifest, contexts):
    """prepare() of scripts/prepare_clinical_crops.py with context_mm as a parameter.

    crops is the frozen module loaded by load_frozen_code(). Each ledger row yields one record per
    (context_mm, suffix) in contexts, identified as TASK_BASENAME followed by the suffix. The checks before
    any write, the complete receipt written before the first source, the states not_reached,
    preparation_in_progress, prepared_and_verified, preparation_failed and source_excluded, the atomic
    updates, the stop on a changed source hash and the continuation after any other failure follow
    prepare() line for line, and each step calls the frozen function. With contexts [(10.0, '')] the
    receipt and the crop files are byte-identical to those of prepare(), and the path manifest has the same
    entries in the same order, naming files of the same names in its own output folder (self-test).
    public_receipt keeps the frozen parameter name; in this revision it is written privately.
    """
    selected_inputs, output, public_receipt, private_manifest = map(
        Path, (selected_inputs, output, public_receipt, private_manifest))
    if any(path.resolve().is_relative_to(crops.REPOSITORY)
           for path in (selected_inputs, output, private_manifest)):
        raise ValueError('Private input manifests, crop volumes and path manifests must remain outside the repository.')
    destinations_ = [str(path.resolve()).casefold() for path in (output, public_receipt, private_manifest)]
    if len(set(destinations_)) != 3:
        raise ValueError('Crop output, public receipt and private manifest require distinct destinations.')
    if output.exists() or public_receipt.exists() or private_manifest.exists():
        raise ValueError('Preparation destinations must be new; existing evidence is never overwritten.')
    contexts = [(float(context_mm), suffix) for context_mm, suffix in contexts]
    if not contexts or len({suffix for _, suffix in contexts}) != len(contexts) or any(
            not math.isfinite(context_mm) or context_mm < 0 or not isinstance(suffix, str)
            or not re.fullmatch(r'(_[a-z0-9]+)?', suffix) for context_mm, suffix in contexts):
        raise ValueError('Contexts require finite non-negative millimetres and distinct identifier suffixes.')
    records = [json.loads(line) for line in selected_inputs.read_text(encoding='utf-8').splitlines() if line.strip()]
    receipts, jobs, manifest, identities = [], [], {}, set()
    for row in records:
        if (not re.fullmatch(r'Task[0-9]{2}_[A-Za-z0-9]+', row['task'])
                or not re.fullmatch(r'[A-Za-z][A-Za-z0-9]*_[0-9]+\.nii\.gz', row['source_basename'])
                or not isinstance(row['source_eligible'], bool)
                or not isinstance(row['selection_rank'], int) or isinstance(row['selection_rank'], bool)
                or row['selection_rank'] < 1
                or not isinstance(row['exclusion_reasons'], list)
                or any(not isinstance(code, str) or not re.fullmatch('[a-z0-9_]+(?::[a-z0-9_]+)?', code)
                       for code in row['exclusion_reasons'])
                or any(not ((row[key] is None and not row['source_eligible'] and row['exclusion_reasons'])
                            or (isinstance(row[key], str) and re.fullmatch('[0-9a-f]{64}', row[key])))
                       for key in ('image_sha256', 'mask_sha256'))):
            raise ValueError('Selection identifiers, eligibility codes and bound hashes must be canonical.')
        base = row['task'] + '_' + row['source_basename'].removesuffix('.nii.gz')
        for context_mm, suffix in contexts:
            identity = base + suffix
            if identity.casefold() in identities or not IDENTIFIER.fullmatch(identity):
                raise ValueError('Duplicate or case-colliding selected source identity.')
            identities.add(identity.casefold())
            receipt = {'id': identity, 'task': row['task'], 'selection_rank': row['selection_rank'],
                       'source_image_sha256': row['image_sha256'], 'source_mask_sha256': row['mask_sha256'],
                       'source_eligible': row['source_eligible'], 'exclusion_reasons': row['exclusion_reasons'],
                       'status': 'not_reached' if row['source_eligible'] else 'source_excluded'}
            receipts.append(receipt)
            jobs.append((row, receipt, context_mm))
    output.mkdir(parents=True)
    public_receipt.parent.mkdir(parents=True, exist_ok=True)
    private_manifest.parent.mkdir(parents=True, exist_ok=True)
    result = {'schema_version': 'clinical-crop-receipt-1', 'records': receipts,
              'planned_source_volumes': len(records),
              'source_eligible_volumes': sum(row['source_eligible'] for row in records),
              'active_id': None,
              'scope': 'Direct decoded-array and geometry verification. Native feature equivalence to full volumes is not asserted.'}
    crops._write_json(public_receipt, result)
    crops._write_json(private_manifest, manifest)
    for row, receipt, context_mm in jobs:
        if not row['source_eligible']:
            continue
        identity = receipt['id']
        result['active_id'] = identity
        receipt['status'] = 'preparation_in_progress'
        crops._write_json(public_receipt, result)
        try:
            paths = [Path(row[key]) for key in ('image', 'mask')]
            if [crops.digest(p) for p in paths] != [row['image_sha256'], row['mask_sha256']]:
                raise crops.SourceIntegrityError('A selected source differs from its bound hash.')
            source_image, source_mask = [crops.nib.load(p) for p in paths]
            crops._validate_pair(source_image, source_mask)
            spacing = crops.np.linalg.norm(source_image.affine[:3, :3], axis=0)
            lower, upper = crops.crop_bounds(crops.np.asanyarray(source_mask.dataobj), spacing, context_mm=context_mm)
            receipt.update(lower_index=lower.tolist(), upper_index_exclusive=upper.tolist(), context_mm=context_mm,
                           original_shape=list(source_image.shape), crop_shape=(upper-lower).tolist(), label=1)
            crop_paths = [output/(identity+'_'+kind+'.nii.gz') for kind in ('image', 'mask')]
            for kind, source, destination in zip(('image', 'mask'), (source_image, source_mask), crop_paths):
                crops.nib.save(crops.crop_object(source, lower, upper), destination)
                receipt[kind+'_verification'] = crops.verify_crop(source, crops.nib.load(destination), lower, upper,
                                                                  label=1 if kind == 'mask' else None)
                receipt[kind+'_sha256'] = crops.digest(destination)
            receipt['status'] = 'prepared_and_verified'
            manifest[identity] = dict(zip(('image', 'mask'), [str(p.resolve()) for p in crop_paths]))
        except Exception as error:
            receipt.update(status='preparation_failed', exception_type=type(error).__name__,
                           reason_code='source_hash_mismatch' if isinstance(error, crops.SourceIntegrityError)
                                       else 'preparation_or_verification_failed')
            if isinstance(error, crops.SourceIntegrityError):
                raise
        finally:
            result['active_id'] = None
            crops._write_json(private_manifest, manifest)
            crops._write_json(public_receipt, result)
    return result


def compare_with_frozen(record, frozen):
    """outcome 'equal' or 'differs' on the fields that do not depend on the serializer (crop bytes and corner
    errors are recorded only); 'technical_failure' when the replica failed with an operating-system or memory
    error. The replica identifier is compared without REPLICA_SUFFIX."""
    blank = {'differing_fields': [], 'record_fields_equal': None, 'record_identical': False,
             'image_sha256_equal': None, 'mask_sha256_equal': None, 'image_corner_error_equal': None,
             'mask_corner_error_equal': None, 'exception_type': None}
    if record is None:
        return {'outcome': 'differs', **blank, 'differing_fields': ['record_missing'], 'record_fields_equal': False}
    aligned = dict(record, id=str(record.get('id')).removesuffix(REPLICA_SUFFIX))
    if aligned.get('status') == 'preparation_failed' and aligned.get('exception_type') in INFRASTRUCTURE_EXCEPTIONS:
        return {'outcome': 'technical_failure', **blank, 'exception_type': aligned['exception_type']}
    differing = [field for field in REPLICATION_FIELDS if aligned.get(field, _MISSING) != frozen.get(field, _MISSING)]
    for block, fields in REPLICATION_VERIFICATION_FIELDS.items():
        observed = aligned.get(block) if isinstance(aligned.get(block), dict) else {}
        reference = frozen.get(block) if isinstance(frozen.get(block), dict) else {}
        differing += [f'{block}.{field}' for field in fields
                      if observed.get(field, _MISSING) != reference.get(field, _MISSING)]
    if set(aligned) != set(frozen):
        differing.append('record_keys')
    return {'outcome': 'differs' if differing else 'equal', 'differing_fields': differing,
            'record_fields_equal': not differing, 'record_identical': aligned == frozen,
            'image_sha256_equal': aligned.get('image_sha256') == frozen.get('image_sha256'),
            'mask_sha256_equal': aligned.get('mask_sha256') == frozen.get('mask_sha256'),
            'image_corner_error_equal': (aligned.get('image_verification') or {}).get('maximum_world_error_mm')
            == (frozen.get('image_verification') or {}).get('maximum_world_error_mm'),
            'mask_corner_error_equal': (aligned.get('mask_verification') or {}).get('maximum_world_error_mm')
            == (frozen.get('mask_verification') or {}).get('maximum_world_error_mm'),
            'exception_type': aligned.get('exception_type')}


def replicate_frozen_10mm(crops, ledger, folder, units, unavailable=()):
    """prepare_contexts() with the frozen 10 mm on the same ledger rows, identified as TASK_BASENAME_replica10,
    and each replica compared with the source's record in the frozen crop receipt. unavailable: identifiers of
    the sources recorded as unavailable at launch, whose replica failure does not stop the run."""
    try:
        receipt = prepare_contexts(crops, ledger, folder / 'crops', folder / 'crop_receipt.json',
                                   folder / 'cropped_inputs.json', [(FROZEN_CONTEXT_MM, REPLICA_SUFFIX)])
    except crops.SourceIntegrityError:
        raise Refusal('source_sha256_changed_during_preparation', 'frozen_10mm_replication') from None
    replica = {record['id']: record for record in receipt['records']}
    sources = [{'id': unit['id'], 'replica_id': unit['id'] + REPLICA_SUFFIX,
                'source_unavailable_at_launch': unit['id'] in unavailable,
                **compare_with_frozen(replica.get(unit['id'] + REPLICA_SUFFIX), unit['frozen_record'])}
               for unit in units]
    by_outcome = {name: [row['id'] for row in sources if row['outcome'] == name]
                  for name in ('equal', 'differs', 'technical_failure')}
    blocking = [identity for identity in by_outcome['technical_failure'] if identity not in unavailable]
    return {'schema': REPLICATION_SCHEMA, 'protocol_id': PROTOCOL_ID, 'arm': 'E2c', 'label': LABEL,
            'procedure': 'prepare_contexts() with context_mm = 10.0 (the frozen value) on the frozen ledger rows; '
                         f'identifiers carry the suffix {REPLICA_SUFFIX}; the replicas are never used as inputs',
            'compared_with': PUBLIC_RECORDS['crop_receipt'][0],
            'required_equal': list(REPLICATION_FIELDS) + [f'{block}.{field}' for block, fields in
                                                          REPLICATION_VERIFICATION_FIELDS.items() for field in fields],
            'recorded_not_required': ['image_sha256', 'mask_sha256', 'image_verification.maximum_world_error_mm',
                                      'mask_verification.maximum_world_error_mm'],
            'technical_failure_rule': 'a replica that failed with an operating-system or memory error (exception '
                                      'type recorded) is a technical failure, not a difference',
            'gate_rule': 'the run stops before any 30- or 60-mm crop if any replica differs '
                         '(frozen_10mm_replication_differs), or if a replica of a source available at launch failed '
                         'technically or no replica could be compared (frozen_10mm_replication_not_established, '
                         'which admits a technical retry); a replica of a source recorded as unavailable at launch '
                         'is recorded only',
            'sources': sources, 'equal_sources': by_outcome['equal'], 'differing_sources': by_outcome['differs'],
            'technical_failures': by_outcome['technical_failure'], 'technical_failures_blocking': blocking,
            'gate_passed': not by_outcome['differs'] and not blocking and bool(by_outcome['equal']),
            'byte_identical_sources': sum(row['image_sha256_equal'] is True and row['mask_sha256_equal'] is True
                                          for row in sources)}


def assess_eligibility(selector, unit):
    """As main() of the frozen selector: its inspect() (new_cohort_selection.md) and the SHA-256 of both files,
    here taken immediately before inspect(). A file whose SHA-256 cannot be read adds <kind>:source_hash_unavailable
    and the unit stays, excluded; a file whose SHA-256 differs from its bound value stops the run. Returns
    (sorted reason codes, inspected details, {kind: observed SHA-256 or None})."""
    observed = {}
    for kind in ('image', 'mask'):
        try:
            observed[kind] = sha256_file(unit[kind + '_path'])
        except OSError:
            observed[kind] = None
    if any(observed[kind] is not None and observed[kind] != unit[kind + '_sha256'] for kind in ('image', 'mask')):
        raise Refusal('source_sha256_changed_during_preparation', unit['id'])
    reasons, details = selector.inspect(unit['image_path'], unit['mask_path'])
    reasons = sorted(set(reasons) | {kind + ':source_hash_unavailable' for kind in ('image', 'mask')
                                     if observed[kind] is None})
    return reasons, details, observed


def crop_fields(record):
    return {key: record[key] for key in CROP_FIELDS if key in record}


def manifest_entry(unit, identity, context_mm, record, location, verification, expected_sources):
    """expected_sources: the source hashes of the ledger row, which the crop record must repeat (the bound values;
    e2d: null for a file whose SHA-256 could not be read, as in the frozen selector). The entry's
    source_image_sha256 and source_mask_sha256 are always the released files' values bound in Appendix C.3."""
    status = record['status']
    if status not in FINAL_STATES:
        raise Refusal('crop_record_without_final_state', identity)
    expected_sources = tuple(expected_sources)
    if (record['source_image_sha256'], record['source_mask_sha256']) != expected_sources or any(
            value is not None and value != bound
            for value, bound in zip(expected_sources, (unit['image_sha256'], unit['mask_sha256']))):
        raise Refusal('crop_record_source_differs', identity)
    prepared = status == 'prepared_and_verified'
    if prepared != bool(location) or (prepared and None in expected_sources):
        raise Refusal('path_manifest_differs_from_receipt', identity)
    if prepared:
        reason = None
    elif status == 'source_excluded':
        reason = 'source_excluded'
    else:
        reason = record.get('reason_code', 'preparation_or_verification_failed')
    entry = {'id': identity, 'collection': unit['task'], 'source_basename': unit['basename'],
             'modality': COLLECTIONS[unit['task']], 'selection_rank': unit['rank'], 'context_mm': context_mm,
             'image': location['image'] if prepared else None, 'mask': location['mask'] if prepared else None,
             'image_sha256': record['image_sha256'] if prepared else None,
             'mask_sha256': record['mask_sha256'] if prepared else None,
             'source_image_sha256': unit['image_sha256'], 'source_mask_sha256': unit['mask_sha256'],
             'eligible': prepared, 'reason_code': reason, 'labels': None, 'verification': verification}
    if tuple(entry) != ENTRY_KEYS:
        raise Refusal('manifest_entry_keys', identity)
    return entry


def prepare_e2c(config, modules, inputs, paths, states, labels):
    crops, prep, units = modules['crops'], paths['preparation'], inputs['units']
    ledger = prep / 'selected_inputs.jsonl'
    write_new_text(ledger, ''.join(unit['ledger_line'] + '\n' for unit in units))
    unavailable = {unit['id'] for unit in units
                   if any(states[unit['id']][kind] in UNAVAILABLE_SOURCE_STATES for kind in ('image', 'mask'))}
    replication = replicate_frozen_10mm(crops, ledger, prep / 'replication_10mm', units, unavailable)
    write_new_json(prep / 'replication_check.json', replication)
    print(json.dumps({'stage': 'frozen_10mm_replication', 'gate_passed': replication['gate_passed'],
                      'equal': len(replication['equal_sources']), 'differing': replication['differing_sources'],
                      'technical_failures': replication['technical_failures'],
                      'byte_identical_sources': replication['byte_identical_sources'], 'sources': len(units)}),
          flush=True)
    if replication['differing_sources']:
        raise Refusal('frozen_10mm_replication_differs', ','.join(replication['differing_sources']))
    if replication['technical_failures_blocking'] or not replication['equal_sources']:
        raise Refusal('frozen_10mm_replication_not_established',
                      ','.join(replication['technical_failures_blocking']) or 'no_replica_could_be_compared')
    contexts = [(float(context), f'_ctx{context}') for context in E2C_CONTEXTS_MM]
    try:
        receipt = prepare_contexts(crops, ledger, prep / 'crops', prep / 'crop_receipt.json',
                                   prep / 'cropped_inputs.json', contexts)
    except crops.SourceIntegrityError:
        raise Refusal('source_sha256_changed_during_preparation', 'context_series') from None
    locations = json.loads((prep / 'cropped_inputs.json').read_text(encoding='utf-8'))
    records = {record['id']: record for record in receipt['records']}
    replicated = {row['id']: row for row in replication['sources']}
    entries = []
    for unit in units:
        for context in E2C_CONTEXTS_MM:
            identity = f"{unit['id']}_ctx{context}"
            record = records[identity]
            print(json.dumps({'stage': 'crop', 'id': identity, 'status': record['status']}), flush=True)
            verification = {
                **labels,
                'arm_step': 'E2c Lung context series (REVISION_PROTOCOL.md Section 7.4)',
                'source_sha256': {'bound_in': list(E2C_HASH_BINDINGS),
                                  'before_any_output': {kind: states[unit['id']][kind] for kind in ('image', 'mask')},
                                  'checked_immediately_before_decoding': record['status'] == 'prepared_and_verified'
                                  or None},
                'procedure': {'file': FROZEN_CODE['crops'][0], 'sha256': FROZEN_CODE['crops'][1],
                              'steps': 'prepare() steps and frozen functions unchanged (prepare_contexts)',
                              'changed_parameters': {'context_mm': float(context)}},
                'crop': crop_fields(record),
                'frozen_10mm_replication': {key: replicated[unit['id']][key] for key in REPLICATION_SUMMARY},
                'flags': unit['flags'], 'shared_source_bytes': unit['shared_source_bytes']}
            entries.append(manifest_entry(unit, identity, context, record, locations.get(identity), verification,
                                          (unit['image_sha256'], unit['mask_sha256'])))
    return entries


def prepare_e2d(config, modules, inputs, paths, states, labels):
    crops, selector, prep, units = modules['crops'], modules['selector'], paths['preparation'], inputs['units']
    public_rows, ledger_rows = [], []
    for unit in units:
        reasons, details, observed = assess_eligibility(selector, unit)
        row = dict(unit['selection_row'], case_id=f"{unit['task']}:{unit['stem']}",
                   image_sha256=observed['image'], mask_sha256=observed['mask'], label=LABEL_VALUE,
                   source_eligible=not reasons, exclusion_reasons=reasons, source_metadata=json_safe(details))
        public_rows.append(row)
        ledger_rows.append(dict(row, image=str(unit['image_path'].resolve()), mask=str(unit['mask_path'].resolve())))
        print(json.dumps({'stage': 'eligibility', 'id': unit['id'], 'eligible': not reasons, 'reasons': reasons}),
              flush=True)
    write_new_json(prep / 'source_eligibility.json', {
        'schema': 'radaccord-new-clinical-eligibility-1', 'protocol_id': PROTOCOL_ID, 'arm': 'E2d', 'label': LABEL,
        'inspection_scope': INSPECTION_SCOPE, 'rules': PUBLIC_RECORDS['cohort_rules'][0],
        'procedure': f"{FROZEN_CODE['selector'][0]} inspect() and SHA-256 as in its main()",
        'procedure_sha256': FROZEN_CODE['selector'][1],
        'selection_sha256': inputs['selection_sha256'], 'selected_slots': len(public_rows),
        'eligible_slots': sum(row['source_eligible'] for row in public_rows),
        'excluded_slots': sum(not row['source_eligible'] for row in public_rows), 'records': public_rows})
    ledger = prep / 'selected_inputs.jsonl'
    write_new_text(ledger, ''.join(json.dumps(row, sort_keys=True) + '\n' for row in ledger_rows))
    try:
        receipt = crops.prepare(ledger, prep / 'crops', prep / 'crop_receipt.json', prep / 'cropped_inputs.json')
    except crops.SourceIntegrityError:
        raise Refusal('source_sha256_changed_during_preparation', 'frozen_prepare') from None
    locations = json.loads((prep / 'cropped_inputs.json').read_text(encoding='utf-8'))
    records = {record['id']: record for record in receipt['records']}
    entries = []
    for unit, row in zip(units, public_rows):
        record = records[unit['id']]
        print(json.dumps({'stage': 'crop', 'id': unit['id'], 'status': record['status']}), flush=True)
        verification = {
            **labels,
            'arm_step': 'E2d never-used cohort (REVISION_PROTOCOL.md Section 7.5, Appendix B.2)',
            'source_sha256': {'bound_in': list(E2D_HASH_BINDINGS),
                              'before_any_output': {kind: states[unit['id']][kind] for kind in ('image', 'mask')},
                              'before_eligibility': {kind: 'equal' if row[kind + '_sha256'] is not None
                                                     else 'unavailable' for kind in ('image', 'mask')},
                              'checked_immediately_before_decoding': record['status'] == 'prepared_and_verified'
                              or None},
            'eligibility': {'rules': PUBLIC_RECORDS['cohort_rules'][0], 'rules_sha256': PUBLIC_RECORDS['cohort_rules'][1],
                            'procedure': {'file': FROZEN_CODE['selector'][0], 'sha256': FROZEN_CODE['selector'][1],
                                          'function': 'inspect()'},
                            'radaccord_imported': False, 'source_eligible': row['source_eligible'],
                            'exclusion_reasons': row['exclusion_reasons'], 'source_metadata': row['source_metadata']},
            'procedure': {'file': FROZEN_CODE['crops'][0], 'sha256': FROZEN_CODE['crops'][1],
                          'steps': 'prepare() unchanged', 'changed_parameters': {}},
            'crop': crop_fields(record), 'flags': unit['flags'], 'shared_source_bytes': unit['shared_source_bytes']}
        entries.append(manifest_entry(unit, unit['id'], E2D_CONTEXT_MM, record, locations.get(unit['id']), verification,
                                      (row['image_sha256'], row['mask_sha256'])))
    return entries


def final_outputs(config, inputs, entries, paths, code_sha256):
    """Checks of the complete entry list, then the manifest and its path-free receipt."""
    if [entry['id'] for entry in entries] != planned_entries(inputs, config['arm']):
        raise Refusal('entries_differ_from_plan')
    if len({entry['id'].casefold() for entry in entries}) != len(entries) or \
            not all(IDENTIFIER.fullmatch(entry['id']) for entry in entries):
        raise Refusal('entry_identifiers')
    crop_folder = (paths['preparation'] / 'crops').resolve()
    for entry in entries:
        crop = entry['verification']['crop']
        if entry['eligible']:
            for kind in ('image', 'mask'):
                path = Path(entry[kind])
                if not path.is_absolute() or path.resolve().parent != crop_folder or not path.is_file() or \
                        sha256_file(path) != entry[kind + '_sha256']:
                    raise Refusal('final_crop_file_check', entry['id'])
                check = crop[kind + '_verification']
                if check.get('decoded_array_equal') is not True or check.get('decoded_dtype_equal') is not True or \
                        not check.get('maximum_world_error_mm', math.inf) <= CORNER_TOLERANCE_MM or \
                        check.get('geometry_tolerance_mm') != CORNER_TOLERANCE_MM:
                    raise Refusal('final_crop_verification_check', entry['id'])
            if crop['status'] != 'prepared_and_verified' or crop['label'] != LABEL_VALUE or \
                    crop['context_mm'] != float(entry['context_mm']) or entry['reason_code'] is not None or \
                    crop['mask_verification'].get('selected_roi_completely_retained') is not True:
                raise Refusal('final_crop_record_check', entry['id'])
            replication = entry['verification'].get('frozen_10mm_replication')
            if config['arm'] == 'E2c' and not (isinstance(replication, dict) and replication.get('outcome') == 'equal'
                                               and replication.get('record_fields_equal') is True):
                raise Refusal('final_replication_check', entry['id'])
        elif entry['reason_code'] not in ('source_excluded', 'preparation_or_verification_failed') or \
                entry['image'] is not None or entry['mask'] is not None:
            raise Refusal('final_unprepared_entry_check', entry['id'])
    if any(name == 'radaccord' or name.startswith('radaccord.') for name in sys.modules):
        raise Refusal('radaccord_was_imported')
    if code_hashes(config['arm']) != code_sha256:
        raise Refusal('code_changed_during_run')
    manifest = {'schema': MANIFEST_SCHEMA, 'arm': config['arm'], 'created_utc': now(), 'code_sha256': code_sha256,
                'sources': entries}
    receipt = dict(manifest, sources=[{key: value for key, value in entry.items() if key not in ('image', 'mask')}
                                      for entry in entries])
    ensure_path_free(receipt, config)
    return manifest, receipt


def output_hashes(paths, renamed=()):
    """SHA-256 of every output and private record of the attempt that exists, by path-free name; renamed partial
    final outputs (rename_partial_outputs) by their attempt-labelled names."""
    prep = paths['preparation']
    named = [('prepared_receipt.json', paths['public_receipt']), ('prepared_manifest.json', paths['manifest']),
             (paths['public_preflight'].name, paths['public_preflight'])]
    for entry in renamed:
        if entry.get('renamed_to'):
            folder = paths['public_receipt'].parent if entry['output'] == paths['public_receipt'].name \
                else paths['manifest'].parent
            named.append((entry['renamed_to'], folder / entry['renamed_to']))
    for relative in ('prepare_preflight_private.json', 'selected_inputs.jsonl', 'source_eligibility.json',
                     'replication_check.json', 'replication_10mm/crop_receipt.json',
                     'replication_10mm/cropped_inputs.json', 'crop_receipt.json', 'cropped_inputs.json'):
        named.append((f'{prep.name}/{relative}', prep.joinpath(*relative.split('/'))))
    return {name: sha256_file(path) for name, path in named if path.is_file()}


def finish(config, paths, attempt, retry, started, power_start, code_sha256, outcome, stop, private_traceback,
           renamed=()):
    """The private run record (with the traceback of an unexpected exception), then the path-free public run record,
    which binds every output and private record of the attempt by SHA-256 and lists the final outputs renamed
    because the attempt did not complete."""
    arm = config['arm']
    base = {'protocol_id': PROTOCOL_ID, 'arm': arm, 'protocol_section': PROTOCOL_SECTIONS[arm], 'label': LABEL,
            'selftest': not config['real'], 'mode': mode(config), 'attempt': attempt, 'technical_retry': retry,
            'record_unavailable_sources': config['record_unavailable_sources'],
            'started_utc': started, 'finished_utc': now(), 'outcome': outcome, 'stop': stop,
            'code_sha256': code_sha256, 'outputs_sha256': output_hashes(paths, renamed),
            'partial_outputs_renamed': list(renamed),
            'power_state_start': power_start, 'power_state_end': power_state(), 'python': platform.python_version()}
    private_path = paths['preparation'] / 'preparation_record.json'
    write_new_json(private_path, {'schema': RUN_RECORD_SCHEMA, **base, 'stop_private_traceback': private_traceback,
                                  'interpreter': sys.executable})
    public = {'schema': PUBLIC_RECORD_SCHEMA, **base,
              'private_run_record': f"{paths['preparation'].name}/preparation_record.json",
              'private_run_record_sha256': sha256_file(private_path)}
    try:
        ensure_path_free(public, config)
    except Refusal:
        public = dict(public, stop=None if stop is None else {'code': stop['code'], 'detail': 'withheld'})
        ensure_path_free(public, config)
    write_new_json(paths['public_record'], public)


def run(config):
    """Prepare one arm. Returns 0 when the manifest and receipt were written; 2 when the launch was refused before
    any output of the arm was written (in study mode first at the host check, E2-PR07, before anything else is read),
    or when the attempt stopped (its records are kept and its partial final outputs renamed)."""
    arm = config['arm']
    host = host_check(config)
    if host is not None and not host['passed']:
        return refuse_host(config, host)
    attempt, retry, previous = resolve_attempt(config)
    renames = list((previous or {}).get('renames') or [])
    paths = check_destinations(config, attempt, renaming=('public_receipt',) if renames else ())
    started = now()
    power_start = power_state()
    try:
        code_sha256 = code_hashes(arm)
    except OSError as error:
        raise Refusal('code_unreadable', type(error).__name__) from None
    checks, details = {}, {}
    if host is not None:
        checks['no_other_revision_process_at_start'] = True
    modules = inputs = None
    sources = []
    try:
        modules = load_frozen_code(arm)
        checks['frozen_code_sha256_equal'] = True
    except Refusal as refusal:
        checks['frozen_code_sha256_equal'] = False
        details['frozen_code_refusal'] = refusal_record(refusal)
    except OSError as error:
        checks['frozen_code_sha256_equal'] = False
        details['frozen_code_refusal'] = {'code': 'frozen_code_unreadable', 'detail': type(error).__name__}
    details['records_sha256'] = record_hashes(config)
    try:
        inputs = load_inputs(config)
        checks['records_sha256_equal_and_consistent'] = True
    except Refusal as refusal:
        checks['records_sha256_equal_and_consistent'] = False
        details['records_refusal'] = refusal_record(refusal)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError) as error:
        checks['records_sha256_equal_and_consistent'] = False
        details['records_refusal'] = {'code': 'records_malformed', 'detail': type(error).__name__}
    if inputs is not None:
        sources = verify_sources(config, inputs['units'])
        differ = [row for row in sources if row['image'] in BLOCKING_SOURCE_STATES or row['mask'] in BLOCKING_SOURCE_STATES]
        unavailable = [row for row in sources if row not in differ and (
            row['image'] in UNAVAILABLE_SOURCE_STATES or row['mask'] in UNAVAILABLE_SOURCE_STATES)]
        details['sources'] = {
            'checked': len(sources),
            'image_and_mask_sha256_equal': sum(row['image'] == row['mask'] == 'equal' for row in sources),
            'differ': differ, 'unavailable': unavailable,
            'unavailable_rule': 'recorded per unit by the frozen rules' if config['record_unavailable_sources']
            else 'launch refused so that the bound file can be restored'}
        checks['no_source_differs_from_its_bound_sha256'] = not differ
        checks['every_source_available_or_recorded'] = not unavailable or config['record_unavailable_sources']
    else:
        details['sources'] = {'checked': 0, 'reason': 'records_not_consistent'}
        checks['no_source_differs_from_its_bound_sha256'] = False
        checks['every_source_available_or_recorded'] = False
    if previous is not None:
        checks['technical_retry_identical_code_inputs_and_configuration'] = (
            previous['code_sha256'] == code_sha256 and previous['records_sha256'] == details['records_sha256'] and
            previous['record_unavailable_sources'] == config['record_unavailable_sources'])
    preflight_passed, preflight_public, preflight_private = config['run_preflight']()
    checks['revision_preflight_passed'] = bool(preflight_passed)
    passed = all(checks.values())
    record = {'schema': PREFLIGHT_SCHEMA, 'protocol_id': PROTOCOL_ID, 'arm': arm,
              'protocol_section': PROTOCOL_SECTIONS[arm], 'label': LABEL, 'selftest': not config['real'],
              'mode': mode(config), 'attempt': attempt, 'technical_retry': retry,
              'record_unavailable_sources': config['record_unavailable_sources'], 'checked_utc': started,
              'interpreter': {'python': platform.python_version(), 'numpy': np.__version__,
                              'nibabel': nibabel.__version__},
              'host_processes': host if host is not None else {
                  'checked': False, 'reason': 'no host process listing in this configuration (self-test)'},
              'code_sha256': code_sha256, 'revision_preflight': preflight_public, **details,
              'planned_entries': planned_entries(inputs, arm) if inputs is not None else None,
              'checks': checks, 'passed': passed}
    private_part = {'revision_preflight_private': preflight_private,
                    'sources_private': [{'id': unit['id'], 'image': str(unit['image_path']),
                                         'mask': str(unit['mask_path'])} for unit in inputs['units']]
                    if inputs is not None else None}
    print(json.dumps({'arm': arm, 'attempt': attempt, 'preflight_passed': passed, 'checks': checks}), flush=True)
    if not passed:
        failed = ','.join(key for key, value in checks.items() if not value)
        paths['refusals'].mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        name = f'refused_{stamp}_{os.getpid()}.json'
        refused = {**record, 'schema': REFUSAL_SCHEMA, 'refused': {'code': 'preflight_checks_failed', 'detail': failed},
                   **private_part}
        if renames:
            # A refused retry renames nothing: the receipt left by the previous attempt stays under its name.
            refused['technical_retry'] = dict(retry, partial_outputs_renamed=[],
                                              partial_outputs_left_in_place=retry['partial_outputs_renamed'])
        write_new_json(paths['refusals'] / name, refused)
        print(json.dumps({'arm': arm, 'refused': 'preflight_checks_failed', 'detail': failed,
                          'record': f'{paths["refusals"].name}/{name}', 'arm_outputs_written': False}), flush=True)
        return 2
    ensure_path_free(record, config)
    # A receipt that the previous attempt left without its manifest (planned by resolve_attempt and listed in this
    # attempt's technical-retry record) is renamed now that the checks passed and before anything is written.
    rename_previous_partial_outputs(renames)
    try:
        paths['preparation'].mkdir(parents=True)
    except FileExistsError:
        raise Refusal('outputs_exist', 'preparation') from None
    outcome, stop, private_traceback = 'stopped', None, None
    try:
        paths['public_preflight'].parent.mkdir(parents=True, exist_ok=True)
        write_new_json(paths['public_preflight'], record)
        write_new_json(paths['preparation'] / 'prepare_preflight_private.json', {**record, **private_part})
        prepare = prepare_e2c if arm == 'E2c' else prepare_e2d
        entries = prepare(config, modules, inputs, paths, {row['id']: row for row in sources},
                          source_labels(config, attempt))
        manifest, receipt = final_outputs(config, inputs, entries, paths, code_sha256)
        # The manifest is the signal that preparation is complete, so it is written last.
        write_new_json(paths['public_receipt'], receipt)
        write_new_json(paths['manifest'], manifest)
        summary = {'arm': arm, 'attempt': attempt, 'outcome': 'completed', 'entries': len(entries),
                   'eligible': sum(entry['eligible'] for entry in entries),
                   'not_eligible': [{'id': entry['id'], 'reason_code': entry['reason_code']}
                                    for entry in entries if not entry['eligible']],
                   'prepared_manifest_sha256': sha256_file(paths['manifest']),
                   'prepared_receipt_sha256': sha256_file(paths['public_receipt'])}
        outcome = 'completed'
        print(json.dumps(summary), flush=True)
        return 0
    except Refusal as refusal:
        stop = refusal_record(refusal)
        print(json.dumps({'arm': arm, 'attempt': attempt, 'stopped': refusal.code, 'detail': refusal.detail}),
              flush=True)
        return 2
    except BaseException as error:
        stop = {'code': 'unexpected_exception', 'detail': type(error).__name__}
        private_traceback = traceback.format_exc()
        raise
    finally:
        renamed = []
        if outcome != 'completed':
            # The final outputs this attempt wrote under their canonical names (none existed when it started).
            try:
                renamed = rename_partial_outputs(paths, attempt)
            except Exception as error:  # noqa: BLE001  (the run records are written in any case)
                renamed = [{'output': None, 'renamed_to': None, 'sha256': None, 'error_type': type(error).__name__}]
            if renamed:
                print(json.dumps({'arm': arm, 'attempt': attempt, 'partial_outputs_renamed': renamed}), flush=True)
        finish(config, paths, attempt, retry, started, power_start, code_sha256, outcome, stop, private_traceback,
               renamed)


def check_only(config):
    """The host check (study mode; a refusal comes before anything else is read), then frozen code, records and the
    revision preflight: nothing is written and no source file is opened."""
    host = host_check(config)
    if host is not None and not host['passed']:
        raise Refusal(host['code'], host_detail(host), record=host_printed(host))
    try:
        load_frozen_code(config['arm'])
        inputs = load_inputs(config)
    except OSError as error:
        raise Refusal('frozen_code_unreadable', type(error).__name__) from None
    except (KeyError, TypeError, ValueError, AttributeError, IndexError) as error:
        raise Refusal('records_malformed', type(error).__name__) from None
    units = inputs['units']
    paths = destinations(config)
    guard_destinations(config, paths)
    existing = sorted(key for key, path in paths.items() if key != 'refusals' and path.exists())
    attempts = existing_attempts(config)
    passed, public, _ = config['run_preflight']()
    checks = public.get('checks', {}) if isinstance(public, dict) else {}
    failed = sorted(name for name, value in checks.get('checks', {}).items() if not value) \
        if isinstance(checks, dict) and isinstance(checks.get('checks'), dict) else []
    rule = public.get('e2_code_rule') if isinstance(public, dict) else None
    if isinstance(rule, dict) and not rule.get('passed'):
        failed.append('e2_code_rule')
    readings = public.get('preparation_readings') if isinstance(public, dict) else None
    if isinstance(readings, dict) and not readings.get('passed'):
        failed.append('preparation_readings')
    clarifications = public.get('preparation_clarifications') if isinstance(public, dict) else None
    if isinstance(clarifications, dict) and not clarifications.get('passed'):
        failed.append('preparation_clarifications')
    return {'arm': config['arm'], 'records': 'consistent', 'frozen_code_sha256_equal': True, 'sources': len(units),
            'host_processes': host if host is not None else {
                'checked': False, 'reason': 'no host process listing in this configuration (self-test)'},
            'planned_entries': planned_entries(inputs, config['arm']),
            'flags': {unit['id']: unit['flags'] for unit in units if unit['flags']},
            'shared_source_bytes': {unit['id']: unit['shared_source_bytes'] for unit in units
                                    if unit['shared_source_bytes']},
            'existing_outputs': existing, 'existing_attempts': attempts,
            'ready_for_first_attempt': bool(passed) and not existing and not attempts,
            'revision_preflight': {'passed': bool(passed),
                                   'interpreter_is_ENV_ORACLE': public.get('interpreter_is_ENV_ORACLE')
                                   if isinstance(public, dict) else None,
                                   'failed_checks': failed, 'error_type': checks.get('error_type')
                                   if isinstance(checks, dict) else None,
                                   'e2_code_rule': rule, 'preparation_readings': readings,
                                   'preparation_clarifications': clarifications},
            'scope': 'Frozen code, records and preflight only; no source file was opened and nothing was written.'}


def main(argv=None):
    """Exit codes: 0 completed (check: ready for the first attempt); 2 refused or stopped; 3 (check only) records
    consistent but not ready."""
    parser = argparse.ArgumentParser(description='E2c and E2d input preparation (REVISION_PROTOCOL.md 7.4, 7.5).')
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ARMS:
        command = commands.add_parser(name)
        command.add_argument('--roots', required=True, type=Path)
        command.add_argument('--technical-retry-of', metavar='SHA256',
                             help="SHA-256 of the previous attempt's public preflight record (Section 1.5 item 2)")
        command.add_argument('--retry-reason', metavar='CODE', help='short lower-case code, such as host_restart')
        command.add_argument('--record-unavailable-sources', action='store_true',
                             help='handle sources missing or unreadable at launch per unit by the frozen rules '
                                  'instead of refusing the launch')
    check = commands.add_parser('check')
    check.add_argument('arm', choices=sorted(ARMS))
    check.add_argument('--roots', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'check':
            result = check_only(real_config(ARMS[args.arm], args.roots))
            print(json.dumps(result, indent=1), flush=True)
            return 0 if result['ready_for_first_attempt'] else 3
        if (args.technical_retry_of is None) != (args.retry_reason is None):
            raise Refusal('technical_retry_arguments', 'both --technical-retry-of and --retry-reason are required')
        retry = None if args.technical_retry_of is None else {'of_preflight_sha256': args.technical_retry_of,
                                                              'reason': args.retry_reason}
        return run(real_config(ARMS[args.command], args.roots, technical_retry=retry,
                               record_unavailable_sources=args.record_unavailable_sources))
    except Refusal as refusal:
        print(json.dumps({'refused': refusal.code, 'detail': refusal.detail, **(refusal.record or {})}), flush=True)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
