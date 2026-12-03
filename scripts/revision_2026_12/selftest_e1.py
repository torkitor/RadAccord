"""Self-test of the E1 code on synthetic inputs only; no crop, Spleen volume or other study image is opened.

Parts (each runs in the named environment; --part all starts every part in its own interpreter):
  pyradiomics (ENV_PYR)     common checks; on synthetic crops with the frozen linear and cubic MR configurations and
                            the cubic CT configuration (ties, crop dependence, support-face voxels inside bbox(U)):
                            the frozen-style audit record, the bounds gate (source frame, re-derived declaration,
                            recomputed ambiguity counts), would-be L/nominal/U crop coverage against the [03]
                            reference formula, the frame-hash gate of resampleImage, L subset M_obs subset U, the
                            primary and fallback routes reproducing the full extraction exactly, and alternatives
                            that change the output; a containment failure seen by a real extraction; checkMask
                            refusing an invalid L; the worker code gate against the plan
  mirp        (ENV_MIRP_B)  common checks (erosion and dilation also against scipy.ndimage); for linear and cubic
                            MR: the frozen-style audit record and bounds gate, M3a/M3b labels and one-unit widths;
                            the dispatch hook: identity substitution reproduces the unhooked table (SHA-256 and
                            values digest), a substituted mask (and a changed voxel) changes the output, and I_lo,
                            I_hi, I_nom and the random images change only amb_int voxels; linear and cubic CT
                            negative controls; the MIRP validity check refusing an empty L
  oracle      (ENV_ORACLE)  regeneration with the frozen producer on a synthetic volume, witness arrays equal to
                            the frozen witness counts, gates (every criterion failing the gate on its own), NIfTI
                            write and bit-exact re-read
  launcher    (any)         the pure condition function (fallback rule, reason codes), the pre-start checks and
                            the launcher refusals (pre-execution amendment, technical-retry plan identity); the
                            amendment entry; close-out refusing, and creating nothing, without an attempt; the
                            technical-retry preconditions; the study plan built from the frozen records (219 units,
                            2,647 items, 2,406 extractions, Appendix B.1 strata and controls, E0b groups); the
                            scheduler with stand-in workers: decisions on private records, a power-state reader that
                            fails mid-run, a worker that cannot be launched, a failed containment check, an
                            interruption, an interruption handler that itself fails, E1 code changing during the run
                            (seen by the launcher or by a worker), close-out of a complete launcher ledger without
                            run record and of an incomplete ledger file, and a launcher terminated mid-run
                            (close-out refused while it still holds the attempt lock, then --close-out after it
                            ended); real workers refused by the code gate and a launch stopped before any worker;
                            then a synthetic mini plan through run_e1.run_plan with fresh workers in the three
                            environments (linear and cubic, MR and CT, both engines), including units built to fail
                            the bounds gate on each criterion, the route gates, and the regeneration and witness
                            gates: final states, conditions, ledger, journal, gates, vector files, digests,
                            path-free public output
  analysis    (ENV_TOOLS)   analysis functions on fabricated result sets with known answers (denominators, pooled
                            rows, special cases, three-state threshold flags, rows without a fully evaluated unit,
                            decision wording, hypotheses H1-H3 and the Section 6.7 statements, strata agreement,
                            ICC including n < 10 evaluated, P_s, Spearman rho, relative widths, positive controls,
                            VoxelVolume known in advance, per-slot gate rows, technical-retry attempts, input checks
                            including the self-contained ENV_TOOLS and code checks, figure), then the complete
                            analysis on the launcher part's outputs with fabricated spread units
Common checks: analyse() hash and refusal of an altered text; seed rule and reproducible draws; draw
application; erosion and dilation against a brute-force reference; the containment test.

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e1.py --part all --scratch <REVPRIV/selftest/e1_...>
        --roots <REVPRIV/roots.json>
The scratch folder must lie outside this repository and outside REVPRIV/E1 (the private folder of the real run).
"""
import argparse
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import run_e1  # noqa: E402  (standard library only)

PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/')
LINEAR_MR = {'imageType': {'Original': {}}, 'setting': {'binCount': 32, 'interpolator': 'sitkLinear',
                                                       'resampledPixelSpacing': [1.5, 1.5, 1.5]}}
CUBIC_MR = {'imageType': {'Original': {}}, 'setting': {'binCount': 32, 'interpolator': 'sitkBSpline',
                                                      'resampledPixelSpacing': [2.0, 2.0, 2.0]}}
LINEAR_CT = {'imageType': {'Original': {}}, 'setting': {'binWidth': 25.0, 'interpolator': 'sitkLinear',
                                                       'resampledPixelSpacing': [1.5, 1.5, 1.5]}}
CUBIC_CT = {'imageType': {'Original': {}}, 'setting': {'binWidth': 25.0, 'interpolator': 'sitkBSpline',
                                                      'resampledPixelSpacing': [2.0, 2.0, 2.0]}}
MIRP_LINEAR = {'anti_aliasing': True, 'base_discretisation_method': 'fixed_bin_number', 'base_discretisation_n_bins': 32,
               'base_feature_families': ['all'], 'new_spacing': 1.5, 'spline_order': 1}
MIRP_CUBIC = {**MIRP_LINEAR, 'new_spacing': 2.0, 'spline_order': 3}
# Each self-test configuration equals the frozen configuration of its workflow (checked against coverage_plan.json).
FROZEN_CONFIGS = (('linear_1p5_mr', 'pyradiomics', LINEAR_MR), ('cubic_2_mr', 'pyradiomics', CUBIC_MR),
                  ('linear_1p5_ct', 'pyradiomics', LINEAR_CT), ('cubic_2_ct', 'pyradiomics', CUBIC_CT),
                  ('linear_1p5_mr', 'mirp', MIRP_LINEAR), ('linear_1p5_ct', 'mirp', MIRP_LINEAR),
                  ('cubic_2_mr', 'mirp', MIRP_CUBIC), ('cubic_2_ct', 'mirp', MIRP_CUBIC))
TIED = {'kind': 'synthetic', 'seed': 11, 'shape': [36, 38, 26], 'radii': [11, 12, 7.5], 'base': 1180., 'amplitude': 160.,
        'gradient': 3., 'noise': 25., 'spacing': [1.25, 1.25, 1.37], 'origin': [-20., 13., 40.]}
# CT-like crop for PyRadiomics cubic_2_ct: nearest-neighbour mask ties, crop dependence (bbox(L) differs from bbox(U))
# and intensity-ambiguous support-face voxels inside bbox(U), as in the Lung cubic units.
LUNG_CUBIC_TIED = {**TIED, 'seed': 42, 'base': -300., 'amplitude': 200., 'noise': 30., 'integral': True,
                   'spacing': [0.75, 0.75, 1.25], 'centre_offset': [8., 0., 0.]}
UNTIED = {'kind': 'synthetic', 'seed': 13, 'shape': [30, 32, 24], 'radii': [9, 10, 7], 'base': 300., 'amplitude': 60.,
          'gradient': 1., 'noise': 8., 'spacing': [1.0, 1.0, 1.0], 'origin': [5., -8., 12.]}
MIRP_TIED = {**TIED, 'seed': 12, 'shape': [30, 32, 22], 'radii': [9, 10, 6.5]}
MIRP_UNTIED = {**UNTIED, 'seed': 14, 'spacing': [1.25, 1.25, 1.37]}
MIRP_CT = {**UNTIED, 'seed': 15, 'base': 40., 'amplitude': 30., 'noise': 12., 'integral': True,
           'spacing': [0.78125, 0.78125, 2.5]}
VOLUMES = {'synthetic_v5': {'kind': 'synthetic_volume', 'seed': 5, 'shape': [60, 56, 14], 'radii': [16, 14, 4.2],
                            'spacing': [0.79, 0.79, 4.0], 'origin': [10., -30., 50.]},
           'synthetic_v6': {'kind': 'synthetic_volume', 'seed': 6, 'shape': [58, 60, 13], 'radii': [15, 15, 4.],
                            'spacing': [0.83, 0.83, 4.0], 'origin': [-4., 6., 30.]}}
RESULTS = []


def check(condition, message):
    RESULTS.append((bool(condition), message))
    print(f"{'ok  ' if condition else 'FAIL'} {message}", flush=True)
    if not condition:
        raise SystemExit(f'SELFTEST FAILED: {message}')


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    return environment


def no_bytecode_in_repository():
    return not any(path.is_dir() for path in ROOT.rglob('__pycache__') if '.git' not in path.parts)


# Common checks (numpy only).

def common_checks():
    import numpy as np
    import bounds
    check(bounds.analyse_text_sha256() == bounds.ANALYSE_TEXT_SHA256 ==
          '227089ecd07fb5d618b2257f5449fe3650d4dbd500a369377987a7c21ac2044c',
          'analyse(): text SHA-256 equals the Appendix A value at import')
    source = Path(bounds.__file__).read_text(encoding='utf-8')
    with tempfile.TemporaryDirectory() as folder:
        altered = Path(folder)/'altered.py'
        altered.write_text(source.replace("band = p['index_boundary_atol']", "band = p['index_boundary_atol']*1.0", 1),
                           encoding='utf-8')
        try:
            bounds.verify_analyse(altered)
            refused = False
        except RuntimeError:
            refused = True
        check(refused, 'analyse(): an altered function text is refused')
        crlf = Path(folder)/'crlf.py'
        crlf.write_bytes(source.replace('\n', '\r\n').encode('utf-8'))
        check(bounds.verify_analyse(crlf) == bounds.ANALYSE_TEXT_SHA256, 'analyse(): CRLF line endings hash as LF')
    seed = int.from_bytes(hashlib.sha256('radaccord-revision-2026-12|E1|unit:x|7'.encode()).digest()[:8], 'little')
    check(bounds.draw_seed('unit:x', 7) == seed, 'draws: seed equals the Section 6.2 formula')
    first = bounds.random_draw('unit:x', 7, 1000, 500)
    again = bounds.random_draw('unit:x', 7, 1000, 500)
    other = bounds.random_draw('unit:x', 8, 1000, 500)
    check(all(np.array_equal(a, b) for a, b in zip(first, again)), 'draws: identical seed gives identical draws')
    check(not np.array_equal(first[0], other[0]), 'draws: a different k gives a different draw')
    check(0.4 < first[0].mean() < 0.6 and 0.4 < first[1].mean() < 0.6, 'draws: both values occur with p near 0.5')
    stream = np.random.default_rng(seed).random(1500) < .5
    check(np.array_equal(np.concatenate(first), stream), 'draws: membership bits first, then intensity bits, one stream')
    digest = hashlib.sha256(np.packbits(np.concatenate(first)).tobytes()).hexdigest()
    print(f'--  draw fingerprint (compare across environments): {digest[:16]}')
    lower = np.zeros((4, 4, 4), bool)
    lower[1:3, 1:3, 1:3] = True
    ambiguous = np.zeros_like(lower)
    ambiguous[0, 1:3, 1:3] = True
    mask = bounds.drawn_mask(lower, ambiguous, np.array([True, False, True, False]))
    check(mask.sum() == 10 and mask[0, 1, 1] and not mask[0, 1, 2] and np.all(mask[lower]),
          'draws: drawn mask = L with the ambiguous voxels set to their bits')
    base = np.full((4, 4, 4), 1024.5, dtype=np.float32)
    lo, hi = np.full(base.shape, 1024.0), np.full(base.shape, 1025.0)
    image = bounds.drawn_image(base, ambiguous, lo, hi, np.array([True, False, True, False]))
    check(image.dtype == np.float32 and image[0, 1, 1] == 1025. and image[0, 1, 2] == 1024. and image[1, 1, 1] == 1024.5,
          'draws: drawn image sets hi/lo only at the ambiguous voxels, storage type kept')
    try:
        bounds.drawn_image(base, ambiguous, lo+1e-9, hi, np.zeros(4, bool))
        exact = False
    except ValueError:
        exact = True
    check(exact, 'draws: a value not representable in the realised storage type is refused')
    generator = np.random.default_rng(3)
    for trial in range(5):
        mask = generator.random((9, 8, 7)) < .55
        check(np.array_equal(bounds.erode6(mask), brute_morphology(mask, 'erode')) and
              np.array_equal(bounds.dilate6(mask), brute_morphology(mask, 'dilate')),
              f'erosion and dilation equal the brute-force 6-connected reference ({trial+1}/5)')
    try:
        from scipy import ndimage
        structure = ndimage.generate_binary_structure(3, 1)
        mask = generator.random((10, 9, 8)) < .6
        check(np.array_equal(bounds.erode6(mask), ndimage.binary_erosion(mask, structure, border_value=0)) and
              np.array_equal(bounds.dilate6(mask), ndimage.binary_dilation(mask, structure)),
              'erosion and dilation equal scipy.ndimage with the 6-connected structure')
    except ImportError:
        print('--  scipy is not installed here; the scipy comparison runs in ENV_MIRP_B')
    inner = np.zeros((5, 5, 5), bool)
    inner[2, 2, 2] = True
    middle = bounds.dilate6(inner)
    outer = bounds.dilate6(middle)
    check(bounds.contained(inner, middle, outer) and not bounds.contained(middle, inner, outer)
          and not bounds.contained(inner, outer, middle), 'containment: L subset M subset U detected both ways')
    check(bounds.bbox(inner) == [[2, 2, 2], [2, 2, 2]] and bounds.bbox(np.zeros((2, 2, 2), bool)) is None,
          'bounding boxes are inclusive XYZ index ranges')
    split = bounds.float32_midpoint_split(np.array([1024. + 2.0**-14, 1024. + 2.0**-13, 1024.0001]))
    check(split.tolist() == [True, False, False], 'float32 midpoint split: exact midpoints (M3a) identified')
    plan = json.loads((ROOT/run_e1.FROZEN_INPUTS['coverage_plan']).read_text(encoding='utf-8'))
    frozen = {workflow['id']: workflow['configs'] for workflow in plan['workflows']}
    check(all(frozen[workflow][engine] == config for workflow, engine, config in FROZEN_CONFIGS),
          'self-test configurations equal the frozen workflow configurations (linear and cubic, MR and CT, both engines)')


def brute_morphology(mask, operation):
    import numpy as np
    out = np.zeros_like(mask)
    shape = mask.shape
    for x in range(shape[0]):
        for y in range(shape[1]):
            for z in range(shape[2]):
                values = [mask[x, y, z]]
                for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                    a, b, c = x+dx, y+dy, z+dz
                    inside = 0 <= a < shape[0] and 0 <= b < shape[1] and 0 <= c < shape[2]
                    values.append(bool(mask[a, b, c]) if inside else False)
                out[x, y, z] = all(values) if operation == 'erode' else any(values)
    return out


# PyRadiomics part.

def pyradiomics_record(spec, config, workflow, collection, slot):
    from radiomics.featureextractor import RadiomicsFeatureExtractor
    from radaccord.evidence import feature_digest
    from radaccord.pyradiomics import audit_pyradiomics
    import e1_worker
    pair = e1_worker.synthetic_pair(spec)
    direct = RadiomicsFeatureExtractor(deepcopy(config)).execute(*(type(i)(i) for i in pair), label=1)
    direct = {key: value for key, value in direct.items() if not key.startswith('diagnostics_')}
    audit = audit_pyradiomics(*(type(i)(i) for i in pair), config=deepcopy(config), label=1)
    input_id = f"synthetic_{spec['seed']}"
    return {'report': audit['report'], 'input_id': input_id, 'workflow': workflow, 'collection': collection,
            'modality': 'mr', 'slot': slot, 'baseline_values': feature_digest(direct),
            'observed_values': feature_digest(audit['features'])}, pair, direct


def pyradiomics_part():
    import numpy as np
    import bounds
    import e1_worker
    from radaccord import numerics, operators
    from radaccord.evidence import feature_digest, frame_from_sitk, frame_record
    common_checks()
    linear_case = None
    for name, spec, config, workflow, collection in (
            ('linear 1.5 mm', TIED, LINEAR_MR, 'linear_1p5_mr', 'Synthetic_Heart'),
            ('cubic 2 mm', TIED, CUBIC_MR, 'cubic_2_mr', 'Synthetic_Heart'),
            ('CT cubic 2 mm', LUNG_CUBIC_TIED, CUBIC_CT, 'cubic_2_ct', 'Synthetic_Lung')):
        record, pair, direct = pyradiomics_record(spec, config, workflow, collection, 0)
        report = record['report']
        points = {entry['checkpoint']: entry for entry in report['checkpoints']}
        check(report['status'] == 'unavailable' and points['loaded_input']['ambiguous_roi_voxels'] > 0,
              f'{name}: synthetic crop has nearest-neighbour mask ties (frozen-style audit unavailable)')
        check(record['baseline_values'] == report['feature_values'], f'{name}: direct and audited digests equal')
        source = bounds.pyradiomics_source(*pair)
        check(all(bounds.frame_matches(frame_record(source), report['source']).values()),
              f'{name}: retained source frame hashes equal report.source')
        check(bounds.canonical_equal(bounds.pyradiomics_declaration(source, config), report['declarations']['loaded_input']),
              f'{name}: re-derived declaration equals the stored loaded_input declaration')
        p, A, F, meta = bounds.analyse(operators, numerics, source, deepcopy(report['declarations']['loaded_input']))
        arrays = bounds.admissible_arrays(A, F)
        check(int(A['amb_roi'].sum()) == points['loaded_input']['ambiguous_roi_voxels'] and
              int(A['amb_int'].sum()) == points['loaded_input']['ambiguous_intensity_voxels'],
              f'{name}: recomputed ambiguity counts equal the recorded counts')
        summary = bounds.summarise(arrays, {'loaded_input': {key: points['loaded_input'][key] for key in
                                                             ('ambiguous_roi_voxels', 'ambiguous_intensity_voxels')}})
        stored = report['declarations']['feature_input:original']
        spec_declared = report['declarations']['loaded_input']
        coverage = {box: bounds.crop_coverage(operators, source, spec_declared, summary['bbox'][box],
                                              stored if box == 'nominal' else None) for box in ('L', 'nominal', 'U')}
        reference = {box: reference_crop_coverage(operators, source, spec_declared, summary['bbox'][box],
                                                  stored if box == 'nominal' else None) for box in ('L', 'nominal', 'U')}
        check(coverage == reference and all(value['status'] for value in coverage.values()),
              f'{name}: would-be L, nominal and U crop coverage equals the [03] reference formula '
              f"({ {box: value['source_roi_definitely_outside_candidate_fov'] for box, value in coverage.items()} })")
        if workflow == 'cubic_2_ct':
            check(summary['crop_dependent'] and summary['bbox']['L'] != summary['bbox']['U'] and
                  summary['ambiguous_intensity']['inside_bbox_U'] > 0 and
                  summary['ambiguous_intensity']['on_support_face_or_nn_tie'] ==
                  summary['counts']['ambiguous_intensity_voxels'],
                  f"{name}: crop-dependent slot (bbox(L) != bbox(U)) with "
                  f"{summary['ambiguous_intensity']['inside_bbox_U']} intensity-ambiguous support-face voxels inside bbox(U)")
        settings = bounds.pyradiomics_settings(config)
        image, mask = e1_worker.pyradiomics_resampled(pair, config, settings)
        observed = frame_from_sitk(image, mask, 1)
        check(all(bounds.frame_matches(frame_record(observed), points['loaded_input']['observed']).values()),
              f'{name}: getMask + resampleImage frame hashes equal loaded_input.observed')
        realised = observed.mask == 1
        check(bounds.contained(arrays['L'], realised, arrays['U']) and arrays['L'].sum() < realised.sum() < arrays['U'].sum(),
              f'{name}: L subset M_obs subset U (strict sizes {int(arrays["L"].sum())} < {int(realised.sum())} < '
              f'{int(arrays["U"].sum())})')
        membership, intensity, _ = bounds.random_draws('selftest', int(A['amb_roi'].sum()), int(A['amb_int'].sum()))
        arrays.update(draws_membership=membership, draws_intensity=intensity)
        unit = {'config': config, 'frozen': {'observed': points['loaded_input']['observed']}}
        outputs = {}
        alternatives = ('obs', 'L', 'U', 'I_lo', 'I_hi', 'R01', 'erosion')
        for route in ('primary', 'fallback'):
            for alternative in alternatives:
                state = {}
                features = e1_worker.extract_pyradiomics(None, {'alternative': f'{alternative}@{route}'}, unit, arrays,
                                                         route, pair, state)
                outputs[(route, alternative)] = feature_digest(features)
                if alternative == 'obs':
                    check(feature_digest(features) == record['baseline_values'] and all(state['frame_gate'].values())
                          and state['containment_holds'],
                          f'{name}: {route} route identity extraction equals the frozen-style full extraction')
                if alternative == 'L':
                    check(state['alternative']['roi_voxels'] == int(arrays['L'].sum()), f'{name}: {route} route L input')
                if alternative in ('I_lo', 'I_hi'):
                    check(0 < state['alternative']['changed_intensity_voxels'] <= int(A['amb_int'].sum()) and
                          state['alternative']['changed_roi_voxels'] == 0,
                          f'{name}: {route} route {alternative} changes only ambiguous intensities')
        check(all(outputs[('primary', a)] == outputs[('fallback', a)] for a in alternatives),
              f'{name}: primary and fallback routes give identical outputs for every alternative')
        check(len({outputs[('primary', a)]['sha256'] for a in ('obs', 'L', 'U', 'erosion')}) == 4,
              f'{name}: L, U and erosion change the native output')
        if linear_case is None:
            linear_case = (pair, arrays, unit, realised)
    # A containment failure seen by a real extraction (L not inside the realised mask) is recorded, not hidden.
    pair, arrays, unit, realised = linear_case
    outside = tuple(np.argwhere(arrays['U'] & ~realised)[0])
    broken = dict(arrays, L=arrays['L'].copy())
    broken['L'][outside] = True
    state = {}
    e1_worker.extract_pyradiomics(None, {'alternative': 'obs@primary'}, unit, broken, 'primary', pair, state)
    check(state['containment_holds'] is False and all(state['frame_gate'].values()),
          'containment: an L that is not inside the realised mask makes the extraction record containment_holds false')
    validity_checks('pyradiomics')
    record, pair, _ = pyradiomics_record(UNTIED, LINEAR_CT, 'linear_1p5_ct', 'Synthetic_Lung', 1)
    check(record['report']['status'] == 'satisfied', 'tie-free synthetic crop: frozen-style audit satisfied')
    source = bounds.pyradiomics_source(*pair)
    p, A, F, meta = bounds.analyse(operators, numerics, source, deepcopy(record['report']['declarations']['loaded_input']))
    arrays = bounds.admissible_arrays(A, F)
    check(np.array_equal(arrays['L'], arrays['U']) and not A['amb_int'].any(),
          'negative-control logic: satisfied slot gives L = U and no ambiguous intensity')
    identity = run_e1.current_code_identity()
    check(e1_worker.code_gate({'code': identity})['passed'] and
          e1_worker.code_gate({'code': identity})['before_import'] == e1_worker.code_gate({'code': identity})['at_gate'],
          'worker code gate: the imported E1 code equals the SHA-256 bound in the plan (before import and at the gate)')
    altered = deepcopy(identity)
    altered['worker_code_sha256']['revision_harness.py'] = '0'*64
    gate = e1_worker.code_gate({'code': altered})
    check(not gate['passed'] and gate['differs'] == ['revision_harness.py'],
          'worker code gate: a file that differs from the plan is refused and named')
    altered = deepcopy(identity)
    altered['inventory_probe_sha256'] = '0'*64
    check(not e1_worker.code_gate({'code': altered})['passed'] and not e1_worker.code_gate({})['passed'],
          'worker code gate: a different inventory probe or a plan without code identity is refused')
    worker_reason_checks(identity)
    check(no_bytecode_in_repository(), 'no __pycache__ in the repository')


