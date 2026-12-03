"""E5 analysis: standalone validation versus runtime interception (REVISION_PROTOCOL.md Section 10.5).

Runs in ENV_TOOLS (numpy.percentile, method linear). Reads the public E5 records of every attempt
(results/revision_2026_12/E5/ and any technical_retry_<n>/ inside it), the private native vectors
(REVPRIV/E5/.../vectors/, REVPRIV/E0b/vectors/), the public E0b ledgers and gate, the frozen coverage ledgers
and, read only, the private two-scenario dispatch-test record VAL/work/mirp_native_coverage_development.json.
Inputs are hash-checked: the plan record and partner map against the run metadata; the native vectors against
their ledger values; the E0b gate record against the SHA-256 recorded at launch and each E0b ledger against
the SHA-256 in that gate record (the analysis refuses on a difference); the frozen ledgers and the dispatch
record against Appendix C.

Before analysing, main() refuses unless every attempt has its run record (written by the launcher or by
--close-out), the interpreter is ENV_TOOLS with the inventory of the revision freeze (Section 12), the
analysis code (this file and e5_common.py) equals the SHA-256 values in the first attempt's run record
(Section 1.4; otherwise a DEVIATIONS.md entry must be named with --deviation) and the output folder
results/revision_2026_12/E5/analysis/ does not exist yet. The checks are recorded in e5_analysis.json.

Definitions (fixed before execution; stated in the plan record as analysis_rules and E5_INTERPRETATIONS):
  * attempts: a planned pair takes the record of the first attempt where one exists, otherwise that of the
    earliest technical retry that has one (labelled, with its first-attempt state); a final ledger line cut
    short is reported and its pair is started_without_record; any other line that does not parse refuses;
  * final state of each of the 1,224 planned pairs (Section 1.5 item 1): completed, failed (reason code),
    timeout, started_without_record, unstarted or not_constructible;
  * activity: from the harness's per-arm injection records (an element or geometry field of a perturbed
    argument differs, determined independently of RadAccord); active means active in both arms, and a
    pair whose arms disagree is 'inconsistent', listed and never counted as active; 'unknown' when no
    injection-point change or call is recorded (the worker ended before it, or never ran); not_constructible
    pairs are reported apart;
  * denominator (Sections 0.4 and 10.3): per cell, the active pairs plus every pair of P1a-P7 that did not
    complete and whose activity was not observed (failed before the injection point, timeout,
    started_without_record, unstarted), the latter counted as INT = F and flagged activity_not_observed;
    observed-inactive, arm-inconsistent and not_constructible pairs, and completed pairs without any
    injection call (listed as anomalies), are outside it; the recorded-active-only figures are reported too;
  * INT verdict (Section 10.4): status of the feature-input checkpoint of the audited arm
    (PyRadiomics feature_input:original, MIRP original_feature_input), aggregated over its entries as
    radaccord.evidence.overall_status; F (no verdict) when the pair did not complete;
  * SPV verdict (Section 10.4): PyRadiomics, the e5_spv.py unit of the slot (identity: input files against
    the retained source; resampled: externalised resampling, G when the externalised-route gate or the
    save round trip failed), computed once per slot x workflow and used for every perturbation; MIRP, the
    status of original_image_export_after_extraction of the audited arm of the same pair (F when the pair
    did not complete);
  * primary endpoint: among the denominator pairs of slots that passed the P0 gate, per engine x collection
    x workflow x perturbation (and per engine x workflow and engine x workflow x perturbation class), the
    SPV x INT cross-tabulation, the proportion detected only by interception (INT = V and SPV != V, over the
    denominator; Section 10.5), broken down into SPV S, I or U and SPV without a verdict (F, G), and the INT
    decidability rate (S + V) / (S + V + I + U), with (S + V) / denominator alongside; each engine's P0 gate
    status (n/72) on every row; a sensitivity cross-tabulation including the slots that failed the P0 gate;
  * P0 gate: every P0 slot reproduces the frozen ledger record in every field E0 compares (descriptor,
    completion, exact preservation, native and observed output digests and comparison details, report
    feature digests, pair state, declarations, checker source hashes, every checkpoint field except
    durations, source digests, constructed tasks) and in the full record (durations, memory and
    revision-only fields excluded), its stored native vectors equal the E0b vectors of the slot in both
    arms, and the P0 hooks were inactive at every call. Each slot's status is reproduced, not_reproduced,
    p0_failed (a record without completion) or p0_absent (no record). The perturbation pairs of a slot
    whose P0 is not reproduced are excluded from the primary cross-tabulation, the feature impact and the
    P7 endpoint (counted per cell and listed), and enter the sensitivity cross-tabulation;
  * feature impact (secondary): |f_pert - f_P0| / IQR_f with audited-arm values of the same slot, for every
    completed pair of a slot that passed the P0 gate, whatever its activity (the activity class is kept per
    pair, and active pairs are summarised separately); IQR_f over the usable E0b spread units of the
    collection x engine x workflow group (audited arm), numpy percentile method linear, a group with other
    than the expected 12 units flagged; features: the 107 PyRadiomics values, the MIRP columns of Section 1.5
    item 8. Special cases as in E1: zero IQR, IQR not computable (a nonfinite or missing spread value) and
    nonfinite f_P0 are excluded from the denominator and listed; a nonfinite or missing f_pert with a
    finite f_P0 counts as above 0.10 IQR and is listed. Reported as the fraction of features > 0.10 IQR;
  * P7 endpoint: the shape-dispatch verdict over the same denominator and the shape-feature impact
    (PyRadiomics *_shape_* features) over every completed P7 pair, with the impact on the other features;
  * expected structure: the PyRadiomics resampled tie slots are those of the frozen ledger whose
    feature_input:original is unavailable with reason roi_crop_depends_on_ambiguous_membership (33 expected);
    per perturbation, the completed resampled pairs with INT = U are compared with that set slot by slot;
  * negative results listed individually (Section 10.5): an active perturbation (P1a-P6) whose INT verdict
    is satisfied; a P0 slot that does not reproduce (and, separately, a P0 that failed or is absent); an SPV
    verdict that changes under a perturbation (MIRP export state against P0; for PyRadiomics, whose SPV is
    computed once, any change of the loaded-input or shape-dispatch evidence against P0, which would mean the
    standalone check's input changed); evidence-level changes are listed as well;
  * existing-evidence rows, labelled "frozen records; not re-run": the 12 PyRadiomics Lung CT coverage
    violations at feature_input:original (frozen ledger), the two-scenario dispatch test (1287 and 990
    violating voxels; its scenario entries are located by the test name wherever the record nests them,
    and the numbers of entries and scenarios found are reported) and the frozen constructed restoration
    tasks (24/24 sources per engine).

Outputs (public, path-free, labelled), in the new folder results/revision_2026_12/E5/analysis/:
e5_analysis.json, T-E5.1.json, T-E5.1*.csv, T-E5.2.json, T-E5.2*.csv, T-E5.3.json, T-E5.3*.csv.

    python -I -B -X utf8 scripts/revision_2026_12/analysis/e5_analysis.py --roots <REVPRIV/roots.json>
        [--deviation D<n>]
"""
import argparse
from collections import Counter
import copy
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import e5_common as common  # noqa: E402
from e5_common import (INT_CATEGORIES, INT_CHECKPOINT, LETTERS, MIRP_EXPORT_CHECKPOINT,  # noqa: E402
                       PERTURBATION_CLASSES, SPV_CATEGORIES)

ROOT = common.ROOT
SCHEMA = 'radaccord-revision-e5-analysis-1'
EVIDENCE_LABEL = 'frozen records; not re-run'
RUN_SPECIFIC = [('worker_wall_seconds',), ('report', 'elapsed_seconds'),
                ('pair_peak_memory_before', 'bytes'), ('pair_peak_memory_after', 'bytes')]
REVISION_ONLY = ('native_vectors', 'revision_environment', 'revision_imports', 'revision_worker_window',
                 'revision_perturbation', 'revision_memory_watchdog', 'revision_e4_session')
SLOT_FIELDS = ('slot', 'mode', 'input_id', 'source_kind', 'modality', 'engine', 'workflow',
               'collection', 'repeat', 'order', 'config_sha256')
OBSERVED_FIELDS = ('frame_sha256', 'image_sha256', 'affine_sha256', 'selected_roi_sha256',
                   'shape', 'selected_voxels', 'source_dtype')
ADAPTER_ONLY_CHECK_FIELDS = ('checkpoint', 'observed', 'changed_declared_setting_keys', 'missing_declared_setting_keys',
                             'declared_bounding_box', 'observed_bounding_box', 'bounding_box_status')
DISPATCH_TEST = 'test_dispatch_observer_detects_input_fault_hidden_by_clean_export'
DISPATCH_SOURCES = ('radaccord/mirp.py', 'radaccord/numerics.py', 'radaccord/operators.py', 'tests/test_mirp.py')
P0_POINTS = {'pyradiomics': ['internal_shape_crop', 'feature_input'], 'mirp': ['feature_input']}
NOT_COMPLETED = ('failed', 'timeout', 'started_without_record', 'unstarted')
GATE_STATUSES = ('reproduced', 'not_reproduced', 'p0_failed', 'p0_absent')


# ------------------------------------------------------------------ small helpers

def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path):
    path = Path(path)
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def read_ledger(path, name):
    """common.ledger_or_empty; a damaged ledger (a line other than the last that does not parse) refuses."""
    try:
        return common.ledger_or_empty(path)
    except ValueError:
        raise SystemExit(f'The ledger {name} is damaged (a line other than the last does not parse); the analysis '
                         'refuses.')


def strip(record):
    record = copy.deepcopy(record)
    for key in REVISION_ONLY:
        record.pop(key, None)
    for path in RUN_SPECIFIC:
        node = record
        for key in path[:-1]:
            node = node.get(key) if isinstance(node, dict) else None
            if node is None:
                break
        if isinstance(node, dict):
            node.pop(path[-1], None)
    return record


def deep_diff(a, b, path='$'):
    if type(a) is not type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float))
                                       and not isinstance(a, bool) and not isinstance(b, bool)):
        yield path, a, b
        return
    if isinstance(a, dict):
        for key in sorted(a.keys() | b.keys()):
            if key not in a or key not in b:
                yield f'{path}.{key}', a.get(key, '<absent>'), b.get(key, '<absent>')
            else:
                yield from deep_diff(a[key], b[key], f'{path}.{key}')
    elif isinstance(a, list):
        if len(a) != len(b):
            yield f'{path}[len]', len(a), len(b)
        for index, (x, y) in enumerate(zip(a, b)):
            yield from deep_diff(x, y, f'{path}[{index}]')
    elif a != b or type(a) is not type(b):
        yield path, a, b


def checkpoints(record):
    return {item['checkpoint']: item for item in (record.get('report') or {}).get('checkpoints', [])}


def decode(value):
    """Independent decoder of the lossless value form written by the revision harness."""
    if isinstance(value, dict):
        if set(value) == {'nonfinite'}:
            return float(value['nonfinite'])
        if 'ndarray' in value:
            return decode(value['values'])
        raise ValueError('unsupported stored value')
    if isinstance(value, list):
        return [decode(item) for item in value]
    return value


def number(value):
    """A stored scalar as float; None if it is not a real scalar (strings, arrays with elements, booleans)."""
    value = decode(value)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def family(engine, name):
    if engine == 'pyradiomics':
        parts = name.split('_')
        return parts[1] if len(parts) > 2 else 'other'
    return name.split('_', 1)[0]


def letter(state):
    return LETTERS.get(state, 'U') if state is not None else 'F'


def percentile_summary(values):
    values = [float(value) for value in values if value is not None]
    if not values:
        return {'n': 0, 'median': None, 'min': None, 'max': None, 'q1': None, 'q3': None}
    q1, median, q3 = np.percentile(np.asarray(values, dtype=float), [25, 50, 75], method='linear')
    return {'n': len(values), 'median': float(median), 'min': min(values), 'max': max(values),
            'q1': float(q1), 'q3': float(q3)}


def rate(numerator, denominator):
    return numerator/denominator if denominator else None


# ------------------------------------------------------------------ context and guards

def protocol_twin():
    freeze = json.loads((common.PROTOCOL_DIR/'revision_freeze.json').read_text(encoding='utf-8'))
    relative = 'protocol/revision_2026-12/revision_protocol.json'
    if common.sha256_file(ROOT/relative) != freeze['protocol_files_sha256'][relative]:
        raise SystemExit('The protocol twin differs from the revision freeze.')
    return json.loads((ROOT/relative).read_text(encoding='utf-8'))


