"""E3 design constants and unit planning (REVISION_PROTOCOL.md Section 8).

Standard library only, so that the launcher, the stage worker (including ENV_PYR, Python 3.10)
and the analysis can share one definition of producers, fault classes, units, outcome
categories and the pattern stated in advance.

Units. A unit of F1-F5 is one source x producer x arm (correct-usage control or fault): F1 24 x 5
x 2 = 240, F2 24 x 3 x 2 = 144, F3 48, F4 48, F5 24 x 2 x 2 = 96. A unit of F6 is one source with
both arms (own mask and another subject's mask): the 12 Heart and the 12 Lung sources give the 24
planned F6 units, of which la_029 and the 12 Lung units are not constructible (Section 8.3 and
Appendix B.5). Total 600 planned units before units that are not constructible or not declarable.
Calibration (Section 8.4): every producer x operation runs its correct-usage control on 5 phantoms.

Pre-specified interpretations (written into the plan, whose SHA-256 is bound before the first worker):
  * F4 changes the image only: its sform is moved +5 mm in x (code 2) while its qform (code 1) is left
    unchanged; the mask keeps both forms consistent, as in the control. The pattern stated in advance
    ("F4: C1 and C2 depend on the decoder") needs image and mask headers that differ; with both files
    moved alike, C1 could not depend on the decoder.
  * Declared output dtype: float64 (the decoded values) except where a weighted operation stores the
    documented output type of the producer, which is declared: MONAI's SpatialResample "output data
    type is always float32".
  * No declaration is corrected after calibration (Section 8.4 permits a documented correction; it is
    not used): a producer x operation whose correct-usage control fails the rule is not declarable.
  * Non-default library settings of the correct-usage controls are listed in PRODUCER_CONFIGURATION.
"""
import json
from pathlib import Path

LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
EXPERIMENT = 'E3'
PROTOCOL_SECTION = '8'
PLAN_SCHEMA = 'radaccord-revision-e3-plan-1'
TIMEOUT_SECONDS_PER_UNIT = 300
GRID_MM = 1.5
MASK_THRESHOLD = 0.5
CROP_MARGIN_VOXELS = 3
SFORM_SHIFT_MM = 5.0
SFORM_CODE_FAULT = 2
QFORM_CODE = 1
GEOMETRY_TOLERANCE_MM = 1e-4
CALIBRATION_SEEDS = (33000, 33001, 33002, 33003, 33004)
DEVELOPMENT_SEEDS = tuple(range(30000, 30012))
RESERVED_SEEDS = tuple(range(31000, 31032))
SELFTEST_SEED_FLOOR = 990000

# Producers (Section 8.1); the identifiers are used in unit names and tables.
PRODUCERS = {
    'sitk': {'label': 'SimpleITK', 'package': 'SimpleITK', 'version': '2.5.3', 'environment': 'ENV_ORACLE'},
    'nibabel_processing': {'label': 'nibabel.processing', 'package': 'nibabel', 'version': '5.3.3',
                           'environment': 'ENV_ORACLE'},
    'scipy_ndimage': {'label': 'scipy.ndimage', 'package': 'scipy', 'version': '1.15.3', 'environment': 'ENV_ORACLE'},
    'monai': {'label': 'MONAI', 'package': 'monai', 'version': '1.5.1', 'environment': 'ENV_TOOLS'},
    'torchio': {'label': 'TorchIO', 'package': 'torchio', 'version': '1.2.1', 'environment': 'ENV_TORCHIO'},
    'nibabel': {'label': 'nibabel', 'package': 'nibabel', 'version': '5.3.3', 'environment': 'ENV_ORACLE'},
    'sitk_nibabel': {'label': 'SimpleITK + nibabel', 'package': 'SimpleITK', 'version': '2.5.3',
                     'environment': 'ENV_ORACLE'},
    'sitk_file_io': {'label': 'file I/O (SimpleITK)', 'package': 'SimpleITK', 'version': '2.5.3',
                     'environment': 'ENV_ORACLE'},
}