def worker_reason_checks(identity):
    """e1_worker.main: a code difference found at the second code check (inside the worker gates) is reported as
    worker_code_differs:<files>, so that the launcher stops; any other gate failure stays worker_gate_failed."""
    import e1_worker
    unit = {'unit_key': 'pyradiomics:synthetic_reason:linear_1p5_ct', 'slot_id': 'pyradiomics:synthetic_reason:linear_1p5_ct',
            'arm': 'native', 'role': 'negative_control', 'engine': 'pyradiomics', 'environment': 'ENV_PYR',
            'input': {'kind': 'synthetic'}}
    plan = run_e1.assemble_plan([unit], {}, kind='selftest', code=identity)
    reasons = {}
    original_gates, original_argv = e1_worker.worker_gates, sys.argv
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        plan_path, context_path, roots_path = folder/'plan.json', folder/'context.json', folder/'roots.json'
        run_e1.write_json(plan_path, plan)
        roots_path.write_text('{}\n', encoding='utf-8')
        item = plan['items'][0]['item']
        context_path.write_text(json.dumps({'item': item, 'route': None, 'roots': str(roots_path), 'directories': {},
                                            'dependencies': {}}), encoding='utf-8')
        try:
            for name, gates in (('code', {'passed': False, 'code': {'passed': False, 'differs': ['bounds.py']}}),
                                ('other', {'passed': False, 'code': {'passed': True, 'differs': []}})):
                e1_worker.worker_gates = lambda plan, item, roots_path, gates=gates: gates
                result_path = folder/f'{name}.json'
                sys.argv = ['e1_worker.py', '--plan', str(plan_path), '--plan-sha256', run_e1.sha256_file(plan_path),
                            '--item', item, '--context', str(context_path), '--result', str(result_path)]
                e1_worker.main()
                reasons[name] = json.loads(result_path.read_text(encoding='utf-8')).get('reason_code')
        finally:
            e1_worker.worker_gates, sys.argv = original_gates, original_argv
    check(reasons == {'code': 'worker_code_differs:bounds.py', 'other': 'worker_gate_failed'},
          'worker: a code difference found at the gate check is reported as worker_code_differs (the launcher stops); '
          'another gate failure stays worker_gate_failed')


def reference_crop_coverage(op, source, spec, box, stored=None):
    """The [03] reference formula of the would-be feature-input crop (source-only recomputation, run_pyradiomics_
    recompute.py, which reproduced 72/72 frozen pairs): shift the index map to the box, shape = box size, and
    operators._coverage; returned under the field names of bounds.crop_coverage."""
    import numpy as np
    if box is None:
        return None
    lower, upper = np.asarray(box[0]), np.asarray(box[1])
    crop = deepcopy(spec)
    shift = np.eye(4)
    shift[:3, 3] = lower
    crop['index_map'] = (np.asarray(spec['index_map']) @ shift).tolist()
    crop['candidate_shape'] = (upper-lower+1).tolist()
    coverage = op._coverage(source, op._parse(source, crop))
    out = {'bbox': box, 'shape': crop['candidate_shape'], 'status': coverage['status'],
           'source_roi_voxels': coverage['source_roi_voxels'],
           'source_roi_outside_candidate_fov': coverage['source_roi_outside_candidate_fov'],
           'source_roi_definitely_outside_candidate_fov': coverage['source_roi_definitely_outside_candidate_fov'],
           'source_roi_centres_near_fov_boundary': coverage['source_roi_centres_near_fov_boundary']}
    if stored is not None:
        out['matches_stored_feature_declaration'] = bool(
            np.allclose(crop['index_map'], stored['index_map'], rtol=0, atol=0)
            and list(crop['candidate_shape']) == list(stored['candidate_shape']))
    return out


def validity_case(folder, masks):
    """A regeneration record for e1_worker.run_validity: a small float64 candidate image and uint8 masks, written and
    re-read exactly as the regeneration item writes them (synthetic arrays only)."""
    import numpy as np
    import SimpleITK as sitk
    import challenge_bounds
    from radaccord.evidence import array_digest
    folder = Path(folder)
    data = np.round(40.+20.*np.random.default_rng(7).normal(size=(20, 18, 10)))
    image = sitk.GetImageFromArray(np.ascontiguousarray(data.astype(np.float64).transpose(2, 1, 0)))
    image.SetSpacing([0.8, 0.8, 2.0])
    files = {'candidate_image': challenge_bounds.write_checked(sitk, image, folder/'candidate_image.nii.gz', array_digest)}
    for name, mask in masks.items():
        files[f'mask_{name}'] = challenge_bounds.write_checked(sitk, challenge_bounds.mask_image(sitk, mask, image),
                                                               folder/f'mask_{name}.nii.gz', array_digest)
    plan = {'items': [{'item': 'synthetic#R', 'stage': 'R'}]}
    context = {'dependencies': {'synthetic#R': {'final_state': 'completed', 'record': {
        'private': {'folder': str(folder)}, 'result': {'files': files}}}}}
    return plan, context


def validity_checks(engine):
    """Section 6.1 item 3 (an engine's native ROI validity check) on L and U: an invalid L fails the control."""
    import numpy as np
    import e1_worker
    coverage_plan = json.loads((ROOT/run_e1.FROZEN_INPUTS['coverage_plan']).read_text(encoding='utf-8'))
    identity = next(w for w in coverage_plan['workflows'] if w['id'] == 'identity_ct')['configs']
    unit = {'volume_id': 'synthetic_validity', 'configs': {name: identity[name] for name in run_e1.ENGINES}}
    good = np.zeros((20, 18, 10), bool)
    good[6:13, 5:12, 3:7] = True
    bad = np.zeros_like(good)
    if engine == 'pyradiomics':
        bad[9, 8, 5] = True  # a single voxel: checkMask refuses it
    with tempfile.TemporaryDirectory() as folder:
        plan, context = validity_case(folder, {'L': bad, 'U': good})
        outcome, _ = e1_worker.run_validity(plan, {'engine': engine}, unit, context, None, None)
    check(outcome['L']['valid'] is False and outcome['U']['valid'] is True and outcome['valid'] is False and
          all(outcome[name]['inputs']['arrays_equal_regenerated'].values() for name in ('L', 'U')),
          f"validity ({engine}): an invalid L ({'single voxel' if engine == 'pyradiomics' else 'empty mask'}; "
          f"{outcome['L'].get('exception_type', 'refused')}) fails the control; a valid U passes")


# MIRP part.

def mirp_record(spec, config, workflow, collection, slot, modality='mr'):
    import numpy as np
    from mirp import extract_features_and_images
    from radaccord.evidence import feature_digest
    from radaccord.mirp import audit_mirp
    from run_native_study import mirp_objects
    import e1_worker
    pair = e1_worker.synthetic_pair(spec)
    input_id = f"synthetic_{spec['seed']}"
    image, mask = mirp_objects(pair, modality, input_id)
    direct = extract_features_and_images(image=deepcopy(image), mask=deepcopy(mask), **deepcopy(config),
                                         export_features=True, export_images=True, write_features=False,
                                         write_images=False, image_export_format='native')[0][0]
    audit = audit_mirp(deepcopy(image), deepcopy(mask), config=deepcopy(config))

    def digest(table):
        numeric = table.select_dtypes(include=np.number)
        return feature_digest({str(column): numeric[column].iloc[0] for column in numeric})
    return {'report': audit['report'], 'input_id': input_id, 'workflow': workflow, 'collection': collection,
            'modality': modality, 'slot': slot, 'baseline_values': digest(direct),
            'observed_values': digest(audit['features'])}, pair, direct


def mirp_part():
    import numpy as np
    import pandas as pd
    import bounds
    import e1_worker
    from radaccord import numerics, operators
    from radaccord.evidence import feature_digest, frame_record
    from radaccord.mirp import _tables_record
    common_checks()
    for label, config, workflow, expected_label in (('MIRP', MIRP_LINEAR, 'linear_1p5_mr', None),
                                                    ('MIRP cubic', MIRP_CUBIC, 'cubic_2_mr', 'M3b')):
        record, pair, direct = mirp_record(MIRP_TIED, config, workflow, 'Synthetic_Heart', 0)
        report = record['report']
        point = report['checkpoints'][0]
        check(report['status'] == 'indeterminate' and point['ambiguous_intensity_voxels'] > 0 and
              point['ambiguous_roi_voxels'] == 0,
              f'{label}: synthetic MR crop has float32 storage ties (audit indeterminate)')
        source, settings, retained = bounds.mirp_source(pair, 'mr', record['input_id'], config)
        check(all(bounds.frame_matches(frame_record(source), report['source']).values()),
              f'{label}: retained source (audit_mirp import path on mirp_objects) equals report.source')
        check(bounds.canonical_equal(bounds.mirp_declaration(source, settings, retained),
                                     report['declarations']['original_feature_input']),
              f'{label}: re-derived declaration equals the stored original_feature_input declaration')
        p, A, F, meta = bounds.analyse(operators, numerics, source,
                                       deepcopy(report['declarations']['original_feature_input']))
        arrays = bounds.admissible_arrays(A, F)
        check(int(A['amb_int'].sum()) == point['ambiguous_intensity_voxels'] and int(A['amb_roi'].sum()) == 0,
              f'{label}: recomputed ambiguity counts equal the recorded counts')
        summary = bounds.summarise(arrays, {'x': {'ambiguous_roi_voxels': 0,
                                                  'ambiguous_intensity_voxels': point['ambiguous_intensity_voxels']}})
        detail = summary['ambiguous_intensity']
        amb = arrays['amb_int']
        one_unit = np.spacing(arrays['lo'][amb].astype(np.float32)).astype(float)
        label_found = 'M3a+M3b' if detail['exact_float32_midpoint_M3a'] and detail['straddle_M3b'] else \
            'M3a' if detail['exact_float32_midpoint_M3a'] else 'M3b'
        check(detail['exact_float32_midpoint_M3a']+detail['straddle_M3b'] == point['ambiguous_intensity_voxels']
              and np.array_equal((arrays['hi']-arrays['lo'])[amb], one_unit)
              and (expected_label is None or label_found == expected_label),
              f'{label}: ambiguous voxels split into M3a and M3b ({label_found}); every width is one float32 unit')
        membership, intensity, _ = bounds.random_draws('selftest', 0, int(A['amb_int'].sum()))
        arrays.update(draws_membership=membership, draws_intensity=intensity)
        unit = {'modality': 'mr', 'input_id': record['input_id'], 'config': config,
                'frozen': {'observed': point['observed']}}
        outputs, changed = {}, {}
        for alternative in ('obs', 'I_lo', 'I_hi', 'I_nom', 'R01', 'erosion', 'dilation'):
            state = {}
            table = e1_worker.extract_mirp(None, {'alternative': alternative}, unit, arrays, pair, state)
            numeric = table.select_dtypes(include=np.number)
            outputs[alternative] = (feature_digest({str(c): numeric[c].iloc[0] for c in numeric}),
                                    _tables_record([table])[0]['sha256'], table)
            changed[alternative] = state['alternative']['changed_intensity_voxels']
            check(state['dispatch_calls'] == 1 and all(state['frame_gate'].values()) and state['containment_holds']
                  and all(state['feature_roi_agreement'].values()),
                  f'{label} hook ({alternative}): one dispatch, dispatched input equals the recorded checkpoint input')
            if alternative == 'obs':
                pd.testing.assert_frame_equal(table, direct, check_exact=True)
                check(outputs['obs'][0] == record['baseline_values'] and
                      outputs['obs'][1] == report['feature_tables'][0]['sha256'],
                      f'{label} hook: identity substitution reproduces the unhooked table SHA-256 and values digest')
                check(not state['mask_substituted'] and state['alternative']['changed_intensity_voxels'] == 0,
                      f'{label} hook: identity substitution changes no voxel')
            if alternative in ('I_lo', 'I_hi', 'I_nom', 'R01'):
                check(state['alternative']['changed_intensity_voxels_outside_amb_int'] == 0 and
                      state['alternative']['changed_intensity_voxels'] <= point['ambiguous_intensity_voxels'] and
                      not state['mask_substituted'],
                      f'{label} hook ({alternative}): no voxel outside amb_int changes (Section 6.3; '
                      f"{state['alternative']['changed_intensity_voxels']} amb_int voxels changed)")
            if alternative == 'erosion':
                check(state['mask_substituted'] and state['alternative']['changed_roi_voxels'] > 0,
                      f'{label} hook (erosion): mask substituted in roi, roi_intensity and roi_morphology')
        # Each ambiguous voxel's realised value is one of its two admissible stored values, so I_lo and I_hi together
        # change every ambiguous voxel exactly once (linear: both change some voxel).
        check(changed['I_lo']+changed['I_hi'] == point['ambiguous_intensity_voxels'] and
              (workflow != 'linear_1p5_mr' or (changed['I_lo'] > 0 and changed['I_hi'] > 0)),
              f"{label} hook: I_lo and I_hi change {changed['I_lo']} and {changed['I_hi']} of the "
              f"{point['ambiguous_intensity_voxels']} ambiguous voxels (each realised value is one admissible endpoint)")
        check(outputs['erosion'][1] != outputs['obs'][1] and
              (workflow != 'linear_1p5_mr' or outputs['I_lo'][1] != outputs['obs'][1]),
              f'{label} hook: a substituted mask (and, linear, a changed voxel) changes the native output')
    record, pair, _ = mirp_record(MIRP_UNTIED, MIRP_LINEAR, 'linear_1p5_mr', 'Synthetic_Heart', 1)
    check(record['report']['status'] == 'satisfied', 'MIRP: intensities below 1024 give a satisfied audit')
    for label, config, workflow in (('MIRP CT', MIRP_LINEAR, 'linear_1p5_ct'), ('MIRP CT cubic', MIRP_CUBIC, 'cubic_2_ct')):
        record, pair, direct = mirp_record(MIRP_CT, config, workflow, 'Synthetic_Lung', 2, 'ct')
        report = record['report']
        declaration = report['declarations']['original_feature_input']
        check(report['status'] == 'satisfied' and declaration['antialias_quantisation'] == 'nearest_even' and
              declaration['intensity_atol'] == 0., f'{label}: satisfied audit with antialias quantisation and atol 0')
        source, settings, retained = bounds.mirp_source(pair, 'ct', record['input_id'], config)
        check(all(bounds.frame_matches(frame_record(source), report['source']).values()) and
              bounds.canonical_equal(bounds.mirp_declaration(source, settings, retained), declaration),
              f'{label}: retained (CT-promoted) source and re-derived declaration equal the record')
        p, A, F, meta = bounds.analyse(operators, numerics, source, deepcopy(declaration))
        arrays = bounds.admissible_arrays(A, F)
        check(np.array_equal(arrays['L'], arrays['U']) and not A['amb_int'].any(),
              f'{label} negative-control logic: L = U and no ambiguous intensity')
        arrays.update(draws_membership=np.zeros((20, 0), bool), draws_intensity=np.zeros((20, 0), bool))
        state = {}
        unit = {'modality': 'ct', 'input_id': record['input_id'], 'config': config,
                'frozen': {'observed': report['checkpoints'][0]['observed']}}
        table = e1_worker.extract_mirp(None, {'alternative': 'L'}, unit, arrays, pair, state)
        pd.testing.assert_frame_equal(table, direct, check_exact=True)
        check(state['L_equals_realised'] and not state['mask_substituted'] and all(state['frame_gate'].values()),
              f'{label} hook: extraction on M = L (equal to the realised mask) reproduces the unhooked table exactly')
    validity_checks('mirp')
    check(no_bytecode_in_repository(), 'no __pycache__ in the repository')


# Oracle part.

def anatomical_frozen(rss, sc, source, grid):
    import challenge_bounds
    regenerated = challenge_bounds.regenerate(rss, source, grid)
    arrays, counts, witness = challenge_bounds.witness_arrays(sc, regenerated['working'], regenerated['candidate'],
                                                              regenerated['spec'])
    frozen = {'declaration': regenerated['spec'], 'candidate_shape': list(regenerated['candidate'].data.shape),
              'source_shape': list(regenerated['working'].data.shape),
              'sampling': {'status': witness['status'], 'candidate_roi_voxels': counts['candidate_roi_voxels'],
                           **{key: counts[key] for key in ('ambiguous_roi_voxels', 'ambiguous_intensity_voxels',
                                                           'nominal_mismatched_roi_voxels',
                                                           'nominal_mismatched_intensity_voxels',
                                                           'violating_roi_voxels', 'violating_intensity_voxels')}},
              'voxel_statistics_candidate': regenerated['moments']}
    return regenerated, arrays, counts, witness, frozen


def oracle_part(scratch):
    import numpy as np
    import challenge_bounds
    import e1_worker
    from radaccord.evidence import array_digest
    common_checks()
    rss, sc = challenge_bounds.frozen_modules()
    check(Path(rss.__file__).resolve() == ROOT/'scripts'/'run_sampling_study.py' and
          Path(sc.__file__).resolve() == ROOT/'software'/'sampling_contracts.py',
          'frozen producer and witness imported from this repository')
    source = e1_worker.synthetic_volume(VOLUMES['synthetic_v5'], rss.Frame)
    statuses = {}
    for grid in run_e1.GRIDS:
        regenerated, arrays, counts, witness, frozen = anatomical_frozen(rss, sc, source, grid)
        statuses[grid] = witness['status']
        check(all(witness['counts_agree_with_arrays'].values()), f'{grid}: witness arrays reproduce the frozen witness counts')
        check(challenge_bounds.regeneration_gate(regenerated, frozen)['passed'] and
              challenge_bounds.witness_gate(counts, witness, arrays, frozen)['passed'],
              f'{grid}: regeneration and witness gates pass on a self-consistent record')
        tampered = deepcopy(frozen)
        tampered['voxel_statistics_candidate']['mean'] *= 1+2e-9
        check(not challenge_bounds.regeneration_gate(regenerated, tampered)['passed'],
              f'{grid}: a mean differing by 2e-9 relative fails the regeneration gate')
        if grid == 'isotropic_1mm':
            gate_failure_checks(challenge_bounds, regenerated, arrays, counts, witness, frozen)
        if counts['ambiguous_roi_voxels']:
            check(arrays['L'].sum() < arrays['realised_roi'].sum() < arrays['U'].sum(),
                  f'{grid}: L subset realised subset U with ties along z')
        with tempfile.TemporaryDirectory(dir=scratch) as folder:
            written = challenge_bounds.write_checked(rss.sitk, regenerated['pair'][0], Path(folder)/'image.nii.gz',
                                                     array_digest)
            mask = challenge_bounds.write_checked(rss.sitk, challenge_bounds.mask_image(rss.sitk, arrays['U'],
                                                                                       regenerated['pair'][1]),
                                                  Path(folder)/'mask.nii.gz', array_digest)
            check(written['reread_array_equal'] and mask['reread_array_equal'] and written['pixel_type'] == '64-bit float'
                  and mask['pixel_type'] == '8-bit unsigned integer',
                  f'{grid}: NIfTI image float64 and mask uint8 re-read bit for bit')
    check(statuses == {'isotropic_0p8mm': 'satisfied', 'isotropic_1mm': 'indeterminate_boundary',
                       'isotropic_2mm': 'indeterminate_boundary'},
          '4 mm slices: ties at 1 and 2 mm, none at 0.8 mm (ratios 1/4, 1/2, 1/5)')
    check(no_bytecode_in_repository(), 'no __pycache__ in the repository')


