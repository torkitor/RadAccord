"""E6b: feature impact of the MIRP writer regression in the realistic case (REVISION_PROTOCOL.md Section 11.2).

Sources: the 12 frozen Heart crops of protocol/prospective_operational/coverage_plan.json (collection
Task02_Heart, selection ranks 1-12), located through the frozen private manifest PRIV/cropped_inputs.json.
Before the first worker, the plan file, the manifest and every source file are checked against their
frozen SHA-256 values (plan, manifest and Appendix C.2 of the protocol); each worker checks the source
files again immediately before use.

Units (Section 1.5 item 1), written to a plan file and hashed before the first worker:
  * 144 exports: 12 sources x 6 obliquity cases (0, 2, 5, 10 and 20 degrees about world z, and the
    three-axis case x = 0.23, y = -0.17, z = 0.31 rad) x MIRP 2.4.1 and 2.4.2;
  * 12 source extractions: PyRadiomics on (source image, source mask), for the 2.4.2 control gate.
An export unit runs two fresh subprocesses: the MIRP stage (e6b_mirp_worker.py, the -I launcher, in
ENV_HIST_241 or ENV_HIST_242: construction, native export, RadAccord verdict) and, if that completed,
the PyRadiomics stage (e6b_pyradiomics_worker.py in ENV_PYR: mask mapping, control comparisons, Dice,
centroid shift, extraction). A source unit runs one PyRadiomics subprocess. Every subprocess has its own
300 s timeout (Section 1.5 item 4), one native thread, PYTHONDONTWRITEBYTECODE=1 and no other PYTHON*
variable, and runs in its own new, empty working directory (removed afterwards if still empty; stray
files are counted per stage). Units run serially; there is no automatic retry. Every planned unit keeps one
final state: completed, failed (reason code), timeout, started_without_record, unstarted, not_attempted or
not_constructible. The UTC window, AC-line state, battery percentage and power scheme are recorded around
each subprocess (Section 1.5 item 7); the worker's process id is kept privately from its start.

Code freeze (Section 1.4): preflight requires the E6b code, preflight.py and revision_harness.py to be
committed. The SHA-256 of every file the run executes (and of the analysis script) goes into the plan
before the first worker; each worker verifies the files it runs against these values.
Stop rules: the run stops, and every unit not yet run is kept as unstarted with the stop reason, if a
worker reports an identity mismatch in its record (Section 1.2: "On any mismatch, the run stops"; an exit
code 3 without that record, which on Windows also follows abort() or a fatal Python error, is a unit
failure), or if a run code file or a plan file differs from its recorded SHA-256 before a stage. An interruption (Ctrl+C) or a
launcher exception keeps every record: the stages of the unit in progress that had finished stay in its
ledger line, the stage in flight is started_without_record, and summary.json and run_record.json are
written from the ledger file (Section 4: an interrupted arm is reported with all records retained).

Gate before the step (Section 4): E6a-0 passed (results/revision_2026_12/E6a/comparison.json).

Launch refusals: a launch is refused if a run already exists in the output folders (E6b is never re-run
over a first attempt). A launch that is refused before its first unit (failed preflight, E6a-0 not
passed, a source check) is recorded under not_started/<UTC time>/ in both output folders; such a record
does not block a later launch.

Close-out (Sections 0.4 and 4). If a launcher ended without writing its run record (a host shutdown or restart,
power loss, a closed console), --close-out [--attempt first|technical_retry_<n>] --reason "<text>" writes the
records of a launcher end for that attempt from its two ledgers alone; it starts no worker, runs no unit and
never changes cases.jsonl or attempt_starts.jsonl. Every planned unit keeps one final state: a unit with a
ledger line keeps the state recorded there, a unit with an attempt start but no ledger line is
started_without_record and every other unit is unstarted (e6b_common.derive_final_states); summary.json lists the
final state of every planned unit (final_states_by_unit) besides the counts of a launcher end. A last ledger line
cut short by the termination is not used and is counted. The stop reason is launcher_terminated, with
interrupted true, closed_out true, close_out_utc and close_out_reason (the --reason text); the run record also
holds the ledger SHA-256 values (equal before and after the close-out), the code commit and code SHA-256 at
close-out and the statement that the close-out ran no unit and changed no ledger. If the launcher had written a
complete summary.json (every planned unit in its ledger, the ledger SHA-256 values and final states equal to the
ledgers now) and ended before run_record.json, that summary is kept unchanged and only run_record.json
(summary_written_by launcher, with the summary's stop, interruption and final states) and, if missing or
unreadable, the private execution record are written. An incomplete summary.json or private execution record
left by the launcher or by an interrupted close-out, and a temporary file of a close-out, is renamed to
<name>_incomplete_retained_<UTC time>, never deleted, and listed in the records (incomplete_files_retained).
Every check comes before the first write and nothing is raised after it; each file is written to a temporary
sibling and renamed into place (never over an existing file), run_record.json last, so that its presence marks
a complete close-out. The private execution record (REVPRIV/<attempt>/execution_private.json) lists the unit
folders, the stage start records and the working directories left behind. Close-out refuses, writing nothing,
if the attempt has no run_metadata.json, plan.json or private plan; if run_record.json already exists; if
plan.json or plan_private.json differs from the SHA-256 in run_metadata.json; if a ledger line other than the
last does not parse or a ledger names a unit outside the plan or twice; if a ledger changed while it was read;
if the reason is empty, longer than 500 characters, not path-free or holds a backslash, an e-mail address or
the name of this host; or if a process on the host may still write the attempt (Windows process snapshot
of every Python process, re-read while a process cannot be inspected): an E6b launcher (run_e6b.py) that may
write the attempt's folders (a launcher's command line does not name its attempt, so for a study attempt every
study launcher counts, and for a self-test attempt every launcher with the same or an unrecognisable self-test
root), an E6b worker or any other process whose command line names the attempt's folders, or a Python process
whose command line cannot be read. An unavailable process listing also refuses.

Technical retry (Section 1.5 item 2). After an interruption caused by an infrastructure failure unrelated to
the units (for example a host shutdown), --technical-retry "<reason>" runs the complete plan again (all units,
in the same order) as a separately labelled attempt in new folders results/revision_2026_12/
E6b_technical_retry_<n>/ and REVPRIV/E6b_technical_retry_<n>/ (n = 1 for the first retry), through the code path
of a first attempt (preflight, E6a-0 gate, source checks, plan, workers, stop rules, timeouts, power records,
summary, run record). It refuses before anything is written if there is no first attempt; if the first attempt
or an earlier retry lacks run_metadata.json, plan.json or its private plan, or has no summary.json and
run_record.json (close it out first); if its plan files or ledgers differ from the SHA-256 values in its run
metadata, summary and run record, or its summary and run record disagree on its close-out; if it was not
interrupted, or it stopped on a stop rule (a worker identity mismatch, Section 1.2, or a changed run code or plan
file, Section 1.4) and not on an infrastructure interruption (stop launcher_interrupted or launcher_exception in
a launcher's summary, launcher_terminated in a close-out summary); if a ledger line records a worker identity
mismatch (whose stop the interruption may have cut short) or names the stop of a stop rule (the launcher was
terminated while it wrote the ledger lines of the units left); if the interruption left no planned unit without an
outcome (no ledger line, or a ledger line that names the stop reason of an interruption), since completed, failed
and timed-out units are never retried; if retry folders other than those of the earlier retries and the next one
exist; if the reason is invalid (as for the close-out); if a file the workers run (every run code file except
run_e6b.py: e6b_common.py, e6b_mirp_worker.py, e6b_pyradiomics_worker.py, preflight.py, revision_harness.py,
the frozen script and scripts/run_native_study.py) has a SHA-256 other than in the first attempt's plan.json; if
the run path of this launcher differs from the first attempt's launcher (this file if byte-identical, otherwise
the file at the first attempt's code commit in preflight.json, which must have the SHA-256 of its plan.json):
every module-level function and assignment of that launcher except main() must be present unchanged, and main()
unchanged from its run_code statement to the end (run loop, worker commands, stop rules, ledger, summary and run
record) apart from 'attempt' entries (syntax trees compared); or if an E6b process may still write one of the
attempts. Before the first write to the retry folders, the plan built now is compared with the first attempt's
plan.json field by field and must equal it in every field except the code_sha256 entries of the files the
workers do not run (run_e6b.py and analysis/e6b_analysis.py), and the private plan must equal the first
attempt's except for the fields that name its own folders (unit folders, public plan path and hash); otherwise
the refusal is recorded under not_started/<UTC time>/ in the retry folders, which blocks no later retry.
run_metadata.json and run_record.json of a retry record the attempt label, technical_retry_reason,
first_attempt_plan_sha256 and plan_comparison (field by field, identical_inputs_worker_code_and_configuration,
code_files_differing_from_first_attempt and the launcher run-path comparison); the summary, run metadata and run
record of every new launch record its attempt. A launcher or analysis file that differs from the first attempt's
is a deviation after execution began, to be recorded in DEVIATIONS.md (the analysis of the retry checks that
DEVIATIONS.md changed). Earlier attempts are retained unchanged and reported; nothing is resumed or merged.

Public, path-free outputs: results/revision_2026_12/E6b/ (preflight.json, plan.json, run_metadata.json,
attempt_starts.jsonl, cases.jsonl, summary.json, run_record.json). Private outputs: REVPRIV/E6b/ (private
plan, constructed and exported NIfTI files, mapped masks, worker records, feature vectors, logs). A technical
retry writes the same files to results/revision_2026_12/E6b_technical_retry_<n>/ and REVPRIV/E6b_technical_retry_<n>/.

    python -I -B -X utf8 scripts/revision_2026_12/run_e6b.py --roots <REVPRIV/roots.json>
    python -I -B -X utf8 scripts/revision_2026_12/run_e6b.py --roots <REVPRIV/roots.json> --close-out
        [--attempt first|technical_retry_<n>] --reason "<text>"
    python -I -B -X utf8 scripts/revision_2026_12/run_e6b.py --roots <REVPRIV/roots.json> --technical-retry "<reason>"

Self-test on synthetic sources only (selftest_e6b.py): with --selftest-sources and --selftest-root,
both inside REVPRIV/selftest/, the same code runs on the listed synthetic sources and writes its public
and private outputs under the self-test root; preflight is recorded but not required to pass, and the
E6a-0 gate is recorded but not enforced. A self-test may shorten the timeout with --selftest-timeout.
In a self-test, --close-out takes --selftest-root (no sources or timeout) and --technical-retry takes
--selftest-sources and --selftest-root (and --selftest-timeout only with the first attempt's value, since the plans
must be equal); the first attempt uses <root>/public and <root>/private, technical retry n uses
<root>/public_technical_retry_<n> and <root>/private_technical_retry_<n>.
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import argparse  # noqa: E402
import ast  # noqa: E402
import copy  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path, PureWindowsPath  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e6b_common as common  # noqa: E402
from preflight import ROOT, git, power_state, preflight  # noqa: E402

STAGE_SCRIPTS, STAGE_RECORDS = common.STAGE_SCRIPTS, common.STAGE_RECORDS
NOT_STARTED = 'not_started'
UNIT_KEYS = ('unit', 'unit_index', 'kind', 'source_id', 'case', 'rotation_radians', 'mirp_version', 'environment')
STOP_IDENTITY = 'run_stopped_identity_mismatch'
STOP_INPUTS = 'run_stopped_run_inputs_changed'
STOP_INTERRUPTED = 'launcher_interrupted'
STOP_EXCEPTION = 'launcher_exception'
STOP_TERMINATED = 'launcher_terminated'
LAUNCHER_FILE = f'{common.CODE_DIRECTORY}/run_e6b.py'
# Section 1.5 item 2: a technical retry runs byte-identical worker code. Every run code file except the launcher
# is executed or imported by the workers; the launcher and the analysis code are not.
WORKER_RUN_FILES = tuple(relative for relative in common.RUN_CODE_FILES if relative != LAUNCHER_FILE)
NOT_RUN_BY_WORKERS = tuple(sorted((set(common.RUN_CODE_FILES) | set(common.ANALYSIS_CODE_FILES)) - set(WORKER_RUN_FILES)))
RETRY_LABEL = re.compile(r'technical_retry_([1-9][0-9]*)')
REASON_MAX_CHARACTERS = 500
# Command-line markers of the E6b launcher and workers; the self-test root option in any spelling argparse accepts.
LAUNCHER_MARKER = 'run_e6b.py'
WORKER_MARKERS = ('e6b_mirp_worker.py', 'e6b_pyradiomics_worker.py')
SELFTEST_ROOT_OPTION = re.compile(r'--selftest-r(?:o(?:o(?:t)?)?)?(?:=(.*))?')
CLOSE_OUT_STATEMENT = ('The close-out ran no unit and started no worker. It read cases.jsonl and attempt_starts.jsonl and '
                       'changed neither (their SHA-256 values are those of the files as the launcher left them, equal '
                       'before and after the close-out); it wrote only summary.json, run_record.json and the private '
                       'execution record.')
CLOSE_OUT_STATEMENT_LAUNCHER_SUMMARY = (
    'The close-out ran no unit and started no worker. The launcher had written summary.json and ended before '
    'run_record.json; the close-out read cases.jsonl, attempt_starts.jsonl and that summary and changed none of them '
    '(their SHA-256 values are those of the files as the launcher left them, equal before and after the close-out); it '
    'wrote only run_record.json and, where the launcher had not written a readable one, the private execution record.')
RETAINED_STATEMENT = (' Incomplete files left by the launcher or by an interrupted close-out were renamed, never deleted or '
                      'changed (incomplete_files_retained).')
FINAL_STATES_RULE = ('every planned unit: the state of its ledger line; a unit with an attempt start but no ledger line '
                     'is started_without_record and any other unit unstarted (e6b_common.derive_final_states)')
RETRY_RULE = ('Section 1.5 item 2: a technical retry after an infrastructure failure unrelated to the units runs the '
              'complete plan in new folders with identical inputs, worker code, launcher run path and configuration and '
              'is labelled separately; only the launcher outside its run path and the analysis code may differ from the '
              'first attempt, a deviation recorded in DEVIATIONS.md; earlier attempts are retained unchanged and reported')
PLAN_COMPARISON_RULE = ('the plan built now must equal the first attempt\'s plan.json in every field except the '
                        'code_sha256 entries of the files the workers do not run; the private plan must equal the first '
                        'attempt\'s except for the fields naming its own folders (unit_dir, public_plan_path) and the '
                        'hash of its own public plan')
LAUNCHER_RUN_PATH_RULE = ('every module-level function and assignment of the first attempt\'s launcher except main() is '
                          'present unchanged, and main() is unchanged from its run_code statement to the end (run loop, '
                          'worker commands, timeouts, stop rules, ledger, summary and run record) apart from \'attempt\' '
                          'entries; syntax trees compared (ast.dump)')
# Section 1.5 item 2: the stops of an infrastructure interruption. The stop rules (a worker identity mismatch, Section
# 1.2; a changed run code or plan file, Section 1.4) are not interruptions and are never retried.
RETRY_STOPS_LAUNCHER = (STOP_INTERRUPTED, STOP_EXCEPTION)
INTERRUPTION_STOPS = (STOP_INTERRUPTED, STOP_EXCEPTION, STOP_TERMINATED)
TEMPORARY_SUFFIX = '.close-out.tmp'
EMAIL = re.compile(r'\b[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}\b')


def now():
    return datetime.now(timezone.utc).isoformat()


def utc_stamp():
    return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')


def emit(handle, value):
    text = json.dumps(common.lossless(value), sort_keys=True, allow_nan=False)
    if not common.path_free(text):
        raise ValueError('A public E6b ledger line would contain an absolute path.')
    handle.write(text+'\n')
    handle.flush()


def load_jsonl(path):
    path = Path(path)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def inside(path, folder):
    path, folder = Path(path).resolve(), Path(folder).resolve()
    return path == folder or folder in path.parents


def frozen_trees(roots):
    """Folders that are never written: the frozen evaluation, the upgrade data and the frozen repository."""
    return [Path(roots['roots'][name]) for name in ('VAL', 'REPO', 'PRIV')] + \
        [Path(roots['roots']['UPG']).parent, Path(roots['roots']['INTL'])]


def started_run_exists(*folders):
    """True if an output folder holds anything other than records of launches that never started."""
    return any(folder.exists() and any(entry.name != NOT_STARTED for entry in folder.iterdir()) for folder in folders)


def heart_sources(roots):
    """The 12 Heart crops of the frozen coverage plan, cross-checked with Appendix C.2 and the manifest."""
    plan_path = ROOT/common.COVERAGE_PLAN
    if common.sha256_file(plan_path) != common.COVERAGE_PLAN_SHA256:
        raise SystemExit('The frozen coverage plan differs from its frozen SHA-256.')
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    inputs = sorted((item for item in plan['inputs'] if item.get('collection') == common.HEART_COLLECTION),
                    key=lambda item: item['selection_rank'])
    if len(inputs) != common.EXPECTED_HEART_SOURCES or [item['selection_rank'] for item in inputs] != \
            list(range(1, common.EXPECTED_HEART_SOURCES+1)) or any(item['modality'] != 'mr' for item in inputs):
        raise SystemExit('The frozen coverage plan does not list the 12 Heart MR crops, ranks 1-12.')
    protocol = json.loads((ROOT/common.REVISION_PROTOCOL_JSON).read_text(encoding='utf-8'))
    crops = {entry['source']: entry for entry in protocol['appendix_C_input_hashes']['C.2_frozen_crops']['crops']}
    for item in inputs:
        entry = crops.get(item['id'])
        if entry is None or (entry['image_sha256'], entry['mask_sha256']) != (item['image_sha256'], item['mask_sha256']):
            raise SystemExit('A Heart crop hash in the coverage plan differs from Appendix C.2.')
    manifest_path = Path(roots['roots']['PRIV'])/'cropped_inputs.json'
    if common.sha256_file(manifest_path) != common.PRIVATE_MANIFEST_SHA256:
        raise SystemExit('The frozen private manifest differs from its frozen SHA-256.')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    sources = [{'id': item['id'], 'selection_rank': item['selection_rank'], 'collection': item['collection'],
                'modality': item['modality'], 'image_sha256': item['image_sha256'], 'mask_sha256': item['mask_sha256']}
               for item in inputs]
    paths = {item['id']: {'image': manifest[item['id']]['image'], 'mask': manifest[item['id']]['mask']} for item in inputs}
    workflow = next(workflow for workflow in plan['workflows'] if workflow['id'] == common.PYRADIOMICS_WORKFLOW)
    inputs_record = {'coverage_plan': common.COVERAGE_PLAN, 'coverage_plan_sha256': common.COVERAGE_PLAN_SHA256,
                     'appendix_C2_cross_check': 'image and mask SHA-256 of the 12 Heart crops equal in the coverage '
                                                'plan and in revision_protocol.json Appendix C.2',
                     'private_manifest': 'PRIV/cropped_inputs.json (frozen, read only)',
                     'private_manifest_sha256': common.PRIVATE_MANIFEST_SHA256}
    return sources, paths, workflow['configs']['pyradiomics'], inputs_record


def selftest_sources(path, selftest_base):
    """Synthetic sources of the self-test; they must lie inside REVPRIV/selftest/."""
    listing = json.loads(Path(path).read_text(encoding='utf-8'))
    if listing.get('schema') != common.SELFTEST_SOURCES_SCHEMA or not listing.get('sources'):
        raise SystemExit('Unsupported self-test source listing.')
    sources, paths = [], {}
    for rank, item in enumerate(listing['sources'], start=1):
        if not common.IDENTIFIER.fullmatch(item['id']) or item.get('selection_rank') != rank:
            raise SystemExit('Self-test sources need public identifiers and consecutive ranks.')
        for key in ('image', 'mask'):
            if not inside(item[key], selftest_base):
                raise SystemExit('Self-test sources must lie inside REVPRIV/selftest/.')
        sources.append({'id': item['id'], 'selection_rank': rank, 'collection': 'synthetic_selftest',
                        'modality': 'mr', 'image_sha256': item['image_sha256'], 'mask_sha256': item['mask_sha256']})
        paths[item['id']] = {'image': str(Path(item['image']).resolve()), 'mask': str(Path(item['mask']).resolve())}
    plan = json.loads((ROOT/common.COVERAGE_PLAN).read_text(encoding='utf-8'))
    workflow = next(workflow for workflow in plan['workflows'] if workflow['id'] == common.PYRADIOMICS_WORKFLOW)
    inputs_record = {'selftest_sources_sha256': common.sha256_file(path), 'synthetic': True,
                     'coverage_plan_sha256': common.sha256_file(ROOT/common.COVERAGE_PLAN)}
    return sources, paths, workflow['configs']['pyradiomics'], inputs_record


def verify_source_files(sources, paths):
    mismatches = []
    for source in sources:
        for key in ('image', 'mask'):
            location = Path(paths[source['id']][key])
            if not location.is_file() or common.sha256_file(location) != source[f'{key}_sha256']:
                mismatches.append(f"{source['id']}:{key}")
    return mismatches


def e6a_gate():
    path = ROOT/common.E6A_COMPARISON
    if not path.is_file():
        return {'comparison_present': False, 'passed': False}
    comparison = json.loads(path.read_text(encoding='utf-8'))
    return {'comparison_present': True, 'comparison_sha256': common.sha256_file(path),
            'passed': comparison.get('E6a_0_gate', {}).get('passed') is True}


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    for variable in common.THREAD_VARIABLES:
        environment[variable] = '1'
    return environment


def power_reading():
    """preflight.power_state(); a reading that fails (for example, a shared file read mid-save) is recorded, not raised."""
    try:
        return power_state()
    except Exception as error:
        return {'utc': now(), 'available': False, 'error': type(error).__name__}


def run_stage(command, unit_name, record_path, log_path, start_path, timeout, cwd, environment):
    """One worker subprocess; returns the launcher-side stage record, the worker record (if any) and the process id."""
    power_before, started, t0 = power_reading(), now(), time.perf_counter()
    timed_out, exit_code = False, None
    with log_path.open('wb') as log:
        process = subprocess.Popen(command, cwd=cwd, env=environment, stdout=log, stderr=subprocess.STDOUT)
        try:
            # Private trace of the running worker, kept even if the launcher itself is killed.
            start_path.write_text(json.dumps({'unit': unit_name, 'pid': process.pid, 'started_utc': started})+'\n',
                                  encoding='utf-8')
            exit_code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            process.wait()
        except BaseException:
            process.kill()
            process.wait()
            raise
    finished, wall, power_after = now(), time.perf_counter()-t0, power_reading()
    record, record_sha256 = None, None
    if not timed_out and record_path.is_file():
        try:
            data = record_path.read_bytes()
            record, record_sha256 = json.loads(data.decode('utf-8')), common.sha256_bytes(data)
        except (OSError, ValueError):
            record = None
    state, reason = common.classify_stage(timed_out, exit_code, record, unit_name)
    window = {'state': state, 'reason_code': reason, 'exit_code': exit_code, 'started_utc': started,
              'finished_utc': finished, 'wall_seconds': wall, 'power_before': power_before,
              'power_after': power_after, 'record_sha256': record_sha256}
    return window, record, process.pid


def stop_after_stage(window):
    """Section 1.2: a worker identity mismatch stops the run.

    Only the worker's own record proves a mismatch: the worker writes it (reason identity_check_failed) before it
    exits with code 3. An exit code 3 without such a record is not a mismatch (on Windows, abort() and a fatal
    Python error also end a process with code 3); it is a unit failure, kept as such, and the run continues.
    """
    return STOP_IDENTITY if window.get('reason_code') == 'identity_check_failed' else None


def public_mirp(record):
    """Allow-listed, path-free view of a MIRP stage record (geometry in millimetres stays private)."""
    if record is None:
        return None
    identity = record.get('identity') or {}
    view = {key: record.get(key) for key in ('state', 'reason_code', 'exception_type', 'worker_started_utc',
                                             'worker_finished_utc', 'worker_elapsed_seconds')}
    view['identity'] = {key: identity.get(key) for key in (
        'python', 'identity_checks_pass', 'failed_check', 'exception_type', 'mirp_version', 'expected_mirp_version',
        'mirp_imported_from_running_environment', 'radaccord_version', 'radaccord_imported_from_repository',
        'operator_checker_sha256', 'stored_regression_record_sha256_frozen', 'generic_image_module_sha256',
        'generic_image_module_equals_stored_record', 'frozen_script_sha256', 'identity_spec_equals_frozen_script',
        'inventory_sha256', 'inventory_equal_to_freeze', 'evaluated_checker_files_frozen',
        'revision_freeze_sha256_frozen', 'run_code_unchanged', 'run_code_files_changed')}
    view['source_hashes_verified'] = record.get('source_hashes_verified')
    source = record.get('source') or {}
    view['source'] = {key: source.get(key) for key in ('decoded_image_dtype', 'decoded_mask_dtype', 'image_array_sha256',
                                                       'mask_array_sha256', 'affine_sha256',
                                                       'image_mask_affine_corner_error_mm')}
    view['source']['image_header'] = source.get('image_header')
    view['source']['mask_header'] = source.get('mask_header')
    view['construction'] = record.get('construction')
    view['export'] = record.get('export')
    view['identity_spec'] = record.get('identity_spec')
    view['verdict'] = record.get('verdict')
    view['verification'] = record.get('verification')
    return view


def public_pyradiomics(record):
    if record is None:
        return None
    view = {key: record.get(key) for key in ('state', 'reason_code', 'exception_type', 'worker_started_utc',
                                             'worker_finished_utc', 'worker_elapsed_seconds', 'source_hashes_verified',
                                             'export_hashes_verified', 'mapping', 'control', 'arrays', 'mask_metrics',
                                             'mapped_mask_file', 'extraction', 'features', 'source_arrays')}
    identity = record.get('identity') or {}
    view['identity'] = {key: identity.get(key) for key in (
        'python', 'identity_checks_pass', 'failed_checks', 'exception_type', 'pyradiomics_version', 'simpleitk_version',
        'pyradiomics_imported_from_running_environment', 'environment_gate', 'checker', 'imports',
        'run_code_unchanged', 'run_code_files_changed')}
    geometry = record.get('source_geometry')
    if geometry is not None:
        view['source_geometry_sizes'] = {kind: value.get('size') for kind, value in geometry.items()}
    return view


def unit_row(unit, source_by_id, final_state, reason, stages):
    return {'schema': common.UNIT_SCHEMA, 'label': common.LABEL, **{key: unit[key] for key in UNIT_KEYS},
            'selection_rank': source_by_id[unit['source_id']]['selection_rank'], 'final_state': final_state,
            'reason_code': reason, 'stages': stages}


def remaining_rows(units, written, attempted, current, source_by_id, stop_reason):
    """Ledger lines for every planned unit without one, after the run stopped or was interrupted.

    The unit in progress keeps the stages that had finished (with their record hashes); its stage in
    flight is started_without_record and its later stages not_attempted. Other attempted units are
    started_without_record and units never reached are unstarted, all with the stop reason.
    """
    rows = []
    for unit in units:
        if unit['unit'] in written:
            continue
        stages = {}
        if current is not None and current['unit']['unit'] == unit['unit']:
            stages = dict(current['stages'])
            for stage in unit['stages']:
                if stage not in stages:
                    state = 'started_without_record' if stage == current['in_flight'] else 'not_attempted'
                    stages[stage] = {'state': state, 'reason_code': stop_reason}
            final_state, reason = common.unit_final_state(
                [(stage, stages[stage]['state'], stages[stage].get('reason_code')) for stage in unit['stages']])
        elif unit['unit'] in attempted:
            final_state, reason = 'started_without_record', stop_reason
        else:
            final_state, reason = 'unstarted', stop_reason
        rows.append(unit_row(unit, source_by_id, final_state, reason, stages))
    return rows


# ------------------------------------------------------------------ attempts (Section 1.5 item 2)

def attempt_label(text):
    """'first' or 'technical_retry_<n>' (n >= 1, written without a leading zero); anything else is refused."""
    if text == 'first' or (isinstance(text, str) and RETRY_LABEL.fullmatch(text)):
        return text
    raise SystemExit(f'Unknown E6b attempt {text!r}; use first or technical_retry_<n>.')


def attempt_folders(roots, label, selftest_root=None):
    """(public folder, private folder) of an attempt.

    Study: results/revision_2026_12/E6b and REVPRIV/E6b for the first attempt, results/revision_2026_12/
    E6b_technical_retry_<n> and REVPRIV/E6b_technical_retry_<n> for technical retry n. Self-test: <root>/public and
    <root>/private, <root>/public_technical_retry_<n> and <root>/private_technical_retry_<n>.
    """
    suffix = '' if attempt_label(label) == 'first' else '_'+label
    if selftest_root is not None:
        root = Path(selftest_root).resolve()
        return root/f'public{suffix}', root/f'private{suffix}'
    return ROOT/'results'/'revision_2026_12'/f'{common.EXPERIMENT}{suffix}', \
        Path(roots['roots']['REVPRIV'])/f'{common.EXPERIMENT}{suffix}'


def retry_folders_on_disk(roots, selftest_root=None):
    """Technical-retry folders that exist: ({n}, [names that look like a retry folder but are not canonical])."""
    numbers, unexpected = set(), []
    for folder in attempt_folders(roots, 'first', selftest_root):
        if not folder.parent.is_dir():
            continue
        prefix = folder.name+'_technical_retry_'
        for path in folder.parent.iterdir():
            if path.name.startswith(prefix):
                match = RETRY_LABEL.fullmatch(path.name[len(folder.name)+1:])
                if match:
                    numbers.add(int(match.group(1)))
                else:
                    unexpected.append(path.name)
    return numbers, sorted(unexpected)


def names_host(text):
    """True if the text names this host (platform.node()) as a whole token, in any case."""
    host = platform.node()
    return bool(host) and re.search(r'(?<![A-Za-z0-9-])'+re.escape(host)+r'(?![A-Za-z0-9-])', text or '', re.I) is not None


def reason_problem(reason, what):
    """A reason recorded in public records: given, path-free, at most 500 characters, and without a backslash, an
    e-mail address or the name of this host (no personal or host data in public records)."""
    if not isinstance(reason, str) or not reason.strip():
        return f'Give the {what} (the infrastructure failure, for example a host shutdown).'
    if len(reason) > REASON_MAX_CHARACTERS or not common.path_free(reason):
        return f'The {what} must be path-free and at most {REASON_MAX_CHARACTERS} characters.'
    if '\N{REVERSE SOLIDUS}' in reason or EMAIL.search(reason) or names_host(reason):
        return (f'The {what} goes into public records: it must hold no backslash, e-mail address or host name (an '
                'account or computer name copied from an event message, for example).')
    return None


def sha256_or_none(path):
    path = Path(path)
    return common.sha256_file(path) if path.is_file() else None


def normalised(value):
    """The JSON form a record takes when written (lossless encoding, tuples as lists, integer and float kept)."""
    return json.loads(json.dumps(common.lossless(value), sort_keys=True, allow_nan=False))


def names_stop(reason_code, stops):
    """True if a ledger reason code names one of the stops (the stop itself, or '<stage>:<stop>')."""
    return any(reason_code == stop or str(reason_code or '').endswith(':'+stop) for stop in stops)


def cut_short_by_interruption(reason_code):
    """True if a ledger reason code names the stop of an interruption (a line the launcher wrote for a unit it could not
    finish, remaining_rows): the unit has no outcome of its own."""
    return names_stop(reason_code, INTERRUPTION_STOPS)


def closed_attempt_state(public, private, label):
    """An earlier attempt of a technical retry (Section 1.5 item 2). It must be a started run with summary.json and
    run_record.json whose plan files and ledgers have the SHA-256 values recorded in them, interrupted by an
    infrastructure failure (stop launcher_interrupted or launcher_exception in a launcher's summary, launcher_terminated
    in a close-out summary), never by a stop rule (a worker identity mismatch, Section 1.2; a changed run code or plan
    file, Section 1.4), with no ledger line that records a worker identity mismatch (whose stop the interruption may
    have cut short) or names the stop of a stop rule (a termination while the launcher wrote the ledger lines of the
    units left) and with at least one planned unit that the interruption left without an outcome. Refuses
    (SystemExit, nothing written) otherwise."""
    if not all(path.is_file() for path in (public/'run_metadata.json', public/'plan.json', private/'plan_private.json')):
        raise SystemExit(f'The folders of the E6b attempt {label} hold a run without run_metadata.json, plan.json or '
                         'plan_private.json; nothing was written.')
    if not (public/'summary.json').is_file() or not (public/'run_record.json').is_file():
        raise SystemExit(f'The E6b attempt {label} has no summary.json and run_record.json; close it out first '
                         f'(--close-out --attempt {label} --reason "<text>"). Nothing was written.')
    metadata = json.loads((public/'run_metadata.json').read_text(encoding='utf-8'))
    summary = json.loads((public/'summary.json').read_text(encoding='utf-8'))
    record = json.loads((public/'run_record.json').read_text(encoding='utf-8'))
    hashes = (common.sha256_file(public/'plan.json'), common.sha256_file(private/'plan_private.json'))
    if hashes != (metadata.get('plan_sha256'), metadata.get('plan_private_sha256')) or \
            hashes != (record.get('plan_sha256'), record.get('plan_private_sha256')):
        raise SystemExit(f'The plan files of the E6b attempt {label} differ from its run metadata or run record; nothing '
                         'was written.')
    ledger_path, starts_path = public/'cases.jsonl', public/'attempt_starts.jsonl'
    ledgers = (sha256_or_none(ledger_path), sha256_or_none(starts_path))
    if ledgers != (summary.get('cases_sha256'), summary.get('attempt_starts_sha256')) or \
            ledgers != (record.get('cases_sha256'), record.get('attempt_starts_sha256')):
        raise SystemExit(f'The ledgers of the E6b attempt {label} differ from the SHA-256 in its summary and run record; '
                         'nothing was written.')
    summary_sha256 = common.sha256_file(public/'summary.json')
    closed_summary, closed_record = summary.get('closed_out') is True, record.get('closed_out') is True
    if (closed_summary and not closed_record) or (closed_record and not closed_summary and (
            record.get('summary_written_by') != 'launcher' or record.get('summary_sha256') != summary_sha256)):
        raise SystemExit(f'The summary and run record of the E6b attempt {label} disagree on its close-out; nothing was '
                         'written.')
    if record.get('interrupted') is not True or summary.get('interrupted') is not True:
        raise SystemExit(f'The E6b attempt {label} was not interrupted; there is nothing to retry (Section 1.5 item 2: '
                         'completed, failed and timed-out units are never retried). Nothing was written.')
    stop = (summary.get('stop') or {}).get('reason')
    if stop not in ((STOP_TERMINATED,) if closed_summary else RETRY_STOPS_LAUNCHER) or \
            (record.get('stop') or {}).get('reason') != stop:
        raise SystemExit(f'The E6b attempt {label} ended with stop reason {stop!r}, not with an infrastructure '
                         'interruption: a worker identity mismatch (Section 1.2) or a changed run code or plan file '
                         '(Section 1.4) stops the run and its units not run stay unstarted (CLARIFICATIONS.md E6b item 10); '
                         'a technical retry follows only an interruption unrelated to the units (Section 1.5 item 2). '
                         'Nothing was written.')
    plan = json.loads((public/'plan.json').read_text(encoding='utf-8'))
    rows, _ = read_ledger(ledger_path)
    if any(isinstance(stage, dict) and stage.get('reason_code') == 'identity_check_failed'
           for row in rows for stage in (row.get('stages') or {}).values()):
        raise SystemExit(f'A ledger line of the E6b attempt {label} records a worker identity mismatch, which stops the '
                         'run (Section 1.2), whether or not the interruption let the launcher record that stop; a '
                         'technical retry does not follow a stop rule. Nothing was written.')
    stopped_by_rule = [row.get('unit') for row in rows if any(
        names_stop(code, (STOP_IDENTITY, STOP_INPUTS)) for code in [row.get('reason_code')] + [
            stage.get('reason_code') for stage in (row.get('stages') or {}).values() if isinstance(stage, dict)])]
    if stopped_by_rule:
        raise SystemExit(f'{len(stopped_by_rule)} ledger line(s) of the E6b attempt {label} record the stop of a stop '
                         'rule (a worker identity mismatch, Section 1.2, or a changed run code or plan file, Section '
                         '1.4): the run had stopped before the launcher ended, and its units not run stay unstarted '
                         '(CLARIFICATIONS.md E6b item 10); a technical retry does not follow a stop rule. Nothing was '
                         'written.')
    ledger = {row.get('unit'): row for row in rows}
    cut_short = [unit['unit'] for unit in plan['units']
                 if unit['unit'] not in ledger or cut_short_by_interruption(ledger[unit['unit']].get('reason_code'))]
    if not cut_short:
        raise SystemExit(f'Every planned unit of the E6b attempt {label} has an outcome of its own in the ledger; the '
                         'interruption left no unit without one, so there is nothing to retry (Section 1.5 item 2: '
                         'completed, failed and timed-out units are never retried). Nothing was written.')
    return {'attempt': label, 'folder': public.name, 'plan_sha256': hashes[0], 'plan_private_sha256': hashes[1],
            'summary_sha256': summary_sha256, 'run_record_sha256': common.sha256_file(public/'run_record.json'),
            'cases_sha256': ledgers[0], 'attempt_starts_sha256': ledgers[1],
            'interrupted': True, 'stop_reason': stop, 'closed_out': closed_record,
            'summary_written_by': 'close-out' if closed_summary else 'launcher',
            'close_out_utc': record.get('close_out_utc'),
            'planned_units': summary.get('planned_units'), 'retained_units': summary.get('retained_units'),
            'final_states': summary.get('final_states'), 'units_left_without_outcome_by_the_interruption': len(cut_short)}


def launcher_definitions(tree):
    """Module-level functions, classes and assignments of a launcher source, by name."""
    table = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            table[node.name] = node
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            table[' = '.join(ast.unparse(target) for target in targets)] = node
    return table


def main_run_path(function):
    """ast.dump of the statements of main() from its run_code assignment to the end (run loop, worker commands, stop
    rules, ledger, summary and run record), without the 'attempt' entries of its dictionaries; None if absent."""
    body = function.body if isinstance(function, ast.FunctionDef) else []
    start = next((index for index, node in enumerate(body) if isinstance(node, ast.Assign) and any(
        isinstance(target, ast.Name) and target.id == 'run_code' for target in node.targets)), None)
    if start is None:
        return None
    module = ast.Module(body=copy.deepcopy(body[start:]), type_ignores=[])
    for node in ast.walk(module):
        if isinstance(node, ast.Dict):
            kept = [(key, value) for key, value in zip(node.keys, node.values)
                    if not (isinstance(key, ast.Constant) and key.value == 'attempt')]
            node.keys, node.values = [key for key, _ in kept], [value for _, value in kept]
    return ast.dump(module)


def launcher_run_path_differences(first_text, current_text):
    """Section 1.5 item 2: the run path of this launcher against the first attempt's launcher (LAUNCHER_RUN_PATH_RULE).
    Returns the definitions that differ (empty if the run path is identical), the functions changed outside it (main)
    and the definitions this launcher adds."""
    first, current = launcher_definitions(ast.parse(first_text)), launcher_definitions(ast.parse(current_text))
    changed = sorted(name for name, node in first.items()
                     if name != 'main' and (name not in current or ast.dump(node) != ast.dump(current[name])))
    first_main, current_main = first.get('main'), current.get('main')
    run_path = None if first_main is None else main_run_path(first_main)
    if run_path is None or current_main is None or run_path != main_run_path(current_main):
        changed.append('main (from its run_code statement to the end)')
    outside = ['main'] if first_main is not None and current_main is not None and \
        ast.dump(first_main) != ast.dump(current_main) else []
    return {'differing': changed, 'functions_changed_outside_the_run_path': outside,
            'definitions_added': sorted(name for name in current if name not in first)}


def first_attempt_launcher(first_plan, first_preflight):
    """The first attempt's run_e6b.py: this file if byte-identical to the SHA-256 in the first attempt's plan.json, else
    the file at the first attempt's code commit (preflight.json), which must have that SHA-256. Returns (text, where it
    was read) or (None, why it cannot be read)."""
    recorded = (first_plan.get('code_sha256') or {}).get(LAUNCHER_FILE)
    current = (ROOT/LAUNCHER_FILE).read_bytes()
    if common.sha256_bytes(current) == recorded:
        return current.decode('utf-8'), 'this file (byte-identical to the first attempt\'s)'
    commit = first_preflight.get('code_commit')
    if not isinstance(commit, str) or not re.fullmatch(r'[0-9a-f]{40}', commit):
        return None, 'the first attempt\'s preflight.json records no code commit'
    try:
        data = subprocess.run(['git', '-C', str(ROOT), 'show', f'{commit}:{LAUNCHER_FILE}'], capture_output=True,
                              check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None, f'git cannot show {LAUNCHER_FILE} at the first attempt\'s code commit {commit}'
    if common.sha256_bytes(data) != recorded:
        return None, f'{LAUNCHER_FILE} at the first attempt\'s code commit {commit} differs from the SHA-256 in its plan'
    return data.decode('utf-8'), f'code commit {commit} of the first attempt'


def launcher_run_path_record(first_plan, first_preflight):
    """The launcher run-path comparison of a technical retry; refuses (SystemExit, nothing written) if the first
    attempt's launcher cannot be read or its run path differs from this launcher's."""
    text, source = first_attempt_launcher(first_plan, first_preflight)
    if text is None:
        raise SystemExit(f'The first attempt\'s launcher cannot be compared with this one ({source}); a technical retry '
                         'runs the run path of the first attempt\'s launcher (Section 1.5 item 2). Nothing was written.')
    differences = launcher_run_path_differences(text, (ROOT/LAUNCHER_FILE).read_text(encoding='utf-8'))
    if differences['differing']:
        raise SystemExit('The run path of this launcher differs from the first attempt\'s launcher ('
                         + ', '.join(differences['differing'])+'); a technical retry runs identical code and configuration '
                         '(Section 1.5 item 2). Nothing was written.')
    return {'first_attempt_launcher_sha256': (first_plan.get('code_sha256') or {}).get(LAUNCHER_FILE),
            'first_attempt_launcher_read_from': source, 'launcher_run_path_identical_to_first_attempt': True,
            'launcher_functions_changed_outside_the_run_path': differences['functions_changed_outside_the_run_path'],
            'launcher_definitions_added': differences['definitions_added'], 'rule': LAUNCHER_RUN_PATH_RULE}


def technical_retry_state(roots, reason, selftest_root=None, lister=None):
    """Section 1.5 item 2: the number, folders and earlier attempts of the next technical retry. Refuses (SystemExit,
    nothing written) unless the first attempt and every earlier retry hold a run with its summary and run record that
    an infrastructure interruption cut short (closed_attempt_state), the workers would run byte-identical code, the
    run path of this launcher is the first attempt's, and no E6b process may still write an attempt."""
    problem = reason_problem(reason, 'technical-retry reason')
    if problem:
        raise SystemExit(problem+' Nothing was written.')
    earlier, number = [], 0
    while True:
        label = 'first' if number == 0 else f'technical_retry_{number}'
        public, private = attempt_folders(roots, label, selftest_root)
        if not started_run_exists(public, private):
            if number == 0:
                raise SystemExit('There is no first E6b attempt; a technical retry follows an interrupted first attempt. '
                                 'Nothing was written.')
            break
        earlier.append(closed_attempt_state(public, private, label))
        number += 1
    numbers, unexpected = retry_folders_on_disk(roots, selftest_root)
    unexpected += [f'technical_retry_{value}' for value in sorted(numbers) if value > number]
    if unexpected:
        raise SystemExit(f'Unexpected E6b technical-retry folders {unexpected}; nothing was written.')
    label = f'technical_retry_{number}'
    public, private = attempt_folders(roots, label, selftest_root)
    first_public, first_private = attempt_folders(roots, 'first', selftest_root)
    first_plan = json.loads((first_public/'plan.json').read_text(encoding='utf-8'))
    recorded = first_plan.get('code_sha256') or {}
    current = common.code_hashes(ROOT, WORKER_RUN_FILES)
    differing = sorted(relative for relative in WORKER_RUN_FILES if recorded.get(relative) != current[relative])
    if differing:
        raise SystemExit('The code the workers run differs from the SHA-256 in the first attempt\'s plan.json ('
                         + ', '.join(differing)+'); a technical retry runs byte-identical worker code (Section 1.5 item '
                         '2). Nothing was written.')
    first_preflight = json.loads((first_public/'preflight.json').read_text(encoding='utf-8')) \
        if (first_public/'preflight.json').is_file() else {}
    launcher = launcher_run_path_record(first_plan, first_preflight)
    folders = [folder for index in range(number+1)
               for folder in attempt_folders(roots, 'first' if index == 0 else f'technical_retry_{index}', selftest_root)]
    alive = blocking_processes(folders, selftest_root, lister=lister)
    if alive is None or alive:
        raise SystemExit('An E6b launcher or worker may still be running, or a Python process cannot be inspected ('
                         + ('process listing unavailable' if alive is None else json.dumps(alive))
                         + '); nothing was written.')
    return {'number': number, 'attempt': label, 'reason': reason.strip(), 'public': public, 'private': private,
            'earlier_attempts': earlier, 'first_plan': first_plan,
            'first_private_plan': json.loads((first_private/'plan_private.json').read_text(encoding='utf-8')),
            'first_plan_sha256': earlier[0]['plan_sha256'], 'first_plan_private_sha256': earlier[0]['plan_private_sha256'],
            'first_attempt_code_commit': first_preflight.get('code_commit'),
            'worker_code_sha256': {relative: current[relative] for relative in WORKER_RUN_FILES},
            'launcher_run_path': launcher}