# Fault classes and controls (Section 8.2).
FAULT_CLASSES = {
    'F1': {'context': 'Resampling to an explicit isotropic 1.5-mm, origin-aligned grid (size floor((n-1)s/1.5)+1, '
                      'origin and direction retained); image linear',
           'fault': 'Mask resampled linearly, then thresholded at >= 0.5',
           'control': 'Mask resampled by nearest neighbour',
           'producers': ('sitk', 'nibabel_processing', 'scipy_ndimage', 'monai', 'torchio'), 'sources': 'crops'},
    'F2': {'context': 'Identity round trip',
           'fault': 'Spacing, origin and direction lost in a NumPy round trip, for image and mask alike',
           'control': 'Geometry copied', 'producers': ('sitk', 'nibabel', 'torchio'), 'sources': 'crops'},
    'F3': {'context': 'Identity conversion from SimpleITK to nibabel',
           'fault': 'Affine built from the SimpleITK origin and direction without the LPS->RAS flip of x and y',
           'control': 'Correct flip', 'producers': ('sitk_nibabel',), 'sources': 'crops'},
    'F4': {'context': 'Identity round trip',
           'fault': 'sform updated (+5 mm in x, code 2) while the qform (code 1) is left unchanged; image only, '
                    'the mask keeps both forms consistent as in the control',
           'control': 'Both forms consistent', 'producers': ('nibabel',), 'sources': 'crops'},
    'F5': {'context': 'Crop to the ROI bounding box + 3 voxels',
           'fault': 'Origin written from index lo - 1 (off by one)', 'control': 'Correct origin',
           'producers': ('sitk', 'nibabel'), 'sources': 'crops'},
    'F6': {'context': 'Identity pairing', 'fault': 'Mask of another subject with identical shape and affine',
           'control': 'Own mask', 'producers': ('sitk_file_io',), 'sources': 'full_volumes'},
}
PLANNED_COUNTS = {'F1': 240, 'F2': 144, 'F3': 48, 'F4': 48, 'F5': 96, 'F6': 24}
PLANNED_TOTAL = 600

# Declared operation per fault class (fixed from the intended operation, never from the candidate).
# F1 image boundary: the documented boundary semantics of each producer as configured.
F1_BOUNDARY = {'sitk': 'sitk', 'torchio': 'sitk', 'nibabel_processing': 'nearest', 'scipy_ndimage': 'nearest',
               'monai': 'nearest'}
DECLARATION_RULES = {
    'F1': 'index_map diag(1.5/s), candidate_shape floor((n-1)s/1.5)+1, image linear, mask nearest, outside 0, '
          'boundary per producer (SimpleITK and TorchIO: sitk; nibabel.processing, scipy.ndimage: mode nearest; '
          'MONAI: padding border), output float64 except MONAI float32 (its documented output dtype), '
          'tolerances of the frozen declaration()',
    'F2': 'identity index map, source shape, nearest, boundary sitk, output float64',
    'F3': 'identity index map, source shape, nearest, boundary sitk, output float64',
    'F4': 'identity index map, source shape, nearest, boundary sitk, output float64',
    'F5': 'frozen crop_plan(source, 3): index_map translation by lo = max(min-3, 0), candidate_shape '
          'min(max+3+1, n)-lo, nearest, boundary sitk, output float64',
    'F6': 'identity index map on the full volume, nearest, boundary sitk, output float64',
}
# Declared image output dtype. RadAccord's readers decode every candidate to float64, and
# numerics.verify_native_operation requires the decoded dtype to equal the declared one. Exact selections
# (nearest, identity, crop) keep the decoded values: float64. A weighted (linear) operation declares the
# documented output dtype of the producer as configured: float64 for SimpleITK (frozen resample,
# sitkFloat64), scipy.ndimage and nibabel.processing (float64 input; the output dtype follows the input)
# and TorchIO (float64 input; SimpleITK's resampler keeps the input pixel type); MONAI documents that
# "the output data type is always float32" (SpatialResample), so float32 is declared, which RadAccord's
# float64 decoding cannot match: MONAI F1 is expected to be not declarable (reason: output dtype).
OUTPUT_DTYPE = {('F1', 'monai'): 'float32'}


def output_dtype(fault, producer):
    return OUTPUT_DTYPE.get((fault, producer), 'float64')