def gate_failure_checks(challenge_bounds, regenerated, arrays, counts, witness, frozen):
    """Every criterion of the regeneration and witness gates (Section 6.1, with the stricter criteria) fails the gate on
    its own: each tampered record changes one criterion, which alone becomes false."""
    import numpy as np

    def only(gate, group, criterion):
        failed = [(name, key) for name in ('protocol_criteria', 'identity_criteria', 'strict_criteria')
                  for key, value in (gate.get(name) or {}).items() if not value]
        return not gate['passed'] and failed == [(group, criterion)]

    def regeneration(change):
        record = deepcopy(frozen)
        change(record)
        return challenge_bounds.regeneration_gate(regenerated, record)

    def witness_with(change=None, counts_change=None, arrays_change=None):
        record, values, fields = deepcopy(frozen), dict(counts), dict(arrays)
        for function, target in ((change, record), (counts_change, values), (arrays_change, fields)):
            if function:
                function(target)
        return challenge_bounds.witness_gate(values, witness, fields, record)

    def add(path, amount):
        def change(record):
            target = record
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = target[path[-1]]+amount if not isinstance(amount, str) else amount
        return change

    def realise_outside_u(fields):
        fields['realised_roi'] = fields['realised_roi'].copy()
        fields['realised_roi'][tuple(np.argwhere(~fields['U'])[0])] = True
    cases = (
        (regeneration(add(('sampling', 'candidate_roi_voxels'), 1)), 'protocol_criteria', 'candidate_roi_voxels_exact',
         'recorded candidate_roi_voxels'),
        (regeneration(lambda r: r['voxel_statistics_candidate'].update(
            population_variance=r['voxel_statistics_candidate']['population_variance']*(1+2e-9))),
         'protocol_criteria', 'population_variance_within_1e-9_relative', 'candidate population variance'),
        (regeneration(lambda r: r['declaration'].update(intensity_atol=r['declaration']['intensity_atol']+1e-6)),
         'identity_criteria', 'declaration_equal_recorded', 'declaration'),
        (regeneration(lambda r: r.update(source_shape=[n+1 for n in r['source_shape']])), 'identity_criteria',
         'working_crop_shape_equal_recorded', 'working-crop shape'),
        (regeneration(lambda r: r.update(candidate_shape=[n+1 for n in r['candidate_shape']])), 'identity_criteria',
         'candidate_shape_equal_recorded', 'candidate shape'),
        (witness_with(add(('sampling', 'ambiguous_roi_voxels'), 1)), 'protocol_criteria', 'ambiguous_roi_voxels_exact',
         'recorded ambiguous_roi_voxels'),
        (witness_with(counts_change=lambda c: c.update(nominal_mismatched_roi_voxels=1)), 'protocol_criteria',
         'nominal_mismatched_roi_voxels_zero', 'a nominal ROI mismatch'),
        (witness_with(counts_change=lambda c: c.update(nominal_mismatched_intensity_voxels=1)), 'protocol_criteria',
         'nominal_mismatched_intensity_voxels_zero', 'a nominal intensity mismatch'),
        (witness_with(add(('sampling', 'ambiguous_intensity_voxels'), 1)), 'strict_criteria',
         'ambiguous_intensity_voxels_exact', 'recorded ambiguous_intensity_voxels'),
        (witness_with(add(('sampling', 'status'), 'satisfied')), 'strict_criteria',
         'frozen_witness_status_equal_recorded', 'recorded status'),
        (witness_with(add(('sampling', 'nominal_mismatched_roi_voxels'), 1)), 'strict_criteria',
         'recorded_nominal_mismatches_zero', 'a recorded nominal mismatch'),
        (witness_with(counts_change=lambda c: c.update(violating_roi_voxels=1)), 'strict_criteria', 'violations_zero',
         'a violating voxel'),
        (witness_with(arrays_change=realise_outside_u), 'strict_criteria', 'L_subset_realised_subset_U',
         'a realised voxel outside U'))
    for gate, group, criterion, what in cases:
        check(only(gate, group, criterion), f'gates: {what} alone fails the gate ({group}: {criterion})')


# Synthetic units for the launcher part (each built in its own environment).

def make_units(kind, output):
    sys.path.insert(0, str(ROOT))
    if kind == 'pyradiomics':
        units = []
        for spec, config, workflow, collection, role in ((TIED, LINEAR_MR, 'linear_1p5_mr', 'Synthetic_Heart', 'primary'),
                                                         (UNTIED, LINEAR_CT, 'linear_1p5_ct', 'Synthetic_Lung',
                                                          'negative_control'),
                                                         (LUNG_CUBIC_TIED, CUBIC_CT, 'cubic_2_ct', 'Synthetic_Lung',
                                                          'primary')):
            record, _, _ = pyradiomics_record(spec, config, workflow, collection, len(units))
            units.append(native_from_record('pyradiomics', record, spec, config, role))
        for what in ('route', 'bounds', 'source', 'declaration'):
            units.append(tampered(units[0], what))
    elif kind == 'mirp':
        units = []
        for spec, role, workflow, collection, modality, config in (
                (MIRP_TIED, 'primary', 'linear_1p5_mr', 'Synthetic_Heart', 'mr', MIRP_LINEAR),
                (MIRP_UNTIED, 'negative_control', 'linear_1p5_mr', 'Synthetic_Heart', 'mr', MIRP_LINEAR),
                (MIRP_CT, 'negative_control', 'linear_1p5_ct', 'Synthetic_Lung', 'ct', MIRP_LINEAR),
                (MIRP_TIED, 'primary', 'cubic_2_mr', 'Synthetic_Heart', 'mr', MIRP_CUBIC),
                (MIRP_CT, 'negative_control', 'cubic_2_ct', 'Synthetic_Lung', 'ct', MIRP_CUBIC)):
            record, _, _ = mirp_record(spec, config, workflow, collection, len(units), modality)
            units.append(native_from_record('mirp', record, spec, config, role))
    else:
        import challenge_bounds
        import e1_worker
        rss, sc = challenge_bounds.frozen_modules()
        plan = json.loads((ROOT/run_e1.FROZEN_INPUTS['coverage_plan']).read_text(encoding='utf-8'))
        identity = next(w for w in plan['workflows'] if w['id'] == 'identity_ct')['configs']
        units = []
        for volume_id, grid, role, expectation in (('synthetic_v5', 'isotropic_1mm', 'control', None),
                                                   ('synthetic_v5', 'isotropic_0p8mm', 'spread', None),
                                                   ('synthetic_v6', 'isotropic_1mm', 'spread', None),
                                                   ('synthetic_v6', 'isotropic_2mm', 'spread', 'regeneration_gate_fails'),
                                                   ('synthetic_v5', 'isotropic_2mm', 'spread', 'witness_gate_fails')):
            source = e1_worker.synthetic_volume(VOLUMES[volume_id], rss.Frame)
            _, _, _, _, frozen = anatomical_frozen(rss, sc, source, grid)
            key = f'anatomical:Synthetic_Spleen:{volume_id}:{grid}'
            units.append({'unit_key': key, 'slot_id': key, 'arm': 'anatomical', 'role': role, 'engine': None,
                          'environment': run_e1.ORACLE, 'volume_id': volume_id, 'collection': 'Synthetic_Spleen',
                          'workflow': grid, 'grid': grid, 'grid_mm': run_e1.GRIDS[grid], 'modality': 'ct',
                          'input': VOLUMES[volume_id], 'configs': {engine: identity[engine] for engine in run_e1.ENGINES},
                          'frozen': frozen})
            if expectation == 'regeneration_gate_fails':
                units[-1]['frozen']['voxel_statistics_candidate']['mean'] *= 1+1e-6
            elif expectation == 'witness_gate_fails':
                units[-1]['frozen']['sampling']['ambiguous_roi_voxels'] += 1
            if expectation:
                units[-1]['selftest_expectation'] = expectation
    Path(output).write_text(json.dumps(units, sort_keys=True, allow_nan=False)+'\n', encoding='utf-8')


def native_from_record(engine, record, spec, config, role):
    group = f"synthetic {engine} {record['workflow']}"
    unit = run_e1.native_unit(engine, record, {record['workflow']: {engine: config}},
                              {record['input_id']: {'image_sha256': '0'*64, 'mask_sha256': '0'*64}}, role,
                              group if role == 'primary' else None, None)
    unit['input'] = dict(spec)
    return unit


def tampered(unit, what):
    """A copy of a unit whose frozen record is changed so that one gate must fail: 'route' (observed frame hash: both
    route gates), 'bounds' (recorded ambiguity counts), 'source' (retained source frame hash) or 'declaration' (a stored
    declaration that differs from the re-derived one only by an explicit default, so analyse() itself is unchanged)."""
    unit = deepcopy(unit)
    unit['unit_key'] = unit['slot_id'] = unit['unit_key']+f'_{what}_tampered'
    if what == 'route':
        unit['frozen']['observed']['image_sha256'] = '0'*64
        unit['selftest_expectation'] = 'route_gates_fail'
        return unit
    unit['selftest_expectation'] = 'bounds_gate_fails'
    unit['selftest_failing_check'] = what
    if what == 'bounds':
        for value in unit['frozen']['recorded_checkpoints'].values():
            value['ambiguous_roi_voxels'] += 1
    elif what == 'source':
        unit['frozen']['source']['frame_sha256'] = '0'*64
    else:
        declaration = unit['frozen']['declaration']
        key, value = next((key, value) for key, value in (('gaussian_truncate', 4.), ('mask_threshold_atol', 1e-9),
                                                          ('output_cast_atol', 1e-9), ('intensity_gain', 1.))
                          if key not in declaration)
        declaration[key] = value
    return unit


# Launcher part.

def fake_code_identity():
    files = {f'{run_e1.CODE_DIRECTORY}/{name}': '0'*64 for name in run_e1.WORKER_CODE}
    return run_e1.code_identity(files, '0'*64, None, 'self-test')


def condition_checks():
    def entry(state='completed', reason=None, **result):
        return {'final_state': state, 'reason_code': reason, 'record': {'result': result}}
    item = {'arm': 'native', 'condition': 'bounds_passed_and_primary_route_failed', 'depends_on': ['b', 'g'],
            'route': 'fallback'}
    bounds_ok = entry(gate_passed=True)
    check(run_e1.evaluate(item, {'b': bounds_ok, 'g': entry(route_gate_passed=True)})[:2] ==
          (False, 'primary_route_gate_passed'), 'condition: fallback not attempted when the primary route passed')
    check(run_e1.evaluate(item, {'b': bounds_ok, 'g': entry(route_gate_passed=False, identity={'x': False},
                                                             frame_gate={'x': False})}) == (True, None, 'fallback'),
          'condition: fallback attempted when the primary route gate was evaluated and failed')
    check(run_e1.evaluate(item, {'b': bounds_ok, 'g': entry('failed', 'unexpected_resampling_settings')})[0],
          'condition: fallback attempted after a primary-route gate failure reason code')
    for state, reason in (('timeout', 'worker_timeout'), ('started_without_record', 'worker_record_unavailable'),
                          ('failed', 'worker_gate_failed'), ('failed', 'extract_native_failed')):
        check(run_e1.evaluate(item, {'b': bounds_ok, 'g': entry(state, reason)})[:2] ==
              (False, f'primary_route_gate_not_evaluated_{state}'),
              f'condition: no fallback after a primary gate item that ended {state} ({reason}): no second attempt')
    x = {'arm': 'native', 'condition': 'route_available', 'depends_on': ['b', 'g', 'f'], 'route': None}
    check(run_e1.evaluate(x, {'b': entry(gate_passed=False), 'g': entry(), 'f': entry()})[1] == 'not_evaluable_bounds_gate',
          'condition: a bounds gate that ran and failed stops the alternatives (not_evaluable_bounds_gate)')
    check(run_e1.evaluate(x, {'b': entry('timeout', 'worker_timeout'), 'g': entry(), 'f': entry()})[1] ==
          'not_evaluable_bounds_item_timeout', 'condition: a bounds item that timed out is named as such')
    check(run_e1.evaluate(x, {'b': bounds_ok, 'g': entry(route_gate_passed=False, identity={}),
                              'f': entry(route_gate_passed=True, containment_holds=True, route='fallback')}) ==
          (True, None, 'fallback'), 'condition: alternatives use the fallback route when only it passed')
    check(run_e1.evaluate(x, {'b': bounds_ok, 'g': entry(route_gate_passed=False, identity={}),
                              'f': entry(route_gate_passed=False, identity={})})[1] == 'not_evaluable_native_gate',
          'condition: both route gates evaluated and failed -> not_evaluable_native_gate')
    check(run_e1.evaluate(x, {'b': bounds_ok, 'g': entry('timeout', 'worker_timeout'),
                              'f': entry('not_attempted', 'primary_route_gate_not_evaluated_timeout')})[1] ==
          'not_evaluable_native_gate_item_timeout', 'condition: a route gate item that timed out is named as such')
    check(run_e1.evaluate(x, {'b': bounds_ok, 'g': entry(route_gate_passed=True, containment_holds=False,
                                                          route='primary'), 'f': entry('not_attempted')})[1]
          == 'containment_check_failed', 'condition: a failed containment check stops the alternatives')
    i = {'arm': 'native', 'condition': 'route_available_and_intensity_alternatives_apply', 'depends_on': ['b', 'g']}
    check(run_e1.evaluate(i, {'b': entry(gate_passed=True, intensity_alternatives_apply=False),
                              'g': entry(route_gate_passed=True, containment_holds=True, route='primary')})[1] ==
          'no_intensity_ambiguous_voxel_inside_bbox_U', 'condition: I_lo/I_hi only with ambiguous intensity inside bbox(U)')
    a = {'arm': 'anatomical', 'condition': 'control_applicable', 'depends_on': ['r', 'v1', 'v2']}
    regeneration_ok = entry(gate_passed=True, L_and_U_nonempty=True)
    check(run_e1.evaluate(a, {'r': regeneration_ok, 'v1': entry(valid=True), 'v2': entry(valid=False)})[1] ==
          'not_applicable_native_roi_validity',
          'condition: a control is not applicable unless L and U pass both engines\' validity checks')
    check(run_e1.evaluate(a, {'r': regeneration_ok, 'v1': entry(valid=True), 'v2': entry('timeout', 'worker_timeout')})[1]
          == 'not_applicable_validity_item_timeout', 'condition: a validity item that timed out is named as such')
    check(run_e1.evaluate(a, {'r': entry('failed', 'regenerate_failed'), 'v1': entry(), 'v2': entry()})[1] ==
          'not_applicable_regeneration_item_failed' and
          run_e1.evaluate(a, {'r': entry(gate_passed=False), 'v1': entry(), 'v2': entry()})[1] ==
          'not_applicable_regeneration_or_witness_gate',
          'condition: a failed regeneration item and a failed regeneration gate get distinct reasons')
    with tempfile.TemporaryDirectory() as folder:
        try:
            run_e1.refuse_existing(Path(folder)/'new', folder)
            refused = False
        except SystemExit:
            refused = True
        check(refused, 'launcher: refuses to run over an existing output folder')
        run_e1.refuse_existing(Path(folder)/'a', Path(folder)/'b')
        check(True, 'launcher: accepts new output folders')
        # Pre-start checks happen in memory; a refusal is recorded outside the E1 output folders.
        revpriv = Path(folder)/'revpriv'
        calls = []
        # The committed DEVIATIONS.md records the amendment (D3); the refusal is tested on a copy of its text
        # without the entry that carries the interpretations SHA-256.
        recorded = (run_e1.PROTOCOL_DIR/'DEVIATIONS.md').read_text(encoding='utf-8')
        check(run_e1.amendment_recorded(recorded), 'launcher: the committed DEVIATIONS.md records the E1 amendment')
        deviations = '\n### '.join(part for part in recorded.split('\n### ')
                                   if run_e1.interpretations_sha256() not in part).rstrip('\n')+'\n'
        check(not run_e1.amendment_recorded(deviations), 'launcher: test copy of DEVIATIONS.md without the amendment')
        amended = deviations+'\n'+run_e1.amendment_entry(deviations, utc='2026-12-02T00:00:00Z')
        failing = (False, {'checks': {'experiment_code_committed': False, 'inventories_equal_to_freeze': True}}, {})
        e0 = {'verdict': 'PASS', 'slots_passing_all_checks': 144, 'slots_total': 144}
        plan, refusals = run_e1.pre_start(failing, e0, lambda code: calls.append(code), deviations_text=amended)
        path = run_e1.record_refusal(revpriv, failing[1], refusals)
        check(plan is None and refusals and 'experiment_code_committed' in refusals[0] and not calls and
              path.parent == revpriv/'E1_refusals' and not (revpriv/'E1').exists(),
              'launcher: a failed preflight is refused before the plan is built; the refusal is recorded outside E1/')
        files = {f'{run_e1.CODE_DIRECTORY}/{name}': 'a'*64 for name in run_e1.WORKER_CODE}
        passing = (True, {'checks': {}, 'code_files_sha256': files, 'inventory_probe_sha256': 'b'*64,
                          'code_commit': 'c'*40}, {})
        built = {'schema': run_e1.PLAN_SCHEMA, 'plan_kind': 'study', 'units': [],
                 'settings': {'interpretations_sha256': run_e1.interpretations_sha256()}}
        plan, refusals = run_e1.pre_start(passing, e0, lambda code: dict(built, code=code), deviations_text=amended)
        check(not refusals and plan['code']['worker_code_sha256']['bounds.py'] == 'a'*64 and
              plan['code']['inventory_probe_sha256'] == 'b'*64,
              'launcher: after a passing preflight the plan binds the committed worker-code SHA-256 values')
        plan, refusals = run_e1.pre_start(passing, dict(e0, verdict='FAIL'), lambda code: dict(built, code=code),
                                          deviations_text=amended)
        check(plan is None and refusals == ['E0 did not pass for both engines'], 'launcher: E0 not passed is refused')
        plan, refusals = run_e1.pre_start(passing, e0, lambda code: calls.append(code), deviations_text=deviations)
        check(plan is None and len(refusals) == 1 and refusals[0].startswith('DEVIATIONS.md does not record') and
              run_e1.interpretations_sha256() in refusals[0] and not calls,
              'launcher: without the pre-execution amendment in DEVIATIONS.md the launch is refused before the plan is '
              'built (Sections 0.4 and 14)')
        identity = run_e1.preflight_code_identity(passing[1])
        first = dict(built, code=identity, generated_utc='2026-12-02T00:00:00+00:00')
        plan, refusals = run_e1.pre_start(passing, e0, lambda code: dict(built, code=code, generated_utc='later'),
                                          deviations_text=amended, first_plan=first)
        check(not refusals and plan['generated_utc'] == 'later',
              'technical retry: a plan equal to the first attempt\'s except for its generation time is accepted')
        changed = dict(first, settings=dict(first['settings'], timeout_seconds_per_worker=301))
        plan, refusals = run_e1.pre_start(passing, e0, lambda code: dict(built, code=code), deviations_text=amended,
                                          first_plan=changed)
        check(plan is None and refusals and 'differs from the plan of the first attempt' in refusals[0],
              'technical retry: a plan whose inputs, code or configuration differ from the first attempt is refused')
    fake_location = 'X' + ':/' + 'example'  # assembled at run time: no path literal in this file
    try:
        run_e1.assemble_plan([{'unit_key': 'x', 'arm': 'native', 'engine': 'pyradiomics', 'role': 'negative_control',
                               'environment': 'ENV_PYR', 'note': fake_location}], {}, kind='selftest',
                             code=fake_code_identity())
        refused = False
    except ValueError:
        refused = True
    check(refused, 'plan: a path-like string is refused')
    try:
        run_e1.assemble_plan([], {}, kind='selftest')
        refused = False
    except ValueError:
        refused = True
    check(refused, 'plan: a plan without the worker-code SHA-256 values is refused')
    failures = []

    def unreliable():
        failures.append(1)
        raise SyntaxError('half-written file')
    check(run_e1.guarded_power_state(unreliable)().get('error') == 'SyntaxError',
          'power state: an error while recording the power state gives a minimal record, never an exception')
    import types
    reads = []
    module = types.SimpleNamespace()
    module.harness_constants_power = lambda: reads.append(1) or {'POWER_SCHEMES': {'g': 'Balanced'}, 'POWER_OVERLAYS': {}}
    module.power_state = lambda: {'utc': 'u', 'available': True,
                                  'schemes': len(module.harness_constants_power()['POWER_SCHEMES'])}
    frozen = run_e1.frozen_power_state(module)
    states = [frozen() for _ in range(5)]
    check(len(reads) == 1 and all(state['schemes'] == 1 for state in states),
          'power state: the power-scheme names are read once before the run, not from the harness file at every call')


def amendment_checks():
    """Sections 0.4 and 14: the E1 interpretations are bound in the plan and recorded in DEVIATIONS.md before launch."""
    deviations = (run_e1.PROTOCOL_DIR/'DEVIATIONS.md').read_text(encoding='utf-8')
    entry = run_e1.amendment_entry(deviations, utc='2026-12-02T00:00:00Z')
    digest = run_e1.interpretations_sha256()
    check(entry.startswith(f'### D{run_e1.next_entry_number(deviations)}: E1 pre-execution amendment') and digest in entry
          and all(item['id'] in entry for item in run_e1.E1_INTERPRETATIONS) and not PATH_PATTERN.search(entry)
          and 'Outcome of the affected arm seen before the change: no' in entry,
          f'amendment: --print-amendment gives a path-free DEVIATIONS.md entry with every interpretation and its '
          f'SHA-256 ({digest[:12]}), numbered after the last entry')
    check(run_e1.amendment_recorded(deviations+entry) and not run_e1.amendment_recorded(deviations.replace(digest, '')) and
          run_e1.amendment_refusal(deviations+entry) is None,
          'amendment: the launch gate accepts DEVIATIONS.md only when it records the interpretations SHA-256')
    state = run_e1.public_push_state()
    branches = state['remote_branches_containing_head']
    check((branches is None or (isinstance(branches, list) and all(isinstance(name, str) for name in branches))) and
          not PATH_PATTERN.search(json.dumps(state)),
          f'run metadata: the remote-tracking branches that contain HEAD are recorded, path-free (Section 13 item 6; '
          f'{len(branches or [])} now)')
    ids = [item['id'] for item in run_e1.E1_INTERPRETATIONS]
    check(len(ids) == len(set(ids)) and all(item['rule'] and item['sections'] for item in run_e1.E1_INTERPRETATIONS)
          and set(run_e1.SIZE_DEPENDENT_PYRADIOMICS) >= {'original_shape_VoxelVolume', 'original_firstorder_Energy'}
          and all(name.startswith('original_') for name in run_e1.SIZE_DEPENDENT_PYRADIOMICS),
          f'amendment: {len(ids)} interpretations with unique identifiers; the size-dependent PyRadiomics features '
          f'({len(run_e1.SIZE_DEPENDENT_PYRADIOMICS)}) are fixed before execution')


def closeout_refusal_checks():
    """Close-out with no attempt to close writes nothing, so it can never block the first launch."""
    with tempfile.TemporaryDirectory() as folder:
        public, private = Path(folder)/'results'/'E1', Path(folder)/'revpriv'/'E1'
        try:
            run_e1.close_out(public, private)
            refused = False
        except SystemExit as error:
            refused = 'no E1 attempt' in str(error)
        check(refused and not public.exists() and not private.exists() and not (Path(folder)/'revpriv').exists(),
              'close-out: with no attempt it refuses and creates nothing (no E1 folder, no attempt lock)')
        run_e1.refuse_existing(private, public)
        check(True, 'close-out: after the refused close-out a first launch is still accepted (new folders)')
        public.mkdir(parents=True)
        private.mkdir(parents=True)
        (public/'preflight.json').write_text('{}\n', encoding='utf-8')
        (private/'preflight_private.json').write_text('{}\n', encoding='utf-8')
        try:
            run_e1.close_out(public, private)
            refused = False
        except SystemExit:
            refused = True
        check(refused and sorted(path.name for path in private.iterdir()) == ['preflight_private.json'] and
              sorted(path.name for path in public.iterdir()) == ['preflight.json'],
              'close-out: a launcher that ended before writing its plan and run metadata is refused; nothing is written')


