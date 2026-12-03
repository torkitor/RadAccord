"""E6b analysis (REVISION_PROTOCOL.md Section 11.2): control gates, endpoints, T-E6.2 and F-E6; run in ENV_TOOLS.

    python -I -B -X utf8 scripts/revision_2026_12/analysis/e6b_analysis.py --roots <REVPRIV/roots.json>
    (self-test outputs: add --selftest-root <REVPRIV/selftest/...>)
    [--launcher-terminated]  only for a run whose launcher died before writing summary.json and run_record.json
    [--deviation-recorded]   only if the analysis code differs from the SHA-256 in the plan and the change is
                             recorded in protocol/revision_2026-12/DEVIATIONS.md (Sections 0.4 and 1.4)

Refusals, before any output is written: the analysis interpreter must equal ENV_TOOLS of the freeze, with
the revision freeze record and the evaluated checker files frozen and radaccord imported from this
repository; e6b_analysis.py and e6b_common.py must have the SHA-256 recorded in the plan before the
first worker (unless --deviation-recorded); plan.json and plan_private.json must have the SHA-256 of
run_metadata.json; cases.jsonl and attempt_starts.jsonl must have the SHA-256 recorded in summary.json and
run_record.json, which must both exist (a run still in progress, or a launcher killed before writing them,
is analysed only with --launcher-terminated, which is recorded); every ledger and attempt unit is planned
once. Outputs are written into a temporary sibling folder and renamed into place at the end, so a failure
leaves a retained partial folder and blocks nothing.

Inputs: the public E6b records (plan, run metadata, attempt starts, ledger, summary, run record) and the
private worker records and feature vectors, each checked against the SHA-256 held in the public ledger;
every feature vector is also checked against its evidence digest (radaccord.evidence.feature_digest,
imported from this repository). A record that is missing or fails its check is reported as unavailable,
never as a difference.

Final states: each planned unit keeps its ledger state; a unit with an attempt start but no ledger line
is started_without_record, a unit with neither is unstarted (Section 1.5 item 1).

Gates (gate failures are reported and their units are not analysed):
  * 2.4.2 control, per source and case: the 2.4.2 export completed; its exported array equals the source
    array bitwise and its mapped mask equals the source mask exactly (compared by the worker); its features
    equal those of (source image, source mask) bitwise, with identical NaN positions and identical feature
    names. A failure excludes the 2.4.2 unit and the 2.4.1 unit of that source and case, which has no valid
    reference.
  * 2.4.1 at 0 degrees, per source: both 0-degree exports completed with identical exported arrays,
    exported affines and mapped masks, and bitwise equal features. A failure excludes every 2.4.1 unit of
    that source, because its axis-aligned control did not hold.
  * Construction check, per source and case: both versions exported the same constructed input (decoded
    arrays and affine). It is reported; a failure excludes the 2.4.1 unit.
Endpoints, over units that are not excluded:
  * RadAccord verdict and corner error (verification status and max_corner_error_mm) of each export whose
    MIRP stage completed; an exception raised by verify_operation is counted separately ('raised'), never
    as a verdict;
  * Dice between the mapped and source masks and the ROI-centroid shift (mm) of each export whose mask
    mapping completed, also when the extraction then failed (for example on an empty mapped ROI);
  * per feature r = |f(2.4.1) - f(2.4.2)| / IQR_f, with IQR_f over the sources at 0 degrees (2.4.2 exports
    passing their control), numpy.percentile(method="linear"). IEEE arithmetic is kept: IQR_f = 0 gives
    r = inf for a positive difference and NaN for a zero difference; NaN is kept and counted, never imputed;
  * per source and case, the fraction of features with r >= 0.10 among the features whose r is not NaN
    (r = inf counts as reaching), summarised per case as the median (range) over sources.
Pairs (2.4.1 versus 2.4.2 of one source and case) are also described by what the exports show: whether
MIRP 2.4.1 wrote the same affine as 2.4.2 (bitwise), whether its affine was displaced (corner error of the
2.4.1 export against the declared affine > position_atol_mm = 1e-4 mm), whether both have features, and
how many feature values changed with a ratio that cannot be classified (bitwise different, r = NaN, the
difference not zero: for example a feature finite in one version and NaN in the other). T-E6.2 and the F-E6
caption give, per obliquity, how many compared pairs had a displaced 2.4.1 affine and how many identical
affines, so that a flat dose-response is explained by the observed exports; the transposition of the
direction matrix by MIRP 2.4.1 is reported only as an interpretation, next to these observations.
Negative result (Section 11.2): the wording "the displaced affine did not propagate to features in this
construction" is used only if no feature reaches 0.10 IQR in any analysed pair, at least one analysed pair
has a displaced 2.4.1 affine, every pair not excluded by a gate has features in both versions, and no
feature changed with an unclassifiable ratio. Otherwise the negative result is reported as not evaluable,
with its reasons and counts. Values are rounded only in the presentation files.

Public, path-free outputs in results/revision_2026_12/E6b/analysis/: analysis.json, T-E6.2.csv/.json/.md,
per_unit_endpoints.csv, fraction_by_source_and_case.csv, feature_ratios_by_case.csv, F-E6.pdf/.png/.tif
and F-E6_caption.txt (its first sentence is the label, continued as Section 0.2 allows). Private:
REVPRIV/E6b/analysis_private/analysis_private.json (IQR values, per-feature differences and ratios).
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import argparse  # noqa: E402
import csv  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
from pathlib import Path  # noqa: E402
import struct  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

HERE = Path(__file__).resolve().parent
CODE = HERE.parent
ROOT = CODE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(CODE))
import e6b_common as common  # noqa: E402
from preflight import harness_constants  # noqa: E402

CASE_LABELS = {'z00': '0°', 'z02': '2°', 'z05': '5°', 'z10': '10°', 'z20': '20°', 'xyz': 'xyz'}
VERSIONS = [version for version, _ in common.VERSIONS]
STATUSES = ('satisfied', 'violated', 'indeterminate', 'unavailable')
ENVIRONMENT_CHECKS = ('inventory_equal_to_freeze', 'revision_freeze_sha256_frozen', 'evaluated_checker_files_frozen',
                      'radaccord_imported_from_repository')
DEVIATIONS = 'protocol/revision_2026-12/DEVIATIONS.md'
REASON_TEXT = {'no_pair_analysed': 'no pair analysed',
               'no_analysed_pair_with_displaced_2_4_1_affine': 'no analysed pair with a displaced MIRP 2.4.1 affine',
               'pairs_without_features': 'pairs without features',
               'feature_changes_with_unclassifiable_ratio': 'feature changes with an unclassifiable ratio'}
STOP_TEXT = {'run_stopped_identity_mismatch': 'stopped on a worker identity mismatch',
             'run_stopped_run_inputs_changed': 'stopped because a run code or plan file changed',
             'launcher_interrupted': 'interrupted by the operator', 'launcher_exception': 'stopped by a launcher error'}


def now():
    return datetime.now(timezone.utc).isoformat()


def load_jsonl(path):
    path = Path(path)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def read_json_or_none(path):
    path = Path(path)
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def sha256_or_none(path):
    path = Path(path)
    return common.sha256_file(path) if path.is_file() else None


def environment_record():
    """The analysis interpreter against the ENV_TOOLS inventory of the freeze; radaccord from this repository."""
    constants = harness_constants()
    freeze_path = ROOT/'protocol'/'revision_2026-12'/'revision_freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    files = freeze['evaluated_checker_files_in_CLONE']['files_sha256']
    package = {f'radaccord/{path.name}' for path in (ROOT/'radaccord').glob('*.py')}
    with tempfile.TemporaryDirectory(prefix='radaccord_inventory_') as cwd:
        process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-c', constants['INVENTORY_PROBE']],
                                 cwd=cwd, check=True, capture_output=True, text=True, encoding='utf-8')
    inventory = json.loads(process.stdout)
    expected = freeze['environment_inventories_at_freeze'][common.ANALYSIS_ENVIRONMENT]
    import radaccord
    radaccord_path = Path(radaccord.__file__).resolve()
    return {'environment': common.ANALYSIS_ENVIRONMENT, 'python': inventory['python'],
            'inventory_sha256': inventory['inventory_sha256'],
            'inventory_equal_to_freeze': inventory['python'] == expected['python']
            and inventory['inventory_sha256'] == expected['inventory_sha256'],
            'revision_freeze_sha256_frozen': common.sha256_file(freeze_path) == constants['REVISION_FREEZE_SHA256'],
            'evaluated_checker_files_frozen': package <= files.keys() and all(
                common.sha256_file(ROOT/relative) == value for relative, value in files.items()),
            'radaccord_imported_from_repository': ROOT in radaccord_path.parents}


def git_state():
    def git(*arguments):
        return subprocess.run(['git', '-C', str(ROOT), *arguments], capture_output=True, text=True,
                              encoding='utf-8', check=True).stdout.strip()
    script = Path(__file__).resolve().relative_to(ROOT).as_posix()
    return {'head': git('rev-parse', 'HEAD'), 'analysis_script': script,
            'analysis_script_committed_unchanged': git('status', '--porcelain', '--', script) == ''}


def bits(value):
    value = float(value)
    return 'nan' if math.isnan(value) else struct.pack('<d', value).hex()


def compare_features(left, right):
    """Bitwise equality of two feature vectors (Section 12), NaN positions identical, same names."""
    if left is None or right is None:
        return None
    differing = sorted(key for key in left.keys() & right.keys() if bits(left[key]) != bits(right[key]))
    unmatched = sorted(left.keys() ^ right.keys())
    return {'names_equal': not unmatched, 'n_differing': len(differing), 'n_unmatched_names': len(unmatched),
            'equal': not unmatched and not differing, 'differing_features': differing}


def summary(values):
    """Median (numpy.percentile, linear) and range of the finite values; counts of the rest."""
    import numpy as np
    finite = [float(value) for value in values if value is not None and math.isfinite(float(value))]
    record = {'n': len(finite), 'n_missing_or_nonfinite': len(values)-len(finite)}
    if finite:
        record.update(median=float(np.percentile(finite, 50, method='linear')), minimum=min(finite),
                      maximum=max(finite))
    else:
        record.update(median=None, minimum=None, maximum=None)
    return record


class Run:
    """The public and private E6b records of one launcher run, with every file hash-checked before use."""

    def __init__(self, public_base, private_base, launcher_terminated=False):
        from radaccord.evidence import feature_digest
        self.feature_digest = feature_digest
        self.public_base, self.private_base = public_base, private_base
        self.metadata = json.loads((public_base/'run_metadata.json').read_text(encoding='utf-8'))
        plan_bytes = (public_base/'plan.json').read_bytes()
        private_bytes = (private_base/'plan_private.json').read_bytes()
        self.checks = {'plan_sha256_equals_run_metadata': common.sha256_bytes(plan_bytes) == self.metadata['plan_sha256'],
                       'private_plan_sha256_equals_run_metadata':
                           common.sha256_bytes(private_bytes) == self.metadata['plan_private_sha256']}
        self.plan, self.private_plan = json.loads(plan_bytes), json.loads(private_bytes)
        self.ledger_rows = load_jsonl(public_base/'cases.jsonl')
        self.attempts = load_jsonl(public_base/'attempt_starts.jsonl')
        self.ledger = {row['unit']: row for row in self.ledger_rows}
        planned = {unit['unit'] for unit in self.plan['units']}
        attempted = [row['unit'] for row in self.attempts]
        self.checks['ledger_units_planned_once'] = len(self.ledger) == len(self.ledger_rows) and set(self.ledger) <= planned
        self.checks['attempt_units_planned_once'] = len(set(attempted)) == len(attempted) and set(attempted) <= planned
        self.hashes = {'cases_sha256': sha256_or_none(public_base/'cases.jsonl'),
                       'attempt_starts_sha256': sha256_or_none(public_base/'attempt_starts.jsonl'),
                       'summary_sha256': sha256_or_none(public_base/'summary.json'),
                       'run_record_sha256': sha256_or_none(public_base/'run_record.json')}
        self.summary = read_json_or_none(public_base/'summary.json')
        self.run_record = read_json_or_none(public_base/'run_record.json')
        if self.summary is not None:
            self.checks['cases_sha256_equals_summary'] = self.hashes['cases_sha256'] == self.summary.get('cases_sha256')
            self.checks['attempt_starts_sha256_equals_summary'] = \
                self.hashes['attempt_starts_sha256'] == self.summary.get('attempt_starts_sha256')
        if self.run_record is not None:
            self.checks['run_record_started_and_finished'] = \
                self.run_record.get('started') is True and bool(self.run_record.get('finished_utc'))
            self.checks['run_record_plan_sha256_equal_run_metadata'] = \
                (self.run_record.get('plan_sha256'), self.run_record.get('plan_private_sha256')) == \
                (self.metadata['plan_sha256'], self.metadata['plan_private_sha256'])
            self.checks['run_record_ledger_sha256_equal_files'] = \
                (self.run_record.get('cases_sha256'), self.run_record.get('attempt_starts_sha256')) == \
                (self.hashes['cases_sha256'], self.hashes['attempt_starts_sha256'])
        complete = self.summary is not None and self.run_record is not None
        if complete and launcher_terminated:
            raise SystemExit('--launcher-terminated applies only to a run without summary.json and run_record.json.')
        if not complete and not launcher_terminated:
            raise SystemExit('summary.json or run_record.json is missing: the launcher is still running or was '
                             'terminated. A terminated run is analysed only with --launcher-terminated.')
        if not all(self.checks.values()):
            raise SystemExit(f'The E6b records are not consistent with their run metadata and summary: {self.checks}')
        self.launcher_terminated = not complete
        self.run_state = {'launcher_terminated_without_summary': self.launcher_terminated,
                          'summary_present': self.summary is not None, 'run_record_present': self.run_record is not None,
                          'interrupted': None if self.summary is None else self.summary.get('interrupted'),
                          'stop': None if self.summary is None else self.summary.get('stop'),
                          'code_and_plan_unchanged_during_run':
                              None if self.summary is None else self.summary.get('code_and_plan_unchanged_during_run')}
        self.states = common.derive_final_states(self.plan['units'], set(attempted), self.ledger)
        self.problems = []
        self.info = {unit['unit']: self.load_unit(unit) for unit in self.plan['units']}

    def analysis_code(self):
        """Section 1.4: the analysis code now against the SHA-256 recorded in the plan before the first worker."""
        recorded = self.plan.get('code_sha256') or {}
        files = {relative: {'now': common.sha256_file(ROOT/relative), 'recorded_in_plan': recorded.get(relative)}
                 for relative in common.ANALYSIS_CODE_FILES}
        return {'files': files, 'equal_to_run': all(value['now'] == value['recorded_in_plan'] for value in files.values())}

    def load_unit(self, unit):
        state, reason = self.states[unit['unit']]
        row = self.ledger.get(unit['unit'])
        directory = Path(self.private_plan['units'][unit['unit']]['unit_dir'])
        records = {}
        for stage in unit['stages']:
            entry = (row or {}).get('stages', {}).get(stage) or {}
            records[stage] = None
            if entry.get('record_sha256'):
                path = directory/common.STAGE_RECORDS[stage]
                data = path.read_bytes() if path.is_file() else b''
                if common.sha256_bytes(data) != entry['record_sha256']:
                    self.problems.append({'unit': unit['unit'], 'stage': stage, 'problem': 'record_sha256_mismatch'})
                else:
                    records[stage] = json.loads(data.decode('utf-8'))
        pyradiomics = records.get('pyradiomics_mapped') or records.get('pyradiomics_source')
        features = self.load_features(unit['unit'], pyradiomics, directory)
        return {'unit': unit, 'state': state, 'reason': reason, 'mirp': records.get('mirp_export'),
                'pyr': pyradiomics, 'features': features}

    def load_features(self, name, record, directory):
        information = (record or {}).get('features')
        if not information:
            return None
        path = directory/information['file']
        data = path.read_bytes() if path.is_file() else b''
        if common.sha256_bytes(data) != information['sha256']:
            self.problems.append({'unit': name, 'problem': 'vector_sha256_mismatch'})
            return None
        payload = json.loads(data.decode('utf-8'))
        values = {key: common.restore(value) for key, value in payload['features']['entries']}
        if self.feature_digest(values) != information['digest']:
            self.problems.append({'unit': name, 'problem': 'vector_digest_mismatch'})
            return None
        return {key: float(value) for key, value in values.items()}


def mirp_completed(item):
    return (item['mirp'] or {}).get('state') == 'completed'


def export_corner_error(item):
    """Corner error of a completed export against the declared affine (frozen _corner_error; else the verdict's)."""
    if not mirp_completed(item):
        return None
    value = (item['mirp'].get('export') or {}).get('export_corner_error_mm')
    if value is None:
        value = (item['mirp'].get('verdict') or {}).get('max_corner_error_mm')
    return None if value is None else float(value)


def nested(item, *keys):
    node = item
    for key in keys:
        node = (node or {}).get(key) if isinstance(node, dict) or node is None else None
    return node


def analyse(run):
    import numpy as np
    atol = common.POSITION_ATOL_MM
    sources = [source['id'] for source in run.plan['sources']]
    cases = common.case_ids()
    export = {(unit['source_id'], unit['case'], unit['mirp_version']): run.info[unit['unit']]
              for unit in run.plan['units'] if unit['kind'] == 'export'}
    source_info = {unit['source_id']: run.info[unit['unit']] for unit in run.plan['units']
                   if unit['kind'] == 'source_extraction'}

    gate_242, gate_241, construction = {}, {}, {}
    for source in sources:
        for case in cases:
            unit, reference = export[(source, case, '2.4.2')], source_info[source]
            reasons, comparison = [], None
            if unit['state'] != 'completed':
                reasons.append('2.4.2_export_not_completed')
            if reference['state'] != 'completed':
                reasons.append('source_extraction_not_completed')
            if unit['state'] == 'completed':
                if unit['mirp'] is None or unit['pyr'] is None:
                    # A completed unit whose private record is missing or fails its hash: unavailable, not different.
                    reasons.append('stage_record_unavailable')
                else:
                    control = unit['pyr'].get('control') or {}
                    if control.get('exported_array_equals_source_array') is not True:
                        reasons.append('exported_array_differs_from_source_array')
                    if control.get('mapped_mask_equals_source_mask') is not True:
                        reasons.append('mapped_mask_differs_from_source_mask')
                comparison = compare_features(unit['features'], reference['features'])
                if comparison is None:
                    reasons.append('features_unavailable')
                elif not comparison['equal']:
                    reasons.append('features_differ_from_source_features')
            gate_242[(source, case)] = {'passed': not reasons, 'reasons': reasons,
                                        'n_features_differing': None if comparison is None else
                                        comparison['n_differing']+comparison['n_unmatched_names']}
            left, right = (export[(source, case, version)]['mirp'] for version in VERSIONS)
            keys = ('constructed_image_content_sha256', 'constructed_affine_read_sha256',
                    'independent_mask_content_sha256', 'constructed_affine_sha256')
            if left and right and left.get('construction') and right.get('construction'):
                same = all(left['construction'][key] == right['construction'][key] for key in keys)
                construction[(source, case)] = {
                    'evaluable': True, 'same_constructed_input': same,
                    'same_constructed_files': all(left['construction'][key] == right['construction'][key] for key in
                                                  ('constructed_image_sha256', 'independent_mask_sha256'))}
            else:
                construction[(source, case)] = {'evaluable': False, 'same_constructed_input': None,
                                                'same_constructed_files': None}
        older, newer = export[(source, 'z00', '2.4.1')], export[(source, 'z00', '2.4.2')]
        reasons = []
        if older['state'] != 'completed':
            reasons.append('2.4.1_0deg_export_not_completed')
        if newer['state'] != 'completed':
            reasons.append('2.4.2_0deg_export_not_completed')
        if not reasons:
            if any(item[key] is None for item in (older, newer) for key in ('mirp', 'pyr')):
                reasons.append('stage_record_unavailable')
            else:
                for label, path in (('exported_arrays_differ', ('pyr', 'arrays', 'exported_array_sha256')),
                                    ('exported_affines_differ', ('mirp', 'export', 'exported_affine_sha256')),
                                    ('mapped_masks_differ', ('pyr', 'arrays', 'mapped_mask_array_sha256'))):
                    values = [nested(item, *path) for item in (older, newer)]
                    if values[0] is None or values[0] != values[1]:
                        reasons.append(label)
            comparison = compare_features(older['features'], newer['features'])
            if comparison is None:
                reasons.append('features_unavailable')
            elif not comparison['equal']:
                reasons.append('features_differ')
        gate_241[source] = {'passed': not reasons, 'reasons': reasons}

    excluded = {}
    for source in sources:
        for case in cases:
            excluded[(source, case, '2.4.2')] = list(gate_242[(source, case)]['reasons'])
            reasons = []
            if not gate_242[(source, case)]['passed']:
                reasons.append('2.4.2_control_failed_for_this_source_and_case')
            if not gate_241[source]['passed']:
                reasons.append('axis_aligned_control_failed_for_this_source')
            if construction[(source, case)]['same_constructed_input'] is False:
                reasons.append('constructed_inputs_differ_between_versions')
            excluded[(source, case, '2.4.1')] = reasons

    # IQR over the sources at 0 degrees (2.4.2 exports that passed their control).
    iqr_sources = [source for source in sources if not excluded[(source, 'z00', '2.4.2')]
                   and export[(source, 'z00', '2.4.2')]['features'] is not None]
    names = sorted({name for source in iqr_sources for name in export[(source, 'z00', '2.4.2')]['features']} |
                   {name for item in export.values() if item['features'] for name in item['features']})
    iqr = {}
    for name in names:
        values = [export[(source, 'z00', '2.4.2')]['features'].get(name, math.nan) for source in iqr_sources]
        if len(values) >= 2:
            q1, q3 = np.percentile(np.asarray(values, dtype=np.float64), [25, 75], method='linear')
            iqr[name] = float(q3-q1)
        else:
            iqr[name] = math.nan

    pairs, ratios = {}, {}
    for source in sources:
        for case in cases:
            older, newer = export[(source, case, '2.4.1')], export[(source, case, '2.4.2')]
            error_241 = export_corner_error(older)
            both_exports = mirp_completed(older) and mirp_completed(newer)
            affines = [nested(item, 'mirp', 'export', 'exported_affine_sha256') for item in (older, newer)]
            masks = [nested(item, 'pyr', 'arrays', 'mapped_mask_array_sha256') for item in (older, newer)]
            features_equal = compare_features(older['features'], newer['features'])
            shift = nested(newer, 'mirp', 'construction', 'corner_shift_if_direction_transposed_mm')
            if shift is None:
                shift = nested(older, 'mirp', 'construction', 'corner_shift_if_direction_transposed_mm')
            record = {'analysable': False, 'n_features': len(names), 'n_classifiable': 0, 'n_reaching': 0,
                      'n_infinite_ratio': 0, 'n_nan_ratio': 0, 'n_changed': 0, 'n_unclassified_change': 0,
                      'fraction_reaching': None, 'reason': None,
                      'corner_error_2_4_1_mm': error_241,
                      'displaced_2_4_1': None if error_241 is None else error_241 > atol,
                      'same_exported_affine': None if not both_exports or None in affines else affines[0] == affines[1],
                      'same_mapped_mask': None if None in masks else masks[0] == masks[1],
                      'same_features': None if features_equal is None else features_equal['equal'],
                      'corner_shift_if_direction_transposed_mm': shift,
                      'predicted_unaffected_by_transposition': None if shift is None else float(shift) <= atol}
            if excluded[(source, case, '2.4.1')] or excluded[(source, case, '2.4.2')]:
                record['reason'] = 'excluded_by_gate'
            elif older['features'] is None or newer['features'] is None:
                record['reason'] = 'features_unavailable'
            else:
                record['analysable'] = True
                with np.errstate(divide='ignore', invalid='ignore'):
                    left = np.asarray([older['features'].get(name, math.nan) for name in names], dtype=np.float64)
                    right = np.asarray([newer['features'].get(name, math.nan) for name in names], dtype=np.float64)
                    scale = np.asarray([iqr[name] for name in names], dtype=np.float64)
                    delta = np.abs(left-right)
                    ratio = delta/scale
                classifiable = ~np.isnan(ratio)
                reaching = classifiable & (ratio >= common.THRESHOLD_IQR_FRACTION)
                changed = np.asarray([bits(a) != bits(b) for a, b in zip(left, right)], dtype=bool)
                # A change whose ratio is NaN although the difference is not zero (e.g. finite versus NaN).
                unclassified = changed & ~classifiable & ~(delta == 0)
                record.update(n_classifiable=int(classifiable.sum()), n_reaching=int(reaching.sum()),
                              n_infinite_ratio=int(np.isinf(ratio).sum()), n_nan_ratio=int((~classifiable).sum()),
                              n_changed=int(changed.sum()), n_unclassified_change=int(unclassified.sum()),
                              fraction_reaching=float(reaching.sum()/classifiable.sum()) if classifiable.any() else None)
                ratios[(source, case)] = {'delta': delta.tolist(), 'ratio': ratio.tolist()}
            pairs[(source, case)] = record

    units = []
    for source in sources:
        for case in cases:
            for version in VERSIONS:
                item = export[(source, case, version)]
                mirp, pyr = item['mirp'] or {}, item['pyr'] or {}
                metrics = pyr.get('mask_metrics') or {}
                verdict = mirp.get('verdict') if mirp.get('state') == 'completed' else None
                construction_record = mirp.get('construction') or {}
                units.append({
                    'lps_direction_symmetric': construction_record.get('lps_direction_symmetric'),
                    'corner_shift_if_direction_transposed_mm':
                        construction_record.get('corner_shift_if_direction_transposed_mm'),
                    'unit': item['unit']['unit'], 'source_id': source, 'case': case, 'mirp_version': version,
                    'final_state': item['state'], 'reason_code': item['reason'],
                    'excluded': bool(excluded[(source, case, version)]),
                    'exclusion_reasons': excluded[(source, case, version)],
                    'verdict_status': None if verdict is None else verdict.get('status'),
                    'verdict_exception_type': None if verdict is None else verdict.get('exception_type'),
                    'max_corner_error_mm': None if verdict is None else verdict.get('max_corner_error_mm'),
                    'export_corner_error_mm': export_corner_error(item),
                    'mapping_completed': bool(metrics.get('computed')),
                    'dice': metrics.get('dice') if metrics.get('computed') else None,
                    'centroid_shift_mm': metrics.get('centroid_shift_mm') if metrics.get('computed') else None,
                    'mapped_roi_voxels': metrics.get('mapped_roi_voxels'),
                    'source_roi_voxels': metrics.get('source_roi_voxels'),
                    'extraction_completed': bool((pyr.get('extraction') or {}).get('completed')),
                    'features_available': item['features'] is not None})

    table = []
    for case in cases:
        for version in VERSIONS:
            rows = [row for row in units if row['case'] == case and row['mirp_version'] == version]
            kept = [row for row in rows if not row['excluded']]
            with_verdict = [row for row in kept if row['verdict_status'] in STATUSES]
            with_mapping = [row for row in kept if row['mapping_completed']]
            entry = {'case': case, 'case_label': CASE_LABELS[case], 'mirp_version': version, 'planned': len(rows),
                     'completed': sum(row['final_state'] == 'completed' for row in rows),
                     'excluded_by_gates': len(rows)-len(kept), 'analysed_exports': len(kept),
                     'verdict_counts': {status: sum(row['verdict_status'] == status for row in with_verdict)
                                        for status in STATUSES},
                     'verdicts_available': len(with_verdict),
                     'verdict_raised': sum(row['verdict_status'] == 'raised' for row in kept),
                     'corner_error_mm': summary([row['max_corner_error_mm'] for row in with_verdict]),
                     'dice': summary([row['dice'] for row in with_mapping]),
                     'centroid_shift_mm': summary([row['centroid_shift_mm'] for row in with_mapping]),
                     'mapped_roi_empty': sum(row['mapped_roi_voxels'] == 0 for row in with_mapping),
                     'extraction_failed_after_mapping': sum(row['mapping_completed'] and not row['extraction_completed']
                                                            for row in kept),
                     'constructions_with_symmetric_lps_direction': sum(row['lps_direction_symmetric'] is True
                                                                       for row in rows)}
            if version == '2.4.1':
                case_pairs = [pairs[(source, case)] for source in sources]
                kept_pairs = [record for record in case_pairs if record['reason'] != 'excluded_by_gate']
                analysed = [record for record in case_pairs if record['analysable']]
                fractions = [record['fraction_reaching'] for record in analysed]
                entry['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2'] = summary(fractions)
                entry['sources_with_fraction'] = sum(value is not None for value in fractions)
                entry['sources_without_fraction'] = {
                    'excluded_by_gate': sum(record['reason'] == 'excluded_by_gate' for record in case_pairs),
                    'features_unavailable': sum(record['reason'] == 'features_unavailable' for record in case_pairs)}
                entry['sources_with_any_feature_reaching'] = sum(record['n_reaching'] > 0 for record in case_pairs)
                entry['pairs'] = {
                    'planned': len(case_pairs), 'excluded_by_gate': len(case_pairs)-len(kept_pairs),
                    'exports_compared': sum(record['same_exported_affine'] is not None for record in kept_pairs),
                    'same_exported_affine': sum(record['same_exported_affine'] is True for record in kept_pairs),
                    'same_affine_mask_and_features': sum(
                        record['same_exported_affine'] is True and record['same_mapped_mask'] is True
                        and record['same_features'] is True for record in kept_pairs),
                    'displaced_2_4_1_affine': sum(record['displaced_2_4_1'] is True for record in kept_pairs),
                    'predicted_unaffected_by_transposition': sum(
                        record['predicted_unaffected_by_transposition'] is True for record in kept_pairs),
                    'analysed': len(analysed),
                    'analysed_with_displaced_2_4_1_affine': sum(record['displaced_2_4_1'] is True for record in analysed),
                    'without_features': sum(record['reason'] == 'features_unavailable' for record in case_pairs),
                    'with_any_feature_reaching': sum(record['n_reaching'] > 0 for record in analysed),
                    'feature_changes_with_unclassifiable_ratio': sum(record['n_unclassified_change'] for record in analysed)}
            table.append(entry)

    # Negative result (Section 11.2), stated only when the data can support it.
    all_pairs = list(pairs.values())
    analysed = [record for record in all_pairs if record['analysable']]
    without = [record for record in all_pairs if record['reason'] == 'features_unavailable']
    displaced_analysed = [record for record in analysed if record['displaced_2_4_1'] is True]
    unclassified = sum(record['n_unclassified_change'] for record in analysed)
    reaching_pairs = sum(record['n_reaching'] > 0 for record in analysed)
    any_reaching = (reaching_pairs > 0) if analysed else None
    reasons = []
    if not any_reaching:
        if not analysed:
            reasons.append('no_pair_analysed')
        if not displaced_analysed:
            reasons.append('no_analysed_pair_with_displaced_2_4_1_affine')
        if without:
            reasons.append('pairs_without_features')
        if unclassified:
            reasons.append('feature_changes_with_unclassifiable_ratio')
    negative = {'statement': common.NEGATIVE_RESULT_WORDING if any_reaching is False and not reasons else None,
                'evaluable': any_reaching is True or (any_reaching is False and not reasons),
                'any_feature_reaches_threshold': any_reaching, 'reasons_not_evaluable': reasons,
                'pairs_planned': len(all_pairs),
                'pairs_excluded_by_gate': sum(record['reason'] == 'excluded_by_gate' for record in all_pairs),
                'pairs_analysed': len(analysed),
                'pairs_analysed_with_displaced_2_4_1_affine': len(displaced_analysed),
                'pairs_without_features': len(without), 'pairs_with_any_feature_reaching': reaching_pairs,
                'feature_changes_with_unclassifiable_ratio': unclassified,
                'displacement_rule': f'corner error of the MIRP 2.4.1 export against the declared affine > {atol} mm '
                                     '(position_atol_mm of the frozen identity declaration)'}

    # What the exports show where MIRP 2.4.1 and 2.4.2 could differ: oblique pairs not excluded by a gate whose two
    # exports completed (compared); every count below is over these pairs.
    oblique = [pairs[(source, case)] for source in sources for case in cases if case != 'z00'
               and pairs[(source, case)]['reason'] != 'excluded_by_gate']
    compared = [record for record in oblique if record['same_exported_affine'] is not None]
    geometry = {
        'oblique_pairs_not_excluded': len(oblique),
        'oblique_pairs_compared': len(compared),
        'same_exported_affine': sum(record['same_exported_affine'] is True for record in compared),
        'same_affine_mask_and_features': sum(record['same_exported_affine'] is True and record['same_mapped_mask'] is True
                                             and record['same_features'] is True for record in compared),
        'displaced_2_4_1_affine': sum(record['displaced_2_4_1'] is True for record in compared),
        'predicted_unaffected_by_transposition': sum(record['predicted_unaffected_by_transposition'] is True
                                                     for record in compared),
        'predicted_unaffected_and_same_affine': sum(record['predicted_unaffected_by_transposition'] is True
                                                    and record['same_exported_affine'] is True for record in compared),
        'predicted_unaffected_but_displaced': sum(record['predicted_unaffected_by_transposition'] is True
                                                  and record['displaced_2_4_1'] is True for record in compared),
        'predicted_affected': sum(record['predicted_unaffected_by_transposition'] is False for record in compared),
        'predicted_affected_and_displaced': sum(record['predicted_unaffected_by_transposition'] is False
                                                and record['displaced_2_4_1'] is True for record in compared),
        'counted_over': 'oblique source x obliquity pairs not excluded by a gate whose two exports completed',
        'prediction_rule': 'corner shift that transposing the (LPS) direction matrix of the declared constructed '
                           f'affine would cause <= {atol} mm (interpretation of the MIRP 2.4.1 defect, from the header)'}
    degenerate = sorted(name for name in names if not (math.isfinite(iqr[name]) and iqr[name] > 0))

    by_feature = []
    for index, name in enumerate(names):
        for case in cases:
            values = [ratios[(source, case)]['ratio'][index] for source in sources if (source, case) in ratios]
            classifiable = [value for value in values if not math.isnan(value)]
            finite = [value for value in classifiable if math.isfinite(value)]
            by_feature.append({'feature': name, 'case': case, 'n_sources': len(values),
                               'n_classifiable': len(classifiable), 'n_infinite_ratio': len(classifiable)-len(finite),
                               'n_reaching': sum(value >= common.THRESHOLD_IQR_FRACTION for value in classifiable),
                               'median_finite_ratio': float(np.percentile(finite, 50, method='linear')) if finite else None,
                               'maximum_finite_ratio': max(finite) if finite else None})
    return {'sources': sources, 'cases': cases, 'names': names, 'iqr': iqr, 'iqr_sources': iqr_sources,
            'gate_242': gate_242, 'gate_241': gate_241, 'construction': construction, 'excluded': excluded,
            'pairs': pairs, 'ratios': ratios, 'units': units, 'table': table, 'negative': negative,
            'geometry': geometry, 'degenerate_iqr_features': degenerate, 'by_feature': by_feature,
            'private_file_problems': len(getattr(run, 'problems', []))}


def presentation(value, kind):
    if value is None:
        return 'n/a'
    if kind == 'mm':
        return f'{value:.3g}'
    return f'{value:.3f}'


def median_range(record, kind):
    if not record['n']:
        return 'n/a'
    return f"{presentation(record['median'], kind)} ({presentation(record['minimum'], kind)}–" \
           f"{presentation(record['maximum'], kind)})"


def footnote_lines(result, n_features, notes=None):
    """The T-E6.2 footnote, one paragraph per line (label first, Section 0.2)."""
    notes = notes or {}
    label = notes.get('label', common.LABEL)
    atol = f'{common.POSITION_ATOL_MM:g}'
    gate_records = list(result['gate_242'].values())
    gates_failed = sum(not value['passed'] for value in gate_records)
    unavailable_242 = sum('stage_record_unavailable' in value['reasons'] for value in gate_records)
    failed_241 = sum(not value['passed'] for value in result['gate_241'].values())
    lines = [f'{label} {common.REPORTING_LABEL}',
             'Values are median (range) over sources. S / V / I / U: RadAccord 1.3.0rc1 verdicts satisfied, violated, '
             'indeterminate and unavailable (verify_operation with the identity declaration of '
             'scripts/reproduce_mirp_nifti_regression.py); corner error: max_corner_error_mm. Obliquity: rotation of the '
             'image affine about world z, or the three-axis case xyz (x = 0.23, y = −0.17, z = 0.31 rad; R = Rz·Ry·Rx); '
             'arrays unchanged. Dice and centroid shift compare the independent mask resampled onto the exported grid '
             '(SimpleITK, nearest neighbour, identity transform, default 0) with the source mask on the common voxel grid; '
             'empty mapped ROI and failed extraction count exports whose mapping completed. '
             f'Features: the {n_features} PyRadiomics 3.0.1 features of the frozen identity_mr configuration; IQR over the '
             f"{len(result['iqr_sources'])} sources at 0° exported by MIRP 2.4.2 (numpy.percentile, linear). Pairs: the "
             'MIRP 2.4.1 and 2.4.2 exports of one source and obliquity; displaced: corner error of the 2.4.1 export '
             f'against the declared affine > {atol} mm; unclassifiable change: a feature value that differs between the '
             'versions with an undefined ratio (for example finite in one version and NaN in the other).',
             f'Control gates: the 2.4.2 control did not pass for {gates_failed} of {len(gate_records)} source × obliquity '
             f'combinations ({unavailable_242} of them because a private record was unavailable); 2.4.1 at 0° differed '
             f"from 2.4.2 at 0°, or could not be compared, for {failed_241} of {len(result['gate_241'])} sources. Units "
             'failing a gate are reported and not analysed.']
    geometry = result['geometry']
    if geometry['oblique_pairs_compared']:
        per_case = '; '.join(
            f"{entry['case_label']}: {entry['pairs']['displaced_2_4_1_affine']} displaced, "
            f"{entry['pairs']['same_exported_affine']} identical, of {entry['pairs']['exports_compared']}"
            for entry in result['table'] if entry['mirp_version'] == '2.4.1' and entry['case'] != 'z00')
        lines.append(
            f"Observed in the {geometry['oblique_pairs_compared']} oblique source × obliquity pairs compared (not "
            f"excluded by a gate): the MIRP 2.4.1 affine was displaced in {geometry['displaced_2_4_1_affine']}; MIRP "
            f"2.4.1 wrote the same affine as MIRP 2.4.2 (bitwise) in {geometry['same_exported_affine']}, with identical "
            f"mapped masks and features in {geometry['same_affine_mask_and_features']} of these ({per_case}). "
            'Interpretation: the MIRP 2.4.1 defect transposes the direction matrix of the image; transposing the (LPS) '
            f"direction matrix of the declared constructed affine would move no corner by more than {atol} mm in "
            f"{geometry['predicted_unaffected_by_transposition']} of these pairs (a matrix symmetric to that "
            f"tolerance), of which {geometry['predicted_unaffected_and_same_affine']} had identical affines and "
            f"{geometry['predicted_unaffected_but_displaced']} a displaced 2.4.1 affine; in the other "
            f"{geometry['predicted_affected']} pairs it would, and {geometry['predicted_affected_and_displaced']} had a "
            'displaced 2.4.1 affine.')
    negative = result['negative']
    if negative['statement']:
        lines.append(f"No feature reached 0.10 IQR at any angle in the {negative['pairs_analysed']} analysed pairs, "
                     f"{negative['pairs_analysed_with_displaced_2_4_1_affine']} of them with a displaced MIRP 2.4.1 "
                     f"affine ({negative['pairs_excluded_by_gate']} pairs excluded by gates): {negative['statement']}.")
    elif negative['any_feature_reaches_threshold']:
        lines.append(f"At least one feature reached 0.10 IQR in {negative['pairs_with_any_feature_reaching']} of the "
                     f"{negative['pairs_analysed']} analysed pairs.")
    else:
        empty = sum(entry['mapped_roi_empty'] for entry in result['table'] if entry['mirp_version'] == '2.4.1')
        failed = sum(entry['extraction_failed_after_mapping'] for entry in result['table']
                     if entry['mirp_version'] == '2.4.1')
        lines.append('Negative result not evaluable (' +
                     '; '.join(REASON_TEXT.get(reason, reason) for reason in negative['reasons_not_evaluable']) +
                     f"): no feature reached 0.10 IQR in the {negative['pairs_analysed']} analysed pairs, of which "
                     f"{negative['pairs_analysed_with_displaced_2_4_1_affine']} had a displaced MIRP 2.4.1 affine; "
                     f"{negative['pairs_without_features']} pairs not excluded by a gate lack features (MIRP 2.4.1: "
                     f'{empty} exports with an empty mapped ROI, {failed} failed extractions after mapping); '
                     f"{negative['feature_changes_with_unclassifiable_ratio']} feature changes have an unclassifiable "
                     f"ratio; {negative['pairs_excluded_by_gate']} pairs were excluded by gates.")
    if result['degenerate_iqr_features']:
        lines.append(f"Features with zero or non-finite IQR: {len(result['degenerate_iqr_features'])} (listed in analysis.json).")
    raised = sum(entry['verdict_raised'] for entry in result['table'])
    if raised:
        lines.append(f'verify_operation raised an exception for {raised} analysed exports; these count under no verdict.')
    if result['private_file_problems']:
        lines.append(f"Private records unavailable or failing their SHA-256 or digest check: {result['private_file_problems']} "
                     '(listed in analysis.json); the affected units count as unavailable.')
    run_state = notes.get('run_state') or {}
    if run_state.get('launcher_terminated_without_summary'):
        lines.append('The launcher ended without writing its summary; the ledger is analysed as retained, units without a '
                     'ledger line as started_without_record or unstarted.')
    elif run_state.get('interrupted'):
        stop = run_state.get('stop') or {}
        lines.append(f"The run was interrupted ({STOP_TEXT.get(stop.get('reason'), stop.get('reason'))}); all records are "
                     'retained and units not run are reported as unstarted.')
    elif run_state.get('code_and_plan_unchanged_during_run') is False:
        lines.append('A run code or plan file differed from its recorded SHA-256 after the last stage (summary.json); the '
                     'launcher had verified these files before every stage, and each worker before it ran.')
    if notes.get('deviation_declared'):
        lines.append('The analysis code differs from the code hashed before the run; the change is a deviation recorded in '
                     'DEVIATIONS.md.')
    return lines


def table_markdown(result, n_features, notes=None):
    lines = ['# T-E6.2. Dose-response of the MIRP 2.4.1 writer regression over constructed obliquity (E6b)', '',
             '| Obliquity | MIRP | Completed / planned | Excluded by gates | Verdict S / V / I / U | Corner error, mm | '
             'Dice | Centroid shift, mm | Empty mapped ROI / extraction failed | Features ≥ 0.10 IQR (2.4.1 vs 2.4.2), '
             'fraction | Sources (fraction) |',
             '|---|---|---|---|---|---|---|---|---|---|---|']
    for entry in result['table']:
        counts = entry['verdict_counts']
        verdicts = ' / '.join(str(counts[status]) for status in STATUSES)
        if entry['mirp_version'] == '2.4.1':
            fraction = median_range(entry['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2'], 'ratio')
            sources = str(entry['sources_with_fraction'])
        else:
            fraction, sources = '', ''
        lines.append(f"| {entry['case_label']} | {entry['mirp_version']} | {entry['completed']} / {entry['planned']} "
                     f"| {entry['excluded_by_gates']} | {verdicts} | {median_range(entry['corner_error_mm'], 'mm')} | "
                     f"{median_range(entry['dice'], 'ratio')} | {median_range(entry['centroid_shift_mm'], 'mm')} | "
                     f"{entry['mapped_roi_empty']} / {entry['extraction_failed_after_mapping']} | {fraction} | {sources} |")
    lines += ['', 'Pairs of exports (MIRP 2.4.1 versus MIRP 2.4.2, one source and obliquity):', '',
              '| Obliquity | Pairs | Excluded by gates | 2.4.1 affine identical to 2.4.2 / compared | 2.4.1 affine displaced '
              '| Analysed (features in both) | Analysed, displaced | Without features | Any feature ≥ 0.10 IQR | '
              'Unclassifiable changes |',
              '|---|---|---|---|---|---|---|---|---|---|']
    for entry in result['table']:
        if entry['mirp_version'] != '2.4.1':
            continue
        pairs = entry['pairs']
        lines.append(f"| {entry['case_label']} | {pairs['planned']} | {pairs['excluded_by_gate']} | "
                     f"{pairs['same_exported_affine']} / {pairs['exports_compared']} | {pairs['displaced_2_4_1_affine']} | "
                     f"{pairs['analysed']} | {pairs['analysed_with_displaced_2_4_1_affine']} | {pairs['without_features']} | "
                     f"{pairs['with_any_feature_reaching']} | {pairs['feature_changes_with_unclassifiable_ratio']} |")
    lines += ['', *footnote_lines(result, n_features, notes)]
    return '\n'.join(lines)+'\n'


def csv_text(rows, columns):
    handle = io.StringIO()
    writer = csv.DictWriter(handle, fieldnames=columns, lineterminator='\n', extrasaction='ignore')
    writer.writeheader()
    for row in rows:
        writer.writerow({column: ('' if row.get(column) is None else row.get(column)) for column in columns})
    return handle.getvalue()


def write_text(path, text):
    if not common.path_free(text):
        raise ValueError('A public E6b analysis output would contain an absolute path.')
    with Path(path).open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def figure(result, directory):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    matplotlib.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'DejaVu Sans'],
                                'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8, 'xtick.labelsize': 8,
                                'ytick.labelsize': 8, 'legend.fontsize': 8, 'pdf.fonttype': 42, 'ps.fonttype': 42,
                                'axes.linewidth': 0.8, 'svg.fonttype': 'none'})
    cases = result['cases']
    x = np.arange(len(cases), dtype=float)
    entries = {(entry['case'], entry['mirp_version']): entry for entry in result['table']}
    width_mm, height_mm = 174.0, 70.0
    fig, axes = plt.subplots(1, 2, figsize=(width_mm/25.4, height_mm/25.4), constrained_layout=True)
    styles = {'2.4.1': {'color': '#0072B2', 'linestyle': '-', 'marker': 'o', 'offset': -0.09},
              '2.4.2': {'color': '#D55E00', 'linestyle': '--', 'marker': 's', 'offset': 0.09}}

    def draw(axis, records, style, label):
        """Median and range; the five angles about z are joined, the three-axis case stands alone."""
        medians = np.array([np.nan if record['median'] is None else record['median'] for record in records])
        low = np.array([np.nan if record['minimum'] is None else record['minimum'] for record in records])
        high = np.array([np.nan if record['maximum'] is None else record['maximum'] for record in records])
        positions = x+style['offset']
        below, above = np.clip(medians-low, 0, None), np.clip(high-medians, 0, None)
        joined = np.array([case != 'xyz' for case in cases])
        common_style = dict(color=style['color'], marker=style['marker'], markersize=4.5, elinewidth=0.8, capsize=2.5)
        axis.errorbar(positions[joined], medians[joined], yerr=[below[joined], above[joined]],
                      linestyle=style['linestyle'], linewidth=1.0, label=label, **common_style)
        axis.errorbar(positions[~joined], medians[~joined], yerr=[below[~joined], above[~joined]],
                      linestyle='none', **common_style)

    fraction_axis, dice_axis = axes
    records = [entries[(case, '2.4.1')]['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2'] for case in cases]
    labelled = False
    for index, case in enumerate(cases):
        values = [result['pairs'][(source, case)]['fraction_reaching'] for source in result['sources']
                  if result['pairs'][(source, case)]['analysable'] and result['pairs'][(source, case)]['fraction_reaching'] is not None]
        if values:
            spread = np.linspace(-0.05, 0.05, len(values)) if len(values) > 1 else np.zeros(1)
            fraction_axis.scatter(x[index]+0.12+spread, values, s=9, facecolors='none', edgecolors='0.45',
                                  linewidths=0.6, zorder=1, label=None if labelled else 'Individual sources')
            labelled = True
    draw(fraction_axis, records, {**styles['2.4.1'], 'offset': -0.06}, 'MIRP 2.4.1 vs 2.4.2')
    fraction_axis.set_ylabel('Features ≥ 0.10 IQR (fraction)')
    fraction_axis.set_ylim(-0.03, 1.03)
    for version in VERSIONS:
        draw(dice_axis, [entries[(case, version)]['dice'] for case in cases], styles[version], f'MIRP {version}')
    dice_axis.set_ylabel('Dice, mapped vs source mask')
    dice_axis.set_ylim(-0.03, 1.05)
    for letter, axis in zip('ab', axes):
        axis.set_xticks(x)
        axis.set_xticklabels([CASE_LABELS[case] for case in cases])
        axis.set_xlabel('Constructed obliquity')
        axis.axvline(len(cases)-1.5, color='0.6', linestyle=':', linewidth=0.8)
        axis.set_xlim(-0.5, len(cases)-0.5)
        axis.spines['top'].set_visible(False)
        axis.spines['right'].set_visible(False)
        axis.text(-0.16, 1.02, letter, transform=axis.transAxes, fontsize=9, fontweight='bold', va='bottom')
        # Above the axes, so that no result can be hidden behind a legend.
        axis.legend(frameon=False, loc='lower left', bbox_to_anchor=(0.0, 1.01), borderaxespad=0.0, ncol=2,
                    handlelength=2.2, columnspacing=1.0, handletextpad=0.5)
    outputs = {}
    metadata = {'Title': 'F-E6', 'Subject': common.LABEL}
    fig.savefig(directory/'F-E6.pdf', metadata={**metadata, 'CreationDate': None})
    fig.savefig(directory/'F-E6.png', dpi=600, metadata={'Title': 'F-E6', 'Description': common.LABEL})
    fig.savefig(directory/'F-E6.tif', dpi=600, pil_kwargs={'compression': 'tiff_lzw', 'description': common.LABEL})
    plt.close(fig)
    for name in ('F-E6.pdf', 'F-E6.png', 'F-E6.tif'):
        outputs[name] = common.sha256_file(directory/name)
    return outputs, {'width_mm': width_mm, 'height_mm': height_mm, 'minimum_font_pt': 8,
                     'encoding': 'colour plus line style (solid 2.4.1, dashed 2.4.2) and marker (circle, square)'}