# Non-default library settings of the correct-usage controls, with their documented justification and the
# consequence of the library default (pre-specified; reported with T-E3.1).
PRODUCER_CONFIGURATION = {
    'sitk': [
        {'operation': 'F1', 'setting': 'frozen scripts/run_sampling_study.resample, unchanged: SetOutputPixelType '
                                       'sitkFloat64 for the image',
         'library_default': 'output pixel type of the input image (float32 for float32 crops)',
         'justification': 'frozen comparator code; float64 output of the intended linear operation'}],
    'nibabel_processing': [
        {'operation': 'F1', 'setting': 'image and mask converted to float64 (get_fdata, set_data_dtype float64) '
                                       'before resample_from_to',
         'library_default': 'the stored type (float32 for the crops)',
         'justification': 'resample_from_to returns the input data type; float64 keeps the linear values of the '
                          'intended operation unrounded',
         'default_consequence': 'float32 output would have to be declared, which RadAccord cannot match after its '
                                'float64 decoding (not declarable, as MONAI)'},
        {'operation': 'F1', 'setting': 'mode="nearest"',
         'library_default': 'mode="constant", cval=0',
         'justification': 'every target centre lies inside the source grid; "constant" returns cval for centres '
                          'that floating-point rounding places about 1e-14 voxel beyond the last source centre (a '
                          'zero last plane), which is not the intended operation; RadAccord declares no constant '
                          'image boundary'}],
    'scipy_ndimage': [
        {'operation': 'F1', 'setting': 'input decoded with nibabel get_fdata (float64); mode="nearest"',
         'library_default': 'mode="constant", cval=0 (scipy has no image reader)',
         'justification': 'get_fdata is the documented nibabel data accessor; mode as for nibabel.processing'}],
    'monai': [
        {'operation': 'F1', 'setting': 'NibabelWriter.write(header=Nifti1Header with xyzt units "mm")',
         'library_default': 'no header: spatial units unknown',
         'justification': 'the documented header argument of NibabelWriter.write; millimetre units state the '
                          'physical meaning of the written affine',
         'default_consequence': "RadAccord's readers refuse unknown units ('Explicit millimetre spatial units are "
                                "required.'); every MONAI arm also writes the default-writer file and records the "
                                "readers' verdict on it"},
        {'operation': 'F1', 'setting': 'LoadImage(dtype=float64)',
         'library_default': 'LoadImage dtype float32 (SpatialResample computes in float64 by default; its dtype=float64 '
                            'argument restates that default)',
         'justification': 'documented LoadImage dtype argument, which keeps the decoded values unrounded before '
                          'resampling; the resampled output stays float32 as documented and is declared float32'}],
    'torchio': [
        {'operation': 'F1', 'setting': 'image converted to a float64 ScalarImage before Resample',
         'library_default': 'the stored type (float32 for the crops)',
         'justification': "SimpleITK's resampler keeps the input pixel type; float64 keeps the linear values of the "
                          'intended operation unrounded',
         'default_consequence': 'as for nibabel.processing'}],
    'nibabel': [
        {'operation': 'F2, F4, F5', 'setting': 'data written as float64 from get_fdata with the source header',
         'library_default': 'the stored type',
         'justification': 'identity operations keep every decoded (scaled) value'}],
}

# Pre-specified run rules (written into the plan).
CORRECTION_POLICY = ('No declaration is corrected after calibration. Section 8.4 permits a correction that cites '
                     "the producer's documented semantics; this run does not use it: a producer x operation whose "
                     'correct-usage control fails the declarability rule is reported as not declarable.')
CALIBRATION_INCOMPLETE_RULE = ('A producer x operation with a calibration unit that did not complete, and no completed '
                               'phantom that already fails the rule, is calibration_incomplete: it is reported apart '
                               'from not declarable, the run stops after calibration even under --no-pause, and the '
                               'clinical units run only with --accept-incomplete-calibration, which records the units '
                               'of that operation as not_attempted (reason calibration_incomplete).')
TECHNICAL_RETRY_RULE = ('Only after an interruption that left the run in calibration_started or clinical_started (for '
                        'example a host restart): --technical-retry REASON runs, once more and under the identical '
                        'code, inputs and configuration, the planned units that have no ledger record, labelled '
                        '<unit_id>-R<n> in a separate ledger (Section 1.5 item 2). Recorded failures and timeouts are '
                        'never retried; first attempts and their attempt starts are retained.')