def retry_checks():
    """Section 1.5 item 2: a technical retry follows only closed, interrupted attempts, in new numbered folders."""
    with tempfile.TemporaryDirectory() as folder:
        public_root, private_root = Path(folder)/'results', Path(folder)/'revpriv'
        public_root.mkdir()
        private_root.mkdir()

        def refusal():
            try:
                run_e1.technical_retry_state(public_root, private_root)
                return None
            except SystemExit as error:
                return str(error)

        def closed(name, interrupted):
            (public_root/name).mkdir(exist_ok=True)
            (private_root/name).mkdir(exist_ok=True)
            run_e1.write_json(public_root/name/'run_record.json', {'plan_sha256': 'p'*64, 'interrupted': interrupted,
                                                                   'final_state_counts': {}}, exclusive=False)
            run_e1.write_json(public_root/name/'summary.json', {'interrupted': interrupted}, exclusive=False)
        check((refusal() or '').startswith('There is no first E1 attempt'), 'technical retry: refused without a first attempt')
        (public_root/'E1').mkdir()
        run_e1.write_json(public_root/'E1'/'run_metadata.json', {'plan_sha256': 'p'*64})
        check('close it out first' in (refusal() or ''), 'technical retry: refused while the first attempt has no run record')
        closed('E1', None)
        check('was not interrupted' in (refusal() or ''),
              'technical retry: refused after a first attempt that was not interrupted (no retry of item failures)')
        closed('E1', 'launcher_ended (closed out without starting any worker)')
        number, earlier = run_e1.technical_retry_state(public_root, private_root)
        check(number == 1 and [entry['attempt'] for entry in earlier] == ['first'] and earlier[0]['plan_sha256'] == 'p'*64,
              'technical retry: after an interrupted, closed first attempt the next attempt is technical_retry_1')
        closed('E1_technical_retry_1', 'worker_code_changed_during_run')
        number, earlier = run_e1.technical_retry_state(public_root, private_root)
        check(number == 2 and [entry['folder'] for entry in earlier] == ['E1', 'E1_technical_retry_1'],
              'technical retry: retries are numbered after every earlier closed, interrupted attempt')
        (private_root/'E1_technical_retry_3').mkdir()
        check('Unexpected E1 retry folders' in (refusal() or ''), 'technical retry: a gap in the retry numbering is refused')
    plan = {'schema': run_e1.PLAN_SCHEMA, 'generated_utc': 'a', 'settings': {'x': 1}}
    check(run_e1.identical_plans(plan, dict(plan, generated_utc='b')) and
          not run_e1.identical_plans(plan, dict(plan, settings={'x': 2})),
          'technical retry: plans are identical when they differ only by their generation time')
    check(run_e1.retry_reason_problem('') and run_e1.retry_reason_problem('X' + ':/' + 'log') and
          run_e1.retry_reason_problem('host restart during the native arm') is None,
          'technical retry: the infrastructure reason is required and must be path-free')
    try:
        run_e1.attempt_name('technical_retry_0')
        refused = False
    except ValueError:
        refused = True
    check(refused and run_e1.attempt_name('first') == 'E1' and run_e1.attempt_name('technical_retry_2') ==
          'E1_technical_retry_2', 'technical retry: attempt labels map to E1 and E1_technical_retry_<n> only')


def study_plan_checks():
    """Section 6.1 and Appendix B.1: the study plan built from the frozen records only (no image is opened)."""
    plan = run_e1.validate_study_plan(run_e1.build_plan(fake_code_identity()))
    units = plan['units']
    counts = plan['counts']
    by_role = counts['units_by_role']
    negative = [u for u in units if u['role'] == 'negative_control']
    check(counts['units'] == 219 and counts['items'] == 2647 and counts['extraction_items'] == 2406 and
          by_role == {'native:primary': 56, 'native:negative_control': 40, 'anatomical:control': 11,
                      'anatomical:spread': 112} and
          {engine: sum(u['engine'] == engine for u in negative) for engine in run_e1.ENGINES} ==
          {'pyradiomics': 15, 'mirp': 25},
          'study plan: 219 units (56 primary, 40 negative controls 15/25, 11 controls, 112 spread candidates), '
          '2,647 items, 2,406 extractions')
    twin = run_e1.protocol_twin()
    b1 = twin['appendix_B_unit_lists']['B.1_E1_primary_units']['groups']
    expected_dependent = {f"pyradiomics:{run_e1.COLLECTION_PREFIX[run_e1.B1_GROUPS[g['group']][1]]}{source}:"
                          f"{run_e1.B1_GROUPS[g['group']][2]}" for g in b1 if g['group'] in run_e1.B1_GROUPS
                          for source in g.get('crop_dependent') or []}
    dependent = {u['unit_key'] for u in units if u['role'] == 'primary' and u['b1_crop_dependent']}
    primary = [u for u in units if u['role'] == 'primary' and u['arm'] == 'native']
    check(dependent == expected_dependent and len(dependent) == 10 and
          sum(u['engine'] == 'pyradiomics' for u in primary) == 33 and sum(u['engine'] == 'mirp' for u in primary) == 23,
          'study plan: the 10 crop-dependent PyRadiomics slots equal Appendix B.1; 33 PyRadiomics and 23 MIRP primary units')
    controls = sorted(u['unit_key'] for u in units if u['role'] == 'control')
    expected_controls = sorted([f'anatomical:Task09_Spleen:spleen_16:{grid}' for grid in run_e1.GRIDS] +
                               [f'anatomical:Task09_Spleen:{volume}:{grid}' for volume in
                                ('spleen_27', 'spleen_45', 'spleen_49', 'spleen_52')
                                for grid in ('isotropic_1mm', 'isotropic_2mm')])
    check(controls == expected_controls, 'study plan: the 11 anatomical controls equal Appendix B.1')
    gate = json.loads((ROOT/'results'/'revision_2026_12'/'E0b'/'gate.json').read_text(encoding='utf-8'))
    usable = {}
    for row in gate['slots']:
        if row.get('usable_spread_unit'):
            key = f"{row['engine']}|{row['collection']}|{row['workflow']}"
            usable[key] = usable.get(key, 0)+1
    groups = {u['group'] for u in units if u['arm'] == 'native'}
    check(groups <= set(usable) and all(usable[group] == 12 for group in groups) and len(groups) == 8,
          'study plan: every native group key is an E0b gate group with 12 usable spread units')
    names = [item['item'] for item in plan['items']]
    order = [item['arm'] for item in plan['items']]
    check(len(set(names)) == len(names) and order == sorted(order, key=lambda arm: arm != 'native') and
          plan['settings']['interpretations_sha256'] == run_e1.interpretations_sha256() and
          not PATH_PATTERN.search(json.dumps(plan)),
          'study plan: unique item names, native items before anatomical items, interpretations bound, path-free')


STANDIN_WORKER = '''import argparse, json, sys, time
parser = argparse.ArgumentParser()
for name in ('--plan', '--plan-sha256', '--item', '--context', '--result'):
    parser.add_argument(name)
args = parser.parse_args()
behaviour = json.loads(open(args.plan, encoding='utf-8').read())['behaviour'].get(args.item, {})
time.sleep(behaviour.get('sleep', 0.1))
if behaviour.get('no_record'):
    sys.exit(3)
record = {'item': args.item, 'completed': behaviour.get('completed', True), 'result': behaviour.get('result', {})}
record.update(behaviour.get('record_extra', {}))
if behaviour.get('reason_code'):
    record['reason_code'] = behaviour['reason_code']
with open(args.result, 'w', encoding='utf-8') as handle:
    handle.write(json.dumps(record))
'''
BOUNDS_OK = {'result': {'gate_passed': True}}
ROUTE_OK = {'result': {'route_gate_passed': True, 'containment_holds': True, 'route': 'primary', 'identity': {},
                       'valid': True}}
EXTRACTION_OK = {'result': {'valid': True}}


def standin_chain(items, behaviour, unit, b=None, g=None, f=None, x=None, g_environment='ENV_TOOLS'):
    """B -> G:obs@primary -> G:obs@fallback -> X:L of one stand-in native unit, with the study's conditions."""
    names = [f'{unit}#B', f'{unit}#G:obs@primary', f'{unit}#G:obs@fallback', f'{unit}#X:L']
    specs = (('B', None, [], 'always', 'ENV_TOOLS', None, False),
             ('G', 'obs@primary', names[:1], 'bounds_passed', g_environment, 'primary', True),
             ('G', 'obs@fallback', names[:2], 'bounds_passed_and_primary_route_failed', 'ENV_TOOLS', 'fallback', True),
             ('X', 'L', names[:3], 'route_available', 'ENV_TOOLS', None, False))
    for name, (stage, alternative, depends, condition, environment, route, gate), value in zip(names, specs, (b, g, f, x)):
        items.append({'item': name, 'index': len(items), 'unit_key': unit, 'arm': 'native', 'stage': stage,
                      'kind': 'bounds' if stage == 'B' else 'extract_native', 'environment': environment,
                      'engine': 'pyradiomics', 'alternative': alternative, 'depends_on': depends,
                      'condition': condition, 'gate': gate, 'route': route, 'extraction': stage != 'B'})
        if value is not None:
            behaviour[name] = value
    return names


def standin_run(folder, items, behaviour, interpreters, **options):
    """run_e1.run_plan on a stand-in plan. Stand-in plans bind no E1 worker code, so the launcher's code check is
    replaced by a stub (code_drift) unless the test passes its own."""
    public, private = folder/'public', folder/'private'
    public.mkdir(parents=True)
    plan = {'items': items, 'behaviour': behaviour}
    plan_path = public/'plan.json'
    run_e1.write_json(plan_path, plan)
    options.setdefault('code_drift', lambda: [])
    ledger, summary, _ = run_e1.run_plan(plan, plan_path, run_e1.sha256_file(plan_path), public, private,
                                         folder/'roots_not_read.json', interpreters, worker_script=folder.parent/'standin.py',
                                         **options)
    return {entry['item']: entry for entry in ledger}, summary, public, private


def scheduler_checks(folder):
    """run_e1.run_plan with stand-in workers (no study data, no E1 worker): decisions, crash safety, close-out."""
    folder.mkdir(parents=True)
    (folder/'standin.py').write_text(STANDIN_WORKER, encoding='utf-8')
    interpreters = {'ENV_TOOLS': Path(sys.executable), 'ENV_MISSING': folder/'no_interpreter_here'/'python.exe'}
    location = 'X' + ':/' + 'private'  # assembled at run time: no path literal in this file
    items, behaviour = [], {}
    u0 = standin_chain(items, behaviour, 'u0', b={'result': {'gate_passed': True, 'note': location}}, g=ROUTE_OK,
                       x=EXTRACTION_OK)
    u1 = standin_chain(items, behaviour, 'u1', b={'result': {'gate_passed': False}})
    u2 = standin_chain(items, behaviour, 'u2', b={'no_record': True})
    u3 = standin_chain(items, behaviour, 'u3', b=BOUNDS_OK, g={'completed': False, 'reason_code': 'worker_gate_failed'})
    u4 = standin_chain(items, behaviour, 'u4', b=BOUNDS_OK, g_environment='ENV_MISSING')
    u5 = standin_chain(items, behaviour, 'u5', b=BOUNDS_OK,
                       g={'result': {'route_gate_passed': False, 'identity': {'digest': False}, 'valid': True}},
                       f=dict(ROUTE_OK, result=dict(ROUTE_OK['result'], route='fallback')), x=EXTRACTION_OK)
    u16 = standin_chain(items, behaviour, 'u16', b=BOUNDS_OK, g=dict(ROUTE_OK, result=dict(ROUTE_OK['result'],
                                                                                         containment_holds=False)))
    calls = []

    def unreliable_power():
        calls.append(1)
        if len(calls) % 2 == 0:
            raise SyntaxError('revision_harness.py is being rewritten')
        return {'utc': 'now', 'available': True}
    finals, summary, public, private1 = standin_run(folder/'run1', items, behaviour, interpreters, max_workers=3,
                                                    power_state=unreliable_power, log=lambda text: None)
    check(len(finals) == len(items) and summary['interrupted'] is None and summary['workers_with_power_state_error'] > 0,
          'scheduler: a power-state reader failing mid-run (as a harness file being rewritten) never stops the run')
    check(finals[u0[0]]['public_record_withheld'] and finals[u0[0]]['record'].get('public_record_withheld') and
          finals[u0[1]]['final_state'] == 'completed' and finals[u0[3]]['final_state'] == 'completed' and
          finals[u0[0]]['record_sha256'],
          'scheduler: conditions use the private record; a withheld public record changes no decision')
    check(all(finals[name]['reason_code'] == 'not_evaluable_bounds_gate' for name in u1[1:]),
          'scheduler: a bounds gate that failed -> dependents not attempted (not_evaluable_bounds_gate)')
    check(finals[u2[0]]['final_state'] == 'started_without_record' and
          all(finals[name]['reason_code'] == 'not_evaluable_bounds_item_started_without_record' for name in u2[1:]),
          'scheduler: a bounds item without a record -> dependents not attempted, with that state named')
    check(finals[u3[2]]['reason_code'] == 'primary_route_gate_not_evaluated_failed' and
          finals[u3[3]]['reason_code'] == 'not_evaluable_native_gate_item_failed',
          'scheduler: a worker-gate failure of the primary route item starts no fallback (no second attempt)')
    check(finals[u4[1]]['final_state'] == 'failed' and finals[u4[1]]['reason_code'] == 'worker_launch_failed' and
          finals[u4[2]]['reason_code'] == 'primary_route_gate_not_evaluated_failed' and
          finals[u5[3]]['final_state'] == 'completed',
          'scheduler: a worker that cannot be launched is failed (worker_launch_failed); every other item still runs')
    check(finals[u5[2]]['final_state'] == 'completed' and finals[u5[3]]['route'] == 'fallback',
          'scheduler: an evaluated, failed primary route gate starts the fallback route; alternatives use it')
    check(finals[u16[1]]['final_state'] == 'completed' and finals[u16[3]]['final_state'] == 'not_attempted' and
          finals[u16[3]]['reason_code'] == 'containment_check_failed',
          'scheduler: a route gate whose containment check failed stops the alternatives (containment_check_failed)')
    starts = [json.loads(line) for line in (public/'attempt_starts.jsonl').read_text(encoding='utf-8').splitlines()]
    launched = [start['item'] for start in starts if start['event'] == 'launch']
    check(sorted(launched) == sorted(name for name, entry in finals.items()
                                     if entry['final_state'] not in ('not_attempted', 'unstarted')) and
          [start['item'] for start in starts if start['event'] == 'launch_failed'] == [u4[1]],
          'scheduler: attempt_starts.jsonl lists every launch and the launch failure')
    journal = [json.loads(line) for line in (public/'ledger_journal.jsonl').read_text(encoding='utf-8').splitlines()]
    check(sorted((entry['item'], entry['final_state']) for entry in journal) ==
          sorted((name, entry['final_state']) for name, entry in finals.items()),
          'scheduler: every final state is journalled as it is reached')
    if sys.platform == 'win32':
        check(summary['worker_job_object']['workers_assigned'] > 0 and not summary['worker_job_object']['errors'],
              'scheduler: workers run in a job object that ends them with the launcher')
    # Close-out of an attempt whose launcher wrote its ledger but not its run record, and of one whose ledger file is
    # incomplete (the launcher ended while writing it).
    run1_items = [(item['item'], finals[item['item']]['final_state'], finals[item['item']]['reason_code']) for item in items]
    shutil.copytree(folder/'run1', folder/'run1b')
    for base in (folder/'run1', folder/'run1b'):
        run_e1.write_json(base/'public'/'run_metadata.json', {
            'plan_sha256': run_e1.sha256_file(base/'public'/'plan.json'), 'code_commit': None, 'code_files_sha256': {},
            'max_concurrent_workers': 3})
    before = run_e1.sha256_file(public/'ledger.jsonl')
    ledger, _ = run_e1.close_out(public, private1)
    record = json.loads((public/'run_record.json').read_text(encoding='utf-8'))
    check(run_e1.sha256_file(public/'ledger.jsonl') == before == record['ledger_sha256'] and
          record['ledger_written_by'] == 'launcher' and len(ledger) == len(items),
          'close-out: a complete ledger written by the launcher is kept as written; only the run record is added')
    public1b = folder/'run1b'/'public'
    lines = (public1b/'ledger.jsonl').read_text(encoding='utf-8').splitlines()
    (public1b/'ledger.jsonl').write_text('\n'.join(lines[:2])+'\n'+lines[2][:25], encoding='utf-8')
    ledger, summary1b = run_e1.close_out(public1b, folder/'run1b'/'private')
    record = json.loads((public1b/'run_record.json').read_text(encoding='utf-8'))
    check([(entry['item'], entry['final_state'], entry['reason_code']) for entry in ledger] == run1_items and
          (public1b/'ledger_incomplete_retained.jsonl').is_file() and (public1b/'summary_incomplete_retained.json').is_file()
          and record['ledger_written_by'].startswith('close-out') and
          summary1b['incomplete_files_retained']['ledger.jsonl'] == 'ledger_incomplete_retained.jsonl',
          'close-out: an incomplete ledger file is retained under another name and the ledger is rebuilt from the journal')
    # An interruption: rule-based states for items whose dependencies ended on their own, unstarted otherwise.
    items, behaviour = [], {}
    u6 = standin_chain(items, behaviour, 'u6', b={'sleep': .3, 'result': {'gate_passed': False}})
    u7 = standin_chain(items, behaviour, 'u7', b={'sleep': 8, 'result': {'gate_passed': True}})
    u8 = standin_chain(items, behaviour, 'u8', b=BOUNDS_OK)

    def interrupting(text):
        raise KeyboardInterrupt
    finals, summary, _, _ = standin_run(folder/'run2', items, behaviour, interpreters, max_workers=2, log=interrupting)
    check(summary['interrupted'] == 'KeyboardInterrupt' and len(finals) == len(items) and
          all(finals[name]['reason_code'] == 'not_evaluable_bounds_gate' for name in u6[1:]) and
          finals[u7[0]]['final_state'] == 'started_without_record' and
          all(finals[name]['final_state'] == 'unstarted' for name in u7[1:]+u8),
          'scheduler: an interruption keeps every state: rule outcomes where dependencies ended on their own, '
          'unstarted where the interruption intervened')
    # The interruption handler itself fails: the finally block still gives every planned item a final state.
    items, behaviour = [], {}
    u9 = standin_chain(items, behaviour, 'u9', b={'sleep': .3, 'result': {'gate_passed': True}})
    original_close_open_items = run_e1.close_open_items

    def failing_handler(*arguments, **options):
        raise RuntimeError('handler fault')
    run_e1.close_open_items = failing_handler
    try:
        try:
            standin_run(folder/'run4', items, behaviour, interpreters, max_workers=2, log=interrupting)
            raised = None
        except RuntimeError as error:
            raised = str(error)
    finally:
        run_e1.close_open_items = original_close_open_items
    ledger = [json.loads(line) for line in (folder/'run4'/'public'/'ledger.jsonl').read_text(encoding='utf-8').splitlines()]
    states = {entry['item']: (entry['final_state'], entry['reason_code']) for entry in ledger}
    check(raised == 'handler fault' and list(states) == u9 and states[u9[0]] == ('completed', None) and
          all(states[name] == ('unstarted', 'launcher_interrupted') for name in u9[1:]),
          'scheduler: if the interruption handler itself fails, the ledger still gives every planned item a final state')
    # The E1 worker code changes during the run (Section 1.4): seen by the launcher before a worker start.
    items, behaviour = [], {}
    u10 = standin_chain(items, behaviour, 'u10', b={'sleep': 1., 'result': {'gate_passed': True}}, g=ROUTE_OK)
    u11 = standin_chain(items, behaviour, 'u11', b={'sleep': 1.5, 'result': {'gate_passed': True}})
    u12 = standin_chain(items, behaviour, 'u12', b=BOUNDS_OK)
    drift_calls = []

    def drift():
        drift_calls.append(1)
        return [] if len(drift_calls) <= 2 else ['revision_harness.py']
    finals, summary, public5, _ = standin_run(folder/'run5', items, behaviour, interpreters, max_workers=2,
                                              log=lambda text: None, code_drift=drift)
    launched = [json.loads(line)['item'] for line in (public5/'attempt_starts.jsonl').read_text(encoding='utf-8')
                .splitlines() if json.loads(line)['event'] == 'launch']
    check(sorted(launched) == sorted([u10[0], u11[0]]) and finals[u10[0]]['final_state'] == 'completed' and
          finals[u11[0]]['final_state'] == 'completed' and
          all(finals[name]['final_state'] == 'unstarted' and finals[name]['reason_code'] == run_e1.CODE_CHANGED
              for name in u10[1:]+u11[1:]+u12) and summary['interrupted'] == run_e1.CODE_CHANGED and
          summary['launch_stop']['files'] == ['revision_harness.py'] and
          summary['launch_stop']['detected_by'].startswith('launcher'),
          'scheduler: E1 code that changes during the run stops every further worker start; running workers finish; '
          'open items are unstarted (worker_code_changed_during_run); the attempt is interrupted')
    # The same, seen first by a worker's own code gate (a file changed between the launcher's check and the import).
    items, behaviour = [], {}
    u13 = standin_chain(items, behaviour, 'u13', b={'completed': False, 'reason_code': 'worker_code_differs:bounds.py'})
    u14 = standin_chain(items, behaviour, 'u14', b={'sleep': 1., 'result': {'gate_passed': True}})
    u15 = standin_chain(items, behaviour, 'u15', b=BOUNDS_OK)
    finals, summary, _, _ = standin_run(folder/'run6', items, behaviour, interpreters, max_workers=2,
                                        log=lambda text: None)
    check(finals[u13[0]]['final_state'] == 'failed' and finals[u13[0]]['reason_code'] == 'worker_code_differs:bounds.py'
          and finals[u14[0]]['final_state'] == 'completed' and
          all(finals[name]['final_state'] == 'unstarted' and finals[name]['reason_code'] == run_e1.CODE_CHANGED
              for name in u13[1:]+u14[1:]+u15) and summary['interrupted'] == run_e1.CODE_CHANGED and
          summary['launch_stop']['detected_by'] == 'worker code gate',
          'scheduler: a worker code-gate failure stops every further worker start; its dependents are unstarted, '
          'not decided by their condition')
    items, behaviour = [], {}
    u17 = standin_chain(items, behaviour, 'u17', b={'completed': False, 'reason_code': 'worker_gate_failed',
                                                    'record_extra': {'gates': {'passed': False, 'code': {
                                                        'passed': False, 'differs': ['revision_harness.py']}}}})
    u18 = standin_chain(items, behaviour, 'u18', b={'completed': False, 'reason_code': 'worker_gate_failed',
                                                    'record_extra': {'gates': {'passed': False,
                                                                               'code': {'passed': True}}}})
    finals, summary, _, _ = standin_run(folder/'run7', items, behaviour, interpreters, max_workers=1,
                                        log=lambda text: None)
    check(finals[u17[0]]['final_state'] == 'failed' and summary['interrupted'] == run_e1.CODE_CHANGED and
          summary['launch_stop']['item'] == u17[0] and finals[u18[0]]['final_state'] == 'unstarted',
          'scheduler: a worker record whose gate check found changed E1 code also stops every further worker start')
    items, behaviour = [], {}
    u19 = standin_chain(items, behaviour, 'u19', b={'completed': False, 'reason_code': 'worker_gate_failed',
                                                    'record_extra': {'gates': {'passed': False,
                                                                               'code': {'passed': True}}}})
    finals, summary, _, _ = standin_run(folder/'run8', items, behaviour, interpreters, max_workers=1,
                                        log=lambda text: None)
    check(summary['interrupted'] is None and finals[u19[0]]['reason_code'] == 'worker_gate_failed' and
          all(finals[name]['reason_code'] == 'not_evaluable_bounds_item_failed' for name in u19[1:]),
          'scheduler: a worker gate failure with unchanged E1 code keeps its general reason and does not stop the run')
    # A launcher terminated mid-run (as on a host restart): workers end with it; --close-out writes the ledger.
    run3 = folder/'run3'
    public, private = run3/'public', run3/'private'
    public.mkdir(parents=True)
    items, behaviour = [], {}
    for index, sleep in enumerate((.3, 9, 9, .3)):
        unit = f'k{index}'
        items.append({'item': f'{unit}#B', 'index': index, 'unit_key': unit, 'arm': 'native', 'stage': 'B',
                      'kind': 'bounds', 'environment': 'ENV_TOOLS', 'engine': 'pyradiomics', 'alternative': None,
                      'depends_on': [], 'condition': 'always', 'gate': False, 'route': None, 'extraction': False})
        behaviour[f'{unit}#B'] = {'sleep': sleep, 'result': {'gate_passed': True}}
    plan_path = public/'plan.json'
    run_e1.write_json(plan_path, {'items': items, 'behaviour': behaviour})
    run_e1.write_json(public/'run_metadata.json', {'plan_sha256': run_e1.sha256_file(plan_path), 'code_commit': None,
                                                   'code_files_sha256': {}, 'max_concurrent_workers': 2})
    driver = run3/'driver.py'
    driver.write_text('\n'.join([
        'import json, sys', 'from pathlib import Path', f'sys.path.insert(0, {str(HERE)!r})', 'import run_e1',
        f'public, private = Path({str(public)!r}), Path({str(private)!r})',
        "plan = json.loads((public/'plan.json').read_text(encoding='utf-8'))",
        "run_e1.run_plan(plan, public/'plan.json', run_e1.sha256_file(public/'plan.json'), public, private,",
        f"                Path('unused'), {{'ENV_TOOLS': Path({sys.executable!r})}}, max_workers=2,",
        f"                log=lambda text: None, worker_script=Path({str(folder/'standin.py')!r}),",
        "                code_drift=lambda: [])", '']),
        encoding='utf-8')
    launcher = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', str(driver)], cwd=run3,
                                env=child_environment(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.5)
    try:
        run_e1.close_out(public, private)
        refused = False
    except SystemExit as error:
        refused = 'still running' in str(error)
    check(refused and not (public/'ledger.jsonl').exists() and not (public/'run_record.json').exists() and
          launcher.poll() is None,
          'close-out: refused while the launcher of the attempt still runs (attempt lock); nothing is written')
    time.sleep(1.5)
    launcher.kill()  # TerminateProcess: no finally block runs
    launcher.wait()
    killed = time.time()
    time.sleep(10)  # an orphaned worker would write its record about 9 s after its start
    late = [path.name for path in (private/'records').glob('*.json') if path.stat().st_mtime > killed]
    check(not (public/'ledger.jsonl').exists() and (public/'ledger_journal.jsonl').is_file() and
          (not late or sys.platform != 'win32'),
          f'scheduler: after the launcher is terminated no worker keeps running ({len(late)} late records) and the '
          f'journal holds the states reached')
    ledger, summary = run_e1.close_out(public, private)
    states = {entry['item']: (entry['final_state'], entry['reason_code']) for entry in ledger}
    check(states == {'k0#B': ('completed', None), 'k1#B': ('started_without_record', 'launcher_ended_while_worker_ran'),
                     'k2#B': ('started_without_record', 'launcher_ended_while_worker_ran'),
                     'k3#B': ('unstarted', 'launcher_ended_before_start')} and
          (public/'run_record.json').is_file() and summary['interrupted'].startswith('launcher_ended'),
          'close-out: the interrupted first attempt gets its ledger, summary and run record; no worker is started')
    try:
        run_e1.close_out(public, private)
        refused = False
    except SystemExit:
        refused = True
    check(refused, 'close-out: an attempt that already has its run record is not closed again')


