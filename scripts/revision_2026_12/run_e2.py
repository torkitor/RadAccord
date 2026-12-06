"""E2: coverage extension (REVISION_PROTOCOL.md Sections 7.2-7.6, 1.5 and 4), extraction launcher.

One subcommand per arm, so that the arms run as separate invocations in the order of Section 4 (as amended by D6):

  subcommand        plan set          plans (scripts/revision_2026_12/e2_plans.py)       controllers
  e2d               E2d               E2d_<heart|lung>_<engine>                          up to 6 at a time
  e2e_hippocampus   E2e_hippocampus   E2e_hippocampus_label<1|2>_<engine>                up to 6 at a time
  e2e_prostate      E2e_prostate      E2e_prostate_label<1|2>_<engine>                   up to 6 at a time
  e2a               E2a               E2a_<heart|lung>_<engine>                          one at a time
  e2b               E2b               E2b_<engine>                                       one at a time
  e2c               E2c               E2c_ctx<30|60>_<engine> (Lung context series)      one at a time
  e2c_full          E2c_full          E2c_full_<engine> (Lung full volumes)              one at a time

Every created plan of the set runs once with the revision harness controller (revision_harness.py, coverage mode:
one direct-versus-observed pair per slot, one fresh worker per slot, one native thread) in its engine's environment
(PyRadiomics ENV_PYR, MIRP ENV_MIRP_B), with the harness command of the verified private plan record. That command
carries the plan's run settings: the per-pair timeout written in the plan (1,800 s for full-volume and
context-series slots, 300 s otherwise; --timeout-seconds is not given), --label L for E2e, --memory-cap-mib 12288
for the uncropped volumes (E2a, E2b and E2c full volumes, and the E2e volumes as e2_plans.py plans them) and
--vector-dir only where the plan retains native vectors (E2a, E2b, E2c, E2c_full; never E2d or E2e). Each
controller runs its slots one at a time. E2d and E2e start up to 6 controllers at once (Section 1.5 item 5): the
first controller starts alone and the others start once it has written its first ledger row or ended. E2a, E2b, E2c
and E2c_full run one controller at a time in the order of the plan index. There is no automatic retry (Sections 0.4
and 1.5 item 2): each controller runs once, a controller that fails keeps its records, and the launcher continues
with the remaining controllers. A technical retry (--technical-retry, E2-L06) is a separate, recorded attempt for an
infrastructure failure only.

Launch checks, all in memory before anything is written to the arm's run folders:
  * the interpreter runs with -I -B -X utf8 and PYTHONDONTWRITEBYTECODE=1 and is a protocol environment; the roots
    manifest has the SHA-256 bound in revision_freeze.json and names this repository (otherwise nothing is written);
  * the E2 launcher lock (REVPRIV/E2_launcher/launcher.lock): one E2 launcher or close-out at a time;
  * no attempt of the arm exists (a technical retry instead requires the conditions of E2-L06);
  * order (E2-L05; Section 4 as amended by D6 and D7): E5, E6b, E3 and E4 have their run records
    (e2_plans.d6_prerequisites), then E2d, E2e Hippocampus, E2e Prostate, E2a, E2b, E2c and E2c_full. An earlier item
    without its run records refuses the launch unless it is named with --order-exception ITEM=D<k> (a committed
    DEVIATIONS.md entry that names the item) or ITEM=absent (an E2 plan set that the committed predictions.json
    records as absent); a later item that already has an attempt refuses it unless it is named with ITEM=D<k>;
  * the analysis cut-off of the revision freeze has not passed (E2-L11; the clock is injectable for the self-test);
  * no other revision launcher, harness or worker runs on the host (Section 1.5 item 5, host-wide reading);
  * preflight() (preflight.py) with every E2 file required (the 14 files of E2_REQUIRED_FILES and every tracked E2
    file); no E2 file may be untracked; the running launcher equals its committed bytes;
  * binding (E2-L12): the committed and pushed DEVIATIONS.md holds the entry of --print-amendment (the SHA-256 of
    LAUNCH_READINGS and every reading line verbatim), and the committed and pushed CLARIFICATIONS.md records that
    SHA-256 inside its section 'E2 — Coverage extension (Section 7)' (--print-clarifications);
  * code freeze (E2-L07): the E2 files equal every earlier passed E2 record (e2_plans.e2_freeze_state: preparation
    preflights, plan indexes, predictions.json, earlier run metadata) unless --deviation D<k> (repeatable) names
    committed entries that cover each difference;
  * plans: e2_plans.verify_plan_set (the --verify semantics) and e2_plans.check_study_index; the plan index,
    not-planned record, plans, freezes and every repository file the index binds are tracked in HEAD and
    byte-identical to it; the run settings of every plan are re-derived from the protocol, the harness command is
    rebuilt independently and must equal the verified private record, and the frozen helper scripts equal Appendix
    C.1;
  * E2-P committed (Section 4 step 4, Section 7.1): results/revision_2026_12/E2P/predictions.json is tracked in HEAD
    and byte-identical to it, binds the plan index, not-planned record, private plan record and every created plan of
    the arm by SHA-256, and covers every planned slot (harness slot descriptors); at the first E2 launch it holds
    every plan set that has a plan index and no other; once an E2 attempt has recorded its SHA-256, every later
    launch requires the same SHA-256.
A refused launch writes its record to REVPRIV/<set>/launch_refusals/<UTC time>/ only, so it never blocks a later
launch. If the job object cannot be created the launch is refused there before any controller starts. A launch in
which no worker started (every controller refused at its own start) is recorded there as well: its records, and any
folder the harness created, are moved there (a harness folder that cannot be moved keeps the private run folder in
place, with a note). Once a worker has started the attempt is final.

Interface with E2-P (predict_states.py). predictions.json has the schema radaccord-revision-e2p-predictions-1,
"protocol_id" radaccord-revision-2026-12 and the Section 0.2 "label". "plan_set_records" (or "plan_sets") maps each
plan set to its record: "status" present or absent and, when present, "index_sha256", "not_planned_sha256",
"private_plan_record_sha256" and "plans" (plan_id, plan_sha256, freeze_sha256, harness_input_manifest_sha256,
planned_slots). Planned slot entries ("planned": true) are read from "plans" (an object keyed by plan_id, or a list:
plan_id, plan_set, plan_sha256, planned_slots and "slots", the predicted slots of the plan) together with
"unpredicted_slots", or, without "plans", from the flat "slots" list (where carried entries have "planned": false);
"not_planned_slots" are not read. A planned entry holds plan_set, plan_id and the descriptor fields slot, input_id,
engine, workflow, collection, modality, order and config_sha256 (mode, source_kind and repeat are compared where it
gives them, directly or in "slot_descriptor"), its E2-P "final_state" and, when that is completed, its pair state in
"predicted_pair_state" (or "prediction"."pair_state"). Other fields are not read here.

During the run (E2-L07) the launcher re-hashes, against their expected values, the E2 code, the revision freeze
record, REVISION_PROTOCOL.md and its twin, every evaluated checker file of the revision freeze, every file a plan
freeze lists, the frozen helper scripts, predictions.json, the plan index, the not-planned record, the plan and
freeze files, the private plan record, the input manifests and the roots manifest, at every poll and once after the
last controller ends. An unreadable file is read three more times, 0.5 s apart, before it counts as changed
(transient read failures are counted). On a difference it starts no further controller and stops the running
controllers with their workers (interrupted: code_changed_during_run, detected at a poll or at the final check).
Controllers run in a Windows job object, so they and their workers end with the launcher; a controller that cannot
be assigned to it is stopped, no further controller starts and the attempt is interrupted
(job_object_assignment_failed). Child processes inherit PYTHONDONTWRITEBYTECODE=1 and one native thread; every other
PYTHON* variable is removed. Each controller runs in a new, empty working folder, so a stray file is visible.

Final states per plan (E2-L08), in the terms of the frozen aggregator: completed (ledger row completed); timeout
(worker_timeout); failed with its reason code (every other ledger row, memory_cap, worker_incomplete and
worker_record_unavailable included; a row without a reason code is reason_code_missing); started_without_record (an
attempt start without a ledger row: attempt_start_without_ledger_row); unstarted (no attempt start: not_started, or
the reason the run stopped). After a technical retry each slot keeps one final state: the row of the first attempt
where one exists, otherwise that of the earliest technical retry that has one (labelled first or technical_retry_<n>).

Outputs. Public, path-free: results/revision_2026_12/<arm>/<plan>/ (the harness ledgers of each plan) and
results/revision_2026_12/<arm>/<set>_run/ (preflight.json; run_metadata.json, written before the first worker;
run_record.json). Private: REVPRIV/<set>/logs_private/<plan>/ and REVPRIV/<set>/vectors/<plan>/ (harness), and
REVPRIV/<set>/run/ (preflight and execution records with paths, controller output, working folders). Technical
retry n: results/revision_2026_12/<arm>/<set>_technical_retry_<n>/run/ (the same three records) and
.../<set>_technical_retry_<n>/<plan>/; REVPRIV/<set>/technical_retry_<n>/{run, logs_private/<plan>, vectors/<plan>}/.

Technical retry (E2-L06). --technical-retry <reason code> runs only after the close-out, when every earlier attempt
has its run record, at least one planned slot of a created plan has no ledger row in any attempt and the cut-off has
not passed. It uses the plan files, the verified harness commands (only --output, --private-log-dir and --vector-dir
replaced), the code (unless --deviation covers a difference) and the configuration of the first attempt, and reruns
whole every plan with a slot without a ledger row.

Close-out (E2-L10). If a launcher ended without writing its run record (host restart, power loss, closed console),
--close-out [--attempt technical_retry_<n>] takes the E2 launcher lock (so it refuses while a launcher runs), refuses
while any process names the attempt's folders or if run_e2.py, revision_harness.py or e2_plans.py differ from the
SHA-256 values in the attempt's run metadata, starts no worker, and writes the run record of that attempt from the
records on disk, marked interrupted (launcher_ended_without_run_record), with closed_out_by. An attempt without run
metadata (no worker can have started) is recorded as refused, its leftover harness folders moved with it. It writes
nothing when the arm has no attempt.

    python -I -B -X utf8 scripts/revision_2026_12/run_e2.py --print-amendment
    python -I -B -X utf8 scripts/revision_2026_12/run_e2.py --print-clarifications
    python -I -B -X utf8 scripts/revision_2026_12/run_e2.py e2d --roots <REVPRIV/roots.json>
    python -I -B -X utf8 scripts/revision_2026_12/run_e2.py e2a --roots <REVPRIV/roots.json> [--order-exception E2d=D<k>]
        [--order-exception E2e_prostate=absent] [--deviation D<k>]
    python -I -B -X utf8 scripts/revision_2026_12/run_e2.py e2d --roots <REVPRIV/roots.json> --close-out
        [--attempt technical_retry_<n>]
    python -I -B -X utf8 scripts/revision_2026_12/run_e2.py e2d --roots <REVPRIV/roots.json> --technical-retry <reason>

Exit codes: 0 every controller exited normally and nothing was interrupted (or close-out written); 2 refused
(nothing started); 3 the attempt is recorded with a controller failure or an interruption. Nothing in this
repository may be edited, committed, stashed or cleaned while an arm runs. This module uses the standard library
only, so the launcher can run in any of the protocol interpreters.
"""
import sys

if __name__ == '__main__':
    import json as _json
    import os as _os
    _unmet = [name for name, value in (('-I', sys.flags.isolated), ('-B', sys.flags.dont_write_bytecode),
                                       ('-X utf8', sys.flags.utf8_mode)) if not value]
    if _os.environ.get('PYTHONDONTWRITEBYTECODE') != '1':
        _unmet.append('PYTHONDONTWRITEBYTECODE=1')
    if _unmet:
        # Checked before any repository module is imported, so no bytecode is written next to it.
        print(_json.dumps({'completed': False, 'refused': 'interpreter', 'unmet': _unmet, 'written': 'nothing'}),
              flush=True)
        raise SystemExit(2)

import argparse  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import e2_plans  # noqa: E402
import preflight as revision_preflight  # noqa: E402

EXPERIMENT = 'E2'
PROTOCOL_ID = 'radaccord-revision-2026-12'
LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
SCHEMA_RUN_METADATA = 'radaccord-revision-e2-run-metadata-1'
SCHEMA_RUN_RECORD = 'radaccord-revision-run-record-1'
SCHEMA_REFUSAL = 'radaccord-revision-e2-launch-refusal-1'
SCHEMA_EXECUTION = 'radaccord-revision-execution-private-1'
SCHEMA_INDEX = 'radaccord-revision-e2-plan-index-1'
SCHEMA_PRIVATE_PLANS = 'radaccord-revision-e2-plans-private-1'

CODE_DIRECTORY = 'scripts/revision_2026_12'
RESULTS = 'results/revision_2026_12'
PREDICTIONS = f'{RESULTS}/E2P/predictions.json'
PROTOCOL_DIRECTORY = 'protocol/revision_2026-12'
REVISION_FREEZE = f'{PROTOCOL_DIRECTORY}/revision_freeze.json'
REVISION_FREEZE_SHA256 = 'e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be'
PROTOCOL_MD = f'{PROTOCOL_DIRECTORY}/REVISION_PROTOCOL.md'
PROTOCOL_TWIN = f'{PROTOCOL_DIRECTORY}/revision_protocol.json'
CLARIFICATIONS = f'{PROTOCOL_DIRECTORY}/CLARIFICATIONS.md'
DEVIATIONS = f'{PROTOCOL_DIRECTORY}/DEVIATIONS.md'
HARNESS = f'{CODE_DIRECTORY}/revision_harness.py'
LAUNCHER = f'{CODE_DIRECTORY}/run_e2.py'
FROZEN_HELPERS = ('scripts/run_operational_benchmark.py', 'scripts/run_native_study.py',
                  'scripts/run_sampling_study.py')
BRANCH = 'revision-2026-12'
E2_PLANS = f'{CODE_DIRECTORY}/e2_plans.py'
# The binding of the launcher readings (E2-L12): their DEVIATIONS.md title and the one E2 section of CLARIFICATIONS.md.
READINGS_TITLE = e2_plans.READINGS_TITLES[2]
E2_SECTION_NAME = e2_plans.E2_SECTION_HEADING[len('## '):]

ENGINES = ('pyradiomics', 'mirp')
ENVIRONMENTS = {'pyradiomics': 'ENV_PYR', 'mirp': 'ENV_MIRP_B'}
PREFLIGHT_ENVIRONMENTS = ('ENV_PYR', 'ENV_MIRP_B', 'ENV_TOOLS')
LAUNCHER_ENVIRONMENTS = ('ENV_TOOLS', 'ENV_PYR', 'ENV_MIRP_B', 'ENV_ORACLE')
THREAD_VARIABLES = ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                    'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS')

ARMS = {'e2d': 'E2d', 'e2e_hippocampus': 'E2e_hippocampus', 'e2e_prostate': 'E2e_prostate', 'e2a': 'E2a',
        'e2b': 'E2b', 'e2c': 'E2c', 'e2c_full': 'E2c_full'}
PLAN_SETS = ('E2a', 'E2b', 'E2c', 'E2c_full', 'E2d', 'E2e_hippocampus', 'E2e_prostate')
ARM_FOLDER = {'E2a': 'E2a', 'E2b': 'E2b', 'E2c': 'E2c', 'E2c_full': 'E2c', 'E2d': 'E2d', 'E2e_hippocampus': 'E2e',
              'E2e_prostate': 'E2e'}
SECTION = {'E2a': '7.2', 'E2b': '7.3', 'E2c': '7.4', 'E2c_full': '7.4', 'E2d': '7.5', 'E2e_hippocampus': '7.6',
           'E2e_prostate': '7.6'}
KIND = {'E2a': 'full_volume', 'E2b': 'full_volume', 'E2c': 'context_crop', 'E2c_full': 'full_volume', 'E2d': 'crop',
        'E2e_hippocampus': 'full_released_volume', 'E2e_prostate': 'full_released_volume'}
SET_COLLECTION = {'E2b': 'Task02_Heart', 'E2c': 'Task06_Lung', 'E2c_full': 'Task06_Lung',
                  'E2e_hippocampus': 'Task04_Hippocampus', 'E2e_prostate': 'Task05_Prostate'}
NAMED_COLLECTION = {'heart': 'Task02_Heart', 'lung': 'Task06_Lung'}

# Section 1.5 items 4 and 5; Section 1.4 item 6 and Section 7.2 (cap); Sections 7.2-7.4 (native vectors).
TIMEOUT_SECONDS = {'full_volume': 1800, 'context_crop': 1800, 'crop': 300, 'full_released_volume': 300}
MAX_CONCURRENT = {'full_volume': 1, 'context_crop': 1, 'crop': 6, 'full_released_volume': 6}
MEMORY_CAPPED = {'full_volume': True, 'context_crop': False, 'crop': False, 'full_released_volume': True}
RETAIN_VECTORS = {'E2a': True, 'E2b': True, 'E2c': True, 'E2c_full': True, 'E2d': False, 'E2e_hippocampus': False,
                  'E2e_prostate': False}
MEMORY_CAP_MIB = 12288
MAX_CONTROLLERS = 6
PRIVATE_ENVIRONMENT_RECORD = {'PYTHONDONTWRITEBYTECODE': '1', 'removed': 'every other PYTHON* variable'}

# Section 4 as amended by D6 and D7 (E2-L05): E5, E6b, E3 and E4 have their run records before any E2 arm, then the
# E2 plan sets in this order. An order exception names an item with a committed DEVIATIONS.md entry (ITEM=D<k>) or,
# for an E2 plan set that predictions.json records as absent, ITEM=absent.
ORDER = ('E5', 'E6b', 'E3', 'E4', 'E2d', 'E2e_hippocampus', 'E2e_prostate', 'E2a', 'E2b', 'E2c', 'E2c_full')
D6_ITEMS = ORDER[:4]
ORDER_RULE = ('Section 4 as amended by D6 and D7: E5, E6b, E3 and E4 have their run records before any E2 arm; then '
              'E2d, E2e Hippocampus, E2e Prostate, E2a, E2b, E2c (context series) and E2c_full in this order. An '
              'earlier item without its run records refuses the launch unless it is named with --order-exception '
              'ITEM=D<k> (a committed DEVIATIONS.md entry that names the item) or ITEM=absent (an E2 plan set that '
              'predictions.json records as absent); a later item that already has an attempt refuses it unless it is '
              'named with ITEM=D<k>.')
ORDER_EXCEPTION = re.compile(r'(?P<item>[A-Za-z0-9_]+)=(?P<value>D[1-9][0-9]*|absent)')
# Section 4 (E2-L11): the analysis cut-off of the revision freeze. A plan set may start after it only if another plan
# set of its arm had an attempt started before it; no technical retry starts after it.
ARM_PARTS = {'E2a': ('E2a',), 'E2b': ('E2b',), 'E2c': ('E2c', 'E2c_full'), 'E2d': ('E2d',),
             'E2e': ('E2e_hippocampus', 'E2e_prostate')}
CUTOFF_FORMAT = '%Y-%m-%d %H:%M UTC'
# E2-L06: attempts are labelled first or technical_retry_<n>; a retry replaces only these harness options.
FIRST = 'first'
TECHNICAL_RETRY = re.compile(r'technical_retry_([1-9][0-9]*)')
RETRY_OPTIONS = {'--output': 'output', '--private-log-dir': 'logs', '--vector-dir': 'vectors'}
PRECEDENCE_RULE = ('E2-L06 and E2-L08: a slot takes the ledger row of the first attempt where one exists, otherwise '
                   'that of the earliest technical retry that has one (labelled); without a ledger row in any attempt '
                   'it is started_without_record if an attempt started it (the earliest such attempt), otherwise '
                   'unstarted with the reason of the latest attempt that planned it.')

# Section 1.4: every E2 file is committed before an arm starts.
E2_CODE = tuple(f'{CODE_DIRECTORY}/{name}' for name in (
    'e2_prepare_crops.py', 'selftest_e2_prepare_crops.py', 'e2e_prepare.py', 'selftest_e2e_prepare.py', 'e2_plans.py',
    'selftest_e2_plans.py', 'predict_states.py', 'selftest_e2p.py', 'run_e2.py', 'selftest_e2_launcher.py',
    'analysis/e2_analysis.py', 'selftest_e2_analysis.py', 'preflight.py', 'revision_harness.py'))
E2_ANALYSIS = re.compile(r'scripts/revision_2026_12/analysis/e2[A-Za-z0-9_]*\.py')
E2_FILE = re.compile(r'scripts/revision_2026_12/(?:analysis/)?(?:selftest_)?(?:e2|run_e2|predict_states)[A-Za-z0-9_.-]*')

# Harness slot descriptor (planned_slots) and the predicted pair states (Section 7.1; violated is never predicted).
SLOT_DESCRIPTOR = ('slot', 'mode', 'input_id', 'source_kind', 'modality', 'engine', 'workflow', 'collection', 'repeat',
                   'order', 'config_sha256')
PREDICTED_STATES = ('satisfied', 'indeterminate', 'unavailable')
# predictions.json of predict_states.py: the descriptor fields every planned slot entry carries (mode, source_kind and
# repeat, constant in an E2 coverage plan, are compared where an entry or its slot_descriptor gives them), and the
# final states of its work items.
SCHEMA_PREDICTIONS = 'radaccord-revision-e2p-predictions-1'
PREDICTION_SLOT_FIELDS = ('slot', 'input_id', 'engine', 'workflow', 'collection', 'modality', 'order', 'config_sha256')
E2P_FINAL_STATES = ('completed', 'failed', 'timeout', 'started_without_record', 'unstarted', 'not_attempted',
                    'not_constructible')
RUN_FINAL_STATES = ('completed', 'failed', 'timeout', 'started_without_record', 'unstarted')
HARNESS_PUBLIC_FILES = ('attempt_starts.jsonl', 'cases.jsonl', 'planned_slots.json', 'run_metadata.json',
                        'summary.json')
