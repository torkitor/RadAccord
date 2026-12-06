"""Self-test of e2_plans.py on synthetic inputs only; no study image and no private study record is opened.

  A. repository (public files of this repository, read only): the frozen record SHA-256 constants and their
     Appendix C.1 values; the plan and freeze functions executed from the frozen harness, identical in
     revision_harness.py, and their refusals; the frozen workflows byte for byte and their configuration
     digests (frozen planned slots reproduced); Appendix B.2, B.4, C.3 and C.5 read from both protocol files;
     the memory rule computed from the frozen header-derived shapes: E2a 44 of 48 attempted (MIRP Lung identity
     not attempted for lung_074, lung_020, lung_025, lung_073), E2b 48 of 48, E2c full volume 28 of 48
     (PyRadiomics 22, MIRP 6); the fixed reason codes of the frozen selector; the frozen 10-mm crop boxes; the
     NIfTI header reader on synthetic NIfTI-1 and NIfTI-2 headers;
  B. synthetic: a mirror of the repository files the generator reads, in which every released-file SHA-256 of
     the protocol records is replaced by the SHA-256 of a synthetic file; synthetic full-volume files holding a
     NIfTI header with the frozen dimensions; synthetic prepared manifests and public receipts for E2c, E2d,
     E2e_hippocampus and E2e_prostate in the structure the preparers write (study-mode source labels, reason
     codes as status categories with the specific codes in verification, frozen crop records, frozen
     eligibility evidence, T2 re-read checks, per-label codes; a failed crop, ineligible sources, a Hippocampus
     source whose frozen source-domain code is recorded as information only (Section 7.6: eligibility per label,
     no source exclusion; a source-level exclusion is refused), a Prostate preparation failure, ineligible labels)
     and the public Prostate download, extraction, inventory and preparation records; synthetic private roots.
     Every plan set is generated and its plans, freezes, input manifests, not-planned record, index and private
     record are checked against the harness functions, the protocol denominators, the final states and the run
     settings; generation is repeated in memory and must give identical bytes; --verify passes and detects a
     changed input, plan, freeze, input manifest, not-planned record, prepared manifest and private command; a
     plan without eligible input is not created and its slots stay in the denominator; a set without any
     eligible input writes its record and index; the E2e categories of every source-code combination; each
     refusal (roots manifest, frozen records, harness functions, Appendix B.4, full-volume files, prepared
     manifests, source labels and modes, reason-code categories, crop records, eligibility evidence, T2 checks,
     Prostate records, labels, preparation code, existing outputs, a file changed during generation) stops
     before anything remains written;
  C. command line: refusal of a foreign repository (--verify), of a run without -I or without -X utf8 and of
     invalid options; writing and --dry-run refuse while another revision process runs (the self-test itself
     counts) before the roots manifest is read, with --deviation repeatable; --print-amendment prints exactly one
     DEVIATIONS.md entry D<max+1> with the shared outcome sentence and every reading line verbatim, path-free, and
     --print-clarification a block without a section heading that holds the readings SHA-256 (both read the
     repository's DEVIATIONS.md only); the self-test itself exits before importing e2_plans when run without -B or
     without -X utf8 (on a copy outside the repository).
  D. study mode and the shared E2 helpers on synthetic repositories written object by object under --scratch (no
     git command writes anything; git is only read, with GIT_OPTIONAL_LOCKS=0): committed_text, pushed (a commit
     not yet on refs/remotes/github/revision-2026-12), clarification_section, amendment_recorded, cited_deviation,
     readings_sha256, other_revision_processes with injected listings, d6_prerequisites on synthetic E5, E6b, E3
     and E4 records; study_gate with an injected preflight and process listing: the gate passes and records its
     checks; an untracked required file, a launcher file outside the gate, a missing or changed readings entry, the
     SHA-256 outside the E2 section of CLARIFICATIONS.md, no passed preparation preflight (E2a, E2d), another
     revision process or an unreadable command line, and an existing predictions.json are refused; the E2 code
     freeze with repeatable --deviation entries (dated after the preflight, naming E2, listing the new SHA-256; not
     a readings amendment; committed); check_study_index on another clone root.
Everything is written under --scratch, a new or empty folder inside REVPRIV/selftest/.

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e2_plans.py --scratch <REVPRIV/selftest/e2_plans_...>
        [--roots <REVPRIV/roots.json>]   (Part A then also reads the roots manifest itself, nothing it points to)
"""
import sys

if not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    # Checked before e2_plans is imported, so no bytecode is ever written next to it.
    raise SystemExit('Run with python -I -B -X utf8.')

import argparse  # noqa: E402
import ast  # noqa: E402
from contextlib import contextmanager  # noqa: E402
from copy import deepcopy  # noqa: E402
import gzip  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import struct  # noqa: E402
import subprocess  # noqa: E402
import zlib  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e2_plans as plans  # noqa: E402

REPOSITORY = plans.REPOSITORY
E2_FOLDERS = ('E2a', 'E2b', 'E2c', 'E2d', 'E2e')
PASSED = []
STUB = 'scripts/revision_2026_12/e2_prepare_selftest_stub.py'
IMAGE_BLOCK = {'decoded_array_equal': True, 'decoded_dtype_equal': True,
               'maximum_world_error_mm': 1.1920928955078125e-07, 'geometry_tolerance_mm': 0.0001}
T2_CHECKS = ('affine_equal', 'decoded_dtype_equal', 'decoded_values_equal', 'frozen_verify_crop', 'intent_none',
             'output_nifti1_3d', 'shape_equal', 'simpleitk_scalar_3d', 'simpleitk_values_equal_where_finite',
             'stored_spatial_fields_unchanged', 'unit_scaling_stored')
T2_BLOCK = {'checks': {name: True for name in T2_CHECKS}, 'decoded_array_equal': True, 'decoded_dtype_equal': True,
            'geometry_tolerance_mm': 0.0001, 'maximum_world_error_mm': 0.0, 'nonfinite_voxels': 0, 'tolerance_mm': 0.0001}
RECEIPTS = {'E2c': 'E2c/prepared_receipt.json', 'E2d': 'E2d/prepared_receipt.json',
            'E2e_hippocampus': 'E2e/hippocampus_prepared_receipt.json',
            'E2e_prostate': 'E2e/prostate_prepared_receipt.json'}
E2C_MARGIN = {30: 3, 60: 6}          # synthetic context crops: the frozen 10-mm box widened by these voxels
E2D_SHAPE, E2D_LOWER, E2D_UPPER = [90, 96, 100], [5, 6, 7], [75, 79, 89]
PROSTATE = ('00', '01', '02', '04', '06', '07', '09')
# Frozen source-domain codes the Hippocampus preparation records as information (Section 7.6: no source exclusion).
HIPPOCAMPUS_FINDINGS = {'hippocampus_123': ['image:nonorthogonal_axes']}
# Synthetic path-like strings for the path checks, assembled at run time so that this file holds no path literal.
FAKE_WINDOWS_PATH = 'X' + ':' + '\\' + 'synthetic-private' + '\\' + 'file'
FAKE_DRIVE_PATH = 'X' + ':/' + 'synthetic-data'
EXPECT = {
    'E2a': {'plans': {'E2a_heart_pyradiomics': 12, 'E2a_heart_mirp': 12, 'E2a_lung_pyradiomics': 12,
                      'E2a_lung_mirp': 8}, 'intention': 48, 'not_planned': 4, 'not_constructible': 0},
    'E2b': {'plans': {'E2b_pyradiomics': 24, 'E2b_mirp': 24}, 'intention': 48, 'not_planned': 0, 'not_constructible': 0},
    'E2c': {'plans': {'E2c_ctx30_pyradiomics': 24, 'E2c_ctx30_mirp': 24, 'E2c_ctx60_pyradiomics': 22,
                      'E2c_ctx60_mirp': 22}, 'intention': 96, 'not_planned': 4, 'not_constructible': 4},
    'E2c_full': {'plans': {'E2c_full_pyradiomics': 22, 'E2c_full_mirp': 6}, 'intention': 48, 'not_planned': 20,
                 'not_constructible': 0},
    'E2d': {'plans': {'E2d_heart_pyradiomics': 21, 'E2d_heart_mirp': 21, 'E2d_lung_pyradiomics': 147,
                      'E2d_lung_mirp': 147}, 'intention': 354, 'not_planned': 18, 'not_constructible': 6},
    'E2e_hippocampus': {'plans': {'E2e_hippocampus_label1_pyradiomics': 69, 'E2e_hippocampus_label1_mirp': 69,
                                  'E2e_hippocampus_label2_pyradiomics': 69, 'E2e_hippocampus_label2_mirp': 69},
                        'intention': 288, 'not_planned': 12, 'not_constructible': 0},
    'E2e_prostate': {'plans': {'E2e_prostate_label1_pyradiomics': 12, 'E2e_prostate_label1_mirp': 12,
                               'E2e_prostate_label2_pyradiomics': 15, 'E2e_prostate_label2_mirp': 15},
                     'intention': 84, 'not_planned': 30, 'not_constructible': 12},
}


def check(condition, message):
    if not condition:
        raise SystemExit(f'SELFTEST FAILED: {message}')
    PASSED.append(message)
    print(f'ok  {message}', flush=True)


def expect_failure(function, fragment, message):
    try:
        function()
    except plans.PlanError as error:
        if fragment not in str(error):
            raise SystemExit(f'SELFTEST FAILED: {message}: unexpected refusal: {error}') from None
        check(True, f'{message}: refused')
        return
    raise SystemExit(f'SELFTEST FAILED: {message}: accepted')


def expect_value_error(function, message):
    try:
        function()
    except ValueError:
        check(True, f'{message}: refused')
        return
    raise SystemExit(f'SELFTEST FAILED: {message}: accepted')


def sha(path):
    return plans.sha256_file(path)


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')
    return sha(path)


# ---------------------------------------------------------------------------------------------
# Synthetic NIfTI headers and preparation records
# ---------------------------------------------------------------------------------------------

def nifti1_header(dims, big_endian=False, magic=b'n+1\x00'):
    order = '>' if big_endian else '<'
    header = bytearray(348)
    struct.pack_into(order+'i', header, 0, 348)
    struct.pack_into(order+'8h', header, 40, len(dims), *dims, *([1]*(7-len(dims))))
    struct.pack_into(order+'hh', header, 70, 4, 16)
    struct.pack_into(order+'8f', header, 76, 1.0, *([1.0]*len(dims)), *([0.0]*(7-len(dims))))
    struct.pack_into(order+'ff', header, 108, 352.0, 1.0)
    header[123] = 2
    header[344:348] = magic
    return bytes(header)+b'\x00'*4


def nifti2_header(dims, big_endian=False):
    order = '>' if big_endian else '<'
    header = bytearray(540)
    struct.pack_into(order+'i', header, 0, 540)
    header[4:12] = b'n+2\x00\r\n\x1a\n'
    struct.pack_into(order+'hh', header, 12, 4, 16)
    struct.pack_into(order+'8q', header, 16, len(dims), *dims, *([1]*(7-len(dims))))
    return bytes(header)+b'\x00'*4


def write_nifti(path, dims, seed, compress=True, header=None):
    """A header with the given dimensions and a short payload; the voxel data are not complete."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (header or nifti1_header(dims))+hashlib.sha256(seed.encode('utf-8')).digest()*4
    path.write_bytes(gzip.compress(data, mtime=0) if compress else data)
    return sha(path)


def mask_block(voxels=120):
    return {**IMAGE_BLOCK, 'selected_roi_voxels_before': voxels, 'selected_roi_voxels_after': voxels,
            'selected_roi_completely_retained': True}


def crop_record(lower, upper, original, context, status='prepared_and_verified'):
    """verification.crop as e2_prepare_crops.py writes it (fields of the frozen crop receipt record)."""
    record = {'status': status, 'lower_index': list(lower), 'upper_index_exclusive': list(upper),
              'context_mm': float(context), 'original_shape': list(original),
              'crop_shape': [high-low for low, high in zip(lower, upper)], 'label': 1}
    if status == 'prepared_and_verified':
        record.update(image_verification=dict(IMAGE_BLOCK), mask_verification=mask_block())
    else:
        record.update(exception_type='ValueError', reason_code=plans.PREPARATION_FAILED)
    return record


def procedure(changed):
    return {'file': plans.CROP_PROCEDURE, 'sha256': plans.FROZEN_SHA256[plans.CROP_PROCEDURE],
            'steps': 'prepare() unchanged', 'changed_parameters': changed}


def eligibility(eligible, reasons, shape=None):
    return {'rules': plans.COHORT_RULES, 'rules_sha256': plans.FROZEN_SHA256[plans.COHORT_RULES],
            'procedure': {'file': plans.SELECTOR, 'sha256': plans.FROZEN_SHA256[plans.SELECTOR], 'function': 'inspect()'},
            'radaccord_imported': False, 'source_eligible': eligible, 'exclusion_reasons': list(reasons),
            'source_metadata': {} if shape is None else {'image_shape': list(shape), 'mask_shape': list(shape)}}


def crop_labels(arm):
    """The labels e2_prepare_crops.py writes into every source's verification (a study-mode first attempt)."""
    return {'label': plans.LABEL, 'protocol_id': plans.PROTOCOL_ID, 'protocol_section': plans.SECTION[arm],
            'mode': 'study', 'preparation_attempt': 1}


def e2e_verification(exposure, source_reasons, label_reasons, frozen_codes=None, **extra):
    """The labels e2e_prepare.py writes into every source's verification, with its eligibility block (Hippocampus:
    the frozen source-domain codes recorded as information)."""
    eligibility = {'source_reasons': list(source_reasons), 'label_reasons': deepcopy(label_reasons),
                   'frozen_details': {}}
    if frozen_codes is not None:
        eligibility['frozen_source_domain_codes'] = list(frozen_codes)
    return {'label': plans.LABEL, 'protocol_id': plans.PROTOCOL_ID, 'protocol_section': '7.6', 'mode': 'study',
            'exposure': exposure, 'eligibility': eligibility, **extra}


def label_entry(eligible, voxels, extent, code=None):
    return {'eligible': eligible, 'voxels': voxels, 'bbox_extent': extent, 'reason_code': code}


# ---------------------------------------------------------------------------------------------
# Part A: repository records (public, read only)
# ---------------------------------------------------------------------------------------------

def part_a(scratch, roots=None):
    for relative, value in plans.FROZEN_SHA256.items():
        check(sha(REPOSITORY/relative) == value, f'A: {relative} has its frozen SHA-256')
    ctx = plans.Context(REPOSITORY)
    check(True, 'A: repository context built: protocol files bound by the revision freeze, frozen constants equal to '
                'Appendix C.1, revision harness plan and freeze functions identical to the frozen harness, frozen '
                'planned slots reproduced, Appendix B.2/B.4/C.3/C.5 equal in both protocol files, memory rule equal to '
                'Appendix B.4 and Section 7, Prostate MD5 equal to Section 7.6')
    check(all(ctx.protocol['c1'][relative] == value for relative, value in plans.FROZEN_SHA256.items()
              if relative != plans.REVISION_FREEZE),
          'A: Appendix C.1 binds every frozen constant of the generator (selector and crop procedure included)')
    codes = plans.frozen_eligibility_codes(REPOSITORY/plans.SELECTOR)
    check(codes == plans.FROZEN_ELIGIBILITY_CODES and len(codes) == 28 and plans.LABEL_SUPPORT_CODES <= codes and
          'paired_affine_mismatch' in codes and 'image:t2_channel_unavailable' not in codes,
          'A: the 28 fixed reason codes of the frozen selector are read from its source and equal the constant')
    memory = ctx.memory
    identity = sum(row['attempted'][(engine, 'identity')] for row in memory.values() for engine in plans.ENGINES)
    skipped = {key[1] for key, row in memory.items() if not row['attempted'][('mirp', 'identity')]}
    check(identity == 44 and skipped == {'lung_074', 'lung_020', 'lung_025', 'lung_073'} and
          all(row['attempted'][('pyradiomics', 'identity')] for row in memory.values()),
          'A: E2a memory rule: 44 of 48 attempted; MIRP Lung identity not attempted for lung_074, lung_020, lung_025, lung_073')
    heart = [row for key, row in memory.items() if key[0] == 'Task02_Heart']
    check(len(heart) == 12 and all(all(row['attempted'].values()) for row in heart) and
          plans.quantize(max(row['predicted'][('mirp', 'resampled')] for row in heart), '1') == 2831,
          'A: E2b memory rule: all 48 Heart resampled slots attempted; largest prediction 2,831 MiB')
    lung = {key[1]: row for key, row in memory.items() if key[0] == 'Task06_Lung'}
    pyr = {name for name, row in lung.items() if row['attempted'][('pyradiomics', 'resampled')]}
    mirp = {name for name, row in lung.items() if row['attempted'][('mirp', 'resampled')]}
    check(set(lung)-pyr == {'lung_073'} and mirp == {'lung_037', 'lung_038', 'lung_078'} and 2*len(pyr)+2*len(mirp) == 28,
          'A: E2c memory rule: PyRadiomics 22 (lung_073 not attempted), MIRP 6 (lung_037, lung_038, lung_078), 28 of 48')
    check(all(plans.quantize(row['mvox'], '0.001') == entry['mvox'] for entry in ctx.protocol['b4']['lung']
              for name, row in lung.items() if name == entry['source']),
          'A: Lung megavoxels from the frozen header-derived shapes equal Appendix B.4 to three decimals')
    boxes = [value for value in ctx.sources.values() if value['frozen_selected']]
    check(len(boxes) == 24 and all(len(value['frozen_box'][0]) == 3 and all(
        0 <= low < high <= size for low, high, size in zip(*value['frozen_box'], value['shape'])) for value in boxes),
          'A: the frozen 10-mm crop boxes of the 24 frozen sources are read from the crop receipt')
    groups = [sorted(names) for names in plans.released_images(ctx, []).values() if len(names) > 1]
    check(groups == [['Task02_Heart_la_005', 'Task02_Heart_la_026']],
          'A: Appendix C.3 and C.5 hold one pair of byte-identical released images: la_005 and la_026 (Heart)')
    # The executed frozen functions behave as the harness.
    base = json.loads(ctx.coverage_text)
    harness = ctx.harness
    for change, label in ((lambda plan: plan.update(repeats=2), 'coverage plan with two repeats'),
                          (lambda plan: plan.update(warmup_pairs_per_worker=1), 'coverage plan with a warm-up pair'),
                          (lambda plan: plan.update(schema_version='other'), 'unknown plan schema'),
                          (lambda plan: plan['inputs'][0].update(path='x'), 'input with an extra field'),
                          (lambda plan: plan['inputs'].append(deepcopy(plan['inputs'][0])), 'duplicate input'),
                          (lambda plan: plan['workflows'][0]['configs']['mirp'].update(note='a/b'), 'path in a configuration'),
                          (lambda plan: plan.update(timeout_seconds_per_pair=True), 'boolean timeout')):
        plan = deepcopy(base)
        change(plan)
        expect_value_error(lambda plan=plan: harness['validate_plan'](plan), f'A: frozen validate_plan, {label}')
    restricted = deepcopy(base)
    restricted['workflows'] = [ctx.engine_workflow(flow['id'], 'mirp') for flow in base['workflows']]
    check(len(harness['planned_slots'](restricted, 'mirp')) == 72 and not harness['planned_slots'](restricted, 'pyradiomics'),
          'A: a plan holding only the MIRP configurations has no PyRadiomics slot')
    check(all(slot['config_sha256'] == frozen['config_sha256'] for slot, frozen in zip(
        harness['planned_slots'](restricted, 'mirp'), json.loads((REPOSITORY/plans.FROZEN_SLOTS['mirp']).read_text()),
        strict=True)),
          'A: restricted workflows keep the frozen configuration digests')
    # NIfTI header reader.
    folder = scratch/'headers'
    cases = [(write_nifti(folder/'le.nii.gz', (5, 6, 7), 'a') and folder/'le.nii.gz', (5, 6, 7)),
             (folder/'be.nii', (4, 3, 2, 1)), (folder/'two.nii.gz', (512, 512, 493)), (folder/'two_be.nii', (9, 8, 7))]
    write_nifti(folder/'be.nii', None, 'b', compress=False, header=nifti1_header((4, 3, 2, 1), True, b'ni1\x00'))
    write_nifti(folder/'two.nii.gz', None, 'c', header=nifti2_header((512, 512, 493)))
    write_nifti(folder/'two_be.nii', None, 'd', compress=False, header=nifti2_header((9, 8, 7), True))
    for path, dims in cases:
        check(plans.nifti_dimensions(path) == dims, f'A: NIfTI header dimensions of {path.name} read as {dims}')
    write_nifti(folder/'magic.nii.gz', None, 'e', header=nifti1_header((5, 5, 5), magic=b'abc\x00'))
    expect_failure(lambda: plans.nifti_dimensions(folder/'magic.nii.gz'), 'magic', 'A: header without NIfTI magic')
    (folder/'short.nii').write_bytes(b'\x00'*100)
    expect_failure(lambda: plans.nifti_dimensions(folder/'short.nii'), 'shorter', 'A: truncated header')
    write_nifti(folder/'zero.nii.gz', None, 'f', header=nifti1_header((5, 0, 5)))
    expect_failure(lambda: plans.nifti_dimensions(folder/'zero.nii.gz'), 'invalid header dimensions', 'A: zero dimension')
    (folder/'plain.nii.gz').write_bytes(nifti1_header((5, 5, 5)))
    expect_failure(lambda: plans.nifti_dimensions(folder/'plain.nii.gz'), 'could not be read', 'A: .gz name, no gzip data')
    expect_failure(lambda: plans.public_text({'note': FAKE_WINDOWS_PATH}), 'path', 'A: public record with a path')
    expect_failure(lambda: plans.public_text({'note': FAKE_DRIVE_PATH}), 'path', 'A: public record with a drive path')
    if roots is not None:
        # The private roots manifest only (no study file is opened): REVPRIV holds the repository folder.
        bound = plans.load_roots(roots, ctx)
        check(plans.inside(REPOSITORY, bound['roots']['REVPRIV']) and all(
            not plans.inside(Path(bound['roots']['REVPRIV'])/plan_set/'plans', REPOSITORY) for plan_set in plans.PLAN_SETS)
              and {'ENV_PYR', 'ENV_MIRP_B'} <= set(bound['environments']),
              'A: the bound private roots manifest is accepted; REVPRIV/<set>/plans lies outside the repository')
    return ctx


# ---------------------------------------------------------------------------------------------
# Part B: synthetic world
# ---------------------------------------------------------------------------------------------

