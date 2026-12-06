"""Self-test of predict_states.py (E2-P). Every part except H uses synthetic inputs only; no study image and no private
study record is opened by any other part.

  A. in process: the arithmetic tie-plane rule against a brute-force count in exact rationals (1.25 -> 1.5 mm and
     1.0 -> 2.0 mm ties, the float32 header spacing 1.37 without a tie plane in any realistic grid, 1.0 -> 1.5 mm,
     0.78125 -> 1.5 mm, 2.5 -> 2.0 mm, 0.625 -> 1.5 mm, identity); the state rules (U > I > S, the PyRadiomics blanket
     rule, adapter refusals); the memory model (phases; the estimate from the header and the declarations with the
     per-engine baseline and retained-source terms; the attempt rule at the cap; the Appendix B.4 Lung shapes);
     NIfTI-1 and NIfTI-2 headers (both byte orders, gzip, scaling, the bits SimpleITK reads); the header-only grid
     bound of the six frozen workflows; the memory class (16,000,000 voxels, full-volume and context-series plans
     without header dimensions, the 4,096 MiB guard) and the start order; the memo of numerics._gradient_limits on
     stub helpers (identity matching, copies, restoration after an exception, nesting, verification); the gate codes
     of the systemic stop; --absent-set, --order-exception and --deviation; the work plan; every launch gate on stubs
     (cut-off, host processes, protocol files on HEAD blobs, D6, E2 code freeze, absent sets, self-test summary); the
     technical-retry selection on synthetic attempt folders; the scheduler with stand-in workers (start order, pool
     and serial admission, host-process sampling, systemic stop, code change, every final state, an interrupted
     attempt, a retry of the unfinished items only with union assembly, an assembly failure and --reassemble, the
     skeleton check); the readings, amendment and clarification texts; the interpreter gate and path-free public
     text; and the interfaces of e2_plans.py the launcher relies on (cross-component contract);
  B. worker level, in ENV_PYR and ENV_MIRP_B (one subprocess per engine): synthetic sources with known tie cases, a
     label-2 ROI, an integer-typed source and distinct image/mask grids; predicted checkpoint and pair states against
     the RadAccord audit run on the same source (states, ambiguous ROI counts, source frame hashes and declarations
     must agree); the retained source and declaration must equal those of bounds.py; the tie-plane rule must equal
     the tie planes analyse() marks; every grid carries a verified memo record;
  C. launcher end to end: a synthetic plan-set world in the file formats of e2_plans.py and execute_attempt with real
     workers in both environments (2 at a time); every final state of Section 1.5 is provoked (completed; failed:
     analyse_raised, input_hash_differs, memory_cap, memo_verification_failed; timeout; started_without_record;
     not_attempted by the memory estimate; not_constructible), with carried not-planned slots and absent plan sets;
     predictions.json is checked (path-free, label, SHA-256 values, slots, attempt, memory class, concurrency, memo
     records, header data types, summaries) and read by run_e2.py and the E2 analysis; then the revision harness
     itself runs in worker mode on the same plans, and its RadAccord report must agree with every prediction;
  D. interruption and technical retry with real workers: the launcher process is killed while a worker runs; its
     worker ends with it and nothing final is written; refused retries; the technical retry closes the first attempt
     out and runs every unfinished item; a systemic gate failure stops a second world, whose retry runs only the
     unstarted item and carries the others; write-once; the lock;
  E. memory model: fresh workers on 3-4 megavoxel sources (PyRadiomics identity and cubic, MIRP CT linear and MR
     cubic): the watchdog peak working set is at most the estimate, the header-only estimate at least the estimate,
     and the measured increment is within the model;
  F. e2_plans interface: the synthetic world of selftest_e2_plans.py, every plan set generated and verified by
     e2_plans.py, read with collect_plan_sets and enumerated: planned and carried slots equal the generator's counts,
     every NIfTI header is read, the time limits and memory classes follow the plans, the Section 3 flags reach the
     matching items, a study work plan is built and the dry-run census is consistent (no worker: the files hold
     headers only);
  G. command line and hygiene: refusal without -B (on a copy outside the repository); the printed texts are refused
     while the memory constants are placeholders; refusal of a launch whose roots manifest is not bound in the
     revision freeze (its refusal record goes to a synthetic REVPRIV only); a study work plan refused by a worker on
     synthetic roots; no __pycache__ in the repository; nothing written to results/revision_2026_12/E2P;
  M. memo equivalence, in ENV_PYR and ENV_MIRP_B (one subprocess per engine): every distinct grid of the Part E
     sources (PyRadiomics and MIRP; identity, linear and cubic; MR and CT, the MIRP CT grids with nearest-even
     quantisation) is analysed by bounds.analyse() without and with the memo (predict_states.analyse_with_memo): A,
     F, meta and p must be identical, the memo verified and numerics._gradient_limits restored, also after an
     exception injected inside analyse(); a mutation between the memoized call and the verification must fail it;
     an integer-typed source raises in both; the header-only features must bound every declared grid; the times
     with and without the memo of the 3.584-megavoxel identity grid are recorded (at least 5 times faster expected);
  H. worker check on the 144 frozen slots (needs --roots; after the E2-P readings are committed in CLARIFICATIONS.md
     and before the first E2 preparation; one subprocess per engine): on the 72 frozen prospective-coverage slots of
     each engine the E2-P worker steps must reproduce the retained-frame SHA-256 and every declaration digest of the
     frozen ledger and the source-only ambiguous ROI and intensity counts of the u03 recomputation on the resampled
     slots, and every grid analysed without the memo must give identical A, F and meta; the predicted states are
     recorded, not a pass criterion;
  K. calibration of the memory constants (quiet host; not a part the launch gate requires): 10, 30 and 60 megavoxel
     int16 and float32 synthetic sources loaded per engine in fresh workers; the working set after the imports and
     with the retained source gives the per-engine baseline (rounded up to 64 MiB) and retained-source terms (rounded
     up to 0.5 B per voxel; 8 and 64 bits by a linear fit in the item size), written to
     K/proposed_memory_constants.json, to be set in predict_states.py with MEMORY_CONSTANTS_CALIBRATED = True.
Everything is written under --scratch, a new or empty folder directly inside REVPRIV/selftest/, outside the
repository. Its summary.json is the record the E2-P launch gate reads (parts A to H and M, no failure, no note,
current code).

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e2p.py --scratch <REVPRIV/selftest/e2p_...>
        --roots <REVPRIV/roots.json> [--parts ABCDEFGHM]
    python -I -B -X utf8 scripts/revision_2026_12/selftest_e2p.py --scratch <REVPRIV/selftest/e2p_...>
        --env-mirp-b <ENV_MIRP_B interpreter> [--env-pyr <ENV_PYR interpreter>] [--parts AFGM]
    python -I -B -X utf8 scripts/revision_2026_12/selftest_e2p.py --scratch <REVPRIV/selftest/e2p_...>
        --roots <REVPRIV/roots.json> --parts K
With --roots the manifest is read for REVPRIV, PRIV (Part H) and the ENV_PYR and ENV_MIRP_B interpreters only.
Without it REVPRIV is the folder that holds the repository, ENV_PYR the running interpreter, and Part H is refused.
Run it with ENV_PYR and PYTHONDONTWRITEBYTECODE=1.
"""
import sys

if not (sys.flags.isolated and sys.dont_write_bytecode):
    # Checked before predict_states is imported, so no bytecode is ever written next to it.
    raise SystemExit('Run with python -I -B -X utf8.')

import argparse  # noqa: E402
import ast  # noqa: E402
import contextlib  # noqa: E402
from copy import deepcopy  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from fractions import Fraction  # noqa: E402
import gc  # noqa: E402
import gzip  # noqa: E402
import hashlib  # noqa: E402
import inspect  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import struct  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
import types  # noqa: E402

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parents[1]
sys.path.insert(0, str(HERE))
import predict_states as ps  # noqa: E402

PASSED, FAILED, NOTES = [], [], []
PART_H, PART_M, PART_K = {}, {}, {}
F137 = 1.3700000047683716      # float32 of 1.37 as stored in the Heart headers (selected_source_eligibility.json)
F08457 = 0.8457030057907104    # float32 in-plane spacing of lung_029 (same record)
COVERAGE_PLAN = REPOSITORY/'protocol'/'prospective_operational'/'coverage_plan.json'
DEVELOPMENT = 'development-exposed (synthetic status label of the self-test)'
RUN_ORDER = 'ABCDEFGMHK'
CHILD_SECONDS = {'B': 1800, 'M': 5400, 'H': 7200, 'K': 3600}
# Synthetic path-like strings for the path checks, assembled at run time so that this file holds no path literal.
FAKE_DRIVE = 'X' + ':'
FAKE_WINDOWS_PATH = FAKE_DRIVE + '\\' + 'synthetic-private' + '\\' + 'file'
FAKE_POSIX_PATH = '/' + 'home' + '/' + 'someone' + '/' + 'x'
FAKE_SHARE_PATH = '\\' + '\\' + 'server' + '\\' + 'share'
FAKE_DRIVE_PATH = FAKE_DRIVE + '/' + 'data'
FAKE_FOLDER = FAKE_DRIVE + '\\' + 'synthetic' + '\\'


class InjectedFailure(Exception):
    """An exception the self-test raises on purpose."""


def check(condition, message):
    if not condition:
        raise SystemExit(f'SELFTEST FAILED: {message}')
    PASSED.append(message)
    print(f'ok  {message}', flush=True)


def soft_check(condition, message):
    """A check whose failure is recorded and counted (the summary then records a failure) without stopping the part:
    the interfaces of other components and measured expectations."""
    if condition:
        PASSED.append(message)
        print(f'ok  {message}', flush=True)
        return True
    FAILED.append(message)
    print(f'FAIL {message}', flush=True)
    return False


def expect_error(function, error_type, fragment, message):
    try:
        function()
    except error_type as error:
        if fragment not in str(error):
            raise SystemExit(f'SELFTEST FAILED: {message}: unexpected refusal: {error}') from None
        check(True, f'{message}: refused')
        return None
    raise SystemExit(f'SELFTEST FAILED: {message}: accepted')


def raises(function, error_type, fragment=''):
    """True if function raises error_type with fragment in its text."""
    try:
        function()
    except error_type as error:
        return fragment in str(error)
    return False


def sha(path):
    return ps.sha256_file(path)


def child_env():
    environment = ps.child_environment()
    environment['GIT_OPTIONAL_LOCKS'] = '0'
    return environment


def quiet(_):
    return None


def workflows():
    return {flow['id']: flow for flow in json.loads(COVERAGE_PLAN.read_text(encoding='utf-8'))['workflows']}


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ps.plain(value), indent=1, sort_keys=True)+'\n', encoding='utf-8')
    return path


def repository_files(predicate):
    """Repository files whose name satisfies predicate (folders named .git or revisiones are not entered)."""
    found = []
    for folder, names, files in os.walk(REPOSITORY):
        names[:] = [name for name in names if name not in ('.git', 'revisiones')]
        found += [Path(folder)/name for name in names+files if predicate(name)]
    return found


# ---------------------------------------------------------------------------------------------
# Synthetic sources
# ---------------------------------------------------------------------------------------------

def synthetic_arrays(spec):
    """Deterministic smooth field with noise and one or two ellipsoid labels (XYZ arrays)."""
    import numpy as np
    shape = tuple(int(value) for value in spec['shape'])
    generator = np.random.default_rng(spec.get('seed', 1))
    x, y, z = np.meshgrid(*(np.arange(n, dtype=np.float32) for n in shape), indexing='ij')
    centre = (np.asarray(shape)-1)/2
    radius = spec.get('roi', .3)
    q = ((x-centre[0])/(shape[0]*radius))**2+((y-centre[1])/(shape[1]*radius*.9))**2+((z-centre[2])/(shape[2]*radius))**2
    mask = (q < 1).astype(np.uint8)
    del q
    if spec.get('labels', 1) == 2:
        second = ((x-centre[0]-shape[0]*.18)/(shape[0]*.12))**2+((y-centre[1])/(shape[1]*.12))**2 + \
            ((z-centre[2])/(shape[2]*.15))**2
        mask[second < 1] = 2
        del second
    data = (spec.get('base', 300.)+120*np.sin(.37*x+.21*y)*np.cos(.29*z)+4*(x-2*y+.5*z)).astype(np.float32)
    del x, y, z
    data += generator.normal(0., 5., shape).astype(np.float32)
    if spec.get('integral') or spec.get('dtype') == 'int16':
        data = np.round(data)
    return data.astype(spec.get('dtype', 'float32')), mask


def sitk_pair(spec):
    import numpy as np
    import SimpleITK as sitk
    data, mask = synthetic_arrays(spec)
    image = sitk.GetImageFromArray(np.ascontiguousarray(data.transpose(2, 1, 0)))
    image.SetSpacing(tuple(float(value) for value in spec['spacing']))
    image.SetOrigin(tuple(float(value) for value in spec.get('origin', (-20., 15., 7.))))
    labels = sitk.GetImageFromArray(np.ascontiguousarray(mask.transpose(2, 1, 0)))
    labels.CopyInformation(image)
    if spec.get('mask_origin_shift'):
        origin = list(image.GetOrigin())
        origin[0] += spec['mask_origin_shift']
        labels.SetOrigin(tuple(origin))
    return image, labels


def nifti1_bytes(dims, datatype, bitpix, pixdim=(0.75, 0.875, 2.5), slope=0., inter=0., order='<', magic=b'n+1\x00',
                 rank=None):
    """A NIfTI-1 header (348 bytes) and its 4-byte extension flag; voxel data start at byte 352."""
    header = bytearray(348)
    rank = len(dims) if rank is None else rank
    values = list(dims)+[1]*(7-len(dims))
    struct.pack_into(order+'i', header, 0, 348)
    struct.pack_into(order+'8h', header, 40, rank, *values)
    struct.pack_into(order+'2h', header, 70, datatype, bitpix)
    struct.pack_into(order+'8f', header, 76, 1., *pixdim, *([0.]*(7-len(pixdim))))
    struct.pack_into(order+'f', header, 108, 352.)
    struct.pack_into(order+'2f', header, 112, slope, inter)
    header[123] = 2
    header[344:348] = magic
    return bytes(header)+b'\x00'*4


def nifti2_bytes(dims, datatype, bitpix, pixdim=(0.75, 0.875, 2.5), slope=0., inter=0., order='<', magic=b'n+2\x00'):
    """A NIfTI-2 header (540 bytes) and its 4-byte extension flag; voxel data start at byte 544."""
    header = bytearray(540)
    struct.pack_into(order+'i', header, 0, 540)
    header[4:12] = magic+b'\r\n\x1a\n'
    struct.pack_into(order+'2h', header, 12, datatype, bitpix)
    struct.pack_into(order+'8q', header, 16, len(dims), *dims, *([1]*(7-len(dims))))
    struct.pack_into(order+'8d', header, 104, 1., *pixdim, *([0.]*(7-len(pixdim))))
    struct.pack_into(order+'q', header, 168, 544)
    struct.pack_into(order+'2d', header, 176, slope, inter)
    return bytes(header)+b'\x00'*4


def same(a, b):
    """Deep equality of analyse() outputs: dictionaries key by key, sequences item by item, arrays with equal dtype,
    shape and values (NaN equal to NaN for floating-point arrays only), floats equal or both NaN."""
    import numpy as np
    if isinstance(a, dict) or isinstance(b, dict):
        return isinstance(a, dict) and isinstance(b, dict) and set(a) == set(b) and all(same(a[key], b[key]) for key in a)
    if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
        return type(a) is type(b) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        if not (isinstance(a, np.ndarray) and isinstance(b, np.ndarray)) or a.dtype != b.dtype or a.shape != b.shape:
            return False
        return bool(np.array_equal(a, b, equal_nan=a.dtype.kind in 'fc'))
    if isinstance(a, (float, np.floating)) and isinstance(b, (float, np.floating)):
        return type(a) is type(b) and (a == b or (a != a and b != b))
    return type(a) is type(b) and bool(a == b)


# ---------------------------------------------------------------------------------------------
# Part A: pure functions and the launcher logic (in process)
# ---------------------------------------------------------------------------------------------

def brute_tie_planes(source, target, start, stop):
    """Planes m in [start, stop] whose centre q = b(m + 1/2) - 1/2 lies on a source-voxel face (q - 1/2 integral)."""
    ratio = Fraction(target)/Fraction(source)
    return sum((ratio*(2*m+1)/2-Fraction(1, 2)-Fraction(1, 2)).denominator == 1 for m in range(start, stop+1))


def a_ties_and_states():
    pairs = [(1.25, 1.5), (1.25, 2.0), (1.0, 2.0), (1.0, 1.5), (F137, 1.5), (F137, 2.0), (0.78125, 1.5),
             (0.78125, 2.0), (2.5, 1.5), (2.5, 2.0), (0.625, 1.5), (0.625, 2.0), (F08457, 1.5), (F08457, 2.0),
             (1.2450979948043823, 2.0), (1.0, 1.0), (0.6035159826278687, 1.5)]
    ranges = [(0, 60), (3, 41), (17, 17), (0, 250), (12, 11)]
    agree = all(ps.tie_planes_in_range(*(lambda r: (r.numerator, r.denominator))(Fraction(t)/Fraction(s)), lo, hi) ==
                (brute_tie_planes(s, t, lo, hi) if hi >= lo else 0) for s, t in pairs for lo, hi in ranges)
    check(agree, 'A: tie_planes_in_range equals the brute-force count of face-centred planes for 17 spacing pairs and '
                 '5 grid ranges (exact rationals)')
    for s, t in pairs:
        for start, size in ((0, 40), (7, 33)):
            scale = t/s
            offset = .5*(t-s)/s+start*t/s
            record = ps.tie_rule_axis(s, t, scale, offset, size)
            if not (record['grid_corner_aligned'] and record['grid_planes'] == [start, start+size-1] and
                    record['tie_planes_rule'] == brute_tie_planes(s, t, start, start+size-1) and
                    record['ratio_equals_declared_scale']):
                check(False, f'A: tie_rule_axis on the corner-aligned grid {s} -> {t} from plane {start}')
    check(True, 'A: tie_rule_axis recovers the plane range of a corner-aligned PyRadiomics grid and counts its tie planes')
    cases = {(1.25, 1.5): ('6/5', 5), (1.25, 2.0): ('8/5', 5), (1.0, 2.0): ('2/1', 1), (2.5, 2.0): ('4/5', 5),
             (0.625, 1.5): ('12/5', 5), (0.78125, 1.5): ('48/25', 25), (0.78125, 2.0): ('64/25', 25)}
    for (s, t), (ratio, period) in cases.items():
        record = ps.tie_rule_axis(s, t, t/s, .5*(t-s)/s, 60)
        check(record['ratio'] == ratio and record['ratio_numerator_even'] and record['tie_plane_period'] == period,
              f'A: {s} -> {t} mm: b = {ratio}, P even, a tie on every {period}-th plane ({record["tie_planes_rule"]} '
              'in a 60-plane grid)')
    record = ps.tie_rule_axis(1.0, 2.0, 2.0, .5, 60)
    check(record['tie_planes_rule'] == 60, 'A: 1.0 -> 2.0 mm puts every output plane on a source-voxel face')
    for t in (1.5, 2.0):
        record = ps.tie_rule_axis(F137, t, t/F137, .5*(t-F137)/F137, 10**6)
        check(record['ratio_numerator_even'] and record['tie_plane_period'] > 10**6 and record['tie_planes_rule'] == 0,
              f'A: float32 1.37 -> {t} mm taken literally: P even but period {record["tie_plane_period"]}, so no tie '
              'plane in any grid of up to 10^6 planes')
    for s, t in ((1.0, 1.5), (2.5, 1.5), (1.0, 1.0)):
        record = ps.tie_rule_axis(s, t, t/s, .5*(t-s)/s, 60)
        check(not record['ratio_numerator_even'] and record['tie_planes_rule'] == 0,
              f'A: {s} -> {t} mm: b = {record["ratio"]}, P odd, no tie plane')
    check([ps.tie_category(*value) for value in ((True, True), (False, False), (True, False), (False, True))] ==
          ['ties_with_roi_ambiguity', 'no_ties_no_roi_ambiguity', 'ties_without_roi_ambiguity',
           'roi_ambiguity_without_ties'], 'A: tie-rule agreement categories')
    zero, roi, intensity = ({'ambiguous_roi_voxels': a, 'ambiguous_intensity_voxels': b} for a, b in ((0, 0), (5, 0), (0, 3)))
    keys = {'loaded_input': 0, 'shape_dispatch': 0, 'feature_input:original': 1}

    def states(grids):
        return [value['predicted_state'] for value in ps.checkpoint_predictions('pyradiomics', grids, keys)]
    check(states([roi, zero]) == ['indeterminate', 'indeterminate', 'unavailable'] and
          ps.checkpoint_predictions('pyradiomics', [roi, zero], keys)[2]['basis'] == ps.BASIS_BLANKET,
          'A: PyRadiomics: loaded_input ambiguous ROI makes feature_input:original unavailable (blanket rule)')
    check(states([intensity, zero]) == ['indeterminate', 'indeterminate', 'satisfied'],
          'A: PyRadiomics: intensity ambiguity alone does not trigger the blanket rule')
    check(states([zero, intensity]) == ['satisfied', 'satisfied', 'indeterminate'] and states([zero, zero]) ==
          ['satisfied']*3, 'A: PyRadiomics: each checkpoint judged on its own grid')
    mirp = ps.checkpoint_predictions('mirp', [intensity], {'original_feature_input': 0, 'original_image_export': 0})
    check([value['predicted_state'] for value in mirp] == ['indeterminate', 'indeterminate'] and
          [value['checkpoint'] for value in mirp] == ['original_feature_input', 'original_image_export_after_extraction'],
          'A: MIRP: one declaration predicts both checkpoints')
    check(ps.pair_state(['indeterminate', 'satisfied', 'unavailable']) == 'unavailable' and
          ps.pair_state(['satisfied', 'indeterminate']) == 'indeterminate' and ps.pair_state(['satisfied']*3) ==
          'satisfied' and ps.pair_state([]) == 'unavailable', 'A: pair state U > I > S; no checkpoint gives U')
    refused = ps.refused_checkpoints('pyradiomics', ps.DECLARATION_REFUSED)
    check(len(refused) == 3 and all(value['predicted_state'] == 'unavailable' and value['basis'] == ps.BASIS_REFUSED
                                    for value in refused), 'A: a refused declaration predicts every checkpoint unavailable')
    # Interpreter gate, public text, record values, self-test settings gate.

    class Flags:
        isolated, dont_write_bytecode, utf8_mode = 1, 1, 1

    class NoBytecodeFlag(Flags):
        dont_write_bytecode = 0
    check(ps.interpreter_gate(Flags, {'PYTHONDONTWRITEBYTECODE': '1'}) == [] and
          ps.interpreter_gate(Flags, {}) == ['PYTHONDONTWRITEBYTECODE=1'] and
          ps.interpreter_gate(Flags, {'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': 'x'}) == ['no other PYTHON* variable']
          and ps.interpreter_gate(NoBytecodeFlag, {'PYTHONDONTWRITEBYTECODE': '1'}) == ['-B'],
          'A: interpreter gate (-I -B -X utf8, PYTHONDONTWRITEBYTECODE=1, no other PYTHON* variable)')
    for text in (FAKE_WINDOWS_PATH, FAKE_POSIX_PATH, FAKE_SHARE_PATH, FAKE_DRIVE_PATH):
        expect_error(lambda text=text: ps.public_text({'note': text}), ps.E2PError, 'path', f'A: public text with {text!r}')
    check(ps.public_text({'file': 'results/revision_2026_12/E2P/predictions.json'}).startswith('{'),
          'A: repository-relative names are allowed in public text')
    check(ps.plain({'a': float('nan'), 'b': (1, 2.5), 'c': True}) == {'a': None, 'b': [1, 2.5], 'c': True},
          'A: record values: non-finite floats become null')
    item = {'selftest': {'sleep_seconds': 1}}
    outside = str(Path(Path.cwd().anchor)/'elsewhere'/'work_plan.json')
    expect_error(lambda: ps.selftest_hooks({'mode': 'selftest'}, item, outside), ps.GateFailure,
                 'work_plan_mode_not_allowed', 'A: a self-test work plan outside a selftest folder')
    expect_error(lambda: ps.selftest_hooks({'mode': 'selftest'}, item, str(REPOSITORY/'selftest'/'work_plan.json')),
                 ps.GateFailure, 'work_plan_mode_not_allowed', 'A: a self-test work plan inside the repository')
    expect_error(lambda: ps.selftest_hooks({'mode': 'other'}, item, str(REPOSITORY.parent/'selftest'/'work_plan.json')),
                 ps.GateFailure, 'work_plan_mode_not_allowed', 'A: an unknown work-plan mode')
    check(ps.selftest_hooks({'mode': 'study'}, item, str(REPOSITORY.parent/'selftest'/'work_plan.json')) == {},
          'A: a study work plan carries no self-test settings')


def a_features(ns, nc, cubic=False, antialias=False, quantised=False, pad=False, bits=16):
    shape = round(ns**(1/3))
    return {'source_voxels': ns, 'padded_voxels': (shape+24)**3 if pad else ns, 'candidate_voxels': nc,
            'source_itemsize': bits//8, 'source_bits': bits, 'antialias': antialias, 'antialias_itemsize': 4,
            'mask_antialias': antialias, 'quantised': quantised, 'bspline': cubic}


def expected_peak(engine, features):
    """E2P-R06 written out: baseline + retained term x source voxels + 1.15 x modelled bytes + 256 MiB."""
    modelled = ps.analyse_bytes(features)[0]
    per_voxel = ps.retained_bytes_per_voxel(engine, features['source_bits'])
    value = ps.MEMORY_BASELINE_MIB[engine]*2**20+per_voxel*features['source_voxels'] + \
        ps.MEMORY_SAFETY_FACTOR*modelled+ps.MEMORY_ALLOWANCE_MIB*2**20
    return int(math.ceil(value))


def a_memory_model():
    small, large = ps.analyse_bytes(a_features(10**6, 10**6))[0], ps.analyse_bytes(a_features(2*10**6, 2*10**6))[0]
    check(small > 0 and large == 2*small, 'A: memory model is linear in the voxel counts (identity grid)')
    check(all(value >= 0 for value in ps.analyse_bytes(a_features(10**6, 10**5, True, True, True, True))[1].values()),
          'A: memory model phases are nonnegative for every declaration type')
    table = ps.MEMORY_RETAINED_BYTES_PER_VOXEL
    check(set(ps.MEMORY_BASELINE_MIB) == set(table) == set(ps.ENGINE_ENVIRONMENTS) and
          all(set(table[engine]) >= {8, 16, 32, 64} for engine in table) and
          all(ps.retained_bytes_per_voxel(engine, bits) == float(table[engine][bits])
              for engine in table for bits in (8, 16, 32, 64)) and
          all(ps.retained_bytes_per_voxel(engine, 12) == float(table[engine][64]) for engine in table),
          'A: per-engine baseline and retained-source term by bits per voxel (other bits use the 64-bit term)')
    check(isinstance(ps.MEMORY_CONSTANTS_CALIBRATED, bool),
          f'A: memory constants calibrated: {ps.MEMORY_CONSTANTS_CALIBRATED} (placeholders until the calibration part K '
          'has measured them; a study launch refuses while False)')
    cases = [a_features(10**6, 10**6), a_features(2*10**6, 3*10**5, True, True, True, True, 32),
             a_features(5*10**6, 10**6, bits=8), a_features(10**6, 10**6, bits=64), a_features(10**6, 10**6, bits=12)]
    exact = all(ps.memory_estimate(engine, [features])['estimated_peak_bytes'] == expected_peak(engine, features) and
                ps.memory_estimate(engine, [features])['grids'][0]['modelled_bytes'] == int(ps.analyse_bytes(features)[0])
                for engine in ps.ENGINE_ENVIRONMENTS for features in cases)
    check(exact, 'A: estimate = baseline + retained term x source voxels + 1.15 x modelled bytes + 256 MiB, per engine '
                 'and bits per voxel')
    lung_073 = 512*512*493
    estimate = ps.memory_estimate('pyradiomics', [a_features(lung_073, lung_073)])
    check(not estimate['attempted'] and estimate['estimated_peak_mib'] > ps.MEMORY_CAP_MIB,
          f'A: a PyRadiomics identity grid of the lung_073 shape (Appendix B.4, int16) is estimated above the cap '
          f'({estimate["estimated_peak_mib"]:.0f} MiB): not attempted')
    lung_037 = 512*512*126
    for bits in (16, 32):
        estimate = ps.memory_estimate('pyradiomics', [a_features(lung_037, lung_037, bits=bits)])
        check(estimate['attempted'], f'A: the lung_037 shape ({bits}-bit) is estimated below the cap '
                                     f'({estimate["estimated_peak_mib"]:.0f} MiB): attempted')
    features = a_features(10**7, 10**7)
    peak = ps.memory_estimate('mirp', [features])['estimated_peak_bytes']
    check(ps.memory_estimate('mirp', [features], cap_mib=peak/2**20)['attempted'] and
          not ps.memory_estimate('mirp', [features], cap_mib=(peak-1)/2**20)['attempted'],
          'A: attempted if and only if the estimate is at most the cap')
    two = ps.memory_estimate('pyradiomics', [a_features(10**6, 10**6), a_features(10**6, 10**4)])
    check(len(two['grids']) == 2 and
          two['estimated_peak_bytes'] == max(grid['estimated_peak_bytes'] for grid in two['grids']),
          'A: the slot estimate is the largest grid estimate')
    zero = {engine: {8: 0., 16: 0., 32: 0., 64: 0.} for engine in ps.ENGINE_ENVIRONMENTS}
    custom = ps.memory_estimate('mirp', [features], baseline_mib=0, retained=zero)
    check(custom['estimated_peak_bytes'] == int(math.ceil(ps.MEMORY_SAFETY_FACTOR*ps.analyse_bytes(features)[0] +
                                                          ps.MEMORY_ALLOWANCE_MIB*2**20)) and custom['baseline_mib'] == 0,
          'A: the baseline and retained terms can be given explicitly (calibration)')
    record = ps.memory_estimate('pyradiomics', [features])
    check(set(record) == {'rule', 'engine', 'cap_mib', 'baseline_mib', 'retained_bytes_per_voxel', 'constants_calibrated',
                          'grids', 'estimated_peak_bytes', 'estimated_peak_mib', 'attempted'} and
          set(record['grids'][0]) == {'features', 'modelled_bytes', 'largest_phase', 'phases_bytes', 'retained_bytes',
                                      'estimated_peak_bytes'} and record['rule'] == ps.MEMORY_RULE and
          record['constants_calibrated'] == ps.MEMORY_CONSTANTS_CALIBRATED and record['cap_mib'] == ps.MEMORY_CAP_MIB,
          'A: memory record fields')
    empty = ps.memory_estimate('mirp', [])
    check(empty['estimated_peak_bytes'] == (ps.MEMORY_BASELINE_MIB['mirp']+ps.MEMORY_ALLOWANCE_MIB)*2**20,
          'A: a slot without grid is estimated at the baseline and the allowance')
    constants = ps.memory_constants()
    check(constants['baseline_mib'] == ps.MEMORY_BASELINE_MIB and
          set(constants['retained_bytes_per_voxel']['mirp']) == {'8', '16', '32', '64'} and
          constants['constants_calibrated'] == ps.MEMORY_CONSTANTS_CALIBRATED and constants['rule'] == ps.MEMORY_RULE,
          'A: the work plan lists the baseline and retained terms and the calibration flag')
    text = ps.memory_constants_text()
    check('PyRadiomics' in text and 'MIRP' in text and f"{ps.MEMORY_BASELINE_MIB['mirp']} MiB" in text,
          'A: the clarification states the memory constants of both engines')