PRIVATE_LOG_NAME = re.compile(r'[0-9]{5}\.(?:json|log)')
VECTOR_NAME = re.compile(r'[0-9]{5}\.json')
REASON_CODE = re.compile(r'[a-z0-9_]{1,80}')
HEX64 = re.compile(r'[0-9a-f]{64}')
RELATIVE_FILE = re.compile(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*')
PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/|file:')
# Host processes (contract item 6): the markers and the listing live in e2_plans.py (moved there unchanged).
REVISION_PROCESS_MARKERS = e2_plans.REVISION_PROCESS_MARKERS
POLL_SECONDS = 2.0
# E2-L07: an unreadable watched file is read this many more times, this far apart, before it counts as changed.
WATCH_RETRIES = 3
WATCH_RETRY_SECONDS = 0.5
CODE_CHANGED = 'code_changed_during_run'
REFUSED_BEFORE_WORKER = 'controller_refused_before_any_worker'

# Readings of the protocol text that this launcher implements (E2-L01 to E2-L12). DEVIATIONS.md must record their
# SHA-256 (canonical JSON, e2_plans.readings_sha256) with every reading line verbatim, and CLARIFICATIONS.md must record
# it in its E2 section, before an arm is launched (E2-L12). A plain literal: e2_plans reads it from the syntax tree.
LAUNCH_READINGS = (
    {'id': 'E2-L01', 'sections': '4 (step 4) and 7.1',
     'rule': 'E2-P gate: results/revision_2026_12/E2P/predictions.json (schema radaccord-revision-e2p-predictions-1, '
             'written by predict_states.py) must be tracked in HEAD with the working file, the index entry and the HEAD '
             'blob byte-identical. Its plan-set record of the arm must bind the SHA-256 of the plan index, the '
             'not-planned record and the private plan record, and every created plan with its plan, freeze and '
             'input-manifest SHA-256 and planned-slot count (and its plans entry, where given, the plan SHA-256 and '
             'count). Every planned slot must appear exactly once among the planned slot entries (the predicted slots '
             'of its plan and the unpredicted slots, or the flat slot list), matched on the harness slot descriptor '
             'that the frozen planned_slots function gives (slot, input_id, engine, workflow, collection, modality, '
             'order and config_sha256; mode, source_kind and repeat where given) and with an E2-P final state; a '
             'completed slot must carry a predicted pair state satisfied, indeterminate or unavailable (violated is '
             'never predicted), and a slot that E2-P did not complete counts as covered without prediction and is '
             'listed. At the first E2 launch the predictions must also hold every plan set that has a plan index, and '
             'no other plan set or plan; once an E2 attempt has recorded the SHA-256 of predictions.json in its run '
             'metadata, every later E2 launch requires the same SHA-256.'},
    {'id': 'E2-L02', 'sections': '1.5 item 1 and 7',
     'rule': 'Plans: the launcher runs e2_plans.verify_plan_set (the --verify semantics) and e2_plans.check_study_index '
             '(the plan index was written through the study gate with the current E2 preparation readings), and '
             'records the SHA-256 of the plan index and of the private plan record before the first worker. The plan '
             'index, the not-planned record, every plan and freeze and every repository file that the index binds '
             'must be tracked in HEAD and byte-identical to it, on branch revision-2026-12.'},
    {'id': 'E2-L03', 'sections': '1.4 items 3 and 6, 1.5 items 4 and 5, 7.2-7.6',
     'rule': 'Run settings, re-derived for every plan independently of the plan generator: ENV_PYR for PyRadiomics and '
             'ENV_MIRP_B for MIRP; the per-pair timeout of the plan is 1,800 s for full-volume and context-series '
             'slots and 300 s for 10-mm crops and E2e volumes (--timeout-seconds is not given); --label L for every '
             'E2e plan (L its ROI label, 1 or 2) and for no other plan; --memory-cap-mib 12288 for the E2a, E2b and '
             'E2c full volumes and for the E2e volumes (uncropped; the stricter reading of Section 1.4 item 6 taken '
             'by the plan generator), never for crops; --vector-dir for E2a, E2b, E2c and E2c_full only. The harness '
             'command rebuilt from these rules must equal the command of the verified private record, which the '
             'launcher runs unchanged.'},
    {'id': 'E2-L04', 'sections': '1.5 item 5',
     'rule': 'Concurrency: E2d and E2e start up to 6 controllers at a time, each running its slots one at a time; the '
             'first controller starts alone, and the others start once it has written a ledger row or ended. E2a, '
             'E2b, E2c and E2c_full run one controller at a time in the order of the plan index. Host-wide reading: '
             'no E2 launch starts while another revision launcher, harness or worker runs on the host (a process '
             'whose command line cannot be read counts as one), and one E2 launcher or close-out runs at a time (E2 '
             'launcher lock). Other revision processes seen during a run are recorded at every poll.'},
    {'id': 'E2-L05', 'sections': '4; D6',
     'rule': "Order: E5, E6b, E3 and E4 have their run records before any E2 arm. Each record has the run-record "
             "schema its launcher writes (radaccord-revision-run-record-1; for E3 radaccord-revision-run-record-2), "
             "this protocol and its experiment; E6b's is also in study mode and started, and every technical retry of "
             "these experiments is recorded. Then come E2d, E2e Hippocampus, E2e Prostate, E2a, E2b, E2c (context "
             "series) and E2c_full. An earlier item without its run record refuses the launch unless it is named with "
             "--order-exception ITEM=D<k> (a committed DEVIATIONS.md entry that names the item), or with ITEM=absent "
             "for an E2 plan set that predictions.json records as absent. A launch is also refused if a later item "
             "already has an attempt, unless that item is named in the same way. The run metadata and run record list "
             "each item with its run-record SHA-256 or its exception (entry identifier, heading and SHA-256), and the "
             "SHA-256 of DEVIATIONS.md."},
    {'id': 'E2-L06', 'sections': '0.4 and 1.5 item 2',
     'rule': 'No automatic retry: the controller of each created plan runs once; a controller that fails keeps its '
             'records and the launcher continues with the remaining controllers. A launch that fails a launch check '
             'writes only REVPRIV/<set>/launch_refusals/<UTC time>/. A launch in which no worker started is recorded '
             'there too, with its records and any folder the harness created moved there. Once any worker has '
             'started, the attempt is final and its outputs are never overwritten. Technical retry (--technical-retry '
             '<reason code>): only for an infrastructure failure, after the close-out, when every earlier attempt has '
             'its run record, at least one planned slot has no ledger row in any attempt, and the cut-off has not '
             'passed. It uses the plan files, harness commands (only --output, --private-log-dir and --vector-dir '
             'replaced), code (unless --deviation names entries that cover a difference, E2-L07) and configuration of '
             'the first attempt. Every plan with a slot without a ledger row is rerun whole into '
             'results/revision_2026_12/<arm>/<set>_technical_retry_<n>/ and REVPRIV/<set>/technical_retry_<n>/. A '
             'slot takes the row of the first attempt where one exists, otherwise that of the earliest technical '
             'retry that has one (labelled).'},
    {'id': 'E2-L07', 'sections': '1.4',
     'rule': 'Code:'
             '\n    - preflight() requires the 14 files of E2_REQUIRED_FILES; no E2 source may be untracked, and the '
             'running launcher must equal its committed bytes.'
             '\n    - The E2 code must equal every earlier passed E2 record (preparation preflights, plan indexes, '
             'predictions.json, earlier run metadata) unless --deviation D<k> (repeatable) names committed '
             'DEVIATIONS.md entries, dated after those records, that name E2, list the current SHA-256 of every '
             'differing file and are not readings amendments.'
             '\n    - During the run the launcher re-hashes, against their expected values: the E2 code, the revision '
             'freeze record, REVISION_PROTOCOL.md and its twin, every evaluated checker file of the revision freeze, '
             'every file a plan freeze lists, the frozen helper scripts, predictions.json, the plan index, the '
             'not-planned record, the plan and freeze files, the private plan record, the input manifests and the '
             'roots manifest. It does so at every poll and once after the last controller ends.'
             '\n    - An unreadable file is read three more times, 0.5 s apart, before it counts as changed; transient '
             'failures are counted.'
             '\n    - On a difference it starts no further controller, stops the running controllers with their '
             'workers, and records the attempt as interrupted (code_changed_during_run, detected at a poll or at the '
             'final check).'
             '\n    - If the job object cannot be created, the launch is refused. If a controller cannot be assigned to '
             'it, that controller is stopped, no further controller starts and the attempt is interrupted '
             '(job_object_assignment_failed).'},
    {'id': 'E2-L08', 'sections': '1.5 item 1',
     'rule': 'Final states per plan, in the terms of the frozen aggregator (scripts/build_prospective_plans.py):'
             '\n    - completed: the ledger row completed;'
             '\n    - timeout: reason code worker_timeout;'
             '\n    - failed, with its reason code: every other ledger row that did not complete (memory_cap, '
             'worker_incomplete and worker_record_unavailable included; a row without a reason code is '
             'reason_code_missing);'
             '\n    - started_without_record: an attempt start without a ledger row (attempt_start_without_ledger_row);'
             '\n    - unstarted: no attempt start (not_started, or the reason the run stopped);'
             '\n    - the slots of the not-planned record keep their final states (not_attempted, not_constructible).'
             '\n    After a technical retry each slot keeps one final state, by the precedence of E2-L06; a slot without '
             'a ledger row in any attempt is started_without_record if an attempt started it, otherwise unstarted.'},
    {'id': 'E2-L09', 'sections': '1.5 items 6 and 7',
     'rule': 'Records: public, path-free records in results/revision_2026_12/<arm>/<set>_run/ (preflight, run metadata '
             'written before the first worker, run record); private records in REVPRIV/<set>/run/. Stray-file check: '
             'empty controller working folders, only harness file names in the public output, private log and vector '
             'folders of every plan, no bytecode in the repository, and repository changes outside the arm folder '
             'listed. Worker UTC windows and power states come from the harness; the launcher records its own power '
             'state at the start and the end.'},
    {'id': 'E2-L10', 'sections': '0.4 and 1.5',
     'rule': "Close-out (--close-out [--attempt technical_retry_<n>]): only after a launcher ended without its run "
             "record. It is refused while an E2 launcher runs, while any process names the attempt's folders, or if "
             "run_e2.py, revision_harness.py or e2_plans.py differ from the SHA-256 in the attempt's run metadata. It "
             "starts no worker. An attempt without run metadata (no worker can have started) is recorded as refused: "
             "any leftover harness folder of the attempt is moved into its private run folder, which moves into "
             "REVPRIV/<set>/launch_refusals/<UTC time>/. Otherwise it writes the run record from the records on disk, "
             "marked interrupted (launcher_ended_without_run_record), with closed_out_by (UTC time and code SHA-256)."},
    {'id': 'E2-L11', 'sections': '4',
     'rule': 'Cut-off: no arm starts after the analysis cut-off of the revision freeze (2027-01-04 23:59 UTC), except '
             'a plan set of an arm that has another plan set with an attempt started before the cut-off (E2c: context '
             'series and full volume; E2e: Hippocampus and Prostate). No technical retry starts after the cut-off. An '
             'arm not started by then is reported as pre-specified, not executed (time).'},
    {'id': 'E2-L12', 'sections': '1.4, 14',
     'rule': "Binding: an arm starts only if two conditions hold: (1) DEVIATIONS.md, committed and pushed, holds an "
             "entry with the SHA-256 of these readings and every line verbatim (run_e2.py --print-amendment); (2) "
             "CLARIFICATIONS.md, committed and pushed, holds the section 'E2 — Coverage extension (Section 7)' with "
             "that SHA-256 (run_e2.py --print-clarifications)."},
)


class EarlyRefusal(Exception):
    """A check before anything is written failed (interpreter, roots manifest, arguments)."""

    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code, self.detail = code, detail


class CheckFailed(Exception):
    """A launch check failed; the message names repository-relative files and study identifiers only."""


# ------------------------------------------------------------------ small helpers

def now():
    return datetime.now(timezone.utc).isoformat()


def utc_stamp():
    return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8*1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def sha256_or_none(path):
    try:
        return sha256_file(path) if Path(path).is_file() else None
    except OSError:
        return None


def canonical(value):
    """Canonical JSON (the readings rule of the four E2 components: sorted keys, no spaces, UTF-8 text)."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def json_text(value):
    return json.dumps(value, indent=1, sort_keys=True, allow_nan=False)+'\n'


def write_json(path, value, public=False):
    """Write a new JSON file (never overwrites); a public record must be path-free."""
    text = json_text(value)
    if public and PATH_PATTERN.search(text):
        raise ValueError('A public record would contain a path.')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def read_document(path):
    """(parsed JSON, SHA-256) of one read of the file bytes."""
    data = Path(path).read_bytes()
    return json.loads(data.decode('utf-8')), sha256_bytes(data)


def read_json_or_none(path):
    try:
        return json.loads(Path(path).read_bytes().decode('utf-8'))
    except (OSError, ValueError):
        return None


def read_jsonl(path):
    """(records, information) of a JSON-lines file written one flushed line at a time. A final line without its
    newline is a line whose writer was stopped: it is counted, and parsed only if it is complete JSON."""
    info = {'exists': False, 'records': 0, 'unreadable_lines': 0, 'truncated_final_line': False}
    path = Path(path)
    if not path.is_file():
        return [], info
    try:
        data = path.read_bytes()
    except OSError:
        info['unreadable_lines'] = None
        return [], info
    info['exists'] = True
    lines = data.split(b'\n')
    tail = lines.pop()
    records = []
    for line in lines:
        if not line.strip():
            continue
        try:
            records.append(json.loads(line.decode('utf-8')))
        except ValueError:
            info['unreadable_lines'] += 1
    if tail.strip():
        info['truncated_final_line'] = True
        try:
            records.append(json.loads(tail.decode('utf-8')))
        except ValueError:
            pass
    info['records'] = len(records)
    return records, info


def inside(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    return path == root or root in path.parents


def guarded(function):
    """Recording the power state (Section 1.5 item 7) can never stop the launcher: an error gives a minimal record."""
    def call():
        try:
            state = function()
        except Exception as error:  # noqa: BLE001
            return {'utc': now(), 'available': False, 'error': type(error).__name__}
        return state if isinstance(state, dict) else {'utc': now(), 'available': False, 'error': 'no_record'}
    return call


def readings_sha256(readings=None):
    """SHA-256 of the canonical JSON of the launcher readings (e2_plans.readings_sha256, the rule shared by the four E2
    readings amendments)."""
    return e2_plans.readings_sha256(LAUNCH_READINGS if readings is None else readings)


def deviations_text_now(root=None):
    """The working DEVIATIONS.md (the --print-* texts number their entry from it)."""
    return (Path(root or ROOT)/DEVIATIONS).read_text(encoding='utf-8')


def amendment_text(deviations_text=None, utc=None):
    """The DEVIATIONS.md entry (format of that file) that records LAUNCH_READINGS before execution (--print-amendment):
    exactly one '### D<next>:' block. The launch gate (E2-L12) requires its SHA-256 and every reading verbatim as whole
    lines (a reading with sub-bullets, E2-L07 and E2-L08, as those consecutive lines, indented by four spaces)."""
    text = deviations_text_now() if deviations_text is None else deviations_text
    if any('\r' in entry['rule'] or any(not line.startswith('    ') or not line.strip()
                                        for line in entry['rule'].split('\n')[1:]) for entry in LAUNCH_READINGS):
        raise ValueError('A launcher reading continues only on non-empty lines indented by four spaces.')
    stamp = utc or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    lines = [f'### D{e2_plans.next_entry_number(text)}: {READINGS_TITLE}',
             f'- UTC time: {stamp}',
             f'- Outcome of the affected arm seen before the change: {e2_plans.OUTCOME_PARTLY}',
             '- Reason: Sections 1.4, 1.5, 4 and 7 leave the following open, or the E2 launcher applies a stricter '
             'reading than their literal text (E2-L05 applies the order of D6; E2-L06 adds a technical retry under '
             'Section 1.5 item 2). They are fixed before execution as a versioned amendment (Section 14). Every E2 run '
             f'metadata binds them with SHA-256 {readings_sha256()} (canonical JSON of the list below, '
             'run_e2.LAUNCH_READINGS); run_e2.py refuses to start an arm unless this file records that SHA-256 with '
             'every line below.',
             *e2_plans.reading_lines(LAUNCH_READINGS),
             '- Changed files: none of the protocol files; the readings are implemented in '
             'scripts/revision_2026_12/run_e2.py (with e2_plans.py and preflight.py), committed before the first E2 '
             'preparation (Section 1.4), whose SHA-256 values every E2 run metadata lists.',
             '- Results affected: E2 (run metadata and run records of E2a to E2e; the final states in T-E2.1 to '
             'T-E2.4); no other experiment.']
    entry = '\n'.join(lines)+'\n'
    if PATH_PATTERN.search(entry):
        raise ValueError('The amendment entry must be path-free.')
    return entry


def clarifications_text(deviations_text=None):
    """The block of the CLARIFICATIONS.md section 'E2 — Coverage extension (Section 7)' that records the launcher
    readings (--print-clarifications): a bold lead naming the component, its DEVIATIONS.md entry and the SHA-256 in
    backticks, then the readings, numbered (the sub-bullets of E2-L07 and E2-L08 stay nested under their item).
    Path-free; it holds no '## ' line (the section heading is written once for the four E2 components). The entry is
    the one that records the readings, else the next entry number."""
    text = deviations_text_now() if deviations_text is None else deviations_text
    digest = readings_sha256()
    number = e2_plans.amendment_recorded(text, LAUNCH_READINGS, digest) or f'D{e2_plans.next_entry_number(text)}'
    lines = ['**Launcher (scripts/revision_2026_12/run_e2.py).** The readings below are bound with SHA-256 '
             f'`{digest}` in {number} (outcome seen: partly, Section 3 items 1, 2 and 4; canonical JSON of '
             'run_e2.LAUNCH_READINGS); run_e2.py refuses to launch an E2 arm unless DEVIATIONS.md records that SHA-256 '
             f"with every reading and this file records it in its section '{E2_SECTION_NAME}'.", '']
    for position, entry in enumerate(LAUNCH_READINGS, start=1):
        lines.append(f"{position}. **{entry['id']}** (Section {entry['sections']}): {entry['rule']}")
    block = '\n'.join(lines)+'\n'
    if PATH_PATTERN.search(block) or any(line.startswith('## ') for line in block.splitlines()):
        raise ValueError('The clarification block must be path-free and hold no section heading.')
    return block


def safe_relative(path):
    """A repository-relative file name without '.' or '..' parts."""
    return isinstance(path, str) and RELATIVE_FILE.fullmatch(path) is not None and \
        not any(part in ('.', '..') for part in path.split('/'))


# ------------------------------------------------------------------ plan sets and locations

def expected_plan_ids(plan_set):
    """The plans of the index of a set, in index order (e2_plans.plan_set_specs)."""
    if plan_set in ('E2a', 'E2d'):
        return tuple(f'{plan_set}_{name}_{engine}' for name in ('heart', 'lung') for engine in ENGINES)
    if plan_set == 'E2c':
        return tuple(f'E2c_ctx{context}_{engine}' for context in (30, 60) for engine in ENGINES)
    if plan_set.startswith('E2e'):
        return tuple(f'{plan_set}_label{label}_{engine}' for label in (1, 2) for engine in ENGINES)
    return tuple(f'{plan_set}_{engine}' for engine in ENGINES)


def plan_expectation(plan_set, plan_id):
    """Engine, collection, kind, ROI label and context of a plan, from the protocol and its identifier."""
    engine = plan_id.rsplit('_', 1)[1]
    collection = NAMED_COLLECTION[plan_id.split('_')[1]] if plan_set in ('E2a', 'E2d') else SET_COLLECTION[plan_set]
    label = int(re.search(r'_label([12])_', plan_id).group(1)) if plan_set.startswith('E2e') else 1
    if plan_set == 'E2c':
        context = int(re.search(r'_ctx(30|60)_', plan_id).group(1))
    else:
        context = 10 if plan_set == 'E2d' else None
    return {'engine': engine, 'environment': ENVIRONMENTS[engine], 'collection': collection, 'kind': KIND[plan_set],
            'roi_label': label, 'context_mm': context}


def expected_options(plan_set, expectation, vector_dir='<vector_dir>'):
    options = []
    if RETAIN_VECTORS[plan_set]:
        options += ['--vector-dir', vector_dir]
    if MEMORY_CAPPED[expectation['kind']]:
        options += ['--memory-cap-mib', str(MEMORY_CAP_MIB)]
    if plan_set.startswith('E2e'):
        options += ['--label', str(expectation['roi_label'])]
    return options


def expected_run_settings(plan_set, expectation):
    kind = expectation['kind']
    return {'engine': expectation['engine'], 'environment': expectation['environment'], 'harness': HARNESS,
            'mode': 'coverage', 'repeats': 1, 'warmup_pairs_per_worker': 0, 'native_threads': 1,
            'timeout_seconds_per_pair': TIMEOUT_SECONDS[kind], 'roi_label': expectation['roi_label'],
            'memory_cap_mib': MEMORY_CAP_MIB if MEMORY_CAPPED[kind] else None,
            'retain_native_vectors': RETAIN_VECTORS[plan_set], 'max_concurrent_workers': MAX_CONCURRENT[kind],
            'harness_options': expected_options(plan_set, expectation)}


def run_settings_problems(plan_set, expectation, settings):
    if not isinstance(settings, dict):
        return ['the run settings are missing']
    problems = [f'run setting {key} is {settings.get(key)!r}, not {value!r}'
                for key, value in expected_run_settings(plan_set, expectation).items()
                if canonical(settings.get(key)) != canonical(value)]
    if '--timeout-seconds' in (settings.get('harness_options') or []):
        problems.append('--timeout-seconds is given')
    return problems


def index_relative(plan_set):
    return f'{RESULTS}/{ARM_FOLDER[plan_set]}/plans/{plan_set}_plan_index.json'


def private_record_path(settings, plan_set):
    return settings['revpriv']/plan_set/'plans'/f'{plan_set}_plans_private.json'


def attempt_label(settings, plan_set=None, attempt=None):
    """The attempt meant: attempt, else the configured attempt for the configured plan set, else the first."""
    own = plan_set is None or plan_set == settings.get('plan_set')
    return attempt or (settings.get('attempt') if own else None) or FIRST


def run_folders(settings, plan_set=None, attempt=None):
    """The public and private run folders of an attempt (E2-L06): <arm>/<set>_run/ and REVPRIV/<set>/run/ for the first
    attempt; <arm>/<set>_technical_retry_<n>/run/ and REVPRIV/<set>/technical_retry_<n>/run/ for technical retry n.
    Without attempt: the configured attempt for the configured plan set, the first attempt for any other."""
    attempt = attempt_label(settings, plan_set, attempt)
    plan_set = plan_set or settings['plan_set']
    arm = settings['root']/RESULTS/ARM_FOLDER[plan_set]
    if attempt == FIRST:
        return {'public': arm/f'{plan_set}_run', 'private': settings['revpriv']/plan_set/'run'}
    return {'public': arm/f'{plan_set}_{attempt}'/'run', 'private': settings['revpriv']/plan_set/attempt/'run'}


def run_paths(settings, plan_id, plan_set=None):
    """Absolute paths of one plan's files and run folders, built as e2_plans.run_paths builds them."""
    plan_set = plan_set or settings['plan_set']
    clone, revpriv, arm = settings['root'], settings['revpriv'], ARM_FOLDER[plan_set]
    return {'harness': str(clone/HARNESS), 'plan': str(clone/RESULTS/arm/'plans'/f'{plan_id}_plan.json'),
            'freeze': str(clone/RESULTS/arm/'plans'/f'{plan_id}_freeze.json'),
            'manifest': str(revpriv/plan_set/'plans'/f'{plan_id}_inputs.json'),
            'output': str(clone/RESULTS/arm/plan_id), 'logs': str(revpriv/plan_set/'logs_private'/plan_id),
            'vectors': str(revpriv/plan_set/'vectors'/plan_id)}


def attempt_paths(settings, plan_id, attempt=None, plan_set=None):
    """run_paths with the harness folders of an attempt (E2-L06): the first attempt writes where e2_plans.run_paths
    puts it; technical retry n writes to <arm>/<set>_technical_retry_<n>/<plan>/ and
    REVPRIV/<set>/technical_retry_<n>/{logs_private,vectors}/<plan>/."""
    attempt = attempt_label(settings, plan_set, attempt)
    plan_set = plan_set or settings['plan_set']
    paths = run_paths(settings, plan_id, plan_set)
    if attempt != FIRST:
        clone, revpriv, arm = settings['root'], settings['revpriv'], ARM_FOLDER[plan_set]
        paths.update(output=str(clone/RESULTS/arm/f'{plan_set}_{attempt}'/plan_id),
                     logs=str(revpriv/plan_set/attempt/'logs_private'/plan_id),
                     vectors=str(revpriv/plan_set/attempt/'vectors'/plan_id))
    return paths


def retry_command(command, paths):
    """The verified harness command with only the values of --output, --private-log-dir and --vector-dir replaced by
    the folders of the attempt (E2-L06)."""
    command = list(command)
    for option, key in RETRY_OPTIONS.items():
        positions = [position for position, token in enumerate(command) if token == option]
        if len(positions) > 1 or (positions and positions[0]+1 >= len(command)) or \
                (not positions and option != '--vector-dir'):
            raise CheckFailed(f'the verified harness command does not give {option} exactly once with a value')
        if positions:
            command[positions[0]+1] = paths[key]
    return command


def retry_numbers(settings, plan_set=None):
    """(numbers n of the technical-retry folders of a plan set, names of folders that look like retry folders without
    the canonical name): public <arm>/<set>_technical_retry_<n>/ and private REVPRIV/<set>/technical_retry_<n>/."""
    plan_set = plan_set or settings['plan_set']
    numbers, odd = set(), []
    for folder, prefix in ((settings['root']/RESULTS/ARM_FOLDER[plan_set], f'{plan_set}_'),
                           (settings['revpriv']/plan_set, '')):
        try:
            names = sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []
        except OSError:
            names = []
        for name in names:
            if not name.startswith(prefix+'technical_retry'):
                continue
            match = TECHNICAL_RETRY.fullmatch(name[len(prefix):])
            if match:
                numbers.add(int(match.group(1)))
            else:
                odd.append(name)
    return sorted(numbers), sorted(odd)


def attempts_of(settings, plan_set=None):
    """The attempts of a plan set that have folders, in order: first, then technical_retry_<n> by n."""
    return [FIRST]+[f'technical_retry_{number}' for number in retry_numbers(settings, plan_set)[0]]


def expected_command(settings, plan_set, expectation, paths):
    """The harness command of one plan, rebuilt from the protocol rules (launcher conventions of run_e0b.py)."""
    command = [str(settings['roots']['environments'][expectation['environment']]), '-I', '-X', 'utf8', '-B',
               paths['harness'], '--engine', expectation['engine'], '--plan', paths['plan'], '--freeze',
               paths['freeze'], '--private-inputs', paths['manifest'], '--output', paths['output'],
               '--private-log-dir', paths['logs']]
    return command+expected_options(plan_set, expectation, paths['vectors'])


def symbolic(settings, path):
    """Path-free name of a location: relative to the repository, else REVPRIV/..., else the file name."""
    path = Path(os.path.abspath(path))
    for prefix, base in (('', settings['root']), ('REVPRIV/', settings['revpriv'])):
        try:
            return prefix+path.relative_to(Path(os.path.abspath(base))).as_posix()
        except ValueError:
            continue
    return path.name


def public_command(settings, plan_set, expectation, paths):
    names = {key: symbolic(settings, value) for key, value in paths.items()}
    command = [f"<{expectation['environment']}>", '-I', '-X', 'utf8', '-B', HARNESS, '--engine', expectation['engine'],
               '--plan', names['plan'], '--freeze', names['freeze'], '--private-inputs', names['manifest'],
               '--output', names['output'], '--private-log-dir', names['logs']]
    return command+expected_options(plan_set, expectation, names['vectors'])


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    for variable in THREAD_VARIABLES:
        environment[variable] = '1'
    return environment


# ------------------------------------------------------------------ git (read only, no optional locks)

def git_output(root, *arguments, binary=False):
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    process = subprocess.run(['git', '-C', str(root), *arguments], capture_output=True, check=True, env=environment)
    return process.stdout if binary else process.stdout.decode('utf-8')


def committed_state(root, relatives):
    """HEAD commit and branch, and for each repository file whether HEAD holds it, the SHA-256 of its HEAD blob and of
    the working file, its porcelain status (empty when the index and working tree equal HEAD) and its last commit."""
    head = {'commit': git_output(root, 'rev-parse', 'HEAD').strip(),
            'branch': git_output(root, 'rev-parse', '--abbrev-ref', 'HEAD').strip()}
    states = {}
    for relative in sorted(set(relatives)):
        path = Path(root)/relative
        state = {'in_head': False, 'head_blob_sha256': None, 'worktree_sha256': sha256_or_none(path), 'status': None,
                 'last_commit': None}
        listing = [item for item in git_output(root, 'ls-tree', '-z', 'HEAD', '--', relative, binary=True).split(b'\0')
                   if item]
        if len(listing) == 1:
            meta, _, name = listing[0].partition(b'\t')
            fields = meta.split()
            if name.decode('utf-8') == relative and len(fields) == 3 and fields[1] == b'blob':
                blob = git_output(root, 'cat-file', 'blob', fields[2].decode('ascii'), binary=True)
                state.update(in_head=True, head_blob_sha256=sha256_bytes(blob))
        state['status'] = git_output(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all', '--',
                                     relative).replace('\0', ' ').strip()
        state['last_commit'] = git_output(root, 'log', '-1', '--format=%H', '--', relative).strip() or None
        states[relative] = state
    return head, states


def is_committed(state):
    """Tracked in HEAD, with the index and the working tree equal to HEAD and the working bytes equal to the blob."""
    state = state or {}
    return bool(state.get('in_head') and state.get('status') == '' and state.get('worktree_sha256') is not None
                and state.get('worktree_sha256') == state.get('head_blob_sha256'))


def describe_state(state):
    state = state or {}
    if state.get('worktree_sha256') is None and not state.get('in_head'):
        return 'missing'
    if not state.get('in_head'):
        return 'not in HEAD'
    if state.get('status'):
        return 'status ' + str(state['status'])[:2].strip()
    if state.get('worktree_sha256') != state.get('head_blob_sha256'):
        return 'working file differs from HEAD'
    return 'unknown'


def repository_status_lines(root):
    """git status (porcelain, untracked files listed) of the whole repository; None if it cannot be read."""
    try:
        text = git_output(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all')
    except (OSError, subprocess.CalledProcessError):
        return None
    return sorted(entry for entry in text.split('\0') if entry)


def public_push_state(root):
    """Remote-tracking branches that contain HEAD (Section 13 item 6), as last fetched or pushed."""
    try:
        text = git_output(root, 'branch', '-r', '--contains', 'HEAD')
    except (OSError, subprocess.CalledProcessError):
        return {'remote_branches_containing_head': None}
    return {'remote_branches_containing_head': sorted(line.strip() for line in text.splitlines()
                                                      if line.strip() and '->' not in line),
            'note': 'as last fetched or pushed; a push recorded by the repository host is the public timestamp'}


# ------------------------------------------------------------------ host processes (Section 1.5 item 5)

# Host processes (contract item 6): moved unchanged to e2_plans.py; these names are thin aliases of that code.
python_processes = e2_plans.python_processes


script_name = e2_plans.script_name


own_tree = e2_plans.own_tree


def other_revision_processes(listing=None, own_pid=None, markers=REVISION_PROCESS_MARKERS):
    """Thin alias of e2_plans.other_revision_processes: revision launchers, harnesses and workers on the host outside
    this process tree, path-free [{'pid', 'name', 'reason', 'script'}]; None if the listing is unavailable. A process
    whose command line cannot be read counts as a revision process."""
    return e2_plans.other_revision_processes(listing, own_pid, markers)


def process_label(item):
    """The path-free name of a listed process (name, or the earlier key script)."""
    item = item if isinstance(item, dict) else {}
    return str(item.get('name') or item.get('script') or item.get('reason') or 'unknown')


def processes_naming(folders, listing=None, own_pid=None):
    """Live processes outside this process tree whose command line names one of the folders; None if the listing is
    unavailable."""
    processes = python_processes() if listing is None else listing
    if processes is None:
        return None
    excluded = own_tree(processes, os.getpid() if own_pid is None else own_pid)
    names = [str(Path(folder)).lower() for folder in folders]
    return [{'pid': item['pid'], 'script': script_name(item['command'])} for item in processes
            if item['pid'] not in excluded and item['command'] is not None
            and any(name in item['command'].lower() for name in names)]


# ------------------------------------------------------------------ host state while workers run

def hold_awake():
    """Keep the host from sleeping while controllers run (SetThreadExecutionState on the launcher's thread)."""
    if sys.platform != 'win32':
        return {'held': False, 'reason': 'not Windows'}
    try:
        import ctypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.SetThreadExecutionState.restype = ctypes.c_uint32
        kernel.SetThreadExecutionState.argtypes = (ctypes.c_uint32,)
        previous = kernel.SetThreadExecutionState(0x80000000 | 0x00000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        return {'held': previous != 0, 'api': 'SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)',
                'held_from_utc': now()}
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
    return now()


class LauncherLock:
    """An exclusive lock on REVPRIV/E2_launcher/launcher.lock, held by a launcher from before its checks until its run
    record is written and by a close-out while it reads and writes. The operating system releases it when the holding
    process ends, also on a hard termination, so no two E2 launchers (or a launcher and a close-out) run at once."""

    def __init__(self, revpriv):
        self.path = Path(revpriv)/'E2_launcher'/'launcher.lock'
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


class ControllerJob:
    """A Windows job object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE: every controller and its workers end when the
    launcher ends, including on TerminateProcess or a closed console. A controller is created suspended, assigned to
    the job and only then resumed, so that the process it starts at once (the interpreter redirector of a virtual
    environment starts the base interpreter) is always in the job. The job is required (E2-L07): if it cannot be
    created the launch is refused, and a controller that cannot be assigned to it is stopped while still suspended."""

    CREATE_SUSPENDED = 0x00000004
    required = True

    def __init__(self):
        self.handle, self.kernel, self.ntdll, self.assigned, self.errors = None, None, None, 0, []
        self.created = False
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

            ntdll = ctypes.WinDLL('ntdll')
            ntdll.NtResumeProcess.restype = ctypes.c_long
            ntdll.NtResumeProcess.argtypes = (wintypes.HANDLE,)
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
            self.handle, self.kernel, self.ntdll, self.created = handle, kernel, ntdll, True
        except (OSError, AttributeError, ValueError) as error:
            self.errors.append(type(error).__name__)

    def creationflags(self):
        return self.CREATE_SUSPENDED if self.handle is not None else 0

    def assign(self, process):
        """Assign a process created with creationflags() to the job, then resume it. A process that cannot be assigned
        is stopped while still suspended (False); one that cannot be resumed is stopped and reported (OSError)."""
        if self.handle is None:
            return False
        if not self.kernel.AssignProcessToJobObject(self.handle, int(process._handle)):
            self.errors.append('AssignProcessToJobObject')
            try:
                process.kill()
                process.wait()
            except OSError:
                self.errors.append('kill_after_failed_assignment')
            return False
        self.assigned += 1
        if self.ntdll.NtResumeProcess(int(process._handle)) != 0:
            self.errors.append('NtResumeProcess')
            process.kill()
            process.wait()
            raise OSError('A controller created suspended could not be resumed.')
        return True

    def close(self):
        if self.handle is not None:
            self.kernel.CloseHandle(self.handle)
            self.handle = None

    def record(self, started=None):
        """started: the controllers whose process ran; each must have been assigned to the job."""
        return {'required': True, 'created': self.created,
                'kill_on_launcher_exit': self.created and (started is None or self.assigned == started),
                'controllers_assigned': self.assigned, 'controllers_started': started, 'errors': self.errors[:20]}


def terminate_tree(process):
    """Stop a controller and its worker processes."""
    if process.poll() is not None:
        return
    if sys.platform == 'win32':
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(process.pid)], capture_output=True, check=False)
    else:
        process.kill()
    try:
        process.wait(timeout=60)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


# ------------------------------------------------------------------ settings

def make_settings(plan_set, root, roots_path, roots, *, preflight, verify_plans, committed_state, host_processes,
                  process_listing=None, harness_functions=None, power_state=None, repository_status=None,
                  push_state=None, order_exceptions=None, deviations=(), technical_retry=None, attempt=None,
                  poll_seconds=POLL_SECONDS, e2_code=E2_CODE, launcher_file=None, launcher_environment=None,
                  job_object=True, job_factory=None, now=None, d6_prerequisites=None, freeze_state=None,
                  committed_text=None, pushed=None, cited_deviation=None, check_study_index=None, hash_file=None,
                  watch_retries=WATCH_RETRIES, watch_retry_seconds=WATCH_RETRY_SECONDS):
    """The launcher configuration. The study configuration (study_settings) fills it with the frozen roots manifest and
    the real checks; the self-test fills it with a synthetic repository and stand-ins for the checks it cannot run.
    now: the clock (an aware UTC datetime); the git-based checks (committed_text, pushed, cited_deviation,
    freeze_state, d6_prerequisites, check_study_index) default to e2_plans on root."""
    if plan_set not in PLAN_SETS:
        raise ValueError(f'Unknown plan set {plan_set}.')
    root, roots_path = Path(root).resolve(), Path(roots_path).resolve()
    if attempt is not None and attempt != FIRST and not TECHNICAL_RETRY.fullmatch(str(attempt)):
        raise ValueError(f'Unknown attempt {attempt!r}.')
    return {'plan_set': plan_set, 'root': root, 'roots_path': roots_path, 'roots': roots,
            'roots_sha256': sha256_file(roots_path), 'revpriv': Path(roots['roots']['REVPRIV']),
            'preflight': preflight, 'verify_plans': verify_plans, 'committed_state': committed_state,
            'host_processes': host_processes, 'process_listing': process_listing or python_processes,
            'harness_functions': harness_functions or (lambda: e2_plans.load_harness(root)),
            'power_state': guarded(power_state or revision_preflight.power_state),
            'repository_status': repository_status or (lambda: repository_status_lines(root)),
            'push_state': push_state or (lambda: public_push_state(root)),
            'order_exceptions': dict(order_exceptions or {}), 'deviations': list(deviations or ()),
            'technical_retry': technical_retry, 'attempt': attempt or FIRST, 'poll_seconds': float(poll_seconds),
            'e2_code': tuple(e2_code), 'launcher_file': Path(launcher_file or __file__).resolve(),
            'launcher_environment': launcher_environment, 'job_object': bool(job_object),
            'job_factory': job_factory or (ControllerJob if job_object else NoJob),
            'now': now or (lambda: datetime.now(timezone.utc)),
            'd6_prerequisites': d6_prerequisites or (lambda: e2_plans.d6_prerequisites(root)),
            'freeze_state': freeze_state or (
                lambda current, named: e2_plans.e2_freeze_state(root, current, named)),
            'committed_text': committed_text or (lambda relative: e2_plans.committed_text(root, relative)),
            'pushed': pushed or (lambda relative: e2_plans.pushed(root, relative)),
            'cited_deviation': cited_deviation or (
                lambda identifier, **options: e2_plans.cited_deviation(root, identifier, **options)),
            'check_study_index': check_study_index or (
                lambda name, verified: e2_plans.check_study_index(name, verified, clone=root)),
            'hash_file': hash_file or sha256_or_none, 'watch_retries': int(watch_retries),
            'watch_retry_seconds': float(watch_retry_seconds)}


def parse_order_exceptions(values):
    """--order-exception ITEM=D<k> or ITEM=absent (E2-L05), once per item; ITEM one of ORDER, absent only for an E2
    plan set."""
    exceptions = {}
    for value in values or []:
        match = ORDER_EXCEPTION.fullmatch(str(value))
        if match is None or match.group('item') not in ORDER or match.group('item') in exceptions or \
                (match.group('value') == 'absent' and match.group('item') in D6_ITEMS):
            raise EarlyRefusal('order_exception_argument',
                               'use ITEM=D<k> (a committed DEVIATIONS.md entry that names ITEM) or ITEM=absent (an E2 '
                               'plan set that predictions.json records as absent), once per item; ITEM one of '
                               + ', '.join(ORDER))
        exceptions[match.group('item')] = match.group('value')
    return exceptions


def parse_deviations(values):
    """--deviation D<k> (E2-L07), each entry once."""
    names = [str(value) for value in values or []]
    if any(not e2_plans.DEVIATION_ID.fullmatch(name) for name in names) or len(set(names)) != len(names):
        raise EarlyRefusal('deviation_argument', 'use --deviation D<k> once per committed DEVIATIONS.md entry')
    return names


def parse_technical_retry(value):
    """--technical-retry <reason code> (E2-L06): [a-z0-9_]{1,80}; None without the option."""
    if value is None:
        return None
    if not REASON_CODE.fullmatch(str(value)):
        raise EarlyRefusal('technical_retry_argument', 'give a reason code of 1-80 characters a-z, 0-9 and _')
    return str(value)


def parse_attempt(value):
    """--attempt (with --close-out): first or technical_retry_<n>; None without the option."""
    if value is None:
        return None
    if str(value) != FIRST and not TECHNICAL_RETRY.fullmatch(str(value)):
        raise EarlyRefusal('attempt_argument', 'use --attempt first or --attempt technical_retry_<n>')
    return str(value)


def study_preflight(roots_path, plan_set, e2_code=E2_CODE):
    """preflight.py with every E2 file required (the fixed list and every tracked E2 file); git without optional
    index locks."""
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    tracked = git_output(ROOT, 'ls-files', '--', CODE_DIRECTORY).splitlines()
    required = sorted(set(e2_code) | {path for path in tracked if E2_FILE.fullmatch(path)})
    return revision_preflight.preflight(roots_path, plan_set, list(PREFLIGHT_ENVIRONMENTS),
                                        [ROOT/relative for relative in required])


def study_settings(roots_path, plan_set, order_exceptions=None, *, deviations=(), technical_retry=None, attempt=None):
    """The study configuration from the frozen roots manifest. Raises EarlyRefusal, writing nothing, if the revision
    freeze record, the roots manifest, the repository or the interpreter cannot be trusted."""
    roots_path = Path(roots_path)
    try:
        freeze_bytes = (ROOT/REVISION_FREEZE).read_bytes()
        roots_bytes = roots_path.read_bytes()
    except OSError as error:
        raise EarlyRefusal('roots_or_freeze_unreadable', type(error).__name__) from None
    if sha256_bytes(freeze_bytes) != REVISION_FREEZE_SHA256:
        raise EarlyRefusal('revision_freeze_sha256_differs')
    try:
        bound = json.loads(freeze_bytes.decode('utf-8'))['private_roots_manifest']['sha256']
    except (ValueError, KeyError, TypeError) as error:
        raise EarlyRefusal('revision_freeze_unreadable', type(error).__name__) from None
    if sha256_bytes(roots_bytes) != bound:
        raise EarlyRefusal('roots_manifest_sha256_differs_from_freeze')
    try:
        roots = json.loads(roots_bytes.decode('utf-8'))
        clone = Path(roots['roots']['CLONE']).resolve()
        revpriv = Path(roots['roots']['REVPRIV'])
        environments = {name: Path(value) for name, value in roots['environments'].items()}
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise EarlyRefusal('roots_manifest_unreadable', type(error).__name__) from None
    if clone != ROOT:
        raise EarlyRefusal('roots_clone_is_not_this_repository')
    if not revpriv.is_dir() or inside(revpriv, ROOT):
        raise EarlyRefusal('revpriv_unusable')
    launcher_environment = None
    for name in LAUNCHER_ENVIRONMENTS:
        try:
            if environments.get(name) is not None and os.path.samefile(sys.executable, environments[name]):
                launcher_environment = name
                break
        except OSError:
            continue
    if launcher_environment is None:
        raise EarlyRefusal('interpreter_is_not_a_protocol_environment', 'use ' + ' or '.join(LAUNCHER_ENVIRONMENTS))
    missing = [name for name in ENVIRONMENTS.values() if environments.get(name) is None or not environments[name].is_file()]
    if missing:
        raise EarlyRefusal('engine_interpreter_missing', missing)
    if sys.platform != 'win32':
        raise EarlyRefusal('not_windows', 'the memory watchdog and the job object use the Windows API')
    resolved = roots_path.resolve()
    return make_settings(
        plan_set, ROOT, resolved, roots,
        preflight=lambda: study_preflight(resolved, plan_set),
        verify_plans=lambda: e2_plans.verify_plan_set(plan_set, resolved),
        committed_state=lambda relatives: committed_state(ROOT, relatives),
        host_processes=other_revision_processes, order_exceptions=order_exceptions, deviations=deviations,
        technical_retry=technical_retry, attempt=attempt, launcher_environment=launcher_environment)


# ------------------------------------------------------------------ launch checks

def attempt_evidence(settings, plan_set=None, attempt=None):
    """What shows that an attempt began: its run folders or the harness folder of any of its plans. Without attempt:
    every attempt of the plan set (the first and each technical retry), and any retry folder without the canonical
    name."""
    plan_set = plan_set or settings['plan_set']
    found = []
    for name in [attempt] if attempt else attempts_of(settings, plan_set):
        label = '' if name == FIRST else f'{name} '
        found += [f'{label}{key} run folder' for key, path in run_folders(settings, plan_set, name).items()
                  if path.exists()]
        if name != FIRST and run_folders(settings, plan_set, name)['public'].parent.exists():
            found.append(f'{name} public folder')
        for plan_id in expected_plan_ids(plan_set):
            paths = attempt_paths(settings, plan_id, name, plan_set)
            found += [f'{label}{plan_id} {key} folder' for key in ('output', 'logs', 'vectors')
                      if Path(paths[key]).exists()]
    if not attempt:
        found += [f'{name} (a technical-retry folder without the canonical name)'
                  for name in retry_numbers(settings, plan_set)[1]]
    return list(dict.fromkeys(found))


def e2_set_state(settings, plan_set):
    """The run records of an earlier E2 plan set (E2-L05): its first attempt and every technical retry that has
    folders must each have a run record of this protocol and plan set."""
    attempts, problems = {}, []
    for attempt in attempts_of(settings, plan_set):
        path = run_folders(settings, plan_set, attempt)['public']/'run_record.json'
        value = read_json_or_none(path)
        if isinstance(value, dict) and value.get('schema') == SCHEMA_RUN_RECORD and value.get('plan_set') == plan_set \
                and value.get('protocol_id') == PROTOCOL_ID:
            attempts[attempt] = {'file': symbolic(settings, path), 'run_record_sha256': sha256_or_none(path),
                                 'interrupted': value.get('interrupted')}
        else:
            problems.append(f"{symbolic(settings, path)} is missing or is not a run record of {plan_set}")
    return {'status': 'run_record' if not problems else 'missing', 'attempts': attempts, 'problems': problems,
            'run_record_sha256': (attempts.get(FIRST) or {}).get('run_record_sha256')}


def has_attempt(settings, plan_set):
    """A plan set has an attempt once the run metadata of its first attempt or of a technical retry exists."""
    return any((run_folders(settings, plan_set, attempt)['public']/'run_metadata.json').exists()
               for attempt in attempts_of(settings, plan_set))


def readings_digests(root):
    """The SHA-256 of the four E2 readings lists (an order exception or a deviation may not be a readings amendment)."""
    try:
        found = set(e2_plans.known_readings_digests(root))
    except Exception:  # noqa: BLE001  (the launcher's own list is always included)
        found = set()
    return tuple(sorted(found | {readings_sha256()}))


def committed_document(settings, relative):
    """(text, SHA-256) of the HEAD blob of a repository file whose working file equals it; (None, None) otherwise."""
    try:
        text = settings['committed_text'](relative)
    except Exception:  # noqa: BLE001
        text = None
    if isinstance(text, bytes):
        try:
            text = text.decode('utf-8')
        except UnicodeDecodeError:
            text = None
    if not isinstance(text, str):
        return None, None
    try:
        working = (settings['root']/relative).read_bytes().decode('utf-8')
    except (OSError, UnicodeDecodeError):
        return None, None
    if working != text:
        return None, None
    return text, sha256_bytes(text.encode('utf-8'))


def absent_in_predictions(settings, item):
    """(absent, predictions SHA-256): the committed predictions.json records the E2 plan set item as absent."""
    text, digest = committed_document(settings, PREDICTIONS)
    try:
        document = json.loads(text) if text is not None else None
    except ValueError:
        document = None
    records = prediction_layout(document)[0] if isinstance(document, dict) else None
    record = records.get(item) if isinstance(records, dict) else None
    return isinstance(record, dict) and record.get('status') == 'absent', digest


def cite_order_exception(settings, item, identifier, digests):
    """An order exception ITEM=D<k>: a committed DEVIATIONS.md entry that names the item and is no readings amendment."""
    cited = settings['cited_deviation'](identifier, must_name=(item,), readings_digests=digests)
    if any(title in str(cited.get('heading')) for title in e2_plans.READINGS_TITLES):
        raise e2_plans.PlanError(f'{identifier} is a readings amendment; it cannot be an order exception')
    return {key: cited.get(key) for key in ('id', 'heading', 'utc', 'entry_sha256', 'file_sha256')}


def order_state(settings):
    """E2-L05 (Section 4 as amended by D6 and D7). Every earlier ORDER item has its run records (D6 items through
    e2_plans.d6_prerequisites; an earlier E2 plan set: its first attempt and every technical retry), or is named with
    --order-exception ITEM=D<k> or ITEM=absent; no later item has an attempt unless it is named with ITEM=D<k>. A name
    that matches neither case refuses the launch."""
    plan_set = settings['plan_set']
    position = ORDER.index(plan_set)
    earlier, later = ORDER[:position], ORDER[position+1:]
    exceptions = dict(settings['order_exceptions'])
    problems, items = [], {}
    digests = readings_digests(settings['root'])
    try:
        d6 = settings['d6_prerequisites']()
    except Exception as error:  # noqa: BLE001
        d6 = {}
        problems.append(f'the run records of E5, E6b, E3 and E4 could not be checked ({type(error).__name__})')
    for item in exceptions:
        if item == plan_set:
            problems.append(f'--order-exception names {item}, the plan set of this launch')
    for item in earlier:
        if item in D6_ITEMS:
            state = d6.get(item) if isinstance(d6, dict) else None
            state = state if isinstance(state, dict) else {}
            satisfied = state.get('status') == 'run_record' and not state.get('problems')
            detail = '; '.join(str(problem) for problem in state.get('problems') or []) or 'no run record'
            record = {'status': 'run_record', 'file': state.get('file'), 'run_record_sha256': state.get('sha256'),
                      'cites': 'D6'} if satisfied else None
        else:
            state = e2_set_state(settings, item)
            satisfied = state['status'] == 'run_record'
            detail = '; '.join(state['problems']) or 'no run record'
            record = {'status': 'run_record', 'run_record_sha256': state['run_record_sha256'],
                      'attempts': state['attempts']} if satisfied else None
        if satisfied:
            items[item] = record
            if item in exceptions:
                problems.append(f'--order-exception names {item}, which has its run records')
            continue
        value = exceptions.get(item)
        if value is None:
            problems.append(f'{item} precedes {plan_set} (Section 4 as amended by D6) and lacks its run records '
                            f'({detail}); name it with --order-exception {item}=D<k> to launch out of order')
        elif value == 'absent':
            absent, digest = absent_in_predictions(settings, item)
            if item in D6_ITEMS or not absent:
                problems.append(f'--order-exception {item}=absent: the committed predictions.json does not record '
                                f'{item} as absent')
            else:
                items[item] = {'status': 'absent', 'predictions_sha256': digest}
        else:
            try:
                items[item] = {'status': 'exception', 'deviation': cite_order_exception(settings, item, value, digests),
                               'missing': detail}
            except e2_plans.PlanError as error:
                problems.append(f'--order-exception {item}={value}: {error}')
            except Exception as error:  # noqa: BLE001
                problems.append(f'--order-exception {item}={value} could not be checked ({type(error).__name__})')
    later_with_attempt = []
    for item in later:
        if not has_attempt(settings, item):
            if item in exceptions:
                problems.append(f'--order-exception names {item}, which is neither an earlier item without its run '
                                'records nor a later item with an attempt')
            continue
        later_with_attempt.append(item)
        value = exceptions.get(item)
        if value is None or value == 'absent':
            problems.append(f'{item} follows {plan_set} (Section 4 as amended by D6) and already has an attempt; name '
                            f'it with --order-exception {item}=D<k> to launch out of order')
            continue
        try:
            items[item] = {'status': 'later_item_exception',
                           'deviation': cite_order_exception(settings, item, value, digests)}
        except e2_plans.PlanError as error:
            problems.append(f'--order-exception {item}={value}: {error}')
        except Exception as error:  # noqa: BLE001
            problems.append(f'--order-exception {item}={value} could not be checked ({type(error).__name__})')
    _, deviations_sha256 = committed_document(settings, DEVIATIONS)
    return {'rule': ORDER_RULE, 'items': items, 'exceptions': exceptions,
            'launched_after': [item for item in earlier if (items.get(item) or {}).get('status') == 'run_record'],
            'later_items_with_attempt': later_with_attempt, 'deviations_file_sha256': deviations_sha256,
            'problems': problems}


def analysis_cutoff(root):
    """The analysis cut-off of the revision freeze (Section 4; key analysis_cutoff.utc), an aware UTC time."""
    data = (Path(root)/REVISION_FREEZE).read_bytes()
    if sha256_bytes(data) != REVISION_FREEZE_SHA256:
        raise CheckFailed('the revision freeze record differs from its frozen SHA-256')
    text = json.loads(data.decode('utf-8'))['analysis_cutoff']['utc']
    return datetime.strptime(text, CUTOFF_FORMAT).replace(tzinfo=timezone.utc)


def cutoff_state(settings):
    """E2-L11: no plan set starts after the analysis cut-off, except one of an arm whose other plan set had an attempt
    started before it (ARM_PARTS); no technical retry starts after it. The clock is settings['now']."""
    plan_set = settings['plan_set']
    retry = settings.get('technical_retry') is not None or settings.get('attempt', FIRST) != FIRST
    try:
        cutoff = analysis_cutoff(settings['root'])
        moment = settings['now']()
        moment = moment.astimezone(timezone.utc)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, CheckFailed) as error:
        return {'reading': 'E2-L11', 'passed': False,
                'problems': [f'the analysis cut-off could not be checked ({type(error).__name__})']}
    record = {'reading': 'E2-L11', 'cutoff_utc': cutoff.isoformat(), 'checked_utc': moment.isoformat(),
              'before_cutoff': moment <= cutoff, 'other_parts_started_utc': {}, 'allowed_by': None, 'problems': []}
    if moment > cutoff and retry:
        record['problems'].append(f'the analysis cut-off ({cutoff.isoformat()}) has passed; no technical retry '
                                  'starts after it (E2-L11)')
    elif moment > cutoff:
        for other in ARM_PARTS[ARM_FOLDER[plan_set]]:
            if other == plan_set:
                continue
            metadata = read_json_or_none(run_folders(settings, other, FIRST)['public']/'run_metadata.json')
            started = e2_plans.parse_utc(metadata.get('recorded_before_first_worker_utc')) \
                if isinstance(metadata, dict) else None
            record['other_parts_started_utc'][other] = None if started is None else started.isoformat()
            if started is not None and started < cutoff and record['allowed_by'] is None:
                record['allowed_by'] = other
        if record['allowed_by'] is None:
            record['problems'].append(f'the analysis cut-off ({cutoff.isoformat()}) has passed and no other plan set '
                                      f'of arm {ARM_FOLDER[plan_set]} had an attempt started before it (E2-L11)')
    record['passed'] = not record['problems']
    return record