class World:
    def __init__(self, base, real):
        self.base, self.real = Path(base), real
        # As in the private roots manifest, the repository folder lies inside REVPRIV.
        self.priv, self.upg, self.revpriv = (self.base/name for name in ('priv', 'upg', 'revpriv'))
        self.mirror = self.revpriv/'RadAccord_revision'
        self.base.mkdir(parents=True)
        required = plans.harness_definitions(REPOSITORY/plans.FROZEN_HARNESS)[1]['REQUIRED_FREEZE_FILES']
        files = set(required) | {plans.GENERATOR, plans.HARNESS, plans.CROP_PROCEDURE, plans.SELECTOR, plans.COHORT_RULES,
                                 plans.COVERAGE_PLAN, plans.COVERAGE_FREEZE, plans.SELECTION_ORDER, plans.CROP_RECEIPT,
                                 plans.ELIGIBILITY, plans.HIPPOCAMPUS_DATASET, plans.PROTOCOL_MD, plans.PROTOCOL_JSON,
                                 plans.REVISION_FREEZE, *plans.FROZEN_SLOTS.values(), plans.CROP_PREPARER,
                                 plans.E2E_PREPARER, plans.PREFLIGHT}
        for relative in sorted(files):
            target = self.mirror/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(HERE/'e2_plans.py' if relative == plans.GENERATOR else REPOSITORY/relative, target)
        self.mapping, self.full = {}, {}
        for key, source in real.sources.items():
            if source['frozen_selected']:
                paths = {}
                for kind, relative, value in (('image', source['image_relative'], source['image_sha256']),
                                              ('mask', source['mask_relative'], source['label_sha256'])):
                    path = self.priv/key[0]/relative
                    self.mapping[value] = write_nifti(path, source['shape'], 'full|'+value)
                    paths[kind] = path
                self.full[key] = paths
        for source in real.sources.values():
            if not source['frozen_selected']:
                for value in (source['image_sha256'], source['label_sha256']):
                    self.mapping.setdefault(value, hashlib.sha256(('never-used|'+value).encode()).hexdigest())
        self.hippocampus = {}
        for row in real.protocol['c5']:
            dims = (34+row['rank'] % 3, 50, 35)
            image = self.upg/'Task04_Hippocampus'/'imagesTr'/(row['source']+'.nii.gz')
            mask = self.upg/'Task04_Hippocampus'/'labelsTr'/(row['source']+'.nii.gz')
            self.mapping[row['image_sha256']] = write_nifti(image, dims, 'hippocampus|'+row['image_sha256'])
            self.mapping[row['label_sha256']] = write_nifti(mask, dims, 'hippocampus|'+row['label_sha256'])
            self.hippocampus[row['source']] = {'image': image, 'mask': mask, 'rank': row['rank']}
        for relative in (plans.PROTOCOL_MD, plans.PROTOCOL_JSON, plans.CROP_RECEIPT, plans.ELIGIBILITY):
            data = (self.mirror/relative).read_bytes()
            for real_value, synthetic in self.mapping.items():
                data = data.replace(real_value.encode(), synthetic.encode())
            (self.mirror/relative).write_bytes(data)
            check(not any(value.encode() in data for value in self.mapping), f'B: {relative}: every released-file SHA-256 replaced')
        self.roots = self.base/'roots.json'
        self.roots.write_text(json.dumps({
            'schema': 'radaccord-revision-roots-1', 'protocol_id': plans.PROTOCOL_ID,
            'roots': {'CLONE': str(self.mirror), 'PRIV': str(self.priv), 'UPG': str(self.upg), 'REVPRIV': str(self.revpriv)},
            'environments': {'ENV_PYR': str(self.base/'env'/'pyr'/'python.exe'),
                             'ENV_MIRP_B': str(self.base/'env'/'mirp'/'python.exe')},
            'visibility': 'synthetic self-test roots'}, indent=2)+'\n', encoding='utf-8')
        self.refresh()
        stub = self.mirror/STUB
        stub.write_text('"""Synthetic preparation code of the E2 plan self-test."""\n', encoding='utf-8')
        self.prostate_folder = self.revpriv/'E2e_prostate'/'extracted'/'Task05_Prostate'
        self.write_prostate_chain()
        self.manifests = {'E2c': self._e2c(), 'E2d': self._e2d(), 'E2e_hippocampus': self._hippocampus(),
                          'E2e_prostate': self._prostate()}
        for arm, manifest in self.manifests.items():
            self.write_manifest(arm, manifest)

    def refresh(self):
        """Synthetic revision freeze record binding the synthetic protocol files and roots manifest."""
        record = json.loads((REPOSITORY/plans.REVISION_FREEZE).read_text(encoding='utf-8'))
        record['protocol_files_sha256'][plans.PROTOCOL_MD] = sha(self.mirror/plans.PROTOCOL_MD)
        record['protocol_files_sha256'][plans.PROTOCOL_JSON] = sha(self.mirror/plans.PROTOCOL_JSON)
        record['private_roots_manifest']['sha256'] = sha(self.roots)
        (self.mirror/plans.REVISION_FREEZE).write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
        self.expected = dict(plans.FROZEN_SHA256)
        for relative in (plans.REVISION_FREEZE, plans.CROP_RECEIPT, plans.ELIGIBILITY):
            self.expected[relative] = sha(self.mirror/relative)

    def synthetic(self, value):
        return self.mapping[value]

    def code(self, arm):
        """code_sha256 as the preparers write it: their code files and the frozen procedures (and a stub)."""
        return {relative: sha(self.mirror/relative) for relative in (*plans.PREPARATION_CODE[arm], STUB)}

    def entry(self, identity, collection, basename, rank, context, image, mask, source_image, source_mask,
              eligible=True, reason=None, labels=None, verification=None):
        return {'id': identity, 'collection': collection, 'source_basename': basename,
                'modality': plans.MODALITY[collection], 'selection_rank': rank, 'context_mm': context,
                'image': None if image is None else str(image), 'mask': None if mask is None else str(mask),
                'image_sha256': None if image is None else sha(image), 'mask_sha256': None if mask is None else sha(mask),
                'source_image_sha256': source_image, 'source_mask_sha256': source_mask, 'eligible': eligible,
                'reason_code': reason, 'labels': labels, 'verification': {} if verification is None else verification}

    def manifest(self, arm, sources):
        return {'schema': plans.SCHEMA_PREPARED, 'arm': arm, 'created_utc': '2026-12-02T00:00:00+00:00',
                'code_sha256': self.code(arm), 'sources': sources}

    def context_box(self, value, context):
        (lower, upper), shape = value['frozen_box'], value['shape']
        margin = E2C_MARGIN[context]
        return ([max(low-margin, 0) for low in lower], [min(high+margin, size) for high, size in zip(upper, shape)])

    def _e2c(self):
        sources = []
        lung = sorted((value for value in self.real.sources.values()
                       if value['collection'] == 'Task06_Lung' and value['frozen_selected']), key=lambda value: value['rank'])
        for context in (30, 60):
            for value in lung:
                identity = f'Task06_Lung_{value["source"]}_ctx{context}'
                source_image, source_mask = self.synthetic(value['image_sha256']), self.synthetic(value['label_sha256'])
                lower, upper = self.context_box(value, context)
                replication = {'record_fields_equal': True, 'record_identical': True, 'image_sha256_equal': True,
                               'mask_sha256_equal': True}
                common = {**crop_labels('E2c'), 'arm_step': 'E2c Lung context series',
                          'procedure': procedure({'context_mm': float(context)}),
                          'frozen_10mm_replication': replication, 'flags': [], 'shared_source_bytes': []}
                if value['source'] == 'lung_025' and context == 60:
                    verification = {**common, 'crop': crop_record(lower, upper, value['shape'], context,
                                                                  'preparation_failed')}
                    sources.append(self.entry(identity, 'Task06_Lung', value['basename'], value['rank'], context, None,
                                              None, source_image, source_mask, False, plans.PREPARATION_FAILED,
                                              verification=verification))
                    continue
                folder = self.revpriv/'E2c'/'crops'
                image, mask = folder/f'{identity}_image.nii.gz', folder/f'{identity}_mask.nii.gz'
                dims = [high-low for low, high in zip(lower, upper)]
                write_nifti(image, dims, 'crop|'+identity)
                write_nifti(mask, dims, 'crop mask|'+identity)
                verification = {**common, 'crop': crop_record(lower, upper, value['shape'], context)}
                sources.append(self.entry(identity, 'Task06_Lung', value['basename'], value['rank'], context, image,
                                          mask, source_image, source_mask, verification=verification))
        return self.manifest('E2c', sources[::-1])

    def _e2d(self):
        sources = []
        # As written by the E2d preparation: source_excluded with the frozen codes in verification.eligibility,
        # or a failed frozen crop preparation of an eligible source.
        excluded = {'la_016': ['mask:foreground_fewer_than_8_voxels', 'mask:foreground_not_3d_extent'],
                    'lung_049': ['image:nonorthogonal_axes', 'mask:nonorthogonal_axes']}
        for value in sorted((value for value in self.real.sources.values() if not value['frozen_selected']),
                            key=lambda value: (value['collection'], value['rank'])):
            identity = f'{value["collection"]}_{value["source"]}'
            source_image, source_mask = self.synthetic(value['image_sha256']), self.synthetic(value['label_sha256'])
            common = {**crop_labels('E2d'), 'arm_step': 'E2d never-used cohort', 'procedure': procedure({}),
                      'flags': ['Section 3 item 2'] if value['source'] == 'la_005' else [], 'shared_source_bytes': []}
            if value['source'] in excluded:
                verification = {**common, 'eligibility': eligibility(False, excluded[value['source']], E2D_SHAPE),
                                'crop': {'status': 'source_excluded'}}
                sources.append(self.entry(identity, value['collection'], value['basename'], value['rank'], 10, None,
                                          None, source_image, source_mask, False, 'source_excluded',
                                          verification=verification))
                continue
            if value['source'] == 'lung_026':
                verification = {**common, 'eligibility': eligibility(True, [], E2D_SHAPE),
                                'crop': crop_record(E2D_LOWER, E2D_UPPER, E2D_SHAPE, 10, 'preparation_failed')}
                sources.append(self.entry(identity, value['collection'], value['basename'], value['rank'], 10, None,
                                          None, source_image, source_mask, False, plans.PREPARATION_FAILED,
                                          verification=verification))
                continue
            folder = self.revpriv/'E2d'/'crops'
            image, mask = folder/f'{identity}_image.nii.gz', folder/f'{identity}_mask.nii.gz'
            dims = [high-low for low, high in zip(E2D_LOWER, E2D_UPPER)]
            write_nifti(image, dims, 'crop|'+identity)
            write_nifti(mask, dims, 'crop mask|'+identity)
            verification = {**common, 'eligibility': eligibility(True, [], E2D_SHAPE),
                            'crop': crop_record(E2D_LOWER, E2D_UPPER, E2D_SHAPE, 10)}
            sources.append(self.entry(identity, value['collection'], value['basename'], value['rank'], 10, image, mask,
                                      source_image, source_mask, verification=verification))
        return self.manifest('E2d', sources)

    def _hippocampus(self):
        """As e2e_prepare.py writes it: every source source-eligible with reason_code null and the released files;
        per-label codes; the frozen source-domain codes recorded as information in
        verification.eligibility.frozen_source_domain_codes (Section 7.6: eligibility per label only)."""
        sources = []
        for name, value in self.hippocampus.items():
            labels = {str(label): label_entry(True, 300+label, [10, 12, 9]) for label in (1, 2)}
            label_reasons = {'1': [], '2': []}
            if name == 'hippocampus_026':
                labels['2'] = label_entry(False, 5, [2, 3, 1], plans.LABEL_FEWER_THAN_8)
                label_reasons['2'] = [plans.LABEL_FEWER_THAN_8]
            if name == 'hippocampus_257':
                labels['1'] = label_entry(False, 40, [5, 1, 8], plans.LABEL_NOT_3D)
                label_reasons['1'] = [plans.LABEL_NOT_3D]
            identity = f'Task04_Hippocampus_{name}'
            verification = e2e_verification('development-exposed', [], label_reasons, HIPPOCAMPUS_FINDINGS.get(name, []),
                                            extent='full released subvolume, no crop')
            sources.append(self.entry(identity, 'Task04_Hippocampus', name+'.nii.gz', value['rank'], None, value['image'],
                                      value['mask'], sha(value['image']), sha(value['mask']), True, None,
                                      labels=labels, verification=verification))
        return self.manifest('E2e_hippocampus', sources)

    def prostate_files(self, name):
        four = self.prostate_folder/'imagesTr'/f'{name}.nii.gz'
        mask = self.prostate_folder/'labelsTr'/f'{name}.nii.gz'
        if not four.exists():
            write_nifti(four, (320, 320, 20, 2), 'prostate 4d|'+name)
            write_nifti(mask, (320, 320, 20), 'prostate label|'+name)
        return four, mask

    def write_prostate_chain(self, md5=plans.PROSTATE_MD5, names=PROSTATE):
        """Public download, extraction and inventory records, chained by SHA-256 as e2e_prepare.py writes them."""
        folder = self.mirror/plans.E2E_RESULTS

        def header(step):
            return {'protocol_id': plans.PROTOCOL_ID, 'label': plans.LABEL, 'arm': 'E2e_prostate', 'step': step,
                    'mode': 'study', 'exposure': 'never used by this project', 'protocol_section': '7.6'}
        archive_sha = hashlib.sha256(b'synthetic Task05_Prostate archive').hexdigest()
        download = {'schema': plans.PROSTATE_SCHEMAS['download'], **header('prostate-download'),
                    'collection': 'Task05_Prostate', 'attempt': 1, 'deviation': None,
                    'url': self.real.protocol['e2']['E2e']['prostate']['source']['url'], 'bytes': 239839232,
                    'md5': md5, 'sha256': archive_sha, 'md5_expected': plans.PROSTATE_MD5,
                    'md5_equal': md5 == plans.PROSTATE_MD5, 'status': 'verified', 'archive_file': 'Task05_Prostate.tar'}
        archive = {'file': 'Task05_Prostate.tar', 'download_attempt': 1, 'bytes': 239839232, 'md5': md5,
                   'sha256': archive_sha, 'md5_equal_to_pinned': md5 == plans.PROSTATE_MD5,
                   'download_record': 'prostate_download_record.json',
                   'download_record_sha256': write_json(folder/'prostate_download_record.json', download)}
        extraction = {'schema': plans.PROSTATE_SCHEMAS['extraction'], **header('prostate-extract'),
                      'created_utc': '2026-12-02T00:00:00+00:00', 'archive': archive, 'extracted_files': []}
        training = []
        for index, number in enumerate(names):
            name = f'prostate_{number}'
            four, mask = self.prostate_files(name)
            training.append({'index': index, 'id': f'Task05_Prostate_{name}', 'source_basename': f'{name}.nii.gz',
                             'image': f'./imagesTr/{name}.nii.gz', 'label': f'./labelsTr/{name}.nii.gz',
                             'image_sha256': sha(four), 'label_sha256': sha(mask)})
        inventory = {'schema': plans.PROSTATE_SCHEMAS['inventory'], **header('prostate-extract'),
                     'created_utc': '2026-12-02T00:00:00+00:00', 'collection': 'Task05_Prostate', 'archive': archive,
                     'dataset_json_sha256': hashlib.sha256(b'synthetic dataset.json').hexdigest(),
                     'training_pairs_listed': len(training), 'numTraining_field': len(training),
                     'numTraining_equal_to_listing': True, 'training_files_missing': 0, 'training': training}
        self.chain = {'archive': archive, 'dataset_json_sha256': inventory['dataset_json_sha256'],
                      'training_pairs_listed': len(training),
                      'extraction_sha256': write_json(folder/'prostate_extraction_record.json', extraction),
                      'inventory_sha256': write_json(folder/'prostate_inventory.json', inventory)}

    def write_prostate_record(self):
        """Public preparation record binding the receipt, the private manifest, the inventory and the extraction."""
        manifest = json.loads(self.manifest_path('E2e_prostate').read_text(encoding='utf-8'))
        record = {'schema': plans.PROSTATE_SCHEMAS['record'], 'protocol_id': plans.PROTOCOL_ID, 'label': plans.LABEL,
                  'arm': 'E2e_prostate', 'step': 'prostate-prepare', 'mode': 'study',
                  'exposure': 'never used by this project', 'protocol_section': '7.6',
                  'created_utc': manifest['created_utc'], 'code_sha256': manifest['code_sha256'],
                  'provenance': {'collection': 'Task05_Prostate', 'archive': self.chain['archive'],
                                 'extraction_record': 'prostate_extraction_record.json',
                                 'extraction_record_sha256': self.chain['extraction_sha256'],
                                 'inventory_record': 'prostate_inventory.json',
                                 'inventory_record_sha256': self.chain['inventory_sha256'],
                                 'dataset_json_sha256': self.chain['dataset_json_sha256'],
                                 'training_pairs_listed': self.chain['training_pairs_listed']},
                  'receipt': Path(RECEIPTS['E2e_prostate']).name, 'receipt_sha256': sha(self.receipt_path('E2e_prostate')),
                  'private_manifest_sha256': sha(self.manifest_path('E2e_prostate'))}
        write_json(self.mirror/plans.PROSTATE_RECORD, record)

    def prostate_source(self, number, kind='eligible', labels=None):
        """kind: eligible (T2 file written and verified), preparation (T2 channel unavailable, so the category is
        preparation_or_verification_failed) or ineligible (a frozen domain code on the extracted T2 image, so the
        category is source_excluded). The specific code is in verification.eligibility.source_reasons."""
        name = f'prostate_{number}'
        four, mask = self.prostate_files(name)
        image = self.revpriv/'E2e_prostate'/'t2'/f'Task05_Prostate_{name}_image.nii.gz'
        if kind != 'preparation' and not image.exists():
            write_nifti(image, (320, 320, 20), 'prostate t2|'+name)
        labels = labels or {str(label): label_entry(True, 900*label, [30, 28, 12]) for label in (1, 2)}
        label_reasons = {key: [] if value['eligible'] else [value['reason_code']] for key, value in labels.items()}
        if kind == 'eligible':
            verification = e2e_verification('never used by this project', [], label_reasons,
                                            t2_extraction={'channel_index': 0}, t2_verification=deepcopy(T2_BLOCK))
            return self.entry(f'Task05_Prostate_{name}', 'Task05_Prostate', f'{name}.nii.gz', None, None, image, mask,
                              sha(four), sha(mask), labels=labels, verification=verification)
        specific = 'image:t2_channel_unavailable' if kind == 'preparation' else 'image:nonorthogonal_axes'
        code = plans.PREPARATION_FAILED if kind == 'preparation' else plans.SOURCE_EXCLUDED
        labels = {key: label_entry(False, value['voxels'], value['bbox_extent'], code) for key, value in labels.items()}
        extra = {'t2_extraction': {'source_shape': [320, 320, 20, 2]}}
        if kind != 'preparation':
            extra['t2_verification'] = deepcopy(T2_BLOCK)
        verification = e2e_verification('never used by this project', [specific],
                                        {key: [] for key in labels}, **extra)
        return self.entry(f'Task05_Prostate_{name}', 'Task05_Prostate', f'{name}.nii.gz', None, None,
                          None if kind == 'preparation' else image, mask, sha(four), sha(mask), False, code,
                          labels=labels, verification=verification)

    def _prostate(self):
        sources = []
        for number in PROSTATE:
            labels = None
            if number == '04':
                labels = {'1': label_entry(False, 6, [3, 2, 1], plans.LABEL_FEWER_THAN_8),
                          '2': label_entry(True, 1800, [30, 28, 12])}
            kind = {'07': 'preparation', '09': 'ineligible'}.get(number, 'eligible')
            sources.append(self.prostate_source(number, kind, labels))
        return self.manifest('E2e_prostate', sources)

    def manifest_path(self, arm):
        return self.revpriv/arm/'prepared_manifest.json'

    def receipt_path(self, arm, name=None):
        return self.mirror/plans.RESULTS/(name or RECEIPTS[arm])

    def write_manifest(self, arm, manifest, receipt=True):
        path = self.manifest_path(arm)
        write_json(path, manifest)
        if receipt:
            view = deepcopy(manifest)
            for source in view['sources']:
                source.pop('image')
                source.pop('mask')
            write_json(self.receipt_path(arm), view)
            if arm == 'E2e_prostate':
                self.write_prostate_record()

    def prostate_paths(self):
        return [self.mirror/plans.E2E_RESULTS/name for name in (
            'prostate_preparation_record.json', 'prostate_inventory.json', 'prostate_extraction_record.json',
            'prostate_download_record.json')]

    @contextmanager
    def patched(self, *paths):
        """Restore the listed files (bytes, or absence) and the synthetic freeze record afterwards."""
        saved = {Path(path): Path(path).read_bytes() if Path(path).is_file() else None for path in paths}
        chain = deepcopy(self.chain)
        try:
            yield
        finally:
            for path, data in saved.items():
                if data is None:
                    if path.is_dir():
                        shutil.rmtree(path)
                    elif path.exists():
                        path.unlink()
                else:
                    path.write_bytes(data)
            self.chain = chain
            self.refresh()

    @contextmanager
    def manifest_edit(self, arm, change, receipt=True):
        extra = self.prostate_paths() if arm == 'E2e_prostate' else []
        with self.patched(self.manifest_path(arm), self.receipt_path(arm), *extra):
            manifest = deepcopy(self.manifests[arm])
            change(manifest)
            self.write_manifest(arm, manifest, receipt)
            yield

    def source(self, manifest, identity):
        return next(source for source in manifest['sources'] if source['id'] == identity)

    def outputs_absent(self, plan_set):
        public = self.mirror/plans.RESULTS/plans.ARM_FOLDER[plan_set]/'plans'
        return not any(public.glob(f'{plan_set}_*')) and not (self.revpriv/plan_set/'plans').exists()


def build(world, plan_set, write=True, roots=None):
    return plans.build_plan_set(plan_set, roots or world.roots, expected=world.expected, write=write)


def verify(world, plan_set):
    return plans.verify_plan_set(plan_set, world.roots, expected=world.expected)


