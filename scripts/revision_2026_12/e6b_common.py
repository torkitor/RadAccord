"""Shared definitions of experiment E6b (REVISION_PROTOCOL.md Section 11.2); standard library at import time.

The launcher (run_e6b.py), the MIRP worker (ENV_HIST_241 and ENV_HIST_242), the PyRadiomics worker
(ENV_PYR) and the analysis (ENV_TOOLS) import this module, so the obliquity cases, the unit list, the
identity specification, the code files whose SHA-256 values bind a run, the final states and the
checks of public outputs are defined once. Nothing here opens an image; NumPy is imported only inside
arrays_bitwise_equal(), which the workers call.
"""
import ast
import hashlib
import json
import math
from pathlib import Path
import re

EXPERIMENT = 'E6b'
PROTOCOL_ID = 'radaccord-revision-2026-12'
PROTOCOL_SECTION = '11.2'
LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
# Section 0.2: where space allows, the label continues with this text (freeze hash filled in by label_full()).
LABEL_CONTINUATION = ('(designed after peer review and after the frozen results were known; prespecified in the '
                      'revision protocol, SHA-256 {freeze_sha256}, before its own execution; author-run)')
REPORTING_LABEL = ('Constructed propagation scenario for a documented, corrected defect; not an incident analysis '
                   'or an estimate of how often such pipelines occur.')
NEGATIVE_RESULT_WORDING = 'the displaced affine did not propagate to features in this construction'
THRESHOLD_IQR_FRACTION = 0.10
# position_atol_mm of the frozen identity declaration: an export whose corner error exceeds it is displaced.
POSITION_ATOL_MM = 1e-4

# Section 1.5 items 3 and 4: one native thread; 300 s per complete subprocess for each E6 export.
TIMEOUT_SECONDS = 300
THREAD_VARIABLES = ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                    'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS')

VERSIONS = (('2.4.1', 'ENV_HIST_241'), ('2.4.2', 'ENV_HIST_242'))
PYRADIOMICS_ENVIRONMENT = 'ENV_PYR'
ANALYSIS_ENVIRONMENT = 'ENV_TOOLS'
ENVIRONMENTS = ('ENV_HIST_241', 'ENV_HIST_242', 'ENV_PYR', 'ENV_TOOLS')
Z_DEGREES = (0, 2, 5, 10, 20)
THREE_AXIS_RADIANS = (0.23, -0.17, 0.31)

FROZEN_SCRIPT = 'scripts/reproduce_mirp_nifti_regression.py'
FROZEN_SCRIPT_SHA256 = '7d7ce0ec09978a29c31042c78f3949dd8a08930a3b317774d3a4db97209ea6fb'
OPERATORS_SHA256 = 'fe2ee69516be4f3abd265ea5f5d199ef97397f9dec222173f778fabfe66eb8b7'
STORED_REGRESSION_RECORD = 'results/mirp_nifti_regression/{version}.json'
# Section 2 and revision_protocol.json (writer_regression_records): the stored records are verified before use.
STORED_REGRESSION_RECORD_SHA256 = {'2.4.1': '3ebdb595ecf4676f3ea41eeb3af95d53ae6c14abd21b97f2ad3569b85e917f33',
                                   '2.4.2': '86a18030ca12ac1fc46c44fd4d9d7c6f15d0c0ecb64ae335f120ea41cc5238f4'}
CODE_DIRECTORY = 'scripts/revision_2026_12'
# Section 1.4: the files the run executes. Their SHA-256 values go into the plan before the first worker; each
# worker and the launcher (before every stage and after the last) verify them, and the run stops on a change.
RUN_CODE_FILES = tuple(f'{CODE_DIRECTORY}/{name}' for name in (
    'run_e6b.py', 'e6b_common.py', 'e6b_mirp_worker.py', 'e6b_pyradiomics_worker.py', 'preflight.py',
    'revision_harness.py')) + (FROZEN_SCRIPT, 'scripts/run_native_study.py')