def code_rule(public, settings):
    """Section 1.4 from the preflight record: every E2 file committed, required by preflight and unmodified, at least
    one E2 analysis script, no untracked E2 file, and the running launcher equal to its committed bytes."""
    public = public if isinstance(public, dict) else {}
    tracked = public.get('code_files_sha256') if isinstance(public.get('code_files_sha256'), dict) else {}
    untracked = [str(path) for path in (public.get('untracked_files_not_part_of_this_run') or [])]
    required_by_preflight = set(public.get('experiment_files') or [])
    analysis = sorted(path for path in tracked if E2_ANALYSIS.fullmatch(path))
    required = sorted(set(settings['e2_code']) | {path for path in tracked if E2_FILE.fullmatch(path)})
    problems = []
    missing = sorted(set(settings['e2_code'])-set(tracked))
    if missing:
        problems.append('E2 files not committed: ' + ', '.join(missing))
    uncommitted = sorted(path for path in untracked if E2_FILE.fullmatch(path))
    if uncommitted:
        problems.append('untracked E2 files: ' + ', '.join(uncommitted))
    if not analysis:
        problems.append('no E2 analysis script (scripts/revision_2026_12/analysis/e2*.py) is committed')
    not_required = sorted(set(required)-required_by_preflight)
    if not_required:
        problems.append('preflight did not require: ' + ', '.join(not_required))
    running = sha256_or_none(settings['launcher_file'])
    if tracked.get(LAUNCHER) is None or tracked.get(LAUNCHER) != running:
        problems.append('the running launcher differs from its committed bytes')
    return {'required_files': required, 'analysis_scripts': analysis, 'uncommitted_e2_files': uncommitted,
            'e2_files_sha256': {path: tracked.get(path) for path in required}, 'launcher_sha256': running,
            'passed': not problems, 'problems': problems}