def check_plan_set(world, plan_set, result):
    expect = EXPECT[plan_set]
    summary = result['summary']
    public = world.mirror/plans.RESULTS/plans.ARM_FOLDER[plan_set]/'plans'
    index_path = public/f'{plan_set}_plan_index.json'
    index = json.loads(index_path.read_text(encoding='utf-8'))
    check(summary['written'] and summary['index_sha256'] == sha(index_path) and index['plan_set'] == plan_set and
          index['label'] == plans.LABEL and index['protocol_id'] == plans.PROTOCOL_ID,
          f'B: {plan_set}: index written with the protocol label and its SHA-256 reported')
    denominators = index['denominators']
    check(denominators['intention_to_evaluate_pairs'] == expect['intention'] and
          denominators['not_planned_pairs'] == expect['not_planned'] and
          denominators['not_constructible_pairs'] == expect['not_constructible'] and
          denominators['not_attempted_pairs'] == expect['not_planned']-expect['not_constructible'] and
          denominators['planned_pairs'] == sum(expect['plans'].values()) == expect['intention']-expect['not_planned'],
          f'B: {plan_set}: {expect["intention"]} intention-to-evaluate pairs = {sum(expect["plans"].values())} planned + '
          f'{expect["not_planned"]} not planned ({expect["not_constructible"]} not constructible)')
    record = json.loads((world.mirror/index['not_planned_record']['file']).read_text(encoding='utf-8'))
    states = {plans.RULES[rule] for rule in plans.RULES}
    check(sha(world.mirror/index['not_planned_record']['file']) == index['not_planned_record']['sha256'] and
          len(record['slots']) == expect['not_planned'] and record['totals']['intention_to_evaluate_pairs'] ==
          expect['intention'] and all(slot['final_state'] == plans.RULES[slot['rule']] and slot['final_state'] in
                                      states and 'source_eligible' in slot and isinstance(slot['flags'], list)
                                      for slot in record['slots']) and
          sum(slot['final_state'] == 'not_constructible' for slot in record['slots']) == expect['not_constructible'],
          f'B: {plan_set}: not-planned record complete, bound by the index, final state given by each rule')
    private_path = world.revpriv/plan_set/'plans'/f'{plan_set}_plans_private.json'
    private = json.loads(private_path.read_text(encoding='utf-8'))
    check(private['public_index_sha256'] == sha(index_path) and summary['private_record_sha256'] == sha(private_path),
          f'B: {plan_set}: private record binds the index; its SHA-256 is reported')
    names = [entry['plan_id'] for entry in index['plans']]
    check(names == list(expect['plans']), f'B: {plan_set}: plans in the expected order {names}')
    frozen_harness = plans.harness_definitions(REPOSITORY/plans.FROZEN_HARNESS)
    required = frozen_harness[1]['REQUIRED_FREEZE_FILES']
    namespace = plans.load_harness(world.mirror)
    prepared = index['prepared'] or {'records_sha256': {}, 'code_sha256': {}}
    for entry in index['plans']:
        name, engine = entry['plan_id'], entry['engine']
        plan_path, freeze_path = world.mirror/entry['plan'], world.mirror/entry['freeze']
        manifest_path = world.revpriv/plan_set/'plans'/f'{name}_inputs.json'
        check(entry['created'] and sha(plan_path) == entry['plan_sha256'] and sha(freeze_path) == entry['freeze_sha256']
              and sha(manifest_path) == entry['harness_input_manifest_sha256'],
              f'B: {name}: plan, freeze and input manifest equal the index')
        plan = json.loads(plan_path.read_text(encoding='utf-8'))
        namespace['validate_plan'](plan)
        slots = namespace['planned_slots'](plan, engine)
        other = [value for value in plans.ENGINES if value != engine][0]
        check(len(slots) == expect['plans'][name] == entry['planned_slots'] and not namespace['planned_slots'](plan, other)
              and {item['collection'] for item in plan['inputs']} == {entry['collection']},
              f'B: {name}: {len(slots)} slots for {engine}, none for {other}, one collection')
        check(plan['mode'] == 'coverage' and plan['repeats'] == 1 and plan['warmup_pairs_per_worker'] == 0 and
              plan['native_threads'] == 1 and all(item['kind'] == 'image' and set(item) <= {
                  'id', 'kind', 'modality', 'image_sha256', 'mask_sha256', 'collection', 'selection_rank'}
                  and {'image_sha256', 'mask_sha256', 'collection'} <= set(item) for item in plan['inputs']),
              f'B: {name}: coverage, one repeat, no warm-up, one thread, hash-bound image inputs')
        freeze = namespace['verify_freeze'](freeze_path, plan_path, manifest_path)
        recorded = {**index['bound_files_sha256'], **prepared['code_sha256'], **prepared['records_sha256'],
                    index['not_planned_record']['file']: index['not_planned_record']['sha256']}
        if index['prepared'] is not None:
            recorded[index['prepared']['receipt']] = index['prepared']['receipt_sha256']
        check(freeze['plan_sha256'] == sha(plan_path) and freeze['private_inputs_sha256'] == sha(manifest_path) and
              set(required) <= set(freeze['files']) and plans.HARNESS in freeze['files'] and
              plans.GENERATOR in freeze['files'] and all(freeze['files'].get(key) == value for key, value in recorded.items())
              and set(freeze['environments']) == {engine} and freeze['environments'][engine]['revision_environment'] ==
              plans.ENVIRONMENTS[engine],
              f'B: {name}: freeze verifies and binds plan, inputs, harness, generator and every recorded file with the '
              f'recorded SHA-256')
        expect_value_error(lambda freeze_path=freeze_path, plan_path=plan_path: namespace['verify_freeze'](
            freeze_path, plan_path, world.manifest_path('E2d')), f'B: {name}: freeze refuses another private manifest')
        text = plan_path.read_text(encoding='utf-8')
        frozen = json.loads((REPOSITORY/plans.COVERAGE_PLAN).read_text(encoding='utf-8'))
        frozen = {flow['id']: flow for flow in frozen['workflows']}
        check(all(flow['configs'] == {engine: frozen[flow['id']]['configs'][engine]} and
                  flow['modalities'] == frozen[flow['id']]['modalities'] and
                  plans.config_block(engine, frozen[flow['id']]['configs'][engine]) in text for flow in plan['workflows']),
              f'B: {name}: workflow configurations are the frozen ones byte for byte')
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        check(set(manifest) == {item['id'] for item in plan['inputs']} and all(
            [sha(manifest[item['id']][key]) for key in ('image', 'mask')] == [item['image_sha256'], item['mask_sha256']]
            and all(Path(manifest[item['id']][key]).is_absolute() and not plans.inside(manifest[item['id']][key], world.mirror)
                    for key in ('image', 'mask')) for item in plan['inputs']),
              f'B: {name}: input manifest lists exactly the plan inputs with matching file hashes outside the repository')
        settings = entry['run_settings']
        kind = entry['kind']
        capped, serial = kind in ('full_volume', 'full_released_volume'), kind in ('full_volume', 'context_crop')
        vectors = plan_set in ('E2a', 'E2b', 'E2c', 'E2c_full')
        options = (['--vector-dir', '<vector_dir>'] if vectors else []) + \
            (['--memory-cap-mib', '12288'] if capped else []) + \
            (['--label', str(entry['roi_label'])] if plan_set.startswith('E2e') else [])
        check(settings['timeout_seconds_per_pair'] == plan['timeout_seconds_per_pair'] == (1800 if serial else 300) and
              settings['memory_cap_mib'] == (12288 if capped else None) and
              settings['retain_native_vectors'] is vectors and
              settings['max_concurrent_workers'] == (1 if serial else 6) and settings['harness_options'] == options and
              settings['environment'] == plans.ENVIRONMENTS[engine] and plan['revision']['run_settings'] == settings,
              f'B: {name}: run settings: timeout {settings["timeout_seconds_per_pair"]} s, memory cap '
              f'{settings["memory_cap_mib"]}, vectors {settings["retain_native_vectors"]}, label {settings["roi_label"]}, '
              f'max workers {settings["max_concurrent_workers"]}')
        command = next(value for value in private['plans'] if value['plan_id'] == name)['command']
        check(command[:5] == [json.loads(world.roots.read_text())['environments'][settings['environment']], '-I', '-X',
                              'utf8', '-B'] and command[command.index('--plan')+1] == str(plan_path) and
              command[command.index('--freeze')+1] == str(freeze_path) and
              command[command.index('--private-inputs')+1] == str(manifest_path) and
              ('--memory-cap-mib' in command) is capped and ('--vector-dir' in command) is settings['retain_native_vectors']
              and (command[command.index('--label')+1] == str(entry['roi_label']) if plan_set.startswith('E2e')
                   else '--label' not in command),
              f'B: {name}: private harness command carries the plan, freeze, manifest and options')
    for path in sorted(public.glob(f'{plan_set}*')) + sorted(public.glob('*.json')):
        text = path.read_text(encoding='utf-8')
        check(not plans.PATH_PATTERN.search(text) and str(world.base) not in text and str(world.base).replace('\\', '/')
              not in text, f'B: {path.name} is path-free')
    return index, record


def plan_of(world, index, plan_id):
    entry = next(entry for entry in index['plans'] if entry['plan_id'] == plan_id)
    return json.loads((world.mirror/entry['plan']).read_text(encoding='utf-8'))


def part_b_positive(scratch, real):
    world = World(scratch/'w1', real)
    results = {}
    for plan_set in plans.PLAN_SETS:
        results[plan_set] = build(world, plan_set)
        index, record = check_plan_set(world, plan_set, results[plan_set])
        results[plan_set]['record'] = record
        results[plan_set]['index'] = index
    # Arm-specific content.
    slots = results['E2a']['record']['slots']
    check(all(slot['engine'] == 'mirp' and slot['workflow'] == 'identity_ct' and slot['reason'] == plans.MEMORY_REASON
              and slot['final_state'] == 'not_attempted' and slot['predicted_peak_mib'] > 12288 and
              slot['plan_id'] == 'E2a_lung_mirp' and slot['source_eligible'] is True for slot in slots) and
          {slot['source_id'] for slot in slots} == {f'Task06_Lung_{name}' for name in
                                                    ('lung_074', 'lung_020', 'lung_025', 'lung_073')},
          'B: E2a: the 4 MIRP Lung identity slots are recorded as not_attempted: predicted to exceed host memory')
    slots = results['E2c_full']['record']['slots']
    check({slot['source_id'] for slot in slots if slot['engine'] == 'pyradiomics'} == {'Task06_Lung_lung_073'} and
          len([slot for slot in slots if slot['engine'] == 'pyradiomics']) == 2 and
          len([slot for slot in slots if slot['engine'] == 'mirp']) == 18 and
          {slot['source_id'] for slot in slots if slot['engine'] == 'mirp'} ==
          {f'Task06_Lung_{name}' for name in ('lung_029', 'lung_074', 'lung_095', 'lung_028', 'lung_020', 'lung_025',
                                              'lung_073', 'lung_069', 'lung_070')} and
          all(slot['reason'] == plans.MEMORY_REASON and slot['predicted_peak_mib'] > 12288 for slot in slots),
          'B: E2c_full: full-volume slots not attempted under the memory rule: PyRadiomics lung_073 (2), MIRP 9 sources (18)')
    slots = results['E2c']['record']['slots']
    check(len(slots) == 4 and all(slot['input_id'] == 'Task06_Lung_lung_025_ctx60' and slot['final_state'] ==
                                  'not_constructible' and slot['rule'] == 'preparation_failure' and slot['reason'] ==
                                  'not_constructible: preparation failed (preparation_or_verification_failed)' and
                                  slot['source_eligible'] is True for slot in slots) and
          results['E2c']['record']['sources']['Task06_Lung_ctx60'] == {
              'listed': 12, 'source_eligible': 12, 'source_ineligible': 0, 'source_eligibility_not_assessed': 0,
              'input_ready': 11, 'preparation_failed': 1},
          'B: E2c: the failed 60-mm crop stays in the denominator as not_constructible (4 slots), source eligible')
    plan = plan_of(world, results['E2c']['index'], 'E2c_ctx30_pyradiomics')
    check([item['selection_rank'] for item in plan['inputs']] == list(range(1, 13)) and
          plan['inputs'][0]['id'] == 'Task06_Lung_lung_037_ctx30', 'B: E2c: inputs ordered by frozen rank')
    check(results['E2c']['index']['reused_reference']['slots'] == 48 and
          results['E2c_full']['index']['reused_reference'] is None and
          results['E2c_full']['index']['prepared'] is None and results['E2c_full']['index']['memory_rule'] is not None,
          'B: E2c_full is planned without the context crops; the E0b reference is recorded on E2c')
    slots = results['E2d']['record']['slots']
    check({(slot['input_id'], slot['reason_code'], slot['rule'], slot['final_state'], slot['source_eligible'])
           for slot in slots} ==
          {('Task02_Heart_la_016', 'source_excluded', 'source_eligibility', 'not_attempted', False),
           ('Task06_Lung_lung_049', 'source_excluded', 'source_eligibility', 'not_attempted', False),
           ('Task06_Lung_lung_026', plans.PREPARATION_FAILED, 'preparation_failure', 'not_constructible', True)} and
          len(slots) == 18 and
          all(slot['detailed_reason_codes'] == ['image:nonorthogonal_axes', 'mask:nonorthogonal_axes']
              for slot in slots if slot['input_id'] == 'Task06_Lung_lung_049') and
          all(slot['detailed_reason_codes'] == ['mask:foreground_fewer_than_8_voxels', 'mask:foreground_not_3d_extent']
              for slot in slots if slot['input_id'] == 'Task02_Heart_la_016') and
          all(slot['detailed_reason_codes'] == [] for slot in slots if slot['input_id'] == 'Task06_Lung_lung_026'),
          'B: E2d: ineligible sources (not_attempted) and a failed crop (not_constructible) stay in the denominator with '
          'their reason codes and the frozen codes of their verification')
    check(results['E2d']['record']['sources'] == {
        'Task02_Heart': {'listed': 8, 'source_eligible': 7, 'source_ineligible': 1, 'source_eligibility_not_assessed': 0,
                         'input_ready': 7, 'preparation_failed': 0},
        'Task06_Lung': {'listed': 51, 'source_eligible': 50, 'source_ineligible': 1, 'source_eligibility_not_assessed': 0,
                        'input_ready': 49, 'preparation_failed': 1}},
          'B: E2d: the not-planned record gives listed, source-eligible, ready and failed sources by collection')
    flagged = {}
    for plan_set in ('E2a', 'E2b', 'E2d'):
        for entry in results[plan_set]['index']['plans']:
            plan = plan_of(world, results[plan_set]['index'], entry['plan_id'])
            flagged[entry['plan_id']] = [(flag['input_id'], flag['workflows']) for flag in plan['revision']['flags']]
    check(flagged == {'E2a_heart_pyradiomics': [('Task02_Heart_la_014_full', None)],
                      'E2a_heart_mirp': [('Task02_Heart_la_026_full', ['identity_mr'])],
                      'E2a_lung_pyradiomics': [], 'E2a_lung_mirp': [],
                      'E2b_pyradiomics': [('Task02_Heart_la_026_full', ['cubic_2_mr'])],
                      'E2b_mirp': [('Task02_Heart_la_026_full', ['cubic_2_mr'])],
                      'E2d_heart_pyradiomics': [('Task02_Heart_la_005', None)],
                      'E2d_heart_mirp': [('Task02_Heart_la_005', None)], 'E2d_lung_pyradiomics': [], 'E2d_lung_mirp': []},
          'B: Section 3 flags: la_014 x PyRadiomics in E2a, la_005 in E2d, and the slots of la_026 (same image as '
          'la_005) under the probed workflows: E2a MIRP identity, E2b PyRadiomics and MIRP cubic')
    shared = {}
    for plan_set in ('E2a', 'E2b', 'E2d'):
        for entry in results[plan_set]['index']['plans']:
            for unit in plan_of(world, results[plan_set]['index'], entry['plan_id'])['revision']['units']:
                if 'released_image_shared_with' in unit:
                    shared.setdefault(plan_set, set()).add((unit['input_id'], tuple(unit['released_image_shared_with'])))
    check(shared == {'E2a': {('Task02_Heart_la_026_full', ('Task02_Heart_la_005',))},
                     'E2b': {('Task02_Heart_la_026_full', ('Task02_Heart_la_005',))},
                     'E2d': {('Task02_Heart_la_005', ('Task02_Heart_la_026',))}} and
          [group['source_ids'] for group in results['E2d']['index']['shared_released_images']] ==
          [['Task02_Heart_la_005', 'Task02_Heart_la_026']] and
          not results['E2e_prostate']['index']['shared_released_images'],
          'B: byte-identical released images (la_005, la_026 in Appendix C.3) are recorded on units and indexes')
    slots = results['E2e_hippocampus']['record']['slots']
    recorded = 'Task04_Hippocampus_hippocampus_123'
    check({(slot['input_id'], slot['roi_label'], slot['rule'], slot['reason_code'], slot['final_state'],
            slot['source_eligible']) for slot in slots} ==
          {('Task04_Hippocampus_hippocampus_257', 1, 'label_eligibility', plans.LABEL_NOT_3D, 'not_attempted', True),
           ('Task04_Hippocampus_hippocampus_026', 2, 'label_eligibility', plans.LABEL_FEWER_THAN_8, 'not_attempted',
            True)} and
          len(slots) == 12 and
          len([slot for slot in slots if slot['input_id'] == 'Task04_Hippocampus_hippocampus_257']) == 6 and
          len([slot for slot in slots if slot['input_id'] == 'Task04_Hippocampus_hippocampus_026']) == 6 and
          not any(slot['rule'] == 'source_eligibility' or slot['input_id'] == recorded for slot in slots) and
          all(slot['detailed_reason_codes'] == [plans.LABEL_FEWER_THAN_8] for slot in slots
              if slot['input_id'] == 'Task04_Hippocampus_hippocampus_026') and
          all(slot['detailed_reason_codes'] == [plans.LABEL_NOT_3D] for slot in slots
              if slot['input_id'] == 'Task04_Hippocampus_hippocampus_257'),
          'B: E2e Hippocampus: exactly 12 not-planned slots, all not_attempted under label_eligibility with the source '
          'eligible: 6 of hippocampus_257 label 1 (not 3D) and 6 of hippocampus_026 label 2 (fewer than 8 voxels); no '
          'source_eligibility slot and no slot of hippocampus_123')
    index = results['E2e_hippocampus']['index']
    receipt = json.loads(world.receipt_path('E2e_hippocampus').read_text(encoding='utf-8'))
    unit = world.source(receipt, recorded)
    record_text = (world.mirror/index['not_planned_record']['file']).read_text(encoding='utf-8')
    check(results['E2e_hippocampus']['record']['sources'] == {'Task04_Hippocampus': {
        'listed': 24, 'source_eligible': 24, 'source_ineligible': 0, 'source_eligibility_not_assessed': 0,
        'input_ready': 24, 'preparation_failed': 0}} and
          all(recorded in {item['id'] for item in plan_of(world, index, entry['plan_id'])['inputs']}
              for entry in index['plans']) and
          all(len(plan_of(world, index, entry['plan_id'])['inputs']) == 23 for entry in index['plans']),
          'B: E2e Hippocampus: 24 of 24 sources source-eligible and input-ready; 23 inputs in every plan; hippocampus_123 '
          'is planned in every plan')
    check(unit['eligible'] is True and unit['reason_code'] is None and
          unit['verification']['eligibility']['source_reasons'] == [] and
          unit['verification']['eligibility']['frozen_source_domain_codes'] == ['image:nonorthogonal_axes'] and
          'image:nonorthogonal_axes' not in record_text and
          not any('image:nonorthogonal_axes' in (world.mirror/item['plan']).read_text(encoding='utf-8')
                  for item in index['plans']),
          'B: E2e Hippocampus: the frozen source-domain code of hippocampus_123 (image:nonorthogonal_axes) is recorded '
          'only in verification.eligibility.frozen_source_domain_codes; it excludes nothing')
    plan = plan_of(world, index, 'E2e_hippocampus_label2_pyradiomics')
    check(index['status_label'] == plans.DEVELOPMENT_EXPOSED and plan['revision']['status_label'] ==
          plans.DEVELOPMENT_EXPOSED and results['E2e_hippocampus']['record']['status_label'] == plans.DEVELOPMENT_EXPOSED
          and plan['revision']['roi_label'] == 2 and plan['revision']['label_implementation'] == plans.LABEL_IMPLEMENTATION,
          'B: E2e Hippocampus: development-exposed label on index, plans and record; label-2 plan states its label')
    slots = results['E2e_prostate']['record']['slots']
    check({(slot['input_id'], slot['roi_label'], slot['rule'], slot['final_state'], slot['source_eligible'],
            slot['reason_code'], tuple(slot['detailed_reason_codes'])) for slot in slots} ==
          {('Task05_Prostate_prostate_04', 1, 'label_eligibility', 'not_attempted', True, plans.LABEL_FEWER_THAN_8,
            (plans.LABEL_FEWER_THAN_8,)),
           ('Task05_Prostate_prostate_07', 1, 'preparation_failure', 'not_constructible', None, plans.PREPARATION_FAILED,
            ('image:t2_channel_unavailable',)),
           ('Task05_Prostate_prostate_07', 2, 'preparation_failure', 'not_constructible', None, plans.PREPARATION_FAILED,
            ('image:t2_channel_unavailable',)),
           ('Task05_Prostate_prostate_09', 1, 'source_eligibility', 'not_attempted', False, plans.SOURCE_EXCLUDED,
            ('image:nonorthogonal_axes',)),
           ('Task05_Prostate_prostate_09', 2, 'source_eligibility', 'not_attempted', False, plans.SOURCE_EXCLUDED,
            ('image:nonorthogonal_axes',))},
          'B: E2e Prostate: a preparation failure (not_constructible, eligibility not assessed), a source exclusion and '
          'an ineligible label stay in the denominator; reason codes are the categories of E2c/E2d with the specific '
          'codes in detailed_reason_codes')
    index = results['E2e_prostate']['index']
    check(index['prepared']['training_pairs_listed'] == 7 and index['denominators']['intention_to_evaluate_pairs'] == 84
          and set(index['prepared']['records_sha256']) == {f'{plans.E2E_RESULTS}/{name}' for name in (
              'prostate_preparation_record.json', 'prostate_inventory.json', 'prostate_extraction_record.json',
              'prostate_download_record.json')},
          'B: E2e Prostate: denominator 12 x the 7 inventory training pairs; preparation, inventory, extraction and '
          'download records bound in the index and the freezes')
    check(all('selection_rank' not in item for entry in index['plans']
              for item in plan_of(world, index, entry['plan_id'])['inputs']) and index['status_label'] is None,
          'B: E2e Prostate: inputs have no selection rank')
    for plan_set in ('E2e_hippocampus', 'E2e_prostate'):
        memory = results[plan_set]['index']['memory_rule']
        check(memory['cap_mib'] == 12288 and 0 < memory['largest_predicted_peak_mib'] < 12288,
              f'B: {plan_set}: runtime watchdog recorded; largest predicted peak {memory["largest_predicted_peak_mib"]:.1f} '
              'MiB below the cap')
    dims = {}
    for plan_set in ('E2c', 'E2d', 'E2e_prostate', 'E2c_full'):
        for entry in results[plan_set]['index']['plans']:
            for unit in plan_of(world, results[plan_set]['index'], entry['plan_id'])['revision']['units']:
                dims[unit['input_id']] = unit['header_dimensions']
    lung_037 = real.sources[('Task06_Lung', 'lung_037')]
    lower, upper = world.context_box(lung_037, 60)
    check(dims['Task06_Lung_lung_037_ctx60'] == [high-low for low, high in zip(lower, upper)] and
          dims['Task02_Heart_la_010'] == [70, 73, 82] and dims['Task05_Prostate_prostate_00'] == [320, 320, 20] and
          dims['Task06_Lung_lung_037_full'] == [512, 512, 126],
          'B: plan units record the header dimensions of every input')
    memory = results['E2a']['index']['memory_rule']
    check(memory['sources']['Task06_Lung_lung_073']['attempted']['pyradiomics_resampled'] is False and
          memory['sources']['Task02_Heart_la_007']['source_mvox'] == 13.312 and len(memory['sources']) == 24,
          'B: E2a index records the memory-rule table of the 24 full volumes')
    # In-memory regeneration gives identical bytes.
    ctx = plans.Context(world.mirror, world.expected)
    roots = plans.load_roots(world.roots, ctx)
    for plan_set in plans.PLAN_SETS:
        built = plans.build_outputs(ctx, roots, plan_set)
        check(built['not_planned_text'] == (world.mirror/built['not_planned_path']).read_text(encoding='utf-8') and all(
            value['plan_text'] == (world.mirror/value['public_plan']).read_text(encoding='utf-8') and
            value['manifest_text'] == value['private_manifest'].read_text(encoding='utf-8')
            for value in built['plans'] if 'plan' in value), f'B: {plan_set}: regeneration gives identical bytes')
        verified = verify(world, plan_set)
        check(verified['summary']['verified_plans'] == len(EXPECT[plan_set]['plans']) and
              verified['summary']['private_record_sha256'] == results[plan_set]['summary']['private_record_sha256'],
              f'B: {plan_set}: --verify passes before the first worker and reports the private record SHA-256')
        expect_failure(lambda plan_set=plan_set: build(world, plan_set), 'already exist',
                       f'B: {plan_set}: a second generation')
    part_b_verify_tampering(world, results)
    return world