# The analysis refuses to run (unless a deviation is declared) if these differ from the values in the plan.
ANALYSIS_CODE_FILES = (f'{CODE_DIRECTORY}/analysis/e6b_analysis.py', f'{CODE_DIRECTORY}/e6b_common.py')
# Section 1.4 code-freeze rule: these must be committed (tracked and unmodified) before E6b starts.
COMMITTED_FILES = tuple(f'{CODE_DIRECTORY}/{name}' for name in (
    'run_e6b.py', 'e6b_common.py', 'e6b_mirp_worker.py', 'e6b_pyradiomics_worker.py', 'analysis/e6b_analysis.py',
    'selftest_e6b.py', 'preflight.py', 'revision_harness.py'))
COVERAGE_PLAN = 'protocol/prospective_operational/coverage_plan.json'
COVERAGE_PLAN_SHA256 = '5cb2e34b41c2217f8dea91ddabd411f05478702b75222d530319826f0003a983'
PRIVATE_MANIFEST_SHA256 = 'da4341633c9b21487052f51130d14b735637d4f066d50b88adde74cef4b1b6b3'
REVISION_PROTOCOL_JSON = 'protocol/revision_2026-12/revision_protocol.json'
E6A_COMPARISON = 'results/revision_2026_12/E6a/comparison.json'
HEART_COLLECTION = 'Task02_Heart'
PYRADIOMICS_WORKFLOW = 'identity_mr'
EXPECTED_HEART_SOURCES = 12
EXPECTED_PYRADIOMICS_FEATURES = 107
LABEL_VALUE = 1

STATES = ('completed', 'failed', 'timeout', 'started_without_record', 'unstarted', 'not_attempted',
          'not_constructible')
WORKER_STATES = ('completed', 'failed', 'not_constructible')
EXPORT_STAGES = ('mirp_export', 'pyradiomics_mapped')
SOURCE_STAGES = ('pyradiomics_source',)
STAGE_SCRIPTS = {'mirp_export': 'e6b_mirp_worker.py', 'pyradiomics_mapped': 'e6b_pyradiomics_worker.py',
                 'pyradiomics_source': 'e6b_pyradiomics_worker.py'}
STAGE_RECORDS = {'mirp_export': 'mirp_record.json', 'pyradiomics_mapped': 'pyradiomics_record.json',
                 'pyradiomics_source': 'pyradiomics_record.json'}

PLAN_SCHEMA = 'radaccord-revision-e6b-plan-1'
PRIVATE_PLAN_SCHEMA = 'radaccord-revision-e6b-plan-private-1'
UNIT_SCHEMA = 'radaccord-revision-e6b-unit-1'
MIRP_RECORD_SCHEMA = 'radaccord-revision-e6b-mirp-record-1'
PYRADIOMICS_RECORD_SCHEMA = 'radaccord-revision-e6b-pyradiomics-record-1'
FEATURES_SCHEMA = 'radaccord-revision-e6b-features-1'
SELFTEST_SOURCES_SCHEMA = 'radaccord-revision-e6b-selftest-sources-1'

PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/')
IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}')


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def label_full(freeze_sha256):
    """The Section 0.2 label with its continuation, for footnotes and captions where space allows."""
    return f'{LABEL} {LABEL_CONTINUATION.format(freeze_sha256=freeze_sha256)}'


def code_hashes(root, files):
    """SHA-256 of repository files, keyed by their path relative to the repository root."""
    return {relative: sha256_file(Path(root)/relative) for relative in files}


def changed_files(root, expected):
    """Files whose SHA-256 differs from the expected value; a missing file or expected value counts as changed."""
    changed = []
    for relative, value in sorted(expected.items()):
        path = Path(root)/relative
        if value is None or not path.is_file() or sha256_file(path) != value:
            changed.append(relative)
    return changed