def code_freeze_state(settings, code):
    """E2-L07 (contract item 4): the current E2 files against every earlier passed E2 record
    (e2_plans.e2_freeze_state: preparation preflights, plan indexes, predictions.json, earlier run metadata). A
    difference needs committed entries named with --deviation that cover it; a --deviation without a difference
    refuses."""
    current = {path: value for path, value in sorted((code.get('e2_files_sha256') or {}).items())}
    try:
        state = settings['freeze_state'](current, list(settings['deviations']))
    except e2_plans.PlanError as error:
        return {'passed': False, 'problems': [f'the E2 code freeze could not be checked: {error}']}
    except Exception as error:  # noqa: BLE001  (no exception text: it may hold a private path)
        return {'passed': False, 'problems': [f'the E2 code freeze could not be checked ({type(error).__name__})']}
    state = state if isinstance(state, dict) else {}
    problems = [str(problem) for problem in state.get('problems') or []]
    uncovered = sorted(path for path, entries in (state.get('covered_by') or {}).items() if not entries)
    if uncovered:
        problems.append('the E2 code differs from an earlier passed E2 record and no entry named with --deviation '
                        'covers ' + ', '.join(uncovered[:10]))
    if state.get('passed') is not True and not problems:
        problems.append('the E2 code freeze did not pass')
    return {'reading': 'E2-L07', 'current_e2_files_sha256': current,
            'records': [{key: record.get(key) for key in ('file', 'sha256', 'kind', 'utc', 'e2_files_differing')}
                        for record in state.get('records') or [] if isinstance(record, dict)],
            'differing': state.get('differing') or {}, 'covered_by': state.get('covered_by') or {},
            'deviations': state.get('deviations') or [], 'passed': state.get('passed') is True and not problems,
            'problems': problems}


def binding_state(settings):
    """E2-L12: DEVIATIONS.md and CLARIFICATIONS.md, each committed (the working file equal to its HEAD blob) and
    pushed, record the launcher readings: one entry with their SHA-256 and every reading line verbatim
    (e2_plans.amendment_recorded on the HEAD blob), and the SHA-256 inside the section 'E2 — Coverage extension
    (Section 7)' (e2_plans.clarification_section on the HEAD blob; later sections are never searched)."""
    digest = readings_sha256()
    files, problems = {}, []
    for relative in (DEVIATIONS, CLARIFICATIONS):
        text, file_sha256 = committed_document(settings, relative)
        try:
            pushed = settings['pushed'](relative)
        except Exception:  # noqa: BLE001
            pushed = False
        pushed = pushed.get('pushed') is True if isinstance(pushed, dict) else pushed is True
        files[relative] = {'file': relative, 'committed': text is not None, 'file_sha256': file_sha256,
                           'pushed': pushed, 'text': text}
        if text is None:
            problems.append(f'{relative} is not committed with its working file equal to HEAD')
        if not pushed:
            problems.append(f'the last commit of {relative} is not on the pushed branch {BRANCH}')
    deviations, clarifications = files[DEVIATIONS], files[CLARIFICATIONS]
    entry = e2_plans.amendment_recorded(deviations['text'], LAUNCH_READINGS, digest) \
        if deviations['text'] is not None else None
    section = e2_plans.clarification_section(clarifications['text']) if clarifications['text'] is not None else None
    recorded = section is not None and digest in section
    if deviations['text'] is not None and entry is None:
        problems.append(f'the committed {DEVIATIONS} holds no single entry with the SHA-256 {digest} of the launcher '
                        'readings and every reading line verbatim; print it with --print-amendment, append it, commit '
                        'and push it')
    if clarifications['text'] is not None and not recorded:
        problems.append(f'the committed {CLARIFICATIONS} does not record the SHA-256 {digest} inside its one section '
                        f"'{E2_SECTION_NAME}'; print the block with --print-clarifications, add it, commit and push it")
    for item in files.values():
        item.pop('text')
    return {'reading': 'E2-L12', 'readings_sha256': digest, 'readings': [entry_['id'] for entry_ in LAUNCH_READINGS],
            'readings_entry': entry, 'deviations': deviations,
            'clarifications': {**clarifications, 'section': E2_SECTION_NAME, 'section_found': section is not None,
                               'records_sha256': recorded},
            'deviations_file_sha256': deviations['file_sha256'], 'clarifications_sha256': clarifications['file_sha256'],
            'passed': not problems, 'problems': problems}


def frozen_expected(root):
    """({file: SHA-256}, problems) of the frozen files a run depends on, read from the revision freeze (whose own
    SHA-256 is fixed): the freeze record itself, REVISION_PROTOCOL.md and its twin (protocol_files_sha256), every
    evaluated checker file (evaluated_checker_files_in_CLONE) and the frozen helper scripts (Appendix C.1 of the twin,
    as the harness checks them at its start)."""
    try:
        freeze_bytes = (Path(root)/REVISION_FREEZE).read_bytes()
        if sha256_bytes(freeze_bytes) != REVISION_FREEZE_SHA256:
            return {}, ['the revision freeze record differs from its frozen SHA-256']
        freeze = json.loads(freeze_bytes.decode('utf-8'))
        expected = {REVISION_FREEZE: REVISION_FREEZE_SHA256}
        for relative in (PROTOCOL_MD, PROTOCOL_TWIN):
            expected[relative] = freeze['protocol_files_sha256'][relative]
        expected.update(freeze['evaluated_checker_files_in_CLONE']['files_sha256'])
        twin_bytes = (Path(root)/PROTOCOL_TWIN).read_bytes()
        if sha256_bytes(twin_bytes) != expected[PROTOCOL_TWIN]:
            return expected, ['the protocol twin differs from the revision freeze']
        groups = json.loads(twin_bytes.decode('utf-8'))['appendix_C_input_hashes']['C.1_frozen_repository_files']['groups']
        appendix = {entry['path']: entry['sha256'] for group in groups.values() for entry in group['files']}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return {}, [f'the frozen files could not be read from the revision freeze ({type(error).__name__})']
    problems = []
    for path in FROZEN_HELPERS:
        if path in appendix:
            expected[path] = appendix[path]
        else:
            problems.append(f'{path} is not listed in Appendix C.1')
    unusable = sorted(str(path) for path, value in expected.items()
                      if not safe_relative(path) or not HEX64.fullmatch(str(value)))
    if unusable:
        problems.append('the revision freeze lists unusable entries: ' + ', '.join(unusable[:5]))
    return expected, problems


def frozen_helper_problems(root):
    """Section 1.2 as the harness checks it at its start: the frozen scripts it imports or copies equal Appendix C.1,
    read from the protocol twin whose SHA-256 the revision freeze binds."""
    expected, problems = frozen_expected(root)
    if problems:
        return problems
    return [f'{path} differs from Appendix C.1' for path in FROZEN_HELPERS
            if sha256_or_none(Path(root)/path) != expected[path]]


def check_plan(settings, entry, record, functions, problems):
    """One created plan: index entry, run settings, private record and command, plan, freeze (and the files it lists)
    and manifest files."""
    plan_set, plan_id = settings['plan_set'], entry['plan_id']
    arm = ARM_FOLDER[plan_set]
    expectation = plan_expectation(plan_set, plan_id)
    local = []
    for key in ('engine', 'collection', 'kind', 'roi_label', 'context_mm'):
        if canonical(entry.get(key)) != canonical(expectation[key]):
            local.append(f'index {key} is {entry.get(key)!r}, not {expectation[key]!r}')
    local += run_settings_problems(plan_set, expectation, entry.get('run_settings'))
    outputs = {'public': f'{RESULTS}/{arm}/{plan_id}', 'private_logs': f'REVPRIV/{plan_set}/logs_private/{plan_id}',
               'native_vectors': f'REVPRIV/{plan_set}/vectors/{plan_id}' if RETAIN_VECTORS[plan_set] else None}
    if entry.get('outputs') != outputs:
        local.append('index outputs differ from the convention')
    names = {'plan': f'{RESULTS}/{arm}/plans/{plan_id}_plan.json', 'freeze': f'{RESULTS}/{arm}/plans/{plan_id}_freeze.json',
             'harness_input_manifest': f'REVPRIV/{plan_set}/plans/{plan_id}_inputs.json'}
    local += [f'index {key} is not {value}' for key, value in names.items() if entry.get(key) != value]
    local += [f'index {key} is not a SHA-256' for key in ('plan_sha256', 'freeze_sha256', 'harness_input_manifest_sha256')
              if not HEX64.fullmatch(str(entry.get(key) or ''))]
    if type(entry.get('planned_slots')) is not int or entry['planned_slots'] < 1:
        local.append('index planned_slots')
    paths = run_paths(settings, plan_id)
    command = expected_command(settings, plan_set, expectation, paths)
    wanted = {'plan_id': plan_id, 'order': entry.get('order'), 'plan': paths['plan'], 'plan_sha256': entry.get('plan_sha256'),
              'freeze': paths['freeze'], 'freeze_sha256': entry.get('freeze_sha256'),
              'harness_input_manifest': paths['manifest'],
              'harness_input_manifest_sha256': entry.get('harness_input_manifest_sha256'), 'output': paths['output'],
              'private_log_dir': paths['logs'], 'vector_dir': paths['vectors'] if RETAIN_VECTORS[plan_set] else None,
              'command': command, 'environment_variables': dict(PRIVATE_ENVIRONMENT_RECORD)}
    differing = sorted(key for key in set(wanted) | set(record if isinstance(record, dict) else {})
                       if not isinstance(record, dict) or record.get(key) != wanted.get(key))
    if differing:
        local.append('the private record differs from the paths and command rebuilt from the protocol rules ('
                     + ', '.join(differing) + ')')
    plan, slots, freeze_files = None, [], {}
    try:
        data = Path(paths['plan']).read_bytes()
        if sha256_bytes(data) != entry.get('plan_sha256'):
            local.append('the plan file differs from the index')
        plan = functions['validate_plan'](json.loads(data.decode('utf-8')))
        slots = functions['planned_slots'](plan, expectation['engine'])
        other = [name for name in ENGINES if name != expectation['engine']]
        revision = plan.get('revision') or {}
        if len(slots) != entry.get('planned_slots') or any(functions['planned_slots'](plan, name) for name in other):
            local.append('the planned slots of the plan differ from the index')
        if plan.get('mode') != 'coverage' or canonical(plan.get('timeout_seconds_per_pair')) != \
                canonical(TIMEOUT_SECONDS[expectation['kind']]):
            local.append('the plan mode or per-pair timeout differs from the protocol')
        if revision.get('plan_id') != plan_id or revision.get('plan_set') != plan_set or \
                canonical(revision.get('run_settings')) != canonical(entry.get('run_settings')):
            local.append('the plan does not carry the run settings of the index')
        freeze_data = Path(paths['freeze']).read_bytes()
        if sha256_bytes(freeze_data) != entry.get('freeze_sha256'):
            local.append('the freeze file differs from the index')
        # E2-L07: every file the freeze lists is watched during the run against the SHA-256 the freeze gives.
        listed = json.loads(freeze_data.decode('utf-8')).get('files')
        if not isinstance(listed, dict) or not listed or not all(
                safe_relative(key) and HEX64.fullmatch(str(value)) for key, value in listed.items()):
            local.append('the freeze does not list its files as repository-relative paths with SHA-256 values')
        else:
            freeze_files = dict(sorted(listed.items()))
        if sha256_or_none(paths['manifest']) != entry.get('harness_input_manifest_sha256'):
            local.append('the harness input manifest differs from the index')
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        local.append(f'the plan files could not be checked ({type(error).__name__})')
    if not Path(command[0]).is_file():
        local.append(f"the {expectation['environment']} interpreter is missing")
    local += location_problems(settings, plan_set, paths)
    problems += [f'{plan_id}: {problem}' for problem in local]
    revision = (plan or {}).get('revision') or {}
    return {'plan_id': plan_id, 'order': entry.get('order'), 'engine': expectation['engine'],
            'environment': expectation['environment'], 'expectation': expectation, 'entry': entry,
            'plan_sha256': entry.get('plan_sha256'), 'freeze_sha256': entry.get('freeze_sha256'),
            'manifest_sha256': entry.get('harness_input_manifest_sha256'), 'slots': slots, 'paths': paths,
            'command': command, 'public_command': public_command(settings, plan_set, expectation, paths),
            'freeze_files': freeze_files, 'flags': revision.get('flags') or [],
            'inputs': len((plan or {}).get('inputs') or []),
            'workflows': [flow.get('id') for flow in (plan or {}).get('workflows') or [] if isinstance(flow, dict)]}


def location_problems(settings, plan_set, paths):
    """Section 1.5 item 6, as the harness controller checks it: public output under results/revision_2026_12/, private
    logs and native vectors outside the repository, all separate and not nested."""
    public, private = Path(paths['output']).resolve(), Path(paths['logs']).resolve()
    vectors = Path(paths['vectors']).resolve() if RETAIN_VECTORS[plan_set] else None
    if (settings['root']/RESULTS).resolve() not in public.parents or inside(private, settings['root']) or \
            (vectors is not None and inside(vectors, settings['root'])) or public == private or \
            public in private.parents or private in public.parents or \
            (vectors is not None and (vectors == private or private in vectors.parents or vectors in private.parents)):
        return ['the run folders do not meet the location rules of Section 1.5 item 6']
    return []


def check_plan_set(settings, index, index_sha256, private, functions):
    """The verified plan index and private record of the arm, checked against the protocol rules."""
    plan_set = settings['plan_set']
    problems = []
    if not (isinstance(index, dict) and index.get('schema') == SCHEMA_INDEX and index.get('protocol_id') == PROTOCOL_ID
            and index.get('plan_set') == plan_set):
        return [], ['the plan index has another schema, protocol or plan set']
    if index.get('label') != LABEL:
        problems.append('the plan index does not carry the Section 0.2 label')
    harness = index.get('harness') or {}
    if harness.get('file') != HARNESS or harness.get('sha256') != sha256_or_none(settings['root']/HARNESS):
        problems.append('the plan index names another harness or harness SHA-256')
    entries = index.get('plans')
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries) or \
            [entry.get('plan_id') for entry in entries] != list(expected_plan_ids(plan_set)):
        return [], problems+[f'the plan index does not list the plans {", ".join(expected_plan_ids(plan_set))}']
    if [entry.get('order') for entry in entries] != list(range(1, len(entries)+1)):
        problems.append('the plan order of the index')
    if any(entry.get('created') not in (True, False) for entry in entries):
        problems.append('the created flags of the index')
    record = index.get('not_planned_record') or {}
    if record.get('file') != f'{RESULTS}/{ARM_FOLDER[plan_set]}/plans/{plan_set}_not_planned.json' or \
            not HEX64.fullmatch(str(record.get('sha256') or '')):
        problems.append('the not-planned record of the index')
    for entry in entries:
        if entry.get('created') is not True:
            # A plan without an input keeps its settings and denominators in the index.
            found = run_settings_problems(plan_set, plan_expectation(plan_set, entry['plan_id']), entry.get('run_settings'))
            problems += [f"{entry['plan_id']}: {problem}" for problem in found]
    created = [entry for entry in entries if entry.get('created') is True]
    if not (isinstance(private, dict) and private.get('schema') == SCHEMA_PRIVATE_PLANS and
            private.get('protocol_id') == PROTOCOL_ID and private.get('plan_set') == plan_set and
            private.get('public_index_sha256') == index_sha256 and
            private.get('roots_manifest_sha256') == settings['roots_sha256'] and
            private.get('not_planned_record_sha256') == record.get('sha256')):
        return [], problems+['the private plan record does not bind this index, its not-planned record and the roots '
                             'manifest']
    stored = private.get('plans')
    if not isinstance(stored, list) or [item.get('plan_id') if isinstance(item, dict) else None for item in stored] != \
            [entry['plan_id'] for entry in created]:
        return [], problems+['the private plan record does not hold exactly the created plans of the index']
    plans = [check_plan(settings, entry, item, functions, problems) for entry, item in zip(created, stored)]
    return plans, problems