def part_b_verify_tampering(world, results):
    """--verify detects every change between generation and the first worker."""
    crop = world.revpriv/'E2d'/'crops'/'Task02_Heart_la_010_image.nii.gz'
    index = results['E2d']['index']
    entry = index['plans'][0]
    private = world.revpriv/'E2d'/'plans'/'E2d_plans_private.json'
    cases = [
        (crop, lambda path: path.write_bytes(path.read_bytes()+b'\x00'), 'differs from the plan',
         'a changed input file'),
        (world.mirror/entry['plan'], lambda path: path.write_bytes(path.read_bytes()+b' '),
         'a file differs from the plan index', 'a changed plan'),
        (world.mirror/entry['freeze'], lambda path: path.write_bytes(path.read_bytes()+b' '),
         'a file differs from the plan index', 'a changed freeze'),
        (world.revpriv/'E2d'/'plans'/f'{entry["plan_id"]}_inputs.json', lambda path: path.write_bytes(path.read_bytes()+b' '),
         'a file differs from the plan index', 'a changed input manifest'),
        (world.mirror/index['not_planned_record']['file'], lambda path: path.write_bytes(path.read_bytes()+b' '),
         'not-planned record differs from the index', 'a changed not-planned record'),
        (world.manifest_path('E2d'), lambda path: path.write_bytes(path.read_bytes()+b' '),
         'prepared_manifest.json differs from the plan index', 'a changed prepared manifest'),
        (world.receipt_path('E2d'), lambda path: path.write_bytes(path.read_bytes()+b' '),
         'prepared_receipt.json differs from its recorded SHA-256', 'a changed public receipt'),
        (private, lambda path: path.unlink(), 'private record of E2d is missing', 'a missing private record'),
    ]
    for path, change, fragment, message in cases:
        with world.patched(path):
            change(path)
            expect_failure(lambda: verify(world, 'E2d'), fragment, f'B: --verify: {message}')
    private = world.revpriv/'E2e_hippocampus'/'plans'/'E2e_hippocampus_plans_private.json'

    def drop_label(path):
        record = json.loads(path.read_text(encoding='utf-8'))
        stored = next(value for value in record['plans'] if value['plan_id'] == 'E2e_hippocampus_label2_mirp')
        position = stored['command'].index('--label')
        del stored['command'][position:position+2]
        path.write_text(plans.render(record), encoding='utf-8')
    with world.patched(private):
        drop_label(private)
        expect_failure(lambda: verify(world, 'E2e_hippocampus'), 'private record (paths or harness command) differs',
                       'B: --verify: a private harness command without --label 2')

    def other_index(path):
        record = json.loads(path.read_text(encoding='utf-8'))
        record['public_index_sha256'] = '0'*64
        path.write_text(plans.render(record), encoding='utf-8')
    with world.patched(private):
        other_index(private)
        expect_failure(lambda: verify(world, 'E2e_hippocampus'), 'does not bind this index',
                       'B: --verify: a private record of another index')
    for plan_set in ('E2d', 'E2e_hippocampus'):
        check(verify(world, plan_set)['summary']['verified_plans'] == len(EXPECT[plan_set]['plans']),
              f'B: {plan_set}: --verify passes again once the files are restored')


def part_b_refusals(scratch, real):
    world = World(scratch/'w2', real)
    dry = build(world, 'E2d', write=False)
    check(not dry['summary']['written'] and world.outputs_absent('E2d') and dry['summary']['planned_pairs'] == 336,
          'B: dry run checks everything and writes nothing')

    def refuse(plan_set, fragment, message):
        expect_failure(lambda: build(world, plan_set), fragment, message)
        check(world.outputs_absent(plan_set), f'B: nothing written after: {message}')

    changed = world.base/'roots_changed.json'
    changed.write_bytes(world.roots.read_bytes()+b'\n')
    expect_failure(lambda: build(world, 'E2b', roots=changed), 'roots manifest differs', 'B: roots manifest not the bound one')
    with world.patched(world.mirror/plans.COVERAGE_PLAN):
        (world.mirror/plans.COVERAGE_PLAN).write_bytes((world.mirror/plans.COVERAGE_PLAN).read_bytes()+b' ')
        refuse('E2b', 'differs from its frozen SHA-256', 'B: changed frozen coverage plan')
    with world.patched(world.mirror/plans.HARNESS):
        text = (world.mirror/plans.HARNESS).read_text(encoding='utf-8')
        (world.mirror/plans.HARNESS).write_text(text.replace("'Unsupported operational benchmark plan.'",
                                                            "'Unsupported plan.'", 1), encoding='utf-8')
        refuse('E2b', 'differ from the frozen harness', 'B: revision harness plan functions changed')
    md, twin = world.mirror/plans.PROTOCOL_MD, world.mirror/plans.PROTOCOL_JSON
    row = '| lung_070 (12) | 512\u00d7512\u00d7266 | 69.730 | MIRP resampled |'

    def twin_edit(change):
        data = json.loads(twin.read_text(encoding='utf-8'))
        change(data)
        twin.write_text(json.dumps(data, indent=1, ensure_ascii=False)+'\n', encoding='utf-8')

    def lung_070(data):
        rule = data['appendix_B_unit_lists']['B.4_E2_full_volume_memory_rule']
        next(entry for entry in rule['lung_sources'] if entry['source'] == 'lung_070')['not_attempted'] = \
            ['MIRP identity', 'MIRP resampled']
    with world.patched(md, twin):
        twin_edit(lung_070)
        world.refresh()
        refuse('E2a', 'disagree on Appendix B.4', 'B: Appendix B.4 differs between the protocol files')
    with world.patched(md, twin):
        check(row in md.read_text(encoding='utf-8'), 'B: Appendix B.4 row of lung_070 located')
        md.write_text(md.read_text(encoding='utf-8').replace(row, row.replace('| MIRP resampled |',
                                                                              '| MIRP identity, MIRP resampled |')),
                      encoding='utf-8')
        twin_edit(lung_070)
        world.refresh()
        refuse('E2a', 'Appendix B.4 disagrees with the memory rule for lung_070',
               'B: Appendix B.4 disagrees with the computed memory rule')
    with world.patched(md, twin):
        md.write_text(md.read_text(encoding='utf-8').replace('- MIRP identity 173.901;', '- MIRP identity 173.900;'),
                      encoding='utf-8')
        twin_edit(lambda data: data['appendix_B_unit_lists']['B.4_E2_full_volume_memory_rule']['slopes_MiB_per_Mvox']
                  .update(mirp_identity=173.9))
        world.refresh()
        refuse('E2a', 'differs from the memory rule of this script', 'B: protocol slope differs from the script constant')

    def c1_selector(data):
        for group in data['appendix_C_input_hashes']['C.1_frozen_repository_files']['groups'].values():
            for entry in group['files']:
                if entry['path'] == plans.SELECTOR:
                    entry['sha256'] = '0'*64
    with world.patched(twin):
        twin_edit(c1_selector)
        world.refresh()
        refuse('E2d', f'Appendix C.1 does not bind {plans.SELECTOR}', 'B: Appendix C.1 differs from a frozen constant')
    with world.patched(twin):
        twin_edit(lambda data: data['inputs']['prostate'].update(md5='0'*32))
        world.refresh()
        refuse('E2e_prostate', 'pinned Task05_Prostate MD5 differs', 'B: protocol Prostate MD5 differs from the script')
    key = ('Task06_Lung', 'lung_070')
    image = world.full[key]['image']
    records = [world.mirror/name for name in (plans.PROTOCOL_MD, plans.PROTOCOL_JSON, plans.CROP_RECEIPT, plans.ELIGIBILITY)]
    with world.patched(image, *records):
        old = sha(image)
        new = write_nifti(image, (512, 512, 270), 'changed dimensions')
        for path in records:
            path.write_bytes(path.read_bytes().replace(old.encode(), new.encode()))
        world.refresh()
        refuse('E2a', 'header dimensions of Task06_Lung lung_070 differ', 'B: full-volume header differs from the frozen shape')
    heart = world.full[('Task02_Heart', 'la_009')]['image']
    with world.patched(heart):
        heart.write_bytes(heart.read_bytes()+b'\x00')
        refuse('E2b', 'differs from Appendix C.3', 'B: full-volume file differs from Appendix C.3')
    folder = world.mirror/plans.RESULTS/'E2b'/'E2b_mirp'
    with world.patched(folder):
        folder.mkdir(parents=True)
        refuse('E2b', 'run folder of E2b_mirp already exists', 'B: run folder exists before the plans')
    refusal_cases(world, refuse)
    file_cases(world, refuse)
    original = world.roots
    for name, change, fragment, message in (
            ('roots_priv_inside.json', lambda data: data['roots'].update(PRIV=str(world.mirror/'priv_inside')),
             'PRIV lies inside the repository', 'B: private data root inside the repository'),
            ('roots_no_mirp.json', lambda data: data['environments'].pop('ENV_MIRP_B'),
             'does not name the ENV_PYR and ENV_MIRP_B interpreters', 'B: roots manifest without the MIRP interpreter')):
        data = json.loads(original.read_text(encoding='utf-8'))
        change(data)
        (world.base/name).write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8')
        world.roots = world.base/name
        world.refresh()
        try:
            refuse('E2b', fragment, message)
        finally:
            world.roots = original
            world.refresh()
    write_new = plans.write_new

    def failing(path, text):
        if Path(path).name.endswith('_plan_index.json'):
            raise OSError('simulated write failure')
        write_new(path, text)
    plans.write_new = failing
    try:
        try:
            build(world, 'E2b')
        except OSError:
            check(True, 'B: a write failure after the freezes stops generation')
        else:
            raise SystemExit('SELFTEST FAILED: the simulated write failure was not raised')
    finally:
        plans.write_new = write_new
    check(world.outputs_absent('E2b') and not any((world.mirror/plans.RESULTS/'E2b').rglob('*.json')),
          'B: after a failed write every file of the attempt is removed again')
    harness = world.mirror/plans.HARNESS

    def changing(path, text):
        write_new(path, text)
        if Path(path).name.endswith('_plan.json') and not harness.read_text(encoding='utf-8').endswith('# changed\n'):
            harness.write_text(harness.read_text(encoding='utf-8')+'# changed\n', encoding='utf-8')
    with world.patched(harness):
        plans.write_new = changing
        try:
            expect_failure(lambda: build(world, 'E2b'), 'with another SHA-256 than the plans record',
                           'B: the revision harness changes between the checks and the freeze')
        finally:
            plans.write_new = write_new
    check(world.outputs_absent('E2b') and not any((world.mirror/plans.RESULTS/'E2b').rglob('*.json')),
          'B: after a file changed during generation every file of the attempt is removed again')
    check(all(world.outputs_absent(plan_set) for plan_set in plans.PLAN_SETS), 'B: no refusal left an output behind')
    # Flags also reach the not-planned record (la_005 excluded).
    with world.manifest_edit('E2d', lambda m: world.source(m, 'Task02_Heart_la_005').update(
            eligible=False, reason_code='source_excluded', image=None, mask=None, image_sha256=None, mask_sha256=None,
            verification={**world.source(m, 'Task02_Heart_la_005')['verification'],
                          'eligibility': eligibility(False, ['image:nonorthogonal_axes'], E2D_SHAPE),
                          'crop': {'status': 'source_excluded'}})):
        built = build(world, 'E2d', write=False)['built']
        entries = [slot for slot in built['not_planned']['slots'] if slot['input_id'] == 'Task02_Heart_la_005']
        check(len(entries) == 6 and all(slot['flags'] == [plans.FLAGS[1]['flag']] for slot in entries),
              'B: an excluded la_005 keeps its Section 3 flag in the not-planned record (6 slots)')

    def no_label_two(manifest):
        for source in manifest['sources']:
            source['labels']['2'] = label_entry(False, 3, [1, 3, 1], plans.LABEL_FEWER_THAN_8 if source['eligible']
                                                else source['reason_code'])
            if source['eligible']:
                source['verification']['eligibility']['label_reasons']['2'] = [plans.LABEL_FEWER_THAN_8]
    with world.manifest_edit('E2e_prostate', no_label_two):
        result = build(world, 'E2e_prostate')
        index = result['index']
        public = world.mirror/plans.RESULTS/'E2e'/'plans'
        check({entry['plan_id']: entry['created'] for entry in index['plans']} ==
              {'E2e_prostate_label1_pyradiomics': True, 'E2e_prostate_label1_mirp': True,
               'E2e_prostate_label2_pyradiomics': False, 'E2e_prostate_label2_mirp': False} and
              (index['denominators']['intention_to_evaluate_pairs'], index['denominators']['planned_pairs'],
               index['denominators']['not_planned_pairs']) == (84, 24, 60) and
              not (public/'E2e_prostate_label2_mirp_plan.json').exists() and
              not (public/'E2e_prostate_label2_pyradiomics_freeze.json').exists(),
              'B: a plan without any eligible input is not created; its slots stay in the not-planned record')
        check(verify(world, 'E2e_prostate')['summary']['verified_plans'] == 2,
              'B: --verify skips the plans that were not created')
    result = build(world, 'E2e_hippocampus')
    check(result['summary']['written'], 'B: after the refusals the restored inputs generate normally')
    return world


def refusal_cases(world, refuse):
    """Manifest and record refusals of the prepared arms."""
    source = world.source

    def crop_of(manifest, identity):
        return source(manifest, identity)['verification']['crop']

    def pop(container, key):
        container.pop(key)
    cases = [
        # Shared interface and protocol lists.
        ('E2d', lambda m: m.update(sources=[s for s in m['sources'] if s['id'] != 'Task06_Lung_lung_026']), True,
         'does not list exactly the 59 units', 'source missing from the E2d manifest'),
        ('E2d', lambda m: source(m, 'Task02_Heart_la_010').update(source_image_sha256='0'*64), True,
         'released file name or SHA-256 differs', 'released SHA-256 differs from Appendix C.3'),
        ('E2d', lambda m: source(m, 'Task02_Heart_la_016').update(source_image_sha256=None), True,
         'released file name or SHA-256 differs', 'released SHA-256 missing for an ineligible source'),
        ('E2d', lambda m: m.update(created_utc='2026-12-03T00:00:00+00:00'), False,
         'differs from the private manifest without image and mask paths', 'public receipt differs from the manifest'),
        ('E2d', lambda m: source(m, 'Task02_Heart_la_010')['verification'].update(note=FAKE_DRIVE_PATH), True,
         'contains a path', 'public receipt contains a path'),
        ('E2d', lambda m: source(m, 'Task02_Heart_la_010').update(reason_code='late_exclusion'), True,
         'reason_code must be null exactly when the source is eligible', 'eligible source with a reason code'),
        ('E2d', lambda m: source(m, 'Task06_Lung_lung_016').update(id='Task02_Heart_la_005'), True,
         'source identifiers must be unique public identifiers', 'duplicate identifier'),
        ('E2d', lambda m: source(m, 'Task02_Heart_la_010').update(crop_shape=[1, 2, 3]), True,
         'source fields differ', 'unknown source field'),
        ('E2d', lambda m: m['code_sha256'].pop(plans.CROP_PREPARER), True, 'the preparation code does not bind',
         'preparation code without e2_prepare_crops.py'),
        ('E2e_prostate', lambda m: m['code_sha256'].pop(plans.CROP_PROCEDURE), True, 'the preparation code does not bind',
         'Prostate preparation code without the frozen crop procedure'),
        # Frozen crop records (E2c, E2d).
        ('E2d', lambda m: pop(crop_of(m, 'Task02_Heart_la_010'), 'image_verification'), True,
         'verification block image_verification is missing', 'crop record without the image verification'),
        ('E2d', lambda m: pop(crop_of(m, 'Task02_Heart_la_010'), 'mask_verification'), True,
         'verification block mask_verification is missing', 'crop record without the mask verification'),
        ('E2d', lambda m: pop(source(m, 'Task02_Heart_la_010')['verification'], 'crop'), True,
         'verification.crop (the frozen crop record) is missing', 'eligible source without a crop record'),
        ('E2d', lambda m: crop_of(m, 'Task02_Heart_la_010')['mask_verification'].update(decoded_array_equal=False), True,
         'mask_verification does not establish exact decoded values', 'crop with a failed decoded-value check'),
        ('E2d', lambda m: crop_of(m, 'Task02_Heart_la_010')['image_verification'].update(geometry_tolerance_mm=0.0),
         True, 'at the frozen tolerance', 'crop verified with a tolerance other than 0.0001 mm'),
        ('E2d', lambda m: crop_of(m, 'Task02_Heart_la_010')['image_verification'].update(maximum_world_error_mm=2e-4),
         True, 'corner error of at most 0.0001 mm', 'crop with a corner error above 0.0001 mm'),
        ('E2d', lambda m: crop_of(m, 'Task02_Heart_la_010')['mask_verification'].update(selected_roi_voxels_after=119),
         True, 'every label-1 voxel was retained', 'crop that lost label-1 voxels'),
        ('E2d', lambda m: crop_of(m, 'Task02_Heart_la_010').update(status='preparation_failed'), True,
         'is not prepared_and_verified', 'eligible source whose crop record failed'),
        ('E2d', lambda m: crop_of(m, 'Task02_Heart_la_010').update(label=2), True, 'does not crop label 1',
         'crop of another label'),
        ('E2d', lambda m: crop_of(m, 'Task02_Heart_la_010').update(context_mm=30.0), True,
         'crop record context differs from context_mm 10', 'E2d crop with another context'),
        ('E2d', lambda m: crop_of(m, 'Task02_Heart_la_010').update(crop_shape=[70, 73, 81]), True,
         'crop bounds, crop shape and header dimensions disagree', 'crop record shape differs from the crop file'),
        ('E2d', lambda m: source(m, 'Task02_Heart_la_010')['verification']['procedure'].update(sha256='0'*64), True,
         'not made by the frozen procedure', 'crop made by another procedure'),
        ('E2d', lambda m: source(m, 'Task02_Heart_la_010')['verification']['eligibility']['source_metadata'].update(
            image_shape=[91, 96, 100]), True, 'name different shapes', 'crop and eligibility assessment shapes differ'),
        # E2d reason codes and frozen eligibility evidence.
        ('E2d', lambda m: source(m, 'Task02_Heart_la_016').update(reason_code='author_judgement'), True,
         'E2d reason codes are source_excluded', 'E2d exclusion with a code outside the fixed set'),
        ('E2d', lambda m: source(m, 'Task02_Heart_la_016')['verification']['eligibility'].update(
            exclusion_reasons=['author_judgement']), True, 'outside the fixed codes', 'E2d exclusion with a non-frozen code'),
        ('E2d', lambda m: source(m, 'Task02_Heart_la_016')['verification']['eligibility'].update(exclusion_reasons=[]),
         True, 'does not match the reason code', 'E2d exclusion without a frozen code'),
        ('E2d', lambda m: pop(source(m, 'Task02_Heart_la_010')['verification'], 'eligibility'), True,
         'does not record the frozen eligibility assessment', 'eligible E2d source without eligibility evidence'),
        ('E2d', lambda m: source(m, 'Task06_Lung_lung_026').update(reason_code='source_hash_mismatch'), True,
         'a changed source stops the frozen crop procedure', 'source_hash_mismatch recorded as an exclusion'),
        ('E2d', lambda m: crop_of(m, 'Task06_Lung_lung_026').update(status='source_excluded'), True,
         'does not record the preparation failure', 'preparation failure without a failed crop record'),
        # E2c context series.
        ('E2c', lambda m: source(m, 'Task06_Lung_lung_037_ctx30').update(context_mm=10, id='Task06_Lung_lung_037_ctx10'),
         True, 'context_mm 10 is not part of E2c', 'E2c source with a 10-mm context'),
        ('E2c', lambda m: m.update(arm='E2d'), True, 'prepared manifest schema or arm', 'E2c manifest naming another arm'),
        ('E2c', lambda m: source(m, 'Task06_Lung_lung_025_ctx60').update(reason_code='source_excluded'), True,
         'can only fail its preparation', 'E2c source excluded although frozen-eligible'),
        ('E2c', lambda m: crop_of(m, 'Task06_Lung_lung_037_ctx30').update(original_shape=[512, 512, 127]), True,
         'names another full shape', 'E2c crop record of another full shape'),
        ('E2c', lambda m: pop(source(m, 'Task06_Lung_lung_037_ctx30')['verification'], 'frozen_10mm_replication'), True,
         'frozen 10-mm replication', 'E2c crop without the frozen 10-mm replication'),
        ('E2c', lambda m: source(m, 'Task06_Lung_lung_037_ctx30')['verification']['procedure'].update(
            changed_parameters={'context_mm': 30.0, 'label': 2}), True, 'only context_mm changed',
         'E2c crop with another changed parameter'),
        # E2e labels and source-level exclusions.
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_320')['labels']['1'].update(voxels=5),
         True, 'label 1 eligibility or reason code contradicts', 'label eligibility contradicting the rule'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_026')['labels']['2'].update(
            reason_code='label_below_eight_voxels'), True, 'label 2 eligibility or reason code contradicts',
         'label reason code other than the frozen code'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_257')['labels']['1'].update(
            reason_code=plans.LABEL_FEWER_THAN_8), True, 'label 1 eligibility or reason code contradicts',
         'label reason code that does not follow voxels and extent'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_320')['labels']['2'].update(
            bbox_extent=[40, 12, 9]), True, 'bounding box exceeds the header dimensions', 'label extent beyond the volume'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_320').update(selection_rank=2), True,
         'selection rank differs', 'Hippocampus selection rank differs from Appendix C.5'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_320').update(
            image='imagesTr/hippocampus_320.nii.gz'), True, 'must be an absolute path', 'relative input path'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_026')['labels'].pop('2'), True,
         'labels 1 and 2 are required', 'label 2 missing'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_123')['labels'].pop('2'), True,
         'labels 1 and 2 are required', 'label 2 missing on the source with a recorded frozen code'),
        # Hippocampus (Section 7.6: eligibility per label only). The frozen source-domain codes are information
        # (verification.eligibility.frozen_source_domain_codes); any source-level exclusion is refused.
        ('E2e_hippocampus', lambda m: [source(m, 'Task04_Hippocampus_hippocampus_123').update(
            eligible=False, reason_code=plans.SOURCE_EXCLUDED, labels={
                key: label_entry(False, 300+int(key), [10, 12, 9], plans.SOURCE_EXCLUDED) for key in ('1', '2')}),
            source(m, 'Task04_Hippocampus_hippocampus_123')['verification']['eligibility'].update(
                source_reasons=['image:nonorthogonal_axes'])], True, 'defines no source-level exclusion',
         'self-consistent Hippocampus source exclusion by its frozen source-domain code'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_320').update(
            eligible=False, reason_code=plans.SOURCE_EXCLUDED, verification=e2e_verification(
                'development-exposed', [plans.LABEL_FEWER_THAN_8], {'1': [], '2': []})), True,
         'defines no source-level exclusion', 'Hippocampus source excluded by a label-1 support code'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_123')['verification'][
            'eligibility'].update(source_reasons=['image:nonorthogonal_axes']), True,
         'does not match the eligibility of the source', 'eligible Hippocampus source with source reasons'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_123')['verification'][
            'eligibility'].pop('frozen_source_domain_codes'), True, 'must list the recorded frozen codes',
         'Hippocampus source without its recorded frozen source-domain codes'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_123')['verification'][
            'eligibility'].update(frozen_source_domain_codes=['mask:nonorthogonal_axes', 'image:nonorthogonal_axes']),
         True, 'must list the recorded frozen codes', 'recorded frozen source-domain codes not sorted'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_123')['verification'][
            'eligibility'].update(frozen_source_domain_codes=['image:nonorthogonal_axes', 'image:nonorthogonal_axes']),
         True, 'must list the recorded frozen codes', 'recorded frozen source-domain code listed twice'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_123')['verification'][
            'eligibility'].update(frozen_source_domain_codes=['image:t2_channel_unavailable']), True,
         'outside the fixed codes', 'recorded Hippocampus code of the Prostate T2 file'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_123')['verification'][
            'eligibility'].update(frozen_source_domain_codes=[plans.LABEL_FEWER_THAN_8]), True,
         'outside the fixed codes', 'recorded Hippocampus label-support code (applied per label)'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_123')['verification'][
            'eligibility'].update(frozen_source_domain_codes=['image:source_hash_unavailable']), True,
         'outside the fixed codes', 'recorded Hippocampus code for an unavailable file hash'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_123').update(image_sha256='0'*64), True,
         'Hippocampus inputs must be the released files',
         'Hippocampus source with a recorded frozen code not naming the released image'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_320')['verification'].update(
            mode='selftest'), True, 'not a study-mode record', 'Hippocampus receipt from a self-test'),
        ('E2e_hippocampus', lambda m: source(m, 'Task04_Hippocampus_hippocampus_123')['verification'].update(
            exposure='never used by this project'), True, 'not a study-mode record',
         'Hippocampus source with a recorded frozen code without the development-exposed label'),
        # E2e Prostate T2 file and sources.
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_00').update(verification={}), True,
         'not a study-mode record', 'eligible Prostate source with an empty verification'),
        ('E2e_prostate', lambda m: pop(source(m, 'Task05_Prostate_prostate_00')['verification'], 't2_verification'),
         True, 'verification block t2_verification is missing', 'eligible Prostate source without the T2 re-read'),
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_00')['verification']['t2_verification'][
            'checks'].update(decoded_values_equal=False, affine_equal=False), True,
         'T2 re-read checks are incomplete or not all true', 'eligible Prostate source with failed T2 checks'),
        ('E2e_prostate', lambda m: pop(source(m, 'Task05_Prostate_prostate_00')['verification']['t2_verification'][
            'checks'], 'unit_scaling_stored'), True, 'T2 re-read checks are incomplete',
         'eligible Prostate source without the unit-scaling check'),
        ('E2e_prostate', lambda m: pop(source(m, 'Task05_Prostate_prostate_00')['verification']['t2_verification'],
                                       'geometry_tolerance_mm'), True, 'corner error of at most 0.0001 mm',
         'partial T2 verification'),
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_02').update(
            eligible=False, reason_code=plans.SOURCE_EXCLUDED, verification=e2e_verification(
                'never used by this project', [plans.LABEL_NOT_3D], {'1': [], '2': []}),
            labels={key: label_entry(False, 900, [30, 28, 12], plans.SOURCE_EXCLUDED) for key in ('1', '2')}), True,
         'a label-support code cannot exclude a source', 'Prostate source excluded by a label-support code'),
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_09').update(reason_code='image:too_dark'),
         True, 'is not the status category', 'Prostate exclusion code that is not a category'),
        ('E2e_prostate', lambda m: [source(m, 'Task05_Prostate_prostate_09').update(reason_code='image:nonorthogonal_axes'),
                                    [entry.update(reason_code='image:nonorthogonal_axes') for entry in
                                     source(m, 'Task05_Prostate_prostate_09')['labels'].values()]], True,
         'is not the status category', 'Prostate exclusion with its specific code instead of the category'),
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_09').update(reason_code=plans.PREPARATION_FAILED),
         True, 'is not the status category', 'Prostate domain exclusion recorded as a preparation failure'),
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_07').update(reason_code=plans.SOURCE_EXCLUDED),
         True, 'is not the status category', 'Prostate T2 preparation failure recorded as a source exclusion'),
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_09')['verification']['eligibility'].update(
            source_reasons=['image:too_dark']), True, 'source reasons outside the fixed codes of E2e_prostate',
         'Prostate exclusion with a code outside the fixed set'),
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_09')['labels']['2'].update(
            reason_code=plans.LABEL_FEWER_THAN_8), True, 'must be ineligible with the reason code of the source',
         'label of an excluded Prostate source with its own code'),
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_00')['verification'].update(
            exposure='development-exposed'), True, 'not a study-mode record', 'Prostate source with another exposure'),
        # Study-mode source labels of the crop preparation (E2c, E2d).
        ('E2d', lambda m: source(m, 'Task02_Heart_la_010')['verification'].update(mode='selftest'), True,
         'not a study-mode record', 'E2d receipt from a self-test'),
        ('E2d', lambda m: source(m, 'Task02_Heart_la_016')['verification'].pop('label'), True,
         'not a study-mode record', 'excluded E2d source without the Section 0.2 label'),
        ('E2c', lambda m: source(m, 'Task06_Lung_lung_037_ctx30')['verification'].update(mode='selftest'), True,
         'not a study-mode record', 'E2c receipt from a self-test'),
        ('E2c', lambda m: source(m, 'Task06_Lung_lung_025_ctx60')['verification'].update(protocol_section='7.5'), True,
         'not a study-mode record', 'E2c source record of another protocol section'),
        ('E2c', lambda m: source(m, 'Task06_Lung_lung_037_ctx60')['verification'].update(protocol_id='other'), True,
         'not a study-mode record', 'E2c source record of another protocol'),
        ('E2e_prostate', lambda m: m.update(sources=[s for s in m['sources'] if s['id'] != 'Task05_Prostate_prostate_06']),
         True, 'does not list exactly the 7 units', 'Prostate manifest omitting a pair of the inventory'),
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_01').update(source_image_sha256='0'*64), True,
         'released file name or SHA-256 differs', 'Prostate released image SHA-256 differs from the inventory'),
        ('E2e_prostate', lambda m: source(m, 'Task05_Prostate_prostate_01').update(selection_rank=1), True,
         'selection rank differs', 'Prostate pair with a selection rank'),
    ]
    for arm, change, receipt, fragment, message in cases:
        with world.manifest_edit(arm, change, receipt):
            refuse(arm, fragment, f'B: {message}')


