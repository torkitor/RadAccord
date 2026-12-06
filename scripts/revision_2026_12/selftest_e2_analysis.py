"""Self-test of analysis/e2_analysis.py on fabricated records only; no study record, image or vector is read.

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e2_analysis.py [--roots <REVPRIV/roots.json>]

Run with ENV_TOOLS. It writes only into a new folder REVPRIV/selftest/e2_analysis_<UTC time>/ and checks:
  1. units: bitwise comparison of stored values (NaN positions, signed zero, value types, 0-d array dtypes), the
     analytic grid offsets against exact rational arithmetic, support-face planes, the M4 decision rules (exact
     without a face plane or an ambiguous voxel, from a consistent source-only split on the same declared grid with a
     support-face count within the face positions, otherwise undetermined; only the upper bound at 10 mm) and the M4
     verdicts with their wording (E2-AN07), the tie-plane rule on the Heart, Lung and Hippocampus spacings (6/5, 8/5,
     48/25, 3/5, 2/1, 3/2) against the exact rational of the declared spacings (float32 0.78125, 0.748046875,
     1.3671875 and 1.37 mm; E2-AN06), the tolerant reader of ledgers and attempt starts (a cut final line, a NUL tail,
     a damaged earlier line; E2-AN02), the commit check of the predictions file, the predictions reader (layout nested
     by plan, state spelling, an entry without checkpoints, an inconsistent entry, the memo of every grid verified,
     not verified or not recorded, the E2-P work items; E2-AN04), the attribution rule (equal declarations, face
     positions; E2-AN05), the code check against fabricated preflight and run records (passed and refused records, a
     HEAD blob that differs, --deviation against fabricated committed DEVIATIONS.md texts), the printed amendment and
     clarification texts and the binding of the readings against fabricated git histories (PF-02);
  2. a fabricated world in the layout of e2_plans.py, run_e2.py, predict_states.py and the revision harness: plan
     indexes, not-planned records, plans, freezes, run folders, ledgers, private vectors, launcher run metadata and run
     records naming the SHA-256 of predictions.json, the E0b gate, ledgers and vectors, the frozen and E2c crop
     receipts and an E2-P predictions file with the item fields of E2-P (attempt, concurrency, serial flag, power,
     header data types, memo records), with known answers: E2a equality (equal slots, a NaN-position mismatch, a
     signed-zero difference with a differing MIRP metadata column that must be ignored), a timeout, a memory-rule slot
     not attempted, an interrupted run (started without record, unstarted, run_interrupted), a slot on battery
     (durations flagged and excluded), flagged slots and their footnotes; E2b and E2c ratios, zero-IQR and nonfinite
     exclusions, offsets, paired states, a memory-cap failure and M4 (absent, upper bound only at 10 mm, present
     against the Section 7.4 prediction); E2d with an ineligible source, a preparation failure, a field-absent
     checkpoint and a coverage violation; E2e with a label-ineligible slot and the development-exposed label; E2-P
     scored (prospective) with a predicted-S / observed-I disagreement that the checkpoint evidence attributes to the
     candidate-dependent criterion, one that it does not, an observed V, a missing, a duplicated, an invalid, an
     inconsistent, an unmatched and a not-planned prediction, a completed entry whose memo is not verified and a slot
     failed with memo_verification_failed; a plan set without an index, not executed for the reason given;
  3. outputs: every file labelled and path-free, CSV footnotes (with the E2-P scoring status of T-E2.5), the attempt
     and run label of every slot, the Table 3 and Table A1 formats, F-E2 at 174 mm with every character at least 8 pt,
     the record's readings, cut-off and output hashes;
  4. refusals and degraded inputs: an existing output folder, a tampered vector, a tampered planned-slot ledger, a
     not-planned record or E0b gate that differs from its SHA-256, a run with another ROI label than its run settings,
     a run without summary.json not named as interrupted, an unknown interrupted plan, denominators other than the
     expected ones, an invalid or unparseable predictions file and a launcher record naming another SHA-256 (E2-P not
     evaluable or not prospective, without stopping the analysis), a folder that is not a plan run nor a launcher
     attempt, a technical retry (precedence of the earliest ledger row) and one without its run record, a cut final
     ledger line and a damaged earlier one, launcher tallies that agree or differ, a launcher still running, a set
     never started before and after the cut-off, --not-executed missing, for an indexed set or without a reason code,
     readings not bound, an exception while writing (the staging folder removed), and no plan index at all;
  5. the interpreter gate (a copy of the analysis outside the repository refuses without PYTHONDONTWRITEBYTECODE=1
     and writes no bytecode) and hygiene: no __pycache__ in the repository and nothing written to the E2 result
     folders (other experiments may write their own folders meanwhile).
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import argparse  # noqa: E402
from copy import deepcopy  # noqa: E402
import csv  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from fractions import Fraction  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE/'analysis'))
import e2_analysis as analysis  # noqa: E402
from radaccord.evidence import config_digest, feature_digest  # noqa: E402

plans = analysis.plans
LABEL = analysis.LABEL
RESULTS = analysis.RESULTS
FAILURES = []
PASSED = []
ENGINES = ('pyradiomics', 'mirp')
VERSION = {'pyradiomics': '3.0.1', 'mirp': '2.5.0'}
EXPECTED_COUNT = {'pyradiomics': 107, 'mirp': 177}
SOURCES = {engine: {name: hashlib.sha256(f'{engine}:{name}'.encode()).hexdigest() for name in (
    'evidence', 'operators', 'numerics', engine, 'physical_contracts', 'sampling_contracts')} for engine in ENGINES}
HARNESS_SHA = 'a'*64
PYR_NAMES = [f'original_{analysis.PYRADIOMICS_FAMILIES[i % 7]}_F{i:03d}' for i in range(107)]
MIRP_META = ['sample_name', 'image_voxel_size_x', 'image_voxel_size_y', 'image_voxel_size_z'] + \
    [f'image_meta_{k:02d}' for k in range(22)]
MIRP_FEATURES = [f'{analysis.MIRP_PREFIXES[i % 11]}f{i:03d}' for i in range(177)]
HEART = ('la_014', 'la_007', 'la_029')
LUNG = ('lung_037', 'lung_029', 'lung_074')
SPACING = {'Task02_Heart': (1.25, 1.25, float(np.float32(1.37))), 'Task06_Lung': (0.78125, 0.78125, 2.5)}
FULL_SHAPE = {'Task02_Heart': [40, 40, 30], 'Task06_Lung': [50, 50, 40]}
CROP_LOWER = {'Task02_Heart': [5, 6, 4], 'Task06_Lung': [10, 12, 8]}
CROP_SHAPE = {'Task02_Heart': [26, 26, 20], 'Task06_Lung': [24, 22, 18]}
CONTEXT = {30: ([6, 8, 5], [32, 30, 24]), 60: ([2, 3, 1], [40, 40, 32])}
ROI = {'Task02_Heart': ([10, 12, 8], [20, 22, 16]), 'Task06_Lung': ([14, 15, 10], [26, 25, 20])}
OFFSETS = (1.0, 2.0, 4.0)
TARGET = {'linear_1p5_mr': 1.5, 'linear_1p5_ct': 1.5, 'cubic_2_mr': 2.0, 'cubic_2_ct': 2.0}
INTERPOLATION = {'linear_1p5_mr': 'linear', 'linear_1p5_ct': 'linear', 'cubic_2_mr': 'bspline3', 'cubic_2_ct': 'bspline3'}


def check(condition, message):
    print(('ok   ' if condition else 'FAIL ')+message, flush=True)
    (PASSED if condition else FAILURES).append(message)
    return bool(condition)


def expect_error(function, fragment, message):
    try:
        function()
    except analysis.AnalysisError as error:
        check(fragment in str(error), f'{message} (refused: {str(error)[:150]})')
        return
    check(False, f'{message} (no refusal)')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_bytes(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return sha(data)


def write_json(path, value, indent=2):
    return write_bytes(path, (json.dumps(value, indent=indent, sort_keys=True, allow_nan=False)+'\n').encode('utf-8'))


def write_lines(path, rows):
    return write_bytes(path, ''.join(json.dumps(row, sort_keys=True, allow_nan=False)+'\n' for row in rows).encode())


# ---------------------------------------------------------------- stored values, as revision_harness writes them

def encode(value):
    if isinstance(value, float) and not math.isfinite(value):
        return {'nonfinite': 'nan' if math.isnan(value) else ('inf' if value > 0 else '-inf')}
    return value


def pyr_arm(values, role):
    return {'role': role, 'kind': 'mapping',
            'entries': [[name, {'ndarray': '<f8', 'shape': [], 'values': encode(values[name])}] for name in PYR_NAMES]}


def mirp_arm(values, meta, role):
    columns = MIRP_META+MIRP_FEATURES
    row = [meta[name] for name in MIRP_META]+[encode(values[name]) for name in MIRP_FEATURES]
    digest_columns = MIRP_META[1:]+MIRP_FEATURES
    return {'role': role, 'kind': 'table', 'columns': columns, 'dtypes': ['object']*len(columns), 'index': [0],
            'rows': [row], 'digest_columns': digest_columns}


def raw_digest(engine, values, meta):
    """The ledger digest of revision_harness.feature_comparison, computed on the native values."""
    if engine == 'pyradiomics':
        return feature_digest({name: values[name] for name in PYR_NAMES})
    return feature_digest({**{name: meta[name] for name in MIRP_META[1:]}, **{name: values[name] for name in MIRP_FEATURES}})


def feature_names(engine):
    return PYR_NAMES if engine == 'pyradiomics' else MIRP_FEATURES


def crop_values(engine, collection, workflow, source_index):
    """Spread values: v = 10 + j + OFFSETS[i] (IQR 1.5 for every feature but the first, which is constant: IQR 0)."""
    position = plans.WORKFLOWS[plans.MODALITY[collection]].index(workflow)
    salt = 0.25*ENGINES.index(engine)+(0.5 if collection == 'Task06_Lung' else 0.0)+0.125*position
    out = {}
    for j, name in enumerate(feature_names(engine)):
        out[name] = 5.0 if j == 0 else 10.0+j+salt+OFFSETS[source_index]
    return out


def delta(j):
    return 0.15*((j % 5)+1)


def shifted(values, engine, factor):
    """Values of another extent: v + factor x delta_j; the first feature gets +0.5 (zero-IQR flag), the second NaN."""
    out = {}
    for j, name in enumerate(feature_names(engine)):
        if j == 0:
            out[name] = values[name]+0.5*factor
        elif j == 1:
            out[name] = math.nan
        else:
            out[name] = values[name]+factor*delta(j)
    return out


def meta_of(source, extent):
    return {'sample_name': f'{source}_{extent}', 'image_voxel_size_x': 1.0 if extent == 'crop' else 1.0000001,
            'image_voxel_size_y': 1.0, 'image_voxel_size_z': 2.0, **{f'image_meta_{k:02d}': k for k in range(22)}}


# ---------------------------------------------------------------- declarations, as the frozen adapters derive them

def pyr_declaration(collection, workflow, size, lower, upper, pad=5):
    spacing = np.asarray(SPACING[collection], dtype=float)
    if workflow.startswith('identity'):
        index_map = np.eye(4)
        return {'index_map': index_map.tolist(), 'candidate_shape': list(size), 'boundary': 'sitk',
                'interpolation': 'nearest', 'index_boundary_atol': 1e-9}
    target = np.asarray([TARGET[workflow]]*3, dtype=float)
    size = np.asarray(size)
    lower, upper = np.asarray(lower), np.asarray(upper)
    ratio = spacing/target
    new_lower = np.maximum(np.floor((lower-.5)*ratio-pad), 0.)
    new_upper = np.minimum(np.ceil((upper+.5)*ratio+pad), np.ceil(size*ratio)-1.)
    index_map = np.diag([*(target/spacing), 1.])
    index_map[:3, 3] = .5*(target-spacing)/spacing+new_lower/ratio
    return {'index_map': index_map.tolist(), 'candidate_shape': (new_upper-new_lower+1).astype(int).tolist(),
            'boundary': 'sitk', 'interpolation': INTERPOLATION[workflow], 'index_boundary_atol': 1e-9}


def mirp_declaration(collection, workflow, size):
    spacing = np.asarray(SPACING[collection], dtype=float)
    size = np.asarray(size)
    if workflow.startswith('identity'):
        scale, shape, origin = np.ones(3), size, np.zeros(3)
    else:
        target = np.asarray([TARGET[workflow]]*3, dtype=float)
        shape = np.ceil(size*spacing/target).astype(int)
        scale = target/spacing
        origin = .5*(size-1)-.5*(shape-1)*scale
    index_map = np.diag([*scale, 1.])
    index_map[:3, 3] = origin
    return {'index_map': index_map.tolist(), 'candidate_shape': [int(value) for value in shape], 'boundary': 'nearest',
            'interpolation': 'nearest' if workflow.startswith('identity') else INTERPOLATION[workflow],
            'index_boundary_atol': 1e-9}


def declarations(engine, collection, workflow, size, lower_full):
    """Declarations of one slot whose source starts at lower_full in the full volume."""
    roi_lower = [value-shift for value, shift in zip(ROI[collection][0], lower_full, strict=True)]
    roi_upper = [value-shift for value, shift in zip(ROI[collection][1], lower_full, strict=True)]
    if engine == 'pyradiomics':
        grid = pyr_declaration(collection, workflow, size, roi_lower, roi_upper)
        crop = deepcopy(grid)
        crop['candidate_shape'] = [max(value-4, 1) for value in grid['candidate_shape']]
        return {'loaded_input': grid, 'shape_dispatch': deepcopy(grid), 'feature_input:original': crop}
    grid = mirp_declaration(collection, workflow, size)
    return {'original_feature_input': grid, 'original_image_export': deepcopy(grid)}


def overall(states):
    for state in ('violated', 'unavailable', 'indeterminate'):
        if state in states:
            return state
    return 'satisfied' if states and all(state == 'satisfied' for state in states) else 'unavailable'


def checkpoint(name, status, roi=0, intensity=0, violating_roi=0, violating_intensity=0, coverage='satisfied',
               reuse=None, extra=None):
    if status == 'crop_unavailable':
        return {'checkpoint': name, 'status': 'unavailable', 'reason_code': 'roi_crop_depends_on_ambiguous_membership'}
    checks = {'candidate_shape': True, 'position': True,
              'intensity': False if violating_intensity else (None if intensity else True),
              'roi': False if violating_roi else (None if roi else True)}
    if reuse is None:
        reuse = 'requires_reextraction' if status == 'satisfied' and coverage == 'satisfied' else 'blocked'
    row = {'checkpoint': name, 'status': status, 'ambiguous_roi_voxels': roi, 'ambiguous_intensity_voxels': intensity,
           'violating_roi_voxels': violating_roi, 'violating_intensity_voxels': violating_intensity, 'checks': checks,
           'nominal_mismatched_roi_voxels': 0, 'nominal_mismatched_intensity_voxels': 0,
           'coverage': {'status': coverage}, 'feature_reuse': {'decision': reuse},
           'numerical_envelope': {'max_storage_interval_width': 0.0001},
           'candidate_voxels_outside_source_support': 0, 'changed_declared_setting_keys': [],
           'missing_declared_setting_keys': []}
    if name == 'shape_dispatch':
        row['bounding_box_status'] = 'indeterminate' if roi else 'satisfied'
    row.update(extra or {})
    return row


def checkpoints_for(engine, kind, intensity=3, roi=40, coverage='satisfied', override=None):
    """kind: S, U (PyRadiomics ties), I (intensity), V (violating ROI voxels)."""
    if engine == 'pyradiomics':
        if kind == 'S':
            rows = [checkpoint('loaded_input', 'satisfied'), checkpoint('shape_dispatch', 'satisfied'),
                    checkpoint('feature_input:original', 'satisfied', coverage=coverage)]
        elif kind == 'U':
            rows = [checkpoint('loaded_input', 'indeterminate', roi=roi, intensity=intensity),
                    checkpoint('shape_dispatch', 'indeterminate', roi=roi, intensity=intensity),
                    checkpoint('feature_input:original', 'crop_unavailable')]
        elif kind == 'I':
            rows = [checkpoint('loaded_input', 'indeterminate', intensity=intensity),
                    checkpoint('shape_dispatch', 'indeterminate', intensity=intensity),
                    checkpoint('feature_input:original', 'satisfied')]
        else:
            rows = [checkpoint('loaded_input', 'violated', violating_roi=2), checkpoint('shape_dispatch', 'satisfied'),
                    checkpoint('feature_input:original', 'satisfied')]
    else:
        state = {'S': 'satisfied', 'I': 'indeterminate'}[kind]
        rows = [checkpoint('original_feature_input', state, intensity=intensity if kind == 'I' else 0),
                checkpoint('original_image_export_after_extraction', state, intensity=intensity if kind == 'I' else 0)]
    for name, values in (override or {}).items():
        for row in rows:
            if row['checkpoint'] == name:
                row.update(values)
    return rows


def make_report(engine, rows, source_shape, declared):
    return {'status': overall([row['status'] for row in rows]), 'checkpoints': rows, 'declarations': declared,
            'source': {'shape': list(source_shape)},
            'checker': {'source_sha256': SOURCES[engine], 'implementation_sha256': config_digest(SOURCES[engine])},
            'engine': {'name': engine, 'version': VERSION[engine]}, 'elapsed_seconds': 1.5}


def predicted_from(report, engine, plan_id, input_id, workflow, pair=None, changes=None):
    """A prediction that repeats the observed checkpoints (source-only counts = observed counts)."""
    out = []
    for row in report['checkpoints']:
        name = analysis.CHECKPOINT_DECLARATION.get(row['checkpoint'], row['checkpoint'])
        entry = {'checkpoint': name, 'predicted_state': row['status'] if row['status'] != 'violated' else 'satisfied',
                 'ambiguous_roi_voxels': row.get('ambiguous_roi_voxels'),
                 'ambiguous_intensity_voxels': row.get('ambiguous_intensity_voxels'),
                 'declaration': report['declarations'].get(name)}
        out.append(entry)
    for name, values in (changes or {}).items():
        for entry in out:
            if entry['checkpoint'] == name:
                entry.update(values)
    return {'plan_id': plan_id, 'engine': engine, 'input_id': input_id, 'workflow': workflow,
            'predicted_pair_state': pair or overall([entry['predicted_state'] for entry in out]), 'checkpoints': out}


MIRP_ADAPTER_NAMES = {'original_image_export': 'original_image_export_after_extraction'}


def e2p_tie_rule(declaration, spacing, workflow, ambiguous):
    """The secondary tie-plane check as predict_states.py records it: exact rationals of target and source spacing on
    the corner-aligned loaded_input grid (re-implemented here, independently of the analysis)."""
    matrix, shape = declaration['index_map'], declaration['candidate_shape']
    resampled = any(matrix[axis][axis] != 1.0 for axis in range(3))
    axes = []
    for axis in range(3):
        ratio = Fraction(TARGET[workflow] if resampled else spacing[axis])/Fraction(spacing[axis])
        start_real = (matrix[axis][3]+.5)/matrix[axis][axis]-.5
        start = int(round(start_real))
        stop = start+shape[axis]-1
        planes = None
        if abs(start_real-start) <= 1e-6:
            planes = 0
            if ratio.numerator % 2 == 0:
                first = start+(((ratio.denominator-1)//2-start) % ratio.denominator)
                planes = 0 if first > stop else 1+(stop-first)//ratio.denominator
        axes.append({'source_spacing': float(spacing[axis]),
                     'target_spacing': float(TARGET[workflow] if resampled else spacing[axis]),
                     'ratio': f'{ratio.numerator}/{ratio.denominator}', 'tie_planes_rule': planes,
                     'tie_planes_analyse': planes})
    ties = any((axis['tie_planes_rule'] or 0) > 0 for axis in axes)
    return {'grid': 'loaded_input', 'axes': axes, 'rule_ties': ties, 'loaded_input_ambiguous_roi': ambiguous,
            'agreement': ties == ambiguous, 'tie_planes_equal_analyse': True,
            'category': {(True, True): 'ties_with_roi_ambiguity', (False, False): 'no_ties_no_roi_ambiguity',
                         (True, False): 'ties_without_roi_ambiguity', (False, True): 'roi_ambiguity_without_ties'}[
                (ties, ambiguous)]}


E2P_ITEM = {'attempt': 1, 'concurrency': {'workers_at_start': 2, 'workers_max': 3}, 'serial': False,
            'plan_serial': False, 'max_concurrent_workers': 6, 'power_compromised': False,
            'source_header': {'image': {'datatype': 4, 'bitpix': 16, 'scl_slope': None, 'scl_inter': None,
                                        'datatype_name': 'int16', 'integer_type': True},
                              'mask': {'datatype': 2, 'bitpix': 8, 'scl_slope': None, 'scl_inter': None,
                                       'datatype_name': 'uint8', 'integer_type': True}}}


def memo(verified=True, calls=6):
    """The memo record of numerics._gradient_limits of one grid (predict_states.py, decision 7)."""
    return {'memo_calls': calls, 'memo_hits': calls//2, 'memo_entries': calls-calls//2, 'memo_verified': verified}


def nested_entry(flat, engine, collection=None, workflow=None):
    """A planned, completed slot entry in the layout of predict_states.py: the prediction nested, with one grid
    summary per distinct declaration (config_digest), each with its memo record, and, for PyRadiomics, the secondary
    tie-plane check; the item fields of E2-P (attempt, concurrency, serial flag, power, header data types)."""
    items = flat['checkpoints']
    items = [dict(value, checkpoint=name) if isinstance(value, dict) else {'checkpoint': name, 'state': value}
             for name, value in items.items()] if isinstance(items, dict) else items
    grids, checkpoints = [], []
    for item in items:
        declaration = item.get('declaration')
        digest = config_digest(declaration) if isinstance(declaration, dict) else None
        state = item.get('predicted_state', item.get('state'))
        roi = item.get('ambiguous_roi_voxels', item.get('amb_roi'))
        intensity = item.get('ambiguous_intensity_voxels', item.get('amb_int'))
        position = next((grid['grid'] for grid in grids if digest is not None and grid['declaration_sha256'] == digest),
                        None)
        if position is None and digest is not None:
            position = len(grids)
            grids.append({'grid': position, 'declarations': [item['checkpoint']], 'declaration_sha256': digest,
                          'interpolation': declaration.get('interpolation'), 'ambiguous_roi_voxels': roi,
                          'ambiguous_intensity_voxels': intensity,
                          'ambiguous_intensity_on_support_face_or_tie': item.get('amb_int_support_face', 0),
                          'memo': memo()})
        face = None
        if position is not None:
            face = grids[position]['ambiguous_intensity_on_support_face_or_tie']
        checkpoints.append({'checkpoint': MIRP_ADAPTER_NAMES.get(item['checkpoint'], item['checkpoint']),
                            'declaration_key': item['checkpoint'], 'grid': position, 'predicted_state': state,
                            'basis': 'source_only_ambiguity', 'ambiguous_roi_voxels': roi,
                            'ambiguous_intensity_voxels': intensity, 'ambiguous_intensity_support_face_voxels': face,
                            'declaration': deepcopy(declaration) if isinstance(declaration, dict) else None})
    body = {'engine': engine, 'declaration_status': 'derived', 'grids': grids, 'checkpoints': checkpoints,
            'pair_state': flat.get('predicted_pair_state', flat.get('predicted_state')), 'tie_rule': None}
    loaded = next((item for item in items if item['checkpoint'] == 'loaded_input'), None)
    if engine == 'pyradiomics' and loaded is not None and isinstance(loaded.get('declaration'), dict) and collection:
        spacing = SPACING.get(collection, (1.0, 1.0, 1.0))
        body['tie_rule'] = e2p_tie_rule(loaded['declaration'], spacing, workflow,
                                        bool(loaded.get('ambiguous_roi_voxels', loaded.get('amb_roi'))))
    return {'plan_id': flat['plan_id'], 'engine': engine, 'input_id': flat['input_id'], 'workflow': flat['workflow'],
            'planned': True, 'final_state': 'completed', 'reason_code': None, 'predicted_pair_state': body['pair_state'],
            'prediction': body, **deepcopy(E2P_ITEM), 'memo': [deepcopy(grid['memo']) for grid in grids]}


def memo_failure_entry(plan_id, engine, input_id, workflow):
    """A planned slot that E2-P failed because the memo of numerics._gradient_limits was not verified (decision 7)."""
    return {'plan_id': plan_id, 'engine': engine, 'input_id': input_id, 'workflow': workflow, 'planned': True,
            **deepcopy(E2P_ITEM), 'attempt': 2, 'concurrency': {'workers_at_start': 1, 'workers_max': 1}, 'serial': True,
            'power_compromised': True, 'final_state': 'failed', 'reason_code': 'memo_verification_failed',
            'prediction': None, 'memo': [memo(), memo(False, 4)]}


# ---------------------------------------------------------------- the fabricated world

class World:
    def __init__(self, base):
        self.base = Path(base)
        self.repo, self.revpriv = self.base/'repo', self.base/'revpriv'
        self.planned_slots = plans.load_harness(ROOT)['planned_slots']
        coverage = json.loads((ROOT/'protocol'/'prospective_operational'/'coverage_plan.json').read_text(encoding='utf-8'))
        self.workflows = {flow['id']: flow for flow in coverage['workflows']}
        self.predictions, self.expect = [], {}
        self.build()

    # E0b ---------------------------------------------------------------------------------
    def build_e0b(self):
        gate_rows, ledgers = [], {engine: [] for engine in ENGINES}
        self.e0b = {}
        for engine in ENGINES:
            slot = 0
            for collection, sources in (('Task02_Heart', HEART), ('Task06_Lung', LUNG)):
                modality = plans.MODALITY[collection]
                for index, source in enumerate(sources):
                    for workflow in plans.WORKFLOWS[modality]:
                        identity = f'{collection}_{source}'
                        values = crop_values(engine, collection, workflow, index)
                        if engine == 'mirp' and collection == 'Task02_Heart' and workflow == 'identity_mr' and index == 0:
                            values[MIRP_FEATURES[3]] = 0.0
                        meta = meta_of(source, 'crop')
                        kind = self.e0b_kind(engine, collection, source, workflow)
                        declared = declarations(engine, collection, workflow, CROP_SHAPE[collection],
                                                CROP_LOWER[collection])
                        override = None
                        if engine == 'pyradiomics' and collection == 'Task06_Lung' and source == 'lung_037' and \
                                workflow == 'cubic_2_ct':
                            # A grid plane on the support face of the 10-mm crop (M4 undetermined without a split).
                            declared['loaded_input']['index_map'][0][3] = -0.5
                            override = {'loaded_input': {'ambiguous_intensity_voxels': 50}}
                        rows = checkpoints_for(engine, kind, override=override)
                        report = make_report(engine, rows, CROP_SHAPE[collection], declared)
                        record = self.record(engine, slot, identity, collection, modality, workflow, values, meta,
                                             report, self.revpriv/'E0b'/'vectors'/engine)
                        ledgers[engine].append(record)
                        gate_rows.append({'engine': engine, 'slot': slot, 'input_id': identity, 'collection': collection,
                                          'workflow': workflow, 'usable_spread_unit': True, 'protocol_gate_pass': True})
                        self.e0b[(engine, identity, workflow)] = {'values': values, 'meta': meta, 'report': report}
                        slot += 1
        ledger_sha = {engine: write_lines(self.repo/RESULTS/'E0b'/engine/'cases.jsonl', rows)
                      for engine, rows in ledgers.items()}
        gate = {'schema': 'radaccord-revision-e0b-gate-1', 'label': LABEL, 'protocol_gate_pass': len(gate_rows),
                'slots_total': len(gate_rows), 'engines': {engine: {'e0b_cases_sha256': value}
                                                           for engine, value in ledger_sha.items()},
                'slots': gate_rows}
        self.gate_sha = write_json(self.repo/RESULTS/'E0b'/'gate.json', gate, indent=1)
        self.e0b_slots = len(gate_rows)

    @staticmethod
    def e0b_kind(engine, collection, source, workflow):
        if workflow.startswith('identity'):
            return 'S'
        if collection == 'Task02_Heart':
            return 'U' if engine == 'pyradiomics' else 'I'
        if engine == 'mirp':
            return 'S'
        return 'U' if source == 'lung_037' or (source == 'lung_074' and workflow == 'cubic_2_ct') else 'S'

    def record(self, engine, slot, identity, collection, modality, workflow, values, meta, report, vector_dir,
               base=None, preserved=True, ac='online', vectors=True):
        if vectors:
            arms = {'A': pyr_arm(values, 'direct') if engine == 'pyradiomics' else mirp_arm(values, meta, 'direct'),
                    'B': pyr_arm(values, 'audited') if engine == 'pyradiomics' else mirp_arm(values, meta, 'audited')}
            digest = raw_digest(engine, values, meta)
        else:
            # E2d and E2e keep digests only; no value is fabricated for them.
            digest = {'sha256': sha(f'{identity}|{workflow}|{engine}'.encode()), 'count': EXPECTED_COUNT[engine],
                      'nonfinite_count': 0}
        config = config_digest(self.workflows[workflow]['configs'][engine])
        record = dict(base or {'slot': slot, 'mode': 'coverage', 'input_id': identity, 'source_kind': 'image',
                               'modality': modality, 'engine': engine, 'workflow': workflow, 'collection': collection,
                               'repeat': 0, 'order': 'AB', 'config_sha256': config})
        record.update(completed=True, native_values_unchanged=preserved, baseline_values=digest, observed_values=digest,
                      report=report, worker_wall_seconds=4.0+slot, pair_peak_memory_after={'bytes': (200+slot)*2**20},
                      revision_worker_window={key: {'available': True, 'ac_line': ac, 'utc': '2026-12-10T10:00:00+00:00'}
                                              for key in ('power_before', 'power_after')})
        if vectors:
            payload = {'schema': analysis.VECTOR_SCHEMA, 'protocol_id': analysis.PROTOCOL_ID, 'engine': engine,
                       'slot': record['slot'], 'input_id': record['input_id'], 'workflow': workflow,
                       'config_sha256': record['config_sha256'], 'arms': arms}
            data = (json.dumps(payload, separators=(',', ':'), allow_nan=False)+'\n').encode('utf-8')
            name = f"{record['slot']:05d}.json"
            record['native_vectors'] = {'completed': True, 'file': name, 'sha256': write_bytes(Path(vector_dir)/name, data),
                                        'bytes': len(data)}
        return record

    # receipts ----------------------------------------------------------------------------
    def build_receipts(self):
        records = []
        for collection, sources in (('Task02_Heart', HEART), ('Task06_Lung', LUNG)):
            for source in sources:
                records.append({'id': f'{collection}_{source}', 'status': 'prepared_and_verified',
                                'lower_index': CROP_LOWER[collection], 'crop_shape': CROP_SHAPE[collection],
                                'original_shape': FULL_SHAPE[collection]})
        self.crop_receipt_sha = write_json(self.repo/analysis.CROP_RECEIPT,
                                           {'schema_version': 'clinical-crop-receipt-1', 'records': records})
        sources = []
        for context, (lower, shape) in CONTEXT.items():
            for source in LUNG:
                sources.append({'id': f'Task06_Lung_{source}_ctx{context}', 'eligible': True,
                                'verification': {'crop': {'status': 'prepared_and_verified', 'lower_index': lower,
                                                          'crop_shape': shape,
                                                          'original_shape': FULL_SHAPE['Task06_Lung']}}})
        self.context_receipt = {'file': f'{RESULTS}/E2c/prepared_receipt.json',
                                'sha256': write_json(self.repo/RESULTS/'E2c'/'prepared_receipt.json',
                                                     {'arm': 'E2c', 'sources': sources})}

    # plans and runs ---------------------------------------------------------------------
    def plan(self, plan_set, plan_id, engine, collection, kind, units, roi_label=1, context=None, flags=()):
        modality = plans.MODALITY[collection]
        workflows = {'E2a': (plans.WORKFLOWS[modality][0],), 'E2b': ('linear_1p5_mr', 'cubic_2_mr'),
                     'E2c': ('linear_1p5_ct', 'cubic_2_ct'), 'E2c_full': ('linear_1p5_ct', 'cubic_2_ct')}.get(
            plan_set, plans.WORKFLOWS[modality])
        settings = plans.run_settings(plan_set, {'engine': engine, 'kind': kind, 'roi_label': roi_label})
        inputs = [{'id': unit['input_id'], 'kind': 'image', 'collection': collection, 'modality': modality,
                   'image_sha256': sha(unit['input_id'].encode()), 'mask_sha256': sha((unit['input_id']+'m').encode()),
                   'selection_rank': unit['selection_rank']} for unit in units]
        flows = [{'id': flow, 'modalities': [modality], 'configs': {engine: self.workflows[flow]['configs'][engine]}}
                 for flow in workflows]
        plan = {'schema_version': 'operational-benchmark-1', 'mode': 'coverage', 'repeats': 1,
                'warmup_pairs_per_worker': 0, 'native_threads': 1,
                'timeout_seconds_per_pair': settings['timeout_seconds_per_pair'], 'inputs': inputs, 'workflows': flows,
                'revision': {'protocol_id': analysis.PROTOCOL_ID, 'label': LABEL, 'plan_set': plan_set,
                             'plan_id': plan_id, 'engine': engine, 'collection': collection, 'kind': kind,
                             'roi_label': roi_label, 'context_mm': context, 'run_settings': settings,
                             'units': units, 'flags': list(flags),
                             'status_label': plans.DEVELOPMENT_EXPOSED if plan_set == 'E2e_hippocampus' else None}}
        return plan, settings

    def write_set(self, plan_set, specs, prepared=None):
        """specs: [{'plan_id', 'engine', 'collection', 'kind', 'units', 'excluded', 'outcomes', 'roi_label',
        'context', 'flags', 'summary', 'label_used'}]"""
        arm = plans.ARM_FOLDER[plan_set]
        public = self.repo/RESULTS/arm/'plans'
        not_planned, entries = [], []
        for spec in specs:
            for item in spec.get('excluded', []):
                not_planned.append({'plan_set': plan_set, 'plan_id': spec['plan_id'], 'engine': spec['engine'],
                                    'roi_label': spec.get('roi_label', 1), 'flags': [], **item})
        status = plans.DEVELOPMENT_EXPOSED if plan_set == 'E2e_hippocampus' else None
        record = {'schema': plans.SCHEMA_NOT_PLANNED, 'protocol_id': analysis.PROTOCOL_ID, 'label': LABEL,
                  'plan_set': plan_set, 'status_label': status, 'slots': not_planned,
                  'sources': {'Task02_Heart': {'listed': 2, 'source_eligible': 1, 'source_ineligible': 1,
                                               'input_ready': 1, 'preparation_failed': 0}} if plan_set == 'E2d' else None}
        for item in not_planned:
            # predict_states.py carries every not-planned slot over with its final state and no prediction.
            if (item['plan_id'], item['input_id'], item['workflow']) != ('E2d_heart_pyradiomics', 'Task02_Heart_la_010',
                                                                         'identity_mr'):
                self.predictions.append({'plan_set': plan_set, 'plan_id': item['plan_id'], 'engine': item['engine'],
                                         'input_id': item['input_id'], 'workflow': item['workflow'],
                                         'roi_label': item['roi_label'], 'planned': False,
                                         'final_state': item['final_state'], 'reason_code': item['reason_code'],
                                         'prediction': None, 'carried_over': {'final_state': item['final_state']}})
        not_planned_rel = f'{RESULTS}/{arm}/plans/{plan_set}_not_planned.json'
        not_planned_sha = write_json(self.repo/not_planned_rel, record)
        totals = {'intention_to_evaluate_pairs': 0, 'planned_pairs': 0, 'not_planned_pairs': len(not_planned)}
        for order, spec in enumerate(specs, start=1):
            plan_id, engine = spec['plan_id'], spec['engine']
            excluded = [item for item in not_planned if item['plan_id'] == plan_id]
            entry = {'plan_id': plan_id, 'order': order, 'engine': engine, 'collection': spec['collection'],
                     'kind': spec['kind'], 'roi_label': spec.get('roi_label', 1), 'context_mm': spec.get('context'),
                     'not_planned_pairs': len(excluded),
                     'outputs': {'public': f'{RESULTS}/{arm}/{plan_id}', 'private_logs': f'REVPRIV/{plan_set}/logs_private/{plan_id}',
                                 'native_vectors': None}}
            if not spec['units']:
                settings = plans.run_settings(plan_set, {'engine': engine, 'kind': spec['kind'],
                                                         'roi_label': spec.get('roi_label', 1)})
                entry.update(created=False, run_settings=settings, planned_pairs=0,
                             intention_to_evaluate_pairs=len(excluded))
                entries.append(entry)
                totals['intention_to_evaluate_pairs'] += len(excluded)
                continue
            plan, settings = self.plan(plan_set, plan_id, engine, spec['collection'], spec['kind'], spec['units'],
                                       spec.get('roi_label', 1), spec.get('context'), spec.get('flags', ()))
            plan_rel = f'{RESULTS}/{arm}/plans/{plan_id}_plan.json'
            freeze_rel = f'{RESULTS}/{arm}/plans/{plan_id}_freeze.json'
            plan_sha = write_json(self.repo/plan_rel, plan)
            files = {**{f'radaccord/{name}.py': value for name, value in SOURCES[engine].items()
                        if not name.endswith('_contracts')},
                     **{f'software/{name}.py': value for name, value in SOURCES[engine].items()
                        if name.endswith('_contracts')}}
            freeze_sha = write_json(self.repo/freeze_rel, {'schema_version': 'operational-benchmark-1', 'files': files,
                                                           'environments': {engine: {'packages': {engine: VERSION[engine]}}},
                                                           'plan_sha256': plan_sha})
            planned = self.planned_slots(plan, engine)
            vectors_rel = f'REVPRIV/{plan_set}/vectors/{plan_id}' if settings['retain_native_vectors'] else None
            entry.update(created=True, run_settings=settings, plan=plan_rel, plan_sha256=plan_sha, freeze=freeze_rel,
                         freeze_sha256=freeze_sha, planned_slots=len(planned), planned_pairs=len(planned),
                         intention_to_evaluate_pairs=len(planned)+len(excluded))
            entry['outputs']['native_vectors'] = vectors_rel
            entries.append(entry)
            totals['intention_to_evaluate_pairs'] += len(planned)+len(excluded)
            totals['planned_pairs'] += len(planned)
            if spec.get('run', True):
                self.write_run(plan_set, arm, plan_id, engine, plan, planned, settings, spec, plan_sha, freeze_sha,
                               vectors_rel)
        index = {'schema': plans.SCHEMA_INDEX, 'protocol_id': analysis.PROTOCOL_ID, 'label': LABEL, 'status_label': status,
                 'experiment': 'E2', 'plan_set': plan_set, 'protocol_section': plans.SECTION[plan_set],
                 'created_utc': '2026-12-09T00:00:00+00:00',
                 'generator': {'file': analysis.PLANS_FILE, 'sha256': analysis.sha256_file(ROOT/analysis.PLANS_FILE)},
                 'harness': {'file': plans.HARNESS, 'sha256': HARNESS_SHA},
                 'not_planned_record': {'file': not_planned_rel, 'sha256': not_planned_sha},
                 'denominators': totals, 'prepared': prepared, 'plans': entries}
        write_json(public/f'{plan_set}_plan_index.json', index)

    def write_run(self, plan_set, arm, plan_id, engine, plan, planned, settings, spec, plan_sha, freeze_sha, vectors_rel):
        folder = self.repo/RESULTS/arm/plan_id
        vector_dir = None if vectors_rel is None else self.revpriv/vectors_rel[len('REVPRIV/'):]
        label = spec.get('label_used', settings['roi_label'])
        write_json(folder/'planned_slots.json', planned)
        write_json(folder/'run_metadata.json', {
            'schema_version': 'operational-benchmark-1', 'mode': 'coverage', 'engine': engine, 'planned': len(planned),
            'started_utc': '2026-12-10T09:00:00+00:00', 'plan_sha256': plan_sha, 'freeze_sha256': freeze_sha,
            'revision': {'protocol_id': analysis.PROTOCOL_ID, 'label': LABEL, 'harness_sha256': HARNESS_SHA,
                         'revision_freeze_sha256': analysis.FREEZE_SHA256,
                         'timeout_seconds_per_pair': settings['timeout_seconds_per_pair'],
                         'native_vectors_retained': settings['retain_native_vectors'],
                         'options': {'label': label, 'memory_cap_mib': None if settings['memory_cap_mib'] is None
                                     else float(settings['memory_cap_mib']), 'e4_session': False,
                                     'perturbation': None, 'partner_map_sha256': None}}})
        starts, cases = [], []
        for slot in planned:
            outcome = spec['outcomes'][(slot['input_id'], slot['workflow'])]
            if outcome['kind'] == 'unstarted':
                continue
            starts.append({**slot, 'attempt_started_utc': f"2026-12-10T10:{slot['slot']:02d}:00+00:00"})
            if outcome['kind'] == 'started_without_record':
                continue
            if outcome['kind'] in ('timeout', 'memory_cap'):
                record = {**slot, 'completed': False,
                          'reason_code': 'worker_timeout' if outcome['kind'] == 'timeout' else 'memory_cap',
                          'worker_wall_seconds': 1800.0 if outcome['kind'] == 'timeout' else 50.0,
                          'revision_worker_window': {key: {'available': True, 'ac_line': 'online'}
                                                     for key in ('power_before', 'power_after')}}
                if outcome['kind'] == 'memory_cap':
                    record['revision_memory_watchdog'] = {'cap_mib': 12288.0, 'peak_working_set_bytes': 13000*2**20,
                                                          'cap_exceeded': True, 'terminated': True}
            else:
                record = self.record(engine, slot['slot'], slot['input_id'], slot['collection'], slot['modality'],
                                     slot['workflow'], outcome['values'], outcome.get('meta', {}), outcome['report'],
                                     vector_dir, base=slot, ac=outcome.get('ac', 'online'), vectors=vector_dir is not None)
                if settings['memory_cap_mib'] is not None:
                    record['revision_memory_watchdog'] = {'cap_mib': 12288.0, 'peak_working_set_bytes': 900*2**20,
                                                          'cap_exceeded': False, 'terminated': False}
            if settings['roi_label'] != 1:
                record['revision_label'] = settings['roi_label']
            cases.append(record)
            if outcome['kind'] == 'completed' and 'prediction' in outcome:
                self.predictions.append(dict(outcome['prediction'], slot=slot['slot'], plan_set=plan_set,
                                             roi_label=settings['roi_label']))
        for slot in planned:
            outcome = spec['outcomes'][(slot['input_id'], slot['workflow'])]
            if outcome['kind'] != 'completed' and 'prediction' in outcome:
                self.predictions.append(dict(outcome['prediction'], slot=slot['slot'], plan_set=plan_set,
                                             roi_label=settings['roi_label']))
        write_lines(folder/'attempt_starts.jsonl', starts)
        cases_sha = write_lines(folder/'cases.jsonl', cases)
        if spec.get('summary', True):
            write_json(folder/'summary.json', {'schema_version': 'operational-benchmark-1', 'records_sha256': cases_sha,
                                               'revision': {'label': LABEL}})

    def unit(self, collection, source, rank, extent, context, input_id, labels=None):
        record = {'input_id': input_id, 'source_id': f'{collection}_{source}', 'collection': collection,
                  'selection_rank': rank, 'source_basename': f'{source}.nii.gz', 'extent': extent,
                  'context_mm': context, 'source_image_sha256': sha(source.encode()),
                  'source_mask_sha256': sha((source+'m').encode())}
        if labels is not None:
            record['labels'] = labels
        if source == 'la_026':
            record['released_image_shared_with'] = ['Task02_Heart_la_005']
        return record

    def completed(self, engine, collection, source, workflow, kind, values, meta, size, lower, plan_id, input_id,
                  override=None, pair=None, changes=None, ac='online', predict=True, report=None):
        declared = declarations(engine, collection, workflow, size, lower)
        report = report or make_report(engine, checkpoints_for(engine, kind, override=override), size, declared)
        outcome = {'kind': 'completed', 'values': values, 'meta': meta, 'report': report, 'ac': ac}
        if predict:
            outcome['prediction'] = nested_entry(predicted_from(report, engine, plan_id, input_id, workflow, pair,
                                                                changes), engine, collection, workflow)
        return outcome

    def simple(self, kind, engine, plan_id, input_id, workflow, predict=True, not_predicted=False):
        outcome = {'kind': kind}
        if not_predicted:
            # A planned slot that E2-P did not complete: covered without prediction.
            outcome['prediction'] = {'plan_id': plan_id, 'engine': engine, 'input_id': input_id, 'workflow': workflow,
                                     'planned': True, 'final_state': 'not_attempted',
                                     'reason_code': 'predicted_to_exceed_host_memory', 'prediction': None}
        elif predict:
            names = (('loaded_input', 'shape_dispatch', 'feature_input:original') if engine == 'pyradiomics'
                     else ('original_feature_input', 'original_image_export'))
            outcome['prediction'] = nested_entry({'plan_id': plan_id, 'input_id': input_id, 'workflow': workflow,
                                                  'predicted_state': 'S',
                                                  'checkpoints': {name: {'state': 'satisfied', 'amb_roi': 0, 'amb_int': 0}
                                                                  for name in names}}, engine)
        return outcome

    # the sets ---------------------------------------------------------------------------
    def build(self):
        self.build_e0b()
        self.build_receipts()
        self.build_e2a()
        self.build_e2b()
        self.build_e2c()
        self.build_e2d()
        self.build_e2e()
        self.build_predictions()
        self.write_launchers()

    def write_launchers(self):
        """Run metadata and run records of run_e2.py (first attempt) for every set with a plan index but E2a, whose
        interrupted run the operator confirms with --interrupted-run; each records the SHA-256 of predictions.json."""
        self.predictions_sha = analysis.sha256_file(self.repo/analysis.PREDICTIONS_FILE)
        for plan_set in ('E2b', 'E2c', 'E2c_full', 'E2d', 'E2e_hippocampus'):
            self.write_launcher(plan_set)

    def write_launcher(self, plan_set, attempt='first', metadata=True, record=True, **fields):
        arm = plans.ARM_FOLDER[plan_set]
        folder = self.repo/RESULTS/arm/(f'{plan_set}_run' if attempt == 'first' else f'{plan_set}_{attempt}/run')
        common = {'protocol_id': analysis.PROTOCOL_ID, 'plan_set': plan_set, 'attempt': attempt, 'label': LABEL,
                  'experiment': 'E2'}
        if metadata:
            write_json(folder/'run_metadata.json', {'schema': analysis.LAUNCHER_METADATA, **common,
                                                    'recorded_before_first_worker_utc': '2026-12-10T08:59:00+00:00',
                                                    'predictions': {'file': analysis.PREDICTIONS_FILE,
                                                                    'sha256': self.predictions_sha}})
        if record:
            write_json(folder/'run_record.json', {'schema': analysis.LAUNCHER_RUN_RECORD, **common,
                                                  'started_utc': '2026-12-10T09:00:00+00:00',
                                                  'finished_utc': '2026-12-10T12:00:00+00:00', 'interrupted': None,
                                                  'exit': 'completed', 'predictions_sha256': self.predictions_sha,
                                                  **fields})

    def build_e2a(self):
        specs = []
        la014 = next(flag for flag in plans.FLAGS if flag['input_id'] == 'Task02_Heart_la_014_full')
        for collection, sources in (('Task02_Heart', HEART), ('Task06_Lung', LUNG)):
            modality = plans.MODALITY[collection]
            workflow = plans.WORKFLOWS[modality][0]
            name = plans.COLLECTION_NAME[collection]
            for engine in ENGINES:
                plan_id = f'E2a_{name}_{engine}'
                units, excluded, outcomes = [], [], {}
                for index, source in enumerate(sources):
                    input_id = f'{collection}_{source}_full'
                    crop = self.e0b[(engine, f'{collection}_{source}', workflow)]
                    if engine == 'mirp' and source == 'lung_074':
                        excluded.append({'workflow': workflow, 'input_id': input_id, 'source_id': f'{collection}_{source}',
                                         'collection': collection, 'selection_rank': index+1,
                                         'source_basename': f'{source}.nii.gz', 'extent': 'full_volume',
                                         'context_mm': None, 'final_state': 'not_attempted',
                                         'reason': plans.MEMORY_REASON, 'rule': 'memory_rule_appendix_B4',
                                         'reason_code': None, 'source_eligible': True, 'source_mvox': 96.731,
                                         'predicted_peak_mib': 16821.6, 'slope_mib_per_mvox': 173.901, 'cap_mib': 12288,
                                         'header_dimensions': [512, 512, 369]})
                        continue
                    units.append(self.unit(collection, source, index+1, 'full_volume', None, input_id))
                    values = dict(crop['values'])
                    meta = meta_of(source, 'full')
                    kind_name = 'completed'
                    ac = 'online'
                    if engine == 'pyradiomics' and source == 'la_007':
                        values[PYR_NAMES[5]] = math.nan
                    if engine == 'mirp' and source == 'la_014':
                        values[MIRP_FEATURES[3]] = -0.0
                    if engine == 'pyradiomics' and source == 'la_029':
                        ac = 'offline'
                    if engine == 'mirp' and source == 'la_029':
                        kind_name = 'timeout'
                    if engine == 'pyradiomics' and collection == 'Task06_Lung' and source != 'lung_037':
                        kind_name = 'started_without_record' if source == 'lung_029' else 'unstarted'
                    if kind_name == 'completed':
                        outcomes[(input_id, workflow)] = self.completed(engine, collection, source, workflow, 'S', values,
                                                                        meta, FULL_SHAPE[collection], [0, 0, 0], plan_id,
                                                                        input_id, ac=ac)
                        if engine == 'mirp' and source == 'lung_037':
                            # A completed E2-P entry with a grid whose memo is not verified: no valid prediction.
                            entry = outcomes[(input_id, workflow)]['prediction']
                            entry['prediction']['grids'][0]['memo']['memo_verified'] = False
                            entry['memo'][0]['memo_verified'] = False
                        if engine == 'mirp' and source == 'lung_029':
                            outcomes[(input_id, workflow)]['prediction'] = memo_failure_entry(plan_id, engine, input_id,
                                                                                              workflow)
                    else:
                        outcomes[(input_id, workflow)] = self.simple(kind_name, engine, plan_id, input_id, workflow,
                                                                     not_predicted=kind_name == 'timeout')
                flags = [{'input_id': la014['input_id'], 'workflows': None, 'flag': la014['flag']}] \
                    if engine == 'pyradiomics' and collection == 'Task02_Heart' else []
                if engine == 'mirp' and collection == 'Task02_Heart':
                    # The la_026 kind of Section 3 item 2 (MIRP identity), placed on a world source.
                    flags = [{'input_id': 'Task02_Heart_la_007_full', 'workflows': ['identity_mr'],
                              'flag': plans.LA026_EXPOSURE.format(probe='MIRP identity')}]
                specs.append({'plan_id': plan_id, 'engine': engine, 'collection': collection, 'kind': 'full_volume',
                              'units': units, 'excluded': excluded, 'outcomes': outcomes, 'flags': flags,
                              'summary': not (engine == 'pyradiomics' and collection == 'Task06_Lung')})
        self.write_set('E2a', specs)

    def build_e2b(self):
        specs = []
        for engine in ENGINES:
            plan_id = f'E2b_{engine}'
            units, outcomes = [], {}
            for index, source in enumerate(HEART):
                input_id = f'Task02_Heart_{source}_full'
                units.append(self.unit('Task02_Heart', source, index+1, 'full_volume', None, input_id))
                for workflow in ('linear_1p5_mr', 'cubic_2_mr'):
                    crop = self.e0b[(engine, f'Task02_Heart_{source}', workflow)]
                    if engine == 'mirp' and source == 'la_029' and workflow == 'cubic_2_mr':
                        outcomes[(input_id, workflow)] = self.simple('memory_cap', engine, plan_id, input_id, workflow)
                        continue
                    kind = 'U' if engine == 'pyradiomics' else 'I'
                    outcomes[(input_id, workflow)] = self.completed(
                        engine, 'Task02_Heart', source, workflow, kind, shifted(crop['values'], engine, 1.0),
                        meta_of(source, 'full'), FULL_SHAPE['Task02_Heart'], [0, 0, 0], plan_id, input_id)
            # A slot flag on one workflow only (the la_026 kind of Section 3 item 2, placed on a world source).
            flags = [{'input_id': 'Task02_Heart_la_029_full', 'workflows': ['cubic_2_mr'],
                      'flag': plans.LA026_EXPOSURE.format(probe='PyRadiomics cubic 2 mm')}] if engine == 'pyradiomics' else []
            specs.append({'plan_id': plan_id, 'engine': engine, 'collection': 'Task02_Heart', 'kind': 'full_volume',
                          'units': units, 'outcomes': outcomes, 'flags': flags})
        self.write_set('E2b', specs)

    def build_e2c(self):
        specs = []
        for context, (lower, shape) in CONTEXT.items():
            factor = {30: 0.5, 60: 0.8}[context]
            for engine in ENGINES:
                plan_id = f'E2c_ctx{context}_{engine}'
                units, outcomes = [], {}
                for index, source in enumerate(LUNG):
                    input_id = f'Task06_Lung_{source}_ctx{context}'
                    units.append(self.unit('Task06_Lung', source, index+1, 'context_crop', context, input_id))
                    for workflow in ('linear_1p5_ct', 'cubic_2_ct'):
                        crop = self.e0b[(engine, f'Task06_Lung_{source}', workflow)]
                        kind = self.e0b_kind(engine, 'Task06_Lung', source, workflow)
                        declared = declarations(engine, 'Task06_Lung', workflow, shape, lower)
                        override, changes = None, None
                        if engine == 'pyradiomics' and context == 60 and source == 'lung_029' and workflow == 'cubic_2_ct':
                            declared['loaded_input']['index_map'][0][3] = -0.5
                            kind = 'I'
                            override = {'loaded_input': {'ambiguous_intensity_voxels': 9},
                                        'shape_dispatch': {'ambiguous_intensity_voxels': 9}}
                            changes = {'loaded_input': {'ambiguous_intensity_voxels': 7, 'amb_int_support_face': 7},
                                       'shape_dispatch': {'ambiguous_intensity_voxels': 7}}
                        report = make_report(engine, checkpoints_for(engine, kind, override=override), shape, declared)
                        outcomes[(input_id, workflow)] = self.completed(
                            engine, 'Task06_Lung', source, workflow, kind, shifted(crop['values'], engine, factor),
                            meta_of(source, f'ctx{context}'), shape, lower, plan_id, input_id, changes=changes,
                            report=report)
                specs.append({'plan_id': plan_id, 'engine': engine, 'collection': 'Task06_Lung', 'kind': 'context_crop',
                              'units': units, 'outcomes': outcomes, 'context': context})
        self.write_set('E2c', specs, prepared={'receipt': self.context_receipt['file'],
                                               'receipt_sha256': self.context_receipt['sha256']})
        specs = []
        for engine in ENGINES:
            plan_id = f'E2c_full_{engine}'
            units, excluded, outcomes = [], [], {}
            for index, source in enumerate(LUNG):
                input_id = f'Task06_Lung_{source}_full'
                if engine == 'mirp' and source == 'lung_074':
                    for workflow in ('linear_1p5_ct', 'cubic_2_ct'):
                        excluded.append({'workflow': workflow, 'input_id': input_id, 'source_id': f'Task06_Lung_{source}',
                                         'collection': 'Task06_Lung', 'selection_rank': index+1,
                                         'source_basename': f'{source}.nii.gz', 'extent': 'full_volume',
                                         'context_mm': None, 'final_state': 'not_attempted',
                                         'reason': plans.MEMORY_REASON, 'rule': 'memory_rule_appendix_B4',
                                         'reason_code': None, 'source_eligible': True})
                    continue
                units.append(self.unit('Task06_Lung', source, index+1, 'full_volume', None, input_id))
                for workflow in ('linear_1p5_ct', 'cubic_2_ct'):
                    crop = self.e0b[(engine, f'Task06_Lung_{source}', workflow)]
                    kind = self.e0b_kind(engine, 'Task06_Lung', source, workflow)
                    outcomes[(input_id, workflow)] = self.completed(
                        engine, 'Task06_Lung', source, workflow, kind, shifted(crop['values'], engine, 1.0),
                        meta_of(source, 'full'), FULL_SHAPE['Task06_Lung'], [0, 0, 0], plan_id, input_id)
            specs.append({'plan_id': plan_id, 'engine': engine, 'collection': 'Task06_Lung', 'kind': 'full_volume',
                          'units': units, 'excluded': excluded, 'outcomes': outcomes})
        self.write_set('E2c_full', specs)

    def build_e2d(self):
        specs = []
        heart_flag = next(flag for flag in plans.FLAGS if flag['input_id'] == 'Task02_Heart_la_005')
        for collection, eligible, other, other_state in (('Task02_Heart', 'la_005', 'la_010', 'not_attempted'),
                                                         ('Task06_Lung', 'lung_016', 'lung_055', 'not_constructible')):
            modality = plans.MODALITY[collection]
            name = plans.COLLECTION_NAME[collection]
            for engine in ENGINES:
                plan_id = f'E2d_{name}_{engine}'
                input_id = f'{collection}_{eligible}'
                units = [self.unit(collection, eligible, 13, 'crop', 10, input_id)]
                excluded, outcomes = [], {}
                for workflow in plans.WORKFLOWS[modality]:
                    excluded.append({'workflow': workflow, 'input_id': f'{collection}_{other}',
                                     'source_id': f'{collection}_{other}', 'collection': collection, 'selection_rank': 14,
                                     'source_basename': f'{other}.nii.gz', 'extent': 'crop', 'context_mm': 10,
                                     'final_state': other_state,
                                     'reason': 'not_attempted: ineligible (source_excluded)' if other_state == 'not_attempted'
                                     else 'not_constructible: preparation failed (preparation_or_verification_failed)',
                                     'rule': 'source_eligibility' if other_state == 'not_attempted' else 'preparation_failure',
                                     'reason_code': 'source_excluded' if other_state == 'not_attempted'
                                     else 'preparation_or_verification_failed',
                                     'source_eligible': other_state != 'not_attempted',
                                     'detailed_reason_codes': ['mask:foreground_fewer_than_8_voxels']
                                     if other_state == 'not_attempted' else []})
                    kind, override, pair, changes = 'S', None, None, None
                    if collection == 'Task02_Heart' and engine == 'mirp' and workflow == 'linear_1p5_mr':
                        kind = 'I'
                        changes = {key: {'predicted_state': 'satisfied', 'ambiguous_intensity_voxels': 0}
                                   for key in ('original_feature_input', 'original_image_export')}
                    if collection == 'Task02_Heart' and engine == 'pyradiomics' and workflow == 'identity_mr':
                        kind = 'I'
                        override = {'loaded_input': {'ambiguous_roi_voxels': 4,
                                                     'checks': {'candidate_shape': True, 'position': True,
                                                                'intensity': None, 'roi': None}}}
                        changes = {key: {'predicted_state': 'satisfied', 'ambiguous_intensity_voxels': 0,
                                         'ambiguous_roi_voxels': 0}
                                   for key in ('loaded_input', 'shape_dispatch', 'feature_input:original')}
                    if collection == 'Task06_Lung' and engine == 'pyradiomics':
                        kind = {'identity_ct': 'S', 'linear_1p5_ct': 'U', 'cubic_2_ct': 'V'}[workflow]
                        if workflow == 'identity_ct':
                            override = {'feature_input:original': {'coverage': {'status': 'violated'},
                                                                   'feature_reuse': {'decision': 'blocked'}}}
                        if workflow == 'cubic_2_ct':
                            changes = {'loaded_input': {'predicted_state': 'indeterminate', 'ambiguous_intensity_voxels': 3},
                                       'shape_dispatch': {'predicted_state': 'indeterminate',
                                                          'ambiguous_intensity_voxels': 3}}
                    outcome = self.completed(engine, collection, eligible, workflow, kind, {}, {}, CROP_SHAPE[collection],
                                             CROP_LOWER[collection], plan_id, input_id, override=override, pair=pair,
                                             changes=changes)
                    if collection == 'Task06_Lung' and engine == 'mirp' and workflow == 'identity_ct':
                        outcome.pop('prediction')
                    if collection == 'Task06_Lung' and engine == 'mirp' and workflow == 'linear_1p5_ct':
                        self.predictions.append(deepcopy(outcome['prediction']))
                    if collection == 'Task06_Lung' and engine == 'mirp' and workflow == 'cubic_2_ct':
                        outcome['prediction']['prediction']['pair_state'] = 'V'
                        outcome['prediction']['predicted_pair_state'] = 'V'
                    outcomes[(input_id, workflow)] = outcome
                flags = [{'input_id': input_id, 'workflows': None, 'flag': heart_flag['flag']}] \
                    if collection == 'Task02_Heart' else []
                specs.append({'plan_id': plan_id, 'engine': engine, 'collection': collection, 'kind': 'crop',
                              'units': units, 'excluded': excluded, 'outcomes': outcomes, 'context': 10, 'flags': flags,
                              'vectorless': True})
        self.predictions.append({'plan_id': 'E2d_heart_pyradiomics', 'engine': 'pyradiomics',
                                 'input_id': 'Task02_Heart_la_010', 'workflow': 'identity_mr', 'predicted_state': 'S',
                                 'checkpoints': {'loaded_input': 'S'}})
        self.predictions.append({'plan_id': 'E2d_heart_pyradiomics', 'engine': 'pyradiomics',
                                 'input_id': 'Task02_Heart_la_999', 'workflow': 'identity_mr', 'predicted_state': 'S',
                                 'checkpoints': {'loaded_input': 'S'}})
        self.write_set('E2d', specs)

    def build_e2e(self):
        specs = []
        sources = (('hippocampus_320', 1), ('hippocampus_026', 2))
        labels = {'hippocampus_320': {'1': {'eligible': True, 'voxels': 400, 'bbox_extent': [8, 9, 10], 'reason_code': None},
                                      '2': {'eligible': True, 'voxels': 380, 'bbox_extent': [7, 9, 9], 'reason_code': None}},
                  'hippocampus_026': {'1': {'eligible': True, 'voxels': 410, 'bbox_extent': [8, 8, 11], 'reason_code': None},
                                      '2': {'eligible': False, 'voxels': 5, 'bbox_extent': [1, 2, 3],
                                            'reason_code': 'mask:foreground_fewer_than_8_voxels'}}}
        shape = [35, 50, 35]
        for label in (1, 2):
            for engine in ENGINES:
                plan_id = f'E2e_hippocampus_label{label}_{engine}'
                units, excluded, outcomes = [], [], {}
                for source, rank in sources:
                    input_id = f'Task04_Hippocampus_{source}'
                    if not labels[source][str(label)]['eligible']:
                        for workflow in plans.WORKFLOWS['mr']:
                            excluded.append({'workflow': workflow, 'input_id': input_id,
                                             'source_id': f'Task04_Hippocampus_{source}',
                                             'collection': 'Task04_Hippocampus', 'selection_rank': rank,
                                             'source_basename': f'{source}.nii.gz', 'extent': 'full_released_volume',
                                             'context_mm': None, 'final_state': 'not_attempted',
                                             'reason': 'not_attempted: label ineligible (mask:foreground_fewer_than_8_voxels)',
                                             'rule': 'label_eligibility',
                                             'reason_code': 'mask:foreground_fewer_than_8_voxels', 'source_eligible': True,
                                             'detailed_reason_codes': ['mask:foreground_fewer_than_8_voxels']})
                        continue
                    units.append(self.unit('Task04_Hippocampus', source, rank, 'full_released_volume', None, input_id,
                                           labels=labels[source]))
                    for workflow in plans.WORKFLOWS['mr']:
                        kind = 'S' if workflow == 'identity_mr' else ('U' if engine == 'pyradiomics' and
                                                                      workflow == 'cubic_2_mr' else 'S')
                        report = make_report(engine, checkpoints_for(engine, kind), shape,
                                             hippocampus_declarations(engine, workflow, shape))
                        outcome = {'kind': 'completed', 'values': {}, 'meta': {}, 'report': report}
                        prediction = nested_entry(predicted_from(report, engine, plan_id, input_id, workflow), engine,
                                                  'Task04_Hippocampus', workflow)
                        if label == 1 and engine == 'mirp' and workflow == 'identity_mr' and source == 'hippocampus_320':
                            prediction['prediction']['checkpoints'][0]['predicted_state'] = 'indeterminate'
                        outcome['prediction'] = prediction
                        outcomes[(input_id, workflow)] = outcome
                specs.append({'plan_id': plan_id, 'engine': engine, 'collection': 'Task04_Hippocampus',
                              'kind': 'full_released_volume', 'units': units, 'excluded': excluded,
                              'outcomes': outcomes, 'roi_label': label})
        self.write_set('E2e_hippocampus', specs)

    def build_predictions(self):
        """The layout of predict_states.py: predicted slots under "plans" by plan id, the planned slots that E2-P did
        not complete under "unpredicted_slots", the carried-over slots under "not_planned_slots"."""
        layout = {'plans': {}, 'unpredicted_slots': [], 'not_planned_slots': []}
        for entry in self.predictions:
            if entry.get('planned') is False:
                layout['not_planned_slots'].append(entry)
            elif 'prediction' in entry and entry['prediction'] is None:
                layout['unpredicted_slots'].append(entry)
            else:
                plan = layout['plans'].setdefault(entry['plan_id'], {'plan_id': entry['plan_id'], 'slots': []})
                plan['slots'].append(entry)
        write_json(self.repo/analysis.PREDICTIONS_FILE, {'schema': 'radaccord-revision-e2p-predictions-1',
                                                         'protocol_id': analysis.PROTOCOL_ID, 'label': LABEL,
                                                         'plan_set_records': {},
                                                         'attempts': [{'attempt': 1, 'items': len(self.predictions)},
                                                                      {'attempt': 2, 'items': 1}], **layout})

    def inputs(self, interrupted=('E2a_lung_pyradiomics',), expected=None, not_executed=None, now=None, cutoff=None,
               bound=True):
        """load_inputs on the world, with the parts that study_inputs adds from git: the commit check of the
        predictions file (committed before the first worker) and the readings binding (passed when bound)."""
        expected = dict({'e0b_gate_sha256': self.gate_sha, 'e0b_slots': self.e0b_slots,
                         'crop_receipt_sha256': self.crop_receipt_sha, 'expected_totals': {}}, **(expected or {}))
        values = analysis.load_inputs(self.repo, self.revpriv, interrupted, expected,
                                      {'E2e_prostate': 'preparation_stopped'} if not_executed is None else not_executed,
                                      now=now, cutoff=cutoff)
        values['planned_slots'] = self.planned_slots
        if values['predictions'] is not None:
            values['predictions']['commit_check'] = analysis.commit_check(
                [{'commit': 'c'*40, 'committed_utc': '2026-12-09T12:00:00+00:00', 'sha256': values['predictions']['sha256']}],
                True, values['predictions']['sha256'], values['first_worker_utc'])
        values['readings_binding'] = {'readings_sha256': analysis.readings_sha256(), 'first_worker_utc':
                                      values['first_worker_utc'], 'entry': 'D99', 'entry_sha256': 'e'*64,
                                      'problems': [] if bound else ['fabricated: not bound'], 'passed': bound}
        values['freeze_state'] = {'available': False, 'reason': 'not read in the self-test'}
        return values


def hippocampus_declarations(engine, workflow, shape):
    """1-mm Hippocampus spacing: PyRadiomics 2 mm puts every sample on a tie plane."""
    if engine == 'mirp':
        grid = {'index_map': np.eye(4).tolist(), 'candidate_shape': shape, 'boundary': 'nearest', 'index_boundary_atol': 1e-9}
        return {'original_feature_input': grid, 'original_image_export': deepcopy(grid)}
    if workflow == 'identity_mr':
        grid = {'index_map': np.eye(4).tolist(), 'candidate_shape': shape, 'boundary': 'sitk', 'index_boundary_atol': 1e-9}
    else:
        target = TARGET[workflow]
        index_map = np.diag([target, target, target, 1.])
        index_map[:3, 3] = .5*(target-1.)/1.+2./(1./target)
        grid = {'index_map': index_map.tolist(), 'candidate_shape': [int(math.ceil(value/target))-2 for value in shape],
                'boundary': 'sitk', 'index_boundary_atol': 1e-9}
    return {'loaded_input': grid, 'shape_dispatch': deepcopy(grid), 'feature_input:original': deepcopy(grid)}


# ---------------------------------------------------------------- 1. units

def part_units(scratch):
    print('--- 1. units', flush=True)
    canonical = analysis.canonical
    check(canonical(0.0) != canonical(-0.0), 'bitwise: -0.0 differs from 0.0')
    check(canonical({'nonfinite': 'nan'}) == canonical(float('nan')), 'bitwise: NaN positions compare equal')
    check(canonical(1) != canonical(1.0), 'bitwise: an integer differs from the float of the same value')
    check(canonical({'ndarray': '<f8', 'shape': [], 'values': 2.5}) != canonical({'ndarray': '<f4', 'shape': [],
                                                                                    'values': 2.5}),
          'bitwise: 0-d arrays of another dtype differ')
    check(canonical(0.1+0.2) != canonical(0.3), 'bitwise: one ulp is a difference')
    check(analysis.difference_kind(0.0, -0.0) == 'signed_zero' and analysis.difference_kind(1.0, {'nonfinite': 'nan'})
          == 'nan_position' and analysis.difference_kind(1, 1.0) == 'type' and analysis.difference_kind(1.0, 2.0) == 'value',
          'difference kinds: signed zero, NaN position, type, value')
    check(analysis.difference_kind({'ndarray': '<f8', 'shape': [], 'values': 1.0}, 1.0) == 'type' and
          analysis.difference_kind({'ndarray': '<f8', 'shape': [], 'values': 1.0},
                                   {'ndarray': '<f8', 'shape': [], 'values': 2.0}) == 'value' and
          analysis.difference_kind({'nonfinite': 'nan'}, 1.0) == 'nan_position',
          'difference kinds: the value type is compared first (a 0-d array against a float is a type difference)')
    check(math.isnan(analysis.scalar({'unsupported_type': 'complex', 'repr': '1j'})) and
          analysis.scalar({'ndarray': '<f8', 'shape': [], 'values': 3.0}) == 3.0, 'scalar: complex is NaN, 0-d array unwrapped')
    check(analysis.distribution([3.0, 1.0, float('nan'), None, 2.0])['median'] == 2.0 and
          analysis.distribution([3.0, 1.0, float('nan'), None, 2.0])['n_missing_or_nonfinite'] == 2,
          'distribution: numpy.percentile linear median, nonfinite counted')
    q1, q3 = analysis.quartiles([11.0, 12.0, 14.0])
    check(q1 == 11.5 and q3 == 13.0, 'quartiles: numpy.percentile linear (Hyndman-Fan type 7)')
    # Grid offsets against exact rational arithmetic.
    for engine in ENGINES:
        for workflow in ('linear_1p5_mr', 'cubic_2_mr'):
            crop = declarations(engine, 'Task02_Heart', workflow, CROP_SHAPE['Task02_Heart'], CROP_LOWER['Task02_Heart'])
            full = declarations(engine, 'Task02_Heart', workflow, FULL_SHAPE['Task02_Heart'], [0, 0, 0])
            grid = analysis.FEATURE_GRID[engine]
            result = analysis.grid_offset(full[grid], [0, 0, 0], crop[grid], CROP_LOWER['Task02_Heart'], TARGET[workflow])
            expected = []
            for axis in range(3):
                b = Fraction(full[grid]['index_map'][axis][axis])
                d = Fraction(full[grid]['index_map'][axis][3])-(Fraction(crop[grid]['index_map'][axis][3]) +
                                                                CROP_LOWER['Task02_Heart'][axis])
                folded = d-b*round(d/b)
                expected.append(float(folded/b))
            check(result['available'] and all(abs(a-b) < 1e-9 for a, b in zip(result['offset_target_voxels'], expected,
                                                                               strict=True))
                  and all(abs(value) <= 0.5 for value in result['offset_target_voxels'])
                  and abs(result['max_abs_offset_mm']-max(abs(value)*TARGET[workflow] for value in expected)) < 1e-9,
                  f'grid offset {engine} {workflow}: equal to exact rational folding, within half a target voxel')
    check(not analysis.grid_offset({'index_map': np.diag([1.2, 1.2, 1.2, 1.]).tolist(), 'candidate_shape': [3, 3, 3]},
                                   [0, 0, 0], {'index_map': np.diag([1.6, 1.6, 1.6, 1.]).tolist(),
                                               'candidate_shape': [3, 3, 3]}, [0, 0, 0], 1.5)['available'],
          'grid offset: different scales are not compared')
    faces = analysis.support_faces({'index_map': [[1.6, 0, 0, -0.5], [0, 1.6, 0, 0.3], [0, 0, 1.6, 0.3], [0, 0, 0, 1]],
                                    'candidate_shape': [10, 8, 6], 'boundary': 'sitk', 'index_boundary_atol': 1e-9},
                                   [20, 20, 20])
    check(faces['face_planes'] == [1, 0, 0] and faces['face_positions'] == 48, 'support faces: one x plane of 8 x 6 voxels')
    faces = analysis.support_faces({'index_map': np.diag([2., 2., 2., 1.]).tolist(), 'candidate_shape': [10, 10, 10],
                                    'boundary': 'sitk', 'index_boundary_atol': 1e-9}, [20, 20, 20])
    check(faces['face_planes'] == [0, 0, 0] and faces['face_positions'] == 0, 'support faces: none inside the support')
    check(analysis.support_faces({'index_map': np.eye(4).tolist(), 'candidate_shape': [2, 2, 2], 'boundary': 'nearest'},
                                 [2, 2, 2])['face_positions'] == 0, 'support faces: no face boundary for MIRP')
    # M4 decision rules.
    declared = {'index_map': [[1.6, 0, 0, -0.5], [0, 1.6, 0, 0.3], [0, 0, 1.6, 0.3], [0, 0, 0, 1]],
                'candidate_shape': [10, 8, 6], 'boundary': 'sitk', 'index_boundary_atol': 1e-9}
    report = {'declarations': {'loaded_input': declared}, 'source': {'shape': [20, 20, 20]},
              'checkpoints': [{'checkpoint': 'loaded_input', 'ambiguous_intensity_voxels': 9, 'ambiguous_roi_voxels': 0}]}
    split = {'checkpoints': {'loaded_input': {'support_face_ambiguous_intensity_voxels': 7, 'ambiguous_intensity_voxels': 7,
                                              'ambiguous_roi_voxels': 0, 'declaration': deepcopy(declared)}}}
    record = analysis.m4_record('pyradiomics', report, split)
    check(record['status'] == 'present' and record['m4_voxels'] == 7 and record['upper_bound'] == 9 and
          record['predicted_split_consistent'], 'M4: a consistent source-only split gives the exact count')
    other = deepcopy(split)
    other['checkpoints']['loaded_input']['declaration']['index_map'][1][3] = 0.4
    record = analysis.m4_record('pyradiomics', report, other)
    check(record['status'] == 'undetermined' and record['m4_voxels'] is None and record['predicted_split_consistent'] is False,
          'M4: a split predicted on another declared grid is not used')
    other = deepcopy(split)
    other['checkpoints']['loaded_input']['ambiguous_intensity_voxels'] = 12
    check(analysis.m4_record('pyradiomics', report, other)['status'] == 'undetermined',
          'M4: a source-only count above the observed count is not used')
    check(analysis.m4_record('pyradiomics', report, None)['status'] == 'undetermined' and
          analysis.m4_record('mirp', report, split)['status'] == 'not_applicable' and
          analysis.m4_record('pyradiomics', None, split)['status'] == 'not_observed',
          'M4: undetermined without a split; not applicable to MIRP; not observed without a report')
    quiet = deepcopy(report)
    quiet['checkpoints'][0]['ambiguous_intensity_voxels'] = 0
    check(analysis.m4_record('pyradiomics', quiet, None)['status'] == 'absent',
          'M4: no ambiguous intensity voxel means M4 is absent exactly')
    # Tie-plane rule.
    cases = ((1.25, 1.5, 3, 6, 5, True), (1.25, 2.0, 3, 8, 5, True), (0.78125, 1.5, 0, 48, 25, True),
             (2.5, 1.5, 2, 3, 5, False), (1.0, 2.0, 2, 2, 1, True), (1.0, 1.5, 4, 3, 2, False))
    for spacing, target, new_lower, p, q, ties in cases:
        b = target/spacing
        c = .5*(target-spacing)/spacing+new_lower/(spacing/target)
        record = analysis.tie_rule_axis(b, c, 60, 1e-9)
        planes = sum(1 for k in range(60) if ties and (2*(k+new_lower)+1) % q == 0)
        check(record['P'] == p and record['Q'] == q and record['rule_ties'] is ties and record['new_lower'] == new_lower
              and record['rule_tie_planes'] == planes and record['declared_tie_planes'] == planes and record['agree'],
              f'tie-plane rule {spacing} mm -> {target} mm: {p}/{q}, {planes} planes, equal to the declared grid')
    z = float(np.float32(1.37))
    record = analysis.tie_rule_axis(1.5/z, .5*(1.5-z)/z+2/(z/1.5), 40, 1e-9)
    check(record['commensurate'] is False and record['rule_tie_planes'] == 0 and record['declared_tie_planes'] == 0 and
          record['agree'], 'tie-plane rule float32 1.37 mm: not commensurate, no tie plane')
    record = analysis.tie_rule_axis(1.2, 0.123, 30, 1e-9)
    check(record['agree'] is None and record['reason'] == 'offset_not_anchored_as_pyradiomics_declares',
          'tie-plane rule: an offset not anchored as PyRadiomics declares is not evaluated')
    # E2-AN06: the rebuilt P/Q against the exact rational of the declared spacings (E2-P records them).
    agree_exact = []
    for spacing in (0.78125, 0.748046875, 1.3671875):
        for target in (1.5, 2.0):
            exact = Fraction(target)/Fraction(spacing)
            b = target/spacing
            record = analysis.tie_rule_axis(b, .5*(target-spacing)/spacing+3/(spacing/target), 60, 1e-9, exact)
            agree_exact.append(record['reconstruction_equals_exact'] is True and record['ratio_used'] == 'exact' and
                               record['exact_ratio'] == f'{exact.numerator}/{exact.denominator}' and record['agree'] and
                               (record['P'], record['Q']) == (exact.numerator, exact.denominator))
    check(len(agree_exact) == 6 and all(agree_exact),
          'tie-plane rule: the rebuilt P/Q equals the exact rational for the float32 spacings 0.78125, 0.748046875 and '
          '1.3671875 at 1.5 and 2.0 mm')
    exact = Fraction(1.5)/Fraction(z)
    record = analysis.tie_rule_axis(1.5/z, .5*(1.5-z)/z+2/(z/1.5), 40, 1e-9, exact)
    declaration = {'index_map': [[1.2, 0, 0, .5*(1.5-1.25)/1.25+2/(1.25/1.5)], [0, 1.2, 0, .5*(1.5-1.25)/1.25],
                                 [0, 0, 1.5/z, .5*(1.5-z)/z+2/(z/1.5)], [0, 0, 0, 1]],
                   'candidate_shape': [30, 30, 40], 'boundary': 'sitk', 'index_boundary_atol': 1e-9}
    rule = analysis.tie_rule(declaration, [Fraction(6, 5), Fraction(6, 5), exact])
    check(exact.denominator > analysis.RATIONAL_DENOMINATOR and record['ratio_used'] == 'exact' and
          record['Q'] == exact.denominator and record['reconstruction_equals_exact'] is False and record['agree'] and
          rule['reconstruction_differs_from_exact'] and rule['exact_ratios_compared'] == 3,
          'tie-plane rule: a spacing whose exact denominator exceeds 65,536 (float32 1.37 mm) is listed and the exact '
          'rational is used')
    # E2-AN02: the tolerant reader of ledgers and attempt starts; parse_json.
    records, info = analysis.read_jsonl(b'{"slot": 0}\n{"slot": 1}\n{"slot": 2, "comp', 'cases.jsonl')
    check(records == [{'slot': 0}, {'slot': 1}] and info['truncated_final_line'] and info['truncated_record'] is None,
          'tolerant reader: a final line cut short is reported (truncated_final_line) and not used')
    records, info = analysis.read_jsonl(b'{"slot": 0}\n'+b'\0'*512, 'cases.jsonl')
    check(records == [{'slot': 0}] and info['truncated_final_line'], 'tolerant reader: a 512-byte NUL tail is a cut line')
    records, info = analysis.read_jsonl(b'{"slot": 0}\n{"slot": 1}', 'attempt_starts.jsonl')
    check(records == [{'slot': 0}] and info['truncated_record'] == {'slot': 1},
          'tolerant reader: a final line without its newline is kept aside (an attempt start still counts)')
    expect_error(lambda: analysis.read_jsonl(b'{"slot": 0}\n{"slo\n{"slot": 2}\n', 'cases.jsonl'),
                 'is not the final line', 'tolerant reader: a damaged line before the final one stops the analysis')
    expect_error(lambda: analysis.parse_json(b'{"schema": ', 'run_metadata.json'), 'cannot be parsed',
                 'parse_json: a document that cannot be parsed stops the analysis')
    # E2-AN07: M4 verdicts, the 10-mm upper bound, the face positions.
    check(analysis.m4_verdict(3, 0, 0, 3) == 'confirmed' and analysis.m4_verdict(2, 1, 0, 3) == 'not confirmed' and
          analysis.m4_verdict(2, 0, 1, 3) == 'not determinable' and analysis.m4_verdict(0, 0, 0, 0) == 'not determinable',
          'M4 verdicts: confirmed, not confirmed, not determinable')

    def m4_detail(status, voxels=None, bound=None):
        return {'engine': 'pyradiomics', 'collection': 'Task02_Heart', 'extent_label': 'full volume',
                'workflow': 'cubic_2_mr', 'final_state': 'completed',
                'm4': {'status': status, 'm4_voxels': voxels, 'upper_bound': bound}}
    confirmed = analysis.m4_prediction_checks([m4_detail('absent', 0, 0)]*3)[0]
    positive = analysis.m4_prediction_checks([m4_detail('absent', 0, 0), m4_detail('present', 5, 9)])[0]
    open_slot = analysis.m4_prediction_checks([m4_detail('absent', 0, 0), m4_detail('undetermined', None, 12)])[0]
    check(confirmed['verdict'] == 'confirmed' and confirmed['wording'] == 'M4 = 0 in all 3 completed slots' and
          positive['verdict'] == 'not confirmed' and 'maximum 5 voxels' in positive['wording'] and
          positive['maximum_m4_voxels'] == 5 and open_slot['verdict'] == 'not determinable' and
          'at most 12 voxels' in open_slot['wording'] and open_slot['maximum_upper_bound_of_undetermined'] == 12,
          'M4 predictions: all slots 0 confirmed; a determined M4 > 0 not confirmed; an undetermined slot with a '
          'positive upper bound not determinable; counts and quantitative wording')
    record = analysis.m4_record('pyradiomics', report, split, reference=True)
    check(record['status'] == 'upper_bound_only' and record['upper_bound'] == 9 and record['upper_bound_only'] and
          record['m4_voxels'] is None and analysis.m4_summary([record])['upper_bound_max_not_determined'] == 9,
          'M4 at 10 mm (E0b slots): only the upper bound, marked as an upper bound')
    wide = deepcopy(report)
    wide['checkpoints'][0]['ambiguous_intensity_voxels'] = 100
    over = deepcopy(split)
    over['checkpoints']['loaded_input'].update(support_face_ambiguous_intensity_voxels=50, ambiguous_intensity_voxels=60)
    check(analysis.m4_record('pyradiomics', wide, over)['status'] == 'undetermined',
          'M4: a support-face count above the face positions (48) is not used')
    # E2-AN05: attribution needs equal declarations and a support-face count within the face positions.
    observed = make_report('pyradiomics', [checkpoint('loaded_input', 'indeterminate', intensity=9)], [20, 20, 20],
                           {'loaded_input': declared})
    slot = {'_record': {'completed': True, 'report': observed}}

    def explained(change):
        value = {'state': 'satisfied', 'ambiguous_roi_voxels': 0, 'ambiguous_intensity_voxels': 5,
                 'support_face_ambiguous_intensity_voxels': 3, 'declaration': deepcopy(declared),
                 'declaration_sha256': None}
        change(value)
        return analysis.candidate_dependent(slot, {'checkpoints': {'loaded_input': value}})
    attributed, _ = explained(lambda value: None)
    moved, moved_reasons = explained(lambda value: value['declaration']['index_map'][1].__setitem__(3, 0.4))
    wide_faces, face_reasons = explained(lambda value: value.update(support_face_ambiguous_intensity_voxels=49))
    check(attributed and not moved and any('declarations equal' in text for text in moved_reasons) and
          not wide_faces and any('face positions' in text for text in face_reasons),
          'attribution: equal declarations and a support-face count within the face positions are required, otherwise '
          'not attributable')
    # Commit check of the predictions file.
    history = [{'commit': 'a'*40, 'committed_utc': '2026-12-05T10:00:00+00:00', 'sha256': 'f'*64}]
    check(analysis.commit_check(history, True, 'f'*64, '2026-12-06T00:00:00+00:00')['committed_before_first_worker']
          is True, 'commit check: committed before the first worker and unchanged')
    check(analysis.commit_check(history, True, 'f'*64, '2026-12-05T09:00:00+00:00')['committed_before_first_worker']
          is False, 'commit check: committed after the first worker')
    check(analysis.commit_check(history+[{'commit': 'b'*40, 'committed_utc': '2026-12-07T10:00:00+00:00',
                                          'sha256': 'e'*64}], True, 'e'*64,
                                '2026-12-06T00:00:00+00:00')['committed_before_first_worker'] is False,
          'commit check: a later change of the file is not prospective')
    check(analysis.commit_check(history, False, 'f'*64, '2026-12-06T00:00:00+00:00')['committed_before_first_worker']
          is False, 'commit check: a working tree that differs from HEAD is not prospective')
    check(analysis.commit_check([], True, 'f'*64, None)['verdict'] == 'not committed', 'commit check: not committed')
    replaced = [{'commit': 'a'*40, 'committed_utc': '2026-12-04T10:00:00+00:00', 'sha256': 'd'*64},
                {'commit': 'b'*40, 'committed_utc': '2026-12-05T10:00:00+00:00', 'sha256': 'f'*64}]
    result = analysis.commit_check(replaced, True, 'f'*64, '2026-12-06T00:00:00+00:00')
    check(result['committed_before_first_worker'] is True and result['earlier_versions_replaced'] == 1 and
          result['commit'] == 'b'*40, 'commit check: a version replaced before the first worker is allowed and listed')
    check(analysis.commit_check(history, True, 'e'*64, '2026-12-06T00:00:00+00:00')['committed_before_first_worker']
          is False, 'commit check: content other than the last commit is not prospective')
    # Predictions reader: nested layout, state spelling, pair-only entries, memo records, refusals of the file layout.
    slots = [{'plan_set': 'E2d', 'engine': 'mirp', 'input_id': 'X', 'workflow': 'identity_mr', 'roi_label': 1,
              'harness_slot': 0, 'collection': 'Task02_Heart', 'context_mm': 10, 'selection_rank': 1, 'extent': 'crop'}]
    plan_info = {'E2d_heart_mirp': {'plan_set': 'E2d', 'engine': 'mirp', 'roi_label': 1}}
    read = analysis.read_predictions({'plans': {'E2d_heart_mirp': {'slots': [
        {'engine': 'mirp', 'input_id': 'X', 'workflow': 'identity_mr', 'pair_state': 'Satisfied'}]}}}, slots, plan_info)
    key = ('E2d', 'mirp', 'X', 'identity_mr', 1)
    check(read['schema_valid'] and read['predictions'][key]['pair_state'] == 'satisfied' and
          read['without_checkpoints'] == [list(key)] and read['inconsistent'] == [],
          'predictions reader: nested by plan, state spelling, a pair-only entry kept and listed as lacking checkpoints')
    read = analysis.read_predictions({'plans': {'E2d_heart_mirp': {'slots': [
        {'engine': 'mirp', 'input_id': 'X', 'workflow': 'identity_mr', 'pair_state': 'satisfied',
         'checkpoints': {'original_feature_input': {'state': 'indeterminate', 'amb_roi': 0, 'amb_int': 2}}}]}}},
        slots, plan_info)
    check(read['schema_valid'] and key not in read['predictions'] and read['inconsistent'] and
          'pair_state_does_not_follow_checkpoint_states' in read['inconsistent'][0]['problems'] and
          list(key) in read['planned_slots_without_prediction'],
          'predictions reader: an entry that contradicts its own rules gives no valid prediction and is listed')
    nested = {'plan_set': 'E2d', 'plan_id': 'E2d_heart_mirp', 'engine': 'mirp', 'input_id': 'X',
              'workflow': 'identity_mr', 'roi_label': 1, 'slot': 0, 'planned': True, 'final_state': 'completed',
              'predicted_pair_state': 'satisfied', **deepcopy(E2P_ITEM),
              'prediction': {'pair_state': 'satisfied', 'grids': [{'grid': 0, 'interpolation': 'nearest',
                                                                   'ambiguous_intensity_on_support_face_or_tie': 3,
                                                                   'memo': memo()}],
                             'checkpoints': [{'checkpoint': 'original_feature_input', 'grid': 0,
                                              'predicted_state': 'satisfied', 'ambiguous_roi_voxels': 0,
                                              'ambiguous_intensity_voxels': 0,
                                              'ambiguous_intensity_support_face_voxels': 3}]}}
    read = analysis.read_predictions({'slots': [nested]}, slots, plan_info)
    parsed = read['predictions'][key]['checkpoints']['original_feature_input']
    check(read['schema_valid'] and parsed['support_face_ambiguous_intensity_voxels'] is None and
          read['predictions'][key]['memo'] == 'verified',
          'predictions reader: the "slots" layout is read; a support-face count of a nearest-neighbour grid is not used; '
          'the memo record of the grid is verified')
    other = deepcopy(nested)
    other['prediction']['grids'][0]['memo']['memo_verified'] = False
    read = analysis.read_predictions({'slots': [other]}, slots, plan_info)
    without = deepcopy(nested)
    del without['prediction']['grids'][0]['memo']
    read_without = analysis.read_predictions({'slots': [without]}, slots, plan_info)
    check(key not in read['predictions'] and read['memo_not_verified'] == [{'slot': list(key), 'memo': 'not_verified'}]
          and key not in read_without['predictions'] and
          read_without['memo_not_verified'] == [{'slot': list(key), 'memo': 'not_recorded'}],
          'predictions reader: a completed entry whose grid memo is not verified, or not recorded, gives no valid '
          'prediction and is listed')
    other = deepcopy(nested)
    other['predicted_pair_state'] = 'indeterminate'
    check(len(analysis.read_predictions({'slots': [other]}, slots, plan_info)['invalid_entries']) == 1,
          'predictions reader: predicted_pair_state that differs from the nested pair state is invalid')
    check(analysis.read_predictions({'slots': [], 'plan_sets': {'E2d': {'status': 'present'}}}, slots,
                                    plan_info)['schema_valid'] and
          not analysis.read_predictions({'plans': {'E2x': []}}, slots, plan_info)['schema_valid'] and
          not analysis.read_predictions({'entries': []}, slots, plan_info)['schema_valid'],
          'predictions reader: the slot list is read next to the plan_sets records; an unknown plan and a missing '
          'list are refused')
    failed = memo_failure_entry('E2d_heart_mirp', 'mirp', 'X', 'identity_mr')
    items = analysis.e2p_work_items({'plans': {'E2d_heart_mirp': {'slots': [nested]}}, 'unpredicted_slots': [failed],
                                     'attempts': [{'attempt': 1}, {'attempt': 2}]})
    check(items['planned_items'] == 2 and items['memo_verification_failed'] == 1 and
          items['final_state_and_reason'] == {'completed': 1, 'failed (memo_verification_failed)': 1} and
          items['reason_codes_outside_the_e2p_terms'] == {} and items['attempts'] == {'1': 1, '2': 1} and
          items['concurrent_workers'] == {'1': 1, '3': 1} and items['serial_items'] == 1 and
          items['power_compromised_items'] == 1 and items['source_image_datatypes'] == {'int16': 2} and
          items['memo']['grids'] == 3 and items['memo']['grids_not_verified'] == 1 and
          items['memo']['memo_calls'] == 16 and len(items['predictions_attempts']) == 2,
          'E2-P work items in E2-P terms: memo_verification_failed, attempts, memo counts per grid, concurrent workers, '
          'serial and power flags, header data types')
    # Every final state and reason code that predict_states.py writes is an E2-P term; any other code is listed.
    produced = [('failed', 'worker_launch_failed'), ('failed', 'worker_failed'), ('failed', 'record_serialisation_failed'),
                ('failed', 'mirp_roi_name_disagrees_with_label'), ('failed', 'worker_code_differs:predict_states.py'),
                ('failed', 'memory_cap'), ('timeout', 'worker_timeout'), ('started_without_record', 'worker_interrupted'),
                ('unstarted', 'systemic_gate_failure'), ('not_attempted', 'predicted_to_exceed_host_memory'),
                ('not_constructible', 'harness_input_construction_failed'), ('failed', 'unknown_code_of_the_selftest')]
    entries = []
    for index, (state, code) in enumerate(produced):
        entry = memo_failure_entry('E2d_heart_mirp', 'mirp', f'X{index}', 'identity_mr')
        entry.update(final_state=state, reason_code=code, memo=[])
        entries.append(entry)
    items = analysis.e2p_work_items({'plans': {}, 'unpredicted_slots': entries, 'attempts': [{'attempt': 1}]})
    check(items['reason_codes_outside_the_e2p_terms'] == {'failed (unknown_code_of_the_selftest)': 1} and
          items['final_state_and_reason'].get('not_constructible (harness_input_construction_failed)') == 1 and
          items['final_state_and_reason'].get('failed (worker_launch_failed)') == 1,
          'E2-P work items: the codes predict_states.py writes (worker_launch_failed, record_serialisation_failed, '
          'mirp_roi_name_disagrees_with_label, a gate code with its files, harness_input_construction_failed under '
          'not_constructible) are E2-P terms; an unknown code is listed')
    check(analysis.commit_check(history, True, 'f'*64, None)['committed_before_first_worker'] is None,
          'commit check: no E2 worker has started')
    # Code check (Section 1.4) against fabricated preflight and run records; HEAD blobs injected (no git here).
    root = scratch/'code_root'
    for relative in analysis.ANALYSIS_CODE:
        write_bytes(root/relative, (ROOT/relative).read_bytes())
    values = {relative: analysis.sha256_file(ROOT/relative) for relative in analysis.ANALYSIS_CODE}

    def head(relative):
        return (root/relative).read_bytes()
    sets = {'E2d': {'index': {'generator': {'sha256': values[analysis.PLANS_FILE]}}}}
    check(not analysis.code_check(root, sets, head=head)['passed'],
          'code check: refused without any E2 record binding the code')
    write_json(root/RESULTS/'E2d'/'prepare_preflight.json',
               {'schema': 'x', 'revision_preflight': {'schema': 'radaccord-revision-preflight-1',
                                                      'code_files_sha256': dict(values), 'experiment': 'E2d',
                                                      'passed': True, 'checked_utc': '2026-12-08T10:00:00+00:00'}})
    write_json(root/RESULTS/'E2a'/'run_record.json', {'schema': 'radaccord-revision-run-record-1',
                                                      'code_files_sha256': dict(values), 'experiment': 'E2a'})
    result = analysis.code_check(root, sets, head=head)
    check(result['passed'] and len(result['records']) == 2 and result['newest_record_utc'] == '2026-12-08T10:00:00+00:00',
          'code check: passes when every record binds the current code and HEAD holds it')
    result = analysis.code_check(root, sets, head=lambda relative: b'other')
    check(not result['passed'] and len(result['head_problems']) == 2,
          'code check: a file that differs from its HEAD blob is refused')
    write_json(root/RESULTS/'E2e'/'refused_preflight.json', {'schema': 'radaccord-revision-preflight-1', 'passed': False,
                                                             'code_files_sha256': {analysis.ANALYSIS_FILE: '0'*64}})
    result = analysis.code_check(root, sets, head=head)
    check(result['passed'] and len(result['records']) == 3,
          'code check: a refused preflight that bound other code is listed but binds nothing')
    write_json(root/RESULTS/'E2e'/'preflight.json', {'schema': 'radaccord-revision-preflight-1', 'passed': True,
                                                     'code_files_sha256': {analysis.ANALYSIS_FILE: '0'*64}})
    result = analysis.code_check(root, sets, head=head)
    check(not result['passed'] and any('E2e/preflight.json' in text for text in result['problems']) and
          result['bound_other_sha256'] == ['0'*64],
          'code check: a record binding another analysis file is refused')
    # --deviation through e2_plans.cited_deviation, on a DEVIATIONS.md whose committed text is injected.
    deviations = analysis.DEVIATIONS_FILE
    base = '# Deviations\n\n### D1: an earlier entry\n- UTC time: 2026-12-02T10:00:00Z\n- Reason: E5 only.\n'
    valid = ('### D9: E2 analysis code amended after the E2 records\n- UTC time: 2026-12-09T10:00:00Z\n'
             f"- Reason: E2: e2_analysis.py {values[analysis.ANALYSIS_FILE]}, e2_plans.py {values[analysis.PLANS_FILE]}; "
             f"the E2 records bound {'0'*64}.\n")
    write_bytes(root/deviations, (base+'\n'+valid).encode('utf-8'))
    result = analysis.code_check(root, sets, 'D9', head=head)
    check(not result['passed'] and 'must be committed' in (result['deviation_problem'] or ''),
          'code check --deviation: an entry only in the working file (not committed) is refused')
    texts = {}
    original = plans.committed_text
    plans.committed_text = lambda clone, relative: texts.get(relative)
    try:
        def cited(text, deviation='D9'):
            texts[deviations] = text
            return analysis.code_check(root, sets, deviation, head=head)
        result = cited(base+'\n### D9: analysis code amended\n')
        check(not result['passed'] and 'UTC time' in (result['deviation_problem'] or ''),
              'code check --deviation: a bare heading is refused')
        result = cited(base, 'D1')
        check(not result['passed'] and result['deviation_problem'], 'code check --deviation: an unrelated entry is refused')
        result = cited(base+'\n'+valid.replace(values[analysis.ANALYSIS_FILE], 'a'*64))
        check(not result['passed'] and 'does not list the SHA-256' in (result['deviation_problem'] or ''),
              'code check --deviation: an entry lacking the observed SHA-256 is refused')
        result = cited(base+'\n'+valid.replace('2026-12-09T10:00:00Z', '2026-12-07T10:00:00Z'))
        check(not result['passed'] and 'not after' in (result['deviation_problem'] or ''),
              'code check --deviation: an entry dated before the newest E2 record is refused')
        result = cited(base+'\n'+valid.replace('.\n', f' {analysis.readings_sha256()}.\n', 1))
        check(not result['passed'] and 'readings' in (result['deviation_problem'] or ''),
              'code check --deviation: a readings amendment cannot be cited')
        result = cited(base+'\n'+valid)
        block = plans.deviation_block(base+'\n'+valid, 'D9')
        check(result['passed'] and result['deviation_recorded'] and
              result['deviation_entry']['entry_sha256'] == hashlib.sha256(block.encode('utf-8')).hexdigest(),
              'code check --deviation: a committed entry naming E2 and listing every SHA-256 is accepted, its SHA-256 '
              'recorded')
        check(not analysis.code_check(root, sets, 'D9', head=lambda relative: b'other')['passed'],
              'code check --deviation: no deviation lifts a difference from the HEAD blob')
    finally:
        plans.committed_text = original
    sets_other = {'E2d': {'index': {'generator': {'sha256': '1'*64}}}}
    (root/RESULTS/'E2e'/'preflight.json').unlink()
    result = analysis.code_check(root, sets_other, head=head)
    check(result['passed'] and result['plan_index_generators_equal_current'] == {'E2d': False} and
          not any('generat' in text for text in result['problems']),
          'code check: a plan index generated by another e2_plans.py is reported, not refused')
    files_not_parsed = []
    write_bytes(root/RESULTS/'E2a'/'broken.json', b'{"schema": ')
    found = analysis.records_naming(root, values[analysis.ANALYSIS_FILE], files_not_parsed)
    check(files_not_parsed == [f'{RESULTS}/E2a/broken.json'] and len(found) == 2,
          'a JSON file under the E2 result folders that cannot be parsed is listed (files_not_parsed)')
    state = analysis.freeze_state(root)
    check(isinstance(state, dict) and 'available' in state and not analysis.PATH_PATTERN.search(json.dumps(state)),
          'E2 freeze state: reported without refusal and path-free')
    environment = analysis.environment_check([])
    check(environment['equal_to_freeze'] and environment['revision_freeze_sha256_equal'],
          'environment check: this interpreter is ENV_TOOLS of the revision freeze')
    part_binding(scratch)


def part_binding(scratch):
    """PF-02: the readings bound before execution, on fabricated git histories (a commit is never made here), the
    printed entry and block, and a read-only git smoke test on the clone."""
    digest = analysis.readings_sha256()
    deviations_text = (ROOT/analysis.DEVIATIONS_FILE).read_text(encoding='utf-8')
    recorded_entry = plans.amendment_recorded(deviations_text, analysis.ANALYSIS_READINGS, digest)
    unbound = deviations_text
    if recorded_entry is not None:
        # Once DEVIATIONS.md records the readings, the recorded entry must be exactly what --print-amendment printed
        # from the file before it, and the printed entry and block below are tested on the file without that entry.
        recorded_block = plans.deviation_block(deviations_text, recorded_entry)
        stamp = re.search(r'^- UTC time: (\S+)$', recorded_block, re.MULTILINE)
        recorded_clarification = analysis.clarification_block(deviations_text)
        section = plans.clarification_section((ROOT/analysis.CLARIFICATIONS_FILE).read_text(encoding='utf-8'))
        check(stamp is not None and recorded_block.rstrip('\n')+'\n' == analysis.amendment_text(
                  deviations_text[:deviations_text.index(recorded_block)], utc=stamp.group(1)) and
              f'{recorded_entry} in `DEVIATIONS.md`' in recorded_clarification and section is not None and
              recorded_clarification in section,
              f'DEVIATIONS.md records the readings in {recorded_entry} exactly as --print-amendment printed them, and the '
              'E2 section of CLARIFICATIONS.md holds the --print-clarification block that cites it')
        unbound = deviations_text.replace(recorded_block, '', 1)
    entry = analysis.amendment_text(unbound, utc='2026-12-08T09:00:00Z')
    block = analysis.clarification_block(unbound+'\n'+entry)
    number = f'D{plans.next_entry_number(unbound)}'
    check(digest in entry and digest in block and not analysis.PATH_PATTERN.search(entry+block) and
          entry.startswith(f'### {number}: {analysis.READINGS_TITLE}\n') and
          f'- Outcome of the affected arm seen before the change: {plans.OUTCOME_PARTLY}' in entry and
          block.startswith('**Analysis (scripts/revision_2026_12/analysis/e2_analysis.py).**') and
          f'{number} in `DEVIATIONS.md`' in block and not any(line.startswith('## ') for line in block.splitlines()),
          '--print-amendment and --print-clarification: path-free, with the SHA-256, title, outcome and entry number')
    check(plans.amendment_recorded(unbound+'\n'+entry, analysis.ANALYSIS_READINGS, digest) == number and
          all(line.startswith('    ') and line.strip() and '\r' not in line
              for reading in analysis.ANALYSIS_READINGS for line in reading['rule'].split('\n')[1:]) and
          [reading['id'] for reading in analysis.ANALYSIS_READINGS if '\n' in reading['rule']] ==
          ['E2-AN01', 'E2-AN05', 'E2-AN07', 'E2-AN08'] and
          all(f'\n{line}\n' in entry for line in plans.reading_lines(analysis.ANALYSIS_READINGS)) and
          [reading['id'] for reading in analysis.ANALYSIS_READINGS] == [f'E2-AN0{k}' for k in range(1, 9)] and
          plans.module_literals(HERE/'analysis'/'e2_analysis.py', ('ANALYSIS_READINGS',)) is not None,
          'the printed entry is found by e2_plans.amendment_recorded; E2-AN01 to E2-AN08 verbatim as whole lines '
          '(E2-AN01, E2-AN05, E2-AN07 and E2-AN08 with sub-bullets indented by four spaces, as in the draft), a plain '
          'literal')
    base = '# Deviations\n\n### D1: an earlier entry\n- UTC time: 2026-12-02T10:00:00Z\n'
    recorded = base+'\n'+analysis.amendment_text(base, utc='2026-12-08T09:00:00Z')
    section = '# Clarifications\n\n## Other\n\nText.\n\n'+plans.E2_SECTION_HEADING+'\n\n'
    clarified = section+analysis.clarification_block(recorded)+'\n## Later section\n'
    elsewhere = '# Clarifications\n\n'+plans.E2_SECTION_HEADING+'\n\nNothing yet.\n\n## Other\n\n' + \
        analysis.clarification_block(recorded)

    def history(*versions):
        return [{'commit': f'{index:x}'*40, 'committed_utc': utc, 'text': text}
                for index, (utc, text) in enumerate(versions, start=1)]

    def binding(deviations, clarifications, first='2026-12-10T10:00:00+00:00', committed=True, pushed=True):
        return analysis.readings_binding({'history': deviations, 'committed': committed, 'pushed': pushed},
                                         {'history': clarifications, 'committed': True, 'pushed': True}, first)
    good_d = history(('2026-12-01T10:00:00+00:00', base), ('2026-12-08T10:00:00+00:00', recorded))
    good_c = history(('2026-12-08T11:00:00+00:00', clarified))
    result = binding(good_d, good_c)
    check(result['passed'] and result['entry'] == 'D2' and result['readings_sha256'] == digest and
          result['deviations']['committed_utc'] == '2026-12-08T10:00:00+00:00' and
          result['entry_sha256'] == hashlib.sha256(plans.deviation_block(recorded, 'D2').encode('utf-8')).hexdigest(),
          'readings binding: passes when both files recorded the SHA-256 in pushed commits before the first E2 worker')
    result = binding(history(('2026-12-01T10:00:00+00:00', base)), good_c)
    check(not result['passed'] and any('does not record' in text for text in result['problems']),
          'readings binding: refused when DEVIATIONS.md lacks the entry')
    result = binding(good_d, history(('2026-12-08T11:00:00+00:00', elsewhere)))
    check(not result['passed'] and any('E2 section' in text for text in result['problems']),
          'readings binding: refused when the SHA-256 is outside the E2 section of CLARIFICATIONS.md')
    late = history(('2026-12-01T10:00:00+00:00', base), ('2026-12-10T11:00:00+00:00', recorded))
    result = binding(late, good_c)
    check(not result['passed'] and any('not before the first E2 worker' in text for text in result['problems']),
          'readings binding: refused when the entry was committed after the first E2 worker started')
    removed = history(('2026-12-01T10:00:00+00:00', recorded), ('2026-12-09T10:00:00+00:00', base),
                      ('2026-12-11T10:00:00+00:00', recorded))
    check(not binding(removed, good_c)['passed'],
          'readings binding: an entry removed and recorded again after the first E2 worker is refused')
    check(not binding(good_d, good_c, pushed=False)['passed'] and not binding(good_d, good_c, committed=False)['passed'],
          'readings binding: refused when the commit is not pushed or the working file differs from HEAD')
    check(binding(good_d, good_c, first=None)['passed'] and not binding(None, good_c)['passed'],
          'readings binding: vacuous timing before any E2 worker; refused when git history cannot be read')
    history_now = analysis.file_history(ROOT, analysis.DEVIATIONS_FILE)
    check(history_now is None or (history_now and all(re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', item['commit'])
                                                      for item in history_now)),
          f'readings binding: read-only git history of DEVIATIONS.md ({len(history_now or [])} commits)')


# ---------------------------------------------------------------- 2. and 3. the fabricated world

def rows_by(table, **keys):
    return [row for row in table if all(row.get(key) == value for key, value in keys.items())]


def expected_ratios(world, engine, collection, workflow, factor_x, factor_r):
    """Independent computation of the pooled |f_X - f_R| / IQR over the world's sources."""
    ratios = []
    sources = HEART if collection == 'Task02_Heart' else LUNG
    for source in sources:
        crop = world.e0b[(engine, f'{collection}_{source}', workflow)]['values']
        x = crop if factor_x is None else shifted(crop, engine, factor_x)
        r = crop if factor_r is None else shifted(crop, engine, factor_r)
        yield_source = (engine, source, workflow)
        if yield_source in world.skip:
            continue
        for j, name in enumerate(feature_names(engine)):
            if j in (0, 1):
                continue
            values = [world.e0b[(engine, f'{collection}_{other}', workflow)]['values'][name] for other in sources]
            q1, q3 = np.percentile(values, [25, 75], method='linear')
            ratios.append(abs(x[name]-r[name])/(q3-q1))
    return float(np.percentile(ratios, 50, method='linear')), max(ratios), len(ratios)