def load_plan_set(settings):
    """e2_plans.verify_plan_set and e2_plans.check_study_index (E2-L02), then the index and the private record read once
    and checked against the protocol."""
    plan_set = settings['plan_set']
    try:
        verified = settings['verify_plans']()
    except e2_plans.PlanError as error:
        raise CheckFailed(f'e2_plans.py --verify refused the plan set: {error}') from None
    try:
        settings['check_study_index'](plan_set, verified)
    except e2_plans.PlanError as error:
        raise CheckFailed(f'e2_plans.check_study_index refused the plan index: {error}') from None
    summary = (verified or {}).get('summary') or {}
    index, index_sha256 = read_document(settings['root']/index_relative(plan_set))
    private, private_sha256 = read_document(private_record_path(settings, plan_set))
    if index_sha256 != summary.get('index_sha256') or private_sha256 != summary.get('private_record_sha256'):
        raise CheckFailed('the plan index or the private plan record changed after their verification')
    functions = settings['harness_functions']()
    plans, problems = check_plan_set(settings, index, index_sha256, private, functions)
    return {'index': index, 'index_sha256': index_sha256, 'private_record_sha256': private_sha256,
            'verified_plans': summary.get('verified_plans'), 'plans': plans, 'functions': functions,
            'problems': problems}


def committed_files(settings, plans):
    """Every repository file of the launch that must be tracked in HEAD and byte-identical to it."""
    index = plans['index']
    files = {PREDICTIONS, CLARIFICATIONS, DEVIATIONS, index_relative(settings['plan_set']),
             index['not_planned_record']['file']}
    for plan in plans['plans']:
        files |= {plan['entry']['plan'], plan['entry']['freeze']}
    files |= set(index.get('bound_files_sha256') or {})
    prepared = index.get('prepared') or {}
    if prepared:
        files |= {prepared['receipt'], *(prepared.get('code_sha256') or {}), *(prepared.get('records_sha256') or {})}
    unsafe = sorted(path for path in files if not isinstance(path, str) or path.startswith('/') or '..' in path.split('/')
                    or '\\' in path or ':' in path)
    if unsafe:
        raise CheckFailed('the plan index names files outside the repository')
    return sorted(files)


def entry_pair_state(entry):
    """The predicted pair state of a slot entry: predicted_pair_state, or prediction.pair_state ('conflict' when both
    are given and differ)."""
    direct = entry.get('predicted_pair_state')
    nested = entry['prediction'].get('pair_state') if isinstance(entry.get('prediction'), dict) else None
    if direct is not None and nested is not None and direct != nested:
        return 'conflict'
    return direct if direct is not None else nested


def check_plan_slots(plan_set, plan_id, plan, entries):
    """The planned slot entries of predictions.json for one plan against its planned slots. Returns (problems,
    coverage)."""
    wanted = {canonical({key: slot[key] for key in PREDICTION_SLOT_FIELDS}): slot for slot in plan['slots']}
    seen, local = set(), {name: 0 for name in ('descriptor', 'unplanned', 'duplicate', 'state', 'violated', 'missing',
                                               'stray', 'listed')}
    predicted, without = 0, {}
    for listed_under, entry in entries:
        if entry.get('plan_set') != plan_set or any(key not in entry for key in PREDICTION_SLOT_FIELDS):
            local['descriptor'] += 1
            continue
        key = canonical({name: entry[name] for name in PREDICTION_SLOT_FIELDS})
        slot = wanted.get(key)
        descriptor = entry.get('slot_descriptor') if isinstance(entry.get('slot_descriptor'), dict) else entry
        if slot is None or any(name in descriptor and canonical(descriptor[name]) != canonical(slot[name])
                               for name in SLOT_DESCRIPTOR):
            local['unplanned'] += 1
            continue
        if key in seen:
            local['duplicate'] += 1
            continue
        seen.add(key)
        state, pair = entry.get('final_state'), entry_pair_state(entry)
        if state not in E2P_FINAL_STATES:
            local['state'] += 1
        elif state == 'completed':
            if pair == 'violated':
                local['violated'] += 1
            elif pair not in PREDICTED_STATES:
                local['missing'] += 1
            else:
                predicted += 1
        elif entry.get('predicted_pair_state') is not None or entry.get('prediction') is not None:
            local['stray'] += 1
        elif listed_under == 'plans':
            # In the layout with a plans object, a plan lists its predicted slots; the others are unpredicted_slots.
            local['listed'] += 1
        else:
            without[state] = without.get(state, 0)+1
    messages = {'descriptor': 'planned slot entries without the descriptor fields or of another plan set',
                'unplanned': 'planned slot entries that are not planned slots of the plan',
                'duplicate': 'duplicate planned slot entries',
                'state': 'planned slot entries without an E2-P final state',
                'violated': 'slot entries predicting violated, which is never predicted',
                'missing': 'completed slot entries without a predicted pair state (satisfied, indeterminate, unavailable)',
                'stray': 'slot entries that E2-P did not complete but that carry a prediction',
                'listed': 'slot entries that E2-P did not complete listed among the predicted slots of the plan'}
    problems = [f'{plan_id}: {count} {messages[name]}' for name, count in local.items() if count]
    if len(wanted)-len(seen):
        problems.append(f'{plan_id}: {len(wanted)-len(seen)} of {len(wanted)} planned slots are not in predictions.json')
    return problems, {'planned_slots': len(wanted), 'covered': len(seen), 'predicted': predicted,
                      'covered_without_prediction': dict(sorted(without.items()))}


def prediction_layout(predictions):
    """(plan-set records, plan heads, [(container, slot entry)], problems) of predictions.json as predict_states.py
    writes it: plan-set records under plan_set_records (or plan_sets); planned slot entries under plans (each plan's
    slots, the plans given as a list or keyed by plan_id) together with unpredicted_slots, or, without plans, the flat
    slots list. not_planned_slots (carried, no prediction) are not read."""
    problems = []
    if 'plan_set_records' in predictions and 'plan_sets' in predictions:
        problems.append('predictions.json holds both plan_set_records and plan_sets')
    records = predictions.get('plan_set_records', predictions.get('plan_sets'))
    heads, entries = {}, []
    if 'plans' in predictions:
        plans = predictions['plans']
        if isinstance(plans, dict):
            items = list(plans.items())
        elif isinstance(plans, list):
            items = [(item.get('plan_id') if isinstance(item, dict) else None, item) for item in plans]
        else:
            items = None
            problems.append('predictions.json: plans is neither a list nor an object')
        for key, plan in items or []:
            if not isinstance(key, str) or not isinstance(plan, dict) or plan.get('plan_id', key) != key or \
                    not isinstance(plan.get('slots'), list) or key in heads:
                problems.append(f'predictions.json: the plan entry {key!r} is not a plan with a slots list')
                continue
            heads[key] = plan
            entries += [('plans', entry) for entry in plan['slots']]
        unpredicted = predictions.get('unpredicted_slots', [])
        if isinstance(unpredicted, list):
            entries += [('unpredicted_slots', entry) for entry in unpredicted]
        else:
            problems.append('predictions.json: unpredicted_slots is not a list')
    elif isinstance(predictions.get('slots'), list):
        entries = [('slots', entry) for entry in predictions['slots']]
    else:
        problems.append('predictions.json has no plans and no slots list')
    return records, heads, entries, problems


def check_predictions(predictions, expected, complete):
    """predictions.json (schema of predict_states.py) against the plan sets of expected: {plan_set: {'index_sha256',
    'not_planned_sha256', 'private_record_sha256', 'plans': {plan_id: {'plan_sha256', 'freeze_sha256',
    'harness_input_manifest_sha256', 'planned_slots', 'slots'}}}}. complete (first E2 launch): predictions.json may hold
    no other plan set and no other plan. Returns (problems, {plan_id: coverage})."""
    if not isinstance(predictions, dict):
        return ['predictions.json is not a JSON object'], {}
    problems = []
    if predictions.get('schema') != SCHEMA_PREDICTIONS:
        problems.append(f'predictions.json does not have the schema {SCHEMA_PREDICTIONS}')
    if predictions.get('protocol_id') != PROTOCOL_ID:
        problems.append('predictions.json names another protocol')
    if predictions.get('label') != LABEL:
        problems.append('predictions.json does not carry the Section 0.2 label')
    plan_sets, heads, slots, found = prediction_layout(predictions)
    problems += found
    if not isinstance(plan_sets, dict) or found:
        return problems+([] if isinstance(plan_sets, dict) else ['predictions.json has no plan-set records']), {}
    by_plan, flags = {}, 0
    for container, entry in slots:
        if not isinstance(entry, dict) or entry.get('planned') not in (True, False):
            flags += 1
        elif entry['planned'] is False:
            # A carried (not-planned) slot: in the flat slots list; with a plans object it belongs to not_planned_slots.
            flags += container != 'slots'
        elif container == 'plans' and entry.get('plan_id') not in heads:
            flags += 1
        else:
            by_plan.setdefault(entry.get('plan_id'), []).append((container, entry))
    for key, plan in heads.items():
        flags += sum(1 for entry in plan['slots'] if isinstance(entry, dict) and entry.get('plan_id') != key)
    if flags:
        problems.append(f'{flags} slot entries of predictions.json are not planned slot entries of their plan')
    coverage = {}
    for plan_set, want in sorted(expected.items()):
        record = plan_sets.get(plan_set)
        if not isinstance(record, dict) or record.get('status') != 'present':
            problems.append(f'{plan_set}: predictions.json does not hold this plan set')
            continue
        for key, name in (('index_sha256', 'index_sha256'), ('not_planned_sha256', 'not_planned_sha256'),
                          ('private_plan_record_sha256', 'private_record_sha256')):
            if record.get(key) != want[name]:
                problems.append(f'{plan_set}: predictions.json binds another {key}')
        listed = {item.get('plan_id'): item for item in record.get('plans') or [] if isinstance(item, dict)}
        if set(listed) != set(want['plans']) or len(listed) != len(record.get('plans') or []):
            problems.append(f'{plan_set}: the plans of predictions.json differ from the created plans of the index')
        for plan_id, plan in sorted(want['plans'].items()):
            item = listed.get(plan_id)
            if item is None:
                continue
            differing = [key for key in ('plan_sha256', 'freeze_sha256', 'harness_input_manifest_sha256', 'planned_slots')
                         if canonical(item.get(key)) != canonical(plan[key])]
            if differing:
                problems.append(f'{plan_id}: predictions.json binds another ' + ', '.join(differing))
                continue
            head = heads.get(plan_id)
            if heads and (head is None or head.get('plan_set', plan_set) != plan_set or
                          canonical(head.get('plan_sha256')) != canonical(plan['plan_sha256']) or
                          canonical(head.get('planned_slots')) != canonical(plan['planned_slots'])):
                problems.append(f'{plan_id}: the plans entry of predictions.json is missing or binds another plan')
                continue
            found, coverage[plan_id] = check_plan_slots(plan_set, plan_id, plan, by_plan.get(plan_id, []))
            problems += found
    if complete:
        extra = sorted(name for name, record in plan_sets.items()
                       if isinstance(record, dict) and record.get('status') != 'absent' and name not in expected)
        if extra:
            problems.append('predictions.json holds plan sets without a plan index: ' + ', '.join(extra))
        known = {plan_id for want in expected.values() for plan_id in want['plans']}
        unknown = sorted(str(plan_id) for plan_id in set(by_plan) | set(heads) if plan_id not in known)
        if unknown:
            problems.append('predictions.json holds plans that no plan index lists: ' + ', '.join(unknown[:10]))
    return problems, coverage


def set_expectation(settings, functions, plan_set):
    """A plan set with a plan index, as predictions.json must bind it: the SHA-256 of its index, not-planned record and
    private plan record, and its created plans with their file SHA-256 values and planned slots (each plan file must
    have the SHA-256 that the index records). None without an index."""
    path = settings['root']/index_relative(plan_set)
    if not path.is_file():
        return None
    index, index_sha256 = read_document(path)
    if not (isinstance(index, dict) and index.get('schema') == SCHEMA_INDEX and index.get('plan_set') == plan_set and
            isinstance(index.get('plans'), list) and isinstance(index.get('not_planned_record'), dict)):
        raise CheckFailed(f'{index_relative(plan_set)} is not a plan index of {plan_set}')
    plans = {}
    for entry in index['plans']:
        if not isinstance(entry, dict) or entry.get('created') is not True:
            continue
        plan_id = entry.get('plan_id')
        if plan_id not in expected_plan_ids(plan_set) or \
                entry.get('plan') != f'{RESULTS}/{ARM_FOLDER[plan_set]}/plans/{plan_id}_plan.json':
            raise CheckFailed(f'{index_relative(plan_set)} lists an unexpected plan')
        data = (settings['root']/entry['plan']).read_bytes()
        if sha256_bytes(data) != entry.get('plan_sha256'):
            raise CheckFailed(f"{entry['plan']} differs from its plan index")
        plan = functions['validate_plan'](json.loads(data.decode('utf-8')))
        plans[plan_id] = {key: entry.get(key) for key in ('plan_sha256', 'freeze_sha256', 'harness_input_manifest_sha256',
                                                          'planned_slots')}
        plans[plan_id]['slots'] = functions['planned_slots'](plan, plan_expectation(plan_set, plan_id)['engine'])
    private = sha256_or_none(private_record_path(settings, plan_set))
    if private is None:
        raise CheckFailed(f'the private plan record of {plan_set} is missing')
    return {'index_sha256': index_sha256, 'not_planned_sha256': index['not_planned_record'].get('sha256'),
            'private_record_sha256': private, 'plans': plans}


def recorded_predictions(settings):
    """SHA-256 of predictions.json recorded in the run metadata of every E2 attempt so far: keyed by plan set for a
    first attempt and by <set>_technical_retry_<n> for a technical retry."""
    found = {}
    for plan_set in PLAN_SETS:
        for attempt in attempts_of(settings, plan_set):
            path = run_folders(settings, plan_set, attempt)['public']/'run_metadata.json'
            if path.exists():
                value = read_json_or_none(path)
                sha = ((value or {}).get('predictions') or {}).get('sha256') if isinstance(value, dict) else None
                found[plan_set if attempt == FIRST else f'{plan_set}_{attempt}'] = sha if isinstance(sha, str) else None
    return found


def predictions_state(settings, plans, state):
    data = (settings['root']/PREDICTIONS).read_bytes()
    sha = sha256_bytes(data)
    if sha != state.get('head_blob_sha256'):
        raise CheckFailed('predictions.json changed while it was checked')
    text = data.decode('utf-8')
    problems = ['predictions.json contains a path'] if PATH_PATTERN.search(text) else []
    predictions = json.loads(text)
    recorded = recorded_predictions(settings)
    first = not recorded
    index = plans['index']
    expected = {settings['plan_set']: {
        'index_sha256': plans['index_sha256'], 'not_planned_sha256': index['not_planned_record']['sha256'],
        'private_record_sha256': plans['private_record_sha256'],
        'plans': {plan['plan_id']: {'plan_sha256': plan['plan_sha256'], 'freeze_sha256': plan['freeze_sha256'],
                                    'harness_input_manifest_sha256': plan['manifest_sha256'],
                                    'planned_slots': len(plan['slots']), 'slots': plan['slots']}
                  for plan in plans['plans']}}}
    arm_plans = set(expected[settings['plan_set']]['plans'])
    indexed = None
    if first:
        indexed = {settings['plan_set']: True}
        for plan_set in PLAN_SETS:
            if plan_set != settings['plan_set']:
                found = set_expectation(settings, plans['functions'], plan_set)
                indexed[plan_set] = found is not None
                if found is not None:
                    expected[plan_set] = found
    found, covered = check_predictions(predictions, expected, complete=first)
    problems += found
    unreadable = sorted(name for name, value in recorded.items() if value is None)
    if unreadable:
        problems.append('the run metadata of an earlier E2 attempt is unreadable: ' + ', '.join(unreadable))
    differing = sorted(name for name, value in recorded.items() if value is not None and value != sha)
    if differing:
        problems.append('predictions.json differs from the SHA-256 recorded by the earlier E2 attempts of '
                        + ', '.join(differing) + ' (Section 7.1: predictions precede every E2 extraction)')
    without = {}
    for plan_id in arm_plans:
        for state_name, count in (covered.get(plan_id) or {}).get('covered_without_prediction', {}).items():
            without[state_name] = without.get(state_name, 0)+count
    return {'file': PREDICTIONS, 'sha256': sha, 'schema': predictions.get('schema') if isinstance(predictions, dict)
            else None, 'last_commit': state.get('last_commit'), 'committed_and_unmodified': True,
            'first_e2_launch': first, 'recorded_by_earlier_attempts': recorded,
            'plan_sets_with_index_at_first_launch': indexed,
            'plans_checked': sum(len(value['plans']) for value in expected.values()),
            'arm_plans_covered': sum(1 for plan_id in arm_plans if plan_id in covered),
            'arm_planned_slots': sum(len(plan['slots']) for plan in plans['plans']),
            'arm_slots_covered': sum((covered.get(plan_id) or {}).get('covered', 0) for plan_id in arm_plans),
            'arm_slots_predicted': sum((covered.get(plan_id) or {}).get('predicted', 0) for plan_id in arm_plans),
            'arm_slots_covered_without_prediction': dict(sorted(without.items())),
            'coverage_by_plan': {plan_id: covered.get(plan_id) for plan_id in sorted(arm_plans)}, 'problems': problems}


class Watch:
    """E2-L07: the files a run depends on, compared with their expected SHA-256 values (not with a first reading) at
    every poll and once after the last controller ends. A file that cannot be read while it has an expected value is
    read again up to retries times, retry_seconds apart, before it counts as changed; a read that succeeds on a
    re-read is counted as a transient read failure."""

    def __init__(self, files, expected, reader=None, retries=WATCH_RETRIES, retry_seconds=WATCH_RETRY_SECONDS,
                 sleep=None):
        self.files = dict(sorted(files.items()))
        if set(self.files) - set(expected):
            raise ValueError('Every watched file needs an expected SHA-256.')
        self.expected = {name: expected[name] for name in self.files}
        self.reader, self.sleep = reader or sha256_or_none, sleep or time.sleep
        self.retries, self.retry_seconds = int(retries), float(retry_seconds)
        self.checks, self.first_change, self.transient_read_failures = 0, None, 0

    def current(self, name):
        value = self.reader(self.files[name])
        if value is not None or self.expected[name] is None:
            return value
        for _ in range(self.retries):
            self.sleep(self.retry_seconds)
            value = self.reader(self.files[name])
            if value is not None:
                self.transient_read_failures += 1
                return value
        return None

    def differing(self):
        """The watched files whose SHA-256 differs from the expected value (not counted as a check)."""
        return sorted(name for name in self.files if self.current(name) != self.expected[name])

    def changed(self, detected='poll'):
        self.checks += 1
        changed = self.differing()
        if changed and self.first_change is None:
            self.first_change = {'utc': now(), 'files': changed, 'detected': detected}
        return changed

    def record(self):
        return {'files_watched': len(self.files), 'checks': self.checks, 'unchanged': self.first_change is None,
                'first_change': self.first_change, 'transient_read_failures': self.transient_read_failures,
                'compared_with': 'expected SHA-256 values',
                'reread_rule': f'an unreadable file is read {self.retries} more times, {self.retry_seconds} s apart'}


def watch_and_expected(settings, checks):
    """(files, expected SHA-256, conflicts) of the run's watch (E2-L07). Every watched file has the value it must keep:
    the E2 code as the preflight found it committed; the revision freeze record, REVISION_PROTOCOL.md, its twin, the
    evaluated checker files and the frozen helper scripts as the revision freeze gives them; every file a plan freeze
    lists as that freeze gives it; predictions.json, the plan index, the not-planned record, the plan and freeze
    files, the private plan record, the input manifests and the roots manifest as the checks verified them. A file
    given two different values, or none, is a conflict that refuses the launch."""
    root, plan_set, plans = settings['root'], settings['plan_set'], checks['plans']
    files, expected, conflicts = {}, {}, []

    def add(name, path, value):
        if name in expected:
            if expected[name] != value:
                conflicts.append(f'{name} has two expected SHA-256 values (the plans and the freeze records disagree)')
            return
        files[name], expected[name] = Path(path), value
    for relative in checks['code']['required_files']:
        add(relative, root/relative, checks['code']['e2_files_sha256'].get(relative))
    frozen, problems = frozen_expected(root)
    conflicts += problems
    for relative, value in sorted(frozen.items()):
        add(relative, root/relative, value)
    for plan in plans['plans']:
        for relative, value in sorted((plan.get('freeze_files') or {}).items()):
            add(relative, root/relative, value)
    add(PREDICTIONS, root/PREDICTIONS, checks['predictions']['sha256'])
    add(index_relative(plan_set), root/index_relative(plan_set), plans['index_sha256'])
    record = plans['index']['not_planned_record']
    add(record['file'], root/record['file'], record['sha256'])
    private = f'REVPRIV/{plan_set}/plans/{plan_set}_plans_private.json'
    add(private, private_record_path(settings, plan_set), plans['private_record_sha256'])
    for plan in plans['plans']:
        add(plan['entry']['plan'], plan['paths']['plan'], plan['plan_sha256'])
        add(plan['entry']['freeze'], plan['paths']['freeze'], plan['freeze_sha256'])
        add(plan['entry']['harness_input_manifest'], plan['paths']['manifest'], plan['manifest_sha256'])
    add('REVPRIV/roots.json', settings['roots_path'], settings['roots_sha256'])
    missing = sorted(name for name, value in expected.items() if not HEX64.fullmatch(str(value or '')))
    if missing:
        conflicts.append('no expected SHA-256 for ' + ', '.join(missing[:10]))
    return files, expected, conflicts


def retry_precheck(settings):
    """E2-L06, before the plans are read: the reason is a reason code; the first attempt has its run metadata and run
    record; every earlier technical retry has its run record (else close it out with --attempt); retries are numbered
    1, 2, ... The new attempt is technical_retry_<max+1> (settings['attempt']). Returns (record, problems)."""
    plan_set, reason = settings['plan_set'], settings.get('technical_retry')
    problems, earlier = [], []
    if not isinstance(reason, str) or not REASON_CODE.fullmatch(reason):
        problems.append('the technical-retry reason must be a reason code ([a-z0-9_]{1,80})')
    numbers, odd = retry_numbers(settings, plan_set)
    problems += [f'{name}: a technical-retry folder without the canonical name' for name in odd]
    if numbers != list(range(1, len(numbers)+1)):
        problems.append('the technical retries of this plan set are not numbered 1, 2, ... without a gap')
    first = run_folders(settings, plan_set, FIRST)
    if not (first['public']/'run_metadata.json').is_file():
        problems.append(f'the first attempt of {plan_set} has no run metadata; a technical retry follows an attempt in '
                        'which the controllers were started')
    for attempt in [FIRST]+[f'technical_retry_{number}' for number in numbers]:
        path = run_folders(settings, plan_set, attempt)['public']/'run_record.json'
        value = read_json_or_none(path)
        if isinstance(value, dict) and value.get('schema') == SCHEMA_RUN_RECORD and value.get('plan_set') == plan_set \
                and value.get('protocol_id') == PROTOCOL_ID:
            earlier.append({'attempt': attempt, 'file': symbolic(settings, path), 'sha256': sha256_or_none(path),
                            'interrupted': value.get('interrupted')})
        else:
            option = '' if attempt == FIRST else f' --attempt {attempt}'
            problems.append(f'attempt {attempt} of {plan_set} has no run record; write it with --close-out{option} '
                            'before a technical retry')
    settings['attempt'] = f'technical_retry_{max(numbers, default=0)+1}'
    return {'reading': 'E2-L06', 'reason': reason, 'attempt': settings['attempt'], 'earlier_run_records': earlier}, \
        problems