NIFTI_EXPECTED = {'dimensions': [4, 5, 6], 'voxels': 120, 'spacing': [0.75, 0.875, 2.5], 'datatype': 4, 'bitpix': 16,
                  'scl_slope': 0., 'scl_inter': 0., 'datatype_name': 'int16', 'scaled': False, 'integer_type': True,
                  'bits_as_read': 16}
NIFTI_DTYPES = {2: 'uint8', 4: 'int16', 8: 'int32', 16: 'float32', 64: 'float64'}
SCALING_CASES = (  # name, datatype, bitpix, slope, inter, scaled, bits as read
    ('i16_plain', 4, 16, 1., 0., False, 16), ('i16_zero', 4, 16, 0., 0., False, 16),
    ('i16_scaled', 4, 16, .5, -10., True, 32), ('i16_inter', 4, 16, 1., -1024., True, 32),
    ('u8_scaled', 2, 8, 2., 0., True, 32), ('f64_scaled', 64, 64, 2., 0., True, 64),
    ('f32_scaled', 16, 32, 2., 1., True, 32), ('i32_scaled', 8, 32, 2., 0., True, 32))


def a_headers(folder):
    import numpy as np
    import SimpleITK as sitk
    folder = Path(folder)/'nifti'
    folder.mkdir(parents=True)
    forms = {}
    for order in '<>':
        forms[('nifti1', order)] = ps.parse_nifti_header(nifti1_bytes((4, 5, 6), 4, 16, order=order))
        forms[('nifti2', order)] = ps.parse_nifti_header(nifti2_bytes((4, 5, 6), 4, 16, order=order))
    check(all(record == dict(NIFTI_EXPECTED, format=form) for (form, _), record in forms.items()),
          'A: NIfTI-1 and NIfTI-2 headers in both byte orders: dimensions, voxels, spacing, data type, bitpix, scaling')
    check(ps.parse_nifti_header(nifti1_bytes((4, 5, 6), 4, 16, magic=b'ni1\x00'))['format'] == 'nifti1' and
          ps.parse_nifti_header(nifti2_bytes((4, 5, 6), 4, 16, magic=b'ni2\x00'))['format'] == 'nifti2',
          'A: header-and-image-pair magic (ni1, ni2) accepted')
    scaled = []
    for name, datatype, bitpix, slope, inter, is_scaled, bits in SCALING_CASES:
        record = ps.parse_nifti_header(nifti1_bytes((4, 5, 6), datatype, bitpix, slope=slope, inter=inter))
        scaled.append(record['scaled'] == is_scaled and record['bits_as_read'] == bits and
                      record['integer_type'] == (datatype in ps.NIFTI_INTEGER_TYPES and not is_scaled))
    record = ps.parse_nifti_header(nifti1_bytes((4, 5, 6), 4, 16, slope=float('nan'), inter=0.))
    scaled.append(record['scl_slope'] is None and not record['scaled'] and record['bits_as_read'] == 16)
    check(all(scaled), 'A: header scaling: scl_slope finite, non-zero and not the identity makes SimpleITK read float '
                       '(32 bits, 64 for binary64 data); slope 0, NaN or identity scaling keeps bitpix')
    four = ps.parse_nifti_header(nifti1_bytes((4, 5, 6, 2), 16, 32))
    two = ps.parse_nifti_header(nifti1_bytes((4, 5), 16, 32))
    check(four['dimensions'] == [4, 5, 6] and four['voxels'] == 240 and two['dimensions'] == [4, 5, 1] and
          two['voxels'] == 20 and two['spacing'] == [0.75, 0.875, 1.] and two['datatype_name'] == 'float32',
          'A: a 4-D header counts every voxel; a 2-D header has a third dimension of 1')
    invalid = [b'', nifti1_bytes((4, 5, 6), 4, 16)[:300], b'\x00'*4+nifti1_bytes((4, 5, 6), 4, 16)[4:],
               nifti1_bytes((4, 5, 6), 4, 16, magic=b'xyz\x00'), nifti1_bytes((4, 5, 6), 4, 16, rank=0),
               nifti1_bytes((4, 0, 6), 4, 16), nifti1_bytes((4, 5, 6), 4, 16, rank=8)]
    check(all(raises(lambda data=data: ps.parse_nifti_header(data), ValueError) for data in invalid) and
          raises(lambda: ps.parse_nifti_header(b''), ValueError, 'not_a_nifti_header') and
          raises(lambda: ps.parse_nifti_header(nifti1_bytes((4, 0, 6), 4, 16)), ValueError, 'nifti_dimensions_invalid'),
          'A: truncated, unknown or invalid headers raise ValueError')
    plain_path, packed_path = folder/'plain.nii', folder/'packed.nii.gz'
    data = nifti1_bytes((4, 5, 6), 4, 16)+np.arange(120, dtype='<i2').tobytes()
    plain_path.write_bytes(data)
    packed_path.write_bytes(gzip.compress(data, mtime=0))
    first = ps.nifti_header(plain_path)
    first['dimensions'][0] = 999
    check(ps.nifti_header(plain_path) == dict(NIFTI_EXPECTED, format='nifti1') ==
          ps.nifti_header(packed_path) and first['dimensions'][0] == 999,
          'A: nifti_header reads the header of plain and gzip files (by extension); the cached record is returned as a copy')
    (folder/'text.nii').write_text('not a header', encoding='utf-8')
    check(raises(lambda: ps.nifti_header(folder/'missing.nii'), OSError) and
          raises(lambda: ps.nifti_header(folder/'text.nii'), ValueError),
          'A: a missing file raises OSError, a file without NIfTI header ValueError')
    agree = []
    for name, datatype, bitpix, slope, inter, _, bits in SCALING_CASES:
        path = folder/f'{name}.nii'
        values = (np.arange(120) % 50).astype(np.dtype(NIFTI_DTYPES[datatype]).newbyteorder('<'))
        path.write_bytes(nifti1_bytes((4, 5, 6), datatype, bitpix, slope=slope, inter=inter)+values.tobytes())
        read = sitk.GetArrayFromImage(sitk.ReadImage(str(path)))
        agree.append(read.dtype.itemsize*8 == ps.nifti_header(path)['bits_as_read'] == bits)
    check(all(agree), f'A: bits_as_read equals the bits of the array SimpleITK reads for {len(agree)} header data types '
                      'and scalings')
    public = ps.public_header(dict(NIFTI_EXPECTED))
    check(public == {'datatype': 4, 'bitpix': 16, 'scl_slope': 0., 'scl_inter': 0., 'datatype_name': 'int16',
                     'integer_type': True} and ps.public_header(None) is None,
          'A: public header record: datatype, bitpix, scl_slope, scl_inter, data type name, integer type')
    integer = dict(NIFTI_EXPECTED)
    floating = ps.parse_nifti_header(nifti1_bytes((4, 5, 6), 16, 32))
    rescaled = ps.parse_nifti_header(nifti1_bytes((4, 5, 6), 4, 16, slope=2.))
    check(ps.image_type(None) == 'unknown' and ps.image_type(integer) == 'integer' and ps.image_type(floating) == 'float'
          and ps.image_type(rescaled) == 'float' and ps.image_type(dict(integer, datatype=128, integer_type=False)) ==
          'other', 'A: header-only image data-type census: integer, float (also scaled integer), other, unknown')

    def raised(engine, kind, header):
        return ps.expected_analyse_raised({'engine': engine, 'workflow_interpolation': kind,
                                           'source_header': {'image': header}})
    check([raised('pyradiomics', kind, integer) for kind in ('identity', 'linear', 'bspline3')] == [True, True, False]
          and [raised('mirp', kind, integer) for kind in ('identity', 'linear', 'bspline3')] == [True, False, False] and
          not raised('pyradiomics', 'identity', floating) and not raised('mirp', 'identity', None),
          'A: integer-typed sources expected analyse_raised on PyRadiomics identity and linear and MIRP identity grids')


def a_geometry():
    flows = workflows()
    expected = {'identity': ('identity', None), 'linear_1p5': ('linear', [1.5]*3), 'cubic_2': ('bspline3', [2.0]*3)}
    geometry = all(ps.workflow_geometry(engine, flow['configs'][engine]) == expected[name.rsplit('_', 1)[0]]
                   for name, flow in flows.items() for engine in ps.ENGINE_ENVIRONMENTS)
    check(len(flows) == 6 and geometry, 'A: geometry of the six frozen workflows for both engines (identity; linear '
                                        '1.5 mm; cubic B-spline 2 mm)')
    header = {'dimensions': [100, 90, 40], 'spacing': [0.75, 0.75, 2.5], 'datatype': 4, 'bitpix': 16,
              'scl_slope': None, 'scl_inter': None}
    ns = 100*90*40
    ok = True
    for name, flow in flows.items():
        modality = name.rsplit('_', 1)[1]
        for engine in ps.ENGINE_ENVIRONMENTS:
            config = flow['configs'][engine]
            kind, target = ps.workflow_geometry(engine, config)
            pad = 5 if engine == 'pyradiomics' else 0
            nc = ns if kind == 'identity' else math.prod(
                math.ceil(Fraction(n)*Fraction(s)/Fraction(t))+1+2*pad
                for n, s, t in zip(header['dimensions'], header['spacing'], target))
            antialias = engine == 'mirp' and kind != 'identity' and bool(config.get('anti_aliasing'))
            want = {'source_voxels': ns, 'padded_voxels': math.prod(n+24 for n in header['dimensions'])
                    if engine == 'mirp' and kind == 'bspline3' else ns, 'candidate_voxels': nc,
                    'candidate_from_header_bound': kind != 'identity', 'source_itemsize': 2, 'source_bits': 16,
                    'antialias': antialias, 'antialias_itemsize': 8 if antialias else 4, 'mask_antialias': antialias,
                    'quantised': antialias and modality == 'ct', 'bspline': kind == 'bspline3', 'interpolation': kind,
                    'from_header': True}
            ok &= ps.header_grid_features(engine, config, modality, header) == want
    check(ok, 'A: header-only grid features: identity grids exact; resampled grids bounded by ceil(n x s / t) + 1 planes '
              '(+ 2 x padDistance for PyRadiomics); MIRP cubic padding, anti-aliasing and CT quantisation')


def a_concurrency():
    big, small = ps.SERIAL_VOXEL_THRESHOLD, ps.SERIAL_VOXEL_THRESHOLD-1
    cases = [((big, False, 100.), True, 'source_voxels_at_least_16000000'), ((small, False, 100.), False, 'pool'),
             ((None, True, None), True, 'full_volume_or_context_series_without_header_dimensions'),
             ((None, False, None), False, 'pool'), ((10, True, None), False, 'pool'),
             ((10, False, 4096.), False, 'pool'), ((10, False, 4096.0001), True, 'header_estimate_above_4096_mib'),
             ((None, True, 5000.), True, 'full_volume_or_context_series_without_header_dimensions'),
             ((big, True, 5000.), True, 'source_voxels_at_least_16000000')]
    ok = all(ps.memory_class(*arguments) == {'serial': serial, 'class': 'serial' if serial else 'pool', 'reason': reason,
                                             'unit_voxels': arguments[0], 'header_estimate_mib': arguments[2]}
             for arguments, serial, reason in cases)
    check(ps.SERIAL_VOXEL_THRESHOLD == 16_000_000 and ps.POOL_ESTIMATE_LIMIT_MIB == 4096 and ok,
          'A: memory class: serial at 16,000,000 unit voxels, for full-volume and context-series plans without header '
          'dimensions and above a 4,096 MiB header-only estimate; otherwise pool')
    check(ps.order_key({'source_voxels': 1000, 'candidate_voxels': ps.BLOCK_VOXELS}) == 1000 and
          ps.order_key({'source_voxels': 1000, 'candidate_voxels': ps.BLOCK_VOXELS+1}) == 2000 and
          ps.order_key(None) == 0, 'A: modelled time = source voxels x candidate-grid blocks of 131,072 voxels')
    keys = {1: 30, 2: 50, 4: 40, 5: 30}
    items = [{'item': f'I{index}', 'index': index, 'serial': index in (0, 3), 'order_key': keys.get(index, 999)}
             for index in range(6)]
    check(ps.start_order(items) == ['I2', 'I4', 'I1', 'I5', 'I0', 'I3'],
          'A: start order: pool items longest modelled time first (ties in work-plan order), then serial items in '
          'work-plan order')


def a_execution_fields(folder):
    folder = Path(folder)/'headers'
    folder.mkdir(parents=True)
    (folder/'image.nii').write_bytes(nifti1_bytes((20, 20, 10), 4, 16))
    (folder/'mask.nii').write_bytes(nifti1_bytes((20, 20, 10), 2, 8))
    locations = {'image': str(folder/'image.nii'), 'mask': str(folder/'mask.nii')}
    flows = workflows()
    identity = flows['identity_ct']['configs']['pyradiomics']
    fields = ps.execution_fields('pyradiomics', 'ct', {'max_concurrent_workers': 6}, {'header_dimensions': [512, 512, 100]},
                                 identity, locations)
    check(fields['serial'] and fields['memory_class']['reason'] == 'source_voxels_at_least_16000000' and
          not fields['plan_serial'] and fields['max_concurrent_workers'] == 6 and
          fields['unit_header_dimensions'] == [512, 512, 100] and fields['source_header']['image']['dimensions'] ==
          [20, 20, 10] and fields['source_header']['mask']['datatype_name'] == 'uint8' and
          fields['source_header_errors'] == {} and fields['workflow_interpolation'] == 'identity' and
          fields['header_features']['source_voxels'] == 4000 and fields['header_attempted'] is True and
          fields['order_key'] == 4000, 'A: execution fields: a unit of at least 16,000,000 header voxels is serial; header '
                                       'data types, header-only estimate and modelled time from the NIfTI headers')
    fields = ps.execution_fields('pyradiomics', 'ct', {'max_concurrent_workers': 1}, {}, identity, locations)
    check(fields['serial'] and fields['plan_serial'] and
          fields['memory_class']['reason'] == 'full_volume_or_context_series_without_header_dimensions',
          'A: execution fields: a full-volume or context-series plan item without header dimensions is serial')
    fields = ps.execution_fields('pyradiomics', 'ct', {'max_concurrent_workers': 1}, {'header_dimensions': [20, 20, 10]},
                                 identity, locations)
    check(not fields['serial'] and fields['plan_serial'] and fields['memory_class']['class'] == 'pool',
          'A: execution fields: a full-volume plan item below 16,000,000 header voxels runs in the pool (plan serial flag '
          'recorded only)')
    original = ps.MEMORY_BASELINE_MIB
    ps.MEMORY_BASELINE_MIB = {engine: 5000 for engine in original}
    try:
        fields = ps.execution_fields('mirp', 'ct', {'max_concurrent_workers': 6}, {'header_dimensions': [20, 20, 10]},
                                     flows['identity_ct']['configs']['mirp'], locations)
    finally:
        ps.MEMORY_BASELINE_MIB = original
    check(fields['serial'] and fields['memory_class']['reason'] == 'header_estimate_above_4096_mib' and
          fields['header_estimate_mib'] > 4096, 'A: execution fields: a pool item whose header-only estimate exceeds '
                                                '4,096 MiB becomes serial (guard)')
    missing = {'image': str(folder/'missing.nii'), 'mask': str(folder/'missing_mask.nii')}
    fields = ps.execution_fields('mirp', 'mr', {'max_concurrent_workers': 6}, {'header_dimensions': [20, 20, 10]},
                                 flows['identity_mr']['configs']['mirp'], missing)
    unlisted = ps.execution_fields('mirp', 'mr', {'max_concurrent_workers': 6}, {}, flows['identity_mr']['configs']['mirp'],
                                   None)
    check(fields['source_header_errors'] == {'image': 'FileNotFoundError', 'mask': 'FileNotFoundError'} and
          fields['header_features'] is None and fields['header_estimate_mib'] is None and fields['order_key'] == 0 and
          not fields['serial'] and unlisted['source_header_errors'] == {'image': 'KeyError', 'mask': 'KeyError'},
          'A: execution fields: unreadable headers are recorded with their exception type (a study work plan refuses them)')


def a_memo():
    import numpy as np
    calls = []

    def helper(array, radius=None):
        calls.append(1)
        limits = []
        for axis in range(3):
            if array.shape[axis] == 1:
                limits.append(0.)
                continue
            differences = np.abs(np.diff(array, axis=axis))
            if radius is not None:
                differences = differences+(np.take(radius, np.arange(array.shape[axis]-1), axis=axis) +
                                           np.take(radius, np.arange(1, array.shape[axis]), axis=axis))
            limits.append(float(differences.max()))
        return np.asarray(limits)
    numerics = types.SimpleNamespace(_gradient_limits=helper)
    generator = np.random.default_rng(5)
    field = generator.normal(size=(6, 5, 4))
    error = np.abs(generator.normal(size=(6, 5, 4)))*.01
    roi = (generator.random((6, 5, 4)) > .5).astype(float)
    reference = helper(field, error)
    before = len(calls)
    with ps.gradient_limits_memo(numerics) as memo:
        active = isinstance(numerics._gradient_limits, ps.GradientLimitsMemo) and numerics._gradient_limits is memo
        first = numerics._gradient_limits(field, error)
        second = numerics._gradient_limits(field, error)
        second[0] = -1.
        third = numerics._gradient_limits(field, error)
        numerics._gradient_limits(field.copy(), error)
        numerics._gradient_limits(field, error.copy())
        numerics._gradient_limits(field)
        no_radius = numerics._gradient_limits(field)
        nested = raises(lambda: ps.gradient_limits_memo(numerics).__enter__(), RuntimeError, 'already active')
        counts = (memo.calls, memo.hits, len(memo.entries), len(calls)-before)
    check(active and np.array_equal(first, reference) and np.array_equal(third, reference) and second is not first and
          third is not second and np.array_equal(no_radius, helper(field)) and counts == (7, 3, 4, 4),
          'A: memo: a call with the very same array and radius objects returns a copy of the first value; equal but '
          'distinct objects and another radius go to the helper (7 calls, 3 hits, 4 entries, 4 helper calls)')
    check(nested and numerics._gradient_limits is helper, 'A: memo: a second memo inside the first is refused; the '
                                                          'helper is restored after the block')
    try:
        with ps.gradient_limits_memo(numerics):
            numerics._gradient_limits(field)
            raise InjectedFailure('selftest')
    except InjectedFailure:
        pass
    check(numerics._gradient_limits is helper, 'A: memo: the helper is restored when the block raises')
    with ps.gradient_limits_memo(numerics) as memo:
        numerics._gradient_limits(field, error)
        numerics._gradient_limits(roi)
    verified = memo.verify()
    roi[0, 0, 0] += 100.
    mutated = memo.verify()
    record = memo.record()
    memo.release()
    check(verified is True and mutated is False and memo.mismatches == [1] and memo.entries == [] and
          record == {'memo_calls': 2, 'memo_hits': 0, 'memo_entries': 2, 'memo_verified': False},
          'A: memo: verify() calls the helper again on every stored pair and fails on a changed input; record and release')

    class StubBounds:
        @staticmethod
        def analyse(operators, numerics, source, spec):
            numerics._gradient_limits(source['roi_low'])
            numerics._gradient_limits(source['roi_high'])
            for _ in range(spec['blocks']):
                numerics._gradient_limits(source['field'], source['error'])
            if spec.get('raise'):
                raise ValueError('selftest')
            if spec.get('mutate'):
                source['field'][0, 0, 0] += 1e6
            return {'p': 1}, {'amb_roi': np.zeros(3, bool)}, {'lo': np.zeros(3)}, {'atol': 1e-6}

    def source():
        return {'roi_low': roi.copy(), 'roi_high': roi.copy(), 'field': field.copy(), 'error': error.copy()}
    p, A, F, meta, record = ps.analyse_with_memo(StubBounds, None, numerics, source(), {'blocks': 5}, 3)
    check(p == {'p': 1} and meta == {'atol': 1e-6} and numerics._gradient_limits is helper and
          record == {'memo_calls': 7, 'memo_hits': 4, 'memo_entries': 3, 'memo_verified': True, 'grid': 3},
          'A: analyse_with_memo: the analyse() outputs and the memo record of the grid (calls, hits, entries, verified)')

    def outcome(spec, hooks=None):
        try:
            ps.analyse_with_memo(StubBounds, None, numerics, source(), spec, 2, hooks)
        except (ps.AnalyseFailure, ps.MemoVerificationFailure) as error:
            return type(error).__name__, error.args
        return None
    raised = outcome({'blocks': 2, 'raise': True})
    hooked = outcome({'blocks': 2}, {'memo_mutate_input': True})
    inside = outcome({'blocks': 2, 'mutate': True})
    check(raised == ('AnalyseFailure', (2, 'ValueError')) and numerics._gradient_limits is helper,
          'A: analyse_with_memo: a raise in analyse() gives AnalyseFailure (grid, exception type); helper restored')
    check(hooked is not None and hooked[0] == 'MemoVerificationFailure' and hooked[1][0] == 2 and
          hooked[1][1][0]['memo_verified'] is False and inside is not None and inside[0] == 'MemoVerificationFailure'
          and numerics._gradient_limits is helper,
          'A: analyse_with_memo: an input changed after its memoized call (test hook, or inside the call) fails the '
          'verification (memo_verification_failed)')


def a_codes():
    check(all(ps.systemic_code(code) == code for code in ps.SYSTEMIC_GATE_FAILURES) and
          ps.systemic_code('worker_code_differs:predict_states.py,bounds.py') == 'worker_code_differs' and
          all(ps.systemic_code(code) is None for code in ps.SOURCE_DEPENDENT_FAILURES) and
          ps.systemic_code(None) is None and ps.systemic_code('memory_cap') is None,
          f'A: {len(ps.SYSTEMIC_GATE_FAILURES)} gate codes that do not depend on the source stop the launch; '
          'source-dependent failures do not')
    check(ps.classify_worker_end(None, None, True) == ('failed', 'memory_cap') and
          ps.classify_worker_end(None, 'timeout', False) == ('timeout', 'worker_timeout') and
          ps.classify_worker_end(None, 'interrupted', False) == ('started_without_record', 'worker_interrupted') and
          ps.classify_worker_end(None, None, False) == ('started_without_record', 'worker_record_unavailable') and
          ps.classify_worker_end({'completed': True}, None, False) == ('completed', None) and
          ps.classify_worker_end({'completed': False, 'reason_code': 'x', 'final_state_hint': 'not_attempted'}, None,
                                 False) == ('not_attempted', 'x') and
          ps.classify_worker_end({'completed': False, 'final_state_hint': 'other'}, None, False) ==
          ('failed', 'worker_failed'), 'A: final state and reason code of a collected worker')
    check(ps.process_name(FAKE_FOLDER+'run_e2.py') == 'run_e2.py' and ps.process_name('a/b/run.py') == 'run.py' and
          ps.process_name(None) is None, 'A: host processes are recorded by file name only')
    rule = next(entry['rule'] for entry in ps.E2P_READINGS if entry['id'] == 'E2P-R08')
    check(all(code in rule for code in ps.SYSTEMIC_GATE_FAILURES+ps.SOURCE_DEPENDENT_FAILURES) and
          ps.MEMO_FAILED in ps.SOURCE_DEPENDENT_FAILURES,
          'A: E2P-R08 names every systemic gate code and every source-dependent failure (memo_verification_failed '
          'included)')
    online, offline = {'ac_line': 'online'}, {'ac_line': 'offline'}
    check(ps.power_compromised(None) is None and ps.power_compromised({}) is None and
          ps.power_compromised({'power_before': online, 'power_after': online}) is False and
          ps.power_compromised({'power_before': online, 'power_after': offline}) is True and
          ps.power_compromised({'power_before': {'available': False}, 'power_after': online}) is True,
          'A: power_compromised: AC line not online at the start or the end, or unknown; None without a worker')


def a_parsers():
    check(ps.parse_absent_sets(['E2c=D9', 'E2e_prostate=source_files_unavailable']) ==
          {'E2c': {'reason': None, 'deviation': 'D9'},
           'E2e_prostate': {'reason': 'source_files_unavailable', 'deviation': None}} and ps.parse_absent_sets([]) == {},
          'A: --absent-set SET=D<k> or SET=<reason code>')
    for value, fragment in ((['E2x=D9'], 'takes SET'), (['E2c'], 'takes SET'), (['E2c=D9', 'E2c=x'], 'twice'),
                            (['E2c=Bad Reason'], 'reason code'), (['E2c=D0'], 'reason code')):
        expect_error(lambda value=value: ps.parse_absent_sets(value), ps.E2PError, fragment, f'A: --absent-set {value}')
    check(ps.absent_records(('E2c',)) == {'E2c': {'reason': 'named_absent', 'deviation': None}} and
          ps.absent_records({'E2d': {'reason': None, 'deviation': 'D9', 'other': 1}}) ==
          {'E2d': {'reason': None, 'deviation': 'D9'}}, 'A: absent-set records from names or from --absent-set')
    records = ps.plan_set_records({name: {'status': 'absent', 'reason': 'x', 'deviation': None} for name in ps.PLAN_SETS})
    check(all(value['status'] == 'absent' and value['launchable'] is False and value['reason'] == 'x'
              for value in records.values()), 'A: an absent plan set is recorded with its reason and is not launchable')
    check(ps.parse_order_exceptions(['E5=D9', 'E4=D10']) == {'E5': 'D9', 'E4': 'D10'},
          'A: --order-exception ITEM=D<k> for the D6 prerequisites')
    for value, fragment in ((['E7=D9'], 'takes ITEM'), (['E5=9'], 'takes ITEM'), (['E5=D9', 'E5=D10'], 'twice')):
        expect_error(lambda value=value: ps.parse_order_exceptions(value), ps.E2PError, fragment,
                     f'A: --order-exception {value}')
    check(ps.parse_deviations(['D9', 'D10']) == ['D9', 'D10'], 'A: --deviation D<k>')
    for value, fragment in ((['X1'], 'takes D<k>'), (['D9', 'D9'], 'twice')):
        expect_error(lambda value=value: ps.parse_deviations(value), ps.E2PError, fragment, f'A: --deviation {value}')


# ---------------------------------------------------------------------------------------------
# Part A: stand-in work items, workers and watchdog for the launcher logic
# ---------------------------------------------------------------------------------------------

FAKE_PLAN = 'E2d_synthetic_pyradiomics'
FAKE_INTERPRETERS = {'ENV_PYR': 'synthetic-env-pyr', 'ENV_MIRP_B': 'synthetic-env-mirp'}
FAKE_IMAGE_HEADER = {'datatype': 16, 'bitpix': 32, 'scl_slope': None, 'scl_inter': None, 'datatype_name': 'float32',
                     'integer_type': False, 'scaled': False, 'dimensions': [60, 60, 40], 'spacing': [1., 1., 1.]}
FAKE_MASK_HEADER = {'datatype': 2, 'bitpix': 8, 'scl_slope': None, 'scl_inter': None, 'datatype_name': 'uint8',
                    'integer_type': True, 'scaled': False, 'dimensions': [60, 60, 40], 'spacing': [1., 1., 1.]}
SCHEDULER_SPEC = ((True, 100), (False, 30), (False, 50), (True, 10), (False, 40), (False, 30), (False, 20), (False, 60))


def online_power():
    return {'utc': ps.now(), 'available': True, 'ac_line': 'online'}


def fake_item(index, serial, key, timeout=30):
    """A complete work item of a synthetic present set E2d (path-free names; plan and manifest are never read)."""
    name = f'{FAKE_PLAN}:{index:05d}'
    descriptor = {'slot': index, 'mode': 'coverage', 'input_id': f'Task06_Lung_syn{index:02d}', 'source_kind': 'image',
                  'modality': 'ct', 'engine': 'pyradiomics', 'workflow': 'identity_ct', 'collection': 'Task06_Lung',
                  'repeat': 0, 'order': 'AB', 'config_sha256': 'c'*64}
    features = ps.header_grid_features('pyradiomics', workflows()['identity_ct']['configs']['pyradiomics'], 'ct',
                                       FAKE_IMAGE_HEADER)
    klass = ps.memory_class(20_000_000 if serial else 144_000, False, 300.)
    return {'item': name, 'index': index, 'plan_set': 'E2d', 'plan_id': FAKE_PLAN, 'engine': 'pyradiomics',
            'environment': 'ENV_PYR', 'slot': index, 'slot_descriptor': descriptor, 'input_id': descriptor['input_id'],
            'source_id': f'Task06_Lung_syn{index:02d}', 'collection': 'Task06_Lung', 'modality': 'ct',
            'workflow': 'identity_ct', 'roi_label': 1, 'context_mm': 10, 'extent': 'crop', 'kind': 'crop',
            'selection_rank': index+1, 'source_basename': f'syn{index:02d}.nii.gz', 'order': 'AB',
            'config_sha256': 'c'*64, 'timeout_seconds': timeout, 'memory_cap_mib': ps.MEMORY_CAP_MIB, 'flags': [],
            'status_label': None, 'plan_file': f'{ps.RESULTS}/E2d/plans/{FAKE_PLAN}_plan.json',
            'plan_path': 'synthetic-plan', 'plan_sha256': 'a'*64, 'manifest_path': 'synthetic-manifest',
            'manifest_sha256': 'b'*64, 'plan_serial': False, 'max_concurrent_workers': 6,
            'unit_header_dimensions': [500, 400, 100] if serial else [60, 60, 40],
            'source_header': {'image': dict(FAKE_IMAGE_HEADER), 'mask': dict(FAKE_MASK_HEADER)},
            'source_header_errors': {}, 'workflow_interpolation': 'identity', 'header_features': features,
            'header_estimate_mib': 300., 'header_attempted': True, 'memory_class': klass, 'serial': klass['serial'],
            'order_key': key}


def fake_sets(planned):
    sets = {name: {'status': 'absent', 'reason': 'named_absent', 'deviation': None} for name in ps.PLAN_SETS}
    folder = f'{ps.RESULTS}/E2d/plans'
    entry = {'plan_id': FAKE_PLAN, 'engine': 'pyradiomics', 'plan_sha256': 'a'*64, 'freeze': f'{folder}/{FAKE_PLAN}_freeze.json',
             'freeze_sha256': 'd'*64, 'harness_input_manifest_sha256': 'b'*64, 'planned_slots': planned,
             'run_settings': {'timeout_seconds_per_pair': 300, 'max_concurrent_workers': 6, 'roi_label': 1,
                              'engine': 'pyradiomics', 'environment': 'ENV_PYR'}}
    sets['E2d'] = {'status': 'present', 'index': {'status_label': None, 'denominators': {
        'intention_to_evaluate_pairs': planned, 'planned_pairs': planned, 'not_planned_pairs': 0,
        'not_attempted_pairs': 0, 'not_constructible_pairs': 0}}, 'index_file': f'{folder}/E2d_plan_index.json',
        'index_sha256': 'e'*64, 'not_planned_file': f'{folder}/E2d_not_planned.json', 'not_planned_sha256': 'f'*64,
        'private_record_sha256': '1'*64, 'verification': None,
        'plans': [{'entry': entry, 'plan_file': f'{folder}/{FAKE_PLAN}_plan.json'}]}
    return sets


def fake_work_plan(spec=SCHEDULER_SPEC, timeouts=None):
    items = [fake_item(index, serial, key, (timeouts or {}).get(index, 30)) for index, (serial, key) in enumerate(spec)]
    return ps.build_work_plan('selftest', fake_sets(len(items)), items, [], ps.code_identity(None), 'synthetic-roots',
                              '0'*64, 1)


