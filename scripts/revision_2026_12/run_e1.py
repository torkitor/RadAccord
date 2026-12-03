"""E1: feature instability under unresolved states (REVISION_PROTOCOL.md Section 6), launcher.

Before anything is written to the E1 output folders, the launcher runs every pre-start check in memory: preflight()
(Sections 1.2-1.4 and 14), the E0 record of the revision freeze (Section 4) and the complete E1 plan, built from
frozen, hash-verified records only (no image is opened): the 56 primary native units and the 40 negative-control
slots (frozen coverage ledgers, Appendix B.1), the 11 anatomical controls and the 123 anatomical spread candidates
(41 Spleen volumes x 3 grids; frozen challenge records), every planned item of every unit with its dependencies and
pre-specified conditions, and the SHA-256 of the E1 code every worker imports (taken from the preflight record of
the committed files). A refused launch writes its record privately to REVPRIV/E1_refusals/ and leaves the E1
output folders untouched, so that the first attempt still starts in new folders. Only then does the launcher
  1. create the E1 output folders and write preflight.json, the path-free plan (results/revision_2026_12/E1/
     plan.json) and run_metadata.json with the plan's SHA-256, before the first worker starts (Section 1.5 item 1);
  2. run every item as one fresh worker process (e1_worker.py) in the item's environment, with one native thread,
     at most 6 workers at a time and a 300 s timeout per worker (Section 1.5 items 3-5), while the host is kept
     from sleeping. There is no retry. The native arm runs first; the anatomical arm starts when every native item
     has its final state (Section 4). Workers run in a Windows job object, so they end with the launcher.
Every planned item keeps one final state: completed, failed (with reason code), timeout, started_without_record,
unstarted, not_attempted (pre-specified condition) or not_constructible. Every final state is appended to
ledger_journal.jsonl (flushed and synced) as it is reached. The launcher holds an exclusive attempt lock
(REVPRIV/E1/attempt.lock, released by the operating system when the launcher ends, however it ends) from before the
plan is written until its run record is written. If the launcher itself ends without writing its run record (host
restart, power loss, closed console), --close-out takes that lock (so it refuses while the launcher still runs),
starts no worker, and writes the ledger and run record of that interrupted first attempt from the plan, the attempt
starts, the journal and the private worker records (Sections 0.4, 1.5); a complete ledger written by the launcher is
kept as written, and an incomplete one is retained under another name. Close-out refuses, writing nothing, when no
attempt exists (no run_metadata.json or no private folder), so it can never block the first launch.

Pre-execution amendment (Sections 0.4 and 14). The interpretations that the frozen text leaves open, and the stricter
readings E1 applies, are listed in E1_INTERPRETATIONS and bound in the plan with their SHA-256. The launcher refuses
to start unless DEVIATIONS.md (committed, as preflight requires) records that SHA-256; --print-amendment prints the
entry to append (path-free).

Worker code (Section 1.4). Before every worker start the launcher re-hashes the E1 code workers import. If any file
differs from the plan, or a worker's own code gate reports a difference, no further worker is started: running
workers finish, every open item is closed by its pre-specified condition or as unstarted
('worker_code_changed_during_run'), and the attempt is recorded as interrupted.

Technical retry (Section 1.5 item 2). After an interruption that is an infrastructure failure unrelated to the units
(for example a host restart), --technical-retry "<reason>" runs the byte-identical plan of the first attempt, with
identical inputs, code and configuration (the plan built now must equal it), in new folders E1_technical_retry_<n>.
It refuses unless every earlier attempt has its run record (close it out first) and was interrupted. Earlier attempts
are kept unchanged and reported; nothing is resumed or merged.

Public, path-free outputs: results/revision_2026_12/E1/ (preflight.json, plan.json, run_metadata.json,
attempt_starts.jsonl, ledger_journal.jsonl, ledger.jsonl, summary.json, run_record.json). Private outputs:
REVPRIV/E1/ (worker records and logs, per-item contexts, slot arrays, regenerated NIfTI files, native vectors).
A technical retry writes the same files to results/revision_2026_12/E1_technical_retry_<n>/ and
REVPRIV/E1_technical_retry_<n>/.

    python -I -B -X utf8 scripts/revision_2026_12/run_e1.py --print-amendment
    python -I -B -X utf8 scripts/revision_2026_12/run_e1.py --roots <REVPRIV/roots.json>
    python -I -B -X utf8 scripts/revision_2026_12/run_e1.py --roots <REVPRIV/roots.json> --close-out [--attempt A]
    python -I -B -X utf8 scripts/revision_2026_12/run_e1.py --roots <REVPRIV/roots.json> --technical-retry "<reason>"

During the run nothing in this repository may be edited, committed, stashed or cleaned (scripts/revision_2026_12
included): each worker re-checks the SHA-256 of the E1 code it imports against the plan, and the launcher stops
starting workers on any difference.
This module uses the standard library only, so the launcher can run in any of the protocol interpreters.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPERIMENT = 'E1'
PROTOCOL_ID = 'radaccord-revision-2026-12'
LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
PLAN_SCHEMA = 'radaccord-revision-e1-plan-1'
PROTOCOL_DIR = ROOT/'protocol'/'revision_2026-12'
ENGINES = {'pyradiomics': 'ENV_PYR', 'mirp': 'ENV_MIRP_B'}
ORACLE = 'ENV_ORACLE'
TOOLS = 'ENV_TOOLS'
TIMEOUT_SECONDS = 300
MAX_WORKERS = 6
K_DRAWS = 20
SEED_RULE = 'int.from_bytes(sha256(f"radaccord-revision-2026-12|E1|{slot_id}|{k}".encode()).digest()[:8], "little"); k = 1..20'
DRAW_RULE = ('numpy.random.default_rng(seed); membership bits = generator.random(n_amb_roi) < 0.5 for the amb_roi voxels, '
             'then intensity bits = generator.random(n_amb_int) < 0.5 for the amb_int voxels; both in C order of the '
             'XYZ arrays; True = inside / hi')
FINAL_STATES = ('completed', 'failed', 'timeout', 'started_without_record', 'unstarted', 'not_attempted',
                'not_constructible')
THREAD_VARIABLES = ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                    'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS')
RANDOM = [f'R{k:02d}' for k in range(1, K_DRAWS+1)]
POSITIVE = ['erosion', 'dilation']
# Section 6.2: alternatives extracted per unit (the gate alternative first).
ALTERNATIVES = {
    ('pyradiomics', 'primary'): ['obs', 'M_nom', 'L', 'U', 'I_lo', 'I_hi', *RANDOM, *POSITIVE],
    ('mirp', 'primary'): ['obs', 'I_nom', 'I_lo', 'I_hi', *RANDOM, *POSITIVE],
    ('pyradiomics', 'negative_control'): ['L'],
    ('mirp', 'negative_control'): ['L'],
    ('anatomical', 'control'): ['realised', 'M_nom', 'L', 'U', *RANDOM, *POSITIVE],
    ('anatomical', 'spread'): ['realised'],
}
FULL_SET = {'pyradiomics': ['obs', 'M_nom', 'L', 'U', 'I_lo', 'I_hi', *RANDOM],
            'mirp': ['obs', 'I_nom', 'I_lo', 'I_hi', *RANDOM],
            'anatomical': ['realised', 'M_nom', 'L', 'U', *RANDOM]}
PRIMARY_PAIR = {'pyradiomics': ('L', 'U'), 'mirp': ('I_lo', 'I_hi'), 'anatomical': ('L', 'U')}
# Interpretations bound in the plan before the first worker (Sections 6.1-6.3).
I_NOM_DEFINITION = ('MIRP I_nom: the dispatched image with every amb_int voxel set to its nominal stored value (analyse() '
                    'F["nominal_value"], the declared output cast of the binary64 reference); every other voxel keeps its '
                    'realised value (Section 6.3: set the ambiguous voxels to the alternative values). I_lo, I_hi and the '
                    'random images likewise change only amb_int voxels.')
POSITIVE_CONTROL_GRID = ('one-voxel 6-connected erosion and dilation of the realised mask (Section 6.1). PyRadiomics: on the '
                         'resampled loaded_input grid, the lattice of the feature-input grid before PyRadiomics crops it to '
                         'the ROI bounding box, so that the dilation is not clipped by that crop; PyRadiomics then '
                         'recomputes its bounding box and crop. MIRP: on the grid dispatched to _compute_radiomics_features. '
                         'Anatomical arm: on the candidate grid. Width = |f(eroded or dilated) - f(realised)|.')
# Section 6.3: "used only for a slot whose primary gate fails". A primary-route gate item that timed out, crashed, left
# no record or failed a worker gate never evaluated the route gate, so the fallback is not run after it (no automatic
# second attempt, Sections 0.4 and 1.5 item 2). These worker reason codes are failures of the primary route itself.
PRIMARY_ROUTE_GATE_REASONS = ('unexpected_resampling_settings', 'alternative_grid_differs_from_declaration',
                              'alternative_pixel_type_differs')
FALLBACK_RULE = ('The PyRadiomics fallback route runs only if the primary-route gate item completed and its frame-hash or '
                 'digest gate was evaluated and failed, or the item failed with one of the primary-route reason codes '
                 f'{list(PRIMARY_ROUTE_GATE_REASONS)}. After a timeout, a crash, a missing record or a worker gate failure '
                 'of the primary item the fallback is not attempted and the slot is not evaluable.')
ANALYSIS_REPORTING_NOTES = {
    'mirp_monte_carlo_features': (
        'MIRP 2.5.0 computes morph_moran_i and morph_geary_c for ROIs of 1000 voxels or more with a Monte Carlo estimator '
        'whose generator is seeded with the SHA-1 of the dispatched image voxel grid, its export attributes and the '
        'morphological mask, so every admissible alternative re-seeds it. analysis/e1_analysis.py flags these two '
        'features descriptively in T-E1.2, the H1/H4 records and next to the Section 6.6 and 6.7 outputs; widths, '
        'criteria, sentences and statements are computed exactly as for every other feature.')}
# Section 6.5, H2: PyRadiomics 3.0.1 features defined a priori as size-dependent (before any E1 outcome): shape features
# with physical size units (length, area, volume, or area per volume) and features defined as un-normalised sums or
# counts over the ROI voxels, runs, zones or dependencies, whose values scale with the ROI size.
SIZE_DEPENDENT_PYRADIOMICS = tuple(f'original_{name}' for name in (
    'shape_VoxelVolume', 'shape_MeshVolume', 'shape_SurfaceArea', 'shape_SurfaceVolumeRatio', 'shape_Maximum3DDiameter',
    'shape_Maximum2DDiameterSlice', 'shape_Maximum2DDiameterColumn', 'shape_Maximum2DDiameterRow',
    'shape_MajorAxisLength', 'shape_MinorAxisLength', 'shape_LeastAxisLength',
    'firstorder_Energy', 'firstorder_TotalEnergy',
    'glrlm_GrayLevelNonUniformity', 'glrlm_RunLengthNonUniformity',
    'glszm_GrayLevelNonUniformity', 'glszm_SizeZoneNonUniformity',
    'gldm_GrayLevelNonUniformity', 'gldm_DependenceNonUniformity',
    'ngtdm_Coarseness', 'ngtdm_Busyness', 'ngtdm_Strength'))
SIZE_DEPENDENT_RULE = ('shape features with physical size units (length, area, volume, or area per volume) and features '
                       'defined as un-normalised sums or counts over the ROI voxels, runs, zones or dependencies (their '
                       'values scale with the ROI size); fixed before any E1 outcome')
# Interpretations bound before execution (Sections 0.4 and 14): what the frozen text leaves open and the stricter readings
# E1 applies. Their SHA-256 is bound in the plan, and the launcher starts only if DEVIATIONS.md records it.
E1_INTERPRETATIONS = (
    {'id': 'E1-I01', 'sections': '6.2', 'rule': 'Random admissible draws: ' + SEED_RULE + '; slot_id = the unit key ('
     'pyradiomics:<input_id>:<workflow>, mirp:<input_id>:<workflow>, anatomical:Task09_Spleen:<volume_id>:<grid>); '
     + DRAW_RULE + '. The 20 random masks of an anatomical control are generated once and used by both engines.'},
    {'id': 'E1-I02', 'sections': '6.2, 6.3', 'rule': I_NOM_DEFINITION},
    {'id': 'E1-I03', 'sections': '6.1, 6.4', 'rule': 'Positive controls: ' + POSITIVE_CONTROL_GRID},
    {'id': 'E1-I04', 'sections': '6.3', 'rule': FALLBACK_RULE},
    {'id': 'E1-I05', 'sections': '6.1', 'rule': (
        'Anatomical gates, stricter reading: the regeneration gate also requires the regenerated declaration, working-crop '
        'shape and candidate shape to equal the recorded ones; the witness gate also requires the recorded '
        'ambiguous_intensity_voxels and status to be reproduced, zero violating voxels, zero recorded nominal '
        'mismatches, array counts equal to the frozen witness and L subset of the realised mask subset of U; the NIfTI '
        'files must re-read bit for bit (header geometry is float32; the difference is recorded); a control applies only '
        'if L and U are non-empty and pass both engines\' validity checks (PyRadiomics checkMask with the identity_ct '
        'settings; MIRP keeps a non-empty mask).')},
    {'id': 'E1-I06', 'sections': '6.1', 'rule': (
        'Anatomical spread: a candidate is a spread unit for an engine only if its regeneration and witness gates passed '
        'and its realised extraction for that engine is valid; the spread gate (at least 30 of 41) is applied per engine '
        'and grid.')},
    {'id': 'E1-I07', 'sections': '6.4', 'rule': (
        'Special cases per (feature, unit) pair, in this order: a nonfinite or missing realised value excludes the pair; '
        'a nonfinite value under any member of the full admissible set (realised value finite) fails the pair whatever '
        'the spread; a missing or nonfinite spread excludes the pair; a zero IQR excludes the pair (widths listed, a '
        'non-zero width flagged). In a set of units a feature fails if any pair fails, is excluded if no pair fails and '
        'some pair is excluded, and passes otherwise; the same three-state rule gives the flags at 0.01, 0.05 and 0.25 x '
        'IQR. A PyRadiomics value that is not a real number (complex, kept by its repr and listed) is nonfinite. P_s '
        'counts a nonfinite W as exceeding. The relative width is W / |f(realised)|. A unit without its realised value '
        'or primary pair is not evaluated and stays in every denominator.')},
    {'id': 'E1-I08', 'sections': '6.4', 'rule': (
        'ICC(2,1) is estimated only for groups with at least 10 unresolved sources and only when at least 10 sources '
        'are evaluated with finite primary-pair values; otherwise "not estimable (n < 10)" with n reported. W = 0 in '
        'every source is perfect agreement (ICC 1, CI not defined). pingouin display rounding of the CI is off.')},
    {'id': 'E1-I09', 'sections': '6.6', 'rule': (
        'Decision sentence: [k] counts the features that are reuse-safe in every evaluated unit and whose full-set range '
        'is below 0.10 x IQR in every fully evaluated unit; [m] is written "m fully evaluated of the M" when m < M; the '
        'primary-pair count is reported next to k; "empirically inconsequential" only for a complete row with every '
        'feature reuse-safe and k = n; a row with no fully evaluated unit gets no sentence and is marked "template not '
        'applicable"; PyRadiomics rows and sentences flag original_shape_VoxelVolume as known in advance (Section 3, '
        'item 5).')},
    {'id': 'E1-I10', 'sections': '6.5, 6.7', 'rule': (
        'Section 6.7: the PyRadiomics statement is issued when every planned PyRadiomics unit is evaluated and 100 % of '
        'the evaluated features are reuse-safe (the literal trigger), with a pre-specified qualifier when the full-set '
        'criterion is not met; H1 fails when any MIRP feature is not reuse-safe; H1 is confirmed only if its three parts '
        'hold (100 % reuse-safe with every planned MIRP unit evaluated; every fixed-bin-number feature W = 0 exactly; '
        'every raw-intensity feature max W < 1e-6 in its own units), otherwise each part\'s verdict is reported; when '
        'H1 fails a storage-aware tolerance is not described as harmless. MIRP Monte Carlo features: '
        + ANALYSIS_REPORTING_NOTES['mirp_monte_carlo_features'])},
    {'id': 'E1-I11', 'sections': '6.5', 'rule': (
        'H2, second claim: size-dependent PyRadiomics features are ' + SIZE_DEPENDENT_RULE + ': '
        + ', '.join(name.removeprefix('original_') for name in SIZE_DEPENDENT_PYRADIOMICS) + '. Per Heart group, '
        '"shape and size-dependent features most affected" is assessed descriptively, without VoxelVolume: the fraction '
        'not reuse-safe and the median of the maximum W/IQR of the shape and size-dependent features against the other '
        'features (consistent if both are higher, not consistent if neither is, otherwise mixed), with the per-family '
        'ranking.')},
    {'id': 'E1-I12', 'sections': '1.4, 1.5, 0.4', 'rule': (
        'Execution: no automatic retry; the launcher re-hashes the E1 worker code before every worker start and stops '
        'starting workers on any difference or on a worker code-gate failure; running workers finish, open items are '
        'closed by their condition or as unstarted (worker_code_changed_during_run) and the attempt is interrupted; '
        'close-out writes nothing when no attempt exists; a technical retry runs the byte-identical first-attempt plan in '
        'new folders E1_technical_retry_<n>, only after every earlier attempt has its run record and was interrupted, '
        'with the operator\'s infrastructure reason recorded; earlier attempts are kept and reported.')},
    {'id': 'E1-I13', 'sections': '6.1', 'rule': (
        'Strata are recomputed from a passing bounds gate (crop dependence bbox(L) != bbox(U); MIRP M3a+M3b or M3b); a '
        'slot without a passing bounds gate keeps its planned stratum and stays in that denominator as not evaluated.')},
)


def interpretations_sha256():
    """SHA-256 of the canonical JSON of E1_INTERPRETATIONS (bound in the plan and recorded in DEVIATIONS.md)."""
    text = json.dumps(list(E1_INTERPRETATIONS), sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()
GRIDS = {'isotropic_0p8mm': 0.8, 'isotropic_1mm': 1., 'isotropic_2mm': 2.}
GRID_NAMES = {0.8: 'isotropic_0p8mm', 1: 'isotropic_1mm', 2: 'isotropic_2mm'}
B1_GROUPS = {'PyRadiomics Heart linear 1.5 mm': ('pyradiomics', 'Task02_Heart', 'linear_1p5_mr'),
             'PyRadiomics Heart cubic 2 mm': ('pyradiomics', 'Task02_Heart', 'cubic_2_mr'),
             'PyRadiomics Lung linear 1.5 mm': ('pyradiomics', 'Task06_Lung', 'linear_1p5_ct'),
             'PyRadiomics Lung cubic 2 mm': ('pyradiomics', 'Task06_Lung', 'cubic_2_ct'),
             'MIRP Heart linear 1.5 mm': ('mirp', 'Task02_Heart', 'linear_1p5_mr'),
             'MIRP Heart cubic 2 mm': ('mirp', 'Task02_Heart', 'cubic_2_mr')}
COLLECTION_PREFIX = {'Task02_Heart': 'Task02_Heart_', 'Task06_Lung': 'Task06_Lung_'}
FROZEN_INPUTS = {
    'ledger_pyradiomics': 'results/prospective_coverage/pyradiomics/cases.jsonl',
    'ledger_mirp': 'results/prospective_coverage/mirp/cases.jsonl',
    'coverage_plan': 'protocol/prospective_operational/coverage_plan.json',
    'challenge_cases': 'results/sampling_clinical/cases.jsonl',
    'challenge_volumes': 'results/sampling_clinical/volumes.jsonl',
    'challenge_case_rows': 'results/sampling_clinical/summary/case_rows.csv',
    'spleen_dataset': 'protocol/sources/Task09_Spleen_dataset.json',
    'run_native_study': 'scripts/run_native_study.py',
    'run_sampling_study': 'scripts/run_sampling_study.py',
    'run_operational_benchmark': 'scripts/run_operational_benchmark.py',
    'test_mirp': 'tests/test_mirp.py',
}
PRIVATE_MANIFEST_SHA256 = 'da4341633c9b21487052f51130d14b735637d4f066d50b88adde74cef4b1b6b3'
PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/|file:')
# The E1 code each worker imports; their SHA-256 values are bound in the plan (code_identity) and re-checked by every
# worker before any work (Section 1.4).
WORKER_CODE = ('e1_worker.py', 'bounds.py', 'challenge_bounds.py', 'run_e1.py', 'revision_harness.py')
CODE_DIRECTORY = 'scripts/revision_2026_12'


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_lines(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def write_json(path, value, exclusive=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x' if exclusive else 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(value, indent=1, sort_keys=True, allow_nan=False)+'\n')


def protocol_twin():
    """The JSON twin of the protocol; its SHA-256 must equal the value in the revision freeze."""
    freeze = json.loads((PROTOCOL_DIR/'revision_freeze.json').read_text(encoding='utf-8'))
    relative = 'protocol/revision_2026-12/revision_protocol.json'
    if sha256_file(ROOT/relative) != freeze['protocol_files_sha256'][relative]:
        raise ValueError('The protocol twin differs from the revision freeze.')
    return json.loads((ROOT/relative).read_text(encoding='utf-8'))


def appendix_c1(twin):
    groups = twin['appendix_C_input_hashes']['C.1_frozen_repository_files']['groups']
    return {entry['path']: entry['sha256'] for group in groups.values() for entry in group['files']}


def verified_inputs(twin):
    """Every frozen record the plan is built from must have its Appendix C.1 SHA-256."""
    hashes = appendix_c1(twin)
    out = {}
    for name, relative in FROZEN_INPUTS.items():
        observed = sha256_file(ROOT/relative)
        if observed != hashes.get(relative):
            raise ValueError(f'A frozen input differs from Appendix C.1: {relative}')
        out[name] = {'path': relative, 'sha256': observed}
    return out


def checkpoints(report):
    return {entry['checkpoint']: entry for entry in report.get('checkpoints', [])}


def native_unit(engine, record, workflow_configs, inputs, role, group_name, b1_crop_dependent):
    report = record['report']
    item = inputs[record['input_id']]
    points = checkpoints(report)
    if engine == 'pyradiomics':
        declaration_key, recorded_points = 'loaded_input', ('loaded_input', 'shape_dispatch')
        observed_point = 'loaded_input'
        frozen_table = None
    else:
        declaration_key, recorded_points = 'original_feature_input', ('original_feature_input',
                                                                      'original_image_export_after_extraction')
        observed_point = 'original_feature_input'
        frozen_table = report['feature_tables'][0]
        if canonical(report['declarations']['original_feature_input']) != \
                canonical(report['declarations']['original_image_export']):
            raise ValueError('The two stored MIRP declarations differ.')
    recorded = {name: {key: points[name].get(key) for key in ('status', 'ambiguous_roi_voxels',
                                                               'ambiguous_intensity_voxels', 'candidate_roi_voxels',
                                                               'nominal_mismatched_roi_voxels',
                                                               'nominal_mismatched_intensity_voxels',
                                                               'violating_roi_voxels', 'violating_intensity_voxels')}
                for name in recorded_points}
    frozen = {'status': report['status'], 'source': report['source'], 'declaration_key': declaration_key,
              'declaration': report['declarations'][declaration_key], 'recorded_checkpoints': recorded,
              'observed_checkpoint': observed_point, 'observed': points[observed_point]['observed'],
              'feature_values': report.get('feature_values'), 'baseline_values': record['baseline_values'],
              'observed_values': record['observed_values'], 'feature_table': frozen_table}
    if engine == 'pyradiomics':
        frozen['feature_declaration'] = report['declarations'].get('feature_input:original')
    unit_key = f"{engine}:{record['input_id']}:{record['workflow']}"
    return {'unit_key': unit_key, 'slot_id': unit_key, 'arm': 'native', 'role': role, 'engine': engine,
            'environment': ENGINES[engine], 'input_id': record['input_id'], 'collection': record['collection'],
            'workflow': record['workflow'], 'modality': record['modality'], 'frozen_slot': record['slot'],
            'group': f"{engine}|{record['collection']}|{record['workflow']}", 'b1_group': group_name,
            'b1_crop_dependent': b1_crop_dependent,
            'input': {'kind': 'crop', 'id': record['input_id'], 'image_sha256': item['image_sha256'],
                      'mask_sha256': item['mask_sha256']},
            'config': workflow_configs[record['workflow']][engine], 'frozen': frozen}


def build_native_units(twin, inputs_record):
    plan = json.loads((ROOT/FROZEN_INPUTS['coverage_plan']).read_text(encoding='utf-8'))
    configs = {workflow['id']: workflow['configs'] for workflow in plan['workflows']}
    inputs = {item['id']: item for item in plan['inputs']}
    b1 = twin['appendix_B_unit_lists']['B.1_E1_primary_units']['groups']
    expected, crop_dependent, names = {}, {}, {}
    for group in b1:
        if group['group'] not in B1_GROUPS:
            continue
        engine, collection, workflow = B1_GROUPS[group['group']]
        for source in group['sources']:
            key = (engine, COLLECTION_PREFIX[collection]+source, workflow)
            expected[key] = group['group']
            if engine == 'pyradiomics':
                crop_dependent[key] = source in group['crop_dependent']
    units = []
    for engine in ENGINES:
        for record in read_lines(ROOT/FROZEN_INPUTS[f'ledger_{engine}']):
            if record['workflow'].startswith('identity'):
                continue
            key = (engine, record['input_id'], record['workflow'])
            status = record['report']['status']
            unresolved = status == ('unavailable' if engine == 'pyradiomics' else 'indeterminate')
            if unresolved != (key in expected) or (not unresolved and status != 'satisfied'):
                raise ValueError('The frozen ledger states disagree with Appendix B.1.')
            group_name = expected.get(key)
            names[key] = group_name
            units.append(native_unit(engine, record, configs, inputs, 'primary' if unresolved else 'negative_control',
                                     group_name, crop_dependent.get(key) if unresolved else None))
    primary = [u for u in units if u['role'] == 'primary']
    control = [u for u in units if u['role'] == 'negative_control']
    by_engine = {engine: sum(u['engine'] == engine for u in control) for engine in ENGINES}
    if len(primary) != 56 or len(primary) != len(expected) or len(control) != 40 or \
            by_engine != {'pyradiomics': 15, 'mirp': 25}:
        raise ValueError('The native unit counts differ from Section 6.1.')
    return units, {'identity_ct': configs['identity_ct']}


def build_anatomical_units(twin, identity_ct):
    dataset = json.loads((ROOT/FROZEN_INPUTS['spleen_dataset']).read_text(encoding='utf-8'))
    c4 = twin['appendix_C_input_hashes']['C.4_spleen_training_pairs']
    if sha256_file(ROOT/FROZEN_INPUTS['spleen_dataset']) != c4['dataset_json_sha256']:
        raise ValueError('The frozen Spleen dataset.json differs from Appendix C.4.')
    hashes = {entry['source']: entry for entry in c4['pairs_list']}
    entries = {Path(entry['image']).name.removesuffix('.nii.gz'): entry for entry in dataset['training']}
    volumes = {row['volume_id']: row for row in read_lines(ROOT/FROZEN_INPUTS['challenge_volumes'])
               if row['dataset'] == 'Task09_Spleen'}
    if not (len(entries) == len(hashes) == len(volumes) == 41) or set(entries) != set(hashes) or set(entries) != set(volumes):
        raise ValueError('The 41 Spleen volumes differ between the frozen records.')
    rows = {}
    for row in read_lines(ROOT/FROZEN_INPUTS['challenge_cases']):
        if row['dataset'] == 'Task09_Spleen' and row['case'] in GRIDS:
            rows[(row['volume_id'], row['case'])] = row
    import csv
    with (ROOT/FROZEN_INPUTS['challenge_case_rows']).open(encoding='utf-8', newline='') as handle:
        csv_rows = {(row['volume_id'], row['case']): row for row in csv.DictReader(handle)
                    if row['dataset'] == 'Task09_Spleen' and row['case'] in GRIDS}
    b1 = [group for group in twin['appendix_B_unit_lists']['B.1_E1_primary_units']['groups']
          if group['group'] == 'Anatomical controls (SimpleITK)'][0]
    controls = {(entry['source'], GRID_NAMES[entry_grid]) for entry in b1['sources'] for entry_grid in entry['grids_mm']}
    units = []
    for volume_id in sorted(entries):
        files = {item['role']: item for item in volumes[volume_id]['source_files']}
        entry = entries[volume_id]
        if files['image']['sha256'] != hashes[volume_id]['image_sha256'] or \
                files['annotation']['sha256'] != hashes[volume_id]['label_sha256'] or \
                Path(entry['image']).as_posix().removeprefix('./') != files['image']['path'] or \
                Path(entry['label']).as_posix().removeprefix('./') != files['annotation']['path']:
            raise ValueError('Spleen file records disagree.')
        for grid in GRIDS:
            row = rows[(volume_id, grid)]
            sampling = row['sampling']
            csv_row = csv_rows[(volume_id, grid)]
            for key in ('ambiguous_roi_voxels', 'ambiguous_intensity_voxels', 'nominal_mismatched_roi_voxels',
                        'nominal_mismatched_intensity_voxels', 'candidate_roi_voxels'):
                value = sampling['coverage'][key] if key == 'candidate_roi_voxels' else sampling[key]
                if int(csv_row[key]) != value:
                    raise ValueError('The challenge case rows disagree with the case records.')
            unresolved = sampling['status'] != 'satisfied'
            if unresolved != ((volume_id, grid) in controls):
                raise ValueError('The anatomical controls differ from Appendix B.1.')
            unit_key = f'anatomical:Task09_Spleen:{volume_id}:{grid}'
            units.append({
                'unit_key': unit_key, 'slot_id': unit_key, 'arm': 'anatomical',
                'role': 'control' if unresolved else 'spread', 'engine': None, 'environment': ORACLE,
                'volume_id': volume_id, 'collection': 'Task09_Spleen', 'workflow': grid, 'grid': grid,
                'grid_mm': GRIDS[grid], 'modality': 'ct',
                'input': {'kind': 'spleen', 'image': files['image']['path'], 'label': files['annotation']['path'],
                          'image_sha256': files['image']['sha256'], 'label_sha256': files['annotation']['sha256'],
                          'dataset_json_sha256': c4['dataset_json_sha256']},
                'configs': {engine: identity_ct[engine] for engine in ENGINES},
                'frozen': {'declaration': row['declaration'], 'candidate_shape': row['candidate_shape'],
                           'source_shape': row['source_shape'],
                           'sampling': {'status': sampling['status'],
                                        'ambiguous_roi_voxels': sampling['ambiguous_roi_voxels'],
                                        'ambiguous_intensity_voxels': sampling['ambiguous_intensity_voxels'],
                                        'nominal_mismatched_roi_voxels': sampling['nominal_mismatched_roi_voxels'],
                                        'nominal_mismatched_intensity_voxels': sampling['nominal_mismatched_intensity_voxels'],
                                        'violating_roi_voxels': sampling['violating_roi_voxels'],
                                        'violating_intensity_voxels': sampling['violating_intensity_voxels'],
                                        'candidate_roi_voxels': sampling['coverage']['candidate_roi_voxels']},
                           'voxel_statistics_candidate': row['voxel_statistics']['candidate']}})
    if sum(u['role'] == 'control' for u in units) != 11 or len(units) != 123:
        raise ValueError('The anatomical unit counts differ from Section 6.1.')
    return units


def items_for_unit(unit):
    """Planned items of one unit, in dependency order."""
    key = unit['unit_key']
    out = []

    def add(stage, kind, environment, alternative=None, engine=None, depends=(), condition='always', gate=False,
            route=None):
        name = f'{key}#{stage}' + (f':{engine}' if engine and stage != 'B' and unit['arm'] == 'anatomical' else '') + \
            (f':{alternative}' if alternative else '')
        out.append({'item': name, 'unit_key': key, 'arm': unit['arm'], 'stage': stage, 'kind': kind,
                    'environment': environment, 'engine': engine, 'alternative': alternative,
                    'depends_on': list(depends), 'condition': condition, 'gate': gate, 'route': route,
                    'extraction': kind.startswith('extract')})
        return name

    if unit['arm'] == 'native':
        engine, environment = unit['engine'], unit['environment']
        b = add('B', 'bounds', environment, engine=engine)
        alternatives = ALTERNATIVES[(engine, unit['role'])]
        gate_alternative = alternatives[0]
        primary = add('G', 'extract_native', environment, f'{gate_alternative}@primary', engine, [b],
                      'bounds_passed', True, 'primary' if engine == 'pyradiomics' else 'hook')
        gates = [primary]
        if engine == 'pyradiomics':
            gates.append(add('G', 'extract_native', environment, f'{gate_alternative}@fallback', engine,
                             [b, primary], 'bounds_passed_and_primary_route_failed', True, 'fallback'))
        for alternative in alternatives[1:]:
            condition = 'route_available'
            if engine == 'pyradiomics' and alternative in ('I_lo', 'I_hi'):
                condition = 'route_available_and_intensity_alternatives_apply'
            add('X', 'extract_native', environment, alternative, engine, [b, *gates], condition)
    else:
        r = add('R', 'regenerate', ORACLE)
        validity = []
        if unit['role'] == 'control':
            for engine, environment in ENGINES.items():
                validity.append(add('V', 'validity', environment, None, engine, [r], 'regeneration_passed'))
        for engine, environment in ENGINES.items():
            for alternative in ALTERNATIVES[('anatomical', unit['role'])]:
                if alternative == 'realised':
                    add('X', 'extract_anatomical', environment, alternative, engine, [r], 'regeneration_passed')
                else:
                    add('X', 'extract_anatomical', environment, alternative, engine, [r, *validity],
                        'control_applicable')
    return out


def code_identity(files_sha256, inventory_probe_sha256, commit=None, source='preflight'):
    """The SHA-256 of every file an E1 worker imports and of the inventory probe text, bound in the plan."""
    worker = {name: files_sha256.get(f'{CODE_DIRECTORY}/{name}') for name in WORKER_CODE}
    if not all(worker.values()) or not inventory_probe_sha256:
        raise ValueError('The E1 worker code identity is incomplete.')
    return {'worker_code_sha256': worker, 'inventory_probe_sha256': inventory_probe_sha256, 'commit': commit,
            'source': source}


def preflight_code_identity(public_preflight):
    """Study plans: the hashes of the committed files that preflight() verified (tracked, equal to HEAD)."""
    return code_identity(public_preflight['code_files_sha256'], public_preflight['inventory_probe_sha256'],
                         public_preflight['code_commit'], 'preflight: committed files equal to HEAD')


def worker_code_drift(plan):
    """Names of the E1 worker files whose SHA-256 now differs from the plan (Section 1.4); [] if all are equal. The
    launcher calls this before every worker start."""
    expected = (plan.get('code') or {}).get('worker_code_sha256') or {}
    if set(expected) != set(WORKER_CODE):
        return ['plan_without_worker_code_identity']
    differs = []
    for name in WORKER_CODE:
        try:
            observed = sha256_file(HERE/name)
        except OSError:
            observed = None
        if observed != expected[name]:
            differs.append(name)
    return differs


def current_code_identity():
    """Self-test plans only: the hashes of the files as they are now."""
    sys.path.insert(0, str(HERE))
    from preflight import harness_constants
    probe = harness_constants()['INVENTORY_PROBE']
    files = {f'{CODE_DIRECTORY}/{name}': sha256_file(HERE/name) for name in WORKER_CODE}
    return code_identity(files, hashlib.sha256(probe.encode('utf-8')).hexdigest(), None, 'current files (self-test)')


def build_plan(code):
    twin = protocol_twin()
    frozen_inputs = verified_inputs(twin)
    native, configs = build_native_units(twin, frozen_inputs)
    anatomical = build_anatomical_units(twin, configs['identity_ct'])
    return assemble_plan(native+anatomical, frozen_inputs, kind='study', code=code)


def assemble_plan(units, frozen_inputs, kind='study', code=None):
    if not code or set(code.get('worker_code_sha256') or {}) != set(WORKER_CODE):
        raise ValueError('A plan binds the SHA-256 of the E1 worker code.')
    items = []
    for unit in units:
        items.extend(items_for_unit(unit))
    for index, item in enumerate(items):
        item['index'] = index
    names = [item['item'] for item in items]
    if len(set(names)) != len(names):
        raise ValueError('Planned item names must be unique.')
    position = {name: index for index, name in enumerate(names)}
    for item in items:
        if any(position[dependency] >= item['index'] for dependency in item['depends_on']):
            raise ValueError('Dependencies must precede their items.')
    plan = {'schema': PLAN_SCHEMA, 'protocol_id': PROTOCOL_ID, 'experiment': EXPERIMENT, 'label': LABEL,
            'protocol_section': '6', 'plan_kind': kind, 'generated_utc': now(), 'frozen_inputs': frozen_inputs,
            'private_manifest_sha256': PRIVATE_MANIFEST_SHA256, 'code': code,
            'settings': {'timeout_seconds_per_worker': TIMEOUT_SECONDS, 'max_concurrent_workers': MAX_WORKERS,
                         'native_threads': 1, 'retry': 'none', 'K_random_draws': K_DRAWS, 'seed_rule': SEED_RULE,
                         'draw_rule': DRAW_RULE, 'slot_id': 'unit_key, e.g. pyradiomics:<input_id>:<workflow> or '
                                                            'anatomical:Task09_Spleen:<volume_id>:<grid>',
                         'arm_order': 'native items first; anatomical items start when every native item is final',
                         'alternatives': {f'{a}|{b}': c for (a, b), c in ALTERNATIVES.items()},
                         'full_admissible_set': FULL_SET, 'primary_pair': PRIMARY_PAIR,
                         'positive_controls': POSITIVE, 'positive_control_grid': POSITIVE_CONTROL_GRID,
                         'I_nom_definition': I_NOM_DEFINITION, 'fallback_rule': FALLBACK_RULE,
                         'primary_route_gate_reasons': list(PRIMARY_ROUTE_GATE_REASONS),
                         'worker_code_rule': 'every worker re-checks the SHA-256 of the E1 code it imports and of the '
                                             'inventory probe against plan.code before any work; the launcher re-hashes '
                                             'that code before every worker start and stops starting workers on any '
                                             'difference (worker_code_changed_during_run)',
                         'analysis_reporting_notes': ANALYSIS_REPORTING_NOTES, 'final_states': list(FINAL_STATES),
                         'size_dependent_pyradiomics': list(SIZE_DEPENDENT_PYRADIOMICS),
                         'size_dependent_rule': SIZE_DEPENDENT_RULE,
                         'interpretations': list(E1_INTERPRETATIONS),
                         'interpretations_sha256': interpretations_sha256()},
            'counts': {'units': len(units), 'items': len(items),
                       'extraction_items': sum(item['extraction'] for item in items),
                       'units_by_role': {}},
            'units': units, 'items': items}
    for unit in units:
        role = f"{unit['arm']}:{unit['role']}"
        plan['counts']['units_by_role'][role] = plan['counts']['units_by_role'].get(role, 0)+1
    text = json.dumps(plan, sort_keys=True, allow_nan=False)
    if PATH_PATTERN.search(text):
        raise ValueError('The plan must be path-free.')
    return plan


def validate_study_plan(plan):
    if plan.get('schema') != PLAN_SCHEMA or plan.get('plan_kind') != 'study':
        raise ValueError('Not an E1 study plan.')
    if any(unit['input']['kind'] not in ('crop', 'spleen') for unit in plan['units']):
        raise ValueError('A study plan contains only frozen crop and Spleen inputs.')
    code = plan.get('code') or {}
    if set(code.get('worker_code_sha256') or {}) != set(WORKER_CODE) or not code.get('inventory_probe_sha256'):
        raise ValueError('A study plan binds the SHA-256 of the E1 worker code and of the inventory probe.')
    if (plan.get('settings') or {}).get('interpretations_sha256') != interpretations_sha256():
        raise ValueError('A study plan binds the SHA-256 of the E1 interpretations.')
    return plan


# Pre-execution amendment (Sections 0.4 and 14).

def amendment_recorded(deviations_text):
    """True if DEVIATIONS.md records the SHA-256 of the E1 interpretations bound in the plan."""
    return interpretations_sha256() in (deviations_text or '')


def next_entry_number(deviations_text):
    numbers = [int(value) for value in re.findall(r'^### D(\d+):', deviations_text or '', re.MULTILINE)]
    return max(numbers, default=0)+1


def amendment_entry(deviations_text, utc=None):
    """The DEVIATIONS.md entry (format of that file) recording the E1 interpretations before execution; path-free."""
    stamp = utc or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    lines = [f'### D{next_entry_number(deviations_text)}: E1 pre-execution amendment: interpretations bound before '
             'execution',
             f'- UTC time: {stamp}',
             '- Outcome of the affected arm seen before the change: no. E1 had not been executed; no E1 alternative, '
             'width, spread or decision had been computed on study data.',
             '- Reason: Section 6 leaves the following open, or E1 applies a stricter reading than its literal text. They '
             'are fixed before execution as a versioned amendment (Section 14). Each E1 plan binds them in '
             f'settings.interpretations with SHA-256 {interpretations_sha256()} (canonical JSON of the list below, '
             'run_e1.E1_INTERPRETATIONS); the launcher refuses to start unless this file records that SHA-256.']
    for entry in E1_INTERPRETATIONS:
        lines.append(f"  - {entry['id']} (Section {entry['sections']}): {entry['rule']}")
    lines += ['- Changed files: none of the protocol files; the interpretations are implemented in '
              'scripts/revision_2026_12/run_e1.py, e1_worker.py, bounds.py, challenge_bounds.py and '
              'analysis/e1_analysis.py, committed before E1 starts (Section 1.4), whose SHA-256 values the E1 run record '
              'lists.',
              '- Results affected: E1 (T-E1.1 to T-E1.4, F-E1, decision.json); no other experiment.']
    text = '\n'.join(lines)+'\n'
    if PATH_PATTERN.search(text):
        raise ValueError('The amendment entry must be path-free.')
    return text


def amendment_refusal(deviations_text):
    if amendment_recorded(deviations_text):
        return None
    return ('DEVIATIONS.md does not record the E1 pre-execution amendment (interpretations SHA-256 '
            f'{interpretations_sha256()}); print it with --print-amendment, append it to DEVIATIONS.md, commit it, and '
            'push it before launching for a public timestamp')


# Attempts: the first attempt (E1) and technical retries (E1_technical_retry_<n>, Section 1.5 item 2).

def attempt_name(label):
    if label == 'first':
        return EXPERIMENT
    match = re.fullmatch(r'technical_retry_([1-9][0-9]*)', label or '')
    if not match:
        raise ValueError(f'Unknown E1 attempt {label!r}; use first or technical_retry_<n>.')
    return f'{EXPERIMENT}_technical_retry_{int(match.group(1))}'


def attempt_folders(public_root, private_root, label):
    """(public folder, private folder) of an attempt; public_root is results/revision_2026_12, private_root REVPRIV."""
    name = attempt_name(label)
    return Path(public_root)/name, Path(private_root)/name


def attempt_closed_state(public_dir):
    """The run record and summary of a closed attempt, or None if the attempt has no run record."""
    public_dir = Path(public_dir)
    if not (public_dir/'run_record.json').is_file():
        return None
    record = json.loads((public_dir/'run_record.json').read_text(encoding='utf-8'))
    summary = json.loads((public_dir/'summary.json').read_text(encoding='utf-8')) \
        if (public_dir/'summary.json').is_file() else {}
    return {'run_record_sha256': sha256_file(public_dir/'run_record.json'), 'plan_sha256': record.get('plan_sha256'),
            'interrupted': record.get('interrupted') or summary.get('interrupted'),
            'final_state_counts': record.get('final_state_counts'), 'closed_out_utc': record.get('closed_out_utc')}


def technical_retry_state(public_root, private_root):
    """Section 1.5 item 2: the number n of the next technical retry and the states of the earlier attempts. Refuses
    (SystemExit, nothing written) unless every earlier attempt exists, has its run record and was interrupted."""
    earlier, label, number = [], 'first', 0
    while True:
        public_dir, private_dir = attempt_folders(public_root, private_root, label)
        exists = public_dir.exists() or private_dir.exists()
        if not exists:
            if label == 'first':
                raise SystemExit('There is no first E1 attempt; a technical retry follows an interrupted first attempt. '
                                 'Nothing was written.')
            break
        state = attempt_closed_state(public_dir)
        if state is None:
            raise SystemExit(f'The E1 attempt {label} has no run record; close it out first (--close-out --attempt '
                             f'{label}). Nothing was written.')
        if not state['interrupted']:
            raise SystemExit(f'The E1 attempt {label} was not interrupted; there is nothing to retry (Section 1.5 item '
                             '2: no retry of completed, failed or timed-out items). Nothing was written.')
        earlier.append(dict(state, attempt=label, folder=public_dir.name))
        number += 1
        label = f'technical_retry_{number}'
    later = sorted(path.name for root in (Path(public_root), Path(private_root)) if root.is_dir()
                   for path in root.glob(f'{EXPERIMENT}_technical_retry_*')
                   if path.name != attempt_name(label) and path.name not in {entry['folder'] for entry in earlier})
    if later:
        raise SystemExit(f'Unexpected E1 retry folders {later}; nothing was written.')
    return number, earlier


def plan_without_time(plan):
    return {key: value for key, value in plan.items() if key != 'generated_utc'}


def identical_plans(first, rebuilt):
    """Identical inputs, code and configuration: the plans are equal except for the time they were generated."""
    return canonical(plan_without_time(first)) == canonical(plan_without_time(rebuilt))


def retry_reason_problem(reason):
    if not isinstance(reason, str) or not reason.strip():
        return 'Give the infrastructure failure as the reason of the technical retry.'
    if len(reason) > 500 or PATH_PATTERN.search(reason):
        return 'The technical-retry reason must be path-free and at most 500 characters.'
    return None


def public_push_state():
    """Remote-tracking branches that contain HEAD (Section 13 item 6: the strength of "before execution" wording)."""
    try:
        process = subprocess.run(['git', '-C', str(ROOT), 'branch', '-r', '--contains', 'HEAD'], capture_output=True,
                                 text=True, encoding='utf-8', check=True)
    except (OSError, subprocess.CalledProcessError):
        return {'remote_branches_containing_head': None}
    names = sorted(line.strip() for line in process.stdout.splitlines() if line.strip() and '->' not in line)
    return {'remote_branches_containing_head': names,
            'note': 'as last fetched or pushed; a push recorded by the repository host is the public timestamp'}


# Pre-specified conditions, evaluated from the final states and the complete (private) records of an item's
# dependencies. Reason codes distinguish a gate that was evaluated and failed from a dependency item that did not
# complete (Sections 1.5 item 1 and 6.1).

def passed(entry, field='gate_passed'):
    return bool(entry and entry['final_state'] == 'completed' and (entry.get('record') or {}).get('result', {}).get(field))


def gate_evaluated_and_failed(entry):
    """True if a route-gate item ran its gate and the gate failed (not after a timeout, a crash, a missing record or a
    worker gate failure, where the route gate was never evaluated)."""
    if not entry:
        return False
    result = (entry.get('record') or {}).get('result') or {}
    if entry['final_state'] == 'completed':
        return result.get('route_gate_passed') is False and 'identity' in result
    return entry['final_state'] == 'failed' and entry.get('reason_code') in PRIMARY_ROUTE_GATE_REASONS


def evaluate(item, finals):
    """Return (run, reason_code, route)."""
    deps = [finals[name] for name in item['depends_on']]
    condition = item['condition']
    if condition == 'always':
        return True, None, item['route']
    if item['arm'] == 'native':
        bounds = deps[0]
        if bounds['final_state'] != 'completed':
            return False, f"not_evaluable_bounds_item_{bounds['final_state']}", None
        if not passed(bounds):
            return False, 'not_evaluable_bounds_gate', None
        if condition == 'bounds_passed':
            return True, None, item['route']
        primary = deps[1]
        if condition == 'bounds_passed_and_primary_route_failed':
            if passed(primary, 'route_gate_passed'):
                return False, 'primary_route_gate_passed', None
            if gate_evaluated_and_failed(primary):
                return True, None, 'fallback'
            return False, f"primary_route_gate_not_evaluated_{primary['final_state']}", None
        gate_entries = deps[1:]
        route_entry = next((entry for entry in gate_entries if passed(entry, 'route_gate_passed')), None)
        if route_entry is None:
            if any(gate_evaluated_and_failed(entry) for entry in gate_entries):
                return False, 'not_evaluable_native_gate', None
            return False, f"not_evaluable_native_gate_item_{primary['final_state']}", None
        if not route_entry['record']['result'].get('containment_holds'):
            return False, 'containment_check_failed', None
        route = route_entry['record']['result']['route']
        if condition == 'route_available':
            return True, None, route
        if condition == 'route_available_and_intensity_alternatives_apply':
            if bounds['record']['result'].get('intensity_alternatives_apply'):
                return True, None, route
            return False, 'no_intensity_ambiguous_voxel_inside_bbox_U', None
    else:
        regeneration = deps[0]
        if regeneration['final_state'] != 'completed':
            return False, f"not_applicable_regeneration_item_{regeneration['final_state']}", None
        if not passed(regeneration):
            return False, 'not_applicable_regeneration_or_witness_gate', None
        if condition == 'regeneration_passed':
            return True, None, None
        if condition == 'control_applicable':
            if not regeneration['record']['result'].get('L_and_U_nonempty'):
                return False, 'not_applicable_empty_L_or_U', None
            incomplete = [entry for entry in deps[1:] if entry['final_state'] != 'completed']
            if incomplete:
                return False, f"not_applicable_validity_item_{incomplete[0]['final_state']}", None
            if not all(passed(entry, 'valid') for entry in deps[1:]):
                return False, 'not_applicable_native_roi_validity', None
            return True, None, None
    raise ValueError(f'Unknown condition {condition}.')


def public_view(record):
    """The path-free part of a worker record; withheld entirely if anything path-like remains."""
    if not isinstance(record, dict):
        return None
    view = {key: value for key, value in record.items() if key != 'private'}
    if PATH_PATTERN.search(json.dumps(view, sort_keys=True, allow_nan=False, default=str)):
        return {'item': record.get('item'), 'public_record_withheld': 'path-like text in worker record'}
    return view


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    for variable in THREAD_VARIABLES:
        environment[variable] = '1'
    return environment


def emit(handle, value, sync=False):
    handle.write(json.dumps(value, sort_keys=True, allow_nan=False)+'\n')
    handle.flush()
    if sync:
        os.fsync(handle.fileno())


def guarded_power_state(function):
    """Recording the power state (Section 1.5 item 7) can never stop the scheduler: any error gives a minimal record."""
    def call():
        try:
            state = function()
        except Exception as error:  # noqa: BLE001
            return {'utc': now(), 'available': False, 'error': type(error).__name__}
        return state if isinstance(state, dict) else {'utc': now(), 'available': False, 'error': 'no_record'}
    return call


def frozen_power_state(preflight_module):
    """preflight.power_state() re-reads the power-scheme names from revision_harness.py on every call. They are read
    once here, before the first worker, so that no call during the run depends on a file another process may edit."""
    try:
        constants = preflight_module.harness_constants_power()
        constants = {'POWER_SCHEMES': dict(constants['POWER_SCHEMES']),
                     'POWER_OVERLAYS': dict(constants['POWER_OVERLAYS'])}
    except Exception:  # noqa: BLE001
        constants = {'POWER_SCHEMES': {}, 'POWER_OVERLAYS': {}}
    preflight_module.harness_constants_power = lambda: constants
    return guarded_power_state(preflight_module.power_state)


class AttemptLock:
    """An exclusive lock on REVPRIV/E1/attempt.lock. The launcher holds it from before its first worker until its run
    record is written; --close-out takes it before reading anything. The operating system releases the lock when the
    holding process ends, also on a hard termination, so a close-out can never run beside a live launcher (it would
    record running items as started_without_record and make the launcher fail on its own ledger), and two close-outs
    cannot run at once."""

    def __init__(self, folder):
        self.path = Path(folder)/'attempt.lock'
        self.handle = None

    def acquire(self, create_folder=True):
        """create_folder=False (close-out): never create the attempt folder; a missing folder refuses the lock."""
        if create_folder:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        elif not self.path.parent.is_dir():
            return False
        handle = open(self.path, 'a+b')
        try:
            handle.seek(0)
            if sys.platform == 'win32':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False
        self.handle = handle
        return True

    def release(self):
        if self.handle is None:
            return
        try:
            self.handle.seek(0)
            if sys.platform == 'win32':
                import msvcrt
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            self.handle.close()
            self.handle = None


class WorkerJob:
    """A Windows job object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE: every worker (and its children) ends when the
    launcher ends, including on TerminateProcess or a closed console, so no orphaned worker keeps writing records."""

    def __init__(self):
        self.handle, self.kernel, self.assigned, self.errors = None, None, 0, []
        if sys.platform != 'win32':
            self.errors.append('not_windows')
            return
        try:
            import ctypes
            from ctypes import wintypes
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.CreateJobObjectW.restype = wintypes.HANDLE
            kernel.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
            kernel.SetInformationJobObject.restype = wintypes.BOOL
            kernel.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
            kernel.AssignProcessToJobObject.restype = wintypes.BOOL
            kernel.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
            kernel.CloseHandle.argtypes = (wintypes.HANDLE,)

            class BasicLimit(ctypes.Structure):
                _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64),
                            ('LimitFlags', wintypes.DWORD), ('MinimumWorkingSetSize', ctypes.c_size_t),
                            ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', wintypes.DWORD),
                            ('Affinity', ctypes.c_size_t), ('PriorityClass', wintypes.DWORD),
                            ('SchedulingClass', wintypes.DWORD)]

            class IoCounters(ctypes.Structure):
                _fields_ = [(name, ctypes.c_uint64) for name in (
                    'ReadOperationCount', 'WriteOperationCount', 'OtherOperationCount', 'ReadTransferCount',
                    'WriteTransferCount', 'OtherTransferCount')]

            class ExtendedLimit(ctypes.Structure):
                _fields_ = [('BasicLimitInformation', BasicLimit), ('IoInfo', IoCounters),
                            ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                            ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]

            handle = kernel.CreateJobObjectW(None, None)
            if not handle:
                self.errors.append(f'CreateJobObjectW:{ctypes.get_last_error()}')
                return
            info = ExtendedLimit()
            info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not kernel.SetInformationJobObject(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
                self.errors.append(f'SetInformationJobObject:{ctypes.get_last_error()}')
                kernel.CloseHandle(handle)
                return
            self.handle, self.kernel = handle, kernel
        except (OSError, AttributeError, ValueError) as error:
            self.errors.append(type(error).__name__)

    def assign(self, process):
        if self.handle is None:
            return False
        if self.kernel.AssignProcessToJobObject(self.handle, int(process._handle)):
            self.assigned += 1
            return True
        self.errors.append('AssignProcessToJobObject')
        return False

    def close(self):
        if self.handle is not None:
            self.kernel.CloseHandle(self.handle)
            self.handle = None

    def record(self):
        return {'kill_on_launcher_exit': self.assigned > 0 or self.handle is not None, 'workers_assigned': self.assigned,
                'errors': self.errors[:20]}


def close_open_items(items, finals, decisions, finish, reason, caused):
    """After an interruption: an item whose dependencies all reached their own final states (none of them caused by the
    interruption) gets the state its pre-specified condition gives (not_attempted, with the rule's reason) if that
    condition says it would not run. Every other open item is unstarted; caused collects the items whose state the
    interruption caused (killed workers, unstarted items), so that their dependents are unstarted as well."""
    for item in items:
        name = item['item']
        if name in finals:
            continue
        dependencies = item['depends_on']
        if all(dependency in finals for dependency in dependencies) and not any(d in caused for d in dependencies):
            try:
                run_it, why, _ = evaluate(item, decisions)
            except Exception:  # noqa: BLE001
                run_it, why = True, None
            if not run_it:
                finish(item, 'not_attempted', why)
                continue
        finish(item, 'unstarted', reason)
        caused.add(name)


def ledger_entry(item, state, reason, route, record, record_sha256, exit_code):
    view = public_view(record)
    return {'item': item['item'], 'index': item['index'], 'unit_key': item['unit_key'], 'arm': item['arm'],
            'stage': item['stage'], 'kind': item['kind'], 'engine': item['engine'], 'alternative': item['alternative'],
            'environment': item['environment'], 'final_state': state, 'reason_code': reason, 'route': route,
            'worker_exit_code': exit_code, 'record': view, 'record_sha256': record_sha256,
            'public_record_withheld': bool(isinstance(view, dict) and 'public_record_withheld' in view)}


CODE_CHANGED = 'worker_code_changed_during_run'
WORKER_CODE_FAILURES = ('worker_code_differs', 'worker_code_import_failed')


def run_plan(plan, plan_path, plan_sha256, public_dir, private_dir, roots_path, interpreters, *,
             max_workers=MAX_WORKERS, timeout=TIMEOUT_SECONDS, power_state=None, log=print, worker_script=None,
             attempt_lock=None, code_drift=None):
    """Run every planned item once; return the ledger entries in plan order.

    attempt_lock: the AttemptLock the caller already holds (run_e1.main holds it until the run record is written);
    without one, run_plan takes the lock itself for its duration. worker_script exists for the self-test's stand-in
    workers only; the study always runs e1_worker.py. code_drift: called before every worker start, returns the names
    of E1 worker files that differ from the plan; the default re-hashes them (worker_code_drift). Only the self-test's
    stand-in plans, which bind no worker code, replace it."""
    if not 1 <= max_workers <= MAX_WORKERS:
        raise ValueError('At most 6 concurrent workers are allowed.')
    if code_drift is None:
        def code_drift():
            return worker_code_drift(plan)
    own_lock = None
    if attempt_lock is None:
        own_lock = AttemptLock(private_dir)
        if not own_lock.acquire():
            raise SystemExit('Another process holds this E1 attempt (attempt.lock); no worker was started.')
    try:
        return _run_plan(plan, plan_path, plan_sha256, public_dir, private_dir, roots_path, interpreters,
                         max_workers, timeout, power_state, log, worker_script, code_drift)
    finally:
        if own_lock is not None:
            own_lock.release()


def _run_plan(plan, plan_path, plan_sha256, public_dir, private_dir, roots_path, interpreters, max_workers, timeout,
              power_state, log, worker_script, code_drift):
    worker = Path(worker_script) if worker_script else HERE/'e1_worker.py'
    power_state = guarded_power_state(power_state or (lambda: {'utc': now(), 'available': False}))
    directories = {name: private_dir/name for name in ('records', 'logs', 'contexts', 'artifacts', 'vectors',
                                                        'anatomical', 'run_cwd')}
    for directory in directories.values():
        directory.mkdir(parents=True, exist_ok=False)
    items = plan['items']
    native = [item['item'] for item in items if item['arm'] == 'native']
    finals, decisions, running, records, hashes = {}, {}, {}, {}, {}
    environment = child_environment()
    interrupted = None
    # stop: set when the E1 worker code differs from the plan; caused: items whose state the stop or an interruption
    # caused (their dependents are then unstarted, not decided by their condition).
    stop, caused = {}, set()
    job = WorkerJob()
    journal = (public_dir/'ledger_journal.jsonl').open('x', encoding='utf-8', newline='\n')
    starts = (public_dir/'attempt_starts.jsonl').open('x', encoding='utf-8', newline='\n')

    journal_failures = []

    def finish(item, state, reason=None, route=None, window=None, exit_code=None):
        name = item['item']
        entry = ledger_entry(item, state, reason, route, records.get(name), hashes.get(name), exit_code)
        if window is not None:
            entry.update(window)
        finals[name] = entry
        # Conditions are evaluated on the complete private record, never on the path-filtered public view.
        decisions[name] = {'final_state': state, 'reason_code': reason, 'record': records.get(name)}
        try:
            emit(journal, entry, sync=True)
        except OSError as error:
            journal_failures.append(type(error).__name__)
        return entry

    def launch(item, route):
        index = item['index']
        result_path = directories['records']/f'{index:05d}.json'
        context_path = directories['contexts']/f'{index:05d}.json'
        window = {'power_before': power_state(), 'utc_start': now()}
        emit(starts, {'event': 'launch', 'item': item['item'], 'index': index, 'utc_start': window['utc_start']},
             sync=True)
        handle = None
        try:
            context = {'item': item['item'], 'route': route, 'roots': str(roots_path),
                       'directories': {name: str(path) for name, path in directories.items()},
                       'dependencies': {name: {'final_state': decisions[name]['final_state'],
                                               'record': decisions[name]['record']} for name in item['depends_on']}}
            context_path.write_text(json.dumps(context, sort_keys=True, allow_nan=False, default=str)+'\n',
                                    encoding='utf-8')
            command = [str(interpreters[item['environment']]), '-I', '-B', '-X', 'utf8', str(worker),
                       '--plan', str(plan_path), '--plan-sha256', plan_sha256, '--item', item['item'],
                       '--context', str(context_path), '--result', str(result_path)]
            handle = (directories['logs']/f'{index:05d}.log').open('wb')
            process = subprocess.Popen(command, cwd=directories['run_cwd'], env=environment, stdout=handle,
                                       stderr=subprocess.STDOUT)
        except Exception as error:  # noqa: BLE001  (one item that cannot start never stops the experiment)
            if handle is not None:
                handle.close()
            emit(starts, {'event': 'launch_failed', 'item': item['item'], 'index': index,
                          'exception_type': type(error).__name__, 'utc': now()}, sync=True)
            window.update(utc_end=now(), wall_seconds=0., power_after=power_state())
            finish(item, 'failed', 'worker_launch_failed', route, window, None)
            return
        t0 = time.perf_counter()
        job.assign(process)
        running[item['item']] = {'item': item, 'process': process, 'handle': handle, 't0': t0,
                                 'window': window, 'route': route, 'result_path': result_path}

    def collect(name, timed_out=False, killed=False):
        run = running.pop(name)
        process, item = run['process'], run['item']
        if timed_out or killed:
            try:
                process.kill()
            except OSError:
                pass
        exit_code = process.wait()
        run['handle'].close()
        wall = time.perf_counter()-run['t0']
        end = now()
        window = dict(run['window'], utc_end=end, wall_seconds=wall, power_after=power_state())
        # A host suspend shows as a gap between the UTC interval and the monotonic worker time (Section 1.5 item 7).
        window['utc_interval_minus_wall_seconds'] = (datetime.fromisoformat(end) -
                                                     datetime.fromisoformat(run['window']['utc_start'])).total_seconds()-wall
        record = None
        if run['result_path'].is_file():
            try:
                data = run['result_path'].read_bytes()
                record = json.loads(data.decode('utf-8'))
                if not isinstance(record, dict) or record.get('item') != name:
                    record = None
                else:
                    hashes[name] = hashlib.sha256(data).hexdigest()
            except (OSError, ValueError):
                record = None
        if record is not None:
            records[name] = record
        if timed_out:
            return finish(item, 'timeout', 'worker_timeout', run['route'], window, None)
        if record is None:
            return finish(item, 'started_without_record', 'worker_interrupted' if killed else 'worker_record_unavailable',
                          run['route'], window, exit_code)
        if record.get('completed'):
            return finish(item, 'completed', None, run['route'], window, exit_code)
        state = 'not_constructible' if record.get('final_state_hint') == 'not_constructible' else 'failed'
        reason = record.get('reason_code') or 'worker_failed'
        code_gate_failed = ((record.get('gates') or {}).get('code') or {}).get('passed') is False or \
            (record.get('code_gate') or {}).get('passed') is False
        if str(reason).startswith(WORKER_CODE_FAILURES) or code_gate_failed:
            # The worker's own code gate saw E1 code that differs from the plan (Section 1.4): no further worker starts.
            caused.add(name)
            if not stop:
                stop.update(reason=CODE_CHANGED, detected_by='worker code gate', item=name, worker_reason=reason,
                            utc=now())
        return finish(item, state, reason, run['route'], window, exit_code)

    def code_unchanged():
        """Section 1.4: the E1 worker code still equals the plan; otherwise no further worker is started."""
        try:
            differs = list(code_drift())
        except Exception as error:  # noqa: BLE001  (an unreadable file is a difference)
            differs = [f'code_check_error:{type(error).__name__}']
        if differs and not stop:
            stop.update(reason=CODE_CHANGED, detected_by='launcher before a worker start', files=differs, utc=now())
            log(json.dumps({'launch_stopped': CODE_CHANGED, 'files': differs}))
        return not differs

    ledger, summary = [], None
    try:
        while len(finals) < len(items):
            for name in list(running):
                run = running[name]
                if run['process'].poll() is not None:
                    entry = collect(name)
                    log(json.dumps({'done': len(finals), 'of': len(items), 'item': name,
                                    'final_state': entry['final_state']}))
                elif time.perf_counter()-run['t0'] > timeout:
                    entry = collect(name, timed_out=True)
                    log(json.dumps({'done': len(finals), 'of': len(items), 'item': name,
                                    'final_state': entry['final_state']}))
            if stop:
                # No further worker starts; running workers finish (or time out) and keep their states.
                if not running:
                    break
                time.sleep(.2)
                continue
            native_open = any(name not in finals for name in native)
            for item in items:
                name = item['item']
                if name in finals or name in running:
                    continue
                if item['arm'] == 'anatomical' and native_open:
                    break
                if any(dependency not in finals for dependency in item['depends_on']):
                    continue
                run_it, reason, route = evaluate(item, decisions)
                if not run_it:
                    finish(item, 'not_attempted', reason)
                    continue
                if len(running) >= max_workers:
                    continue
                if not code_unchanged():
                    break
                launch(item, route)
            time.sleep(.2)
        if stop:
            interrupted = stop['reason']
            close_open_items(items, finals, decisions, finish, CODE_CHANGED, caused)
    except BaseException as error:
        # Interruption (for example Ctrl+C or a launcher fault): running workers are stopped and keep their state;
        # nothing is retried; open items get the state their condition gives, otherwise unstarted.
        interrupted = type(error).__name__
        traceback.print_exc()
        for name in list(running):
            run = running.get(name)
            try:
                collect(name, killed=True)
            except BaseException:  # noqa: BLE001
                running.pop(name, None)
                if run is not None and name not in finals:
                    try:
                        run['process'].kill()
                    except OSError:
                        pass
                    finish(run['item'], 'started_without_record', 'worker_interrupted', run['route'])
            if finals.get(name, {}).get('final_state') == 'started_without_record':
                caused.add(name)
        close_open_items(items, finals, decisions, finish, 'launcher_interrupted', caused)
    finally:
        try:
            # Safety net if the interruption handler itself failed: a worker still running is stopped and recorded as
            # started_without_record, every other open item as unstarted, so the ledger always gives one final state
            # to every planned item (Section 1.5 item 1).
            for name in list(running):
                run = running.pop(name)
                try:
                    run['process'].kill()
                except OSError:
                    pass
                if name not in finals:
                    finish(run['item'], 'started_without_record', 'worker_interrupted', run['route'])
            for item in items:
                if item['item'] not in finals:
                    finish(item, 'unstarted', 'launcher_interrupted')
            ledger = [finals[item['item']] for item in items if item['item'] in finals]
            with (public_dir/'ledger.jsonl').open('x', encoding='utf-8', newline='\n') as handle:
                for entry in ledger:
                    emit(handle, entry)
                os.fsync(handle.fileno())
            summary = summarise(plan, ledger, interrupted, job.record())
            summary['ledger_journal_write_failures'] = len(journal_failures)
            summary['launch_stop'] = dict(stop) if stop else None
            write_json(public_dir/'summary.json', summary)
        finally:
            journal.close()
            starts.close()
            job.close()
    stray = sorted(path.relative_to(directories['run_cwd']).as_posix() for path in directories['run_cwd'].rglob('*'))
    return ledger, summary, stray


def summarise(plan, ledger, interrupted=None, job=None):
    counts = {}
    for entry in ledger:
        key = f"{entry['arm']}|{entry['kind']}|{entry['final_state']}"
        counts[key] = counts.get(key, 0)+1
    reasons = {}
    for entry in ledger:
        if entry['reason_code']:
            key = f"{entry['kind']}|{entry['reason_code']}"
            reasons[key] = reasons.get(key, 0)+1

    def gate(stage, field):
        selected = [entry for entry in ledger if entry['stage'] == stage]
        return {'planned': sum(item['stage'] == stage for item in plan['items']), 'final': len(selected),
                'completed': sum(entry['final_state'] == 'completed' for entry in selected),
                'passed': sum(passed(entry, field) for entry in selected)}

    off_line = sum(any((entry.get(key) or {}).get('ac_line') not in ('online', None) for key in
                       ('power_before', 'power_after')) for entry in ledger)
    gaps = [entry['utc_interval_minus_wall_seconds'] for entry in ledger
            if isinstance(entry.get('utc_interval_minus_wall_seconds'), (int, float))]
    return {'schema': 'radaccord-revision-e1-run-summary-1', 'label': LABEL, 'experiment': EXPERIMENT,
            'planned_items': len(plan['items']), 'final_items': len(ledger), 'interrupted': interrupted,
            'final_state_counts': counts, 'reason_counts': reasons,
            'gates': {'bounds': gate('B', 'gate_passed'), 'route': gate('G', 'route_gate_passed'),
                      'regeneration': gate('R', 'gate_passed'), 'validity': gate('V', 'valid')},
            'workers_with_ac_line_not_online': off_line,
            'workers_with_power_state_error': sum(any('error' in (entry.get(key) or {}) for key in
                                                      ('power_before', 'power_after')) for entry in ledger),
            'max_utc_interval_minus_wall_seconds': max(gaps) if gaps else None,
            'public_records_withheld': sum(bool(entry.get('public_record_withheld')) for entry in ledger),
            'worker_job_object': job,
            'scope': 'Execution states only; endpoints are computed by analysis/e1_analysis.py.'}


def read_tolerant(path):
    """JSON lines of an append-only file; a last line cut short by a hard termination is ignored and counted."""
    if not Path(path).is_file():
        return [], 0
    lines = Path(path).read_text(encoding='utf-8').splitlines()
    out, damaged = [], 0
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            if index != len(lines)-1:
                raise ValueError(f'{Path(path).name}: a line other than the last is damaged.')
            damaged += 1
    return out, damaged


def close_out(public_dir, private_dir):
    """Close a first attempt whose launcher ended without writing its run record (host restart, power loss, closed
    console, TerminateProcess). No worker is started and nothing is retried (Sections 0.4 and 1.5 item 2). Close-out
    first takes the attempt lock, so it never runs beside a live launcher. A complete ledger written by the launcher is
    kept as written and only the missing summary and run record are added. Otherwise an incomplete ledger file, if any, is
    retained under another name and the ledger is built from the journal: journalled final states are kept as
    journalled; an item whose worker was launched but never collected is started_without_record (a record the worker may
    have written after the launcher ended is not used, and its presence is noted); every other open item gets the state
    its pre-specified condition gives, otherwise unstarted. With no attempt to close (no run_metadata.json or no private
    folder) it refuses before creating anything, so that a later first launch still starts in new folders."""
    public_dir, private_dir = Path(public_dir), Path(private_dir)
    if not (public_dir/'run_metadata.json').is_file() or not private_dir.is_dir():
        raise SystemExit('There is no E1 attempt to close out here (no run_metadata.json, or no private folder): no '
                         'worker of this attempt was started. Nothing was written.')
    lock = AttemptLock(private_dir)
    if not lock.acquire(create_folder=False):
        raise SystemExit('The launcher of this E1 attempt, or another close-out, is still running (attempt.lock is '
                         'held); close-out runs only after it has ended. Nothing was written.')
    try:
        return _close_out(public_dir, private_dir)
    finally:
        lock.release()


def close_out_run_record(public_dir, metadata, summary, starts, closed, extra):
    preflight_record = json.loads((public_dir/'preflight.json').read_text(encoding='utf-8')) \
        if (public_dir/'preflight.json').is_file() else {}
    write_json(public_dir/'run_record.json', {
        'schema': 'radaccord-revision-run-record-1', 'protocol_id': PROTOCOL_ID, 'experiment': EXPERIMENT,
        'label': LABEL, 'protocol_section': '6', 'revision_freeze_sha256': metadata.get('revision_freeze_sha256'),
        'code_commit': metadata.get('code_commit'), 'code_files_sha256': metadata.get('code_files_sha256'),
        'deviations_md_sha256_at_start': (preflight_record.get('protocol_files_sha256_now') or {}).get(
            'protocol/revision_2026-12/DEVIATIONS.md'),
        'plan_sha256': metadata['plan_sha256'], 'ledger_sha256': sha256_file(public_dir/'ledger.jsonl'),
        'started_utc': min((start['utc_start'] for start in starts if 'utc_start' in start), default=None),
        'finished_utc': None, 'closed_out_utc': closed, 'max_concurrent_workers': metadata.get('max_concurrent_workers'),
        'timeout_seconds_per_worker': TIMEOUT_SECONDS, 'final_state_counts': summary['final_state_counts'],
        'interrupted': summary['interrupted'], 'launch_stop': summary.get('launch_stop'),
        'attempt': metadata.get('attempt', 'first'), 'technical_retry': metadata.get('technical_retry'),
        'interpretations_sha256': metadata.get('interpretations_sha256'),
        'preflight_passed': preflight_record.get('passed'), **extra})


def _close_out(public_dir, private_dir):
    if (public_dir/'run_record.json').exists():
        raise SystemExit('This E1 attempt already has its run record; there is nothing to close out.')
    metadata = json.loads((public_dir/'run_metadata.json').read_text(encoding='utf-8'))
    if sha256_file(public_dir/'plan.json') != metadata['plan_sha256']:
        raise SystemExit('The E1 plan differs from the SHA-256 recorded before the first worker.')
    plan = json.loads((public_dir/'plan.json').read_text(encoding='utf-8'))
    items = plan['items']
    starts, damaged_starts = read_tolerant(public_dir/'attempt_starts.jsonl')
    closed = now()
    retained = {}
    if (public_dir/'ledger.jsonl').exists():
        existing, damaged = read_tolerant(public_dir/'ledger.jsonl')
        if not damaged and [entry.get('item') for entry in existing] == [item['item'] for item in items]:
            # The launcher wrote its complete ledger and ended before its run record: the ledger stays as written.
            if (public_dir/'summary.json').is_file():
                summary = json.loads((public_dir/'summary.json').read_text(encoding='utf-8'))
            else:
                # The ledger gives every item its final state; the run counts as interrupted only if the ledger shows
                # items stopped or left unstarted by an interruption (a technical retry needs an interrupted attempt).
                stopped = sorted({entry.get('reason_code') for entry in existing if entry.get('reason_code') in
                                  ('launcher_interrupted', 'worker_interrupted', CODE_CHANGED)})
                summary = summarise(plan, existing, 'launcher_ended_after_writing_its_ledger (ledger shows: '
                                    + ', '.join(stopped)+')' if stopped else None)
                summary.update(closed_out_utc=closed, launcher_ended_before_writing_its_summary=True)
                write_json(public_dir/'summary.json', summary)
            close_out_run_record(public_dir, metadata, summary, starts, closed,
                                 {'ledger_written_by': 'launcher', 'run_record_written_by': 'close-out'})
            return existing, summary
        # An incomplete ledger file (the launcher ended while writing it) is kept under another name, never deleted.
        for name, kept in (('ledger.jsonl', 'ledger_incomplete_retained.jsonl'),
                           ('summary.json', 'summary_incomplete_retained.json')):
            if (public_dir/name).exists():
                (public_dir/name).rename(public_dir/kept)
                retained[name] = kept
    journal, damaged_journal = read_tolerant(public_dir/'ledger_journal.jsonl')
    finals, decisions = {}, {}
    for entry in journal:
        if entry['item'] in finals:
            raise SystemExit('The ledger journal holds two final states for one item.')
        record = None
        if entry.get('record_sha256'):
            path = private_dir/'records'/f"{entry['index']:05d}.json"
            if path.is_file():
                data = path.read_bytes()
                if hashlib.sha256(data).hexdigest() == entry['record_sha256']:
                    record = json.loads(data.decode('utf-8'))
        finals[entry['item']] = entry
        decisions[entry['item']] = {'final_state': entry['final_state'], 'reason_code': entry['reason_code'],
                                    'record': record}
    launched = {start['item'] for start in starts if start.get('event', 'launch') == 'launch'}

    def finish(item, state, reason=None, route=None, window=None, exit_code=None, **extra):
        entry = ledger_entry(item, state, reason, route, None, None, exit_code)
        entry.update(closed_out_utc=closed, **extra)
        finals[item['item']] = entry
        decisions[item['item']] = {'final_state': state, 'reason_code': reason, 'record': None}
        return entry

    launch_failed = {start['item'] for start in starts if start.get('event') == 'launch_failed'}
    caused = set()
    for item in items:
        if item['item'] in finals:
            continue
        if item['item'] in launch_failed:
            # The worker could not be started; the launcher ended before journalling that failure.
            finish(item, 'failed', 'worker_launch_failed')
        elif item['item'] in launched:
            record_file = private_dir/'records'/f"{item['index']:05d}.json"
            finish(item, 'started_without_record', 'launcher_ended_while_worker_ran',
                   record_file_present_after_launcher_ended=record_file.is_file())
            caused.add(item['item'])
    close_open_items(items, finals, decisions, finish, 'launcher_ended_before_start', caused)
    ledger = [finals[item['item']] for item in items]
    with (public_dir/'ledger.jsonl').open('x', encoding='utf-8', newline='\n') as handle:
        for entry in ledger:
            emit(handle, entry)
        os.fsync(handle.fileno())
    summary = summarise(plan, ledger, 'launcher_ended (closed out without starting any worker)')
    summary.update(closed_out_utc=closed, damaged_last_journal_lines=damaged_journal,
                   damaged_last_attempt_start_lines=damaged_starts, incomplete_files_retained=retained)
    write_json(public_dir/'summary.json', summary)
    close_out_run_record(public_dir, metadata, summary, starts, closed,
                         {'ledger_written_by': 'close-out (from the journal)', 'run_record_written_by': 'close-out',
                          'incomplete_files_retained': retained})
    return ledger, summary


def refuse_existing(*paths):
    """E1 is never re-run over a first attempt (Section 0.4): every output folder must be new."""
    if any(Path(path).exists() for path in paths):
        raise SystemExit('E1 output folders already exist; E1 is never re-run over a first attempt.')


def pre_start(preflight_result, e0_record, plan_function, deviations_text=None, first_plan=None):
    """Every check that precedes the first write to the E1 output folders, in memory. Returns (plan, refusals).

    deviations_text: DEVIATIONS.md as committed (read from the protocol folder if not given); it must record the SHA-256
    of the E1 interpretations (pre-execution amendment, Sections 0.4 and 14). first_plan: for a technical retry, the plan
    of the first attempt, which the plan built now must equal except for its generation time (Section 1.5 item 2)."""
    passed_preflight, public_preflight, _ = preflight_result
    refusals = []
    if not passed_preflight:
        failed = sorted(name for name, value in (public_preflight.get('checks') or {}).items() if not value)
        refusals.append('preflight failed: '+(', '.join(failed) or 'unknown'))
    # Section 4: E1 starts only after E0 passed for both engines (72/72 each; 144/144 in the freeze record).
    if e0_record.get('verdict') != 'PASS' or e0_record.get('slots_passing_all_checks') != 144 or \
            e0_record.get('slots_total') != 144:
        refusals.append('E0 did not pass for both engines')
    if deviations_text is None:
        deviations_text = (PROTOCOL_DIR/'DEVIATIONS.md').read_text(encoding='utf-8')
    amendment = amendment_refusal(deviations_text)
    if amendment:
        refusals.append(amendment)
    plan = None
    if not refusals:
        try:
            plan = validate_study_plan(plan_function(preflight_code_identity(public_preflight)))
        except Exception as error:  # noqa: BLE001  (any failure to build the plan refuses the launch)
            refusals.append(f'the plan could not be built ({type(error).__name__}: {error})')
    if plan is not None and first_plan is not None and not identical_plans(first_plan, plan):
        refusals.append('the plan built now differs from the plan of the first attempt (inputs, code or configuration '
                        'are not identical; Section 1.5 item 2)')
        plan = None
    return plan, refusals


def record_refusal(revpriv, public_preflight, refusals):
    """A refused launch is recorded privately with a time stamp, outside the E1 output folders."""
    folder = Path(revpriv)/'E1_refusals'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    write_json(path, {'schema': 'radaccord-revision-e1-refusal-1', 'experiment': EXPERIMENT, 'refused_utc': now(),
                      'refusals': refusals, 'preflight': public_preflight,
                      'note': 'No E1 output folder was created and no worker was started.'})
    return path


def hold_awake():
    """Keep the host from sleeping while workers run (SetThreadExecutionState on the launcher's thread)."""
    if sys.platform != 'win32':
        return {'held': False, 'reason': 'not Windows'}
    try:
        import ctypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.SetThreadExecutionState.restype = ctypes.c_uint32
        kernel.SetThreadExecutionState.argtypes = (ctypes.c_uint32,)
        previous = kernel.SetThreadExecutionState(0x80000000 | 0x00000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        return {'held': previous != 0, 'api': 'SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)',
                'held_from_utc': now()}
    except (OSError, AttributeError) as error:
        return {'held': False, 'reason': type(error).__name__}


def release_awake():
    if sys.platform == 'win32':
        try:
            import ctypes
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.SetThreadExecutionState.restype = ctypes.c_uint32
            kernel.SetThreadExecutionState.argtypes = (ctypes.c_uint32,)
            kernel.SetThreadExecutionState(0x80000000)  # ES_CONTINUOUS
        except (OSError, AttributeError):
            pass
    return now()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', type=Path)
    parser.add_argument('--workers', type=int, default=MAX_WORKERS)
    parser.add_argument('--close-out', action='store_true',
                        help='write the ledger and run record of an attempt whose launcher ended without writing them; '
                             'no worker runs, and it refuses while the launcher still holds the attempt lock')
    parser.add_argument('--attempt', default='first', help='with --close-out: first (default) or technical_retry_<n>')
    parser.add_argument('--technical-retry', metavar='REASON',
                        help='run the byte-identical plan of the first attempt in new folders after an interruption that '
                             'is an infrastructure failure (Section 1.5 item 2); REASON names that failure')
    parser.add_argument('--print-amendment', action='store_true',
                        help='print the DEVIATIONS.md entry that records the E1 interpretations; nothing else runs')
    args = parser.parse_args()
    if args.print_amendment:
        print(amendment_entry((PROTOCOL_DIR/'DEVIATIONS.md').read_text(encoding='utf-8')), end='')
        return
    if args.roots is None:
        raise SystemExit('Give --roots (the private roots manifest).')
    if not 1 <= args.workers <= MAX_WORKERS:
        raise SystemExit('Use 1 to 6 concurrent workers.')
    if args.close_out and args.technical_retry is not None:
        raise SystemExit('Use either --close-out or --technical-retry.')
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    public_root, private_root = ROOT/'results'/'revision_2026_12', Path(roots['roots']['REVPRIV'])
    if args.close_out:
        public_base, private_base = attempt_folders(public_root, private_root, args.attempt)
        ledger, summary = close_out(public_base, private_base)
        print(json.dumps({'attempt': args.attempt, 'closed_out_items': len(ledger),
                          'final_state_counts': summary['final_state_counts']}, indent=1))
        return
    retry, first_plan_bytes = None, None
    if args.technical_retry is not None:
        problem = retry_reason_problem(args.technical_retry)
        if problem:
            raise SystemExit(problem+' Nothing was written.')
        number, earlier = technical_retry_state(public_root, private_root)
        first_public, _ = attempt_folders(public_root, private_root, 'first')
        first_plan_bytes = (first_public/'plan.json').read_bytes()
        if hashlib.sha256(first_plan_bytes).hexdigest() != earlier[0]['plan_sha256']:
            raise SystemExit('The plan of the first attempt differs from its run record. Nothing was written.')
        retry = {'number': number, 'attempt': f'technical_retry_{number}', 'reason': args.technical_retry.strip(),
                 'earlier_attempts': earlier, 'rule': 'Section 1.5 item 2: identical inputs, code and configuration; '
                                                     'labelled separately; earlier attempts kept and reported'}
    sys.path.insert(0, str(HERE))
    import preflight as preflight_module  # noqa: E402
    code = [HERE/name for name in ('run_e1.py', 'e1_worker.py', 'bounds.py', 'challenge_bounds.py',
                                   'revision_harness.py', 'preflight.py')] + [HERE/'analysis'/'e1_analysis.py']
    preflight_result = preflight_module.preflight(args.roots, EXPERIMENT, [*ENGINES.values(), ORACLE, TOOLS],
                                                  required_files=code)
    passed_preflight, public_preflight, private_preflight = preflight_result
    e0 = json.loads((PROTOCOL_DIR/'revision_freeze.json').read_text(encoding='utf-8'))['e0_record']
    first_plan = json.loads(first_plan_bytes.decode('utf-8')) if first_plan_bytes is not None else None
    plan, refusals = pre_start(preflight_result, e0, build_plan, first_plan=first_plan)
    print(json.dumps({'preflight_passed': passed_preflight, 'checks': public_preflight['checks'],
                      'refusals': refusals}, indent=1), flush=True)
    if refusals:
        path = record_refusal(roots['roots']['REVPRIV'], public_preflight, refusals)
        raise SystemExit(f'E1 was not started ({"; ".join(refusals)}). Nothing was written to the E1 output folders; '
                         f'the refusal is recorded privately as {path.name}.')
    public_base, private_base = attempt_folders(public_root, private_root, retry['attempt'] if retry else 'first')
    refuse_existing(private_base, public_base)
    write_json(public_base/'preflight.json', public_preflight)
    write_json(private_base/'preflight_private.json', private_preflight)
    lock = AttemptLock(private_base)
    if not lock.acquire():
        raise SystemExit('Another process holds this E1 attempt (attempt.lock); no worker was started.')
    try:
        run_attempt(args, roots, plan, public_preflight, private_base, public_base, preflight_module, lock,
                    retry=retry, plan_bytes=first_plan_bytes)
    finally:
        lock.release()


def run_attempt(args, roots, plan, public_preflight, private_base, public_base, preflight_module, lock, retry=None,
                plan_bytes=None):
    """Plan, run metadata, every item, then the run record, all while the attempt lock is held. A technical retry writes
    the first attempt's plan bytes unchanged (plan_bytes), so that both attempts bind the same plan SHA-256."""
    passed_preflight = public_preflight['passed']
    plan_path = public_base/'plan.json'
    if plan_bytes is None:
        write_json(plan_path, plan)
    else:
        with plan_path.open('xb') as handle:
            handle.write(plan_bytes)
        plan = json.loads(plan_bytes.decode('utf-8'))
    plan_sha256 = sha256_file(plan_path)
    interpreters = {name: Path(roots['environments'][name]) for name in (*ENGINES.values(), ORACLE)}
    power_state = frozen_power_state(preflight_module)
    awake = hold_awake()
    metadata = {'schema': 'radaccord-revision-e1-run-metadata-1', 'protocol_id': PROTOCOL_ID, 'experiment': EXPERIMENT,
                'label': LABEL, 'protocol_section': '6', 'plan': 'plan.json', 'plan_sha256': plan_sha256,
                'plan_sha256_recorded_utc': now(), 'planned_items': len(plan['items']),
                'planned_extractions': plan['counts']['extraction_items'], 'units': plan['counts']['units_by_role'],
                'revision_freeze_sha256': public_preflight['revision_freeze_sha256'],
                'code_commit': public_preflight['code_commit'], 'code_files_sha256': public_preflight['code_files_sha256'],
                'worker_code_sha256': plan['code']['worker_code_sha256'],
                'environments': public_preflight['environments'], 'max_concurrent_workers': args.workers,
                'timeout_seconds_per_worker': TIMEOUT_SECONDS, 'native_threads': 1, 'retry': 'none',
                'attempt': retry['attempt'] if retry else 'first', 'technical_retry': retry,
                'interpretations_sha256': plan['settings']['interpretations_sha256'],
                'deviations_md_records_interpretations': True, 'public_push_state': public_push_state(),
                'sleep_prevention': awake,
                'operator_rule': 'nothing in this repository (scripts/revision_2026_12 included) is edited, committed, '
                                 'stashed or cleaned while E1 runs; the launcher stops starting workers if the E1 worker '
                                 'code changes'}
    write_json(public_base/'run_metadata.json', metadata)
    started = now()
    try:
        ledger, summary, stray = run_plan(plan, plan_path, plan_sha256, public_base, private_base, args.roots,
                                          interpreters, max_workers=args.workers, power_state=power_state,
                                          log=lambda text: print(text, flush=True), attempt_lock=lock)
    finally:
        released = release_awake()
    write_json(private_base/'execution_private.json', {
        'schema': 'radaccord-revision-execution-private-1', 'experiment': EXPERIMENT,
        'interpreters': {name: str(path) for name, path in interpreters.items()},
        'private_directory': str(private_base), 'stray_files_in_working_directory': stray})
    write_json(public_base/'run_record.json', {
        'schema': 'radaccord-revision-run-record-1', 'protocol_id': PROTOCOL_ID, 'experiment': EXPERIMENT,
        'label': LABEL, 'protocol_section': '6', 'revision_freeze_sha256': public_preflight['revision_freeze_sha256'],
        'code_commit': public_preflight['code_commit'], 'code_files_sha256': public_preflight['code_files_sha256'],
        'deviations_md_sha256_at_start': public_preflight['protocol_files_sha256_now'][
            'protocol/revision_2026-12/DEVIATIONS.md'],
        'plan_sha256': plan_sha256, 'ledger_sha256': sha256_file(public_base/'ledger.jsonl'),
        'started_utc': started, 'finished_utc': now(), 'max_concurrent_workers': args.workers,
        'timeout_seconds_per_worker': TIMEOUT_SECONDS, 'final_state_counts': summary['final_state_counts'],
        'interrupted': summary['interrupted'], 'launch_stop': summary.get('launch_stop'),
        'attempt': metadata['attempt'], 'technical_retry': retry,
        'interpretations_sha256': metadata['interpretations_sha256'],
        'stray_files_in_working_directory': len(stray),
        'sleep_prevention': dict(awake, released_utc=released), 'preflight_passed': passed_preflight})
    print(json.dumps({'final_state_counts': summary['final_state_counts'], 'stray_files': len(stray),
                      'interrupted': summary['interrupted']}, indent=1))
    if summary['interrupted']:
        raise SystemExit(f"E1 was interrupted ({summary['interrupted']}); every item keeps its recorded state (no "
                         'automatic retry). A technical retry (Section 1.5 item 2) is a separate, labelled attempt.')


if __name__ == '__main__':
    main()