def code_gate_launch_check(folder, units, inputs, roots_path, interpreters):
    """A plan that binds a different SHA-256 for bounds.py: (1) with the launcher's check stubbed out, one real E1
    worker refuses before any work, naming the file, and no further worker starts; (2) with the launcher's own check,
    no worker starts at all."""
    unit = next(u for u in units if u['arm'] == 'native' and u['engine'] == 'pyradiomics' and u['role'] == 'primary'
                and not u.get('selftest_expectation'))
    identity = run_e1.current_code_identity()
    identity['worker_code_sha256']['bounds.py'] = '0'*64
    plan = run_e1.assemble_plan([deepcopy(unit)], inputs, kind='selftest', code=identity)
    outcomes = {}
    for name, options in (('worker', {'code_drift': lambda: []}), ('launcher', {})):
        public, private = folder/name/'public', folder/name/'private'
        public.mkdir(parents=True)
        plan_path = public/'plan.json'
        run_e1.write_json(plan_path, plan)
        ledger, summary, _ = run_e1.run_plan(plan, plan_path, run_e1.sha256_file(plan_path), public, private, roots_path,
                                             interpreters, max_workers=1, log=lambda text: None, **options)
        launches = sum(json.loads(line)['event'] == 'launch'
                       for line in (public/'attempt_starts.jsonl').read_text(encoding='utf-8').splitlines())
        outcomes[name] = (ledger, summary, launches)
    ledger, summary, launches = outcomes['worker']
    bounds_entry = ledger[0]
    check(bounds_entry['stage'] == 'B' and bounds_entry['final_state'] == 'failed' and
          bounds_entry['reason_code'] == 'worker_code_differs:bounds.py' and launches == 1 and
          all(entry['final_state'] == 'unstarted' and entry['reason_code'] == run_e1.CODE_CHANGED for entry in ledger[1:])
          and summary['interrupted'] == run_e1.CODE_CHANGED,
          'worker: E1 code that differs from the plan is refused before any work, with the file named; no further '
          'worker starts')
    ledger, summary, launches = outcomes['launcher']
    check(launches == 0 and all(entry['final_state'] == 'unstarted' and entry['reason_code'] == run_e1.CODE_CHANGED
                                for entry in ledger) and summary['launch_stop']['files'] == ['bounds.py'],
          'launcher: E1 code that differs from the plan is seen before the first worker start; no worker starts')


def launcher_part(scratch, roots_path):
    sys.path.insert(0, str(ROOT))
    import numpy as np
    from preflight import power_state
    from radaccord.evidence import feature_digest
    condition_checks()
    amendment_checks()
    closeout_refusal_checks()
    retry_checks()
    study_plan_checks()
    scratch_checks()
    roots = json.loads(Path(roots_path).read_text(encoding='utf-8'))
    interpreters = {name: Path(roots['environments'][name]) for name in ('ENV_PYR', 'ENV_MIRP_B', 'ENV_ORACLE')}
    work = scratch/'launcher'
    work.mkdir(parents=True, exist_ok=False)
    scheduler_checks(scratch/'scheduler')
    units = []
    for kind, environment in (('pyradiomics', 'ENV_PYR'), ('mirp', 'ENV_MIRP_B'), ('oracle', 'ENV_ORACLE')):
        output = work/f'units_{kind}.json'
        process = subprocess.run([str(interpreters[environment]), '-I', '-B', '-X', 'utf8', str(Path(__file__)),
                                  '--part', f'units-{kind}', '--output', str(output)], cwd=work,
                                 env=child_environment(), capture_output=True, text=True, encoding='utf-8')
        check(process.returncode == 0, f'synthetic units built in {environment}')
        units.extend(json.loads(output.read_text(encoding='utf-8')))
    twin = run_e1.protocol_twin()
    frozen_inputs = run_e1.verified_inputs(twin)
    code_gate_launch_check(scratch/'code_gate', units, frozen_inputs, roots_path, interpreters)
    plan = run_e1.assemble_plan(units, frozen_inputs, kind='selftest', code=run_e1.current_code_identity())
    try:
        run_e1.validate_study_plan(plan)
        refused = False
    except ValueError:
        refused = True
    check(refused, 'launcher: a plan with synthetic inputs is never accepted as a study plan')
    public, private = work/'public', work/'private'
    public.mkdir()
    plan_path = public/'plan.json'
    run_e1.write_json(plan_path, plan)
    plan_sha256 = run_e1.sha256_file(plan_path)
    try:
        run_e1.run_plan(plan, plan_path, plan_sha256, public, private, roots_path, interpreters, max_workers=7)
        refused = False
    except ValueError:
        refused = True
    check(refused, 'launcher: more than 6 concurrent workers is refused')
    started = time.perf_counter()
    ledger, summary, stray = run_e1.run_plan(plan, plan_path, plan_sha256, public, private, roots_path, interpreters,
                                             max_workers=6, power_state=power_state, log=lambda text: None)
    print(f'--  mini plan: {len(plan["items"])} items in {time.perf_counter()-started:.0f} s; '
          f'{summary["final_state_counts"]}')
    finals = {entry['item']: entry for entry in ledger}
    check(len(ledger) == len(plan['items']) and all(entry['final_state'] in run_e1.FINAL_STATES for entry in ledger),
          'every planned item has exactly one final state')
    check(summary['interrupted'] is None and summary['launch_stop'] is None and
          {u['workflow'] for u in units if u['arm'] == 'native'} >=
          {'linear_1p5_mr', 'cubic_2_mr', 'linear_1p5_ct', 'cubic_2_ct'},
          'mini plan: not interrupted (the E1 code was re-hashed before every worker start); linear and cubic, MR and '
          'CT units of both engines')
    starts = [json.loads(line) for line in (public/'attempt_starts.jsonl').read_text(encoding='utf-8').splitlines()]
    check(sum(start['event'] == 'launch' for start in starts) ==
          sum(entry['final_state'] not in ('not_attempted', 'unstarted') for entry in ledger),
          'attempt_starts.jsonl lists every started worker')
    journal = [json.loads(line) for line in (public/'ledger_journal.jsonl').read_text(encoding='utf-8').splitlines()]
    check(sorted((entry['item'], entry['final_state']) for entry in journal) ==
          sorted((entry['item'], entry['final_state']) for entry in ledger),
          'ledger_journal.jsonl holds every final state of the ledger')
    by_unit = {}
    for entry in ledger:
        by_unit.setdefault(entry['unit_key'], []).append(entry)
    for unit in units:
        entries = {entry['item'].split('#', 1)[1]: entry for entry in by_unit[unit['unit_key']]}
        expectation = unit.get('selftest_expectation')
        key = unit['unit_key']
        if unit['arm'] == 'native':
            bounds_entry = entries['B']
            if expectation == 'bounds_gate_fails':
                result = bounds_entry['record']['result']
                parts = {'source': all(result['source_frame_equal'].values()),
                         'declaration': bool(result['declaration_equal']),
                         'bounds': bool(result['counts_equal_recorded'])}
                failing = unit['selftest_failing_check']
                check(bounds_entry['final_state'] == 'completed' and not result['gate_passed'] and
                      [name for name, value in parts.items() if not value] == [failing] and
                      all(e['reason_code'] == 'not_evaluable_bounds_gate' for name, e in entries.items() if name != 'B'),
                      f'{key}: bounds gate fails on the {failing} criterion alone; every later item not attempted '
                      '(not_evaluable: bounds gate)')
                continue
            check(run_e1.passed(bounds_entry), f'{key}: bounds gate passed')
            gate = entries[f"G:{run_e1.ALTERNATIVES[(unit['engine'], unit['role'])][0]}@primary"]
            if expectation == 'route_gates_fail':
                fallback = entries[f"G:{run_e1.ALTERNATIVES[(unit['engine'], unit['role'])][0]}@fallback"]
                check(not run_e1.passed(gate, 'route_gate_passed') and fallback['final_state'] == 'completed'
                      and not run_e1.passed(fallback, 'route_gate_passed')
                      and all(e['reason_code'] == 'not_evaluable_native_gate' for name, e in entries.items()
                              if name.startswith('X:')),
                      f'{key}: primary and fallback route gates fail; alternatives not attempted')
                continue
            check(run_e1.passed(gate, 'route_gate_passed'), f'{key}: identity gate reproduces the frozen-style digest')
            if unit['engine'] == 'pyradiomics':
                fallback = entries[f"G:{run_e1.ALTERNATIVES[('pyradiomics', unit['role'])][0]}@fallback"]
                check(fallback['reason_code'] == 'primary_route_gate_passed', f'{key}: fallback route not attempted')
            if unit['role'] == 'negative_control':
                check(bounds_entry['record']['result']['negative_control_bounds'] ==
                      {'L_equals_U': True, 'no_ambiguous_intensity': True},
                      f'{key}: negative control has L = U and no ambiguous intensity')
                continue
            applies = bounds_entry['record']['result']['intensity_alternatives_apply']
            for name, entry in entries.items():
                if not name.startswith('X:'):
                    continue
                if unit['engine'] == 'pyradiomics' and name in ('X:I_lo', 'X:I_hi') and not applies:
                    check(entry['reason_code'] == 'no_intensity_ambiguous_voxel_inside_bbox_U', f'{key}#{name}: rule applied')
                else:
                    check(entry['final_state'] == 'completed' and entry['record']['result']['valid'],
                          f'{key}#{name}: completed and valid')
        else:
            regeneration = entries['R']
            if expectation in ('regeneration_gate_fails', 'witness_gate_fails'):
                result = regeneration['record']['result']
                failed, passing = (('regeneration_gate', 'witness_gate') if expectation == 'regeneration_gate_fails'
                                   else ('witness_gate', 'regeneration_gate'))
                check(regeneration['final_state'] == 'completed' and not result['gate_passed'] and
                      not result[failed]['passed'] and result[passing]['passed'] and
                      all(e['final_state'] == 'not_attempted' and
                          e['reason_code'] == 'not_applicable_regeneration_or_witness_gate'
                          for name, e in entries.items() if name != 'R'),
                      f'{key}: {failed.replace("_", " ")} fails ({passing.replace("_", " ")} passes); extractions not '
                      'attempted')
                continue
            check(run_e1.passed(regeneration), f'{key}: regeneration, witness and NIfTI gates pass')
            for name, entry in entries.items():
                if name == 'R':
                    continue
                field = 'valid'
                check(entry['final_state'] == 'completed' and entry['record']['result'][field],
                      f'{key}#{name}: completed and valid')
    vectors, nonreal = 0, []
    for entry in ledger:
        vector = ((entry.get('record') or {}).get('result') or {}).get('vector')
        if not vector:
            continue
        data = (private/'vectors'/vector['file']).read_bytes()
        payload = json.loads(data.decode('utf-8'))
        output = payload['output']
        if vector['digest'] is None:
            nonreal.append(entry['item'])
            if hashlib.sha256(data).hexdigest() != vector['sha256'] or not vector['nonreal_entries']:
                check(False, f"vector {vector['file']}: SHA-256 equal and non-real entries listed")
            vectors += 1
            continue
        if output['kind'] == 'mapping':
            recomputed = feature_digest({key: decode(value) for key, value in output['entries']})
        else:
            position = {name: i for i, name in enumerate(output['columns'])}
            recomputed = feature_digest({name: decode(output['rows'][0][position[name]]) for name in output['digest_columns']})
        if hashlib.sha256(data).hexdigest() != vector['sha256'] or recomputed != vector['digest']:
            check(False, f"vector {vector['file']}: SHA-256 and digest reproduce the ledger")
        vectors += 1
    check(vectors == sum(entry['final_state'] == 'completed' and entry['kind'].startswith('extract') for entry in ledger),
          f'{vectors} vector files: SHA-256 and independently recomputed digests equal the ledger')
    check(nonreal and all('synthetic_v6' in name and ':pyradiomics:' in name for name in nonreal),
          f'complex PyRadiomics shape values (degenerate ROI covariance, synthetic_v6) kept by repr and listed, not a '
          f'crash ({len(nonreal)} extraction)')
    text = ''.join(path.read_text(encoding='utf-8') for path in public.iterdir())
    check(not PATH_PATTERN.search(text), 'public outputs (plan, ledger, summary, attempt starts) contain no path')
    check(all(((entry.get('record') or {}).get('gates') or {}).get('passed', entry['final_state'] != 'completed')
              for entry in ledger), 'every completed worker passed the checker, inventory, import and plan gates')
    windows = [entry for entry in ledger if entry.get('utc_start')]
    check(all(entry.get('utc_end') and entry['power_before'].get('available') is not None for entry in windows),
          'every worker record holds UTC start and end and the power state')
    check(not stray, 'no stray file in the workers\' working directory')
    check(no_bytecode_in_repository(), 'no __pycache__ in the repository')
    (work/'launcher_done.json').write_text(json.dumps({'items': len(ledger)})+'\n', encoding='utf-8')


def decode(value):
    if isinstance(value, dict):
        if set(value) == {'nonfinite'}:
            return float(value['nonfinite'])
        return decode(value['values'])
    if isinstance(value, list):
        return [decode(item) for item in value]
    return value


# Analysis part.