def write_fake_record(path, item, index, kind, extra):
    record = {'schema': ps.SCHEMA_RECORD, 'item': item, 'index': index, 'completed': False, 'mode': 'selftest',
              'worker_started_utc': ps.now(), 'source_header': {'image': dict(FAKE_IMAGE_HEADER),
                                                                'mask': dict(FAKE_MASK_HEADER)}}
    memo = {'memo_calls': 30, 'memo_hits': 27, 'memo_entries': 3, 'memo_verified': True, 'grid': 0}
    if kind == 'complete':
        record.update(completed=True, memory={'estimated_peak_mib': 321.5}, memo=[memo],
                      prediction={'engine': 'pyradiomics', 'pair_state': 'satisfied', 'tie_rule': None,
                                  'checkpoints': [], 'grids': [{'grid': 0, 'memo': memo}]})
    elif kind == 'fail':
        record['reason_code'] = extra
        if extra == 'analyse_raised':
            record.update(exception_type='TypeError', analyse_failure={'grid': 0, 'exception_type': 'TypeError'})
        elif extra == ps.MEMO_FAILED:
            record.update(memo=[dict(memo, memo_verified=False)], memo_failure={'grid': 0})
    elif kind == 'hint':
        record.update(final_state_hint=extra[0], reason_code=extra[1])
    Path(path).write_text(json.dumps(record, sort_keys=True)+'\n', encoding='utf-8')


class FakeProcess:
    """Stand-in for subprocess.Popen of an E2-P worker: it reads --item and --result from the command and behaves as
    FakeProcess.behaviour says (kind, seconds, extra): complete, fail (reason code), hint (final-state hint, reason),
    crash (exit without record), hang and cap (run until terminated), interrupt (the launcher is interrupted when the
    worker is polled after its time; the worker then runs until terminated)."""
    behaviour, by_pid, launched, active, max_active, next_pid = {}, {}, [], set(), 0, 900001

    def __init__(self, command, cwd=None, env=None, stdout=None, stderr=None):
        self.item = command[command.index('--item')+1]
        self.result = Path(command[command.index('--result')+1])
        self.index = int(self.result.stem)
        self.kind, self.seconds, self.extra = FakeProcess.behaviour.get(self.item, ('complete', .005, None))
        self.pid = FakeProcess.next_pid
        FakeProcess.next_pid += 1
        self._handle = 0
        self.returncode = None
        self.raised = False
        self.started = time.perf_counter()
        FakeProcess.by_pid[self.pid] = self
        FakeProcess.launched.append(self.item)
        FakeProcess.active.add(self.item)
        FakeProcess.max_active = max(FakeProcess.max_active, len(FakeProcess.active))

    @classmethod
    def reset(cls, behaviour=None):
        cls.behaviour, cls.by_pid, cls.launched, cls.active, cls.max_active = dict(behaviour or {}), {}, [], set(), 0

    def end(self, code):
        if self.returncode is None:
            self.returncode = code
            FakeProcess.active.discard(self.item)

    def poll(self):
        if self.returncode is None and time.perf_counter()-self.started >= self.seconds:
            if self.kind == 'interrupt' and not self.raised:
                self.raised = True
                raise KeyboardInterrupt('selftest: the launcher is interrupted')
            if self.kind in ('complete', 'fail', 'hint', 'crash'):
                if self.kind != 'crash':
                    write_fake_record(self.result, self.item, self.index, self.kind, self.extra)
                self.end(3 if self.kind == 'crash' else 0)
        return self.returncode

    def wait(self, timeout=None):
        deadline = None if timeout is None else time.perf_counter()+timeout
        while self.poll() is None:
            if deadline is not None and time.perf_counter() > deadline:
                raise subprocess.TimeoutExpired('synthetic-worker', timeout)
            time.sleep(.001)
        return self.returncode

    def kill(self):
        self.end(1)


class FakeWatchdog:
    """Stand-in for revision_harness.MemoryWatchdog: a worker of kind 'cap' exceeds its cap at the first sample."""

    def __init__(self, cap_mib):
        self.held = {}
        self.record = {'cap_mib': cap_mib, 'samples': 0, 'incomplete_samples': 0, 'snapshot_failures': 0,
                       'query_failures': 0, 'max_processes': 1, 'rejected_candidates': 0,
                       'max_sampled_working_set_bytes': None, 'peak_working_set_bytes': None,
                       'final_sample_bytes': None, 'worker_reported_peak_bytes': None, 'terminated': False,
                       'cap_exceeded': False, 'cap_check': None}

    def sample(self, pid):
        self.record['samples'] += 1
        process = FakeProcess.by_pid.get(pid)
        if process is not None and process.kind == 'cap' and process.returncode is None:
            self.record['peak_working_set_bytes'] = (self.record['cap_mib']+1)*2**20
            return True
        self.record['peak_working_set_bytes'] = 50*2**20
        return False

    def terminate_tree(self, process, known):
        process.kill()

    def final_sample(self):
        return None

    def check_reported_peak(self, record):
        return None

    def release(self):
        return None


class FakeJob:
    def __init__(self):
        self.assigned = 0

    def assign(self, process):
        self.assigned += 1
        return True

    def close(self):
        return None

    def record(self):
        return {'kill_on_launcher_exit': True, 'workers_assigned': self.assigned, 'errors': []}


FAKE_HARNESS = types.SimpleNamespace(MemoryWatchdog=FakeWatchdog, power_state=online_power)


@contextlib.contextmanager
def fake_scheduler():
    """predict_states with stand-in workers, job object and keep-awake call; restored afterwards."""
    names = ('subprocess', 'WorkerJob', 'hold_awake', 'release_awake', 'POLL_SECONDS')
    saved = {name: getattr(ps, name) for name in names}
    ps.subprocess = types.SimpleNamespace(Popen=FakeProcess, STDOUT=subprocess.STDOUT, PIPE=subprocess.PIPE,
                                          TimeoutExpired=subprocess.TimeoutExpired,
                                          SubprocessError=subprocess.SubprocessError, run=subprocess.run)
    ps.WorkerJob = FakeJob
    ps.hold_awake = lambda: {'held': False, 'reason': 'selftest'}
    ps.release_awake = lambda: None
    ps.POLL_SECONDS = .002
    try:
        yield
    finally:
        for name, value in saved.items():
            setattr(ps, name, value)


def run_fake(work_plan, folder, max_workers, **keywords):
    folder = Path(folder)
    folders = {'records': folder/'records', 'logs': folder/'logs', 'run_cwd': folder/'run_cwd',
               'journal': folder/'journal.jsonl', 'starts': folder/'attempt_starts.jsonl'}
    for key in ('records', 'logs', 'run_cwd'):
        folders[key].mkdir(parents=True)
    keywords.setdefault('power_state', online_power)
    with fake_scheduler():
        return ps.run_items(work_plan, folder/'work_plan.json', '0'*64, folders, FAKE_INTERPRETERS, FAKE_HARNESS,
                            max_workers=max_workers, log=quiet, attempt=1, **keywords)


def a_work_plan():
    plan = fake_work_plan()
    items = plan['items']
    sets = fake_sets(len(items))
    code = ps.code_identity(None)
    expect_error(lambda: ps.build_work_plan('other', sets, items, [], code, 'r', '0'*64, 1), ps.E2PError,
                 'Unknown work-plan mode', 'A: work plan: unknown mode')
    expect_error(lambda: ps.build_work_plan('study', sets, items, [], code, 'r', '0'*64, 1, hooks={'x': {}}), ps.E2PError,
                 'not allowed', 'A: work plan: self-test settings in a study work plan')
    expect_error(lambda: ps.build_work_plan('study', sets, [], [], code, 'r', '0'*64, 1), ps.E2PError, 'no item',
                 'A: work plan without any item (E2P-R01)')
    expect_error(lambda: ps.build_work_plan('study', sets, items, [], code, 'r', '0'*64, 1), ps.E2PError, '1,800 s',
                 'A: study work plan with a time limit other than the plan timeouts of Section 1.5 item 4')
    timed = [dict(item, timeout_seconds=ps.TIMEOUT_OTHER_SECONDS) for item in items]
    study = ps.build_work_plan('study', sets, timed, [], code, 'r', '0'*64, 1)
    serial = [dict(timed[0], plan_serial=True)]
    expect_error(lambda: ps.build_work_plan('study', sets, serial, [], code, 'r', '0'*64, 1), ps.E2PError, '1,800 s',
                 'A: study work plan: a full-volume or context-series item needs 1,800 s')
    unread = [dict(timed[0], source_header_errors={'image': 'OSError'})]
    expect_error(lambda: ps.build_work_plan('study', sets, unread, [], code, 'r', '0'*64, 1), ps.E2PError,
                 'cannot be read', 'A: study work plan with an unreadable NIfTI header')
    check(study['execution']['start_order'] == ps.start_order(study['items']) and
          study['execution']['time_limits'] == {'full_volume_and_context_series_seconds': 1800, 'other_seconds': 300} and
          study['execution']['pool_workers'] == 6 and study['readings_sha256'] == ps.readings_sha256() and
          len(study['memory_decisions_from_headers']) == len(items) and study['memory']['constants_calibrated'] ==
          ps.MEMORY_CONSTANTS_CALIBRATED, 'A: study work plan with the plan time limits: start order, time limits, '
                                          'memory constants and the identity-grid decisions from the headers')
    hooked = ps.build_work_plan('selftest', sets, items, [], code, 'r', '0'*64, 1, hooks={items[1]['item']: {'x': 1}})
    check(hooked['items'][1]['selftest'] == {'x': 1} and 'selftest' not in hooked['items'][0] and
          'selftest' not in items[1], 'A: self-test settings reach only their item of a self-test work plan')
    later = ps.build_work_plan('selftest', sets, items, [], ps.code_identity('0'*40), 'synthetic-roots', '0'*64, 2)
    reordered = deepcopy(later)
    reordered['execution']['start_order'] = list(reversed(reordered['execution']['start_order']))
    check(ps.work_plan_identity(plan) == ps.work_plan_identity(later) and
          ps.work_plan_identity(plan) != ps.work_plan_identity(reordered),
          'A: work-plan identity ignores time, attempt number and commit, not the start order')


class GateStub:
    """Stand-in for the e2_plans functions the launch gates call (each records its arguments)."""

    def __init__(self, found=None, cited=None, error=None, prerequisites=None, freeze=None, pushed=True):
        self.found, self.cited, self.error = found, cited, error
        self.prerequisites, self.freeze, self.pushed_flag, self.calls = prerequisites, freeze, pushed, []

    def other_revision_processes(self, listing=None, own_pid=None):
        self.calls.append(('other_revision_processes', listing, own_pid))
        return deepcopy(self.found)

    def amendment_recorded(self, text, readings, digest):
        self.calls.append(('amendment_recorded', digest))
        return ps.amendment_recorded_locally(text) if readings is ps.E2P_READINGS and digest == ps.readings_sha256() \
            else None

    @staticmethod
    def clarification_section(text):
        """The contract of e2_plans.clarification_section: one heading line, up to '---' or the next '## ' line."""
        lines = (text or '').splitlines()
        starts = [number for number, line in enumerate(lines) if line == ps.E2_SECTION_HEADING]
        if len(starts) != 1:
            return None
        end = next((number for number in range(starts[0]+1, len(lines))
                    if lines[number] == '---' or lines[number].startswith('## ')), len(lines))
        return '\n'.join(lines[starts[0]:end])+'\n'

    def pushed(self, clone, relative):
        self.calls.append(('pushed', relative))
        return self.pushed_flag

    def d6_prerequisites(self, clone):
        return deepcopy(self.prerequisites)

    def cited_deviation(self, clone, identifier, *, after_utc=None, must_name=(), must_list_sha256=(),
                        readings_digests=()):
        self.calls.append(('cited_deviation', identifier, tuple(must_name), tuple(readings_digests)))
        if self.error:
            raise ValueError(self.error)
        return dict(self.cited, id=identifier)

    def e2_freeze_state(self, clone, current, deviations=()):
        self.calls.append(('e2_freeze_state', dict(current), list(deviations)))
        return deepcopy(self.freeze)


def fake_git(blobs, listed=True, commit='ab'*20):
    """Stand-in for git_output: ls-tree, cat-file and rev-parse on the HEAD blobs given by {relative: bytes}."""
    def git(clone, *arguments):
        if arguments[:2] == ('ls-tree', '-z'):
            relative = arguments[-1]
            if not listed or relative not in blobs:
                return b''
            return f'100644 blob {hashlib.sha1(blobs[relative]).hexdigest()}\t{relative}'.encode('utf-8')+b'\0'
        if arguments[:2] == ('cat-file', 'blob'):
            return next((data for data in blobs.values() if hashlib.sha1(data).hexdigest() == arguments[2]), None)
        if arguments == ('rev-parse', 'HEAD'):
            return (commit+'\n').encode('ascii')
        if arguments[:2] == ('ls-files', '-z'):
            return b''.join(name.encode('utf-8')+b'\0' for name in blobs)
        return None
    return git


def a_gates(folder):
    folder = Path(folder)/'gates'
    clone = folder/'clone'
    (clone/'protocol'/'revision_2026-12').mkdir(parents=True)
    digest = ps.readings_sha256()
    # Cut-off (E2P-R10).
    freeze = {'analysis_cutoff': {'utc': '2027-01-04 23:59 UTC'}}
    before, after = (datetime(2027, 1, 4, 23, minute, tzinfo=timezone.utc) for minute in (58, 59))
    passed, refusals = ps.cutoff_gate(freeze, lambda: before)
    late, late_refusals = ps.cutoff_gate(freeze, lambda: after)
    check(passed['passed'] and refusals == [] and not late['passed'] and len(late_refusals) == 1 and
          'has passed' in late_refusals[0] and raises(lambda: ps.cutoff_gate({}, lambda: before), ps.E2PError, 'no analysis')
          and raises(lambda: ps.cutoff_gate({'analysis_cutoff': {'utc': '2027-01-04'}}, lambda: before), ps.E2PError,
                     'cannot be read'), 'A gates: cut-off: a launch before the analysis cut-off passes, one at or after it '
                                        'is refused; a missing or unreadable cut-off refuses')
    real = ps.analysis_cutoff(json.loads((REPOSITORY/ps.REVISION_FREEZE).read_text(encoding='utf-8')))
    check(real == datetime(2027, 1, 4, 23, 59, tzinfo=timezone.utc),
          f'A gates: the revision freeze record gives the analysis cut-off {real.isoformat()}')
    # Host processes (E2P-R10).
    stub = GateStub(found=None)
    unavailable, refusals_unavailable = ps.host_process_gate(stub, 'listing', 7)
    clear, refusals_clear = ps.host_process_gate(GateStub(found=[]))
    busy, refusals_busy = ps.host_process_gate(GateStub(found=[{'pid': 77, 'name': FAKE_FOLDER+'run_e1.py',
                                                                'reason': 'revision_marker', 'script': None}]))
    check(not unavailable['passed'] and not unavailable['listing_available'] and len(refusals_unavailable) == 1 and
          stub.calls == [('other_revision_processes', 'listing', 7)] and clear['passed'] and refusals_clear == [] and
          not busy['passed'] and busy['processes'] == [{'pid': 77, 'name': 'run_e1.py', 'reason': 'revision_marker'}] and
          'run_e1.py (pid 77)' in refusals_busy[0] and ps.public_text(busy),
          'A gates: host processes: an unavailable listing or another revision process refuses (file names only)')
    # Protocol files on the HEAD blobs (E2P-R10 items 1 and 2).
    base = '# Deviations\n\n### D1: an earlier entry\n- UTC time: 2026-12-01T00:00:00Z\n'
    entry = ps.amendment_entry(base, utc='2026-12-06T00:00:00Z')
    deviations = base+'\n'+entry
    clarifications = f'# Clarifications\n\n{ps.E2_SECTION_HEADING}\n\n{ps.clarification_block(deviations)}\n## Next\n'

    def protocol(deviations_blob, clarifications_blob, working=None, listed=True, pushed=True):
        blobs = {ps.DEVIATIONS: deviations_blob.encode('utf-8'), ps.CLARIFICATIONS: clarifications_blob.encode('utf-8')}
        for relative, data in blobs.items():
            (clone/relative).write_bytes((working or {}).get(relative, data))
        return ps.protocol_files_gate(GateStub(pushed=pushed), clone, git=fake_git(blobs, listed))
    record, refusals = protocol(deviations, clarifications)
    check(record['passed'] and refusals == [] and record['readings_entry'] == 'D2' and record['commit'] == 'ab'*20 and
          record['clarification_records_readings_sha256'] and record['deviations_working_equals_head'] and
          record['pushed'] == {'deviations': True, 'clarifications': True} and ps.public_text(record),
          'A gates: protocol files: committed and pushed DEVIATIONS.md with the readings entry and CLARIFICATIONS.md '
          'recording the SHA-256 in its E2 section pass (path-free record with the commit)')
    cases = (
        ('the working file differs from HEAD', 'differs from HEAD',
         lambda: protocol(deviations, clarifications, working={ps.DEVIATIONS: (deviations+'\n').encode('utf-8')})),
        ('no readings entry', 'holds no single entry', lambda: protocol(base, clarifications)),
        ('a duplicated readings entry', 'holds no single entry',
         lambda: protocol(deviations+'\n'+entry, clarifications)),
        ('CLARIFICATIONS.md without the SHA-256', 'does not record the readings SHA-256',
         lambda: protocol(deviations, f'# Clarifications\n\n{ps.E2_SECTION_HEADING}\n\nnothing yet\n')),
        ('the SHA-256 outside the E2 section', 'does not record the readings SHA-256',
         lambda: protocol(deviations, f'# Clarifications\n\n{ps.E2_SECTION_HEADING}\n\nnothing\n---\n{digest}\n')),
        ('not pushed', 'its last commit is not pushed', lambda: protocol(deviations, clarifications, pushed=False)),
        ('not committed', 'is not committed at HEAD', lambda: protocol(deviations, clarifications, listed=False)))
    for label, fragment, call in cases:
        record, refusals = call()
        check(not record['passed'] and any(fragment in text for text in refusals),
              f'A gates: protocol files: {label} refuses')
    state = ps.head_file(clone, ps.DEVIATIONS, fake_git({ps.DEVIATIONS: (clone/ps.DEVIATIONS).read_bytes()}))
    check(state['working_equals_head'] and state['head_sha256'] == sha(clone/ps.DEVIATIONS) == state['working_sha256'],
          'A gates: head_file reads the HEAD blob (ls-tree, cat-file) and compares the working file byte for byte')
    # D6 prerequisites (Section 4 as amended by D6).
    recorded = {item: {'status': 'run_record', 'file': f'{ps.RESULTS}/{item}/run_record.json', 'sha256': 'a'*64,
                       'problems': []} for item in ps.D6_ITEMS}
    missing = dict(recorded, E4={'status': 'missing', 'file': f'{ps.RESULTS}/E4/run_record.json', 'sha256': None,
                                 'problems': ['the run record is missing']})
    cited = {'heading': 'D9: E4 runs after E2-P', 'utc': '2026-12-20T00:00:00Z', 'entry_sha256': 'b'*64,
             'file_sha256': 'c'*64, 'text': 'not recorded'}
    record, refusals = ps.d6_gate(GateStub(prerequisites=recorded), clone, {})
    check(record['passed'] and refusals == [] and record['rule'] == 'Section 4 as amended by D6' and
          all(record[item]['status'] == 'run_record' for item in ps.D6_ITEMS), 'A gates: D6: E5, E6b, E3 and E4 with run '
                                                                              'records pass')
    record, refusals = ps.d6_gate(GateStub(prerequisites=missing), clone, {})
    check(not record['passed'] and len(refusals) == 1 and 'E4 has no run record' in refusals[0] and
          '--order-exception E4=D<k>' in refusals[0], 'A gates: D6: a missing run record refuses')
    stub = GateStub(prerequisites=missing, cited=cited)
    record, refusals = ps.d6_gate(stub, clone, {'E4': 'D9'})
    check(record['passed'] and record['E4']['status'] == 'exception' and
          record['E4']['deviation'] == {'id': 'D9', 'heading': cited['heading'], 'utc': cited['utc'],
                                        'entry_sha256': 'b'*64, 'file_sha256': 'c'*64} and
          stub.calls == [('cited_deviation', 'D9', ('E4',), (digest,))],
          'A gates: D6: --order-exception E4=D9 cites an entry that names E4 and is no readings amendment')
    record, refusals = ps.d6_gate(GateStub(prerequisites=recorded, cited=cited), clone, {'E5': 'D9'})
    check(not record['passed'] and 'no exception applies' in refusals[0],
          'A gates: D6: an order exception for an item with its run record refuses')
    record, refusals = ps.d6_gate(GateStub(prerequisites=missing, error='D9 does not name E4'), clone, {'E4': 'D9'})
    check(not record['passed'] and refusals == ['--order-exception E4=D9: D9 does not name E4'],
          'A gates: D6: an order exception whose entry cannot be cited refuses')
    partial = {item: value for item, value in recorded.items() if item != 'E3'}
    record, refusals = ps.d6_gate(GateStub(prerequisites=partial), clone, {})
    check(not record['passed'] and 'not reported by e2_plans.d6_prerequisites' in refusals[0],
          'A gates: D6: an item the prerequisites do not report refuses')
    # E2 code freeze (E2P-R10).
    current = {f'{ps.CODE_DIRECTORY}/e2_plans.py': 'a'*64}
    good = {'records': [{'file': f'{ps.RESULTS}/E2a/run_record.json', 'sha256': 'b'*64, 'kind': 'run',
                         'utc': '2026-12-10T00:00:00Z', 'e2_files_differing': [], 'private': 'not recorded'}],
            'differing': {}, 'covered_by': {}, 'deviations': [], 'problems': [], 'passed': True}
    bad = dict(good, differing={f'{ps.CODE_DIRECTORY}/e2_plans.py': 'a'*64}, passed=False,
               covered_by={f'{ps.CODE_DIRECTORY}/e2_plans.py': []}, problems=['e2_plans.py differs from E2a'])
    stub = GateStub(freeze=good)
    record, refusals = ps.freeze_gate(stub, clone, current, ['D9'])
    refused, refusals_bad = ps.freeze_gate(GateStub(freeze=bad), clone, current, [])
    check(record['passed'] and refusals == [] and 'private' not in record['records'][0] and
          record['e2_files_sha256'] == current and stub.calls == [('e2_freeze_state', current, ['D9'])] and
          not refused['passed'] and f'not covered: {ps.CODE_DIRECTORY}/e2_plans.py' in refusals_bad[0] and
          '--deviation D<k>' in refusals_bad[0], 'A gates: E2 code freeze: equal code passes; an uncovered difference '
                                                 'refuses and names the file')
    # Absent plan sets (E2P-R01).
    stub = GateStub(cited=cited)
    absent = {'E2c': {'reason': None, 'deviation': 'D9'},
              'E2e_prostate': {'reason': 'source_files_unavailable', 'deviation': None}}
    record, refusals = ps.absent_set_gate(stub, clone, absent)
    failed, refusals_failed = ps.absent_set_gate(GateStub(error='D9 does not name E2c'), clone,
                                                 {'E2c': {'reason': None, 'deviation': 'D9'}})
    check(record['passed'] and refusals == [] and record['sets']['E2c']['cited']['id'] == 'D9' and
          record['sets']['E2e_prostate'] == {'reason': 'source_files_unavailable', 'deviation': None} and
          stub.calls == [('cited_deviation', 'D9', ('E2c',), (digest,))] and not failed['passed'] and
          refusals_failed == ['--absent-set E2c=D9: D9 does not name E2c'],
          'A gates: --absent-set SET=D<k> needs an entry that names the set; a reason code needs none')
    # Self-test summary (E2P-R10).
    revpriv = folder/'revpriv'
    code = {'predict_states.py': 'a'*64, 'selftest_e2p.py': 'b'*64}

    def summary(name, utc, **changes):
        value = {'schema': ps.SELFTEST_SUMMARY_SCHEMA, 'utc': utc, 'parts': ps.SELFTEST_PARTS, 'checks': 10, 'failed': 0,
                 'notes': [], 'code_sha256': dict(code), 'part_h': {'h': 1}, 'part_m': {'m': 1}}
        value.update(changes)
        write_json(revpriv/'selftest'/name/'summary.json', value)
        return ps.selftest_gate(revpriv, code)
    record, refusals = ps.selftest_gate(revpriv, code)
    check(not record['passed'] and 'no selftest_e2p.py summary exists' in refusals[0],
          'A gates: self-test: no summary refuses')
    for name, utc, changes, fragment in (
            ('s1', '2026-12-06T10:00:00Z', {'parts': 'ABCDEFGM'}, 'does not cover parts H'),
            ('s2', '2026-12-06T11:00:00Z', {'failed': 1}, 'records a failure'),
            ('s3', '2026-12-06T12:00:00Z', {'notes': ['x']}, 'records notes'),
            ('s4', '2026-12-06T13:00:00Z', {'code_sha256': dict(code, **{'selftest_e2p.py': 'c'*64})},
             'written for other code (selftest_e2p.py)')):
        record, refusals = summary(name, utc, **changes)
        check(not record['passed'] and record['folder'] == name and any(fragment in text for text in refusals),
              f'A gates: self-test: the newest summary {fragment}: refused')
    record, refusals = summary('s5', '2026-12-06T14:00:00Z')
    check(record['passed'] and refusals == [] and record['folder'] == 's5' and record['part_h'] == {'h': 1} and
          record['code_equal'], 'A gates: self-test: a summary of parts A to H and M without failure or note for the '
                                'current code passes')
    (revpriv/'selftest'/'s6').mkdir()
    (revpriv/'selftest'/'s6'/'summary.json').write_text('not json', encoding='utf-8')
    older, _ = summary('s7', '2026-12-06T09:00:00Z', failed=3)
    newer, refusals = summary('s8', '2026-12-06T15:00:00Z', notes=['late'])
    check(older['passed'] and older['folder'] == 's5' and not newer['passed'] and newer['folder'] == 's8',
          'A gates: self-test: the newest summary by its UTC time decides; an unreadable summary is skipped')
    bound = ps.selftest_code_sha256()
    check(tuple(bound) == ps.SELFTEST_CODE and bound['selftest_e2p.py'] == sha(Path(__file__).resolve()) and
          bound['predict_states.py'] == sha(HERE/'predict_states.py'),
          'A gates: the summary binds the SHA-256 of the eight E2-P self-test files')
    # E2 files of the freeze comparison.
    files = {f'{ps.CODE_DIRECTORY}/{name}': name for name in (
        'e2_plans.py', 'selftest_e2p.py', 'e2_new_helper.py', 'analysis/e2_analysis.py', 'run_e1.py', 'bounds.py',
        'revision_harness.py', 'analysis/e1_analysis.py')}
    check(sorted(ps.e2_files_from(files)) == sorted(f'{ps.CODE_DIRECTORY}/{name}' for name in (
        'e2_plans.py', 'selftest_e2p.py', 'e2_new_helper.py', 'analysis/e2_analysis.py', 'revision_harness.py')),
          'A gates: E2 files among the hashed code files: the fixed list and every file matching the E2 pattern')
    tracked = {f'{ps.CODE_DIRECTORY}/e2_extra.py': b'x = 1\n', f'{ps.CODE_DIRECTORY}/run_e1.py': b'y = 2\n',
               f'{ps.CODE_DIRECTORY}/e2_plans.py': b'z = 3\n'}
    for relative, data in tracked.items():
        (clone/relative).parent.mkdir(parents=True, exist_ok=True)
        (clone/relative).write_bytes(data)
    found = ps.e2_files_current(clone, fake_git(tracked))
    check(set(found) == set(ps.E2_FILES) | {f'{ps.CODE_DIRECTORY}/e2_extra.py'} and
          found[f'{ps.CODE_DIRECTORY}/e2_extra.py'] == ps.sha256_bytes(b'x = 1\n') and
          found[f'{ps.CODE_DIRECTORY}/e2_plans.py'] == ps.sha256_bytes(b'z = 3\n') and
          found[f'{ps.CODE_DIRECTORY}/run_e2.py'] is None, 'A gates: current E2 files: the fixed list and the tracked '
                                                            'files matching the pattern (a missing file is None)')


def write_attempt(base, number, entries, names):
    """A synthetic attempt folder: journal entries (item, final state, reason, with record) and worker records."""
    folder = Path(base)/f'attempt_{number}'
    (folder/'records').mkdir(parents=True)
    lines = ['not a journal line']
    for name, state, reason, recorded in entries:
        index = names.index(name) if name in names else 99
        digest = None
        if recorded:
            data = (json.dumps({'item': name, 'final_state': state, 'attempt': number}, sort_keys=True)+'\n').encode()
            (folder/'records'/f'{index:05d}.json').write_bytes(data)
            digest = ps.sha256_bytes(data)
        lines.append(json.dumps({'item': name, 'index': index, 'attempt': number, 'final_state': state,
                                 'reason_code': reason, 'record_sha256': digest}))
    (folder/'journal.jsonl').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    return {'attempt': number}


def a_retry_selection(folder):
    base = Path(folder)/'retry'
    names = [f'A{index}' for index in range(6)]
    work_plan = {'items': [{'item': name, 'index': index} for index, name in enumerate(names)],
                 'execution': {'start_order': ['A5', 'A4', 'A3', 'A2', 'A1', 'A0']}}
    first = write_attempt(base/'main', 1, [('A0', 'completed', None, True), ('A1', 'failed', 'analyse_raised', True),
                                           ('A2', 'started_without_record', 'worker_interrupted', False),
                                           ('A3', 'unstarted', 'launcher_interrupted', False),
                                           ('A4', 'timeout', 'worker_timeout', False)], names)
    second = write_attempt(base/'main', 2, [('A0', 'completed', None, True), ('A2', 'completed', None, True),
                                            ('A3', 'started_without_record', 'worker_interrupted', False),
                                            ('A5', 'not_attempted', 'predicted_to_exceed_host_memory', True)], names)
    to_run, carried = ps.retry_selection(base/'main', [second, first], work_plan)
    check(to_run == ['A3'] and {name: value['attempt'] for name, value in carried.items()} ==
          {'A0': 1, 'A1': 1, 'A4': 1, 'A2': 2, 'A5': 2} and carried['A4']['record'] is None and
          carried['A0']['record']['attempt'] == 1 and carried['A2']['entry']['attempt'] == 2 and
          carried['A5']['record']['final_state'] == 'not_attempted',
          'A retry: a technical retry runs only the items without a final record in any earlier attempt (unstarted, '
          'started_without_record or missing); every other item keeps the entry of the earliest attempt, its record '
          'verified against the journal')
    variants = {
        'unknown item': ([('Z9', 'completed', None, True)], 'unknown item or an item twice'),
        'item twice': ([('A0', 'failed', 'x', False), ('A0', 'failed', 'x', False)], 'unknown item or an item twice'),
        'unknown final state': ([('A1', 'finished', None, False)], 'unknown final state'),
        'completed without record': ([('A0', 'completed', None, False)], 'completed without a worker record')}
    for label, (entries, fragment) in variants.items():
        summary = write_attempt(base/label.replace(' ', '_'), 1, entries, names)
        expect_error(lambda label=label, summary=summary: ps.retry_selection(base/label.replace(' ', '_'), [summary],
                                                                             work_plan),
                     ps.E2PError, fragment, f'A retry: a journal with {label}')
    summary = write_attempt(base/'index', 1, [('A1', 'failed', 'x', False)], names)
    journal = base/'index'/'attempt_1'/'journal.jsonl'
    journal.write_text(journal.read_text(encoding='utf-8').replace('"index": 1', '"index": 4'), encoding='utf-8')
    expect_error(lambda: ps.retry_selection(base/'index', [summary], work_plan), ps.E2PError, 'another index',
                 'A retry: a journal entry with another index')
    summary = write_attempt(base/'tamper', 1, [('A0', 'completed', None, True)], names)
    record = base/'tamper'/'attempt_1'/'records'/'00000.json'
    record.write_bytes(record.read_bytes()+b' ')
    expect_error(lambda: ps.retry_selection(base/'tamper', [summary], work_plan), ps.E2PError,
                 'differs from the SHA-256 in the journal', 'A retry: a worker record changed after its journal entry')