def real_context(roots_path):
    roots = json.loads(Path(roots_path).read_text(encoding='utf-8'))
    twin = protocol_twin()
    groups = twin['appendix_C_input_hashes']['C.1_frozen_repository_files']['groups']
    hashes = {entry['path']: entry['sha256'] for group in groups.values() for entry in group['files']}
    other = twin['appendix_C_input_hashes']['C.6_other_recorded_files']
    dispatch = next(entry['sha256'] for entry in other if entry['file'] == 'VAL/work/mirp_native_coverage_development.json')
    revpriv = Path(roots['roots']['REVPRIV'])
    return {'public_base': ROOT/'results'/'revision_2026_12'/'E5', 'private_base': revpriv/'E5',
            'e0b_public': ROOT/'results'/'revision_2026_12'/'E0b', 'e0b_vectors': revpriv/'E0b'/'vectors',
            'e0b_gate_sha256': None,
            'frozen_coverage': ROOT/'results'/'prospective_coverage',
            'frozen_ledger_sha256': {engine: hashes[f'results/prospective_coverage/{engine}/cases.jsonl']
                                     for engine in common.ENGINES},
            'dispatch_record': Path(roots['roots']['VAL'])/'work'/'mirp_native_coverage_development.json',
            'dispatch_record_name': 'VAL/work/mirp_native_coverage_development.json',
            'dispatch_record_sha256': dispatch, 'checker_root': ROOT,
            'output_dir': ROOT/'results'/'revision_2026_12'/'E5'/'analysis',
            'expected': {'spread_units_per_group': 12, 'pyradiomics_resampled_tie_slots': 33,
                         'frozen_coverage_violations': 12, 'restoration_sources_per_engine': 24,
                         'dispatch_violating_voxels': [1287, 990], 'pairs': 1224, 'spv_units': 72}}


def run_records(ctx):
    """Every attempt must have its run record (written by the launcher or by --close-out); their SHA-256."""
    records, missing = {}, []
    for _, label, public, _ in common.existing_attempts(ctx['public_base'], ctx['private_base']):
        path = public/'run_record.json'
        if path.is_file():
            records[label] = {'sha256': common.sha256_file(path), 'record': json.loads(path.read_text(encoding='utf-8'))}
        else:
            missing.append(label)
    return records, missing


def environment_check():
    """Section 12 and 1.3: the analysis interpreter is ENV_TOOLS with the inventory of the revision freeze,
    re-recorded now with the freeze probe of revision_harness.py (read without importing it)."""
    constants = common.harness_constants({'INVENTORY_PROBE', 'REVISION_FREEZE_SHA256'})
    probe = constants['INVENTORY_PROBE']
    freeze_path = common.PROTOCOL_DIR/'revision_freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory(prefix='radaccord_inventory_') as cwd:
        process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-c', probe], cwd=cwd, check=True,
                                 capture_output=True, text=True, encoding='utf-8')
    record = json.loads(process.stdout)
    expected = freeze['environment_inventories_at_freeze']['ENV_TOOLS']
    return {'environment': 'ENV_TOOLS', 'python': record['python'], 'n_packages': record.get('n_packages'),
            'inventory_sha256': record['inventory_sha256'], 'numpy_version': np.__version__,
            'inventory_probe_sha256': common.sha256_bytes(probe.encode('utf-8')),
            'revision_freeze_sha256_equal': common.sha256_file(freeze_path) == constants['REVISION_FREEZE_SHA256'],
            'equal_to_freeze': record['python'] == expected['python']
                               and record['inventory_sha256'] == expected['inventory_sha256']}


def code_check(run_record, deviation=None):
    """Section 1.4: the analysis code equals the SHA-256 values in the first attempt's run record, unless a recorded
    deviation is named."""
    recorded = (run_record or {}).get('code_files_sha256') or {}
    observed = {relative: common.sha256_file(ROOT/relative) for relative in common.ANALYSIS_CODE}
    differs = [relative for relative in common.ANALYSIS_CODE if recorded.get(relative) != observed[relative]]
    recorded_deviation = None
    if differs and deviation:
        text = (common.PROTOCOL_DIR/'DEVIATIONS.md').read_text(encoding='utf-8')
        recorded_deviation = re.search(rf'^### {re.escape(deviation)}:', text, re.MULTILINE) is not None
    return {'observed': observed, 'recorded_in_run_record': {relative: recorded.get(relative)
                                                            for relative in common.ANALYSIS_CODE},
            'analysis_code_equals_committed_at_start': not differs, 'differs': differs,
            'deviation': deviation if differs else None, 'deviation_recorded': recorded_deviation,
            'passed': not differs or bool(recorded_deviation)}


def guards(ctx, deviation=None):
    """The conditions main() requires before analysing; raises SystemExit, writing nothing, if one fails."""
    records, missing = run_records(ctx)
    if missing:
        raise SystemExit('No run record for the E5 attempt(s) ' + ', '.join(missing) + '; the analysis runs only after '
                         'every attempt has ended (close out an interrupted attempt with run_e5.py --close-out).')
    environment = environment_check()
    if not (environment['equal_to_freeze'] and environment['revision_freeze_sha256_equal']):
        raise SystemExit('The analysis interpreter is not ENV_TOOLS with the inventory of the revision freeze, or the '
                         'revision freeze record differs.')
    code = code_check(records['first']['record'], deviation)
    if not code['passed']:
        raise SystemExit('The analysis code differs from the SHA-256 recorded in run_record.json; record a deviation in '
                         'DEVIATIONS.md and name it with --deviation.')
    if Path(ctx['output_dir']).exists():
        raise SystemExit('The E5 analysis folder already exists; the analysis never overwrites its outputs.')
    return {'run_records_sha256': {label: value['sha256'] for label, value in records.items()},
            'environment': environment, 'code': code}


# ------------------------------------------------------------------ loading

def load_plan(ctx):
    plan_path, metadata_path = ctx['public_base']/'plan.json', ctx['public_base']/'run_metadata.json'
    plan, metadata = read_json(plan_path), read_json(metadata_path)
    if plan is None or metadata is None:
        raise SystemExit('The E5 plan record or run metadata is missing.')
    partner_path = ctx['public_base']/'partner_map.json'
    checks = {'plan_sha256_equals_run_metadata': common.sha256_file(plan_path) == metadata.get('plan_sha256'),
              'partner_map_sha256_equals_run_metadata':
                  partner_path.is_file() and common.sha256_file(partner_path) == metadata.get('partner_map_sha256'),
              'partner_map_sha256_equals_plan':
                  partner_path.is_file() and common.sha256_file(partner_path) == plan['inputs']['partner_map']['sha256'],
              'partner_map_equals_plan_partners':
                  partner_path.is_file() and read_json(partner_path) == plan['partners']['map'],
              'plan_counts_consistent': plan['counts']['pairs'] == len(plan['pairs'])
                                        and plan['counts']['spv_units'] == len(plan['spv_units'])}
    expected = ctx.get('expected', {})
    if 'pairs' in expected:
        checks['pairs_planned_as_protocol'] = len(plan['pairs']) == expected['pairs']
    if 'spv_units' in expected:
        checks['spv_units_planned_as_protocol'] = len(plan['spv_units']) == expected['spv_units']
    for number, label, public, _ in common.existing_attempts(ctx['public_base'], ctx['private_base'])[1:]:
        retry_metadata = read_json(public/'run_metadata.json') or {}
        checks[f'{label}.plan_sha256_equals_first_attempt'] = retry_metadata.get('plan_sha256') == metadata.get(
            'plan_sha256')
        checks[f'{label}.partner_map_sha256_equals_first_attempt'] = retry_metadata.get('partner_map_sha256') == \
            metadata.get('partner_map_sha256')
    return plan, metadata, checks


def controller_checks(plan, engine, perturbation, base, rows, metadata, summary, slots_file, planned):
    options = ((metadata or {}).get('revision') or {}).get('options') or {}
    checks = {'output_present': base.is_dir(), 'summary_present': summary is not None}
    if metadata is not None:
        checks.update(
            plan_sha256=metadata.get('plan_sha256') == plan['inputs']['coverage_plan']['sha256'],
            freeze_sha256=metadata.get('freeze_sha256') == plan['inputs']['coverage_freeze']['sha256'],
            harness_sha256=(metadata.get('revision') or {}).get('harness_sha256') == plan['inputs']['harness']['sha256'],
            perturbation_option=options.get('perturbation') == perturbation,
            partner_map_option=options.get('partner_map_sha256') == (
                plan['inputs']['partner_map']['sha256'] if perturbation == 'P5' else None),
            label_option=options.get('label') == 1,
            environment=((metadata.get('revision') or {}).get('environment') or {}).get('environment')
            == common.ENGINES[engine],
            vectors_retained=(metadata.get('revision') or {}).get('native_vectors_retained') is True,
            timeout_seconds=(metadata.get('revision') or {}).get('timeout_seconds_per_pair')
            == plan['execution']['timeout_seconds_per_pair'])
    if slots_file is not None:
        checks['planned_slots_equal_plan'] = [
            {key: slot[key] for key in ('slot', 'input_id', 'collection', 'modality', 'workflow', 'config_sha256',
                                        'order')} for slot in slots_file] == \
            [{key: pair[key] for key in ('slot', 'input_id', 'collection', 'modality', 'workflow', 'config_sha256',
                                         'order')} for pair in planned]
    slots = [row.get('slot') for row in rows]
    checks['no_duplicate_records'] = len(slots) == len(set(slots))
    by_slot = {row.get('slot'): row for row in rows}
    checks['records_match_plan'] = all(
        all(by_slot[pair['slot']].get(key) == pair[key] for key in ('input_id', 'workflow', 'config_sha256', 'order'))
        for pair in planned if pair['slot'] in by_slot)
    return checks


def load_controller(ctx, plan, engine, perturbation, attempts):
    """Effective records of one controller over every attempt: a pair takes the first attempt's record where one
    exists, otherwise the record of the earliest technical retry that has one."""
    planned = [pair for pair in plan['pairs'] if pair['engine'] == engine and pair['perturbation'] == perturbation]
    by_slot, source, vector_dirs, started, checks, ledgers = {}, {}, {}, set(), {}, {}
    first_started, metadata_first, summary_first = set(), None, None
    for number, label, public, private in attempts:
        base = public/engine/perturbation
        if number > 0 and not base.exists():
            continue
        name = f'{label} {engine}/{perturbation}'
        rows, info = read_ledger(base/'cases.jsonl', name)
        starts, start_info = read_ledger(base/'attempt_starts.jsonl', name+' attempt starts')
        metadata, summary = read_json(base/'run_metadata.json'), read_json(base/'summary.json')
        attempt_checks = controller_checks(plan, engine, perturbation, base, rows, metadata, summary,
                                           read_json(base/'planned_slots.json'), planned)
        for key, value in attempt_checks.items():
            checks[key if number == 0 else f'{label}.{key}'] = value
        ledgers[label] = {'records': info['records'], 'attempt_starts': start_info['records'],
                          'truncated_final_line': info['truncated_final_line'], 'present': info['present']}
        attempt_started = {row.get('slot') for row in starts}
        if number == 0:
            first_started, metadata_first, summary_first = attempt_started, metadata, summary
        for row in rows:
            slot = row.get('slot')
            if slot not in by_slot:
                by_slot[slot] = row
                source[slot] = label
                vector_dirs[slot] = private/'vectors'/engine/perturbation
        started |= attempt_started
    first_state = {pair['slot']: ('started_without_record' if pair['slot'] in first_started else 'unstarted')
                   for pair in planned if source.get(pair['slot'], 'first') != 'first'}
    return {'planned': planned, 'by_slot': by_slot, 'source': source, 'vector_dirs': vector_dirs, 'started': started,
            'first_attempt_state': first_state, 'metadata': metadata_first, 'summary': summary_first, 'checks': checks,
            'ledgers': ledgers}


def load_vector(directory, record):
    """The stored native vectors of a ledger record; None unless the file SHA-256 equals the ledger value, the
    stored identity equals the record's slot and both arms are present."""
    info = (record or {}).get('native_vectors') or {}
    if not info.get('completed'):
        return None, 'no_vectors'
    path = Path(directory)/info['file']
    if not path.is_file():
        return None, 'file_missing'
    data = path.read_bytes()
    if common.sha256_bytes(data) != info.get('sha256'):
        return None, 'sha256_mismatch'
    payload = json.loads(data.decode('utf-8'))
    if any(payload.get(key) != record.get(key) for key in ('engine', 'slot', 'input_id', 'workflow', 'config_sha256')):
        return None, 'identity_mismatch'
    if set(payload.get('arms', {})) != {'A', 'B'}:
        return None, 'arms_missing'
    return payload, None


def arm_values(engine, payload, arm='B'):
    """Encoded feature values of one arm: PyRadiomics entries; MIRP feature columns (Section 1.5 item 8)."""
    body = payload['arms'][arm]
    if body['kind'] == 'mapping':
        return {key: value for key, value in body['entries']}
    if len(body['rows']) != 1:
        raise ValueError('A MIRP table with other than one row.')
    return {name: value for name, value in zip(body['columns'], body['rows'][0])
            if name.startswith(common.MIRP_FEATURE_PREFIXES)}


def arm_text(payload, arm):
    return common.canonical({key: value for key, value in payload['arms'][arm].items() if key != 'role'})