def part_world(scratch):
    print('--- 2. fabricated world end to end', flush=True)
    world = World(scratch/'world')
    world.skip = {('mirp', 'la_029', 'cubic_2_mr'), ('mirp', 'lung_074', 'linear_1p5_ct'),
                  ('mirp', 'lung_074', 'cubic_2_ct')}
    expect_error(lambda: world.inputs(interrupted=()), 'summary.json is missing',
                 'a run without summary.json must be named as interrupted')
    expect_error(lambda: world.inputs(interrupted=('E2a_lung_pyradiomics', 'E2x_unknown')), 'not in any index',
                 'an unknown interrupted plan is refused')
    inputs = world.inputs()
    output = scratch/'outputs'/'E2_analysis'
    result = analysis.run_analysis(inputs, output)
    files = sorted(path.name for path in output.iterdir())
    check(not output.with_name('E2_analysis.staging').exists() and 'analysis_record.json' in files,
          f'outputs written and the staging folder renamed ({len(files)} files)')
    slots = result['slots']
    states = {(slot['plan_id'], slot['input_id'], slot['workflow']): slot for slot in slots}
    # Final states.
    check(states[('E2a_lung_pyradiomics', 'Task06_Lung_lung_029_full', 'identity_ct')]['final_state'] ==
          'started_without_record' and
          states[('E2a_lung_pyradiomics', 'Task06_Lung_lung_074_full', 'identity_ct')]['final_state'] == 'unstarted',
          'interrupted run: started without record and unstarted slots kept')
    check(states[('E2a_heart_mirp', 'Task02_Heart_la_029_full', 'identity_mr')]['final_state'] == 'timeout',
          'timeout recorded')
    check(states[('E2a_lung_mirp', 'Task06_Lung_lung_074_full', 'identity_ct')]['final_state'] == 'not_attempted',
          'memory-rule slot not attempted')
    check(states[('E2b_mirp', 'Task02_Heart_la_029_full', 'cubic_2_mr')]['final_state'] == 'failed' and
          states[('E2b_mirp', 'Task02_Heart_la_029_full', 'cubic_2_mr')]['reason_code'] == 'memory_cap',
          'memory-cap failure recorded as failed: memory_cap')
    check(len(slots) == result['record']['intention_to_evaluate_slots'] and
          all(slot['final_state'] in analysis.FINAL_STATES for slot in slots),
          'every intention-to-evaluate slot has one of the Section 1.5 final states')
    # T-E2.1.
    t1 = result['T-E2.1']
    heart_pyr = rows_by(t1['rows'], collection='Task02_Heart', engine='pyradiomics')[0]
    heart_mirp = rows_by(t1['rows'], collection='Task02_Heart', engine='mirp')[0]
    lung_pyr = rows_by(t1['rows'], collection='Task06_Lung', engine='pyradiomics')[0]
    lung_mirp = rows_by(t1['rows'], collection='Task06_Lung', engine='mirp')[0]
    check(heart_pyr['equality_n_completed'] == '2/3' and heart_pyr['attempted_planned'] == '3/3' and
          heart_pyr['non_equal_slots'] == ['Task02_Heart_la_007'] and
          heart_pyr['non_equal_features_by_family'] == {'gldm': 1} and
          heart_pyr['non_equal_features_by_kind'] == {'nan_position': 1},
          'T-E2.1 Heart PyRadiomics: 2/3 equal (NaN position), by family and kind')
    check(heart_mirp['equality_n_completed'] == '1/2' and heart_mirp['non_equal_slots'] == ['Task02_Heart_la_014'] and
          heart_mirp['not_completed_reasons'] == {'timeout (worker_timeout)': 1} and
          heart_mirp['non_equal_features_by_family'] == {'ivh': 1} and
          heart_mirp['non_equal_features_by_kind'] == {'signed_zero': 1},
          'T-E2.1 Heart MIRP: 1/2 equal (signed zero), one timeout')
    check(lung_pyr['equality_n_completed'] == '1/1' and lung_pyr['not_completed_reasons'] ==
          {'started_without_record (attempt_start_without_ledger_row)': 1, 'unstarted (not_started)': 1} and
          lung_pyr['started_without_record_pairs'] == 1 and lung_pyr['unstarted_pairs'] == 1 and
          lung_pyr['attempted_pairs'] == 2 and lung_pyr['recorded_pairs'] == 1 and lung_pyr['run_interrupted_pairs'] == 3
          and lung_pyr['slots_by_attempt'] == {'first': 3} and heart_pyr['run_interrupted_pairs'] == 0,
          'T-E2.1 Lung PyRadiomics: interrupted run counted (attempted, recorded, started without record, unstarted), '
          'with the reason codes of E2-AN03 and the run_interrupted label on every slot of the run')
    interrupted_slots = [slot for slot in slots if slot['plan_id'] == 'E2a_lung_pyradiomics']
    check(len(interrupted_slots) == 3 and all(slot['run_label'] == 'run_interrupted' and slot['attempt'] == 'first'
                                              for slot in interrupted_slots) and
          not any(slot['run_label'] for slot in slots if slot['plan_id'] != 'E2a_lung_pyradiomics'),
          'run_interrupted: only the slots of the interrupted run carry the label')
    check(heart_pyr['flagged_sources'] == ['Task02_Heart_la_014'] and lung_pyr['flagged_sources'] == [] and
          heart_mirp['flagged_sources'] == ['Task02_Heart_la_007'] and
          any(text.startswith('Flagged (Task02_Heart_la_007_full (MIRP, Identity)): Section 3 item 2 (byte-identical '
                              'image)') for text in t1['footnotes']) and
          any(text.startswith('Flagged (Task02_Heart_la_014_full (PyRadiomics, Identity)): Section 3 item 1')
              for text in t1['footnotes']) and analysis.FINAL_STATES_NOTE in t1['footnotes'] and
          any(text.startswith('run_interrupted: ') and 'E2a (first)' in text for text in t1['footnotes']),
          'T-E2.1: flagged sources, the flag text, the final-state definitions and the run_interrupted label in the '
          'footnotes')
    check(lung_mirp['attempted_planned'] == '2/3' and lung_mirp['equality_n_completed'] == '2/2' and
          [item['source_id'] for item in lung_mirp['not_attempted']] == ['Task06_Lung_lung_074'] and
          lung_mirp['not_attempted'][0]['memory_rule']['predicted_peak_mib'] == 16821.6,
          'T-E2.1 Lung MIRP: 2/3 attempted, the memory-rule slot listed with its prediction')
    details = {(detail['engine'], detail['source_id']): detail for detail in t1['slots']}
    nan_case = details[('pyradiomics', 'Task02_Heart_la_007')]['equality']
    check(nan_case['equal'] is False and len(nan_case['non_equal_features']) == 2 and
          all(item['kind'] == 'nan_position' and item['feature'] == PYR_NAMES[5] and item['family'] == 'gldm'
              and item['full_value_class'] == 'nan' for item in nan_case['non_equal_features']) and
          {item['arm'] for item in nan_case['non_equal_features']} == {'A', 'B'},
          'E2a NaN-position mismatch found in both arms with its family')
    zero_case = details[('mirp', 'Task02_Heart_la_014')]['equality']
    check(zero_case['equal'] is False and len(zero_case['non_equal_features']) == 2 and
          all(item['kind'] == 'signed_zero' and item['absolute_difference'] == 0.0 and item['feature'] == MIRP_FEATURES[3]
              for item in zero_case['non_equal_features']) and
          zero_case['arms']['B']['features_compared'] == 177 and zero_case['arms']['B']['feature_count_as_expected'],
          'E2a signed-zero difference found; the differing MIRP metadata column is ignored (177 feature columns)')
    check(details[('pyradiomics', 'Task02_Heart_la_014')]['equality_status'] == 'equal' and
          details[('pyradiomics', 'Task02_Heart_la_014')]['flags'] and
          'la_014' in details[('pyradiomics', 'Task02_Heart_la_014')]['flags'][0],
          'E2a la_014 x PyRadiomics flagged (Section 3 item 1)')
    check(heart_pyr['durations_flagged_not_on_ac_or_unknown'] == ['Task02_Heart_la_029'] and
          heart_pyr['worker_wall_seconds_on_ac']['n'] == 2 and heart_pyr['paired_states_agree'] == '3/3',
          'E2a durations on battery flagged and excluded; paired states agree 3/3')
    check(heart_pyr['worker_peak_mib']['n'] == 3 and heart_pyr['worker_peak_mib']['minimum'] >= 200,
          'E2a peak memory summarised')
    # T-E2.2.
    t2 = result['T-E2.2']
    for engine, workflow, factor in (('pyradiomics', 'linear_1p5_mr', 1.0), ('mirp', 'cubic_2_mr', 1.0)):
        row = rows_by(t2['rows'], collection='Task02_Heart', engine=engine, workflow=workflow, extent='full volume')[0]
        median, maximum, pairs = expected_ratios(world, engine, 'Task02_Heart', workflow, factor, None)
        check(abs(row['vs_10mm']['median_ratio']-median) < 1e-12 and abs(row['vs_10mm']['maximum_ratio']-maximum) < 1e-12
              and row['vs_10mm']['pairs'] == pairs,
              f'T-E2.2 E2b {engine} {workflow}: median and maximum |delta f|/IQR equal the independent computation')
        check(row['vs_10mm']['excluded_pairs'].get('zero_iqr_nonzero_difference') == row['vs_10mm']['slots_evaluated'] and
              row['vs_10mm']['excluded_pairs'].get('nonfinite_value') == row['vs_10mm']['slots_evaluated'] and
              row['vs_10mm']['zero_iqr_nonzero_difference'] == [feature_names(engine)[0]],
              f'T-E2.2 E2b {engine} {workflow}: zero-IQR difference flagged and NaN excluded')
    row = rows_by(t2['rows'], collection='Task02_Heart', engine='mirp', workflow='cubic_2_mr', extent='full volume')[0]
    check(row['not_completed_reasons'] == {'failed (memory_cap)': 1} and row['completed_pairs'] == 2,
          'T-E2.2 E2b memory-cap failure counted')
    reference = rows_by(t2['rows'], collection='Task02_Heart', engine='pyradiomics', workflow='cubic_2_mr',
                        extent='10 mm (E0b)')[0]
    full = rows_by(t2['rows'], collection='Task02_Heart', engine='pyradiomics', workflow='cubic_2_mr',
                   extent='full volume')[0]
    check(reference['relationship_outcomes']['unavailable'] == 3 and reference['source'] == 'E0b' and
          full['vs_10mm']['paired_states'] == {'U->U': 3} and full['vs_10mm']['grid_offset_slots'] == 3,
          'T-E2.2 E2b: 10-mm reference row from E0b, paired states and offsets')
    lung = {extent: rows_by(t2['rows'], collection='Task06_Lung', engine='pyradiomics', workflow='linear_1p5_ct',
                            extent=extent)[0] for extent in ('10 mm (E0b)', '30 mm', '60 mm', 'full volume')}
    median30, max30, _ = expected_ratios(world, 'pyradiomics', 'Task06_Lung', 'linear_1p5_ct', 0.5, None)
    median30f, max30f, _ = expected_ratios(world, 'pyradiomics', 'Task06_Lung', 'linear_1p5_ct', 0.5, 1.0)
    check(abs(lung['30 mm']['vs_10mm']['median_ratio']-median30) < 1e-12 and
          abs(lung['30 mm']['vs_full']['maximum_ratio']-max30f) < 1e-12 and
          abs(lung['30 mm']['vs_full']['median_ratio']-median30f) < 1e-12 and 'vs_full' not in lung['full volume'],
          'T-E2.2 E2c: |delta f|/IQR relative to 10 mm and to the full volume')
    check(lung['30 mm']['reported_coverage_obligations'] == {'satisfied': 8} and lung['30 mm']['coverage_field_absent'] == 1,
          'T-E2.2 E2c: coverage obligations by context, with the field-absent checkpoint')
    mirp_full = rows_by(t2['rows'], collection='Task06_Lung', engine='mirp', workflow='cubic_2_ct', extent='full volume')[0]
    check(mirp_full['intention_to_evaluate_pairs'] == 3 and mirp_full['completed_pairs'] == 2 and
          mirp_full['not_completed_reasons'] == {'not_attempted (memory_rule_appendix_B4)': 1},
          'T-E2.2 E2c full volume: not-attempted slot kept in the denominator')
    slot_details = {(detail['plan_set'], detail['engine'], detail['workflow'], detail['source_id']): detail
                    for detail in t2['slots']}
    undetermined = slot_details[('E0b', 'pyradiomics', 'cubic_2_ct', 'Task06_Lung_lung_037')]['m4']
    present = slot_details[('E2c', 'pyradiomics', 'cubic_2_ct', 'Task06_Lung_lung_029')]
    bound = min(undetermined['face_positions'], 50)
    reference_lung = rows_by(t2['rows'], collection='Task06_Lung', engine='pyradiomics', workflow='cubic_2_ct',
                             extent='10 mm (E0b)')[0]
    check(undetermined['status'] == 'upper_bound_only' and undetermined['face_planes'][0] == 1 and
          undetermined['upper_bound'] == bound and undetermined['upper_bound_only'] is True and
          undetermined['m4_voxels'] is None and reference_lung['m4']['upper_bound_max_not_determined'] == bound and
          reference_lung['m4']['upper_bound_only'] == 1 and analysis.m4_cell(reference_lung).endswith(f'≤ {bound}'),
          'M4 at 10 mm (E0b, not predicted by E2-P): only the upper bound, marked "≤" (E2-AN07)')
    check(any('it is an upper bound, not a count' in text for text in t2['footnotes']) and
          analysis.FINAL_STATES_NOTE in t2['footnotes'],
          'T-E2.2 footnotes: the 10-mm upper bound explained; the final-state definitions')
    present_ctx60 = [detail for key, detail in slot_details.items() if key[0] == 'E2c' and key[1] == 'pyradiomics' and
                     key[2] == 'cubic_2_ct' and key[3] == 'Task06_Lung_lung_029' and detail['extent_label'] == '60 mm'][0]
    check(present_ctx60['m4']['status'] == 'present' and present_ctx60['m4']['m4_voxels'] == 7,
          'M4 at 60 mm: present, from the consistent E2-P support-face count')
    absent = slot_details[('E2c_full', 'pyradiomics', 'cubic_2_ct', 'Task06_Lung_lung_029')]['m4']
    check(absent['status'] == 'absent' and absent['m4_voxels'] == 0 and present is not None,
          'M4 at full volume: no face plane, absent exactly')
    checks = {item['prediction']: item for item in t2['m4_prediction_checks']}
    lung_check = checks['Section 7.4: M4 absent at 30 mm or more (Lung, PyRadiomics linear and cubic)']
    heart_check = checks['Section 7.3: PyRadiomics cubic M4 absent at full volume (Heart)']
    check(lung_check['verdict'] == 'not confirmed' and lung_check['present'] == 1 and
          lung_check['maximum_m4_voxels'] == 7 and 'maximum 7 voxels' in lung_check['wording'] and
          heart_check['verdict'] == 'confirmed' and heart_check['completed'] == 3 and
          heart_check['wording'] == 'M4 = 0 in all 3 completed slots' and
          not checks['Section 7.3, reported alongside: PyRadiomics linear M4 at full volume (Heart)'][
              'stated_in_the_protocol'],
          'M4 predictions (E2-AN07): Section 7.3 confirmed, Section 7.4 not confirmed by the fabricated 60-mm slot, '
          'with counts and quantitative wording')
    flagged = rows_by(t2['rows'], collection='Task02_Heart', engine='pyradiomics', workflow='cubic_2_mr',
                      extent='full volume')[0]
    check(flagged['flagged_sources'] == ['Task02_Heart_la_029'] and
          rows_by(t2['rows'], collection='Task02_Heart', engine='pyradiomics', workflow='linear_1p5_mr',
                  extent='full volume')[0]['flagged_sources'] == [] and
          any(text.startswith('Flagged (Task02_Heart_la_029_full (PyRadiomics, Cubic 2 mm)): Section 3 item 2 '
                              '(byte-identical image)') for text in t2['footnotes']),
          'T-E2.2: a flagged slot named in its row and its flag text in the footnotes (E2-AN08)')
    # E2-AN08: the la_026 flags of e2_plans.py reach the slots of their plans only (E2a MIRP identity, E2b PyRadiomics
    # and MIRP cubic), are footnoted where those slots are shown and never in T-E2.5 (Section 3 item 1 only).
    la026 = 'Task02_Heart_la_026_full'
    routed = {}
    for plan_set, engine, workflows in (('E2a', 'pyradiomics', ['identity_mr']), ('E2a', 'mirp', ['identity_mr']),
                                        ('E2b', 'pyradiomics', ['linear_1p5_mr', 'cubic_2_mr']),
                                        ('E2b', 'mirp', ['linear_1p5_mr', 'cubic_2_mr'])):
        flags = [{'input_id': la026, **flag} for flag in plans.flags_for(plan_set, engine, la026, workflows)]
        for workflow in workflows:
            routed[(plan_set, engine, workflow)] = analysis.slot_flags(flags, la026, workflow)
    fabricated = [{'plan_set': key[0], 'engine': key[1], 'workflow': key[2], 'collection': 'Task02_Heart',
                   'roi_label': 1, 'input_id': la026, 'flags': value} for key, value in routed.items()]
    notes_e2a = analysis.flag_footnotes([slot for slot in fabricated if slot['plan_set'] == 'E2a'])
    notes_e2b = analysis.flag_footnotes([slot for slot in fabricated if slot['plan_set'] == 'E2b'])
    check([key for key, value in routed.items() if value] ==
          [('E2a', 'mirp', 'identity_mr'), ('E2b', 'pyradiomics', 'cubic_2_mr'), ('E2b', 'mirp', 'cubic_2_mr')] and
          len(notes_e2a) == 1 and notes_e2a[0].startswith(f'Flagged ({la026} (MIRP, Identity)): Section 3 item 2 '
                                                          '(byte-identical image)') and
          len(notes_e2b) == 2 and all('Cubic 2 mm' in text for text in notes_e2b) and
          not analysis.flag_footnotes(fabricated, only='Section 3 item 1'),
          'la_026 flags (Section 3 item 2) of e2_plans.py: E2a MIRP identity and E2b PyRadiomics and MIRP cubic only, '
          'footnoted for T-E2.1 and T-E2.2 and not for T-E2.5')
    offsets = {key: detail['comparisons']['vs_10mm']['grid_offset'] for key, detail in slot_details.items()
               if key[0] == 'E2b'}
    completed_offsets = [value for key, value in offsets.items() if key != ('E2b', 'mirp', 'cubic_2_mr', 'Task02_Heart_la_029')]
    check(len(completed_offsets) == 11 and all(offset['available'] and offset['declarations_from'] == ['report', 'report']
                                               and all(abs(value) <= 0.5 for value in offset['offset_target_voxels'])
                                               for offset in completed_offsets) and
          offsets[('E2b', 'mirp', 'cubic_2_mr', 'Task02_Heart_la_029')]['available'] is False,
          'E2b offsets from the two reports for every completed slot; none for the memory-cap slot without a declaration')
    # T-E2.3.
    t3 = result['T-E2.3']
    heart_identity = rows_by(t3['rows'], collection='Task02_Heart', engine='pyradiomics', workflow='identity_mr')[0]
    check(heart_identity['complete_planned'] == '1/2' and heart_identity['states_svIu'] == '0/0/1/0' and
          heart_identity['not_completed_reasons'] == {'not_attempted (source_excluded)': 1} and
          heart_identity['e2p_agreement'] == '0/1' and heart_identity['flags'],
          'T-E2.3 Heart PyRadiomics identity: Table 3 counts, ineligible source in the denominator, la_005 flag')
    lung_cubic = rows_by(t3['rows'], collection='Task06_Lung', engine='pyradiomics', workflow='cubic_2_ct')[0]
    check(lung_cubic['states_svIu'] == '0/1/0/0' and
          lung_cubic['not_completed_reasons'] == {'not_constructible (preparation_or_verification_failed)': 1},
          'T-E2.3 Lung PyRadiomics cubic: observed V and a preparation failure (not_constructible)')
    check(heart_identity['selected_volume_slots'] == 2 and heart_identity['source_eligible_volume_slots'] == 1 and
          heart_identity['prepared_volume_slots'] == 1 and heart_identity['source_or_preparation_outcomes'] ==
          {'prepared_and_verified': 1, 'source_excluded': 1} and lung_cubic['source_eligible_volume_slots'] == 2 and
          lung_cubic['source_or_preparation_outcomes'] == {'preparation_failed': 1, 'prepared_and_verified': 1} and
          heart_identity['failed_recorded_pairs'] == 0 and heart_identity['checkpoint_count'] == 3,
          'T-E2.3 groups mirror the frozen aggregate fields (selected, source-eligible, prepared, outcomes, checkpoints)')
    obligations = rows_by(t3['obligations'], collection='Task06_Lung', engine=None)[0]
    check(obligations['coverage_obligation_counts'] == 'satisfied: 13; violated: 1' and
          obligations['reuse_obligation_counts'] == 'blocked: 4; requires_reextraction: 10' and
          obligations['checkpoints_without_coverage_field'] == 1 and obligations['observed_checkpoints'] == 15,
          'T-E2.3 obligations in the Table A1 format: violated coverage and a field-absent checkpoint')
    sources = {row['source_id']: row for row in t3['sources']}
    check(sources['Task02_Heart_la_010']['source_eligible'] is False and
          sources['Task02_Heart_la_010']['detailed_reason_codes'] == ['mask:foreground_fewer_than_8_voxels'] and
          sources['Task06_Lung_lung_055']['not_planned_reasons'],
          'T-E2.3 sources: ineligible source with its frozen reason code; failed preparation listed')
    # T-E2.4.
    t4 = result['T-E2.4']
    label2 = rows_by(t4['rows'], collection='Task04_Hippocampus', roi_label=2, engine='pyradiomics',
                     workflow='identity_mr')[0]
    check(label2['complete_planned'] == '1/2' and label2['status_label'] == plans.DEVELOPMENT_EXPOSED and
          label2['not_completed_reasons'] == {'not_attempted (mask:foreground_fewer_than_8_voxels)': 1},
          'T-E2.4 Hippocampus label 2: label-ineligible slot not attempted; development-exposed label')
    cubic = rows_by(t4['rows'], collection='Task04_Hippocampus', roi_label=1, engine='pyradiomics', workflow='cubic_2_mr')[0]
    check(cubic['states_svIu'] == '0/0/0/2', 'T-E2.4 Hippocampus PyRadiomics cubic: U in every slot')
    # T-E2.5.
    t5 = result['T-E2.5']
    disagreements = {(item['plan_id'], item['input_id'], item['workflow']): item for item in t5['disagreements']}
    attributed = disagreements[('E2d_heart_mirp', 'Task02_Heart_la_005', 'linear_1p5_mr')]
    check(attributed['category'] == 'predicted S / observed I' and attributed['attribution'] == analysis.CANDIDATE_DEPENDENT
          and attributed['checkpoints'][0]['observed_ambiguous_intensity_voxels'] == 3 and
          attributed['predicted_declarations_given'] is True,
          'E2-P: predicted S / observed I attributed to the candidate-dependent criterion from the checkpoint evidence')
    other = disagreements[('E2d_heart_pyradiomics', 'Task02_Heart_la_005', 'identity_mr')]
    check(other['attribution'] == 'not attributable from the checkpoint evidence' and
          any('ROI check' in text for text in other['attribution_conditions_not_met']),
          'E2-P: an observed ROI ambiguity is not attributed to the candidate-dependent criterion')
    slot = next(item for item in result['slots'] if item['plan_id'] == 'E2d_heart_mirp' and
                item['workflow'] == 'linear_1p5_mr')
    prediction = json.loads((world.repo/analysis.PREDICTIONS_FILE).read_text(encoding='utf-8'))
    entry = next(item for item in prediction['plans']['E2d_heart_mirp']['slots'] if
                 item['workflow'] == 'linear_1p5_mr' and item['input_id'] == 'Task02_Heart_la_005' and item.get('planned'))
    parsed = analysis.parse_prediction(deepcopy(entry), {'E2d_heart_mirp': {'plan_set': 'E2d', 'engine': 'mirp',
                                                                           'roi_label': 1}})
    attributed_now, _ = analysis.candidate_dependent(slot, parsed)
    shifted_entry = deepcopy(entry)
    for item in shifted_entry['prediction']['checkpoints']:
        item['declaration']['index_map'][0][3] += 0.25
    parsed = analysis.parse_prediction(shifted_entry, {'E2d_heart_mirp': {'plan_set': 'E2d', 'engine': 'mirp',
                                                                         'roi_label': 1}})
    attributed_other, reasons = analysis.candidate_dependent(slot, parsed)
    check(attributed_now and not attributed_other and any('declarations equal' in text for text in reasons),
          'E2-P: a prediction made on another declared grid is not attributed to the candidate-dependent criterion')
    violated = disagreements[('E2d_lung_pyradiomics', 'Task06_Lung_lung_016', 'cubic_2_ct')]
    check(violated['category'] == 'predicted I / observed V' and len(t5['observed_violations']) == 1 and
          t5['observed_violations'][0]['checkpoints'][0]['violating_roi_voxels'] == 2,
          'E2-P: the observed V is a disagreement and is listed individually with its evidence')
    file = t5['predictions_file']
    check(file['not_planned_slot_predictions'] == 1 and len(file['unmatched_entries']) == 1 and
          len(file['duplicate_keys']) == 1 and len(file['invalid_entries']) == 1 and len(file['inconsistent']) == 1 and
          file['memo_not_verified'] == [{'slot': ['E2a', 'mirp', 'Task06_Lung_lung_037_full', 'identity_ct', 1],
                                         'memo': 'not_verified'}],
          'E2-P file checks: not-planned, unmatched, duplicated, invalid, inconsistent and memo-not-verified entries '
          'reported')
    not_predicted = sorted(file['planned_slots_not_predicted_by_e2p'], key=lambda item: item['slot'])
    check(file['carried_over_entries'] == 20 and file['carried_over_entries_of_planned_slots'] == [] and
          not_predicted == [{'slot': ['E2a', 'mirp', 'Task02_Heart_la_029_full', 'identity_mr', 1],
                             'final_state': 'not_attempted', 'reason_code': 'predicted_to_exceed_host_memory'},
                            {'slot': ['E2a', 'mirp', 'Task06_Lung_lung_029_full', 'identity_ct', 1],
                             'final_state': 'failed', 'reason_code': 'memo_verification_failed'}],
          'E2-P layout of predict_states.py: carried-over entries counted; slots E2-P did not complete listed, '
          'memo_verification_failed among them')
    check(t5['status'] == 'evaluated' and t5['prospective']['passed'] and
          t5['prospective']['launcher_records']['run_metadata'] == 5 and
          all(item['equal'] for item in t5['prospective']['launcher_records']['records']) and
          'E2-P scoring: evaluated (E2-AN04).' in t5['footnotes'],
          'E2-P scored: committed before the first worker, unchanged, and named by every launcher record (E2-AN04)')
    items = t5['e2p_work_items']
    check(items['memo_verification_failed'] == 1 and items['final_state_and_reason'].get(
        'failed (memo_verification_failed)') == 1 and items['reason_codes_outside_the_e2p_terms'] == {} and
          items['memo']['grids_not_verified'] == 2 and items['serial_items'] == 1 and
          items['power_compromised_items'] == 1 and items['attempts'].get('2') == 1 and
          items['source_image_datatypes'].get('int16', 0) > 0 and
          items['concurrent_workers'].get('1') == 1 and items['concurrent_workers'].get('3', 0) > 0,
          'E2-P work items (descriptive): memo_verification_failed, memo grids not verified, serial and power items, '
          'attempts, concurrent workers and header data types in E2-P terms')
    la014 = [text for text in t5['footnotes'] if text.startswith('Flagged (')]
    summary_flags = {(row['plan_set'], row['collection']): row['flags'] for row in t5['summary_rows']}
    check(len(la014) == 1 and la014[0].startswith('Flagged (Task02_Heart_la_014_full (PyRadiomics, Identity)): '
                                                  'Section 3 item 1') and
          summary_flags[('E2a', 'Task02_Heart')] and not summary_flags[('E2b', 'Task02_Heart')],
          'T-E2.5 carries the Section 3 item 1 flag (la_014 x PyRadiomics) on its row and in its footnotes, and no '
          'other flag')
    missing = [tuple(item) for item in file['planned_slots_without_prediction']]
    check(('E2d', 'mirp', 'Task06_Lung_lung_016', 'identity_ct', 1) in missing and
          ('E2d', 'mirp', 'Task06_Lung_lung_016', 'linear_1p5_ct', 1) in missing and
          ('E2d', 'mirp', 'Task06_Lung_lung_016', 'cubic_2_ct', 1) in missing,
          'E2-P: missing, duplicated and invalid predictions leave their slots without a valid prediction')
    confusion = {(row['plan_id'] if 'plan_id' in row else row['plan_set'], row['collection'], row['engine'],
                  row['workflow'], row['roi_label']): row for row in t5['confusion_rows']}
    cell = confusion[('E2d', 'Task06_Lung', 'mirp', 'identity_ct', 1)]
    check(cell['N'] == 0 and cell['matrix']['no valid prediction']['satisfied'] == 1,
          'E2-P confusion: a slot without a valid prediction is outside N and shown in the matrix')
    cell = confusion[('E2a', 'Task06_Lung', 'pyradiomics', 'identity_ct', 1)]
    check(cell['N'] == 1 and cell['agree'] == 1 and cell['matrix']['satisfied'][analysis.NOT_COMPLETED] == 2,
          'E2-P confusion: slots not completed are shown and never counted as agreement')
    cell = confusion[('E2a', 'Task06_Lung', 'mirp', 'identity_ct', 1)]
    check(cell['N'] == 0 and cell['planned'] == 2 and cell['matrix']['no valid prediction']['satisfied'] == 2,
          'E2-P confusion: a completed entry whose memo is not verified and a memo_verification_failed slot give no '
          'valid prediction')
    summary = {(row['plan_set'], row['collection'], row['extent'], row['roi_label']): row for row in t5['summary_rows']}
    check(summary[('E2d', 'Task02_Heart', '10 mm', 1)]['agree'] == 4 and summary[('E2d', 'Task02_Heart', '10 mm', 1)]['N']
          == 6 and ('E2a', 'Task02_Heart', 'full volume', 1) in summary and not any(key[0] == 'all' for key in summary),
          'E2-P agreement by plan set x collection x extent x label; nothing pooled')
    heart_e2a = summary[('E2a', 'Task02_Heart', 'full volume', 1)]
    check(heart_e2a['agree'] == 5 and heart_e2a['N'] == 5 and heart_e2a['planned'] == 6 and
          heart_e2a['without_valid_prediction'] == 1 and heart_e2a['not_completed'] == 1,
          'E2-P: the slot E2-P did not complete is outside N and counted without a valid prediction')
    hippocampus = summary[('E2e_hippocampus', 'Task04_Hippocampus', 'full released volume', 1)]
    check(hippocampus['status_label'] == plans.DEVELOPMENT_EXPOSED, 'E2-P Hippocampus rows carry the development-exposed label')
    ties = {(row['plan_id'], row['input_id'], row['workflow']): row for row in result['tie_rows']}
    heart = ties[('E2b_pyradiomics', 'Task02_Heart_la_014_full', 'linear_1p5_mr')]
    check(heart['axes'][0]['P'] == 6 and heart['axes'][0]['Q'] == 5 and heart['axes_agree'] and
          heart['axes'][2]['commensurate'] is False and heart['rule_agrees_with_full_prediction'] is True,
          'tie-plane rule on a Heart full volume: 6/5 in plane, none along z, agrees with the full prediction')
    z_exact = Fraction(1.5)/Fraction(SPACING['Task02_Heart'][2])
    differing = t5['tie_plane_rule']['reconstruction_differs_from_exact']
    check(heart['axes'][2]['ratio_used'] == 'exact' and heart['axes'][2]['Q'] == z_exact.denominator and
          heart['axes'][2]['reconstruction_equals_exact'] is False and heart['axes'][0]['reconstruction_equals_exact']
          and heart['exact_ratios_compared'] == 3 and
          len([text for text in differing if text.startswith('E2b Task02_Heart_')]) == 6 and
          'E2b Task02_Heart_la_014_full (Linear 1.5 mm)' in differing and
          not any('Task06_Lung' in text or 'Hippocampus' in text for text in differing) and
          any('E2b Task02_Heart_la_014_full (Linear 1.5 mm)' in text for text in t5['footnotes']),
          'tie-plane rule (E2-AN06): the float32 1.37 mm Heart spacing gives an exact rational that the 65,536 '
          'reconstruction misses; the exact rational is used and the slots are listed in T-E2.5')
    hippo = ties[('E2e_hippocampus_label1_pyradiomics', 'Task04_Hippocampus_hippocampus_320', 'cubic_2_mr')]
    check(all(axis['P'] == 2 and axis['Q'] == 1 for axis in hippo['axes']) and hippo['axes_agree'] and
          all(axis['declared_tie_planes'] == axis['rule_tie_planes'] > 0 for axis in hippo['axes']),
          'tie-plane rule on 1-mm Hippocampus at 2 mm: every plane is a tie, as the declared grid shows')
    summary_rule = [row for row in t5['tie_plane_rule']['summary'] if row['plan_set'] == 'E2c' and
                    row['workflow'] == 'linear_1p5_ct' and row['context_mm'] == 30][0]
    check(summary_rule['axes_checked'] == summary_rule['axes_agree'] == 9 and
          summary_rule['rule_ties_and_predicted_roi_ambiguity']['rule ties, none'] == 2 and
          len(summary_rule['discordant_with_full_prediction']) == 2,
          'tie-plane rule summary: per-axis agreement; rule ties without ROI ambiguity listed as discordant')
    check(summary_rule['e2p_checks'] == 3 and summary_rule['e2p_agreement_with_roi_ambiguity'] == 1 and
          summary_rule['e2p_tie_planes_equal_analyse'] == 3 and summary_rule['rule_planes_equal_to_e2p'] ==
          summary_rule['rule_planes_compared_with_e2p'] == 3 and hippo['rule_planes_equal_to_e2p'] is True,
          "tie-plane rule: E2-P's own check summarised; the independent rule counts equal E2-P's per axis")
    identity_rule = [row for row in t5['tie_plane_rule']['summary'] if row['plan_set'] == 'E2d' and
                     row['collection'] == 'Task02_Heart' and row['workflow'] == 'identity_mr'][0]
    check(identity_rule['discordant_with_observed_report'] == ['Task02_Heart_la_005'] and
          identity_rule['discordant_with_full_prediction'] == [],
          'tie-plane rule summary: an observed ROI ambiguity without any tie plane is listed against the report')
    check(t5['predictions_file']['commit_check']['committed_before_first_worker'] is True,
          'E2-P commit check carried into T-E2.5')
    record = result['record']
    check(record['plan_sets']['E2e_prostate']['state'] == 'pre-specified, not executed (preparation_stopped)' and
          record['plan_sets_without_index'][0]['protocol_denominator'].startswith('12 x') and
          record['plan_sets_without_index'][0]['not_executed_reason'] == 'preparation_stopped' and
          record['not_executed'] == {'E2e_prostate': 'preparation_stopped'},
          'a plan set without an index is reported as pre-specified, not executed, with the reason given by '
          '--not-executed and its protocol denominator (E2-AN03)')
    check(record['interrupted_runs_confirmed'] == ['E2a_lung_pyradiomics'] and
          record['plan_sets']['E2a']['run_interrupted'] is True and
          record['plan_sets']['E2b']['run_interrupted'] is False and record['plan_sets']['E2b']['attempts'] == ['first']
          and record['plan_sets']['E2b']['state'] == 'planned' and record['slots_by_attempt'].get('first', 0) > 0,
          'interrupted run confirmation recorded; attempts and the run_interrupted label per set')
    check(record['readings']['readings_sha256'] == analysis.readings_sha256() and
          record['readings']['entries'] == [reading['id'] for reading in analysis.ANALYSIS_READINGS] and
          record['readings']['binding']['passed'] is True and record['e2p_scoring']['status'] == 'evaluated' and
          bool(record['cutoff']['utc']) and record['files_not_parsed'] == [],
          'analysis record: the readings and their binding (PF-02), the E2-P scoring status, the cut-off')
    launchers = record['launcher_run_records']
    check(launchers['E2a']['attempts'][0]['present'] is False and launchers['E2a']['agree'] is None and
          launchers['E2b']['attempts'][0]['present'] is True and launchers['E2b']['attempts'][0]['agree'] is None and
          launchers['E2b']['attempts'][0]['predictions_sha256'] == world.predictions_sha and
          launchers['E2b']['table'] == 'T-E2.2',
          'launcher run records read per attempt; without final-state tallies nothing is compared')
    print('--- 3. outputs', flush=True)
    texts = {path.name: path.read_text(encoding='utf-8') for path in output.iterdir()
             if path.suffix in ('.json', '.csv', '.md', '.txt')}
    check(all(LABEL in text for text in texts.values()), f'every text output carries the label ({len(texts)} files)')
    check(not any(analysis.PATH_PATTERN.search(text) for text in texts.values()) and
          not any(str(scratch).replace('\\', '/') in text.replace('\\', '/') for text in texts.values()),
          'no output holds a path')
    def csv_footnotes(text):
        lines, tail = text.rstrip('\n').splitlines(), []
        while lines and lines[-1].startswith('# '):
            tail.insert(0, lines.pop())
        return tail
    check(all(csv_footnotes(text)[:1] == [f'# {LABEL}'] for name, text in texts.items() if name.endswith('.csv')) and
          csv_footnotes(texts['T-E2.1.csv']) == [f'# {LABEL}'] and
          all(csv_footnotes(texts[name]) == [f'# {LABEL}', '# E2-P scoring: evaluated']
              for name in ('T-E2.5.csv', 'T-E2.5_confusion.csv', 'T-E2.5_disagreements.csv')),
          'every CSV ends with the label footnote; the T-E2.5 CSVs add the E2-P scoring status')
    rows = list(csv.DictReader([line for line in texts['E2_slots.csv'].splitlines() if not line.startswith('# ')]))
    check('attempt' in rows[0] and 'run_label' in rows[0] and
          {row['attempt'] for row in rows if row['plan_id'] == 'E2a_lung_pyradiomics'} == {'first'} and
          {row['run_label'] for row in rows if row['plan_id'] == 'E2a_lung_pyradiomics'} == {'run_interrupted'} and
          {row['run_label'] for row in rows if row['plan_id'] == 'E2b_mirp'} == {''},
          'E2_slots.csv: the attempt and the run label of every slot')
    markdown = texts['E2_tables.md']
    check('| **Collection** | **Engine** | **Workflow** | **Complete / planned** | **Exact / complete** | **S/V/I/U** | '
          '**Not completed** | **E2-P agreement** |' in markdown and 'Coverage obligation counts' in markdown and
          'development-exposed' in markdown and 'T-E2.5' in markdown,
          'E2_tables.md: Table 3 and Table A1 formats, development-exposed label, T-E2.5')
    check('**\\|Δf\\|/IQR vs 10 mm (median; max)**' in markdown and
          'Not completed, by final state and reason: Heart MRI PyRadiomics Identity: not_attempted (source_excluded): 1'
          in markdown and 'Observed V, each a sampling violation' in markdown and 'Tie-plane rule (PyRadiomics), per' in
          markdown and 'Predictions file checks. SHA-256' in markdown and 'M4 predictions (E2-AN07): Section 7.3' in
          markdown and 'Heart MRI MIRP: la_014 (by family ivh: 1; by kind signed_zero: 1)' in markdown,
          'E2_tables.md: escaped bars, Table 3 reasons, disagreements, observed V, tie-plane summary, file checks')
    check(f'≤ {bound} |' in markdown and '**Flagged sources**' in markdown and '**M4 voxels**' in markdown and
          '**P/Q differs from the exact rational**' in markdown and
          'E2-P work items (E2-P terms, not the harness final states; descriptive):' in markdown and
          'memo_verification_failed: 1;' in markdown and
          'completed entries with a memo not shown verified: 1' in markdown and
          'launcher records naming its SHA-256: 10/10' in markdown and
          'E2e_prostate (12 x the training pairs of the downloaded dataset.json; reason preparation_stopped)' in markdown
          and 'Agreement, confusion and disagreements:' not in markdown,
          'E2_tables.md: the 10-mm M4 upper bound marked, flagged sources, the exact-rational column, the E2-P work '
          'items, the memo and launcher file checks, the reason of a set not executed')
    tables_ok = True
    block = []
    for line in markdown.splitlines()+['']:
        if line.startswith('|'):
            block.append(line.replace('\\|', ''))
        elif block:
            tables_ok &= len({row.count('|') for row in block}) == 1
            block = []
    check(tables_ok, 'E2_tables.md: every table row has the column count of its header')
    check(all(json.loads(texts[name])['label'] == LABEL for name in texts if name.endswith('.json')),
          'every JSON output has the label field')
    figure = result['figure']
    check(figure is not None and abs(figure['width_mm']-174.) < 0.01 and figure['minimum_font_pt_measured'] >= 8 and
          not figure['mathtext_labels'] and figure['height_mm'] <= figure['maximum_height_mm'] and
          (output/'F-E2.pdf').stat().st_size > 0 and (output/'F-E2.png').stat().st_size > 0,
          f"F-E2: 174 mm wide, {figure and figure['height_mm']:.1f} mm high, smallest text "
          f"{figure and figure['minimum_font_pt_measured']} pt")
    check(texts['F-E2_caption.txt'].startswith(LABEL), 'F-E2 caption starts with the label')
    hashes = json.loads(texts['analysis_record.json'])['outputs_sha256']
    check(all(analysis.sha256_file(output/name) == value for name, value in hashes.items()) and
          set(hashes) == set(files)-{'analysis_record.json'}, 'analysis record lists the SHA-256 of every other output')
    expect_error(lambda: analysis.run_analysis(world.inputs(), output), 'already exists',
                 'an existing output folder is refused')
    return world


