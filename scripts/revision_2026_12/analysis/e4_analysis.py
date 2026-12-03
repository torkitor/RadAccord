"""E4 analysis: tables T-E4.1 to T-E4.6 and figure F-E4 (REVISION_PROTOCOL.md Sections 9.2 and 9.3).

Runs in ENV_TOOLS (Section 12) after run_e4.py has finished. It reads public, path-free records only:
one E4 attempt folder (results/revision_2026_12/E4/, or E4/technical_retry_N/ of a technical retry:
plan/, timing/<engine>/, throughput/, host_monitor.jsonl, run_record_start.json, run_record.json), the
reviewed derivation analysis/e4_complexity.json (its committed Markdown rendering is
analysis/e4_complexity.md), for the descriptive full-volume series the public E2a, E2b and E2c
full-volume ledgers when they exist, and the public E0b ledgers for a descriptive check that the E4
native output digests equal the E0b coverage digests of the same cell.

Checks. The integrity checks are:
  * the analysis environment: its package inventory equals ENV_TOOLS in the revision freeze record
    (the analysis stops otherwise);
  * the plan record binds the timing plan, its freeze and the throughput plan, and the freeze binds
    the plan; the analysis code (this file, timing_model.py, e4_complexity.json and .md,
    preflight.py) has the SHA-256 values the E4 freeze bound before the first worker;
  * the timing controllers' run metadata bind the same plan and freeze; every ledger's SHA-256 equals
    the value in its summary; the planned-slot ledgers equal the slots recomputed from the plan;
  * the E4c summary binds the throughput plan, the timing plan, the freeze, jobs.jsonl, runs.jsonl and
    job_starts.jsonl; runs and jobs follow the plan; every job record has a start; no batch ran more
    jobs at once than its pool (a stage that never started, with no ledger, is consistent);
  * every ledger SHA-256 the run record holds equals the file now;
  * the complexity table: the frozen operators.py and numerics.py have the recorded SHA-256 values,
    every line reference is the def line and the last line of the named function (abstract syntax
    tree), every top-level function of the two files has a row, and the committed Markdown equals
    its rendering.
The completeness checks are: the run record's status is completed, both timing ledgers hold every
planned slot with a summary, and the E4c stage completed. checks_passed requires both groups; when it
is false, every table and the figure caption say which checks failed. Every planned slot and job
keeps its final state (completed, failed, timeout, started_without_record, unstarted; Section 1.5
item 1). Missing values are counted, never imputed.

Analyses (timing_model.py): T-E4.1 group summaries in the Table 4 format and times of unresolved
versus satisfied executions; T-E4.2 the mixed-effects model with the cluster bootstrap (B = 2,000,
seed 20261201) and Wald CIs; T-E4.3 the scaling slopes (source bootstrap, B = 2,000, seed 20261202,
and t CIs; a within-collection bootstrap CI is shown as secondary); T-E4.4 the theoretical
complexity; T-E4.5 the 1,000-case projections ([X], planning arithmetic); T-E4.6 throughput and
memory of E4c, with the final states of every planned job, the batch flags and the idle fraction
recorded before the job launches. Pairs flagged power_compromised are included in the primary
analysis and excluded in a sensitivity analysis (T-E4.1 to T-E4.3 and T-E4.5), and E4c batches
flagged power_compromised likewise (T-E4.6 and T-E4.5); the sensitivity results are rendered as
labelled sections of the same tables, or a statement says that nothing was flagged. Timing pairs and
E4c batches whose time window meets an interval with an outside Python process in host_monitor.jsonl
are counted (descriptive). F-E4: (a) added time against N_g on log-log axes with the fitted slopes,
(b) speedup against W; 174 mm wide, lettering 8 pt with no mathtext, line styles, line widths and
marker families in addition to colour; the first caption sentence is the label of Section 0.2. Every
table carries the label in a footnote.

Outputs (new folder): <attempt folder>/analysis/ with T-E4.<n>.md and .json, F-E4.pdf, F-E4.png,
F-E4_caption.txt, analysis.json and analysis_record.json (input and code SHA-256 values). They are
written to analysis.partial/, which is renamed to analysis/ only when every output exists; an
existing analysis/ or analysis.partial/ folder stops the analysis before any output.

    <ENV_TOOLS> -I -B -X utf8 scripts/revision_2026_12/analysis/e4_analysis.py [--e4-dir DIR] [--e2-full-volume DIR ...]
"""
import os
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

for _variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_variable] = '1'  # deterministic single-threaded linear algebra

import argparse  # noqa: E402
import ast  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
from pathlib import Path  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import time  # noqa: E402

HERE = Path(__file__).resolve().parent
CODE = HERE.parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(ROOT))
import timing_model as tm  # noqa: E402
from preflight import LABEL, harness_constants, probe_inventory, sha256_file  # noqa: E402
from radaccord.evidence import config_digest  # noqa: E402  (the frozen configuration digest)

RESULTS = ROOT/'results'/'revision_2026_12'
E4 = RESULTS/'E4'
E0B = RESULTS/'E0b'
COMPLEXITY = HERE/'e4_complexity.json'
COMPLEXITY_MARKDOWN = HERE/'e4_complexity.md'
REVISION_FREEZE = ROOT/'protocol'/'revision_2026-12'/'revision_freeze.json'
ENGINES = ('pyradiomics', 'mirp')
ENGINE_NAMES = {'pyradiomics': 'PyRadiomics', 'mirp': 'MIRP'}
COLLECTION_NAMES = {'Task02_Heart': 'Heart', 'Task06_Lung': 'Lung'}
WORKFLOW_NAMES = {'identity': 'identity', 'linear_1p5': 'linear 1.5 mm', 'cubic_2': 'cubic 2 mm'}
POOLS = (1, 2, 4, 8, 12)
COMPLEXITY_FILES = ('radaccord/operators.py', 'radaccord/numerics.py')
FIGURE_WIDTH_MM = 174
FIGURE_HEIGHT_MM = 100
FONT_PT = 8
# E2 full-volume plans (e2_plans.py): first attempts at <arm>/<plan>/cases.jsonl; input ids end in '_full'.
E2_FULL_VOLUME_PLANS = {'E2a': re.compile(r'E2a_(heart|lung)_(pyradiomics|mirp)'),
                        'E2b': re.compile(r'E2b_(pyradiomics|mirp)'),
                        'E2c': re.compile(r'E2c_full_(pyradiomics|mirp)')}
JOB_STATES = ('completed', 'failed', 'timeout', 'started_without_record', 'unstarted')
CODE_FILES = ('scripts/revision_2026_12/analysis/e4_analysis.py', 'scripts/revision_2026_12/timing_model.py',
              'scripts/revision_2026_12/analysis/e4_complexity.json', 'scripts/revision_2026_12/analysis/e4_complexity.md',
              'scripts/revision_2026_12/preflight.py')


# ---------------------------------------------------------------- reading and checks