def file_cases(world, refuse):
    """Refusals that need changed files: crops, released files, receipts and Prostate records."""
    source = world.source
    folder = world.revpriv/'E2c'/'crops'

    def swapped(m):
        # The 30-mm entry points at the 60-mm files and record.
        short, wide = source(m, 'Task06_Lung_lung_037_ctx30'), source(m, 'Task06_Lung_lung_037_ctx60')
        short.update(image=wide['image'], mask=wide['mask'], image_sha256=wide['image_sha256'],
                     mask_sha256=wide['mask_sha256'], verification=deepcopy(wide['verification']))
    with world.manifest_edit('E2c', swapped):
        refuse('E2c', 'crop record context differs from context_mm 30', 'B: E2c 30-mm entry holding the 60-mm crop')

    def relabelled(m):
        swapped(m)
        verification = source(m, 'Task06_Lung_lung_037_ctx30')['verification']
        verification['crop']['context_mm'] = 30.0
        verification['procedure']['changed_parameters'] = {'context_mm': 30.0}
    with world.manifest_edit('E2c', relabelled):
        refuse('E2c', 'two prepared crops have the same image SHA-256', 'B: E2c 60-mm crop relabelled as the 30-mm crop')

    def exchanged(m):
        # The 30- and 60-mm crops of lung_038 exchanged, each relabelled: the 60-mm box no longer contains the 30-mm box.
        short, wide = source(m, 'Task06_Lung_lung_038_ctx30'), source(m, 'Task06_Lung_lung_038_ctx60')
        moved = {key: deepcopy(short[key]) for key in ('image', 'mask', 'image_sha256', 'mask_sha256', 'verification')}
        short.update({key: deepcopy(wide[key]) for key in moved})
        wide.update(moved)
        for entry, context in ((short, 30), (wide, 60)):
            entry['verification']['crop']['context_mm'] = float(context)
            entry['verification']['procedure']['changed_parameters'] = {'context_mm': float(context)}
    with world.manifest_edit('E2c', exchanged):
        refuse('E2c', 'the 60-mm crop does not contain the 30-mm crop', 'B: E2c 30- and 60-mm crops exchanged')
    value = world.real.sources[('Task06_Lung', 'lung_037')]
    released = world.full[('Task06_Lung', 'lung_037')]
    full = [0, 0, 0], list(value['shape'])

    def released_volume(m):
        entry = source(m, 'Task06_Lung_lung_037_ctx30')
        entry.update(image=str(released['image']), mask=str(released['mask']), image_sha256=sha(released['image']),
                     mask_sha256=sha(released['mask']))
        entry['verification']['crop'] = crop_record(*full, value['shape'], 30)
    with world.manifest_edit('E2c', released_volume):
        refuse('E2c', 'cannot be the released file itself', 'B: E2c crop that is the released full volume')
    whole = [folder/'whole_image.nii.gz', folder/'whole_mask.nii.gz']

    def resaved_volume(m):
        for path, seed in zip(whole, ('whole image', 'whole mask')):
            write_nifti(path, value['shape'], seed)
        entry = source(m, 'Task06_Lung_lung_037_ctx30')
        entry.update(image=str(whole[0]), mask=str(whole[1]), image_sha256=sha(whole[0]), mask_sha256=sha(whole[1]))
        entry['verification']['crop'] = crop_record(*full, value['shape'], 30)
    with world.patched(*whole), world.manifest_edit('E2c', resaved_volume):
        refuse('E2c', 'must be a proper part of the released volume', 'B: E2c crop covering the full volume')
    narrow = [folder/'narrow_image.nii.gz', folder/'narrow_mask.nii.gz']

    def outside_frozen_box(m):
        lower, upper = world.context_box(value, 30)
        lower = [value['frozen_box'][0][0]+1, *lower[1:]]
        for path, seed in zip(narrow, ('narrow image', 'narrow mask')):
            write_nifti(path, [high-low for low, high in zip(lower, upper)], seed)
        entry = source(m, 'Task06_Lung_lung_037_ctx30')
        entry.update(image=str(narrow[0]), mask=str(narrow[1]), image_sha256=sha(narrow[0]), mask_sha256=sha(narrow[1]))
        entry['verification']['crop'] = crop_record(lower, upper, value['shape'], 30)
    with world.patched(*narrow), world.manifest_edit('E2c', outside_frozen_box):
        refuse('E2c', 'does not contain the frozen 10-mm crop box', 'B: E2c crop cutting into the frozen 10-mm box')
    stub = world.mirror/STUB
    with world.patched(stub):
        stub.write_text('"""Changed."""\n', encoding='utf-8')
        refuse('E2d', f'preparation code {STUB} differs', 'B: preparation code differs from code_sha256')
    copy = world.upg/'Task04_Hippocampus'/'imagesTr'/'hippocampus_320_copy.nii.gz'

    def resaved(manifest):
        copy.write_bytes(Path(world.hippocampus['hippocampus_320']['image']).read_bytes()+b'\x00')
        source(manifest, 'Task04_Hippocampus_hippocampus_320').update(image=str(copy), image_sha256=sha(copy))
    with world.patched(copy), world.manifest_edit('E2e_hippocampus', resaved):
        refuse('E2e_hippocampus', 'Hippocampus inputs must be the released files', 'B: Hippocampus input not the released file')
    mask_copy = world.revpriv/'E2e_prostate'/'mask_copy.nii.gz'

    def relabelled_mask(manifest):
        entry = source(manifest, 'Task05_Prostate_prostate_00')
        mask_copy.write_bytes(Path(entry['mask']).read_bytes()+b'\x00')
        entry.update(mask=str(mask_copy), mask_sha256=sha(mask_copy))
    with world.patched(mask_copy), world.manifest_edit('E2e_prostate', relabelled_mask):
        refuse('E2e_prostate', 'the Prostate label must be the released label file', 'B: Prostate label not the released file')

    def four_dimensional(manifest):
        entry = source(manifest, 'Task05_Prostate_prostate_01')
        four = world.prostate_folder/'imagesTr'/'prostate_01.nii.gz'
        entry.update(image=str(four), image_sha256=sha(four))
    with world.manifest_edit('E2e_prostate', four_dimensional):
        refuse('E2e_prostate', 'image and mask header dimensions differ or are not three-dimensional',
               'B: Prostate image still four-dimensional (channel not extracted)')
    inside = world.mirror/'results'/'inside.nii.gz'

    def in_repository(manifest):
        entry = source(manifest, 'Task02_Heart_la_010')
        inside.write_bytes(Path(entry['image']).read_bytes())
        entry.update(image=str(inside))
    with world.patched(inside), world.manifest_edit('E2d', in_repository):
        refuse('E2d', 'must be a private file outside the repository', 'B: prepared file inside the repository')
    receipt = world.receipt_path('E2e_prostate')
    with world.patched(receipt):
        receipt.unlink()
        refuse('E2e_prostate', 'Exactly one public receipt of E2e_prostate is required; found 0', 'B: missing receipt')
    second = world.receipt_path('E2e_hippocampus', 'E2e/hippocampus/prepared_receipt.json')
    with world.patched(second.parent):
        second.parent.mkdir(parents=True)
        shutil.copyfile(world.receipt_path('E2e_hippocampus'), second)
        refuse('E2e_hippocampus', 'found 2', 'B: two receipts for one arm')
    # Prostate records: inventory, archive MD5, preparation record.
    records = world.prostate_paths()
    inventory = world.mirror/plans.E2E_RESULTS/'prostate_inventory.json'
    with world.patched(*records):
        inventory.write_bytes(inventory.read_bytes()+b' ')
        refuse('E2e_prostate', 'differs from the SHA-256 recorded', 'B: Prostate inventory changed after the preparation record')
    with world.patched(*records, world.manifest_path('E2e_prostate'), world.receipt_path('E2e_prostate')):
        world.write_prostate_chain(md5='0'*32)
        world.write_manifest('E2e_prostate', world.manifests['E2e_prostate'])
        refuse('E2e_prostate', 'archive MD5 is not the pinned', 'B: Prostate archive MD5 differs from the pinned value')
    with world.patched(*records, world.manifest_path('E2e_prostate'), world.receipt_path('E2e_prostate')):
        world.write_prostate_chain(names=PROSTATE+('11',))
        world.write_manifest('E2e_prostate', world.manifests['E2e_prostate'])
        refuse('E2e_prostate', 'does not list exactly the 8 units', 'B: Prostate inventory lists a pair the manifest omits')
    record_path = world.mirror/plans.PROSTATE_RECORD
    with world.patched(record_path):
        record_path.unlink()
        refuse('E2e_prostate', 'prostate_preparation_record.json is missing', 'B: Prostate preparation record missing')
    with world.patched(world.manifest_path('E2e_prostate')):
        manifest = world.manifest_path('E2e_prostate')
        manifest.write_bytes(manifest.read_bytes()+b'\n')
        refuse('E2e_prostate', 'does not bind the public receipt, the private manifest',
               'B: Prostate private manifest not the one the preparation record binds')