# ---------------------------------------------------------------- 4. refusals

def tampered(world, scratch, name, change):
    copy = scratch/'tamper'/name
    shutil.copytree(world.base, copy)
    clone = object.__new__(World)
    clone.__dict__.update(world.__dict__)
    clone.base, clone.repo, clone.revpriv = copy, copy/'repo', copy/'revpriv'
    change(clone)
    return clone


def part_refusals(world, scratch):
    print('--- 4. refusals', flush=True)

    def run(clone, **options):
        return analysis.run_analysis(clone.inputs(**options), clone.base/'out'/'E2_analysis', make_figure=False)

    def vector(clone):
        path = clone.revpriv/'E2b'/'vectors'/'E2b_pyradiomics'/'00000.json'
        path.write_bytes(path.read_bytes().replace(b'"audited"', b'"audited" '))
    expect_error(lambda: run(tampered(world, scratch, 'vector', vector)), 'differs from its ledger SHA-256',
                 'a tampered vector is refused')

    def slots(clone):
        path = clone.repo/RESULTS/'E2b'/'E2b_mirp'/'planned_slots.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data[0]['order'] = 'BA' if data[0]['order'] == 'AB' else 'AB'
        write_json(path, data)
    expect_error(lambda: run(tampered(world, scratch, 'slots', slots)), 'planned_slots.json differs',
                 'a tampered planned-slot ledger is refused')

    def not_planned(clone):
        path = clone.repo/RESULTS/'E2d'/'plans'/'E2d_not_planned.json'
        path.write_bytes(path.read_bytes().replace(b'source_excluded', b'source_excludes'))
    expect_error(lambda: run(tampered(world, scratch, 'not_planned', not_planned)), 'differs from the SHA-256',
                 'a not-planned record that differs from its index is refused')

    def gate(clone):
        path = clone.repo/RESULTS/'E0b'/'gate.json'
        path.write_bytes(path.read_bytes()+b'\n')
    expect_error(lambda: run(tampered(world, scratch, 'gate', gate)), 'E0b gate record differs',
                 'an E0b gate record that differs from its SHA-256 is refused')

    def label(clone):
        path = clone.repo/RESULTS/'E2e'/'E2e_hippocampus_label2_mirp'/'run_metadata.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data['revision']['options']['label'] = 1
        write_json(path, data)
    expect_error(lambda: run(tampered(world, scratch, 'label', label)), 'another ROI label',
                 'a run with another ROI label than its run settings is refused')
    expect_error(lambda: run(tampered(world, scratch, 'totals', lambda clone: None), expected={'expected_totals': {
        'E2a': (99, None)}}), 'denominators differ', 'denominators other than the expected ones are refused')

    def predictions(clone):
        write_json(clone.repo/analysis.PREDICTIONS_FILE, {'schema': 'x', 'entries': []})
    clone = tampered(world, scratch, 'predictions', predictions)
    result = run(clone)
    t5 = result['T-E2.5']
    check(t5['predictions_file']['schema_valid'] is False and t5['confusion_rows'] == [] and
          t5['status'] == 'not evaluable: predictions file does not follow the schema' and
          any('not evaluable' in text for text in t5['footnotes']),
          'an invalid predictions file leaves E2-P not evaluable without stopping the analysis')

    def unparseable(clone):
        (clone.repo/analysis.PREDICTIONS_FILE).write_bytes(b'{"schema": ')
    clone = tampered(world, scratch, 'unparseable', unparseable)
    result = run(clone)
    check(result['record']['files_not_parsed'] == [analysis.PREDICTIONS_FILE] and
          result['T-E2.5']['status'] == 'not evaluable: predictions file cannot be parsed' and
          result['T-E2.5']['confusion_rows'] == [] and
          any('cannot be parsed' in text for text in result['T-E2.5']['footnotes']),
          'a predictions file that cannot be parsed is listed (AF-02) and leaves E2-P not evaluable')

    def other_sha(clone):
        path = clone.repo/RESULTS/'E2b'/'E2b_run'/'run_metadata.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data['predictions']['sha256'] = 'f'*64
        write_json(path, data)
    clone = tampered(world, scratch, 'launcher_predictions_sha', other_sha)
    result = run(clone)
    t5 = result['T-E2.5']
    markdown = (clone.base/'out'/'E2_analysis'/'E2_tables.md').read_text(encoding='utf-8')
    check(t5['status'] == analysis.NOT_PROSPECTIVE and t5['summary_rows'] == [] and t5['disagreements'] == [] and
          all(row['e2p_agreement'] == 'not evaluable' for row in result['T-E2.3']['rows']) and
          any('records another SHA-256 of predictions.json' in text for text in t5['footnotes']) and
          t5['tie_plane_rule']['slots'] > 0 and len(t5['observed_violations']) == 1 and
          t5['observed_violations'][0]['predicted_state'] is None and
          f'Agreement, confusion and disagreements: {analysis.NOT_PROSPECTIVE}.' in markdown,
          'a launcher record naming another predictions SHA-256: E2-P not shown prospective and not scored; the '
          'tie-plane check and the observed V are still reported (E2-AN04)')

    def retry_folder(clone):
        (clone.repo/RESULTS/'E2b'/'E2b_mirp_technical_retry_1').mkdir()
    clone = tampered(world, scratch, 'retry_folder', retry_folder)
    result = run(clone)
    markdown = (clone.base/'out'/'E2_analysis'/'E2_tables.md').read_text(encoding='utf-8')
    check(result['record']['folders_not_analysed'] == ['E2b/E2b_mirp_technical_retry_1'] and
          'E2b/E2b_mirp_technical_retry_1' in markdown,
          'a folder that is neither a plan run nor a launcher attempt of a set is listed and not analysed')

    def retry(clone):
        """E2b PyRadiomics: the first attempt holds the ledger rows of slots 1 and 2 and the start of slot 3; technical
        retry 1 holds the rows of slots 2 and 3, with its vectors and its launcher records."""
        first = clone.repo/RESULTS/'E2b'/'E2b_pyradiomics'
        starts = [json.loads(line) for line in (first/'attempt_starts.jsonl').read_text(encoding='utf-8').splitlines()]
        cases = [json.loads(line) for line in (first/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
        write_lines(first/'attempt_starts.jsonl', [row for row in starts if row['slot'] in (1, 2, 3)])
        summary = json.loads((first/'summary.json').read_text(encoding='utf-8'))
        write_json(first/'summary.json', dict(summary, records_sha256=write_lines(
            first/'cases.jsonl', [row for row in cases if row['slot'] in (1, 2)])))
        second = clone.repo/RESULTS/'E2b'/'E2b_technical_retry_1'/'E2b_pyradiomics'
        for name in ('run_metadata.json', 'planned_slots.json'):
            write_bytes(second/name, (first/name).read_bytes())
        write_lines(second/'attempt_starts.jsonl', [row for row in starts if row['slot'] in (2, 3)])
        write_json(second/'summary.json', dict(summary, records_sha256=write_lines(
            second/'cases.jsonl', [row for row in cases if row['slot'] in (2, 3)])))
        vectors = clone.revpriv/'E2b'/'vectors'/'E2b_pyradiomics'
        target = clone.revpriv/'E2b'/'technical_retry_1'/'vectors'/'E2b_pyradiomics'
        for row in cases:
            if row['slot'] in (2, 3):
                write_bytes(target/row['native_vectors']['file'], (vectors/row['native_vectors']['file']).read_bytes())
        clone.write_launcher('E2b', attempt='technical_retry_1')
    clone = tampered(world, scratch, 'technical_retry', retry)
    result = run(clone)
    by_slot = {slot['harness_slot']: slot for slot in result['slots'] if slot['plan_id'] == 'E2b_pyradiomics'}
    rows = list(csv.DictReader([line for line in (clone.base/'out'/'E2_analysis'/'E2_slots.csv').read_text(
        encoding='utf-8').splitlines() if not line.startswith('# ')]))
    attempts = {int(row['harness_slot']): row['attempt'] for row in rows if row['plan_id'] == 'E2b_pyradiomics'}
    run_record = result['record']['runs']['E2b_pyradiomics']
    check([by_slot[number]['final_state'] for number in range(6)] ==
          ['unstarted', 'completed', 'completed', 'completed', 'unstarted', 'unstarted'] and
          [by_slot[number]['attempt'] for number in (1, 2, 3)] == ['first', 'first', 'technical_retry_1'] and
          by_slot[0]['reason_code'] == 'not_started' and attempts[2] == 'first' and attempts[3] == 'technical_retry_1'
          and [value['recorded'] for value in run_record['attempts']] == [2, 2] and
          result['record']['plan_sets']['E2b']['attempts'] == ['first', 'technical_retry_1'] and
          result['record']['folders_not_analysed'] == [] and result['T-E2.5']['status'] == 'evaluated' and
          any(text.startswith('Slots whose ledger row or attempt start comes from a technical retry') and
              'E2b technical_retry_1: 1' in text for text in result['T-E2.2']['footnotes']),
          'technical retry (E2-AN02): the earliest attempt with a ledger row gives the record of a slot, a slot without '
          'one in the first attempt takes it from the retry; the attempt is in E2_slots.csv and in the footnotes')

    def retry_running(clone):
        retry(clone)
        (clone.repo/RESULTS/'E2b'/'E2b_technical_retry_1'/'run'/'run_record.json').unlink()
    expect_error(lambda: run(tampered(world, scratch, 'retry_running', retry_running)), 'may still run',
                 'a technical retry without its launcher run record stops the analysis (it may still run)')

    def cut(clone):
        folder = clone.repo/RESULTS/'E2a'/'E2a_heart_pyradiomics'
        lines = (folder/'cases.jsonl').read_bytes().splitlines(keepends=True)
        (folder/'cases.jsonl').write_bytes(b''.join(lines[:-1])+lines[-1][:40])
        (folder/'summary.json').unlink()
    clone = tampered(world, scratch, 'truncated', cut)
    result = run(clone, interrupted=('E2a_lung_pyradiomics', 'E2a_heart_pyradiomics'))
    heart = {slot['harness_slot']: slot for slot in result['slots'] if slot['plan_id'] == 'E2a_heart_pyradiomics'}
    check(result['record']['runs']['E2a_heart_pyradiomics']['attempts'][0]['truncated_final_line'] == ['cases.jsonl']
          and heart[2]['final_state'] == 'started_without_record' and
          heart[2]['reason_code'] == 'attempt_start_without_ledger_row' and heart[2]['run_label'] == 'run_interrupted'
          and heart[1]['final_state'] == 'completed' and
          any('E2a_heart_pyradiomics (first): the final line of cases.jsonl was cut short' in text
              for text in result['T-E2.1']['footnotes']),
          'a ledger whose final line was cut short (E2-AN02): the line is not used, its slot is started_without_record '
          'and a footnote says so')

    def damaged(clone):
        folder = clone.repo/RESULTS/'E2a'/'E2a_heart_mirp'
        lines = (folder/'cases.jsonl').read_bytes().splitlines(keepends=True)
        lines[0] = lines[0][:30]+b'\n'
        (folder/'cases.jsonl').write_bytes(b''.join(lines))
    clone = tampered(world, scratch, 'damaged', damaged)
    expect_error(lambda: run(clone), 'is not the final line',
                 'a damaged ledger line before the final one stops the analysis (E2-AN02)')
    check(not (clone.base/'out').exists(), 'nothing is written when the analysis stops on a damaged line')

    counts = {'completed': 8, 'failed': 0, 'timeout': 1, 'started_without_record': 1, 'unstarted': 1, 'not_attempted': 1,
              'not_constructible': 0}

    def launcher(values):
        def change(clone):
            clone.write_launcher('E2a', interrupted='code_changed_during_run', exit='interrupted',
                                 final_state_counts=values)
        return change
    clone = tampered(world, scratch, 'launcher_record', launcher(counts))
    result = analysis.run_analysis(clone.inputs(interrupted=()), clone.base/'out'/'E2_analysis', make_figure=False)
    record = result['record']['launcher_run_records']
    unstarted = [slot for slot in result['slots'] if slot['plan_id'] == 'E2a_lung_pyradiomics' and
                 slot['final_state'] == 'unstarted']
    check(record['E2a']['attempts'][0]['present'] and record['E2a']['attempts'][0]['agree'] is True and
          record['E2a']['attempts'][0]['basis'] == 'through_attempt' and record['E2a']['agree'] is True and
          record['E2a']['attempts'][0]['interrupted'] == 'code_changed_during_run' and
          record['E2b']['attempts'][0]['present'] is True and result['record']['folders_not_analysed'] == [] and
          result['record']['interrupted_runs_confirmed'] == ['E2a_lung_pyradiomics'] and len(unstarted) == 1 and
          unstarted[0]['reason_code'] == 'code_changed_during_run' and
          all(slot['run_label'] == 'run_interrupted' for slot in result['slots'] if slot['plan_set'] == 'E2a'
              and slot['harness_slot'] is not None) and result['T-E2.5']['status'] == 'evaluated',
          "the launcher's run record confirms that the controllers ended; its folder is not listed; its tallies agree; "
          'its stop reason is the reason code of the unstarted slot and the arm is run_interrupted (E2-AN01, E2-AN03)')
    clone = tampered(world, scratch, 'launcher_record_differs', launcher(dict(counts, completed=7, failed=1)))
    result = analysis.run_analysis(clone.inputs(interrupted=()), clone.base/'out'/'E2_analysis', make_figure=False)
    check(result['record']['launcher_run_records']['E2a']['agree'] is False and
          any(text.startswith('The final-state tallies of the launcher run record of E2a (first) differ from this '
                              'analysis (launcher vs analysis: completed 7 vs 8; failed 1 vs 0)')
              for text in result['T-E2.1']['footnotes']),
          "final-state tallies that differ from the launcher's run record are named in a T-E2.1 footnote (E2-AN01)")
    fabricated = [{'plan_set': 'E2b', 'final_state': 'completed', '_attempt_states': [None, ('completed', None)]},
                  {'plan_set': 'E2b', 'final_state': 'completed',
                   '_attempt_states': [('started_without_record', 'attempt_start_without_ledger_row'),
                                       ('completed', None)]},
                  {'plan_set': 'E2b', 'final_state': 'failed', '_attempt_states': [('failed', 'memory_cap'), None]},
                  {'plan_set': 'E2b', 'final_state': 'not_attempted', '_attempt_states': None}]
    compared = analysis.launcher_comparison({'E2b': {'index': {'plans': []}, 'launchers': [
        {'present': True, 'final_state_counts': {'failed': 1, 'started_without_record': 1, 'unstarted': 1,
                                                 'not_attempted': 1}},
        {'present': True, 'final_state_counts': {'completed': 2, 'failed': 1, 'not_attempted': 1},
         'attempt_final_state_counts': {'completed': 2, 'unstarted': 1, 'not_attempted': 1}},
        {'present': True, 'final_state_counts': {'completed': 3, 'not_attempted': 1},
         'attempt_final_state_counts': {'completed': 3, 'not_attempted': 1}},
        {'present': False}]}}, fabricated)['E2b']
    check([value['agree'] for value in compared['attempts']] == [True, True, False, None] and
          [value['attempt_alone_agree'] for value in compared['attempts']] == [None, True, False, None] and
          [value['basis'] for value in compared['attempts']] == ['through_attempt']*3+[None] and
          compared['agree'] is False and
          compared['attempts'][1]['analysis_final_state_counts_through_attempt']['completed'] == 2,
          'launcher tallies: final_state_counts against the precedence through each attempt, attempt_final_state_counts '
          'against the attempt alone for information (E2-AN01)')

    def launcher_running(clone):
        (clone.repo/RESULTS/'E2b'/'E2b_run'/'run_record.json').unlink()
    clone = tampered(world, scratch, 'launcher_running', launcher_running)
    expect_error(lambda: run(clone), 'may still run',
                 'a launcher folder without its run record stops the analysis (the launcher may still run)')
    result = run(clone, interrupted=('E2a_lung_pyradiomics', 'E2b_pyradiomics', 'E2b_mirp'))
    check(result['record']['launcher_run_records']['E2b']['attempts'][0]['present'] is False and
          result['record']['launcher_run_records']['E2b']['attempts'][0]['metadata_present'] is True,
          'naming every created plan of that set with --interrupted-run lets the analysis proceed')

    def not_started(clone):
        for path in list((clone.repo/RESULTS/'E2e').iterdir()):
            if path.is_dir() and path.name.startswith('E2e_hippocampus_'):
                shutil.rmtree(path)
    clone = tampered(world, scratch, 'not_started', not_started)
    cutoff = datetime(2027, 1, 12, 23, 0, tzinfo=timezone.utc)
    expect_error(lambda: clone.inputs(now=datetime(2027, 1, 1, tzinfo=timezone.utc), cutoff=cutoff), 'has not passed',
                 'a plan set with a plan index but no attempt stops the analysis before the cut-off (E2-AN03)')
    result = run(clone, now=datetime(2027, 1, 13, tzinfo=timezone.utc), cutoff=cutoff)
    hippocampus = [slot for slot in result['slots'] if slot['plan_set'] == 'E2e_hippocampus' and
                   slot['harness_slot'] is not None]
    check(result['record']['plan_sets']['E2e_hippocampus']['state'] == analysis.NOT_EXECUTED_TIME and hippocampus and
          all(slot['final_state'] == 'unstarted' and slot['reason_code'] == 'not_executed_time' for slot in hippocampus)
          and result['record']['cutoff']['plan_sets_not_executed_time'] == ['E2e_hippocampus'] and
          any(text.startswith(f'E2e_hippocampus: {analysis.NOT_EXECUTED_TIME}') for text in result['T-E2.4']['footnotes']),
          'after the cut-off, a plan set never started is pre-specified, not executed (time), every planned slot '
          'unstarted (not_executed_time) (E2-AN03)')

    expect_error(lambda: world.inputs(not_executed={}), 'needs its reason',
                 'a plan set without a plan index needs its reason with --not-executed (E2-AN03)')
    expect_error(lambda: world.inputs(not_executed={'E2e_prostate': 'preparation_stopped', 'E2b': 'time'}),
                 'has a plan index', '--not-executed for a plan set with a plan index is refused (E2-AN03)')
    expect_error(lambda: world.inputs(not_executed={'E2e_prostate': 'Not a code'}), 'needs a reason code',
                 '--not-executed needs a reason code')
    expect_error(lambda: analysis.run_analysis(world.inputs(bound=False), scratch/'unbound'/'E2_analysis',
                                               make_figure=False),
                 'are not bound before execution', 'readings not bound before the first E2 worker stop the analysis (PF-02)')
    check(not (scratch/'unbound').exists(), 'nothing is written when the readings are not bound')
    writer = analysis.write_csv

    def broken(path, rows, columns, notes=()):
        if Path(path).name == 'T-E2.3.csv':
            raise analysis.AnalysisError('fabricated failure while writing T-E2.3.csv')
        return writer(path, rows, columns, notes)
    analysis.write_csv = broken
    try:
        expect_error(lambda: analysis.run_analysis(world.inputs(), scratch/'broken'/'E2_analysis', make_figure=False),
                     'fabricated failure', 'an exception while the outputs are written stops the analysis')
    finally:
        analysis.write_csv = writer
    check((scratch/'broken').is_dir() and not any((scratch/'broken').iterdir()),
          'the staging folder is removed and nothing is published after an exception')

    def nothing_planned(clone):
        for path in list((clone.repo/RESULTS).rglob('*_plan_index.json')):
            path.unlink()
        write_json(clone.repo/RESULTS/'E2c'/'prepare_record.json', {'outcome': 'stopped',
                                                                   'stop': 'frozen_10mm_replication_differs'})
    clone = tampered(world, scratch, 'nothing_planned', nothing_planned)
    result = analysis.run_analysis(clone.inputs(interrupted=(), not_executed={name: 'preparation_stopped'
                                                                              for name in plans.PLAN_SETS}),
                                   clone.base/'out'/'E2_analysis')
    record = result['record']
    missing = {entry['plan_set']: entry for entry in record['plan_sets_without_index']}
    markdown = (clone.base/'out'/'E2_analysis'/'E2_tables.md').read_text(encoding='utf-8')
    check(record['intention_to_evaluate_slots'] == 0 and set(missing) == set(plans.PLAN_SETS) and
          missing['E2c']['preparation_outcome'] == 'stopped' and result['figure'] is None and
          'pre-specified, not executed' in markdown and
          'E2c (96 slots; reason preparation_stopped, preparation outcome stopped)' in markdown and
          record['plan_sets']['E2c']['state'] == 'pre-specified, not executed (preparation_stopped)',
          'no plan index at all: every set reported as pre-specified, not executed, with its reason, its denominator and '
          'the E2c preparation outcome')
    shutil.rmtree(scratch/'tamper')


# ---------------------------------------------------------------- 5. interpreter gate and hygiene

def part_gate(scratch):
    print('--- 5. interpreter gate and hygiene', flush=True)
    folder = scratch/'gate'
    folder.mkdir()
    copy = folder/'e2_analysis.py'
    shutil.copy2(HERE/'analysis'/'e2_analysis.py', copy)
    # -B is kept so that the child writes no bytecode anywhere; the missing PYTHONDONTWRITEBYTECODE must refuse it.
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(copy), '--roots', 'x'], cwd=str(folder),
                             env=environment, capture_output=True, text=True, encoding='utf-8', timeout=120)
    check(process.returncode == 2 and '"interpreter"' in process.stdout and 'PYTHONDONTWRITEBYTECODE=1' in process.stdout
          and not any(folder.rglob('__pycache__')),
          'the analysis refuses before any import without PYTHONDONTWRITEBYTECODE=1 (copy outside the repository)')
    flags = type('Flags', (), {'isolated': 1, 'dont_write_bytecode': 1, 'utf8_mode': 1})()
    check(analysis.interpreter_unmet(flags, {'PYTHONDONTWRITEBYTECODE': '1'}) == [], 'interpreter gate: compliant flags pass')
    flags.dont_write_bytecode = 0
    flags.utf8_mode = 0
    check(analysis.interpreter_unmet(flags, {}) == ['-B', '-X utf8', 'PYTHONDONTWRITEBYTECODE=1'],
          'interpreter gate: missing -B, -X utf8 and PYTHONDONTWRITEBYTECODE are reported')