def lines(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_text(path, text):
    """A new file with LF line endings (never overwrites)."""
    with Path(path).open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def relative(path):
    path = Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if ROOT in path.parents else path.name


def parse_utc(text):
    """An ISO 8601 time with a UTC offset, or None."""
    try:
        value = datetime.fromisoformat(str(text))
    except (TypeError, ValueError):
        return None
    return value if value.tzinfo is not None else None


def planned_slots(plan, engine):
    """The revision harness's planned_slots(), recomputed from the plan (deterministic order, AB/BA balance)."""
    slots = []
    for item in plan['inputs']:
        for workflow in plan['workflows']:
            if engine not in workflow['configs'] or item['modality'] not in workflow['modalities']:
                continue
            offset = int(hashlib.sha256((item['id']+'|'+workflow['id']).encode()).hexdigest(), 16) % 2
            for repeat in range(plan['repeats']):
                slots.append({'slot': len(slots), 'mode': plan['mode'], 'input_id': item['id'], 'source_kind': item['kind'],
                              'modality': item['modality'], 'engine': engine, 'workflow': workflow['id'],
                              'collection': item.get('collection', 'unspecified'), 'repeat': repeat,
                              'order': 'AB' if (repeat+offset) % 2 == 0 else 'BA',
                              'config_sha256': config_digest(workflow['configs'][engine])})
    return slots


def environment_check():
    """The analysis interpreter's inventory must equal ENV_TOOLS in the revision freeze record."""
    constants = harness_constants()
    observed = probe_inventory(sys.executable, constants['INVENTORY_PROBE'])
    expected = read_json(REVISION_FREEZE)['environment_inventories_at_freeze']['ENV_TOOLS']
    import numpy, pandas, scipy, statsmodels, matplotlib  # noqa: E401
    return {'environment': 'ENV_TOOLS', 'python': observed['python'], 'inventory_sha256': observed['inventory_sha256'],
            'equal_to_freeze': observed['python'] == expected['python']
            and observed['inventory_sha256'] == expected['inventory_sha256'],
            'versions': {'numpy': numpy.__version__, 'pandas': pandas.__version__, 'scipy': scipy.__version__,
                         'statsmodels': statsmodels.__version__, 'matplotlib': matplotlib.__version__,
                         'python': platform.python_version()}}


def timing_ledger(directory, plan, plan_sha, freeze_sha, engine, inputs):
    """Checks, final slot states and attempt start times of one timing controller's public output."""
    expected = planned_slots(plan, engine)
    record = {'engine': engine, 'planned': len(expected), 'present': directory.is_dir()}
    if not directory.is_dir():
        states = [{'slot': slot['slot'], 'group': f"{slot['collection']}|{engine}|{slot['workflow']}",
                   'final_state': 'unstarted'} for slot in expected]
        return record, [], states, {}
    for name in ('planned_slots.json', 'attempt_starts.jsonl', 'cases.jsonl', 'run_metadata.json', 'summary.json'):
        if (directory/name).is_file():
            inputs[relative(directory/name)] = sha256_file(directory/name)
    metadata = read_json(directory/'run_metadata.json') if (directory/'run_metadata.json').is_file() else {}
    summary = read_json(directory/'summary.json') if (directory/'summary.json').is_file() else {}
    starts = lines(directory/'attempt_starts.jsonl') if (directory/'attempt_starts.jsonl').is_file() else []
    cases = lines(directory/'cases.jsonl') if (directory/'cases.jsonl').is_file() else []
    by_slot, duplicates, mismatched = {}, 0, 0
    for row in cases:
        slot = row.get('slot')
        if type(slot) is not int or not 0 <= slot < len(expected) or slot in by_slot:
            duplicates += 1
            continue
        if any(row.get(key) != value for key, value in expected[slot].items()):
            mismatched += 1
            continue
        by_slot[slot] = row
    started = {row.get('slot') for row in starts}
    start_times = {row.get('slot'): row.get('attempt_started_utc') for row in starts}
    checks = {'planned_slots_equal_plan': (read_json(directory/'planned_slots.json') == expected)
              if (directory/'planned_slots.json').is_file() else False,
              'metadata_binds_plan': metadata.get('plan_sha256') == plan_sha,
              'metadata_binds_freeze': metadata.get('freeze_sha256') == freeze_sha,
              'summary_binds_records': bool(cases) and summary.get('records_sha256') == sha256_file(directory/'cases.jsonl'),
              'e4_session_rules_active': (metadata.get('revision', {}).get('options', {}) or {}).get('e4_session') is True,
              'no_duplicate_or_unplanned_records': duplicates == 0, 'records_match_planned_slots': mismatched == 0,
              'every_record_has_a_start': set(by_slot) <= started}
    record.update(checks=checks, records=len(cases), starts=len(starts), summary_present=bool(summary),
                  host=metadata.get('revision', {}).get('e4_host'))
    states = []
    for slot in expected:
        row = by_slot.get(slot['slot'])
        if row is not None:
            state = 'completed' if row.get('completed') else 'timeout' if row.get('reason_code') == 'worker_timeout' else 'failed'
        else:
            state = 'started_without_record' if slot['slot'] in started else 'unstarted'
        states.append({'slot': slot['slot'], 'group': f"{slot['collection']}|{engine}|{slot['workflow']}",
                       'final_state': state, 'reason_code': row.get('reason_code') if row else None})
    return record, [by_slot[key] for key in sorted(by_slot)], states, start_times


def complexity_check(table):
    """Hashes of the frozen files, AST line references and coverage of every top-level function."""
    results = {'file_hashes_equal': {}, 'rows_checked': 0, 'line_reference_errors': [], 'functions_without_row': []}
    definitions = {}
    for name, expected in table['files'].items():
        path = ROOT/name
        results['file_hashes_equal'][name] = path.is_file() and sha256_file(path) == expected
        if path.is_file():
            tree = ast.parse(path.read_text(encoding='utf-8'))
            for node in tree.body:
                if isinstance(node, ast.FunctionDef):
                    definitions[(name, node.name)] = (node.lineno, node.end_lineno)
                elif isinstance(node, ast.ClassDef):
                    for inner in node.body:
                        if isinstance(inner, ast.FunctionDef):
                            definitions[(name, f'{node.name}.{inner.name}')] = (inner.lineno, inner.end_lineno)
    covered = set()
    for row in table['rows']:
        key = (row['file'], row['function'])
        results['rows_checked'] += 1
        if definitions.get(key) != tuple(row['lines']):
            results['line_reference_errors'].append({'row': row['id'], 'recorded': row['lines'],
                                                     'found': definitions.get(key)})
        covered.add(key)
    for name in COMPLEXITY_FILES:
        for (file, function), _ in definitions.items():
            if file == name and '.' not in function and (file, function) not in covered:
                results['functions_without_row'].append(f'{file}:{function}')
    for entry in table.get('composition', []):
        key = (entry['file'], entry['function'])
        if definitions.get(key) != tuple(entry['lines']):
            results['line_reference_errors'].append({'composition': entry['adapter'], 'recorded': entry['lines'],
                                                     'found': definitions.get(key)})
    terms = table.get('notation', {})
    results['notation_complete'] = all(term in terms for term in ('N_s', 'N_g', 'N_r', 'S', 'K', 'T', 'B')) and \
        terms.get('interpolation_support_values') == [1, 8, 64] and terms.get('block_size') == 131072
    results['passed'] = all(results['file_hashes_equal'].values()) and not results['line_reference_errors'] and \
        not results['functions_without_row'] and results['notation_complete']
    return results


def e0b_agreement(records, e0b_dir, inputs):
    """Descriptive: native output digests of E4 pairs equal the E0b coverage digests of the same cell.

    For each completed E4 timing record, the measured pair's baseline and observed digests (count,
    nonfinite count, SHA-256), and those of its warm-up pair, are compared with the completed E0b
    record of the same engine, input and workflow. Not part of any endpoint or check.
    """
    result = {'e0b_present': False, 'rule': 'measured and warm-up digests (both arms) equal to the E0b coverage digests '
                                            'of the same engine, input and workflow'}
    reference = {}
    for engine in ENGINES:
        path = Path(e0b_dir)/engine/'cases.jsonl' if e0b_dir is not None else None
        if path is None or not path.is_file():
            continue
        result['e0b_present'] = True
        inputs[relative(path)] = sha256_file(path)
        for row in lines(path):
            if row.get('completed') is True:
                reference[(engine, row.get('input_id'), row.get('workflow'))] = \
                    (row.get('baseline_values'), row.get('observed_values'))
    if not result['e0b_present']:
        return result
    per_engine, differing = {}, []
    for record in records:
        if record.get('completed') is not True:
            continue
        entry = per_engine.setdefault(record['engine'], {'compared': 0, 'measured_equal': 0, 'warmup_equal': 0,
                                                         'not_in_e0b': 0})
        key = (record['engine'], record['input_id'], record['workflow'])
        if key not in reference:
            entry['not_in_e0b'] += 1
            continue
        warmup = record.get('warmup_comparison') or {}
        measured_equal = (record.get('baseline_values'), record.get('observed_values')) == reference[key]
        warmup_equal = (warmup.get('baseline_values'), warmup.get('observed_values')) == reference[key]
        entry['compared'] += 1
        entry['measured_equal'] += measured_equal
        entry['warmup_equal'] += warmup_equal
        if not (measured_equal and warmup_equal):
            differing.append({'engine': record['engine'], 'slot': record.get('slot'), 'input_id': record['input_id'],
                              'workflow': record['workflow'], 'measured_equal': measured_equal,
                              'warmup_equal': warmup_equal})
    result.update(per_engine=per_engine, differing=differing)
    return result


def code_against_freeze(freeze):
    """The analysis code now against the SHA-256 values the E4 freeze bound before the first worker."""
    files = freeze.get('files', {}) if isinstance(freeze, dict) else {}
    return {name: (ROOT/name).is_file() and files.get(name) == sha256_file(ROOT/name) for name in CODE_FILES}


def run_record_binding(e4_dir, run_record):
    """Every ledger SHA-256 held by the run record equals the file now (empty without a run record)."""
    found = {}
    for engine, value in (run_record.get('timing') or {}).items():
        for name in ('cases.jsonl', 'attempt_starts.jsonl', 'planned_slots.json', 'run_metadata.json', 'summary.json'):
            key = f"{name.replace('.', '_')}_sha256"
            if isinstance(value, dict) and key in value:
                path = e4_dir/'timing'/engine/name
                found[f'timing/{engine}/{name}'] = path.is_file() and sha256_file(path) == value[key]
    for name in ('jobs', 'runs', 'job_starts'):
        value = (run_record.get('throughput') or {}).get(f'{name}_sha256')
        if value:
            path = e4_dir/'throughput'/f'{name}.jsonl'
            found[f'throughput/{name}.jsonl'] = path.is_file() and sha256_file(path) == value
    monitor = ((run_record.get('exclusive_host') or {}).get('monitor') or {}).get('sha256')
    if monitor:
        path = e4_dir/'host_monitor.jsonl'
        found['host_monitor.jsonl'] = path.is_file() and sha256_file(path) == monitor
    plans = run_record.get('plans') or {}
    for key, name in (('timing_plan_sha256', 'timing_plan.json'), ('timing_freeze_sha256', 'timing_freeze.json'),
                      ('throughput_plan_sha256', 'throughput_plan.json')):
        if plans.get(key):
            path = e4_dir/'plan'/name
            found[f'plan/{name}'] = path.is_file() and sha256_file(path) == plans[key]
    return found


# ---------------------------------------------------------------- host monitor

def monitor_intervals(path, inputs):
    """Intervals with Python processes outside the run, from host_monitor.jsonl (descriptive).

    run_e4.py writes a line at the first snapshot, at every change of the set of outside Python
    processes and at the end. A set first seen at time t with snapshot interval d may have appeared
    just after the previous snapshot, so its interval starts at t - d; it ends at the time of the
    next line (the first snapshot without that set), or stays open if the monitor wrote no later
    line (an interrupted run). A failed snapshot (unknown set) gives an interval as well.
    """
    if not path.is_file():
        return {'present': False}, []
    inputs[relative(path)] = sha256_file(path)
    rows = lines(path)
    states = [row for row in rows if not row.get('final')]
    final = next((row for row in rows if row.get('final')), None)
    intervals = []
    for index, row in enumerate(states):
        found = row.get('outside_python_processes')
        if found == []:
            continue
        start = parse_utc(row.get('utc'))
        following = states[index+1] if index+1 < len(states) else final
        end = parse_utc(following.get('utc')) if following is not None else None
        interval = float(row.get('interval_seconds') or 0.)
        intervals.append({'start': start-timedelta(seconds=interval) if start is not None else None, 'end': end,
                          'processes': found, 'unknown_set': found is None})
    record = {'present': True, 'complete': final is not None, 'lines': len(rows),
              'snapshots': final.get('snapshots') if final else None,
              'failed_snapshots': final.get('failed_snapshots') if final else None,
              'intervals_with_outside_python_processes': [
                  {'start_utc': item['start'].isoformat() if item['start'] else None,
                   'end_utc': item['end'].isoformat() if item['end'] else None,
                   'processes': item['processes'], 'unknown_set': item['unknown_set']} for item in intervals],
              'rule': 'an interval runs from one snapshot interval before the first snapshot that saw the set to the next '
                      'recorded snapshot; an interval without a later line is open; unknown sets count as intervals'}
    return record, intervals


def overlaps(intervals, start, end):
    """True if [start, end] meets an interval with an outside Python process; None if the window is unknown."""
    if start is None or end is None:
        return None
    return any((interval['start'] is None or interval['start'] <= end) and
               (interval['end'] is None or interval['end'] >= start) for interval in intervals)


# ---------------------------------------------------------------- E4c and E2 records

def throughput_records(directory, plan, plan_record, inputs):
    """Checks and final-state accounting of the E4c ledgers; returns (record, runs, jobs, starts)."""
    record = {'present': directory.is_dir()}
    if not directory.is_dir():
        return record, [], [], []
    for name in ('jobs.jsonl', 'runs.jsonl', 'job_starts.jsonl', 'summary.json'):
        if (directory/name).is_file():
            inputs[relative(directory/name)] = sha256_file(directory/name)
    runs = lines(directory/'runs.jsonl') if (directory/'runs.jsonl').is_file() else []
    jobs = lines(directory/'jobs.jsonl') if (directory/'jobs.jsonl').is_file() else []
    starts = lines(directory/'job_starts.jsonl') if (directory/'job_starts.jsonl').is_file() else []
    summary = read_json(directory/'summary.json') if (directory/'summary.json').is_file() else {}
    planned = {run['run']: run for run in plan['runs']}
    planned_jobs = {job['job']: job for job in plan['jobs']}
    executed = [(job.get('run'), job.get('job')) for job in jobs]
    started = {(row.get('run'), row.get('job')) for row in starts}
    names = ('jobs', 'runs', 'job_starts')
    stage_started = any((directory/f'{name}.jsonl').is_file() or summary.get(f'{name}_sha256') for name in names)
    checks = {'summary_present': bool(summary),
              'summary_binds_plans': summary.get('throughput_plan_sha256') == plan_record.get('throughput_plan_sha256')
              and summary.get('timing_plan_sha256') == plan_record.get('timing_plan_sha256')
              and summary.get('freeze_sha256') == plan_record.get('timing_freeze_sha256')}
    if stage_started:
        for name in names:
            path = directory/f'{name}.jsonl'
            checks[f'summary_binds_{name}'] = path.is_file() and summary.get(f'{name}_sha256') == sha256_file(path)
        checks.update({
            'runs_follow_plan': all(run.get('run') in planned and all(run.get(key) == planned[run['run']][key]
                                                                      for key in ('pass', 'workers', 'batch', 'arm'))
                                    for run in runs) and [run.get('run') for run in runs] == sorted(planned)[:len(runs)],
            'jobs_follow_plan': all(job.get('run') in planned and job.get('job') in planned_jobs
                                    and all(job.get(key) == planned[job['run']][key] for key in ('pass', 'workers', 'batch', 'arm'))
                                    and all(job.get(key) == planned_jobs[job['job']][key]
                                            for key in ('input_id', 'collection', 'modality', 'engine', 'workflow'))
                                    for job in jobs),
            'no_duplicate_job_records': len(set(executed)) == len(executed),
            'every_job_record_has_a_start': set(executed) <= started,
            'concurrency_within_pool': all(tm.max_concurrency([job for job in jobs if job.get('run') == run.get('run')])
                                           <= run.get('workers', 0) for run in runs)})
    else:
        checks['stage_not_started_without_ledgers'] = summary.get('status') == 'not_started_stage_gate_failed'
    total = len(plan['runs'])*len(plan['jobs'])
    recorded = {run.get('run') for run in runs}
    started_runs = {run for run, _ in started} | {run for run, _ in executed}
    accounting = {'planned_job_executions': total,
                  'final_states': {state: sum(job.get('final_state') == state for job in jobs)
                                   for state in ('completed', 'failed', 'timeout')},
                  'started_without_record': len(started-set(executed)),
                  'unstarted': total-len(started | set(executed)),
                  'runs_with_record': sorted(recorded),
                  'runs_started_without_record': sorted(started_runs-recorded),
                  'runs_unstarted': sorted(set(planned)-started_runs-recorded)}
    record.update(checks=checks, accounting=accounting, stage_status=summary.get('status'),
                  stage_gates=summary.get('stage_gates'), attempt=summary.get('attempt'))
    return record, runs, jobs, starts


def observed_peak(job):
    """The per-job peak: reported by the job (completed or failed), or read by the controller at a timeout."""
    if job.get('final_state') == 'timeout':
        return job.get('peak_memory_bytes_observed_by_controller')
    return job.get('peak_memory_bytes')


def throughput_analysis(runs, jobs, starts, plan, exclude=None, run_overlap=None):
    """T-E4.6 per batch type and pool: T(W), S(W), the final state of every planned job, batch flags and memory.

    exclude: optional predicate on a run record; the excluded batches leave every quantity (the
    sensitivity analysis). run_overlap: {run: True/False/None}, batches meeting an outside Python process.
    """
    pools = tuple(plan['worker_pools'])
    per_run = len(plan['jobs'])
    excluded = {run['run'] for run in runs if exclude is not None and exclude(run)}
    runs_used = [run for run in runs if run['run'] not in excluded]
    jobs_used = [job for job in jobs if job.get('run') not in excluded]
    starts_used = [row for row in starts if row.get('run') not in excluded]
    speed = tm.speedups(runs, pools, exclude=exclude)
    rows = []
    for batch in ('native_only', 'audited_only'):
        for entry in speed[batch]:
            planned = [run['run'] for run in plan['runs'] if run['batch'] == batch and run['workers'] == entry['workers']
                       and run['run'] not in excluded]
            members = [job for job in jobs_used if job.get('run') in planned]
            executed = {(job['run'], job['job']) for job in members}
            started = {(row['run'], row['job']) for row in starts_used if row.get('run') in planned}
            recorded = [run for run in runs_used if run['run'] in planned]
            done = [job for job in members if job['final_state'] == 'completed']
            states = {'completed': len(done), 'failed': sum(job['final_state'] == 'failed' for job in members),
                      'timeout': sum(job['final_state'] == 'timeout' for job in members),
                      'started_without_record': len(started-executed),
                      'unstarted': len(planned)*per_run-len(started | executed)}
            peaks = {engine: [job['peak_memory_bytes']/2**20 for job in done if job['engine'] == engine
                              and tm.finite(job.get('peak_memory_bytes'))] for engine in ENGINES}
            bounds = [tm.concurrent_peak_bound([job for job in members if job['run'] == run['run']]) for run in recorded]
            loads = [job.get('load_before_launch') or {} for job in members]
            started_runs = {run for run, _ in started | executed}
            rows.append({**entry, 'batch': batch, 'planned_runs': len(planned), 'planned_jobs_total': len(planned)*per_run,
                         'final_states': states, 'runs_with_record': len(recorded),
                         'runs_started_without_record': sorted(started_runs-{run['run'] for run in recorded}),
                         'runs_unstarted': sorted(set(planned)-started_runs-{run['run'] for run in recorded}),
                         'batches_power_compromised': sum(run.get('power_compromised') is True for run in recorded),
                         'batches_background_load_flagged': sum(run.get('background_load_flagged') is True for run in recorded),
                         'batches_with_mid_batch_wait': sum((run.get('mid_batch_launch_refusals') or 0) > 0 for run in recorded),
                         'mid_batch_waited_seconds': sum(run.get('mid_batch_power_waited_seconds') or 0 for run in recorded),
                         'batches_outside_python_overlap': (sum((run_overlap or {}).get(run['run']) is True for run in recorded)
                                                            if run_overlap else None),
                         'efficiency': entry['S']/entry['workers'] if tm.finite(entry.get('S')) else None,
                         'job_seconds': tm.summary(job.get('seconds') for job in done),
                         'job_wall_seconds': tm.summary(job.get('wall_seconds') for job in done),
                         'job_peak_mib': {engine: tm.summary(values) for engine, values in peaks.items()},
                         'concurrent_peak_bound_mib': max((bound/2**20 for bound in bounds if bound), default=None),
                         'idle_fraction_before_job_launches': tm.summary(load.get('idle_fraction') for load in loads),
                         'busy_fraction_beyond_running_jobs': tm.summary(load.get('busy_fraction_beyond_running_jobs')
                                                                         for load in loads)})
    values = [observed_peak(job) for job in jobs_used]
    peak = max((value for value in values if tm.finite(value)), default=None)
    without = {state: sum(job.get('final_state') == state and not tm.finite(observed_peak(job)) for job in jobs_used)
               for state in ('completed', 'failed', 'timeout')}
    completed = [job for job in jobs_used if job['final_state'] == 'completed']
    digests = {}
    for job in completed:
        value = (job.get('output_digest') or {}).get('sha256')
        digests.setdefault((job['input_id'], job['engine']), set()).add(value)
    agreement = {'source_engine_pairs': len(digests),
                 'identical_output_in_every_execution': sum(len(values) == 1 and None not in values
                                                            for values in digests.values())}
    return {'rows': rows, 'speedups': speed, 'excluded_runs': sorted(excluded), 'max_job_peak_bytes': peak,
            'peaks_observed': {state: sum(job.get('final_state') == state and tm.finite(observed_peak(job))
                                          for job in jobs_used) for state in ('completed', 'failed', 'timeout')},
            'jobs_without_observable_peak': without,
            'memory_feasible_workers': tm.memory_feasible_workers(peak),
            'memory_rule': 'W_mem = floor(0.8 x 31.12 GiB / maximum observed per-job peak), capped at 12; the maximum is '
                           'taken over every job record with an observed peak: completed and failed jobs as reported by '
                           'the job, timed-out jobs as read by the controller before termination',
            'output_agreement': agreement}


def e2_records(directories, inputs):
    """Single-run full-volume records of E2 (descriptive only; never pooled with E4).

    Read are the first-attempt ledgers of the E2 full-volume plans, <arm>/<plan>/cases.jsonl with plan
    E2a_<heart|lung>_<engine>, E2b_<engine> or E2c_full_<engine> (e2_plans.py). Every other ledger
    under the folders (the E2c 30-mm and 60-mm context series, a separately labelled technical retry)
    is listed and not read. Within a ledger only records whose input id ends in '_full' (the E2
    full-volume id convention, e2_plans.full_volume_units) are used.
    """
    rows, sources = [], []
    for directory in directories:
        directory = Path(directory)
        pattern = E2_FULL_VOLUME_PLANS.get(directory.name)
        entry = {'folder': relative(directory), 'arm': directory.name, 'present': directory.is_dir()}
        sources.append(entry)
        if not directory.is_dir():
            continue
        found = sorted(directory.rglob('cases.jsonl'))
        read = [path for path in found if pattern is not None and path.parent.parent == directory
                and pattern.fullmatch(path.parent.name)]
        entry.update(ledgers_read=[path.relative_to(directory).as_posix() for path in read],
                     ledgers_not_read=[path.relative_to(directory).as_posix() for path in found if path not in read],
                     records=0, records_not_full_volume=0)
        if pattern is None:
            entry['note'] = 'not an E2 full-volume arm folder (E2a, E2b or E2c); nothing read'
        for path in read:
            inputs[relative(path)] = sha256_file(path)
            for record in lines(path):
                entry['records'] += 1
                if not str(record.get('input_id', '')).endswith('_full'):
                    entry['records_not_full_volume'] += 1
                    continue
                report = record.get('report') if isinstance(record.get('report'), dict) else {}
                window = record.get('revision_worker_window') or {}
                on_ac = all((window.get(key) or {}).get('ac_line') == 'online' for key in ('power_before', 'power_after'))
                peaks = [value for value in ((record.get('pair_peak_memory_after') or {}).get('bytes'),
                                             (record.get('revision_memory_watchdog') or {}).get('peak_working_set_bytes'))
                         if tm.finite(value)]
                rows.append({'arm': directory.name, 'source': record.get('input_id'), 'engine': record.get('engine'),
                             'collection': record.get('collection'), 'workflow': record.get('workflow'),
                             'workflow_kind': tm.workflow_kind(record.get('workflow', '')),
                             'completed': record.get('completed') is True, 'on_ac': on_ac,
                             'audited_elapsed_seconds': report.get('elapsed_seconds'),
                             'worker_wall_seconds': record.get('worker_wall_seconds'),
                             'n_g': tm.grid_voxels(report)['n_g'], 'peak_bytes': max(peaks) if peaks else None})
    usable = [row for row in rows if row['completed'] and row['on_ac'] and tm.finite(row['audited_elapsed_seconds'])]
    for entry in sources:
        arm = [row for row in rows if row['arm'] == entry['arm']]
        entry.update(full_volume_records=len(arm), usable=sum(row in usable for row in arm),
                     excluded_on_battery=sum(row['completed'] and not row['on_ac'] for row in arm),
                     not_completed=sum(not row['completed'] for row in arm))
    return {'folders': sources, 'records': len(rows), 'usable': len(usable),
            'usable_by_arm': {entry['arm']: entry.get('usable', 0) for entry in sources},
            'excluded_on_battery': sum(row['completed'] and not row['on_ac'] for row in rows),
            'rule': 'first-attempt ledgers of the E2 full-volume plans; records with an input id ending in _full; completed '
                    'single runs whose worker window shows the AC line online before and after (Section 1.5 item 7); '
                    'duration = report.elapsed_seconds of the audited arm (coverage mode records no per-arm time), an '
                    'upper bound on the added time'}, usable


def full_volume_projections(e2_rows, audited_speedups):
    heart = [row for row in e2_rows if row['collection'] == 'Task02_Heart']
    peak = max((row['peak_bytes'] for row in heart if tm.finite(row['peak_bytes'])), default=None)
    w_mem = tm.memory_feasible_workers(peak)
    w = tm.projection_workers(w_mem, audited_speedups)
    speed = next((row['S'] for row in audited_speedups if row['workers'] == w), None) if w is not None else None
    out = []
    for engine in ENGINES:
        for kind in tm.WORKFLOW_ORDER:
            values = [row['audited_elapsed_seconds'] for row in heart if row['engine'] == engine and row['workflow_kind'] == kind]
            if not values:
                continue
            stats = tm.summary(values)
            serial = [tm.PROJECTION_CASES*stats[key]/3600. for key in ('median', 'minimum', 'maximum')]
            out.append({'collection': 'Task02_Heart', 'engine': engine, 'workflow_kind': kind, 'sources': stats['n'],
                        'arms': sorted({row['arm'] for row in heart if row['engine'] == engine and row['workflow_kind'] == kind}),
                        'audited_elapsed_seconds': stats, 'serial_hours': serial[0], 'serial_hours_range': serial[1:],
                        'parallel_workers': w, 'speedup': speed,
                        'parallel_hours': serial[0]/speed if tm.finite(speed) else None,
                        'label': '[X] planning arithmetic from single-run E2a/E2b full-volume audited times '
                                 '(report.elapsed_seconds; not added time); speedup measured on E4c crop batches'})
    return {'memory_feasible_workers': w_mem, 'max_full_volume_peak_bytes': peak, 'projection_workers': w,
            'speedup': speed, 'rows': out}


# ---------------------------------------------------------------- presentation

def freeze_hash():
    return sha256_file(REVISION_FREEZE)


def footnote():
    return (f'{LABEL[:-1]} (designed after peer review and after the frozen results were known; prespecified in the '
            f'revision protocol, SHA-256 {freeze_hash()}, before its own execution; author-run).')


def fmt(value, digits=3):
    return 'n/a' if not tm.finite(value) else f'{value:.{digits}f}'


INTERPRETATIONS = {'consistent_with_linear_cost': 'consistent with linear cost', 'departure_above_linear': 'departure above 1',
                   'departure_below_linear': 'departure below 1', 'departure_conflicting': 'departure (CIs on both sides)',
                   'not_estimable': 'not estimable'}


def stats_cell(stats, digits=3):
    if not stats or not tm.finite(stats.get('median')):
        return 'n/a'
    return (f"{stats['median']:.{digits}f} ({stats['minimum']:.{digits}f} to {stats['maximum']:.{digits}f}); "
            f"Q1-Q3 {stats['q1']:.{digits}f} to {stats['q3']:.{digits}f}")


def ci_cell(ci, digits=3):
    return 'n/a' if not ci or any(not tm.finite(value) for value in ci) else f'{ci[0]:.{digits}f} to {ci[1]:.{digits}f}'


def markdown(title, headers, rows, notes=()):
    text = [f'# {title}', '', '| '+' | '.join(headers)+' |', '|'+'---|'*len(headers)]
    text += ['| '+' | '.join(str(value) for value in row)+' |' for row in rows]
    text += ['']+[f'{note}' for note in notes]+['', f'Footnote: {footnote()}', '']
    return '\n'.join(text)


def group_name(record):
    return (f"{COLLECTION_NAMES.get(record['collection'], record['collection'])} "
            f"{ENGINE_NAMES.get(record['engine'], record['engine'])} {WORKFLOW_NAMES.get(record['workflow_kind'], record['workflow_kind'])}")


def count_cell(value):
    return 'n/a' if value is None else str(value)


def table_1(result, suffix=''):
    rows = []
    for group in result['groups']:
        states = group['relationship_outcomes']
        planned = group.get('planned_pairs', group['recorded_pairs'])
        rows.append([group_name(group), f"{group['completed_pairs']}/{planned}",
                     f"{group['exact_preservation_measured']}/{group['completed_pairs']}; "
                     f"{group['exact_preservation_warmup']}/{group['warmup_pairs_completed']}",
                     group['sources'], *(stats_cell(group['source_medians'][metric]) for metric in tm.METRICS),
                     f"{states['satisfied']}/{states['violated']}/{states['indeterminate']}/{states['unavailable']}",
                     f"{group['power_compromised_pairs']}; {group['background_load_flagged_pairs']}; "
                     f"{count_cell(group.get('outside_python_overlap_pairs'))}"])
    state_rows = []
    for item in result['states']:
        state_rows.append([f"{ENGINE_NAMES.get(item['engine'], item['engine'])} {WORKFLOW_NAMES.get(item['workflow_kind'], item['workflow_kind'])}",
                           item['category'], item['pairs'], item['sources'],
                           *(stats_cell(item['source_medians'][metric]) for metric in ('native', 'audited', 'added'))])
    notes = ['Cells: median (range); quartiles of the source-level medians (median of the two measured pairs of each '
             'source). Added = audited - native; log-ratio = log(audited/native). Timer scope as frozen: loading, '
             'copying and serialisation excluded; construction, execution, checking and report construction included.',
             'Last column: pairs flagged power_compromised (post-worker check not on AC); pairs launched with background '
             'load (idle fraction below 80 % after 120 s of waiting); pairs whose worker window meets an interval with a '
             'Python process outside the run in host_monitor.jsonl (descriptive; n/a without a monitor record).']
    states = [state for state in result.get('slot_states', [])]
    if states:
        counts = {name: sum(state['final_state'] == name for state in states) for name in JOB_STATES}
        notes.append('Final states of the planned measured pairs: '+'; '.join(f'{key} {value}' for key, value in counts.items())
                     + f' (planned {len(states)}).')
    agreement = result.get('e0b_agreement') or {}
    if agreement.get('e0b_present'):
        notes.append('Native output digests equal to the E0b coverage digests of the same cell (descriptive): '
                     + '; '.join(f"{ENGINE_NAMES.get(engine, engine)} measured {value['measured_equal']}/{value['compared']}, "
                                 f"warm-up {value['warmup_equal']}/{value['compared']}"
                                 for engine, value in agreement['per_engine'].items()) + '.')
    first = markdown(f'T-E4.1 Timing on 24 sources, 12 groups, in the Table 4 format{suffix}',
                     ['Group', 'Completed/planned pairs', 'Exact preservation (measured; warm-up)', 'Sources',
                      'Native s', 'Audited s', 'Added s', 'Log-ratio', 'S/V/I/U',
                      'Power-compromised; load-flagged; outside-Python overlap'],
                     rows, notes=notes)
    second = markdown(f'T-E4.1 (continued) Times in satisfied and unresolved executions, descriptive{suffix}',
                      ['Engine and workflow', 'States', 'Pairs', 'Sources', 'Native s', 'Audited s', 'Added s'],
                      state_rows, notes=['Unresolved = indeterminate or unavailable; source-level medians within each state.'])
    return first+'\n'+second


def table_2(result, order=(), suffix=''):
    rows = []
    estimates = result.get('estimates', {})
    for group in list(order)+[name for name in estimates if name not in order]:
        collection, engine, workflow = group.split('|')
        name = group_name({'collection': collection, 'engine': engine, 'workflow_kind': tm.workflow_kind(workflow)})
        if group not in estimates:
            rows.append([name, 'not estimable (no analysable pair or no converged fit)', 'n/a', 'n/a', 'n/a', 'n/a'])
            continue
        value = estimates[group]
        rows.append([name, f"{fmt(value['beta'])} ({fmt(value['se'])})", fmt(value['ratio']), ci_cell(value.get('bootstrap_ci')),
                     ci_cell(value['wald_ci']), result.get('primary_ci', 'n/a')])
    variance = result.get('variance_components') or {}
    boot = result.get('bootstrap') or {}
    attempts = ', '.join('{}: {}'.format(item['method'], 'converged' if item['converged'] else 'not converged')
                         for item in result.get('primary_fit', {}).get('attempts', []))
    notes = [f"Model: MixedLM.from_formula(\"{tm.MIXED_FORMULA}\", groups=source, re_formula=\"{tm.MIXED_RE_FORMULA}\", "
             f"vc_formula={json.dumps(tm.MIXED_VC_FORMULA)}), REML; optimiser attempts: {attempts}.",
             f"Variance components (log scale): source {fmt(variance.get('source_intercept'), 4)}; source x engine x workflow "
             f"{fmt(variance.get('source_engine_workflow'), 4)}; residual (repeats) {fmt(variance.get('residual_repeat'), 4)}.",
             f"Cluster bootstrap: sources resampled within collection, B = {boot.get('replicates')}, seed {boot.get('seed')}, "
             f"percentile method; {boot.get('converged_replicates')} converged, {boot.get('failed_replicates')} failed "
             f"(excluded). Primary CI: {result.get('primary_ci')}."]
    if result.get('primary_ci_statement'):
        notes.append(result['primary_ci_statement'])
    return markdown(f'T-E4.2 Mixed model: geometric-mean audited/native ratio per group{suffix}',
                    ['Group', 'beta (SE)', 'exp(beta)', '95 % bootstrap CI', '95 % Wald CI', 'Primary CI'], rows, notes)


def table_3(result, suffix=''):
    rows = []
    for cell in result:
        for name, label in (('n_g', 'on log N_g'), ('n_r', 'on log N_r'), ('joint', 'joint')):
            model = cell['models'][name]
            if not model.get('estimable'):
                rows.append([ENGINE_NAMES.get(cell['engine'], cell['engine']), WORKFLOW_NAMES.get(cell['workflow_kind']),
                             label, f"{cell['sources_fitted']}", 'not estimable', '', '', '', '', ''])
                continue
            for predictor, slope in model['slopes'].items():
                term = {'n_g': 'log N_g', 'n_r': 'log N_r'}[predictor]
                rows.append([ENGINE_NAMES.get(cell['engine'], cell['engine']), WORKFLOW_NAMES.get(cell['workflow_kind']),
                             f'joint: {term}' if name == 'joint' else label,
                             f"{cell['sources_fitted']} (excluded {sum(cell['excluded'].values())})",
                             fmt(slope['slope']), ci_cell(slope['bootstrap_ci']), ci_cell(slope['t_ci']),
                             f"{INTERPRETATIONS[slope['classification']]} (bootstrap CI: "
                             f"{INTERPRETATIONS[slope['classification_bootstrap_ci']]}; t CI: "
                             f"{INTERPRETATIONS[slope['classification_t_ci']]})",
                             ci_cell(slope.get('bootstrap_ci_within_collection')),
                             fmt(cell['log_n_g_log_n_r_correlation']['pearson']) if name == 'joint' else ''])
    degenerate = sum(cell['models'][name].get('bootstrap', {}).get('degenerate_replicates', 0)
                     for cell in result for name in ('n_g', 'n_r', 'joint') if cell['models'][name].get('estimable'))
    return markdown(f'T-E4.3 Empirical scaling of the added time{suffix}',
                    ['Engine', 'Workflow', 'Model', 'Sources fitted', 'Slope', '95 % bootstrap CI', '95 % t CI',
                     'Interpretation', '95 % bootstrap CI within collection (secondary)', 'corr(log N_g, log N_r)'], rows,
                    notes=['OLS of log(source-median added seconds) on the log predictor(s) with a collection fixed '
                           'effect; source bootstrap (all fitted sources resampled with replacement), B = 2,000, seed '
                           '20261202, percentile method; replicates with a rank-deficient design (for example no source '
                           f'of one collection) are counted and left out ({degenerate} over all models). Sources with a '
                           'non-positive median added time are excluded and counted. A slope whose CI includes 1 is '
                           'consistent with linear cost; a CI wholly above or below 1 is a departure. Both CIs are '
                           'applied (the stricter reading): consistent with linear cost only if both include 1, a '
                           'departure if either lies wholly above or below 1. The CI with sources resampled within '
                           'collection (same seed) is descriptive and enters no interpretation.'])


def table_4(table, check):
    """T-E4.4: the complexity table, its notation, composition, summary, corrections and per-row derivations."""
    rows = [[row['file'], f"{row['function']} (L{row['lines'][0]}-L{row['lines'][1]})", row['computation'],
             row['time'], row['memory']] for row in table['rows']]
    notes = ['Notation: '+'; '.join(f'{key}: {value}' for key, value in table['notation'].items()
                                     if not isinstance(value, (list, int)))]
    notes += [f"Composition ({item['adapter']}, {item['file']} {item['function']} L{item['lines'][0]}-L{item['lines'][1]}): "
              f"{item['summary']} Verifications per extraction: {item['verifications_per_extraction']}."
              for item in table['composition']]
    notes += ['Summary: '+' '.join(table['summary'].values())]
    notes += ['Corrections to the starting table [04 §E4]: '+' '.join(table['corrections_to_starting_table'])]
    notes += [f"Analysis, not measurement. Line references checked against the frozen files: "
              f"{'passed' if check['passed'] else 'FAILED'} ({check['rows_checked']} rows)."]
    notes += ['', '## Derivation by line', '']
    for row in table['rows']:
        notes.append(f"- {row['file']} {row['function']} (L{row['lines'][0]}-L{row['lines'][1]}): "
                     + '; '.join(row['derivation'])+'.')
    return markdown('T-E4.4 Theoretical time and memory of the reference computations',
                    ['File', 'Function (lines)', 'Computation', 'Time', 'Memory'], rows, notes)


def complexity_markdown():
    """The reviewed complexity derivation as Markdown (the committed copy analysis/e4_complexity.md equals this)."""
    table = read_json(COMPLEXITY)
    return table_4(table, complexity_check(table))


def table_5(result, suffix=''):
    rows = []
    for row in result['rows']:
        rows.append([group_name({'collection': row['collection'], 'engine': row['engine'],
                                 'workflow_kind': tm.workflow_kind(row['workflow'])}),
                     f"{fmt(row['added']['serial_hours'])} ({ci_cell(row['added']['serial_hours_range'])})",
                     f"{fmt(row['audited']['serial_hours'])} ({ci_cell(row['audited']['serial_hours_range'])})",
                     fmt(row['added']['parallel_hours']), fmt(row['audited']['parallel_hours'])])
    full = result.get('full_volume') or {}
    for row in full.get('rows', []):
        rows.append([f"Full volume Heart {ENGINE_NAMES.get(row['engine'])} {WORKFLOW_NAMES.get(row['workflow_kind'])} "
                     f"(single-run {'/'.join(row.get('arms', [])) or 'E2'}, audited time, {row['sources']} sources)", 'n/a',
                     f"{fmt(row['serial_hours'])} ({ci_cell(row['serial_hours_range'])})", 'n/a', fmt(row['parallel_hours'])])
    notes = [f"[X] Planning arithmetic for this host, not a result. Serial: 1,000 x the group median of the source "
             f"medians (range: 1,000 x minimum to maximum). Parallel: serial / S(W) at W = {result['projection_workers']} "
             f"(the largest measured pool not above W_mem = {result['memory_feasible_workers']}), S(W) = "
             f"{fmt(result['speedup_at_projection_workers'])} from the E4c audited-only batches (cubic 2 mm)."]
    if full:
        notes.append(f"Full volume: W_mem = {full.get('memory_feasible_workers')} from the largest E2 full-volume worker "
                     f"peak; parallel at W = {full.get('projection_workers')} with the crop speedup S = {fmt(full.get('speedup'))}.")
    return markdown(f'T-E4.5 1,000-case projections (hours) [X]{suffix}',
                    ['Group', 'Serial added h (range)', 'Serial audited h (range)', 'Parallel added h', 'Parallel audited h'],
                    rows, notes)


def pass_cell(row, name):
    value = row['makespan_seconds_by_pass_all_recorded'].get(name)
    return fmt(value)+(' (not valid)' if name in row.get('passes_invalid_makespan', []) else '')


def table_6(result, record=None, suffix=''):
    rows = []
    for row in result['rows']:
        peaks = row['job_peak_mib']
        states = row['final_states']
        idle = row['idle_fraction_before_job_launches']
        rows.append([row['batch'].replace('_', '-'), row['workers'], pass_cell(row, 'pass_1'), pass_cell(row, 'pass_2'),
                     fmt(row['T_seconds']), fmt(row['S']), fmt(row['efficiency']), fmt(row['jobs_per_hour'], 1),
                     f"{states['completed']}/{row['planned_jobs_total']}",
                     f"{states['failed']}; {states['timeout']}; {states['started_without_record']}; {states['unstarted']}",
                     f"{row['batches_power_compromised']}; {row['batches_background_load_flagged']}; "
                     f"{row['batches_with_mid_batch_wait']} ({row['mid_batch_waited_seconds']} s); "
                     f"{count_cell(row['batches_outside_python_overlap'])}",
                     f"{fmt(idle['median'])} (min {fmt(idle['minimum'])})" if tm.finite(idle.get('median')) else 'n/a',
                     stats_cell(row['job_seconds']),
                     '; '.join(f"{ENGINE_NAMES[engine]} {fmt(peaks[engine]['median'], 1)} (max {fmt(peaks[engine]['maximum'], 1)})"
                               for engine in ENGINES),
                     fmt(row['concurrent_peak_bound_mib'], 1)])
    agreement = result['output_agreement']
    without = result['jobs_without_observable_peak']
    notes = ['T(W): batch makespan from the first job launch to the end of the last job; median of the two passes (W '
             'ascending, then descending). A batch with a refused job launch (AC line not online) has the controller\'s '
             'wait inside its makespan: its makespan is shown as not valid and is not used for T(W). S(W) = T(1)/T(W); '
             'efficiency = S(W)/W. Each job is one arm in a fresh process with the frozen timer scope; per-job memory is '
             'the job\'s PeakWorkingSetSize.',
             'Jobs: completed/planned (planned = 48 jobs x planned batches); then failed; timeout; started without record; '
             'unstarted. Batches flagged: power_compromised; background load at the batch launch (idle fraction below '
             '80 % after 120 s of waiting); with a refused job launch (recorded wait); meeting a Python process outside '
             'the run in host_monitor.jsonl. Idle fraction before job launches: over the 5 s before each launch, recorded '
             'without delaying it (descriptive; the pool\'s own running jobs lower it by design).',
             f"Maximum observed per-job peak: {fmt((result['max_job_peak_bytes'] or 0)/2**20, 1)} MiB; W_mem = "
             f"{result['memory_feasible_workers']} ({result['memory_rule']}). Jobs without an observable peak: completed "
             f"{without['completed']}, failed {without['failed']}, timeout {without['timeout']}.",
             f"Identical native output digest in every execution of a source and engine: "
             f"{agreement['identical_output_in_every_execution']}/{agreement['source_engine_pairs']}."]
    if record is not None and record.get('present'):
        accounting = record['accounting']
        notes.append(f"E4c stage status: {record.get('stage_status')}; batches with a run record "
                     f"{len(accounting['runs_with_record'])} of {len(accounting['runs_with_record'])+len(accounting['runs_started_without_record'])+len(accounting['runs_unstarted'])}; "
                     f"started without a run record: {accounting['runs_started_without_record'] or 'none'}; unstarted: "
                     f"{accounting['runs_unstarted'] or 'none'}. Job executions: completed "
                     f"{accounting['final_states']['completed']}, failed {accounting['final_states']['failed']}, timeout "
                     f"{accounting['final_states']['timeout']}, started without record {accounting['started_without_record']}, "
                     f"unstarted {accounting['unstarted']} (planned {accounting['planned_job_executions']}).")
    elif record is not None:
        notes.append('E4c: no throughput records (the stage did not run); every planned job is unstarted.')
    return markdown(f'T-E4.6 Throughput and memory (E4c){suffix}',
                    ['Batch', 'W', 'T pass 1 s', 'T pass 2 s', 'T s', 'S(W)', 'Efficiency', 'Jobs per hour',
                     'Completed/planned jobs', 'Failed; timeout; started w/o record; unstarted',
                     'Batches flagged: power; load; refused launch (wait); outside Python',
                     'Idle fraction before job launches', 'Per-job timer s', 'Per-job peak MiB',
                     'Concurrent peak-sum bound MiB'], rows, notes)


# ---------------------------------------------------------------- figure

def voxel_label(value, _=None):
    """Plain-text tick labels for voxel counts: 1k, 10k, 100k, 1M, 10M."""
    if not tm.finite(value) or value <= 0:
        return ''
    for divisor, suffix in ((1e9, 'G'), (1e6, 'M'), (1e3, 'k')):
        if value >= divisor:
            return f'{value/divisor:g}{suffix}'
    return f'{value:g}'


ENGINE_MARKERS = {('pyradiomics', 'identity'): 'o', ('pyradiomics', 'linear_1p5'): 's', ('pyradiomics', 'cubic_2'): '^',
                  ('mirp', 'identity'): 'D', ('mirp', 'linear_1p5'): 'p', ('mirp', 'cubic_2'): 'v'}
ENGINE_WIDTHS = {'pyradiomics': 0.9, 'mirp': 1.8}


def figure(scaling, throughput, e2_rows, e2_record, output, status=None):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.text import Text
    from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter
    import numpy as np
    matplotlib.rcParams.update({'font.size': FONT_PT, 'axes.titlesize': FONT_PT, 'axes.labelsize': FONT_PT,
                                'xtick.labelsize': FONT_PT, 'ytick.labelsize': FONT_PT, 'legend.fontsize': FONT_PT,
                                'font.family': 'DejaVu Sans', 'pdf.fonttype': 42, 'svg.hashsalt': 'radaccord-e4',
                                'axes.linewidth': 0.6, 'lines.linewidth': 1.0})
    colours = {'pyradiomics': '#0072B2', 'mirp': '#D55E00'}
    styles = {'identity': '-', 'linear_1p5': '--', 'cubic_2': '-.'}
    fig = plt.figure(figsize=(FIGURE_WIDTH_MM/25.4, FIGURE_HEIGHT_MM/25.4))
    grid = fig.add_gridspec(2, 2, width_ratios=(1.85, 1), height_ratios=(1, 0.5), left=0.075, right=0.985,
                            bottom=0.01, top=0.95, wspace=0.28, hspace=0.36)
    left, right = fig.add_subplot(grid[0, 0]), fig.add_subplot(grid[0, 1])
    legend_axis = fig.add_subplot(grid[1, :])
    legend_axis.axis('off')
    handles, labels, hidden = [], [], 0
    encodings = {}
    for cell in scaling:
        units = cell['units']
        model = cell['models']['n_g']
        hidden += sum(cell['excluded'].values())
        if not units:
            continue
        colour, style = colours.get(cell['engine'], 'black'), styles.get(cell['workflow_kind'], ':')
        marker = ENGINE_MARKERS.get((cell['engine'], cell['workflow_kind']), 'x')
        width = ENGINE_WIDTHS.get(cell['engine'], 1.0)
        encodings.setdefault(cell['engine'], {'markers': set(), 'widths': set()})
        encodings[cell['engine']]['markers'].add(marker)
        encodings[cell['engine']]['widths'].add(width)
        for unit in units:
            filled = COLLECTION_NAMES.get(unit['collection']) == 'Heart'
            left.plot(unit['n_g'], unit['added_median'], marker=marker, markersize=3.6, linestyle='none',
                      markerfacecolor=colour if filled else 'white', markeredgecolor=colour, markeredgewidth=0.7)
        label = f"{ENGINE_NAMES.get(cell['engine'])} {WORKFLOW_NAMES.get(cell['workflow_kind'])}"
        if model.get('estimable'):
            slope = model['slopes']['n_g']
            effects = model['collection_effects']
            mean_effect = float(np.mean([effects.get(f"collection[{unit['collection']}]", 0.) for unit in units]))
            xs = np.geomspace(min(unit['n_g'] for unit in units), max(unit['n_g'] for unit in units), 50)
            line, = left.plot(xs, np.exp(model['intercept']+mean_effect+slope['slope']*np.log(xs)), color=colour,
                              linestyle=style, linewidth=width, marker=marker, markevery=[0], markersize=3.6,
                              markerfacecolor=colour)
            ci = slope['bootstrap_ci']
            labels.append(f"{label}: {slope['slope']:.2f}" + (f" ({ci[0]:.2f}-{ci[1]:.2f})" if ci else ''))
        else:
            line, = left.plot([], [], color=colour, linestyle=style, linewidth=width, marker=marker, markersize=3.6)
            labels.append(f'{label}: not estimable')
        handles.append(line)
    full = [row for row in e2_rows if tm.finite(row.get('n_g')) and row['n_g'] > 0]
    if full:
        left.plot([row['n_g'] for row in full], [row['audited_elapsed_seconds'] for row in full], linestyle='none',
                  marker='x', markersize=4, color='black', markeredgewidth=0.8)
        handles.append(plt.Line2D([], [], linestyle='none', marker='x', color='black', markersize=4))
        labels.append('E2 full volume: audited time, single run')
    handles += [plt.Line2D([], [], linestyle='none', marker='o', color='grey', markerfacecolor='grey', markersize=3.6),
                plt.Line2D([], [], linestyle='none', marker='o', color='grey', markerfacecolor='white', markersize=3.6)]
    labels += ['Heart: filled markers', 'Lung: open markers']
    left.set_xscale('log')
    left.set_yscale('log')
    left.xaxis.set_major_locator(LogLocator(base=10))
    left.xaxis.set_major_formatter(FuncFormatter(voxel_label))
    left.xaxis.set_minor_formatter(NullFormatter())
    left.yaxis.set_major_locator(LogLocator(base=10, subs=(1., 2., 5.)))
    left.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f'{value:g}'))
    left.yaxis.set_minor_formatter(NullFormatter())
    left.set_xlabel('N_g, declared candidate-grid voxels of the verified checkpoints')
    left.set_ylabel('Added time per extraction (s)')
    left.set_title('a', loc='left', fontweight='bold')
    batch_styles = {'audited_only': ('-', 'o', 'Audited-only batches'), 'native_only': ('--', 's', 'Native-only batches')}
    pools = []
    for batch, (style, marker, name) in batch_styles.items():
        rows = [row for row in throughput.get('speedups', {}).get(batch, []) if tm.finite(row.get('S'))]
        pools += [row['workers'] for row in rows]
        right.plot([row['workers'] for row in rows], [row['S'] for row in rows], linestyle=style, marker=marker,
                   color='black', markersize=3.6, markerfacecolor='black' if batch == 'audited_only' else 'white', label=name)
        for row in rows:
            for value in row['S_by_pass'].values():
                if tm.finite(value):
                    right.plot(row['workers'], value, marker='_', color='grey', markersize=5, linestyle='none')
    top = max(pools or [12])
    right.plot([1, top], [1, top], linestyle=':', color='grey', label='Ideal S(W) = W')
    right.set_xticks([value for value in POOLS if value <= max(top, 1)])
    right.set_xlabel('Worker pool W')
    right.set_ylabel('Speedup S(W) = T(1)/T(W)')
    right.set_title('b', loc='left', fontweight='bold')
    right.legend(loc='upper left', frameon=False, handlelength=2.2)
    legend_axis.legend(handles, labels, loc='upper left', ncol=2, frameon=False, handlelength=2.6, columnspacing=1.5,
                       borderaxespad=0.)
    for axis in (left, right):
        axis.spines['top'].set_visible(False)
        axis.spines['right'].set_visible(False)
    fig.savefig(output/'F-E4.pdf', metadata={'CreationDate': None, 'ModDate': None, 'Producer': None, 'Creator': None})
    fig.savefig(output/'F-E4.png', dpi=600, metadata={'Software': None})
    texts = [text for text in fig.findobj(Text) if text.get_text()]
    sizes = sorted({round(text.get_fontsize(), 2) for text in texts})
    mathtext = sorted({text.get_text() for text in texts if text.get_text().count('$') >= 2})
    width_mm, height_mm = (value*25.4 for value in fig.get_size_inches())
    plt.close(fig)
    engines = sorted(encodings)
    distinct = len(engines) < 2 or (not set.intersection(*(encodings[engine]['markers'] for engine in engines))
                                    and not set.intersection(*(encodings[engine]['widths'] for engine in engines)))
    arms = e2_record.get('usable_by_arm', {})
    caption = (f'{LABEL} (a) Added time per extraction (audited minus native; median of the two measured pairs of each '
               'source) against N_g, the total declared candidate-grid voxels of the verified checkpoints read from the '
               'report, on log-log axes. Colour, line width and marker family: engine (PyRadiomics blue, thin lines, '
               'circle, square and upward triangle; MIRP orange, thick lines, diamond, pentagon and downward triangle); '
               'line style and marker within the family: workflow (solid identity, dashed linear 1.5 mm, dash-dot cubic '
               '2 mm); filled markers: Heart, open: Lung. Lines: OLS fits with a collection fixed effect, drawn at the mean '
               'collection effect; the legend gives each fitted slope with its 95 % source-bootstrap interval. Crosses: '
               'single-run E2 full-volume audited times (first attempts on AC power: '
               + (', '.join(f'{arm} {count}' for arm, count in arms.items()) or 'none read') +
               '), an upper bound on the added time, shown alongside and never pooled.'
               + (f' {hidden} source medians with a non-positive or missing added time are not shown.' if hidden else '')
               + ' (b) Speedup S(W) = T(1)/T(W) of the E4c batches (24 sources x 2 engines, cubic 2 mm), median of the '
               'valid batch makespans of two passes; ticks: single passes; dotted line: ideal speedup.'
               + (f' {status}' if status else ''))
    write_text(output/'F-E4_caption.txt', caption+'\n')
    return {'width_mm': width_mm, 'height_mm': height_mm, 'font_sizes_pt': sizes, 'minimum_font_pt': min(sizes) if sizes else None,
            'mathtext_texts': mathtext, 'engine_distinguishable_without_colour': distinct,
            'engine_encodings': {engine: {'markers': sorted(value['markers']), 'line_widths': sorted(value['widths'])}
                                 for engine, value in encodings.items()},
            'caption_first_sentence_is_label': caption.startswith(LABEL), 'files': ['F-E4.pdf', 'F-E4.png', 'F-E4_caption.txt']}


