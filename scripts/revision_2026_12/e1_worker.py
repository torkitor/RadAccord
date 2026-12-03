"""E1 worker: one planned item of the E1 plan, in a fresh process (REVISION_PROTOCOL.md Sections 1.5 and 6.1-6.3).

run_e1.py starts one worker per planned item in the item's environment, with one native thread and a 300 s
timeout. Before any work the worker verifies the plan SHA-256 recorded by the launcher and that the E1 code it
imports (this file, bounds.py, challenge_bounds.py, run_e1.py, revision_harness.py) and the inventory probe text
have exactly the SHA-256 values the plan binds (the committed files checked by the launcher's preflight; hashed
before the imports and again at the gate, Section 1.4). It then verifies, as the revision harness does: the
private roots manifest SHA-256 bound in the revision freeze, the evaluated checker files (Section 1.2), the
environment inventory against the revision freeze (Section 1.3), and that radaccord and the frozen study
scripts are imported from this repository. Item kinds:
  bounds              native slot (Section 6.2): retained source and its frame hashes, re-derived declaration,
                      analyse(), the bounds gate, L, U, M_nom, lo/hi, the 20 seeded draws; arrays kept privately
  extract_native      native slot (Section 6.3), one extraction of one alternative:
                        PyRadiomics primary route: getMask and resampleImage exactly as inside loadImage, frame
                        hashes against loaded_input.observed, then the frozen configuration without interpolator
                        and resampledPixelSpacing on (resampled image, alternative mask); PyRadiomics recomputes
                        its own bounding box and crop;
                        PyRadiomics fallback route: the alternative substituted at the loadImage return inside
                        the workflow's own frozen configuration;
                        MIRP: the frozen instance-level dispatch hook of tests/test_mirp.py on
                        workflow._compute_radiomics_features(image, mask): deep copy, set the ambiguous voxels
                        (or the mask, for erosion and dilation), delegate to the native function; I_nom sets the
                        amb_int voxels to their nominal stored values and keeps every other voxel
                        (run_e1.I_NOM_DEFINITION)
  regenerate          anatomical candidate (Section 6.1): frozen producer, regeneration and witness gates, L, U,
                      M_nom, 20 random masks, erosion and dilation, NIfTI files re-read bit for bit
  validity            anatomical control: each engine's native ROI validity check of L and U
  extract_anatomical  anatomical candidate: one extraction with the frozen identity CT configuration
Each worker writes one private record (it may hold paths; the launcher publishes only its path-free part)
and, for an extraction, one private vector file with the complete native output in the lossless form of
revision_harness.native_output_payload. Exception texts are not written to records; tracebacks go to the
private log only. A worker whose E1 code cannot be imported, or whose record cannot be serialised, still
writes a minimal failure record with its reason code. A code difference found at either code check is
reported as worker_code_differs:<files>, on which the launcher starts no further worker.

    python -I -B -X utf8 e1_worker.py --plan P --plan-sha256 H --item ID --context C --result R
"""
import os

for _variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                  'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS'):
    os.environ[_variable] = '1'

import argparse  # noqa: E402
from copy import deepcopy  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import traceback  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# The E1 code this worker imports; the plan binds the SHA-256 of each file (run_e1.code_identity).
WORKER_CODE = ('e1_worker.py', 'bounds.py', 'challenge_bounds.py', 'run_e1.py', 'revision_harness.py')


def code_sha256():
    out = {}
    for name in WORKER_CODE:
        try:
            out[name] = hashlib.sha256((HERE/name).read_bytes()).hexdigest()
        except OSError:
            out[name] = None
    return out


CODE_SHA256_BEFORE_IMPORT = code_sha256()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
try:
    import revision_harness as harness  # noqa: E402  (inserts ROOT and ROOT/scripts; one SimpleITK thread)
    import bounds  # noqa: E402  (verifies the Appendix A function text at import)
    import challenge_bounds  # noqa: E402,F401  (imported here so that the gated hashes cover the code that runs)
    import run_e1  # noqa: E402
    IMPORT_FAILURE = None
except Exception as _error:  # noqa: BLE001  (a file caught mid-edit must still leave a failure record)
    harness = bounds = run_e1 = None
    IMPORT_FAILURE = type(_error).__name__
import numpy as np  # noqa: E402

VECTOR_SCHEMA = 'radaccord-revision-e1-vector-1'
RECORD_SCHEMA = 'radaccord-revision-e1-worker-record-1'
PARTIAL = {}  # gate observations made before a failure; attached to the failure record


class GateFailure(Exception):
    """A worker gate failed; the item is recorded as failed with the gate named."""


class NotConstructible(Exception):
    """The alternative cannot be constructed (for example an empty mask)."""


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def environment_gate(name):
    """Section 1.3: the interpreter's inventory, re-recorded with the freeze probe, equals the freeze value."""
    freeze = harness.revision_freeze_record(harness.REVISION_FREEZE)
    expected = freeze['environment_inventories_at_freeze'][name]
    with tempfile.TemporaryDirectory(prefix='radaccord_inventory_') as cwd:
        process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-c', harness.INVENTORY_PROBE], cwd=cwd,
                                 check=True, capture_output=True, text=True, encoding='utf-8')
    observed = json.loads(process.stdout)
    return {'environment': name, 'python': observed['python'], 'n_packages': observed['n_packages'],
            'inventory_sha256': observed['inventory_sha256'],
            'probe_sha256': hashlib.sha256(harness.INVENTORY_PROBE.encode('utf-8')).hexdigest(),
            'equal_to_freeze': observed['python'] == expected['python']
                               and observed['inventory_sha256'] == expected['inventory_sha256']}


def module_inside(module, directory):
    path = Path(module.__file__).resolve()
    inside = directory in path.parents
    return {'inside': inside, 'relative_path': path.relative_to(ROOT).as_posix() if inside else None}