def caption(result, n_features, source_noun='Heart crops', label=common.LABEL):
    gates = sum(not value['passed'] for value in result['gate_242'].values())
    geometry = result['geometry']
    same = ''
    if geometry['oblique_pairs_compared']:
        # Observed counts per obliquity, so that a flat line (2.4.1 export not displaced) is explained by the data.
        per_case = '; '.join(f"{entry['case_label']} {entry['pairs']['displaced_2_4_1_affine']} of "
                             f"{entry['pairs']['exports_compared']}" for entry in result['table']
                             if entry['mirp_version'] == '2.4.1' and entry['case'] != 'z00')
        same = (f'The MIRP 2.4.1 export was displaced (corner error > {common.POSITION_ATOL_MM:g} mm against the declared '
                f"affine) in {geometry['displaced_2_4_1_affine']} of the {geometry['oblique_pairs_compared']} oblique "
                f'source × obliquity combinations compared ({per_case}); MIRP 2.4.1 wrote the same affine as MIRP 2.4.2 '
                f"(bitwise) in {geometry['same_exported_affine']} of them, with identical mapped masks and features in "
                f"{geometry['same_affine_mask_and_features']}. ")
    missing = ''
    if result['negative']['pairs_without_features']:
        # Missing points of panel (a) are counted, never left unexplained (Section 12).
        older = [entry for entry in result['table'] if entry['mirp_version'] == '2.4.1']
        missing = (f"{result['negative']['pairs_without_features']} source × obliquity pairs not excluded by a gate have "
                   'no fraction because features are missing in a version (MIRP 2.4.1: '
                   f"{sum(entry['extraction_failed_after_mapping'] for entry in older)} extractions failed after mapping; "
                   f"{sum(entry['mapped_roi_empty'] for entry in older)} exports had an empty mapped ROI; per obliquity in "
                   'T-E6.2). ')
    unavailable = ''
    if result['private_file_problems']:
        unavailable = (f" {result['private_file_problems']} private records were unavailable or failed their check; "
                       'their units count as unavailable (T-E6.2).')
    return (f'{label} {common.REPORTING_LABEL} '
            f'(a) Fraction of the {n_features} PyRadiomics features (frozen identity_mr configuration) with '
            '|f(MIRP 2.4.1) − f(MIRP 2.4.2)| ≥ 0.10 × IQR, the interquartile range over the '
            f"{len(result['iqr_sources'])} {source_noun} at 0° exported by MIRP 2.4.2; circles and bars show the median and "
            'range over sources, open grey markers individual sources. (b) Dice coefficient between the independent mask '
            'resampled onto each exported image grid (SimpleITK, nearest neighbour, identity transform) and the source mask, '
            'for exports written by MIRP 2.4.1 (solid line, circles) and MIRP 2.4.2 (dashed line, squares); median and range '
            'over sources. Obliquity is a rotation of the image affine about world z by the angle shown, or the three-axis '
            f'case xyz (x = 0.23, y = −0.17, z = 0.31 rad); image arrays are unchanged. {same}{missing}Exports failing a control '
            f'gate are excluded ({gates} of {len(result["gate_242"])} source × obliquity combinations did not pass the 2.4.2 '
            f"control; {sum(not value['passed'] for value in result['gate_241'].values())} of {len(result['gate_241'])} "
            f'sources did not pass the 0° control).{unavailable}\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--selftest-root', type=Path)
    parser.add_argument('--launcher-terminated', action='store_true',
                        help='Analyse a run whose launcher ended without summary.json and run_record.json.')
    parser.add_argument('--deviation-recorded', action='store_true',
                        help='Allow analysis code that differs from the plan; the change must be in DEVIATIONS.md.')
    args = parser.parse_args()
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    revpriv = Path(roots['roots']['REVPRIV'])
    if args.selftest_root is not None:
        root = args.selftest_root.resolve()
        if (revpriv/'selftest').resolve() not in root.parents:
            raise SystemExit('Self-test outputs lie inside REVPRIV/selftest/.')
        public_base, private_base = root/'public', root/'private'
    else:
        public_base = ROOT/'results'/'revision_2026_12'/common.EXPERIMENT
        private_base = revpriv/common.EXPERIMENT
    output, private_output = public_base/'analysis', private_base/'analysis_private'
    if output.exists() or private_output.exists():
        raise SystemExit('E6b analysis outputs already exist; they are never overwritten.')
    environment = environment_record()
    failed = [key for key in ENVIRONMENT_CHECKS if environment.get(key) is not True]
    if failed:
        raise SystemExit(f'The analysis environment fails {failed}; nothing was written.')
    run = Run(public_base, private_base, launcher_terminated=args.launcher_terminated)
    code = run.analysis_code()
    deviation = {'declared': bool(args.deviation_recorded), 'deviations_md_sha256_now': common.sha256_file(ROOT/DEVIATIONS),
                 'deviations_md_sha256_at_start': (run.run_record or {}).get('deviations_md_sha256_at_start')}
    if not code['equal_to_run']:
        if not args.deviation_recorded:
            raise SystemExit('The analysis code differs from the SHA-256 recorded in the plan before the run (Section '
                             '1.4). Record the change in DEVIATIONS.md (Section 0.4) and pass --deviation-recorded.')
        if deviation['deviations_md_sha256_at_start'] is not None and \
                deviation['deviations_md_sha256_now'] == deviation['deviations_md_sha256_at_start']:
            raise SystemExit('--deviation-recorded: DEVIATIONS.md is unchanged since the start of the run.')
    elif args.deviation_recorded:
        raise SystemExit('--deviation-recorded applies only when the analysis code differs from the plan.')
    result = analyse(run)
    n_features = len(result['names'])
    label_full = common.label_full(harness_constants()['REVISION_FREEZE_SHA256'])
    notes = {'label': label_full, 'run_state': run.run_state, 'deviation_declared': not code['equal_to_run']}
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    # Written into temporary siblings and renamed at the end: a failure leaves a retained partial folder only.
    staging = output.with_name(f'{output.name}.partial-{stamp}')
    private_staging = private_output.with_name(f'{private_output.name}.partial-{stamp}')
    staging.mkdir(parents=True)
    private_staging.mkdir(parents=True)
    states = {state: sum(value[0] == state for value in run.states.values()) for state in common.STATES}
    records = {
        'per_unit_endpoints.csv': csv_text(result['units'], [
            'unit', 'source_id', 'case', 'mirp_version', 'final_state', 'reason_code', 'excluded', 'verdict_status',
            'verdict_exception_type', 'max_corner_error_mm', 'export_corner_error_mm', 'mapping_completed', 'dice',
            'centroid_shift_mm', 'mapped_roi_voxels', 'source_roi_voxels', 'extraction_completed', 'features_available',
            'lps_direction_symmetric', 'corner_shift_if_direction_transposed_mm']),
        'fraction_by_source_and_case.csv': csv_text(
            [{'source_id': source, 'case': case, **result['pairs'][(source, case)]}
             for source in result['sources'] for case in result['cases']],
            ['source_id', 'case', 'analysable', 'reason', 'n_features', 'n_classifiable', 'n_reaching',
             'n_infinite_ratio', 'n_nan_ratio', 'n_changed', 'n_unclassified_change', 'fraction_reaching',
             'corner_error_2_4_1_mm', 'displaced_2_4_1', 'same_exported_affine', 'same_mapped_mask', 'same_features',
             'corner_shift_if_direction_transposed_mm', 'predicted_unaffected_by_transposition']),
        'feature_ratios_by_case.csv': csv_text(result['by_feature'], [
            'feature', 'case', 'n_sources', 'n_classifiable', 'n_infinite_ratio', 'n_reaching', 'median_finite_ratio',
            'maximum_finite_ratio']),
        'T-E6.2.csv': csv_text([{**{key: entry[key] for key in ('case', 'case_label', 'mirp_version', 'planned', 'completed',
                                                                 'excluded_by_gates', 'analysed_exports', 'verdicts_available',
                                                                 'verdict_raised', 'mapped_roi_empty',
                                                                 'extraction_failed_after_mapping',
                                                                 'constructions_with_symmetric_lps_direction')},
                                 **{f'verdict_{status}': entry['verdict_counts'][status] for status in STATUSES},
                                 **{f'{metric}_{part}': entry[metric][part] for metric in ('corner_error_mm', 'dice',
                                                                                          'centroid_shift_mm')
                                    for part in ('n', 'median', 'minimum', 'maximum')},
                                 **({f'fraction_{part}': entry['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2'][part]
                                     for part in ('n', 'median', 'minimum', 'maximum')}
                                    if entry['mirp_version'] == '2.4.1' else {}),
                                 **({f'pairs_{key}': value for key, value in entry['pairs'].items()}
                                    if entry['mirp_version'] == '2.4.1' else {})}
                                for entry in result['table']],
                               ['case', 'case_label', 'mirp_version', 'planned', 'completed', 'excluded_by_gates',
                                'analysed_exports', 'verdicts_available', 'verdict_raised'] +
                               [f'verdict_{status}' for status in STATUSES] +
                               [f'{metric}_{part}' for metric in ('corner_error_mm', 'dice', 'centroid_shift_mm')
                                for part in ('n', 'median', 'minimum', 'maximum')] +
                               ['mapped_roi_empty', 'extraction_failed_after_mapping',
                                'constructions_with_symmetric_lps_direction'] +
                               [f'fraction_{part}' for part in ('n', 'median', 'minimum', 'maximum')] +
                               [f'pairs_{key}' for key in ('planned', 'excluded_by_gate', 'exports_compared',
                                                            'same_exported_affine', 'same_affine_mask_and_features',
                                                            'displaced_2_4_1_affine',
                                                            'predicted_unaffected_by_transposition', 'analysed',
                                                            'analysed_with_displaced_2_4_1_affine', 'without_features',
                                                            'with_any_feature_reaching',
                                                            'feature_changes_with_unclassifiable_ratio')]),
        'T-E6.2.md': table_markdown(result, n_features, notes),
        'F-E6_caption.txt': caption(result, n_features,
                                    'Heart crops' if run.plan['mode'] == 'study' else 'synthetic sources', label_full)}
    for name, text in records.items():
        write_text(staging/name, text if name.endswith(('.md', '.txt')) else
                   f'# {common.LABEL} {common.REPORTING_LABEL}\n'+text)
    figure_hashes, figure_format = figure(result, staging)
    table_json = {'id': 'T-E6.2', 'label': common.LABEL, 'label_full': label_full,
                  'reporting_label': common.REPORTING_LABEL,
                  'footnote': '\n'.join(footnote_lines(result, n_features, notes)), 'rows': result['table']}
    common.write_json(staging/'T-E6.2.json', table_json, public=True)
    hashes = {name: common.sha256_file(staging/name) for name in sorted(records)+['T-E6.2.json']}
    hashes.update(figure_hashes)
    analysis = {
        'schema': 'radaccord-revision-e6b-analysis-1', 'protocol_id': common.PROTOCOL_ID, 'experiment': common.EXPERIMENT,
        'protocol_section': common.PROTOCOL_SECTION, 'label': common.LABEL, 'label_full': label_full,
        'reporting_label': common.REPORTING_LABEL,
        'mode': run.plan['mode'], 'analysed_utc': now(), 'analysis_environment': environment, 'git': git_state(),
        'analysis_script_sha256': common.sha256_file(Path(__file__)),
        'analysis_code': code, 'deviation': deviation,
        'inputs': {'plan_sha256': run.metadata['plan_sha256'], 'plan_private_sha256': run.metadata['plan_private_sha256'],
                   **run.hashes, 'checks': run.checks, 'private_file_problems': run.problems},
        'run_state': run.run_state,
        'final_states': states,
        'final_states_by_unit': {name: {'state': value[0], 'reason_code': value[1]} for name, value in run.states.items()},
        'gates': {
            'control_2_4_2': {f'{source}|{case}': value for (source, case), value in result['gate_242'].items()},
            'control_2_4_1_at_0deg': result['gate_241'],
            'construction': {f'{source}|{case}': value for (source, case), value in result['construction'].items()},
            'control_2_4_2_failed': sum(not value['passed'] for value in result['gate_242'].values()),
            'control_2_4_1_at_0deg_failed': sum(not value['passed'] for value in result['gate_241'].values())},
        'iqr': {'sources': result['iqr_sources'], 'n_sources': len(result['iqr_sources']),
                'method': 'numpy.percentile(method="linear"), q75 - q25, over the 2.4.2 exports at 0 degrees passing their control',
                'features_with_zero_or_nonfinite_iqr': result['degenerate_iqr_features']},
        'features': {'n_names': n_features, 'expected': common.EXPECTED_PYRADIOMICS_FEATURES,
                     'threshold_iqr_fraction': common.THRESHOLD_IQR_FRACTION},
        'fraction_by_source_and_case': {f'{source}|{case}': value for (source, case), value in result['pairs'].items()},
        'table_T_E6_2': result['table'], 'negative_result': result['negative'],
        'geometry_2_4_1_vs_2_4_2': result['geometry'],
        'figure_F_E6': {'files': figure_hashes, **figure_format,
                        'caption_first_sentence': common.LABEL},
        'output_sha256': hashes}
    common.write_json(staging/'analysis.json', analysis, public=True)
    private = {'schema': 'radaccord-revision-e6b-analysis-private-1', 'feature_names': result['names'],
               'iqr': result['iqr'], 'iqr_sources': result['iqr_sources'],
               'per_pair': {f'{source}|{case}': value for (source, case), value in result['ratios'].items()},
               'public_analysis_sha256': common.sha256_file(staging/'analysis.json')}
    common.write_json(private_staging/'analysis_private.json', private, public=False)
    staging.rename(output)
    private_staging.rename(private_output)
    print(json.dumps({'final_states': states, 'gates': {key: analysis['gates'][key] for key in
                                                        ('control_2_4_2_failed', 'control_2_4_1_at_0deg_failed')},
                      'iqr_sources': len(result['iqr_sources']), 'negative_result': result['negative'],
                      'geometry': result['geometry'], 'run_state': run.run_state,
                      'problems': run.problems, 'checks': run.checks}, indent=1))
    print(table_markdown(result, n_features, notes))


if __name__ == '__main__':
    main()