# ---------------------------------------------------------------- analysis

def timing_results(rows, slot_states, mixed_replicates, scaling_replicates):
    return {'groups': tm.group_summaries(rows, slot_states), 'states': tm.state_summaries(rows),
            'mixed': tm.mixed_model(rows, replicates=mixed_replicates),
            'scaling': tm.scaling(rows, replicates=scaling_replicates)}


def run_status(e4_dir):
    """The attempt's run record (or {}) and its status; an attempt with only a start record was interrupted."""
    if (e4_dir/'run_record.json').is_file():
        record = read_json(e4_dir/'run_record.json')
        return record, record.get('status')
    if (e4_dir/'run_record_start.json').is_file():
        return {}, 'no run record (start record only: the launcher ended without writing run_record.json)'
    return {}, 'no run record'


def failed_names(checks):
    return [name for name, value in checks.items() if not value]


def analyse(e4_dir=E4, output=None, e2_dirs=None, mixed_replicates=tm.MIXED_BOOTSTRAP_REPLICATES,
            scaling_replicates=tm.SCALING_BOOTSTRAP_REPLICATES, check_environment=True, e0b_dir=E0B):
    started = time.perf_counter()
    e4_dir = Path(e4_dir)
    output = Path(output) if output is not None else e4_dir/'analysis'
    # Every output is written to a staging folder that is renamed only when all outputs exist.
    staging = output.with_name(output.name+'.partial')
    if output.exists() or staging.exists():
        raise SystemExit('The analysis output folder, or an unfinished .partial folder, already exists; use a new folder.')
    environment = environment_check() if check_environment else {'checked': False}
    if check_environment and not environment['equal_to_freeze']:
        raise SystemExit('The analysis environment differs from ENV_TOOLS in the revision freeze record.')
    inputs = {}
    plan_dir = e4_dir/'plan'
    plan_record = read_json(plan_dir/'plan_record.json')
    for name in ('plan_record.json', 'timing_plan.json', 'timing_freeze.json', 'throughput_plan.json'):
        inputs[relative(plan_dir/name)] = sha256_file(plan_dir/name)
    for name in ('run_record_start.json', 'run_record.json'):
        if (e4_dir/name).is_file():
            inputs[relative(e4_dir/name)] = sha256_file(e4_dir/name)
    run_record, status = run_status(e4_dir)
    plan_sha, freeze_sha = sha256_file(plan_dir/'timing_plan.json'), sha256_file(plan_dir/'timing_freeze.json')
    freeze = read_json(plan_dir/'timing_freeze.json')
    plan_checks = {'timing_plan_bound': plan_record['timing_plan_sha256'] == plan_sha,
                   'timing_freeze_bound': plan_record['timing_freeze_sha256'] == freeze_sha,
                   'throughput_plan_bound': plan_record['throughput_plan_sha256'] == sha256_file(plan_dir/'throughput_plan.json'),
                   'freeze_binds_plan': freeze.get('plan_sha256') == plan_sha}
    plan = read_json(plan_dir/'timing_plan.json')
    throughput_plan = read_json(plan_dir/'throughput_plan.json')
    ledgers, records, slot_states, start_times = {}, [], [], {}
    for engine in ENGINES:
        ledger, rows, states, starts = timing_ledger(e4_dir/'timing'/engine, plan, plan_sha, freeze_sha, engine, inputs)
        ledgers[engine] = ledger
        records += rows
        slot_states += states
        start_times[engine] = starts
    monitor, intervals = monitor_intervals(e4_dir/'host_monitor.jsonl', inputs)
    rows = tm.pair_rows(records)
    for record, row in zip(records, rows):
        if monitor['present']:
            start = parse_utc(start_times.get(record['engine'], {}).get(record.get('slot')))
            wall = record.get('worker_wall_seconds')
            end = start+timedelta(seconds=float(wall)) if start is not None and tm.finite(wall) else None
            row['outside_python_overlap'] = overlaps(intervals, start, end)
        else:
            row['outside_python_overlap'] = None
    table = read_json(COMPLEXITY)
    inputs[relative(COMPLEXITY)] = sha256_file(COMPLEXITY)
    complexity = complexity_check(table)
    throughput_record, runs, jobs, job_starts = throughput_records(e4_dir/'throughput', throughput_plan, plan_record, inputs)
    run_overlap = ({run['run']: overlaps(intervals, parse_utc(run.get('started_utc')), parse_utc(run.get('finished_utc')))
                    for run in runs} if monitor['present'] else None)
    throughput = throughput_analysis(runs, jobs, job_starts, throughput_plan, run_overlap=run_overlap)
    if e2_dirs is None:
        e2_dirs = [RESULTS/arm for arm in E2_FULL_VOLUME_PLANS]
    e2_record, e2_rows = e2_records(e2_dirs, inputs)
    agreement = e0b_agreement(records, e0b_dir, inputs)
    primary = timing_results(rows, slot_states, mixed_replicates, scaling_replicates)
    audited_speedups = throughput.get('speedups', {}).get('audited_only', [])
    projections = tm.projections(primary['groups'], audited_speedups, throughput['memory_feasible_workers'])
    projections['full_volume'] = full_volume_projections(e2_rows, audited_speedups)
    projections['e2_records'] = e2_record

    # Sensitivity analysis (Section 9.1): power_compromised pairs and batches excluded.
    flagged = [row for row in rows if row['power_compromised'] is True]
    compromised_runs = [run['run'] for run in runs if run.get('power_compromised')]
    sensitivity = {'excluded_pairs': len(flagged), 'throughput_excluded_runs': compromised_runs,
                   'rule': 'pairs and E4c batches flagged power_compromised excluded (Section 9.1)'}
    sensitive_throughput = throughput
    if compromised_runs:
        sensitive_throughput = throughput_analysis(runs, jobs, job_starts, throughput_plan,
                                                   exclude=lambda run: run.get('power_compromised'), run_overlap=run_overlap)
        sensitivity['throughput'] = sensitive_throughput
    if flagged:
        kept = [row for row in rows if row['power_compromised'] is not True]
        sensitivity['timing'] = timing_results(kept, slot_states, mixed_replicates, scaling_replicates)
    if flagged or compromised_runs:
        timing_basis = sensitivity['timing'] if flagged else primary
        sensitivity['projections'] = tm.projections(timing_basis['groups'],
                                                    sensitive_throughput.get('speedups', {}).get('audited_only', []),
                                                    sensitive_throughput['memory_feasible_workers'])
    pairs_statement = ('Sensitivity analysis (Section 9.1): no pair was flagged power_compromised; it equals the primary '
                       'analysis.')
    batches_statement = ('Sensitivity analysis (Section 9.1): no E4c batch was flagged power_compromised; it equals the '
                         'primary analysis.')
    if not flagged:
        sensitivity['statement'] = pairs_statement
    if not compromised_runs:
        sensitivity['throughput_statement'] = batches_statement

    # Checks: integrity of every record, and completeness of the run.
    complexity_markdown_equal = COMPLEXITY_MARKDOWN.is_file() and \
        COMPLEXITY_MARKDOWN.read_text(encoding='utf-8') == complexity_markdown()
    code_vs_freeze = code_against_freeze(freeze)
    binding = run_record_binding(e4_dir, run_record)
    integrity = {'plan_record_binds_plans_and_freeze': all(plan_checks.values()),
                 'analysis_code_equals_e4_freeze': all(code_vs_freeze.values()),
                 'timing_ledgers_consistent': all(all(ledger['checks'].values()) for ledger in ledgers.values()
                                                  if ledger['present']),
                 'throughput_ledgers_consistent': all(throughput_record['checks'].values())
                 if throughput_record['present'] else True,
                 'run_record_binds_ledgers': all(binding.values()),
                 'complexity_table_verified': complexity['passed'],
                 'complexity_markdown_equals_rendering': complexity_markdown_equal}
    completeness = {'run_record_status_completed': status == 'completed',
                    'timing_ledgers_complete': all(ledger['present'] and ledger.get('summary_present')
                                                   and ledger.get('records') == ledger['planned']
                                                   for ledger in ledgers.values()),
                    'throughput_stage_completed': throughput_record.get('stage_status') == 'completed'}
    integrity_passed, complete = all(integrity.values()), all(completeness.values())
    checks_passed = integrity_passed and complete
    status_line = None
    if not checks_passed:
        status_line = ('Checks failed: '+'; '.join(
            part for part in (('integrity: '+', '.join(failed_names(integrity))) if not integrity_passed else None,
                              ('completeness: '+', '.join(failed_names(completeness))+f' (run status: {status})')
                              if not complete else None) if part)+'.')

    staging.mkdir(parents=True)
    results = {'T-E4.1': {'groups': primary['groups'], 'states': primary['states'], 'ledgers': ledgers,
                          'slot_final_states': slot_states, 'e0b_agreement': agreement},
               'T-E4.2': primary['mixed'], 'T-E4.3': {'cells': primary['scaling']},
               'T-E4.4': {'table': table, 'check': complexity}, 'T-E4.5': projections,
               'T-E4.6': {**throughput, 'records': throughput_record}}
    if flagged:
        results['T-E4.1']['sensitivity_power_compromised'] = {key: sensitivity['timing'][key] for key in ('groups', 'states')}
        results['T-E4.2']['sensitivity_power_compromised'] = sensitivity['timing']['mixed']
        results['T-E4.3']['sensitivity_power_compromised'] = {'cells': sensitivity['timing']['scaling']}
    if 'projections' in sensitivity:
        results['T-E4.5']['sensitivity_power_compromised'] = sensitivity['projections']
    if compromised_runs:
        results['T-E4.6']['sensitivity_power_compromised'] = sensitive_throughput
    order = [group['group'] for group in primary['groups']]
    texts = {'T-E4.1': table_1({**primary, 'slot_states': slot_states, 'e0b_agreement': agreement}),
             'T-E4.2': table_2(primary['mixed'], order), 'T-E4.3': table_3(primary['scaling']),
             'T-E4.4': table_4(table, complexity), 'T-E4.5': table_5(projections),
             'T-E4.6': table_6(throughput, throughput_record)}
    pairs_suffix = f', sensitivity analysis without the {len(flagged)} pairs flagged power_compromised'
    if flagged:
        texts['T-E4.1'] += '\n'+table_1({**sensitivity['timing'], 'slot_states': []}, suffix=pairs_suffix)
        texts['T-E4.2'] += '\n'+table_2(sensitivity['timing']['mixed'], order, suffix=pairs_suffix)
        texts['T-E4.3'] += '\n'+table_3(sensitivity['timing']['scaling'], suffix=pairs_suffix)
    else:
        for name in ('T-E4.1', 'T-E4.2', 'T-E4.3'):
            texts[name] += pairs_statement+'\n'
    if 'projections' in sensitivity:
        texts['T-E4.5'] += '\n'+table_5(sensitivity['projections'],
                                        suffix=f', sensitivity analysis without the {len(flagged)} pairs and '
                                               f'{len(compromised_runs)} E4c batches flagged power_compromised')
    else:
        texts['T-E4.5'] += pairs_statement+' '+batches_statement+'\n'
    if compromised_runs:
        texts['T-E4.6'] += '\n'+table_6(sensitive_throughput, suffix=f', sensitivity analysis without the '
                                                                     f'{len(compromised_runs)} batches flagged power_compromised')
    else:
        texts['T-E4.6'] += batches_statement+'\n'
    for name, value in results.items():
        write_text(staging/f'{name}.json', json.dumps(tm_json({'label': LABEL, 'footnote': footnote(),
                                                               'checks_passed': checks_passed, **value}),
                                                      indent=1, sort_keys=True, allow_nan=False)+'\n')
        write_text(staging/f'{name}.md', texts[name]+(status_line+'\n' if status_line else ''))
    figure_record = figure(primary['scaling'], throughput, e2_rows, e2_record, staging, status=status_line)
    summary = {'schema': 'radaccord-revision-e4-analysis-1', 'protocol_id': 'radaccord-revision-2026-12',
               'experiment': 'E4', 'label': LABEL, 'footnote': footnote(), 'attempt_folder': relative(e4_dir),
               'attempt': plan_record.get('attempt', 'first attempt'), 'run_status': status,
               'plan_checks': plan_checks, 'analysis_code_against_e4_freeze': code_vs_freeze,
               'run_record_binding': binding, 'timing_ledgers': ledgers, 'throughput_records': throughput_record,
               'complexity_check': complexity, 'complexity_markdown_equals_rendering': complexity_markdown_equal,
               'host_monitor': monitor, 'e0b_digest_agreement': agreement, 'e2_full_volume_records': e2_record,
               'sensitivity_power_compromised': sensitivity, 'figure': figure_record,
               'negative_result_indicators': negative_indicators(primary, throughput),
               'checks': {'integrity': integrity, 'completeness': completeness},
               'integrity_checks_passed': integrity_passed, 'run_complete': complete, 'checks_passed': checks_passed,
               'checks_statement': status_line}
    write_text(staging/'analysis.json', json.dumps(tm_json({**summary, 'results': results}), indent=1, sort_keys=True,
                                                   allow_nan=False)+'\n')
    record = {'schema': 'radaccord-revision-analysis-record-1', 'experiment': 'E4', 'label': LABEL,
              'written_utc': datetime.now(timezone.utc).isoformat(), 'runtime_seconds': time.perf_counter()-started,
              'environment': environment, 'interpreter_flags': {'isolated': bool(sys.flags.isolated),
                                                                'dont_write_bytecode': bool(sys.flags.dont_write_bytecode),
                                                                'utf8_mode': bool(sys.flags.utf8_mode)},
              'inputs_sha256': dict(sorted(inputs.items())),
              'code_sha256': {name: sha256_file(ROOT/name) for name in CODE_FILES},
              'code_equals_e4_freeze': code_vs_freeze,
              'complexity_markdown_equals_rendering': complexity_markdown_equal,
              'bootstrap': {'mixed_model': {'replicates': mixed_replicates, 'seed': tm.MIXED_BOOTSTRAP_SEED},
                            'scaling': {'replicates': scaling_replicates, 'seed': tm.SCALING_BOOTSTRAP_SEED}},
              'protocol_replicates': mixed_replicates == tm.MIXED_BOOTSTRAP_REPLICATES
              and scaling_replicates == tm.SCALING_BOOTSTRAP_REPLICATES,
              'outputs_sha256': {path.name: sha256_file(path) for path in sorted(staging.iterdir())},
              'integrity_checks_passed': integrity_passed, 'run_complete': complete, 'checks_passed': checks_passed}
    write_text(staging/'analysis_record.json', json.dumps(tm_json(record), indent=1, sort_keys=True, allow_nan=False)+'\n')
    staging.replace(output)
    return summary