def retry_public(retry):
    """The path-free technical-retry record kept in run_metadata.json and run_record.json."""
    return {'number': retry['number'], 'attempt': retry['attempt'], 'reason': retry['reason'],
            'earlier_attempts': retry['earlier_attempts'], 'first_attempt_plan_sha256': retry['first_plan_sha256'],
            'first_attempt_plan_private_sha256': retry['first_plan_private_sha256'],
            'first_attempt_code_commit': retry['first_attempt_code_commit'],
            'worker_code_sha256_equal_to_first_attempt': retry['worker_code_sha256'],
            'code_files_not_run_by_workers': list(NOT_RUN_BY_WORKERS), 'rule': RETRY_RULE}


def compare_plans(first, now_plan):
    """Field by field: the plan built now against the first attempt's plan.json (Section 1.5 item 2). Every field must
    be equal except the code_sha256 entries of the files the workers do not run (NOT_RUN_BY_WORKERS)."""
    first, now_plan = normalised(first), normalised(now_plan)
    fields = {}
    for key in sorted(set(first) | set(now_plan)):
        if key == 'code_sha256':
            continue
        if key not in first:
            fields[key] = 'absent_in_first_attempt'
        elif key not in now_plan:
            fields[key] = 'absent_now'
        else:
            fields[key] = 'equal' if common.canonical_json(first[key]) == common.canonical_json(now_plan[key]) else 'different'
    first_code, now_code = first.get('code_sha256') or {}, now_plan.get('code_sha256') or {}
    code = {relative: {'first_attempt': first_code.get(relative), 'now': now_code.get(relative),
                       'equal': first_code.get(relative) == now_code.get(relative),
                       'run_by_workers': relative not in NOT_RUN_BY_WORKERS}
            for relative in sorted(set(first_code) | set(now_code))}
    if all(entry['equal'] for entry in code.values()):
        fields['code_sha256'] = 'equal'
    elif set(first_code) == set(now_code) and all(entry['equal'] or not entry['run_by_workers'] for entry in code.values()):
        fields['code_sha256'] = 'equal_except_files_not_run_by_workers'
    else:
        fields['code_sha256'] = 'different'
    differing = sorted(key for key, value in fields.items() if value not in ('equal', 'equal_except_files_not_run_by_workers'))
    return {'fields': fields, 'code_sha256': code, 'fields_differing': differing, 'equal': not differing,
            'code_files_not_run_by_workers': list(NOT_RUN_BY_WORKERS)}