def arrays_bitwise_equal(left, right):
    """Section 12 'exactly equal': same shape, identical NaN positions, every other value bitwise equal.

    Both arrays are compared as float64 (exact for the integer and float32 types of images), so a signed
    zero differs from an unsigned one. NumPy is imported here only, so that this module stays standard
    library at import time.
    """
    import numpy as np
    left, right = np.asarray(left, dtype=np.float64), np.asarray(right, dtype=np.float64)
    if left.shape != right.shape:
        return False
    left_nan, right_nan = np.isnan(left), np.isnan(right)
    if not np.array_equal(left_nan, right_nan):
        return False
    return bool(np.array_equal(np.ascontiguousarray(left[~left_nan]).view(np.uint64),
                               np.ascontiguousarray(right[~right_nan]).view(np.uint64)))


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def lossless(value):
    """JSON form that keeps every finite float exactly and the kind of non-finite values.

    Same encoding as revision_harness.encode_value (finite floats round-trip through repr; NaN and
    infinities become {"nonfinite": ...}); NumPy scalars and arrays are converted with tolist().
    """
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        number = float(value)
        if math.isfinite(number):
            return number
        return {'nonfinite': 'nan' if math.isnan(number) else ('inf' if number > 0 else '-inf')}
    if isinstance(value, dict):
        return {str(key): lossless(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [lossless(item) for item in value]
    if isinstance(value, Path):
        raise TypeError('Records never hold filesystem paths.')
    if hasattr(value, 'tolist'):
        return lossless(value.tolist())
    return {'unsupported_type': type(value).__name__}


def restore(value):
    """Inverse of lossless() for numbers, including revision_harness ndarray entries."""
    if isinstance(value, dict):
        if set(value) == {'nonfinite'}:
            return float(value['nonfinite'])
        if 'ndarray' in value and 'values' in value:
            return restore(value['values'])
        raise ValueError('A stored value has an unsupported type.')
    if isinstance(value, list):
        return [restore(item) for item in value]
    return value


def path_free(text):
    return PATH_PATTERN.search(text) is None


def write_json(path, value, public):
    """Write a new JSON file (never overwrite); public files must not contain absolute paths."""
    text = json.dumps(lossless(value), indent=1, sort_keys=True, allow_nan=False)+'\n'
    if public and not path_free(text):
        raise ValueError('A public E6b output would contain an absolute path.')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(text)
    return sha256_bytes(text.encode('utf-8'))


def write_json_atomic(path, value):
    """Worker records: written to a temporary name and renamed, so a killed worker leaves no partial record."""
    path = Path(path)
    data = (json.dumps(lossless(value), indent=1, sort_keys=True, allow_nan=False)+'\n').encode('utf-8')
    temporary = path.with_name(path.name+'.tmp')
    temporary.write_bytes(data)
    temporary.replace(path)
    return sha256_bytes(data)


def obliquity_cases():
    """Section 11.2: 0 (control), 2, 5, 10 and 20 degrees about world z, and the three-axis case."""
    cases = [{'case': 'z%02d' % degrees, 'kind': 'about_world_z', 'degrees_about_world_z': degrees,
              'rotation_radians': [0.0, 0.0, math.radians(degrees)]} for degrees in Z_DEGREES]
    cases.append({'case': 'xyz', 'kind': 'three_axis', 'degrees_about_world_z': None,
                  'rotation_radians': [float(value) for value in THREE_AXIS_RADIANS]})
    return cases


def case_ids():
    return [case['case'] for case in obliquity_cases()]


def version_tag(version):
    return 'mirp'+version.replace('.', '')


def planned_units(source_ids):
    """Deterministic unit order: per source (selection rank), its source extraction, then case x version."""
    units = []
    for source_id in source_ids:
        if not IDENTIFIER.fullmatch(source_id):
            raise ValueError('Source identifiers must be short public identifiers.')
        units.append({'unit': f'{source_id}.source', 'kind': 'source_extraction', 'source_id': source_id,
                      'case': None, 'rotation_radians': None, 'mirp_version': None, 'environment': None,
                      'stages': list(SOURCE_STAGES)})
        for case in obliquity_cases():
            for version, environment in VERSIONS:
                units.append({'unit': f"{source_id}.{case['case']}.{version_tag(version)}", 'kind': 'export',
                              'source_id': source_id, 'case': case['case'],
                              'rotation_radians': list(case['rotation_radians']), 'mirp_version': version,
                              'environment': environment, 'stages': list(EXPORT_STAGES)})
    for index, unit in enumerate(units):
        unit['unit_index'] = index
    return units


def identity_spec(shape):
    """The identity declaration of the frozen script (reproduce(): spec = dict(...)), for a candidate shape."""
    return dict(index_map=[[1., 0., 0., 0.], [0., 1., 0., 0.], [0., 0., 1., 0.], [0., 0., 0., 1.]],
                candidate_shape=[int(size) for size in shape], interpolation='nearest', outside_value=0.,
                output_dtype='float64', position_atol_mm=POSITION_ATOL_MM, intensity_atol=1e-4,
                index_boundary_atol=1e-9)


def frozen_identity_spec(script_text, shape):
    """Read the identity declaration from the frozen script's source text, without executing it.

    The two non-literal values are accepted only in their frozen spelling: np.eye(4).tolist() and
    list(source.data.shape).
    """
    tree = ast.parse(script_text)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'reproduce']
    if len(functions) != 1:
        raise ValueError('The frozen script does not define reproduce() once.')
    assignments = [node.value for node in ast.walk(functions[0]) if isinstance(node, ast.Assign)
                   and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'spec']
    if len(assignments) != 1:
        raise ValueError('The frozen script does not assign spec once.')
    call = assignments[0]
    if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == 'dict') or call.args:
        raise ValueError('The frozen identity declaration is not a keyword dict() call.')
    nonliteral = {'index_map': ('np.eye(4).tolist()',
                                [[1., 0., 0., 0.], [0., 1., 0., 0.], [0., 0., 1., 0.], [0., 0., 0., 1.]]),
                  'candidate_shape': ('list(source.data.shape)', [int(size) for size in shape])}
    spec = {}
    for keyword in call.keywords:
        try:
            spec[keyword.arg] = ast.literal_eval(keyword.value)
        except ValueError:
            text = ast.unparse(keyword.value)
            if keyword.arg not in nonliteral or nonliteral[keyword.arg][0] != text:
                raise ValueError('Unexpected non-literal value in the frozen identity declaration.')
            spec[keyword.arg] = nonliteral[keyword.arg][1]
    return spec