def negative_indicators(primary, throughput):
    """Section 9.2 negative results, as found: departures of the slopes, speedup efficiency, added versus native time."""
    slopes = [{'engine': cell['engine'], 'workflow_kind': cell['workflow_kind'], 'model': name, 'predictor': predictor,
               'classification': slope['classification']}
              for cell in primary['scaling'] for name, model in cell['models'].items() if model.get('estimable')
              for predictor, slope in model['slopes'].items() if slope['classification'] != 'consistent_with_linear_cost']
    efficiency = [{'batch': row['batch'], 'workers': row['workers'], 'S': row['S'], 'efficiency': row['efficiency']}
                  for row in throughput.get('rows', [])]
    added = [{'group': group['group'], 'median_added_over_median_native':
              (group['source_medians']['added']['median']/group['source_medians']['native']['median']
               if tm.finite(group['source_medians']['added']['median']) and tm.finite(group['source_medians']['native']['median'])
               and group['source_medians']['native']['median'] > 0 else None)} for group in primary['groups']]
    return {'slopes_not_consistent_with_linear_cost': slopes, 'parallel_efficiency': efficiency,
            'added_relative_to_native': added,
            'note': 'Descriptive; no threshold is pre-specified for speedup or for added versus native time.'}


def tm_json(value):
    """JSON-safe copy: tuples to lists, numpy scalars to Python numbers, nonfinite numbers to None."""
    import numpy as np
    if isinstance(value, dict):
        return {str(key): tm_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [tm_json(item) for item in (sorted(value, key=str) if isinstance(value, set) else value)]
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return float(value) if math.isfinite(float(value)) else None
    if isinstance(value, np.ndarray):
        return tm_json(value.tolist())
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def attempt_folder(path):
    """--e4-dir: results/revision_2026_12/E4 or one of its technical_retry_N folders."""
    path = Path(path).resolve()
    if path == E4.resolve() or (path.parent == E4.resolve() and re.fullmatch(r'technical_retry_[1-9][0-9]*', path.name)):
        return path
    raise SystemExit('--e4-dir must be results/revision_2026_12/E4 or results/revision_2026_12/E4/technical_retry_N.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--e4-dir', type=Path, default=E4,
                        help='the E4 attempt folder (default: the first attempt, results/revision_2026_12/E4)')
    parser.add_argument('--e2-full-volume', action='append', type=Path,
                        help='public E2 arm folder (E2a, E2b or E2c) of single-run full-volume ledgers (default: all three)')
    args = parser.parse_args(argv)
    summary = analyse(e4_dir=attempt_folder(args.e4_dir), e2_dirs=args.e2_full_volume)
    print(json.dumps({'checks_passed': summary['checks_passed'], 'checks_statement': summary['checks_statement'],
                      'figure': summary['figure']}, indent=1))


if __name__ == '__main__':
    main()