def code_gate(plan):
    """Section 1.4: the E1 code this worker imported equals the code bound in the plan (the committed files the launcher's
    preflight checked). Each file is hashed before the imports and again now; both must equal the plan's value, so a file
    edited during the run fails the gate with its name instead of running silently or crashing the item."""
    identity = plan.get('code') or {}
    expected = identity.get('worker_code_sha256') or {}
    now_sha = code_sha256()
    differs = sorted(name for name in WORKER_CODE
                     if not (expected.get(name) and CODE_SHA256_BEFORE_IMPORT[name] == now_sha[name] == expected[name]))
    probe = hashlib.sha256(harness.INVENTORY_PROBE.encode('utf-8')).hexdigest() if harness is not None else None
    probe_equal = probe is not None and probe == identity.get('inventory_probe_sha256')
    return {'expected': expected, 'before_import': CODE_SHA256_BEFORE_IMPORT, 'at_gate': now_sha, 'differs': differs,
            'inventory_probe_sha256': probe, 'inventory_probe_equal_plan': probe_equal,
            'passed': bool(expected) and not differs and probe_equal}


def worker_gates(plan, item, roots_path):
    freeze = harness.revision_freeze_record(harness.REVISION_FREEZE)
    gates = {'roots_manifest_sha256_frozen': sha256_file(roots_path) == freeze['private_roots_manifest']['sha256']}
    try:
        gates['checker'] = harness.checker_hash_gate(harness.REVISION_FREEZE)
    except ValueError:
        gates['checker'] = {'all_equal': False}
    gates['environment'] = environment_gate(item['environment'])
    try:
        imports = harness.import_locations()
        imports_ok = all(value['inside_repository'] for value in imports.values())
    except ValueError:
        imports, imports_ok = {}, False
    import radaccord
    modules = {'radaccord': module_inside(radaccord, ROOT), 'bounds': module_inside(bounds, HERE),
               'revision_harness': module_inside(harness, HERE)}
    frozen = {'run_native_study': sha256_file(ROOT/'scripts'/'run_native_study.py')
                                  == plan['frozen_inputs']['run_native_study']['sha256']}
    if item['arm'] == 'anatomical' and item['kind'] == 'regenerate':
        import challenge_bounds
        rss, sc = challenge_bounds.frozen_modules()
        import physical_contracts
        import radaccord_sampling
        modules.update(challenge_bounds=module_inside(challenge_bounds, HERE), run_sampling_study=module_inside(rss, ROOT),
                       sampling_contracts=module_inside(sc, ROOT), physical_contracts=module_inside(physical_contracts, ROOT),
                       radaccord_sampling=module_inside(radaccord_sampling, ROOT))
        frozen['run_sampling_study'] = sha256_file(ROOT/'scripts'/'run_sampling_study.py') \
            == plan['frozen_inputs']['run_sampling_study']['sha256']
    gates['imports'] = {'harness_locations': imports, 'modules': modules,
                        'all_inside': imports_ok and all(value['inside'] for value in modules.values())}
    gates['frozen_scripts_equal_appendix_c1'] = frozen
    gates['code'] = code_gate(plan)
    gates['code_sha256'] = gates['code']['at_gate']
    gates['analyse_text_sha256'] = bounds.analyse_text_sha256()
    gates['passed'] = bool(gates['roots_manifest_sha256_frozen'] and gates['checker'].get('all_equal')
                           and gates['environment']['equal_to_freeze'] and gates['imports']['all_inside']
                           and all(frozen.values()) and gates['analyse_text_sha256'] == bounds.ANALYSE_TEXT_SHA256
                           and gates['code']['passed'])
    return gates


# Inputs. Study plans hold frozen crops and Spleen volumes; synthetic inputs serve the self-test only.

def synthetic_pair(spec):
    """Deterministic synthetic crop (self-test only): smooth field with noise, ellipsoid ROI, float32 image."""
    import SimpleITK as sitk
    generator = np.random.default_rng(spec['seed'])
    shape = tuple(int(n) for n in spec['shape'])
    x, y, z = np.meshgrid(*(np.arange(n, dtype=float) for n in shape), indexing='ij')
    centre = (np.asarray(shape)-1)/2+np.asarray(spec.get('centre_offset', (0., 0., 0.)))
    radii = np.asarray(spec['radii'], dtype=float)
    q = ((x-centre[0])/radii[0])**2+((y-centre[1])/radii[1])**2+((z-centre[2])/radii[2])**2
    mask = (q < 1).astype(np.uint8)
    data = (spec['base']+spec['amplitude']*np.sin(.37*x+.21*y)*np.cos(.29*z)+spec['gradient']*(x-2.*y+.5*z)
            + generator.normal(0., spec['noise'], shape))
    if spec.get('integral'):
        data = np.round(data)
    image = sitk.GetImageFromArray(np.ascontiguousarray(data.astype(np.float32).transpose(2, 1, 0)))
    image.SetSpacing([float(s) for s in spec['spacing']])
    image.SetOrigin([float(o) for o in spec['origin']])
    labels = sitk.GetImageFromArray(np.ascontiguousarray(mask.transpose(2, 1, 0)))
    labels.CopyInformation(image)
    return image, labels


def synthetic_volume(spec, frame_class):
    """Deterministic synthetic CT volume (self-test only) as a Frame of the frozen producer module."""
    generator = np.random.default_rng(spec['seed'])
    shape = tuple(int(n) for n in spec['shape'])
    x, y, z = np.meshgrid(*(np.arange(n, dtype=float) for n in shape), indexing='ij')
    centre = (np.asarray(shape)-1)/2
    radii = np.asarray(spec['radii'], dtype=float)
    q = ((x-centre[0])/radii[0])**2+((y-centre[1])/radii[1])**2+((z-centre[2])/radii[2])**2
    data = np.round(40.+60.*np.exp(-q)+8.*np.sin(.4*x)*np.cos(.3*y)+generator.normal(0., 6., shape))
    affine = np.diag([-float(spec['spacing'][0]), -float(spec['spacing'][1]), float(spec['spacing'][2]), 1.])
    affine[:3, 3] = spec['origin']
    return frame_class(data.astype(np.float64), (q < 1).astype(np.int16), affine).validate()


