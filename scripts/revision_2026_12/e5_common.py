"""Constants and pure helpers shared by the E5 launcher, the SPV module and the E5 analysis.

REVISION_PROTOCOL.md Section 10 (E5, standalone validation versus runtime interception). This
module uses the standard library only, so the launcher can run in any protocol interpreter.
"""
import ast
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPERIMENT = 'E5'
PROTOCOL_ID = 'radaccord-revision-2026-12'
LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
PROTOCOL_DIR = ROOT/'protocol'/'revision_2026-12'
ENGINES = {'pyradiomics': 'ENV_PYR', 'mirp': 'ENV_MIRP_B'}
# Section 10.1: hook control and seven perturbations per engine; P7 is PyRadiomics only.
PERTURBATIONS = {'pyradiomics': ('P0', 'P1a', 'P1b', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7'),
                 'mirp': ('P0', 'P1a', 'P1b', 'P2', 'P3', 'P4', 'P5', 'P6')}
# Compact grouping used only for the compact view of T-E5.1; every perturbation is also reported alone.
PERTURBATION_CLASSES = {'P0': 'hook_control', 'P1a': 'geometry', 'P6': 'geometry', 'P1b': 'roi_membership',
                        'P3': 'roi_membership', 'P4': 'roi_membership', 'P5': 'roi_membership', 'P2': 'intensity',
                        'P7': 'internal_shape_crop'}
# Section 10.4: INT is the feature-input checkpoint; MIRP's SPV is the standalone check of its native export.
INT_CHECKPOINT = {'pyradiomics': 'feature_input:original', 'mirp': 'original_feature_input'}
MIRP_EXPORT_CHECKPOINT = 'original_image_export_after_extraction'
PYRADIOMICS_INPUT_CHECKPOINTS = ('loaded_input', 'shape_dispatch')
SHAPE_DISPATCH_CHECKPOINT = 'shape_dispatch'
STATES = ('satisfied', 'violated', 'indeterminate', 'unavailable')
LETTERS = {'satisfied': 'S', 'violated': 'V', 'indeterminate': 'I', 'unavailable': 'U'}
INT_CATEGORIES = ('S', 'V', 'I', 'U', 'F')
SPV_CATEGORIES = ('S', 'V', 'I', 'U', 'G', 'F')
CATEGORY_MEANING = {
    'S': 'satisfied', 'V': 'violated', 'I': 'indeterminate', 'U': 'unavailable',
    'F': 'no verdict: the pair (INT) or the standalone check (SPV) did not complete',
    'G': 'PyRadiomics resampled SPV not used: the externalised-route gate failed'}
FINAL_STATES = ('completed', 'failed', 'timeout', 'started_without_record', 'unstarted', 'not_attempted',
                'not_constructible')
MAX_CONCURRENT_JOBS = 6
TIMEOUT_SECONDS_PER_PAIR = 300
SPV_TIMEOUT_SECONDS = 300
MIRP_FEATURE_PREFIXES = ('morph_', 'loc_', 'stat_', 'ivh_', 'ih_', 'cm_', 'rlm_', 'szm_', 'dzm_', 'ngt_', 'ngl_')
EXPECTED_FEATURE_COUNTS = {'pyradiomics': 107, 'mirp': 177}
IMPACT_THRESHOLD = 0.10
PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/|file:')
SPV_ROUTES = {'identity': 'identity_input_files', 'resampled': 'externalised_resampling'}
# Section 1.5 items 2 and 6: the first attempt writes to results/revision_2026_12/E5/ and REVPRIV/E5/; technical
# retry n writes to technical_retry_<n>/ inside both. REVPRIV/E5/ also holds the attempt lock and the records of
# refused starts, which are not evidence of an attempt.
RETRY_PREFIX = 'technical_retry_'
PRIVATE_ROOT_ENTRIES = ('attempt.lock', 'refused_starts')
# The frozen tie mechanism of the PyRadiomics resampled slots (Section 10.5, [03 Section 5]).
TIE_REASON = 'roi_crop_depends_on_ambiguous_membership'
ANALYSIS_CODE = ('scripts/revision_2026_12/analysis/e5_analysis.py', 'scripts/revision_2026_12/e5_common.py')


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def read_lines(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def read_ledger(path):
    """(records, info) of a JSON-lines ledger written record by record.

    A final line that does not parse is a write cut short when its writer ended (host restart, killed
    controller): it is not a record, and info reports it ('truncated_final_line'). Any other line that
    does not parse means a damaged ledger and raises ValueError.
    """
    text = Path(path).read_bytes().decode('utf-8', errors='replace')
    lines = text.split('\n')
    records, truncated = [], False
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except ValueError:
            if any(rest.strip() for rest in lines[index+1:]):
                raise ValueError('A ledger line other than the last one does not parse.')
            truncated = True
    return records, {'records': len(records), 'truncated_final_line': truncated}


def ledger_or_empty(path):
    """read_ledger for a ledger that may not exist (a job that never started): ([], info with present False)."""
    if not Path(path).is_file():
        return [], {'records': 0, 'truncated_final_line': False, 'present': False}
    records, info = read_ledger(path)
    return records, {**info, 'present': True}


def json_bytes(value):
    """The bytes write_json writes for value."""
    return (json.dumps(value, indent=1, sort_keys=True, allow_nan=False)+'\n').encode('utf-8')


def write_json(path, value, exclusive=True):
    """Write sorted, indented JSON; exclusive creation unless exclusive is False."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x' if exclusive else 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(value, indent=1, sort_keys=True, allow_nan=False)+'\n')


def attempt_label(number):
    return 'first' if number == 0 else f'{RETRY_PREFIX}{number}'


def attempt_folders(public_root, private_root, number):
    """(public, private) folders of attempt number (0 = first attempt) under results/.../E5 and REVPRIV/E5."""
    if number == 0:
        return Path(public_root), Path(private_root)
    name = f'{RETRY_PREFIX}{number}'
    return Path(public_root)/name, Path(private_root)/name


def existing_attempts(public_root, private_root):
    """[(number, label, public, private)] of the first attempt and of every technical retry whose folder exists,
    in order; the first attempt is always listed."""
    attempts, number = [(0, 'first', Path(public_root), Path(private_root))], 1
    while True:
        public, private = attempt_folders(public_root, private_root, number)
        if not public.exists() and not private.exists():
            return attempts
        attempts.append((number, attempt_label(number), public, private))
        number += 1


def job_output(public, kind, engine, perturbation):
    """Public output folder of one E5 job inside an attempt folder."""
    return Path(public)/'spv' if kind == 'spv' else Path(public)/engine/perturbation


def planned_file(kind):
    return 'planned_units.json' if kind == 'spv' else 'planned_slots.json'


def config_digest(value):
    """radaccord.evidence.config_digest for configurations read from JSON (json_value is the identity there)."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode('utf-8')).hexdigest()


def planned_slots(plan, engine):
    """The slot list of revision_harness.planned_slots (deterministic order), for a coverage or timing plan."""
    slots = []
    for item in plan['inputs']:
        for workflow in plan['workflows']:
            if engine not in workflow['configs'] or item['modality'] not in workflow['modalities']:
                continue
            offset = int(hashlib.sha256((item['id']+'|'+workflow['id']).encode()).hexdigest(), 16) % 2
            for repeat in range(plan['repeats']):
                slots.append({'slot': len(slots), 'mode': plan['mode'], 'input_id': item['id'],
                              'source_kind': item['kind'], 'modality': item['modality'], 'engine': engine,
                              'workflow': workflow['id'], 'collection': item.get('collection', 'unspecified'),
                              'repeat': repeat, 'order': 'AB' if (repeat+offset) % 2 == 0 else 'BA',
                              'config_sha256': config_digest(workflow['configs'][engine])})
    return slots


def workflow_family(workflow):
    """identity, linear_1p5 or cubic_2: the frozen workflow identifiers without their modality suffix."""
    for family in ('identity', 'linear_1p5', 'cubic_2'):
        if workflow == family or workflow.startswith(family+'_'):
            return family
    return workflow


def is_resampled(config):
    """PyRadiomics resamples inside loadImage if and only if interpolator and resampledPixelSpacing are both set
    (the interpolator defaults to sitkBSpline in PyRadiomics 3.0.1)."""
    setting = (config or {}).get('setting', {})
    return setting.get('resampledPixelSpacing') is not None and setting.get('interpolator', 'sitkBSpline') is not None


def next_rank_partners(plan):
    """Section 10.3 P5 / Appendix B.3: the next frozen selection rank within the collection, cyclically."""
    groups = {}
    for item in plan['inputs']:
        groups.setdefault((item.get('collection', 'unspecified'), item['modality']), []).append(item)
    partners = {}
    for items in groups.values():
        ranks = [item.get('selection_rank') for item in items]
        if any(type(rank) is not int for rank in ranks) or len(set(ranks)) != len(ranks):
            raise ValueError('Partners need unique integer selection ranks within each collection.')
        ordered = sorted(items, key=lambda value: value['selection_rank'])
        for index, item in enumerate(ordered):
            partners[item['id']] = ordered[(index+1) % len(ordered)]['id'] if len(ordered) > 1 else None
    return partners


def appendix_b3_partners(twin, plan):
    """The partner map written out in Appendix B.3 of the JSON twin, keyed by the plan's input identifiers."""
    entry = twin['appendix_B_unit_lists']['B.3_E5_mask_swap_partners']
    ids = [item['id'] for item in plan['inputs']]
    partners = {}
    for key in ('heart_cycle', 'lung_cycle'):
        cycle = entry[key]
        if cycle[0] != cycle[-1]:
            raise ValueError('An Appendix B.3 cycle does not return to its start.')
        full = []
        for short in cycle:
            matches = [identity for identity in ids if identity.endswith('_'+short)]
            if len(matches) != 1:
                raise ValueError('An Appendix B.3 source does not name exactly one plan input.')
            full.append(matches[0])
        for first, second in zip(full, full[1:]):
            if first in partners:
                raise ValueError('An Appendix B.3 source appears twice.')
            partners[first] = second
    return partners


def harness_constants(names, path=None):
    """Read literal constants of revision_harness.py without importing it."""
    values = {}
    source = Path(path or HERE/'revision_harness.py').read_text(encoding='utf-8')
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in names:
            values[node.targets[0].id] = ast.literal_eval(node.value)
    if set(values) != set(names):
        raise ValueError('The revision harness constants could not be read.')
    return values


def aggregate_status(states):
    """radaccord.evidence.overall_status over the given checkpoint states (none means unavailable)."""
    states = list(states)
    for state in ('violated', 'unavailable', 'indeterminate'):
        if state in states:
            return state
    return 'satisfied' if states and all(state == 'satisfied' for state in states) else 'unavailable'


def checkpoint_entries(record, name):
    return [item for item in (record.get('report') or {}).get('checkpoints', []) if item.get('checkpoint') == name]


def checkpoint_state(record, name):
    """Aggregated state of every entry of one checkpoint in the audited report, or None without a report."""
    if not isinstance(record.get('report'), dict):
        return None
    entries = checkpoint_entries(record, name)
    return aggregate_status(item.get('status', 'unavailable') for item in entries) if entries else 'unavailable'


def final_state(record, started):
    """Section 1.5 item 1 final state of one planned slot from its ledger record and attempt start."""
    if record is None:
        return ('started_without_record' if started else 'unstarted'), None
    if record.get('completed') is True:
        return 'completed', None
    reason = record.get('reason_code')
    if reason == 'not_constructible':
        return 'not_constructible', reason
    if reason == 'worker_timeout':
        return 'timeout', reason
    return 'failed', reason


def path_free(text):
    return PATH_PATTERN.search(text) is None