def a_scheduler(folder):
    folder = Path(folder)/'scheduler'
    plan = fake_work_plan()
    names = [item['item'] for item in plan['items']]
    order = plan['execution']['start_order']
    serial = [item['item'] for item in plan['items'] if item['serial']]
    check(order == [names[index] for index in (7, 2, 4, 1, 5, 6, 0, 3)],
          'A scheduler: start order of 8 stand-in items: pool items by modelled time, then the serial items')
    own = os.getpid()

    def listing():
        return [{'pid': own, 'name': 'predict_states.py', 'reason': 'revision_marker'},
                {'pid': 4242, 'name': FAKE_FOLDER+'run_e2.py', 'reason': 'revision_marker'}]
    FakeProcess.reset({name: ('complete', .02, None) for name in names})
    result = run_fake(plan, folder/'a', 2, host_listing=listing)
    ledger = {entry['item']: entry for entry in result['ledger']}
    host = result['host_processes']
    starts = [json.loads(line) for line in (folder/'a'/'attempt_starts.jsonl').read_text(encoding='utf-8').splitlines()]
    check(FakeProcess.launched == order and result['items_run'] == order and result['interrupted'] is None and
          result['stop'] is None and [entry['item'] for entry in result['ledger']] == names and
          all(entry['final_state'] == 'completed' and entry['record_sha256'] for entry in result['ledger']) and
          [value['item'] for value in starts if value['event'] == 'launch'] == order and
          len(ps.read_journal(folder/'a'/'journal.jsonl')) == 8,
          'A scheduler: every item started once in the start order; journal and start log written')
    check(FakeProcess.max_active == 2 and all(ledger[name]['concurrency'] == {'workers_at_start': 1, 'workers_max': 1}
                                              for name in serial) and
          all(1 <= ledger[name]['concurrency']['workers_max'] <= 2 for name in names) and
          max(ledger[name]['concurrency']['workers_max'] for name in names) == 2,
          'A scheduler: up to 2 pool workers at once (--workers 2); each serial item runs alone; concurrent workers '
          'recorded per item')
    check(host['sampled'] and host['period_seconds'] == ps.HOST_PROCESS_POLL_SECONDS and host['samples'] >= 1 and
          host['processes_seen'] == 1 and host['seen'][0]['pid'] == 4242 and host['seen'][0]['name'] == 'run_e2.py' and
          all(ps.power_compromised(entry['window']) is False for entry in result['ledger']),
          'A scheduler: other revision processes sampled in the background and recorded by file name (this launcher '
          'excluded; the run is not stopped); AC line recorded per worker')
    custom = deepcopy(plan)
    custom_order = [order[0], order[1], order[6], order[2], order[3], order[4], order[5], order[7]]
    custom['execution']['start_order'] = custom_order
    FakeProcess.reset({name: ('complete', .02, None) for name in names})
    result = run_fake(custom, folder/'a2', 3)
    ledger = {entry['item']: entry for entry in result['ledger']}

    def moment(name, key):
        return datetime.fromisoformat(ledger[name]['window'][key])
    check(FakeProcess.launched == custom_order and
          ledger[order[6]]['concurrency'] == {'workers_at_start': 1, 'workers_max': 1} and
          moment(order[6], 'utc_start') >= max(moment(order[0], 'utc_end'), moment(order[1], 'utc_end')) and
          moment(order[2], 'utc_start') >= moment(order[6], 'utc_end'),
          'A scheduler: the start order of the work plan is followed; a serial item waits until no worker runs, and the '
          'next item starts only after it')
    # Systemic stop (E2P-R08).
    FakeProcess.reset({order[1]: ('complete', .4, None), order[2]: ('fail', .005, 'worker_gate_failed')})
    result = run_fake(plan, folder/'b', 2)
    ledger = {entry['item']: entry for entry in result['ledger']}
    stop = result['stop'] or {}
    check(FakeProcess.launched == order[:3] and result['interrupted'] == ps.SYSTEMIC_STOP and
          {key: stop.get(key) for key in ('reason', 'code', 'item', 'detected', 'via', 'worker_reason')} ==
          {'reason': ps.SYSTEMIC_STOP, 'code': 'worker_gate_failed', 'item': order[2], 'detected': 'poll',
           'via': 'worker_record', 'worker_reason': 'worker_gate_failed'} and
          ledger[order[1]]['final_state'] == 'completed' and
          (ledger[order[2]]['final_state'], ledger[order[2]]['reason_code']) == ('failed', 'worker_gate_failed') and
          all((ledger[name]['final_state'], ledger[name]['reason_code']) == ('unstarted', ps.SYSTEMIC_STOP)
              for name in order[3:]),
          'A scheduler: a gate failure that does not depend on the source stops the launch: no further worker starts, '
          'the running worker ends normally, every item not started is unstarted (systemic_gate_failure)')
    FakeProcess.reset({order[0]: ('fail', .005, 'worker_code_differs:bounds.py')})
    result = run_fake(plan, folder/'b2', 1)
    stop = result['stop'] or {}
    check(FakeProcess.launched == order[:1] and stop.get('code') == 'worker_code_differs' and
          stop.get('worker_reason') == 'worker_code_differs:bounds.py' and
          all(entry['final_state'] == 'unstarted' for entry in result['ledger'] if entry['item'] != order[0]),
          'A scheduler: worker_code_differs (with its files) stops the launch')
    calls = []

    def drift():
        calls.append(1)
        return ['bounds.py'] if len(calls) >= 3 else []
    FakeProcess.reset()
    result = run_fake(plan, folder/'c', 1, code_drift=drift)
    ledger = {entry['item']: entry for entry in result['ledger']}
    stop = result['stop'] or {}
    check(FakeProcess.launched == order[:2] and result['interrupted'] == ps.SYSTEMIC_STOP and
          {key: stop.get(key) for key in ('reason', 'code', 'item', 'via', 'files')} ==
          {'reason': ps.SYSTEMIC_STOP, 'code': ps.CODE_CHANGED, 'item': None, 'via': 'code_check_before_worker_start',
           'files': ['bounds.py']} and all(ledger[name]['final_state'] == 'completed' for name in order[:2]) and
          all(ledger[name]['final_state'] == 'unstarted' for name in order[2:]),
          'A scheduler: worker code changed during the run: checked before each worker start; the launch stops')

    def broken():
        raise OSError('selftest')
    FakeProcess.reset()
    result = run_fake(plan, folder/'c2', 1, code_drift=broken)
    check(FakeProcess.launched == [] and (result['stop'] or {}).get('files') == ['code_check_error:OSError'] and
          all(entry['final_state'] == 'unstarted' for entry in result['ledger']),
          'A scheduler: a code check that cannot be evaluated counts as a change')
    # Every final state of a collected worker.
    spec = tuple((False, 100-index) for index in range(9))
    plan_d = fake_work_plan(spec, timeouts={7: .05})
    names_d = [item['item'] for item in plan_d['items']]
    behaviour = (('complete', .005, None), ('fail', .005, 'analyse_raised'), ('fail', .005, 'input_hash_differs'),
                 ('fail', .005, ps.MEMO_FAILED), ('hint', .005, ('not_attempted', 'predicted_to_exceed_host_memory')),
                 ('hint', .005, ('not_constructible', 'harness_input_construction_failed')), ('crash', .005, None),
                 ('hang', 0., None), ('cap', 0., None))
    FakeProcess.reset(dict(zip(names_d, behaviour)))
    result = run_fake(plan_d, folder/'d', 3)
    expected = [('completed', None), ('failed', 'analyse_raised'), ('failed', 'input_hash_differs'),
                ('failed', ps.MEMO_FAILED), ('not_attempted', 'predicted_to_exceed_host_memory'),
                ('not_constructible', 'harness_input_construction_failed'),
                ('started_without_record', 'worker_record_unavailable'), ('timeout', 'worker_timeout'),
                ('failed', 'memory_cap')]
    check([(entry['final_state'], entry['reason_code']) for entry in result['ledger']] == expected and
          result['stop'] is None and result['interrupted'] is None and
          result['ledger'][8]['memory_watchdog']['cap_exceeded'] and
          all(ps.power_compromised(entry['window']) is False for entry in result['ledger']),
          'A scheduler: completed; failed (analyse_raised, input_hash_differs, memo_verification_failed, memory_cap); '
          'not_attempted; not_constructible; started_without_record; timeout; source-dependent failures do not stop '
          'the launch')
    # An interrupted attempt, its technical retry and the union assembly (E2P-R08, E2P-R09).
    base, public = folder/'e'/'E2P', folder/'e'/'predictions.json'
    first_plan = fake_work_plan()

    def execute(work_plan, attempt_base, number, earlier, retry, public_path, workers=1):
        with fake_scheduler():
            return ps.execute_attempt(work_plan, attempt_base, number, FAKE_INTERPRETERS, FAKE_HARNESS,
                                      max_workers=workers, preflight_public={'selftest': 'synthetic'}, earlier=earlier,
                                      technical_retry=retry, public_path=public_path, log=quiet)
    FakeProcess.reset({order[3]: ('interrupt', .005, None)})
    code, record = execute(first_plan, base, 1, [], None, public)
    journal = {entry['item']: entry for entry in ps.read_journal(base/'attempt_1'/'journal.jsonl')}
    check(code == 3 and record['status'] == 'interrupted' and record['run']['interrupted'] == 'KeyboardInterrupt' and
          not public.exists() and [journal[name]['final_state'] for name in order] ==
          ['completed']*3+['started_without_record']+['unstarted']*4 and
          journal[order[3]]['reason_code'] == 'worker_interrupted' and
          all(journal[name]['reason_code'] == 'launcher_interrupted' for name in order[4:]),
          'A attempt: an interrupted launcher stops its running worker (started_without_record); every item not started '
          'is unstarted; no predictions.json')
    for name in ('tamper', 'closeout', 'assembly'):
        shutil.copytree(folder/'e', folder/name)
    expect_error(lambda: ps.attempt_plan(base, fake_work_plan(), None), ps.E2PError, 'technical retry',
                 'A attempt: a new attempt without --technical-retry')
    expect_error(lambda: ps.attempt_plan(base, fake_work_plan(), 'Host Restart'), ps.E2PError, 'reason code',
                 'A attempt: a technical retry with an invalid reason code')
    expect_error(lambda: ps.attempt_plan(folder/'none', fake_work_plan(), 'host_restart'), ps.E2PError,
                 'no earlier E2-P attempt', 'A attempt: a technical retry without an earlier attempt')
    expect_error(lambda: ps.attempt_plan(base, fake_work_plan(timeouts={0: 31}), 'host_restart'), ps.E2PError,
                 'differs from the first attempt', 'A attempt: a technical retry with another work plan')
    reordered = fake_work_plan()
    reordered['execution']['start_order'] = list(reversed(order))
    expect_error(lambda: ps.attempt_plan(base, reordered, 'host_restart'), ps.E2PError, 'differs from the first attempt',
                 'A attempt: a technical retry with another start order')
    tampered_base = folder/'tamper'/'E2P'
    target = tampered_base/'attempt_1'/'records'/f'{names.index(order[0]):05d}.json'
    target.write_bytes(target.read_bytes()+b' ')
    number, earlier = ps.attempt_plan(tampered_base, fake_work_plan(), 'host_restart')
    expect_error(lambda: execute(fake_work_plan(), tampered_base, number, earlier, 'host_restart',
                                 folder/'tamper'/'predictions.json'),
                 ps.E2PError, 'differs from the SHA-256 in the journal', 'A attempt: a carried record changed')
    check(not (tampered_base/'attempt_2').exists(), 'A attempt: the refused retry created no folder')
    closed_base = folder/'closeout'/'E2P'
    (closed_base/'attempt_1'/'run_record.json').unlink()
    number, earlier = ps.attempt_plan(closed_base, fake_work_plan(), 'power_loss')
    closed = json.loads((closed_base/'attempt_1'/'run_record.json').read_text(encoding='utf-8'))
    check(number == 2 and closed['status'] == 'interrupted' and closed['closed_out_before_attempt'] == 2 and
          earlier[0]['run_record']['status'] == 'interrupted' and
          closed['final_state_counts_in_journal'] == {'completed': 3, 'started_without_record': 1, 'unstarted': 4},
          'A attempt: an attempt without run record (host restart) is closed out as interrupted from its journal')
    retry_plan = fake_work_plan()
    number, earlier = ps.attempt_plan(base, retry_plan, 'host_restart')
    FakeProcess.reset()
    code, record = execute(retry_plan, base, number, earlier, 'host_restart', public, 2)
    predictions = json.loads(public.read_text(encoding='utf-8'))
    slots = {slot['item']: slot for value in predictions['plans'].values() for slot in value['slots']}
    metadata = json.loads((base/'attempt_2'/'run_metadata.json').read_text(encoding='utf-8'))
    check(code == 0 and number == 2 and record['status'] == 'completed' and FakeProcess.launched == order[3:] and
          sorted(slots) == sorted(names) and all(slots[name]['attempt'] == 1 for name in order[:3]) and
          all(slots[name]['attempt'] == 2 for name in order[3:]) and
          all(slots[name]['worker_record_sha256'] == journal[name]['record_sha256'] for name in order[:3]) and
          predictions['run']['items_run'] == 5 and predictions['run']['items_carried'] == 3 and
          [value['attempt'] for value in predictions['attempts']] == [1, 2] and
          [value['items_used'] for value in predictions['attempts']] == [3, 5] and
          predictions['attempts'][0]['status'] == 'interrupted' and
          predictions['attempts'][1]['technical_retry'] == 'host_restart' and
          sorted(metadata['items_carried']) == sorted(order[:3]) and metadata['items_to_run'] == 5,
          'A attempt: the technical retry runs only the 5 unfinished items in the start order; predictions.json is the '
          'union of its entries and the 3 carried ones, each slot naming its attempt')
    slot = slots[order[0]]
    check(predictions['start_order'] == order and predictions['reassembled'] is False and
          predictions['denominators'] == {'slots': 8, 'planned_slots': 8, 'predicted_slots': 8,
                                          'unpredicted_planned_slots': 0, 'not_planned_slots': 0} and
          set(ps.SLOT_FIELDS) <= set(slot) and slot['memory_class'] == plan['items'][names.index(order[0])]['memory_class']
          and slot['concurrency']['workers_max'] >= 1 and slot['memo'][0]['memo_verified'] is True and
          slot['source_header']['image']['datatype_name'] == 'float32' and
          slot['memory']['header_estimate_mib'] == 300. and predictions['limits']['other_item_seconds'] == 300 and
          predictions['execution']['concurrency_rule'] == ps.CONCURRENCY_RULE,
          'A attempt: predictions.json slot fields: plan fields, memory class, concurrency, memo records, header data '
          'types, header-only estimate; start order, limits and execution rules')
    expect_error(lambda: ps.attempt_plan(base, fake_work_plan(), 'host_restart'), ps.E2PError, 'not interrupted',
                 'A attempt: no technical retry after a completed attempt')
    expect_error(lambda: execute(retry_plan, base, 2, [], 'x', public), ps.E2PError, 'already exists',
                 'A attempt: an existing attempt folder')
    expect_error(lambda: execute(retry_plan, base, 3, [], 'x', public), ps.E2PError, 'written once',
                 'A attempt: predictions.json is written once')
    check(not (base/'attempt_3').exists(), 'A attempt: the refused attempt created no folder')
    # An assembly failure after the workers and --reassemble (E2P-R09).
    assembly_base, assembly_public = folder/'assembly'/'E2P', folder/'assembly'/'predictions.json'
    number, earlier = ps.attempt_plan(assembly_base, fake_work_plan(), 'host_restart')
    original, calls = ps.assemble_predictions, []

    def failing(*arguments, **keywords):
        calls.append(1)
        if len(calls) == 2:
            raise InjectedFailure('selftest')
        return original(*arguments, **keywords)
    ps.assemble_predictions = failing
    try:
        FakeProcess.reset()
        code, record = execute(fake_work_plan(), assembly_base, number, earlier, 'host_restart', assembly_public, 2)
    finally:
        ps.assemble_predictions = original
    run = json.loads((assembly_base/'attempt_2'/'run_record.json').read_text(encoding='utf-8'))
    check(code == 3 and run['status'] == 'assembly_failed' and run['assembly_error_type'] == 'InjectedFailure' and
          run['predictions_written'] is False and not assembly_public.exists() and
          sorted(run['assembly_inputs']['carried']) == sorted(order[:3]) and len(calls) == 2,
          'A reassembly: an assembly that fails after the workers is recorded as assembly_failed with its inputs')
    expect_error(lambda: ps.attempt_plan(assembly_base, fake_work_plan(), 'host_restart'), ps.E2PError, '--reassemble 2',
                 'A reassembly: no technical retry after an assembly failure')
    expect_error(lambda: ps.reassemble(assembly_base, 1, assembly_public), ps.E2PError, 'did not end with assembly_failed',
                 'A reassembly: an interrupted attempt is not reassembled')
    shutil.copytree(folder/'assembly', folder/'assembly_tampered')
    with (folder/'assembly_tampered'/'E2P'/'attempt_2'/'journal.jsonl').open('a', encoding='utf-8') as handle:
        handle.write('\n')
    expect_error(lambda: ps.reassemble(folder/'assembly_tampered'/'E2P', 2, folder/'assembly_tampered'/'p.json'),
                 ps.E2PError, 'journal differs from its run record', 'A reassembly: a changed journal')
    code, reassembly = ps.reassemble(assembly_base, 2, assembly_public, code={'selftest': True})
    predictions = json.loads(assembly_public.read_text(encoding='utf-8'))
    check(code == 0 and predictions['reassembled'] is True and reassembly['items'] == 8 and
          reassembly['items_carried'] == 3 and reassembly['worker_records_verified'] == 8 and
          reassembly['predictions_sha256'] == sha(assembly_public) and
          (assembly_base/'attempt_2'/'reassembly_record.json').is_file() and
          predictions['denominators']['predicted_slots'] == 8 and
          [value['attempt'] for value in predictions['attempts']] == [1, 2],
          'A reassembly: --reassemble builds predictions.json from the verified records; no worker starts')
    expect_error(lambda: ps.reassemble(assembly_base, 2, assembly_public), ps.E2PError, 'written once',
                 'A reassembly: predictions.json is written once')
    expect_error(lambda: ps.reassemble(assembly_base, 2, folder/'assembly'/'other.json'), ps.E2PError,
                 'already been reassembled', 'A reassembly: an attempt is reassembled once')
    # The skeleton check before any worker starts (E2P-R09).
    bad = fake_work_plan()
    bad['items'][0]['source_basename'] = FAKE_WINDOWS_PATH
    FakeProcess.reset()
    expect_error(lambda: execute(bad, folder/'g'/'E2P', 1, [], None, folder/'g'/'predictions.json'), ps.E2PError,
                 'skeleton fails before any worker starts', 'A skeleton: a path in a public slot field')
    check(not (folder/'g').exists() and FakeProcess.launched == [],
          'A skeleton: the refused attempt created nothing and started no worker')


def a_texts():
    readings = ps.E2P_READINGS
    tree = ast.parse((HERE/'predict_states.py').read_text(encoding='utf-8'))
    literal = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and
               len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'E2P_READINGS']
    digest = hashlib.sha256(json.dumps(list(literal[0]) if literal else None, sort_keys=True, separators=(',', ':'),
                                       ensure_ascii=False, allow_nan=False).encode('utf-8')).hexdigest()
    check(len(literal) == 1 and list(literal[0]) == list(readings) and len(readings) == 10 and
          [entry['id'] for entry in readings] == [f'E2P-R{index:02d}' for index in range(1, 11)] and
          all(set(entry) == {'id', 'sections', 'rule'} for entry in readings) and digest == ps.readings_sha256(),
          f'A texts: ten readings E2P-R01 to E2P-R10, one plain literal readable from the syntax tree; SHA-256 {digest}')
    rules = {entry['id']: entry['rule'] for entry in readings}
    check(rules['E2P-R04'].endswith(ps.MEMO_READING) and 'memo_verification_failed' in ps.MEMO_READING,
          'A texts: E2P-R04 states the memo of numerics._gradient_limits and memo_verification_failed')
    wanted = ('1,800 s', '300 s', '16,000,000', '4,096 MiB', 'Section 1.5 item 5 governs extraction slots',
              'longest modelled time first', 'a technical retry uses the same order')
    check(all(text in rules['E2P-R08'] for text in wanted),
          'A texts: E2P-R08 states the plan time limits, the memory classes, the order and why Section 1.5 item 5 '
          'does not apply')
    deviations = (REPOSITORY/ps.DEVIATIONS).read_text(encoding='utf-8')
    entry = ps.amendment_entry(deviations, utc='2026-12-06T00:00:00Z')
    block = ps.clarification_block(deviations)
    texts = json.dumps(readings, ensure_ascii=False)+entry+block
    check('21,600' not in texts and '21600' not in texts and not re.search(r'\bstall', texts.lower()),
          'A texts: no 21,600-s limit and no stall detector in the readings, the amendment or the clarification')
    number = ps.next_entry_number(deviations)
    recorded = ps.recorded_entry_number(deviations)
    lines = entry.splitlines()
    check(lines[0] == f'### D{number}: {ps.READINGS_TITLE}' and lines[1] == '- UTC time: 2026-12-06T00:00:00Z' and
          lines[2] == f'- Outcome of the affected arm seen before the change: {ps.OUTCOME_PARTLY}' and
          lines[3].startswith('- Reason: ') and ps.readings_sha256() in lines[3] and
          all(ps.reading_line(value) in entry for value in readings) and lines[-2].startswith('- Changed files: ') and
          lines[-1].startswith('- Results affected: ') and not ps.PATH_PATTERN.search(entry),
          f'A texts: the amendment entry D{number} in the format of DEVIATIONS.md, path-free, with every reading line')
    appended = deviations.rstrip('\n')+'\n\n'+entry
    if recorded is None:
        check(ps.amendment_recorded_locally(deviations) is None and
              ps.amendment_recorded_locally(appended) == f'D{number}' and ps.recorded_entry_number(appended) == number
              and ps.amendment_recorded_locally(appended+'\n'+entry) is None and
              ps.amendment_recorded_locally(appended.replace(
                  ps.reading_line(readings[7]), ps.reading_line(readings[7]).replace('(Section', '(section', 1))) is None,
              f'A texts: the amendment is not recorded yet; appended once it is found as D{number}; twice or with a '
              'changed reading line it is not')
    else:
        check(ps.amendment_recorded_locally(deviations) == f'D{recorded}',
              f'A texts: DEVIATIONS.md records the readings in D{recorded}')
    lines = block.splitlines()
    items = [line for line in lines if re.match(r'^[0-9]+\. ', line)]
    lead = (f'**E2-P (scripts/revision_2026_12/predict_states.py).** The readings are bound with SHA-256 '
            f'`{ps.readings_sha256()}` in D{recorded or number} ')
    check(lines[0].startswith(lead) and [line.split('.', 1)[0] for line in items] == [str(value) for value in range(1, 11)]
          and not any(line.startswith('## ') for line in lines) and '**Predictions stated in advance (E2-P)**' in lines
          and 'np.abs(data)' in block and 'departs from' in block and ps.memory_constants_text() in block and
          '1,800 s' in block and '16,000,000' in block and '4,096 MiB' in block and not ps.PATH_PATTERN.search(block),
          'A texts: the clarification block: lead line with the readings SHA-256 and its D-number, ten items (the memo '
          'departure, the memory constants, the time limits and memory classes), the predictions; no heading, path-free')
    saved, printed = ps.MEMORY_CONSTANTS_CALIBRATED, {}
    try:
        for calibrated in (False, True):
            ps.MEMORY_CONSTANTS_CALIBRATED = calibrated
            for option in ('--print-amendment', '--print-clarification'):
                stream = io.StringIO()
                with contextlib.redirect_stdout(stream):
                    code = ps.main([option])
                printed[(calibrated, option)] = (code, stream.getvalue())
    finally:
        ps.MEMORY_CONSTANTS_CALIBRATED = saved

    def without_time(text):
        return [line for line in text.splitlines() if not line.startswith('- UTC time: ')]
    check(all(printed[(False, option)][0] == 2 and 'memory_constants_not_calibrated' in printed[(False, option)][1]
              for option in ('--print-amendment', '--print-clarification')) and
          printed[(True, '--print-amendment')][0] == 0 and printed[(True, '--print-clarification')][0] == 0 and
          without_time(printed[(True, '--print-amendment')][1]) == without_time(entry) and
          printed[(True, '--print-clarification')][1] == block,
          'A texts: --print-amendment and --print-clarification refuse while the memory constants are placeholders and '
          'print exactly these texts once they are calibrated')


def a_interfaces(folder):
    """Cross-component contract with e2_plans.py (another component): a difference is a recorded failure."""
    import e2_plans
    readings = ps.E2P_READINGS
    digest = ps.readings_sha256()
    soft_check(getattr(e2_plans, 'OUTCOME_PARTLY', None) == ps.OUTCOME_PARTLY and
               getattr(e2_plans, 'E2_SECTION_HEADING', None) == ps.E2_SECTION_HEADING and
               ps.READINGS_TITLE in getattr(e2_plans, 'READINGS_TITLES', ()) and
               tuple(getattr(e2_plans, 'PLAN_SETS', ())) == ps.PLAN_SETS and
               dict(getattr(e2_plans, 'ARM_FOLDER', {})) == ps.ARM_FOLDER,
               'A contract: e2_plans.OUTCOME_PARTLY, E2_SECTION_HEADING, READINGS_TITLES, PLAN_SETS and ARM_FOLDER equal '
               'the constants of predict_states.py')
    soft_check(e2_plans.readings_sha256(readings) == digest and
               e2_plans.reading_lines(readings) == [ps.reading_line(entry) for entry in readings],
               'A contract: e2_plans.readings_sha256 and reading_lines give the E2-P SHA-256 and reading lines')
    soft_check(('scripts/revision_2026_12/predict_states.py', 'E2P_READINGS') in e2_plans.READINGS_SOURCES and
               digest in e2_plans.known_readings_digests(REPOSITORY),
               'A contract: e2_plans.known_readings_digests reads E2P_READINGS from the syntax tree of predict_states.py')
    deviations = (REPOSITORY/ps.DEVIATIONS).read_text(encoding='utf-8')
    recorded = ps.amendment_recorded_locally(deviations)
    if recorded is not None:
        # Once DEVIATIONS.md records the readings, both components must find that entry in the real file; the
        # appended-entry contract below is then tested on the file without it.
        soft_check(e2_plans.amendment_recorded(deviations, readings, digest) == recorded,
                   f'A contract: e2_plans.amendment_recorded finds the recorded entry {recorded} of DEVIATIONS.md, as '
                   'predict_states does')
        deviations = deviations.replace(e2_plans.deviation_block(deviations, recorded), '', 1)
    entry = ps.amendment_entry(deviations, utc='2026-12-06T00:00:00Z')
    appended = deviations.rstrip('\n')+'\n\n'+entry
    expected = ps.amendment_recorded_locally(appended)
    soft_check(e2_plans.amendment_recorded(appended, readings, digest) == expected is not None,
               f'A contract: e2_plans.amendment_recorded(deviations+entry, E2P_READINGS, readings SHA-256) == {expected} '
               '(the single entry with the SHA-256 and every reading line verbatim, the multi-line readings E2P-R08, '
               'E2P-R09 and E2P-R10 included)')
    section = f'# Clarifications\n\n{ps.E2_SECTION_HEADING}\n\n{ps.clarification_block(appended)}\n---\n\n## Other\n'
    found = e2_plans.clarification_section(section)
    soft_check(found is not None and digest in found and '## Other' not in found,
               'A contract: e2_plans.clarification_section finds the E2 section with the E2-P block')
    signatures = {
        'cited_deviation': ['clone', 'identifier', 'after_utc', 'must_name', 'must_list_sha256', 'readings_digests'],
        'e2_freeze_state': ['clone', 'current', 'deviations'], 'd6_prerequisites': ['clone'],
        'other_revision_processes': ['listing', 'own_pid'], 'pushed': ['clone', 'relative'],
        'verify_plan_set': ['plan_set', 'roots_path']}
    differing = []
    for name, wanted in signatures.items():
        function = getattr(e2_plans, name, None)
        parameters = list(inspect.signature(function).parameters) if callable(function) else []
        if parameters[:len(wanted)] != wanted and not set(wanted) <= set(parameters):
            differing.append(name)
    soft_check(not differing, f'A contract: signatures of the e2_plans functions the launcher calls (differing: '
                              f'{differing})')
    listing = [{'pid': 99999, 'parent': 1, 'command': 'python -I -B scripts/revision_2026_12/predict_states.py --dry-run'},
               {'pid': 100000, 'parent': 99999, 'command': 'python -I -B scripts/revision_2026_12/predict_states.py '
                                                           '--worker'},
               {'pid': 100001, 'parent': 1, 'command': 'python '+FAKE_FOLDER+'scripts\\revision_2026_12\\run_e2.py'},
               {'pid': 100002, 'parent': 1, 'command': None},
               {'pid': 100003, 'parent': 1, 'command': 'python unrelated_tool.py'}]
    try:
        record, refusals = ps.host_process_gate(e2_plans, listing, 99999)
        names = [value['name'] for value in record['processes']]
        good = record['count'] == 2 and sorted(names) == sorted(['run_e2.py', 'command line not readable']) and \
            len(refusals) == 1 and bool(ps.public_text(record))
    except Exception as error:  # noqa: BLE001
        good = False
        print(f'host_process_gate with e2_plans: {type(error).__name__}: {error}', flush=True)
    soft_check(good, 'A contract: host_process_gate with e2_plans.other_revision_processes on a synthetic listing: this '
                     'launcher and its workers excluded, a revision launcher and an unreadable command line found')


def part_a(scratch):
    folder = scratch/'A'
    folder.mkdir(parents=True)
    a_ties_and_states()
    a_memory_model()
    a_headers(folder)
    a_geometry()
    a_concurrency()
    a_execution_fields(folder)
    a_memo()
    a_codes()
    a_parsers()
    a_work_plan()
    a_gates(folder)
    a_retry_selection(folder)
    a_scheduler(folder)
    a_texts()
    a_interfaces(folder)


# ---------------------------------------------------------------------------------------------
# Part B: worker level, one subprocess per engine
# ---------------------------------------------------------------------------------------------

