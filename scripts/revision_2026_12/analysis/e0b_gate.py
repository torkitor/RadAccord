"""E0b gate: compare the 144 E0b coverage slots with the frozen evaluation and check the stored vectors.

REVISION_PROTOCOL.md Section 5.1: every slot must reproduce its frozen native-output digest and
every frozen checkpoint state exactly, as in E0. A slot that fails is reported, and its values
are not used as a spread unit; it is not replaced.

Frozen references (read only): results/prospective_coverage/<engine>/ (public ledgers) and
PRIV/logs/coverage_<engine>/NNNNN.json (private worker records). E0b outputs:
results/revision_2026_12/E0b/<engine>/ and REVPRIV/E0b/{logs_private,vectors}/<engine>/.

Per slot:
  * the E0 criteria (descriptor, completion, exact preservation, native-output and observed-output
    digests, report feature digest, pair state, checkpoint names and states, observed-input digests,
    source digests, constructed tasks) and full-record identity. Run-specific leaves (durations and
    memory) and the revision-only fields are excluded;
  * the private worker record, identical to the frozen one under the same exclusions;
  * the stored native vectors: the file SHA-256 equals the ledger value; the digest recomputed here,
    independently of the harness, from the stored values of the direct arm equals the frozen
    native-output digest, and that of the audited arm the frozen observed-output digest; both arms
    hold identical values; PyRadiomics keeps 107 values; MIRP keeps 203 columns, 177 of them radiomic
    features by the rule of Section 1.5 item 8.
A slot is a usable spread unit if and only if it passes every E0 criterion and every vector check.

    python -I -B -X utf8 scripts/revision_2026_12/analysis/e0b_gate.py --roots <REVPRIV/roots.json>
"""
import argparse
from collections import Counter
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from radaccord.evidence import feature_digest  # noqa: E402  (the frozen digest function)

LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
ENGINES = ('pyradiomics', 'mirp')
STATES = ('satisfied', 'violated', 'indeterminate', 'unavailable')
RUN_SPECIFIC = [('worker_wall_seconds',), ('report', 'elapsed_seconds'),
                ('pair_peak_memory_before', 'bytes'), ('pair_peak_memory_after', 'bytes')]
REVISION_ONLY = ('native_vectors', 'revision_environment', 'revision_imports', 'revision_worker_window')
SLOT_FIELDS = ('slot', 'mode', 'input_id', 'source_kind', 'modality', 'engine', 'workflow',
               'collection', 'repeat', 'order', 'config_sha256')
OBSERVED_FIELDS = ('frame_sha256', 'image_sha256', 'affine_sha256', 'selected_roi_sha256',
                   'shape', 'selected_voxels', 'source_dtype')