FAULTED_COMPONENT = {'F1': 'roi', 'F2': 'position', 'F3': 'position', 'F4': 'position', 'F5': 'position', 'F6': 'roi'}

COMPARATORS = ('C1', 'C2', 'C3', 'C4')
DECODERS = ('sitk', 'nibabel')
PRIMARY_DECODER = 'sitk'
# Pattern stated in advance (Section 8.6). C1/C2 for F4: "depends on the decoder".
EXPECTED_PATTERN = {
    'F1': {'C1': 'miss', 'C2': 'miss', 'C3': 'detect'},
    'F2': {'C1': 'miss', 'C2': 'detect', 'C3': 'detect'},
    'F3': {'C1': 'miss', 'C2': 'detect', 'C3': 'detect'},
    'F4': {'C1': 'depends on the decoder', 'C2': 'depends on the decoder', 'C3': 'abstain'},
    'F5': {'C1': 'miss', 'C2': 'detect', 'C3': 'detect'},
    'F6': {'C1': 'miss', 'C2': 'miss', 'C3': 'detect'},
}

FINAL_STATES = ('completed', 'failed', 'timeout', 'started_without_record', 'unstarted', 'not_attempted',
                'not_constructible', 'not_declarable')
STATUSES = ('satisfied', 'violated', 'indeterminate', 'unavailable')
FAULT_OUTCOMES = ('detected', 'abstained', 'missed')
CONTROL_OUTCOMES = ('satisfied', 'abstained', 'false_alarm')


def fault_outcome(status):
    """Primary endpoint: violated = detected; satisfied = missed; everything else abstains."""
    if status == 'violated':
        return 'detected'
    if status == 'satisfied':
        return 'missed'
    return 'abstained'


def control_outcome(status):
    if status == 'violated':
        return 'false_alarm'
    if status == 'satisfied':
        return 'satisfied'
    return 'abstained'


def control_meets_rule(c3):
    """Section 8.4 rule for one completed control: satisfied, or indeterminate with 0 violating voxels."""
    c3 = c3 or {}
    if c3.get('status') == 'satisfied':
        return True
    return (c3.get('status') == 'indeterminate' and c3.get('violating_intensity_voxels') == 0
            and c3.get('violating_roi_voxels') == 0)


def calibration_state(records, expected_phantoms=len(CALIBRATION_SEEDS)):
    """'declarable', 'not_declarable' or 'calibration_incomplete' for one producer x operation.

    records: one per phantom, {'final_state', 'c3'}. A completed control that fails the rule decides
    'not_declarable' (a C3 outcome). Otherwise any phantom without a completed unit leaves the operation
    'calibration_incomplete' (no C3 outcome; reported apart from not declarable). Declarable needs all 5.
    """
    completed = [record for record in records if record.get('final_state') == 'completed']
    if any(not control_meets_rule(record.get('c3')) for record in completed):
        return 'not_declarable'
    if not records or len(records) != expected_phantoms or len(completed) != expected_phantoms:
        return 'calibration_incomplete'
    return 'declarable'


def declarable(records, expected_phantoms=len(CALIBRATION_SEEDS)):
    """Section 8.4: satisfied, or indeterminate with 0 violating voxels, on all 5 phantoms."""
    return calibration_state(records, expected_phantoms) == 'declarable'


def retry_unit_id(unit_id, number):
    return f'{unit_id}-R{int(number)}'


# Recorded without any attempt of the unit (no attempt start): the calibration phantoms were unavailable
# because the phantoms stage did not complete. Such a unit may be run by a technical retry.
RETRYABLE_REASONS = ('phantom_unavailable',)