PYRADIOMICS_CASES = (
    ('mr_1p25_1p37f', {'shape': (40, 40, 24), 'spacing': (1.25, 1.25, F137)}, 1, 'mr'),
    ('ct_0p8457_1p0', {'shape': (44, 44, 30), 'spacing': (F08457, F08457, 1.0), 'base': -300., 'integral': True}, 1, 'ct'),
    ('ct_0p78125_2p5', {'shape': (48, 48, 16), 'spacing': (0.78125, 0.78125, 2.5), 'base': -300., 'integral': True}, 1,
     'ct'),
    ('mr_label2', {'shape': (40, 40, 24), 'spacing': (1.25, 1.25, F137), 'labels': 2}, 2, 'mr'),
)
MIRP_CASES = (
    ('mr_1p25_1p37f', {'shape': (36, 36, 22), 'spacing': (1.25, 1.25, F137), 'base': 1500.}, 1, 'mr'),
    ('ct_0p78125_2p5', {'shape': (40, 40, 16), 'spacing': (0.78125, 0.78125, 2.5), 'base': -300., 'integral': True}, 1,
     'ct'),
    ('mr_label2', {'shape': (36, 36, 22), 'spacing': (1.25, 1.25, F137), 'base': 1500., 'labels': 2}, 2, 'mr'),
)
# Expected tie planes per axis ('>0' or an integer; 'grid' = every plane of the grid) for PyRadiomics.
EXPECTED_TIES = {
    ('mr_1p25_1p37f', 'identity_mr'): (0, 0, 0), ('mr_1p25_1p37f', 'linear_1p5_mr'): ('>0', '>0', 0),
    ('mr_1p25_1p37f', 'cubic_2_mr'): ('>0', '>0', 0), ('ct_0p8457_1p0', 'identity_ct'): (0, 0, 0),
    ('ct_0p8457_1p0', 'linear_1p5_ct'): (0, 0, 0), ('ct_0p8457_1p0', 'cubic_2_ct'): (0, 0, 'grid'),
    ('ct_0p78125_2p5', 'identity_ct'): (0, 0, 0), ('ct_0p78125_2p5', 'linear_1p5_ct'): (None, None, 0),
    ('ct_0p78125_2p5', 'cubic_2_ct'): (None, None, '>0'), ('mr_label2', 'identity_mr'): (0, 0, 0),
    ('mr_label2', 'linear_1p5_mr'): ('>0', '>0', 0), ('mr_label2', 'cubic_2_mr'): ('>0', '>0', 0),
}


def observed_states(report):
    return {value['checkpoint']: value['status'] for value in report['checkpoints']}


def predicted_states(prediction):
    return {value['checkpoint']: value['predicted_state'] for value in prediction['checkpoints']}


def compare_report(prediction, report, label):
    """Prediction against a RadAccord report: pair and checkpoint states, source frame, declarations, ROI counts."""
    from radaccord.evidence import config_digest
    check(predicted_states(prediction) == observed_states(report) and prediction['pair_state'] == report['status'],
          f'{label}: predicted {prediction["pair_state"]} {predicted_states(prediction)} = observed {report["status"]}')
    check(prediction['source']['frame_sha256'] == report['source']['frame_sha256'],
          f'{label}: the retained source frame equals the audit report source')
    declared = {value['declaration_key']: prediction['grids'][value['grid']]['declaration_sha256']
                for value in prediction['checkpoints'] if value['grid'] is not None}
    direct = all(config_digest(report['declarations'][value['declaration_key']]) == config_digest(value['declaration'])
                 for value in prediction['checkpoints'] if value.get('declaration') is not None)
    check(all(config_digest(report['declarations'][key]) == value for key, value in declared.items()) and direct,
          f'{label}: the declarations equal those of the audit report')
    counts = {value['checkpoint']: value for value in report['checkpoints']}
    roi_equal, intensity_bound = True, True
    for value in prediction['checkpoints']:
        observed = counts[value['checkpoint']]
        if value['basis'] == ps.BASIS_AMBIGUITY and 'ambiguous_roi_voxels' in observed:
            roi_equal &= observed['ambiguous_roi_voxels'] == value['ambiguous_roi_voxels']
            intensity_bound &= value['ambiguous_intensity_voxels'] <= observed['ambiguous_intensity_voxels']
    check(roi_equal and intensity_bound, f'{label}: ambiguous ROI counts equal the audit; source-only ambiguous '
                                         'intensity counts are within the audit counts')


def memo_ok(result):
    """Every grid of a completed prediction carries a verified memo record (calls = hits + entries)."""
    records = result.get('memo') or []
    grids = (result.get('prediction') or {}).get('grids') or []
    return len(records) == len(grids) and all(
        value['memo_verified'] is True and value['memo_calls'] == value['memo_hits']+value['memo_entries']
        for value in records) and all(grid.get('memo', {}).get('memo_verified') is True for grid in grids)


def part_b(engine, folder):
    harness, bounds = ps.import_worker_modules()
    import SimpleITK as sitk
    from radaccord.evidence import config_digest, frame_record
    flows = workflows()
    configs = {name: flow['configs'][engine] for name, flow in flows.items()}
    results = []
    if engine == 'pyradiomics':
        from radaccord.pyradiomics import audit_pyradiomics
        for name, spec, label, modality in PYRADIOMICS_CASES:
            for workflow in [flow for flow in flows if flow.endswith('_'+modality)]:
                pair = sitk_pair(spec)
                declared = ps.pyradiomics_declarations(pair, configs[workflow], label)
                result = ps.predict_declared(engine, declared, {'spacing': list(pair[0].GetSpacing())}, bounds)
                check(result['completed'] and memo_ok(result),
                      f'B pyradiomics {name} {workflow}: prediction completed; every grid analysed with a verified memo')
                prediction = result['prediction']
                report = audit_pyradiomics(sitk.Image(pair[0]), sitk.Image(pair[1]), config=deepcopy(configs[workflow]),
                                           label=label)['report']
                compare_report(prediction, report, f'B pyradiomics {name} {workflow}')
                reference = bounds.pyradiomics_source(*pair, label)
                check(frame_record(reference) == prediction['source'] and config_digest(
                    bounds.pyradiomics_declaration(reference, configs[workflow], label)) ==
                    prediction['grids'][0]['declaration_sha256'],
                      f'B pyradiomics {name} {workflow}: source and loaded_input declaration equal bounds.py')
                tie = prediction['tie_rule']
                rule = [axis['tie_planes_rule'] for axis in tie['axes']]
                marked = [axis['tie_planes_analyse'] for axis in tie['axes']]
                shape = prediction['grids'][0]['candidate_shape']
                expected = EXPECTED_TIES[(name, workflow)]
                matches = all(want is None or (want == '>0' and got > 0) or (want == 'grid' and got == size) or
                              (isinstance(want, int) and got == want) for want, got, size in zip(expected, rule, shape))
                ambiguous = prediction['grids'][0]['ambiguous_roi_voxels'] > 0
                consistent = tie['category'] == ps.tie_category(any(rule), ambiguous) and \
                    tie['agreement'] == (any(rule) == ambiguous)
                # Dense tie planes (every 5th plane or every plane) cut the ROI boundary of these sources, so the rule
                # and the full prediction must agree; a sparse plane (every 25th) may miss it and is reported as such.
                dense = any(want in ('>0', 'grid') for want in expected) or not any(rule)
                check(rule == marked and tie['tie_planes_equal_analyse'] and matches and consistent and
                      (tie['agreement'] or not dense) and tie['ratio_equals_declared_scale'],
                      f'B pyradiomics {name} {workflow}: tie-plane rule {rule} = analyse() {marked} (expected '
                      f'{list(expected)}), {tie["category"]}')
                results.append({'case': name, 'workflow': workflow, 'pair_state': prediction['pair_state'],
                                'observed': report['status'], 'tie_planes': rule,
                                'memo': [{key: value[key] for key in ('memo_calls', 'memo_hits', 'memo_entries')}
                                         for value in result['memo']]})
        # Integer-typed source: analyse() raises on nearest/linear grids; cubic is predicted and flagged.
        spec = {'shape': (36, 36, 22), 'spacing': (1.25, 1.25, F137), 'dtype': 'int16'}
        for workflow in ('identity_mr', 'linear_1p5_mr'):
            pair = sitk_pair(spec)
            declared = ps.pyradiomics_declarations(pair, configs[workflow], 1)
            try:
                ps.predict_declared(engine, declared, {'spacing': list(pair[0].GetSpacing())}, bounds)
                raised = None
            except ps.AnalyseFailure as error:
                raised = error.args[1]
            report = audit_pyradiomics(sitk.Image(pair[0]), sitk.Image(pair[1]), config=deepcopy(configs[workflow]))['report']
            check(raised is not None and ('TypeError' in raised or raised in ('UFuncTypeError', '_UFuncOutputCastingError')),
                  f'B pyradiomics int16 {workflow}: analyse() raises ({raised}); no prediction (audit: {report["status"]})')
        pair = sitk_pair(spec)
        declared = ps.pyradiomics_declarations(pair, configs['cubic_2_mr'], 1)
        result = ps.predict_declared(engine, declared, {'spacing': list(pair[0].GetSpacing())}, bounds)
        prediction = result['prediction']
        report = audit_pyradiomics(sitk.Image(pair[0]), sitk.Image(pair[1]), config=deepcopy(configs['cubic_2_mr']))['report']
        check('weighted_integer_output' in prediction['grids'][0]['abstention_flags'] and report['status'] == 'unavailable'
              and memo_ok(result), f'B pyradiomics int16 cubic: predicted {prediction["pair_state"]} with the flag '
                                   'weighted_integer_output; the audit abstains (unavailable), as the flag says')
        # Distinct image and mask grids: the adapter refuses the declaration.
        pair = sitk_pair({'shape': (36, 36, 22), 'spacing': (1.25, 1.25, F137), 'mask_origin_shift': .3})
        declared = ps.pyradiomics_declarations(pair, configs['linear_1p5_mr'], 1)
        prediction = ps.predict_declared(engine, declared, {'spacing': list(pair[0].GetSpacing())}, bounds)['prediction']
        check(declared['refused'] is not None and prediction['pair_state'] == 'unavailable' and
              prediction['declaration_status'] == 'refused_by_adapter' and
              all(value['basis'] == ps.BASIS_REFUSED for value in prediction['checkpoints']),
              'B pyradiomics distinct grids: declaration refused, every checkpoint predicted unavailable')
    else:
        from radaccord.mirp import audit_mirp
        for name, spec, label, modality in MIRP_CASES:
            for workflow in [flow for flow in flows if flow.endswith('_'+modality)]:
                pair = sitk_pair(spec)
                declared = ps.mirp_declarations(pair, modality, 'synthetic_case', configs[workflow], label, harness)
                result = ps.predict_declared(engine, declared, {'spacing': list(pair[0].GetSpacing())}, bounds)
                check(result['completed'] and memo_ok(result),
                      f'B mirp {name} {workflow}: prediction completed; every grid analysed with a verified memo')
                prediction = result['prediction']
                objects = harness.mirp_objects(pair, modality, 'synthetic_case') if label == 1 else \
                    harness.mirp_label_objects(pair, modality, 'synthetic_case', label)
                report = audit_mirp(deepcopy(objects[0]), deepcopy(objects[1]), config=deepcopy(configs[workflow]))['report']
                compare_report(prediction, report, f'B mirp {name} {workflow}')
                if label == 1:
                    source, settings, retained = bounds.mirp_source(pair, modality, 'synthetic_case', configs[workflow])
                    check(frame_record(source) == prediction['source'] and config_digest(
                        bounds.mirp_declaration(source, settings, retained)) ==
                        prediction['grids'][0]['declaration_sha256'],
                          f'B mirp {name} {workflow}: source and declaration equal bounds.mirp_source and mirp_declaration')
                check(prediction['tie_rule'] is None, f'B mirp {name} {workflow}: no tie-plane rule for MIRP')
                results.append({'case': name, 'workflow': workflow, 'pair_state': prediction['pair_state'],
                                'observed': report['status'],
                                'memo': [{key: value[key] for key in ('memo_calls', 'memo_hits', 'memo_entries')}
                                         for value in result['memo']]})
        spec = {'shape': (36, 36, 22), 'spacing': (1.25, 1.25, F137), 'dtype': 'int16'}
        pair = sitk_pair(spec)
        declared = ps.mirp_declarations(pair, 'mr', 'synthetic_case', configs['identity_mr'], 1, harness)
        try:
            ps.predict_declared(engine, declared, {'spacing': list(pair[0].GetSpacing())}, bounds)
            raised = None
        except ps.AnalyseFailure as error:
            raised = error.args[1]
        objects = harness.mirp_objects(pair, 'mr', 'synthetic_case')
        report = audit_mirp(deepcopy(objects[0]), deepcopy(objects[1]), config=deepcopy(configs['identity_mr']))['report']
        check(raised is not None and report['status'] == 'satisfied',
              f'B mirp int16 identity: analyse() raises ({raised}), no prediction; the audit is satisfied')
        pair = sitk_pair(spec)
        declared = ps.mirp_declarations(pair, 'mr', 'synthetic_case', configs['linear_1p5_mr'], 1, harness)
        prediction = ps.predict_declared(engine, declared, {'spacing': list(pair[0].GetSpacing())}, bounds)['prediction']
        objects = harness.mirp_objects(pair, 'mr', 'synthetic_case')
        report = audit_mirp(deepcopy(objects[0]), deepcopy(objects[1]), config=deepcopy(configs['linear_1p5_mr']))['report']
        check(declared['refused'] is not None and prediction['pair_state'] == 'unavailable' == report['status'] and
              predicted_states(prediction) == observed_states(report),
              'B mirp int16 linear: declare_mirp refuses (integer processing); predicted unavailable = audit unavailable')
        pair = sitk_pair({'shape': (36, 36, 22), 'spacing': (1.25, 1.25, F137), 'mask_origin_shift': .3})
        for label in (1, 2):
            expect_error(lambda label=label: ps.mirp_declarations(pair, 'mr', 'synthetic_case', configs['linear_1p5_mr'],
                                                                  label, harness),
                         ps.NotConstructible, 'harness_input_construction_failed',
                         f'B mirp distinct grids, label {label}: the harness MIRP objects cannot be built')
    return {'cases': results}


# ---------------------------------------------------------------------------------------------
# Synthetic plan-set worlds (formats of e2_plans.py)
# ---------------------------------------------------------------------------------------------

def build_world(base, sources, sets, harness, interpreters):
    """Synthetic clone and REVPRIV with plan sets in the formats e2_plans.py writes; returns the world record. A plan
    with 'dimensions' gives its units the header_dimensions of their sources (as e2_plans.py does when it can read
    them); the other units have none."""
    import SimpleITK as sitk
    base = Path(base)
    clone, revpriv, data = base/'clone', base/'revpriv', base/'data'
    data.mkdir(parents=True)
    files = {}
    for name, spec in sources.items():
        image, mask = sitk_pair(spec)
        paths = {key: data/f'{name}_{key}.nii.gz' for key in ('image', 'mask')}
        sitk.WriteImage(image, str(paths['image']), True)
        sitk.WriteImage(mask, str(paths['mask']), True)
        files[name] = {**paths, 'image_sha256': sha(paths['image']), 'mask_sha256': sha(paths['mask']),
                       'shape': [int(value) for value in spec['shape']]}
    roots = {'schema': 'radaccord-revision-roots-1', 'protocol_id': ps.PROTOCOL_ID,
             'roots': {'CLONE': str(clone), 'REVPRIV': str(revpriv), 'PRIV': str(base/'priv'), 'UPG': str(base/'upg')},
             'environments': {name: str(path) for name, path in interpreters.items()},
             'visibility': 'synthetic self-test roots'}
    roots_path = base/'roots.json'
    roots_path.write_text(json.dumps(roots, indent=2)+'\n', encoding='utf-8')
    flows = workflows()
    environments = {engine: {'python': 'synthetic', 'packages': {engine: 'synthetic', 'numpy': 'synthetic',
                                                                 'SimpleITK': 'synthetic'}} for engine in ps.ENGINE_ENVIRONMENTS}
    plans = {}
    for plan_set, spec in sets.items():
        folder = f'{ps.RESULTS}/{ps.ARM_FOLDER[plan_set]}/plans'
        public, private_dir = clone/folder, revpriv/plan_set/'plans'
        public.mkdir(parents=True, exist_ok=True)
        private_dir.mkdir(parents=True, exist_ok=True)
        entries, private_plans, planned_total = [], [], 0
        for order, value in enumerate(spec['plans'], start=1):
            engine, plan_id = value['engine'], value['plan_id']
            settings = {'engine': engine, 'environment': ps.ENGINE_ENVIRONMENTS[engine], 'mode': 'coverage',
                        'timeout_seconds_per_pair': value.get('timeout', 300), 'roi_label': value.get('label', 1),
                        'max_concurrent_workers': 1 if value.get('serial') else 6, 'memory_cap_mib': ps.MEMORY_CAP_MIB}
            entry = {'plan_id': plan_id, 'order': order, 'engine': engine, 'collection': value['collection'],
                     'kind': value['kind'], 'roi_label': settings['roi_label'], 'context_mm': value.get('context'),
                     'run_settings': settings}
            if not value.get('created', True):
                entries.append({**entry, 'created': False})
                continue
            inputs, units, manifest = [], [], {}
            for rank, source in enumerate(value['inputs'], start=1):
                identity = value.get('ids', {}).get(source, f"{value['collection']}_{source}")
                record = files[source]
                image_sha = '0'*64 if source in value.get('wrong_hash', ()) else record['image_sha256']
                inputs.append({'id': identity, 'kind': 'image', 'modality': value['modality'], 'image_sha256': image_sha,
                               'mask_sha256': record['mask_sha256'], 'collection': value['collection'],
                               'selection_rank': rank})
                unit = {'input_id': identity, 'source_id': f"{value['collection']}_{source}",
                        'collection': value['collection'], 'selection_rank': rank, 'source_basename': f'{source}.nii.gz',
                        'extent': value['kind'], 'context_mm': value.get('context')}
                if value.get('dimensions'):
                    unit['header_dimensions'] = list(record['shape'])
                units.append(unit)
                manifest[identity] = {'image': str(record['image']), 'mask': str(record['mask'])}
            plan = {'schema_version': 'operational-benchmark-1', 'mode': 'coverage', 'repeats': 1,
                    'warmup_pairs_per_worker': 0, 'native_threads': 1,
                    'timeout_seconds_per_pair': settings['timeout_seconds_per_pair'], 'inputs': inputs,
                    'workflows': [{'id': name, 'modalities': deepcopy(flows[name]['modalities']),
                                   'configs': {engine: deepcopy(flows[name]['configs'][engine])}}
                                  for name in value['workflows']],
                    'revision': {'protocol_id': ps.PROTOCOL_ID, 'label': ps.LABEL, 'plan_set': plan_set,
                                 'plan_id': plan_id, 'engine': engine, 'collection': value['collection'],
                                 'kind': value['kind'], 'roi_label': settings['roi_label'], 'run_settings': settings,
                                 'units': units, 'flags': value.get('flags', [])}}
            harness.validate_plan(plan)
            slots = harness.planned_slots(plan, engine)
            plan_path, freeze_path = public/f'{plan_id}_plan.json', public/f'{plan_id}_freeze.json'
            plan_path.write_text(json.dumps(plan, indent=2, sort_keys=True)+'\n', encoding='utf-8')
            manifest_path = private_dir/f'{plan_id}_inputs.json'
            manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True)+'\n', encoding='utf-8')
            harness.create_freeze(plan_path, {engine: deepcopy(environments[engine])}, freeze_path,
                                  private_inputs=manifest_path)
            entries.append({**entry, 'created': True, 'plan': f'{folder}/{plan_id}_plan.json',
                            'plan_sha256': sha(plan_path), 'freeze': f'{folder}/{plan_id}_freeze.json',
                            'freeze_sha256': sha(freeze_path), 'harness_input_manifest_sha256': sha(manifest_path),
                            'planned_slots': len(slots)})
            private_plans.append({'plan_id': plan_id, 'harness_input_manifest': str(manifest_path),
                                  'harness_input_manifest_sha256': sha(manifest_path)})
            plans[plan_id] = {'plan_set': plan_set, 'plan': plan_path, 'freeze': freeze_path, 'manifest': manifest_path,
                              'engine': engine, 'label': settings['roi_label'], 'slots': slots}
            planned_total += len(slots)
        rows = deepcopy(spec.get('not_planned', []))
        for row in rows:
            row.setdefault('plan_set', plan_set)
        not_planned = {'schema': ps.SCHEMA_NOT_PLANNED, 'protocol_id': ps.PROTOCOL_ID, 'plan_set': plan_set, 'slots': rows}
        not_planned_file = f'{folder}/{plan_set}_not_planned.json'
        (clone/not_planned_file).write_text(json.dumps(not_planned, indent=2)+'\n', encoding='utf-8')
        states = [row['final_state'] for row in rows]
        index = {'schema': ps.SCHEMA_INDEX, 'protocol_id': ps.PROTOCOL_ID, 'label': ps.LABEL, 'plan_set': plan_set,
                 'status_label': spec.get('status_label'),
                 'not_planned_record': {'file': not_planned_file, 'sha256': sha(clone/not_planned_file)},
                 'denominators': {'intention_to_evaluate_pairs': planned_total+len(rows), 'planned_pairs': planned_total,
                                  'not_planned_pairs': len(rows), 'not_attempted_pairs': states.count('not_attempted'),
                                  'not_constructible_pairs': states.count('not_constructible')},
                 'plans': entries}
        index_path = public/f'{plan_set}_plan_index.json'
        index_path.write_text(json.dumps(index, indent=2)+'\n', encoding='utf-8')
        private = {'schema': ps.SCHEMA_PLANS_PRIVATE, 'protocol_id': ps.PROTOCOL_ID, 'plan_set': plan_set,
                   'public_index_sha256': sha(index_path), 'plans': private_plans}
        (private_dir/f'{plan_set}_plans_private.json').write_text(json.dumps(private, indent=2)+'\n', encoding='utf-8')
    absent = tuple(name for name in ps.PLAN_SETS if name not in sets)
    return {'base': base, 'clone': clone, 'revpriv': revpriv, 'roots': roots, 'roots_path': roots_path,
            'absent': absent, 'plans': plans, 'files': files, 'public': clone/ps.PREDICTIONS,
            'attempts': revpriv/'E2P', 'interpreters': interpreters}


def world_work_plan(world, harness, hooks=None):
    sets = ps.collect_plan_sets(world['roots'], world['clone'], verify=None, absent=world['absent'])
    items, carried = ps.enumerate_slots(sets, harness.planned_slots)
    return ps.build_work_plan('selftest', sets, items, carried, ps.code_identity(None), world['roots_path'],
                              sha(world['roots_path']), 1, hooks=hooks)


def not_planned_row(plan_id, engine, workflow, source, collection, state, rule, reason, code, label=1):
    return {'plan_id': plan_id, 'engine': engine, 'workflow': workflow, 'input_id': f'{collection}_{source}',
            'source_id': f'{collection}_{source}', 'collection': collection, 'selection_rank': 9,
            'source_basename': f'{source}.nii.gz', 'extent': 'synthetic', 'context_mm': None, 'roi_label': label,
            'final_state': state, 'reason': reason, 'rule': rule, 'reason_code': code, 'source_eligible': True,
            'flags': []}


MR = {'spacing': (1.25, 1.25, F137)}
SOURCES_C = {
    'synA1': {**MR, 'shape': (36, 36, 22)},
    'synA2': {**MR, 'shape': (36, 36, 22), 'dtype': 'int16', 'seed': 2},
    'synA3': {**MR, 'shape': (36, 36, 22), 'mask_origin_shift': .3, 'seed': 3},
    'synB1': {**MR, 'shape': (36, 36, 22), 'base': 1500., 'seed': 4},
    'synD1': {'shape': (44, 44, 30), 'spacing': (F08457, F08457, 1.0), 'base': -300., 'integral': True, 'seed': 5},
    'synD2': {'shape': (44, 44, 30), 'spacing': (F08457, F08457, 1.0), 'base': -300., 'integral': True, 'seed': 6},
    'synH1': {'shape': (34, 40, 30), 'spacing': (1.0, 1.0, 1.0), 'labels': 2, 'seed': 7},
    'synH2': {'shape': (34, 40, 30), 'spacing': (1.0, 1.0, 1.0), 'labels': 2, 'seed': 8},
}
MR3 = ['identity_mr', 'linear_1p5_mr', 'cubic_2_mr']
CT3 = ['identity_ct', 'linear_1p5_ct', 'cubic_2_ct']
SETS_C = {
    'E2a': {'plans': [
        {'plan_id': 'E2a_heart_pyradiomics', 'engine': 'pyradiomics', 'collection': 'Task02_Heart', 'modality': 'mr',
         'kind': 'full_volume', 'serial': True, 'timeout': 240, 'inputs': ['synA1', 'synA2'], 'workflows': ['identity_mr'],
         'ids': {'synA1': 'Task02_Heart_synA1_full', 'synA2': 'Task02_Heart_synA2_full'},
         'flags': [{'input_id': 'Task02_Heart_synA1_full', 'workflows': None, 'flag': 'synthetic exposure flag'}]},
        {'plan_id': 'E2a_heart_mirp', 'engine': 'mirp', 'collection': 'Task02_Heart', 'modality': 'mr',
         'kind': 'full_volume', 'serial': True, 'timeout': 240, 'inputs': ['synA1', 'synA3'], 'workflows': ['identity_mr'],
         'ids': {'synA1': 'Task02_Heart_synA1_full', 'synA3': 'Task02_Heart_synA3_full'}},
        {'plan_id': 'E2a_lung_mirp', 'engine': 'mirp', 'collection': 'Task06_Lung', 'modality': 'ct',
         'kind': 'full_volume', 'serial': True, 'created': False}],
        'not_planned': [not_planned_row('E2a_lung_mirp', 'mirp', 'identity_ct', 'synL9', 'Task06_Lung', 'not_attempted',
                                        'memory_rule_appendix_B4', 'not_attempted: predicted to exceed host memory', None)]},
    'E2b': {'plans': [
        {'plan_id': 'E2b_pyradiomics', 'engine': 'pyradiomics', 'collection': 'Task02_Heart', 'modality': 'mr',
         'kind': 'full_volume', 'serial': True, 'timeout': 240, 'inputs': ['synB1'],
         'workflows': ['linear_1p5_mr', 'cubic_2_mr']},
        {'plan_id': 'E2b_mirp', 'engine': 'mirp', 'collection': 'Task02_Heart', 'modality': 'mr', 'kind': 'full_volume',
         'serial': True, 'timeout': 240, 'inputs': ['synB1'], 'workflows': ['linear_1p5_mr', 'cubic_2_mr']}]},
    'E2d': {'plans': [
        {'plan_id': 'E2d_lung_pyradiomics', 'engine': 'pyradiomics', 'collection': 'Task06_Lung', 'modality': 'ct',
         'kind': 'crop', 'context': 10, 'timeout': 240, 'inputs': ['synD1', 'synD2'], 'workflows': CT3,
         'wrong_hash': ('synD2',), 'dimensions': True},
        {'plan_id': 'E2d_lung_mirp', 'engine': 'mirp', 'collection': 'Task06_Lung', 'modality': 'ct', 'kind': 'crop',
         'context': 10, 'timeout': 4, 'inputs': ['synD1'], 'workflows': ['identity_ct']},
        {'plan_id': 'E2d_heart_pyradiomics', 'engine': 'pyradiomics', 'collection': 'Task02_Heart', 'modality': 'mr',
         'kind': 'crop', 'context': 10, 'created': False},
        {'plan_id': 'E2d_heart_mirp', 'engine': 'mirp', 'collection': 'Task02_Heart', 'modality': 'mr', 'kind': 'crop',
         'context': 10, 'created': False}],
        'not_planned': [
            not_planned_row('E2d_heart_pyradiomics', 'pyradiomics', 'identity_mr', 'synX1', 'Task02_Heart', 'not_attempted',
                            'source_eligibility', 'not_attempted: ineligible (source_excluded)', 'source_excluded'),
            not_planned_row('E2d_heart_mirp', 'mirp', 'cubic_2_mr', 'synX2', 'Task02_Heart', 'not_constructible',
                            'preparation_failure', 'not_constructible: preparation failed '
                            '(preparation_or_verification_failed)', 'preparation_or_verification_failed')]},
    'E2e_hippocampus': {'status_label': DEVELOPMENT, 'plans': [
        {'plan_id': 'E2e_hippocampus_label1_pyradiomics', 'engine': 'pyradiomics', 'collection': 'Task04_Hippocampus',
         'modality': 'mr', 'kind': 'full_released_volume', 'label': 1, 'created': False},
        {'plan_id': 'E2e_hippocampus_label2_pyradiomics', 'engine': 'pyradiomics', 'collection': 'Task04_Hippocampus',
         'modality': 'mr', 'kind': 'full_released_volume', 'label': 2, 'timeout': 240, 'inputs': ['synH1', 'synH2'],
         'workflows': MR3},
        {'plan_id': 'E2e_hippocampus_label2_mirp', 'engine': 'mirp', 'collection': 'Task04_Hippocampus', 'modality': 'mr',
         'kind': 'full_released_volume', 'label': 2, 'timeout': 240, 'inputs': ['synH1'], 'workflows': MR3}],
        'not_planned': [not_planned_row('E2e_hippocampus_label1_pyradiomics', 'pyradiomics', flow, 'synH3',
                                        'Task04_Hippocampus', 'not_attempted', 'label_eligibility',
                                        'not_attempted: label ineligible (mask:foreground_fewer_than_8_voxels)',
                                        'mask:foreground_fewer_than_8_voxels') for flow in MR3]},
}
HOOKS_C = {'E2b_mirp:00001': {'watchdog_cap_mib': 60},
           'E2d_lung_mirp:00000': {'sleep_seconds': 30},
           'E2e_hippocampus_label2_pyradiomics:00001': {'crash_before_record': True},
           'E2e_hippocampus_label2_pyradiomics:00002': {'estimate_cap_mib': 1},
           'E2e_hippocampus_label2_mirp:00002': {'memo_mutate_input': True}}
EXPECTED_C = {
    'E2a_heart_pyradiomics:00000': ('completed', None), 'E2a_heart_pyradiomics:00001': ('failed', 'analyse_raised'),
    'E2a_heart_mirp:00000': ('completed', None),
    'E2a_heart_mirp:00001': ('not_constructible', 'harness_input_construction_failed'),
    'E2b_pyradiomics:00000': ('completed', None), 'E2b_pyradiomics:00001': ('completed', None),
    'E2b_mirp:00000': ('completed', None), 'E2b_mirp:00001': ('failed', 'memory_cap'),
    'E2d_lung_pyradiomics:00000': ('completed', None), 'E2d_lung_pyradiomics:00001': ('completed', None),
    'E2d_lung_pyradiomics:00002': ('completed', None), 'E2d_lung_pyradiomics:00003': ('failed', 'input_hash_differs'),
    'E2d_lung_pyradiomics:00004': ('failed', 'input_hash_differs'),
    'E2d_lung_pyradiomics:00005': ('failed', 'input_hash_differs'), 'E2d_lung_mirp:00000': ('timeout', 'worker_timeout'),
    'E2e_hippocampus_label2_pyradiomics:00000': ('completed', None),
    'E2e_hippocampus_label2_pyradiomics:00001': ('started_without_record', 'worker_record_unavailable'),
    'E2e_hippocampus_label2_pyradiomics:00002': ('not_attempted', 'predicted_to_exceed_host_memory'),
    'E2e_hippocampus_label2_pyradiomics:00003': ('completed', None),
    'E2e_hippocampus_label2_pyradiomics:00004': ('completed', None),
    'E2e_hippocampus_label2_pyradiomics:00005': ('completed', None),
    'E2e_hippocampus_label2_mirp:00000': ('completed', None), 'E2e_hippocampus_label2_mirp:00001': ('completed', None),
    'E2e_hippocampus_label2_mirp:00002': ('failed', ps.MEMO_FAILED)}
# Pair states known from the geometry (others are compared with the harness only).
KNOWN_STATES_C = {'E2a_heart_pyradiomics:00000': 'satisfied', 'E2a_heart_mirp:00000': 'satisfied',
                  'E2b_pyradiomics:00000': 'unavailable', 'E2b_pyradiomics:00001': 'unavailable',
                  'E2d_lung_pyradiomics:00000': 'satisfied', 'E2d_lung_pyradiomics:00001': 'satisfied',
                  'E2d_lung_pyradiomics:00002': 'unavailable', 'E2e_hippocampus_label2_pyradiomics:00000': 'satisfied',
                  'E2e_hippocampus_label2_pyradiomics:00003': 'satisfied',
                  'E2e_hippocampus_label2_pyradiomics:00005': 'unavailable'}