def load_native_pair(plan, unit, roots):
    import SimpleITK as sitk
    spec = unit['input']
    if spec['kind'] == 'synthetic':
        return synthetic_pair(spec), {}
    if spec['kind'] != 'crop':
        raise GateFailure('unsupported_input_kind')
    manifest = Path(roots['roots']['PRIV'])/'cropped_inputs.json'
    if sha256_file(manifest) != plan['private_manifest_sha256']:
        raise GateFailure('private_manifest_differs')
    locations = json.loads(manifest.read_text(encoding='utf-8'))[spec['id']]
    paths = [Path(locations[key]) for key in ('image', 'mask')]
    if [sha256_file(path) for path in paths] != [spec['image_sha256'], spec['mask_sha256']]:
        raise GateFailure('input_hash_differs')
    return tuple(sitk.ReadImage(str(path)) for path in paths), {'image': str(paths[0]), 'mask': str(paths[1])}


def load_volume(unit, roots, rss):
    spec = unit['input']
    if spec['kind'] == 'synthetic_volume':
        return synthetic_volume(spec, rss.Frame), {}
    if spec['kind'] != 'spleen':
        raise GateFailure('unsupported_input_kind')
    root = Path(roots['roots']['UPG'])/'Task09_Spleen'
    if sha256_file(root/'dataset.json') != spec['dataset_json_sha256']:
        raise GateFailure('dataset_json_differs')
    paths = [root/spec['image'], root/spec['label']]
    if [sha256_file(path) for path in paths] != [spec['image_sha256'], spec['label_sha256']]:
        raise GateFailure('input_hash_differs')
    source, provenance = rss.load_clinical(root, {'image': spec['image'], 'label': spec['label']})
    return source, {'image': str(paths[0]), 'label': str(paths[1])}


# Alternatives.

def base_alternative(name):
    return name.split('@')[0]


def image_failure(error):
    """Reason code for an admissible image that bounds.drawn_image refused to build."""
    return 'admissible_value_not_representable' if 'not representable' in str(error) else \
        'admissible_image_not_constructed'


def native_alternative(name, image_xyz, mask_xyz, arrays, engine):
    """(image, mask) of one native alternative on the declared grid; XYZ arrays."""
    if image_xyz.shape != tuple(arrays['L'].shape):
        raise GateFailure('alternative_grid_differs_from_declaration')
    if name == 'obs':
        return image_xyz.copy(), mask_xyz.copy()
    if name in ('L', 'U', 'M_nom'):
        return image_xyz.copy(), arrays[name].astype(bool)
    if name in ('I_lo', 'I_hi', 'I_nom'):
        # Section 6.3: only the ambiguous (amb_int) voxels take the alternative value; every other voxel keeps its
        # realised value. I_nom uses the nominal stored value (analyse() F['nominal_value'], the declared output cast).
        endpoint = {'I_lo': arrays['lo'], 'I_hi': arrays['hi'], 'I_nom': arrays['nominal_value']}[name]
        try:
            return bounds.endpoint_image(image_xyz, arrays['amb_int'], endpoint), mask_xyz.copy()
        except ValueError as error:
            raise GateFailure(image_failure(error)) from error
    if name.startswith('R') and name[1:].isdigit():
        k = int(name[1:])
        try:
            image = bounds.drawn_image(image_xyz, arrays['amb_int'], arrays['lo'], arrays['hi'],
                                       arrays['draws_intensity'][k-1])
        except ValueError as error:
            raise GateFailure(image_failure(error)) from error
        if engine == 'mirp':
            return image, mask_xyz.copy()
        return image, bounds.drawn_mask(arrays['L'], arrays['amb_roi'], arrays['draws_membership'][k-1])
    if name == 'erosion':
        return image_xyz.copy(), bounds.erode6(mask_xyz)
    if name == 'dilation':
        return image_xyz.copy(), bounds.dilate6(mask_xyz)
    raise GateFailure('unknown_alternative')


def describe_alternative(image_xyz, mask_xyz, new_image, new_mask, arrays):
    changed = new_image.astype(float) != image_xyz.astype(float)
    ambiguous = np.asarray(arrays['amb_int'], dtype=bool)
    return {'roi_voxels': int(np.count_nonzero(new_mask)),
            'changed_roi_voxels': int(np.count_nonzero(new_mask != mask_xyz)),
            'changed_intensity_voxels': int(np.count_nonzero(changed)),
            'changed_intensity_voxels_outside_amb_int': int(np.count_nonzero(changed & ~ambiguous))}


def unsupported(encoded):
    """True where revision_harness.encode_value kept a value only as a repr (for example a complex number)."""
    if isinstance(encoded, dict):
        return 'unsupported_type' in encoded or unsupported(encoded.get('values'))
    if isinstance(encoded, list):
        return any(unsupported(value) for value in encoded)
    return False