def analysis_part(scratch):
    import numpy as np
    sys.path.insert(0, str(HERE/'analysis'))
    import e1_analysis as analysis
    check(analysis.koo_li(.4999) == 'poor' and analysis.koo_li(.5) == 'moderate' and analysis.koo_li(.7499) == 'moderate'
          and analysis.koo_li(.75) == 'good' and analysis.koo_li(.9) == 'good' and analysis.koo_li(.9000001) == 'excellent',
          'Koo and Li bands: <0.50, 0.50 to <0.75, 0.75 to 0.90, >0.90')
    check(analysis.quartiles([1, 2, 3, 4, 10]) == (2., 4.), 'IQR uses numpy.percentile(method="linear")')
    fabricated_subset_checks(analysis, np)
    denominator_checks(analysis)
    hypothesis_checks(analysis)
    known_answer_checks(analysis)
    stratum_checks(analysis)
    fabricated_icc_checks(analysis, np)
    input_checks(analysis, scratch/'analysis_inputs')
    attempt_checks(analysis, scratch/'analysis_attempts')
    figure_checks(analysis, scratch/'analysis_figure')
    work = scratch/'analysis'
    work.mkdir(parents=True, exist_ok=False)
    icc_row_checks(analysis, work/'fabricated_icc')
    inputs = fabricated_study(analysis, work/'fabricated')
    result = analysis.run_analysis(inputs, work/'fabricated_output', environment={'selftest': True})
    rows = {row['subset']: row for row in result['rows']}
    group = rows['pyradiomics|Fab_Heart|linear_1p5_mr']
    check(group['units_evaluated'] == 12 and group['features_evaluated'] == 4 and group['reuse_safe'] == 1,
          f"fabricated study: designed reuse-safe count 1/4 (got {group['reuse_safe']}/{group['features_evaluated']})")
    mirp_row = rows['mirp|Fab_Heart|linear_1p5_mr']
    check(mirp_row['reuse_safe'] == 4 and mirp_row['features_evaluated'] == 5 and
          mirp_row['not_reuse_safe_features'] == ['morph_moran_i'],
          'fabricated study: MIRP widths of 1e-7, 0.002 and 0 reuse-safe; the Monte Carlo feature with W = 1 is not')
    check(group['features_excluded'] == 1 and 'original_glcm_Zero' in group['excluded_features']
          and group['excluded_features']['original_glcm_Zero']['reason'] == 'zero_iqr'
          and group['excluded_features']['original_glcm_Zero']['nonzero_width_flag'],
          'fabricated study: zero-IQR feature excluded, listed and its non-zero width flagged')
    features = {f['feature']: f for f in result['per_feature'] if f['subset'] == 'pyradiomics|Fab_Heart|linear_1p5_mr'}
    check(features['original_firstorder_Boundary']['reuse_safe'] is False and
          features['original_firstorder_Boundary']['reuse_safe_at'] == {'0.01': 'fail', '0.05': 'fail', '0.1': 'fail',
                                                                         '0.25': 'pass'},
          'fabricated study: W exactly 0.10 x IQR is not reuse-safe (strict <); reuse-safe at 0.25')
    mean = features['original_firstorder_Mean']
    check(mean['relative_width']['units_defined'] == 12 and abs(mean['relative_width']['max']-.1) < 1e-15 and
          mean['positive_control_over_iqr']['erosion'] == {'median': .2, 'max': .2, 'n': 12, 'nonfinite': 0} and
          mean['positive_control_over_iqr']['dilation'] == {'median': .4, 'max': .4, 'n': 12, 'nonfinite': 0} and
          mean['spearman_rho'] == 1.,
          'T-E1.2: relative width W/|f| (max 0.1), erosion and dilation widths / IQR (0.2 and 0.4) and Spearman rho of '
          'the L and U rankings (1) have their designed values')
    voxel = features[analysis.VOXEL_VOLUME]
    sentences_by_subset = {s['subset']: s for s in result['decision']['decision_sentences']}
    note = sentences_by_subset['pyradiomics|Fab_Heart|linear_1p5_mr'].get('known_in_advance') or {}
    check(voxel['known_in_advance'] and voxel['known_in_advance_note'] == analysis.KNOWN_IN_ADVANCE_NOTE and
          not features['original_firstorder_Mean']['known_in_advance'] and note.get('state_in_row') == 'reuse-safe' and
          'known_in_advance' not in sentences_by_subset['MIRP all'],
          'VoxelVolume is flagged as known in advance (Section 3, item 5) in T-E1.2 and next to the PyRadiomics sentences')
    positive_row = next(row for row in result['controls']['positive_controls'] if row['unit_key'] ==
                        'pyradiomics:fab_0:linear_1p5_mr')
    check(positive_row['erosion']['median_over_iqr'] == .2 and positive_row['dilation']['max_over_iqr'] == .4 and
          positive_row['erosion']['features'] == 4 and positive_row['erosion']['features_at_or_above_0.10'] == 4,
          'T-E1.4: per-unit erosion and dilation widths / IQR over the features with a positive IQR')
    candidates = result['controls']['anatomical_candidates']
    check(len(candidates) == 41 and sum(row['spread_unit']['pyradiomics'] for row in candidates) == 25 and
          all(row['spread_unit']['mirp'] for row in candidates) and
          next(row for row in candidates if row['volume_id'] == 'vol_30')['realised_extraction']['pyradiomics'] ==
          {'final_state': 'timeout', 'reason_code': 'worker_timeout', 'valid': False} and
          candidates[0]['validity'].get('mirp', {}).get('valid') is True,
          'T-E1.4: one gate row per regenerated candidate, with its realised extractions, validity and spread-unit use')
    statement = result['decision']['hypotheses']['section_6_7_pyradiomics']
    check(statement['literal_trigger_met'] is False and statement['statement'] is None and
          statement['reason_withheld'] == '3 of 4 evaluated features not reuse-safe',
          'Section 6.7: the PyRadiomics statement is withheld with its reason when a feature is not reuse-safe')
    check(features['original_shape_Nonfinite']['reuse_safe'] is False and
          features['original_shape_Nonfinite']['nonfinite_alternative_units'],
          'fabricated study: a nonfinite alternative value counts as not reuse-safe and is listed')
    icc = features['original_firstorder_Mean']['icc']
    check(icc['status'] == 'estimated' and icc['band'] == analysis.koo_li(icc['icc']) and icc['ci95'][0] < icc['icc'] < icc['ci95'][1],
          f"fabricated study: ICC(2,1) estimated for 12 sources ({icc['icc']:.4f}, band {icc['band']})")
    bands = group['icc_band_counts']
    check(bands['features'] == group['features_evaluated'] and bands['status'].get('not estimable (nonfinite value)') == 1
          and sum(bands['point_estimate_band'].values()) == 3 and sum(bands['ci_lower_bound_band'].values()) == 3,
          'fabricated study: ICC counts cover the evaluated features, with not-estimable counts and CI-lower-bound bands')
    check(mirp_row['icc_band_counts'] == 'not estimable (n < 10)', 'fabricated study: ICC not estimable for 2 sources')
    anatomical = rows['mirp|Fab_Spleen|isotropic_1mm']
    check(anatomical['status'] == 'analysed' and anatomical['units_evaluated'] == 1,
          'fabricated study: anatomical spread gate passes with 41 of 41 usable candidates')
    failed = rows['pyradiomics|Fab_Spleen|isotropic_1mm']
    check(failed['status'] == 'spread gate failed', 'fabricated study: fewer than 30 of 41 usable candidates -> spread gate failed')
    pooled = rows['Anatomical PyRadiomics all grids']
    check(pooled['units_planned'] == 1 and pooled['units_evaluated'] == 0 and
          pooled['units_not_evaluated'][0]['state'] == 'not analysed: spread gate failed (isotropic_1mm)' and
          all(row['icc_band_counts'] == 'not estimable (n < 10)' for row in result['rows'] if row['stratum'] == 'anatomical'),
          'fabricated study: a pooled anatomical row keeps the controls of a failed grid as not analysed; ICC not estimable')
    sentences = {s['subset']: s for s in result['decision']['decision_sentences']}
    text = sentences['pyradiomics|Fab_Heart|linear_1p5_mr']['sentence']
    check(text.startswith('Under nearest-neighbour mask ties (M1) in PyRadiomics Heart linear 1.5 mm, ') and
          ' features (' in text and 'in all 12 unresolved slots;' in text,
          'decision sentence follows the fixed Section 6.6 template and names the group')
    check(sentences['MIRP all']['monte_carlo_qualifier'] == analysis.MONTE_CARLO_QUALIFIER and
          sentences['MIRP all']['empirical_rule'] == 'not reuse-safe',
          'decision sentence: a MIRP failure confined to the Monte Carlo features carries the pre-specified qualifier')
    h1 = result['decision']['hypotheses']['H1']
    check(h1['status'] == 'failed' and h1['statement_if_failed'] == analysis.STATEMENT_H1_FAILED and
          h1['monte_carlo']['not_reuse_safe_only_monte_carlo_estimates'] and
          h1['statement_qualifier'] == analysis.MONTE_CARLO_QUALIFIER and h1['group_rows_agree_with_pooled_row'] and
          h1['storage_aware_tolerance_not_described_as_harmless'] is True and
          h1['part_verdicts']['100_percent_reuse_safe'] == 'failed',
          'H1: failed as computed (statement unchanged; a storage-aware tolerance is not described as harmless); the '
          'Monte Carlo qualifier is attached next to it')
    check(h1['fixed_bin_number']['features'] == 2 and not h1['fixed_bin_number']['every_feature_W_exactly_0'] and
          list(h1['fixed_bin_number']['features_with_nonzero_or_nonfinite_W']) == ['ih_max_fbn_n32'],
          'H1: the fixed-bin-number check covers every _fbn_ feature, including one excluded for zero IQR')
    check(h1['raw_intensity']['features'] == 3 and h1['raw_intensity']['features_with_max_W_below_1e-6'] == 1 and
          sorted(h1['raw_intensity']['features_with_max_W_at_least_1e-6']) == ['ivh_i10', 'morph_moran_i'] and
          'ivh' in h1['raw_intensity']['by_family'],
          'H1: raw-intensity widths are reported per feature and family (IVH included), not as one pooled maximum')
    moran = next(f for f in result['per_feature'] if f['subset'] == 'mirp|Fab_Heart|linear_1p5_mr'
                 and f['feature'] == 'morph_moran_i')
    check(moran['native_monte_carlo_estimate'] and moran['monte_carlo_estimator_units'] == 2,
          'T-E1.2: the MIRP Monte Carlo features are flagged, with the units whose ROI reaches 1000 voxels')
    negative = result['controls']['summary']
    check(negative['negative_controls'] == 1 and negative['negative_controls_width_exactly_zero'] == 1,
          'fabricated study: negative control reproduces its digest, width exactly 0')
    output = work/'fabricated_output'
    table = json.loads((output/'T-E1.2.json').read_text(encoding='utf-8'))
    nonfinite = next(row for row in table['rows'] if row['feature'] == 'original_shape_Nonfinite'
                     and row['subset'] == 'pyradiomics|Fab_Heart|linear_1p5_mr')
    summary_table = json.loads((output/'T-E1.1.json').read_text(encoding='utf-8'))
    group_row = next(row for row in summary_table['rows'] if row['subset'] == 'pyradiomics|Fab_Heart|linear_1p5_mr')
    check(nonfinite['w_over_iqr_max'] == 'inf' and group_row['max_over_units_w_over_iqr']['max_over_features'] == 'inf'
          and group_row['features_with_nonfinite_width'] == 1 and result['figure']['features_drawn_at_nonfinite_ceiling'] >= 1,
          "outputs: a nonfinite width is written as 'inf' (not null) and drawn at the ceiling, not at the W = 0 floor")
    strata = summary_table['stratum_recomputation']
    decision_strata = json.loads((output/'decision.json').read_text(encoding='utf-8'))['stratum_recomputation']
    check(strata['pyradiomics_crop_dependence']['agree'] == 12 and strata['pyradiomics_crop_dependence']['disagreements'] == 0
          and strata['mirp_m3_slot_label']['recomputed'] == 2 and len(strata['mirp_m3_slot_label']['no_planned_value']) == 2
          and decision_strata == strata,
          'outputs: T-E1.1 and decision.json count the recomputed strata against Appendix B.1 and [03]')
    for name in ('T-E1.1', 'T-E1.2', 'T-E1.3', 'T-E1.4'):
        table = json.loads((output/f'{name}.json').read_text(encoding='utf-8'))
        lines = (output/f'{name}.csv').read_text(encoding='utf-8').splitlines()
        check(table['label'] == analysis.LABEL and lines[-1] == f'# {analysis.LABEL}',
              f'{name}: JSON and CSV carry the protocol label')
    gate_lines = (output/'T-E1.4_gates.csv').read_text(encoding='utf-8').splitlines()
    check(gate_lines[-1] == f'# {analysis.LABEL}' and len(gate_lines) == 1+1+41+1,
          'T-E1.4_gates.csv: one row per negative control and per regenerated candidate, with the protocol label')
    check((output/'F-E1_caption.txt').read_text(encoding='utf-8').startswith(analysis.LABEL) and
          abs(result['figure']['width_mm']-174.) < .01 and result['figure']['height_mm'] <= 234. and
          (output/'F-E1.pdf').stat().st_size > 0,
          'F-E1: caption starts with the label; figure 174 mm wide and at most 234 mm high; PDF and PNG written')
    text = ''.join(path.read_text(encoding='utf-8') for path in output.iterdir() if path.suffix in ('.json', '.csv', '.txt'))
    check(not PATH_PATTERN.search(text) and not (work/'fabricated_output.staging').exists(),
          'analysis outputs contain no path and were published from the staging folder')
    leaking = dict(inputs, hashes={'note': 'X' + ':/' + 'example'})  # assembled at run time
    try:
        analysis.run_analysis(leaking, work/'leak_output', environment={'selftest': True})
        refused = False
    except ValueError:
        refused = True
    check(refused and not (work/'leak_output').exists() and (work/'leak_output.staging').is_dir(),
          'outputs with a path-like string stay in the staging folder and are not published')
    launcher = scratch/'launcher'
    if (launcher/'launcher_done.json').is_file():
        inputs = launcher_study(analysis, launcher, work/'launcher_spread')
        result = analysis.run_analysis(inputs, work/'launcher_output', environment={'selftest': True})
        rows = {row['subset']: row for row in result['rows']}
        check(any(row['units_evaluated'] for row in rows.values() if row['level'] == 'group'),
              'analysis runs on the launcher outputs (real worker vectors, fabricated spread units)')
        check(all(row['status'] == 'spread gate failed' for row in rows.values()
                  if row['stratum'] == 'anatomical' and row['level'] == 'group'),
              'launcher outputs: synthetic anatomical groups have fewer than 30 candidates -> spread gate failed')
        check(result['decision']['execution']['ledger_completeness']['planned_items'] ==
              len(json.loads((launcher/'public'/'plan.json').read_text(encoding='utf-8'))['items']),
              'launcher outputs: the ledger gives one final state to every planned item')
    else:
        print('--  launcher outputs not present; the analysis of real worker vectors is skipped')


def synthetic_unit(key, group, widths, kind='pyradiomics', full=None, realised=None, nonfinite=(), complete=True,
                   analysable=True, state='evaluated'):
    names = list(widths)
    realised = realised or {name: 10. for name in names}
    upper = {name: realised[name]+widths[name] if math.isfinite(widths[name]) else math.nan for name in names}
    return {'unit_key': key, 'group': group, 'kind': kind, 'engine': kind, 'analysable': analysable, 'state': state,
            'roi_voxels': 1500, 'metrics': {
                'evaluable': True, 'features': names, 'realised': realised, 'width': widths, 'full_range': full or widths,
                'nonfinite_alternative': {name: name in nonfinite for name in names},
                'relative_width': {name: widths[name]/abs(realised[name]) if math.isfinite(widths[name]) and realised[name]
                                   else None for name in names},
                'positive': {}, 'full_set_complete': complete, 'full_set_missing': [] if complete else ['R01'],
                'primary_values': {'L': dict(realised), 'U': upper}}}


def denominator_checks(analysis):
    ok = {'iqr': 5., 'status': 'ok'}
    iqr = {'heart': {'original_glcm_Idmn': {'iqr': 1., 'status': 'ok'}, 'original_firstorder_Mean': {'iqr': 1., 'status': 'ok'}},
           'lung': {'original_glcm_Idmn': {'iqr': 0., 'status': 'zero'}, 'original_firstorder_Mean': {'iqr': 1., 'status': 'ok'}}}
    heart = synthetic_unit('heart_1', 'heart', {'original_glcm_Idmn': 5., 'original_firstorder_Mean': 0.})
    lung = synthetic_unit('lung_1', 'lung', {'original_glcm_Idmn': 0., 'original_firstorder_Mean': 0.})
    pooled = analysis.evaluate_subset([heart, lung], iqr, 'pyradiomics')
    group = analysis.evaluate_subset([heart], iqr, 'pyradiomics')
    check(group['reuse_safe'] == 1 and pooled['reuse_safe'] == 1 and pooled['features_evaluated'] == 2 and
          pooled['not_reuse_safe_features'] == ['original_glcm_Idmn'] and
          analysis.sentence('M1', 'X', pooled, 'pyradiomics')['empirical_rule'] == 'not reuse-safe',
          'pooled row: a feature not reuse-safe in one group stays in n although another group has zero IQR')
    passing = analysis.evaluate_subset([synthetic_unit('heart_2', 'heart', {'original_glcm_Idmn': 0.,
                                                                            'original_firstorder_Mean': 0.}), lung],
                                       iqr, 'pyradiomics')
    check(passing['excluded']['original_glcm_Idmn']['reasons_by_unit'] == {'lung_1': 'zero_iqr'} and
          passing['features_evaluated'] == 1,
          'pooled row: a feature that fails nowhere but has zero IQR in one unit is excluded and listed')
    zero = analysis.evaluate_subset([synthetic_unit('lung_2', 'lung', {'original_glcm_Idmn': 0., 'original_firstorder_Mean': 0.},
                                                    nonfinite=('original_glcm_Idmn',))], iqr, 'pyradiomics')
    check(zero['not_reuse_safe_features'] == ['original_glcm_Idmn'] and not zero['excluded'],
          'special cases: a nonfinite admissible value is not reuse-safe even where the IQR is zero')
    iq = {'g': {'original_shape_A': ok, 'original_firstorder_B': ok}}
    widths = {'original_shape_A': 0., 'original_firstorder_B': 0.}
    units = [synthetic_unit('u00', 'g', widths)]+[synthetic_unit(f'u{i:02d}', 'g', widths, analysable=False,
                                                                 state='not_evaluable: bounds item timeout')
                                                  for i in range(1, 12)]
    summary = analysis.evaluate_subset(units, iq, 'pyradiomics')
    result = analysis.sentence('nearest-neighbour mask ties (M1)', 'PyRadiomics Heart linear 1.5 mm', summary, 'pyradiomics')
    check(summary['units_planned'] == 12 and summary['units_evaluated'] == 1 and len(summary['units_not_evaluated']) == 11
          and summary['units_not_evaluated'][0]['state'] == 'not_evaluable: bounds item timeout'
          and 'in all 1 fully evaluated of the 12 unresolved slots' in result['sentence']
          and result['empirical_rule'] == 'not fully evaluable'
          and analysis.INCONSEQUENTIAL not in result['empirical_rule_wording'],
          'denominators: 1 of 12 planned units evaluated -> "1 fully evaluated of the 12", never "empirically inconsequential"')
    units = [synthetic_unit(f'v{i}', 'g', widths, complete=(i != 0)) for i in range(3)]
    summary = analysis.evaluate_subset(units, iq, 'pyradiomics')
    result = analysis.sentence('M1', 'G', summary, 'pyradiomics')
    check(summary['units_fully_evaluated'] == 2 and summary['incomplete_full_sets'][0]['unit_key'] == 'v0' and
          'in all 2 fully evaluated of the 3 unresolved slots' in result['sentence'] and
          result['empirical_rule'] == 'not fully evaluable',
          'k: a unit whose admissible set is incomplete is not counted as "across all admissible alternatives"')
    result = analysis.sentence('M1', 'G', analysis.evaluate_subset([synthetic_unit(f'w{i}', 'g', widths) for i in range(3)],
                                                                   iq, 'pyradiomics'), 'pyradiomics')
    check(result['empirical_rule_wording'] == analysis.INCONSEQUENTIAL and 'in all 3 unresolved slots;' in result['sentence'],
          'wording: a complete row with every feature reuse-safe and k = n is empirically inconsequential')
    iq2 = {'g': {'original_glcm_X': ok, 'original_firstorder_Y': ok}}
    summary = analysis.evaluate_subset([synthetic_unit('f0', 'g', {'original_glcm_X': .1, 'original_firstorder_Y': 0.},
                                                       full={'original_glcm_X': .6, 'original_firstorder_Y': 0.})],
                                       iq2, 'pyradiomics')
    result = analysis.sentence('M1', 'G', summary, 'pyradiomics')
    check(summary['reuse_safe'] == 2 and summary['below_threshold_across_full_set'] == 1 and
          result['empirical_rule_wording'].startswith('not reuse-safe families: none; families with features whose full '
                                                      'admissible range reached 0.10 x IQR: glcm') and
          'glcm contained features that did not' in result['sentence'] and
          result['empirical_rule'] == 'full admissible range reached 0.10 x IQR',
          'wording: non-reuse-safe families follow the primary criterion; full-set families are named separately, and '
          'a row with every feature reuse-safe is not labelled "not reuse-safe"')
    check(result['sentence'].startswith('Under M1 in G, '), 'decision sentence: [mechanism] names the group')
    unit = synthetic_unit('p', 'g3', {'a': .01, 'b': .5, 'c': 1.}, nonfinite=('a',))
    value = analysis.p_s(unit, {'g3': {'a': ok, 'b': ok, 'c': ok}})
    check(value['exceeding'] == 1 and value['P_s'] == 1/3 and value['not_reuse_safe'] == 3 and
          value['fraction_not_reuse_safe'] == 1.,
          'P_s counts W > 0.10 x IQR only; W = 0.10 x IQR and a nonfinite draw count in the fraction not reuse-safe')


def hypothesis_checks(analysis):
    group = 'pyradiomics|Task02_Heart|linear_1p5_mr'
    rows = [{'stratum': 'b', 'level': 'group', 'subset': group, 'group': group, 'status': 'analysed', 'engine': 'PyRadiomics',
             'features_evaluated': 2, 'reuse_safe': 1, 'units_planned': 12, 'units_evaluated': 12}]
    per_feature = [{'stratum': 'b', 'level': 'group', 'subset': group, 'group': group, 'feature': name, 'family': family,
                    'reuse_safe': safe, 'w_over_iqr_max': value, 'failing_units': {}}
                   for name, family, safe, value in ((analysis.VOXEL_VOLUME, 'shape', False, .177),
                                                     ('original_firstorder_Mean', 'firstorder', True, .01))]
    h2 = analysis.hypotheses(rows, per_feature, [])['H2']
    check(h2['fewer_than_100_percent_reuse_safe'] is False and h2['status'] == 'not supported' and
          h2['including_VoxelVolume_known_in_advance']['fewer_than_100_percent_reuse_safe'] is True,
          'H2: tested without VoxelVolume (known in advance); the inclusive result is reported separately')
    units = [{'unit_key': f'm{i}', 'kind': 'mirp', 'state': 'evaluated' if i else 'not_evaluable: I_hi timeout',
              'analysable': bool(i), 'roi_voxels': 1500, 'bounds': None,
              'metrics': {'evaluable': bool(i), 'width': {'stat_mean': 1e-7, 'ih_mean_fbn_n32': 0.},
                          'relative_width': {'stat_mean': 1e-9, 'ih_mean_fbn_n32': 0.}}} for i in range(3)]
    rows = [{'stratum': 'a', 'level': 'stratum', 'subset': 'MIRP all', 'group': None, 'status': 'analysed', 'engine': 'MIRP',
             'features_evaluated': 2, 'reuse_safe': 2, 'units_planned': 3, 'units_evaluated': 2,
             'units_not_evaluated': [{'unit_key': 'm0', 'state': 'not_evaluable: I_hi timeout'}]}]
    h1 = analysis.hypotheses(rows, [], units)['H1']
    check(h1['status'] == 'not fully evaluable' and h1['statement_if_failed'] is None and
          not h1['all_mirp_features_reuse_safe'],
          'H1: a MIRP unit not evaluated makes H1 not fully evaluable; the Section 6.7 statement is not issued')