def run_harness_worker(world, item, folder):
    """The revision harness, in worker mode, on the slot's own plan, freeze and private input manifest."""
    plan = world['plans'][item['plan_id']]
    result = folder/f"{item['index']:05d}.json"
    command = [str(world['interpreters'][item['environment']]), '-I', '-B', '-X', 'utf8', str(HERE/'revision_harness.py'),
               '--engine', item['engine'], '--plan', str(plan['plan']), '--freeze', str(plan['freeze']),
               '--private-inputs', str(plan['manifest']), '--worker-slot', str(item['slot']), '--worker-result',
               str(result)]
    if plan['label'] != 1:
        command += ['--label', str(plan['label'])]
    with (folder/f"{item['index']:05d}.log").open('wb') as log:
        process = subprocess.Popen(command, cwd=folder, env=child_env(), stdout=log, stderr=subprocess.STDOUT)
    return process, result


def flat_slots(predictions):
    """(planned slot entries: predicted, then unpredicted; carried not-planned entries) of predictions.json."""
    planned = [slot for plan in predictions['plans'].values() for slot in plan['slots']]+predictions['unpredicted_slots']
    return planned, predictions['not_planned_slots']


def sibling_interfaces(world, predictions):
    """predictions.json read by the E2 launcher (run_e2.check_predictions) and the E2 analysis (prediction_entries,
    parse_prediction, prediction_consistency), in their current versions (cross-component contract): a sibling module
    that cannot be imported, has another signature or refuses is a recorded failure, never a pass."""
    without = {}
    for slot in predictions['unpredicted_slots']:
        counts = without.setdefault(slot['plan_id'], {})
        counts[slot['final_state']] = counts.get(slot['final_state'], 0)+1
    expected = {}
    for name, plan in world['plans'].items():
        record = expected.setdefault(plan['plan_set'], {'plans': {}})
        record['plans'][name] = {'plan_sha256': sha(plan['plan']), 'freeze_sha256': sha(plan['freeze']),
                                 'harness_input_manifest_sha256': sha(plan['manifest']),
                                 'planned_slots': len(plan['slots']), 'slots': plan['slots']}
    for plan_set, record in expected.items():
        folder = world['clone']/ps.RESULTS/ps.ARM_FOLDER[plan_set]/'plans'
        index = json.loads((folder/f'{plan_set}_plan_index.json').read_text(encoding='utf-8'))
        record.update(index_sha256=sha(folder/f'{plan_set}_plan_index.json'),
                      not_planned_sha256=index['not_planned_record']['sha256'],
                      private_record_sha256=sha(world['revpriv']/plan_set/'plans'/f'{plan_set}_plans_private.json'))
    try:
        import run_e2
        problems, coverage = run_e2.check_predictions(predictions, expected, True)
        predicted = {name: len(plan['slots']) for name, plan in predictions['plans'].items()}
        accepted = not problems and all(
            coverage[name]['covered'] == len(plan['slots']) and coverage[name]['predicted'] == predicted[name] and
            coverage[name]['covered_without_prediction'] == dict(sorted(without.get(name, {}).items()))
            for name, plan in world['plans'].items())
        detail = f'problems: {problems[:3]}; {sum(predicted.values())} predicted and ' \
                 f'{len(predictions["unpredicted_slots"])} unpredicted planned slots covered'
    except Exception as error:  # noqa: BLE001
        accepted, detail = False, f'{type(error).__name__}: {error}'
    soft_check(accepted, f'C contract: run_e2.check_predictions(predictions, expected, True) accepts predictions.json '
                         f'({detail})')
    try:
        analysis = str(HERE/'analysis')
        if analysis not in sys.path:
            sys.path.insert(0, analysis)
        import e2_analysis
        # As the analysis builds it: every plan of every index, created or not.
        info = {}
        for plan_set in SETS_C:
            index = json.loads((world['clone']/ps.RESULTS/ps.ARM_FOLDER[plan_set]/'plans'/f'{plan_set}_plan_index.json')
                               .read_text(encoding='utf-8'))
            info.update({entry['plan_id']: {'plan_set': plan_set, 'engine': entry['engine'], 'roi_label': entry['roi_label']}
                         for entry in index['plans']})
        entries = e2_analysis.prediction_entries(predictions, info)
        parsed = [e2_analysis.parse_prediction(entry, info) for entry in entries]
        problems = [problem for entry, value in zip(entries, parsed) if value.get('kind', 'prediction') == 'prediction'
                    for problem in e2_analysis.prediction_consistency(entry['engine'], value)]
        count = sum(len(plan['slots']) for plan in predictions['plans'].values())
        kinds = [value.get('kind', 'prediction') for value in parsed]
        predicted_entries = [(entry, value) for entry, value, kind in zip(entries, parsed, kinds) if kind == 'prediction']
        accepted = kinds.count('prediction') == count and \
            all(entry.get('predicted_pair_state') == value['pair_state'] for entry, value in predicted_entries) and \
            all('predicted_pair_state' not in entry for entry, kind in zip(entries, kinds) if kind != 'prediction') and \
            not problems
        detail = f'{dict((kind, kinds.count(kind)) for kind in sorted(set(kinds)))}; problems: {problems[:3]}'
    except Exception as error:  # noqa: BLE001
        accepted, detail = False, f'{type(error).__name__}: {error}'
    soft_check(accepted, f'C contract: e2_analysis.prediction_entries, parse_prediction and prediction_consistency read '
                         f'every entry of predictions.json, each predicted slot as a prediction consistent with its own '
                         f'counts ({detail})')


def part_c(scratch, interpreters):
    harness, _ = ps.import_worker_modules()
    world = build_world(scratch/'C', SOURCES_C, SETS_C, harness, interpreters)
    check(len(world['plans']) == 8 and world['absent'] == ('E2c', 'E2c_full', 'E2e_prostate'),
          'C: synthetic world: 8 created plans with frozen-harness freezes, 3 plans not created, 3 absent plan sets')
    work_plan = world_work_plan(world, harness, HOOKS_C)
    items = work_plan['items']
    serial_reason = 'full_volume_or_context_series_without_header_dimensions'
    check(len(items) == 24 and len(work_plan['carried']) == 6 and [item['index'] for item in items] == list(range(24)) and
          all(item['serial'] == (item['plan_set'] in ('E2a', 'E2b')) for item in items) and
          all(item['memory_class']['reason'] == (serial_reason if item['plan_set'] in ('E2a', 'E2b') else 'pool')
              for item in items) and
          all(item['unit_header_dimensions'] == world['files'][item['source_basename'].split('.')[0]]['shape']
              for item in items if item['plan_id'] == 'E2d_lung_pyradiomics') and
          work_plan['execution']['start_order'] == ps.start_order(items) and
          all(not item['source_header_errors'] and item['source_header']['image']['datatype_name'] in ('float32', 'int16')
              for item in items),
          'C: work plan: 24 work items, 6 carried not-planned slots; E2a and E2b (plan serial, no header dimensions) '
          'serial, the others in the pool; header data types read; the start order of E2P-R08')
    check(all(item['roi_label'] == 2 for item in items if item['plan_set'] == 'E2e_hippocampus') and
          all(item['status_label'] == DEVELOPMENT for item in items if item['plan_set'] == 'E2e_hippocampus')
          and next(item for item in items if item['item'] == 'E2a_heart_pyradiomics:00000')['flags'] ==
          ['synthetic exposure flag'], 'C: ROI label 2, status label and Section 3 flags carried into the work items')
    attempt, earlier = ps.attempt_plan(world['attempts'], work_plan, None)
    check(attempt == 1 and earlier == [], 'C: first attempt')
    started = time.perf_counter()
    code, record = ps.execute_attempt(work_plan, world['attempts'], attempt, interpreters, harness, max_workers=2,
                                      preflight_public={'selftest': True}, earlier=earlier, technical_retry=None,
                                      public_path=world['public'], log=quiet)
    check(code == 0 and record['status'] == 'completed' and world['public'].is_file(),
          f'C: attempt completed in {time.perf_counter()-started:.0f} s; predictions.json written')
    text = world['public'].read_text(encoding='utf-8')
    predictions = json.loads(text)
    folder = world['attempts']/'attempt_1'
    check(not ps.PATH_PATTERN.search(text) and str(world['base']) not in text and
          str(world['base']).replace('\\', '/') not in text, 'C: predictions.json is path-free')
    check(predictions['schema'] == ps.SCHEMA_PREDICTIONS and predictions['label'] == ps.LABEL and
          predictions['protocol_id'] == ps.PROTOCOL_ID and predictions['mode'] == 'selftest' and
          predictions['experiment'] == 'E2-P' and predictions['protocol_section'] == '7.1' and
          not {'slots', 'predictions', 'plan_sets'} & set(predictions),
          'C: predictions.json schema, protocol, label (Section 0.2), experiment, mode and container keys')
    check(predictions['work_plan_sha256'] == sha(folder/'work_plan.json') == record['work_plan_sha256'] and
          record['predictions_sha256'] == sha(world['public']), 'C: work plan and predictions SHA-256 recorded')
    bound = json.loads((folder/'work_plan.json').read_text(encoding='utf-8'))['code']
    check(predictions['code'] == bound and bound['worker_code_sha256'] == ps.worker_code_sha256() and
          set(bound['run_code_sha256']) == {f'{ps.CODE_DIRECTORY}/{name}' for name in ps.RUN_CODE} and
          all(bound['run_code_sha256'][f'{ps.CODE_DIRECTORY}/{name}'] == bound['worker_code_sha256'][name]
              for name in ps.WORKER_CODE) and
          predictions['code']['analyse_text_sha256'] == ps.ANALYSE_TEXT_SHA256 and
          predictions['readings']['sha256'] == ps.readings_sha256(), 'C: code, Appendix A and readings SHA-256 values')
    records = predictions['plan_set_records']
    check(all(records[name]['status'] == 'absent' for name in world['absent']) and
          all(records[name]['index_sha256'] == sha(world['clone']/records[name]['index']) and
              records[name]['not_planned_sha256'] == sha(world['clone']/records[name]['not_planned_record']) and
              all(plan['plan_sha256'] == sha(world['clone']/plan['plan']) for plan in records[name]['plans'])
              for name in SETS_C), 'C: plan-set records bind index, not-planned record and plan SHA-256; absent sets listed')
    check(set(predictions['plans']) == set(world['plans']) and all(
        predictions['plans'][name]['plan_sha256'] == sha(plan['plan']) and
        predictions['plans'][name]['planned_slots'] == len(plan['slots']) for name, plan in world['plans'].items()),
          'C: one plans entry per created plan, with its plan SHA-256 and planned-slot count')
    planned, carried = flat_slots(predictions)
    by_item = {slot['item']: slot for slot in planned}
    check(predictions['denominators'] == {'slots': 30, 'planned_slots': 24, 'predicted_slots': 14,
                                          'unpredicted_planned_slots': 10, 'not_planned_slots': 6} and
          len(planned) == 24 and len(carried) == 6, 'C: denominators: 30 slots, 24 planned (14 predicted), 6 carried')
    descriptor_ok = all(slot[key] == world['plans'][slot['plan_id']]['slots'][slot['slot']][key]
                        for slot in planned for key in ps.DESCRIPTOR_FIELDS)
    check(descriptor_ok and all(set(ps.SLOT_FIELDS) <= set(slot) for slot in planned),
          'C: every planned slot entry carries the eleven harness descriptor fields of its plan slot and the public slot '
          'fields (time limit, memory class, plan concurrency)')
    for name, (state, reason) in EXPECTED_C.items():
        slot = by_item[name]
        check(slot['final_state'] == state and slot['reason_code'] == reason and
              ('predicted_pair_state' in slot) == (state == 'completed'),
              f'C: {name}: {state}' + (f' ({reason})' if reason else ''))
    for name, state in KNOWN_STATES_C.items():
        check(by_item[name]['predicted_pair_state'] == state, f'C: {name}: predicted {state} as the geometry implies')
    check(sorted(slot['final_state'] for slot in carried) == ['not_attempted']*5+['not_constructible'] and
          all('predicted_pair_state' not in slot and slot['carried_over']['record'].endswith('_not_planned.json')
              for slot in carried) and
          all(slot['status_label'] == DEVELOPMENT for slot in carried if slot['plan_set'] == 'E2e_hippocampus'),
          'C: carried slots keep their final state, reason and status label, without prediction')
    analyse = by_item['E2a_heart_pyradiomics:00001']
    check(analyse['analyse_failure'] == {'grid': 0, 'exception_type': analyse['exception_type']} and
          ('TypeError' in str(analyse['exception_type']) or 'Casting' in str(analyse['exception_type'])) and
          analyse['source_header']['image']['datatype_name'] == 'int16' and analyse['source_header']['image']['integer_type'],
          f'C: integer-typed source: analyse() raised {analyse["exception_type"]} on the loaded_input grid; the header '
          'data type is recorded')
    memo_failure = by_item['E2e_hippocampus_label2_mirp:00002']
    check(memo_failure['memo_failure'] == {'grid': 0} and memo_failure['memo'][-1]['memo_verified'] is False and
          memo_failure['prediction'] is None, 'C: an input changed after its memoized call fails the verification '
                                              '(memo_verification_failed), without prediction')
    check(by_item['E2b_mirp:00001']['memory']['watchdog_peak_mib'] > 60,
          'C: the runtime watchdog terminated the worker above its cap (memory_cap)')
    check(by_item['E2e_hippocampus_label2_pyradiomics:00002']['memory']['estimated_peak_mib'] > 1,
          'C: the memory estimate refused a slot above its cap (not_attempted)')
    summary = predictions['final_states_by_plan_set']
    check(sum(sum(value.values()) for value in summary.values()) == 30 and summary['E2d']['timeout'] == 1 and
          summary['E2e_hippocampus']['started_without_record'] == 1 and summary['E2e_hippocampus']['failed'] == 1,
          'C: final-state summary covers every slot')
    groups = predictions['pair_state_summary']
    check(sum(group['slots'] for group in groups) == 30 and
          sum(group['predicted_satisfied']+group['predicted_indeterminate']+group['predicted_unavailable']
              for group in groups) == 14, 'C: pair-state summary covers every slot')
    predicted = [slot for slot in planned if 'predicted_pair_state' in slot]
    pyradiomics = [slot for slot in predicted if slot['engine'] == 'pyradiomics']
    check(sum(entry['slots'] for entry in predictions['secondary_tie_rule']) == len(pyradiomics) and
          all(entry['agree'] == entry['slots'] == entry['tie_planes_equal_analyse']
              for entry in predictions['secondary_tie_rule']),
          f'C: secondary tie-plane rule agrees with the full prediction in all {len(pyradiomics)} PyRadiomics slots')
    check(all(isinstance(value['declaration'], dict) and 'index_map' in value['declaration']
              for slot in predicted for value in slot['prediction']['checkpoints'] if value['basis'] != ps.BASIS_REFUSED)
          and all(slot['predicted_pair_state'] == slot['prediction']['pair_state'] for slot in predicted) and
          all(slot['prediction'] is None for slot in predictions['unpredicted_slots']),
          'C: every predicted checkpoint carries its declaration; entry and nested pair states agree; unpredicted '
          'entries carry no prediction')
    check(all(slot['memo'] and all(value['memo_verified'] is True for value in slot['memo']) and
              all(grid['memo']['memo_verified'] is True for grid in slot['prediction']['grids'])
              for slot in predicted if slot['prediction']['grids']),
          'C: every grid of every predicted slot carries a verified memo record')
    check(all(slot['memory']['watchdog_peak_mib'] <= slot['memory']['estimated_peak_mib'] for slot in predicted),
          'C: in every completed slot the watchdog peak working set is at most the memory estimate')
    check(all(slot['concurrency']['workers_max'] == 1 for slot in planned if slot['serial'] and slot['concurrency']) and
          all(1 <= slot['concurrency']['workers_max'] <= 2 for slot in planned if slot['concurrency']),
          'C: serial slots ran alone; pool slots with at most 2 workers (--workers 2), recorded per slot')
    run = json.loads((folder/'run_record.json').read_text(encoding='utf-8'))
    journal = ps.read_journal(folder/'journal.jsonl')
    check(run['status'] == 'completed' and len(journal) == 24 and run['stray_files_in_worker_folder'] == [] and
          predictions['run']['job_object']['kill_on_launcher_exit'] and predictions['attempts'][0]['status'] == 'completed',
          'C: private run record, journal of 24 final states, no stray file, workers in a kill-on-close job')
    sibling_interfaces(world, predictions)
    # The revision harness itself, on the same plans, freezes and manifests.
    targets = [item for item in items if 'predicted_pair_state' in by_item[item['item']] or
               item['item'] in ('E2a_heart_pyradiomics:00001', 'E2a_heart_mirp:00001', 'E2d_lung_pyradiomics:00003')]
    harness_folder = scratch/'C'/'harness_runs'
    harness_folder.mkdir()
    pending, running, outcomes = list(targets), [], {}
    while pending or running:
        while pending and len(running) < 2:
            item = pending.pop(0)
            running.append((item,)+run_harness_worker(world, item, harness_folder))
        time.sleep(.5)
        for entry in list(running):
            item, process, result = entry
            if process.poll() is not None:
                running.remove(entry)
                outcomes[item['item']] = json.loads(result.read_text(encoding='utf-8')) if result.is_file() else None
    for item in targets:
        slot, observed = by_item[item['item']], outcomes[item['item']]
        if item['item'] == 'E2a_heart_pyradiomics:00001':
            check(observed and observed.get('completed') and observed['report']['status'] == 'satisfied',
                  'C harness: integer-typed identity slot is satisfied in the harness; E2-P has no prediction there '
                  '(analyse() limitation)')
        elif item['item'] in ('E2a_heart_mirp:00001', 'E2d_lung_pyradiomics:00003'):
            check(observed and observed.get('completed') is False and observed.get('reason_code') == 'benchmark_worker_failed',
                  f"C harness: {item['item']}: the harness slot fails before extraction, as E2-P recorded "
                  f"({slot['final_state']})")
        else:
            check(observed is not None and observed.get('completed'), f"C harness: {item['item']}: harness pair completed")
            compare_report(slot['prediction'], observed['report'], f"C harness {item['item']}")
            check(observed.get('revision_label', 1) == item['roi_label'],
                  f"C harness {item['item']}: harness run with ROI label {item['roi_label']}")


# ---------------------------------------------------------------------------------------------
# Part D: interruption and technical retry
# ---------------------------------------------------------------------------------------------

SETS_D = {'E2d': {'plans': [
    {'plan_id': 'E2d_lung_pyradiomics', 'engine': 'pyradiomics', 'collection': 'Task06_Lung', 'modality': 'ct',
     'kind': 'crop', 'context': 10, 'timeout': 300, 'inputs': ['synD1'], 'workflows': CT3}]}}


def process_alive(pid):
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    code = wintypes.DWORD()
    kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    alive = bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
    kernel.CloseHandle(handle)
    return alive


def terminate_pid(pid):
    """Terminates a process this self-test started itself (its own Part D launcher)."""
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    handle = kernel.OpenProcess(0x0001 | 0x100000, False, pid)  # PROCESS_TERMINATE | SYNCHRONIZE
    if not handle:
        return False
    kernel.TerminateProcess(handle, 1)
    kernel.WaitForSingleObject(handle, 10000)
    kernel.CloseHandle(handle)
    return True


def driver(config_path):
    """Launcher process of Part D (killed by the self-test while its first worker runs)."""
    config = json.loads(Path(config_path).read_text(encoding='utf-8'))
    harness, _ = ps.import_worker_modules()
    world = {'roots': json.loads(Path(config['roots']).read_text(encoding='utf-8')), 'clone': Path(config['clone']),
             'absent': tuple(config['absent']), 'roots_path': Path(config['roots'])}
    work_plan = world_work_plan(world, harness)
    interpreters = {name: Path(path) for name, path in config['interpreters'].items()}
    attempt, earlier = ps.attempt_plan(config['base'], work_plan, None)
    ps.execute_attempt(work_plan, config['base'], attempt, interpreters, harness, max_workers=1,
                       preflight_public=None, earlier=earlier, technical_retry=None, public_path=Path(config['public']))


def part_d(scratch, interpreters):
    harness, _ = ps.import_worker_modules()
    world = build_world(scratch/'D', {'synD1': SOURCES_C['synD1']}, SETS_D, harness, interpreters)
    config = scratch/'D'/'driver.json'
    config.write_text(json.dumps({'roots': str(world['roots_path']), 'clone': str(world['clone']),
                                  'absent': list(world['absent']), 'base': str(world['attempts']),
                                  'public': str(world['public']),
                                  'interpreters': {name: str(path) for name, path in interpreters.items()}})+'\n',
                      encoding='utf-8')
    log = (scratch/'D'/'driver.log').open('wb')
    process = subprocess.Popen([str(interpreters['ENV_PYR']), '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()),
                                '--driver', str(config)], cwd=scratch/'D', env=child_env(), stdout=log,
                               stderr=subprocess.STDOUT)
    starts = world['attempts']/'attempt_1'/'attempt_starts.jsonl'
    deadline = time.perf_counter()+120
    while time.perf_counter() < deadline and process.poll() is None and \
            not (starts.is_file() and '"launch"' in starts.read_text(encoding='utf-8')):
        time.sleep(.2)
    check(process.poll() is None and starts.is_file(),
          f'D: the launcher started its first worker (launcher exit code {process.poll()}; log D/driver.log)')
    watchdog = harness.MemoryWatchdog(ps.MEMORY_CAP_MIB)
    members, _, _ = watchdog.discover(process.pid, {})
    launcher = [value['pid'] for value in members.values() if value['depth'] == 1]
    workers = [value['pid'] for value in members.values() if value['depth'] >= 2]
    watchdog.close(members.values())
    check(len(launcher) == 1 and workers, f'D: launcher interpreter and {len(workers)} worker processes found')
    terminate_pid(launcher[0])
    process.wait(timeout=60)
    log.close()
    time.sleep(15)
    attempt = world['attempts']/'attempt_1'
    check(not any(process_alive(pid) for pid in workers), 'D: the running worker ended with the killed launcher (job object)')
    check(not list((attempt/'records').iterdir()) and not (attempt/'run_record.json').exists() and
          not world['public'].exists(), 'D: no worker record, run record or predictions.json after the interruption')
    work_plan = world_work_plan(world, harness)
    expect_error(lambda: ps.attempt_plan(world['attempts'], work_plan, None), ps.E2PError, 'technical retry',
                 'D: a new attempt without --technical-retry')
    expect_error(lambda: ps.attempt_plan(world['attempts'], work_plan, 'Host Restart'), ps.E2PError, 'reason code',
                 'D: a technical retry with an invalid reason code')
    other = deepcopy(work_plan)
    other['items'][0]['timeout_seconds'] = 999
    expect_error(lambda: ps.attempt_plan(world['attempts'], other, 'host_restart'), ps.E2PError, 'differs',
                 'D: a technical retry with another work plan')
    check(not (attempt/'run_record.json').exists(), 'D: refused retries wrote nothing')
    lock = ps.AttemptLock(world['attempts'])
    second = ps.AttemptLock(world['attempts'])
    check(lock.acquire() and not second.acquire(), 'D: the attempt lock is exclusive')
    try:
        number, earlier = ps.attempt_plan(world['attempts'], work_plan, 'host_restart')
        closed = json.loads((attempt/'run_record.json').read_text(encoding='utf-8'))
        check(number == 2 and len(earlier) == 1 and closed['status'] == 'interrupted' and
              closed['closed_out_before_attempt'] == 2,
              'D: the technical retry closes the first attempt out as interrupted and becomes attempt 2')
        code, record = ps.execute_attempt(work_plan, world['attempts'], number, interpreters, harness, max_workers=1,
                                          preflight_public=None, earlier=earlier, technical_retry='host_restart',
                                          public_path=world['public'], log=quiet)
    finally:
        lock.release()
    predictions = json.loads(world['public'].read_text(encoding='utf-8'))
    check(code == 0 and [entry['attempt'] for entry in predictions['attempts']] == [1, 2] and
          predictions['attempts'][0]['status'] == 'interrupted' and predictions['attempts'][1]['technical_retry'] ==
          'host_restart' and all(slot['final_state'] == 'completed' and slot['attempt'] == 2
                                 for slot in flat_slots(predictions)[0]) and record['items_run'] ==
          work_plan['execution']['start_order'],
          'D: the retry ran every unfinished item (all of them) in the start order; predictions.json reports both '
          'attempts')
    expect_error(lambda: ps.attempt_plan(world['attempts'], work_plan, 'host_restart'), ps.E2PError, 'not interrupted',
                 'D: no retry after a completed attempt')
    expect_error(lambda: ps.execute_attempt(work_plan, world['attempts'], 3, interpreters, harness, max_workers=1,
                                            preflight_public=None, earlier=[], technical_retry='x',
                                            public_path=world['public'], log=quiet),
                 ps.E2PError, 'written once', 'D: predictions.json is written once')
    check(not (world['attempts']/'attempt_3').exists(), 'D: the refused attempt created no folder')
    # A systemic gate failure stops a second world; its retry runs only the unstarted item (E2P-R08).
    other_world = build_world(scratch/'D2', {'synD1': SOURCES_C['synD1']}, SETS_D, harness, interpreters)
    order = world_work_plan(other_world, harness)['execution']['start_order']
    hooks = {order[1]: {'force_gate_failure': 'worker_gate_failed'}}
    work_plan = world_work_plan(other_world, harness, hooks)
    code, record = ps.execute_attempt(work_plan, other_world['attempts'], 1, interpreters, harness, max_workers=1,
                                      preflight_public=None, earlier=[], technical_retry=None,
                                      public_path=other_world['public'], log=quiet)
    journal = {entry['item']: entry for entry in ps.read_journal(other_world['attempts']/'attempt_1'/'journal.jsonl')}
    check(code == 3 and record['status'] == 'interrupted' and record['run']['launch_stop']['code'] == 'worker_gate_failed'
          and [journal[name]['final_state'] for name in order] == ['completed', 'failed', 'unstarted'] and
          journal[order[2]]['reason_code'] == ps.SYSTEMIC_STOP and not other_world['public'].exists(),
          'D2: a worker gate failure (self-test hook) stops the launch; the next item stays unstarted')
    work_plan = world_work_plan(other_world, harness, hooks)
    number, earlier = ps.attempt_plan(other_world['attempts'], work_plan, 'gate_failure_cleared')
    code, record = ps.execute_attempt(work_plan, other_world['attempts'], number, interpreters, harness, max_workers=1,
                                      preflight_public=None, earlier=earlier, technical_retry='gate_failure_cleared',
                                      public_path=other_world['public'], log=quiet)
    predictions = json.loads(other_world['public'].read_text(encoding='utf-8'))
    slots = {slot['item']: slot for slot in flat_slots(predictions)[0]}
    check(code == 0 and number == 2 and record['items_run'] == [order[2]] and
          (slots[order[0]]['final_state'], slots[order[0]]['attempt']) == ('completed', 1) and
          (slots[order[1]]['final_state'], slots[order[1]]['reason_code'], slots[order[1]]['attempt']) ==
          ('failed', 'worker_gate_failed', 1) and (slots[order[2]]['final_state'], slots[order[2]]['attempt']) ==
          ('completed', 2) and [entry['items_used'] for entry in predictions['attempts']] == [2, 1],
          'D2: the technical retry runs only the unstarted item and carries the two final entries of attempt 1')


# ---------------------------------------------------------------------------------------------
# Part E: memory model on larger sources
# ---------------------------------------------------------------------------------------------

SOURCES_E = {
    'synL1': {'shape': (160, 160, 140), 'spacing': (1.25, 1.25, F137), 'roi': .25, 'seed': 11},
    'synL2': {'shape': (170, 170, 100), 'spacing': (0.78125, 0.78125, 2.5), 'base': -300., 'integral': True, 'roi': .25,
              'seed': 12},
    'synL3': {'shape': (150, 150, 120), 'spacing': (1.25, 1.25, F137), 'base': 1500., 'roi': .25, 'seed': 13},
}
MODALITY_E = {'synL1': 'mr', 'synL2': 'ct', 'synL3': 'mr'}
SETS_E = {'E2c_full': {'plans': [
    {'plan_id': 'E2c_full_pyradiomics', 'engine': 'pyradiomics', 'collection': 'Task02_Heart', 'modality': 'mr',
     'kind': 'full_volume', 'serial': True, 'timeout': 900, 'inputs': ['synL1'], 'workflows': ['identity_mr', 'cubic_2_mr']},
    {'plan_id': 'E2c_full_mirp', 'engine': 'mirp', 'collection': 'Task06_Lung', 'modality': 'ct', 'kind': 'full_volume',
     'serial': True, 'timeout': 900, 'inputs': ['synL2'], 'workflows': ['linear_1p5_ct']},
    {'plan_id': 'E2c_full_mirp_mr', 'engine': 'mirp', 'collection': 'Task02_Heart', 'modality': 'mr',
     'kind': 'full_volume', 'serial': True, 'timeout': 900, 'inputs': ['synL3'], 'workflows': ['cubic_2_mr']}]}}


def part_e(scratch, interpreters):
    harness, _ = ps.import_worker_modules()
    world = build_world(scratch/'E', SOURCES_E, SETS_E, harness, interpreters)
    work_plan = world_work_plan(world, harness)
    code, record = ps.execute_attempt(work_plan, world['attempts'], 1, interpreters, harness, max_workers=1,
                                      preflight_public=None, earlier=[], technical_retry=None,
                                      public_path=world['public'], log=quiet)
    predictions = json.loads(world['public'].read_text(encoding='utf-8'))
    planned = flat_slots(predictions)[0]
    check(code == 0 and all(slot['final_state'] == 'completed' for slot in planned) and len(planned) == 4,
          'E: four large synthetic slots completed (serial)')
    folder = world['attempts']/'attempt_1'/'records'
    for slot in planned:
        worker = json.loads((folder/f"{slot['index']:05d}.json").read_text(encoding='utf-8'))
        memory = worker['memory']
        increment = memory['observed_peak_working_set_bytes']-memory['working_set_before_bytes']
        modelled = max(grid['modelled_bytes'] for grid in memory['grids'])
        features = memory['grids'][0]['features']
        check(slot['memory']['watchdog_peak_mib'] <= slot['memory']['estimated_peak_mib'] and
              increment <= modelled+64*2**20 and features['from_header'] and
              slot['memory']['header_estimate_mib'] >= slot['memory']['estimated_peak_mib'] and
              all(value['memo_verified'] is True for value in slot['memo']),
              f"E: {slot['engine']} {slot['workflow']} ({features['source_voxels']/1e6:.1f} Mvox): measured increment "
              f"{increment/2**20:.0f} MiB within the model {modelled/2**20:.0f} MiB (+64 MiB block allowance); watchdog "
              f"peak {slot['memory']['watchdog_peak_mib']:.0f} MiB <= estimate {slot['memory']['estimated_peak_mib']:.0f} "
              f"MiB <= header-only estimate {slot['memory']['header_estimate_mib']:.0f} MiB; memo verified")


# ---------------------------------------------------------------------------------------------
# Part F: e2_plans interface
# ---------------------------------------------------------------------------------------------