def store_vector(directories, item, unit, features):
    """Keep the complete native output privately (lossless form of the revision harness).

    A value that is not a real number (PyRadiomics 3.0.1 returns complex shape values when the ROI covariance
    has degenerate eigenvalues) is kept by its repr and listed; the frozen feature_digest is then undefined
    and the analysis treats such entries as nonfinite.
    """
    from radaccord.evidence import feature_digest
    output = harness.native_output_payload(features)
    payload = {'schema': VECTOR_SCHEMA, 'protocol_id': run_e1.PROTOCOL_ID, 'item': item['item'],
               'index': item['index'], 'unit_key': unit['unit_key'], 'engine': item['engine'],
               'alternative': item['alternative'], 'output': output}
    data = (json.dumps(payload, separators=(',', ':'), allow_nan=False)+'\n').encode('utf-8')
    target = Path(directories['vectors'])/f"{item['index']:05d}.json"
    temporary = target.with_suffix('.tmp')
    temporary.write_bytes(data)
    replace_with_retry(temporary, target)
    stored = json.loads(target.read_bytes().decode('utf-8'))
    if output['kind'] == 'mapping':
        nonreal = [key for key, value in output['entries'] if unsupported(value)]
    else:
        nonreal = [name for name, value in zip(output['columns'], output['rows'][0]) if unsupported(value)]
    try:
        if hasattr(features, 'select_dtypes'):
            numeric = features.select_dtypes(include=np.number)
            digest = feature_digest({str(column): numeric[column].iloc[0] for column in numeric})
        else:
            digest = feature_digest(features)
    except TypeError:
        digest = None
    stored_digest_equal = harness.payload_digest(stored['output']) == digest if digest is not None else None
    return {'file': target.name, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
            'digest': digest, 'stored_digest_equal': stored_digest_equal, 'nonreal_entries': nonreal,
            'stored_equal': stored['output'] == json.loads(json.dumps(output, allow_nan=False)) and
                            stored_digest_equal is not False,
            'entries': len(output['entries']) if output['kind'] == 'mapping' else len(output['columns'])}, \
        str(target)


def dependency(context, plan, stage):
    for name, value in context['dependencies'].items():
        item = next(entry for entry in plan['items'] if entry['item'] == name)
        if item['stage'] == stage and value['record'] is not None:
            return item, value['record']
    raise GateFailure(f'missing_dependency_{stage}')


# Bounds (native).

def run_bounds(plan, item, unit, context, roots, directories):
    from radaccord import numerics, operators
    from radaccord.evidence import frame_record, json_value
    pair, private = load_native_pair(plan, unit, roots)
    frozen = unit['frozen']
    if unit['engine'] == 'pyradiomics':
        source = bounds.pyradiomics_source(*pair)
        rederived = bounds.pyradiomics_declaration(source, unit['config'])
    else:
        source, settings, retained = bounds.mirp_source(pair, unit['modality'], unit['input_id'], unit['config'])
        rederived = bounds.mirp_declaration(source, settings, retained)
    source_equal = bounds.frame_matches(frame_record(source), frozen['source'])
    declaration_equal = bounds.canonical_equal(rederived, frozen['declaration'])
    spec = deepcopy(frozen['declaration'])
    p, A, F, meta = bounds.analyse(operators, numerics, source, spec)
    arrays = bounds.admissible_arrays(A, F)
    recorded = {name: {key: values[key] for key in ('ambiguous_roi_voxels', 'ambiguous_intensity_voxels')}
                for name, values in frozen['recorded_checkpoints'].items()}
    summary = bounds.summarise(arrays, recorded)
    counts_equal = all(all(values.values()) for values in summary['counts_equal_recorded'].values())
    result = {'engine': unit['engine'], 'role': unit['role'], 'source_frame_equal': source_equal,
              'declaration_equal': declaration_equal, 'recomputed': summary, 'counts_equal_recorded': counts_equal,
              'meta': json_value(meta), 'analyse_text_sha256': bounds.analyse_text_sha256()}
    gate = all(source_equal.values()) and declaration_equal and counts_equal
    if unit['role'] == 'negative_control':
        control = {'L_equals_U': bool(np.array_equal(arrays['L'], arrays['U'])),
                   'no_ambiguous_intensity': summary['counts']['ambiguous_intensity_voxels'] == 0}
        result['negative_control_bounds'] = control
        gate = gate and all(control.values())
    if unit['engine'] == 'pyradiomics':
        stored = frozen.get('feature_declaration')
        result['crop_coverage'] = {name: bounds.crop_coverage(operators, source, spec, box,
                                                              stored if name == 'nominal' else None)
                                   for name, box in summary['bbox'].items()}
        result['crop_dependent_agrees_appendix_b1'] = None if unit['b1_crop_dependent'] is None else \
            summary['crop_dependent'] == unit['b1_crop_dependent']
    result['intensity_alternatives_apply'] = summary['ambiguous_intensity']['inside_bbox_U'] > 0
    membership, intensity, seeds = bounds.random_draws(unit['slot_id'], summary['counts']['ambiguous_roi_voxels'],
                                                       summary['counts']['ambiguous_intensity_voxels'])
    result['draws'] = {'K': bounds.K_DRAWS, 'slot_id': unit['slot_id'], 'seeds': seeds,
                       'membership_inside': membership.sum(axis=1).tolist(),
                       'intensity_hi': intensity.sum(axis=1).tolist()}
    stored_arrays = {key: arrays[key] for key in ('L', 'U', 'M_nom', 'amb_roi', 'amb_int', 'lo', 'hi', 'nominal_value')}
    stored_arrays.update(draws_membership=membership, draws_intensity=intensity)
    path = Path(directories['artifacts'])/f"{item['index']:05d}_bounds.npz"
    result['arrays'] = {'file': path.name, 'sha256': bounds.save_arrays(path, stored_arrays),
                        'schema': bounds.ARRAY_SCHEMA}
    result['gate_passed'] = bool(gate)
    return result, {'arrays_path': str(path), **private}


# Native extraction.

def pyradiomics_resampled(pair, config, settings):
    """getMask then resampleImage, as inside featureextractor.loadImage (Section 6.3 step 1)."""
    from radiomics import imageoperations
    if settings['padDistance'] != 5 or settings['label'] != 1:
        raise GateFailure('unexpected_resampling_settings')
    image, mask = pair
    loaded_mask = imageoperations.getMask(mask, **settings)
    return imageoperations.resampleImage(image, loaded_mask,
                                         resampledPixelSpacing=list(config['setting']['resampledPixelSpacing']),
                                         interpolator=config['setting']['interpolator'],
                                         padDistance=settings['padDistance'], label=settings['label'])