def private_plan_identity(private_plan):
    """What two attempts' private plans must share: everything except the fields that name the attempt's own folders
    (unit_dir, public_plan_path), the hash of its own public plan and the code_sha256 entries of files the workers do
    not run."""
    view = {key: value for key, value in private_plan.items()
            if key not in ('public_plan_path', 'public_plan_sha256', 'code_sha256', 'units')}
    view['code_sha256'] = {relative: value for relative, value in (private_plan.get('code_sha256') or {}).items()
                           if relative not in NOT_RUN_BY_WORKERS}
    view['units'] = {name: {key: value for key, value in unit.items() if key != 'unit_dir'}
                     for name, unit in (private_plan.get('units') or {}).items()}
    return normalised(view)


def compare_private_plans(first, now_plan):
    """Field names only (private values hold paths): the private plan built now against the first attempt's."""
    first, now_plan = private_plan_identity(first), private_plan_identity(now_plan)
    fields = {key: ('equal' if common.canonical_json(first.get(key)) == common.canonical_json(now_plan.get(key))
                    else 'different') for key in sorted(set(first) | set(now_plan))}
    units = sorted(name for name in set(first['units']) | set(now_plan['units'])
                   if common.canonical_json(first['units'].get(name)) != common.canonical_json(now_plan['units'].get(name)))
    differing = sorted(key for key, value in fields.items() if value != 'equal')
    return {'fields': fields, 'fields_differing': differing, 'units_differing': units, 'equal': not differing,
            'excluded_fields': ['public_plan_path', 'public_plan_sha256', 'units.*.unit_dir',
                                *[f'code_sha256.{relative}' for relative in NOT_RUN_BY_WORKERS]]}