def part_f(scratch):
    import e2_plans
    import selftest_e2_plans as st
    real = e2_plans.Context(REPOSITORY)
    world = st.World(scratch/'F', real)
    for plan_set in e2_plans.PLAN_SETS:
        result = st.build(world, plan_set)
        check(result['summary']['written'], f'F: e2_plans.py generated {plan_set} in the synthetic world')
    roots = json.loads(world.roots.read_text(encoding='utf-8'))
    verified = []

    def verify(plan_set):
        verified.append(plan_set)
        return e2_plans.verify_plan_set(plan_set, world.roots, expected=world.expected)['summary']
    sets = ps.collect_plan_sets(roots, world.mirror, verify=verify)
    check(verified == list(ps.PLAN_SETS), 'F: every plan set verified with e2_plans.verify_plan_set before it is read')
    ctx = e2_plans.Context(world.mirror, world.expected)
    items, carried = ps.enumerate_slots(sets, ctx.harness['planned_slots'])
    check(items and all(not item['source_header_errors'] and item['header_features'] is not None for item in items),
          f'F: the NIfTI headers of all {len(items)} work items are read (image and mask)')
    units = {}
    for value in sets.values():
        for plan in value.get('plans') or []:
            for unit in plan['plan']['revision']['units']:
                units[(plan['entry']['plan_id'], unit['input_id'])] = unit
    recomputed = all(item['memory_class'] == ps.memory_class(
        math.prod(units[(item['plan_id'], item['input_id'])]['header_dimensions'])
        if units[(item['plan_id'], item['input_id'])].get('header_dimensions') else None,
        item['plan_serial'], item['header_estimate_mib']) for item in items)
    reasons = {}
    for item in items:
        key = (item['plan_set'], item['collection'], item['memory_class']['reason'])
        reasons[key] = reasons.get(key, 0)+1
    print('memory classes:', json.dumps({' '.join(key): value for key, value in sorted(reasons.items())}, indent=1),
          flush=True)
    full_heart = [item for item in items if item['plan_serial'] and item['collection'] == 'Task02_Heart' and
                  item['plan_set'] in ('E2a', 'E2b', 'E2c_full')]
    check(recomputed and full_heart and all(item['memory_class']['reason'] in ('pool', 'header_estimate_above_4096_mib')
                                            for item in full_heart),
          f'F: memory class of every item from the header dimensions of its plan unit and the header-only estimate; the '
          f'{len(full_heart)} Heart full-volume items run in the pool unless the 4,096 MiB guard applies')
    for plan_set, expect in st.EXPECT.items():
        planned = [item for item in items if item['plan_set'] == plan_set]
        kept = [row for row in carried if row['plan_set'] == plan_set]
        per_plan = {}
        for item in planned:
            per_plan[item['plan_id']] = per_plan.get(item['plan_id'], 0)+1
        check(per_plan == {key: value for key, value in expect['plans'].items() if value} and
              len(kept) == expect['not_planned'] and len(planned)+len(kept) == expect['intention'] and
              sum(row['carried_over']['final_state'] == 'not_constructible' for row in kept) == expect['not_constructible'],
              f'F: {plan_set}: {len(planned)} planned slots in {len(per_plan)} plans and {len(kept)} carried slots equal the '
              'generator counts')
        timeouts = {item['timeout_seconds'] for item in planned}
        plan_serial = {item['plan_serial'] for item in planned}
        full = plan_set in ('E2a', 'E2b', 'E2c', 'E2c_full')
        check((not planned) or (timeouts == ({ps.TIMEOUT_FULL_OR_CONTEXT_SECONDS} if full else {ps.TIMEOUT_OTHER_SECONDS})
                                and plan_serial == {full}),
              f'F: {plan_set}: plan time limit {sorted(timeouts)} s and plan serial flag {sorted(plan_serial)} from the '
              'plan run settings')
        if plan_set.startswith('E2e'):
            check(all(item['roi_label'] == int(item['plan_id'].split('_label')[1][0]) for item in planned),
                  f'F: {plan_set}: ROI label of every slot from its plan')
    flagged = all(sorted(item['flags']) == sorted(
        flag['flag'] for flag in e2_plans.FLAGS if flag['plan_set'] == item['plan_set'] and
        flag['input_id'] == item['input_id'] and flag['engine'] in (None, item['engine']) and
        (flag['workflows'] is None or item['workflow'] in flag['workflows'])) for item in items)
    check(flagged, f"F: the Section 3 flags reach exactly the matching work items "
                   f"({sum(bool(item['flags']) for item in items)} flagged)")
    work_plan = ps.build_work_plan('study', sets, items, carried, ps.code_identity(None), world.roots, sha(world.roots), 1)
    check(not ps.PATH_PATTERN.search(ps.public_text(work_plan['plan_set_records'])) and
          all(work_plan['plan_set_records'][name]['status'] == 'present' for name in ps.PLAN_SETS) and
          work_plan['execution']['start_order'] == ps.start_order(work_plan['items']),
          'F: a study work plan is built (plan time limits, every header read); plan-set records of all seven sets are '
          'present and path-free')
    census = ps.dry_run_summary(work_plan)
    consistent = True
    for plan_set in ps.PLAN_SETS:
        planned = [item for item in work_plan['items'] if item['plan_set'] == plan_set]
        value = census.get(plan_set, {})
        consistent &= value.get('planned_slots', 0) == len(planned) and \
            value.get('serial', 0)+value.get('pool', 0) == len(planned) and \
            value.get('pyradiomics', 0)+value.get('mirp', 0) == len(planned) and \
            sum((value.get('image_types') or {}).values()) == len(planned) and \
            value.get('carried_over', 0) == sum(row['plan_set'] == plan_set for row in work_plan['carried']) and \
            value.get('expected_analyse_raised', 0) == sum(ps.expected_analyse_raised(item) for item in planned)
    identity = [item for item in work_plan['items'] if item['workflow_interpolation'] == 'identity']
    decisions = {entry['item']: entry for entry in work_plan['memory_decisions_from_headers']}
    check(consistent and len(decisions) == len(identity) and
          all(decisions[item['item']]['attempted'] == item['header_attempted'] for item in identity),
          'F: dry-run census per plan set (slots, memory classes, engines, image data types, expected analyse_raised) '
          'and the identity-grid memory decisions from the headers are consistent')
    index = json.loads((world.mirror/ps.RESULTS/'E2a'/'plans'/'E2a_plan_index.json').read_text(encoding='utf-8'))
    tampered = world.mirror/index['plans'][0]['plan']
    original = tampered.read_bytes()
    try:
        tampered.write_bytes(original+b' ')
        expect_error(lambda: ps.collect_plan_sets(roots, world.mirror), ps.E2PError, 'differs from the index',
                     'F: a plan changed after its index')
    finally:
        tampered.write_bytes(original)
    expect_error(lambda: ps.collect_plan_sets(roots, world.mirror, absent=('E2a',)), ps.E2PError, 'named absent',
                 'F: a plan set named absent while its index exists')
    expect_error(lambda: ps.collect_plan_sets(roots, world.mirror, absent={'E2a': {'reason': None, 'deviation': 'D9'}}),
                 ps.E2PError, 'named absent', 'F: a plan set named with --absent-set E2a=D9 while its index exists')


# ---------------------------------------------------------------------------------------------
# Part G: command line and hygiene
# ---------------------------------------------------------------------------------------------

def part_g(scratch, interpreters):
    folder = scratch/'G'
    copy = folder/'copy'
    copy.mkdir(parents=True)
    shutil.copyfile(HERE/'predict_states.py', copy/'predict_states.py')
    process = subprocess.run([str(interpreters['ENV_PYR']), '-I', '-X', 'utf8', str(copy/'predict_states.py'),
                              '--print-amendment'], cwd=copy, env=child_env(), capture_output=True, text=True,
                             encoding='utf-8', timeout=120)
    check(process.returncode == 2 and 'interpreter_gate' in process.stdout and not list(copy.rglob('__pycache__')),
          'G: without -B the script refuses before importing anything (no bytecode written)')
    process = subprocess.run([str(interpreters['ENV_PYR']), '-I', '-B', '-X', 'utf8', str(HERE/'predict_states.py'),
                              '--print-clarification'], cwd=folder, env=child_env(), capture_output=True, text=True,
                             encoding='utf-8', timeout=120)
    if ps.MEMORY_CONSTANTS_CALIBRATED:
        check(process.returncode == 0 and process.stdout.startswith('**E2-P (scripts/revision_2026_12/predict_states.py)'),
              'G: --print-clarification prints the E2-P block (memory constants calibrated)')
    else:
        check(process.returncode == 2 and 'memory_constants_not_calibrated' in process.stdout,
              'G: --print-clarification refuses while the memory constants are placeholders')
    revpriv = folder/'revpriv'
    roots = {'schema': 'radaccord-revision-roots-1', 'roots': {'CLONE': str(folder/'clone'), 'REVPRIV': str(revpriv),
                                                               'PRIV': str(folder/'priv'), 'UPG': str(folder/'upg')},
             'environments': {name: str(path) for name, path in interpreters.items()}}
    roots_path = folder/'roots.json'
    roots_path.write_text(json.dumps(roots)+'\n', encoding='utf-8')
    process = subprocess.run([str(interpreters['ENV_PYR']), '-I', '-B', '-X', 'utf8', str(HERE/'predict_states.py'),
                              '--roots', str(roots_path), '--dry-run'], cwd=folder, env=child_env(), capture_output=True,
                             text=True, encoding='utf-8', timeout=300)
    refusals = list((revpriv/'E2P_refusals').glob('*.json'))
    check(process.returncode == 2 and 'roots manifest differs' in process.stdout and len(refusals) == 1 and
          not (revpriv/'E2P').exists(), 'G: a launch with a roots manifest not bound in the revision freeze is refused; '
                                        'the refusal is recorded in the synthetic REVPRIV only')
    # A study work plan run by a worker with synthetic roots fails the roots-manifest gate.
    harness, _ = ps.import_worker_modules()
    world = build_world(folder/'world', {'synD1': SOURCES_C['synD1']}, SETS_D, harness, interpreters)
    sets = ps.collect_plan_sets(world['roots'], world['clone'], absent=world['absent'])
    items, carried = ps.enumerate_slots(sets, harness.planned_slots)
    work_plan = ps.build_work_plan('study', sets, items[:1], carried, ps.code_identity(None), world['roots_path'],
                                   sha(world['roots_path']), 1)
    plan_path = folder/'study_work_plan.json'
    plan_path.write_text(json.dumps(work_plan)+'\n', encoding='utf-8')
    result = folder/'study_worker.json'
    for sha256, expected in (('0'*64, 'work_plan_sha256_differs'), (sha(plan_path), 'worker_gate_failed')):
        if result.exists():
            result.unlink()
        subprocess.run([str(interpreters['ENV_PYR']), '-I', '-B', '-X', 'utf8', str(HERE/'predict_states.py'), '--worker',
                        '--work-plan', str(plan_path), '--work-plan-sha256', sha256, '--item', items[0]['item'],
                        '--result', str(result)], cwd=folder, env=child_env(), capture_output=True, timeout=300)
        record = json.loads(result.read_text(encoding='utf-8'))
        check(record['completed'] is False and record['reason_code'] == expected and
              (expected != 'worker_gate_failed' or record['gates']['roots_manifest_sha256_frozen'] is False),
              f'G: a worker refuses a study work plan on synthetic roots: {expected}')
    check(not repository_files(lambda name: name == '__pycache__' or name.endswith('.pyc')),
          'G: no __pycache__ or .pyc in the repository')
    check(not (REPOSITORY/ps.RESULTS/'E2P').exists(), 'G: nothing written to results/revision_2026_12/E2P')


# ---------------------------------------------------------------------------------------------
# Part M: the memo of numerics._gradient_limits against plain analyse(), one subprocess per engine
# ---------------------------------------------------------------------------------------------

M_SMALL = {'shape': (36, 36, 22), 'spacing': (1.25, 1.25, F137), 'seed': 21}
M_TIMING = ('synL1', 'identity_mr', 0)     # 160 x 160 x 140 = 3.584 megavoxels; the identity grid is the whole volume
M_COVERAGE = {(kind, modality) for kind in ('identity', 'linear', 'bspline3') for modality in ('mr', 'ct')}


def number(value, digits=2):
    """A measured value for a check label ('n/a' when it is missing)."""
    return 'n/a' if not isinstance(value, (int, float)) else f'{value:.{digits}f}'


def engine_declarations(engine, pair, modality, config, harness, label=1):
    """The worker's declarations of one synthetic slot (pyradiomics_declarations or mirp_declarations)."""
    if engine == 'pyradiomics':
        return ps.pyradiomics_declarations(pair, config, label)
    return ps.mirp_declarations(pair, modality, 'synthetic_case', config, label, harness)


def distinct_grids(engine, declared):
    """[(declaration keys, declaration)] of the distinct grids of one slot, in the order predict_declared analyses them
    (checkpoint order, one grid per declaration digest)."""
    from radaccord.evidence import config_digest
    grids = []
    for _, key in ps.CHECKPOINTS[engine]:
        spec = declared['declarations'][key]
        digest = config_digest(spec)
        found = next((grid for grid in grids if grid[0] == digest), None)
        if found is None:
            grids.append((digest, [key], spec))
        elif key not in found[1]:
            found[1].append(key)
    return [(keys, spec) for _, keys, spec in grids]


def memo_equivalence(bounds, operators, numerics, source, spec, position):
    """One grid analysed by bounds.analyse() without the memo, then by predict_states.analyse_with_memo(). identical:
    p, A, F and meta equal (same(): arrays bit for bit, NaN equal to NaN), or the same exception type from both runs."""
    original = numerics._gradient_limits
    started = time.perf_counter()
    try:
        plain, plain_error = bounds.analyse(operators, numerics, source, deepcopy(spec)), None
    except Exception as error:  # noqa: BLE001  (compared with the exception of the memoized run)
        plain, plain_error = None, type(error).__name__
    plain_seconds = time.perf_counter()-started
    started = time.perf_counter()
    try:
        p, A, F, meta, memo = ps.analyse_with_memo(bounds, operators, numerics, source, deepcopy(spec), position)
        memoized, memo_error = (p, A, F, meta), None
    except ps.AnalyseFailure as error:
        memoized, memo, memo_error = None, None, error.args[1]
    except ps.MemoVerificationFailure as error:
        memoized, memo, memo_error = None, (list(error.args[1]) or [None])[-1], 'MemoVerificationFailure'
    memo_seconds = time.perf_counter()-started
    if plain_error is not None or memo_error is not None:
        identical = plain_error == memo_error
    else:
        identical = all(same(a, b) for a, b in zip(plain, memoized))
    parsed = (memoized or plain or ({},))[0]
    shape = parsed.get('candidate_shape')
    return {'identical': bool(identical), 'restored': numerics._gradient_limits is original,
            'plain_error': plain_error, 'memo_error': memo_error, 'plain_seconds': plain_seconds,
            'memo_seconds': memo_seconds, 'memo': memo, 'interpolation': parsed.get('interpolation'),
            'antialias_quantisation': parsed.get('antialias_quantisation'),
            'candidate_voxels': int(math.prod(int(value) for value in shape)) if shape is not None else None}


def m_timing(bounds, operators, numerics, source, spec, result):
    """Times of the 3.584-megavoxel identity grid: without the memo and with it end to end (memo_equivalence), and
    analyse() and verify() of one more memoized run timed apart."""
    with ps.gradient_limits_memo(numerics) as memo:
        started = time.perf_counter()
        output = bounds.analyse(operators, numerics, source, deepcopy(spec))
        analysed = time.perf_counter()
    del output
    gc.collect()
    checked = time.perf_counter()
    verified = memo.verify()
    finished = time.perf_counter()
    record = memo.record()
    memo.release()
    analyse_seconds, verify_seconds = analysed-started, finished-checked
    return {'source_voxels': int(source.data.size), 'candidate_voxels': result['candidate_voxels'],
            'plain_seconds': result['plain_seconds'], 'memo_end_to_end_seconds': result['memo_seconds'],
            'memo_analyse_seconds': analyse_seconds, 'verify_seconds': verify_seconds, 'verified': verified,
            'ratio_analyse': result['plain_seconds']/analyse_seconds if analyse_seconds > 0 else None,
            'ratio_end_to_end': result['plain_seconds']/result['memo_seconds'] if result['memo_seconds'] > 0 else None,
            'memo': record}


def memo_label(memo):
    memo = memo or {}
    return f'{memo.get("memo_calls")} calls, {memo.get("memo_hits")} hits, {memo.get("memo_entries")} entries'


def memo_consistent(memo):
    memo = memo or {}
    return memo.get('memo_verified') is True and memo.get('memo_calls') == memo.get('memo_hits', 0)+memo.get(
        'memo_entries', 0)


def part_m(engine, folder):
    harness, bounds = ps.import_worker_modules()
    import SimpleITK as sitk
    from radaccord import numerics, operators
    original, original_interval = numerics._gradient_limits, numerics._image_interval
    configs = {name: flow['configs'][engine] for name, flow in workflows().items()}
    # Small grid: identical results; an exception inside analyse(); the context manager; nesting; a mutated input; an
    # integer-typed source.
    declared = engine_declarations(engine, sitk_pair(M_SMALL), 'mr', configs['linear_1p5_mr'], harness)
    _, spec = distinct_grids(engine, declared)[0]
    source = declared['source']
    result = memo_equivalence(bounds, operators, numerics, source, spec, 0)
    small = {key: result[key] for key in ('identical', 'restored', 'memo', 'plain_seconds', 'memo_seconds')}
    check(result['identical'] and result['restored'] and memo_consistent(result['memo']),
          f'M {engine} small linear grid: p, A, F and meta identical without and with the memo '
          f'({memo_label(result["memo"])}; verified); numerics._gradient_limits restored')
    seen = []

    def failing(*arguments, **keywords):
        seen.append(isinstance(numerics._gradient_limits, ps.GradientLimitsMemo))
        original_interval(*arguments, **keywords)
        raise InjectedFailure('injected inside analyse()')
    numerics._image_interval = failing
    try:
        ps.analyse_with_memo(bounds, operators, numerics, source, deepcopy(spec), 4)
        outcome = None
    except ps.AnalyseFailure as error:
        outcome = tuple(error.args)
    finally:
        numerics._image_interval = original_interval
    check(outcome == (4, 'InjectedFailure') and seen == [True] and numerics._gradient_limits is original and
          numerics._image_interval is original_interval,
          f'M {engine}: an exception raised inside analyse() while the memo is active ends as AnalyseFailure(4, '
          'InjectedFailure); numerics._gradient_limits is the original helper again')
    nested = None
    try:
        with ps.gradient_limits_memo(numerics):
            nested = raises(lambda: ps.gradient_limits_memo(numerics).__enter__(), RuntimeError, 'already active')
            raise InjectedFailure('raised inside the block')
    except InjectedFailure:
        pass
    check(nested is True and numerics._gradient_limits is original,
          f'M {engine}: a nested memo is refused; the helper is restored after an exception inside the block')
    # The test hook changes the first memoized input in place, so it gets a source of its own.
    mutated = engine_declarations(engine, sitk_pair(M_SMALL), 'mr', configs['linear_1p5_mr'], harness)
    try:
        ps.analyse_with_memo(bounds, operators, numerics, mutated['source'], deepcopy(distinct_grids(engine, mutated)[0][1]),
                             2, {'memo_mutate_input': True})
        failure = None
    except ps.MemoVerificationFailure as error:
        failure = error.args
    check(failure is not None and failure[0] == 2 and failure[1][-1]['memo_verified'] is False and
          numerics._gradient_limits is original,
          f'M {engine}: an input changed between the memoized call and verify() fails the verification '
          '(MemoVerificationFailure on grid 2); the helper is restored')
    integer = engine_declarations(engine, sitk_pair(dict(M_SMALL, dtype='int16')), 'mr', configs['identity_mr'], harness)
    result = memo_equivalence(bounds, operators, numerics, integer['source'], distinct_grids(engine, integer)[0][1], 0)
    small['integer_exception'] = result['plain_error']
    check(result['plain_error'] is not None and result['identical'] and result['restored'],
          f'M {engine}: an integer-typed source makes analyse() raise the same exception without and with the memo '
          f'({result["plain_error"]})')
    del declared, source, mutated, integer
    gc.collect()
    # Every distinct grid of the Part E sources, every workflow of their modality.
    grids, header_bounds, timing = [], [], None
    for name, spec in SOURCES_E.items():
        modality = MODALITY_E[name]
        pair = sitk_pair(spec)
        image_path = folder/f'{engine}_{name}_image.nii'
        sitk.WriteImage(pair[0], str(image_path))
        header = ps.nifti_header(image_path)
        image_path.unlink()
        for workflow in [flow for flow in configs if flow.endswith('_'+modality)]:
            config = configs[workflow]
            kind = ps.workflow_geometry(engine, config)[0]
            declared = engine_declarations(engine, pair, modality, config, harness)
            check(declared['declarations'] is not None, f'M {engine} {name} {workflow}: declarations derived')
            slot_grids = distinct_grids(engine, declared)
            source = declared['source']
            features = [ps.memory_features(operators, source, grid_spec, header) for _, grid_spec in slot_grids]
            bound = ps.header_grid_features(engine, config, modality, header)
            from_header = ps.memory_estimate(engine, [bound])['estimated_peak_bytes']
            from_declarations = ps.memory_estimate(engine, features)['estimated_peak_bytes']
            largest = max(value['candidate_voxels'] for value in features)
            check(all(value['source_voxels'] == bound['source_voxels'] for value in features) and
                  bound['candidate_voxels'] >= largest and
                  (kind != 'identity' or bound['candidate_voxels'] == features[0]['candidate_voxels']) and
                  from_header >= from_declarations,
                  f'M {engine} {name} {workflow}: the header-only grid bounds every declared grid '
                  f'({bound["candidate_voxels"]} >= {largest} candidate voxels) and its estimate '
                  f'{from_header/2**20:.0f} MiB >= {from_declarations/2**20:.0f} MiB')
            header_bounds.append({'source': name, 'workflow': workflow, 'header_candidate_voxels': bound['candidate_voxels'],
                                  'declared_candidate_voxels': [value['candidate_voxels'] for value in features],
                                  'header_estimate_bytes': from_header, 'declared_estimate_bytes': from_declarations})
            for position, (keys, grid_spec) in enumerate(slot_grids):
                result = memo_equivalence(bounds, operators, numerics, source, grid_spec, position)
                quantised = ', nearest-even' if result['antialias_quantisation'] == 'nearest_even' else ''
                check(result['identical'] and result['restored'] and result['memo_error'] is None and
                      memo_consistent(result['memo']),
                      f'M {engine} {name} {workflow} grid {position} ({"+".join(keys)}; {result["interpolation"]}'
                      f'{quantised}): p, A, F and meta identical without and with the memo '
                      f'({number(result["plain_seconds"])} s / {number(result["memo_seconds"])} s; '
                      f'{memo_label(result["memo"])})')
                grids.append({'source': name, 'workflow': workflow, 'modality': modality, 'workflow_kind': kind,
                              'grid': position, 'declarations': keys,
                              **{key: result[key] for key in ('identical', 'restored', 'interpolation',
                                                              'antialias_quantisation', 'candidate_voxels',
                                                              'plain_seconds', 'memo_seconds', 'memo')}})
                if (name, workflow, position) == M_TIMING:
                    timing = m_timing(bounds, operators, numerics, source, grid_spec, result)
                gc.collect()
            del declared, source, slot_grids
            gc.collect()
        del pair
        gc.collect()
    kinds = {(grid['workflow_kind'], grid['modality']) for grid in grids}
    nearest = sum(grid['antialias_quantisation'] == 'nearest_even' for grid in grids)
    hits = sum((grid['memo'] or {}).get('memo_hits', 0) for grid in grids)
    check(M_COVERAGE <= kinds and (engine != 'mirp' or nearest > 0) and hits > 0 and timing is not None and
          timing['source_voxels'] == timing['candidate_voxels'] == 3584000,
          f'M {engine}: {len(grids)} grids cover the identity, linear and cubic workflows on MR and CT'
          f'{" (" + str(nearest) + " with nearest-even quantisation)" if engine == "mirp" else ""}; {hits} memo hits '
          'in all; the 3.584-megavoxel identity grid is timed')
    print(f'M {engine} timing: {json.dumps(ps.plain(timing))}', flush=True)
    return {'grids': grids, 'header_bounds': header_bounds, 'timing': timing, 'small': small}


def run_part_m(scratch, interpreters):
    folder = scratch/'M'
    for engine, environment in ps.ENGINE_ENVIRONMENTS.items():
        code, detail = run_child_process(interpreters[environment], ['--part-m', engine], folder, CHILD_SECONDS['M'],
                                         f'part_m_{engine}.json', f'{engine}.log')
        data = detail.get('data') or {}
        grids, timing = data.get('grids') or [], data.get('timing') or {}
        kinds = {(grid['workflow_kind'], grid['modality']) for grid in grids}
        nearest = sum(grid.get('antialias_quantisation') == 'nearest_even' for grid in grids)
        identical = sum(bool(grid['identical'] and grid['restored']) for grid in grids)
        soft_check(code == 0 and not detail.get('failed') and len(grids) >= 9 and identical == len(grids) and
                   M_COVERAGE <= kinds and (engine != 'mirp' or nearest > 0),
                   f'M: {engine} in {environment}: {identical}/{len(grids)} grids of the Part E sources identical without '
                   f'and with the memo (identity, linear and cubic; MR and CT; {nearest} with nearest-even quantisation); '
                   f'the header bound, exception, nesting, mutation and integer-source checks passed '
                   f'({detail.get("checks")} checks; log M/{engine}.log)')
        # Recorded, not a pass criterion (operator decision 7: record the times; at least 5 times faster expected).
        ratio = timing.get('ratio_analyse')
        expected = isinstance(ratio, (int, float)) and ratio >= 5
        print(f'M: {engine}: 3.584-megavoxel identity grid (recorded): analyse() {number(timing.get("plain_seconds"))} s '
              f'without and {number(timing.get("memo_analyse_seconds"))} s with the memo (x{number(ratio, 1)}; verify '
              f'{number(timing.get("verify_seconds"))} s; end to end x{number(timing.get("ratio_end_to_end"), 1)}); at '
              f'least 5 times faster expected: {"met" if expected else "NOT MET"}', flush=True)
        PART_M[engine] = {'grids': len(grids), 'identical': identical, 'nearest_even': nearest,
                          'coverage': sorted('/'.join(value) for value in kinds),
                          'timing': {**{key: timing.get(key) for key in (
                              'source_voxels', 'candidate_voxels', 'plain_seconds', 'memo_analyse_seconds',
                              'verify_seconds', 'memo_end_to_end_seconds', 'ratio_analyse', 'ratio_end_to_end',
                              'verified')}, 'expected_at_least_5x': expected}}


# ---------------------------------------------------------------------------------------------
# Part H: worker check on the 144 frozen slots (needs --roots; written here, run by the operator only)
# ---------------------------------------------------------------------------------------------

COVERAGE_FREEZE = REPOSITORY/'protocol'/'prospective_operational'/'coverage_freeze.json'
FROZEN_COVERAGE = REPOSITORY/'results'/'prospective_coverage'
U03_FOLDER = ('_analysis', 'u03_snapshot_2026-12-01', 'out')
U03_FILES = {'pyradiomics': 'pyradiomics_coverage_recompute.json', 'mirp': 'mirp_heart_recompute.json'}
U03_GRID = {'pyradiomics': 'loaded_input', 'mirp': 'original_feature_input'}
# The u03 recomputation covers every resampled PyRadiomics slot (48) and the resampled MIRP Heart slots (24).
U03_SCOPE = {'pyradiomics': None, 'mirp': 'Task02_Heart'}
U03_SLOTS = {'pyradiomics': 48, 'mirp': 24}


def clarification_committed():
    """Part H runs only after the E2 section of CLARIFICATIONS.md, which records the E2-P readings SHA-256, is
    committed (working file equal to HEAD)."""
    import e2_plans
    state = ps.head_file(REPOSITORY, ps.CLARIFICATIONS)
    if state['blob'] is None or not state['working_equals_head']:
        return False
    section = e2_plans.clarification_section(state['blob'].decode('utf-8', 'replace'))
    return bool(section) and ps.readings_sha256() in section


def h_slot(engine, slot, report, plan_input, config, location, manifest, u03, modules):
    """One frozen slot through the E2-P worker steps: header records, load_pair through the frozen manifest, the
    declarations, every grid without and with the memo, the prediction, and the comparisons with the frozen report and
    the u03 recomputation."""
    from radaccord.evidence import config_digest
    harness, bounds, numerics, operators = modules
    source_header = ps.read_source_headers(location)
    pair = harness.load_pair(plan_input, manifest)
    header = {'spacing': [float(value) for value in pair[0].GetSpacing()],
              'size': [int(value) for value in pair[0].GetSize()],
              'image_pixel_type': pair[0].GetPixelIDTypeAsString(), 'mask_pixel_type': pair[1].GetPixelIDTypeAsString()}
    declared = ps.pyradiomics_declarations(pair, config, 1) if engine == 'pyradiomics' else \
        ps.mirp_declarations(pair, plan_input['modality'], plan_input['id'], config, 1, harness)
    del pair
    gc.collect()
    recorded, derived = report.get('declarations') or {}, declared['declarations'] or {}
    record = declared['source_record']
    row = {'slot': slot['slot'], 'input_id': slot['input_id'], 'workflow': slot['workflow'],
           'collection': slot['collection'],
           'frame_equal': record is not None and record.get('frame_sha256') == report['source']['frame_sha256'],
           'frame_record_equal': record is not None and ps.canonical(ps.plain(record)) == ps.canonical(report['source']),
           'declarations_equal': bool(recorded) == bool(derived) and set(recorded) <= set(derived) and all(
               config_digest(recorded[key]) == config_digest(derived[key]) for key in recorded),
           'declarations_compared': sorted(recorded), 'grids': [], 'prediction_error': None}
    for position, (keys, spec) in enumerate(distinct_grids(engine, declared) if derived else []):
        result = memo_equivalence(bounds, operators, numerics, declared['source'], spec, position)
        row['grids'].append({'grid': position, 'declarations': keys, 'identical': result['identical'],
                             'restored': result['restored'], 'error': result['plain_error'] or result['memo_error'],
                             'memo': result['memo']})
        gc.collect()
    row['memo_identical'] = all(grid['identical'] and grid['restored'] for grid in row['grids'])
    try:
        result = ps.predict_declared(engine, declared, header, bounds, source_header=source_header)
    except (ps.AnalyseFailure, ps.MemoVerificationFailure) as error:
        result = None
        row['prediction_error'] = type(error).__name__
    prediction = (result or {}).get('prediction')
    row.update(observed_pair_state=report['status'],
               observed={value['checkpoint']: value['status'] for value in report['checkpoints']},
               predicted_pair_state=None, predicted=None, basis=None, abstention_flags=[])
    if prediction is not None:
        row.update(predicted_pair_state=prediction['pair_state'],
                   predicted={value['checkpoint']: value['predicted_state'] for value in prediction['checkpoints']},
                   basis={value['checkpoint']: value['basis'] for value in prediction['checkpoints']},
                   abstention_flags=sorted({flag for grid in prediction['grids'] for flag in grid['abstention_flags']}))
    in_scope = ps.workflow_geometry(engine, config)[0] != 'identity' and U03_SCOPE[engine] in (None, slot['collection'])
    row['u03_in_scope'], row['ambiguity_equal_u03'], row['ambiguity_u03'] = in_scope, None, None
    if in_scope:
        candidates = u03.get((slot['input_id'], slot['workflow'])) or []
        position = None if prediction is None else next(
            (value['grid'] for value in prediction['checkpoints'] if value['declaration_key'] == U03_GRID[engine]), None)
        if len(candidates) == 1 and position is not None:
            grid, reference = prediction['grids'][position], candidates[0]
            row['ambiguity_u03'] = {
                'amb_roi': [grid['ambiguous_roi_voxels'], reference['amb_roi']],
                'amb_int': [grid['ambiguous_intensity_voxels'], reference['amb_int_source_only']],
                'candidate_shape': [list(grid['candidate_shape']), list(reference['candidate_shape'])]}
            row['ambiguity_equal_u03'] = all(mine == theirs for mine, theirs in row['ambiguity_u03'].values())
        else:
            row['ambiguity_equal_u03'] = False
    return row