def sitk_pair(image_xyz, mask_xyz, reference_image, reference_mask):
    import SimpleITK as sitk
    image = sitk.GetImageFromArray(np.ascontiguousarray(np.asarray(image_xyz).transpose(2, 1, 0)))
    image.CopyInformation(reference_image)
    mask_dtype = sitk.GetArrayFromImage(reference_mask).dtype
    mask = sitk.GetImageFromArray(np.ascontiguousarray(np.asarray(mask_xyz).transpose(2, 1, 0)).astype(mask_dtype))
    mask.CopyInformation(reference_mask)
    if image.GetPixelID() != reference_image.GetPixelID() or mask.GetPixelID() != reference_mask.GetPixelID():
        raise GateFailure('alternative_pixel_type_differs')
    return image, mask


def extract_pyradiomics(plan, item, unit, arrays, route, pair, state):
    from radiomics.featureextractor import RadiomicsFeatureExtractor
    from radaccord.evidence import frame_from_sitk, frame_record
    config = unit['config']
    alternative = base_alternative(item['alternative'])
    recorded = unit['frozen']['observed']

    def substitute(observed_image, observed_mask):
        observed = frame_from_sitk(observed_image, observed_mask, 1)
        state['frame_gate'] = bounds.frame_matches(frame_record(observed), recorded)
        image_xyz, mask_xyz = np.array(observed.data), np.asarray(observed.mask == 1)
        state['containment_holds'] = bounds.contained(arrays['L'], mask_xyz, arrays['U'])
        state['L_equals_realised'] = bool(np.array_equal(arrays['L'], mask_xyz))
        new_image, new_mask = native_alternative(alternative, image_xyz, mask_xyz, arrays, 'pyradiomics')
        state['alternative'] = describe_alternative(image_xyz, mask_xyz, new_image, new_mask, arrays)
        if not np.any(new_mask):
            raise NotConstructible('alternative_mask_empty')
        alt_image, alt_mask = sitk_pair(new_image, new_mask, observed_image, observed_mask)
        state['alternative_input'] = frame_record(frame_from_sitk(alt_image, alt_mask, 1))
        return alt_image, alt_mask

    if route == 'primary':
        settings = bounds.pyradiomics_settings(config)
        resampled_image, resampled_mask = pyradiomics_resampled(pair, config, settings)
        alt_image, alt_mask = substitute(resampled_image, resampled_mask)
        reduced = deepcopy(config)
        reduced['setting'] = {key: value for key, value in reduced['setting'].items()
                              if key not in ('interpolator', 'resampledPixelSpacing')}
        state['extraction_configuration'] = reduced
        native = RadiomicsFeatureExtractor(reduced).execute(alt_image, alt_mask, label=1)
    elif route == 'fallback':
        class SubstitutingExtractor(RadiomicsFeatureExtractor):
            def loadImage(self, *args, **kwargs):
                observed_image, observed_mask = super().loadImage(*args, **kwargs)
                state['load_image_calls'] = state.get('load_image_calls', 0)+1
                return substitute(observed_image, observed_mask)

        state['extraction_configuration'] = deepcopy(config)
        native = SubstitutingExtractor(deepcopy(config)).execute(*(type(image)(image) for image in pair), label=1)
        if state.get('load_image_calls') != 1:
            raise GateFailure('load_image_not_observed_once')
    else:
        raise GateFailure('unknown_route')
    return {key: value for key, value in native.items() if not key.startswith('diagnostics_')}


def extract_mirp(plan, item, unit, arrays, pair, state):
    from unittest.mock import patch
    from mirp import extract_features_and_images
    from mirp._workflows.standardWorkflow import StandardWorkflow
    from radaccord.evidence import frame_record
    from radaccord.mirp import _frame
    from run_native_study import mirp_objects
    alternative = base_alternative(item['alternative'])
    recorded = unit['frozen']['observed']
    image, mask = mirp_objects(pair, unit['modality'], unit['input_id'])
    original = StandardWorkflow.standard_extraction
    state['dispatch_calls'] = 0

    def altered(workflow, **kwargs):
        compute = workflow._compute_radiomics_features

        def substituted_argument(image, mask):
            state['dispatch_calls'] += 1
            observed = _frame(image, mask.roi)
            observed_record = frame_record(observed)
            state['frame_gate'] = bounds.frame_matches(observed_record, recorded)
            state['feature_roi_agreement'] = {
                name: getattr(mask, name) is not None and frame_record(_frame(image, getattr(mask, name)))[
                    'selected_roi_sha256'] == observed_record['selected_roi_sha256']
                for name in ('roi_intensity', 'roi_morphology')}
            image_xyz, mask_xyz = np.array(observed.data), np.asarray(observed.mask == observed.label)
            state['containment_holds'] = bounds.contained(arrays['L'], mask_xyz, arrays['U'])
            state['L_equals_realised'] = bool(np.array_equal(arrays['L'], mask_xyz))
            new_image, new_mask = native_alternative(alternative, image_xyz, mask_xyz, arrays, 'mirp')
            state['alternative'] = describe_alternative(image_xyz, mask_xyz, new_image, new_mask, arrays)
            if not np.any(new_mask):
                raise NotConstructible('alternative_mask_empty')
            grid = image.get_voxel_grid()
            altered_image = deepcopy(image)
            altered_image.set_voxel_grid(np.ascontiguousarray(new_image.transpose(2, 1, 0)).astype(grid.dtype, copy=False))
            altered_mask = mask
            state['mask_substituted'] = not np.array_equal(new_mask, mask_xyz)
            if state['mask_substituted']:
                altered_mask = deepcopy(mask)
                grid_mask = np.ascontiguousarray(new_mask.transpose(2, 1, 0))
                for name in ('roi', 'roi_intensity', 'roi_morphology'):
                    component = getattr(altered_mask, name)
                    if component is None:
                        raise GateFailure('mask_component_missing')
                    component.set_voxel_grid(grid_mask.copy())
            state['alternative_input'] = frame_record(_frame(altered_image, altered_mask.roi))
            yield from compute(image=altered_image, mask=altered_mask)

        workflow._compute_radiomics_features = substituted_argument
        try:
            return original(workflow, **kwargs)
        finally:
            workflow._compute_radiomics_features = compute

    with patch.object(StandardWorkflow, 'standard_extraction', altered):
        result = extract_features_and_images(image=deepcopy(image), mask=deepcopy(mask), **deepcopy(unit['config']),
                                             export_features=True, export_images=True, write_features=False,
                                             write_images=False, image_export_format='native')
    if len(result) != 1:
        raise GateFailure('multiple_native_workflows')
    return result[0][0]