def retry_plan_state(settings, checks):
    """E2-L06 for a technical retry, after the plan and E2-P checks. The predictions, plan index, private plan record,
    not-planned record, controllers (plan, freeze and manifest SHA-256), launcher readings and E2 code (unless the
    entries named with --deviation cover a difference) equal those of the first attempt's run metadata. The ledgers
    of every earlier attempt are read (a damaged one refuses); each created plan with a planned slot that has no ledger
    row in any earlier attempt is rerun whole, with the verified command and only --output, --private-log-dir and
    --vector-dir replaced. Returns (record, run plans, problems)."""
    plan_set, attempt, plans = settings['plan_set'], settings['attempt'], checks['plans']
    problems, identity = [], {}
    path = run_folders(settings, plan_set, FIRST)['public']/'run_metadata.json'
    first = read_json_or_none(path)
    if not (isinstance(first, dict) and first.get('schema') == SCHEMA_RUN_METADATA and first.get('plan_set') == plan_set):
        return {}, [], ['the run metadata of the first attempt cannot be read']

    def compare(name, recorded, current):
        identity[name] = canonical(recorded) == canonical(current)
        if not identity[name]:
            problems.append(f'{name} differs from the first attempt; a technical retry uses its plan files, commands, '
                            'code and configuration')
    recorded_plans = first.get('plans') if isinstance(first.get('plans'), dict) else {}
    compare('predictions_sha256', (first.get('predictions') or {}).get('sha256'), checks['predictions']['sha256'])
    compare('plan_index_sha256', recorded_plans.get('index_sha256'), plans['index_sha256'])
    compare('private_plan_record_sha256', recorded_plans.get('private_record_sha256'), plans['private_record_sha256'])
    compare('not_planned_record', recorded_plans.get('not_planned_record'), plans['index'].get('not_planned_record'))
    compare('controllers', {item.get('plan_id'): [item.get(key) for key in (
        'plan_sha256', 'freeze_sha256', 'harness_input_manifest_sha256')] for item in first.get('controllers') or []
        if isinstance(item, dict)}, {plan['plan_id']: [plan['plan_sha256'], plan['freeze_sha256'],
                                                       plan['manifest_sha256']] for plan in plans['plans']})
    compare('launch_readings_sha256', first.get('launch_readings_sha256'), readings_sha256())
    if canonical(first.get('e2_files_sha256')) == canonical(checks['code']['e2_files_sha256']):
        identity['e2_files_sha256'] = True
    elif settings['deviations'] and (checks.get('code_freeze') or {}).get('passed') is True:
        identity['e2_files_sha256'] = 'differs, covered by ' + ', '.join(settings['deviations'])
    else:
        identity['e2_files_sha256'] = False
        problems.append('the E2 code differs from the first attempt (e2_files_sha256); name the committed entries that '
                        'cover the difference with --deviation')
    with_row = {}
    for name in [item for item in attempts_of(settings, plan_set) if item != attempt]:
        for plan in plans['plans']:
            records, info = read_jsonl(Path(attempt_paths(settings, plan['plan_id'], name)['output'])/'cases.jsonl')
            if info['unreadable_lines'] is None or info['unreadable_lines']:
                problems.append(f"the ledger of {plan['plan_id']} in attempt {name} is damaged; a technical retry "
                                'needs readable ledgers')
                continue
            with_row.setdefault(plan['plan_id'], set()).update(
                record['slot'] for record in records if isinstance(record, dict) and type(record.get('slot')) is int)
    without = {}
    for plan in plans['plans']:
        missing = [slot['slot'] for slot in plan['slots'] if slot['slot'] not in with_row.get(plan['plan_id'], set())]
        if missing:
            without[plan['plan_id']] = len(missing)
    if not without:
        problems.append('nothing_to_retry: every planned slot of every created plan has a ledger row in an earlier '
                        'attempt')
    run_plans = []
    for plan in plans['plans']:
        if plan['plan_id'] not in without:
            continue
        paths = attempt_paths(settings, plan['plan_id'])
        try:
            command = retry_command(plan['command'], paths)
        except CheckFailed as error:
            problems.append(f"{plan['plan_id']}: {error}")
            continue
        problems += [f"{plan['plan_id']}: {problem}" for problem in location_problems(settings, plan_set, paths)]
        existing = [key for key in ('output', 'logs', 'vectors') if Path(paths[key]).exists()]
        if existing:
            problems.append(f"{plan['plan_id']}: the {', '.join(existing)} folder of {attempt} exists")
        run_plans.append({**plan, 'paths': paths, 'command': command,
                          'public_command': public_command(settings, plan_set, plan['expectation'], paths)})
    record = {'plans_rerun': [plan['plan_id'] for plan in run_plans], 'slots_without_ledger_row': without,
              'identity_with_first_attempt': identity, 'first_attempt_run_metadata_sha256': sha256_or_none(path),
              'command_rule': 'the verified harness command with only --output, --private-log-dir and --vector-dir '
                              'replaced'}
    return record, run_plans, problems


def technical_retry_record(checks):
    """The run-metadata entry of a technical retry ({reason, earlier_run_records, plans_rerun, ...}); None for a first
    attempt."""
    record = checks.get('technical_retry')
    return None if not record else {key: value for key, value in record.items() if key != 'problems'}


def pre_start(settings):
    """Every launch check, in memory, in stages; a stage with a refusal ends the checks. Returns (checks, refusals)."""
    plan_set = settings['plan_set']
    checks, refusals = {'plan_set': plan_set, 'checked_from_utc': now()}, []

    def refuse(check, detail):
        refusals.append({'check': check, 'detail': str(detail)})

    if settings.get('technical_retry') is None:
        settings['attempt'] = FIRST
        checks['technical_retry'] = None
        evidence = attempt_evidence(settings)
        if evidence:
            refuse('attempt_exists', 'an attempt of this arm exists (' + ', '.join(evidence[:6]) + '); E2 is never re-run '
                   'over an attempt (use --close-out if its launcher ended without a run record, and --technical-retry '
                   'for an infrastructure failure)')
    else:
        checks['technical_retry'], problems = retry_precheck(settings)
        for problem in problems:
            refuse('technical_retry', problem)
    checks['attempt'] = settings['attempt']
    checks['order'] = order_state(settings)
    for problem in checks['order']['problems']:
        refuse('order', problem)
    checks['cutoff'] = cutoff_state(settings)
    for problem in checks['cutoff']['problems']:
        refuse('cutoff', problem)
    others = settings['host_processes']()
    checks['host_at_start'] = others
    if others is None:
        refuse('host', 'the host process listing is unavailable, so no other revision process can be excluded')
    elif others:
        refuse('host', 'other revision processes run on the host (' + ', '.join(sorted({process_label(item)
                                                                                      for item in others}))
               + '); E2 starts only when none runs (Section 1.5 item 5)')
    if refusals:
        return checks, refusals

    try:
        passed, public, private = settings['preflight']()
    except Exception as error:  # noqa: BLE001  (any preflight failure refuses the launch)
        passed, public, private = False, {'error_type': type(error).__name__}, {'error': traceback.format_exc()}
    checks['preflight'] = {'passed': bool(passed), 'public': public, 'private': private}
    if not passed:
        failed = sorted(name for name, value in ((public or {}).get('checks') or {}).items() if not value)
        refuse('preflight', 'preflight failed: ' + (', '.join(failed) or str((public or {}).get('error_type') or 'unknown')))
    checks['code'] = code_rule(public, settings)
    for problem in checks['code']['problems']:
        refuse('code', problem)
    checks['binding'] = binding_state(settings)
    for problem in checks['binding']['problems']:
        refuse('binding', problem)
    checks['code_freeze'] = code_freeze_state(settings, checks['code'])
    for problem in checks['code_freeze']['problems']:
        refuse('code_freeze', problem)
    if refusals:
        return checks, refusals

    try:
        checks['plans'] = load_plan_set(settings)
    except CheckFailed as error:
        refuse('plans', error)
    except Exception as error:  # noqa: BLE001
        refuse('plans', f'the plan set could not be checked ({type(error).__name__})')
    else:
        for problem in checks['plans']['problems']:
            refuse('plans', problem)
    for problem in frozen_helper_problems(settings['root']):
        refuse('frozen_helpers', problem)
    if refusals:
        return checks, refusals

    try:
        relatives = committed_files(settings, checks['plans'])
        head, states = settings['committed_state'](relatives)
    except CheckFailed as error:
        refuse('committed', error)
        return checks, refusals
    except Exception as error:  # noqa: BLE001
        refuse('committed', f'the repository state could not be read ({type(error).__name__})')
        return checks, refusals
    checks['repository'] = {'head': head, 'files': states}
    if (head or {}).get('branch') != BRANCH:
        refuse('committed', f'HEAD is not on branch {BRANCH}')
    for relative in relatives:
        if not is_committed(states.get(relative)):
            refuse('committed', f'{relative} is not committed unchanged ({describe_state(states.get(relative))})')
    if refusals:
        return checks, refusals

    try:
        checks['predictions'] = predictions_state(settings, checks['plans'], states[PREDICTIONS])
    except CheckFailed as error:
        refuse('predictions', error)
    except Exception as error:  # noqa: BLE001
        refuse('predictions', f'predictions.json could not be checked ({type(error).__name__})')
    else:
        for problem in checks['predictions']['problems']:
            refuse('predictions', problem)
    if refusals:
        return checks, refusals

    if settings['attempt'] == FIRST:
        checks['run_plans'] = list(checks['plans']['plans'])
    else:
        try:
            record, checks['run_plans'], problems = retry_plan_state(settings, checks)
        except Exception as error:  # noqa: BLE001
            record, checks['run_plans'] = {}, []
            problems = [f'the technical retry could not be checked ({type(error).__name__})']
        checks['technical_retry'].update(record)
        for problem in problems:
            refuse('technical_retry', problem)
        if refusals:
            return checks, refusals

    files, expected, conflicts = watch_and_expected(settings, checks)
    for conflict in conflicts:
        refuse('watch', conflict)
    if refusals:
        return checks, refusals
    watch = Watch(files, expected, reader=settings['hash_file'], retries=settings['watch_retries'],
                  retry_seconds=settings['watch_retry_seconds'])
    differing = watch.differing()
    if differing:
        refuse('changed_during_checks', 'files differ from their expected SHA-256 at the end of the checks: '
               + ', '.join(differing[:10]))
    checks['watch'] = watch
    checks['checked_until_utc'] = now()
    return checks, refusals


# ------------------------------------------------------------------ records

def record_refusal(settings, kind, refusals, checks=None):
    """A refused launch: its record goes to REVPRIV/<set>/launch_refusals/<UTC time>/ and nowhere else."""
    target = settings['revpriv']/settings['plan_set']/'launch_refusals'/utc_stamp()
    write_json(target/'refusal.json', {
        'schema': SCHEMA_REFUSAL, 'protocol_id': PROTOCOL_ID, 'experiment': EXPERIMENT, 'label': LABEL,
        'plan_set': settings['plan_set'], 'attempt': settings.get('attempt'),
        'technical_retry': (checks or {}).get('technical_retry'), 'kind': kind, 'refused_utc': now(),
        'refusals': refusals, 'order': (checks or {}).get('order'), 'cutoff': (checks or {}).get('cutoff'),
        'binding': (checks or {}).get('binding'), 'code_freeze': (checks or {}).get('code_freeze'),
        'host_at_start': (checks or {}).get('host_at_start'),
        'note': 'No output of the arm was written and no worker was started; a later launch is not blocked.'})
    preflight = (checks or {}).get('preflight')
    if preflight:
        write_json(target/'preflight.json', preflight.get('public'))
        write_json(target/'preflight_private.json', preflight.get('private'))
    return target


def refused(settings, kind, refusals, checks=None):
    target = record_refusal(settings, kind, refusals, checks)
    print(json.dumps({'completed': False, 'plan_set': settings['plan_set'], 'attempt': settings.get('attempt'),
                      'refused': kind, 'refusals': refusals,
                      'record': f"REVPRIV/{settings['plan_set']}/launch_refusals/{target.name}"}, indent=1), flush=True)
    return 2


def plan_public_record(settings, plan):
    entry, settings_record = plan['entry'], plan['entry']['run_settings']
    return {'plan_id': plan['plan_id'], 'order': plan['order'], 'engine': plan['engine'],
            'environment': plan['environment'], 'collection': entry.get('collection'), 'kind': entry.get('kind'),
            'roi_label': entry.get('roi_label'), 'context_mm': entry.get('context_mm'),
            'plan': entry['plan'], 'plan_sha256': plan['plan_sha256'], 'freeze': entry['freeze'],
            'freeze_sha256': plan['freeze_sha256'], 'harness_input_manifest': entry['harness_input_manifest'],
            'harness_input_manifest_sha256': plan['manifest_sha256'], 'planned_slots': len(plan['slots']),
            'inputs': plan['inputs'], 'workflows': plan['workflows'],
            'intention_to_evaluate_pairs': entry.get('intention_to_evaluate_pairs'),
            'not_attempted_pairs': entry.get('not_attempted_pairs'),
            'not_constructible_pairs': entry.get('not_constructible_pairs'),
            'run_settings': {key: settings_record.get(key) for key in (
                'timeout_seconds_per_pair', 'roi_label', 'memory_cap_mib', 'retain_native_vectors',
                'max_concurrent_workers', 'harness_options')},
            'command': plan['public_command'], 'outputs': entry['outputs'],
            'attempt_outputs': {'public': symbolic(settings, plan['paths']['output']),
                                'private_logs': symbolic(settings, plan['paths']['logs']),
                                'native_vectors': symbolic(settings, plan['paths']['vectors'])
                                if RETAIN_VECTORS[settings['plan_set']] else None},
            'freeze_files_watched': len(plan.get('freeze_files') or {}), 'flags': plan['flags']}


def identity_record(settings, checks):
    public = checks['preflight']['public'] or {}
    plans, repository = checks['plans'], checks['repository']
    index = plans['index']
    binding = {key: value for key, value in checks['binding'].items() if key != 'problems'}
    freeze = {key: value for key, value in checks['code_freeze'].items() if key != 'problems'}
    cutoff = {key: value for key, value in checks['cutoff'].items() if key != 'problems'}
    predictions = dict(checks['predictions'])
    predictions.pop('problems', None)
    order = checks['order']
    return {
        'protocol_id': PROTOCOL_ID, 'experiment': EXPERIMENT, 'plan_set': settings['plan_set'],
        'attempt': attempt_label(settings), 'arm_folder': ARM_FOLDER[settings['plan_set']],
        'protocol_section': SECTION[settings['plan_set']], 'label': LABEL, 'status_label': index.get('status_label'),
        'revision_freeze_sha256': public.get('revision_freeze_sha256'), 'code_commit': public.get('code_commit'),
        'head_at_checks': repository['head'], 'code_files_sha256': public.get('code_files_sha256'),
        'e2_files_sha256': checks['code']['e2_files_sha256'], 'e2_analysis_scripts': checks['code']['analysis_scripts'],
        'protocol_files_sha256_at_start': public.get('protocol_files_sha256_now'),
        'deviations_md_sha256_at_start': (public.get('protocol_files_sha256_now') or {}).get(DEVIATIONS),
        'binding': binding, 'readings_entry': binding.get('readings_entry'),
        'deviations_file_sha256': binding.get('deviations_file_sha256'),
        'clarifications_sha256': binding.get('clarifications_sha256'), 'launch_readings_sha256': readings_sha256(),
        'launcher': {'file': LAUNCHER, 'sha256': checks['code']['launcher_sha256'],
                     'interpreter_environment': settings['launcher_environment'],
                     'python_version': platform.python_version()},
        'environments': public.get('environments'), 'inventory_probe_sha256': public.get('inventory_probe_sha256'),
        'predictions': predictions, 'predictions_sha256': predictions.get('sha256'),
        'plans': {'index': index_relative(settings['plan_set']), 'index_sha256': plans['index_sha256'],
                  'private_record_sha256': plans['private_record_sha256'], 'verified_plans': plans['verified_plans'],
                  'not_planned_record': index['not_planned_record'], 'generator': index.get('generator'),
                  'harness': index.get('harness'), 'denominators': index.get('denominators'),
                  'not_created': [{'plan_id': entry['plan_id'], 'reason': entry.get('reason'),
                                   'not_planned_pairs': entry.get('not_planned_pairs'),
                                   'not_attempted_pairs': entry.get('not_attempted_pairs'),
                                   'not_constructible_pairs': entry.get('not_constructible_pairs')}
                                  for entry in index['plans'] if entry.get('created') is not True]},
        'order': order['items'], 'order_rule': order['rule'], 'order_exceptions': order['exceptions'],
        'launched_after': order['launched_after'], 'later_items_with_attempt': order['later_items_with_attempt'],
        'cutoff': cutoff, 'deviations': freeze.get('deviations') or [], 'code_freeze': freeze,
        'host_at_start': {'other_revision_processes': checks['host_at_start']}}


def run_metadata(settings, checks, controllers, max_concurrent, power_start):
    return {'schema': SCHEMA_RUN_METADATA, **identity_record(settings, checks),
            'technical_retry': technical_retry_record(checks),
            'recorded_before_first_worker_utc': now(), 'checked_from_utc': checks['checked_from_utc'],
            'checked_until_utc': checks['checked_until_utc'], 'preflight_passed': True,
            'code_rule': {key: checks['code'][key] for key in ('required_files', 'analysis_scripts', 'passed')},
            'controllers': [plan_public_record(settings, plan) for plan in checks['run_plans']],
            'controller_order': [controller['plan_id'] for controller in controllers],
            'concurrency': {'max_concurrent_controllers': max_concurrent,
                            'first_controller_alone': max_concurrent > 1 and len(controllers) > 1,
                            'rule': ('up to 6 controllers at a time, the first alone until it has written a ledger row '
                                     'or ended; each runs its slots one at a time (Section 1.5 item 5)')
                            if max_concurrent > 1 else
                                    ('one controller at a time in the order of the plan index; full-volume and '
                                     'context-series slots run one at a time (Section 1.5 item 5)')},
            'automatic_retry': 'none (Sections 0.4 and 1.5 item 2); technical retries only under E2-L06',
            'public_push_state': settings['push_state'](), 'power_at_start': power_start,
            'operator_rule': 'nothing in this repository is edited, committed, stashed or cleaned while the arm runs'}


def controller_entry(settings, plan):
    private = run_folders(settings)['private']
    return {'plan_id': plan['plan_id'], 'order': plan['order'], 'engine': plan['engine'],
            'environment': plan['environment'], 'command': list(plan['command']), 'paths': dict(plan['paths']),
            'cwd': private/'run_cwd'/plan['plan_id'], 'stdout': private/'controller_output'/f"{plan['plan_id']}.txt"}


def harness_refusal(controller):
    """The exception type the harness printed when it refused at its own start, if any (type names only)."""
    try:
        lines = Path(controller['stdout']).read_bytes().decode('utf-8', 'replace').splitlines()
    except OSError:
        return None
    for line in reversed(lines[-20:]):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict) and value.get('reason_code') == 'benchmark_preflight_failed':
            kind = str(value.get('exception_type') or '')
            return kind if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,60}', kind) else 'unknown'
    return None


def worker_evidence(controller):
    """True if any worker of the plan started: an attempt start, a worker record or log, or a native-vector file."""
    output, logs, vectors = (Path(controller['paths'][key]) for key in ('output', 'logs', 'vectors'))
    try:
        if (output/'attempt_starts.jsonl').is_file() and (output/'attempt_starts.jsonl').stat().st_size > 0:
            return True
        if logs.is_dir() and any(logs.iterdir()):
            return True
        return vectors.is_dir() and any(vectors.iterdir())
    except OSError:
        return True


