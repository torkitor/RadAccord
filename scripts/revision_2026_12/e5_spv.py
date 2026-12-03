"""E5 standalone preprocessing validation (SPV) for PyRadiomics (REVISION_PROTOCOL.md Section 10.4).

Runs in ENV_PYR. One SPV unit per PyRadiomics slot of the coverage plan (24 crops x 3 workflows = 72
units), each in a fresh worker process with one native thread and a 300 s timeout; there is no retry.
The unit is computed once per slot x workflow and serves every perturbation of that slot: the E5
perturbations act on the feature-calculation arguments inside the extractor, after loadImage, so the
files a standalone check reads and the retained source are the same for P0-P7. The E5 analysis
confirms this per pair: the loaded-input and shape-dispatch checkpoints of every perturbation run must
equal those of P0. (MIRP's SPV is the standalone check of MIRP's native export after extraction, which
the audited arm of every E5 pair records; it is not computed here.)

Per unit, after the gates of the revision harness (frozen plan and freeze, evaluated checker files,
ENV_PYR inventory, import locations):
  * retained source: the slot's crop read through the frozen private manifest with the hash check of
    revision_harness.load_pair, decoded by RadAccord's reader (radaccord.evidence.frame_from_sitk);
  * declaration: radaccord.pyradiomics.declare_pyradiomics(source, settings), with the settings of a
    RadiomicsFeatureExtractor built from the workflow's frozen configuration and label 1, exactly as
    audit_pyradiomics derives its loaded-input declaration before execution, with the same
    conditions: identical image and mask grids, a tested PyRadiomics version, and a derivable
    feature-input crop; otherwise the standalone check is unavailable with the adapter's reason code;
  * identity workflows: the candidate is the input files themselves (the files PyRadiomics reads),
    decoded by RadAccord's reader after their hash check;
  * resampled workflows (externalised resampling): getMask and then
    radiomics.imageoperations.resampleImage outside the extractor, with the extractor's resolved
    settings (the calls loadImage makes); both outputs are saved privately as MetaImage (.mha,
    compressed), the format whose round trip reproduces values, pixel type and double-precision
    geometry exactly in SimpleITK 2.2.1, and the re-read files must equal the in-memory outputs
    bit for bit; the candidate is the saved files decoded by RadAccord's reader;
  * standalone check: radaccord.numerics.verify_native_operation(source, candidate, declaration);
    the SPV state is its status;
  * externalised-route gate (resampled workflows): the features extracted from the saved files with the
    workflow's configuration without interpolator and resampledPixelSpacing must equal, name by name and
    bit for bit (identical NaN positions), the features of the internal route (the full configuration on
    the retained crop) computed in the same worker. If the gate or the save round trip fails, the unit's
    SPV verdict is gate_failed and its standalone status is kept for the record only.

Code check per worker (Section 1.4): the controller records the SHA-256 of this module, e5_common.py and
revision_harness.py when it starts and passes their digest to every worker; a worker whose files on disk
differ from it computes nothing and records the unit as failed with reason code worker_code_changed.

Public, path-free outputs (--output, under results/revision_2026_12/), each carrying the Section 0.2 label:
planned_units.json, run_metadata.json, attempt_starts.jsonl, cases.jsonl, summary.json. In the unit records
the ROI label value is roi_label; label is the Section 0.2 text. Private outputs (--private-dir, outside the
repository): worker logs and records, the saved .mha files and both routes' features.

    python -I -B -X utf8 scripts/revision_2026_12/e5_spv.py --plan PLAN --freeze FREEZE
        --private-inputs MANIFEST --output OUT --private-dir DIR [--revision-freeze F] [--timeout-seconds S]
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import revision_harness as harness  # noqa: E402  (one native thread; radaccord from this repository)
import e5_common as common  # noqa: E402
import numpy as np  # noqa: E402

sitk = harness.sitk
SCHEMA = 'radaccord-revision-e5-spv-1'
ENGINE = 'pyradiomics'
LABEL_VALUE = 1
SAVE_FORMAT = 'MetaImage (.mha), compressed; SimpleITK WriteImage/ReadImage'
EXTERNALISED_REMOVED_SETTINGS = ('interpolator', 'resampledPixelSpacing')
CHECK_SUMMARY_FIELDS = ('status', 'reason', 'checks', 'strict_nominal_status', 'max_corner_error_mm',
                        'max_intensity_error', 'ambiguous_intensity_voxels', 'ambiguous_roi_voxels',
                        'violating_intensity_voxels', 'violating_roi_voxels', 'nominal_mismatched_intensity_voxels',
                        'nominal_mismatched_roi_voxels', 'candidate_voxels_outside_source_support',
                        'expected_candidate_roi_voxels', 'candidate_roi_voxels')
NATIVE_PROFILE_ERRORS = (ValueError, TypeError, RuntimeError, KeyError)
GRID_METHODS = ('GetSize', 'GetSpacing', 'GetOrigin', 'GetDirection')
SOURCE_REASON = 'source_or_configuration_outside_native_profile'
OBSERVED_REASON = 'observed_state_outside_native_profile'


class UnitFailure(Exception):
    """The unit could not reach its standalone check; the reason code is public."""

    def __init__(self, reason_code):
        super().__init__(reason_code)
        self.reason_code = reason_code


def now():
    return datetime.now(timezone.utc).isoformat()


def exact_text(value):
    """Canonical lossless text of a native value: equal text means bitwise-equal floats (NaN equals NaN)."""
    return common.canonical(harness.encode_value(value))


def same_image(first, second):
    """Bitwise equality of two SimpleITK images: pixel type, grid, geometry and every stored value."""
    if any(getattr(first, method)() != getattr(second, method)()
           for method in ('GetPixelID', 'GetSize', 'GetOrigin', 'GetSpacing', 'GetDirection',
                          'GetNumberOfComponentsPerPixel')):
        return False
    a, b = sitk.GetArrayFromImage(first), sitk.GetArrayFromImage(second)
    return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()


def input_files(item, private_inputs):
    """The slot's input files from the private manifest, with the hash check of revision_harness.load_pair."""
    if item.get('kind') != 'image':
        raise UnitFailure('input_files_required')
    locations = json.loads(Path(private_inputs).read_text(encoding='utf-8'))[item['id']]
    paths = {key: Path(locations[key]) for key in ('image', 'mask')}
    if [harness.digest(paths[key]) for key in ('image', 'mask')] != [item['image_sha256'], item['mask_sha256']]:
        raise UnitFailure('input_hash_mismatch')
    return paths