def load_spv(ctx, plan, attempts):
    by_slot, source, started, checks, ledgers, vectors_ok = {}, {}, set(), {}, {}, []
    metadata_first = summary_first = None
    first_started = set()
    for number, label, public, private in attempts:
        base = public/'spv'
        if number > 0 and not base.exists():
            continue
        rows, info = read_ledger(base/'cases.jsonl', f'{label} spv')
        starts, start_info = read_ledger(base/'attempt_starts.jsonl', f'{label} spv attempt starts')
        metadata, summary = read_json(base/'run_metadata.json'), read_json(base/'summary.json')
        attempt_checks = {'output_present': base.is_dir(), 'summary_present': summary is not None}
        if metadata is not None:
            attempt_checks.update(
                plan_sha256=metadata.get('plan_sha256') == plan['inputs']['coverage_plan']['sha256'],
                freeze_sha256=metadata.get('freeze_sha256') == plan['inputs']['coverage_freeze']['sha256'],
                module_sha256=metadata.get('module_sha256') == plan['inputs']['spv_module']['sha256'],
                harness_sha256=metadata.get('harness_sha256') == plan['inputs']['harness']['sha256'],
                environment=(metadata.get('environment') or {}).get('environment') == common.ENGINES['pyradiomics'],
                private_manifest_sha256=metadata.get('private_inputs_sha256')
                == plan['inputs']['private_manifest']['sha256'])
        attempt_by_slot = {row.get('slot'): row for row in rows}
        attempt_checks['no_duplicate_records'] = len(attempt_by_slot) == len(rows)
        attempt_checks['records_match_plan'] = all(
            all(attempt_by_slot[unit['slot']].get(key) == unit[key] for key in ('input_id', 'workflow', 'config_sha256'))
            for unit in plan['spv_units'] if unit['slot'] in attempt_by_slot)
        for unit in plan['spv_units']:
            row = attempt_by_slot.get(unit['slot'])
            info_vectors = (row or {}).get('vectors')
            if info_vectors:
                path = private/'spv'/'vectors'/info_vectors['file']
                vectors_ok.append(path.is_file() and common.sha256_file(path) == info_vectors.get('sha256'))
        for key, value in attempt_checks.items():
            checks[key if number == 0 else f'{label}.{key}'] = value
        ledgers[label] = {'records': info['records'], 'attempt_starts': start_info['records'],
                          'truncated_final_line': info['truncated_final_line'], 'present': info['present']}
        attempt_started = {row.get('slot') for row in starts}
        if number == 0:
            first_started, metadata_first, summary_first = attempt_started, metadata, summary
        for slot, row in attempt_by_slot.items():
            if slot not in by_slot:
                by_slot[slot], source[slot] = row, label
        started |= attempt_started
    checks['spv_vector_files_verified'] = all(vectors_ok)
    first_state = {unit['slot']: ('started_without_record' if unit['slot'] in first_started else 'unstarted')
                   for unit in plan['spv_units'] if source.get(unit['slot'], 'first') != 'first'}
    return {'by_slot': by_slot, 'source': source, 'started': started, 'first_attempt_state': first_state,
            'metadata': metadata_first, 'summary': summary_first, 'checks': checks, 'ledgers': ledgers}


# ------------------------------------------------------------------ P0 gate

def without_durations(item):
    return {key: value for key, value in (item or {}).items() if 'seconds' not in key}