def known_answer_checks(analysis):
    """Known answers for the secondary endpoints, the three-state threshold flags, a row without a fully evaluated unit,
    the hypotheses and the Section 6.7 statements (fabricated unit metrics and rows)."""
    ok = {'iqr': 1., 'status': 'ok'}
    iqr = {'g1': {'original_glcm_X': ok}, 'g2': {'original_glcm_X': {'iqr': 0., 'status': 'zero'}}}
    summary = analysis.evaluate_subset([synthetic_unit('t1', 'g1', {'original_glcm_X': .2}),
                                        synthetic_unit('t2', 'g2', {'original_glcm_X': 0.})], iqr, 'pyradiomics')
    row = summary['features']['original_glcm_X']
    check(row['reuse_safe'] is False and row['reuse_safe_at'] == {'0.01': 'fail', '0.05': 'fail', '0.1': 'fail',
                                                                   '0.25': 'excluded'},
          'thresholds: one pair at 0.2 x IQR and one zero-IQR pair: fail below 0.25, excluded (not pass, not fail) at 0.25')
    summary = analysis.evaluate_subset([synthetic_unit('t3', 'g1', {'original_glcm_X': .02}, nonfinite=('original_glcm_X',))],
                                       iqr, 'pyradiomics')
    check(set(summary['features']['original_glcm_X']['reuse_safe_at'].values()) == {'fail'},
          'thresholds: a nonfinite admissible value fails at every threshold')
    summary = analysis.evaluate_subset([synthetic_unit('m0', 'g1', {'original_glcm_X': .01}, complete=False)], iqr,
                                       'pyradiomics')
    result = analysis.sentence('M1', 'G', summary, 'pyradiomics')
    check(result['sentence'] is None and result['sentence_status'].startswith('template not applicable: no unresolved '
                                                                                'slot fully evaluated (0 of 1)')
          and result['k_full_set'] is None and result['k_primary_pair'] == 1 and not summary['full_set_criterion_assessable']
          and summary['features']['original_glcm_X']['below_threshold_across_full_set'] is None
          and result['empirical_rule'] == 'not fully evaluable',
          'sentence: a row with evaluated features but no fully evaluated unit is marked "template not applicable"; the '
          'full-set criterion is not assessable (never vacuously met)')
    spearman_units = [{'unit_key': f's{i}', 'analysable': True, 'metrics': {'evaluable': True, 'primary_values': {
        'L': {'f': float(a)}, 'U': {'f': float(b)}}}} for i, (a, b) in enumerate(zip(range(1, 7), (2, 1, 4, 3, 6, 5)))]
    rho = analysis.spearman_for_group(spearman_units, ['f'])['f']
    check(abs(rho-(1-6*6/(6*35))) < 1e-12, f'Spearman rho of the L and U rankings equals 1 - 6 sum d^2 / (n(n^2-1)) ({rho:.6f})')
    coverage = {'L': {'source_roi_definitely_outside_candidate_fov': 220},
                'nominal': {'source_roi_definitely_outside_candidate_fov': 220},
                'U': {'source_roi_definitely_outside_candidate_fov': 44}}
    same = {name: {'source_roi_definitely_outside_candidate_fov': 0} for name in ('L', 'nominal', 'U')}
    units = [{'unit_key': key, 'kind': 'pyradiomics', 'bounds': {'result': {'crop_coverage': value}}}
             for key, value in (('changes', coverage), ('stable', same))]
    h3 = analysis.hypotheses([], [], units)['H3']
    check([entry['unit_key'] for entry in h3['units_with_coverage_changing_across_L_nominal_U_crops']] == ['changes'] and
          h3['status'] == 'descriptive; not tested',
          'H3: a unit whose would-be coverage changes across the L, nominal and U crops is listed; a stable one is not')

    def mirp_case(widths):
        units = [{'unit_key': f'm{i}', 'kind': 'mirp', 'state': 'evaluated', 'analysable': True, 'roi_voxels': 1500,
                  'bounds': None, 'metrics': {'evaluable': True, 'width': dict(widths),
                                              'relative_width': {name: 0. for name in widths}}} for i in range(2)]
        rows = [{'stratum': 'a', 'level': 'stratum', 'subset': 'MIRP all', 'group': None, 'status': 'analysed',
                 'engine': 'MIRP', 'features_evaluated': len(widths), 'reuse_safe': len(widths), 'units_planned': 2,
                 'units_evaluated': 2, 'units_not_evaluated': []}]
        return analysis.hypotheses(rows, [], units)['H1']
    confirmed = mirp_case({'stat_mean': 1e-7, 'ih_mean_fbn_n32': 0., 'morph_volume': 0.})
    fbn = mirp_case({'stat_mean': 1e-7, 'ih_mean_fbn_n32': 1e-3})
    raw = mirp_case({'stat_energy': .5, 'ih_mean_fbn_n32': 0.})
    check(confirmed['status'] == 'confirmed' and set(confirmed['part_verdicts'].values()) == {'confirmed'} and
          confirmed['all_mirp_features_reuse_safe'] and not confirmed['storage_aware_tolerance_not_described_as_harmless'],
          'H1: confirmed only when 100 % are reuse-safe, every fixed-bin-number W is 0 and raw-intensity W < 1e-6')
    check(fbn['status'] == 'reuse-safe part confirmed; fixed-bin-number part not confirmed' and
          fbn['all_mirp_features_reuse_safe'] and fbn['part_verdicts']['raw_intensity_of_the_order_of_1e-7'] == 'confirmed'
          and raw['status'] == 'reuse-safe part confirmed; raw-intensity part not confirmed' and
          list(raw['raw_intensity']['features_with_max_W_at_least_1e-6']) == ['stat_energy'],
          'H1: with every feature reuse-safe but a fixed-bin-number W != 0 or a raw-intensity W >= 1e-6, only the '
          'reuse-safe part is confirmed and the other part is named')
    group = 'pyradiomics|Task02_Heart|cubic_2_mr'
    rows = [{'stratum': 'b', 'level': 'group', 'subset': group, 'group': group, 'status': 'analysed',
             'engine': 'PyRadiomics', 'features_evaluated': 4, 'reuse_safe': 2, 'units_planned': 12, 'units_evaluated': 12}]

    def feature(name, family, safe, value):
        return {'stratum': 'b', 'level': 'group', 'subset': group, 'group': group, 'feature': name, 'family': family,
                'reuse_safe': safe, 'w_over_iqr_max': value, 'failing_units': {}}
    consistent = [feature('original_shape_SurfaceArea', 'shape', False, .4),
                  feature('original_glrlm_RunLengthNonUniformity', 'glrlm', False, .3),
                  feature('original_firstorder_Mean', 'firstorder', True, .01),
                  feature('original_glcm_Idmn', 'glcm', True, .02)]
    h2 = analysis.hypotheses(rows, consistent, [])['H2']
    affected = h2['shape_and_size_dependent_most_affected']
    check(h2['status'] == 'supported' and affected['overall'] == 'consistent' and
          affected['groups'][group]['shape_and_size_dependent']['fraction_not_reuse_safe'] == 1. and
          affected['groups'][group]['other_features']['fraction_not_reuse_safe'] == 0. and
          [entry['family'] for entry in affected['groups'][group]['family_ranking']][:2] == ['shape', 'glrlm'],
          'H2: supported (a feature other than VoxelVolume not reuse-safe); shape and size-dependent features most '
          'affected (consistent), with the family ranking')
    opposite = [feature('original_shape_Sphericity', 'shape', True, .01), feature('original_glcm_Idmn', 'glcm', False, .5)]
    h2 = analysis.hypotheses([dict(rows[0], features_evaluated=2, reuse_safe=1)], opposite, [])['H2']
    check(h2['status'] == 'supported' and h2['shape_and_size_dependent_most_affected']['overall'] == 'not consistent',
          'H2: when only a texture feature fails and has the larger W/IQR, "shape and size-dependent most affected" is '
          'not consistent')

    def statement(**values):
        row = {'subset': 'PyRadiomics all', 'status': 'analysed', 'stratum': 'b', 'level': 'stratum', 'group': None,
               'features_evaluated': 2, 'reuse_safe': 2, 'units_planned': 33, 'units_evaluated': 33,
               'units_fully_evaluated': 33, 'complete': True, 'below_threshold_across_full_set': 2,
               'families_with_features_not_below_threshold_across_full_set': []}
        row.update(values)
        return analysis.hypotheses([row], [], [])
    full = statement()
    qualified = statement(below_threshold_across_full_set=1,
                          families_with_features_not_below_threshold_across_full_set=['glcm'])
    missing_unit = statement(units_evaluated=32)
    check(full['statement_if_all_pyradiomics_reuse_safe'] == analysis.STATEMENT_PYRADIOMICS and
          full['section_6_7_pyradiomics']['qualifier'] is None and full['section_6_7_pyradiomics']['full_set_criterion_met']
          and qualified['section_6_7_pyradiomics']['statement'] == analysis.STATEMENT_PYRADIOMICS and
          qualified['section_6_7_pyradiomics']['literal_trigger_met'] and
          '1/2 features stayed below 0.10 x IQR' in qualified['section_6_7_pyradiomics']['qualifier'] and
          'glcm' in qualified['section_6_7_pyradiomics']['qualifier'] and
          missing_unit['section_6_7_pyradiomics']['statement'] is None and
          missing_unit['section_6_7_pyradiomics']['reason_withheld'] ==
          'not every planned PyRadiomics unit was evaluated (32 of 33)',
          'Section 6.7: the PyRadiomics statement follows its literal trigger (issued; qualified when the full-set '
          'criterion is not met; withheld, with the reason, when a unit is not evaluated)')


def icc_row_checks(analysis, folder):
    """T-E1.1: a group with at least 10 planned but fewer than 10 evaluated sources reports ICC "not estimable (n < 10)"
    with n (fabricated study with three U extractions timed out)."""
    inputs = fabricated_study(analysis, folder)
    lost = {f'pyradiomics:fab_{i}:linear_1p5_mr#X:U' for i in (0, 1, 2)}
    ledger = [dict(entry, final_state='timeout', reason_code='worker_timeout', record=None) if entry['item'] in lost
              else entry for entry in inputs['ledger']]
    values, states = analysis.extraction_values(inputs['plan'], ledger, inputs['vector_dir'])
    native = analysis.native_spread(inputs['e0b_gate'], inputs['e0b_ledgers'], inputs['e0b_vector_dir'])
    anatomical = analysis.anatomical_spread(inputs['plan'], ledger, values)
    _, _, _, rows, per_feature, _ = analysis.analyse_all(inputs['plan'], ledger, values, states, native, anatomical)
    row = next(row for row in rows if row['subset'] == 'pyradiomics|Fab_Heart|linear_1p5_mr')
    estimates = [f['icc'] for f in per_feature if f['subset'] == 'pyradiomics|Fab_Heart|linear_1p5_mr']
    check(row['units_evaluated'] == 9 and row['icc_band_counts'] == 'not estimable (n < 10): 9 of 12 unresolved sources '
                                                                     'evaluated' and
          all(value['status'] == 'not estimable (n < 10)' and value['n'] == 9 for value in estimates),
          'T-E1.1 and T-E1.2: ICC not estimable (n < 10) when 9 of 12 unresolved sources are evaluated, n reported')


def attempt_checks(analysis, folder):
    """Technical retries in the analysis: earlier attempts must be closed and interrupted; completed extractions of an
    earlier attempt are compared with the analysed attempt by vector SHA-256."""
    public_root, private_root = folder/'results', folder/'revpriv'
    for name, interrupted in (('E1', 'KeyboardInterrupt'), ('E1_technical_retry_1', None)):
        (public_root/name).mkdir(parents=True)
        run_e1.write_json(public_root/name/'run_record.json', {'plan_sha256': 'p'*64, 'interrupted': interrupted})
    earlier = analysis.earlier_attempts(public_root, private_root, 'technical_retry_1')
    check([entry['attempt'] for entry in earlier] == ['first'] and earlier[0]['plan_sha256'] == 'p'*64 and
          analysis.earlier_attempts(public_root, private_root, 'first') == [],
          'attempts: a technical retry lists every earlier closed, interrupted attempt')
    try:
        analysis.earlier_attempts(public_root, private_root, 'technical_retry_2')
        refused = False
    except ValueError:
        refused = True
    check(refused, 'attempts: an earlier attempt that was not interrupted is refused')

    def entry(item, state, sha):
        return {'item': item, 'final_state': state, 'record': {'result': {'vector': {'sha256': sha}}}}
    reproduced = analysis.attempt_reproduction([entry('a', 'completed', '1'), entry('b', 'completed', '2'),
                                                entry('c', 'completed', '3')],
                                               {'first': [entry('a', 'completed', '1'), entry('b', 'completed', '9'),
                                                          entry('c', 'timeout', '3')]})
    check(reproduced == {'first': {'extractions_compared': 2, 'identical': 1, 'differing_items': ['b']}},
          'attempts: completed extractions of an earlier attempt are compared with the retry by vector SHA-256')


def stratum_checks(analysis):
    def native(key, kind, workflow, bounds, planned=None, state='not_evaluable: bounds item timeout'):
        return {'unit_key': key, 'kind': kind, 'engine': kind, 'group': f'{kind}|Task02_Heart|{workflow}',
                'collection': 'Task02_Heart', 'workflow': workflow, 'bounds': bounds,
                'plan': {'b1_crop_dependent': planned}, 'analysable': False, 'state': state,
                'metrics': {'evaluable': False, 'full_set_complete': False, 'full_set_available': [],
                            'full_set_applicable': [], 'full_set_missing': []}}
    nobounds = native('nobounds', 'pyradiomics', 'linear_1p5_mr', None, True)
    failed = native('failedgate', 'pyradiomics', 'linear_1p5_mr',
                    {'result': {'gate_passed': False, 'recomputed': {'crop_dependent': False}}}, True,
                    'not_evaluable: bounds gate')
    recomputed = native('recomputed', 'pyradiomics', 'linear_1p5_mr',
                        {'result': {'gate_passed': True, 'recomputed': {'crop_dependent': False}}}, True, 'evaluated')
    for unit in (nobounds, failed, recomputed):
        unit['stratum'] = analysis.stratum_of(unit)
    rows = {spec['label']: spec for spec in analysis.subsets([nobounds, failed, recomputed], {})}
    check(nobounds['stratum']['crop_dependent_source'] == 'appendix_B1 (not recomputed)' and
          [u['unit_key'] for u in rows['PyRadiomics crop-dependent']['units']] == ['nobounds', 'failedgate'] and
          [u['unit_key'] for u in rows['PyRadiomics crop-invariant']['units']] == ['recomputed'] and
          recomputed['stratum']['agrees_appendix_b1'] is False,
          'stratum (c): a unit without a passing bounds gate keeps its Appendix B.1 stratum and stays in that denominator')
    linear = native('mirp_lin', 'mirp', 'linear_1p5_mr', {'result': {'gate_passed': True, 'recomputed': {
        'ambiguous_intensity': {'exact_float32_midpoint_M3a': 0, 'straddle_M3b': 3}}}}, state='evaluated')
    cubic = native('mirp_cub', 'mirp', 'cubic_2_mr', None)
    for unit in (linear, cubic):
        unit['stratum'] = analysis.stratum_of(unit)
    check(linear['stratum']['slot_label'] == 'M3b' and linear['stratum']['agrees_section_6_1_and_03'] is False and
          cubic['stratum']['slot_label'] == 'M3b' and cubic['stratum']['slot_label_source'].endswith('(not recomputed)'),
          'stratum (a): the recomputed M3a/M3b label is compared with Section 6.1 and [03]; a slot not recomputed '
          'keeps the expected label')
    agreement = analysis.stratum_agreement([nobounds, failed, recomputed, linear, cubic])
    crop, m3 = agreement['pyradiomics_crop_dependence'], agreement['mirp_m3_slot_label']
    check(crop['units'] == 3 and crop['recomputed'] == 1 and crop['disagreements'] == 1 and len(crop['not_recomputed']) == 2
          and crop['disagree'][0] == {'unit_key': 'recomputed', 'recomputed': False, 'planned': True}
          and m3['units'] == 2 and m3['disagreements'] == 1 and m3['disagree'][0]['planned'] == 'M3a+M3b'
          and [u['unit_key'] for u in m3['not_recomputed']] == ['mirp_cub'],
          'strata: disagreements of the recomputed strata with Appendix B.1 and [03] are counted and listed')
    unit = native('lin_ok', 'mirp', 'linear_1p5_mr', {'result': {'gate_passed': True, 'recomputed': {
        'ambiguous_intensity': {'exact_float32_midpoint_M3a': 4, 'straddle_M3b': 3}}}}, state='evaluated')
    unit['stratum'] = analysis.stratum_of(unit)
    check(unit['stratum']['agrees_section_6_1_and_03'] is True and
          analysis.stratum_agreement([unit])['mirp_m3_slot_label']['agree'] == 1,
          'strata: a linear MIRP slot with exact midpoints and straddles agrees with M3a+M3b')


def fabricated_subset_checks(analysis, np):
    def unit(name, widths, realised, nonfinite=()):
        return {'unit_key': name, 'group': 'g', 'metrics': {
            'evaluable': True, 'features': list(widths), 'realised': realised, 'width': widths,
            'full_range': widths, 'nonfinite_alternative': {k: k in nonfinite for k in widths},
            'relative_width': {k: (w/realised[k] if math.isfinite(w) and math.isfinite(realised[k]) and realised[k]
                                   else None) for k, w in widths.items()},
            'positive': {}, 'full_set_complete': True}}
    iqr = {'g': {'f1': {'iqr': 10., 'status': 'ok'}, 'f2': {'iqr': 10., 'status': 'ok'},
                 'f3': {'iqr': 0., 'status': 'zero'}, 'f4': {'iqr': 10., 'status': 'ok'}}}
    units = [unit('u1', {'f1': .5, 'f2': 1., 'f3': 0., 'f4': .1}, {'f1': 1., 'f2': 1., 'f3': 1., 'f4': 1.}),
             unit('u2', {'f1': .99, 'f2': .2, 'f3': .1, 'f4': math.nan}, {'f1': 1., 'f2': 1., 'f3': 1., 'f4': 1.}, ('f4',))]
    summary = analysis.evaluate_subset(units, iqr, 'pyradiomics')
    check(summary['features']['f1']['reuse_safe'] and not summary['features']['f2']['reuse_safe'],
          'subset: W < 0.10 x IQR in every unit is reuse-safe; W = 0.10 x IQR in one unit is not')
    check('f3' in summary['excluded'] and summary['excluded']['f3']['nonzero_width_flag'],
          'subset: zero IQR excluded and non-zero width flagged')
    check(not summary['features']['f4']['reuse_safe'] and summary['features']['f4']['nonfinite_alternative_units'] == ['u2'],
          'subset: nonfinite alternative counts as not reuse-safe and is listed')
    units.append(unit('u3', {'f1': 0., 'f2': 0., 'f3': 0., 'f4': 0.}, {'f1': math.nan, 'f2': 1., 'f3': 1., 'f4': 1.}))
    summary = analysis.evaluate_subset(units, iqr, 'pyradiomics')
    check(summary['excluded']['f1']['reason'] == 'nonfinite_realised_value', 'subset: nonfinite realised value excluded')
    check(summary['reuse_safe'] == 0 and summary['features_evaluated'] == 2, 'subset: fraction denominator excludes them')


def fabricated_icc_checks(analysis, np):
    generator = np.random.default_rng(1)
    first = generator.normal(10, 2, 12)
    second = first+generator.normal(0, .5, 12)
    units = [{'unit_key': f'u{i}', 'metrics': {'evaluable': True, 'primary_values': {'L': {'f': float(a)}, 'U': {'f': float(b)}}}}
             for i, (a, b) in enumerate(zip(first, second))]
    x = np.column_stack([first, second])
    n, k = x.shape
    grand = x.mean()
    msr = k*((x.mean(1)-grand)**2).sum()/(n-1)
    msc = n*((x.mean(0)-grand)**2).sum()/(k-1)
    mse = ((x-x.mean(1, keepdims=True)-x.mean(0, keepdims=True)+grand)**2).sum()/((n-1)*(k-1))
    manual = (msr-mse)/(msr+(k-1)*mse+k*(msc-mse)/n)
    estimate = analysis.icc_for_group(units, ['f'], 12)['f']
    check(abs(estimate['icc']-manual) < 1e-12, 'ICC(2,1) from pingouin equals the McGraw-Wong ICC(A,1) formula')
    check(estimate['ci95'][0] != round(estimate['ci95'][0], 2), 'ICC CI kept at full precision (display rounding off)')
    check(analysis.icc_for_group(units[:9], ['f'], 9)['f']['status'] == 'not estimable (n < 10)',
          'ICC: a group with fewer than 10 unresolved sources is not estimable (n < 10)')
    nine = analysis.icc_for_group(units[:9], ['f'], 12)['f']
    ten = analysis.icc_for_group(units[:10], ['f'], 12)['f']
    check(nine['status'] == 'not estimable (n < 10)' and nine['n'] == 9 and 'icc' not in nine and
          nine['note'] == '9 of 12 unresolved sources evaluated' and ten['status'] == 'estimated' and ten['n'] == 10,
          'ICC: a group of 12 unresolved sources with 9 evaluated is not estimable (n < 10); with 10 it is estimated')
    flat = [{'unit_key': u['unit_key'], 'metrics': {'evaluable': True, 'primary_values': {'L': {'f': 1.}, 'U': {'f': 1.}}}}
            for u in units]
    check(analysis.icc_for_group(flat, ['f'], 12)['f']['status'] == 'not estimable (zero between-source variance)',
          'ICC: zero between-source variance not estimable')
    same = [{'unit_key': f'u{i}', 'metrics': {'evaluable': True, 'primary_values': {'L': {'f': float(a)}, 'U': {'f': float(a)}}}}
            for i, a in enumerate(first)]
    perfect = analysis.icc_for_group(same, ['f'], 12)['f']
    check(perfect['status'] == 'perfect agreement (W = 0 in every source)' and perfect['icc'] == 1. and
          perfect['ci95'] is None and perfect['ci95_status'].startswith('not defined') and perfect['band'] == 'excellent',
          'ICC: W = 0 in every source is reported as perfect agreement, with the CI explicitly not defined')
    check(analysis.icc_for_group(units, ['f'], 12, anatomical=True)['f']['status'] == 'not estimable (n < 10)',
          'ICC: the anatomical arm is not estimable (n < 10)')


