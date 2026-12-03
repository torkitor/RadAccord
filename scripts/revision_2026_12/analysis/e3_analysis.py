"""E3 analysis (REVISION_PROTOCOL.md Sections 8.6, 8.7, 12 and 13): T-E3.1, T-E3.2, T-E3.3.

    python -I -B -X utf8 scripts/revision_2026_12/analysis/e3_analysis.py [--run-dir <public E3 folder>]

Reads only the public, path-free records of one E3 run (plan.json and its binding, the calibration and
clinical ledgers with their technical-retry ledgers, attempt_starts.jsonl, the declarability records,
environment_torchio.json and run_record.json) and writes a new folder tables/ beside them. The plan's
SHA-256 must equal the value bound before the first worker. When run_record.json exists, every public
record it hashes must be unchanged (otherwise the analysis refuses), and the SHA-256 of this script is
compared with the E3 code hashes of the run (a difference is reported as a deviation to record,
Section 1.4); the summary records this script's SHA-256 either way.

Final states: every planned unit (calibration and clinical) keeps one state; a unit with an attempt
start and no ledger record is started_without_record, a unit without an attempt start is unstarted. A
unit run again by a technical retry (Section 1.5 item 2) takes the retry's record, labelled, and its
first attempt is listed in attempts.csv. Outcomes (Section 8.6): among active faults of completed
units, violated = detected, satisfied = missed, indeterminate / unavailable / reader refusal =
abstained; controls: satisfied, abstained, false alarm (violated). C1 and C2 are reported for the
SimpleITK decoder (primary; the frozen from_sitk and source_geometry comparators) and the nibabel
decoder; C4 is reported separately and is never counted as a miss, and a C4 stage that did not
complete is counted apart from abstention. For C3 detections the basis is reported: whether the
faulted component (ROI for F1 and F6, position for F2-F5) is violated, and whether the paired control
is itself a false alarm. Operations that are not declarable (a C3 outcome on the controls), not
executed (installation) and calibration_incomplete are reported under separate keys. Inactive faults
and faults whose activity could not be computed are counted and excluded from the detection counts.
Each output carries the Section 0.2 label (a "label" field in JSON, a "label" column in CSV). Analysis
runs in ENV_TOOLS; quantiles use numpy.percentile(method="linear").
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import e3_design as design  # noqa: E402

LABEL = design.LABEL
COMPARATOR_COLUMNS = (('C1', 'sitk'), ('C1', 'nibabel'), ('C2', 'sitk'), ('C2', 'nibabel'), ('C3', None))
RETRY_LEDGER = re.compile(r'^(calibration|cases)_retry_(\d+)\.jsonl$')
DECLARABILITY_RETRY = re.compile(r'^declarability_retry_(\d+)\.json$')
THIS_FILE_KEY = 'analysis/e3_analysis.py'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_jsonl(path):
    """Ledger rows; a line cut by an interruption is skipped and counted."""
    rows, unreadable = [], 0
    if Path(path).is_file():
        for line in Path(path).read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                unreadable += 1
    return rows, unreadable


def write_json(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps({'label': LABEL, **value}, indent=1, sort_keys=True, allow_nan=False) + '\n')


def write_csv(path, rows, columns):
    with Path(path).open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=['label', *columns], extrasaction='ignore', lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({'label': LABEL, **{key: ('' if row.get(key) is None else row.get(key)) for key in columns}})


def retry_ledgers(run, phase):
    found = {}
    for path in run.iterdir():
        match = RETRY_LEDGER.match(path.name)
        if match and match.group(1) == phase:
            found[int(match.group(2))] = path
    return [found[number] for number in sorted(found)]


def ledgers(run, phase):
    """(first-attempt rows, retry rows, unreadable line count) of one phase."""
    first, unreadable = read_jsonl(run / ('calibration.jsonl' if phase == 'calibration' else 'cases.jsonl'))
    retries = []
    for path in retry_ledgers(run, 'calibration' if phase == 'calibration' else 'cases'):
        rows, bad = read_jsonl(path)
        retries += rows
        unreadable += bad
    return first, retries, unreadable


def final_states(planned, first, retries, starts):
    """One effective record per planned unit, including started_without_record, unstarted and retries."""
    try:
        merged = design.merge_attempts(planned, first, retries, starts)
    except ValueError as error:
        raise SystemExit(f'The ledgers are inconsistent: {error}')
    for unit in planned:
        row = merged[unit['unit_id']]
        for key in ('phase', 'fault_class', 'producer', 'source_id', 'role', 'arms', 'partner_id'):
            if row.get(key) != unit.get(key):
                raise SystemExit(f'Ledger record {row.get("unit_id")} differs from the plan in {key}.')
    return merged


def arm_result(row, arm):
    return (((row.get('check') or {}).get('arms') or {}).get(arm)) or {}


def comparator_status(result, comparator, decoder):
    if comparator == 'C3':
        return (result.get('c3') or {}).get('status')
    return ((result.get(comparator.lower()) or {}).get(decoder) or {}).get('status')


def c3_abstention_reason(result):
    c3 = result.get('c3') or {}
    if c3.get('status') in ('indeterminate', 'unavailable'):
        return c3.get('reader_reason') or c3.get('reason') or c3.get('reason_code') or c3.get('status')
    return None


def arms_for(rows, fault, producer, arm):
    """Rows of one fault class and producer: fault/control units, or F6 pair units (both arms)."""
    return [row for row in rows if row['fault_class'] == fault and row['producer'] == producer
            and (row.get('role') == 'pair' or row.get('role') == arm)]


def faulted_component_violated(fault, c3):
    """Section 8.6 basis of a C3 detection: the component the fault changes (ROI for F1/F6, position for F2-F5)."""
    if design.FAULTED_COMPONENT[fault] == 'roi':
        return bool((c3.get('violating_roi_voxels') or 0) > 0)
    return (c3.get('checks') or {}).get('position') is False


def paired_control(rows_by_key, row):
    """C3 status of the paired control: the control unit of the same source (F1-F5) or the control arm (F6)."""
    if row.get('role') == 'pair':
        return comparator_status(arm_result(row, 'control'), 'C3', None) if row['final_state'] == 'completed' else None
    control = rows_by_key.get((row['fault_class'], row['producer'], row['source_id'], 'control'))
    if control is None or control['final_state'] != 'completed':
        return None
    return comparator_status(arm_result(control, 'control'), 'C3', None)


def c4_key(row, arm):
    status = (((row.get('c4') or {}).get('arms') or {}).get(arm) or {}).get('status')
    return status if status else 'stage_not_completed_' + str(row.get('c4_state'))


def detection_matrix(rows, declarability):
    matrix, compact, c4_rows, missed, details = [], [], [], [], []
    rows_by_key = {(row['fault_class'], row['producer'], row['source_id'], row.get('role')): row for row in rows}
    for fault, spec in design.FAULT_CLASSES.items():
        for producer in spec['producers']:
            units = arms_for(rows, fault, producer, 'fault')
            states = {state: sum(row['final_state'] == state for row in units) for state in design.FINAL_STATES}
            active, inactive, unknown = [], 0, 0
            for row in units:
                if row['final_state'] != 'completed':
                    continue
                result = arm_result(row, 'fault')
                flag = (result.get('activity') or {}).get('active')
                if flag is True:
                    active.append((row, result))
                elif flag is False:
                    inactive += 1
                else:
                    unknown += 1
            operation = declarability.get('operations', {}).get(f'{fault}:{producer}', {})
            base = {'fault_class': fault, 'producer': producer, 'producer_label': design.PRODUCERS[producer]['label'],
                    'declarability': operation.get('state'), 'planned_fault_units': len(units),
                    **{f'state_{state}': count for state, count in states.items()},
                    'active': len(active), 'inactive': inactive, 'activity_unavailable': unknown,
                    'technical_retry_units': sum(bool(row.get('technical_retry')) for row in units)}
            cells = {}
            for comparator, decoder in COMPARATOR_COLUMNS:
                counts = {outcome: 0 for outcome in design.FAULT_OUTCOMES}
                for row, result in active:
                    counts[design.fault_outcome(comparator_status(result, comparator, decoder))] += 1
                name = comparator if decoder is None else f'{comparator}_{decoder}'
                expected = design.EXPECTED_PATTERN[fault][comparator]
                expected_outcome = {'detect': 'detected', 'miss': 'missed', 'abstain': 'abstained'}.get(expected)
                matches = None if expected_outcome is None or not active else counts[expected_outcome] == len(active)
                extra = {}
                if comparator == 'C3':
                    detected = [(row, result) for row, result in active
                                if comparator_status(result, 'C3', None) == 'violated']
                    extra = {'faulted_component': design.FAULTED_COMPONENT[fault],
                             'detected_in_faulted_component': sum(
                                 faulted_component_violated(fault, result.get('c3') or {}) for _, result in detected),
                             'detected_only_outside_faulted_component': sum(
                                 not faulted_component_violated(fault, result.get('c3') or {}) for _, result in detected),
                             'detected_with_paired_control_false_alarm': sum(
                                 paired_control(rows_by_key, row) == 'violated' for row, _ in detected)}
                matrix.append({**base, 'comparator': comparator, 'decoder': decoder or 'radaccord_readers',
                               'primary_decoder': decoder in (None, design.PRIMARY_DECODER),
                               **counts, 'expected_pattern': expected, 'all_active_match_expected': matches, **extra})
                cells[name] = counts
            for row, result in active:
                c3 = result.get('c3') or {}
                if c3.get('status') == 'satisfied' and operation.get('state') == 'declarable':
                    missed.append({'unit_id': row['unit_id'], 'fault_class': fault, 'producer': producer,
                                   'source_id': row['source_id']})
                details.append({'unit_id': row['unit_id'], 'fault_class': fault, 'producer': producer,
                                'source_id': row['source_id'], 'technical_retry': bool(row.get('technical_retry')),
                                **{(c if d is None else f'{c}_{d}'): comparator_status(result, c, d)
                                   for c, d in COMPARATOR_COLUMNS},
                                'c3_abstention_reason': c3_abstention_reason(result),
                                'c3_faulted_component': design.FAULTED_COMPONENT[fault],
                                'c3_violation_in_faulted_component': faulted_component_violated(fault, c3)
                                if c3.get('status') == 'violated' else None,
                                'paired_control_c3_status': paired_control(rows_by_key, row),
                                'c3_violating_intensity_voxels': c3.get('violating_intensity_voxels'),
                                'c3_violating_roi_voxels': c3.get('violating_roi_voxels'),
                                'c3_ambiguous_roi_voxels': c3.get('ambiguous_roi_voxels'),
                                'c3_position_check': (c3.get('checks') or {}).get('position'),
                                'c3_max_corner_error_mm': c3.get('max_corner_error_mm'),
                                'c3_candidate_reader_pairing_all_true': c3.get('candidate_reader_pairing_all_true'),
                                'image_elements_differing': (result.get('activity') or {}).get('image', {}).get(
                                    'differing_elements'),
                                'mask_elements_differing': (result.get('activity') or {}).get('mask', {}).get(
                                    'differing_elements'),
                                'max_corner_displacement_mm': (result.get('activity') or {}).get('image', {}).get(
                                    'max_corner_displacement_mm'),
                                'c4_status': (((row.get('c4') or {}).get('arms') or {}).get('fault') or {}).get('status'),
                                'c4_state': row.get('c4_state')})
            compact.append({'fault_class': fault, 'producer': design.PRODUCERS[producer]['label'],
                            'declarability': operation.get('state'), 'active': len(active),
                            **{f'{name}_D_A_M': '{}/{}/{}'.format(*(cells[name][o] for o in design.FAULT_OUTCOMES))
                               for name in ('C1_sitk', 'C2_sitk', 'C3', 'C1_nibabel', 'C2_nibabel')},
                            'C3_detected_in_faulted_component': next(
                                row['detected_in_faulted_component'] for row in matrix
                                if row['fault_class'] == fault and row['producer'] == producer and row['comparator'] == 'C3'),
                            'C3_detected_with_paired_control_false_alarm': next(
                                row['detected_with_paired_control_false_alarm'] for row in matrix
                                if row['fault_class'] == fault and row['producer'] == producer and row['comparator'] == 'C3')})
            c4 = {}
            for row, result in active:
                key = c4_key(row, 'fault')
                c4[key] = c4.get(key, 0) + 1
            c4_rows.append({'fault_class': fault, 'producer': producer, 'active': len(active),
                            **{f'c4_{key}': value for key, value in sorted(c4.items())}})
    return matrix, compact, c4_rows, missed, details


def control_table(rows, declarability):
    table, false_alarms = [], []
    for fault, spec in design.FAULT_CLASSES.items():
        for producer in spec['producers']:
            units = arms_for(rows, fault, producer, 'control')
            completed = [(row, arm_result(row, 'control')) for row in units if row['final_state'] == 'completed']
            operation = declarability.get('operations', {}).get(f'{fault}:{producer}', {})
            base = {'fault_class': fault, 'producer': producer, 'producer_label': design.PRODUCERS[producer]['label'],
                    'declarability': operation.get('state'), 'planned_control_units': len(units),
                    **{f'state_{state}': sum(row['final_state'] == state for row in units)
                       for state in design.FINAL_STATES},
                    'completed_controls': len(completed)}
            for comparator, decoder in COMPARATOR_COLUMNS:
                counts = {outcome: 0 for outcome in design.CONTROL_OUTCOMES}
                for row, result in completed:
                    counts[design.control_outcome(comparator_status(result, comparator, decoder))] += 1
                table.append({**base, 'comparator': comparator, 'decoder': decoder or 'radaccord_readers', **counts,
                              'c4_stage_not_completed': None})
            c4 = {'satisfied': 0, 'abstained': 0, 'false_alarm': 0, 'c4_stage_not_completed': 0}
            for row, result in completed:
                status = (((row.get('c4') or {}).get('arms') or {}).get('control') or {}).get('status')
                if status is None:
                    c4['c4_stage_not_completed'] += 1  # timeout, failure or no C4 stage: not a RadAccord outcome
                else:
                    c4[design.control_outcome(status)] += 1
            table.append({**base, 'comparator': 'C4', 'decoder': 'audit_pyradiomics_identity', **c4})
            for row, result in completed:
                if comparator_status(result, 'C3', None) == 'violated':
                    c3 = result.get('c3') or {}
                    false_alarms.append({'unit_id': row['unit_id'], 'fault_class': fault, 'producer': producer,
                                         'source_id': row['source_id'], 'declarability': operation.get('state'),
                                         'violating_intensity_voxels': c3.get('violating_intensity_voxels'),
                                         'violating_roi_voxels': c3.get('violating_roi_voxels'),
                                         'max_intensity_error': c3.get('max_intensity_error'),
                                         'max_corner_error_mm': c3.get('max_corner_error_mm'),
                                         'checks': json.dumps(c3.get('checks'), sort_keys=True)})
    return table, false_alarms


def f4_decoder_table(rows):
    table = []
    for row in rows:
        if row['fault_class'] != 'F4' or row['final_state'] != 'completed':
            continue
        result = arm_result(row, row['role'])
        expected = result.get('expected_affine_ras')
        for role in ('image', 'mask'):
            entry = (result.get('decoders') or {}).get(role) or {}
            header = entry.get('nibabel') or {}
            sitk = entry.get('sitk') or {}
            nib_affine, sitk_affine = header.get('nibabel_affine'), sitk.get('affine_ras')
            qform, sform = header.get('qform'), header.get('sform')

            def uses(affine, form):
                return None if affine is None or form is None else max(
                    abs(a - b) for ra, rb in zip(affine, form) for a, b in zip(ra, rb)) <= 1e-4
            table.append({'unit_id': row['unit_id'], 'source_id': row['source_id'], 'arm': row['role'], 'file': role,
                          'qform_code': header.get('qform_code'), 'sform_code': header.get('sform_code'),
                          'nibabel_affine': json.dumps(nib_affine), 'sitk_affine_ras': json.dumps(sitk_affine),
                          'nibabel_minus_source_mm': entry.get('nibabel_minus_expected_corner_error_mm'),
                          'sitk_minus_source_mm': entry.get('sitk_minus_expected_corner_error_mm'),
                          'sitk_minus_nibabel_mm': entry.get('sitk_minus_nibabel_corner_error_mm'),
                          'nibabel_equals_sform': uses(nib_affine, sform), 'nibabel_equals_qform': uses(nib_affine, qform),
                          'sitk_equals_sform': uses(sitk_affine, sform), 'sitk_equals_qform': uses(sitk_affine, qform),
                          'expected_affine_ras': json.dumps(expected)})
    return table


def calibration_table(declarability):
    rows = []
    for operation in declarability.get('operations', {}).values():
        for phantom in operation['phantoms']:
            writer = phantom.get('default_writer_reader') or {}
            rows.append({'fault_class': operation['fault_class'], 'producer': operation['producer'],
                         'producer_label': design.PRODUCERS[operation['producer']]['label'],
                         'declarability': operation['state'], **{k: v for k, v in phantom.items()
                                                                 if k != 'default_writer_reader'},
                         'default_writer_accepted': writer.get('accepted'),
                         'default_writer_reader_reason': writer.get('reader_reason')})
    return rows


def attempts_table(planned, first, retries, starts):
    """Every attempt: first-attempt records, retry records and attempt starts without a record (Section 1.5)."""
    rows = []
    recorded = set()
    for row in first + retries:
        recorded.add(row['unit_id'])
        rows.append({'unit_id': row['unit_id'], 'planned_unit_id': row.get('retry_of') or row['unit_id'],
                     'phase': row.get('phase'), 'technical_retry': bool(row.get('technical_retry')),
                     'retry_number': row.get('retry_number'), 'final_state': row['final_state'],
                     'reason_code': row.get('reason_code'), 'attempt_started_utc': row.get('attempt_started_utc')})
    planned_ids = {unit['unit_id'] for unit in planned}
    for start in starts:
        if start['unit_id'] not in recorded and (start.get('retry_of') or start['unit_id']) in planned_ids:
            rows.append({'unit_id': start['unit_id'], 'planned_unit_id': start.get('retry_of') or start['unit_id'],
                         'phase': start.get('phase'), 'technical_retry': bool(start.get('retry_of')),
                         'retry_number': start.get('retry_number'), 'final_state': 'started_without_record',
                         'reason_code': 'no_ledger_record', 'attempt_started_utc': start.get('attempt_started_utc')})
    return rows


def timing(rows):
    import numpy as np
    groups = {}
    for row in rows:
        if row['final_state'] != 'completed' or row.get('on_battery'):
            continue
        groups.setdefault((row['fault_class'], row['producer']), []).append(row['unit_wall_seconds'])
    out = []
    for (fault, producer), values in sorted(groups.items()):
        q1, median, q3 = np.percentile(values, [25, 50, 75], method='linear')
        out.append({'fault_class': fault, 'producer': producer, 'units': len(values), 'median_s': float(median),
                    'q1_s': float(q1), 'q3_s': float(q3), 'max_s': float(max(values))})
    return out


def effective_declarability(run, run_record):
    """The declarability record in force: the one named by the run record, else the latest technical-retry one."""
    if run_record is not None:
        return run_record['declarability_file']
    retries = sorted((int(DECLARABILITY_RETRY.match(path.name).group(1)), path.name) for path in run.iterdir()
                     if DECLARABILITY_RETRY.match(path.name))
    if retries:
        return retries[-1][1]
    return 'declarability.json' if (run / 'declarability.json').is_file() else None


def verify_run_record(run, run_record):
    """Every public record hashed by the run record is unchanged; returns the comparison of this script's hash."""
    if run_record is None:
        return None, None
    changed = sorted(name for name, expected in run_record.get('public_records_sha256', {}).items()
                     if not (run / name).is_file() or sha256(run / name) != expected)
    if changed:
        raise SystemExit('Public E3 records changed after the run record was written: ' + ', '.join(changed))
    for key, name in (('calibration_ledger_sha256', 'calibration.jsonl'), ('cases_ledger_sha256', 'cases.jsonl'),
                      ('attempt_starts_sha256', 'attempt_starts.jsonl'),
                      ('declarability_sha256', run_record.get('declarability_file'))):
        if run_record.get(key) is not None and sha256(run / name) != run_record[key]:
            raise SystemExit(f'{name} differs from its SHA-256 in the run record.')
    recorded = (run_record.get('e3_code_files_sha256') or {}).get(THIS_FILE_KEY)
    return True, (None if recorded is None else recorded == sha256(Path(__file__)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--run-dir', type=Path, default=ROOT / 'results' / 'revision_2026_12' / design.EXPERIMENT)
    args = parser.parse_args()
    run = args.run_dir.resolve()
    out = run / 'tables'
    if out.exists():
        raise SystemExit('The E3 tables folder already exists; analysis outputs are never overwritten.')
    plan = json.loads((run / 'plan.json').read_text(encoding='utf-8'))
    binding = json.loads((run / 'plan_binding.json').read_text(encoding='utf-8'))
    if sha256(run / 'plan.json') != binding['plan_sha256']:
        raise SystemExit('plan.json differs from the plan bound before the first worker.')
    run_record_path = run / 'run_record.json'
    run_record = json.loads(run_record_path.read_text(encoding='utf-8')) if run_record_path.is_file() else None
    run_record_verified, code_matches = verify_run_record(run, run_record)
    analysis_sha256 = sha256(Path(__file__))
    if code_matches is False:
        print('WARNING: e3_analysis.py differs from the E3 code of the run; record a deviation (Section 1.4).',
              flush=True)
    declarability_name = effective_declarability(run, run_record)
    declarability = json.loads((run / declarability_name).read_text(encoding='utf-8')) if declarability_name else {}
    starts, unreadable_starts = read_jsonl(run / 'attempt_starts.jsonl')
    calibration_first, calibration_retries, unreadable_calibration = ledgers(run, 'calibration')
    clinical_first, clinical_retries, unreadable_clinical = ledgers(run, 'clinical')
    calibration_starts = [s for s in starts if s.get('phase') == 'calibration']
    clinical_starts = [s for s in starts if s.get('phase') == 'clinical']
    calibration = final_states(plan['calibration_units'], calibration_first, calibration_retries, calibration_starts)
    clinical = final_states(plan['units'], clinical_first, clinical_retries, clinical_starts)
    rows = [clinical[unit['unit_id']] for unit in plan['units']]
    calibration_rows = [calibration[unit['unit_id']] for unit in plan['calibration_units']]
    out.mkdir()
    t1 = calibration_table(declarability)
    matrix, compact, c4_rows, missed, details = detection_matrix(rows, declarability)
    controls, false_alarms = control_table(rows, declarability)
    decoders = f4_decoder_table(rows)
    attempts = (attempts_table(plan['calibration_units'], calibration_first, calibration_retries, calibration_starts) +
                attempts_table(plan['units'], clinical_first, clinical_retries, clinical_starts))
    states = [{'unit_id': unit['unit_id'], 'effective_record_id': row.get('unit_id'), 'phase': unit.get('phase'),
               'fault_class': unit['fault_class'], 'producer': unit['producer'], 'source_id': unit['source_id'],
               'role': unit.get('role'), 'final_state': row['final_state'], 'reason_code': row.get('reason_code'),
               'technical_retry': bool(row.get('technical_retry')), 'first_attempt_state': row.get('first_attempt_state'),
               'c4_state': row.get('c4_state'), 'on_battery': row.get('on_battery'),
               'unit_wall_seconds': row.get('unit_wall_seconds')}
              for unit, row in zip(plan['calibration_units'] + plan['units'], calibration_rows + rows)]
    state_counts = {}
    for row in rows:
        state_counts[row['final_state']] = state_counts.get(row['final_state'], 0) + 1
    operations = declarability.get('operations', {})

    def operation_entry(key, value):
        return {'operation': key, 'fault_class': value['fault_class'], 'producer': value['producer'],
                'state': value['state'],
                'phantoms': [{k: phantom.get(k) for k in ('seed', 'final_state', 'reason_code', 'c3_status', 'c3_reason',
                                                          'declared_output_dtype', 'violating_intensity_voxels',
                                                          'violating_roi_voxels')} for phantom in value['phantoms']]}
    not_declarable = [operation_entry(k, v) for k, v in operations.items() if v.get('state') == 'not_declarable']
    incomplete = [operation_entry(k, v) for k, v in operations.items() if v.get('state') == 'calibration_incomplete']
    torchio_path = run / 'environment_torchio.json'
    torchio = json.loads(torchio_path.read_text(encoding='utf-8')) if torchio_path.is_file() else None
    not_executed = [{'operation': k, 'state': v['state'], 'reason_code': (torchio or {}).get('reason_code'),
                     'report': (torchio or {}).get('report'),
                     'planned_clinical_units': sum(1 for u in plan['units'] if u['fault_class'] == v['fault_class']
                                                   and u['producer'] == v['producer']),
                     'planned_calibration_units': sum(1 for u in plan['calibration_units']
                                                      if u['fault_class'] == v['fault_class']
                                                      and u['producer'] == v['producer'])}
                    for k, v in operations.items() if v.get('state') == 'not_executed_installation']
    writer_verdicts = {}
    for row in t1:
        if row.get('default_writer_accepted') is not None:
            entry = writer_verdicts.setdefault(row['producer'], {'accepted': 0, 'refused': 0, 'reasons': {}})
            entry['accepted' if row['default_writer_accepted'] else 'refused'] += 1
            if not row['default_writer_accepted']:
                reason = str(row.get('default_writer_reader_reason'))
                entry['reasons'][reason] = entry['reasons'].get(reason, 0) + 1
    summary = {'schema': 'radaccord-revision-e3-analysis-2', 'protocol_section': '8.6-8.7', 'mode': plan.get('mode'),
               'analysed_utc': datetime.now(timezone.utc).isoformat(), 'plan_sha256': binding['plan_sha256'],
               'analysis_code_sha256': analysis_sha256, 'analysis_code_equal_to_run_code': code_matches,
               'run_record_present': run_record is not None, 'run_record_hashes_verified': run_record_verified,
               'declarability_file': declarability_name,
               'declarability_sha256': sha256(run / declarability_name) if declarability_name else None,
               'cases_sha256': sha256(run / 'cases.jsonl') if (run / 'cases.jsonl').is_file() else None,
               'calibration_sha256': sha256(run / 'calibration.jsonl') if (run / 'calibration.jsonl').is_file() else None,
               'unreadable_ledger_lines': unreadable_starts + unreadable_calibration + unreadable_clinical,
               'technical_retries': (run_record or {}).get('technical_retries') or [
                   json.loads(path.read_text(encoding='utf-8')) for path in sorted(run.glob('technical_retry_*.json'))],
               'planned_units': len(rows), 'planned_counts': plan.get('counts'), 'final_states': state_counts,
               'calibration_final_states': {s: sum(r['final_state'] == s for r in calibration_rows)
                                            for s in design.FINAL_STATES},
               'negative_results': {'active_faults_missed_by_c3_in_declarable_producers': missed,
                                    'c3_false_alarms_on_controls': false_alarms,
                                    'producer_operations_not_declarable': not_declarable},
               'producer_operations_not_executed': not_executed,
               'producer_operations_calibration_incomplete': incomplete,
               'default_writer_reader_verdicts': writer_verdicts,
               'producer_configuration': plan.get('producer_configuration'),
               'declared_output_dtype': plan.get('declared_output_dtype'),
               'correction_policy': plan.get('correction_policy'),
               'torchio_arm': None if torchio is None else {key: torchio.get(key) for key in
                                                            ('available', 'report', 'reason_code', 'versions')},
               'expected_pattern': design.EXPECTED_PATTERN, 'primary_decoder_for_c1_c2': design.PRIMARY_DECODER,
               'timing_seconds_excluding_battery': timing(rows),
               'scope': 'Faults produced by unmodified third-party library calls through misuse constructed by the author; '
                        'not an estimate of spontaneous error prevalence.'}
    write_json(out / 'T-E3.1_calibration.json', {'table': 'T-E3.1', 'rows': t1, 'declarability': declarability,
                                                 'producer_configuration': plan.get('producer_configuration')})
    write_csv(out / 'T-E3.1_calibration.csv', t1,
              ['fault_class', 'producer', 'producer_label', 'declarability', 'seed', 'unit_id', 'technical_retry',
               'first_attempt_state', 'final_state', 'reason_code', 'c3_status', 'c3_reason', 'declared_output_dtype',
               'violating_intensity_voxels', 'violating_roi_voxels', 'ambiguous_intensity_voxels', 'ambiguous_roi_voxels',
               'max_intensity_error', 'max_corner_error_mm', 'default_writer_accepted', 'default_writer_reader_reason'])
    write_json(out / 'T-E3.2_detection_matrix.json', {'table': 'T-E3.2', 'rows': matrix, 'compact': compact,
                                                      'c4_separate': c4_rows, 'active_fault_details': details})
    matrix_columns = ['fault_class', 'producer', 'producer_label', 'declarability', 'comparator', 'decoder',
                      'primary_decoder', 'planned_fault_units'] + [f'state_{s}' for s in design.FINAL_STATES] + \
                     ['technical_retry_units', 'active', 'inactive', 'activity_unavailable', 'detected', 'abstained',
                      'missed', 'expected_pattern', 'all_active_match_expected', 'faulted_component',
                      'detected_in_faulted_component', 'detected_only_outside_faulted_component',
                      'detected_with_paired_control_false_alarm']
    write_csv(out / 'T-E3.2_detection_matrix.csv', matrix, matrix_columns)
    write_csv(out / 'T-E3.2_compact.csv', compact,
              ['fault_class', 'producer', 'declarability', 'active', 'C1_sitk_D_A_M', 'C2_sitk_D_A_M', 'C3_D_A_M',
               'C1_nibabel_D_A_M', 'C2_nibabel_D_A_M', 'C3_detected_in_faulted_component',
               'C3_detected_with_paired_control_false_alarm'])
    c4_columns = sorted({key for row in c4_rows for key in row})
    write_csv(out / 'T-E3.2_c4_separate.csv', c4_rows, c4_columns)
    write_csv(out / 'T-E3.2_active_fault_details.csv', details, list(details[0].keys()) if details else ['unit_id'])
    write_json(out / 'T-E3.3_controls_and_f4_decoders.json', {'table': 'T-E3.3', 'controls': controls,
                                                              'f4_decoders': decoders})
    control_columns = ['fault_class', 'producer', 'producer_label', 'declarability', 'comparator', 'decoder',
                       'planned_control_units'] + [f'state_{s}' for s in design.FINAL_STATES] + \
                      ['completed_controls', 'satisfied', 'abstained', 'false_alarm', 'c4_stage_not_completed']
    write_csv(out / 'T-E3.3_controls.csv', controls, control_columns)
    write_csv(out / 'T-E3.3_f4_decoders.csv', decoders, list(decoders[0].keys()) if decoders else ['unit_id'])
    write_csv(out / 'unit_states.csv', states, list(states[0].keys()))
    write_csv(out / 'attempts.csv', attempts, ['unit_id', 'planned_unit_id', 'phase', 'technical_retry', 'retry_number',
                                               'final_state', 'reason_code', 'attempt_started_utc'])
    write_json(out / 'summary.json', summary)
    print(json.dumps({'final_states': state_counts, 'negative_results': {key: len(value) for key, value in
                                                                         summary['negative_results'].items()},
                      'not_executed': len(not_executed), 'calibration_incomplete': len(incomplete),
                      'analysis_code_equal_to_run_code': code_matches}, indent=1))


if __name__ == '__main__':
    main()