MIRP_FEATURE_PREFIXES = ('morph_', 'loc_', 'stat_', 'ivh_', 'ih_', 'cm_', 'rlm_', 'szm_', 'dzm_', 'ngt_', 'ngl_')
EXPECTED = {'pyradiomics': {'entries': 107}, 'mirp': {'columns': 203, 'radiomic_columns': 177}}


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def read_lines(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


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
    return {c['checkpoint']: c for c in record.get('report', {}).get('checkpoints', [])}


def slot_checks(frozen, observed):
    fr, ob = frozen.get('report', {}), observed.get('report', {})
    fc, oc = checkpoints(frozen), checkpoints(observed)
    checks = {
        'descriptor_identical': all(frozen.get(k) == observed.get(k) for k in SLOT_FIELDS),
        'completed_identical': frozen.get('completed') is True and observed.get('completed') is True,
        'exact_preservation_identical': frozen.get('native_values_unchanged') is True
                                        and observed.get('native_values_unchanged') is True,
        'native_output_digest_identical': frozen.get('baseline_values') == observed.get('baseline_values'),
        'observed_output_digest_identical': frozen.get('observed_values') == observed.get('observed_values'),
        'report_feature_digest_identical': fr.get('feature_values') == ob.get('feature_values'),
        'pair_state_identical': fr.get('status') == ob.get('status'),
        'checkpoint_names_identical': [c['checkpoint'] for c in fr.get('checkpoints', [])]
                                      == [c['checkpoint'] for c in ob.get('checkpoints', [])],
        'checkpoint_states_identical': fc.keys() == oc.keys()
                                       and all(fc[n].get('status') == oc[n].get('status') for n in fc),
        'observed_input_digests_identical': fc.keys() == oc.keys() and all(
            {k: fc[n].get('observed', {}).get(k) for k in OBSERVED_FIELDS}
            == {k: oc[n].get('observed', {}).get(k) for k in OBSERVED_FIELDS} for n in fc),
        'source_digests_identical': fr.get('source') == ob.get('source'),
        'constructed_tasks_identical': frozen.get('constructed_tasks') == observed.get('constructed_tasks'),
    }
    differences = [{'path': p, 'frozen': a, 'e0b': b} for p, a, b in deep_diff(strip(frozen), strip(observed))]
    checks['full_record_identical_excluding_run_specific'] = not differences
    return checks, differences


def decode(value):
    """Independent decoder of the stored value form written by the revision harness."""
    if isinstance(value, dict):
        if set(value) == {'nonfinite'}:
            return float(value['nonfinite'])
        if 'ndarray' in value:
            return decode(value['values'])
        raise ValueError('unsupported stored value')
    if isinstance(value, list):
        return [decode(item) for item in value]
    return value


def recomputed_digest(arm):
    if arm['kind'] == 'mapping':
        return feature_digest({key: decode(item) for key, item in arm['entries']})
    position = {name: index for index, name in enumerate(arm['columns'])}
    return feature_digest({name: decode(arm['rows'][0][position[name]]) for name in arm['digest_columns']})


def vector_checks(engine, ledger, frozen, path):
    result = {'file_present': path.is_file()}
    record = ledger.get('native_vectors', {})
    if not result['file_present'] or not record.get('completed'):
        return {**result, 'all_pass': False}
    data = path.read_bytes()
    payload = json.loads(data.decode('utf-8'))
    arms = payload.get('arms', {})
    result['file_sha256_equals_ledger'] = sha256_bytes(data) == record.get('sha256')
    result['identity_equals_slot'] = all(payload.get(k) == ledger.get(k)
                                         for k in ('engine', 'slot', 'input_id', 'workflow', 'config_sha256'))
    result['both_arms_present'] = set(arms) == {'A', 'B'}
    if not result['both_arms_present']:
        return {**result, 'all_pass': False}
    result['direct_digest_equals_frozen_native_output'] = recomputed_digest(arms['A']) == frozen.get('baseline_values')
    result['audited_digest_equals_frozen_observed_output'] = recomputed_digest(arms['B']) == frozen.get('observed_values')
    strip_role = [{k: v for k, v in arms[a].items() if k != 'role'} for a in ('A', 'B')]
    result['arms_hold_identical_values'] = strip_role[0] == strip_role[1]
    if engine == 'pyradiomics':
        counts = [len(arms[a]['entries']) for a in ('A', 'B')]
        result['value_counts'] = counts
        result['expected_counts'] = all(count == EXPECTED['pyradiomics']['entries'] for count in counts)
    else:
        columns = [len(arms[a]['columns']) for a in ('A', 'B')]
        radiomic = [sum(name.startswith(MIRP_FEATURE_PREFIXES) for name in arms[a]['columns']) for a in ('A', 'B')]
        result['column_counts'], result['radiomic_column_counts'] = columns, radiomic
        result['expected_counts'] = all(c == EXPECTED['mirp']['columns'] for c in columns) and \
            all(r == EXPECTED['mirp']['radiomic_columns'] for r in radiomic)
    result['all_pass'] = all(value for key, value in result.items()
                             if isinstance(value, bool))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    args = parser.parse_args()
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    priv, revpriv = Path(roots['roots']['PRIV']), Path(roots['roots']['REVPRIV'])
    base = ROOT/'results'/'revision_2026_12'/'E0b'
    result = {'schema': 'radaccord-revision-e0b-gate-1', 'label': LABEL, 'protocol_section': '5.1',
              'compared_utc': datetime.now(timezone.utc).isoformat(),
              'excluded_from_comparison': {'run_specific_leaves': ['.'.join(p) for p in RUN_SPECIFIC],
                                           'revision_only_fields': list(REVISION_ONLY)},
              'engines': {}}
    rows = []
    for engine in ENGINES:
        frozen_dir, e0b_dir = ROOT/'results'/'prospective_coverage'/engine, base/engine
        frozen_cases, e0b_cases = read_lines(frozen_dir/'cases.jsonl'), read_lines(e0b_dir/'cases.jsonl')
        frozen_by_slot = {r['slot']: r for r in frozen_cases}
        e0b_by_slot = {r['slot']: r for r in e0b_cases}
        fm = json.loads((frozen_dir/'run_metadata.json').read_text(encoding='utf-8'))
        em = json.loads((e0b_dir/'run_metadata.json').read_text(encoding='utf-8'))
        fs = json.loads((frozen_dir/'summary.json').read_text(encoding='utf-8'))
        es = json.loads((e0b_dir/'summary.json').read_text(encoding='utf-8'))
        summary_differences = [{'path': p, 'frozen': a, 'e0b': b} for p, a, b in deep_diff(
            fs, {k: v for k, v in es.items() if k != 'revision'})
            if not any(token in p for token in ('started_utc', 'finished_utc', 'records_sha256',
                                                'pair_lifetime_peak_bytes'))]
        engine_rows, private_identical = [], 0
        for slot in sorted(frozen_by_slot):
            frozen, observed = frozen_by_slot[slot], e0b_by_slot.get(slot, {})
            checks, differences = slot_checks(frozen, observed)
            frozen_private = priv/'logs'/f'coverage_{engine}'/f'{slot:05d}.json'
            e0b_private = revpriv/'E0b'/'logs_private'/engine/f'{slot:05d}.json'
            same_private = frozen_private.is_file() and e0b_private.is_file() and \
                strip(json.loads(frozen_private.read_text(encoding='utf-8'))) == \
                strip(json.loads(e0b_private.read_text(encoding='utf-8')))
            private_identical += same_private
            vectors = vector_checks(engine, observed, frozen, revpriv/'E0b'/'vectors'/engine/f'{slot:05d}.json')
            named = {k: v for k, v in checks.items() if k != 'full_record_identical_excluding_run_specific'}
            window = observed.get('revision_worker_window', {})
            engine_rows.append({
                'engine': engine, 'slot': slot, 'input_id': frozen['input_id'], 'collection': frozen['collection'],
                'workflow': frozen['workflow'], 'frozen_state': frozen.get('report', {}).get('status'),
                'e0b_state': observed.get('report', {}).get('status'), 'checks': checks,
                'private_worker_record_identical': same_private, 'vector_checks': vectors,
                'protocol_gate_pass': all(named.values()),
                'usable_spread_unit': all(named.values()) and vectors['all_pass'],
                'ac_line_online_throughout': all(window.get(k, {}).get('ac_line') == 'online'
                                                 for k in ('power_before', 'power_after')),
                'differences': differences})
        result['engines'][engine] = {
            'frozen_cases_sha256': sha256_bytes((frozen_dir/'cases.jsonl').read_bytes()),
            'e0b_cases_sha256': sha256_bytes((e0b_dir/'cases.jsonl').read_bytes()),
            'records': {'frozen': len(frozen_cases), 'e0b': len(e0b_cases)},
            'slot_sets_identical': sorted(frozen_by_slot) == sorted(e0b_by_slot),
            'planned_slots_json_byte_identical': (frozen_dir/'planned_slots.json').read_bytes()
                                                 == (e0b_dir/'planned_slots.json').read_bytes(),
            'run_metadata_frozen_keys_identical_except_start': all(
                fm[k] == em.get(k) for k in fm if k != 'started_utc'),
            'summary_differences_excluding_times_record_hash_memory_and_revision_block': summary_differences,
            'private_worker_records_identical': private_identical,
            'protocol_gate_pass': sum(r['protocol_gate_pass'] for r in engine_rows),
            'full_record_identical': sum(r['checks']['full_record_identical_excluding_run_specific'] for r in engine_rows),
            'vector_checks_pass': sum(r['vector_checks']['all_pass'] for r in engine_rows),
            'usable_spread_units': sum(r['usable_spread_unit'] for r in engine_rows),
            'workers_not_on_ac_power': sum(not r['ac_line_online_throughout'] for r in engine_rows),
            'pair_states_e0b': dict(Counter(r['e0b_state'] for r in engine_rows))}
        rows.extend(engine_rows)
    names = list(rows[0]['checks'])
    result['criteria_slot_counts'] = {name: sum(r['checks'][name] for r in rows) for name in names}
    result['slots_total'] = len(rows)
    result['protocol_gate_pass'] = sum(r['protocol_gate_pass'] for r in rows)
    result['full_record_identical'] = sum(r['checks']['full_record_identical_excluding_run_specific'] for r in rows)
    result['private_worker_records_identical'] = sum(r['private_worker_record_identical'] for r in rows)
    result['vector_checks_pass'] = sum(r['vector_checks']['all_pass'] for r in rows)
    result['usable_spread_units'] = sum(r['usable_spread_unit'] for r in rows)
    groups = sorted({(r['engine'], r['collection'], r['workflow']) for r in rows})
    result['table_T_E0_1_revision_harness_row'] = [
        {'engine': e, 'collection': c, 'workflow': w,
         'planned': sum(1 for r in rows if (r['engine'], r['collection'], r['workflow']) == (e, c, w)),
         'reproduced': sum(r['protocol_gate_pass'] for r in rows if (r['engine'], r['collection'], r['workflow']) == (e, c, w)),
         'usable_spread_units': sum(r['usable_spread_unit'] for r in rows
                                    if (r['engine'], r['collection'], r['workflow']) == (e, c, w))}
        for e, c, w in groups]
    result['reporting_sentence'] = (f"Revision harness: {result['protocol_gate_pass']}/{result['slots_total']} slots "
                                    f"reproduced (PyRadiomics {result['engines']['pyradiomics']['protocol_gate_pass']}/72; "
                                    f"MIRP {result['engines']['mirp']['protocol_gate_pass']}/72).")
    result['slots'] = rows
    output = base/'gate.json'
    output.write_text(json.dumps(result, indent=1, sort_keys=True, allow_nan=False)+'\n', encoding='utf-8')
    brief = {k: result[k] for k in ('slots_total', 'protocol_gate_pass', 'full_record_identical',
                                    'private_worker_records_identical', 'vector_checks_pass', 'usable_spread_units',
                                    'criteria_slot_counts', 'reporting_sentence')}
    brief['per_engine'] = {e: {k: v for k, v in r.items() if 'sha256' not in k} for e, r in result['engines'].items()}
    print(json.dumps(brief, indent=1))
    for row in rows:
        if not row['usable_spread_unit'] or row['differences']:
            failed = [k for k, v in row['checks'].items() if not v]
            failed += [f'vector:{k}' for k, v in row['vector_checks'].items() if v is False]
            print('SLOT NOT REPRODUCED OR NOT USABLE', row['engine'], row['slot'], row['input_id'], row['workflow'],
                  failed, row['differences'][:3])


if __name__ == '__main__':
    main()