def specs_identical(left, right):
    """Equal keys, values and value types (1.0 and 1 are not accepted as the same declaration)."""
    def typed(value):
        if isinstance(value, list):
            return ['list', [typed(item) for item in value]]
        return [type(value).__name__, value]
    return left.keys() == right.keys() and all(typed(left[key]) == typed(right[key]) for key in left)


def classify_stage(timed_out, exit_code, record, unit):
    """Final state of one worker subprocess (Section 1.5 item 1); no state is inferred optimistically."""
    if timed_out:
        return 'timeout', 'worker_timeout'
    if record is None:
        return 'started_without_record', ('worker_exit_0_without_record' if exit_code == 0
                                          else 'worker_exited_without_record')
    if record.get('unit') != unit:
        return 'failed', 'worker_record_unit_mismatch'
    state, reason = record.get('state'), record.get('reason_code')
    if state == 'completed':
        return ('completed', None) if exit_code == 0 else ('failed', 'worker_record_inconsistent_with_exit_code')
    if state in ('failed', 'not_constructible'):
        return state, reason or 'unspecified'
    return 'failed', 'worker_record_without_state'


def unit_final_state(stage_states):
    """A unit is completed only if every stage completed; otherwise the first incomplete stage decides."""
    for stage, state, reason in stage_states:
        if state != 'completed':
            return state, f'{stage}:{reason}'
    return 'completed', None


def derive_final_states(units, attempted, ledger):
    """States of all planned units from the ledger; an interrupted run leaves started or unstarted units."""
    states = {}
    for unit in units:
        name = unit['unit']
        if name in ledger:
            states[name] = (ledger[name]['final_state'], ledger[name].get('reason_code'))
        elif name in attempted:
            states[name] = ('started_without_record', 'no_ledger_record')
        else:
            states[name] = ('unstarted', 'not_reached')
    return states
