"""E6a comparison (REVISION_PROTOCOL.md Section 11.1): the six exports under 1.2.0rc3 and 1.3.0rc1.

Reference: the stored records results/mirp_nifti_regression/{2.4.1,2.4.2}.json (checker 1.2.0rc3).
E6a-0 passes for a MIRP version if and only if its record equals the stored record on every field
except runtime_seconds and environment.python (this includes exported NIfTI hashes, corner errors
and statuses) and its identity checks pass: operator checker 3fd1162b..., the expected MIRP version,
mirp imported from the running environment, radaccord imported from the export root.
E6a-1 reports, per export, verification.status, max_corner_error_mm, array_exact, mask_exact, the
paired export geometry, the exported file hashes, and a field-level diff of the verification object
against the stored record; its identity requires operator checker fe2ee695.... The prediction
(identical statuses and corner errors) is checked; any difference is reported.

    python -I -B -X utf8 scripts/revision_2026_12/analysis/e6a_compare.py
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
OPERATORS = {'E6a-0': '3fd1162b34ee806481a2e13daad7f8ddfae0ced3f473439582a5ffa1d5a0dbf2',
             'E6a-1': 'fe2ee69516be4f3abd265ea5f5d199ef97397f9dec222173f778fabfe66eb8b7'}
EXCLUDED = (('runtime_seconds',), ('environment', 'python'))
EXPORT_FIELDS = ('array_exact', 'mask_exact', 'paired_export_geometry_agrees', 'paired_export_max_corner_error_mm',
                 'exported_nifti_sha256', 'exported_mask_nifti_sha256', 'exported_affine_ras_mm')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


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


def without(record, paths):
    record = json.loads(json.dumps(record))
    for path in paths:
        node = record
        for key in path[:-1]:
            node = node.get(key, {})
        node.pop(path[-1], None)
    return record


def main():
    base = ROOT/'results'/'revision_2026_12'/'E6a'
    run_record = load(base/'run_record.json')
    result = {'schema': 'radaccord-revision-e6a-comparison-1', 'label': LABEL, 'protocol_section': '11.1',
              'compared_utc': datetime.now(timezone.utc).isoformat(),
              'reference': 'results/mirp_nifti_regression/{2.4.1,2.4.2}.json (checker 1.2.0rc3)',
              'excluded_from_E6a_0_equality': ['.'.join(p) for p in EXCLUDED], 'versions': {}, 'table_T_E6_1': []}
    gate_pass, prediction_holds = {}, {}
    for version in ('2.4.1', '2.4.2'):
        stored_path = ROOT/'results'/'mirp_nifti_regression'/f'{version}.json'
        stored = load(stored_path)
        entry = {'stored_sha256': hashlib.sha256(stored_path.read_bytes()).hexdigest()}
        records = {}
        for stage in ('E6a-0', 'E6a-1'):
            path, identity_path = base/stage/f'{version}.json', base/stage/f'{version}.identity.json'
            run = next(r for r in run_record['runs'] if r['stage'] == stage and r['mirp_version'] == version)
            identity = load(identity_path) if identity_path.is_file() else None
            record = load(path) if path.is_file() else None
            records[stage] = record
            stage_entry = {'final_state': run['final_state'], 'identity': identity,
                           'identity_checks_pass': bool(identity and identity['identity_checks_pass']
                                                        and identity['operator_checker_sha256'] == OPERATORS[stage])}
            if record is not None:
                stage_entry['record_operator_checker'] = record['implementation_sha256']['operator_checker']
                stage_entry['record_operator_checker_expected'] = \
                    record['implementation_sha256']['operator_checker'] == OPERATORS[stage]
                differences = [{'path': p, 'stored': a, 'observed': b} for p, a, b in
                               deep_diff(without(stored, EXCLUDED), without(record, EXCLUDED))]
                stage_entry['differences_from_stored_excluding_runtime_and_python'] = differences
                stage_entry['python'] = record['environment']['python']
            entry[stage] = stage_entry
        e0 = entry['E6a-0']
        gate_pass[version] = (e0['final_state'] == 'completed' and e0['identity_checks_pass']
                              and e0.get('record_operator_checker_expected') is True
                              and not e0.get('differences_from_stored_excluding_runtime_and_python', [None]))
        entry['E6a-0']['gate_pass'] = gate_pass[version]
        cases = []
        for index, stored_case in enumerate(stored['cases']):
            row = {'mirp_version': version, 'case_id': stored_case['case_id'],
                   'stored': {'status': stored_case['verification']['status'],
                              'max_corner_error_mm': stored_case['verification'].get('max_corner_error_mm')}}
            for stage in ('E6a-0', 'E6a-1'):
                record = records[stage]
                if record is None:
                    row[stage] = {'available': False}
                    continue
                case = record['cases'][index]
                verification = case['verification']
                row[stage] = {'available': True, 'case_id_matches': case['case_id'] == stored_case['case_id'],
                              'status': verification['status'],
                              'max_corner_error_mm': verification.get('max_corner_error_mm'),
                              **{field: case[field] for field in EXPORT_FIELDS},
                              'export_fields_equal_to_stored': {field: case[field] == stored_case[field]
                                                                for field in EXPORT_FIELDS},
                              'verification_diff_against_stored': [
                                  {'path': p, 'stored': a, 'observed': b}
                                  for p, a, b in deep_diff(stored_case['verification'], verification)]}
                row[stage]['status_identical'] = row[stage]['status'] == row['stored']['status']
                row[stage]['corner_error_identical'] = row[stage]['max_corner_error_mm'] == row['stored']['max_corner_error_mm']
            cases.append(row)
        prediction_holds[version] = all(r['E6a-1'].get('status_identical') and r['E6a-1'].get('corner_error_identical')
                                        for r in cases)
        entry['E6a-1']['prediction_identical_statuses_and_corner_errors'] = prediction_holds[version]
        entry['cases'] = cases
        result['versions'][version] = entry
        result['table_T_E6_1'].extend(
            {'mirp_version': r['mirp_version'], 'export': r['case_id'],
             'stored_1_2_0rc3': r['stored'],
             'E6a_0': {k: r['E6a-0'].get(k) for k in ('status', 'max_corner_error_mm', 'status_identical',
                                                     'corner_error_identical')},
             'E6a_1': {k: r['E6a-1'].get(k) for k in ('status', 'max_corner_error_mm', 'status_identical',
                                                     'corner_error_identical', 'array_exact', 'mask_exact',
                                                     'paired_export_geometry_agrees')},
             'E6a_1_verification_fields_differing': [d['path'] for d in r['E6a-1'].get('verification_diff_against_stored', [])]}
            for r in cases)
    result['E6a_0_gate'] = {'per_version': gate_pass, 'passed': all(gate_pass.values())}
    result['E6a_1_prediction'] = {'per_version': prediction_holds, 'holds': all(prediction_holds.values())}
    result['attribution_note'] = (
        'E6a-0 passed: differences in E6a-1, if any, are attributable to the checker change.'
        if result['E6a_0_gate']['passed'] else
        'E6a-0 failed: differences in E6a-1 cannot be attributed to the checker alone.')
    (base/'comparison.json').write_text(json.dumps(result, indent=1, sort_keys=True, allow_nan=False)+'\n',
                                        encoding='utf-8')
    print(json.dumps({'E6a_0_gate': result['E6a_0_gate'], 'E6a_1_prediction': result['E6a_1_prediction'],
                      'attribution_note': result['attribution_note'],
                      'table_T_E6_1': [{k: v for k, v in row.items() if k != 'E6a_1_verification_fields_differing'}
                                       | {'differing_fields': row['E6a_1_verification_fields_differing']}
                                       for row in result['table_T_E6_1']]}, indent=1))


if __name__ == '__main__':
    main()