def table_record(table):
    from radaccord.mirp import _tables_record
    return _tables_record([table])[0]


def run_extract_native(plan, item, unit, context, roots, directories):
    from radaccord.evidence import feature_digest
    bounds_item, bounds_record = dependency(context, plan, 'B')
    arrays = bounds.load_arrays(bounds_record['private']['arrays_path'], bounds_record['result']['arrays']['sha256'])
    pair, private = load_native_pair(plan, unit, roots)
    route = context['route']
    state = PARTIAL
    result = {'engine': unit['engine'], 'role': unit['role'], 'alternative': item['alternative'], 'route': route,
              'gate_item': item['gate']}
    if unit['engine'] == 'pyradiomics':
        features = extract_pyradiomics(plan, item, unit, arrays, route, pair, state)
    else:
        features = extract_mirp(plan, item, unit, arrays, pair, state)
    result.update({key: value for key, value in state.items()})
    if unit['engine'] == 'mirp' and state.get('dispatch_calls') != 1:
        raise GateFailure('single_dispatch_not_observed')
    vector, vector_path = store_vector(directories, item, unit, features)
    result['vector'] = vector
    result['frame_gate_passed'] = bool(state.get('frame_gate')) and all(state['frame_gate'].values())
    frozen = unit['frozen']
    if unit['engine'] == 'mirp':
        result['table'] = table_record(features)
        result['feature_roi_agreement_passed'] = all(state.get('feature_roi_agreement', {}).values())
    if item['gate']:
        identity = {'values_digest_equal_frozen': vector['digest'] == frozen['baseline_values']}
        if unit['engine'] == 'pyradiomics':
            identity['report_digest_equal_frozen'] = feature_digest(features) == frozen['feature_values']
        else:
            table = result['table']
            identity['table_equal_frozen'] = all(table.get(key) == frozen['feature_table'].get(key)
                                                 for key in ('sha256', 'rows', 'columns'))
            identity['dispatch_input_equal_frozen'] = result['frame_gate_passed']
        result['identity'] = identity
        result['route_gate_passed'] = bool(result['frame_gate_passed'] and all(identity.values())
                                           and vector['stored_digest_equal'])
        if unit['role'] == 'negative_control':
            result['negative_control_width_zero'] = result['route_gate_passed']
    result['valid'] = bool(result['frame_gate_passed'] and vector['stored_equal']
                           and (unit['engine'] == 'pyradiomics' or result['feature_roi_agreement_passed']))
    return result, {'vector_path': vector_path, **private}


# Anatomical arm.

def run_regenerate(plan, item, unit, context, roots, directories):
    import challenge_bounds
    from radaccord.evidence import array_digest
    rss, sc = challenge_bounds.frozen_modules()
    sitk = rss.sitk
    source, private = load_volume(unit, roots, rss)
    regenerated = challenge_bounds.regenerate(rss, source, unit['grid'])
    arrays, counts, witness = challenge_bounds.witness_arrays(sc, regenerated['working'], regenerated['candidate'],
                                                              regenerated['spec'])
    frozen = unit['frozen']
    regeneration = challenge_bounds.regeneration_gate(regenerated, frozen)
    witness_gate = challenge_bounds.witness_gate(counts, witness, arrays, frozen)
    realised = arrays['realised_roi']
    result = {'role': unit['role'], 'grid': unit['grid'], 'regeneration_gate': regeneration,
              'witness_gate': witness_gate, 'counts': counts, 'frozen_witness': witness,
              'moments': regenerated['moments'], 'crop_start': regenerated['crop_start'],
              'crop_size': regenerated['crop_size'],
              'bbox': {'L': bounds.bbox(arrays['L']), 'nominal': bounds.bbox(arrays['nominal_roi']),
                       'U': bounds.bbox(arrays['U']), 'realised': bounds.bbox(realised)},
              'L_voxels': int(np.count_nonzero(arrays['L'])), 'U_voxels': int(np.count_nonzero(arrays['U'])),
              'realised_voxels': int(np.count_nonzero(realised)),
              'realised_equals_nominal': bool(np.array_equal(realised, arrays['nominal_roi']))}
    result['crop_dependent'] = result['bbox']['L'] != result['bbox']['U']
    result['L_and_U_nonempty'] = result['L_voxels'] > 0 and result['U_voxels'] > 0
    folder = Path(directories['anatomical'])/f"{item['index']:05d}"
    folder.mkdir(parents=True, exist_ok=False)
    pair = regenerated['pair']
    files = {'candidate_image': challenge_bounds.write_checked(sitk, pair[0], folder/'candidate_image.nii.gz', array_digest),
             'mask_realised': challenge_bounds.write_checked(sitk, pair[1], folder/'mask_realised.nii.gz', array_digest)}
    if unit['role'] == 'control':
        masks = {'L': arrays['L'], 'U': arrays['U'], 'M_nom': arrays['nominal_roi'],
                 'erosion': bounds.erode6(realised), 'dilation': bounds.dilate6(realised)}
        membership, intensity, seeds = bounds.random_draws(unit['slot_id'], counts['ambiguous_roi_voxels'], 0)
        for k in range(1, bounds.K_DRAWS+1):
            masks[f'R{k:02d}'] = bounds.drawn_mask(arrays['L'], arrays['amb_roi'], membership[k-1])
        result['draws'] = {'K': bounds.K_DRAWS, 'slot_id': unit['slot_id'], 'seeds': seeds,
                           'membership_inside': membership.sum(axis=1).tolist()}
        result['positive_control_changed_voxels'] = {
            name: int(np.count_nonzero(masks[name] != realised)) for name in ('erosion', 'dilation')}
        for name, mask in masks.items():
            files[f'mask_{name}'] = challenge_bounds.write_checked(sitk, challenge_bounds.mask_image(sitk, mask, pair[1]),
                                                                   folder/f'mask_{name}.nii.gz', array_digest)
    result['files'] = files
    result['nifti_reread_equal'] = all(value['reread_array_equal'] for value in files.values())
    result['gate_passed'] = bool(regeneration['passed'] and witness_gate['passed'] and result['nifti_reread_equal'])
    return result, {'folder': str(folder), **private}