def canonical_or_none(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def p0_slot_checks(frozen, observed):
    """The fields E0 compares (Section 5) and full-record identity, P0 record against the frozen record."""
    fr, ob = frozen.get('report', {}), observed.get('report', {})
    fc, oc = checkpoints(frozen), checkpoints(observed)
    return {
        'descriptor_identical': all(frozen.get(key) == observed.get(key) for key in SLOT_FIELDS),
        'completed_identical': frozen.get('completed') is True and observed.get('completed') is True,
        'exact_preservation_identical': frozen.get('native_values_unchanged') is True
                                        and observed.get('native_values_unchanged') is True,
        'native_output_digest_identical': frozen.get('baseline_values') == observed.get('baseline_values'),
        'observed_output_digest_identical': frozen.get('observed_values') == observed.get('observed_values'),
        'report_feature_digest_identical': fr.get('feature_values') == ob.get('feature_values')
                                           and fr.get('feature_tables') == ob.get('feature_tables'),
        'pair_state_identical': fr.get('status') == ob.get('status'),
        'checkpoint_names_identical': [item['checkpoint'] for item in fr.get('checkpoints', [])]
                                      == [item['checkpoint'] for item in ob.get('checkpoints', [])],
        'checkpoint_states_identical': fc.keys() == oc.keys()
                                       and all(fc[name].get('status') == oc[name].get('status') for name in fc),
        'observed_input_digests_identical': fc.keys() == oc.keys() and all(
            {key: fc[name].get('observed', {}).get(key) for key in OBSERVED_FIELDS}
            == {key: oc[name].get('observed', {}).get(key) for key in OBSERVED_FIELDS} for name in fc),
        'source_digests_identical': fr.get('source') == ob.get('source'),
        'constructed_tasks_identical': frozen.get('constructed_tasks') == observed.get('constructed_tasks'),
        'comparison_details_identical': frozen.get('comparison_details') == observed.get('comparison_details'),
        'declarations_identical': canonical_or_none(fr.get('declarations')) == canonical_or_none(ob.get('declarations')),
        'checker_source_identical': (fr.get('checker') or {}).get('source_sha256') is not None
                                    and (fr.get('checker') or {}).get('source_sha256')
                                    == (ob.get('checker') or {}).get('source_sha256'),
        'checkpoint_fields_identical': [without_durations(item) for item in fr.get('checkpoints', [])]
                                       == [without_durations(item) for item in ob.get('checkpoints', [])],
        'full_record_identical_excluding_run_specific': not any(True for _ in deep_diff(strip(frozen), strip(observed)))}


def p0_hooks_inactive(engine, record):
    perturbation = record.get('revision_perturbation') or {}
    arms = perturbation.get('arms') or {}
    calls = [call for arm in ('A', 'B') for call in (arms.get(arm) or {}).get('calls', [])]
    return (perturbation.get('id') == 'P0' and perturbation.get('constructible') is True
            and perturbation.get('active') is False
            and all([call.get('point') for call in (arms.get(arm) or {}).get('calls', [])] == P0_POINTS[engine]
                    for arm in ('A', 'B'))
            and all(call.get('image_elements_changed') == 0 and call.get('mask_elements_changed') == 0
                    and not call.get('geometry_fields_changed') and call.get('active') is False for call in calls))


def p0_gate(ctx, controllers, frozen, e0b):
    rows, by_engine = [], {}
    for engine in common.ENGINES:
        control = controllers.get((engine, 'P0'))
        if control is None:
            continue
        statuses = Counter()
        for pair in control['planned']:
            slot = pair['slot']
            record = control['by_slot'].get(slot)
            state, reason = common.final_state(record, slot in control['started'])
            reference, e0b_record = frozen[engine].get(slot, {}), e0b['records'][engine].get(slot, {})
            row = {'engine': engine, 'slot': slot, 'input_id': pair['input_id'], 'collection': pair['collection'],
                   'workflow': pair['workflow'], 'p0_final_state': state, 'p0_reason_code': reason,
                   'attempt': control['source'].get(slot)}
            if record is None:
                row.update(gate_pass=False, gate_status='p0_absent', record_present=False)
            elif record.get('completed') is not True:
                row.update(gate_pass=False, gate_status='p0_failed', record_present=True)
            if record is None or record.get('completed') is not True:
                statuses[row['gate_status']] += 1
                rows.append(row)
                continue
            checks = p0_slot_checks(reference, record)
            differences = [{'path': path, 'frozen': a, 'p0': b}
                           for path, a, b in deep_diff(strip(reference), strip(record))]
            payload, problem = load_vector(control['vector_dirs'][slot], record)
            e0b_payload, e0b_problem = load_vector(ctx['e0b_vectors']/engine, e0b_record)
            vectors = {'p0_vectors_verified': payload is not None, 'e0b_vectors_verified': e0b_payload is not None}
            if payload is not None and e0b_payload is not None:
                vectors['arms_equal_e0b'] = all(arm_text(payload, arm) == arm_text(e0b_payload, arm)
                                                for arm in ('A', 'B'))
                vectors['arms_identical_within_pair'] = arm_text(payload, 'A') == arm_text(payload, 'B')
            else:
                vectors['arms_equal_e0b'] = False
                vectors['problem'] = problem or e0b_problem
            inactive = p0_hooks_inactive(engine, record)
            gate_pass = all(checks.values()) and vectors['arms_equal_e0b'] and inactive
            row.update(record_present=True, checks=checks,
                       full_record_identical=checks['full_record_identical_excluding_run_specific'],
                       e0b_record_identical=not list(deep_diff(strip(e0b_record), strip(record))),
                       vectors=vectors, hooks_inactive=inactive, gate_pass=gate_pass,
                       gate_status='reproduced' if gate_pass else 'not_reproduced', differences=differences[:20])
            statuses[row['gate_status']] += 1
            rows.append(row)
        passed = statuses['reproduced']
        by_engine[engine] = {'slots': len(control['planned']), 'passed': passed,
                             'engine_passes': passed == len(control['planned']),
                             'status_counts': {status: statuses[status] for status in GATE_STATUSES},
                             'gate_status_text': f"{passed}/{len(control['planned'])}"}
    names = sorted({name for row in rows for name in row.get('checks', {})})
    criteria = {name: sum(row.get('checks', {}).get(name, False) for row in rows) for name in names}
    return {'per_engine': by_engine, 'criteria_slot_counts': criteria, 'slots': rows,
            'definition': 'a P0 slot passes (reproduced) if every field E0 compares (Section 5) and the full record, '
                          'excluding durations, memory and revision-only fields, equal the frozen ledger record; its '
                          'stored native vectors equal the E0b vectors of the slot in both arms; and the hooks were '
                          'inactive at every call. Otherwise its status is not_reproduced (completed but different), '
                          'p0_failed (a record without completion) or p0_absent (no record). The perturbation pairs of '
                          'a slot that does not pass are excluded from the primary cross-tabulation, the feature impact '
                          'and the P7 endpoint (counted per cell and listed) and enter the sensitivity '
                          'cross-tabulation.',
            'passing': sorted([row['engine'], row['slot']] for row in rows if row.get('gate_pass')),
            'full_record_identical': sum(row.get('full_record_identical', False) for row in rows),
            'vectors_equal_e0b': sum(row.get('vectors', {}).get('arms_equal_e0b', False) for row in rows),
            'hooks_inactive': sum(row.get('hooks_inactive', False) for row in rows)}


# ------------------------------------------------------------------ verdicts per pair

def spv_letter(engine, record, state, spv):
    if engine == 'mirp':
        if state != 'completed':
            return 'F', None
        export = common.checkpoint_state(record, MIRP_EXPORT_CHECKPOINT)
        return letter(export), export
    unit = spv['by_slot'].get(record.get('slot') if record else None) if spv else None
    return spv_unit_letter(unit)


def spv_unit_letter(unit):
    if not unit or unit.get('completed') is not True:
        return 'F', None
    verdict = unit.get('spv_verdict')
    if verdict == 'gate_failed':
        return 'G', unit.get('spv_status')
    return letter(verdict), verdict


def activity_of(record):
    """Activity of the pair from the harness's injection-point records (Section 10.3).

    active: the perturbed argument of the audited arm (the argument INT observes) differs from the
    unperturbed one, and so does that of the direct arm; inconsistent: the arms disagree (listed as an
    anomaly, never counted as active); inactive: injection calls without any change; unknown: no
    injection call recorded; not_constructible: P5 without a constructible placement.
    """
    perturbation = (record or {}).get('revision_perturbation')
    if (record or {}).get('reason_code') == 'not_constructible' or (perturbation or {}).get('constructible') is False:
        return 'not_constructible', {}
    if not perturbation:
        return 'unknown', {}
    arms = perturbation.get('arms') or {}
    calls = {arm: (arms.get(arm) or {}).get('calls', []) for arm in ('A', 'B')}
    active = {arm: (arms.get(arm) or {}).get('active') is True for arm in ('A', 'B')}
    if active['A'] and active['B']:
        return 'active', calls
    if active['A'] or active['B']:
        return 'inconsistent', calls
    if any(calls.values()):
        return 'inactive', calls
    return 'unknown', calls


def pair_rows(plan, controllers, spv, gate):
    passing = {tuple(item) for item in gate['passing']}
    rows = []
    for pair in plan['pairs']:
        engine, perturbation = pair['engine'], pair['perturbation']
        control = controllers[(engine, perturbation)]
        record = control['by_slot'].get(pair['slot'])
        state, reason = common.final_state(record, pair['slot'] in control['started'])
        activity, calls = activity_of(record)
        perturbation_record = (record or {}).get('revision_perturbation') or {}
        recorded_id = perturbation_record.get('id')
        recorded_partner = perturbation_record.get('partner_input_id')
        if state == 'completed':
            int_state = common.checkpoint_state(record, INT_CHECKPOINT[engine])
            int_letter = letter(int_state)
        else:
            int_state, int_letter = None, 'F'
        if engine == 'pyradiomics':
            spv_value, spv_raw = spv_unit_letter(spv['by_slot'].get(pair['slot']))
            spv_source = 'e5_spv unit (computed once per slot x workflow)'
        else:
            spv_value, spv_raw = spv_letter(engine, record, state, spv)
            spv_source = 'audited-arm export checkpoint of this pair'
        entries = common.checkpoint_entries(record or {}, INT_CHECKPOINT[engine])
        coverage = [((item.get('coverage') or {}).get('status')) for item in entries]
        arms = perturbation_record.get('arms') or {}
        not_observed = perturbation != 'P0' and activity == 'unknown' and state in NOT_COMPLETED
        row = {**{key: pair[key] for key in ('engine', 'perturbation', 'slot', 'input_id', 'collection', 'modality',
                                            'workflow')},
               'perturbation_class': PERTURBATION_CLASSES[perturbation],
               'workflow_family': common.workflow_family(pair['workflow']),
               'partner_input_id': pair.get('partner_input_id'),
               'p0_gate_pass': (engine, pair['slot']) in passing,
               'attempt': control['source'].get(pair['slot']),
               'first_attempt_state': control['first_attempt_state'].get(pair['slot']),
               'recorded_perturbation_matches_plan': None if not perturbation_record else (
                   recorded_id == perturbation and (recorded_partner == pair.get('partner_input_id')
                                                    if perturbation == 'P5' else recorded_partner is None)),
               'final_state': state, 'reason_code': reason,
               'constructible': perturbation_record.get('constructible'),
               'not_constructible_reason': (perturbation_record.get('not_constructible') or {}).get('reason'),
               'activity': activity, 'activity_not_observed': not_observed,
               'in_denominator': perturbation != 'P0' and (activity == 'active' or not_observed),
               'active_arm_a': (arms.get('A') or {}).get('active'),
               'active_arm_b': (arms.get('B') or {}).get('active'),
               'injection_calls': sum(len(value) for value in calls.values()),
               'arm_calls_identical': calls.get('A') == calls.get('B') if calls else None,
               'int': int_letter, 'int_status': int_state, 'int_entries': len(entries),
               'int_coverage': coverage[0] if len(coverage) == 1 else (coverage or None),
               'spv': spv_value, 'spv_status': spv_raw, 'spv_source': spv_source,
               'pair_preserved': (record or {}).get('native_values_unchanged'),
               'pair_state': ((record or {}).get('report') or {}).get('status')}
        if engine == 'pyradiomics':
            row['loaded_input'] = common.checkpoint_state(record or {}, 'loaded_input') if state == 'completed' else None
            row['shape_dispatch'] = common.checkpoint_state(record or {}, 'shape_dispatch') \
                if state == 'completed' else None
        else:
            row['export'] = common.checkpoint_state(record or {}, MIRP_EXPORT_CHECKPOINT) \
                if state == 'completed' else None
        rows.append(row)
    return rows


# ------------------------------------------------------------------ primary endpoint

def empty_crosstab():
    return {f'SPV={spv}': {f'INT={value}': 0 for value in INT_CATEGORIES} for spv in SPV_CATEGORIES}


SPV_VERDICTS = ('S', 'I', 'U')


def verdict_summary(rows):
    """Counts and rates of Section 10.5 over a list of denominator pairs."""
    ints, spvs = Counter(row['int'] for row in rows), Counter(row['spv'] for row in rows)
    decidable, undecidable = ints['S']+ints['V'], ints['I']+ints['U']
    only = [row for row in rows if row['int'] == 'V' and row['spv'] != 'V']
    with_verdict = sum(row['spv'] in SPV_VERDICTS for row in only)
    return {'pairs': len(rows), 'int_counts': {key: ints[key] for key in INT_CATEGORIES},
            'spv_counts': {key: spvs[key] for key in SPV_CATEGORIES},
            'detected_only_by_interception': len(only),
            'proportion_detected_only_by_interception': rate(len(only), len(rows)),
            'detected_only_by_interception_spv_s_i_u': with_verdict,
            'proportion_detected_only_by_interception_spv_s_i_u': rate(with_verdict, len(rows)),
            'detected_only_by_interception_spv_without_verdict': len(only)-with_verdict,
            'detected_by_both': sum(row['int'] == 'V' and row['spv'] == 'V' for row in rows),
            'detected_only_by_spv': sum(row['spv'] == 'V' and row['int'] != 'V' for row in rows),
            'int_decidable': decidable, 'int_undecidable': undecidable, 'int_failed': ints['F'],
            'int_decidability_rate': rate(decidable, decidable+undecidable),
            'int_decidable_over_pairs': rate(decidable, len(rows))}


def cell_summary(rows, include_gate_failed=False):
    """Ledger counts over every planned pair of the cell; endpoint counts over the denominator pairs (E5-I01: active
    pairs plus pairs that did not complete and whose activity was not observed) of the slots that passed the P0 gate,
    or of every slot for the sensitivity view (include_gate_failed)."""
    endpoint = rows if include_gate_failed else [row for row in rows if row['p0_gate_pass']]
    denominator = [row for row in endpoint if row['in_denominator']]
    active = [row for row in endpoint if row['activity'] == 'active']
    crosstab = empty_crosstab()
    for row in denominator:
        crosstab[f"SPV={row['spv']}"][f"INT={row['int']}"] += 1
    summary = verdict_summary(denominator)
    recorded_active = verdict_summary(active)
    return {'p0_gate_rule': 'every slot (sensitivity)' if include_gate_failed else 'slots whose P0 passed the gate',
            'planned': len(rows), 'completed': sum(row['final_state'] == 'completed' for row in rows),
            'completed_and_preserved': sum(row['final_state'] == 'completed' and row['pair_preserved'] is True
                                           for row in rows),
            'not_constructible': sum(row['final_state'] == 'not_constructible' for row in rows),
            'final_states': dict(Counter(row['final_state'] for row in rows)),
            'attempts': dict(Counter(str(row['attempt']) for row in rows)),
            'excluded_p0_gate_failed': len(rows)-len(endpoint),
            'endpoint_pairs': len(endpoint),
            'inactive': sum(row['activity'] == 'inactive' for row in endpoint),
            'activity_inconsistent_between_arms': sum(row['activity'] == 'inconsistent' for row in endpoint),
            'activity_unknown_completed': sum(row['activity'] == 'unknown' and row['final_state'] == 'completed'
                                              for row in endpoint),
            'active': len(active), 'activity_not_observed': len(denominator)-len(active),
            'denominator': len(denominator), 'crosstab': crosstab,
            **{key: value for key, value in summary.items() if key != 'pairs'},
            'int_decidable_over_denominator': summary['int_decidable_over_pairs'],
            'recorded_active_only': {key: value for key, value in recorded_active.items()
                                     if key not in ('int_counts', 'spv_counts')},
            'int_coverage_counts': dict(Counter(str(row['int_coverage']) for row in denominator))}


def primary(rows, gate):
    perturbed = [row for row in rows if row['perturbation'] != 'P0']
    gate_text = {engine: value['gate_status_text'] for engine, value in gate['per_engine'].items()}
    views = {}
    for name, keys, sensitivity in (('by_perturbation', ('engine', 'collection', 'workflow', 'perturbation'), False),
                                    ('by_workflow_family', ('engine', 'workflow_family', 'perturbation'), False),
                                    ('by_class', ('engine', 'workflow_family', 'perturbation_class'), False),
                                    ('sensitivity_by_perturbation', ('engine', 'collection', 'workflow', 'perturbation'),
                                     True),
                                    ('sensitivity_by_workflow_family', ('engine', 'workflow_family', 'perturbation'),
                                     True)):
        groups = {}
        for row in perturbed:
            groups.setdefault(tuple(row[key] for key in keys), []).append(row)
        views[name] = [{**dict(zip(keys, key)), 'p0_gate_engine': gate_text.get(key[0]),
                        **cell_summary(members, include_gate_failed=sensitivity)}
                       for key, members in sorted(groups.items())]
    baseline = {}
    for row in rows:
        if row['perturbation'] == 'P0':
            key = (row['engine'], row['collection'], row['workflow'])
            cell = baseline.setdefault(key, {'engine': key[0], 'collection': key[1], 'workflow': key[2],
                                             'planned': 0, 'completed': 0, 'p0_gate_passed': 0,
                                             'crosstab_p0_gate_passed': empty_crosstab()})
            cell['planned'] += 1
            cell['completed'] += row['final_state'] == 'completed'
            if row['p0_gate_pass']:
                cell['p0_gate_passed'] += 1
                cell['crosstab_p0_gate_passed'][f"SPV={row['spv']}"][f"INT={row['int']}"] += 1
    views['p0_baseline'] = [baseline[key] for key in sorted(baseline)]
    views['p0_gate_by_engine'] = [{'engine': engine, **value} for engine, value in sorted(gate['per_engine'].items())]
    return views


# ------------------------------------------------------------------ SPV stability and consistency

def comparable_checkpoint(item):
    return {key: value for key, value in (item or {}).items() if key != 'elapsed_seconds'}


def spv_stability(plan, controllers, rows):
    """Negative result 3 and its evidence-level companion."""
    by_key = {(row['engine'], row['perturbation'], row['slot']): row for row in rows}
    status_changes, evidence_changes = [], []
    for pair in plan['pairs']:
        engine, perturbation, slot = pair['engine'], pair['perturbation'], pair['slot']
        if perturbation == 'P0':
            continue
        record = controllers[(engine, perturbation)]['by_slot'].get(slot)
        control = controllers[(engine, 'P0')]['by_slot'].get(slot)
        row, base = by_key[(engine, perturbation, slot)], by_key[(engine, 'P0', slot)]
        if row['final_state'] != 'completed' or base['final_state'] != 'completed':
            continue
        names = (MIRP_EXPORT_CHECKPOINT,) if engine == 'mirp' else common.PYRADIOMICS_INPUT_CHECKPOINTS
        for name in names:
            now_items = [comparable_checkpoint(item) for item in common.checkpoint_entries(record, name)]
            base_items = [comparable_checkpoint(item) for item in common.checkpoint_entries(control, name)]
            if now_items != base_items:
                evidence_changes.append({'engine': engine, 'perturbation': perturbation, 'slot': slot,
                                         'input_id': pair['input_id'], 'workflow': pair['workflow'], 'checkpoint': name,
                                         'differences': [path for path, _, _ in deep_diff(base_items, now_items)][:10]})
        if engine == 'mirp' and row['spv'] != base['spv']:
            status_changes.append({'engine': engine, 'perturbation': perturbation, 'slot': slot,
                                   'input_id': pair['input_id'], 'workflow': pair['workflow'],
                                   'spv_p0': base['spv'], 'spv_perturbed': row['spv']})
    return {'mirp_spv_verdict_changes': status_changes,
            'pyradiomics_spv': 'computed once per slot x workflow from the input files or the externalised resampling '
                               'of the unchanged source, so it cannot change under a perturbation; a change of the '
                               'loaded-input or shape-dispatch evidence against P0 is listed instead',
            'evidence_changes_against_p0': evidence_changes}


def spv_consistency(plan, spv, controllers, frozen):
    units, rows = plan['spv_units'], []
    for unit in units:
        record = spv['by_slot'].get(unit['slot'])
        state, reason = common.final_state(record, unit['slot'] in spv['started'])
        control = controllers.get(('pyradiomics', 'P0'), {}).get('by_slot', {}).get(unit['slot'])
        frozen_record = frozen['pyradiomics'].get(unit['slot'], {})
        loaded = checkpoints(control or {}).get('loaded_input')
        frozen_loaded = checkpoints(frozen_record).get('loaded_input')
        value, raw = spv_unit_letter(record)
        row = {**{key: unit[key] for key in ('slot', 'input_id', 'collection', 'workflow', 'route')},
               'final_state': state, 'reason_code': reason, 'spv': value, 'spv_status': raw,
               'attempt': spv['source'].get(unit['slot']),
               'first_attempt_state': spv['first_attempt_state'].get(unit['slot']),
               'frozen_loaded_input_status': (frozen_loaded or {}).get('status')}
        if record and record.get('completed'):
            candidate = record.get('candidate') or {}
            row['candidate_equals_p0_loaded_input'] = loaded is not None and all(
                candidate.get(key) == (loaded.get('observed') or {}).get(key) for key in OBSERVED_FIELDS)
            row['candidate_equals_frozen_loaded_input'] = frozen_loaded is not None and all(
                candidate.get(key) == (frozen_loaded.get('observed') or {}).get(key) for key in OBSERVED_FIELDS)
            check = {key: value for key, value in (record.get('standalone_check') or {}).items()
                     if key not in ADAPTER_ONLY_CHECK_FIELDS}
            reference = {key: value for key, value in (loaded or {}).items() if key not in ADAPTER_ONLY_CHECK_FIELDS}
            row['check_equals_p0_loaded_input_evidence'] = loaded is not None and check == reference
            row['check_differences_from_p0_loaded_input'] = [path for path, _, _ in deep_diff(reference, check)][:10] \
                if loaded is not None and check != reference else []
            gate = record.get('externalised_route_gate')
            if gate is not None:
                row['externalised_route_gate_passed'] = gate.get('passed')
                row['save_round_trip_exact'] = gate.get('round_trip_exact')
                row['route_valid'] = gate.get('route_valid')
                row['internal_route_digest_equals_frozen_native_output'] = \
                    gate.get('internal_route_digest') == frozen_record.get('baseline_values')
                row['differing_values'] = gate.get('differing_values')
        rows.append(row)
    resampled = [row for row in rows if row['route'] == common.SPV_ROUTES['resampled']]
    return {'units': rows, 'planned': len(units),
            'final_states': dict(Counter(row['final_state'] for row in rows)),
            'verdicts': dict(Counter(row['spv'] for row in rows)),
            'externalised_route_units': len(resampled),
            'externalised_route_gate_passed': sum(row.get('route_valid') is True for row in resampled),
            'internal_route_reproduces_frozen_digest': sum(
                row.get('internal_route_digest_equals_frozen_native_output') is True for row in resampled),
            'candidate_equals_p0_loaded_input': sum(row.get('candidate_equals_p0_loaded_input') is True for row in rows),
            'candidate_equals_frozen_loaded_input': sum(
                row.get('candidate_equals_frozen_loaded_input') is True for row in rows),
            'check_equals_p0_loaded_input_evidence': sum(
                row.get('check_equals_p0_loaded_input_evidence') is True for row in rows),
            'spv_state_equals_frozen_loaded_input_state': sum(
                row.get('spv_status') is not None and row['spv_status'] == row['frozen_loaded_input_status']
                for row in rows)}


# ------------------------------------------------------------------ feature impact

def e0b_spread(ctx, e0b):
    """Audited-arm values of the usable E0b spread units, by collection x engine x workflow group; a group with other
    than the expected number of units (12) is flagged."""
    gate = e0b['gate']
    usable = {(row.get('engine'), row.get('slot')) for row in gate.get('slots', []) if row.get('usable_spread_unit')}
    expected_units = (ctx.get('expected') or {}).get('spread_units_per_group')
    groups, problems = {}, []
    for engine in common.ENGINES:
        for slot, record in sorted(e0b['records'][engine].items()):
            key = (engine, record['collection'], record['workflow'])
            groups.setdefault(key, {'units': {}, 'excluded': [], 'usable_in_gate': 0})
            if (engine, slot) not in usable:
                groups[key]['excluded'].append({'slot': slot, 'reason': 'not a usable E0b spread unit'})
                continue
            groups[key]['usable_in_gate'] += 1
            payload, problem = load_vector(ctx['e0b_vectors']/engine, record)
            if payload is None:
                groups[key]['excluded'].append({'slot': slot, 'reason': problem})
                problems.append({'engine': engine, 'slot': slot, 'problem': problem})
                continue
            groups[key]['units'][slot] = {name: number(value) for name, value in arm_values(engine, payload).items()}
    iqr = {}
    for key, group in groups.items():
        units = list(group['units'].values())
        names = sorted({name for values in units for name in values})
        table = {}
        for name in names:
            values = [values.get(name) for values in units]
            if any(value is None or not math.isfinite(value) for value in values) or not values:
                table[name] = None
            else:
                q1, q3 = np.percentile(np.asarray(values, dtype=float), [25, 75], method='linear')
                table[name] = float(q3-q1)
        iqr[key] = {'n_units': len(units), 'usable_in_gate': group['usable_in_gate'], 'expected_units': expected_units,
                    'complete': expected_units is None or len(units) == expected_units, 'iqr': table,
                    'excluded_units': group['excluded']}
    return iqr, problems


def pair_impact(engine, iqr, p0_values, pert_values):
    """Section 10.5 secondary endpoint for one pair; also the P7 shape split and exact differences.

    Features whose IQR is zero or not computable are properties of the spread group, listed once per group;
    per pair they are counted, and a zero-IQR feature is listed only if it differs from P0 (flagged).
    """
    evaluated, exceeding, listed, excluded = 0, 0, [], Counter()
    families, shape, other, maximum = {}, [0, 0], [0, 0], None
    for name, encoded in p0_values.items():
        f0 = number(encoded)
        spread = iqr.get(name, None)
        entry = {'feature': name}
        if spread is None:
            excluded['iqr_not_computable'] += 1
            continue
        if f0 is None or not math.isfinite(f0):
            excluded['nonfinite_p0'] += 1
            listed.append({**entry, 'case': 'nonfinite_or_non_numeric_p0'})
            continue
        fp = number(pert_values[name]) if name in pert_values else None
        if spread == 0:
            excluded['zero_iqr'] += 1
            difference = None if fp is None or not math.isfinite(fp) else abs(fp-f0)
            if difference is None or difference != 0:
                listed.append({**entry, 'case': 'zero_iqr', 'abs_difference': difference,
                               'flag_nonzero_difference': True})
            continue
        if name not in pert_values or fp is None or not math.isfinite(fp):
            impact, above = None, True
            listed.append({**entry, 'case': 'missing_in_perturbed' if name not in pert_values
                           else 'nonfinite_or_non_numeric_perturbed'})
        else:
            impact = abs(fp-f0)/spread
            above = impact > common.IMPACT_THRESHOLD
            maximum = impact if maximum is None else max(maximum, impact)
        evaluated += 1
        exceeding += above
        bucket = families.setdefault(family(engine, name), [0, 0])
        bucket[0] += 1
        bucket[1] += above
        target = shape if '_shape_' in name else other
        target[0] += 1
        target[1] += above
    extra = sorted(set(pert_values)-set(p0_values))
    exact_differences = sum(name not in pert_values or common.canonical(pert_values[name]) != common.canonical(value)
                            for name, value in p0_values.items())+len(extra)
    return {'features_evaluated': evaluated, 'features_above_threshold': exceeding,
            'fraction_above_threshold': rate(exceeding, evaluated), 'max_impact': maximum,
            'excluded': dict(excluded), 'listed': listed, 'extra_features_in_perturbed': extra,
            'exact_feature_differences': exact_differences,
            'families': {name: {'evaluated': value[0], 'above': value[1], 'fraction': rate(value[1], value[0])}
                         for name, value in sorted(families.items())},
            'shape_features': {'evaluated': shape[0], 'above': shape[1], 'fraction': rate(shape[1], shape[0])},
            'other_features': {'evaluated': other[0], 'above': other[1], 'fraction': rate(other[1], other[0])}}


def impact_summary(evaluated):
    families = {}
    for entry in evaluated:
        for name, value in entry['families'].items():
            families.setdefault(name, []).append(value['fraction'])
    return {'pairs_evaluated': len(evaluated),
            'features_evaluated': percentile_summary(entry['features_evaluated'] for entry in evaluated),
            'fraction_above_0_10_iqr': percentile_summary(entry['fraction_above_threshold'] for entry in evaluated),
            'max_impact': max((entry['max_impact'] for entry in evaluated if entry['max_impact'] is not None),
                              default=None),
            'pairs_with_any_exact_difference': sum(entry['exact_feature_differences'] > 0 for entry in evaluated),
            'family_median_fraction': {name: percentile_summary(values)['median']
                                       for name, values in sorted(families.items())},
            'excluded_feature_cases': dict(sum((Counter(entry['excluded']) for entry in evaluated), Counter()))}


def feature_impact(ctx, plan, controllers, rows, gate, e0b):
    iqr, spread_problems = e0b_spread(ctx, e0b)
    passing = {(row['engine'], row['slot']) for row in gate['slots'] if row.get('gate_pass')}
    by_key = {(row['engine'], row['perturbation'], row['slot']): row for row in rows}
    p0_values, per_pair = {}, []
    for engine in common.ENGINES:
        control = controllers.get((engine, 'P0'))
        for slot, record in control['by_slot'].items():
            if (engine, slot) in passing:
                payload, _ = load_vector(control['vector_dirs'][slot], record)
                if payload is not None:
                    p0_values[(engine, slot)] = arm_values(engine, payload)
    for pair in plan['pairs']:
        engine, perturbation, slot = pair['engine'], pair['perturbation'], pair['slot']
        if perturbation == 'P0':
            continue
        row = by_key[(engine, perturbation, slot)]
        entry = {**{key: pair[key] for key in ('engine', 'perturbation', 'slot', 'input_id', 'collection', 'workflow')},
                 'perturbation_class': PERTURBATION_CLASSES[perturbation], 'activity': row['activity'],
                 'attempt': row['attempt']}
        if row['final_state'] != 'completed':
            entry['not_evaluated'] = 'pair_not_completed'
        elif (engine, slot) not in passing:
            entry['not_evaluated'] = 'p0_gate_failed_for_slot'
        elif (engine, slot) not in p0_values:
            entry['not_evaluated'] = 'p0_vectors_unavailable'
        else:
            control = controllers[(engine, perturbation)]
            payload, problem = load_vector(control['vector_dirs'][slot], control['by_slot'][slot])
            group = iqr.get((engine, pair['collection'], pair['workflow']))
            if payload is None:
                entry['not_evaluated'] = f'perturbed_vectors_{problem}'
            elif group is None:
                entry['not_evaluated'] = 'no_spread_group'
            else:
                entry.update(pair_impact(engine, group['iqr'], p0_values[(engine, slot)], arm_values(engine, payload)))
                entry['spread_units'] = group['n_units']
                entry['spread_group_complete'] = group['complete']
        per_pair.append(entry)
        row['impact_fraction'] = entry.get('fraction_above_threshold')
        row['impact_evaluated'] = entry.get('features_evaluated')
        row['impact_above'] = entry.get('features_above_threshold')
        row['impact_max'] = entry.get('max_impact')
        row['exact_feature_differences'] = entry.get('exact_feature_differences')
        row['impact_not_evaluated'] = entry.get('not_evaluated')
    cells = {}
    for entry in per_pair:
        key = (entry['engine'], entry['collection'], entry['workflow'], entry['perturbation'])
        cells.setdefault(key, []).append(entry)
    table = []
    for key, entries in sorted(cells.items()):
        evaluated = [entry for entry in entries if 'not_evaluated' not in entry]
        active = [entry for entry in evaluated if entry['activity'] == 'active']
        group = iqr.get((key[0], key[1], key[2])) or {}
        summary = impact_summary(evaluated)
        table.append({'engine': key[0], 'collection': key[1], 'workflow': key[2], 'perturbation': key[3],
                      'perturbation_class': PERTURBATION_CLASSES[key[3]], 'pairs': len(entries),
                      **summary,
                      'pairs_evaluated_by_activity': dict(Counter(entry['activity'] for entry in evaluated)),
                      'not_evaluated': dict(Counter(entry['not_evaluated'] for entry in entries
                                                    if 'not_evaluated' in entry)),
                      'spread_units': group.get('n_units'), 'spread_group_complete': group.get('complete'),
                      'active_only': {name: value for name, value in impact_summary(active).items()
                                      if name in ('pairs_evaluated', 'fraction_above_0_10_iqr', 'max_impact',
                                                  'pairs_with_any_exact_difference')}})
    spread = [{'engine': key[0], 'collection': key[1], 'workflow': key[2], 'spread_units': value['n_units'],
               'usable_in_e0b_gate': value['usable_in_gate'], 'expected_units': value['expected_units'],
               'complete': value['complete'],
               'features': len(value['iqr']), 'iqr_not_computable': sorted(name for name, v in value['iqr'].items()
                                                                           if v is None),
               'zero_iqr': sorted(name for name, v in value['iqr'].items() if v == 0),
               'excluded_units': value['excluded_units']} for key, value in sorted(iqr.items())]
    counts = {engine: sorted({len(values) for (name, _), values in p0_values.items() if name == engine})
              for engine in common.ENGINES}
    return {'per_pair': per_pair, 'table': table, 'spread_groups': spread, 'spread_problems': spread_problems,
            'spread_groups_incomplete': [[group['engine'], group['collection'], group['workflow'], group['spread_units']]
                                         for group in spread if not group['complete']],
            'e0b_gate_usable_spread_units': e0b['gate'].get('usable_spread_units'),
            'feature_counts_in_p0_vectors': counts, 'feature_counts_expected': common.EXPECTED_FEATURE_COUNTS,
            'feature_counts_as_expected': all(value == [common.EXPECTED_FEATURE_COUNTS[engine]]
                                              for engine, value in counts.items())}


def p7_endpoint(rows, impact):
    by_key = {(entry['engine'], entry['perturbation'], entry['slot']): entry for entry in impact['per_pair']}
    p0 = {(row['engine'], row['slot']): row for row in rows if row['perturbation'] == 'P0'}
    cells = {}
    for row in rows:
        if row['perturbation'] != 'P7':
            continue
        cells.setdefault((row['collection'], row['workflow']), []).append(row)
    table = []
    for (collection, workflow), members in sorted(cells.items()):
        endpoint = [row for row in members if row['p0_gate_pass']]
        denominator = [row for row in endpoint if row['in_denominator']]
        active = [row for row in endpoint if row['activity'] == 'active']
        entries = [by_key[('pyradiomics', 'P7', row['slot'])] for row in endpoint]
        evaluated = [entry for entry in entries if 'not_evaluated' not in entry]
        evaluated_active = [entry for entry in evaluated if entry['activity'] == 'active']
        table.append({
            'engine': 'pyradiomics', 'collection': collection, 'workflow': workflow, 'planned': len(members),
            'excluded_p0_gate_failed': len(members)-len(endpoint),
            'denominator': len(denominator), 'active': len(active),
            'activity_not_observed': len(denominator)-len(active),
            'final_states': dict(Counter(row['final_state'] for row in members)),
            'shape_dispatch_verdicts': dict(Counter(letter(row['shape_dispatch']) if row['final_state'] == 'completed'
                                                    else 'F' for row in denominator)),
            'shape_dispatch_verdicts_recorded_active_only': dict(Counter(
                letter(row['shape_dispatch']) if row['final_state'] == 'completed' else 'F' for row in active)),
            'feature_input_verdict_equals_p0': sum(
                row['final_state'] == 'completed' and p0.get(('pyradiomics', row['slot']), {}).get('int') == row['int']
                for row in denominator),
            'feature_input_verdicts': dict(Counter(row['int'] for row in denominator)),
            'shape_feature_fraction_above_0_10_iqr': percentile_summary(
                entry['shape_features']['fraction'] for entry in evaluated),
            'other_feature_fraction_above_0_10_iqr': percentile_summary(
                entry['other_features']['fraction'] for entry in evaluated),
            'pairs_with_any_non_shape_feature_above': sum(entry['other_features']['above'] > 0 for entry in evaluated),
            'pairs_evaluated': len(evaluated), 'pairs_evaluated_active': len(evaluated_active),
            'shape_feature_fraction_above_0_10_iqr_active_only': percentile_summary(
                entry['shape_features']['fraction'] for entry in evaluated_active)})
    return {'expected': 'shape-dispatch checkpoint satisfied where decidable (the internal shape crop is not observed '
                        'by design, R3.8), together with the shape-feature impact',
            'table': table}


# ------------------------------------------------------------------ existing evidence

def nested_dicts(value, predicate):
    """Every dictionary nested in value (depth first, document order) for which predicate holds."""
    found = []
    if isinstance(value, dict):
        if predicate(value):
            found.append(value)
        for item in value.values():
            found.extend(nested_dicts(item, predicate))
    elif isinstance(value, list):
        for item in value:
            found.extend(nested_dicts(item, predicate))
    return found


def nested_value(value, key):
    """The first value stored under key anywhere in value (depth first), or None."""
    nodes = nested_dicts(value, lambda node: key in node)
    return nodes[0][key] if nodes else None


def contains_text(value, text):
    if isinstance(value, str):
        return text in value
    if isinstance(value, dict):
        return any(contains_text(item, text) for item in value.values())
    if isinstance(value, list):
        return any(contains_text(item, text) for item in value)
    return False


def dispatch_entries(record):
    """Scenario entries of the dispatch test in the recorded paired subset, whether the subset is a list of
    entries naming the test or a mapping from the test name to its entries. Returns (entries naming the test,
    scenario entries among them: those holding an original_feature_input checkpoint)."""
    subset = record.get('recorded_paired_subset', [])
    items = list(subset.items()) if isinstance(subset, dict) else [(None, entry) for entry in subset]
    entries = []
    for key, entry in items:
        named = isinstance(key, str) and DISPATCH_TEST in key
        if isinstance(entry, list) and named:
            entries.extend(item for item in entry if isinstance(item, dict))
        elif isinstance(entry, dict) and (named or contains_text(entry, DISPATCH_TEST)):
            entries.append(entry)
    scenarios = [entry for entry in entries
                 if nested_dicts(entry, lambda node: node.get('checkpoint') == 'original_feature_input')]
    return entries, scenarios


def recorded_source(sources, name):
    """The SHA-256 recorded for a repository file, keyed by its path, a path ending in it, or its stem."""
    if not isinstance(sources, dict):
        return None
    keys = {str(key).replace('\\', '/'): value for key, value in sources.items()}
    matches = [value for key, value in keys.items() if key == name or key.endswith('/'+name)]
    if not matches:
        matches = [value for key, value in keys.items() if key == Path(name).name or key == Path(name).stem]
    return matches[0] if len(matches) == 1 else None


def dispatch_scenario(entry):
    feature = (nested_dicts(entry, lambda node: node.get('checkpoint') == 'original_feature_input') or [{}])[0]
    export = (nested_dicts(entry, lambda node: isinstance(node.get('checkpoint'), str)
                           and 'export' in node['checkpoint']) or [{}])[0]
    return {'modality': nested_value(entry, 'modality'), 'new_spacing': nested_value(entry, 'new_spacing'),
            'source_dtype': nested_value(entry, 'source_dtype'),
            'original_feature_input': feature.get('status'),
            'violating_intensity_voxels': feature.get('violating_intensity_voxels'),
            'violating_roi_voxels': feature.get('violating_roi_voxels'),
            'export_checkpoint': export.get('checkpoint'), 'export': export.get('status'),
            'export_violating_voxels': [export.get('violating_intensity_voxels'), export.get('violating_roi_voxels')],
            'native_table_exact': nested_value(entry, 'native_table_exact'),
            'relationship_acceptance': nested_value(entry, 'relationship_acceptance')}


def existing_evidence(ctx, frozen_rows):
    expected = ctx.get('expected', {})
    rows = []
    records = frozen_rows['pyradiomics']
    slots = []
    for record in records:
        states = checkpoints(record)
        feature = states.get('feature_input:original') or {}
        if (feature.get('coverage') or {}).get('status') == 'violated':
            slots.append({'input_id': record['input_id'], 'collection': record['collection'],
                          'workflow': record['workflow'], 'feature_input_status': feature.get('status'),
                          'loaded_input_coverage': ((states.get('loaded_input') or {}).get('coverage') or {}).get('status'),
                          'shape_dispatch_coverage': ((states.get('shape_dispatch') or {}).get('coverage') or {}).get(
                              'status')})
    rows.append({'row': 1, 'label': EVIDENCE_LABEL, 'engine': 'pyradiomics',
                 'evidence': 'PyRadiomics Lung CT coverage violations visible only at feature_input:original',
                 'count': len(slots), 'expected': expected.get('frozen_coverage_violations'),
                 'all_lung_ct': all(slot['collection'] == 'Task06_Lung' for slot in slots) if slots else None,
                 'coverage_satisfied_at_loaded_input_and_shape_dispatch': sum(
                     slot['loaded_input_coverage'] == 'satisfied' and slot['shape_dispatch_coverage'] == 'satisfied'
                     for slot in slots),
                 'source': 'results/prospective_coverage/pyradiomics/cases.jsonl',
                 'sha256': frozen_rows['sha256']['pyradiomics'],
                 'sha256_verified': frozen_rows['verified']['pyradiomics'], 'slots': slots})
    path = ctx.get('dispatch_record')
    dispatch = {'row': 2, 'label': EVIDENCE_LABEL, 'engine': 'mirp',
                'evidence': 'two-scenario dispatch test: feature-input alteration hidden by a clean export',
                'source': ctx.get('dispatch_record_name', 'dispatch-test record'),
                'expected_violating_intensity_voxels': expected.get('dispatch_violating_voxels')}
    if path is None or not Path(path).is_file():
        dispatch['available'] = False
    else:
        data = Path(path).read_bytes()
        record = json.loads(data.decode('utf-8'))
        sha = common.sha256_bytes(data)
        named, entries = dispatch_entries(record)
        scenarios = [dispatch_scenario(entry) for entry in entries]
        sources = record.get('source_sha256')
        if not isinstance(sources, dict):
            sources = nested_value(record, 'source_sha256')
        counts = [item['violating_intensity_voxels'] for item in scenarios]
        expected_counts = expected.get('dispatch_violating_voxels')
        dispatch.update(available=True, sha256=sha, sha256_verified=sha == ctx.get('dispatch_record_sha256'),
                        entries_naming_the_test=len(named), scenarios=scenarios, scenarios_found=len(scenarios),
                        violating_intensity_voxels=counts,
                        counts_equal_expected=None if expected_counts is None else (
                            sorted(map(str, counts)) == sorted(map(str, expected_counts))),
                        all_feature_inputs_violated=bool(scenarios) and all(
                            item['original_feature_input'] == 'violated' for item in scenarios),
                        all_exports_satisfied=bool(scenarios) and all(item['export'] == 'satisfied'
                                                                       for item in scenarios),
                        all_tables_exact=bool(scenarios) and all(item['native_table_exact'] is True for item in scenarios),
                        recorded_sources_equal_evaluated_files={
                            name: recorded_source(sources, name) is not None and (ctx['checker_root']/name).is_file()
                            and common.sha256_file(ctx['checker_root']/name) == recorded_source(sources, name)
                            for name in DISPATCH_SOURCES})
    rows.append(dispatch)
    for engine in common.ENGINES:
        tasks = [(record['input_id'], task) for record in frozen_rows[engine] for task in record.get('constructed_tasks', [])]
        sources = sorted({identity for identity, _ in tasks})
        detected = {identity for identity in sources
                    if all(task['fault']['radaccord']['status'] == 'violated' for i, task in tasks if i == identity)}
        mechanisms = sorted({task['mechanism'] for _, task in tasks})
        rows.append({'row': 3, 'label': EVIDENCE_LABEL, 'engine': engine,
                     'evidence': 'constructed restoration tasks: upstream faults detected by the standalone check',
                     'sources_with_tasks': len(sources), 'sources_all_faults_detected': len(detected),
                     'expected': expected.get('restoration_sources_per_engine'),
                     'per_mechanism': {mechanism: {
                         'faults_detected': sum(task['fault']['radaccord']['status'] == 'violated'
                                                for _, task in tasks if task['mechanism'] == mechanism),
                         'controls_satisfied': sum(task['valid_control']['radaccord']['status'] == 'satisfied'
                                                   for _, task in tasks if task['mechanism'] == mechanism),
                         'corrections_restored': sum(task['restored_declared_relationship'] is True
                                                     for _, task in tasks if task['mechanism'] == mechanism),
                         'tasks': sum(task['mechanism'] == mechanism for _, task in tasks)}
                         for mechanism in mechanisms},
                     'source': f'results/prospective_coverage/{engine}/cases.jsonl',
                     'sha256': frozen_rows['sha256'][engine], 'sha256_verified': frozen_rows['verified'][engine]})
    return rows


def constructed_task_consistency(plan, controllers, frozen):
    """The harness recomputes the constructed tasks on the first slot of each source in every controller; they
    are computed on the unperturbed pair and must equal the frozen ones."""
    result = {}
    for (engine, perturbation), control in sorted(controllers.items()):
        compared = equal = 0
        for slot, record in control['by_slot'].items():
            if 'constructed_tasks' in record:
                compared += 1
                equal += record['constructed_tasks'] == frozen[engine].get(slot, {}).get('constructed_tasks')
        result[f'{engine}_{perturbation}'] = {'compared': compared, 'identical_to_frozen': equal}
    return result


def execution_summary(ctx, controllers, spv):
    """Descriptive: the run record of every attempt (job records, interruption, code watch, host check) and the
    workers whose power window was not on AC (Section 1.5 item 7; E5 has no timing endpoint, so nothing is
    excluded)."""
    attempts = []
    for number, label, public, _ in common.existing_attempts(ctx['public_base'], ctx['private_base']):
        record = read_json(public/'run_record.json') or {}
        attempts.append({
            'attempt': label, 'run_record_present': bool(record),
            'run_record_sha256': common.sha256_file(public/'run_record.json') if record else None,
            'interrupted': record.get('interrupted'), 'closed_out_utc': record.get('closed_out_utc'),
            'code_unchanged_during_run': record.get('code_unchanged_during_run'),
            'code_first_change': (record.get('code_watch') or {}).get('first_change')
            if isinstance(record.get('code_watch'), dict) else None,
            'max_concurrent_jobs_observed': record.get('max_concurrent_jobs_observed'),
            'host_check': record.get('host_check'),
            'controller_startup_failures': record.get('controller_startup_failures'),
            'ledgers_with_truncated_final_line': record.get('ledgers_with_truncated_final_line'),
            'ledgers_damaged': record.get('ledgers_damaged'),
            'technical_retry': record.get('technical_retry'),
            'stray_files_in_working_directories': record.get('stray_files_in_working_directories'),
            'jobs': [{key: job.get(key) for key in ('name', 'exit_code', 'wall_seconds', 'ledger_records', 'planned',
                                                    'not_started', 'startup_failed', 'terminated_by_launcher',
                                                    'termination_reason')} for job in record.get('jobs', [])]})
    windows = [row.get('revision_worker_window') or {} for control in controllers.values()
               for row in control['by_slot'].values()]+[row.get('revision_worker_window') or {}
                                                         for row in spv['by_slot'].values()]
    first = attempts[0]
    return {'run_record_present': first['run_record_present'], 'interrupted': first['interrupted'],
            'max_concurrent_jobs_observed': first['max_concurrent_jobs_observed'],
            'stray_files_in_working_directories': first['stray_files_in_working_directories'],
            'code_unchanged_during_run_every_attempt': all(item['code_unchanged_during_run'] is True
                                                          for item in attempts),
            'attempts': attempts, 'jobs': first['jobs'],
            'worker_records': len(windows),
            'workers_with_ac_line_not_online': sum(any((window.get(key) or {}).get('ac_line') != 'online'
                                                       for key in ('power_before', 'power_after'))
                                                   for window in windows)}


# ------------------------------------------------------------------ negative results and expected structure

def negative_results(rows, gate, stability):
    satisfied = [{key: row[key] for key in ('engine', 'perturbation', 'slot', 'input_id', 'collection', 'workflow',
                                            'int_status', 'int_coverage', 'spv', 'p0_gate_pass')}
                 for row in rows if row['perturbation'] not in ('P0', 'P7') and row['activity'] == 'active'
                 and row['int'] == 'S']

    def listed(row):
        return {key: row.get(key) for key in ('engine', 'slot', 'input_id', 'collection', 'workflow', 'gate_status',
                                              'p0_final_state', 'p0_reason_code')} | {
            'failed_criteria': sorted(name for name, value in row.get('checks', {}).items() if not value),
            'vectors': row.get('vectors'), 'hooks_inactive': row.get('hooks_inactive'),
            'record_present': row.get('record_present')}

    not_reproduced = [listed(row) for row in gate['slots'] if row.get('gate_status') == 'not_reproduced']
    failed_or_absent = [listed(row) for row in gate['slots'] if row.get('gate_status') in ('p0_failed', 'p0_absent')]
    return {'active_perturbation_at_decidable_int_reported_satisfied': satisfied,
            'p0_hook_control_not_reproduced': not_reproduced,
            'p0_hook_control_failed_or_absent': failed_or_absent,
            'spv_verdict_changed_under_perturbation': stability['mirp_spv_verdict_changes'],
            'spv_relevant_evidence_changed_under_perturbation': stability['evidence_changes_against_p0'],
            'counts': {'active_perturbation_at_decidable_int_reported_satisfied': len(satisfied),
                       'p0_hook_control_not_reproduced': len(not_reproduced),
                       'p0_hook_control_failed_or_absent': len(failed_or_absent),
                       'spv_verdict_changed_under_perturbation': len(stability['mirp_spv_verdict_changes']),
                       'spv_relevant_evidence_changed_under_perturbation': len(stability['evidence_changes_against_p0'])}}


def frozen_tie_slots(frozen_rows):
    """PyRadiomics resampled slots whose frozen feature_input:original is unavailable through the tie mechanism."""
    slots = {}
    for record in frozen_rows['pyradiomics']:
        if common.workflow_family(record['workflow']) == 'identity':
            continue
        feature = checkpoints(record).get('feature_input:original') or {}
        if feature.get('status') == 'unavailable' and feature.get('reason_code') == common.TIE_REASON:
            slots[record['slot']] = {'input_id': record['input_id'], 'collection': record['collection'],
                                     'workflow': record['workflow']}
    return slots


def expected_structure(ctx, rows, impact, stability, frozen_rows):
    expected = ctx.get('expected', {})
    ties = frozen_tie_slots(frozen_rows)
    tie_set = set(ties)
    comparison = {}
    for perturbation in common.PERTURBATIONS['pyradiomics']:
        members = [row for row in rows if row['engine'] == 'pyradiomics' and row['perturbation'] == perturbation
                   and row['workflow_family'] != 'identity']
        completed = {row['slot']: row for row in members if row['final_state'] == 'completed'}
        unavailable = {slot for slot, row in completed.items() if row['int'] == 'U'}
        comparison[perturbation] = {
            'resampled_pairs': len(members), 'completed': len(completed), 'int_unavailable': len(unavailable),
            'int_unavailable_at_tie_slots': len(unavailable & tie_set),
            'int_unavailable_at_other_slots': sorted(unavailable-tie_set),
            'tie_slots_not_unavailable': [{'slot': slot, 'int': completed[slot]['int'],
                                           'final_state': completed[slot]['final_state']}
                                          for slot in sorted(tie_set-unavailable) if slot in completed],
            'tie_slots_without_completed_pair': sorted(tie_set-set(completed)),
            'matches_tie_slots': unavailable == tie_set}
    p1a = [entry for entry in impact['per_pair'] if entry['engine'] == 'pyradiomics' and entry['perturbation'] == 'P1a'
           and 'not_evaluated' not in entry]
    return {'stated_in_advance': ['SPV is unaffected by construction.',
                                  'INT is V for active perturbations wherever the checkpoint is decidable.',
                                  'INT abstains (U) in the 33 PyRadiomics resampled tie slots.',
                                  'P1a has zero impact on PyRadiomics features but is a physical discrepancy.'],
            'spv_changes': len(stability['mirp_spv_verdict_changes'])+len(stability['evidence_changes_against_p0']),
            'active_decidable_int_satisfied': sum(row['perturbation'] not in ('P0', 'P7') and row['activity'] == 'active'
                                                  and row['int'] == 'S' for row in rows),
            'pyradiomics_resampled_tie_slots_frozen': [{'slot': slot, **value} for slot, value in sorted(ties.items())],
            'pyradiomics_resampled_tie_slots_found': len(ties),
            'pyradiomics_resampled_tie_slots_expected': expected.get('pyradiomics_resampled_tie_slots'),
            'pyradiomics_resampled_tie_slots_as_expected': None if expected.get('pyradiomics_resampled_tie_slots') is None
            else len(ties) == expected['pyradiomics_resampled_tie_slots'],
            'pyradiomics_resampled_int_unavailable_against_tie_slots': comparison,
            'pyradiomics_resampled_int_unavailable_per_perturbation': {
                key: value['int_unavailable'] for key, value in comparison.items()},
            'pyradiomics_p1a_pairs_evaluated': len(p1a),
            'pyradiomics_p1a_pairs_with_any_exact_feature_difference': sum(entry['exact_feature_differences'] > 0
                                                                          for entry in p1a),
            'pyradiomics_p1a_int_verdicts': dict(Counter(row['int'] for row in rows if row['engine'] == 'pyradiomics'
                                                         and row['perturbation'] == 'P1a'
                                                         and row['activity'] == 'active'))}


# ------------------------------------------------------------------ frozen and E0b references

def frozen_references(ctx):
    rows, by_slot, sha, verified = {}, {}, {}, {}
    for engine in common.ENGINES:
        path = ctx['frozen_coverage']/engine/'cases.jsonl'
        data = path.read_bytes()
        sha[engine] = common.sha256_bytes(data)
        expected = (ctx.get('frozen_ledger_sha256') or {}).get(engine)
        verified[engine] = None if expected is None else sha[engine] == expected
        rows[engine] = [json.loads(line) for line in data.decode('utf-8').splitlines() if line.strip()]
        by_slot[engine] = {row['slot']: row for row in rows[engine]}
    return {**rows, 'sha256': sha, 'verified': verified}, by_slot


def e0b_references(ctx, metadata):
    """The E0b gate record must equal the SHA-256 recorded at launch (run_metadata e0b_gate, or the value the context
    names) and each E0b ledger the SHA-256 in that gate record; otherwise the analysis refuses."""
    gate_path = ctx['e0b_public']/'gate.json'
    gate_bytes = gate_path.read_bytes()
    expected = ctx.get('e0b_gate_sha256') or ((metadata or {}).get('e0b_gate') or {}).get('sha256')
    gate_sha = common.sha256_bytes(gate_bytes)
    if expected is None or gate_sha != expected:
        raise SystemExit('The E0b gate record differs from the SHA-256 recorded when E5 started (or none was '
                         'recorded); the analysis refuses.')
    gate = json.loads(gate_bytes.decode('utf-8'))
    records, ledgers = {}, {}
    for engine in common.ENGINES:
        data = (ctx['e0b_public']/engine/'cases.jsonl').read_bytes()
        ledgers[engine] = common.sha256_bytes(data)
        if ledgers[engine] != ((gate.get('engines') or {}).get(engine) or {}).get('e0b_cases_sha256'):
            raise SystemExit(f'The E0b {engine} ledger differs from the SHA-256 in the E0b gate record; the analysis '
                             'refuses.')
        records[engine] = {row['slot']: row for row in (json.loads(line) for line in data.decode('utf-8').splitlines()
                                                        if line.strip())}
    return {'records': records, 'gate': gate,
            'checks': {'gate_sha256': gate_sha, 'gate_sha256_equals_launch_record': True,
                       'ledgers_sha256': ledgers, 'ledgers_equal_gate_record': True}}


# ------------------------------------------------------------------ outputs

def flat(value):
    if value is None:
        return ''
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, (dict, list)):
        return common.canonical(value)
    return value