def build_private_plan(plan_path, plan_sha256, config, config_sha256, code_sha256, interpreters, private_units):
    return {'schema': common.PRIVATE_PLAN_SCHEMA, 'public_plan_path': plan_path, 'public_plan_sha256': plan_sha256,
            'label_value': common.LABEL_VALUE, 'pyradiomics_config': config, 'pyradiomics_config_sha256': config_sha256,
            'code_sha256': code_sha256, 'interpreters': interpreters, 'units': private_units}


# ------------------------------------------------------------------ host processes (close-out and technical retry)

def python_processes():
    """[{pid, parent, command}] of every Python process on the host (Windows API: process snapshot and
    ProcessCommandLineInformation), as run_e5.python_processes; None if the listing is unavailable."""
    if sys.platform != 'win32':
        return None
    try:
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        ntdll = ctypes.WinDLL('ntdll')

        class Entry(ctypes.Structure):
            _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ProcessID', wintypes.DWORD),
                        ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', wintypes.DWORD),
                        ('cntThreads', wintypes.DWORD), ('th32ParentProcessID', wintypes.DWORD),
                        ('pcPriClassBase', ctypes.c_long), ('dwFlags', wintypes.DWORD),
                        ('szExeFile', ctypes.c_wchar*260)]

        class UnicodeString(ctypes.Structure):
            _fields_ = [('Length', wintypes.USHORT), ('MaximumLength', wintypes.USHORT), ('Buffer', ctypes.c_void_p)]

        kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
        kernel.Process32FirstW.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
        kernel.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        ntdll.NtQueryInformationProcess.restype = ctypes.c_long
        ntdll.NtQueryInformationProcess.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.ULONG,
                                                    ctypes.POINTER(wintypes.ULONG))
        snapshot = kernel.CreateToolhelp32Snapshot(0x2, 0)
        if not snapshot or snapshot == wintypes.HANDLE(-1).value:
            return None
        entries = []
        try:
            entry = Entry()
            entry.dwSize = ctypes.sizeof(Entry)
            found = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
            while found:
                entries.append((entry.th32ProcessID, entry.th32ParentProcessID, entry.szExeFile))
                found = kernel.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            kernel.CloseHandle(snapshot)
        processes = []
        for pid, parent, name in entries:
            if not name.lower().startswith('python'):
                continue
            command = None
            handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if handle:
                try:
                    size = wintypes.ULONG(0)
                    ntdll.NtQueryInformationProcess(handle, 60, None, 0, ctypes.byref(size))
                    if size.value:
                        buffer = ctypes.create_string_buffer(size.value)
                        if ntdll.NtQueryInformationProcess(handle, 60, buffer, size, ctypes.byref(size)) == 0:
                            text = UnicodeString.from_buffer(buffer)
                            command = ctypes.wstring_at(text.Buffer, text.Length//2) if text.Buffer else ''
                finally:
                    kernel.CloseHandle(handle)
            processes.append({'pid': int(pid), 'parent': int(parent), 'command': command})
        return processes
    except (OSError, AttributeError, ValueError):
        return None


def settled_python_processes(rounds=3):
    """python_processes(), listed again while a process cannot be inspected: a process that ended between the snapshot
    and the query is gone from the next snapshot; one that stays unreadable in every round stays unreadable."""
    listing = python_processes()
    for _ in range(rounds-1):
        if listing is None or all(item['command'] is not None for item in listing):
            break
        time.sleep(0.25)
        known = {(item['pid'], item['parent']): item['command'] for item in listing if item['command'] is not None}
        again = python_processes()
        if again is None:
            return None
        listing = [dict(item, command=known.get((item['pid'], item['parent']))) if item['command'] is None else item
                   for item in again]
    return listing


def script_name(command):
    """The name of the first .py file on a command line (path-free), or 'python'."""
    for token in re.findall(r'"[^"]*"|\S+', command or ''):
        token = token.strip('"')
        if token.lower().endswith('.py'):
            return PureWindowsPath(token).name
    return 'python'


def own_process_tree(processes, own_pid=None):
    """This process, its descendants and the interpreter redirectors it was started through (ancestors with the same
    command line, as a virtual-environment python.exe starts the base interpreter)."""
    own = os.getpid() if own_pid is None else own_pid
    by_pid = {item['pid']: item for item in processes}
    children = {}
    for item in processes:
        children.setdefault(item['parent'], []).append(item['pid'])
    excluded, stack = set(), [own]
    while stack:
        pid = stack.pop()
        if pid not in excluded:
            excluded.add(pid)
            stack += children.get(pid, [])
    command, parent, seen = (by_pid.get(own) or {}).get('command'), (by_pid.get(own) or {}).get('parent'), set()
    while command is not None and parent in by_pid and parent not in seen and by_pid[parent]['command'] == command:
        seen.add(parent)
        excluded.add(parent)
        parent = by_pid[parent]['parent']
    return excluded


def names_folder(command, folder):
    """True if the command line names the folder or a path inside it (case-insensitive, either separator)."""
    text = command.lower().replace(os.sep, '/')
    name = Path(folder).as_posix().lower().rstrip('/')
    return re.search(re.escape(name)+r'(?=$|[/"\s])', text) is not None


def launcher_selftest_root(command):
    """The self-test root given on an E6b launcher command line: (True, value) if the option is present in any spelling
    argparse accepts (value None if it cannot be read), else (False, None) for a study launcher."""
    tokens = [token.strip('"') for token in re.findall(r'"[^"]*"|\S+', command or '')]
    for index, token in enumerate(tokens):
        match = SELFTEST_ROOT_OPTION.fullmatch(token)
        if match:
            value = match.group(1) if match.group(1) is not None else (tokens[index+1] if index+1 < len(tokens) else None)
            return True, value
    return False, None


def launcher_may_write(command, selftest_root):
    """Whether an E6b launcher with this command line may write the attempts of a study (selftest_root None) or of the
    self-test root: every study launcher may write the study folders, a self-test launcher only its own root."""
    is_selftest, value = launcher_selftest_root(command)
    if selftest_root is None:
        return not is_selftest
    if not is_selftest:
        return False
    if not value or not Path(value).is_absolute():
        return True
    return inside(value, selftest_root) or inside(selftest_root, value)


def blocking_processes(folders, selftest_root, lister=None, own_pid=None):
    """Processes that may still write the given attempt folders (close-out and technical retry): an E6b launcher that
    may write them (launcher_may_write), an E6b worker or any other process whose command line names one of them, and
    any Python process whose command line cannot be read (stricter reading). This process tree is excluded. None if
    the process listing is unavailable."""
    processes = (settled_python_processes if lister is None else lister)()
    if processes is None:
        return None
    excluded = own_process_tree(processes, own_pid)
    blocking = []
    for item in processes:
        if item['pid'] in excluded:
            continue
        command = item['command']
        if command is None:
            blocking.append({'pid': item['pid'], 'script': 'command line not readable'})
            continue
        text = command.lower()
        launcher = LAUNCHER_MARKER in text and launcher_may_write(command, selftest_root)
        if launcher or any(names_folder(command, folder) for folder in folders):
            blocking.append({'pid': item['pid'], 'script': script_name(command)})
    return blocking


# ------------------------------------------------------------------ close-out (Sections 0.4 and 4)

def read_ledger(path):
    """The JSON lines of a ledger as the launcher left it; a last line cut short by the termination is not used and is
    counted. A damaged line other than the last refuses the close-out."""
    path = Path(path)
    if not path.is_file():
        return [], 0
    lines = path.read_text(encoding='utf-8').splitlines()
    rows, damaged = [], 0
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            if index != len(lines)-1:
                raise SystemExit(f'{path.name}: a line other than the last does not parse; nothing was written.')
            damaged += 1
    return rows, damaged


def ledger_fingerprint(*paths):
    """SHA-256, size and modification time of the ledgers, to show that the close-out changed neither."""
    return {Path(path).name: (sha256_or_none(path), Path(path).stat().st_size if Path(path).is_file() else None,
                              Path(path).stat().st_mtime_ns if Path(path).is_file() else None) for path in paths}


def git_head():
    try:
        return {'code_commit_at_close_out': git('rev-parse', 'HEAD'),
                'e6b_code_committed_at_close_out': git('status', '--porcelain', '--', *common.COMMITTED_FILES) == ''}
    except (OSError, subprocess.CalledProcessError):
        return {'code_commit_at_close_out': None, 'e6b_code_committed_at_close_out': None}


def execution_record_from_folders(private_dir, private_plan, closed_utc, reason, label):
    """The private execution record of a closed-out attempt, rebuilt from its unit folders (the launcher's in-memory
    record was lost with it): stage start records (worker pid and start time), worker records and logs present, and
    the working directories left in run_cwd."""
    units = []
    for name, unit in private_plan['units'].items():
        directory = Path(unit['unit_dir'])
        if not directory.is_dir():
            continue
        stages = {}
        for stage in unit['stages']:
            started_path, record_path = directory/f'{stage}.started.json', directory/STAGE_RECORDS[stage]
            log_path = directory/f'{stage}.log'
            try:
                started = json.loads(started_path.read_text(encoding='utf-8')) if started_path.is_file() else None
            except ValueError:
                started = 'unreadable'
            stages[stage] = {'started': started, 'log': str(log_path) if log_path.is_file() else None,
                             'record_file_present': record_path.is_file(), 'record': str(record_path),
                             'record_file_sha256': sha256_or_none(record_path)}
        units.append({'unit': name, 'folder': str(directory), 'stages': stages,
                      'files': sorted(path.name for path in directory.iterdir())})
    cwd_base = private_dir/'run_cwd'
    left = {entry.name: sorted(path.relative_to(entry).as_posix() for path in entry.rglob('*')) if entry.is_dir() else
            'file' for entry in sorted(cwd_base.iterdir())} if cwd_base.is_dir() else {}
    return {'schema': 'radaccord-revision-execution-private-1', 'experiment': common.EXPERIMENT, 'attempt': label,
            'units': units, 'working_directories': str(cwd_base), 'working_directories_left': left,
            'interpreters': private_plan.get('interpreters'), 'closed_out': True, 'close_out_utc': closed_utc,
            'close_out_reason': reason, 'private_folder': str(private_dir),
            'rebuilt_from': 'the unit folders and run_cwd after the launcher was terminated'}


def write_complete(path, value, public):
    """common.write_json into a temporary sibling, then renamed into place: the file appears complete or not at all and
    never replaces an existing file (on Windows a rename refuses an existing name)."""
    path = Path(path)
    temporary = path.with_name(path.name+TEMPORARY_SUFFIX)
    sha256 = common.write_json(temporary, value, public)
    os.rename(temporary, path)
    return sha256


def retained_name(path, stamp):
    """The name an incomplete file is kept under: <name>_incomplete_retained_<UTC time><suffix>."""
    path = Path(path)
    return f'{path.stem}_incomplete_retained_{stamp}{path.suffix}'


def json_object_or_none(path):
    """The JSON object in a file, or None if the file is missing, unreadable, cut short or not an object."""
    try:
        value = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def launcher_summary_kept(summary, label, fingerprint, counts, complete_ledger):
    """True if summary.json is one that the launcher wrote before it was terminated and that the close-out keeps
    unchanged: a launcher summary of this attempt (not a close-out summary), every planned unit in an undamaged ledger,
    and its ledger SHA-256 values and final states equal to those of the ledgers now."""
    return summary is not None and 'closed_out' not in summary and complete_ledger \
        and summary.get('schema') == 'radaccord-revision-e6b-summary-1' and summary.get('experiment') == common.EXPERIMENT \
        and summary.get('attempt', 'first') == label and isinstance(summary.get('interrupted'), bool) \
        and (summary.get('cases_sha256'), summary.get('attempt_starts_sha256')) == \
        (fingerprint['cases.jsonl'][0], fingerprint['attempt_starts.jsonl'][0]) and summary.get('final_states') == counts


def close_out(roots, label, reason, selftest_root=None, lister=None):
    """The records of a launcher end for an attempt whose launcher ended without writing its run record, from its ledgers
    alone; no unit runs and no ledger changes. A complete summary that the launcher wrote before it was terminated is
    kept unchanged (launcher_summary_kept) and only the run record, and the private execution record if missing or
    unreadable, are written; an incomplete summary or private execution record, or a temporary file of a close-out, is
    renamed (retained) and the close-out is made from the ledgers. Every check and record is made before the first
    write and nothing is raised after it on purpose; each file is written to a temporary sibling and renamed into place,
    run_record.json last, so that its presence marks a complete close-out. Refuses (SystemExit, nothing written) as the
    module docstring lists."""
    label = attempt_label(label)
    problem = reason_problem(reason, 'close-out reason')
    if problem:
        raise SystemExit(problem+' Nothing was written.')
    reason = reason.strip()
    public, private = attempt_folders(roots, label, selftest_root)
    if not all(path.is_file() for path in (public/'run_metadata.json', public/'plan.json', private/'plan_private.json')):
        raise SystemExit(f'There is no E6b attempt {label} to close out here (no run_metadata.json or plan.json, or no '
                         'private plan): no unit of it was started. Nothing was written.')
    if (public/'run_record.json').exists():
        raise SystemExit(f'The E6b attempt {label} already has its run record (run_record.json); there is nothing to close '
                         'out. Nothing was written.')
    alive = blocking_processes([public, private], selftest_root, lister=lister)
    if alive is None:
        raise SystemExit('The process listing is unavailable, so a running E6b launcher or worker cannot be excluded; '
                         'nothing was written.')
    if alive:
        raise SystemExit('An E6b launcher or worker of this attempt may still be running, or a Python process cannot be '
                         f'inspected ({json.dumps(alive)}); the close-out runs only after they have ended. Nothing was '
                         'written.')
    metadata = json.loads((public/'run_metadata.json').read_text(encoding='utf-8'))
    plan_bytes, private_bytes = (public/'plan.json').read_bytes(), (private/'plan_private.json').read_bytes()
    if (common.sha256_bytes(plan_bytes), common.sha256_bytes(private_bytes)) != \
            (metadata.get('plan_sha256'), metadata.get('plan_private_sha256')):
        raise SystemExit('plan.json or plan_private.json differs from the SHA-256 recorded in run_metadata.json before '
                         'the first worker; nothing was written.')
    plan, private_plan = json.loads(plan_bytes.decode('utf-8')), json.loads(private_bytes.decode('utf-8'))
    ledger_path, starts_path = public/'cases.jsonl', public/'attempt_starts.jsonl'
    before = ledger_fingerprint(ledger_path, starts_path)
    rows, damaged_rows = read_ledger(ledger_path)
    starts, damaged_starts = read_ledger(starts_path)
    units = plan['units']
    planned = {unit['unit'] for unit in units}
    ledger = {row.get('unit'): row for row in rows}
    attempted = [row.get('unit') for row in starts]
    if len(ledger) != len(rows) or len(set(attempted)) != len(attempted) or not set(ledger) | set(attempted) <= planned:
        raise SystemExit('A ledger names a unit outside the plan, or a unit twice; nothing was written.')
    states = common.derive_final_states(units, set(attempted), ledger)
    closed, stamp = now(), utc_stamp()
    counts = {state: sum(value[0] == state for value in states.values()) for state in common.STATES}
    # What an earlier end left behind: a complete launcher summary is kept; an incomplete summary or private execution
    # record (the launcher's or an interrupted close-out's) and close-out temporary files are retained under other names.
    summary_path, execution_path = public/'summary.json', private/'execution_private.json'
    existing = json_object_or_none(summary_path) if summary_path.exists() else None
    keep_summary = launcher_summary_kept(existing, label, before, counts,
                                         len(ledger) == len(units) and not damaged_rows and not damaged_starts)
    keep_execution = keep_summary and json_object_or_none(execution_path) is not None
    retain = [path for path, kept in ((summary_path, keep_summary), (execution_path, keep_execution))
              if path.exists() and not kept]
    retain += sorted(path for folder in (public, private) for path in folder.glob('*'+TEMPORARY_SUFFIX))
    retained = {name: {path.name: retained_name(path, stamp) for path in retain if path.parent == folder}
                for name, folder in (('public', public), ('private', private))}
    statement = (CLOSE_OUT_STATEMENT_LAUNCHER_SUMMARY if keep_summary else CLOSE_OUT_STATEMENT) + \
        (RETAINED_STATEMENT if retain else '')
    windows = [stage for row in rows for stage in row['stages'].values() if 'power_before' in stage]
    stray_total = sum(window.get('stray_files_in_working_directory', 0) for window in windows)
    without_line = [unit for unit in units if unit['unit'] not in ledger]
    in_flight = [unit['unit'] for unit in without_line if unit['unit'] in set(attempted)]
    stopped = {'reason': STOP_TERMINATED, 'unit': in_flight[-1] if in_flight else None, 'stage': None, 'changed': [],
               'exception_type': None}

    def by(predicate):
        return {state: sum(states[unit['unit']][0] == state for unit in units if predicate(unit)) for state in common.STATES}
    run_code = {relative: (plan.get('code_sha256') or {}).get(relative) for relative in common.RUN_CODE_FILES}
    code_now = common.code_hashes(ROOT, sorted(set(common.RUN_CODE_FILES) | set(common.ANALYSIS_CODE_FILES)))
    if keep_summary:
        summary = existing
        outcome = {key: summary.get(key) for key in ('final_states', 'started_utc', 'finished_utc', 'interrupted', 'stop',
                                                     'code_and_plan_unchanged_during_run',
                                                     'stray_files_in_working_directories')}
    else:
        summary = {'schema': 'radaccord-revision-e6b-summary-1', 'experiment': common.EXPERIMENT, 'label': common.LABEL,
                   'reporting_label': common.REPORTING_LABEL, 'mode': plan['mode'], 'attempt': label,
                   'planned_units': len(units), 'retained_units': len(rows), 'ledger_units_unique': len(ledger) == len(rows),
                   'final_states': counts,
                   'final_states_by_kind': {kind: by(lambda unit, kind=kind: unit['kind'] == kind)
                                            for kind in ('export', 'source_extraction')},
                   'final_states_by_case_and_version': {
                       f"{case}|{version}": by(lambda unit, case=case, version=version: unit['case'] == case
                                               and unit['mirp_version'] == version)
                       for case in common.case_ids() for version, _ in common.VERSIONS},
                   'subprocesses_run': len(windows),
                   'subprocesses_with_ac_line_not_online': sum(
                       any(window[key].get('ac_line') != 'online' for key in ('power_before', 'power_after'))
                       for window in windows),
                   'stray_files_in_working_directories': stray_total,
                   'cases_sha256': before['cases.jsonl'][0], 'attempt_starts_sha256': before['attempt_starts.jsonl'][0],
                   'started_utc': metadata.get('started_utc'), 'finished_utc': None, 'interrupted': True, 'stop': stopped,
                   'code_and_plan_unchanged_during_run': None, 'run_inputs_changed_after_last_stage': None,
                   'closed_out': True, 'close_out_utc': closed, 'close_out_reason': reason,
                   'close_out_statement': statement, 'final_states_rule': FINAL_STATES_RULE,
                   'incomplete_files_retained': retained,
                   'final_states_by_unit': {
                       unit['unit']: {'final_state': states[unit['unit']][0], 'reason_code': states[unit['unit']][1],
                                      'recorded_by': 'ledger' if unit['unit'] in ledger else
                                      'attempt_start_without_ledger_line' if unit['unit'] in set(attempted) else
                                      'never_started'} for unit in units},
                   'units_without_ledger_line': [{'unit': unit['unit'], 'unit_index': unit['unit_index'],
                                                  'final_state': states[unit['unit']][0],
                                                  'reason_code': states[unit['unit']][1]} for unit in without_line],
                   'last_attempt_start_utc': max((row.get('attempt_started_utc') or '' for row in starts), default=None)
                   or None,
                   'last_stage_finished_utc': max((window.get('finished_utc') or '' for window in windows), default=None)
                   or None,
                   'damaged_last_ledger_lines': {'cases.jsonl': damaged_rows, 'attempt_starts.jsonl': damaged_starts},
                   'code_and_plan_check': 'the launcher checked the run code and plan files before every stage and each '
                                          'worker checked the run code before it ran (no stop is recorded); the check '
                                          'after the last stage did not run because the launcher was terminated'}
        outcome = {'final_states': counts, 'started_utc': metadata.get('started_utc'), 'finished_utc': None,
                   'interrupted': True, 'stop': stopped, 'code_and_plan_unchanged_during_run': None,
                   'stray_files_in_working_directories': stray_total}
    preflight_record = json.loads((public/'preflight.json').read_text(encoding='utf-8')) \
        if (public/'preflight.json').is_file() else {}
    run_record = {
        'schema': 'radaccord-revision-run-record-1', 'protocol_id': preflight_record.get('protocol_id', common.PROTOCOL_ID),
        'experiment': common.EXPERIMENT, 'label': common.LABEL, 'reporting_label': common.REPORTING_LABEL,
        'protocol_section': common.PROTOCOL_SECTION, 'mode': plan['mode'],
        'revision_freeze_sha256': preflight_record.get('revision_freeze_sha256'),
        'code_commit': preflight_record.get('code_commit'), 'code_files_sha256': preflight_record.get('code_files_sha256'),
        'experiment_files': preflight_record.get('experiment_files'),
        'deviations_md_sha256_at_start': (preflight_record.get('protocol_files_sha256_now') or {}).get(
            'protocol/revision_2026-12/DEVIATIONS.md'),
        'preflight_passed': preflight_record.get('passed'), 'e6a_0_gate': e6a_gate(), 'e6a_0_gate_read_at': 'close-out',
        'inputs': {'sources_sha256': common.sha256_bytes(common.canonical_json(plan['sources']).encode('utf-8')),
                   'n_sources': len(plan['sources']),
                   'recorded_by': 'close-out: the source identifiers and image and mask SHA-256 values of plan.json, '
                                  'bound by run_metadata.json; the launcher was terminated before writing its inputs '
                                  'record'},
        'attempt': label, **{key: metadata[key] for key in ('technical_retry', 'technical_retry_reason',
                                                            'first_attempt_plan_sha256', 'plan_comparison')
                             if key in metadata},
        'started': True, 'plan_sha256': metadata['plan_sha256'], 'plan_private_sha256': metadata['plan_private_sha256'],
        'code_sha256': plan.get('code_sha256'), 'environments': preflight_record.get('environments'),
        'timeout_seconds_per_subprocess': metadata.get('timeout_seconds_per_subprocess'),
        'concurrency': 'serial; one fresh subprocess per stage', **outcome,
        'cases_sha256': before['cases.jsonl'][0], 'attempt_starts_sha256': before['attempt_starts.jsonl'][0],
        'closed_out': True, 'close_out_utc': closed, 'close_out_reason': reason, 'close_out_statement': statement,
        'summary_written_by': 'launcher' if keep_summary else 'close-out',
        'execution_record_written_by': 'launcher' if keep_execution else 'close-out',
        'incomplete_files_retained': retained,
        **git_head(), 'code_sha256_at_close_out': code_now,
        'run_code_files_differing_from_plan_at_close_out': common.changed_files(ROOT, run_code)}
    for name, value in (('summary.json', summary), ('run_record.json', run_record)):
        if not common.path_free(json.dumps(common.lossless(value), sort_keys=True)):
            raise SystemExit(f'The close-out {name} would contain an absolute path; nothing was written.')
    # Everything is checked and built before the first write, so that a refusal leaves the attempt as it was.
    execution = None if keep_execution else execution_record_from_folders(private, private_plan, closed, reason, label)
    public_free = public_text_files_path_free(public)
    summary_sha256 = common.sha256_file(summary_path) if keep_summary else None
    if ledger_fingerprint(ledger_path, starts_path) != before:
        raise SystemExit('A ledger changed while the close-out read it; nothing was written.')
    # The first write. Nothing below raises on purpose: an end cut short here (a failed write, a second shutdown) leaves
    # an attempt without run_record.json, which a later close-out completes.
    for path in retain:
        os.rename(path, path.with_name(retained[('public' if path.parent == public else 'private')][path.name]))
    if execution is not None:
        write_complete(execution_path, execution, public=False)
    if not keep_summary:
        summary_sha256 = write_complete(summary_path, summary, public=True)
    try:
        unchanged = ledger_fingerprint(ledger_path, starts_path) == before
    except OSError:
        unchanged = None
    run_record.update(summary_sha256=summary_sha256, ledgers_unchanged_by_close_out=unchanged,
                      public_outputs_path_free=public_free)
    write_complete(public/'run_record.json', run_record, public=True)
    return summary, run_record


def public_text_files_path_free(folder):
    """No absolute path in any text file of a public folder (figures, which the analysis may have written, skipped)."""
    return all(common.path_free(path.read_bytes().decode('utf-8', errors='replace')) for path in Path(folder).rglob('*')
               if path.is_file() and path.suffix.lower() not in ('.png', '.tif', '.pdf'))


# ------------------------------------------------------------------ launcher

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--selftest-sources', type=Path)
    parser.add_argument('--selftest-root', type=Path)
    parser.add_argument('--selftest-timeout', type=float)
    parser.add_argument('--close-out', action='store_true',
                        help='write the records of a launcher end (summary.json, run_record.json) for an attempt whose '
                             'launcher ended without its run record, from its ledgers alone; no unit runs and no ledger '
                             'changes')
    parser.add_argument('--attempt', help='with --close-out: first (default) or technical_retry_<n>')
    parser.add_argument('--reason', help='with --close-out: why the launcher ended (path-free, at most 500 characters, '
                                         'no backslash, e-mail address or host name)')
    parser.add_argument('--technical-retry', metavar='REASON',
                        help='run the complete plan again in new folders after an interruption that is an '
                             'infrastructure failure unrelated to the units (Section 1.5 item 2); REASON names it')
    args = parser.parse_args()
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    revpriv = Path(roots['roots']['REVPRIV'])
    if args.close_out and args.technical_retry is not None:
        raise SystemExit('Use either --close-out or --technical-retry.')
    if not args.close_out and (args.attempt is not None or args.reason is not None):
        raise SystemExit('--attempt and --reason apply only to --close-out.')
    if args.close_out:
        if args.selftest_sources is not None or args.selftest_timeout is not None:
            raise SystemExit('--close-out reads the records of an attempt; it takes no self-test sources or timeout.')
        selftest_root = None
        if args.selftest_root is not None:
            selftest_base = revpriv/'selftest'
            if not inside(args.selftest_root, selftest_base) or \
                    Path(args.selftest_root).resolve() == selftest_base.resolve():
                raise SystemExit('The self-test root must be a folder inside REVPRIV/selftest/.')
            selftest_root = Path(args.selftest_root).resolve()
        label = attempt_label(args.attempt or 'first')
        if any(inside(base, tree) for base in attempt_folders(roots, label, selftest_root) for tree in frozen_trees(roots)):
            raise SystemExit('Outputs must lie outside the frozen trees.')
        summary, run_record = close_out(roots, label, args.reason, selftest_root)
        print(json.dumps({'attempt': label, 'closed_out': True, 'final_states': summary['final_states'],
                          'retained_units': summary['retained_units'], 'stop': summary['stop'],
                          'ledgers_unchanged_by_close_out': run_record['ledgers_unchanged_by_close_out']}, indent=1))
        return
    selftest = args.selftest_sources is not None or args.selftest_root is not None
    if selftest:
        if args.selftest_sources is None or args.selftest_root is None:
            raise SystemExit('A self-test needs both --selftest-sources and --selftest-root.')
        selftest_base = revpriv/'selftest'
        if not inside(args.selftest_root, selftest_base) or Path(args.selftest_root).resolve() == selftest_base.resolve():
            raise SystemExit('The self-test root must be a new folder inside REVPRIV/selftest/.')
        public_base = Path(args.selftest_root).resolve()/'public'
        private_base = Path(args.selftest_root).resolve()/'private'
        timeout = common.TIMEOUT_SECONDS if args.selftest_timeout is None else args.selftest_timeout
    else:
        if args.selftest_timeout is not None:
            raise SystemExit('The timeout is fixed at 300 s per subprocess outside the self-test.')
        public_base = ROOT/'results'/'revision_2026_12'/common.EXPERIMENT
        private_base = revpriv/common.EXPERIMENT
        timeout = common.TIMEOUT_SECONDS
    if not 0 < timeout <= common.TIMEOUT_SECONDS:
        raise SystemExit('The timeout must be positive and at most 300 s.')
    retry = None
    if args.technical_retry is not None:
        # Section 1.5 item 2: every refusal here comes before anything is written.
        retry = technical_retry_state(roots, args.technical_retry, Path(args.selftest_root).resolve() if selftest else None)
        public_base, private_base = retry['public'], retry['private']
        print(json.dumps({'technical_retry': retry['number'], 'attempt': retry['attempt'],
                          'earlier_attempts': [{key: entry[key] for key in ('attempt', 'stop_reason', 'closed_out',
                                                                           'final_states')}
                                               for entry in retry['earlier_attempts']]}, indent=1), flush=True)
    if any(inside(base, tree) for base in (public_base, private_base) for tree in frozen_trees(roots)) or \
            inside(private_base, ROOT):
        raise SystemExit('Outputs must lie outside the frozen trees; private outputs outside the repository.')
    if started_run_exists(public_base, private_base):
        if retry is not None:
            raise SystemExit('The folders of the next E6b technical retry already hold a run; nothing was written.')
        raise SystemExit('E6b output folders already exist and hold a run; E6b is never re-run over a first attempt.')

    # Section 1.4: the E6b code, preflight.py and revision_harness.py must be committed (tracked, unmodified).
    passed, public_preflight, private_preflight = preflight(
        args.roots, common.EXPERIMENT, list(common.ENVIRONMENTS),
        required_files=[ROOT/relative for relative in common.COMMITTED_FILES])
    print(json.dumps({'preflight_passed': passed, 'checks': public_preflight['checks'], 'selftest': selftest}, indent=1),
          flush=True)
    base_record = {'schema': 'radaccord-revision-run-record-1', 'protocol_id': public_preflight['protocol_id'],
                   'experiment': common.EXPERIMENT, 'label': common.LABEL, 'reporting_label': common.REPORTING_LABEL,
                   'protocol_section': common.PROTOCOL_SECTION, 'mode': 'selftest' if selftest else 'study',
                   'revision_freeze_sha256': public_preflight['revision_freeze_sha256'],
                   'code_commit': public_preflight['code_commit'], 'code_files_sha256': public_preflight['code_files_sha256'],
                   'experiment_files': public_preflight['experiment_files'],
                   'deviations_md_sha256_at_start': public_preflight['protocol_files_sha256_now'][
                       'protocol/revision_2026-12/DEVIATIONS.md'], 'preflight_passed': passed,
                   'attempt': 'first' if retry is None else retry['attempt']}
    if retry is not None:
        base_record.update(technical_retry=retry_public(retry), technical_retry_reason=retry['reason'],
                           first_attempt_plan_sha256=retry['first_plan_sha256'])

    def not_started(reason, **extra):
        """A launch refused before its first unit: recorded under not_started/<UTC>/, which blocks no later launch."""
        folder = utc_stamp()
        common.write_json(public_base/NOT_STARTED/folder/'preflight.json', public_preflight, public=True)
        common.write_json(private_base/NOT_STARTED/folder/'preflight_private.json', private_preflight, public=False)
        common.write_json(public_base/NOT_STARTED/folder/'run_record.json',
                          {**base_record, 'started': False, 'not_started_reason': reason, **extra}, public=True)
        raise SystemExit(f'E6b was not started ({reason}); the refusal is recorded under {NOT_STARTED}/{folder}/.')

    if not passed and not selftest:
        not_started('preflight_failed')
    gate = e6a_gate()
    base_record['e6a_0_gate'] = gate
    if not gate['passed'] and not selftest:
        not_started('E6a-0 has not passed (Section 4)')
    try:
        if selftest:
            sources, paths, config, inputs_record = selftest_sources(args.selftest_sources, revpriv/'selftest')
        else:
            sources, paths, config, inputs_record = heart_sources(roots)
    except SystemExit as error:
        not_started(str(error))
    base_record['inputs'] = inputs_record
    if any(inside(paths[source['id']][key], public_base) or inside(paths[source['id']][key], private_base)
           for source in sources for key in ('image', 'mask')):
        not_started('source files lie inside the output folders')
    mismatches = verify_source_files(sources, paths)
    if mismatches:
        not_started('source SHA-256 mismatch', mismatching_files=mismatches)

    code_sha256 = common.code_hashes(ROOT, sorted(set(common.RUN_CODE_FILES) | set(common.ANALYSIS_CODE_FILES)))
    moved = sorted(relative for relative, value in code_sha256.items()
                   if public_preflight['code_files_sha256'].get(relative, value) != value)
    if moved:
        not_started('a code file changed between preflight and the plan', changed_files=moved)

    # The plan and the private plan are built in memory first: a technical retry compares them with the first attempt
    # before anything is written to its folders.
    config_sha256 = evidence_config_digest(config)
    units = common.planned_units([source['id'] for source in sources])
    source_by_id = {source['id']: source for source in sources}
    plan = {'schema': common.PLAN_SCHEMA, 'protocol_id': common.PROTOCOL_ID, 'experiment': common.EXPERIMENT,
            'protocol_section': common.PROTOCOL_SECTION, 'label': common.LABEL,
            'reporting_label': common.REPORTING_LABEL, 'mode': 'selftest' if selftest else 'study',
            'sources': sources, 'obliquity_cases': common.obliquity_cases(),
            'rotation': 'R = _rotation(x, y, z) = Rz Ry Rx of scripts/reproduce_mirp_nifti_regression.py; '
                        'A_theta[:3, :3] = R A[:3, :3]; A_theta[:3, 3] = A[:3, 3]; arrays unchanged; written with '
                        'the frozen _write_input (NiBabel; sform = qform = A_theta, codes 1, mm)',
            'mirp_versions': [{'mirp_version': version, 'environment': environment} for version, environment in common.VERSIONS],
            'export_calls': 'import_image(image=constructed, image_modality="mr")[0] -> read_image(to_numpy=False) -> '
                            '.write(directory, file_name="exported", file_format="nifti")',
            'verdict': {'function': 'radaccord.operators.verify_operation (RadAccord 1.3.0rc1, imported from this '
                                    'repository)',
                        'identity_spec_of_frozen_script': {**common.identity_spec((0, 0, 0)),
                                                           'candidate_shape': 'shape of the source arrays'},
                        'candidate': 'exported image array and affine (NiBabel), independent mask array',
                        'source': 'source arrays with the declared affine A_theta',
                        'exception': 'an exception raised by verify_operation is recorded as status "raised"; the '
                                     'export stage still completes'},
            'mask_mapping': {'environment': common.PYRADIOMICS_ENVIRONMENT,
                             'method': 'sitk.Resample(independent mask, exported image, identity transform, '
                                       'sitkNearestNeighbor, default 0, mask pixel type)'},
            'pyradiomics': {'environment': common.PYRADIOMICS_ENVIRONMENT, 'workflow': common.PYRADIOMICS_WORKFLOW,
                            'config': config, 'config_sha256': config_sha256, 'label': common.LABEL_VALUE,
                            'expected_feature_count': common.EXPECTED_PYRADIOMICS_FEATURES},
            'frozen_script_sha256': common.FROZEN_SCRIPT_SHA256, 'operator_checker_sha256': common.OPERATORS_SHA256,
            'stored_regression_records_sha256': common.STORED_REGRESSION_RECORD_SHA256,
            'code_sha256': code_sha256,
            'stop_rules': 'The run stops, keeping every unit not yet run as unstarted with the stop reason, if a worker '
                          'reports an identity mismatch (Section 1.2) or if a file of run_code_files or a plan file '
                          'differs from its SHA-256 before a stage.',
            'run_code_files': list(common.RUN_CODE_FILES),
            'timeout_seconds_per_subprocess': timeout, 'native_threads': 1, 'concurrency': 'serial', 'retry': 'none',
            'working_directory': 'a new, empty folder per subprocess',
            'threshold_iqr_fraction': common.THRESHOLD_IQR_FRACTION,
            'counts': {'units': len(units), 'exports': sum(unit['kind'] == 'export' for unit in units),
                       'source_extractions': sum(unit['kind'] == 'source_extraction' for unit in units),
                       'subprocesses_if_all_complete': sum(len(unit['stages']) for unit in units)},
            'units': units}
    interpreters = {name: str(roots['environments'][name]) for name in common.ENVIRONMENTS}
    private_units = {}
    for unit in units:
        source = source_by_id[unit['source_id']]
        private_units[unit['unit']] = {
            **{key: unit[key] for key in ('unit', 'unit_index', 'kind', 'source_id', 'case', 'rotation_radians',
                                          'mirp_version', 'environment', 'stages')},
            'source_image': paths[unit['source_id']]['image'], 'source_mask': paths[unit['source_id']]['mask'],
            'source_image_sha256': source['image_sha256'], 'source_mask_sha256': source['mask_sha256'],
            'unit_dir': str(private_base/'units'/f"{unit['unit_index']:04d}_{unit['unit']}")}
    comparison = None
    if retry is not None:
        public_comparison = compare_plans(retry['first_plan'], plan)
        private_comparison = compare_private_plans(
            retry['first_private_plan'],
            build_private_plan(None, None, config, config_sha256, code_sha256, interpreters, private_units))
        comparison = {'public_plan': public_comparison, 'private_plan': private_comparison,
                      'identical_inputs_worker_code_and_configuration':
                          public_comparison['equal'] and private_comparison['equal'],
                      'code_files_differing_from_first_attempt': sorted(
                          relative for relative, entry in public_comparison['code_sha256'].items() if not entry['equal']),
                      'launcher_run_path': retry['launcher_run_path'], 'rule': PLAN_COMPARISON_RULE}
        base_record['plan_comparison'] = comparison
        if not comparison['identical_inputs_worker_code_and_configuration']:
            not_started('the plan built now differs from the first attempt (Section 1.5 item 2: identical inputs, worker '
                        'code and configuration)')

    # The run starts here: its records go to the output folders themselves.
    common.write_json(public_base/'preflight.json', public_preflight, public=True)
    common.write_json(private_base/'preflight_private.json', private_preflight, public=False)
    plan_path = public_base/'plan.json'
    plan_sha256 = common.write_json(plan_path, plan, public=True)
    for unit in units:
        unit['folder'] = f"{unit['unit_index']:04d}_{unit['unit']}"
    # The PyRadiomics worker checks the configuration digest again with radaccord.evidence.config_digest.
    private_plan = build_private_plan(str(plan_path.resolve()), plan_sha256, config, config_sha256, code_sha256,
                                      interpreters, private_units)
    private_plan_path = private_base/'plan_private.json'
    private_plan_sha256 = common.write_json(private_plan_path, private_plan, public=False)
    started_utc = now()
    metadata = {'schema': 'radaccord-revision-e6b-run-metadata-1', 'experiment': common.EXPERIMENT,
                'label': common.LABEL, 'mode': plan['mode'], 'plan_sha256': plan_sha256,
                'plan_private_sha256': private_plan_sha256, 'planned_units': len(units),
                'planned_exports': plan['counts']['exports'], 'planned_source_extractions': plan['counts']['source_extractions'],
                'started_utc': started_utc, 'timeout_seconds_per_subprocess': timeout, 'attempt': base_record['attempt']}
    if retry is not None:
        metadata.update(technical_retry=base_record['technical_retry'], technical_retry_reason=retry['reason'],
                        first_attempt_plan_sha256=retry['first_plan_sha256'],
                        first_attempt_plan_private_sha256=retry['first_plan_private_sha256'], plan_comparison=comparison)
    common.write_json(public_base/'run_metadata.json', metadata, public=True)
    print(json.dumps({'plan_sha256': plan_sha256, 'plan_private_sha256': private_plan_sha256,
                      'units': len(units), 'attempt': base_record['attempt']}, indent=1), flush=True)

    run_code = {relative: code_sha256[relative] for relative in common.RUN_CODE_FILES}

    def run_inputs_changed():
        """Run code files and plan files whose SHA-256 differs from the values recorded at the start."""
        changed = common.changed_files(ROOT, run_code)
        for name, path, value in (('plan.json', plan_path, plan_sha256),
                                  ('plan_private.json', private_plan_path, private_plan_sha256)):
            if not path.is_file() or common.sha256_file(path) != value:
                changed.append(name)
        return changed

    cwd_base = private_base/'run_cwd'
    environment = child_environment()
    private_rows, attempted = [], set()
    stop, current, failure = None, None, None
    ledger_path, starts_path = public_base/'cases.jsonl', public_base/'attempt_starts.jsonl'
    with ledger_path.open('x', encoding='utf-8', newline='\n') as ledger, \
            starts_path.open('x', encoding='utf-8', newline='\n') as starts:
        try:
            for unit in units:
                changed = run_inputs_changed()
                if changed:
                    stop = {'reason': STOP_INPUTS, 'unit': unit['unit'], 'stage': None, 'changed': changed}
                    break
                private_unit = private_units[unit['unit']]
                directory = Path(private_unit['unit_dir'])
                directory.mkdir(parents=True)
                attempted.add(unit['unit'])  # before its attempt line: an interruption in between never yields 'unstarted'
                emit(starts, {'unit': unit['unit'], 'unit_index': unit['unit_index'], 'attempt_started_utc': now(),
                              'label': common.LABEL})
                stages, stage_states, private_stages = {}, [], {}
                current = {'unit': unit, 'stages': stages, 'stage_states': stage_states, 'in_flight': None}
                for stage in unit['stages']:
                    if stage_states and stage_states[-1][1] != 'completed':
                        stages[stage] = {'state': 'not_attempted', 'reason_code': 'export_unavailable'}
                        stage_states.append((stage, 'not_attempted', 'export_unavailable'))
                        continue
                    if stop is None and stage_states:
                        changed = run_inputs_changed()
                        if changed:
                            stop = {'reason': STOP_INPUTS, 'unit': unit['unit'], 'stage': stage, 'changed': changed}
                    if stop is not None:
                        stages[stage] = {'state': 'not_attempted', 'reason_code': stop['reason']}
                        stage_states.append((stage, 'not_attempted', stop['reason']))
                        continue
                    record_path = directory/STAGE_RECORDS[stage]
                    interpreter = interpreters[unit['environment'] if stage == 'mirp_export' else common.PYRADIOMICS_ENVIRONMENT]
                    command = [interpreter, '-I', '-B', '-X', 'utf8', str(HERE/STAGE_SCRIPTS[stage]),
                               '--plan-private', str(private_plan_path), '--plan-private-sha256', private_plan_sha256,
                               '--unit', unit['unit'], '--record', str(record_path)]
                    if stage == 'pyradiomics_mapped':
                        command += ['--mirp-record', str(directory/STAGE_RECORDS['mirp_export']),
                                    '--mirp-record-sha256', stages['mirp_export']['record_sha256']]
                    stage_cwd = cwd_base/f"{unit['folder']}.{stage}"
                    stage_cwd.mkdir(parents=True)
                    current['in_flight'] = stage
                    window, record, pid = run_stage(command, unit['unit'], record_path, directory/f'{stage}.log',
                                                    directory/f'{stage}.started.json', timeout, stage_cwd, environment)
                    stray = sorted(path.relative_to(stage_cwd).as_posix() for path in stage_cwd.rglob('*'))
                    if not stray:
                        stage_cwd.rmdir()
                    window['stray_files_in_working_directory'] = len(stray)
                    view = public_mirp(record) if stage == 'mirp_export' else public_pyradiomics(record)
                    stages[stage] = {**window, 'record': view}
                    current['in_flight'] = None
                    stage_states.append((stage, window['state'], window['reason_code']))
                    private_stages[stage] = {'command': command, 'record': str(record_path), 'pid': pid,
                                             'log': str(directory/f'{stage}.log'), 'working_directory': str(stage_cwd),
                                             'stray_files_in_working_directory': stray}
                    if stop_after_stage(window):
                        stop = {'reason': stop_after_stage(window), 'unit': unit['unit'], 'stage': stage, 'changed': []}
                final_state, reason = common.unit_final_state(stage_states)
                emit(ledger, unit_row(unit, source_by_id, final_state, reason, stages))
                current = None
                private_rows.append({'unit': unit['unit'], 'folder': str(directory), 'stages': private_stages})
                print(json.dumps({'unit': unit['unit'], 'final_state': final_state, 'reason_code': reason,
                                  'unit_index': unit['unit_index'], 'planned': len(units)}), flush=True)
                if stop is not None:
                    break
        except BaseException as error:  # Ctrl+C or a launcher failure: every record is kept (Section 4)
            failure = error
            if stop is None:
                stop = {'reason': STOP_INTERRUPTED if isinstance(error, KeyboardInterrupt) else STOP_EXCEPTION,
                        'unit': None if current is None else current['unit']['unit'],
                        'stage': None if current is None else current['in_flight'], 'changed': [],
                        'exception_type': type(error).__name__}
        if stop is not None:
            ledger.flush()
            written = {row['unit'] for row in load_jsonl(ledger_path)}
            for row in remaining_rows(units, written, attempted, current, source_by_id, stop['reason']):
                emit(ledger, row)
    finished_utc = now()
    rows = load_jsonl(ledger_path)  # the summary is computed from the ledger file, not from memory
    changed_after = run_inputs_changed()
    unchanged = not changed_after and (stop is None or stop['reason'] != STOP_INPUTS)
    counts = {state: sum(row['final_state'] == state for row in rows) for state in common.STATES}
    windows = [stage for row in rows for stage in row['stages'].values() if 'power_before' in stage]
    stray_total = sum(window.get('stray_files_in_working_directory', 0) for window in windows)
    stopped = None if stop is None else {key: stop.get(key) for key in ('reason', 'unit', 'stage', 'changed',
                                                                          'exception_type')}
    summary = {'schema': 'radaccord-revision-e6b-summary-1', 'experiment': common.EXPERIMENT, 'label': common.LABEL,
               'reporting_label': common.REPORTING_LABEL, 'mode': plan['mode'], 'attempt': base_record['attempt'],
               'planned_units': len(units),
               'retained_units': len(rows), 'ledger_units_unique': len({row['unit'] for row in rows}) == len(rows),
               'final_states': counts,
               'final_states_by_kind': {kind: {state: sum(row['final_state'] == state for row in rows if row['kind'] == kind)
                                               for state in common.STATES} for kind in ('export', 'source_extraction')},
               'final_states_by_case_and_version': {
                   f"{case}|{version}": {state: sum(row['final_state'] == state for row in rows
                                                    if row['case'] == case and row['mirp_version'] == version)
                                         for state in common.STATES}
                   for case in common.case_ids() for version, _ in common.VERSIONS},
               'subprocesses_run': len(windows),
               'subprocesses_with_ac_line_not_online': sum(
                   any(window[key].get('ac_line') != 'online' for key in ('power_before', 'power_after'))
                   for window in windows),
               'stray_files_in_working_directories': stray_total,
               'cases_sha256': common.sha256_file(ledger_path),
               'attempt_starts_sha256': common.sha256_file(starts_path),
               'started_utc': started_utc, 'finished_utc': finished_utc, 'interrupted': stop is not None,
               'stop': stopped, 'code_and_plan_unchanged_during_run': unchanged,
               'run_inputs_changed_after_last_stage': changed_after}
    common.write_json(public_base/'summary.json', summary, public=True)
    common.write_json(private_base/'execution_private.json', {
        'schema': 'radaccord-revision-execution-private-1', 'experiment': common.EXPERIMENT, 'units': private_rows,
        'working_directories': str(cwd_base), 'interpreters': interpreters}, public=False)
    public_texts = [path.read_text(encoding='utf-8') for path in public_base.rglob('*') if path.is_file()]
    run_record = {**base_record, 'started': True, 'plan_sha256': plan_sha256, 'plan_private_sha256': private_plan_sha256,
                  'code_sha256': code_sha256, 'environments': public_preflight['environments'],
                  'timeout_seconds_per_subprocess': timeout, 'concurrency': 'serial; one fresh subprocess per stage',
                  'final_states': counts, 'started_utc': started_utc, 'finished_utc': finished_utc,
                  'interrupted': stop is not None, 'stop': stopped, 'code_and_plan_unchanged_during_run': unchanged,
                  'cases_sha256': summary['cases_sha256'], 'attempt_starts_sha256': summary['attempt_starts_sha256'],
                  'stray_files_in_working_directories': stray_total,
                  'public_outputs_path_free': all(common.path_free(text) for text in public_texts)}
    common.write_json(public_base/'run_record.json', run_record, public=True)
    print(json.dumps({'final_states': counts, 'interrupted': stop is not None, 'stop': stopped,
                      'stray_files': stray_total}, indent=1))
    if failure is not None and not isinstance(failure, KeyboardInterrupt):
        raise failure
    if stop is not None:
        raise SystemExit(130 if stop['reason'] == STOP_INTERRUPTED else 3)


def evidence_config_digest(config):
    """radaccord.evidence.config_digest without importing NumPy into the launcher."""
    import hashlib

    def value(item):
        if isinstance(item, dict):
            return {str(key): value(entry) for key, entry in item.items()}
        if isinstance(item, (list, tuple)):
            return [value(entry) for entry in item]
        return item
    encoded = json.dumps(value(config), sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    return hashlib.sha256(encoded).hexdigest()


if __name__ == '__main__':
    main()