def merge_attempts(planned, first_rows, retry_rows, starts):
    """One effective record per planned unit (first attempts and technical retries, Section 1.5 item 2).

    first_rows: ledger records of the first attempt (unit_id = planned id). retry_rows: records of technical
    retries (retry_of = planned id, retry_number n). starts: attempt starts (unit_id, and retry_of for retries).
    The first-attempt record is used when it exists (unless it records a unit never attempted for a reason in
    RETRYABLE_REASONS and a retry followed); a unit without one uses the record of its latest retry;
    otherwise the unit is started_without_record (an attempt start exists) or unstarted. Each effective record
    taken from a retry carries 'first_attempt_state'.
    """
    planned_ids = {unit['unit_id'] for unit in planned}
    first = {}
    for row in first_rows:
        if row['unit_id'] in first:
            raise ValueError('The ledger holds a duplicate record: ' + row['unit_id'])
        if row['unit_id'] not in planned_ids:
            raise ValueError('The ledger holds an unplanned unit: ' + row['unit_id'])
        first[row['unit_id']] = row
    retries = {}
    for row in retry_rows:
        original = row.get('retry_of')
        if original not in planned_ids or row['unit_id'] != retry_unit_id(original, row.get('retry_number')):
            raise ValueError('A technical-retry record does not name a planned unit: ' + str(row.get('unit_id')))
        if original in first and first[original].get('reason_code') not in RETRYABLE_REASONS:
            raise ValueError('A unit with a first-attempt record was retried: ' + original)
        previous = retries.get(original)
        if previous is not None and previous['retry_number'] == row['retry_number']:
            raise ValueError('The retry ledger holds a duplicate record: ' + row['unit_id'])
        if previous is None or row['retry_number'] > previous['retry_number']:
            retries[original] = row
    started = {start['unit_id'] for start in starts} | {start['retry_of'] for start in starts if start.get('retry_of')}
    first_started = {start['unit_id'] for start in starts if not start.get('retry_of')}
    out = {}
    for unit in planned:
        unit_id = unit['unit_id']
        if unit_id in retries:
            if unit_id in first:
                first_state = first[unit_id]['final_state'] + ':' + str(first[unit_id].get('reason_code'))
            else:
                first_state = 'started_without_record' if unit_id in first_started else 'unstarted'
            out[unit_id] = {**retries[unit_id], 'first_attempt_state': first_state}
        elif unit_id in first:
            out[unit_id] = first[unit_id]
        elif unit_id in started:
            out[unit_id] = {**unit, 'final_state': 'started_without_record', 'reason_code': 'no_ledger_record'}
        else:
            out[unit_id] = {**unit, 'final_state': 'unstarted', 'reason_code': 'never_started'}
    return out


def operations():
    """The producer x operation pairs that are calibrated (one per fault class and producer)."""
    return [(fault, producer) for fault, spec in FAULT_CLASSES.items() for producer in spec['producers']]


def check_seeds(seeds, selftest):
    forbidden = set(DEVELOPMENT_SEEDS) | set(RESERVED_SEEDS)
    seeds = [int(seed) for seed in seeds]
    if any(seed in forbidden for seed in seeds):
        raise ValueError('Development and reserved phantom seeds are never reused.')
    if selftest:
        if any(seed < SELFTEST_SEED_FLOOR for seed in seeds) or len(set(seeds)) != len(seeds):
            raise ValueError('Self-test phantoms use distinct test-only seeds from 990000 upwards.')
    elif tuple(seeds) != CALIBRATION_SEEDS:
        raise ValueError('E3 calibration uses exactly seeds 33000-33004.')
    return seeds


def unit_id(fault, producer, source_id, arm=None):
    return '-'.join(str(part) for part in (fault, producer, source_id, arm) if part is not None)