def write_csv(path, rows, columns, label):
    with Path(path).open('w', encoding='utf-8', newline='') as handle:
        handle.write('# '+label+'\n')
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction='ignore', lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({key: flat(row.get(key)) for key in columns})


def crosstab_columns(row):
    out = dict(row)
    for spv, counts in row['crosstab'].items():
        for key, value in counts.items():
            out[f"{spv.replace('=', '_')}__{key.replace('=', '_')}"] = value
    return out


CROSSTAB_KEYS = [f'SPV_{spv}__INT_{value}' for spv in SPV_CATEGORIES for value in INT_CATEGORIES]
CELL_COLUMNS = ['p0_gate_engine', 'p0_gate_rule', 'planned', 'completed', 'denominator', 'active',
                'activity_not_observed', 'proportion_detected_only_by_interception', 'detected_only_by_interception',
                'detected_only_by_interception_spv_s_i_u', 'proportion_detected_only_by_interception_spv_s_i_u',
                'detected_only_by_interception_spv_without_verdict', 'int_decidability_rate',
                'int_decidable_over_denominator', 'int_decidable', 'int_undecidable', 'int_failed', 'detected_by_both',
                'detected_only_by_spv', 'recorded_active_only', 'completed_and_preserved', 'not_constructible',
                'excluded_p0_gate_failed', 'endpoint_pairs', 'inactive', 'activity_inconsistent_between_arms',
                'activity_unknown_completed', 'int_counts', 'spv_counts', 'int_coverage_counts', 'final_states',
                'attempts']