def part_h(engine, folder, roots_path):
    harness, bounds = ps.import_worker_modules()
    from radaccord import numerics, operators
    roots = json.loads(Path(roots_path).read_text(encoding='utf-8'))
    manifest = Path(roots['roots']['PRIV'])/'cropped_inputs.json'
    revpriv = Path(roots['roots']['REVPRIV'])
    try:
        harness.verify_freeze(COVERAGE_FREEZE, COVERAGE_PLAN, manifest)
        frozen = None
    except (ValueError, OSError, KeyError) as error:
        frozen = type(error).__name__
    check(frozen is None, f'H {engine}: the frozen coverage plan, its freeze and the frozen private input manifest verify')
    try:
        # Recorded, not a pass criterion: the frames and declarations show whether the environment reproduces them.
        harness.verify_environment(json.loads(COVERAGE_FREEZE.read_text(encoding='utf-8')), engine)
        environment = True
    except Exception as error:  # noqa: BLE001
        environment = type(error).__name__
    plan = harness.validate_plan(json.loads(COVERAGE_PLAN.read_text(encoding='utf-8')))
    slots = harness.planned_slots(plan, engine)
    frozen_slots = json.loads((FROZEN_COVERAGE/engine/'planned_slots.json').read_text(encoding='utf-8'))
    check(len(slots) == 72 and ps.canonical(slots) == ps.canonical(frozen_slots),
          f'H {engine}: the 72 planned slots of the frozen plan equal the frozen planned_slots.json')
    ledger = {}
    for line in (FROZEN_COVERAGE/engine/'cases.jsonl').read_text(encoding='utf-8').splitlines():
        if line.strip():
            value = json.loads(line)
            ledger.setdefault(value['slot'], []).append(value)
    check(sorted(ledger) == [slot['slot'] for slot in slots] and all(
        len(ledger[slot['slot']]) == 1 and ledger[slot['slot']][0]['input_id'] == slot['input_id'] and
        ledger[slot['slot']][0]['workflow'] == slot['workflow'] and isinstance(ledger[slot['slot']][0].get('report'), dict)
        for slot in slots), f'H {engine}: one frozen ledger row with its RadAccord report per planned slot')
    u03 = {}
    for value in json.loads(Path(revpriv, *U03_FOLDER, U03_FILES[engine]).read_text(encoding='utf-8'))['pairs']:
        u03.setdefault((value['input_id'], value['workflow']), []).append(value)
    inputs = {value['id']: value for value in plan['inputs']}
    flows = {value['id']: value for value in plan['workflows']}
    locations = json.loads(manifest.read_text(encoding='utf-8'))
    rows = []
    for slot in slots:
        started = time.perf_counter()
        row = h_slot(engine, slot, ledger[slot['slot']][0]['report'], inputs[slot['input_id']],
                     deepcopy(flows[slot['workflow']]['configs'][engine]), locations[slot['input_id']], manifest, u03,
                     (harness, bounds, numerics, operators))
        row['seconds'] = time.perf_counter()-started
        rows.append(row)
        print(f"H {engine} slot {slot['slot']} {slot['input_id']} {slot['workflow']}: frame {row['frame_equal']}, "
              f"declarations {row['declarations_equal']}, memo {row['memo_identical']}, u03 {row['ambiguity_equal_u03']}, "
              f"predicted {row['predicted_pair_state']} / frozen {row['observed_pair_state']} ({row['seconds']:.1f} s)",
              flush=True)

    def count(key, selected=None):
        return sum(bool(row[key]) for row in (rows if selected is None else selected))
    scope = [row for row in rows if row['u03_in_scope']]
    grids = [grid for row in rows for grid in row['grids']]
    identical = sum(bool(grid['identical'] and grid['restored']) for grid in grids)
    states, checkpoints = {}, {}
    for row in rows:
        key = f"{row['predicted_pair_state']} / {row['observed_pair_state']}"
        states[key] = states.get(key, 0)+1
        for checkpoint, state in row['observed'].items():
            key = f"{checkpoint}: {(row['predicted'] or {}).get(checkpoint)} / {state}"
            checkpoints[key] = checkpoints.get(key, 0)+1
    disagreements = [{'slot': row['slot'], 'input_id': row['input_id'], 'workflow': row['workflow'],
                      'predicted': row['predicted_pair_state'], 'frozen': row['observed_pair_state'],
                      'attribution': 'abstention_flag' if row['abstention_flags'] else 'candidate_dependent_criterion',
                      'abstention_flags': row['abstention_flags']}
                     for row in rows if row['predicted_pair_state'] != row['observed_pair_state']]
    soft_check(len(rows) == 72 and count('frame_equal') == 72,
               f'H {engine}: retained-frame SHA-256 equal to the frozen ledger on {count("frame_equal")}/{len(rows)} slots')
    soft_check(len(rows) == 72 and count('declarations_equal') == 72,
               f'H {engine}: every declaration digest equal to the frozen ledger on {count("declarations_equal")}/'
               f'{len(rows)} slots')
    soft_check({(row['input_id'], row['workflow']) for row in scope} == set(u03) and len(scope) == U03_SLOTS[engine] and
               count('ambiguity_equal_u03', scope) == len(scope),
               f'H {engine}: source-only ambiguous ROI and intensity counts and candidate shapes equal to the u03 '
               f'recomputation on {count("ambiguity_equal_u03", scope)}/{len(scope)} resampled slots')
    soft_check(bool(grids) and identical == len(grids),
               f'H {engine}: {identical}/{len(grids)} grids give identical p, A, F and meta without and with the memo')
    print(f'H {engine} states (predicted / frozen; reported, not a pass criterion): {json.dumps(states, sort_keys=True)}',
          flush=True)
    write_json(folder/f'part_h_{engine}_slots.json', {'engine': engine, 'rows': rows})
    return {'slots': len(rows), 'frames_equal': count('frame_equal'), 'frame_records_equal': count('frame_record_equal'),
            'declarations_equal': count('declarations_equal'), 'u03_slots': len(scope),
            'ambiguity_equal_u03': count('ambiguity_equal_u03', scope), 'memo_grids': len(grids),
            'memo_identical': identical, 'states_table': states, 'checkpoint_states_table': checkpoints,
            'disagreements': disagreements, 'prediction_errors': sum(row['prediction_error'] is not None for row in rows),
            'environment_matches_freeze': environment}


def run_part_h(scratch, interpreters, roots_path):
    folder = scratch/'H'
    check(clarification_committed(), 'H: the E2 section of CLARIFICATIONS.md recording the E2-P readings SHA-256 is '
                                     'committed (working file equal to HEAD)')
    for engine, environment in ps.ENGINE_ENVIRONMENTS.items():
        code, detail = run_child_process(interpreters[environment], ['--part-h', engine, '--roots', str(roots_path)],
                                         folder, CHILD_SECONDS['H'], f'part_h_{engine}.json', f'{engine}.log')
        data = detail.get('data') or {}
        soft_check(code == 0 and not detail.get('failed') and data.get('slots') == 72,
                   f'H: {engine} in {environment}: frames {data.get("frames_equal")}/72, declarations '
                   f'{data.get("declarations_equal")}/72, u03 ambiguity {data.get("ambiguity_equal_u03")}/'
                   f'{data.get("u03_slots")}, memo {data.get("memo_identical")}/{data.get("memo_grids")} grids '
                   f'({detail.get("checks")} checks; log H/{engine}.log)')
        PART_H[engine] = {key: data.get(key) for key in (
            'slots', 'frames_equal', 'frame_records_equal', 'declarations_equal', 'u03_slots', 'ambiguity_equal_u03',
            'memo_grids', 'memo_identical', 'states_table', 'checkpoint_states_table', 'disagreements',
            'prediction_errors', 'environment_matches_freeze')}


def part_h_summary():
    """summary.json part_h (cross-component contract 12): the pass criteria over both engines and the states table."""
    if not PART_H:
        return None

    def total(key):
        return sum(value.get(key) or 0 for value in PART_H.values())
    return {'frames_equal': {'equal': total('frames_equal'), 'slots': total('slots')},
            'declarations_equal': {'equal': total('declarations_equal'), 'slots': total('slots')},
            'ambiguity_equal_u03': {'equal': total('ambiguity_equal_u03'), 'slots': total('u03_slots')},
            'memo_identical': {'equal': total('memo_identical'), 'grids': total('memo_grids')},
            'states_table': {engine: value.get('states_table') for engine, value in PART_H.items()},
            'engines': PART_H}


# ---------------------------------------------------------------------------------------------
# Part K: calibration of the memory constants (quiet host; synthetic sources; not required by the launch gate)
# ---------------------------------------------------------------------------------------------

K_PLANES = {10: 38, 30: 115, 60: 229}     # 512 x 512 x planes: 9.96, 30.1 and 60.0 megavoxels
K_TYPES = {'int16': ('ct', 4, 16, (0.78125, 0.78125, 2.5)), 'float32': ('mr', 16, 32, (1.25, 1.25, F137))}
K_IMPORTS = {'pyradiomics': ('radiomics.featureextractor', 'radaccord.pyradiomics'),
             'mirp': ('mirp.data_import.import_image_and_mask', 'mirp._data_import.read_data', 'radaccord.mirp')}
K_GROWTH = ('pyradiomics', 30, 'float32')
K_NO_MEMO_FIT = 0.67       # seconds per squared megavoxel of PyRadiomics identity analyse() without the memo (E2P-01)
K_SCHEMA = 'radaccord-revision-e2p-memory-calibration-1'


def k_names(dtype, planes):
    stem = f'k_{dtype}_{planes}'
    return {'image': f'{stem}_image.nii', 'mask': f'{stem}_mask.nii', 'item': f'{stem}_item.json',
            'manifest': f'{stem}_manifest.json'}


def k_write_source(folder, dtype, planes):
    """A 512 x 512 x planes NIfTI-1 image (int16 CT or float32 MR) and its uint8 mask (one ellipsoid), written plane
    by plane, with the plan input entry and the private manifest the harness reads them through."""
    import numpy as np
    modality, datatype, bitpix, spacing = K_TYPES[dtype]
    names = k_names(dtype, planes)
    y, x = (axis.astype(np.float32) for axis in np.mgrid[0:512, 0:512])
    generator = np.random.default_rng(planes)
    with (folder/names['image']).open('wb') as image, (folder/names['mask']).open('wb') as mask:
        image.write(nifti1_bytes((512, 512, planes), datatype, bitpix, spacing))
        mask.write(nifti1_bytes((512, 512, planes), 2, 8, spacing))
        for z in range(planes):
            plane = 300.+120.*np.sin(.037*x+.021*y)*np.cos(.29*z)+generator.normal(0., 5., (512, 512))
            if dtype == 'int16':
                plane = np.round(plane-600.)
            image.write(plane.astype('<i2' if dtype == 'int16' else '<f4').tobytes())
            inside = ((x-255.5)/150.)**2+((y-255.5)/130.)**2+((z-(planes-1)/2.)/(planes*.35))**2 < 1.
            mask.write(inside.astype(np.uint8).tobytes())
    item = {'id': f'synK_{dtype}_{planes}', 'kind': 'image', 'modality': modality,
            'image_sha256': sha(folder/names['image']), 'mask_sha256': sha(folder/names['mask'])}
    write_json(folder/names['item'], item)
    write_json(folder/names['manifest'], {item['id']: {'image': str(folder/names['image']),
                                                       'mask': str(folder/names['mask'])}})
    return names


def k_spec(value):
    """engine:megavoxels:dtype of one calibration child."""
    engine, megavoxels, dtype = str(value).split(':')
    if engine not in ps.ENGINE_ENVIRONMENTS or int(megavoxels) not in K_PLANES or dtype not in K_TYPES:
        raise SystemExit('--part-k takes ENGINE:MEGAVOXELS:DTYPE, megavoxels 10, 30 or 60, dtype int16 or float32.')
    return engine, int(megavoxels), dtype


def part_k(spec, folder):
    import importlib
    engine, megavoxels, dtype = k_spec(spec)
    planes = K_PLANES[megavoxels]
    names = k_names(dtype, planes)
    start = ps.working_set()[0]
    harness, bounds = ps.import_worker_modules()
    from radaccord import numerics, operators
    for name in K_IMPORTS[engine]:
        importlib.import_module(name)
    gc.collect()
    imports = ps.working_set()[0]
    item = json.loads((folder/names['item']).read_text(encoding='utf-8'))
    header = ps.nifti_header(folder/names['image'])
    config = workflows()[f'identity_{item["modality"]}']['configs'][engine]
    pair = harness.load_pair(item, folder/names['manifest'])
    loaded = ps.working_set()[0]
    declared = ps.pyradiomics_declarations(pair, config, 1) if engine == 'pyradiomics' else \
        ps.mirp_declarations(pair, item['modality'], item['id'], config, 1, harness)
    del pair
    gc.collect()
    retained, peak = ps.working_set()
    voxels = 512*512*planes
    check(declared['declarations'] is not None and int(declared['source'].data.size) == voxels and
          header['bitpix'] == K_TYPES[dtype][2],
          f'K {engine} {megavoxels} Mvox {dtype}: the identity declarations of the loaded source are derived')
    record = {'engine': engine, 'megavoxels': megavoxels, 'dtype': dtype, 'bits': ps.bits_as_read(header),
              'source_voxels': voxels, 'retained_dtype': str(declared['source'].data.dtype),
              'working_set_start_bytes': start, 'working_set_after_imports_bytes': imports,
              'working_set_after_load_bytes': loaded, 'working_set_retained_bytes': retained,
              'peak_working_set_bytes': peak, 'retained_bytes_per_voxel': (retained-imports)/voxels,
              'load_peak_bytes_per_voxel': (peak-imports)/voxels}
    if (engine, megavoxels, dtype) == K_GROWTH:
        grid = declared['declarations']['loaded_input']
        features = ps.memory_features(operators, declared['source'], grid, header)
        before = ps.working_set()[0]
        started = time.perf_counter()
        p, A, F, meta, memo = ps.analyse_with_memo(bounds, operators, numerics, declared['source'], deepcopy(grid), 0)
        seconds = time.perf_counter()-started
        del p, A, F, meta
        gc.collect()
        record['growth'] = {'source_megavoxels': voxels/1e6, 'candidate_voxels': features['candidate_voxels'],
                            'analyse_seconds': seconds, 'seconds_per_squared_megavoxel': seconds/(voxels/1e6)**2,
                            'no_memo_fit': K_NO_MEMO_FIT, 'memo': memo, 'features': features,
                            'working_set_before_bytes': before, 'peak_working_set_bytes': ps.working_set()[1],
                            'estimate_with_placeholder_constants_bytes':
                                ps.memory_estimate(engine, [features])['estimated_peak_bytes']}
        check(memo['memo_verified'] is True and features['candidate_voxels'] == voxels,
              f'K: PyRadiomics identity analyse() of {voxels/1e6:.1f} Mvox with the memo in {seconds:.1f} s (verified)')
    print(f'K {engine} {megavoxels} Mvox {dtype}: {json.dumps(ps.plain(record))}', flush=True)
    return record


def half_up(value):
    """Rounded up to 0.5 byte (never below zero)."""
    return math.ceil(max(float(value), 0.)*2)/2


def k_propose(records):
    """Per engine: the baseline (largest working set after the imports, rounded up to 64 MiB) and the retained-source
    bytes per voxel (largest per data type, rounded up to 0.5 B; 8 and 64 bits from the line through the int16 and
    float32 values in the item size)."""
    baseline, retained = {}, {}
    for engine in ps.ENGINE_ENVIRONMENTS:
        mine = [value for value in records if value['engine'] == engine]
        baseline[engine] = 64*math.ceil(max(value['working_set_after_imports_bytes'] for value in mine)/2**20/64)
        measured = {bits: max(value['retained_bytes_per_voxel'] for value in mine if value['bits'] == bits)
                    for bits in (16, 32)}
        slope = (measured[32]-measured[16])/2.     # per byte of item size (2 -> 4 bytes)
        table = {8: half_up(measured[16]-slope), 16: half_up(measured[16]), 32: half_up(measured[32]),
                 64: half_up(measured[32]+4*slope)}
        table[8], table[64] = min(table[8], table[16]), max(table[64], table[32])
        retained[engine] = table
    return {'MEMORY_BASELINE_MIB': baseline, 'MEMORY_RETAINED_BYTES_PER_VOXEL': retained}


def run_part_k(scratch, interpreters):
    folder = scratch/'K'
    folder.mkdir(parents=True, exist_ok=True)
    records = []
    for dtype in K_TYPES:
        for megavoxels, planes in K_PLANES.items():
            names = k_write_source(folder, dtype, planes)
            try:
                for engine, environment in ps.ENGINE_ENVIRONMENTS.items():
                    code, detail = run_child_process(interpreters[environment], ['--part-k', f'{engine}:{megavoxels}:{dtype}'],
                                                     folder, CHILD_SECONDS['K'],
                                                     f'part_k_{engine}_{megavoxels}_{dtype}.json',
                                                     f'{engine}_{megavoxels}_{dtype}.log')
                    data = detail.get('data')
                    soft_check(code == 0 and not detail.get('failed') and isinstance(data, dict),
                               f'K: {engine} {megavoxels} Mvox {dtype} measured in {environment} (log K/{engine}_'
                               f'{megavoxels}_{dtype}.log)')
                    if isinstance(data, dict):
                        records.append(data)
            finally:
                for key in ('image', 'mask'):
                    (folder/names[key]).unlink(missing_ok=True)
    check(len(records) == 2*len(K_TYPES)*len(K_PLANES), f'K: {len(records)} calibration loads measured')
    proposed = k_propose(records)
    growth = next(value['growth'] for value in records if value.get('growth'))
    estimate = ps.memory_estimate('pyradiomics', [growth['features']],
                                  baseline_mib=proposed['MEMORY_BASELINE_MIB']['pyradiomics'],
                                  retained={'pyradiomics': proposed['MEMORY_RETAINED_BYTES_PER_VOXEL']['pyradiomics']})
    k = growth['seconds_per_squared_megavoxel']
    growth_record = {key: growth[key] for key in ('source_megavoxels', 'candidate_voxels', 'analyse_seconds',
                                                  'seconds_per_squared_megavoxel', 'no_memo_fit', 'memo')}
    growth_record.update(peak_working_set_mib=growth['peak_working_set_bytes']/2**20,
                         estimate_with_proposed_constants_mib=estimate['estimated_peak_mib'],
                         megavoxels_at_1800_seconds=math.sqrt(ps.TIMEOUT_FULL_OR_CONTEXT_SECONDS/k) if k > 0 else None,
                         projected_seconds={str(n): k*n*n for n in (30, 52, 60, 100)})
    soft_check(growth['peak_working_set_bytes'] <= estimate['estimated_peak_bytes'],
               f'K: the peak working set of the {growth["source_megavoxels"]:.1f}-Mvox PyRadiomics identity worker '
               f'({growth["peak_working_set_bytes"]/2**20:.0f} MiB) is within the estimate with the proposed constants '
               f'({estimate["estimated_peak_mib"]:.0f} MiB)')
    print(f'K growth: {k:.4f} s per squared megavoxel with the memo ({K_NO_MEMO_FIT} without it); 1,800 s reached at '
          f'{number(growth_record["megavoxels_at_1800_seconds"], 1)} Mvox', flush=True)
    document = {'schema': K_SCHEMA, 'protocol_id': ps.PROTOCOL_ID, 'label': ps.LABEL,
                'utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), **proposed,
                'rule': 'baseline: largest working set after the imports, rounded up to 64 MiB; retained source: '
                        'largest (working set with the retained source and declarations minus the working set after '
                        'the imports) / source voxels per data type, rounded up to 0.5 B; 8 and 64 bits from the line '
                        'through the int16 and float32 values in the item size',
                'set_in': 'predict_states.py MEMORY_BASELINE_MIB and MEMORY_RETAINED_BYTES_PER_VOXEL, with '
                          'MEMORY_CONSTANTS_CALIBRATED = True',
                'growth': growth_record,
                'measurements': [{key: value[key] for key in (
                    'engine', 'megavoxels', 'dtype', 'bits', 'source_voxels', 'retained_dtype',
                    'working_set_after_imports_bytes', 'working_set_retained_bytes', 'peak_working_set_bytes',
                    'retained_bytes_per_voxel', 'load_peak_bytes_per_voxel')} for value in records]}
    write_json(folder/'proposed_memory_constants.json', document)
    print(f'K proposed constants: {json.dumps(ps.plain(proposed))} (K/proposed_memory_constants.json)', flush=True)
    PART_K.update(proposed=proposed, growth=growth_record, measurements=document['measurements'])


# ---------------------------------------------------------------------------------------------
# Child processes, Part B runner and the command line
# ---------------------------------------------------------------------------------------------

def run_child(part, engine, folder, name, function, *arguments):
    """One part in a child process: runs it, writes folder/name {part, engine, checks, passed, failed, data, error,
    seconds} and returns the exit status (1 on any failure)."""
    started = time.perf_counter()
    data, error = None, None
    try:
        data = function(*arguments)
    except SystemExit as stop:
        error = str(stop)
        print(error, flush=True)
    except Exception as exception:  # noqa: BLE001  (recorded; the parent counts the failure)
        traceback.print_exc()
        error = f'{type(exception).__name__}: {exception}'
    failed = FAILED+([error] if error else [])
    write_json(folder/name, {'part': part, 'engine': engine, 'checks': len(PASSED), 'passed': PASSED, 'failed': failed,
                             'data': data, 'error': error, 'seconds': time.perf_counter()-started})
    print(json.dumps({'part': part, 'engine': engine, 'checks': len(PASSED), 'failed': len(failed)}), flush=True)
    return 1 if failed else 0


def run_child_process(interpreter, arguments, folder, seconds, record_name, log_name):
    """This file in a child interpreter (-I -B -X utf8, child environment) with --scratch folder: (exit status or
    'timeout', the child's record or {})."""
    folder.mkdir(parents=True, exist_ok=True)
    with (folder/log_name).open('wb') as log:
        try:
            code = subprocess.run([str(interpreter), '-I', '-B', '-X', 'utf8', str(Path(__file__).resolve()), *arguments,
                                   '--scratch', str(folder)], cwd=folder, env=child_env(), stdout=log,
                                  stderr=subprocess.STDOUT, timeout=seconds, check=False).returncode
        except subprocess.TimeoutExpired:
            code = 'timeout'
    record = folder/record_name
    try:
        detail = json.loads(record.read_text(encoding='utf-8')) if record.is_file() else {}
    except ValueError:
        detail = {}
    for value in detail.get('failed') or []:
        print(f'     child failure: {value}', flush=True)
    if code != 0:
        print(f'     child exit status: {code}', flush=True)
    return code, detail


def run_part_b(scratch, interpreters):
    folder = scratch/'B'
    for engine, environment in ps.ENGINE_ENVIRONMENTS.items():
        code, detail = run_child_process(interpreters[environment], ['--part-b', engine], folder, CHILD_SECONDS['B'],
                                         f'part_b_{engine}.json', f'{engine}.log')
        soft_check(code == 0 and not detail.get('failed') and (detail.get('checks') or 0) > 20,
                   f'B: {engine} worker-level checks passed in {environment} ({detail.get("checks")} checks; log '
                   f'B/{engine}.log)')


class Tee(io.TextIOBase):
    """Writes to the console stream and to the log of the run."""

    def __init__(self, stream, handle):
        super().__init__()
        self.stream, self.handle = stream, handle

    def write(self, text):
        self.stream.write(text)
        self.handle.write(text)
        return len(text)

    def flush(self):
        self.stream.flush()
        self.handle.flush()

    def fileno(self):
        return self.stream.fileno()

    def isatty(self):
        return False


def mark_not_indexed(folder):
    """attrib +I on the scratch folder (Windows, best effort): files created in it are not content-indexed, which
    avoids transient file locks."""
    if sys.platform != 'win32':
        return None
    try:
        process = subprocess.run(['attrib', '+I', str(folder)], capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError):
        return False
    return process.returncode == 0


def path_free(text):
    """A failure or note text without its path-like part (summary.json is read by the launcher)."""
    text = str(text)
    match = ps.PATH_PATTERN.search(text)
    return text if match is None else text[:match.start()]+'<path omitted>'


def run_part(letter, runner):
    """(completed, seconds) of one part; a stop or an exception is a failure of the run."""
    print(f'== Part {letter}', flush=True)
    started = time.perf_counter()
    try:
        runner()
        completed = True
    except SystemExit as stop:
        FAILED.append(f'Part {letter} stopped: {stop}')
        print(f'FAIL Part {letter} stopped: {stop}', flush=True)
        completed = False
    except Exception as error:  # noqa: BLE001  (recorded as a failure; the next part still runs)
        traceback.print_exc()
        FAILED.append(f'Part {letter} raised {type(error).__name__}: {error}')
        print(f'FAIL Part {letter} raised {type(error).__name__}', flush=True)
        completed = False
    seconds = time.perf_counter()-started
    print(f'== Part {letter} {"completed" if completed else "stopped"} in {seconds:.1f} s', flush=True)
    return completed, seconds


def child_main(args):
    folder = args.scratch.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    if args.part_b is not None:
        return run_child('B', args.part_b, folder, f'part_b_{args.part_b}.json', part_b, args.part_b, folder)
    if args.part_m is not None:
        return run_child('M', args.part_m, folder, f'part_m_{args.part_m}.json', part_m, args.part_m, folder)
    if args.part_h is not None:
        if args.roots is None:
            raise SystemExit('Part H needs --roots.')
        return run_child('H', args.part_h, folder, f'part_h_{args.part_h}.json', part_h, args.part_h, folder, args.roots)
    engine, megavoxels, dtype = k_spec(args.part_k)
    return run_child('K', engine, folder, f'part_k_{engine}_{megavoxels}_{dtype}.json', part_k, args.part_k, folder)


def main():
    parser = argparse.ArgumentParser(description='Self-test of predict_states.py (E2-P).')
    parser.add_argument('--scratch', type=Path)
    parser.add_argument('--roots', type=Path)
    parser.add_argument('--parts', default=ps.SELFTEST_PARTS)
    parser.add_argument('--env-pyr', type=Path)
    parser.add_argument('--env-mirp-b', type=Path)
    parser.add_argument('--part-b', choices=tuple(ps.ENGINE_ENVIRONMENTS))
    parser.add_argument('--part-m', choices=tuple(ps.ENGINE_ENVIRONMENTS))
    parser.add_argument('--part-h', choices=tuple(ps.ENGINE_ENVIRONMENTS))
    parser.add_argument('--part-k')
    parser.add_argument('--driver', type=Path)
    args = parser.parse_args()
    if args.driver is not None:
        driver(args.driver)
        return 0
    if args.scratch is None:
        parser.error('--scratch is required.')
    if any(value is not None for value in (args.part_b, args.part_m, args.part_h, args.part_k)):
        return child_main(args)
    unmet = ps.interpreter_gate()
    if unmet:
        raise SystemExit(f'Interpreter conditions not met: {", ".join(unmet)}.')
    requested = args.parts.upper()
    parts = ''.join(letter for letter in RUN_ORDER if letter in requested)
    if not parts or set(requested)-set(RUN_ORDER):
        parser.error(f'--parts takes letters of {RUN_ORDER}.')
    if args.roots is not None:
        roots = json.loads(args.roots.read_text(encoding='utf-8'))
        allowed = (Path(roots['roots']['REVPRIV'])/'selftest').resolve()
        interpreters = {name: Path(roots['environments'][name]) for name in ps.ENGINE_ENVIRONMENTS.values()}
        roots_sha256 = sha(args.roots)
    else:
        if 'H' in parts:
            parser.error('Part H needs --roots.')
        allowed = (REPOSITORY.parent/'selftest').resolve()
        interpreters = {'ENV_PYR': args.env_pyr or Path(sys.executable), 'ENV_MIRP_B': args.env_mirp_b}
        if args.env_mirp_b is None and set(parts) & set('BCDEGMK'):
            parser.error('--env-mirp-b is required for parts B, C, D, E, G, M and K without --roots.')
        roots_sha256 = None
    scratch = args.scratch.resolve()
    if scratch.parent != allowed or scratch == REPOSITORY or REPOSITORY in scratch.parents or \
            (scratch.exists() and any(scratch.iterdir())):
        raise SystemExit('Use a new or empty scratch folder directly inside REVPRIV/selftest/ (without --roots: the '
                         'selftest folder next to the repository), outside the repository.')
    scratch.mkdir(parents=True, exist_ok=True)
    not_indexed = mark_not_indexed(scratch)
    log_path = scratch/'selftest_e2p.log'
    handle = log_path.open('w', encoding='utf-8', newline='\n')
    sys.stdout, sys.stderr = Tee(sys.__stdout__, handle), Tee(sys.__stderr__, handle)
    started, code = time.perf_counter(), ps.selftest_code_sha256()
    runners = {'A': lambda: part_a(scratch), 'B': lambda: run_part_b(scratch, interpreters),
               'C': lambda: part_c(scratch, interpreters), 'D': lambda: part_d(scratch, interpreters),
               'E': lambda: part_e(scratch, interpreters), 'F': lambda: part_f(scratch),
               'G': lambda: part_g(scratch, interpreters), 'M': lambda: run_part_m(scratch, interpreters),
               'H': lambda: run_part_h(scratch, interpreters, args.roots), 'K': lambda: run_part_k(scratch, interpreters)}
    completed, seconds = [], {}
    try:
        print(f'selftest_e2p parts {parts}; memory constants calibrated: {ps.MEMORY_CONSTANTS_CALIBRATED}; scratch not '
              f'content-indexed: {not_indexed}', flush=True)
        for letter in parts:
            done, seconds[letter] = run_part(letter, runners[letter])
            if done:
                completed.append(letter)
    finally:
        changed = sorted(name for name, value in ps.selftest_code_sha256().items() if code.get(name) != value)
        if changed:
            NOTES.append(f'the code bound by the summary changed during the run: {", ".join(changed)}')
        for value in FAILED:
            print(f'failure: {value}', flush=True)
        for value in NOTES:
            print(f'note: {value}', flush=True)
        print(f'{len(PASSED)} checks passed, {len(FAILED)} failed, {len(NOTES)} notes; parts completed '
              f'{"".join(completed) or "none"} of {parts}', flush=True)
        sys.stdout.flush()
        sys.stderr.flush()
        sys.stdout, sys.stderr = sys.__stdout__, sys.__stderr__
        handle.close()
    summary = {'schema': ps.SELFTEST_SUMMARY_SCHEMA, 'protocol_id': ps.PROTOCOL_ID, 'label': ps.LABEL,
               'utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'parts': parts,
               'parts_completed': ''.join(completed), 'part_seconds': seconds, 'checks': len(PASSED),
               'failed': len(FAILED), 'failures': [path_free(value) for value in FAILED],
               'notes': [path_free(value) for value in NOTES], 'code_sha256': code, 'log_sha256': sha(log_path),
               'part_h': part_h_summary(), 'part_m': PART_M or None, 'part_k': PART_K or None,
               'roots_sha256': roots_sha256, 'python': platform.python_version(),
               'seconds': time.perf_counter()-started, 'memory_constants_calibrated': ps.MEMORY_CONSTANTS_CALIBRATED,
               'scratch_not_indexed': not_indexed}
    write_json(scratch/'summary.json', summary)
    print(json.dumps({'selftest': 'failed' if FAILED else 'passed', 'parts': parts, 'checks': len(PASSED),
                      'failed': len(FAILED), 'notes': len(NOTES), 'seconds': round(summary['seconds'], 1),
                      'summary': 'summary.json'}), flush=True)
    return 1 if FAILED else 0


if __name__ == '__main__':
    raise SystemExit(main())