def anatomical_inputs(plan, item, unit, context, alternative):
    import SimpleITK as sitk
    from radaccord.evidence import array_digest
    _, regeneration = dependency(context, plan, 'R')
    folder = Path(regeneration['private']['folder'])
    files = regeneration['result']['files']
    key = 'mask_realised' if alternative == 'realised' else f'mask_{alternative}'
    loaded, checks = [], {}
    for name in ('candidate_image', key):
        entry = files[name]
        path = folder/entry['file']
        if sha256_file(path) != entry['sha256']:
            raise GateFailure('regenerated_file_differs')
        image = sitk.ReadImage(str(path))
        array = sitk.GetArrayFromImage(image).transpose(2, 1, 0)
        checks[name] = array_digest(array, '<f8' if array.dtype.kind == 'f' else 'u1') == entry['array_digest']
        loaded.append(image)
    geometry_equal = all(getattr(loaded[0], method)() == getattr(loaded[1], method)()
                         for method in ('GetSize', 'GetSpacing', 'GetOrigin', 'GetDirection'))
    return loaded, {'arrays_equal_regenerated': checks, 'image_mask_geometry_identical': geometry_equal,
                    'spacing_read': list(loaded[0].GetSpacing())}


def run_validity(plan, item, unit, context, roots, directories):
    engine = item['engine']
    outcome = {'engine': engine}
    for alternative in ('L', 'U'):
        (image, mask), checks = anatomical_inputs(plan, item, unit, context, alternative)
        entry = {'inputs': checks}
        try:
            if engine == 'pyradiomics':
                from radiomics import imageoperations
                settings = bounds.pyradiomics_settings(unit['configs']['pyradiomics'])
                loaded = imageoperations.getMask(mask, **settings)
                box, corrected = imageoperations.checkMask(image, loaded, **settings)
                entry.update(valid=corrected is None, check='radiomics.imageoperations.checkMask (identity_ct settings)',
                             bounding_box=[int(x) for x in box])
            else:
                entry.update(valid=mirp_roi_valid((image, mask), unit), check='MIRP import; non-empty selected mask')
        except Exception as error:
            entry.update(valid=False, exception_type=type(error).__name__)
        entry['valid'] = bool(entry['valid'] and all(checks['arrays_equal_regenerated'].values()))
        outcome[alternative] = entry
    outcome['valid'] = outcome['L']['valid'] and outcome['U']['valid']
    return outcome, {}


def mirp_roi_valid(pair, unit):
    """MIRP keeps a mask for feature computation only if it is non-empty (standard_image_processing)."""
    import inspect
    from mirp._data_import.read_data import read_image_and_masks
    from mirp.data_import.import_image_and_mask import import_image_and_mask
    from mirp.settings.import_config_parameters import import_configuration_settings
    from run_native_study import mirp_objects
    image, mask = mirp_objects(pair, 'ct', unit['volume_id'])
    options = deepcopy(unit['configs']['mirp'])
    settings = import_configuration_settings(compute_features=True, **options)
    keys = inspect.signature(import_image_and_mask).parameters
    inputs = import_image_and_mask(image=deepcopy(image), mask=deepcopy(mask),
                                   **{key: deepcopy(value) for key, value in options.items() if key in keys})
    _, masks = read_image_and_masks(inputs[0], to_numpy=False,
                                    pet_suv_conversion=settings[0].post_process.suv_conversion_type)
    kept = [entry for entry in masks if not entry.is_empty() and not entry.roi.is_empty_mask()]
    return len(inputs) == 1 and len(kept) == 1


def run_extract_anatomical(plan, item, unit, context, roots, directories):
    engine, alternative = item['engine'], item['alternative']
    (image, mask), checks = anatomical_inputs(plan, item, unit, context, alternative)
    config = unit['configs'][engine]
    if engine == 'pyradiomics':
        from radiomics.featureextractor import RadiomicsFeatureExtractor
        native = RadiomicsFeatureExtractor(deepcopy(config)).execute(image, mask, label=1)
        features = {key: value for key, value in native.items() if not key.startswith('diagnostics_')}
    else:
        from mirp import extract_features_and_images
        from run_native_study import mirp_objects
        image_object, mask_object = mirp_objects((image, mask), 'ct', unit['volume_id'])
        result = extract_features_and_images(image=deepcopy(image_object), mask=deepcopy(mask_object),
                                             **deepcopy(config), export_features=True, export_images=True,
                                             write_features=False, write_images=False, image_export_format='native')
        if len(result) != 1:
            raise GateFailure('multiple_native_workflows')
        features = result[0][0]
    vector, vector_path = store_vector(directories, item, unit, features)
    result = {'engine': engine, 'alternative': alternative, 'inputs': checks, 'vector': vector}
    if engine == 'mirp':
        result['table'] = table_record(features)
    result['valid'] = bool(all(checks['arrays_equal_regenerated'].values()) and checks['image_mask_geometry_identical']
                           and vector['stored_equal'])
    return result, {'vector_path': vector_path}