E2_RESULT_PATHS = ('E2a', 'E2b', 'E2c', 'E2d', 'E2e', 'E2P', 'E2_analysis', 'E2_analysis.staging')


def e2_results_listing():
    """Entries of the E2 result folders (other experiments may write their own folders while this test runs)."""
    base = ROOT/RESULTS
    return sorted(path.relative_to(ROOT).as_posix() for name in E2_RESULT_PATHS
                  for path in ([base/name] if (base/name).exists() else []) + list((base/name).rglob('*')))


def hygiene(before):
    caches = [path.relative_to(ROOT).as_posix() for folder in ('scripts', 'radaccord', 'software')
              for path in (ROOT/folder).rglob('__pycache__')]
    caches += [path.name for path in ROOT.glob('__pycache__')]
    check(not caches, f'no __pycache__ in the repository ({caches[:3]})')
    check(e2_results_listing() == before, 'nothing written to the E2 result folders of the repository')
    code = [(HERE/'analysis'/'e2_analysis.py').read_text(encoding='utf-8'),
            (HERE/'selftest_e2_analysis.py').read_text(encoding='utf-8')]
    # The local folders are taken from this machine at run time, so that none is written into the code.
    markers = {str(location) for location in (ROOT, ROOT.parent, Path.home())}
    markers |= {marker.replace('\\', '/') for marker in markers}
    email = re.compile(r'\b[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+(?:com|org|net|edu|io)\b')
    check(not any(marker in text for marker in markers for text in code) and not any(email.search(text) for text in code),
          'no local folder or e-mail address in the E2 analysis code')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', type=Path, help='the private roots manifest (only REVPRIV is read from it)')
    args = parser.parse_args()
    revpriv = Path(json.loads(args.roots.read_text(encoding='utf-8'))['roots']['REVPRIV']) if args.roots else ROOT.parent
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    scratch = (revpriv/'selftest'/f'e2_analysis_{stamp}').resolve()
    if ROOT in scratch.parents or scratch.exists():
        raise SystemExit('The self-test folder must be new and outside the repository.')
    scratch.mkdir(parents=True)
    if os.name == 'nt':
        # Decision 6: the self-test may mark its own scratch folder not content-indexed (files created in it inherit
        # the attribute), so that the indexer holds no lock on the fabricated files it copies and removes.
        subprocess.run(['attrib', '+I', str(scratch)], capture_output=True, check=False, timeout=60)
    before = e2_results_listing()
    part_units(scratch)
    world = part_world(scratch)
    part_refusals(world, scratch)
    part_gate(scratch)
    hygiene(before)
    print(json.dumps({'passed': len(PASSED), 'failed': len(FAILURES), 'scratch_folder_name': scratch.name}, indent=1))
    if FAILURES:
        print('FAILED:', *FAILURES, sep='\n  ')
        raise SystemExit(1)


if __name__ == '__main__':
    main()