def build_units(crops, full_volumes, f6_partners, f6_not_constructible, extra_not_constructible=()):
    """Clinical units in execution order: per fault class and producer, control before fault.

    crops / full_volumes: lists of dicts with id, collection, modality, selection_rank (public).
    f6_partners: {source_id: partner_id}; f6_not_constructible: {source_id: reason}.
    """
    units = []
    for fault, spec in FAULT_CLASSES.items():
        for producer in spec['producers']:
            info = PRODUCERS[producer]
            if fault == 'F6':
                for source in full_volumes:
                    partner = f6_partners.get(source['id'])
                    reason = f6_not_constructible.get(source['id'])
                    if (partner is None) == (reason is None):
                        raise ValueError('Every F6 source needs exactly one partner or one not-constructible reason.')
                    units.append({'unit_id': unit_id(fault, producer, source['id']), 'phase': 'clinical',
                                  'fault_class': fault, 'producer': producer, 'producer_label': info['label'],
                                  'environment': info['environment'], 'source_id': source['id'],
                                  'collection': source['collection'], 'modality': source['modality'],
                                  'selection_rank': source.get('selection_rank'), 'source_scope': 'full_volume',
                                  'arms': ['control', 'fault'], 'role': 'pair', 'partner_id': partner,
                                  'a_priori_state': 'planned' if partner else 'not_constructible',
                                  'a_priori_reason': reason})
                continue
            for source in crops:
                for arm in ('control', 'fault'):
                    units.append({'unit_id': unit_id(fault, producer, source['id'], arm), 'phase': 'clinical',
                                  'fault_class': fault, 'producer': producer, 'producer_label': info['label'],
                                  'environment': info['environment'], 'source_id': source['id'],
                                  'collection': source['collection'], 'modality': source['modality'],
                                  'selection_rank': source.get('selection_rank'), 'source_scope': 'frozen_crop',
                                  'arms': [arm], 'role': arm, 'partner_id': None,
                                  'a_priori_state': 'planned', 'a_priori_reason': None})
    for index, unit in enumerate(units):
        unit['index'] = index
    return units


def build_calibration_units(seeds):
    units = []
    for fault, producer in operations():
        info = PRODUCERS[producer]
        for seed in seeds:
            units.append({'unit_id': f'CAL-{fault}-{producer}-{seed}', 'phase': 'calibration', 'fault_class': fault,
                          'producer': producer, 'producer_label': info['label'], 'environment': info['environment'],
                          'source_id': f'phantom_{seed}', 'seed': int(seed), 'collection': 'phantom',
                          'modality': 'generic', 'source_scope': 'phantom', 'arms': ['control'], 'role': 'control',
                          'partner_id': None, 'a_priori_state': 'planned', 'a_priori_reason': None})
    for index, unit in enumerate(units):
        unit['index'] = index
    return units


def counts_by_fault(units):
    counts = {fault: 0 for fault in FAULT_CLASSES}
    for unit in units:
        counts[unit['fault_class']] += 1
    return counts


def frozen_clinical_sources(root):
    """The 24 frozen crops (coverage plan order) and the F6 partners of Appendix B.5 (public records only)."""
    root = Path(root)
    plan = json.loads((root/'protocol'/'prospective_operational'/'coverage_plan.json').read_text(encoding='utf-8'))
    crops = [{'id': item['id'], 'collection': item['collection'], 'modality': item['modality'],
              'selection_rank': item['selection_rank'], 'image_sha256': item['image_sha256'],
              'mask_sha256': item['mask_sha256']} for item in plan['inputs']]
    twin = json.loads((root/'protocol'/'revision_2026-12'/'revision_protocol.json').read_text(encoding='utf-8'))
    b5 = twin['appendix_B_unit_lists']['B.5_E3_F6_partners']
    receipt = json.loads((root/'protocol'/'sources'/'heldout_clinical'/'crop_receipt.json').read_text(encoding='utf-8'))
    by_id = {record['id']: record for record in receipt['records']}
    full = []
    for crop in crops:
        record = by_id[crop['id']]
        # 'Task02_Heart_la_014' -> 'la_014'; 'Task06_Lung_lung_037' -> 'lung_037'
        full.append({'id': crop['id'], 'collection': crop['collection'], 'modality': crop['modality'],
                     'selection_rank': crop['selection_rank'], 'image_sha256': record['source_image_sha256'],
                     'mask_sha256': record['source_mask_sha256'], 'basename': crop['id'].split('_', 2)[2]})
    prefix = 'Task02_Heart_'
    partners = {prefix+source: prefix+partner for source, partner in b5['partners']['pairs'].items()}
    not_constructible = {prefix+source: 'no_partner_with_identical_geometry_in_group'
                         for source in b5['partners']['not_constructible']}
    for item in full:
        if item['collection'] == 'Task06_Lung':
            not_constructible[item['id']] = 'no_two_lung_volumes_share_geometry'
    return crops, full, partners, not_constructible