def run_controllers(settings, controllers, max_concurrent, watch, job):
    """Start the controllers in index order while fewer than max_concurrent run; no automatic retry. With more than one
    concurrent controller, the first starts alone and the others once it has written a ledger row or ended (E2-L04).
    The watch is compared at every poll and once after the last controller ends (E2-L07). A controller that cannot be
    assigned to a required job object is stopped and no further controller starts. Returns the run state; the
    controller entries receive their times, exit codes and stop reasons."""
    if not 1 <= max_concurrent <= MAX_CONTROLLERS:
        raise ValueError('At most 6 controllers run at a time.')
    environment = child_environment()
    pending, running = list(controllers), []
    state = {'stop': None, 'interrupted': None, 'interruption_exception_type': None}
    host = {'samples': 0, 'unavailable_samples': 0, 'other_revision_processes_seen': {}, 'host_wide_peak': 0}
    gate = {'first_controller_alone': max_concurrent > 1 and len(controllers) > 1, 'opened_utc': None,
            'opened_by': None}
    peak = 0

    def start(controller):
        """'started'; 'failed' (the controller did not start); 'assignment_failed' (stopped while suspended)."""
        controller['started_utc'] = now()
        try:
            controller['cwd'].mkdir(parents=True, exist_ok=False)
            controller['stdout'].parent.mkdir(parents=True, exist_ok=True)
            controller['handle'] = controller['stdout'].open('xb')
        except OSError as error:
            controller.update(start_failed=type(error).__name__, finished_utc=now(), wall_seconds=0., exit_code=None)
            return 'failed'
        controller['t0'] = time.perf_counter()
        try:
            controller['process'] = subprocess.Popen(
                controller['command'], cwd=str(controller['cwd']), env=environment, stdout=controller['handle'],
                stderr=subprocess.STDOUT, creationflags=job.creationflags())
        except OSError as error:
            controller['handle'].close()
            controller.update(start_failed=type(error).__name__, finished_utc=now(),
                              wall_seconds=time.perf_counter()-controller['t0'], exit_code=None)
            return 'failed'
        try:
            assigned = job.assign(controller['process'])
        except OSError as error:
            controller['handle'].close()
            controller.update(start_failed=type(error).__name__, finished_utc=now(),
                              wall_seconds=time.perf_counter()-controller['t0'],
                              exit_code=controller['process'].returncode)
            return 'failed'
        controller['job_object_assigned'] = assigned
        if not assigned and getattr(job, 'required', False):
            # E2-L07: a controller outside the job object could outlive the launcher; it is stopped.
            terminate_tree(controller['process'])
            controller['handle'].close()
            controller.update(start_failed='job_object_assignment_failed', finished_utc=now(),
                              wall_seconds=time.perf_counter()-controller['t0'],
                              exit_code=controller['process'].poll(), terminated_by_launcher=True,
                              termination_reason='job_object_assignment_failed')
            return 'assignment_failed'
        return 'started'

    def finish(controller, reason=None):
        process = controller['process']
        if reason is not None and process.poll() is None:
            terminate_tree(process)
            controller.update(terminated_by_launcher=True, termination_reason=reason)
        exit_code = process.wait()
        controller.update(exit_code=exit_code, finished_utc=now(), wall_seconds=time.perf_counter()-controller['t0'])
        controller['handle'].close()
        print(json.dumps({'finished': controller['plan_id'], 'exit_code': exit_code,
                          'wall_seconds': round(controller['wall_seconds'], 1)}), flush=True)

    def stop_all(reason, **details):
        state['stop'] = {'reason': reason, 'utc': now(), **details}
        for controller in running:
            finish(controller, reason)
        running.clear()
        for controller in pending:
            controller['not_started_reason'] = reason
        pending.clear()

    def refused_before_any_worker(controller):
        """A controller that ended abnormally before the harness created its output, while no worker has started in
        any plan: no further controller starts, so that the launch can be recorded as refused."""
        abnormal = controller.get('start_failed') is not None or controller.get('exit_code') not in (0, None) or \
            (controller.get('exit_code') is None and controller.get('process') is None)
        return abnormal and not Path(controller['paths']['output']).exists() and \
            not any(worker_evidence(item) for item in controllers if item.get('started_utc'))

    def limit():
        """E2-L04: the first controller runs alone until it has written a ledger row or ended."""
        if not gate['first_controller_alone'] or gate['opened_utc'] is not None:
            return max_concurrent
        first = controllers[0]
        if first.get('started_utc') is None:
            return 1
        ledger = Path(first['paths']['output'])/'cases.jsonl'
        try:
            written = ledger.is_file() and ledger.stat().st_size > 0
        except OSError:
            written = False
        if written or first.get('process') is None or first['process'].poll() is not None:
            gate.update(opened_utc=now(), opened_by='first_ledger_row' if written else 'first_controller_ended')
            return max_concurrent
        return 1

    def sample_host():
        others = settings['host_processes']()
        host['samples'] += 1
        if others is None:
            host['unavailable_samples'] += 1
            return
        for item in others:
            host['other_revision_processes_seen'].setdefault(str(item.get('pid')), process_label(item))
        host['host_wide_peak'] = max(host['host_wide_peak'], len(running)+len(others))

    try:
        while pending or running:
            changed = watch.changed('poll') if watch is not None else []
            if changed:
                stop_all(CODE_CHANGED, files=changed, detected='poll')
                break
            while pending and len(running) < limit():
                controller = pending.pop(0)
                result = start(controller)
                if result == 'started':
                    running.append(controller)
                    print(json.dumps({'started': controller['plan_id'], 'running': len(running),
                                      'pending': len(pending)}), flush=True)
                elif result == 'assignment_failed':
                    stop_all('job_object_assignment_failed', plan_id=controller['plan_id'])
                elif refused_before_any_worker(controller):
                    stop_all(REFUSED_BEFORE_WORKER, plan_id=controller['plan_id'])
            if state['stop'] is not None:
                break
            peak = max(peak, len(running))
            sample_host()
            for controller in list(running):
                if controller['process'].poll() is not None:
                    running.remove(controller)
                    finish(controller)
                    if refused_before_any_worker(controller):
                        stop_all(REFUSED_BEFORE_WORKER, plan_id=controller['plan_id'])
                        break
            if state['stop'] is not None:
                break
            if pending or running:
                time.sleep(settings['poll_seconds'])
        if state['stop'] is None and watch is not None:
            changed = watch.changed('final_check')
            if changed:
                state['stop'] = {'reason': CODE_CHANGED, 'utc': now(), 'files': changed, 'detected': 'final_check'}
    except BaseException as error:  # noqa: BLE001  (an interruption keeps every record; nothing is retried)
        state['interrupted'] = 'launcher_interrupted'
        state['interruption_exception_type'] = type(error).__name__
        traceback.print_exc()
        for controller in list(running):
            try:
                finish(controller, 'launcher_interrupted')
            except BaseException:  # noqa: BLE001
                controller.update(terminated_by_launcher=True, termination_reason='launcher_interrupted')
                if not controller.get('job_object_assigned'):
                    try:
                        controller['process'].kill()
                    except BaseException:  # noqa: BLE001
                        pass
        running.clear()
        for controller in pending:
            controller['not_started_reason'] = 'launcher_interrupted'
        pending.clear()
    if state['stop'] is not None and state['interrupted'] is None:
        state['interrupted'] = state['stop']['reason']
    return {**state, 'host': host, 'first_controller_gate': gate, 'peak_concurrent_controllers': peak,
            'watch': watch.record() if watch is not None else None}


def unstarted_reason(controller):
    """The reason code of the planned slots of a plan without an attempt start (E2-L08): the stop reason of the
    attempt for this controller, else not_started."""
    for key in ('unstarted_reason', 'not_started_reason', 'termination_reason'):
        value = controller.get(key)
        if isinstance(value, str) and REASON_CODE.fullmatch(value):
            return value
    return 'not_started'


def slot_final_states(output, slots, reason='not_started'):
    """E2-L08 for one plan in one attempt, from its harness ledgers: [{'slot', 'final_state', 'reason_code'}] of its
    planned slots, in the terms of the frozen aggregator, and the ledgers read."""
    output = Path(output)
    rows, row_info = read_jsonl(output/'cases.jsonl')
    starts, start_info = read_jsonl(output/'attempt_starts.jsonl')
    by_slot = {}
    for row in rows:
        if isinstance(row, dict) and type(row.get('slot')) is int:
            by_slot.setdefault(row['slot'], row)
    started = {item['slot'] for item in starts if isinstance(item, dict) and type(item.get('slot')) is int}
    found = []
    for slot in slots:
        number, row = slot['slot'], by_slot.get(slot['slot'])
        if row is not None:
            code = row.get('reason_code')
            code = code if isinstance(code, str) and REASON_CODE.fullmatch(code) else 'reason_code_missing'
            if row.get('completed') is True:
                name, code = 'completed', None
            elif code == 'worker_timeout':
                name = 'timeout'
            else:
                name = 'failed'
        elif number in started:
            name, code = 'started_without_record', 'attempt_start_without_ledger_row'
        else:
            name, code = 'unstarted', reason
        found.append({'slot': number, 'final_state': name, 'reason_code': code})
    return found, {'rows': rows, 'row_info': row_info, 'starts': starts, 'start_info': start_info}


def state_counts(slots):
    """(counts by final state, reason codes by final state) of slot states."""
    counts, reasons = {name: 0 for name in RUN_FINAL_STATES}, {}
    for item in slots:
        counts[item['final_state']] += 1
        if item['reason_code'] is not None:
            found = reasons.setdefault(item['final_state'], {})
            found[item['reason_code']] = found.get(item['reason_code'], 0)+1
    return counts, {name: dict(sorted(value.items())) for name, value in sorted(reasons.items())}


def plan_outcome(settings, controller, plan):
    """Public summary of one plan after its controller ended, from the launcher's record and the harness files; the
    slot states are kept on the controller entry for the precedence across attempts."""
    output = Path(controller['paths']['output'])
    reason = unstarted_reason(controller)
    slots, ledgers = slot_final_states(output, plan['slots'], reason)
    controller['slot_states'] = slots
    rows, starts = ledgers['rows'], ledgers['starts']
    summary = read_json_or_none(output/'summary.json')
    metadata = read_json_or_none(output/'run_metadata.json')
    planned_written = read_json_or_none(output/'planned_slots.json')
    states, reasons = state_counts(slots)
    revision = (summary or {}).get('revision') or {}
    checks = harness_record_checks(settings, plan, rows, metadata, planned_written, summary)
    return {**{key: controller.get(key) for key in ('plan_id', 'order', 'engine', 'environment', 'started_utc',
                                                    'finished_utc', 'wall_seconds', 'exit_code')},
            'attempt': attempt_label(settings), 'not_started_reason': controller.get('not_started_reason'),
            'unstarted_reason': reason, 'start_failed': controller.get('start_failed'),
            'terminated_by_launcher': controller.get('terminated_by_launcher', False),
            'termination_reason': controller.get('termination_reason'),
            'job_object_assigned': controller.get('job_object_assigned'),
            'harness_refusal_exception_type': harness_refusal(controller) if controller.get('stdout') else None,
            'harness_output_created': output.is_dir(), 'worker_started': worker_evidence(controller),
            'planned_slots': len(plan['slots']), 'attempt_starts': len(starts),
            'attempt_starts_truncated_final_line': ledgers['start_info']['truncated_final_line'],
            'ledger_records': len(rows), 'ledger_unreadable_lines': ledgers['row_info']['unreadable_lines'],
            'ledger_truncated_final_line': ledgers['row_info']['truncated_final_line'],
            'summary_written': summary is not None, 'final_state_counts': states,
            'failed_reason_codes': reasons.get('failed', {}), 'reason_codes_by_final_state': reasons,
            'slots': slots, 'memory_cap_slots': (revision.get('memory_watchdog') or {}).get('memory_cap_slots'),
            'workers_with_ac_line_not_online': revision.get('workers_with_ac_line_not_online'),
            'harness_record_checks': checks,
            'harness_record_checks_passed': all(value is not False for value in checks.values())}


def harness_record_checks(settings, plan, rows, metadata, planned_written, summary):
    """The harness records of a plan against the plan and the protocol settings (None: no record to check)."""
    expectation, plan_set = plan['expectation'], settings['plan_set']
    capped, label = MEMORY_CAPPED[expectation['kind']], expectation['roi_label']
    checks = {'planned_slots_file_equals_plan':
              None if planned_written is None else canonical(planned_written) == canonical(plan['slots'])}
    if not isinstance(metadata, dict):
        checks.update(run_metadata_binds_plan_and_freeze=None, harness_sha256_equals_index=None,
                      timeout_equals_protocol=None, vectors_retained_as_planned=None, options_as_planned=None)
    else:
        revision = metadata.get('revision') or {}
        options = revision.get('options') or {}
        cap = options.get('memory_cap_mib')
        checks['run_metadata_binds_plan_and_freeze'] = metadata.get('plan_sha256') == plan['plan_sha256'] and \
            metadata.get('freeze_sha256') == plan['freeze_sha256'] and metadata.get('engine') == plan['engine'] and \
            metadata.get('mode') == 'coverage' and metadata.get('planned') == len(plan['slots'])
        checks['harness_sha256_equals_index'] = revision.get('harness_sha256') == \
            ((plan.get('index_harness') or {}).get('sha256'))
        checks['timeout_equals_protocol'] = isinstance(revision.get('timeout_seconds_per_pair'), (int, float)) and \
            not isinstance(revision.get('timeout_seconds_per_pair'), bool) and \
            revision['timeout_seconds_per_pair'] == TIMEOUT_SECONDS[expectation['kind']]
        checks['vectors_retained_as_planned'] = revision.get('native_vectors_retained') is RETAIN_VECTORS[plan_set]
        cap_ok = cap is None if not capped else (isinstance(cap, (int, float)) and not isinstance(cap, bool) and
                                                 cap == MEMORY_CAP_MIB)
        checks['options_as_planned'] = options.get('label') == label and cap_ok and \
            options.get('perturbation') is None and not options.get('e4_session')
    records = [row for row in rows if isinstance(row, dict)]
    slots = {slot['slot']: slot for slot in plan['slots']}
    if records:
        checks['ledger_rows_match_planned_slots'] = len({row.get('slot') for row in records}) == len(records) and all(
            row.get('slot') in slots and all(canonical(row.get(key)) == canonical(slots[row['slot']][key])
                                             for key in SLOT_DESCRIPTOR) for row in records)
        checks['ledger_rows_label'] = all(row.get('revision_label') == label for row in records) if label != 1 else \
            all('revision_label' not in row for row in records)
        checks['ledger_rows_memory_watchdog'] = all(
            isinstance(row.get('revision_memory_watchdog'), dict) and
            row['revision_memory_watchdog'].get('cap_mib') == MEMORY_CAP_MIB for row in records) if capped else \
            all('revision_memory_watchdog' not in row for row in records)
        checks['ledger_rows_worker_window'] = all(
            isinstance(row.get('revision_worker_window'), dict) and
            {'power_before', 'power_after'} <= set(row['revision_worker_window']) for row in records)
    else:
        checks.update(ledger_rows_match_planned_slots=None, ledger_rows_label=None, ledger_rows_memory_watchdog=None,
                      ledger_rows_worker_window=None)
    checks['summary_planned_equals_plan'] = None if not isinstance(summary, dict) else \
        summary.get('planned') == len(plan['slots'])
    return checks


def entries_of(folder):
    folder = Path(folder)
    try:
        return sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []
    except OSError:
        return None


def bytecode_in(root):
    found = []
    for directory, folders, files in os.walk(root):
        folders[:] = [name for name in folders if name != '.git']
        base = Path(directory)
        found += [(base/name).relative_to(root).as_posix() for name in folders if name == '__pycache__']
        found += [(base/name).relative_to(root).as_posix() for name in files if name.endswith(('.pyc', '.pyo'))]
    return sorted(found)


def take_snapshot(settings):
    plan_set = settings['plan_set']
    return {'arm_entries': entries_of(settings['root']/RESULTS/ARM_FOLDER[plan_set]),
            'private_entries': entries_of(settings['revpriv']/plan_set),
            'repository_status': settings['repository_status']()}


def stray_file_check(settings, controllers, snapshot):
    """(public part, private part) of the stray-file check after the controllers ended."""
    plan_set, attempt = settings['plan_set'], attempt_label(settings)
    cwd, outputs, logs, vectors = {}, {}, {}, {}
    for controller in controllers:
        plan_id = controller['plan_id']
        folder = controller['cwd']
        cwd[plan_id] = sorted(path.relative_to(folder).as_posix() for path in folder.rglob('*')) if folder.is_dir() \
            else []
        found = entries_of(controller['paths']['output']) or []
        outputs[plan_id] = [name for name in found if name not in HARNESS_PUBLIC_FILES]
        found = entries_of(controller['paths']['logs']) or []
        logs[plan_id] = [name for name in found if not PRIVATE_LOG_NAME.fullmatch(name)]
        vector_folder = Path(controller['paths']['vectors'])
        if RETAIN_VECTORS[plan_set]:
            vectors[plan_id] = [name for name in entries_of(vector_folder) or [] if not VECTOR_NAME.fullmatch(name)]
        else:
            vectors[plan_id] = ['(vector folder exists)'] if vector_folder.exists() else []
    bytecode = bytecode_in(settings['root'])
    harness_private = {'run', 'logs_private'} | ({'vectors'} if RETAIN_VECTORS[plan_set] else set())
    if attempt == FIRST:
        arm_expected = {f'{plan_set}_run', *(controller['plan_id'] for controller in controllers)}
        private_expected = harness_private
    else:
        arm_expected, private_expected = {f'{plan_set}_{attempt}'}, {attempt}
    arm_new = private_new = changes = None
    if snapshot['arm_entries'] is not None:
        after = entries_of(settings['root']/RESULTS/ARM_FOLDER[plan_set])
        arm_new = None if after is None else sorted(set(after)-set(snapshot['arm_entries'])-arm_expected)
    if snapshot['private_entries'] is not None:
        after = entries_of(settings['revpriv']/plan_set)
        private_new = None if after is None else sorted(set(after)-set(snapshot['private_entries'])-private_expected)
    if attempt != FIRST:
        folders = run_folders(settings)
        inner = entries_of(folders['public'].parent)
        if arm_new is not None:
            arm_new += [f'{plan_set}_{attempt}/{name}' for name in inner or []
                        if name not in {'run', *(controller['plan_id'] for controller in controllers)}]
        inner = entries_of(folders['private'].parent)
        if private_new is not None:
            private_new += [f'{attempt}/{name}' for name in inner or [] if name not in harness_private]
    if snapshot['repository_status'] is not None:
        after = settings['repository_status']()
        arm_prefix = f'{RESULTS}/{ARM_FOLDER[plan_set]}/'
        if after is not None:
            changes = sorted(entry for entry in set(after)-set(snapshot['repository_status'])
                             if not entry[3:].startswith(arm_prefix))
            if PATH_PATTERN.search(canonical(changes)):
                changes = ['(withheld: path-like entry)']
    assessed = arm_new is not None and private_new is not None and changes is not None
    public = {
        'controller_working_folder_files': sum(len(value) for value in cwd.values()),
        'unexpected_public_output_files': {key: value for key, value in outputs.items() if value},
        'unexpected_private_log_files': sum(len(value) for value in logs.values()),
        'unexpected_vector_files': sum(len(value) for value in vectors.values()),
        'bytecode_in_repository': bytecode, 'unexpected_new_entries_in_arm_folder': arm_new,
        'unexpected_new_private_entries': None if private_new is None else len(private_new),
        'repository_changes_outside_arm_folder': changes, 'all_parts_assessed': assessed}
    public['passed'] = assessed and not any((public['controller_working_folder_files'],
                                             public['unexpected_public_output_files'],
                                             public['unexpected_private_log_files'], public['unexpected_vector_files'],
                                             bytecode, arm_new, private_new, changes))
    private = {'controller_working_folder_files': cwd, 'unexpected_private_log_files': logs,
               'unexpected_vector_files': vectors, 'unexpected_new_private_entries': private_new}
    return public, private


def final_state_totals(index, outcomes):
    totals = {name: 0 for name in RUN_FINAL_STATES+('not_attempted', 'not_constructible')}
    for outcome in outcomes:
        for name, count in outcome['final_state_counts'].items():
            totals[name] += count
    totals['not_attempted'], totals['not_constructible'] = not_planned_counts(index['plans'])
    return totals


def not_planned_counts(entries):
    """(not_attempted, not_constructible) pairs of the not-planned record, from the plan entries (created and not)."""
    entries = [entry for entry in entries or [] if isinstance(entry, dict)]
    return (sum(entry.get('not_attempted_pairs') or 0 for entry in entries),
            sum(entry.get('not_constructible_pairs') or 0 for entry in entries))


def attempt_number(attempt):
    return 0 if attempt == FIRST else int(TECHNICAL_RETRY.fullmatch(attempt).group(1))


def final_states_across_attempts(settings, plans, current, not_planned):
    """E2-L06 and E2-L08 (PRECEDENCE_RULE) over every attempt of the plan set up to this one. plans: every created
    plan of the set ({'plan_id', 'slots'}); current: {plan_id: slot states} of this attempt (earlier attempts are read
    from their harness folders); not_planned: (not_attempted, not_constructible). Each slot is labelled with the
    attempt whose record it takes."""
    attempt = attempt_label(settings)
    attempts = sorted({name for name in attempts_of(settings) if attempt_number(name) <= attempt_number(attempt)}
                      | {attempt}, key=attempt_number)
    totals = {name: 0 for name in RUN_FINAL_STATES+('not_attempted', 'not_constructible')}
    by_plan = {}
    for plan in plans:
        per_attempt = []
        for name in attempts:
            if name == attempt:
                states = current.get(plan['plan_id'])
            else:
                output = Path(attempt_paths(settings, plan['plan_id'], name)['output'])
                states = slot_final_states(output, plan['slots'])[0] if output.is_dir() else None
            if states is not None:
                per_attempt.append((name, {item['slot']: item for item in states}))
        slots = []
        for slot in plan['slots']:
            number, chosen = slot['slot'], None
            for wanted in (('completed', 'timeout', 'failed'), ('started_without_record',)):
                chosen = next(((name, states[number]) for name, states in per_attempt
                               if number in states and states[number]['final_state'] in wanted), None)
                if chosen is not None:
                    break
            if chosen is None:
                name, states = per_attempt[-1] if per_attempt else (attempt, {})
                chosen = (name, states.get(number) or {'final_state': 'unstarted', 'reason_code': 'not_started'})
            slots.append({'slot': number, 'final_state': chosen[1]['final_state'],
                          'reason_code': chosen[1]['reason_code'], 'attempt': chosen[0]})
        counts, reasons = state_counts(slots)
        for name, count in counts.items():
            totals[name] += count
        by_plan[plan['plan_id']] = {'final_state_counts': counts, 'reason_codes_by_final_state': reasons,
                                    'slots': slots}
    totals['not_attempted'], totals['not_constructible'] = not_planned
    return {'rule': PRECEDENCE_RULE, 'attempts': attempts, 'final_state_counts': totals, 'by_plan': by_plan}


def run_record(settings, checks, metadata_sha256, run, outcomes, stray, power, awake, job_record, started,
               controllers=()):
    """The run record of a launched attempt. final_state_counts: every slot of the set once, by the precedence across
    attempts (for a first attempt, its own counts); attempt_final_state_counts: this attempt's own counts."""
    index = checks['plans']['index']
    totals = final_state_totals(index, outcomes)
    current = {controller['plan_id']: controller.get('slot_states') or [] for controller in controllers}
    across = final_states_across_attempts(settings, checks['plans']['plans'], current, not_planned_counts(index['plans']))
    exit_codes_normal = all(outcome['exit_code'] == 0 and not outcome['start_failed'] for outcome in outcomes)
    interrupted = run.get('interrupted')
    return {
        'schema': SCHEMA_RUN_RECORD, **identity_record(settings, checks),
        'technical_retry': technical_retry_record(checks), 'run_metadata_sha256': metadata_sha256,
        'started_utc': started, 'finished_utc': now(), 'closed_out_utc': None, 'closed_out_by': None,
        'interrupted': interrupted, 'interruption_exception_type': run.get('interruption_exception_type'),
        'launch_stop': run.get('stop'), 'controllers': outcomes, 'final_state_counts': across['final_state_counts'],
        'attempt_final_state_counts': totals, 'final_states_across_attempts': across,
        'final_state_rule': LAUNCH_READINGS[7]['rule'],
        'intention_to_evaluate_pairs': (index.get('denominators') or {}).get('intention_to_evaluate_pairs'),
        'concurrency': {'max_concurrent_controllers': MAX_CONCURRENT[KIND[settings['plan_set']]],
                        'observed_peak_controllers': run.get('peak_concurrent_controllers'),
                        'first_controller_gate': run.get('first_controller_gate')},
        'host_during_run': run.get('host'),
        'other_revision_processes_seen': (run.get('host') or {}).get('other_revision_processes_seen'),
        'code_watch': run.get('watch'), 'stray_file_check': stray, 'power': power, 'sleep_prevention': awake,
        'job_object': job_record, 'automatic_retry': 'none (Sections 0.4 and 1.5 item 2)', 'preflight_passed': True,
        'exit': 'interrupted' if interrupted else ('completed' if exit_codes_normal else 'controllers_failed')}


def move_aside(source, destination, moved, failures, name):
    source = Path(source)
    if not source.exists():
        return
    error_type = None
    for _ in range(10):
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.replace(source, destination)
            moved.append(name)
            return
        except OSError as error:
            error_type = type(error).__name__
            time.sleep(.5)
    failures.append(f'{name}: {error_type}')


def attempt_parents(settings):
    """The folders that hold only one technical retry (<arm>/<set>_technical_retry_<n>/ and
    REVPRIV/<set>/technical_retry_<n>/); none for a first attempt."""
    if attempt_label(settings) == FIRST:
        return []
    folders = run_folders(settings)
    return [folders['public'].parent, folders['private'].parent]