def input_checks(analysis, folder):
    folder.mkdir(parents=True)
    plan = {'items': [{'item': 'a'}, {'item': 'b'}]}
    good = [{'item': 'a', 'final_state': 'completed'}, {'item': 'b', 'final_state': 'not_attempted'}]
    check(analysis.ledger_completeness(plan, good)['final_state_counts'] == {'completed': 1, 'not_attempted': 1},
          'inputs: a ledger with one final state for every planned item is accepted')
    for broken, what in ((good[:1], 'a planned item without an entry'), (good+good[:1], 'a duplicate entry'),
                         ([good[0], {'item': 'b', 'final_state': 'running'}], 'an unknown final state')):
        try:
            analysis.ledger_completeness(plan, broken)
            refused = False
        except ValueError:
            refused = True
        check(refused, f'inputs: a ledger with {what} is refused')
    gate = json.dumps({'protocol_gate_pass': 144, 'slots_total': 144,
                       'engines': {'mirp': {'e0b_cases_sha256': hashlib.sha256(b'ledger').hexdigest()}}}).encode('utf-8')
    expected = hashlib.sha256(gate).hexdigest()
    check(analysis.verify_e0b(gate, {'mirp': b'ledger'}, expected)['protocol_gate_pass'] == 144,
          'inputs: the E0b gate record and ledgers are accepted when their SHA-256 values agree')
    for arguments, what in (((gate, {'mirp': b'ledger'}, '0'*64), 'a gate record other than the committed one'),
                            ((gate, {'mirp': b'other'}, expected), 'an E0b ledger other than the one the gate names')):
        try:
            analysis.verify_e0b(*arguments)
            refused = False
        except ValueError:
            refused = True
        check(refused, f'inputs: {what} is refused')
    check(analysis.E0B_GATE_SHA256 == run_e1.sha256_file(ROOT/'results'/'revision_2026_12'/'E0b'/'gate.json'),
          'inputs: the bound E0b gate SHA-256 equals the committed E0b record')
    record = {'item': 'x', 'completed': True, 'result': {'gate_passed': True}, 'private': {'note': 'kept private'}}
    data = json.dumps(record).encode('utf-8')
    (folder/'00007.json').write_bytes(data)
    entry = {'index': 7, 'record': {'item': 'x', 'public_record_withheld': 'path-like text'},
             'record_sha256': hashlib.sha256(data).hexdigest()}
    resolved = analysis.resolve_record(entry, folder)
    check(resolved['result'] == {'gate_passed': True} and 'private' not in resolved,
          'inputs: a withheld public record is replaced by the hash-verified private record (private part dropped)')
    try:
        analysis.resolve_record(dict(entry, record_sha256='0'*64), folder)
        refused = False
    except ValueError:
        refused = True
    check(refused, 'inputs: a private record that differs from its ledger SHA-256 is refused')
    probe_sha256 = hashlib.sha256(analysis.inventory_probe().encode('utf-8')).hexdigest()
    environment = analysis.environment_check(probe_sha256)
    check(environment['inventory_probe_equal_to_run'] and environment['revision_freeze_sha256_equal'] and
          environment['equal_to_freeze'] and 'preflight' not in analysis.environment_check.__code__.co_names and
          'preflight' not in analysis.inventory_probe.__code__.co_names,
          f"inputs: the self-contained ENV_TOOLS check (preflight.py not imported) finds the freeze inventory "
          f"({environment['inventory_sha256'][:12]})")
    check(not analysis.environment_check('0'*64)['inventory_probe_equal_to_run'],
          'inputs: an inventory probe other than the one the run used is refused')
    observed = {relative: run_e1.sha256_file(ROOT/relative) for relative in analysis.ANALYSIS_CODE}
    changed = dict(observed, **{analysis.ANALYSIS_CODE[1]: '0'*64})
    good, bad = analysis.code_check({'code_files_sha256': observed}), analysis.code_check({'code_files_sha256': changed})
    unrecorded = analysis.code_check({'code_files_sha256': changed}, 'D999')
    recorded = analysis.code_check({'code_files_sha256': changed}, 'D1')
    check(good['passed'] and not bad['passed'] and bad['differs'] == [analysis.ANALYSIS_CODE[1]] and
          not unrecorded['passed'] and recorded['passed'] and recorded['deviation_recorded'],
          'inputs: the analysis code must equal the run record; a difference passes only with a recorded '
          'DEVIATIONS.md entry')


def figure_checks(analysis, folder):
    folder.mkdir(parents=True)
    rows = []

    def feature(stratum, level, series, group, family, value, nonfinite=()):
        rows.append({'stratum': stratum, 'level': level, 'subset': series, 'group': group, 'series': series,
                     'family': family, 'feature': f'{family}_{len(rows)}', 'w_over_iqr_max': value,
                     'nonfinite_alternative_units': list(nonfinite),
                     'positive_control_over_iqr': {'erosion': {'max': .3}, 'dilation': {'max': .4}}})
    panels = (('a', 'group', 'mirp|Task02_Heart|linear_1p5_mr', ['stat', 'ih', 'morph', 'cm']),
              ('b', 'group', 'pyradiomics|Task02_Heart|linear_1p5_mr', ['shape', 'firstorder', 'glcm']),
              ('c', 'stratum', 'PyRadiomics crop-dependent', ['shape', 'glcm']),
              ('anatomical', 'group', 'pyradiomics|Task09_Spleen|isotropic_1mm', ['shape', 'firstorder']),
              ('anatomical', 'group', 'mirp|Task09_Spleen|isotropic_2mm', ['stat', 'morph']))
    for stratum, level, series, families in panels:
        for index, family in enumerate(families):
            feature(stratum, level, series, None if level == 'stratum' else series, family, (0., 1e-7, .05, 2.)[index % 4])
    feature('b', 'group', panels[1][2], panels[1][2], 'shape', math.inf)
    feature('a', 'group', panels[0][2], panels[0][2], 'stat', .001, ('u1',))
    record = analysis.figure(rows, folder/'f.pdf', folder/'f.png')
    check(len(record['panels']) == 5 and record['height_mm'] <= analysis.MAX_FIGURE_HEIGHT_MM and
          abs(record['width_mm']-174.) < .01,
          f"F-E1: five panels fit 174 x {record['height_mm']:.1f} mm (JIIM: at most 234 mm high)")
    check(record['minimum_font_pt_measured'] >= 8 and not record['mathtext_labels'],
          f"F-E1: every text element is at least 8 pt ({record['minimum_font_pt_measured']} pt measured; no superscripts)")
    check(record['features_drawn_at_nonfinite_ceiling'] == 2 and record['nonfinite_ceiling'] > 1.,
          'F-E1: a nonfinite width and a nonfinite admissible value are drawn at the marked ceiling, not at the floor')


def write_vector(directory, index, output):
    data = (json.dumps({'output': output}, separators=(',', ':'), allow_nan=False)+'\n').encode('utf-8')
    name = f'{index:05d}.json'
    (directory/name).write_bytes(data)
    return {'file': name, 'sha256': hashlib.sha256(data).hexdigest()}


def mapping(values):
    return {'kind': 'mapping', 'entries': [[k, v if math.isfinite(v) else {'nonfinite': 'nan'}] for k, v in values.items()]}


def table(values):
    columns = ['sample_name']+list(values)
    return {'kind': 'table', 'columns': columns, 'rows': [['x']+[v for v in values.values()]],
            'digest_columns': list(values)}


def e0b_slot(directory, engine, slot, input_id, collection, workflow, output):
    """One fabricated E0b spread unit: gate row, ledger row and vector, mutually consistent as in the E0b record."""
    payload = {'schema': 'radaccord-revision-native-vectors-1', 'engine': engine, 'slot': slot, 'input_id': input_id,
               'workflow': workflow, 'arms': {'B': dict(output, role='audited')}}
    data = (json.dumps(payload, separators=(',', ':'))+'\n').encode('utf-8')
    name = f'{slot:05d}.json'
    (directory/engine).mkdir(parents=True, exist_ok=True)
    (directory/engine/name).write_bytes(data)
    gate_row = {'engine': engine, 'slot': slot, 'input_id': input_id, 'collection': collection, 'workflow': workflow,
                'usable_spread_unit': True}
    ledger_row = {'slot': slot, 'input_id': input_id, 'workflow': workflow,
                  'native_vectors': {'file': name, 'sha256': hashlib.sha256(data).hexdigest()}}
    return gate_row, ledger_row


def fabricated_study(analysis, folder):
    """A small study-shaped data set with designed widths: one PyRadiomics group of 12 unresolved sources, one MIRP
    group of 2, one negative control, and 41 anatomical candidates per grid (one control)."""
    vectors, e0b_vectors = folder/'vectors', folder/'e0b_vectors'
    vectors.mkdir(parents=True)
    pyr_names = ['original_shape_VoxelVolume', 'original_firstorder_Mean', 'original_firstorder_Boundary',
                 'original_glcm_Zero', 'original_shape_Nonfinite']
    mirp_names = ['stat_mean', 'morph_volume', 'ih_mean_fbn_n32', 'ih_max_fbn_n32', 'ivh_i10', 'morph_moran_i']
    units, ledger, index = [], [], [0]

    def entry(unit_key, stage, kind, engine, alternative, result, state='completed', reason=None, name=None):
        index[0] += 1
        return {'item': name or f'{unit_key}#{stage}' + (f':{alternative}' if alternative else ''), 'index': index[0],
                'unit_key': unit_key, 'arm': 'anatomical' if unit_key.startswith('anatomical') else 'native',
                'stage': stage, 'kind': kind, 'engine': engine, 'alternative': alternative, 'final_state': state,
                'reason_code': reason, 'route': 'primary', 'record': {'result': result}}

    def extraction(unit_key, stage, engine, alternative, values, kind='extract_native'):
        output = mapping(values) if engine == 'pyradiomics' else table(values)
        vector = write_vector(vectors, index[0]+1, output)
        result = {'valid': True, 'vector': vector, 'route_gate_passed': True, 'containment_holds': True,
                  'alternative': {'roi_voxels': 1500}}
        name = f'{unit_key}#X:{engine}:{alternative}' if kind == 'extract_anatomical' else None
        return entry(unit_key, stage, kind, engine, alternative, result, name=name)

    # Linear quartiles of these 12 values are 2 and 7, so IQR = 5 and 0.10 x IQR = 0.5 exactly.
    spread = {name: [0., 0., 2., 2., 2., 2., 2., 2., 7., 7., 9., 9.] for name in pyr_names}
    spread['original_glcm_Zero'] = [3.]*12
    for i in range(12):
        key = f'pyradiomics:fab_{i}:linear_1p5_mr'
        units.append({'unit_key': key, 'slot_id': key, 'arm': 'native', 'role': 'primary', 'engine': 'pyradiomics',
                      'group': 'pyradiomics|Fab_Heart|linear_1p5_mr', 'collection': 'Fab_Heart', 'workflow': 'linear_1p5_mr',
                      'b1_crop_dependent': i < 3, 'input': {'kind': 'crop'}})
        base = {name: 5.+i for name in pyr_names}
        widths = {'original_shape_VoxelVolume': .125*(i % 3), 'original_firstorder_Mean': .5+.0625*i,
                  'original_firstorder_Boundary': .5 if i == 4 else .125, 'original_glcm_Zero': .25 if i == 2 else 0.,
                  'original_shape_Nonfinite': .125}
        bounds_result = {'gate_passed': True, 'recomputed': {'crop_dependent': i < 3, 'counts': {}, 'recorded_counts': {}},
                         'intensity_alternatives_apply': False}
        ledger.append(entry(key, 'B', 'bounds', 'pyradiomics', None, bounds_result))
        ledger.append(extraction(key, 'G', 'pyradiomics', 'obs@primary', base))
        for alternative in run_e1.ALTERNATIVES[('pyradiomics', 'primary')][1:]:
            if alternative in ('I_lo', 'I_hi'):
                ledger.append(entry(key, 'X', 'extract_native', 'pyradiomics', alternative, None, 'not_attempted',
                                    'no_intensity_ambiguous_voxel_inside_bbox_U'))
                continue
            values = dict(base)
            if alternative == 'U':
                values = {name: base[name]+widths[name] for name in pyr_names}
                if i == 7:
                    values['original_shape_Nonfinite'] = math.nan
            if alternative in ('erosion', 'dilation'):
                values = {name: base[name]+(1. if alternative == 'erosion' else 2.) for name in pyr_names}
            ledger.append(extraction(key, 'X', 'pyradiomics', alternative, values))
    for i in range(2):
        key = f'mirp:fab_{i}:linear_1p5_mr'
        units.append({'unit_key': key, 'slot_id': key, 'arm': 'native', 'role': 'primary', 'engine': 'mirp',
                      'group': 'mirp|Fab_Heart|linear_1p5_mr', 'collection': 'Fab_Heart', 'workflow': 'linear_1p5_mr',
                      'input': {'kind': 'crop'}})
        ledger.append(entry(key, 'B', 'bounds', 'mirp', None, {'gate_passed': True, 'recomputed': {
            'ambiguous_intensity': {'exact_float32_midpoint_M3a': 3*i, 'straddle_M3b': 2, 'inside_nominal_roi': 4}}}))
        base = {name: 100.+i for name in mirp_names}
        ledger.append(extraction(key, 'G', 'mirp', 'obs@primary', base))
        for alternative in run_e1.ALTERNATIVES[('mirp', 'primary')][1:]:
            values = dict(base)
            if alternative == 'I_hi':
                values['stat_mean'] += 1e-7
                values['ivh_i10'] += .002
                if i == 0:
                    values['morph_moran_i'] += 1.
                    values['ih_max_fbn_n32'] += 1.
            ledger.append(extraction(key, 'X', 'mirp', alternative, values))
    key = 'pyradiomics:fab_nc:linear_1p5_ct'
    units.append({'unit_key': key, 'slot_id': key, 'arm': 'native', 'role': 'negative_control', 'engine': 'pyradiomics',
                  'group': 'pyradiomics|Fab_Lung|linear_1p5_ct', 'collection': 'Fab_Lung', 'workflow': 'linear_1p5_ct',
                  'input': {'kind': 'crop'}})
    ledger.append(entry(key, 'B', 'bounds', 'pyradiomics', None, {'gate_passed': True, 'negative_control_bounds': {
        'L_equals_U': True, 'no_ambiguous_intensity': True}}))
    ledger.append(entry(key, 'G', 'extract_native', 'pyradiomics', 'L@primary', {'valid': True, 'route_gate_passed': True,
                                                                                  'vector': None}))
    for v in range(41):
        for grid in ('isotropic_1mm',):
            key = f'anatomical:Fab_Spleen:vol_{v}:{grid}'
            role = 'control' if v == 0 else 'spread'
            units.append({'unit_key': key, 'slot_id': key, 'arm': 'anatomical', 'role': role, 'volume_id': f'vol_{v}',
                          'collection': 'Fab_Spleen', 'grid': grid, 'workflow': grid,
                          'frozen': {'sampling': {'ambiguous_roi_voxels': 10 if v == 0 else 0}}, 'input': {'kind': 'spleen'}})
            ledger.append(entry(key, 'R', 'regenerate', None, None, {'gate_passed': True, 'L_and_U_nonempty': True,
                                                                     'realised_voxels': 1500}))
            if role == 'control':
                for engine in run_e1.ENGINES:
                    ledger.append(entry(key, 'V', 'validity', engine, None, {'valid': True}, name=f'{key}#V:{engine}'))
            for engine in run_e1.ENGINES:
                if engine == 'pyradiomics' and v >= 25:
                    ledger.append(entry(key, 'X', 'extract_anatomical', engine, 'realised', None, 'timeout', 'worker_timeout',
                                        name=f'{key}#X:{engine}:realised'))
                    continue
                names = pyr_names[:2] if engine == 'pyradiomics' else mirp_names
                base = {name: 50.+v for name in names}
                ledger.append(extraction(key, 'X', engine, 'realised', base, 'extract_anatomical'))
                if role == 'control':
                    for alternative in run_e1.ALTERNATIVES[('anatomical', 'control')][1:]:
                        values = {name: base[name]+(.5 if alternative == 'U' else 0.) for name in names}
                        ledger.append(extraction(key, 'X', engine, alternative, values, 'extract_anatomical'))
    plan = {'units': units}
    gate_rows, e0b_ledgers = [], {'pyradiomics': {}, 'mirp': {}}
    slot = 0
    for engine, names in (('pyradiomics', pyr_names), ('mirp', mirp_names)):
        for i in range(12):
            if engine == 'pyradiomics':
                values = {name: spread[name][i] for name in names}
            else:
                values = {name: 32. if name == 'ih_max_fbn_n32' else float(i) for name in names}
            output = mapping(values) if engine == 'pyradiomics' else table(values)
            gate_row, ledger_row = e0b_slot(e0b_vectors, engine, slot, f'fab_{i}', 'Fab_Heart', 'linear_1p5_mr', output)
            gate_rows.append(gate_row)
            e0b_ledgers[engine][slot] = ledger_row
            slot += 1
    return {'plan': plan, 'ledger': ledger, 'vector_dir': vectors, 'e0b_gate': {'slots': gate_rows},
            'e0b_ledgers': e0b_ledgers, 'e0b_vector_dir': e0b_vectors, 'hashes': {'selftest': True}}


def launcher_study(analysis, launcher, folder):
    """Launcher outputs plus fabricated E0b-style spread units for the synthetic native groups."""
    plan = json.loads((launcher/'public'/'plan.json').read_text(encoding='utf-8'))
    ledger = [json.loads(line) for line in (launcher/'public'/'ledger.jsonl').read_text(encoding='utf-8').splitlines()]
    values, _ = analysis.extraction_values(plan, ledger, launcher/'private'/'vectors')
    folder.mkdir(parents=True)
    gate_rows, e0b_ledgers, slot = [], {'pyradiomics': {}, 'mirp': {}}, 0
    for unit in plan['units']:
        if unit['arm'] != 'native' or unit['role'] != 'primary':
            continue
        realised = values.get((unit['unit_key'], unit['engine'], 'obs'))
        if realised is None:
            continue
        for i in range(12):
            scaled = {name: (value*(1+.05*(i-6)) if math.isfinite(value) else value) for name, value in realised.items()}
            output = mapping(scaled) if unit['engine'] == 'pyradiomics' else table(scaled)
            gate_row, ledger_row = e0b_slot(folder, unit['engine'], slot, f'spread_{i}', unit['collection'],
                                            unit['workflow'], output)
            gate_rows.append(gate_row)
            e0b_ledgers[unit['engine']][slot] = ledger_row
            slot += 1
    return {'plan': plan, 'ledger': ledger, 'vector_dir': launcher/'private'/'vectors',
            'records_dir': launcher/'private'/'records', 'e0b_gate': {'slots': gate_rows},
            'e0b_ledgers': e0b_ledgers, 'e0b_vector_dir': folder, 'hashes': {'selftest': True}}


def scratch_problem(scratch, roots):
    """The self-test never writes into this repository (results/revision_2026_12/E1 included) or into REVPRIV/E1, the
    private folder of the real run (a folder there would make the real launch refuse to start)."""
    scratch = Path(scratch).resolve()
    private = (Path(roots['roots']['REVPRIV'])/run_e1.EXPERIMENT).resolve()
    if scratch == ROOT or ROOT in scratch.parents:
        return 'Use a scratch folder outside the repository.'
    if scratch == private or private in scratch.parents or scratch.name == run_e1.EXPERIMENT:
        return 'Use a scratch folder outside REVPRIV/E1, the private folder of the real E1 run.'
    return None


def scratch_checks():
    with tempfile.TemporaryDirectory() as folder:
        roots = {'roots': {'REVPRIV': folder}}
        check(scratch_problem(Path(folder)/'E1'/'selftest_x', roots) and scratch_problem(Path(folder)/'E1', roots) and
              scratch_problem(ROOT/'results'/'revision_2026_12'/'E1'/'x', roots) and
              scratch_problem(Path(folder)/'selftest'/'e1_x', roots) is None and not (Path(folder)/'E1').exists(),
              'self-test: a scratch folder inside REVPRIV/E1 or inside this repository is refused')


PARTS = {'pyradiomics': 'ENV_PYR', 'mirp': 'ENV_MIRP_B', 'oracle': 'ENV_ORACLE', 'launcher': 'ENV_TOOLS',
         'analysis': 'ENV_TOOLS'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--part', required=True, choices=[*PARTS, 'all', 'units-pyradiomics', 'units-mirp', 'units-oracle'])
    parser.add_argument('--scratch', type=Path)
    parser.add_argument('--roots', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT/'scripts'))
    if args.part.startswith('units-'):
        make_units(args.part.removeprefix('units-'), args.output)
        return
    if args.scratch is None or args.roots is None:
        raise SystemExit('Give --scratch and --roots (the roots manifest locates REVPRIV/E1, which the self-test never uses).')
    args.roots = args.roots.resolve()  # each part runs with the scratch folder as its working directory
    scratch = args.scratch.resolve()
    problem = scratch_problem(scratch, json.loads(args.roots.read_text(encoding='utf-8')))
    if problem:
        raise SystemExit(problem)
    if args.part == 'all':
        if scratch.exists():
            raise SystemExit('Use a new scratch folder.')
        scratch.mkdir(parents=True)
        roots = json.loads(args.roots.read_text(encoding='utf-8'))
        outcomes = {}
        for part, environment in PARTS.items():
            command = [str(roots['environments'][environment]), '-I', '-B', '-X', 'utf8', str(Path(__file__)),
                       '--part', part, '--scratch', str(scratch), '--roots', str(args.roots)]
            started = time.perf_counter()
            process = subprocess.run(command, cwd=scratch, env=child_environment(), capture_output=True, text=True,
                                     encoding='utf-8', errors='replace')
            (scratch/f'{part}.log').write_text(process.stdout+process.stderr, encoding='utf-8')
            lines = [line for line in process.stdout.splitlines() if line.startswith(('ok  ', 'FAIL', '--  '))]
            outcomes[part] = {'environment': environment, 'exit_code': process.returncode,
                              'checks_passed': sum(line.startswith('ok  ') for line in lines),
                              'checks_failed': sum(line.startswith('FAIL') for line in lines),
                              'seconds': round(time.perf_counter()-started, 1)}
            print(f"== {part} ({environment}): exit {process.returncode}, {outcomes[part]['checks_passed']} checks passed, "
                  f"{outcomes[part]['checks_failed']} failed, {outcomes[part]['seconds']} s", flush=True)
            for line in lines:
                print('   '+line)
        (scratch/'selftest_summary.json').write_text(json.dumps(outcomes, indent=1)+'\n', encoding='utf-8')
        if any(value['exit_code'] or value['checks_failed'] for value in outcomes.values()):
            raise SystemExit('SELFTEST FAILED')
        print('SELFTEST PASSED (all parts)')
        return
    scratch.mkdir(parents=True, exist_ok=True)
    if args.part == 'pyradiomics':
        pyradiomics_part()
    elif args.part == 'mirp':
        mirp_part()
    elif args.part == 'oracle':
        oracle_part(scratch)
    elif args.part == 'launcher':
        launcher_part(scratch, args.roots)
    else:
        analysis_part(scratch)
    print(f'SELFTEST PASSED ({args.part}): {sum(ok for ok, _ in RESULTS)} checks')


if __name__ == '__main__':
    main()