def label_text(ctx):
    freeze = common.harness_constants({'REVISION_FREEZE_SHA256'})['REVISION_FREEZE_SHA256']
    return (common.LABEL+' (designed after peer review and after the frozen results were known; prespecified in the '
            f'revision protocol, freeze record SHA-256 {freeze}, before its own execution; author-run)')


def write_files(out, ctx, result):
    label = label_text(ctx)
    tables = {
        'T-E5.1': {'table': 'T-E5.1', 'label': common.LABEL, 'label_full': label,
                   'content': 'SPV x INT over the denominator (active pairs and pairs whose activity was not observed '
                              'because they did not complete), by engine x collection x workflow x perturbation '
                              '(primary endpoint), by engine x workflow, by engine x workflow x perturbation class, the '
                              'sensitivity view including slots that failed the P0 gate, the P0 gate status per engine, '
                              'the P0 baseline and the existing-evidence rows',
                   'categories': common.CATEGORY_MEANING, 'perturbation_classes': PERTURBATION_CLASSES,
                   **result['primary'], 'existing_evidence': result['existing_evidence']},
        'T-E5.2': {'table': 'T-E5.2', 'label': common.LABEL, 'label_full': label,
                   'content': 'Feature impact |f_pert - f_P0| / IQR_f per perturbation over every completed pair of a '
                              'slot that passed the P0 gate (active pairs also summarised alone); fraction of features '
                              '> 0.10 IQR; spread groups; P7 endpoint',
                   'rows': result['feature_impact']['table'], 'spread_groups': result['feature_impact']['spread_groups'],
                   'spread_groups_incomplete': result['feature_impact']['spread_groups_incomplete'],
                   'p7': result['p7']},
        'T-E5.3': {'table': 'T-E5.3', 'label': common.LABEL, 'label_full': label,
                   'content': 'Per-pair ledger summary, the PyRadiomics SPV units and the P0 gate',
                   'pairs': result['pairs'], 'spv_units': result['spv_consistency']['units'],
                   'p0_gate': {key: value for key, value in result['p0_gate'].items()}}}
    payloads = {'e5_analysis.json': result, **{f'{name}.json': value for name, value in tables.items()}}
    for name, value in payloads.items():
        text = json.dumps(value, indent=1, sort_keys=True, allow_nan=False)+'\n'
        if not common.path_free(text):
            raise ValueError(f'{name} would contain an absolute path.')
        (out/name).write_text(text, encoding='utf-8', newline='\n')
    primary_rows = result['primary']
    write_csv(out/'T-E5.1_by_perturbation.csv', [crosstab_columns(row) for row in primary_rows['by_perturbation']],
              ['engine', 'collection', 'workflow', 'perturbation']+CELL_COLUMNS+CROSSTAB_KEYS, label)
    write_csv(out/'T-E5.1_by_workflow.csv', [crosstab_columns(row) for row in primary_rows['by_workflow_family']],
              ['engine', 'workflow_family', 'perturbation']+CELL_COLUMNS+CROSSTAB_KEYS, label)
    write_csv(out/'T-E5.1_compact_by_class.csv', [crosstab_columns(row) for row in primary_rows['by_class']],
              ['engine', 'workflow_family', 'perturbation_class']+CELL_COLUMNS+CROSSTAB_KEYS, label)
    write_csv(out/'T-E5.1_sensitivity_by_perturbation.csv',
              [crosstab_columns(row) for row in primary_rows['sensitivity_by_perturbation']],
              ['engine', 'collection', 'workflow', 'perturbation']+CELL_COLUMNS+CROSSTAB_KEYS, label)
    write_csv(out/'T-E5.1_p0_gate_by_engine.csv', primary_rows['p0_gate_by_engine'],
              ['engine', 'gate_status_text', 'slots', 'passed', 'engine_passes', 'status_counts'], label)
    write_csv(out/'T-E5.1_existing_evidence.csv', result['existing_evidence'],
              ['row', 'label', 'engine', 'evidence', 'count', 'expected', 'entries_naming_the_test', 'scenarios_found',
               'violating_intensity_voxels',
               'expected_violating_intensity_voxels', 'counts_equal_expected', 'all_feature_inputs_violated',
               'all_exports_satisfied', 'all_tables_exact', 'sources_with_tasks',
               'sources_all_faults_detected', 'source', 'sha256', 'sha256_verified'], label)
    write_csv(out/'T-E5.2_feature_impact.csv', result['feature_impact']['table'],
              ['engine', 'collection', 'workflow', 'perturbation', 'perturbation_class', 'pairs', 'pairs_evaluated',
               'pairs_evaluated_by_activity', 'not_evaluated', 'spread_units', 'spread_group_complete',
               'features_evaluated', 'fraction_above_0_10_iqr', 'max_impact', 'pairs_with_any_exact_difference',
               'active_only', 'family_median_fraction', 'excluded_feature_cases'], label)
    write_csv(out/'T-E5.2_p7.csv', result['p7']['table'],
              ['engine', 'collection', 'workflow', 'planned', 'excluded_p0_gate_failed', 'denominator', 'active',
               'activity_not_observed', 'final_states', 'shape_dispatch_verdicts',
               'shape_dispatch_verdicts_recorded_active_only', 'feature_input_verdicts',
               'feature_input_verdict_equals_p0', 'shape_feature_fraction_above_0_10_iqr',
               'other_feature_fraction_above_0_10_iqr', 'pairs_with_any_non_shape_feature_above', 'pairs_evaluated',
               'pairs_evaluated_active', 'shape_feature_fraction_above_0_10_iqr_active_only'], label)
    write_csv(out/'T-E5.3_pairs.csv', result['pairs'],
              ['engine', 'perturbation', 'perturbation_class', 'slot', 'input_id', 'collection', 'workflow',
               'workflow_family', 'partner_input_id', 'p0_gate_pass', 'attempt', 'first_attempt_state',
               'recorded_perturbation_matches_plan', 'final_state', 'reason_code', 'constructible',
               'not_constructible_reason', 'activity', 'activity_not_observed', 'in_denominator', 'active_arm_a',
               'active_arm_b', 'injection_calls', 'arm_calls_identical', 'int', 'int_status', 'int_entries',
               'int_coverage', 'spv', 'spv_status', 'spv_source', 'pair_preserved', 'pair_state', 'loaded_input',
               'shape_dispatch', 'export', 'impact_evaluated', 'impact_above', 'impact_fraction', 'impact_max',
               'exact_feature_differences', 'impact_not_evaluated'], label)
    write_csv(out/'T-E5.3_spv_units.csv', result['spv_consistency']['units'],
              ['slot', 'input_id', 'collection', 'workflow', 'route', 'attempt', 'first_attempt_state', 'final_state',
               'reason_code', 'spv', 'spv_status', 'frozen_loaded_input_status', 'externalised_route_gate_passed',
               'save_round_trip_exact', 'route_valid', 'internal_route_digest_equals_frozen_native_output',
               'candidate_equals_p0_loaded_input', 'candidate_equals_frozen_loaded_input',
               'check_equals_p0_loaded_input_evidence'], label)
    write_csv(out/'T-E5.3_p0_gate.csv', [{**row, **row.get('checks', {}), **{
        f'vectors_{key}': value for key, value in row.get('vectors', {}).items()}} for row in result['p0_gate']['slots']],
              ['engine', 'slot', 'input_id', 'collection', 'workflow', 'gate_status', 'gate_pass', 'p0_final_state',
               'p0_reason_code', 'attempt', 'record_present',
               'full_record_identical', 'e0b_record_identical', 'hooks_inactive', 'descriptor_identical',
               'completed_identical', 'exact_preservation_identical', 'native_output_digest_identical',
               'observed_output_digest_identical', 'report_feature_digest_identical', 'pair_state_identical',
               'checkpoint_names_identical', 'checkpoint_states_identical', 'observed_input_digests_identical',
               'source_digests_identical', 'constructed_tasks_identical', 'comparison_details_identical',
               'declarations_identical', 'checker_source_identical', 'checkpoint_fields_identical',
               'full_record_identical_excluding_run_specific', 'vectors_arms_equal_e0b',
               'vectors_arms_identical_within_pair'], label)
    for path in out.glob('T-E5.*.csv'):
        if not common.path_free(path.read_text(encoding='utf-8')):
            raise ValueError(f'{path.name} contains an absolute path.')