def retained_declaration(image, mask, settings):
    """(source, declaration) exactly as audit_pyradiomics derives them before execute().

    The same conditions apply: identical image and mask grids, a tested PyRadiomics version, the
    loaded-input declaration, and a non-empty expected ROI from which the feature-input crop is
    declared. If the source cannot be represented, source is None; if any condition fails, the
    declaration is None (the adapter then reports every checkpoint unavailable).
    """
    from importlib.metadata import version
    from radaccord.evidence import frame_from_sitk, read_sitk
    from radaccord.operators import expected_mask
    from radaccord.pyradiomics import TESTED_VERSIONS, _bbox, declare_pyradiomics
    source = None
    try:
        retained_image, retained_mask = read_sitk(image), read_sitk(mask)
        if any(getattr(retained_image, method)() != getattr(retained_mask, method)() for method in GRID_METHODS):
            raise ValueError('distinct_source_image_and_mask_grids')
        source = frame_from_sitk(retained_image, retained_mask, LABEL_VALUE)
        if version('pyradiomics') not in TESTED_VERSIONS:
            raise ValueError('unverified_engine_version')
        declaration = declare_pyradiomics(source, settings)
        _bbox(expected_mask(source, declaration), True)
    except NATIVE_PROFILE_ERRORS:
        return source, None
    return source, declaration


def externalised_configuration(config):
    """The workflow's configuration without the two settings that make loadImage resample."""
    reduced = deepcopy(config)
    reduced['setting'] = {key: value for key, value in reduced.get('setting', {}).items()
                          if key not in EXTERNALISED_REMOVED_SETTINGS}
    return reduced


def route_gate(internal, external):
    """Section 10.4 gate: the externalised-route features equal the internal-route features exactly."""
    from radaccord.evidence import feature_digest
    shared = [key for key in internal if key in external]
    differing = [key for key in shared if exact_text(internal[key]) != exact_text(external[key])]
    names_identical = set(internal) == set(external)
    return {'features_internal': len(internal), 'features_externalised': len(external),
            'names_identical': names_identical, 'name_order_identical': list(internal) == list(external),
            'differing_values': len(differing), 'differing_feature_names': differing,
            'internal_route_digest': feature_digest(internal), 'externalised_route_digest': feature_digest(external),
            'passed': names_identical and not differing}