KINDS = {'bounds': run_bounds, 'extract_native': run_extract_native, 'regenerate': run_regenerate,
         'validity': run_validity, 'extract_anatomical': run_extract_anatomical}


def library_versions(item):
    from importlib.metadata import version
    names = ['numpy', 'SimpleITK'] + (['pyradiomics'] if item['environment'] == 'ENV_PYR' else []) + \
        (['mirp', 'pandas', 'scipy'] if item['environment'] == 'ENV_MIRP_B' else []) + \
        (['scipy', 'nibabel'] if item['environment'] == 'ENV_ORACLE' else [])
    return {name: version(name) for name in names}


def replace_with_retry(temporary, target, attempts=10, pause=0.1):
    """os.replace, retried for about one second while the target is briefly held (PermissionError on Windows); a
    file-system operation, not a retry of the item. Standard library only, so it works even if bounds.py did not import."""
    import time
    for attempt in range(attempts):
        try:
            Path(temporary).replace(target)
            return
        except PermissionError:
            if attempt == attempts-1:
                raise
            time.sleep(pause)


RECORD_IDENTITY = ('schema', 'item', 'index', 'unit_key', 'arm', 'stage', 'kind', 'engine', 'alternative', 'environment',
                   'gate', 'route', 'plan_kind', 'worker_started_utc', 'worker_finished_utc')


def write_record(path, record):
    """Write the worker record atomically. If it cannot be serialised, a minimal failure record is written instead, so the
    launcher still finds the item's record and reason code."""
    try:
        from radaccord.evidence import json_value
        text = json.dumps(json_value(record), sort_keys=True, allow_nan=False)+'\n'
    except Exception as error:  # noqa: BLE001
        traceback.print_exc()
        minimal = {key: record.get(key) for key in RECORD_IDENTITY}
        minimal.update(completed=False, reason_code='record_serialisation_failed', exception_type=type(error).__name__)
        text = json.dumps(minimal, sort_keys=True, allow_nan=False, default=str)+'\n'
    temporary = Path(path).with_suffix('.tmp')
    temporary.write_text(text, encoding='utf-8')
    replace_with_retry(temporary, path)


def main():
    parser = argparse.ArgumentParser()
    for name in ('--plan', '--context', '--result'):
        parser.add_argument(name, required=True, type=Path)
    parser.add_argument('--plan-sha256', required=True)
    parser.add_argument('--item', required=True)
    args = parser.parse_args()
    record = {'schema': RECORD_SCHEMA, 'item': args.item, 'completed': False, 'worker_started_utc': now()}
    try:
        if IMPORT_FAILURE is not None:
            record['import_failure'] = IMPORT_FAILURE
            record['code_sha256_before_import'] = CODE_SHA256_BEFORE_IMPORT
            raise GateFailure('worker_code_import_failed')
        if sha256_file(args.plan) != args.plan_sha256:
            raise GateFailure('plan_sha256_differs')
        plan = json.loads(args.plan.read_text(encoding='utf-8'))
        item = next(entry for entry in plan['items'] if entry['item'] == args.item)
        unit = next(entry for entry in plan['units'] if entry['unit_key'] == item['unit_key'])
        context = json.loads(args.context.read_text(encoding='utf-8'))
        if context['item'] != item['item']:
            raise GateFailure('context_differs')
        record.update({key: item[key] for key in ('index', 'unit_key', 'arm', 'stage', 'kind', 'engine', 'alternative',
                                                  'environment', 'gate')})
        record['route'] = context.get('route')
        record['plan_kind'] = plan.get('plan_kind')
        # Section 1.4: the imported E1 code must be the code bound in the plan, checked before any other work.
        record['code_gate'] = code_gate(plan)
        if not record['code_gate']['passed']:
            differs = record['code_gate']['differs'] or ['inventory_probe']
            raise GateFailure('worker_code_differs:'+','.join(differs))
        if plan.get('plan_kind') == 'study' and unit['input']['kind'] not in ('crop', 'spleen'):
            raise GateFailure('study_plan_with_non_study_input')
        roots_path = Path(context['roots'])
        roots = json.loads(roots_path.read_text(encoding='utf-8'))
        try:
            record['gates'] = worker_gates(plan, item, roots_path)
            record['libraries'] = library_versions(item)
        except Exception as error:
            traceback.print_exc()
            raise GateFailure('worker_gate_error') from error
        if not record['gates']['passed']:
            # A file changed between the first code check and the gate check is named like the first check, so that
            # the launcher stops starting workers (Section 1.4); any other gate failure keeps its general reason.
            code = record['gates'].get('code') or {}
            if not code.get('passed'):
                raise GateFailure('worker_code_differs:'+','.join(code.get('differs') or ['inventory_probe']))
            raise GateFailure('worker_gate_failed')
        result, private = KINDS[item['kind']](plan, item, unit, context, roots, context['directories'])
        record['result'] = result
        record['private'] = private
        record['completed'] = True
    except NotConstructible as error:
        record.update(reason_code=str(error), final_state_hint='not_constructible')
    except GateFailure as error:
        record.update(reason_code=str(error))
    except Exception as error:
        record.update(reason_code=f"{record.get('kind', 'worker')}_failed", exception_type=type(error).__name__)
        traceback.print_exc()
    if not record['completed'] and PARTIAL:
        record['partial'] = dict(PARTIAL)
    record['worker_finished_utc'] = now()
    write_record(args.result, record)


if __name__ == '__main__':
    main()