def write_outputs(ctx, result):
    """Write every output into a staging folder, check that none holds a path, then rename it to the new output
    folder; an existing output folder is never overwritten, and on any failure nothing is published."""
    out = Path(ctx['output_dir'])
    if out.exists():
        raise SystemExit('The E5 analysis folder already exists; the analysis never overwrites its outputs.')
    staging = out.parent/f'.{out.name}_staging'
    if staging.exists():
        raise SystemExit('A staging folder of an earlier analysis exists; remove it after inspection.')
    staging.mkdir(parents=True)
    try:
        write_files(staging, ctx, result)
    except Exception as error:
        shutil.rmtree(staging, ignore_errors=True)
        raise SystemExit(f'The analysis outputs were not written ({type(error).__name__}: {error}); nothing was '
                         'published.')
    staging.rename(out)


# ------------------------------------------------------------------ main analysis

def analyse(ctx):
    plan, metadata, plan_checks = load_plan(ctx)
    attempts = common.existing_attempts(ctx['public_base'], ctx['private_base'])
    controllers = {}
    for entry in plan['controllers']:
        if entry['kind'] == 'harness':
            controllers[(entry['engine'], entry['perturbation'])] = load_controller(
                ctx, plan, entry['engine'], entry['perturbation'], attempts)
    spv = load_spv(ctx, plan, attempts)
    frozen_rows, frozen = frozen_references(ctx)
    e0b = e0b_references(ctx, metadata)
    gate = p0_gate(ctx, controllers, frozen, e0b)
    rows = pair_rows(plan, controllers, spv, gate)
    stability = spv_stability(plan, controllers, rows)
    impact = feature_impact(ctx, plan, controllers, rows, gate, e0b)
    mismatched = [{key: row[key] for key in ('engine', 'perturbation', 'slot', 'partner_input_id')}
                  for row in rows if row['recorded_perturbation_matches_plan'] is False]
    result = {
        'schema': SCHEMA, 'protocol_id': common.PROTOCOL_ID, 'experiment': common.EXPERIMENT,
        'label': common.LABEL, 'label_full': label_text(ctx), 'protocol_section': '10.5', 'analysed_utc': now(),
        'analysis_script_sha256': common.sha256_file(Path(__file__).resolve()),
        'common_module_sha256': common.sha256_file(HERE.parent/'e5_common.py'),
        'guards': ctx.get('guards'),
        'inputs': {'plan_sha256': metadata.get('plan_sha256'), 'partner_map_sha256': metadata.get('partner_map_sha256'),
                   'interpretations_sha256': plan.get('interpretations_sha256'),
                   'frozen_ledgers_sha256': frozen_rows['sha256'], 'frozen_ledgers_verified': frozen_rows['verified'],
                   'e0b': e0b['checks']},
        'attempts': [label for _, label, _, _ in attempts],
        'integrity': {'plan': plan_checks,
                      'controllers': {f'{engine}_{perturbation}': control['checks']
                                      for (engine, perturbation), control in sorted(controllers.items())},
                      'ledgers': {f'{engine}_{perturbation}': control['ledgers']
                                  for (engine, perturbation), control in sorted(controllers.items())},
                      'spv': spv['checks'], 'spv_ledgers': spv['ledgers'],
                      'pairs_whose_recorded_perturbation_or_partner_differs_from_plan': mismatched},
        'definitions': {'categories': common.CATEGORY_MEANING, 'int_checkpoint': INT_CHECKPOINT,
                        'mirp_spv_checkpoint': MIRP_EXPORT_CHECKPOINT, 'impact_threshold': common.IMPACT_THRESHOLD,
                        'perturbation_classes': PERTURBATION_CLASSES,
                        'analysis_rules': plan.get('analysis_rules'),
                        'active': 'the perturbed argument differs from the unperturbed one in an array element or a '
                                  'geometry field in both arms (harness record, independent of RadAccord); pairs '
                                  'whose arms disagree are listed and not counted as active',
                        'denominator': 'active pairs plus pairs of P1a-P7 that did not complete and whose activity was '
                                       'not observed (INT = F, flagged activity_not_observed)',
                        'endpoint_pairs': 'pairs whose slot passed the P0 gate; the others are counted per cell, listed '
                                          'with the P0 gate and included in the sensitivity view',
                        'decidability_rate': '(S + V) / (S + V + I + U) among denominator pairs with an INT verdict '
                                             '(F, no verdict, counted separately); (S + V) / denominator alongside',
                        'detected_only_by_interception': 'INT = V and SPV != V over the denominator (Section 10.5), '
                                                         'broken down into SPV S, I or U and SPV without a verdict '
                                                         '(F or G)'},
        'final_states': {f'{engine}_{perturbation}': dict(Counter(
            row['final_state'] for row in rows if row['engine'] == engine and row['perturbation'] == perturbation))
            for (engine, perturbation) in sorted(controllers)},
        'activity': {f'{engine}_{perturbation}': dict(Counter(
            row['activity'] for row in rows if row['engine'] == engine and row['perturbation'] == perturbation))
            for (engine, perturbation) in sorted(controllers)},
        'activity_anomalies': [{key: row[key] for key in ('engine', 'perturbation', 'slot', 'activity', 'active_arm_a',
                                                          'active_arm_b', 'arm_calls_identical', 'final_state')}
                               for row in rows if row['perturbation'] != 'P0' and (
                                   (row['final_state'] == 'completed' and row['activity'] != 'active')
                                   or row['activity'] == 'inconsistent'
                                   or (row['activity'] == 'active' and not row['arm_calls_identical']))],
        'pairs_activity_not_observed': [{key: row[key] for key in ('engine', 'perturbation', 'slot', 'final_state',
                                                                   'reason_code', 'p0_gate_pass')}
                                        for row in rows if row['activity_not_observed']],
        'p0_activity_anomalies': [{key: row[key] for key in ('engine', 'slot', 'activity', 'final_state')}
                                  for row in rows if row['perturbation'] == 'P0' and row['activity'] != 'inactive'],
        'pairs_from_technical_retries': [{key: row[key] for key in ('engine', 'perturbation', 'slot', 'attempt',
                                                                    'first_attempt_state', 'final_state')}
                                         for row in rows if row['attempt'] not in (None, 'first')],
        'pairs_completed_without_exact_preservation': [
            {key: row[key] for key in ('engine', 'perturbation', 'slot', 'input_id', 'workflow')}
            for row in rows if row['final_state'] == 'completed' and row['pair_preserved'] is not True],
        'p0_gate': gate,
        'primary': primary(rows, gate),
        'spv_consistency': spv_consistency(plan, spv, controllers, frozen),
        'spv_stability': stability,
        'feature_impact': impact,
        'p7': p7_endpoint(rows, impact),
        'existing_evidence': existing_evidence(ctx, frozen_rows),
        'constructed_task_consistency': constructed_task_consistency(plan, controllers, frozen),
        'execution': execution_summary(ctx, controllers, spv),
        'pairs': rows}
    result['negative_results'] = negative_results(rows, gate, stability)
    result['expected_structure'] = expected_structure(ctx, rows, impact, stability, frozen_rows)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--deviation', help='D<n> of the DEVIATIONS.md entry recording a change of the analysis code '
                                            'after the run record was written')
    args = parser.parse_args()
    ctx = real_context(args.roots)
    ctx['guards'] = guards(ctx, args.deviation)
    result = analyse(ctx)
    write_outputs(ctx, result)
    brief = {'p0_gate': result['p0_gate']['per_engine'], 'negative_result_counts': result['negative_results']['counts'],
             'spv_externalised_route_gate': [result['spv_consistency']['externalised_route_gate_passed'],
                                             result['spv_consistency']['externalised_route_units']],
             'final_states': result['final_states'], 'attempts': result['attempts']}
    print(json.dumps(brief, indent=1))


if __name__ == '__main__':
    main()