def check_summary(check):
    summary = {key: check.get(key) for key in CHECK_SUMMARY_FIELDS if key in check}
    summary['coverage'] = check.get('coverage')
    summary['feature_reuse'] = (check.get('feature_reuse') or {}).get('decision')
    summary['numerical_envelope_status'] = (check.get('numerical_envelope') or {}).get('status')
    return summary


def non_diagnostic(features):
    return {key: value for key, value in features.items() if not key.startswith('diagnostics_')}


def spv_unit(plan, slot, private_inputs, private_dir):
    """Compute one SPV unit; returns (public record, private record). Raises UnitFailure before the check."""
    from radiomics import imageoperations
    from radiomics.featureextractor import RadiomicsFeatureExtractor
    from radaccord.evidence import config_digest, frame_from_sitk, frame_record, json_value, read_sitk
    from radaccord.numerics import verify_native_operation
    item = next(value for value in plan['inputs'] if value['id'] == slot['input_id'])
    workflow = next(value for value in plan['workflows'] if value['id'] == slot['workflow'])
    config = workflow['configs'][ENGINE]
    seconds, public, private = {}, {}, {}
    started = time.perf_counter()
    try:
        image, mask = harness.load_pair(item, Path(private_inputs))
    except ValueError:
        raise UnitFailure('input_hash_mismatch')
    paths = input_files(item, private_inputs)
    seconds['load'] = time.perf_counter()-started
    extractor = RadiomicsFeatureExtractor(deepcopy(config))
    settings = deepcopy(extractor.settings)
    settings['label'] = LABEL_VALUE
    resampled = settings.get('interpolator') is not None and settings.get('resampledPixelSpacing') is not None
    if resampled != common.is_resampled(config):
        raise UnitFailure('route_classification_disagrees')
    route = common.SPV_ROUTES['resampled' if resampled else 'identity']
    public.update(route=route, roi_label=LABEL_VALUE, settings_sha256=config_digest(settings),
                  configuration_sha256=config_digest(config))
    source, declaration = retained_declaration(image, mask, settings)
    public['source'] = None if source is None else frame_record(source)
    if declaration is None:
        public['declaration'] = None
        public['declaration_reason_code'] = SOURCE_REASON
    else:
        public['declaration'] = json_value(declaration)
        public['declaration_sha256'] = config_digest(declaration)
    if resampled:
        started = time.perf_counter()
        try:
            loaded_mask = imageoperations.getMask(sitk.Image(mask), **settings)
            resampled_image, resampled_mask = imageoperations.resampleImage(sitk.Image(image), loaded_mask, **settings)
        except Exception:
            raise UnitFailure('externalised_resampling_failed')
        files_dir = Path(private_dir)/'files'
        files_dir.mkdir(parents=True, exist_ok=True)
        candidate_paths = {'image': files_dir/f"{slot['slot']:05d}_image.mha",
                           'mask': files_dir/f"{slot['slot']:05d}_mask.mha"}
        outputs = {'image': resampled_image, 'mask': resampled_mask}
        try:
            for key, value in outputs.items():
                sitk.WriteImage(value, str(candidate_paths[key]), True)
            reread = {key: sitk.ReadImage(str(path)) for key, path in candidate_paths.items()}
        except Exception:
            raise UnitFailure('externalised_save_failed')
        public['externalisation'] = {
            'calls': 'radiomics.imageoperations.getMask(mask, **settings) then '
                     'radiomics.imageoperations.resampleImage(image, mask, **settings)',
            'format': SAVE_FORMAT,
            'round_trip_exact': {key: same_image(outputs[key], reread[key]) for key in outputs},
            'files': {key: {'name': path.name, 'sha256': harness.digest(path),
                            'pixel_type': outputs[key].GetPixelIDTypeAsString(), 'size_xyz': list(outputs[key].GetSize())}
                      for key, path in candidate_paths.items()}}
        private['saved_files'] = {key: str(path) for key, path in candidate_paths.items()}
        seconds['externalised_resampling_and_save'] = time.perf_counter()-started
    else:
        candidate_paths = paths
    started = time.perf_counter()
    try:
        candidate = frame_from_sitk(read_sitk(str(candidate_paths['image'])), read_sitk(str(candidate_paths['mask'])),
                                    LABEL_VALUE)
        public['candidate'] = frame_record(candidate)
    except NATIVE_PROFILE_ERRORS:
        candidate = None
        public['candidate'] = None
    if declaration is None:
        check = {'status': 'unavailable', 'reason_code': SOURCE_REASON}
    elif candidate is None:
        check = {'status': 'unavailable', 'reason_code': OBSERVED_REASON}
    else:
        try:
            check = json_value(verify_native_operation(source, candidate, declaration))
        except NATIVE_PROFILE_ERRORS:
            check = {'status': 'unavailable', 'reason_code': OBSERVED_REASON}
    seconds['standalone_check'] = time.perf_counter()-started
    public['standalone_check'] = check
    public['standalone_check_summary'] = check_summary(check)
    public['spv_status'] = check.get('status', 'unavailable')
    verdict = public['spv_status']
    if resampled:
        gate = {'passed': False}
        started = time.perf_counter()
        try:
            internal = non_diagnostic(RadiomicsFeatureExtractor(deepcopy(config)).execute(
                sitk.Image(image), sitk.Image(mask), label=LABEL_VALUE))
        except Exception as error:
            internal = None
            gate.update(reason_code='internal_route_extraction_failed', exception_type=type(error).__name__)
        seconds['internal_route_extraction'] = time.perf_counter()-started
        started = time.perf_counter()
        reduced = externalised_configuration(config)
        try:
            external = non_diagnostic(RadiomicsFeatureExtractor(deepcopy(reduced)).execute(
                str(candidate_paths['image']), str(candidate_paths['mask']), label=LABEL_VALUE))
        except Exception as error:
            external = None
            gate.setdefault('reason_code', 'externalised_route_extraction_failed')
            gate.setdefault('exception_type', type(error).__name__)
        seconds['externalised_route_extraction'] = time.perf_counter()-started
        if internal is not None and external is not None:
            gate = route_gate(internal, external)
            payload = {'schema': harness.VECTOR_SCHEMA, 'protocol_id': common.PROTOCOL_ID, 'engine': ENGINE,
                       'slot': slot['slot'], 'input_id': slot['input_id'], 'workflow': slot['workflow'],
                       'config_sha256': slot['config_sha256'], 'routes': {
                           'internal': harness.native_output_payload(internal),
                           'externalised': harness.native_output_payload(external)}}
            data = (json.dumps(payload, separators=(',', ':'), allow_nan=False)+'\n').encode('utf-8')
            vectors_dir = Path(private_dir)/'vectors'
            vectors_dir.mkdir(parents=True, exist_ok=True)
            target = vectors_dir/f"{slot['slot']:05d}.json"
            target.write_bytes(data)
            public['vectors'] = {'file': target.name, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
        gate['externalised_configuration_sha256'] = config_digest(reduced)
        gate['removed_settings'] = list(EXTERNALISED_REMOVED_SETTINGS)
        gate['round_trip_exact'] = all(public['externalisation']['round_trip_exact'].values())
        gate['route_valid'] = bool(gate['passed'] and gate['round_trip_exact'])
        public['externalised_route_gate'] = gate
        if not gate['route_valid']:
            verdict = 'gate_failed'
    public['spv_verdict'] = verdict
    public['seconds'] = seconds
    return public, private


def code_files():
    """The files an SPV worker runs (this module and what it imports from this folder)."""
    return {'scripts/revision_2026_12/e5_spv.py': Path(__file__).resolve(),
            'scripts/revision_2026_12/e5_common.py': HERE/'e5_common.py',
            'scripts/revision_2026_12/revision_harness.py': HERE/'revision_harness.py'}


def code_record():
    """SHA-256 of every file in code_files() and the digest of that mapping (passed to every worker)."""
    files = {relative: harness.digest(path) for relative, path in code_files().items()}
    return files, common.sha256_bytes(common.canonical(files).encode('utf-8'))


def worker(args, plan, slot):
    record = {'completed': False}
    private = {}
    files, digest = code_record()
    try:
        if args.expected_code_sha256 is not None and digest != args.expected_code_sha256:
            raise UnitFailure('worker_code_changed')
        public, private = spv_unit(plan, slot, args.private_inputs, args.private_dir)
        record.update(public, completed=True)
    except UnitFailure as failure:
        record.update(reason_code=failure.reason_code)
        if failure.reason_code == 'worker_code_changed':
            record['worker_code_sha256'] = files
    except Exception as error:
        record.update(reason_code='spv_unit_failed', exception_type=type(error).__name__)
    record['revision_environment'] = args.environment_gate
    record['revision_imports'] = args.import_locations
    payload = {'public': harness.json_value(record), 'private': private}
    temporary = args.worker_result.with_suffix('.tmp')
    temporary.write_text(json.dumps(payload, sort_keys=True, allow_nan=False)+'\n', encoding='utf-8')
    temporary.replace(args.worker_result)


def locations(args):
    """Output rules of the revision harness: new folders, public output under results/revision_2026_12/,
    private output outside the repository, never nested."""
    public, private = args.output.resolve(), args.private_dir.resolve()
    if args.output.exists() or args.private_dir.exists():
        raise ValueError('Specify new public and private directories.')
    if public == private or public in private.parents or private in public.parents:
        raise ValueError('Public output and private records must use separate, non-nested directories.')
    if (harness.ROOT/'results'/'revision_2026_12').resolve() not in public.parents:
        raise ValueError('Revision output must lie under results/revision_2026_12/.')
    if private == harness.ROOT or harness.ROOT in private.parents:
        raise ValueError('Private records must lie outside the repository.')


def run_controller(args, plan):
    units = harness.planned_slots(plan, ENGINE)
    if not units:
        raise ValueError('The plan has no PyRadiomics slot.')
    locations(args)
    timeout = args.timeout_seconds
    code_files_sha256, code_digest = code_record()
    args.output.mkdir(parents=True)
    for name in ('logs', 'records'):
        (args.private_dir/name).mkdir(parents=True)
    (args.output/'planned_units.json').write_text(json.dumps(
        {'schema': SCHEMA+'-planned-units', 'label': common.LABEL, 'engine': ENGINE, 'units': units},
        indent=2)+'\n', encoding='utf-8')
    started = now()
    metadata = {'schema': SCHEMA, 'protocol_id': common.PROTOCOL_ID, 'experiment': common.EXPERIMENT,
                'label': common.LABEL, 'engine': ENGINE, 'planned_units': len(units), 'started_utc': started,
                'plan_sha256': harness.digest(args.plan), 'freeze_sha256': harness.digest(args.freeze),
                'private_inputs_sha256': harness.digest(args.private_inputs),
                'module': Path(__file__).resolve().relative_to(harness.ROOT).as_posix(),
                'module_sha256': harness.digest(Path(__file__).resolve()),
                'harness_sha256': harness.digest(HERE/'revision_harness.py'),
                'worker_code_files_sha256': code_files_sha256, 'worker_code_sha256': code_digest,
                'worker_code_check': 'every worker compares the SHA-256 of these files on disk with worker_code_sha256 '
                                     'and records worker_code_changed without computing on a difference',
                'revision_freeze_sha256': harness.digest(args.revision_freeze),
                'environment': args.environment_gate, 'checker': args.checker_gate, 'imports': args.import_locations,
                'timeout_seconds_per_unit': timeout, 'save_format': SAVE_FORMAT, 'label_value': LABEL_VALUE,
                'externalised_removed_settings': list(EXTERNALISED_REMOVED_SETTINGS),
                'routes': {'identity_input_files': 'standalone check of the input files against the retained source',
                           'externalised_resampling': 'getMask and resampleImage outside the extractor, saved, '
                                                      'checked standalone with the PyRadiomics declaration; gate: '
                                                      'externalised-route features equal internal-route features'}}
    (args.output/'run_metadata.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
    rows = []
    with (args.output/'cases.jsonl').open('w', encoding='utf-8', newline='\n') as ledger, \
            (args.output/'attempt_starts.jsonl').open('w', encoding='utf-8', newline='\n') as starts:
        for unit in units:
            record = dict(unit)
            result_path = args.private_dir/'records'/f"{unit['slot']:05d}.json"
            command = [sys.executable, '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()),
                       '--plan', str(args.plan), '--freeze', str(args.freeze),
                       '--private-inputs', str(args.private_inputs), '--private-dir', str(args.private_dir),
                       '--revision-freeze', str(args.revision_freeze),
                       '--worker-slot', str(unit['slot']), '--worker-result', str(result_path),
                       '--expected-code-sha256', code_digest]
            power_before = harness.power_state()
            start = time.perf_counter()
            harness.emit(starts, {**unit, 'label': common.LABEL, 'attempt_started_utc': now()})
            with (args.private_dir/'logs'/f"{unit['slot']:05d}.log").open('wb') as log:
                try:
                    process = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=timeout,
                                             check=False)
                    if process.returncode == 0 and result_path.is_file():
                        payload = json.loads(result_path.read_text(encoding='utf-8'))['public']
                        if any(key in payload and payload[key] != value for key, value in unit.items()):
                            raise ValueError('The worker record does not match its planned unit.')
                        record = {**unit, **payload}
                    else:
                        record.update(completed=False, reason_code='worker_incomplete',
                                      worker_exit_code=process.returncode)
                except subprocess.TimeoutExpired:
                    record.update(completed=False, reason_code='worker_timeout')
                except (OSError, ValueError):
                    record.update(completed=False, reason_code='worker_record_unavailable')
            record['worker_wall_seconds'] = time.perf_counter()-start
            record['revision_worker_window'] = {'power_before': power_before, 'power_after': harness.power_state()}
            record['label'] = common.LABEL
            rows.append(record)
            harness.emit(ledger, record)
            harness.emit(sys.stdout, {'engine': ENGINE, 'spv_units_retained': len(rows), 'planned_units': len(units)})
    verdicts, reasons = {}, {}
    for row in rows:
        key = row.get('spv_verdict', 'no_verdict')
        verdicts[key] = verdicts.get(key, 0)+1
        if row.get('reason_code') is not None:
            reasons[row['reason_code']] = reasons.get(row['reason_code'], 0)+1
    summary = {'schema': SCHEMA, 'label': common.LABEL, 'engine': ENGINE, 'planned_units': len(units),
               'started_utc': started, 'finished_utc': now(), 'records_sha256': harness.digest(args.output/'cases.jsonl'),
               'completed': sum(row.get('completed') is True for row in rows), 'reason_codes': reasons,
               'routes': {route: sum(row.get('route') == route for row in rows) for route in common.SPV_ROUTES.values()},
               'spv_verdicts': verdicts,
               'externalised_route_gate_passed': sum(
                   row.get('externalised_route_gate', {}).get('route_valid') is True for row in rows),
               'externalised_route_units': sum(row.get('route') == common.SPV_ROUTES['resampled'] for row in rows),
               'workers_with_ac_line_not_online': sum(
                   any(row['revision_worker_window'][key].get('ac_line') != 'online'
                       for key in ('power_before', 'power_after')) for row in rows)}
    (args.output/'summary.json').write_text(json.dumps(harness.json_value(summary), indent=2, allow_nan=False)+'\n',
                                            encoding='utf-8')
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--freeze', required=True, type=Path)
    parser.add_argument('--private-inputs', required=True, type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--private-dir', required=True, type=Path)
    parser.add_argument('--revision-freeze', type=Path, default=harness.REVISION_FREEZE)
    parser.add_argument('--timeout-seconds', type=float, default=common.SPV_TIMEOUT_SECONDS)
    parser.add_argument('--worker-slot', type=int)
    parser.add_argument('--worker-result', type=Path)
    parser.add_argument('--expected-code-sha256')
    args = parser.parse_args(argv)
    plan = harness.validate_plan(json.loads(args.plan.read_text(encoding='utf-8')))
    if plan['mode'] != 'coverage':
        raise ValueError('SPV units follow the coverage plan.')
    harness.verify_freeze(args.freeze, args.plan, args.private_inputs)
    args.checker_gate = harness.checker_hash_gate(args.revision_freeze)
    args.environment_gate = harness.revision_environment_gate(args.revision_freeze, ENGINE)
    args.import_locations = harness.import_locations()
    if not 0 < args.timeout_seconds < 86400:
        raise ValueError('Supply a finite positive timeout below one day.')
    if any(item['kind'] != 'image' for item in plan['inputs']):
        raise ValueError('The standalone check reads input files; every plan input must be an image input.')
    if args.worker_slot is not None:
        units = harness.planned_slots(plan, ENGINE)
        if args.worker_result is None or not 0 <= args.worker_slot < len(units):
            raise ValueError('Invalid worker slot.')
        worker(args, plan, units[args.worker_slot])
    else:
        if args.output is None:
            raise ValueError('A public output directory is required.')
        run_controller(args, plan)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Do not echo exception text, input filenames or native traces.
        print(json.dumps({'completed': False, 'reason_code': 'spv_preflight_failed',
                          'exception_type': type(error).__name__}), flush=True)
        raise SystemExit(2)