def module_literals(path, names):
    """Literal module-level assignments of another script, read from its syntax tree (not imported)."""
    values = {}
    for node in ast.parse(Path(path).read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in names:
            values[node.targets[0].id] = ast.literal_eval(node.value)
    return values


def part_b_categories():
    """E2e reason codes are the status categories of E2c and E2d; the category of every combination of specific
    codes, and its rule, final state and source eligibility in the plans."""
    literals = module_literals(HERE/'e2e_prepare.py', ('SOURCE_EXCLUDED', 'PREPARATION_FAILED', 'T2_PREPARATION_REASONS'))
    check(plans.CATEGORY_CODES == ('source_excluded', 'preparation_or_verification_failed') and
          literals == {'SOURCE_EXCLUDED': plans.SOURCE_EXCLUDED, 'PREPARATION_FAILED': plans.PREPARATION_FAILED,
                       'T2_PREPARATION_REASONS': plans.E2E_PREPARATION_CODES} and
          plans.E2E_PREPARATION_CODES == ('image:source_hash_unavailable', 'image:t2_channel_not_identified',
                                          'image:t2_channel_unavailable', plans.PREPARATION_FAILED),
          'B: E2e categories: the same two category codes as E2c/E2d, and the codes of the Prostate T2 file that give the '
          'preparation category (the released image SHA-256 unavailable included), as defined in e2e_prepare.py (read '
          'from its source, not imported)')

    def verification(arm, reasons, frozen=()):
        # Hippocampus: the frozen source-domain codes are recorded as information (Section 7.6).
        return e2e_verification(plans.E2E_EXPOSURE[arm], reasons, {'1': [], '2': []},
                                list(frozen) if arm == 'E2e_hippocampus' else None)
    cases = [
        ('E2e_hippocampus', [], None, (None, True)),
        ('E2e_prostate', ['image:source_hash_unavailable', 'image:source_read_failed'], plans.PREPARATION_FAILED,
         (('preparation_failure', plans.PREPARATION_FAILED), None)),
        ('E2e_prostate', ['mask:source_hash_unavailable', 'image:units_not_mm', 'mask:source_read_failed'],
         plans.SOURCE_EXCLUDED, (('source_eligibility', plans.SOURCE_EXCLUDED), False)),
        ('E2e_prostate', ['image:nonfinite_decoded_values'], plans.SOURCE_EXCLUDED,
         (('source_eligibility', plans.SOURCE_EXCLUDED), False)),
        ('E2e_prostate', ['image:t2_channel_unavailable', 'image:not_scalar_3d_domain', 'paired_shape_mismatch'],
         plans.PREPARATION_FAILED, (('preparation_failure', plans.PREPARATION_FAILED), None)),
        ('E2e_prostate', ['mask:source_hash_unavailable', 'image:t2_channel_unavailable'], plans.PREPARATION_FAILED,
         (('preparation_failure', plans.PREPARATION_FAILED), None)),
        ('E2e_prostate', ['image:t2_channel_not_identified', 'image:not_scalar_3d_domain'], plans.PREPARATION_FAILED,
         (('preparation_failure', plans.PREPARATION_FAILED), None)),
        ('E2e_prostate', [plans.PREPARATION_FAILED, 'image:not_scalar_3d_domain'], plans.PREPARATION_FAILED,
         (('preparation_failure', plans.PREPARATION_FAILED), None)),
    ]
    for arm, reasons, code, expected in cases:
        result = plans.source_exclusion(arm, 'synthetic', not reasons, code, verification(arm, reasons))
        check(plans.e2e_category(reasons) == code and result == expected,
              f'B: E2e categories: {arm} {reasons or "eligible"} gives {code} and {result}')
    check(plans.source_exclusion('E2e_hippocampus', 'synthetic', True, None, verification(
        'E2e_hippocampus', [], ['image:nonorthogonal_axes', 'mask:qform_sform_conflict'])) == (None, True),
          'B: E2e categories: a Hippocampus source with recorded frozen source-domain codes stays source-eligible')
    # Hippocampus: Section 7.6 defines no source-level exclusion, whatever the codes or the category.
    for arm, reasons, code, fragment in (
            ('E2e_hippocampus', ['image:units_not_mm'], plans.SOURCE_EXCLUDED, 'defines no source-level exclusion'),
            ('E2e_hippocampus', ['image:qform_sform_conflict', 'mask:nonintegral_labels'], plans.SOURCE_EXCLUDED,
             'defines no source-level exclusion'),
            ('E2e_hippocampus', ['image:units_not_mm'], 'image:units_not_mm', 'defines no source-level exclusion'),
            ('E2e_hippocampus', ['image:source_hash_unavailable'], plans.SOURCE_EXCLUDED,
             'defines no source-level exclusion'),
            ('E2e_hippocampus', ['image:t2_channel_unavailable'], plans.PREPARATION_FAILED,
             'defines no source-level exclusion'),
            ('E2e_prostate', ['image:source_hash_unavailable'], plans.SOURCE_EXCLUDED, 'is not the status category'),
            ('E2e_prostate', [plans.LABEL_FEWER_THAN_8], plans.SOURCE_EXCLUDED, 'label-support code')):
        expect_failure(lambda arm=arm, reasons=reasons, code=code: plans.source_exclusion(
            arm, 'synthetic', False, code, verification(arm, reasons)), fragment,
            f'B: E2e categories: {arm} {reasons} with reason code {code}')
    # Label-level exclusions (Section 7.6): an ineligible label of a source-eligible source gives not_attempted slots
    # under label_eligibility; Hippocampus cites no source_eligibility rule.
    for name, entry, code in (('fewer than 8 voxels', label_entry(False, 5, [2, 3, 1], plans.LABEL_FEWER_THAN_8),
                               plans.LABEL_FEWER_THAN_8),
                              ('extent below 2', label_entry(False, 40, [5, 1, 8], plans.LABEL_NOT_3D), plans.LABEL_NOT_3D)):
        labels = plans.check_labels({'1': label_entry(True, 300, [10, 12, 9]), '2': entry}, 'synthetic', True, True,
                                    [34, 50, 35])
        check(labels[1]['eligible'] is True and labels[2]['eligible'] is False and labels[2]['reason_code'] == code and
              plans.RULES['label_eligibility'] == 'not_attempted' and
              set(plans.RULE_TEXT['E2e_hippocampus']) == {'label_eligibility'},
              f'B: E2e categories: a Hippocampus label with {name} is ineligible ({code}) under label_eligibility '
              '(not_attempted) while its source stays eligible')
    expect_failure(lambda: plans.check_labels({'1': label_entry(True, 300, [10, 12, 9]),
                                               '2': label_entry(True, 5, [2, 3, 1])}, 'synthetic', True, True,
                                              [34, 50, 35]),
                   'contradicts the Section 7.6 rule', 'B: E2e categories: an eligible label below 8 voxels')


def part_b_empty_set(scratch, real):
    """A set in which no source has an eligible input still writes its not-planned record and index."""
    world = World(scratch/'w3', real)

    def unavailable(manifest):
        manifest['sources'] = [world.prostate_source(number, 'preparation') for number in PROSTATE]
    with world.manifest_edit('E2e_prostate', unavailable):
        result = build(world, 'E2e_prostate')
        index = result['index']
        record = json.loads((world.mirror/index['not_planned_record']['file']).read_text(encoding='utf-8'))
        check(result['summary']['created_plans'] == 0 and not any(entry['created'] for entry in index['plans']) and
              index['denominators']['intention_to_evaluate_pairs'] == 84 and index['denominators']['planned_pairs'] == 0
              and len(record['slots']) == 84 and all(slot['final_state'] == 'not_constructible' for slot in record['slots'])
              and not any((world.mirror/plans.RESULTS/'E2e'/'plans').glob('*_freeze.json')),
              'B: E2e Prostate without any eligible input: no plan, all 84 slots not_constructible, record and index written')
        summary = verify(world, 'E2e_prostate')['summary']
        check(summary['verified_plans'] == 0 and summary['index_sha256'] == result['summary']['index_sha256'],
              'B: --verify checks a set without created plans')


# ---------------------------------------------------------------------------------------------
# Part C: command line
# ---------------------------------------------------------------------------------------------

def part_c_command_line(scratch, world):
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    script = str(HERE/'e2_plans.py')
    python = [sys.executable, '-I', '-B', '-X', 'utf8', script]
    missing_roots = str(scratch/'roots_never_written.json')
    runs = {'foreign': python+['--roots', str(world.roots), '--plan-set', 'E2a', '--verify'],
            'host': python+['--roots', missing_roots, '--plan-set', 'E2a', '--dry-run', '--deviation', 'D20',
                            '--deviation', 'D21'],
            'host_write': python+['--roots', missing_roots, '--plan-set', 'E2d'],
            'not_isolated': [sys.executable, '-B', '-X', 'utf8', script, '--roots', str(world.roots), '--plan-set', 'E2a'],
            'not_utf8': [sys.executable, '-I', '-B', script, '--roots', str(world.roots), '--plan-set', 'E2a'],
            'unknown_set': python+['--roots', str(world.roots), '--plan-set', 'E2z'],
            'two_modes': python+['--roots', str(world.roots), '--plan-set', 'E2a', '--dry-run', '--verify'],
            'print_with_option': python+['--print-amendment', '--deviation', 'D20'],
            'amendment': python+['--print-amendment'],
            'clarification': python+['--print-clarification']}
    outcome = {}
    for name, command in runs.items():
        process = subprocess.run(command, cwd=scratch, env=environment, capture_output=True, text=True, encoding='utf-8')
        outcome[name] = (process.returncode, process.stdout+process.stderr, process.stdout)
    check(outcome['foreign'][0] == 2 and 'names another repository' in outcome['foreign'][1],
          'C: the command line refuses a roots manifest naming another repository (--verify)')
    for name in ('host', 'host_write'):
        text = outcome[name][1]
        check(outcome[name][0] == 2 and ('other revision process' in text or 'listing is unavailable' in text) and
              'unexpected_error' not in text and 'roots_never_written' not in text,
              f'C: {"--dry-run" if name == "host" else "writing"} is refused while another revision process runs (this '
              'self-test counts), before the roots manifest is read (it does not exist here)'
              + ('; --deviation is repeatable' if name == 'host' else ''))
    check(outcome['not_isolated'][0] == 2 and 'Run with python -I -B -X utf8.' in outcome['not_isolated'][1],
          'C: the command line refuses a run without -I')
    check(outcome['not_utf8'][0] == 2 and 'Run with python -I -B -X utf8.' in outcome['not_utf8'][1],
          'C: the command line refuses a run without -X utf8')
    check(outcome['unknown_set'][0] == 2 and outcome['two_modes'][0] == 2 and outcome['print_with_option'][0] == 2,
          'C: the command line refuses an unknown plan set, two modes and a print option with another option')
    deviations = (REPOSITORY/plans.DEVIATIONS_FILE).read_text(encoding='utf-8')
    number = plans.next_entry_number(deviations)
    digest = plans.readings_sha256()
    code, _, text = outcome['amendment']
    lines = text.splitlines()
    readings = plans.reading_lines(plans.E2_PREPARATION_READINGS)
    check(code == 0 and [line for line in lines if line.startswith('#')] == [lines[0]] and
          lines[0] == f'### D{number}: {plans.READINGS_TITLES[0]}' and
          re.fullmatch(r'- UTC time: \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', lines[1]) is not None and
          lines[2] == '- Outcome of the affected arm seen before the change: '+plans.OUTCOME_PARTLY and
          plans.OUTCOME_PARTLY.startswith('partly.') and lines[3].startswith('- Reason: ') and digest in lines[3] and
          lines[4:4+len(readings)] == readings and len(readings) == 7 and
          lines[4+len(readings)].startswith('- Changed files: ') and lines[5+len(readings)].startswith('- Results affected: ')
          and len(lines) == 6+len(readings) and not plans.PATH_PATTERN.search(text) and
          plans.amendment_recorded(text, plans.E2_PREPARATION_READINGS, digest) == f'D{number}',
          f'C: --print-amendment prints exactly one entry ### D{number} (max+1 of DEVIATIONS.md) with the shared '
          'outcome sentence (partly.), the readings SHA-256 and the 7 reading lines verbatim, path-free under the '
          'extended PATH_PATTERN; amendment_recorded (the rule of the gate) recognises the printed entry')
    code, _, text = outcome['clarification']
    lines = text.splitlines()
    check(code == 0 and not any(line.startswith('## ') for line in lines) and f'`{digest}`' in lines[0] and
          lines[0].startswith('**Preparation and plans (scripts/revision_2026_12/e2_prepare_crops.py, e2e_prepare.py, '
                              'e2_plans.py).**') and tuple(lines[1:]) == plans.CLARIFICATION_ITEMS and
          not plans.PATH_PATTERN.search(text) and
          plans.clarification_section(f'{plans.E2_SECTION_HEADING}\n\n{text}\n---\n') is not None and
          digest in plans.clarification_section(f'{plans.E2_SECTION_HEADING}\n\n{text}\n---\n'),
          'C: --print-clarification prints a block without a section heading: the bold lead with the readings SHA-256, '
          'then the 7 summary items; path-free; the gate finds the SHA-256 once it is placed in the E2 section')
    # The self-test guard runs before e2_plans is imported: a copy run without -B or -X utf8 writes no bytecode.
    copy = scratch/'bytecode_probe'
    copy.mkdir()
    for name in ('e2_plans.py', 'selftest_e2_plans.py'):
        shutil.copyfile(HERE/name, copy/name)
    loose = {key: value for key, value in environment.items() if key != 'PYTHONDONTWRITEBYTECODE'}
    for flags in (['-I', '-X', 'utf8'], ['-I', '-B']):
        process = subprocess.run([sys.executable, *flags, str(copy/'selftest_e2_plans.py'), '--scratch',
                                  str(copy/'unused')], cwd=copy, env=loose, capture_output=True, text=True,
                                 encoding='utf-8')
        check(process.returncode == 1 and 'Run with python -I -B -X utf8.' in process.stderr and
              not (copy/'__pycache__').exists() and not (copy/'unused').exists(),
              f'C: the self-test run with only {" ".join(flags)} stops before importing e2_plans; no bytecode is written')


# ---------------------------------------------------------------------------------------------
# Part D: study mode and the shared E2 helpers on synthetic repositories
# ---------------------------------------------------------------------------------------------

CODE_FOLDER = 'scripts/revision_2026_12'
# Cross-component contract item 1: the gate of both preparers (character for character) and the launcher code list.
GATE_NAMES = ('e2_prepare_crops.py', 'selftest_e2_prepare_crops.py', 'e2e_prepare.py', 'selftest_e2e_prepare.py',
              'e2_plans.py', 'selftest_e2_plans.py', 'predict_states.py', 'selftest_e2p.py', 'run_e2.py',
              'selftest_e2_launcher.py', 'analysis/e2_analysis.py', 'selftest_e2_analysis.py', 'preflight.py',
              'revision_harness.py')
GATE_FILES = tuple(f'{CODE_FOLDER}/{name}' for name in GATE_NAMES)
GATE_ANALYSIS = r'scripts/revision_2026_12/analysis/e2[A-Za-z0-9_]*\.py'
GATE_PATTERN = r'scripts/revision_2026_12/(?:analysis/)?(?:selftest_)?(?:e2|run_e2|predict_states)[A-Za-z0-9_.-]*'
LAUNCH_READINGS = ({'id': 'E2-L01', 'sections': '7.1', 'rule': 'Synthetic launcher reading of the self-test.'},)
OTHER_SCRIPT = f'{CODE_FOLDER}/run_e5.py'
PLANS_FILE, PREDICT_FILE = f'{CODE_FOLDER}/e2_plans.py', f'{CODE_FOLDER}/predict_states.py'
E2D_PREFLIGHT = f'{plans.RESULTS}/E2d/prepare_preflight.json'
T0 = '2026-12-10T10:00:00.000000+00:00'   # checked_utc of the synthetic passed study-mode E2d preparation preflight
READINGS_UTC = '2026-12-09T08:00:00Z'      # UTC time of the synthetic readings entry D9
CONTRACT_TITLES = ('E2 preparation pre-execution amendment: readings bound before execution',
                   'E2-P pre-execution amendment: interpretations bound before execution',
                   'E2 launcher pre-execution amendment: readings bound before execution',
                   'E2 analysis pre-execution amendment: readings bound before execution')
CONTRACT_OUTCOME = ('partly. Section 3 items 1, 2 and 4 of REVISION_PROTOCOL.md disclose E2 exposures from before this '
                    'protocol: the la_014 PyRadiomics full-volume identity probe (pair state, checkpoint states and '
                    'ambiguity counts), the la_005 timing-only full-volume probes, and geometry-only facts (tie-plane '
                    'counts of the frozen declarations, crop-versus-full grid offsets and Lung full-volume voxel '
                    'counts). No E2 preparation, plan, E2-P prediction or E2 extraction had been run on study data.')
CONTRACT_ORDER = ('E5', 'E6b', 'E3', 'E4', 'E2d', 'E2e_hippocampus', 'E2e_prostate', 'E2a', 'E2b', 'E2c', 'E2c_full')
PER_RECORD_EXCEPTION = ('A per-record exception while one source is prepared makes that source '
                        'preparation_or_verification_failed (its slots not_constructible); it does not stop the arm.')
PYTHON_COMMAND = 'python.exe -I -B -X utf8 '
REVISION_LISTING = ({'pid': 10, 'parent': 2,
                     'command': PYTHON_COMMAND+FAKE_DRIVE_PATH+'/clone/scripts/revision_2026_12/run_e6b.py --roots x'},)
UNREADABLE_LISTING = ({'pid': 11, 'parent': 2, 'command': None},)
DEVIATIONS_HEAD = ('# Deviations from protocol `radaccord-revision-2026-12` (synthetic copy of the self-test)\n\n'
                   '## Entry format\n\n```\n### D<n>: <short title>\n- UTC time: <YYYY-MM-DDThh:mm:ssZ>\n```\n\n'
                   '## Recorded deviations\n\n')


def synthetic_code(relative, gate_files=GATE_FILES, launcher_names=GATE_NAMES):
    """Synthetic E2 files: the two preparers define the gate literals, run_e2.py its code list (in the form of the
    real launcher) and a readings list; every other file is a docstring."""
    name = relative.split('/')[-1]
    if relative in (plans.CROP_PREPARER, plans.E2E_PREPARER):
        return (f'"""Synthetic {name}: the committed-code gate only."""\n'
                f'E2_REQUIRED_FILES = {tuple(gate_files)!r}\n'
                f'E2_ANALYSIS_PATTERN = {GATE_ANALYSIS!r}\n'
                f'E2_FILE_PATTERN = {GATE_PATTERN!r}\n')
    if relative == plans.LAUNCHER:
        return ('"""Synthetic run_e2.py: the launcher code list and a readings list."""\n'
                f'CODE_DIRECTORY = {CODE_FOLDER!r}\n'
                f"E2_CODE = tuple(f'{{CODE_DIRECTORY}}/{{name}}' for name in {tuple(launcher_names)!r})\n"
                f'LAUNCH_READINGS = {LAUNCH_READINGS!r}\n')
    return f'"""Synthetic {name}."""\n'


def synthetic_entry(number, title, utc, changed='none'):
    """One DEVIATIONS.md entry in the format of that file."""
    return (f'### D{number}: {title}\n- UTC time: {utc}\n- Outcome of the affected arm seen before the change: no.\n'
            f'- Reason: synthetic entry of the self-test.\n- Changed files: {changed}\n- Results affected: none.\n')


def synthetic_deviations():
    """(the synthetic DEVIATIONS.md with D1 to D8, the same followed by the readings entry D9 of --print-amendment)."""
    earlier = DEVIATIONS_HEAD+'\n'.join(synthetic_entry(number, f'Synthetic earlier entry {number}',
                                                        f'2026-12-0{number}T12:00:00Z') for number in range(1, 9))
    return earlier, earlier+'\n'+plans.amendment_entry(earlier, utc=READINGS_UTC)


def synthetic_clarifications(deviations, place='e2'):
    """The synthetic CLARIFICATIONS.md: the block of --print-clarification in the E2 section (place 'e2') or only in
    the following E4 section (place 'e4')."""
    block = plans.clarification_block(deviations)
    e2_part = block if place == 'e2' else 'Synthetic section without the block.\n'
    e4_part = block if place == 'e4' else ''
    return ('# Pre-execution clarifications (synthetic copy of the self-test)\n\n---\n\n'
            '## E6b — Feature impact in the realistic case (Section 11.2)\n\nSynthetic section.\n\n---\n\n'
            f'{plans.E2_SECTION_HEADING}\n\n{e2_part}\n---\n\n## E4 — Timing at scale (Section 9)\n\n'
            f'Synthetic section.\n{e4_part}')


class SyntheticClone:
    """A git repository written object by object under --scratch (loose zlib objects, one tree per commit, the branch
    revision-2026-12, HEAD and refs/remotes/github/revision-2026-12): no git command writes anything; git only reads
    it, through the read-only helpers of e2_plans (GIT_OPTIONAL_LOCKS=0)."""
    BRANCH = 'refs/heads/revision-2026-12'

    def __init__(self, root):
        self.root = Path(root)
        self.dot = self.root/'.git'
        for folder in ('objects/info', 'objects/pack', 'refs/heads', 'refs/tags', 'refs/remotes/github'):
            (self.dot/folder).mkdir(parents=True)
        (self.dot/'HEAD').write_bytes(b'ref: refs/heads/revision-2026-12\n')
        (self.dot/'config').write_bytes(b'[core]\n\trepositoryformatversion = 0\n\tfilemode = false\n\tbare = false\n')
        self.tracked, self.head, self.seconds, self.t0_code = set(), None, 1796896800, None

    def store(self, kind, data):
        raw = f'{kind} {len(data)}'.encode('ascii')+b'\0'+data
        name = hashlib.sha1(raw).hexdigest()
        path = self.dot/'objects'/name[:2]/name[2:]
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(zlib.compress(raw))
        return name

    def tree(self, files):
        groups = {}
        for relative, data in files.items():
            first, _, rest = relative.partition('/')
            if rest:
                groups.setdefault(first, {})[rest] = data
            else:
                groups[first] = data
        body = b''
        # Git order: a folder sorts as if its name ended with '/'.
        for name in sorted(groups, key=lambda key: key+'/' if isinstance(groups[key], dict) else key):
            value = groups[name]
            mode, digest = (b'40000', self.tree(value)) if isinstance(value, dict) else \
                (b'100644', self.store('blob', value))
            body += mode+b' '+name.encode('utf-8')+b'\0'+bytes.fromhex(digest)
        return self.store('tree', body)

    def files(self):
        """{repository-relative path: path} of the working files (the .git folder excluded)."""
        return {path.relative_to(self.root).as_posix(): path for path in sorted(self.root.rglob('*'))
                if path.is_file() and path.relative_to(self.root).parts[0] != '.git'}

    def write(self, relative, data):
        path = self.root/relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode('utf-8') if isinstance(data, str) else data)
        return sha(path)

    def text(self, relative):
        return (self.root/relative).read_bytes().decode('utf-8')

    def commit(self, message, add=(), remove=()):
        """Commit the working files of the tracked paths, with add and without remove, on revision-2026-12."""
        self.tracked = (self.tracked | set(add)) - set(remove)
        tree = self.tree({relative: (self.root/relative).read_bytes() for relative in sorted(self.tracked)})
        self.seconds += 60
        person = f'Synthetic <synthetic@invalid> {self.seconds} +0000'
        parent = f'parent {self.head}\n' if self.head else ''
        body = f'tree {tree}\n{parent}author {person}\ncommitter {person}\n\n{message}\n'
        self.head = self.store('commit', body.encode('utf-8'))
        (self.dot/self.BRANCH).write_bytes(self.head.encode('ascii')+b'\n')
        return self.head

    def push(self):
        """refs/remotes/github/revision-2026-12 as after a push of the branch."""
        (self.dot/plans.PUSHED_REF).write_bytes(self.head.encode('ascii')+b'\n')

    def code_map(self):
        """code_files_sha256 as preflight.py records it: every tracked file under scripts/revision_2026_12."""
        return {relative: sha(self.root/relative) for relative in sorted(self.tracked)
                if relative.startswith(CODE_FOLDER+'/')}

    def e2_map(self):
        """The SHA-256 of the E2 files: the gate and every tracked file matching E2_FILE_PATTERN."""
        return {relative: sha(self.root/relative) for relative in sorted(self.tracked)
                if relative in GATE_FILES or re.fullmatch(GATE_PATTERN, relative)}

    def preflight_record(self, relative, utc, code, *, passed=True, mode='study', kind='crop'):
        """A preparation preflight record in the structure its preparer writes (crop: e2_prepare_crops.py, the code
        under revision_preflight.checks; e2e: e2e_prepare.py, the code at the top level)."""
        if kind == 'crop':
            value = {'schema': plans.CROP_PREFLIGHT_SCHEMA, 'arm': relative.split('/')[-2], 'mode': mode,
                     'checked_utc': utc, 'revision_preflight': {'checks': {'code_files_sha256': code}},
                     'passed': passed}
        else:
            value = {'schema': plans.REVISION_PREFLIGHT_SCHEMA, 'experiment': 'E2e', 'mode': mode, 'checked_utc': utc,
                     'code_files_sha256': code, 'passed': passed}
        return write_json(self.root/relative, value)

    @contextmanager
    def state(self):
        """Restore the working files, the tracked set, the branch and the remote ref afterwards (loose objects written
        meanwhile stay; no ref points to them)."""
        saved = {relative: path.read_bytes() for relative, path in self.files().items()}
        tracked, head = set(self.tracked), self.head
        remote = self.dot/plans.PUSHED_REF
        pushed_ref = remote.read_bytes() if remote.is_file() else None
        try:
            yield self
        finally:
            for relative, path in self.files().items():
                if relative not in saved:
                    path.unlink()
            for relative, data in saved.items():
                path = self.root/relative
                if not path.is_file() or path.read_bytes() != data:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
            self.tracked, self.head = tracked, head
            (self.dot/self.BRANCH).write_bytes(head.encode('ascii')+b'\n')
            if pushed_ref is not None:
                remote.write_bytes(pushed_ref)
            elif remote.is_file():
                remote.unlink()


def fake_preflight(clone):
    """preflight() of preflight.py reduced to its committed-code part, on a synthetic clone (its other checks need the
    frozen private files): the tracked files are the HEAD tree (git ls-tree, read only); a tracked file under
    scripts/revision_2026_12 or protocol/revision_2026-12 whose working bytes differ from its HEAD blob, or a required
    file HEAD does not hold, fails experiment_code_committed; untracked working files under scripts/revision_2026_12
    are listed by name; code_files_sha256 holds the working SHA-256 of every tracked file under
    scripts/revision_2026_12."""
    def run(roots_path, experiment, environments, required_files=()):
        head = {}
        for item in (plans.git_bytes(clone.root, 'ls-tree', '-r', '-z', 'HEAD') or b'').split(b'\0'):
            if item:
                meta, _, name = item.partition(b'\t')
                head[name.decode('utf-8')] = meta.split()[2].decode('ascii')

        def blob(path):
            data = path.read_bytes()
            return hashlib.sha1(f'blob {len(data)}'.encode('ascii')+b'\0'+data).hexdigest()
        prefix = CODE_FOLDER+'/'
        tracked = sorted(name for name in head if name.startswith(prefix))
        modified = [name for name in head if name.startswith((prefix, 'protocol/revision_2026-12/')) and
                    (not (clone.root/name).is_file() or blob(clone.root/name) != head[name])]
        required = {Path(path).resolve().relative_to(clone.root.resolve()).as_posix() for path in required_files}
        checks = {'experiment_code_committed': not modified and required <= set(tracked)}
        public = {'schema': plans.REVISION_PREFLIGHT_SCHEMA, 'experiment': experiment,
                  'checked_utc': '2026-12-14T10:00:00+00:00',
                  'code_commit': (plans.git_bytes(clone.root, 'rev-parse', 'HEAD') or b'').decode('ascii').strip(),
                  'code_files_sha256': {name: sha(clone.root/name) for name in tracked},
                  'experiment_files': sorted(required),
                  'untracked_files_not_part_of_this_run': sorted(relative for relative in clone.files()
                                                                 if relative.startswith(prefix) and relative not in head),
                  'checks': checks, 'passed': all(checks.values())}
        return public['passed'], public, {}
    return run


def gate_call(clone, plan_set='E2d', deviations=(), mode='write', listing=(), preflight=None):
    """study_gate on the synthetic clone with an injected preflight and host listing (neither the gate nor the injected
    preflight reads the roots manifest, which does not exist)."""
    return plans.study_gate(clone.root.parent/'roots_never_read.json', plan_set, list(deviations), clone=clone.root,
                            run_preflight=preflight or fake_preflight(clone), mode=mode, listing=list(listing),
                            own_pid=1)