def convert_to_refusal(settings, controllers, kind, details, created_parents=()):
    """A launch in which no worker started: its records and any folder the harness created are moved to
    REVPRIV/<set>/launch_refusals/<UTC time>/, so the launch counts as refused and does not block a later launch.
    The public run folder moves first; if it cannot be moved nothing else moves, the attempt stands and the caller
    records it (target None). If a harness folder cannot be moved, the private run folder stays in place with a note,
    so the attempt stays visible to a close-out (E2L-ADD-02)."""
    plan_set = settings['plan_set']
    target = settings['revpriv']/plan_set/'launch_refusals'/utc_stamp()
    target.mkdir(parents=True)
    moved, failures = [], []
    folders = run_folders(settings)
    move_aside(folders['public'], target/'public_run', moved, failures, 'public run folder')
    if failures:
        try:
            target.rmdir()
        except OSError:
            pass
        return None, failures
    for controller in controllers:
        for key in ('output', 'logs', 'vectors'):
            move_aside(controller['paths'][key], target/'harness_folders'/key/controller['plan_id'], moved, failures,
                       f"{controller['plan_id']} {key} folder")
    kept = None
    if failures:
        kept = symbolic(settings, folders['private'])
        try:
            write_json(folders['private']/f'refusal_conversion_failed_{utc_stamp()}.json', {
                'schema': SCHEMA_EXECUTION, 'experiment': EXPERIMENT, 'plan_set': plan_set,
                'attempt': attempt_label(settings), 'kind': kind, 'move_failures': failures,
                'refusal_record': f'REVPRIV/{plan_set}/launch_refusals/{target.name}',
                'note': 'A harness folder could not be moved; this private run folder stays in place so that the '
                        'attempt stays visible. A close-out moves the leftover harness folders here.'})
        except (OSError, ValueError) as error:
            failures.append(f'note in the private run folder: {type(error).__name__}')
    else:
        move_aside(folders['private'], target/'private_run', moved, failures, 'private run folder')
    for folder in sorted({Path(item) for item in created_parents}, key=lambda item: len(item.parts), reverse=True) + \
            attempt_parents(settings):
        try:
            Path(folder).rmdir()
        except OSError:
            pass
    write_json(target/'refusal.json', {
        'schema': SCHEMA_REFUSAL, 'protocol_id': PROTOCOL_ID, 'experiment': EXPERIMENT, 'label': LABEL,
        'plan_set': plan_set, 'attempt': attempt_label(settings), 'kind': kind, 'refused_utc': now(),
        'details': details, 'moved': moved, 'move_failures': failures, 'private_run_folder_kept': kept,
        'note': 'No worker started. The records of this launch were moved here so that a later launch is not blocked.'})
    return target, failures


def create_shared_parents(settings):
    """The common parents of the controllers' new run folders, created before controllers start together (a
    controller resolves its own new folder while another one could be creating their common parent)."""
    created, attempt = [], attempt_label(settings)
    base = settings['revpriv']/settings['plan_set']
    base = base if attempt == FIRST else base/attempt
    for name in ['logs_private']+(['vectors'] if RETAIN_VECTORS[settings['plan_set']] else []):
        folder = base/name
        if not folder.exists():
            folder.mkdir(parents=True)
            created.append(folder)
    return created


def job_record_of(job, controllers):
    """The job-object record: every controller whose process ran must have been assigned to the job."""
    ran = [controller for controller in controllers
           if controller.get('process') is not None and controller.get('start_failed') is None]
    try:
        record = dict(job.record(len(ran)))
    except TypeError:
        record = dict(job.record())
    record['kill_on_launcher_exit'] = bool(getattr(job, 'created', False)) and \
        all(controller.get('job_object_assigned') is True for controller in ran)
    return record


def run_attempt(settings, checks):
    """Write the attempt's records, run its controllers and write its run record. The caller holds the lock."""
    plan_set, attempt = settings['plan_set'], attempt_label(settings)
    folders = run_folders(settings)
    plans = checks['run_plans']
    for plan in plans:
        plan['index_harness'] = checks['plans']['index'].get('harness')
    others = settings['host_processes']()
    if others is None or others:
        return refused(settings, 'launch_checks', [{'check': 'host', 'detail': 'other revision processes run on the '
                                                    'host, or the listing is unavailable'}], checks)
    # E2-L07: the job object exists before anything of the attempt is written; without it no controller starts.
    try:
        job = settings['job_factory']()
    except Exception as error:  # noqa: BLE001
        return refused(settings, 'launch_checks', [{'check': 'job_object', 'detail': 'the job object could not be '
                                                    f'created ({type(error).__name__})'}], checks)
    if getattr(job, 'required', False) and getattr(job, 'handle', None) is None:
        errors = ', '.join(str(error) for error in (getattr(job, 'errors', None) or [])[:5]) or 'unknown'
        return refused(settings, 'launch_checks', [{'check': 'job_object', 'detail': f'the job object could not be '
                                                    f'created ({errors}); no controller starts without it'}], checks)
    snapshot = take_snapshot(settings)
    parents = []
    try:
        if attempt != FIRST:
            folders['public'].parent.mkdir(exist_ok=False)
            parents.append(folders['public'].parent)
        folders['public'].mkdir(exist_ok=False)
    except OSError as error:
        for folder in parents:
            folder.rmdir()
        job.close()
        return refused(settings, 'launch_checks', [{'check': 'attempt_exists',
                                                    'detail': f'the public run folder ({type(error).__name__})'}], checks)
    try:
        folders['private'].mkdir(parents=True, exist_ok=False)
    except OSError as error:
        folders['public'].rmdir()
        for folder in parents:
            folder.rmdir()
        job.close()
        return refused(settings, 'launch_checks', [{'check': 'attempt_exists',
                                                    'detail': f'the private run folder ({type(error).__name__})'}], checks)
    controllers = [controller_entry(settings, plan) for plan in plans]
    max_concurrent = MAX_CONCURRENT[KIND[plan_set]]
    created_parents = []
    try:
        power_start = settings['power_state']()
        metadata = run_metadata(settings, checks, controllers, max_concurrent, power_start)
        write_json(folders['public']/'preflight.json', checks['preflight']['public'], public=True)
        write_json(folders['private']/'preflight_private.json', checks['preflight']['private'])
        write_json(folders['public']/'run_metadata.json', metadata, public=True)
        metadata_sha256 = sha256_file(folders['public']/'run_metadata.json')
        write_json(folders['private']/'execution_plan_private.json', {
            'schema': SCHEMA_EXECUTION, 'experiment': EXPERIMENT, 'plan_set': plan_set, 'attempt': attempt,
            'roots_manifest': str(settings['roots_path']), 'launcher_interpreter': sys.executable,
            'controllers': [{key: str(value) if isinstance(value, Path) else value
                             for key, value in controller.items()} for controller in controllers],
            'environment_variables': dict(PRIVATE_ENVIRONMENT_RECORD)})
        created_parents = create_shared_parents(settings)
    except BaseException as error:  # noqa: BLE001  (no controller has started: the launch is recorded as refused)
        job.close()
        target, failures = convert_to_refusal(settings, controllers, 'attempt_setup_failed',
                                              {'exception_type': type(error).__name__}, created_parents)
        print(json.dumps({'completed': False, 'plan_set': plan_set, 'attempt': attempt,
                          'refused': 'attempt_setup_failed',
                          'record': None if target is None else f'REVPRIV/{plan_set}/launch_refusals/{target.name}',
                          'move_failures': failures}, indent=1), flush=True)
        return 2
    started = now()
    print(json.dumps({'plan_set': plan_set, 'attempt': attempt, 'controllers': len(controllers),
                      'max_concurrent_controllers': max_concurrent, 'run_metadata_sha256': metadata_sha256}), flush=True)
    awake = hold_awake()
    try:
        run = run_controllers(settings, controllers, max_concurrent, checks['watch'], job)
    finally:
        released = release_awake()
        job_record = job_record_of(job, controllers)
        job.close()
    power_end = settings['power_state']()
    outcomes = [plan_outcome(settings, controller, plan) for controller, plan in zip(controllers, plans)]
    conversion_failures = None
    if controllers and not any(outcome['worker_started'] for outcome in outcomes):
        target, failures = convert_to_refusal(settings, controllers, 'no_worker_started', {
            'stop': run.get('stop'), 'interrupted': run.get('interrupted'),
            'controllers': [{key: outcome[key] for key in ('plan_id', 'exit_code', 'start_failed', 'not_started_reason',
                                                           'harness_refusal_exception_type', 'harness_output_created')}
                            for outcome in outcomes]}, created_parents)
        print(json.dumps({'completed': False, 'plan_set': plan_set, 'attempt': attempt, 'refused': 'no_worker_started',
                          'record': None if target is None else f'REVPRIV/{plan_set}/launch_refusals/{target.name}',
                          'move_failures': failures}, indent=1), flush=True)
        if target is not None:
            return 2
        conversion_failures = failures
    stray_public, stray_private = stray_file_check(settings, controllers, snapshot)
    record = run_record(settings, checks, metadata_sha256, run, outcomes, stray_public,
                        {'launcher_start': power_start, 'launcher_end': power_end}, dict(awake, released_utc=released),
                        job_record, started, controllers)
    if conversion_failures is not None:
        record['no_worker_started'] = {'refusal_conversion_failed': conversion_failures,
                                       'note': 'no worker started, but the public run folder could not be moved, so '
                                               'the attempt stands'}
    write_json(folders['private']/'execution_private.json', {
        'schema': SCHEMA_EXECUTION, 'experiment': EXPERIMENT, 'plan_set': plan_set, 'attempt': attempt,
        'controllers': [{'plan_id': controller['plan_id'], 'command': controller['command'],
                         'cwd': str(controller['cwd']), 'stdout': str(controller['stdout'])}
                        for controller in controllers],
        'stray_files': stray_private, 'host_during_run': run.get('host')})
    write_json(folders['public']/'run_record.json', record, public=True)
    print(json.dumps({'plan_set': plan_set, 'attempt': attempt, 'exit': record['exit'],
                      'interrupted': record['interrupted'], 'final_state_counts': record['final_state_counts'],
                      'stray_file_check_passed': stray_public['passed']}, indent=1), flush=True)
    return 0 if record['exit'] == 'completed' else 3


class NoJob:
    """Stand-in without a job object (only where the Windows job API is unavailable, and in the self-test)."""

    required = False
    handle = None
    created = False

    def __init__(self):
        self.errors = ['no_job_object']

    def creationflags(self):
        return 0

    def assign(self, process):
        return False

    def close(self):
        pass

    def record(self, started=None):
        return {'required': False, 'created': False, 'kill_on_launcher_exit': False, 'controllers_assigned': 0,
                'controllers_started': started, 'errors': ['no_job_object']}


def launch(settings):
    """Every launch check in memory, then the attempt. Returns the exit code."""
    lock = LauncherLock(settings['revpriv'])
    if not lock.acquire():
        return refused(settings, 'lock', [{'check': 'lock', 'detail': 'another E2 launcher or close-out holds the E2 '
                                           'launcher lock'}])
    try:
        checks, refusals = pre_start(settings)
        if refusals:
            return refused(settings, 'launch_checks', refusals, checks)
        return run_attempt(settings, checks)
    finally:
        lock.release()


# ------------------------------------------------------------------ close-out

def close_out(settings):
    """Run record of an attempt whose launcher ended without writing it; no worker starts (E2-L10). Returns the exit
    code."""
    lock = LauncherLock(settings['revpriv'])
    if not lock.acquire():
        print(json.dumps({'completed': False, 'refused': 'lock', 'written': 'nothing',
                          'detail': 'an E2 launcher or close-out holds the E2 launcher lock'}), flush=True)
        return 2
    try:
        return close_out_locked(settings)
    finally:
        lock.release()


def close_out_refused(code, **details):
    print(json.dumps({'completed': False, 'refused': code, 'written': 'nothing', **details}), flush=True)
    return 2


def close_out_locked(settings):
    plan_set, attempt, root = settings['plan_set'], attempt_label(settings), settings['root']
    folders = run_folders(settings)
    if not folders['public'].is_dir() and not folders['private'].is_dir():
        return close_out_refused('no_attempt', attempt=attempt)
    if (folders['public']/'run_record.json').exists():
        return close_out_refused('run_record_exists', attempt=attempt)
    metadata_path = folders['public']/'run_metadata.json'
    metadata = read_json_or_none(metadata_path)
    if isinstance(metadata, dict) and not (metadata.get('schema') == SCHEMA_RUN_METADATA and
                                           metadata.get('plan_set') == plan_set and
                                           metadata.get('attempt', FIRST) == attempt):
        return close_out_refused('run_metadata_of_another_attempt', attempt=attempt)
    code = {'run_e2_sha256': sha256_or_none(settings['launcher_file']),
            'revision_harness_sha256': sha256_or_none(root/HARNESS), 'e2_plans_sha256': sha256_or_none(root/E2_PLANS)}
    closed_out_by = {'utc': now(), **code}
    if isinstance(metadata, dict):
        # E2-L10: the close-out runs the code that ran the attempt.
        recorded = metadata.get('e2_files_sha256') if isinstance(metadata.get('e2_files_sha256'), dict) else {}
        differing = [name for name, current, value in (
            (LAUNCHER, code['run_e2_sha256'], (metadata.get('launcher') or {}).get('sha256')),
            (HARNESS, code['revision_harness_sha256'], recorded.get(HARNESS)),
            (E2_PLANS, code['e2_plans_sha256'], recorded.get(E2_PLANS))) if current is None or current != value]
        if differing:
            return close_out_refused('code_differs_from_run_metadata', attempt=attempt, files=differing)
    names = [folders['public'], folders['private']]
    for plan_id in expected_plan_ids(plan_set):
        paths = attempt_paths(settings, plan_id)
        names += [paths['output'], paths['logs'], paths['vectors']]
    live = processes_naming(names, listing=settings['process_listing']())
    if live is None or live:
        return close_out_refused('processes_name_the_attempt', attempt=attempt, processes=live)
    if not isinstance(metadata, dict):
        return close_out_without_metadata(settings, folders, closed_out_by)
    first = metadata if attempt == FIRST else read_json_or_none(run_folders(settings, attempt=FIRST)['public'] /
                                                                'run_metadata.json')
    if not (isinstance(first, dict) and first.get('schema') == SCHEMA_RUN_METADATA and first.get('plan_set') == plan_set):
        return close_out_refused('first_attempt_run_metadata_unreadable', attempt=attempt)
    functions = settings['harness_functions']()
    plans = {}
    for item in first.get('controllers') or []:
        plan_id = item.get('plan_id') if isinstance(item, dict) else None
        try:
            data = (root/item['plan']).read_bytes()
        except (OSError, KeyError, TypeError):
            return close_out_refused('plan_file_unreadable', attempt=attempt, plan_id=plan_id)
        if sha256_bytes(data) != item.get('plan_sha256'):
            return close_out_refused('plan_file_differs', attempt=attempt, plan_id=plan_id)
        plan = functions['validate_plan'](json.loads(data.decode('utf-8')))
        expectation = plan_expectation(plan_set, plan_id)
        plans[plan_id] = {'plan_id': plan_id, 'engine': expectation['engine'], 'environment': expectation['environment'],
                          'expectation': expectation, 'plan_sha256': item['plan_sha256'],
                          'freeze_sha256': item.get('freeze_sha256'),
                          'slots': functions['planned_slots'](plan, expectation['engine']),
                          'index_harness': (first.get('plans') or {}).get('harness')}
    attempt_plans, controllers = [], []
    for item in metadata.get('controllers') or []:
        plan = plans.get(item.get('plan_id') if isinstance(item, dict) else None)
        if plan is None:
            return close_out_refused('controller_not_in_first_attempt', attempt=attempt)
        controller = controller_entry(settings, {'plan_id': plan['plan_id'], 'order': item.get('order'),
                                                 'engine': plan['engine'], 'environment': plan['environment'],
                                                 'command': [], 'paths': attempt_paths(settings, plan['plan_id'])})
        output = Path(controller['paths']['output'])
        started = read_json_or_none(output/'run_metadata.json')
        summary = read_json_or_none(output/'summary.json')
        controller.update(started_utc=(started or {}).get('started_utc') if output.is_dir() else None,
                          finished_utc=(summary or {}).get('finished_utc'), exit_code=None,
                          not_started_reason=None if output.is_dir() else 'launcher_ended_without_run_record',
                          unstarted_reason='launcher_interrupted')
        attempt_plans.append(plan)
        controllers.append(controller)
    outcomes = [plan_outcome(settings, controller, plan) for controller, plan in zip(controllers, attempt_plans)]
    if controllers and not any(outcome['worker_started'] for outcome in outcomes):
        target, failures = convert_to_refusal(settings, controllers, 'no_worker_started_close_out',
                                              {'closed_out_by': closed_out_by})
        if target is not None:
            print(json.dumps({'completed': True, 'closed_out_as': 'refused', 'attempt': attempt,
                              'record': f'REVPRIV/{plan_set}/launch_refusals/{target.name}',
                              'move_failures': failures}), flush=True)
            return 0 if not failures else 2
    stray_public, stray_private = stray_file_check(settings, controllers, {
        'arm_entries': None, 'private_entries': None, 'repository_status': None})
    not_planned = not_planned_counts((first.get('controllers') or []) +
                                     ((first.get('plans') or {}).get('not_created') or []))
    totals = {name: 0 for name in RUN_FINAL_STATES+('not_attempted', 'not_constructible')}
    for outcome in outcomes:
        for name, count in outcome['final_state_counts'].items():
            totals[name] += count
    totals['not_attempted'], totals['not_constructible'] = not_planned
    across = final_states_across_attempts(settings, list(plans.values()), {
        controller['plan_id']: controller.get('slot_states') or [] for controller in controllers}, not_planned)
    record = {key: value for key, value in metadata.items() if key not in (
        'schema', 'recorded_before_first_worker_utc', 'controllers', 'controller_order', 'power_at_start')}
    record.update({
        'schema': SCHEMA_RUN_RECORD, 'run_metadata_sha256': sha256_file(metadata_path),
        'started_utc': metadata.get('recorded_before_first_worker_utc'), 'finished_utc': None,
        'closed_out_utc': closed_out_by['utc'], 'closed_out_by': closed_out_by,
        'interrupted': 'launcher_ended_without_run_record', 'launch_stop': None, 'controllers': outcomes,
        'final_state_counts': across['final_state_counts'], 'attempt_final_state_counts': totals,
        'final_states_across_attempts': across, 'final_state_rule': LAUNCH_READINGS[7]['rule'],
        'not_planned_counts_note': 'not_attempted and not_constructible from the plan entries of the first attempt\'s '
                                   'run metadata (created plans and plans.not_created)',
        'stray_file_check': {**stray_public, 'note': 'close-out: no snapshot of the folders before the run exists, '
                                                     'so new entries of the arm folder and repository changes are '
                                                     'not assessed'},
        'power': {'launcher_start': metadata.get('power_at_start'), 'launcher_end': None},
        'other_revision_processes_seen': None, 'automatic_retry': 'none (Sections 0.4 and 1.5 item 2)',
        'exit': 'interrupted'})
    write_json(folders['private']/'close_out_private.json', {
        'schema': SCHEMA_EXECUTION, 'experiment': EXPERIMENT, 'plan_set': plan_set, 'attempt': attempt,
        'closed_out_utc': closed_out_by['utc'], 'stray_files': stray_private})
    write_json(folders['public']/'run_record.json', record, public=True)
    print(json.dumps({'completed': True, 'closed_out': plan_set, 'attempt': attempt,
                      'final_state_counts': record['final_state_counts']}, indent=1), flush=True)
    return 0


def close_out_without_metadata(settings, folders, closed_out_by):
    """An attempt without run metadata, which is written before the first controller starts, so no worker can have
    started. If no harness folder shows a worker, the leftover harness folders of the attempt move into its private
    run folder, which moves with the rest into REVPRIV/<set>/launch_refusals/<UTC time>/ (E2-L10, E2L-ADD-02)."""
    plan_set, attempt = settings['plan_set'], attempt_label(settings)
    controllers = [{'plan_id': plan_id, 'paths': attempt_paths(settings, plan_id)}
                   for plan_id in expected_plan_ids(plan_set)]
    evidence = [controller['plan_id'] for controller in controllers if worker_evidence(controller)]
    if evidence:
        return close_out_refused('worker_evidence_without_run_metadata', attempt=attempt, plans=evidence)
    moved, failures = [], []
    for controller in controllers:
        for key in ('output', 'logs', 'vectors'):
            if Path(controller['paths'][key]).exists():
                folders['private'].mkdir(parents=True, exist_ok=True)
                move_aside(controller['paths'][key],
                           folders['private']/'leftover_harness_folders'/key/controller['plan_id'], moved, failures,
                           f"{controller['plan_id']} {key} folder")
    target, more = convert_to_refusal(settings, [], 'attempt_without_run_metadata', {
        'closed_out_by': closed_out_by, 'leftover_harness_folders_moved': moved,
        'leftover_harness_move_failures': failures})
    print(json.dumps({'completed': target is not None, 'closed_out_as': 'refused', 'attempt': attempt,
                      'record': None if target is None else f'REVPRIV/{plan_set}/launch_refusals/{target.name}',
                      'leftover_harness_folders_moved': moved, 'move_failures': failures+list(more or [])}),
          flush=True)
    return 0 if target is not None and not failures and not more else 2


# ------------------------------------------------------------------ command line

def main(argv=None):
    parser = argparse.ArgumentParser(description='E2 extraction launcher (REVISION_PROTOCOL.md Sections 7.2-7.6).')
    parser.add_argument('arm', nargs='?', choices=sorted(ARMS))
    parser.add_argument('--roots', type=Path, help='the private roots manifest REVPRIV/roots.json')
    parser.add_argument('--order-exception', action='append', default=[], metavar='ITEM=D<k>|ITEM=absent',
                        help='(repeatable) launch although an earlier item of Section 4 (as amended by D6) lacks its '
                             'run records, or a later item has an attempt: D<k> a committed DEVIATIONS.md entry that '
                             'names ITEM; absent for an E2 plan set that predictions.json records as absent (E2-L05)')
    parser.add_argument('--deviation', action='append', default=[], metavar='D<k>',
                        help='(repeatable) a committed DEVIATIONS.md entry that covers E2 files changed since an '
                             'earlier passed E2 record (E2-L07)')
    parser.add_argument('--technical-retry', metavar='REASON_CODE',
                        help='rerun, after the close-out, every plan with a planned slot without a ledger row in any '
                             'attempt, for an infrastructure failure (E2-L06)')
    parser.add_argument('--close-out', action='store_true',
                        help='write the run record of an attempt whose launcher ended without it; no worker starts')
    parser.add_argument('--attempt', metavar='technical_retry_<n>',
                        help='with --close-out: the attempt to close out (default: the first)')
    printing = parser.add_mutually_exclusive_group()
    printing.add_argument('--print-amendment', action='store_true',
                          help='print the DEVIATIONS.md entry that records LAUNCH_READINGS; nothing else runs')
    printing.add_argument('--print-clarifications', action='store_true',
                          help='print the launcher block of the E2 section of CLARIFICATIONS.md; nothing else runs')
    args = parser.parse_args(argv)
    if args.print_amendment or args.print_clarifications:
        if args.arm is not None or args.roots is not None or args.order_exception or args.deviation or \
                args.technical_retry is not None or args.close_out or args.attempt is not None:
            parser.error('--print-amendment and --print-clarifications take no other argument')
        print(amendment_text() if args.print_amendment else clarifications_text(), end='', flush=True)
        return 0
    if args.arm is None or args.roots is None:
        parser.error('give an arm and --roots')
    try:
        exceptions = parse_order_exceptions(args.order_exception)
        deviations = parse_deviations(args.deviation)
        retry = parse_technical_retry(args.technical_retry)
        attempt = parse_attempt(args.attempt)
        if args.close_out and exceptions:
            raise EarlyRefusal('close_out_takes_no_order_exception')
        if args.close_out and deviations:
            raise EarlyRefusal('close_out_takes_no_deviation')
        if args.close_out and retry is not None:
            raise EarlyRefusal('close_out_takes_no_technical_retry')
        if attempt is not None and not args.close_out:
            raise EarlyRefusal('attempt_without_close_out')
        settings = study_settings(args.roots, ARMS[args.arm], exceptions, deviations=deviations, technical_retry=retry,
                                  attempt=attempt)
    except EarlyRefusal as refusal:
        print(json.dumps({'completed': False, 'refused': refusal.code, 'detail': refusal.detail, 'written': 'nothing'}),
              flush=True)
        return 2
    if args.close_out:
        return close_out(settings)
    return launch(settings)


if __name__ == '__main__':
    raise SystemExit(main())