def part_d_texts():
    """The shared readings helpers and constants on synthetic texts (contract items 2 and 3)."""
    check(plans.READINGS_TITLES == CONTRACT_TITLES and plans.OUTCOME_PARTLY == CONTRACT_OUTCOME and
          plans.E2_SECTION_HEADING == '## E2 — Coverage extension (Section 7)' and plans.ORDER == CONTRACT_ORDER and
          plans.D6_ITEMS == ('E5', 'E6b', 'E3', 'E4') and plans.PUSHED_REF == 'refs/remotes/github/revision-2026-12'
          and plans.PREDICTIONS == 'results/revision_2026_12/E2P/predictions.json' and
          plans.PATH_PATTERN.pattern == r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/|file:' and
          [name for _, name in plans.READINGS_SOURCES] == ['E2_PREPARATION_READINGS', 'E2P_READINGS',
                                                          'LAUNCH_READINGS', 'ANALYSIS_READINGS'],
          'D: contract constants: the four readings titles, the shared outcome sentence, the E2 section heading, ORDER, '
          'the D6 items, the pushed ref, predictions.json, PATH_PATTERN with file: and the four readings lists')
    readings = plans.E2_PREPARATION_READINGS
    rules = [entry['rule'] for entry in readings]
    check([entry['id'] for entry in readings] == [f'E2-PR0{number}' for number in range(1, 8)] and
          readings[0]['sections'] == '1.4, 0.4, 4, 14' and
          '(the two preparers, e2_plans.py, predict_states.py, run_e2.py and analysis/e2_analysis.py, each with its '
          'self-test, preflight.py and revision_harness.py)' in rules[0] and
          "records it in the section 'E2 — Coverage extension (Section 7)'" in rules[0] and
          'is named with --deviation (repeatable)' in rules[0] and
          'Every plan set, prepared or not, requires at least one passed study-mode preparation preflight record' in
          rules[0] and rules[2].endswith(PER_RECORD_EXCEPTION) and rules[3].endswith(PER_RECORD_EXCEPTION) and
          'A stop that admits no technical retry' in rules[6] and
          'a process whose command line cannot be read counts as one' in rules[6] and
          'renames every final output it has already written under its canonical name to <stem>_attempt<n><suffix>'
          in rules[6] and 'so that every new run writes fresh canonical names' in rules[6] and
          'the step has produced its outputs and no new run of it starts' in rules[6] and
          all('\n' not in rule for rule in rules),
          'D: E2_PREPARATION_READINGS: E2-PR01 (Sections 1.4, 0.4, 4, 14) with the 14-file list, the CLARIFICATIONS '
          'section, the repeatable --deviation and a preflight for every plan set; E2-PR03 and E2-PR04 end with the '
          'per-record exception; E2-PR07 with the partial-output renames (addl-01), the non-retryable stop and the host '
          'processes')
    canonical = json.dumps(list(readings), sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    accented = ({'id': 'X01', 'sections': '1', 'rule': 'Préparation'},)
    check(plans.readings_sha256() == plans.readings_sha256(readings) ==
          hashlib.sha256(canonical.encode('utf-8')).hexdigest() and plans.readings_sha256(accented) ==
          hashlib.sha256('[{"id":"X01","rule":"Préparation","sections":"1"}]'.encode('utf-8')).hexdigest(),
          'D: readings_sha256 is the SHA-256 of the canonical JSON (sorted keys, compact, UTF-8 without escapes)')
    expect_value_error(lambda: plans.readings_sha256(({'id': 'X01', 'sections': '1', 'rule': float('nan')},)),
                       'D: readings_sha256 refuses a value that is not JSON (allow_nan=False)')
    earlier, deviations = synthetic_deviations()
    digest = plans.readings_sha256()
    lines = plans.reading_lines(readings)
    entry_lines = plans.amendment_entry(earlier, utc=READINGS_UTC).splitlines()
    check(plans.next_entry_number(earlier) == 9 and plans.next_entry_number('') == 1 and
          plans.next_entry_number(deviations) == 10 and entry_lines[0] == f'### D9: {CONTRACT_TITLES[0]}' and
          entry_lines[1] == f'- UTC time: {READINGS_UTC}' and
          entry_lines[2] == '- Outcome of the affected arm seen before the change: '+CONTRACT_OUTCOME and
          entry_lines[4:4+len(lines)] == lines and len(lines) == 7,
          'D: next_entry_number ignores the format template D<n>; amendment_entry gives D<max+1> in the contract order')
    entry = plans.deviation_block(deviations, 'D9')
    other = (f'### D10: {CONTRACT_TITLES[2]}\n- UTC time: 2026-12-09T09:00:00Z\n'
             f'- Reason: SHA-256 {plans.readings_sha256(LAUNCH_READINGS)}.\n'
             + '\n'.join(plans.reading_lines(LAUNCH_READINGS))+'\n- Changed files: none\n- Results affected: none.\n')
    check(plans.amendment_recorded(deviations, readings, digest) == 'D9' and
          plans.amendment_recorded(earlier, readings, digest) is None and
          plans.amendment_recorded(None, readings, digest) is None and
          plans.amendment_recorded(deviations+'\n'+other, LAUNCH_READINGS, plans.readings_sha256(LAUNCH_READINGS)) ==
          'D10' and plans.amendment_recorded(deviations+'\n'+other, readings, digest) == 'D9',
          'D: amendment_recorded finds the single entry with the SHA-256 and every reading line (any readings list)')
    changed = deviations.replace(lines[4], lines[4][:-1]+';', 1)
    check(changed != deviations and plans.amendment_recorded(changed, readings, digest) is None and
          plans.amendment_recorded(deviations.replace(digest, '0'*64), readings, digest) is None and
          plans.amendment_recorded(deviations+'\n'+entry.replace('### D9:', '### D10:', 1), readings, digest) is None,
          'D: amendment_recorded is None when one rule line differs, without the SHA-256 and for two such entries')
    # A reading whose rule has sub-bullets (the style of E2P-R08 to E2P-R10, E2-L07, E2-L08 and E2-AN01) is recorded
    # as consecutive whole lines.
    bulleted = ({'id': 'E2-AN01', 'sections': '7.7', 'rule': 'Synthetic lead:\n    - first point;\n    - second point.'},
                {'id': 'E2-AN02', 'sections': '7.8', 'rule': 'Synthetic single-line reading.'})
    bulleted_digest = plans.readings_sha256(bulleted)
    bulleted_lines = plans.reading_lines(bulleted)
    bulleted_entry = (f'### D10: {CONTRACT_TITLES[3]}\n- UTC time: 2026-12-09T09:00:00Z\n'
                      f'- Reason: SHA-256 {bulleted_digest}.\n' + '\n'.join(bulleted_lines) +
                      '\n- Changed files: none\n- Results affected: none.\n')
    recorded = deviations+'\n'+bulleted_entry
    swapped = recorded.replace('    - first point;\n    - second point.', '    - second point.\n    - first point;', 1)
    split = recorded.replace('Synthetic lead:\n    - first point;', 'Synthetic lead:\n\n    - first point;', 1)
    extended = recorded.replace('    - second point.\n', '    - second point. Extra.\n', 1)
    check(len(bulleted_lines) == 2 and bulleted_lines[0].count('\n') == 2 and
          plans.amendment_recorded(recorded, bulleted, bulleted_digest) == 'D10' and
          plans.amendment_recorded(recorded.replace('\n', '\r\n'), bulleted, bulleted_digest) == 'D10' and
          plans.amendment_recorded(recorded, readings, digest) == 'D9' and
          swapped != recorded and plans.amendment_recorded(swapped, bulleted, bulleted_digest) is None and
          split != recorded and plans.amendment_recorded(split, bulleted, bulleted_digest) is None and
          extended != recorded and plans.amendment_recorded(extended, bulleted, bulleted_digest) is None,
          'D: amendment_recorded finds a reading with sub-bullets as consecutive whole lines (also with CRLF line ends) '
          'and is None when its sub-bullets are reordered, separated by a blank line or extended')
    check(plans.deviation_block(deviations, 'D3') ==
          synthetic_entry(3, 'Synthetic earlier entry 3', '2026-12-03T12:00:00Z')+'\n' and
          plans.deviation_block(deviations, 'D42') is None and
          plans.deviation_block(deviations+'\n'+synthetic_entry(3, 'Twice', '2026-12-11T08:00:00Z'), 'D3') is None,
          'D: deviation_block gives the single entry up to the next heading; None when absent or twice')
    lead = plans.clarification_block(deviations).splitlines()[0]
    unrecorded = plans.clarification_block(earlier+'\n'+synthetic_entry(9, 'Synthetic entry 9', '2026-12-09T09:00:00Z'))
    check(f'`{digest}` in D9 (outcome seen: partly' in lead and
          f'`{digest}` in D10 (outcome seen: partly' in unrecorded.splitlines()[0],
          'D: clarification_block names the entry that records the readings, or the next number when none does')
    heading, section = plans.E2_SECTION_HEADING, plans.clarification_section
    body = f'{heading}\n\nThe readings: `{digest}`.\n'
    later = '## E2-P — Header-only source data types (Section 7.1)'
    check(section(f'# Title\n\n---\n\n{body}\n---\n\n{later}\n\nLater: `{digest}`.\n') == body+'\n' and
          section(f'{heading}\n\nNothing yet.\n---\n\n`{digest}`\n') == f'{heading}\n\nNothing yet.\n' and
          section(f'{heading}\n\nNothing yet.\n{later}\n\n`{digest}`\n') == f'{heading}\n\nNothing yet.\n' and
          digest in section(f'{heading}\n\n### Preparation\n\n`{digest}`\n---\n') and section(body) == body,
          'D: clarification_section runs from the one E2 heading to the next "---" line or "## " heading (a later '
          'section is never searched; a "### " line does not end it)')
    check(section(None) is None and section('# Title\n') is None and section(body+'\n---\n\n'+body) is None and
          section(body.replace(heading, heading+' ', 1)) is None and section(body.replace(heading, '#'+heading, 1))
          is None, 'D: clarification_section is None for no heading, two headings, a heading with a trailing space and '
                   'a heading of another level')


def part_d_processes():
    """other_revision_processes (moved unchanged from run_e2.py) and host_processes_rule on injected listings."""
    folder = FAKE_DRIVE_PATH+'/clone/scripts/revision_2026_12/'
    own = PYTHON_COMMAND+folder+'e2_plans.py --roots x --plan-set E2d'
    listing = [{'pid': 98, 'parent': 1, 'command': own}, {'pid': 99, 'parent': 98, 'command': own},
               {'pid': 100, 'parent': 99, 'command': PYTHON_COMMAND+folder+'revision_harness.py'},
               {'pid': 10, 'parent': 1, 'command': PYTHON_COMMAND+folder+'run_e6b.py --roots x'},
               {'pid': 11, 'parent': 1, 'command': None},
               {'pid': 12, 'parent': 1, 'command': PYTHON_COMMAND+FAKE_DRIVE_PATH+'/clone/scripts/run_operational_benchmark.py'},
               {'pid': 20, 'parent': 1, 'command': PYTHON_COMMAND+'-m http.server'}]
    found = plans.other_revision_processes(listing=listing, own_pid=99)
    check(found == [{'pid': 10, 'name': 'run_e6b.py', 'reason': 'revision_marker', 'script': 'run_e6b.py'},
                    {'pid': 11, 'name': 'command line not readable', 'reason': 'command_line_not_readable',
                     'script': 'command line not readable'},
                    {'pid': 12, 'name': 'run_operational_benchmark.py', 'reason': 'revision_marker',
                     'script': 'run_operational_benchmark.py'}] and not plans.PATH_PATTERN.search(json.dumps(found)),
          'D: other_revision_processes: this process, its child and the interpreter redirector it was started through '
          'are excluded; a revision script, a frozen harness and a process whose command line cannot be read are '
          'found, path-free ({pid, name, reason}); an unrelated Python process is not')
    check(plans.other_revision_processes(listing=listing, own_pid=99, markers=('run_e6b.py',)) == found[:2] and
          plans.other_revision_processes(listing=[], own_pid=1) == [] and
          plans.host_processes_rule(listing=[], own_pid=1) == {'count': 0, 'processes': []},
          'D: other_revision_processes takes its markers; an empty listing gives no process and the host rule records '
          'count 0')
    expect_failure(lambda: plans.host_processes_rule(listing=listing, own_pid=99),
                   '3 other revision process(es) run on the host (run_e6b.py (pid 10), command line not readable (pid '
                   '11), run_operational_benchmark.py (pid 12))',
                   'D: host_processes_rule refuses while other revision processes run and names them path-free')
    original = plans.python_processes
    plans.python_processes = lambda: None
    try:
        check(plans.other_revision_processes() is None, 'D: other_revision_processes is None without a host listing')
        expect_failure(lambda: plans.host_processes_rule(), 'the host process listing is unavailable',
                       'D: host_processes_rule refuses when the host listing is unavailable')
    finally:
        plans.python_processes = original


def part_d_d6(base):
    """d6_prerequisites (contract item 5) on synthetic E5, E6b, E3 and E4 run records."""
    results = base/plans.RESULTS
    check(all(plans.RUN_RECORD_SCHEMAS[item] in (HERE/f'run_{item.lower()}.py').read_text(encoding='utf-8')
              for item in plans.D6_ITEMS) and plans.RUN_RECORD_SCHEMAS['E3'] == 'radaccord-revision-run-record-2',
          'D: D6: each run-record schema is the literal its launcher writes (run_e5.py, run_e6b.py, run_e3.py, '
          'run_e4.py, read only)')

    def record(item, **change):
        value = {'schema': plans.RUN_RECORD_SCHEMAS[item], 'protocol_id': plans.PROTOCOL_ID, 'experiment': item,
                 'label': plans.LABEL, **({'mode': 'study', 'started': True} if item == 'E6b' else {})}
        value.update(change)
        return value

    def reset():
        if results.exists():
            shutil.rmtree(results)
        for item in plans.D6_ITEMS:
            write_json(results/item/'run_record.json', record(item))
    reset()
    state = plans.d6_prerequisites(base)
    check(list(state) == list(plans.D6_ITEMS) and all(
        state[item] == {'file': f'{plans.RESULTS}/{item}/run_record.json', 'sha256': sha(results/item/'run_record.json'),
                        'status': 'run_record', 'problems': []} for item in plans.D6_ITEMS),
          'D: d6_prerequisites passes on synthetic E5, E6b, E3 and E4 run records ({file, sha256, status, problems})')
    cases = (
        ('E6b', lambda: write_json(results/'E6b'/'run_record.json', record('E6b', mode='selftest')),
         "mode 'selftest'", 'an E6b run record in self-test mode'),
        ('E6b', lambda: write_json(results/'E6b'/'run_record.json', record('E6b', started=False)),
         'started False', 'an E6b run record that did not start'),
        ('E6b', lambda: (results/'E6b_technical_retry_1').mkdir(),
         'E6b_technical_retry_1/run_record.json is missing', 'E6b_technical_retry_1 without a run record'),
        ('E6b', lambda: write_json(results/'E6b_technical_retry_1'/'run_record.json', record('E6b', mode='selftest')),
         "mode 'selftest'", 'an E6b technical retry in self-test mode'),
        ('E6b', lambda: (results/'E6b_technical_retry_01').mkdir(), 'without the canonical name',
         'an E6b retry folder without the canonical name'),
        ('E5', lambda: (results/'E5'/'technical_retry_1').mkdir(), 'E5/technical_retry_1/run_record.json is missing',
         'an E5 technical retry without its run record'),
        ('E4', lambda: write_json(results/'E4'/'run_record.json', record('E4', experiment='E5')),
         "experiment 'E5', not E4", 'a wrong experiment value'),
        ('E3', lambda: write_json(results/'E3'/'run_record.json', record('E3', schema='radaccord-revision-run-record-1')),
         "schema 'radaccord-revision-run-record-1', not radaccord-revision-run-record-2", 'another E3 schema'),
        ('E5', lambda: write_json(results/'E5'/'run_record.json', record('E5', protocol_id='radaccord-other')),
         "protocol_id 'radaccord-other'", 'another protocol'),
        ('E4', lambda: (results/'E4'/'run_record.json').unlink(), 'E4/run_record.json is missing', 'no E4 run record'),
        ('E5', lambda: (results/'E5'/'run_record.json').write_text('not JSON', encoding='utf-8'),
         'cannot be read as JSON', 'an E5 run record that is not JSON'))
    for item, change, fragment, message in cases:
        reset()
        change()
        state = plans.d6_prerequisites(base)
        check(state[item]['status'] == 'missing' and any(fragment in problem for problem in state[item]['problems']) and
              all(state[name]['status'] == 'run_record' for name in plans.D6_ITEMS if name != item),
              f'D: d6_prerequisites reports {message} (status missing)')
    reset()
    for relative, item in (('E6b_technical_retry_1', 'E6b'), ('E5/technical_retry_1', 'E5'),
                           ('E4/technical_retry_2', 'E4')):
        write_json(results/relative/'run_record.json', record(item))
    (results/'E3'/'technical_retry_1.json').write_text('{}\n', encoding='utf-8')
    state = plans.d6_prerequisites(base)
    check(all(state[item]['status'] == 'run_record' for item in plans.D6_ITEMS),
          'D: d6_prerequisites passes with technical retries that have their run records (E3: one record covers its '
          'retries)')
    shutil.rmtree(results)


def part_d_clone(base):
    """The synthetic clone (base commit) and the read-only git helpers head_blob, committed_text and pushed."""
    earlier, deviations = synthetic_deviations()
    clone = SyntheticClone(base/'clone')
    files = {relative: synthetic_code(relative) for relative in GATE_FILES}
    files.update({OTHER_SCRIPT: '"""Synthetic script of another experiment."""\n', plans.DEVIATIONS_FILE: deviations,
                  plans.CLARIFICATIONS_FILE: synthetic_clarifications(deviations),
                  plans.PROTOCOL_MD: '# Synthetic protocol\n'})
    for relative, text in files.items():
        clone.write(relative, text)
    clone.commit('synthetic base', add=files)
    found = (plans.git_bytes(clone.root, 'rev-parse', '--absolute-git-dir') or b'').decode('utf-8').strip()
    check(bool(found) and Path(found).resolve() == clone.dot.resolve(),
          'D: git reads the synthetic clone as its own repository (objects, refs and HEAD written by this self-test; no '
          'git command writes anything)')
    draft = f'{CODE_FOLDER}/e2_untracked_draft.py'
    check(plans.committed_text(clone.root, plans.DEVIATIONS_FILE) == deviations and
          plans.head_blob(clone.root, plans.DEVIATIONS_FILE) == deviations.encode('utf-8') and
          plans.committed_text(clone.root, f'{plans.PROTOCOL_MD}.missing') is None,
          'D: committed_text and head_blob give the HEAD blob of a committed file; None for a file HEAD does not hold')
    with clone.state():
        clone.write(plans.DEVIATIONS_FILE, deviations+'\nWorking copy only.\n')
        clone.write(draft, '"""Untracked."""\n')
        check(plans.committed_text(clone.root, plans.DEVIATIONS_FILE) is None and
              plans.committed_text(clone.root, draft) is None and plans.head_blob(clone.root, draft) is None,
              'D: committed_text is None when the working file differs from HEAD and for an untracked file')
    check(plans.pushed(clone.root, plans.DEVIATIONS_FILE) is False,
          'D: pushed is False while refs/remotes/github/revision-2026-12 does not exist')
    clone.push()
    check(plans.pushed(clone.root, plans.DEVIATIONS_FILE) is True and plans.pushed(clone.root, draft) is False,
          'D: pushed is True when the last commit of the file is on refs/remotes/github/revision-2026-12; False for a '
          'file no commit touches')
    with clone.state():
        clone.write(plans.DEVIATIONS_FILE, deviations+'\n'+synthetic_entry(10, 'Committed, not pushed',
                                                                          '2026-12-11T08:00:00Z'))
        clone.commit('a commit that is not pushed')
        check(plans.pushed(clone.root, plans.DEVIATIONS_FILE) is False and
              plans.pushed(clone.root, plans.CLARIFICATIONS_FILE) is True,
              'D: pushed is False when the last commit of the file is not an ancestor of the remote ref, and stays True '
              'for a file last changed in a pushed commit')
        clone.push()
        check(plans.pushed(clone.root, plans.DEVIATIONS_FILE) is True, 'D: pushed is True after the push')
    real = plans.committed_text(REPOSITORY, plans.PROTOCOL_MD)
    check(real is not None and real == (REPOSITORY/plans.PROTOCOL_MD).read_bytes().decode('utf-8') and
          plans.pushed(REPOSITORY, plans.PROTOCOL_MD) is True,
          'D: on this repository (git read only): REVISION_PROTOCOL.md equals its HEAD blob and its last commit is on '
          'refs/remotes/github/revision-2026-12')
    clone.t0_code = clone.code_map()
    clone.preflight_record(E2D_PREFLIGHT, T0, clone.t0_code)
    return clone


def part_d_gate(clone):
    """study_gate on the synthetic clone: the passing gate and each refusal (E2-PR01, E2-PR07, addl-02, addl-03)."""
    earlier, deviations = synthetic_deviations()
    digest = plans.readings_sha256()
    check(plans.e2_gate(clone.root) == {'E2_REQUIRED_FILES': GATE_FILES, 'E2_ANALYSIS_PATTERN': GATE_ANALYSIS,
                                        'E2_FILE_PATTERN': GATE_PATTERN} and
          plans.launcher_code(clone.root/plans.LAUNCHER) == GATE_FILES and plans.E2_FILE_PATTERN_DEFAULT == GATE_PATTERN
          and plans.known_readings_digests(clone.root) == tuple(sorted({digest, plans.readings_sha256(LAUNCH_READINGS)})),
          'D: synthetic clone: both preparers define the 14-file gate of the contract, launcher_code() of run_e2.py '
          'equals it; the readings SHA-256 values are this list and the plain-literal LAUNCH_READINGS of run_e2.py')
    record = gate_call(clone)
    readings = record['preparation_readings']
    reference = {'file': E2D_PREFLIGHT, 'sha256': sha(clone.root/E2D_PREFLIGHT), 'utc': T0, 'e2_files_differing': []}
    check(record['passed'] is True and record['mode'] == 'write' and
          record['host_processes'] == {'count': 0, 'processes': []} and record['predictions_absent'] is True and
          record['deviations'] == [] and record['code_differs_from_earlier_records'] is False and
          record['e2_files_sha256'] == clone.e2_map() and set(record['e2_files_sha256']) == set(GATE_FILES) and
          record['revision_preflight']['code_commit'] == clone.head and record['e2_code_rule']['passed'] is True and
          record['e2_code_rule']['required_files'] == list(GATE_FILES) and
          record['e2_code_rule']['launcher_code_files'] == list(GATE_FILES) and
          record['e2_code_rule']['analysis_scripts_committed'] == [f'{CODE_FOLDER}/analysis/e2_analysis.py'] and
          readings['sha256'] == digest and readings['recorded_in'] == 'D9' and readings['committed'] is True and
          readings['file_sha256'] == plans.sha256_text(deviations) and
          readings['clarifications']['section_found'] is True and readings['clarifications']['records_sha256'] is True
          and readings['passed'] is True and record['preparation_preflight_records'] == [reference] and
          record['e2_freeze'] == {'records': [{**reference, 'kind': 'preparation_preflight'}], 'differing': {},
                                  'covered_by': {}, 'passed': True} and
          not plans.PATH_PATTERN.search(json.dumps(record)),
          'D: study_gate passes on the synthetic clone holding tracked copies of the 14 E2 files and records its checks '
          '(host processes, predictions absent, committed code, the readings entry D9 and the E2 section of '
          'CLARIFICATIONS.md read from their HEAD blobs, the E2d preparation preflight, the freeze), path-free')
    dry = gate_call(clone, mode='dry_run')
    verify = gate_call(clone, mode='verify', listing=REVISION_LISTING)
    check(dry['passed'] and dry['mode'] == 'dry_run' and dry['predictions_absent'] is True and verify['passed'] and
          verify['mode'] == 'verify' and verify['host_processes'] is None and verify['predictions_absent'] is None,
          'D: study_gate in --dry-run checks the same; --verify (before a launch) leaves the host rule to the launcher')
    check(all(gate_call(clone, plan_set)['passed'] for plan_set in ('E2a', 'E2b', 'E2c_full')),
          'D: addl-02: E2a, E2b and E2c_full pass with a passed preparation preflight (here that of E2d)')
    for plan_set in ('E2c', 'E2e_hippocampus', 'E2e_prostate'):
        expect_failure(lambda plan_set=plan_set: gate_call(clone, plan_set),
                       f'no passed study-mode preparation preflight record of {plan_set} exists',
                       f'D: {plan_set} needs a preflight of its own preparation (only that of E2d exists)')
    expect_failure(lambda: gate_call(clone, mode='plan'), "Unknown study-gate mode 'plan'",
                   'D: study_gate refuses an unknown mode')
    calls = []

    def recorder(*arguments):
        calls.append(arguments)
        return fake_preflight(clone)(*arguments)
    for listing, what in ((REVISION_LISTING, "one 'revision_2026_12' command line"),
                          (UNREADABLE_LISTING, 'one unreadable command line')):
        for mode in ('write', 'dry_run'):
            expect_failure(lambda listing=listing, mode=mode: gate_call(clone, mode=mode, listing=listing,
                                                                        preflight=recorder),
                           '1 other revision process(es) run on the host', f'D: addl-03: {mode}: {what} in the listing')
    record = gate_call(clone, listing=[{'pid': 20, 'parent': 2, 'command': PYTHON_COMMAND+'-m http.server'}],
                       preflight=recorder)
    check(record['host_processes'] == {'count': 0, 'processes': []} and len(calls) == 1,
          'D: addl-03: each host refusal came before the revision preflight (never called); an unrelated Python process '
          'passes')
    with clone.state():
        write_json(clone.root/plans.PREDICTIONS, {'schema': 'radaccord-revision-e2p-predictions-1',
                                                  'created_utc': '2026-12-12T10:00:00+00:00',
                                                  'code': {'e2_files_sha256': clone.e2_map()}})
        for mode in ('write', 'dry_run'):
            expect_failure(lambda mode=mode: gate_call(clone, mode=mode, preflight=recorder),
                           f'{plans.PREDICTIONS} exists, so E2-P has run', f'D: E2P-08: {mode} once predictions.json exists')
        check(len(calls) == 1, 'D: E2P-08: refused before the revision preflight')
    analysis_test = f'{CODE_FOLDER}/selftest_e2_analysis.py'
    with clone.state():
        clone.commit('a required file dropped from HEAD (the working file stays, untracked)', remove=[analysis_test])
        expect_failure(lambda: gate_call(clone), f"required not committed: ['{analysis_test}']",
                       'D: study_gate: an untracked required file is refused, naming the file')
    with clone.state():
        draft = f'{CODE_FOLDER}/e2_draft_notes.py'
        clone.write(draft, '"""An untracked E2 draft."""\n')
        expect_failure(lambda: gate_call(clone), f"untracked E2 files: ['{draft}']",
                       'D: study_gate: an untracked E2 file outside the gate is refused, naming the file')
    with clone.state():
        clone.write(f'{CODE_FOLDER}/run_e9_draft.py', '"""An untracked draft of another experiment."""\n')
        check(gate_call(clone)['passed'], 'D: study_gate: an untracked draft of another experiment is allowed')
    with clone.state():
        clone.write(plans.LAUNCHER, synthetic_code(plans.LAUNCHER, launcher_names=GATE_NAMES+('e2_launch_helpers.py',)))
        clone.commit('the launcher lists a file outside the gate')
        expect_failure(lambda: gate_call(clone),
                       f"launcher files outside the gate: ['{CODE_FOLDER}/e2_launch_helpers.py']",
                       'D: study_gate: a run_e2.E2_CODE entry outside the gate is refused')
    with clone.state():
        clone.write(plans.LAUNCHER, '"""Synthetic run_e2.py."""\nNAMES = (\'run_e2.py\',)\nE2_CODE = tuple(sorted(NAMES))\n')
        clone.commit('a launcher list that is not a literal')
        expect_failure(lambda: gate_call(clone), 'launcher files outside the gate: None',
                       'D: study_gate: a launcher code list that cannot be read from its syntax tree is refused')
    with clone.state():
        clone.write(plans.E2E_PREPARER, synthetic_code(plans.E2E_PREPARER, gate_files=GATE_FILES[:-1]))
        clone.commit('the two preparers define different gates')
        expect_failure(lambda: gate_call(clone), 'do not define the same committed-code gate',
                       'D: study_gate: two different preparer gates are refused')
    with clone.state():
        twelve = tuple(path for path in GATE_FILES if 'e2_analysis' not in path)
        for preparer in (plans.CROP_PREPARER, plans.E2E_PREPARER):
            clone.write(preparer, synthetic_code(preparer, gate_files=twelve))
        clone.commit('the former 12-file gate')
        expect_failure(lambda: gate_call(clone), f"launcher files outside the gate: ['{CODE_FOLDER}/analysis/"
                                                 f"e2_analysis.py', '{CODE_FOLDER}/selftest_e2_analysis.py']",
                       'D: study_gate: the former 12-file gate is refused against the 14-file launcher list')
    reading = plans.reading_lines(plans.E2_PREPARATION_READINGS)[3]
    entry = plans.deviation_block(deviations, 'D9')
    for text, message in ((earlier, 'no E2-PR entry in the committed DEVIATIONS.md'),
                          (deviations.replace(reading, reading+' Edited.', 1), 'the entry with one E2-PR line changed'),
                          (deviations+'\n'+entry.replace('### D9:', '### D10:', 1), 'two entries recording the readings')):
        with clone.state():
            clone.write(plans.DEVIATIONS_FILE, text)
            clone.commit(message)
            expect_failure(lambda: gate_call(clone), f'holds no single entry with the SHA-256 {digest}',
                           f'D: study_gate: {message}')
    with clone.state():
        clone.write(plans.DEVIATIONS_FILE, deviations+'\n'+synthetic_entry(10, 'Working copy only', '2026-12-11T08:00:00Z'))
        expect_failure(lambda: gate_call(clone), f'{plans.DEVIATIONS_FILE} is not committed with its working file equal '
                                                 'to HEAD', 'D: study_gate: DEVIATIONS.md with an uncommitted change')
    clarifications = clone.text(plans.CLARIFICATIONS_FILE)
    for text, message in ((synthetic_clarifications(deviations, place='e4'),
                           'the SHA-256 only in another CLARIFICATIONS.md section'),
                          (clarifications.replace(plans.E2_SECTION_HEADING, plans.E2_SECTION_HEADING+' ', 1),
                           'the E2 heading with a trailing space'),
                          (clarifications+f'\n---\n\n{plans.E2_SECTION_HEADING}\n\nA second E2 section.\n',
                           'two E2 sections')):
        with clone.state():
            clone.write(plans.CLARIFICATIONS_FILE, text)
            clone.commit(message)
            expect_failure(lambda: gate_call(clone), f'does not record the SHA-256 {digest} inside its one section',
                           f'D: study_gate: {message}')
    with clone.state():
        clone.write(plans.CLARIFICATIONS_FILE, clarifications+'\nWorking copy only.\n')
        expect_failure(lambda: gate_call(clone), f'{plans.CLARIFICATIONS_FILE} is not committed with its working file '
                                                 'equal to HEAD', 'D: study_gate: CLARIFICATIONS.md with an uncommitted '
                                                                  'change')
    with clone.state():
        (clone.root/E2D_PREFLIGHT).unlink()
        expect_failure(lambda: gate_call(clone, 'E2a'), 'every plan set, prepared or not, requires one (E2-PR01)',
                       'D: addl-02: E2a with no passed preparation preflight anywhere')
        expect_failure(lambda: gate_call(clone, 'E2d'), 'no passed study-mode preparation preflight record of E2d exists',
                       'D: addl-02: E2d with no passed preparation preflight')
        for options, message in (({'passed': False}, 'a preparation preflight that did not pass'),
                                 ({'mode': 'selftest'}, 'a self-test-mode preparation preflight')):
            clone.preflight_record(E2D_PREFLIGHT, T0, clone.t0_code, **options)
            expect_failure(lambda: gate_call(clone, 'E2b'), 'requires one (E2-PR01)', f'D: addl-02: {message} does not count')
        clone.preflight_record(f'{plans.RESULTS}/E2c/prepare_preflight.json', T0, clone.t0_code)
        check(gate_call(clone, 'E2c')['passed'] and gate_call(clone, 'E2b')['passed'],
              'D: addl-02: a passed E2c preparation preflight serves E2c and the sets without preparation')
        expect_failure(lambda: gate_call(clone, 'E2d'), 'no passed study-mode preparation preflight record of E2d exists',
                       'D: addl-02: E2d with only an E2c preparation preflight')
        clone.preflight_record(f'{plans.RESULTS}/E2d/prepare_preflight_attempt2.json', T0, clone.t0_code)
        clone.preflight_record(f'{plans.RESULTS}/E2e/hippocampus_preflight_20261210T100000000000Z.json', T0,
                               clone.t0_code, kind='e2e')
        record = gate_call(clone, 'E2e_hippocampus')
        check(record['passed'] and gate_call(clone, 'E2d')['passed'] and len(record['preparation_preflight_records']) == 3,
              'D: the preflight of a technical retry (attempt name) and the Hippocampus preflight of e2e_prepare.py '
              '(schema radaccord-revision-preflight-1, experiment E2e, code at the top level) count')
        expect_failure(lambda: gate_call(clone, 'E2e_prostate'),
                       'no passed study-mode preparation preflight record of E2e_prostate exists',
                       'D: addl-02: E2e_prostate with only the Hippocampus preflight of E2e')
        clone.preflight_record(E2D_PREFLIGHT, T0, {})
        expect_failure(lambda: gate_call(clone, 'E2d'), 'a passed preparation preflight record without the code SHA-256',
                       'D: a passed preparation preflight record without its code SHA-256 values is refused')


def part_d_freeze(clone):
    """E2-PR01 code freeze through study_gate with repeatable --deviation entries (e2_freeze_state, cited_deviation)."""
    _, deviations = synthetic_deviations()
    old_plans = clone.t0_code[PLANS_FILE]
    with clone.state():
        new_plans = clone.write(PLANS_FILE, synthetic_code(PLANS_FILE)+'# corrected after the first E2 preparation\n')
        clone.commit('E2 plans corrected')
        expect_failure(lambda: gate_call(clone), f"not covered: ['{PLANS_FILE}']",
                       'D: freeze: one E2 file changed after a passed preparation preflight, without --deviation')
        listed = f'{PLANS_FILE}: old SHA-256 {old_plans}, new SHA-256 {new_plans}'
        launch_digest = plans.readings_sha256(LAUNCH_READINGS)
        entries = [synthetic_entry(10, 'E2 plans corrected after the first E2 preparation', '2026-12-11T09:00:00Z', listed),
                   synthetic_entry(11, 'E2 plans corrected (dated before the preflight)', '2026-12-10T09:59:59Z', listed),
                   synthetic_entry(12, 'Plans corrected (the experiment is not named)', '2026-12-11T09:02:00Z', listed),
                   synthetic_entry(13, 'E2 plans corrected (old SHA-256 only)', '2026-12-11T09:03:00Z',
                                   f'{PLANS_FILE}: old SHA-256 {old_plans}'),
                   synthetic_entry(14, CONTRACT_TITLES[2], '2026-12-11T09:04:00Z', listed),
                   synthetic_entry(15, 'E2 plans corrected with the launcher readings', '2026-12-11T09:05:00Z',
                                   f'{listed}; launcher readings SHA-256 {launch_digest}'),
                   synthetic_entry(16, 'E2 plans corrected (dated at the preflight)', '2026-12-10T10:00:00Z', listed)]
        text = deviations+'\n'+'\n'.join(entries)
        clone.write(plans.DEVIATIONS_FILE, text)
        clone.commit('entries')
        record = gate_call(clone, deviations=['D10'])
        check(record['passed'] and record['deviations'] == [
            {'id': 'D10', 'heading': 'D10: E2 plans corrected after the first E2 preparation',
             'utc': '2026-12-11T09:00:00Z', 'entry_sha256': plans.sha256_text(plans.deviation_block(text, 'D10')),
             'file_sha256': plans.sha256_text(text)}] and record['e2_freeze']['differing'] == {PLANS_FILE: new_plans}
              and record['e2_freeze']['covered_by'] == {PLANS_FILE: ['D10']} and
              record['code_differs_from_earlier_records'] is True and
              record['preparation_preflight_records'][0]['e2_files_differing'] == [PLANS_FILE] and
              record['e2_files_sha256'][PLANS_FILE] == new_plans,
              'D: freeze: --deviation D10 (dated after the preflight, names E2, lists the new SHA-256) is accepted and '
              'recorded in study_gate.deviations')
        check(gate_call(clone, deviations=['D10'], mode='dry_run')['deviations'][0]['id'] == 'D10',
              'D: freeze: --dry-run accepts the same entry')
        for names, fragment, message in (
                ([], f"not covered: ['{PLANS_FILE}']", 'without --deviation the change stays refused'),
                (['D11'], 'D11 is dated 2026-12-10T09:59:59Z, not after 2026-12-10T10:00:00+00:00',
                 'an entry dated before the preflight'),
                (['D16'], 'D16 is dated 2026-12-10T10:00:00Z, not after', 'an entry dated at the preflight time'),
                (['D12'], 'D12 does not name E2', 'an entry that does not name E2'),
                (['D13'], 'D13 lists the current SHA-256 of no changed E2 file', 'an entry with the old SHA-256 only'),
                (['D14'], 'D14 is a readings amendment; it cannot cover a change of the E2 code',
                 'an entry with the title of a readings amendment'),
                (['D15'], 'D15 records the SHA-256 of a readings list',
                 'an entry with the SHA-256 of another readings list (LAUNCH_READINGS from its syntax tree)'),
                (['D9'], 'D9 records the SHA-256 of a readings list', 'the readings entry as the deviation'),
                (['D10', 'D10'], 'D10 is named twice', 'one entry named twice'),
                (['D10', 'D11'], 'D11 is dated', 'a valid entry together with an invalid one'),
                (['D99'], 'D99 must be exactly one entry', 'an entry that does not exist'),
                (['d10'], "'d10' is not a DEVIATIONS.md entry of the form D<k>", 'an identifier of another form')):
            expect_failure(lambda names=names: gate_call(clone, deviations=names), fragment, f'D: freeze: {message}')
        clone.write(plans.DEVIATIONS_FILE, text+'\n'+synthetic_entry(17, 'E2 plans corrected (working file only)',
                                                                     '2026-12-11T09:07:00Z', listed))
        expect_failure(lambda: gate_call(clone, deviations=['D17']),
                       'must be committed, with the working file equal to HEAD, before D17 can be cited',
                       'D: freeze: an entry present only in the working DEVIATIONS.md and not in HEAD')
    with clone.state():
        new_plans = clone.write(PLANS_FILE, synthetic_code(PLANS_FILE)+'# two files changed\n')
        new_predict = clone.write(PREDICT_FILE, synthetic_code(PREDICT_FILE)+'# two files changed\n')
        entries = [synthetic_entry(10, 'E2 plans corrected', '2026-12-11T09:00:00Z',
                                   f'{PLANS_FILE}: new SHA-256 {new_plans}'),
                   synthetic_entry(11, 'E2-P predictor corrected', '2026-12-11T09:01:00Z',
                                   f'{PREDICT_FILE}: new SHA-256 {new_predict}'),
                   synthetic_entry(12, 'E2 plans and E2-P predictor corrected', '2026-12-11T09:02:00Z',
                                   f'{PLANS_FILE}: new SHA-256 {new_plans}; {PREDICT_FILE}: new SHA-256 {new_predict}')]
        clone.write(plans.DEVIATIONS_FILE, deviations+'\n'+'\n'.join(entries))
        clone.commit('two E2 files changed, three entries')
        record = gate_call(clone, deviations=['D10', 'D11'])
        check(record['e2_freeze']['covered_by'] == {PLANS_FILE: ['D10'], PREDICT_FILE: ['D11']} and
              [item['id'] for item in record['deviations']] == ['D10', 'D11'],
              'D: freeze: two changed files and two entries, each covering one of them, are accepted')
        expect_failure(lambda: gate_call(clone, deviations=['D10']), f"not covered: ['{PREDICT_FILE}']",
                       'D: freeze: two changed files and one entry covering one of them')
        check(gate_call(clone, deviations=['D12'])['e2_freeze']['covered_by'] == {PLANS_FILE: ['D12'],
                                                                               PREDICT_FILE: ['D12']},
              'D: freeze: one entry listing both new SHA-256 values covers both files')
    with clone.state():
        added = f'{CODE_FOLDER}/e2_shared_helpers.py'
        added_sha = clone.write(added, '"""A new E2 module."""\n')
        clone.write(OTHER_SCRIPT, clone.text(OTHER_SCRIPT)+'# changed\n')
        clone.commit('a new E2 file and a change of another experiment', add=[added])
        expect_failure(lambda: gate_call(clone), f"not covered: ['{added}']",
                       'D: freeze: a tracked E2 file added after the preflight is a difference')
        clone.write(plans.DEVIATIONS_FILE, deviations+'\n'+synthetic_entry(10, 'E2 helper module added',
                                                                          '2026-12-11T09:00:00Z',
                                                                          f'{added}: new SHA-256 {added_sha}'))
        clone.commit('its entry')
        record = gate_call(clone, deviations=['D10'])
        check(record['e2_freeze']['differing'] == {added: added_sha} and OTHER_SCRIPT not in record['e2_files_sha256'],
              'D: freeze: the added E2 file is covered by its entry; the changed script of another experiment is no E2 '
              'difference')
    with clone.state():
        clone.write(OTHER_SCRIPT, clone.text(OTHER_SCRIPT)+'# changed\n')
        clone.write(plans.DEVIATIONS_FILE, deviations+'\n'+synthetic_entry(10, 'E2 nothing changed', '2026-12-11T09:00:00Z'))
        clone.commit('another experiment changed')
        check(gate_call(clone)['code_differs_from_earlier_records'] is False,
              'D: freeze: a change of a non-E2 script needs no entry')
        expect_failure(lambda: gate_call(clone, deviations=['D10']),
                       '--deviation applies only when an E2 file differs from an earlier passed E2 record',
                       'D: freeze: --deviation when no E2 file differs')


def part_d_references(clone):
    """e2_freeze_state (contract item 4) against every kind of earlier passed E2 record: an entry must follow every
    record that binds another SHA-256 of the files it covers."""
    _, deviations = synthetic_deviations()
    old = clone.t0_code[PLANS_FILE]
    index = f'{plans.RESULTS}/E2d/plans/E2d_plan_index.json'
    metadata = (f'{plans.RESULTS}/E2d/E2d_run/run_metadata.json',
                f'{plans.RESULTS}/E2d/E2d_technical_retry_1/run/run_metadata.json')
    t1, t2, t3 = '2026-12-12T10:00:00.000000+00:00', '2026-12-13T10:00:00+00:00', '2026-12-14T10:00:00+00:00'
    with clone.state():
        first = clone.write(PLANS_FILE, synthetic_code(PLANS_FILE)+'# first correction\n')
        text = deviations+'\n'+synthetic_entry(10, 'E2 plans: first correction', '2026-12-11T09:00:00Z',
                                               f'{PLANS_FILE}: old SHA-256 {old}, new SHA-256 {first}')
        clone.write(plans.DEVIATIONS_FILE, text)
        clone.commit('first correction and its entry')
        write_json(clone.root/index, {'schema': plans.SCHEMA_INDEX, 'created_utc': t1,
                                      'study_gate': {'passed': True, 'e2_files_sha256': clone.e2_map()}})
        state = plans.e2_freeze_state(clone.root, clone.e2_map(), ['D10'])
        check(state['passed'] and [(item['kind'], item['file'], item['utc'], item['e2_files_differing'])
                                   for item in state['records']] ==
              [('preparation_preflight', E2D_PREFLIGHT, T0, [PLANS_FILE]), ('plan_index', index, t1, [])] and
              state['covered_by'] == {PLANS_FILE: ['D10']} and [item['id'] for item in state['deviations']] == ['D10']
              and state['problems'] == [],
              'D: freeze: a plan index written through the study gate is an earlier record; D10 still covers the change '
              'since the preparation preflight')
        second = clone.write(PLANS_FILE, synthetic_code(PLANS_FILE)+'# second correction\n')
        listed = f'{PLANS_FILE}: old SHA-256 {first}, new SHA-256 {second}'
        text += ('\n'+synthetic_entry(11, 'E2 plans: second correction (dated before the plan index)',
                                      '2026-12-12T09:00:00Z', listed)
                 + '\n'+synthetic_entry(12, 'E2 plans: second correction', '2026-12-12T11:00:00Z', listed))
        clone.write(plans.DEVIATIONS_FILE, text)
        clone.commit('second correction and its entries')
        current = clone.e2_map()
        state = plans.e2_freeze_state(clone.root, current, ['D11'])
        check(not state['passed'] and any('D11 is dated 2026-12-12T09:00:00Z, not after 2026-12-12T10:00:00+00:00' in
                                          problem for problem in state['problems']),
              'D: freeze: an entry dated after the preflight but before a plan index that binds another SHA-256 of the '
              'same file is refused')
        state = plans.e2_freeze_state(clone.root, current, ['D12'])
        check(state['passed'] and state['covered_by'] == {PLANS_FILE: ['D12']} and
              [item['e2_files_differing'] for item in state['records']] == [[PLANS_FILE], [PLANS_FILE]],
              'D: freeze: an entry dated after every record that binds another SHA-256 of the file is accepted')
        write_json(clone.root/plans.PREDICTIONS, {'created_utc': t2, 'code': {'e2_files_sha256': current}})
        for relative in metadata:
            write_json(clone.root/relative, {'recorded_before_first_worker_utc': t3, 'e2_files_sha256': current})
        state = plans.e2_freeze_state(clone.root, current, ['D12'])
        check(state['passed'] and [(item['kind'], item['file'], item['utc']) for item in state['records']][2:] ==
              [('predictions', plans.PREDICTIONS, t2), ('run_metadata', metadata[0], t3),
               ('run_metadata', metadata[1], t3)] and
              all(item['e2_files_differing'] == [] for item in state['records'][2:]),
              'D: freeze: predictions.json and the run metadata of the launcher (first attempt and technical retry) are '
              'earlier records')
        for relative, value, fragment in (
                (index, {'created_utc': t1, 'study_gate': {'passed': True}}, 'without study_gate.e2_files_sha256'),
                (plans.PREDICTIONS, {'created_utc': t2, 'code': {}}, 'without code.e2_files_sha256'),
                (metadata[1], {'recorded_before_first_worker_utc': t3}, 'without e2_files_sha256')):
            saved = (clone.root/relative).read_bytes()
            write_json(clone.root/relative, value)
            expect_failure(lambda: plans.e2_freeze_state(clone.root, current, ['D12']), fragment,
                           f'D: freeze: {relative[len(plans.RESULTS)+1:]} without its SHA-256 map is refused')
            (clone.root/relative).write_bytes(saved)
        clone.preflight_record(f'{plans.RESULTS}/E2d/prepare_preflight_attempt2.json', None, clone.t0_code)
        state = plans.e2_freeze_state(clone.root, current, ['D12'])
        check(not state['passed'] and any('has no readable time' in problem for problem in state['problems']),
              'D: freeze: no entry can be shown to follow an earlier record without a readable time')


def part_d_index(base, clone):
    """check_study_index(plan_set, verified, clone): the plan index under the given clone root."""
    relative = f'{plans.RESULTS}/E2d/plans/E2d_plan_index.json'
    readings = {'sha256': plans.readings_sha256()}
    with clone.state():
        digest = write_json(clone.root/relative, {'schema': plans.SCHEMA_INDEX,
                                                  'study_gate': {'passed': True, 'preparation_readings': readings}})
        verified = {'summary': {'index_sha256': digest}}
        plans.check_study_index('E2d', verified, clone=clone.root)
        check(True, 'D: check_study_index reads the plan index under the given clone root (written through the study '
                    'gate with the current readings)')
        empty = base/'clone_without_index'
        empty.mkdir()
        expect_failure(lambda: plans.check_study_index('E2d', verified, clone=empty), 'The plan index of E2d is missing.',
                       'D: check_study_index on another clone root that has no index')
        expect_failure(lambda: plans.check_study_index('E2d', {'summary': {'index_sha256': '0'*64}}, clone=clone.root),
                       'was not written through the study gate', 'D: check_study_index: not the verified index')
        for value, message in (({'schema': plans.SCHEMA_INDEX}, 'an index without study_gate'),
                               ({'schema': plans.SCHEMA_INDEX, 'study_gate': {
                                   'passed': True, 'preparation_readings': {'sha256': '1'*64}}},
                                'an index whose study_gate has another E2-PR SHA-256'),
                               ({'schema': plans.SCHEMA_INDEX, 'study_gate': {
                                   'passed': False, 'preparation_readings': readings}},
                                'an index whose study gate did not pass')):
            digest = write_json(clone.root/relative, value)
            expect_failure(lambda: plans.check_study_index('E2d', {'summary': {'index_sha256': digest}},
                                                           clone=clone.root),
                           'was not written through the study gate', f'D: check_study_index: {message}')


def part_d_world(world):
    """E2P-08 producer: build_plan_set(write=True) in study mode refuses once predictions.json exists."""
    target = world.mirror/plans.PREDICTIONS
    check(world.outputs_absent('E2b') and not target.exists(),
          'D: precondition: no E2b output and no predictions.json in the synthetic world')
    with world.patched(target):
        write_json(target, {'schema': 'radaccord-revision-e2p-predictions-1', 'note': 'synthetic'})
        expect_failure(lambda: plans.build_plan_set('E2b', world.roots, expected=world.expected, write=True,
                                                    study={'passed': True, 'note': 'synthetic study-gate record'}),
                       f'{plans.PREDICTIONS} exists', 'D: E2P-08: writing a plan set in study mode after E2-P')
        check(world.outputs_absent('E2b'), 'D: E2P-08: nothing written')
    target.parent.rmdir()


def part_d(scratch, world):
    base = scratch/'study_mode'
    base.mkdir()
    part_d_texts()
    part_d_processes()
    part_d_d6(base/'d6')
    clone = part_d_clone(base)
    part_d_gate(clone)
    part_d_freeze(clone)
    part_d_references(clone)
    part_d_index(base, clone)
    part_d_world(world)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scratch', required=True, type=Path)
    parser.add_argument('--roots', type=Path, help='optional: the private roots manifest (read only, Part A)')
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    # Private test output only under REVPRIV/selftest/ (REVPRIV holds the repository folder).
    revpriv = Path(json.loads(args.roots.read_text(encoding='utf-8'))['roots']['REVPRIV']) if args.roots \
        else REPOSITORY.parent
    allowed = (revpriv/'selftest').resolve()
    if not plans.inside(scratch, allowed) or scratch == allowed or plans.inside(scratch, REPOSITORY) or \
            (scratch.exists() and any(scratch.iterdir())):
        raise SystemExit('Use a new or empty scratch folder inside REVPRIV/selftest/, outside the repository.')
    scratch.mkdir(parents=True, exist_ok=True)
    before = {name: sorted(str(path.relative_to(REPOSITORY)) for path in (REPOSITORY/plans.RESULTS/name).rglob('*'))
              if (REPOSITORY/plans.RESULTS/name).exists() else None for name in E2_FOLDERS}
    real = part_a(scratch, args.roots)
    part_b_categories()
    part_b_positive(scratch, real)
    world = part_b_refusals(scratch, real)
    part_b_empty_set(scratch, real)
    part_c_command_line(scratch, world)
    part_d(scratch, world)
    after ={name: sorted(str(path.relative_to(REPOSITORY)) for path in (REPOSITORY/plans.RESULTS/name).rglob('*'))
             if (REPOSITORY/plans.RESULTS/name).exists() else None for name in E2_FOLDERS}
    check(before == after and not list(REPOSITORY.rglob('e2_plans*.pyc')) and not list(REPOSITORY.rglob('selftest_e2_plans*.pyc')),
          'nothing was written to the repository (no E2 result folder, no bytecode)')
    summary = {'schema': 'radaccord-revision-selftest-e2-plans-1', 'passed_checks': len(PASSED),
               'python': platform.python_version(), 'generator_sha256': plans.sha256_file(HERE/'e2_plans.py'),
               'selftest_sha256': plans.sha256_file(Path(__file__).resolve()), 'checks': PASSED}
    (scratch/'selftest_summary.json').write_text(json.dumps(summary, indent=1)+'\n', encoding='utf-8')
    print(json.dumps({'selftest': 'passed', 'checks': len(PASSED)}), flush=True)


if __name__ == '__main__':
    main()
