"""Self-test of e2_prepare_crops.py on synthetic NIfTI volumes only (no study image is opened).

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e2_prepare_crops.py --scratch <REVPRIV/selftest/e2pc_UTC>
    python -I -B -X utf8 scripts/revision_2026_12/selftest_e2_prepare_crops.py --roots <REVPRIV/roots.json> [--scratch ...]

Runs in ENV_ORACLE. Every file it writes is in the scratch folder, which must be new or empty, inside REVPRIV/selftest/
(without --roots: the selftest folder beside the repository) and outside the repository; without --scratch it is
REVPRIV/selftest/e2pc_<UTC>/. The self-test marks that folder not content-indexed (attrib +I; operator decision 6).
--roots (read only) adds Part 1b on the frozen study records; without it no private record is opened, Part 1b is
skipped and the run is reported incomplete. Exit 0: every part ran and passed; 1: a check failed; 3: no check failed
but a part was skipped. Parts:
  1. Frozen code, study configuration and command line: SHA-256 of the frozen crop procedure and selector; the study
     configuration on a synthetic clone, freeze record and roots manifest (destinations, forbidden roots, the host
     process check wired in; refused for a roots manifest or freeze record with other bytes, another clone, another
     interpreter and without -B; a study configuration without the host check is rejected); the command line on it
     ('check e2c' and 'e2d' with another revision process injected: refused, the processes printed path-free, only
     the private refusal record written); 'check' with a roots manifest whose SHA-256 differs from the freeze is
     refused (exit 2); on a copy of the script outside the repository, a run without -B, -I or -X utf8 is refused
     before anything is imported from its folder (no __pycache__). Records are written once, to a temporary name that
     is renamed; an interrupted write leaves no final file.
  1b. (--roots) Frozen study records: 'check e2c' run as a command beside this self-test is refused at the host check
     (exit 2: the self-test is another revision process, named path-free) and writes nothing; check_only() on the
     study configuration with an empty injected process listing: the 12 Lung sources and 24 planned crops, the 59 E2d
     units in Appendix B.2 order, la_005 flagged, la_005's image bound to the same SHA-256 as la_026's, no output of
     either arm yet, the read-only revision preflight in ENV_ORACLE; the study destinations checked without writing;
     another interpreter (ENV_TOOLS) refused.
  2. E2 code gate (Section 1.4, stricter reading; cross-component contract item 1): E2_REQUIRED_FILES is the 14-file
     tuple of the contract in its order (selftest_e2_launcher.py, selftest_e2p.py and selftest_e2_analysis.py
     included) and e2e_prepare.py defines the identical gate (same files, same order, same patterns); the launcher list
     E2_CODE of run_e2.py, read from its syntax tree, lies within it (launcher_code_files_not_required == []); the
     rule on synthetic preflight records, synthetic peers (fewer files, another order, another pattern, defined twice,
     not a literal, absent) and synthetic launchers (a file outside the gate, not a literal, unparsable, absent).
  3. Pre-execution amendment (contract item 2): the readings SHA-256 rule and reading lines; DEVIATIONS.md needs one
     '### D<n>:' entry with the SHA-256 and every reading line verbatim (one line changed, the SHA-256 only, the lines
     only, two such entries, an entry split in two, a line extended: refused); CLARIFICATIONS.md needs the SHA-256
     inside the section headed E2_SECTION_HEADING (in a later section, after the section's '---', before the heading,
     under a heading with a trailing space or another dash, with the heading twice: refused); the same results as the
     shared helpers of e2_plans.py; real_preflight() requires both records.
  4. Synthetic worlds built with the frozen tools themselves: Task02_Heart (15 pairs) and Task06_Lung
     (16 pairs) collections, selection and eligibility by the frozen selector command, 10-mm crops and
     receipt by the frozen prepare() command, and a synthetic Appendix B.2/C.2/C.3 in both protocol files.
  5. prepare_contexts() with the frozen 10 mm reproduces the receipt and the crop files of the frozen
     prepare() byte for byte, and its path manifest entry for entry (same file names in its own output
     folder); its refusals before any write.
  6. E2c end to end: interface and per-source labels, independent re-verification of every crop (bounds,
     decoded values and dtype, ROI, corner error, header), nested 10/30/60-mm bounds, the 10-mm replicas
     under their own identifiers (_replica10) and the replication record, the public run record.
  7. E2d end to end: an eligible flagged source whose image shares bytes with a frozen-selected source,
     two ineligible sources (fewer than 8 ROI voxels without 3-D extent; metre units), a preparation
     failure (float32 origin beyond the 0.0001 mm bound), scaled int16 and oblique sources.
  8. Refusals and stops: outputs exist; a failed preflight and a source whose bytes differ from its bound
     SHA-256 are refused before any output of the arm is written (recorded privately; the first attempt
     still starts once the cause is removed); a source changed during the run (E2d: frozen receipt states;
     E2c: stop before the manifest), each with its public run record; a 10-mm replica write failure (a
     technical failure, not a difference: a stop before any 30/60-mm crop that admits a technical retry), then
     the retry, in which a crop write failure stays as one failed entry; a frozen receipt the 10-mm
     replication does not reproduce; inconsistent and malformed records ('check' included); destination
     guards; path-free public records.
  9. Unavailable sources: the launch is refused by default; with record_unavailable_sources, E2d keeps the
     unit as source_excluded with the frozen selector codes (null hash in the private ledger and receipt, the
     Appendix C.3 values in the manifest) and E2c records preparation_failed for its two context crops (its
     replica failure recorded only); eligibility of an unreadable or changed file.
  10. Technical retry (Section 1.5 item 2): after an interrupted attempt and after an attempt without a run
     record; refused without the option, with another SHA-256 or reason format, with other code, after a
     stop for a changed source and after completion; every file of the first attempt unchanged.
  11. Host processes (E2-PR07; contract item 6), on injected listings: another revision process, an unavailable
     listing, a listing that cannot be obtained and a malformed one refuse a run before any record, source, attempt or
     code is read (only the path-free private refusal record is written; listed names reduced to path-free names)
     and 'check' before anything is read (nothing written); an empty listing lets the run go on to its checks and is
     recorded; other_revision_processes() of e2_plans.py, imported lazily, on a synthetic listing.
  12. Partial final outputs: an attempt that fails after writing prepared_receipt.json renames it to
     prepared_receipt_attempt1.json and lists it with its SHA-256 in both run records; a technical retry then
     completes from clean canonical names. After a power loss (no run record) the leftover receipt blocks a first
     attempt, stays in place when the retry is refused by its preflight, blocks a retry whose rename target exists,
     and is renamed and listed by a retry that starts. An existing attempt-labelled name is never overwritten.
  Last: no file written to results/revision_2026_12 in the repository and no __pycache__ under scripts/.
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import ast  # noqa: E402
import contextlib  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import types  # noqa: E402
from unittest import mock  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import e2_prepare_crops as e2  # noqa: E402
import nibabel as nib  # noqa: E402
import numpy as np  # noqa: E402

FAILURES = []
DAGGER = '†'
# Synthetic path-like strings for the path guards, assembled at run time so that this file holds no local path.
FAKE_WINDOWS_PATH = 'Q' + ':' + '/private-person/raw-image.nii.gz'
FAKE_POSIX_PATH = '/' + 'home' + '/private-person/raw-image.nii.gz'
SYNTHETIC_TRAINING = {'Task02_Heart': 15, 'Task06_Lung': 16}
SYNTHETIC_E2D = {'Task02_Heart': 3, 'Task06_Lung': 4}
HEART_SPACING = (1.25, 1.25, float(np.float32(1.37)))
LUNG_SPACING = (0.78125, 0.78125, 2.5)
STUDY_E2C = ['lung_037', 'lung_029', 'lung_074', 'lung_095', 'lung_038', 'lung_078', 'lung_028', 'lung_020',
             'lung_025', 'lung_073', 'lung_069', 'lung_070']
STUDY_B2_HEART = ['la_005', 'la_010', 'la_022', 'la_019', 'la_004', 'la_024', 'la_018', 'la_016']
STUDY_B2_LUNG = ['lung_016', 'lung_055', 'lung_049', 'lung_080', 'lung_031', 'lung_023', 'lung_079', 'lung_015',
                 'lung_045', 'lung_084', 'lung_027', 'lung_092', 'lung_053', 'lung_044', 'lung_001', 'lung_009',
                 'lung_034', 'lung_004', 'lung_005', 'lung_018', 'lung_022', 'lung_083', 'lung_061', 'lung_062',
                 'lung_043', 'lung_054', 'lung_046', 'lung_096', 'lung_086', 'lung_033', 'lung_041', 'lung_010',
                 'lung_066', 'lung_093', 'lung_051', 'lung_071', 'lung_047', 'lung_065', 'lung_036', 'lung_006',
                 'lung_064', 'lung_003', 'lung_059', 'lung_057', 'lung_048', 'lung_014', 'lung_081', 'lung_058',
                 'lung_075', 'lung_042', 'lung_026']
# Cross-component contract item 1: the files of the preparers' E2 code gate, in this order.
CONTRACT_FILES = tuple('scripts/revision_2026_12/' + name for name in (
    'e2_prepare_crops.py', 'selftest_e2_prepare_crops.py', 'e2e_prepare.py', 'selftest_e2e_prepare.py',
    'e2_plans.py', 'selftest_e2_plans.py', 'predict_states.py', 'selftest_e2p.py', 'run_e2.py',
    'selftest_e2_launcher.py', 'analysis/e2_analysis.py', 'selftest_e2_analysis.py', 'preflight.py',
    'revision_harness.py'))
# E2-PR07 (contract item 6): two other revision processes as e2_plans.other_revision_processes() gives them, one of
# them with a command line that cannot be read; and a synthetic host listing in its input format (process 99 is the
# caller, 98 the interpreter redirector it was started through, 100 its child).
OTHER_PROCESSES = ({'pid': 4321, 'name': 'run_e6b.py', 'reason': 'revision_marker', 'script': 'run_e6b.py'},
                   {'pid': 4322, 'name': 'command line not readable', 'reason': 'command_line_not_readable',
                    'script': 'command line not readable'})
OWN_COMMAND = 'python.exe -I -B -X utf8 scripts/revision_2026_12/e2_prepare_crops.py check e2c'
RAW_LISTING = ({'pid': 98, 'parent': 1, 'command': OWN_COMMAND}, {'pid': 99, 'parent': 98, 'command': OWN_COMMAND},
               {'pid': 100, 'parent': 99, 'command': 'python.exe -c pass'},
               {'pid': 11, 'parent': 1, 'command': 'python.exe -I -B -X utf8 scripts/revision_2026_12/run_e6b.py'},
               {'pid': 12, 'parent': 1, 'command': None},
               {'pid': 13, 'parent': 1, 'command': 'python.exe unrelated_tool.py'})


def check(condition, message):
    print(('PASS ' if condition else 'FAIL ') + message, flush=True)
    if not condition:
        FAILURES.append(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    return environment


def run_arm(config):
    try:
        return e2.run(config), None
    except e2.Refusal as refusal:
        return None, refusal


def refused(function, code):
    try:
        function()
    except e2.Refusal as refusal:
        return refusal.code == code
    return False


def alter(path):
    """Change the bytes of a released synthetic file after its SHA-256 was bound."""
    with Path(path).open('ab') as handle:
        handle.write(b'\0')


def refusal_files(config):
    folder = e2.destinations(config)['refusals']
    return sorted(folder.glob('refused_*.json')) if folder.is_dir() else []


def snapshot(paths):
    """{file: SHA-256} of the given files and of every file under the given folders."""
    found = {}
    for path in paths:
        path = Path(path)
        for item in ([path] if path.is_file() else sorted(path.rglob('*')) if path.is_dir() else []):
            if item.is_file():
                found[str(item)] = sha(item)
    return found


def tree(folder):
    """Every file and folder under folder, as sorted relative POSIX paths ([] if it does not exist)."""
    folder = Path(folder)
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob('*')) if folder.is_dir() else []


def captured(function):
    """(the return value, or the exception raised, and the one-line JSON objects printed meanwhile)."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        try:
            value = function()
        except Exception as error:  # noqa: BLE001  (returned for the check)
            value = error
    printed = []
    for line in buffer.getvalue().splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            printed.append(item)
    return value, printed


def not_content_indexed(folder):
    """Operator decision 6: the self-test marks its own scratch folder not content-indexed (attrib +I), so that the
    indexer does not hold its files open; files created in it inherit the attribute. True if it is set; None off
    Windows."""
    if sys.platform != 'win32':
        return None
    import ctypes  # noqa: PLC0415
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetFileAttributesW.restype = ctypes.c_uint32
    kernel.GetFileAttributesW.argtypes = (ctypes.c_wchar_p,)
    kernel.SetFileAttributesW.restype = ctypes.c_int
    kernel.SetFileAttributesW.argtypes = (ctypes.c_wchar_p, ctypes.c_uint32)
    current = kernel.GetFileAttributesW(str(folder))
    if current == 0xFFFFFFFF or not kernel.SetFileAttributesW(str(folder), current | 0x2000):
        return False
    return bool(kernel.GetFileAttributesW(str(folder)) & 0x2000)


# Synthetic world ------------------------------------------------------------------------------------------------

def ranked(task, basenames):
    keys = {name: hashlib.sha256(f'{e2.SELECTION_PREFIX}|{task}|{name}'.encode('utf-8')).hexdigest()
            for name in basenames}
    return sorted(basenames, key=lambda name: (keys[name], name))


def affine_for(spacing, origin, angle=0.0, signs=(1, 1, 1)):
    rotation = np.array([[math.cos(angle), -math.sin(angle), 0.0], [math.sin(angle), math.cos(angle), 0.0],
                         [0.0, 0.0, 1.0]])
    affine = np.eye(4)
    affine[:3, :3] = rotation @ np.diag(np.asarray(spacing) * np.asarray(signs))
    affine[:3, 3] = origin
    return affine


def save(values, affine, path, units='mm', dtype=None):
    image = nib.Nifti1Image(values, affine)
    image.header.set_xyzt_units(units)
    image.set_qform(affine, code=1)
    image.set_sform(affine, code=1)
    if dtype is not None:
        image.set_data_dtype(dtype)
    nib.save(image, path)


def box(shape, lower, size):
    mask = np.zeros(shape, dtype=np.uint8)
    mask[tuple(slice(a, a + s) for a, s in zip(lower, size))] = 1
    return mask


def build_world(folder, seed):
    """Synthetic collections in the release layout, then the frozen selector and frozen prepare() commands,
    then a synthetic Appendix B.2, C.2 and C.3 in both protocol formats."""
    folder.mkdir(parents=True)
    folder = folder.resolve()
    rng = np.random.default_rng(seed)
    priv, records_dir = folder / 'PRIV', folder / 'records'
    names = {'Task02_Heart': ranked('Task02_Heart', [f'la_{i:03d}.nii.gz' for i in range(101, 116)]),
             'Task06_Lung': ranked('Task06_Lung', [f'lung_{i:03d}.nii.gz' for i in range(201, 217)])}
    heart11 = None
    for task, basenames in names.items():
        root = priv / task
        (root / 'imagesTr').mkdir(parents=True)
        (root / 'labelsTr').mkdir()
        for rank, basename in enumerate(basenames, 1):
            image_path, mask_path = root / 'imagesTr' / basename, root / 'labelsTr' / basename
            if task == 'Task02_Heart':
                shape, size = (40, 44, 26), (6, 7, 5)
                affine = affine_for(HEART_SPACING, np.round(rng.uniform(-60, 60, 3) * 64) / 64, signs=(-1, -1, 1))
                lower = [int(rng.integers(8, n - 8 - s)) for n, s in zip(shape, size)]
                if rank == 13:
                    # Same image bytes as the frozen-selected rank 11; a different ROI on the same grid.
                    source, affine, shape, other = heart11
                    shutil.copyfile(source, image_path)
                    save(box(shape, [8, 9, 8] if other != [8, 9, 8] else [20, 21, 12], size), affine, mask_path)
                    continue
                image = np.round(rng.normal(300, 80, shape)).astype(np.float32)
                mask = box(shape, lower, size)
                if rank == 11:
                    heart11 = (image_path, affine, shape, lower)
                if rank == 14:
                    mask = np.zeros(shape, dtype=np.uint8)
                    mask[10:15, 20, 12] = 1
                save(image, affine, image_path, units='meter' if rank == 15 else 'mm')
                save(mask, affine, mask_path)
            else:
                shape, size = (100, 100, 36), (8, 9, 3)
                origin = np.round(rng.uniform(-150, 150, 3) * 64) / 64
                if rank == 14:
                    origin = np.array([1000000.25, -40.0, 12.5])
                affine = affine_for(LUNG_SPACING, origin, 0.31 if rank in (5, 13) else 0.0)
                lower = [int(rng.integers(40, 52)), int(rng.integers(40, 51)), int(rng.integers(14, 20))]
                if rank == 3:
                    lower[0] = 2
                if rank == 9:
                    lower[2] = shape[2] - size[2]
                if rank == 14:
                    lower[0] = 20
                mask = box(shape, lower, size)
                if rank == 11:
                    mask[95:98, 2:4, 0:2] = 2
                if rank in (7, 16):
                    save(rng.integers(-2000, 2000, shape) * 0.5, affine, image_path, dtype=np.int16)
                else:
                    save(rng.integers(-1000, 401, shape).astype(np.float32), affine, image_path)
                save(mask, affine, mask_path)
        document = {'name': 'Synthetic' + task, 'modality': {'0': e2.DATASET_MODALITY[task]},
                    'labels': {'0': 'background', '1': 'target'}, 'numTraining': len(basenames), 'numTest': 0,
                    'training': [{'image': f'./imagesTr/{name}', 'label': f'./labelsTr/{name}'}
                                 for name in sorted(basenames, reverse=True)], 'test': []}
        (root / 'dataset.json').write_text(json.dumps(document, indent=4), encoding='utf-8')
    environment = child_environment()
    selector = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(ROOT / 'scripts' / 'select_msd_validation.py'),
                               '--data-dir', str(priv), '--public-output', str(records_dir)],
                              cwd=folder, env=environment, capture_output=True, text=True, encoding='utf-8')
    check(selector.returncode == 0, f'world {folder.name}: frozen selector command completed')
    preparation = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8',
                                  str(ROOT / 'scripts' / 'prepare_clinical_crops.py'),
                                  '--selected-inputs', str(priv / 'selected_inputs.jsonl'), '--output', str(priv / 'crops'),
                                  '--public-receipt', str(records_dir / 'crop_receipt.json'),
                                  '--private-manifest', str(priv / 'cropped_inputs.json')],
                                 cwd=folder, env=environment, capture_output=True, text=True, encoding='utf-8')
    check(preparation.returncode == 0, f'world {folder.name}: frozen prepare() command completed')
    receipt = load(records_dir / 'crop_receipt.json')
    check(len(receipt['records']) == 24 and all(r['status'] == 'prepared_and_verified' for r in receipt['records']),
          f'world {folder.name}: frozen 10-mm crops of the 24 synthetic selected sources prepared and verified')
    pair_rows, md_rows = [], []
    for task, basenames in names.items():
        for rank, basename in enumerate(basenames, 1):
            stem = basename[:-7]
            image = sha(priv / task / 'imagesTr' / basename)
            label = sha(priv / task / 'labelsTr' / basename)
            pair_rows.append({'task': task, 'rank': rank, 'source': stem, 'frozen_selected': rank <= 12,
                              'image_sha256': image, 'label_sha256': label})
            md_rows.append(f"| {task} | {rank} | {stem} | {'yes' if rank <= 12 else 'no'} | `{image}` | `{label}` |")
    datasets = {task: sha(priv / task / 'dataset.json') for task in names}
    ledger, path_manifest = sha(priv / 'selected_inputs.jsonl'), sha(priv / 'cropped_inputs.json')
    heart_items = [(rank, names['Task02_Heart'][rank - 1][:-7]) for rank in range(13, 16)]
    lung_items = [(rank, names['Task06_Lung'][rank - 1][:-7]) for rank in range(13, 17)]
    markdown = [
        '# Synthetic protocol for the E2 preparation self-test', '',
        '### B.2 E2d extension cohort (synthetic)', '',
        '- **Heart (3):** ' + ', '.join(f'{r} {s}' + (DAGGER if r == 13 else '') for r, s in heart_items) + '.',
        f'  - {DAGGER} Synthetic flag.',
        '- **Lung (4):** ' + ', '.join(f'{r} {s}' for r, s in lung_items) + '.', '',
        '### B.3 Not used here', '',
        '### C.2 The frozen crops (synthetic)', '', '| Source | Image SHA-256 | Mask SHA-256 |', '|---|---|---|',
        *[f"| {r['id']} | `{r['image_sha256']}` | `{r['mask_sha256']}` |" for r in receipt['records']], '',
        f'Private records: `PRIV/cropped_inputs.json` `{path_manifest}`; `PRIV/selected_inputs.jsonl` `{ledger}`.', '',
        '### C.3 Heart and Lung training pairs (synthetic)', '',
        f"Private records: `PRIV/Task02_Heart/dataset.json` `{datasets['Task02_Heart']}`; "
        f"`PRIV/Task06_Lung/dataset.json` `{datasets['Task06_Lung']}`.", '',
        '| Task | Rank | Source | Frozen-selected | Image SHA-256 | Label SHA-256 |', '|---|---|---|---|---|---|',
        *md_rows, '', '### C.4 Not used here', '']
    twin = {'appendix_B_unit_lists': {'B.2_E2d_extension_cohort': {
                'order': 'synthetic',
                'heart': {'count': 3, 'by_rank': [{'rank': r, 'source': s} for r, s in heart_items],
                          'flagged': {'source': heart_items[0][1], 'reason': 'synthetic flag'}},
                'lung': {'count': 4, 'by_rank': [{'rank': r, 'source': s} for r, s in lung_items]}}},
            'appendix_C_input_hashes': {
                'C.2_frozen_crops': {'crops': [{'source': r['id'], 'image_sha256': r['image_sha256'],
                                                'mask_sha256': r['mask_sha256']} for r in receipt['records']],
                                     'private_records': [{'path': 'PRIV/cropped_inputs.json', 'sha256': path_manifest},
                                                         {'path': 'PRIV/selected_inputs.jsonl', 'sha256': ledger}]},
                'C.3_heart_lung_training_pairs': {'pairs_list': pair_rows, 'private_records': [
                    {'path': f'PRIV/{task}/dataset.json', 'sha256': value} for task, value in datasets.items()]}}}
    (records_dir / 'REVISION_PROTOCOL.md').write_text('\n'.join(markdown), encoding='utf-8')
    (records_dir / 'revision_protocol.json').write_text(json.dumps(twin, indent=1), encoding='utf-8')
    locations = {'protocol_md': records_dir / 'REVISION_PROTOCOL.md',
                 'protocol_json': records_dir / 'revision_protocol.json',
                 'cohort_rules': ROOT / 'protocol' / 'new_cohort_selection.md',
                 'selection_order': records_dir / 'selection_order.json', 'crop_receipt': records_dir / 'crop_receipt.json',
                 'eligibility': records_dir / 'selected_source_eligibility.json',
                 'selected_inputs': priv / 'selected_inputs.jsonl',
                 'dataset:Task02_Heart': priv / 'Task02_Heart' / 'dataset.json',
                 'dataset:Task06_Lung': priv / 'Task06_Lung' / 'dataset.json'}
    symbolic = {**{key: value[0] for key, value in e2.PUBLIC_RECORDS.items()},
                **{key: value[0] for key, value in e2.PRIVATE_RECORDS.items()}}
    records = {key: {'name': symbolic[key], 'path': path, 'sha256': sha(path)} for key, path in locations.items()}
    return {'folder': folder, 'priv': priv, 'records_dir': records_dir, 'records': records, 'names': names,
            'receipt': receipt}


def synthetic_config(arm, world, out, preflight=None, overrides=None, technical_retry=None, record_unavailable=False,
                     host_processes=None):
    records = dict(world['records'])
    records.update(overrides or {})
    out = Path(out).resolve()
    stub = preflight or (lambda: (True, {'selftest_stub': True}, {'selftest_stub': True}))
    return e2.make_config(arm, real=False, priv=world['priv'], records=records,
                          private_base=out / 'REVPRIV' / arm, public_dir=out / 'public' / arm,
                          e2d_counts=SYNTHETIC_E2D, training_pairs=SYNTHETIC_TRAINING,
                          write_roots={'private': out / 'REVPRIV', 'public': out / 'public' / arm,
                                       'forbidden': [ROOT, world['priv']]},
                          run_preflight=stub, private_markers=[world['folder']], technical_retry=technical_retry,
                          record_unavailable_sources=record_unavailable, host_processes=host_processes)


def unit_id(task, basename):
    return f'{task}_{basename[:-7]}'


# Checks of outputs ----------------------------------------------------------------------------------------------

def independent_crop_check(world, entry, context_mm):
    """Re-derive the crop from the source without the frozen functions."""
    task, basename = entry['collection'], entry['source_basename']
    image_path, mask_path = world['priv'] / task / 'imagesTr' / basename, world['priv'] / task / 'labelsTr' / basename
    source_image, source_mask = nib.load(image_path), nib.load(mask_path)
    crop_image, crop_mask = nib.load(entry['image']), nib.load(entry['mask'])
    values, labels = np.asanyarray(source_image.dataobj), np.asanyarray(source_mask.dataobj)
    spacing = np.sqrt((source_image.affine[:3, :3] ** 2).sum(axis=0))
    where = np.argwhere(labels == 1)
    pad = np.array([math.ceil(context_mm / step) for step in spacing])
    lower = np.maximum(where.min(axis=0) - pad, 0)
    upper = np.minimum(where.max(axis=0) + 1 + pad, labels.shape)
    section = tuple(slice(int(a), int(b)) for a, b in zip(lower, upper))
    cropped_values, cropped_labels = np.asanyarray(crop_image.dataobj), np.asanyarray(crop_mask.dataobj)
    shape = cropped_values.shape
    corners = np.array([[i, j, k, 1.0] for i in (0, shape[0] - 1) for j in (0, shape[1] - 1) for k in (0, shape[2] - 1)])
    moved = corners.copy()
    moved[:, :3] += lower
    errors = [float(np.max(np.linalg.norm((corners @ cropped.affine.T - moved @ source.affine.T)[:, :3], axis=1)))
              for cropped, source in ((crop_image, source_image), (crop_mask, source_mask))]
    crop = entry['verification']['crop']
    results = {
        'bounds': [lower.tolist(), upper.tolist()] == [crop['lower_index'], crop['upper_index_exclusive']],
        'shapes': list(values.shape) == crop['original_shape'] and (upper - lower).tolist() == crop['crop_shape'],
        'values_and_dtype': cropped_values.dtype == values.dtype and np.array_equal(cropped_values, values[section]),
        'labels_and_dtype': cropped_labels.dtype == labels.dtype and np.array_equal(cropped_labels, labels[section]),
        'roi_retained': int(np.count_nonzero(cropped_labels == 1)) == int(np.count_nonzero(labels == 1)) > 0,
        'corner_error': max(errors) <= 1e-4,
        'header': all(obj.header.get_xyzt_units()[0] == 'mm' and int(obj.header['sform_code']) == 1 and
                      int(obj.header['qform_code']) == 1 for obj in (crop_image, crop_mask)),
        'crop_hashes': sha(entry['image']) == entry['image_sha256'] and sha(entry['mask']) == entry['mask_sha256'],
        'source_hashes': sha(image_path) == entry['source_image_sha256'] and sha(mask_path) == entry['source_mask_sha256'],
    }
    return all(results.values()), results, (lower.tolist(), upper.tolist()), str(values.dtype)


def validate_interface(manifest, receipt, arm, config, world, preparation='preparation', attempt=1):
    check(list(manifest) == ['schema', 'arm', 'created_utc', 'code_sha256', 'sources'],
          f'{arm}: manifest top-level keys follow the shared interface')
    check(manifest['schema'] == 'radaccord-revision-e2-prepared-1' and manifest['arm'] == arm,
          f'{arm}: schema radaccord-revision-e2-prepared-1 and arm')
    created = datetime.fromisoformat(manifest['created_utc'])
    check(created.tzinfo is not None and created.utcoffset().total_seconds() == 0, f'{arm}: created_utc is UTC')
    files = ['scripts/revision_2026_12/e2_prepare_crops.py', 'scripts/revision_2026_12/preflight.py',
             'scripts/prepare_clinical_crops.py'] + (['scripts/select_msd_validation.py'] if arm == 'E2d' else [])
    check(manifest['code_sha256'] == {relative: sha(ROOT / relative) for relative in files},
          f'{arm}: code_sha256 lists the code that ran, relative to the repository')
    check(all(tuple(entry) == e2.ENTRY_KEYS for entry in manifest['sources']), f'{arm}: every source has the interface keys')
    stripped = dict(manifest, sources=[{k: v for k, v in entry.items() if k not in ('image', 'mask')}
                                       for entry in manifest['sources']])
    check(receipt == stripped, f'{arm}: public receipt equals the manifest without image and mask')
    text = json.dumps(receipt)
    check(not e2.PATH_PATTERN.search(text) and json.dumps(str(world['folder']))[1:-1].casefold() not in text.casefold(),
          f'{arm}: public receipt is path-free')
    crop_folder = (config['private_base'] / preparation / 'crops').resolve()
    good = True
    for entry in manifest['sources']:
        hashes_ok = all(isinstance(entry[key], str) and e2.HEX64.fullmatch(entry[key])
                        for key in ('source_image_sha256', 'source_mask_sha256'))
        if entry['eligible']:
            good &= all(Path(entry[key]).is_absolute() and Path(entry[key]).resolve().parent == crop_folder and
                        e2.HEX64.fullmatch(entry[key + '_sha256']) for key in ('image', 'mask'))
        else:
            good &= all(entry[key] is None for key in ('image', 'mask', 'image_sha256', 'mask_sha256'))
        good &= bool(hashes_ok and e2.IDENTIFIER.fullmatch(entry['id']) and type(entry['selection_rank']) is int and
                     type(entry['context_mm']) is int and type(entry['eligible']) is bool and entry['labels'] is None
                     and entry['modality'] == e2.COLLECTIONS[entry['collection']]
                     and (entry['reason_code'] is None) == entry['eligible'])
    check(bool(good), f'{arm}: field types, crop locations and eligible/reason consistency')
    section = e2.PROTOCOL_SECTIONS[arm]
    check(all(entry['verification'].get('label') == e2.LABEL and entry['verification'].get('protocol_id') ==
              e2.PROTOCOL_ID and entry['verification'].get('protocol_section') == section and
              entry['verification'].get('mode') == 'selftest' and entry['verification'].get('preparation_attempt') == attempt
              for entry in manifest['sources']),
          f'{arm}: every source carries the Section 0.2 label, protocol id and section {section}, mode and attempt {attempt}')


def bound_path(config, paths, name):
    """The file of a name in outputs_sha256 (final outputs renamed because their attempt stopped included)."""
    if re.fullmatch(r'prepared_receipt(?:_attempt[1-9][0-9]*)?\.json', name):
        return paths['public_receipt'].with_name(name)
    if re.fullmatch(r'prepared_manifest(?:_attempt[1-9][0-9]*)?\.json', name):
        return paths['manifest'].with_name(name)
    if name == paths['public_preflight'].name:
        return paths['public_preflight']
    return config['private_base'].joinpath(*name.split('/'))


def validate_public_record(config, world, attempt, outcome, stop_code, label):
    paths = e2.destinations(config, attempt)
    record = load(paths['public_record']) if paths['public_record'].exists() else {}
    private = paths['preparation'] / 'preparation_record.json'
    bound = record.get('outputs_sha256', {})
    text = json.dumps(record)
    ok = (record.get('schema') == e2.PUBLIC_RECORD_SCHEMA and record.get('label') == e2.LABEL and
          record.get('protocol_section') == e2.PROTOCOL_SECTIONS[config['arm']] and record.get('attempt') == attempt and
          record.get('mode') == 'selftest' and record.get('outcome') == outcome and
          (record.get('stop') or {}).get('code') == stop_code and private.is_file() and
          record.get('private_run_record_sha256') == sha(private) and 'stop_private_traceback' not in record and
          paths['public_preflight'].name in bound and
          all(bound_path(config, paths, name).is_file() and sha(bound_path(config, paths, name)) == value
              for name, value in bound.items()) and
          ('prepared_manifest.json' in bound) == (outcome == 'completed') and
          isinstance(record.get('partial_outputs_renamed'), list) and
          (outcome != 'completed' or record['partial_outputs_renamed'] == []) and
          not e2.PATH_PATTERN.search(text) and json.dumps(str(world['folder']))[1:-1].casefold() not in text.casefold())
    check(ok, f'{label}: public run record ({outcome}, stop {stop_code}) binds every output and private record by '
              f'SHA-256 and is path-free')
    return record


# Parts ----------------------------------------------------------------------------------------------------------

def part_frozen_code(sandbox):
    for key, (relative, expected) in e2.FROZEN_CODE.items():
        check(sha(ROOT / relative) == expected, f'frozen {relative} has SHA-256 {expected[:8]}...')
    modules = e2.load_frozen_code('E2d')
    check(set(modules) == {'crops', 'selector'} and hasattr(modules['crops'], 'prepare') and
          hasattr(modules['selector'], 'inspect'), 'frozen modules load from their checked bytes')
    top = ast.parse((HERE / 'e2_prepare_crops.py').read_text(encoding='utf-8')).body
    check(not any(isinstance(node, (ast.Import, ast.ImportFrom)) and 'e2_plans' in ast.unparse(node) for node in top),
          'e2_plans.py is not imported when the preparer is loaded (only lazily, by the study-mode host check)')


def part_study_records(roots_path, sandbox):
    """--roots only: the frozen study records (JSON and Markdown; no image file is opened)."""
    roots = load(roots_path)
    cwd = sandbox / 'check_cwd'
    cwd.mkdir()
    process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'e2_prepare_crops.py'), 'check', 'e2c',
                              '--roots', str(roots_path)], cwd=cwd, env=child_environment(), capture_output=True,
                             text=True, encoding='utf-8')
    try:
        printed = json.loads(process.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        printed = {}
    listed = (printed.get('host_processes') or {}).get('processes') or []
    names = [entry.get('name') or entry.get('script') for entry in listed if isinstance(entry, dict)]
    check(process.returncode == 2 and printed.get('refused') == 'other_revision_processes' and
          'selftest_e2_prepare_crops.py' in names and printed.get('arm_outputs_written') is False and
          not e2.PATH_PATTERN.search(process.stdout) and not any(cwd.iterdir()),
          "check e2c (command line, study configuration): refused at the host check (exit 2), naming this self-test "
          "path-free as another revision process on the host; nothing written")
    outputs = {}
    for arm in ('E2c', 'E2d'):
        config = dict(e2.real_config(arm, roots_path), host_processes=lambda: [])
        try:
            outputs[arm] = e2.check_only(config)
        except e2.Refusal as refusal:
            outputs[arm] = {'refused': refusal.code, 'detail': refusal.detail}
        result = outputs[arm]
        preflight = result.get('revision_preflight', {})
        ready = result.get('ready_for_first_attempt')
        check(result.get('records') == 'consistent' and preflight.get('interpreter_is_ENV_ORACLE') is True and
              result.get('existing_outputs') == [] and result.get('existing_attempts') == [] and
              (result.get('host_processes') or {}).get('count') == 0 and
              (ready is True) == (preflight.get('passed') is True),
              f'check_only {arm} (study records, empty injected process listing): records consistent; no output or '
              f'attempt of the arm exists; the revision preflight ran in ENV_ORACLE (ready: {ready})')
        rule = preflight.get('e2_code_rule') or {}
        print(f'  info: revision preflight for {arm} now: passed={preflight.get("passed")}, '
              f'failed checks={preflight.get("failed_checks")}, error={preflight.get("error_type")}; E2 code rule: '
              f'required not committed={rule.get("required_files_not_committed")}, '
              f'analysis scripts={rule.get("analysis_scripts_committed")}, '
              f'E2 files not committed={rule.get("e2_files_not_committed")}', flush=True)
    e2c, e2d = outputs['E2c'], outputs['E2d']
    check(e2c.get('sources') == 12 and e2c.get('planned_entries') ==
          [f'Task06_Lung_{stem}_ctx{context}' for stem in STUDY_E2C for context in (30, 60)],
          'check e2c: 12 frozen Lung sources (ranks 1-12) and 24 planned crops (30 and 60 mm)')
    check(e2d.get('sources') == 59 and e2d.get('planned_entries') ==
          [f'Task02_Heart_{s}' for s in STUDY_B2_HEART] + [f'Task06_Lung_{s}' for s in STUDY_B2_LUNG],
          'check e2d: 59 units, 8 Heart then 51 Lung in Appendix B.2 order')
    check(list(e2d.get('flags', {})) == ['Task02_Heart_la_005'], 'check e2d: la_005 is the only flagged unit')
    check(e2d.get('shared_source_bytes') == {'Task02_Heart_la_005': [
        {'kind': 'image', 'equal_to': 'Task02_Heart_la_026', 'equal_to_kind': 'image', 'equal_to_selection_rank': 11,
         'equal_to_frozen_selected': True}]}, 'check e2d: la_005 image has the SHA-256 of frozen-selected la_026 image')
    study = e2.real_config('E2c', roots_path)
    paths = e2.destinations(study)
    check(paths['manifest'] == Path(roots['roots']['REVPRIV']) / 'E2c' / 'prepared_manifest.json' and
          paths['public_receipt'] == ROOT / 'results' / 'revision_2026_12' / 'E2c' / 'prepared_receipt.json' and
          paths['public_record'] == ROOT / 'results' / 'revision_2026_12' / 'E2c' / 'prepare_record.json' and
          study['host_processes'] is e2.e2_plans_revision_processes,
          'study configuration: REVPRIV/E2c/prepared_manifest.json; results/revision_2026_12/E2c/prepared_receipt.json '
          'and prepare_record.json; the host check of e2_plans.py is wired in')
    watched = (paths['preparation'], paths['manifest'].parent, paths['public_receipt'].parent, paths['refusals'])
    existed = [path.exists() for path in watched]
    try:
        e2.check_destinations(study)
        guard = True
    except e2.Refusal as refusal:
        guard = refusal.code == 'outputs_exist'
    check(guard and existed == [path.exists() for path in watched], 'study destinations checked without writing')
    check(all(Path(roots['roots'][key]) in study['write_roots']['forbidden'] for key in ('CLONE', 'PRIV', 'UPG', 'VAL', 'REPO')),
          'study configuration forbids private outputs in CLONE, PRIV, UPG, VAL and REPO')
    with mock.patch.object(sys, 'executable', str(roots['environments']['ENV_TOOLS'])):
        other_interpreter = refused(lambda: e2.real_config('E2c', roots_path), 'interpreter_is_not_ENV_ORACLE')
    check(other_interpreter, 'study configuration: another interpreter (ENV_TOOLS) is refused')
    check(existed == [path.exists() for path in watched] and not any(cwd.iterdir()),
          'study records: nothing written')


def synthetic_study(sandbox):
    """A synthetic clone whose freeze record binds a synthetic roots manifest, so that real_config() and main() run as
    in study mode with ROOT and REVISION_FREEZE patched (study_patches); no private record is read."""
    base = (sandbox / 'study_configuration').resolve()
    clone, other_clone = base / 'clone', base / 'other_clone'
    named = {key: base / key.lower() for key in ('PRIV', 'REVPRIV', 'UPG', 'VAL', 'REPO')}
    for folder in (clone, other_clone, *named.values()):
        folder.mkdir(parents=True)
    other_python = base / 'other_python.exe'
    other_python.write_bytes(b'')
    roots = {'roots': {'CLONE': str(clone), **{key: str(path) for key, path in named.items()}},
             'environments': {'ENV_ORACLE': sys.executable, 'ENV_TOOLS': str(other_python)}}
    roots_path = base / 'roots.json'
    roots_path.write_bytes((json.dumps(roots, indent=1) + '\n').encode('utf-8'))
    freeze = (json.dumps({'private_roots_manifest': {'sha256': sha(roots_path)}}, indent=1) + '\n').encode('utf-8')
    for folder in (clone, other_clone):
        target = folder.joinpath(*e2.REVISION_FREEZE[0].split('/'))
        target.parent.mkdir(parents=True)
        target.write_bytes(freeze)
    return {'base': base, 'clone': clone, 'other_clone': other_clone, 'named': named, 'roots_path': roots_path,
            'other_python': other_python, 'freeze_sha256': hashlib.sha256(freeze).hexdigest()}


@contextlib.contextmanager
def study_patches(study, root=None, freeze=True):
    with contextlib.ExitStack() as stack:
        stack.enter_context(mock.patch.object(e2, 'ROOT', root or study['clone']))
        if freeze:
            stack.enter_context(mock.patch.object(e2, 'REVISION_FREEZE', (e2.REVISION_FREEZE[0], study['freeze_sha256'])))
        yield


def injected(processes):
    """A replacement for e2_plans_revision_processes that returns the given listing."""
    def listing(listing=None, own_pid=None):
        return [dict(item) for item in processes]
    return listing


def part_study_configuration(sandbox):
    """real_config(), make_config() and main() as in study mode, on a synthetic clone and roots manifest."""
    study = synthetic_study(sandbox)
    named, roots_path, clone = study['named'], study['roots_path'], study['clone']
    before = tree(study['base'])
    with study_patches(study):
        config = e2.real_config('E2c', roots_path)
    paths = e2.destinations(config)
    public = clone / 'results' / 'revision_2026_12' / 'E2c'
    check(config['real'] is True and config['host_processes'] is e2.e2_plans_revision_processes and
          paths['manifest'] == named['REVPRIV'] / 'E2c' / 'prepared_manifest.json' and
          paths['refusals'] == named['REVPRIV'] / 'E2c' / 'preparation_refusals' and
          paths['public_receipt'] == public / 'prepared_receipt.json' and
          paths['public_record'] == public / 'prepare_record.json',
          'study configuration (synthetic clone and roots manifest): REVPRIV/E2c/prepared_manifest.json, '
          'results/revision_2026_12/E2c/prepared_receipt.json and prepare_record.json; the host check of e2_plans.py '
          'is wired in')
    check(all(named[key] in config['write_roots']['forbidden'] for key in ('PRIV', 'UPG', 'VAL', 'REPO')) and
          clone in config['write_roots']['forbidden'],
          'study configuration forbids private outputs in CLONE, PRIV, UPG, VAL and REPO')
    try:
        e2.check_destinations(config)
        guard = True
    except e2.Refusal:
        guard = False
    check(guard and tree(study['base']) == before, 'study destinations checked without writing')
    records = {key: {'name': key, 'path': study['base'] / 'absent', 'sha256': '0' * 64}
               for key in list(e2.PUBLIC_RECORDS) + list(e2.PRIVATE_RECORDS)}
    common = dict(real=True, priv=named['PRIV'], records=records, private_base=named['REVPRIV'] / 'E2c',
                  public_dir=public, e2d_counts=e2.E2D_COUNTS, training_pairs=e2.TRAINING_PAIRS,
                  write_roots=config['write_roots'], run_preflight=lambda: (True, {}, {}))
    rejected = []
    for host in (None, 'not callable'):
        try:
            e2.make_config('E2c', **common, host_processes=host)
            rejected.append(False)
        except ValueError:
            rejected.append(True)
    check(rejected == [True, True], 'study configuration: without a callable host process check it is rejected')

    altered = study['base'] / 'roots_other_bytes.json'
    altered.write_bytes(roots_path.read_bytes() + b'\n')
    with study_patches(study):
        other_roots = refused(lambda: e2.real_config('E2c', altered), 'roots_manifest_sha256_differs_from_freeze')
    with study_patches(study, freeze=False):
        other_freeze = refused(lambda: e2.real_config('E2c', roots_path), 'revision_freeze_sha256_differs')
    with study_patches(study, root=study['other_clone']):
        other_clone = refused(lambda: e2.real_config('E2c', roots_path), 'roots_clone_is_not_this_repository')
    with study_patches(study), mock.patch.object(sys, 'executable', str(study['other_python'])):
        other_interpreter = refused(lambda: e2.real_config('E2c', roots_path), 'interpreter_is_not_ENV_ORACLE')
    with study_patches(study), \
            mock.patch.object(sys, 'flags', types.SimpleNamespace(isolated=1, dont_write_bytecode=0, utf8_mode=1)):
        without_b = refused(lambda: e2.real_config('E2c', roots_path), 'interpreter_flags')
    check(other_roots and other_freeze and other_clone and other_interpreter and without_b,
          'study configuration refused for a roots manifest whose SHA-256 differs from the freeze, a freeze record '
          'with other bytes, another clone, another interpreter and a process without -B')
    with study_patches(study):
        code, printed = captured(lambda: e2.main(['check', 'e2c', '--roots', str(altered)]))
    check(code == 2 and bool(printed) and printed[-1].get('refused') == 'roots_manifest_sha256_differs_from_freeze',
          "command line: 'check' with that roots manifest is refused (exit 2)")

    before = tree(study['base'])
    with study_patches(study), mock.patch.object(e2, 'e2_plans_revision_processes', injected(OTHER_PROCESSES)):
        code, printed = captured(lambda: e2.main(['check', 'e2c', '--roots', str(roots_path)]))
    last = printed[-1] if printed else {}
    listed = (last.get('host_processes') or {}).get('processes') or []
    check(code == 2 and last.get('refused') == 'other_revision_processes' and
          (last.get('host_processes') or {}).get('count') == 2 and
          [entry.get('pid') for entry in listed] == [4321, 4322] and
          [entry.get('name') for entry in listed] == ['run_e6b.py', 'command line not readable'] and
          last.get('arm_outputs_written') is False and 'run_e6b.py (pid 4321)' in (last.get('detail') or '') and
          not e2.PATH_PATTERN.search(json.dumps(last)) and tree(study['base']) == before,
          "host check (command line, study configuration): 'check e2c' while another revision process runs is "
          "refused (exit 2) and prints the processes found path-free; nothing is written")
    with study_patches(study), mock.patch.object(e2, 'e2_plans_revision_processes', injected(OTHER_PROCESSES)):
        code, printed = captured(lambda: e2.main(['e2d', '--roots', str(roots_path)]))
    refusals = sorted((named['REVPRIV'] / 'E2d' / 'preparation_refusals').glob('refused_*.json'))
    record = load(refusals[0]) if len(refusals) == 1 else {}
    written = [path for path in tree(study['base']) if path not in before]
    text = json.dumps(record)
    check(code == 2 and record.get('mode') == 'study' and record.get('selftest') is False and
          record.get('schema') == e2.REFUSAL_SCHEMA and record.get('label') == e2.LABEL and
          record.get('refused', {}).get('code') == 'other_revision_processes' and
          (record.get('host_processes') or {}).get('count') == 2 and
          record.get('checks') == {'no_other_revision_process_at_start': False} and
          written == ['revpriv/E2d', 'revpriv/E2d/preparation_refusals',
                      f"revpriv/E2d/preparation_refusals/{refusals[0].name if refusals else ''}"] and
          bool(printed) and printed[-1].get('refused') == 'other_revision_processes' and
          not e2.PATH_PATTERN.search(text) and json.dumps(str(study['base']))[1:-1].casefold() not in text.casefold(),
          "host check (command line, study configuration): 'e2d' while another revision process runs is refused "
          "(exit 2) before anything else is read; only the path-free private refusal record is written")


def part_command_line(sandbox):
    """The script as a command: a roots manifest other than the frozen one and missing interpreter flags."""
    cwd = sandbox / 'command_cwd'
    cwd.mkdir()
    fake_roots = sandbox / 'roots_synthetic.json'
    fake_roots.write_text(json.dumps({'roots': {}, 'environments': {}}) + '\n', encoding='utf-8')
    process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'e2_prepare_crops.py'), 'check', 'e2c',
                              '--roots', str(fake_roots)], cwd=cwd, env=child_environment(), capture_output=True,
                             text=True, encoding='utf-8')
    try:
        printed = json.loads(process.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        printed = {}
    check(process.returncode == 2 and printed.get('refused') == 'roots_manifest_sha256_differs_from_freeze' and
          not any(cwd.iterdir()),
          "command line: 'check' with a roots manifest whose SHA-256 differs from the freeze is refused (exit 2); "
          "nothing written")
    probe = sandbox / 'flags_probe' / 'scripts' / 'revision_2026_12'
    probe.mkdir(parents=True)
    for name in ('e2_prepare_crops.py', 'preflight.py'):
        shutil.copyfile(HERE / name, probe / name)
    results = []
    for flags in (['-I', '-X', 'utf8'], ['-B', '-X', 'utf8'], ['-I', '-B']):
        process = subprocess.run([sys.executable, *flags, str(probe / 'e2_prepare_crops.py'), 'check', 'e2c',
                                  '--roots', str(fake_roots)], cwd=cwd, env=child_environment(), capture_output=True,
                                 text=True, encoding='utf-8')
        results.append(process.returncode == 2 and '"interpreter_flags"' in process.stdout)
    check(all(results) and not (probe / '__pycache__').exists() and not any(cwd.iterdir()),
          'command line (copy outside the repository): without -B, -I or -X utf8 the script refuses before importing '
          'from its folder; no __pycache__')


def part_atomic_records(sandbox):
    """Records are written once, through a temporary name."""
    folder = sandbox / 'atomic_records'
    folder.mkdir()
    target = folder / 'record.json'
    e2.write_new_json(target, {'value': 1})
    try:
        e2.write_new_json(target, {'value': 2})
        overwritten = True
    except FileExistsError:
        overwritten = False
    with mock.patch.object(e2.os, 'fsync', side_effect=OSError('synthetic disk failure')):
        try:
            e2.write_new_json(folder / 'interrupted.json', {'value': 3})
            interrupted = False
        except OSError:
            interrupted = True
    check(load(target) == {'value': 1} and not overwritten and interrupted and
          not (folder / 'interrupted.json').exists() and len(list(folder.glob('interrupted.json.*.partial'))) == 1 and
          not list(folder.glob('record.json.*')),
          'records: written once through a temporary name; an interrupted write leaves no file under the final name')
    check(all(e2.PATH_PATTERN.search(value) for value in (FAKE_WINDOWS_PATH, FAKE_POSIX_PATH, 'file:' + 'x.json',
                                                          '\\\\' + 'server\\share', 'Q:' + '\\x')) and
          not e2.PATH_PATTERN.search('preparation_attempt2/crop_receipt.json'),
          'path guard: drive, UNC, home and file: forms are caught (as run_e2.PATH_PATTERN); relative names pass')


def gate_source(files, analysis=None, pattern=None):
    """A synthetic preparer that defines the three gate literals."""
    analysis = e2.E2_ANALYSIS_PATTERN if analysis is None else analysis
    pattern = e2.E2_FILE_PATTERN if pattern is None else pattern
    return f'E2_REQUIRED_FILES = {tuple(files)!r}\nE2_ANALYSIS_PATTERN = {analysis!r}\nE2_FILE_PATTERN = {pattern!r}\n'


def part_gate(sandbox):
    """E2 code rule (Section 1.4, stricter reading; cross-component contract item 1)."""
    own = {name: getattr(e2, name) for name in e2.E2_GATE_NAMES}
    check(e2.E2_REQUIRED_FILES == CONTRACT_FILES and len(set(e2.E2_REQUIRED_FILES)) == 14,
          'E2 code gate: E2_REQUIRED_FILES is the 14-file tuple of cross-component contract item 1, in its order (the '
          'two preparers, e2_plans.py, predict_states.py, run_e2.py and analysis/e2_analysis.py, each with its '
          'self-test: selftest_e2_launcher.py, selftest_e2p.py and selftest_e2_analysis.py included; preflight.py and '
          'revision_harness.py)')
    check(e2.gate_constants(HERE / 'e2_prepare_crops.py') == own,
          'E2 code gate: the three gate literals are read back from the syntax tree of e2_prepare_crops.py')
    peer = e2.gate_constants(HERE / 'e2e_prepare.py')
    peer_files = None if peer is None else len(peer.get('E2_REQUIRED_FILES', ()))
    check(peer == own, 'E2 code gate: e2e_prepare.py defines the identical gate (same 14 files in the same order, same '
                       'patterns; compared as literals, as e2_plans.study_gate does)'
          + ('' if peer == own else f' [e2e_prepare.py gives {peer_files} files]'))
    listed = e2.launcher_code(HERE / 'run_e2.py')
    check(listed is not None and set(listed) <= set(e2.E2_REQUIRED_FILES),
          f'E2 code gate: the launcher list E2_CODE of run_e2.py ({None if listed is None else len(listed)} files, read '
          f'from its syntax tree) lies within E2_REQUIRED_FILES')
    complete = {'code_files_sha256': {path: '0' * 64 for path in e2.E2_REQUIRED_FILES},
                'untracked_files_not_part_of_this_run': ['scripts/revision_2026_12/run_e9.py']}
    real = e2.e2_code_rule(complete)
    check(real['launcher_code_files_not_required'] == [] and real['required_files'] == list(CONTRACT_FILES) and
          real['launcher_code_files'] == (None if listed is None else list(listed)),
          'E2 code rule with the real run_e2.py and the 14-file list: launcher_code_files_not_required == []')
    check(real['passed'] is True and real['same_gate'] is True,
          'E2 code rule on a complete synthetic record with the real e2e_prepare.py and run_e2.py: passed')

    folder = sandbox / 'gate_peers'
    folder.mkdir()

    def write(name, text):
        path = folder / name
        path.write_text(text, encoding='utf-8')
        return path
    identical = write('identical.py', '"""Synthetic peer."""\nimport sys\n' + gate_source(e2.E2_REQUIRED_FILES))
    swapped = list(e2.E2_REQUIRED_FILES)
    swapped[6], swapped[7] = swapped[7], swapped[6]
    peers = {'fewer files': write('fewer.py', gate_source([path for path in e2.E2_REQUIRED_FILES
                                                           if not path.endswith('/selftest_e2p.py')])),
             'another order': write('reordered.py', gate_source(swapped)),
             'another pattern': write('pattern.py', gate_source(e2.E2_REQUIRED_FILES, pattern=e2.E2_FILE_PATTERN + '?')),
             'defined twice': write('twice.py', gate_source(e2.E2_REQUIRED_FILES) + gate_source(e2.E2_REQUIRED_FILES)),
             'not a literal': write('computed.py', 'FILES = ()\n' + gate_source(e2.E2_REQUIRED_FILES).replace(
                 repr(tuple(e2.E2_REQUIRED_FILES)), 'tuple(FILES)', 1)),
             'absent': folder / 'absent.py'}
    inside = write('launcher_inside.py', "CODE_DIRECTORY = 'scripts/revision_2026_12'\nE2_CODE = tuple(f'{CODE_DIRECTORY}"
                   "/{name}' for name in ('run_e2.py', 'e2_plans.py', 'preflight.py', 'revision_harness.py'))\n")
    literal = write('launcher_literal.py', "E2_CODE = ['scripts/revision_2026_12/run_e2.py', "
                    "'scripts/revision_2026_12/analysis/e2_analysis.py']\n")
    outside = write('launcher_outside.py', "CODE_DIRECTORY = 'scripts/revision_2026_12'\nE2_CODE = tuple(f'{CODE_DIRECTORY}"
                    "/{name}' for name in ('run_e2.py', 'run_e2_helpers.py'))\n")
    unreadable = {'not a literal': write('launcher_computed.py', "NAMES = ('run_e2.py',)\nCODE_DIRECTORY = "
                                         "'scripts/revision_2026_12'\nE2_CODE = tuple(f'{CODE_DIRECTORY}/{name}' for name "
                                         "in NAMES)\n"),
                  'unparsable': write('launcher_broken.py', 'E2_CODE = (\n'),
                  'defined twice': write('launcher_twice.py', "E2_CODE = ['a.py']\nE2_CODE = ['b.py']\n"),
                  'absent': folder / 'launcher_absent.py'}
    check(e2.gate_constants(identical) == own and all(e2.gate_constants(path) != own for path in peers.values()) and
          e2.launcher_code(inside) == tuple(f'scripts/revision_2026_12/{name}' for name in (
              'run_e2.py', 'e2_plans.py', 'preflight.py', 'revision_harness.py')) and
          e2.launcher_code(literal) == ('scripts/revision_2026_12/run_e2.py', 'scripts/revision_2026_12/analysis/e2_analysis.py')
          and all(e2.launcher_code(path) is None for path in unreadable.values()),
          'E2 code gate: gate literals and launcher lists are read from synthetic syntax trees (the f-string tuple and '
          'plain list forms; nothing for a computed, unparsable, twice-defined or absent list)')

    def rule(record, peer=identical, launcher=inside):
        return e2.e2_code_rule(record, peer=peer, launcher=launcher)
    peer_rules = {label: rule(complete, peer=path) for label, path in peers.items()}
    check(rule(complete)['passed'] and rule(complete, launcher=literal)['passed'] and
          not any(value['passed'] or value['same_gate'] for value in peer_rules.values()),
          'E2 code rule: a peer gate with fewer files, another order, another pattern, defined twice, not a literal or '
          'absent fails (same_gate false)')
    beyond = rule(complete, launcher=outside)
    unread = {label: rule(complete, launcher=path) for label, path in unreadable.items()}
    check(not beyond['passed'] and beyond['launcher_code_files_not_required'] == ['scripts/revision_2026_12/run_e2_helpers.py']
          and all(not value['passed'] and value['launcher_code_files_not_required'] is None for value in unread.values()),
          'E2 code rule: a launcher file outside E2_REQUIRED_FILES fails and is listed; a launcher list that cannot be '
          'read fails')

    def without(suffix):
        return dict(complete, code_files_sha256={path: value for path, value in complete['code_files_sha256'].items()
                                                 if not path.endswith(suffix)})
    cases = [(complete, None), (without('/analysis/e2_analysis.py'), 'analysis/e2_analysis.py'),
             (without('/predict_states.py'), 'predict_states.py'), (without('/run_e2.py'), 'run_e2.py'),
             (without('/selftest_e2e_prepare.py'), 'selftest_e2e_prepare.py'),
             (without('/selftest_e2_launcher.py'), 'selftest_e2_launcher.py'),
             (without('/selftest_e2p.py'), 'selftest_e2p.py'),
             (without('/selftest_e2_analysis.py'), 'selftest_e2_analysis.py'),
             (without('/revision_harness.py'), 'revision_harness.py')]
    results = [rule(record) for record, _ in cases]
    check([value['passed'] for value in results] == [True] + [False] * (len(cases) - 1) and
          all(value['required_files_not_committed'] == ([] if name is None else [f'scripts/revision_2026_12/{name}'])
              for value, (_, name) in zip(results, cases)) and
          results[1]['analysis_scripts_committed'] == [],
          'E2 code rule: every required file committed (the analysis script, predict_states.py, run_e2.py, '
          'revision_harness.py and the self-tests selftest_e2e_prepare.py, selftest_e2_launcher.py, selftest_e2p.py and '
          'selftest_e2_analysis.py included); each missing one is listed')
    untracked = [rule(dict(complete, untracked_files_not_part_of_this_run=[name])) for name in (
        'scripts/revision_2026_12/run_e2_helpers.py', 'scripts/revision_2026_12/analysis/e2_tables.py',
        'scripts/revision_2026_12/selftest_e2_extra.py')]
    check(not any(value['passed'] for value in untracked) and
          untracked[0]['e2_files_not_committed'] == ['scripts/revision_2026_12/run_e2_helpers.py'] and
          not rule({'error_type': 'CalledProcessError'})['passed'],
          'E2 code rule: an untracked E2 file (launcher helper, analysis script, self-test) or an unreadable preflight '
          'record fails')


def part_binding(sandbox):
    """Pre-execution amendment (cross-component contract item 2) on synthetic readings and protocol texts."""
    folder = sandbox / 'binding'
    folder.mkdir()
    readings = ({'id': 'E2-PR01', 'sections': '1.4', 'rule': 'Synthetic rule one: every E2 file is committed first.'},
                {'id': 'E2-PR07', 'sections': '1.5, 7.2',
                 'rule': 'Synthetic rule two — "quoted", with text beyond ASCII.'})
    source = folder / 'e2_plans_synthetic.py'
    source.write_text(f'E2_PREPARATION_READINGS = {readings!r}\n', encoding='utf-8')
    canonical = json.dumps(list(readings), sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    digest = hashlib.sha256(canonical.encode('utf-8')).hexdigest()
    lines = [f"  - {entry['id']} (Section {entry['sections']}): {entry['rule']}" for entry in readings]
    check(e2.preparation_readings(source) == readings and e2.readings_sha256(readings) == digest and
          e2.reading_lines(readings) == lines,
          'binding: the readings are read from the syntax tree; their SHA-256 is that of the canonical JSON (sorted '
          'keys, compact separators, UTF-8, no NaN) and each reading line is "  - <id> (Section <sections>): <rule>"')

    def text(*blocks):
        return '\n'.join(line for block in blocks for line in block) + '\n'
    entry = ['### D9: E2 preparation pre-execution amendment: readings bound before execution',
             '- UTC time: 2026-12-05T00:00:00Z',
             f'- Reason: synthetic; the readings are bound with SHA-256 {digest} (canonical JSON of the list below).',
             *lines, '- Results affected: E2 (synthetic).']
    head = ['# Deviations', '', '### D8: An earlier entry', '- Reason: unrelated.', '']
    tail = ['', '### D10: A later entry', '- Reason: unrelated.']
    deviations = {
        'recorded': (text(head, entry, tail), 'D9'),
        'one line changed': (text(head, entry, tail).replace(lines[1], lines[1].replace('two', 'Two')), None),
        'the SHA-256 only': (text(head, [line for line in entry if line not in lines], tail), None),
        'the lines only': (text(head, [entry[0], *lines], tail), None),
        'two such entries': (text(head, entry, [''], [entry[0].replace('D9', 'D11'), *entry[1:]], tail), None),
        'an entry split in two': (text(head, entry[:3], ['', '### D10: The reading lines', *lines]), None),
        'a line extended': (text(head, entry, tail).replace(lines[0], lines[0] + ' (extended)'), None),
        'the lines after a heading': (text(head, entry[:3], ['', '## A level-2 heading'], lines, tail), None),
        'an empty file': ('', None)}
    found = {label: e2.readings_rule(value, source)['recorded_in'] for label, (value, _) in deviations.items()}
    check(found == {label: expected for label, (_, expected) in deviations.items()} and
          e2.readings_rule(deviations['recorded'][0], source)['passed'] and
          e2.readings_rule(deviations['recorded'][0], source)['readings_sha256'] == digest,
          'binding (DEVIATIONS.md): one "### D<n>:" entry with the SHA-256 and every reading line verbatim passes (D9); '
          'one line changed, the SHA-256 only, the lines only, two such entries, an entry split in two, a line '
          'extended, the lines after a heading and an empty file are refused')

    heading = e2.E2_SECTION_HEADING
    lead = f'**Preparation and plans (synthetic).** The readings are bound with SHA-256 `{digest}` in D9.'
    earlier = ['# Clarifications', '', '## E1 — An earlier experiment', '- unrelated', '', '---', '']
    later = ['', '---', '', '## E2-P — Header-only predictions (Section 7.1)', '']
    clarifications = {
        'inside the section': (text(earlier, [heading, '', lead, '1. **Order.** synthetic.'], later), True),
        'under a level-3 heading inside it': (text(earlier, [heading, '', '### Preparation', lead], later), True),
        'in a later section': (text(earlier, [heading, '', '1. **Order.** synthetic.'], later, [lead]), False),
        "after the section's '---'": (text(earlier, [heading, '', '1. **Order.**', '---', lead]), False),
        'before the heading': (text(earlier[:-2], [lead, '', '---', ''], [heading, '', '1. **Order.**'], later), False),
        'with the heading twice': (text(earlier, [heading, '', lead], later, [heading, '', lead]), False),
        'under a heading with a trailing space': (text(earlier, [heading + ' ', '', lead], later), False),
        'under a heading with another dash': (text(earlier, [heading.replace('—', '-'), '', lead], later), False),
        'in an empty file': ('', False)}
    passed = {label: e2.clarifications_rule(value, source)['passed'] for label, (value, _) in clarifications.items()}
    check(heading == '## E2 — Coverage extension (Section 7)' and
          passed == {label: expected for label, (_, expected) in clarifications.items()} and
          e2.clarifications_rule(clarifications['inside the section'][0], source)['readings_sha256'] == digest,
          'binding (CLARIFICATIONS.md): the SHA-256 inside the section headed "## E2 — Coverage extension '
          '(Section 7)" passes; in a later section, after the section\'s "---", before the heading, with the heading '
          'twice, under a heading with a trailing space or another dash, or in an empty file it is refused')
    try:
        import e2_plans as plans  # noqa: PLC0415  (standard library, same folder)
        reason = None
    except Exception as error:  # noqa: BLE001
        plans, reason = None, type(error).__name__
    helpers = ('E2_SECTION_HEADING', 'clarification_section', 'amendment_recorded', 'readings_sha256', 'reading_lines')
    missing = [name for name in helpers if plans is not None and not hasattr(plans, name)]
    same = plans is not None and not missing and plans.E2_SECTION_HEADING == heading and \
        plans.readings_sha256(readings) == digest and plans.reading_lines(readings) == lines and \
        all(plans.clarification_section(value) == e2.clarification_section(value)
            for value, _ in clarifications.values()) and \
        all(plans.amendment_recorded(value, readings, digest) == e2.amendment_recorded(value, readings, digest)
            for value, _ in deviations.values())
    why = reason or (('missing ' + ','.join(missing)) if missing else 'results differ')
    check(same, 'binding: the same heading, SHA-256, reading lines, E2 section and recorded entry as the shared '
                'helpers of e2_plans.py (cross-component contract item 2)' + ('' if same else f' [e2_plans: {why}]'))

    def preflight_with(deviations_text, clarifications_text):
        with mock.patch.dict(os.environ), \
                mock.patch.object(e2.revision_preflight, 'preflight', return_value=(True, {'selftest_stub': True}, {})), \
                mock.patch.object(e2, 'e2_code_rule', return_value={'passed': True}), \
                mock.patch.object(e2, 'preparation_readings', return_value=readings), \
                mock.patch.object(e2, 'read_deviations', return_value=deviations_text), \
                mock.patch.object(e2, 'read_clarifications', return_value=clarifications_text):
            return e2.real_preflight(folder / 'roots_not_read.json', 'E2c', sys.executable)
    both = preflight_with(deviations['recorded'][0], clarifications['inside the section'][0])
    outside = preflight_with(deviations['recorded'][0], clarifications['in a later section'][0])
    no_lines = preflight_with(deviations['the SHA-256 only'][0], clarifications['inside the section'][0])
    check(both[0] is True and both[1]['preparation_readings']['recorded_in'] == 'D9' and
          both[1]['preparation_clarifications']['passed'] is True and both[1]['interpreter_is_ENV_ORACLE'] is True and
          outside[0] is False and outside[1]['preparation_readings']['passed'] is True and
          outside[1]['preparation_clarifications']['passed'] is False and
          no_lines[0] is False and no_lines[1]['preparation_readings']['passed'] is False and
          no_lines[1]['preparation_clarifications']['passed'] is True,
          'binding: real_preflight() passes only with both records; the SHA-256 outside the E2 section of '
          'CLARIFICATIONS.md, or a DEVIATIONS.md entry without the reading lines, refuses the launch')


def part_mirror(world, folder):
    crops = e2.load_frozen_code('E2c')['crops']
    ledger = world['priv'] / 'selected_inputs.jsonl'
    result = e2.prepare_contexts(crops, ledger, folder / 'crops', folder / 'crop_receipt.json', folder / 'cropped_inputs.json',
                                 [(10.0, '')])
    check(result['planned_source_volumes'] == 24, 'mirror: 24 ledger rows')
    check((folder / 'crop_receipt.json').read_bytes() == (world['records_dir'] / 'crop_receipt.json').read_bytes(),
          'mirror: prepare_contexts() at 10 mm writes a receipt byte-identical to the frozen prepare() receipt')
    frozen_files = sorted(path.name for path in (world['priv'] / 'crops').iterdir())
    mirror_files = sorted(path.name for path in (folder / 'crops').iterdir())
    check(frozen_files == mirror_files and len(frozen_files) == 48 and all(
        (folder / 'crops' / name).read_bytes() == (world['priv'] / 'crops' / name).read_bytes() for name in frozen_files),
        'mirror: the 48 crop files are byte-identical to those of the frozen prepare()')
    frozen_manifest, mirror_manifest = load(world['priv'] / 'cropped_inputs.json'), load(folder / 'cropped_inputs.json')

    def by_name(manifest, crop_folder):
        crop_folder = crop_folder.resolve()
        names = {key: {kind: Path(value).name for kind, value in entry.items()} for key, entry in manifest.items()}
        located = all(Path(value).is_absolute() and Path(value).parent == crop_folder
                      for entry in manifest.values() for value in entry.values())
        return names, located

    frozen_names, frozen_located = by_name(frozen_manifest, world['priv'] / 'crops')
    mirror_names, mirror_located = by_name(mirror_manifest, folder / 'crops')
    check(list(frozen_manifest) == list(mirror_manifest) and frozen_names == mirror_names and frozen_located and
          mirror_located and all(list(entry) == ['image', 'mask'] for entry in mirror_manifest.values()),
          'mirror: path manifest has the same entries in the same order, naming files of the same names, each in its '
          'own output folder (only the absolute folders differ)')
    for contexts, label in (([(10.0, ''), (30.0, '')], 'duplicate suffix'), ([(-1.0, '_x')], 'negative context'),
                            ([(float('nan'), '_x')], 'non-finite context'), ([(30.0, '_CTX')], 'unsafe suffix')):
        target = folder / ('refused_' + label.replace(' ', '_'))
        try:
            e2.prepare_contexts(crops, ledger, target / 'crops', target / 'r.json', target / 'm.json', contexts)
            ok = False
        except ValueError:
            ok = not target.exists()
        check(ok, f'mirror: {label} refused before any write')
    rows = [json.loads(line) for line in ledger.read_text(encoding='utf-8').splitlines()]
    for mutate, label in ((lambda r: r.__setitem__(1, dict(r[0])), 'duplicate identity'),
                          (lambda r: r[0].update(source_basename='../escape.nii.gz'), 'unsafe basename'),
                          (lambda r: r[0].update(exclusion_reasons=[FAKE_WINDOWS_PATH]), 'raw reason text')):
        changed = [dict(row) for row in rows]
        mutate(changed)
        target = folder / ('refused_' + label.replace(' ', '_'))
        target.mkdir()
        bad = target / 'ledger.jsonl'
        bad.write_text(''.join(json.dumps(row) + '\n' for row in changed), encoding='utf-8')
        try:
            e2.prepare_contexts(crops, bad, target / 'crops', target / 'r.json', target / 'm.json', [(30.0, '_ctx30')])
            ok = False
        except ValueError:
            ok = not (target / 'crops').exists() and not (target / 'r.json').exists()
        check(ok, f'mirror: {label} in the ledger refused before any write')


def part_e2c(world, out):
    config = synthetic_config('E2c', world, out)
    code, refusal = run_arm(config)
    check(code == 0 and refusal is None, 'E2c: synthetic run completed')
    if code != 0:
        return
    paths = e2.destinations(config)
    prep = paths['preparation']
    manifest, receipt = load(paths['manifest']), load(paths['public_receipt'])
    validate_interface(manifest, receipt, 'E2c', config, world)
    lung = world['names']['Task06_Lung'][:12]
    expected = [f"{unit_id('Task06_Lung', name)}_ctx{context}" for name in lung for context in (30, 60)]
    entries = manifest['sources']
    check([entry['id'] for entry in entries] == expected, 'E2c: 24 entries, ranks 1-12, contexts 30 then 60 mm')
    check(all(entry['eligible'] and entry['reason_code'] is None and entry['collection'] == 'Task06_Lung'
              for entry in entries), 'E2c: all 24 prepared and verified')
    check([entry['context_mm'] for entry in entries] == [30, 60] * 12 and
          [entry['selection_rank'] for entry in entries] == [rank for rank in range(1, 13) for _ in (0, 1)],
          'E2c: context_mm and selection_rank per entry')
    check(all(entry['verification']['procedure']['changed_parameters'] == {'context_mm': float(entry['context_mm'])}
              for entry in entries), 'E2c: the only changed parameter is context_mm')
    check(all(entry['verification']['source_sha256']['before_any_output'] == {'image': 'equal', 'mask': 'equal'} and
              entry['verification']['source_sha256']['checked_immediately_before_decoding'] is True for entry in entries),
          'E2c: source hash states before any output and immediately before decoding')
    frozen = {record['id']: record for record in world['receipt']['records']}
    bounds, dtypes, ok_all = {}, set(), True
    for entry in entries:
        ok, results, box_bounds, dtype = independent_crop_check(world, entry, float(entry['context_mm']))
        ok_all &= ok
        if not ok:
            print('  detail', entry['id'], results)
        bounds[entry['id']] = box_bounds
        dtypes.add(dtype)
    check(ok_all, 'E2c: every crop independently re-verified (bounds, values, dtype, ROI, corners, header, hashes)')
    check({'float32', 'float64'} <= dtypes, 'E2c: float32 and scaled int16 (decoded float64) sources covered')
    nested = True
    for name in lung:
        base = unit_id('Task06_Lung', name)
        low10, up10 = frozen[base]['lower_index'], frozen[base]['upper_index_exclusive']
        (low30, up30), (low60, up60) = bounds[base + '_ctx30'], bounds[base + '_ctx60']
        nested &= all(a <= b <= c for a, b, c in zip(low60, low30, low10)) and \
            all(a <= b <= c for a, b, c in zip(up10, up30, up60))
    check(nested, 'E2c: 10-mm (frozen) within 30-mm within 60-mm bounds for every source')
    clipped = [bounds[unit_id('Task06_Lung', lung[2]) + '_ctx30'][0][0] == 0,
               bounds[unit_id('Task06_Lung', lung[8]) + '_ctx60'][1][2] == 36]
    check(all(clipped), 'E2c: clipping at the field of view (edge ROI sources)')
    replicas = [unit_id('Task06_Lung', name) + '_replica10' for name in lung]
    replica_folder = prep / 'replication_10mm'
    check([record['id'] for record in load(replica_folder / 'crop_receipt.json')['records']] == replicas and
          list(load(replica_folder / 'cropped_inputs.json')) == replicas and
          sorted(path.name for path in (replica_folder / 'crops').iterdir()) ==
          sorted(f'{name}_{kind}.nii.gz' for name in replicas for kind in ('image', 'mask')),
          'E2c: the 10-mm replicas carry their own identifiers (TASK_BASENAME_replica10) in crops, receipt and path manifest')
    replication = load(prep / 'replication_check.json')
    ids = [unit_id('Task06_Lung', name) for name in lung]
    check(replication['gate_passed'] and replication['equal_sources'] == ids and replication['differing_sources'] == [] and
          replication['technical_failures'] == [] and replication['byte_identical_sources'] == 12 and
          all(row['outcome'] == 'equal' and row['record_identical'] for row in replication['sources']),
          'E2c: 10-mm replication reproduces all 12 frozen records, byte-identical in this environment')
    check(all(entry['verification']['frozen_10mm_replication']['outcome'] == 'equal' and
              entry['verification']['frozen_10mm_replication']['record_fields_equal'] for entry in entries),
          'E2c: replication summary carried into every entry')
    crop_receipt = load(prep / 'crop_receipt.json')
    check(crop_receipt['schema_version'] == 'clinical-crop-receipt-1' and len(crop_receipt['records']) == 24 and
          crop_receipt['planned_source_volumes'] == 12 and crop_receipt['active_id'] is None and
          all(record['status'] == 'prepared_and_verified' for record in crop_receipt['records']),
          'E2c: private crop receipt in the frozen format, 24 records')
    check(list(load(prep / 'cropped_inputs.json')) == expected, 'E2c: private path manifest lists the 24 crops')
    frozen_lines = [line for line in (world['priv'] / 'selected_inputs.jsonl').read_text(encoding='utf-8').splitlines()
                    if json.loads(line)['task'] == 'Task06_Lung']
    check((prep / 'selected_inputs.jsonl').read_text(encoding='utf-8').splitlines() == frozen_lines,
          'E2c: the ledger holds the 12 frozen Lung ledger lines unchanged')
    preflight = load(paths['public_preflight'])
    check(preflight['passed'] and preflight['attempt'] == 1 and preflight['technical_retry'] is None and
          preflight['sources']['checked'] == 12 and preflight['sources']['differ'] == [] and
          preflight['sources']['unavailable'] == [] and preflight['planned_entries'] == expected and
          preflight['selftest'] is True and preflight['label'] == e2.LABEL and
          not e2.PATH_PATTERN.search(json.dumps(preflight)),
          'E2c: public preflight record (sources checked before any output), path-free')
    record = load(prep / 'preparation_record.json')
    check(record['outcome'] == 'completed' and record['outputs_sha256']['prepared_manifest.json'] == sha(paths['manifest'])
          and record['outputs_sha256']['prepared_receipt.json'] == sha(paths['public_receipt']) and
          record['stop_private_traceback'] is None and record['attempt'] == 1 and
          'utc' in record['power_state_start'] and 'utc' in record['power_state_end'],
          'E2c: private run record completed with output hashes and power state at start and end')
    public = validate_public_record(config, world, 1, 'completed', None, 'E2c')
    check(public.get('outputs_sha256', {}).get('preparation/replication_check.json') == sha(prep / 'replication_check.json')
          and public.get('outputs_sha256', {}).get('preparation/replication_10mm/crop_receipt.json') ==
          sha(replica_folder / 'crop_receipt.json'), 'E2c: public run record binds the replication records')
    code, refusal = run_arm(config)
    check(code is None and refusal is not None and refusal.code == 'outputs_exist', 'E2c: a second run is refused')


def part_e2d(world, out):
    config = synthetic_config('E2d', world, out)
    code, refusal = run_arm(config)
    check(code == 0 and refusal is None, 'E2d: synthetic run completed')
    if code != 0:
        return
    paths = e2.destinations(config)
    prep = paths['preparation']
    manifest, receipt = load(paths['manifest']), load(paths['public_receipt'])
    validate_interface(manifest, receipt, 'E2d', config, world)
    heart, lung = world['names']['Task02_Heart'], world['names']['Task06_Lung']
    ids = [unit_id('Task02_Heart', name) for name in heart[12:]] + [unit_id('Task06_Lung', name) for name in lung[12:]]
    entries = {entry['id']: entry for entry in manifest['sources']}
    check([entry['id'] for entry in manifest['sources']] == ids, 'E2d: 7 entries in Appendix B.2 order (Heart, then Lung)')
    check(all(entry['context_mm'] == 10 and entry['verification']['procedure']['changed_parameters'] == {}
              for entry in manifest['sources']), 'E2d: frozen 10-mm procedure unchanged')
    h13, h14, h15, l13, l14, l15, l16 = (entries[identity] for identity in ids)
    check(h13['eligible'] and h13['verification']['flags'] and h13['verification']['flags'][0]['code'] == 'appendix_b2_flagged',
          'E2d: flagged unit prepared and flagged')
    check(h13['verification']['shared_source_bytes'] == [
        {'kind': 'image', 'equal_to': unit_id('Task02_Heart', heart[10]), 'equal_to_kind': 'image',
         'equal_to_selection_rank': 11, 'equal_to_frozen_selected': True}],
        'E2d: image bytes shared with a frozen-selected source are recorded')
    check(not h14['eligible'] and h14['reason_code'] == 'source_excluded' and
          h14['verification']['eligibility']['exclusion_reasons'] ==
          ['mask:foreground_fewer_than_8_voxels', 'mask:foreground_not_3d_extent'] and h14['image'] is None,
          'E2d: fewer than 8 ROI voxels without 3-D extent stays as source_excluded with both frozen codes')
    check(not h15['eligible'] and h15['reason_code'] == 'source_excluded' and
          h15['verification']['eligibility']['exclusion_reasons'] == ['image:units_not_mm'],
          'E2d: metre units stay as source_excluded (image:units_not_mm)')
    check(not l14['eligible'] and l14['reason_code'] == 'preparation_or_verification_failed' and
          l14['verification']['eligibility']['source_eligible'] is True and
          l14['verification']['crop']['exception_type'] == 'ValueError' and l14['image'] is None,
          'E2d: verification beyond 0.0001 mm stays as preparation_or_verification_failed (source eligible)')
    check(all(entry['eligible'] for entry in (l13, l15, l16)), 'E2d: oblique, plain and scaled int16 Lung prepared')
    check(all(entry['verification']['source_sha256']['before_any_output'] == {'image': 'equal', 'mask': 'equal'} and
              entry['verification']['source_sha256']['before_eligibility'] == {'image': 'equal', 'mask': 'equal'} and
              entry['source_image_sha256'] is not None and entry['source_mask_sha256'] is not None
              for entry in manifest['sources']), 'E2d: source hash states before any output and before eligibility')
    ok_all, dtypes = True, set()
    for entry in (h13, l13, l15, l16):
        ok, results, _, dtype = independent_crop_check(world, entry, 10.0)
        ok_all &= ok
        dtypes.add(dtype)
        if not ok:
            print('  detail', entry['id'], results)
    check(ok_all and 'float64' in dtypes, 'E2d: every prepared crop independently re-verified')
    check(all(entry['verification']['eligibility']['radaccord_imported'] is False and
              entry['verification']['eligibility']['procedure']['function'] == 'inspect()'
              for entry in manifest['sources']), 'E2d: eligibility by the frozen inspect(), RadAccord not imported')
    check('radaccord' not in sys.modules, 'E2d: radaccord absent from the process')
    preflight = load(paths['public_preflight'])
    check(preflight['passed'] and preflight['sources']['checked'] == 7 and preflight['planned_entries'] == ids and
          not e2.PATH_PATTERN.search(json.dumps(preflight)), 'E2d: public preflight record, path-free')
    eligibility = load(prep / 'source_eligibility.json')
    check(eligibility['schema'] == 'radaccord-new-clinical-eligibility-1' and eligibility['selected_slots'] == 7 and
          eligibility['eligible_slots'] == 5 and eligibility['excluded_slots'] == 2,
          'E2d: eligibility record in the frozen format (7 units, 5 eligible, 2 excluded)')
    statuses = [record['status'] for record in load(prep / 'crop_receipt.json')['records']]
    check(statuses == ['prepared_and_verified', 'source_excluded', 'source_excluded', 'prepared_and_verified',
                       'preparation_failed', 'prepared_and_verified', 'prepared_and_verified'],
          'E2d: frozen prepare() receipt states')
    ledger = [json.loads(line) for line in (prep / 'selected_inputs.jsonl').read_text(encoding='utf-8').splitlines()]
    check(len(ledger) == 7 and all(Path(row['image']).is_absolute() for row in ledger) and
          (prep / 'selected_inputs.jsonl').read_text(encoding='utf-8').splitlines()[0] == json.dumps(ledger[0], sort_keys=True),
          'E2d: private ledger in the frozen format (sorted keys, absolute paths)')
    validate_public_record(config, world, 1, 'completed', None, 'E2d')


def part_refusals(world, sandbox):
    out = world['folder'] / 'out'
    e2c_done = synthetic_config('E2c', world, out)
    fresh = dict(e2c_done, private_base=world['folder'] / 'out_public_only' / 'REVPRIV' / 'E2c',
                 write_roots=dict(e2c_done['write_roots'], private=world['folder'] / 'out_public_only' / 'REVPRIV'))
    check(refused(lambda: e2.check_destinations(fresh), 'outputs_exist'), 'refusal: an existing public receipt alone blocks a run')
    inside_repository = dict(e2c_done, private_base=ROOT / 'results' / 'revision_2026_12' / '_e2_guard' / 'E2c',
                             write_roots=dict(e2c_done['write_roots'], private=ROOT))
    check(refused(lambda: e2.check_destinations(inside_repository), 'private_destination_not_allowed') and
          not (ROOT / 'results' / 'revision_2026_12' / '_e2_guard').exists(),
          'guard: private outputs inside the repository refused before any write')
    outside_public = dict(e2c_done, public_dir=world['folder'] / 'elsewhere' / 'E2c')
    check(refused(lambda: e2.check_destinations(outside_public), 'public_destination_not_allowed'),
          'guard: public outputs outside the public root refused')
    check(refused(lambda: e2.ensure_path_free({'x': FAKE_WINDOWS_PATH}, e2c_done), 'public_record_contains_a_path')
          and refused(lambda: e2.ensure_path_free({'x': FAKE_POSIX_PATH}, e2c_done), 'public_record_contains_a_path')
          and refused(lambda: e2.ensure_path_free({'x': str(world['folder'])}, e2c_done), 'public_record_contains_a_path'),
          'guard: path-bearing public records refused')
    e2.ensure_path_free({'id': 'Task06_Lung_lung_037_ctx30', 'reason': 'mask:units_not_mm'}, e2c_done)
    status = e2.check_only(e2c_done)
    check(status['ready_for_first_attempt'] is False and {'manifest', 'preparation', 'public_preflight', 'public_receipt',
                                                          'public_record'} <= set(status['existing_outputs']) and
          status['existing_attempts'] == [1], "check: existing outputs and attempts of the arm are reported (not ready)")

    # A failed preflight is recorded privately and no output of the arm is written.
    failed_out = world['folder'] / 'out_preflight_failed'
    config = synthetic_config('E2c', world, failed_out, preflight=lambda: (False, {'selftest_stub': 'failed'}, {}))
    code, refusal = run_arm(config)
    paths = e2.destinations(config)
    files = refusal_files(config)
    record = load(files[0]) if len(files) == 1 else {}
    check(code == 2 and refusal is None and record.get('refused', {}).get('code') == 'preflight_checks_failed' and
          record['checks']['revision_preflight_passed'] is False and
          record['checks']['no_source_differs_from_its_bound_sha256'] is True and
          record['schema'] == e2.REFUSAL_SCHEMA and not paths['preparation'].exists() and
          not paths['manifest'].exists() and not (failed_out / 'public').exists(),
          'refusal: a failed preflight is recorded privately; no output of the arm is written')
    try:
        e2.check_destinations(config)
        clear = True
    except e2.Refusal:
        clear = False
    check(clear and e2.existing_attempts(config) == [], 'refusal: after a refused launch the first attempt can still start')

    # A frozen receipt that the 10-mm replication does not reproduce stops E2c before any 30/60-mm crop.
    gate_out = world['folder'] / 'out_replication'
    lung = world['names']['Task06_Lung']
    target = unit_id('Task06_Lung', lung[5])
    changed = load(world['records']['crop_receipt']['path'])
    for record in changed['records']:
        if record['id'] == target:
            record['lower_index'][0] += 1
    (gate_out / 'records').mkdir(parents=True)
    changed_path = gate_out / 'records' / 'crop_receipt.json'
    changed_path.write_text(json.dumps(changed, indent=2) + '\n', encoding='utf-8')
    override = {'crop_receipt': dict(world['records']['crop_receipt'], path=changed_path, sha256=sha(changed_path))}
    config = synthetic_config('E2c', world, gate_out, overrides=override)
    code, _ = run_arm(config)
    paths = e2.destinations(config)
    replication = load(paths['preparation'] / 'replication_check.json')
    differing = {row['id']: row['differing_fields'] for row in replication['sources'] if row['differing_fields']}
    check(code == 2 and replication['gate_passed'] is False and differing == {target: ['lower_index']} and
          replication['differing_sources'] == [target] and len(replication['equal_sources']) == 11 and
          not (paths['preparation'] / 'crops').exists() and not paths['manifest'].exists(),
          'stop: 10-mm replication difference stops E2c before any 30/60-mm crop')
    check(load(paths['preparation'] / 'preparation_record.json')['stop']['code'] == 'frozen_10mm_replication_differs',
          'stop: run record states frozen_10mm_replication_differs')
    validate_public_record(config, world, 1, 'stopped', 'frozen_10mm_replication_differs', 'stop (replication)')

    # Inconsistent or changed records are refused by load_inputs() (no output is written by it).
    scratch = world['folder'] / 'records_changed'
    scratch.mkdir()

    def variant(key, name, text):
        path = scratch / name
        path.write_text(text, encoding='utf-8')
        return {key: dict(world['records'][key], path=path, sha256=sha(path))}

    twin = load(world['records']['protocol_json']['path'])
    twin['appendix_C_input_hashes']['C.3_heart_lung_training_pairs']['pairs_list'][13]['image_sha256'] = '0' * 64
    config = synthetic_config('E2d', world, scratch / 'unused', overrides=variant('protocol_json', 'twin.json', json.dumps(twin)))
    check(refused(lambda: e2.load_inputs(config), 'appendix_c3_markdown_and_twin_differ'),
          'records: Appendix C.3 twin and Markdown disagreement refused')
    markdown = world['records']['protocol_md']['path'].read_text(encoding='utf-8')
    heart = world['names']['Task02_Heart']
    first, second = f'13 {heart[12][:-7]}{DAGGER}', f'14 {heart[13][:-7]}'
    swapped = markdown.replace(first, '@').replace(second, first).replace('@', second)
    config = synthetic_config('E2d', world, scratch / 'unused', overrides=variant('protocol_md', 'protocol.md', swapped))
    check(refused(lambda: e2.load_inputs(config), 'appendix_b2_markdown_item') or
          refused(lambda: e2.load_inputs(config), 'appendix_b2_markdown_and_twin_differ'),
          'records: Appendix B.2 order differing between the protocol files refused')
    order = load(world['records']['selection_order']['path'])
    rows = order['all_ranked_training']
    rows[0]['selection_rank'], rows[1]['selection_rank'] = rows[1]['selection_rank'], rows[0]['selection_rank']
    config = synthetic_config('E2d', world, scratch / 'unused',
                              overrides=variant('selection_order', 'order.json', json.dumps(order, indent=2)))
    check(refused(lambda: e2.load_inputs(config), 'selection_order_not_frozen_hash_order'),
          'records: selection order differing from the frozen hash order refused')
    order = load(world['records']['selection_order']['path'])
    del order['all_ranked_training'][3]['selection_hash']
    config = synthetic_config('E2d', world, scratch / 'unused',
                              overrides=variant('selection_order', 'order_malformed.json', json.dumps(order, indent=2)))
    check(refused(lambda: e2.check_only(config), 'records_malformed'),
          "check: a malformed hash-bound record is refused as records_malformed (no traceback)")
    config = synthetic_config('E2d', world, scratch / 'unused',
                              overrides={'eligibility': dict(world['records']['eligibility'], sha256='0' * 64)})
    check(refused(lambda: e2.load_inputs(config), 'record_sha256_mismatch'), 'records: changed record SHA-256 refused')
    config = synthetic_config('E2d', world, scratch / 'unused')
    selection = e2.selection_rows(load(world['records']['selection_order']['path']), config)
    document = load(world['records']['dataset:Task02_Heart']['path'])
    document['training'] = document['training'][1:]
    check(refused(lambda: e2.dataset_check(document, 'Task02_Heart', selection, config), 'dataset_json_training_pairs'),
          'records: dataset.json without one training pair refused')
    check(not (scratch / 'unused').exists(), 'records: refusals wrote nothing')


def part_technical_retry(world):
    """Section 1.5 item 2, on world A with its own output folders."""
    out = world['folder'] / 'out_retry_e2d'
    config = synthetic_config('E2d', world, out)
    original = e2.assess_eligibility
    calls = []

    def interrupted(selector, unit):
        calls.append(unit['id'])
        if len(calls) == 4:
            raise KeyboardInterrupt
        return original(selector, unit)

    try:
        with mock.patch.object(e2, 'assess_eligibility', interrupted):
            e2.run(config)
        stopped = False
    except KeyboardInterrupt:
        stopped = True
    first = e2.destinations(config, 1)
    record = load(first['preparation'] / 'preparation_record.json')
    check(stopped and record['outcome'] == 'stopped' and
          record['stop'] == {'code': 'unexpected_exception', 'detail': 'KeyboardInterrupt'} and
          'KeyboardInterrupt' in (record['stop_private_traceback'] or '') and not first['manifest'].exists() and
          not first['public_receipt'].exists(),
          'retry: an interrupted attempt keeps its records; the traceback is kept in the private run record only')
    validate_public_record(config, world, 1, 'stopped', 'unexpected_exception', 'retry (interrupted attempt)')
    kept = snapshot([first['preparation'], first['public_preflight'], first['public_record']])
    check(refused(lambda: e2.run(config), 'outputs_exist'), 'retry: without a technical retry a second run is refused')
    preflight_sha = sha(first['public_preflight'])
    wrong = synthetic_config('E2d', world, out, technical_retry={'of_preflight_sha256': '0' * 64, 'reason': 'host_restart'})
    check(refused(lambda: e2.run(wrong), 'technical_retry_hash_differs'),
          'retry: a SHA-256 other than that of the previous public preflight record is refused')
    check(refused(lambda: synthetic_config('E2d', world, out, technical_retry={
        'of_preflight_sha256': preflight_sha, 'reason': 'Host restart'}), 'technical_retry_arguments'),
        'retry: a reason that is not a short lower-case code is refused')
    retry = synthetic_config('E2d', world, out,
                             technical_retry={'of_preflight_sha256': preflight_sha, 'reason': 'console_closed'})
    code, refusal = run_arm(retry)
    second = e2.destinations(retry, 2)
    check(code == 0 and refusal is None and second['preparation'].name == 'preparation_attempt2' and
          second['public_preflight'].name == 'prepare_preflight_attempt2.json' and second['public_preflight'].is_file()
          and second['manifest'].is_file() and second['public_receipt'].is_file(),
          'retry: attempt 2 completes under attempt-specific names; manifest and receipt at their fixed paths')
    if code == 0:
        preflight = load(second['public_preflight'])
        retry_record = preflight['technical_retry']
        check(preflight['attempt'] == 2 and retry_record['of_attempt'] == 1 and
              retry_record['of_preflight_sha256'] == preflight_sha and retry_record['of_outcome'] == 'stopped' and
              retry_record['of_stop'] == record['stop'] and retry_record['reason'] == 'console_closed' and
              retry_record['of_run_record_sha256'] == sha(first['preparation'] / 'preparation_record.json') and
              retry_record['of_public_run_record_sha256'] == sha(first['public_record']) and
              preflight['checks'].get('technical_retry_identical_code_inputs_and_configuration') is True,
              'retry: the attempt number, the reason and the hashes of the previous attempt are recorded')
        validate_interface(load(second['manifest']), load(second['public_receipt']), 'E2d', retry, world,
                           preparation='preparation_attempt2', attempt=2)
        validate_public_record(retry, world, 2, 'completed', None, 'retry (attempt 2)')
    check(snapshot([first['preparation'], first['public_preflight'], first['public_record']]) == kept,
          'retry: every file of the first attempt is unchanged')
    check(refused(lambda: e2.run(retry), 'technical_retry_not_allowed'), 'retry: refused once the preparation has completed')

    # E2c: an attempt that ended without any run record (as after a power loss); identical code required.
    out = world['folder'] / 'out_retry_e2c'
    config = synthetic_config('E2c', world, out)

    def power_loss(*args, **kwargs):
        raise KeyboardInterrupt

    try:
        with mock.patch.object(e2, 'replicate_frozen_10mm', power_loss):
            e2.run(config)
    except KeyboardInterrupt:
        pass
    first = e2.destinations(config, 1)
    (first['preparation'] / 'preparation_record.json').unlink()
    first['public_record'].unlink()
    original_bytes = first['public_preflight'].read_bytes()
    tampered = json.loads(original_bytes)
    tampered['code_sha256'] = {name: '0' * 64 for name in tampered['code_sha256']}
    first['public_preflight'].unlink()
    first['public_preflight'].write_text(json.dumps(tampered, indent=1) + '\n', encoding='utf-8')
    other_code = synthetic_config('E2c', world, out, technical_retry={
        'of_preflight_sha256': sha(first['public_preflight']), 'reason': 'power_loss'})
    code, refusal = run_arm(other_code)
    second = e2.destinations(other_code, 2)
    files = refusal_files(other_code)
    check(code == 2 and refusal is None and not second['preparation'].exists() and
          not second['public_preflight'].exists() and len(files) == 1 and
          load(files[0])['checks']['technical_retry_identical_code_inputs_and_configuration'] is False,
          'retry: code that differs from the previous attempt refuses the retry before any output (recorded privately)')
    first['public_preflight'].unlink()
    first['public_preflight'].write_bytes(original_bytes)
    retry = synthetic_config('E2c', world, out, technical_retry={
        'of_preflight_sha256': sha(first['public_preflight']), 'reason': 'power_loss'})
    code, refusal = run_arm(retry)
    retry_record = load(second['public_preflight'])['technical_retry'] if second['public_preflight'].is_file() else {}
    check(code == 0 and retry_record.get('of_outcome') == 'no_run_record' and
          retry_record.get('of_run_record_sha256') is None and retry_record.get('reason') == 'power_loss',
          'retry: an attempt that ended without a run record (power loss) admits a technical retry')
    if code == 0:
        validate_interface(load(second['manifest']), load(second['public_receipt']), 'E2c', retry, world,
                           preparation='preparation_attempt2', attempt=2)


def part_host_processes(world):
    """E2-PR07 (cross-component contract item 6) on injected process listings, on world A with its own outputs."""
    out = world['folder'] / 'out_host'
    preflight_calls = []

    def preflight_stub():
        preflight_calls.append(1)
        return False, {'selftest_stub': 'failed'}, {}

    def guards():
        """Patches under which reading a record, a source, an attempt or the frozen code raises."""
        return [mock.patch.object(e2, name, side_effect=AssertionError(f'{name} called at the host check'))
                for name in ('load_inputs', 'verify_sources', 'resolve_attempt', 'existing_attempts', 'load_frozen_code',
                             'code_hashes', 'record_hashes')]

    def failing_listing():
        raise ImportError('synthetic: e2_plans could not be imported from ' + FAKE_WINDOWS_PATH)
    cases = (('another revision process', lambda: [dict(item) for item in OTHER_PROCESSES], 'other_revision_processes', 2),
             ('listing unavailable', lambda: None, 'host_process_listing_unavailable', None),
             ('listing cannot be obtained', failing_listing, 'host_process_check_unavailable', None),
             ('malformed listing', lambda: {'pid': 1}, 'host_process_check_unavailable', None))
    for index, (label, provider, expected, count) in enumerate(cases):
        target = out / f'case_{index}'
        config = synthetic_config('E2d', world, target, preflight=preflight_stub, host_processes=provider)
        with contextlib.ExitStack() as stack:
            mocks = [stack.enter_context(patch) for patch in guards()]
            code, printed = captured(lambda: e2.run(config))
        files = refusal_files(config)
        record = load(files[0]) if len(files) == 1 else {}
        text = json.dumps(record)
        check(code == 2 and record.get('refused', {}).get('code') == expected and record.get('passed') is False and
              record.get('schema') == e2.REFUSAL_SCHEMA and record.get('mode') == 'selftest' and
              (record.get('host_processes') or {}).get('count') == count and
              record.get('checks') == {'no_other_revision_process_at_start': False} and
              not any(item.called for item in mocks) and not preflight_calls and
              tree(target) == ['REVPRIV', 'REVPRIV/E2d', 'REVPRIV/E2d/preparation_refusals',
                               f"REVPRIV/E2d/preparation_refusals/{files[0].name if files else ''}"] and
              bool(printed) and printed[-1].get('refused') == expected and printed[-1].get('arm_outputs_written') is False
              and not e2.PATH_PATTERN.search(text) and 'private-person' not in text and
              json.dumps(str(world['folder']))[1:-1].casefold() not in text.casefold(),
              f'host check ({label}): the run is refused ({expected}) before any record, source, attempt or code is '
              f'read; nothing of the arm is written, only the path-free private refusal record')
        if index == 0:
            check([entry.get('pid') for entry in record['host_processes']['processes']] == [4321, 4322] and
                  [entry.get('name') for entry in record['host_processes']['processes']] ==
                  ['run_e6b.py', 'command line not readable'] and
                  'run_e6b.py (pid 4321)' in record['refused']['detail'] and
                  record['host_processes']['rule'] == e2.HOST_RULE,
                  'host check: the processes found are recorded path-free (process id, name, reason) with the rule')

    pathy = [{'pid': 7, 'script': FAKE_WINDOWS_PATH}, {'pid': 8, 'name': 'file:' + 'x.py'},
             {'pid': True, 'reason': FAKE_POSIX_PATH, 'command': FAKE_WINDOWS_PATH}, 'not a mapping']
    entries = [e2.process_entry(item) for item in pathy]
    check(entries == [{'pid': 7, 'script': 'raw-image.nii.gz'}, {'pid': 8, 'name': 'withheld'},
                      {'pid': None, 'reason': 'raw-image.nii.gz'}, {'pid': None}],
          'host check: listed names are reduced to their last path component (withheld if still path-like); other '
          'fields, such as a command line, are dropped')
    config = synthetic_config('E2d', world, out / 'case_paths', preflight=preflight_stub, host_processes=lambda: pathy)
    code, _ = captured(lambda: e2.run(config))
    files = refusal_files(config)
    text = files[0].read_text(encoding='utf-8') if len(files) == 1 else ''
    check(code == 2 and '"count": 4' in text and 'private-person' not in text and not e2.PATH_PATTERN.search(text),
          'host check: a listing that holds paths gives a path-free refusal record')

    config = synthetic_config('E2d', world, out / 'case_empty', preflight=preflight_stub, host_processes=lambda: [])
    code, refusal = run_arm(config)
    files = refusal_files(config)
    record = load(files[0]) if len(files) == 1 else {}
    host = record.get('host_processes') or {}
    check(code == 2 and refusal is None and record.get('refused', {}).get('code') == 'preflight_checks_failed' and
          host.get('checked') is True and host.get('passed') is True and host.get('count') == 0 and
          host.get('processes') == [] and record['checks'].get('no_other_revision_process_at_start') is True and
          record['checks'].get('records_sha256_equal_and_consistent') is True and preflight_calls == [1],
          'host check (empty listing): the run goes on to the records, sources and revision preflight; the empty '
          'listing is recorded with its checks')

    config = synthetic_config('E2d', world, out / 'check', host_processes=lambda: [dict(item) for item in OTHER_PROCESSES])
    with contextlib.ExitStack() as stack:
        mocks = [stack.enter_context(patch) for patch in guards()]
        value, _ = captured(lambda: e2.check_only(config))
    check(isinstance(value, e2.Refusal) and value.code == 'other_revision_processes' and
          (value.record or {}).get('host_processes', {}).get('count') == 2 and
          (value.record or {}).get('arm_outputs_written') is False and 'run_e6b.py (pid 4321)' in (value.detail or '')
          and not any(item.called for item in mocks) and not (out / 'check').exists(),
          "host check ('check'): refused before the frozen code or any record is read; nothing written")
    status_config = synthetic_config('E2d', world, out / 'check', host_processes=lambda: [], preflight=lambda: (
        False, {'checks': {'checks': {'experiment_code_committed': True}}, 'e2_code_rule': {'passed': True},
                'preparation_readings': {'passed': True}, 'preparation_clarifications': {'passed': False}}, {}))
    status = e2.check_only(status_config)
    check(status['host_processes'].get('count') == 0 and status['host_processes'].get('passed') is True and
          status['revision_preflight']['failed_checks'] == ['preparation_clarifications'] and
          status['revision_preflight']['preparation_clarifications'] == {'passed': False} and
          status['ready_for_first_attempt'] is False and not (out / 'check').exists(),
          "check: an empty listing is reported; a CLARIFICATIONS.md binding that fails is listed among the failed "
          "checks (not ready); nothing written")

    try:
        found = e2.e2_plans_revision_processes(listing=[dict(item) for item in RAW_LISTING], own_pid=99)
        reason = None
    except Exception as error:  # noqa: BLE001
        found, reason = None, type(error).__name__
    entries = [e2.process_entry(item) for item in found] if isinstance(found, list) else None
    check(entries is not None and [entry['pid'] for entry in entries] == [11, 12] and
          [entry.get('name') or entry.get('script') for entry in entries] == ['run_e6b.py', 'command line not readable'],
          'host check: other_revision_processes() of e2_plans.py, imported lazily, on a synthetic listing finds the '
          'revision launcher and the process whose command line cannot be read, not this process, its redirector, its '
          'child or an unrelated process' + ('' if entries is not None else f' [{reason or type(found).__name__}]'))
    config = synthetic_config('E2d', world, out / 'lazy', host_processes=lambda: e2.e2_plans_revision_processes(
        listing=[dict(item) for item in RAW_LISTING], own_pid=99))
    host = e2.host_check(config)
    check(host['passed'] is False and host['code'] == 'other_revision_processes' and host['count'] == 2 and
          not (out / 'lazy').exists(),
          'host check: that listing refuses (other_revision_processes, 2 processes); nothing written')
    quiet = synthetic_config('E2d', world, out / 'lazy', host_processes=lambda: e2.e2_plans_revision_processes(
        listing=[dict(item) for item in RAW_LISTING[:3]], own_pid=99))
    check(e2.host_check(quiet)['passed'] is True, 'host check: a listing with only this process tree passes')


def part_partial_outputs(world):
    """Final outputs written by an attempt that did not complete are renamed to <stem>_attempt<N><suffix> and listed,
    so that a technical retry starts from clean canonical names (on world A with its own outputs)."""
    folder = world['folder'] / 'out_partial_unit'
    paths = {'public_receipt': folder / 'public' / 'prepared_receipt.json',
             'manifest': folder / 'private' / 'prepared_manifest.json'}
    for path in paths.values():
        path.parent.mkdir(parents=True)
        path.write_bytes(b'{"partial": true}\n')
    older = folder / 'private' / 'prepared_manifest_attempt3.json'
    older.write_bytes(b'{"older": true}\n')
    digest = sha(paths['public_receipt'])
    renamed = e2.rename_partial_outputs(paths, 3)
    check(renamed == [{'output': 'prepared_receipt.json', 'renamed_to': 'prepared_receipt_attempt3.json', 'sha256': digest,
                       'error_type': None},
                      {'output': 'prepared_manifest.json', 'renamed_to': None, 'sha256': digest,
                       'error_type': 'FileExistsError'}] and
          not paths['public_receipt'].exists() and sha(folder / 'public' / 'prepared_receipt_attempt3.json') == digest and
          paths['manifest'].exists() and older.read_bytes() == b'{"older": true}\n' and
          e2.attempt_labelled(paths['manifest'], 12).name == 'prepared_manifest_attempt12.json',
          'partial outputs: each final output is renamed to <stem>_attempt<N><suffix>, content unchanged; an existing '
          'name is never overwritten (that rename is listed as failed)')

    # A failure after the first final output (the receipt) was written: the manifest write fails.
    out = world['folder'] / 'out_partial_e2d'
    config = synthetic_config('E2d', world, out, host_processes=lambda: [])
    paths = e2.destinations(config)
    original = e2.write_new_json

    def failing(path, value):
        if Path(path).name == 'prepared_manifest.json':
            raise PermissionError('synthetic lock on ' + FAKE_WINDOWS_PATH)
        return original(path, value)
    try:
        with mock.patch.object(e2, 'write_new_json', failing):
            captured_value, printed = captured(lambda: e2.run(config))
    except PermissionError as error:
        captured_value, printed = error, []
    labelled = paths['public_receipt'].with_name('prepared_receipt_attempt1.json')
    record = load(paths['preparation'] / 'preparation_record.json') if (
        paths['preparation'] / 'preparation_record.json').is_file() else {}
    public = load(paths['public_record']) if paths['public_record'].is_file() else {}
    entry = {'output': 'prepared_receipt.json', 'renamed_to': 'prepared_receipt_attempt1.json',
             'sha256': sha(labelled) if labelled.is_file() else None, 'error_type': None}
    check(isinstance(captured_value, PermissionError) and not paths['public_receipt'].exists() and
          not paths['manifest'].exists() and labelled.is_file() and load(labelled).get('schema') == e2.MANIFEST_SCHEMA
          and len(load(labelled).get('sources', [])) == 7 and
          record.get('stop') == {'code': 'unexpected_exception', 'detail': 'PermissionError'} and
          record.get('partial_outputs_renamed') == [entry] and public.get('partial_outputs_renamed') == [entry] and
          public.get('outputs_sha256', {}).get('prepared_receipt_attempt1.json') == entry['sha256'] and
          'prepared_receipt.json' not in public.get('outputs_sha256', {}) and
          any(item.get('partial_outputs_renamed') == [entry] for item in printed),
          'partial outputs: an attempt that fails after writing prepared_receipt.json renames it to '
          'prepared_receipt_attempt1.json and lists it with its SHA-256 in both run records (and prints it)')
    validate_public_record(config, world, 1, 'stopped', 'unexpected_exception', 'partial outputs (manifest write failed)')
    preflight = load(paths['public_preflight'])
    check(preflight['host_processes'].get('count') == 0 and preflight['host_processes'].get('passed') is True and
          preflight['checks'].get('no_other_revision_process_at_start') is True,
          'host check: the empty listing of a run that starts is in its public preflight record')
    retry = synthetic_config('E2d', world, out, host_processes=lambda: [], technical_retry={
        'of_preflight_sha256': sha(paths['public_preflight']), 'reason': 'file_lock'})
    code, refusal = run_arm(retry)
    second = e2.destinations(retry, 2)
    retry_record = load(second['public_preflight'])['technical_retry'] if second['public_preflight'].is_file() else {}
    check(code == 0 and refusal is None and second['manifest'].is_file() and second['public_receipt'].is_file() and
          labelled.is_file() and sha(labelled) == entry['sha256'] and retry_record.get('partial_outputs_renamed') == []
          and retry_record.get('of_stop') == {'code': 'unexpected_exception', 'detail': 'PermissionError'},
          'partial outputs: the technical retry starts from clean canonical names and completes; the renamed receipt '
          'of attempt 1 is kept unchanged')
    if code == 0:
        validate_public_record(retry, world, 2, 'completed', None, 'partial outputs (retry)')

    # As after a power loss: the receipt written, the attempt ended before the rename and without any run record.
    out = world['folder'] / 'out_partial_power'
    config = synthetic_config('E2d', world, out, host_processes=lambda: [])
    paths = e2.destinations(config)

    def interrupted(path, value):
        if Path(path).name == 'prepared_manifest.json':
            raise KeyboardInterrupt
        return original(path, value)
    try:
        with mock.patch.object(e2, 'write_new_json', interrupted), \
                mock.patch.object(e2, 'rename_partial_outputs', return_value=[]):
            e2.run(config)
    except KeyboardInterrupt:
        pass
    (paths['preparation'] / 'preparation_record.json').unlink()
    paths['public_record'].unlink()
    labelled = paths['public_receipt'].with_name('prepared_receipt_attempt1.json')
    receipt_sha = sha(paths['public_receipt'])
    check(not paths['manifest'].exists() and refused(lambda: e2.run(config), 'outputs_exist'),
          'partial outputs (power loss): the receipt left under its canonical name blocks a new first attempt')
    arguments = {'of_preflight_sha256': sha(paths['public_preflight']), 'reason': 'power_loss'}
    failing_retry = synthetic_config('E2d', world, out, preflight=lambda: (False, {'selftest_stub': 'failed'}, {}),
                                     host_processes=lambda: [], technical_retry=arguments)
    code, refusal = run_arm(failing_retry)
    files = refusal_files(failing_retry)
    left = load(files[-1]).get('technical_retry') or {} if files else {}
    check(code == 2 and refusal is None and paths['public_receipt'].is_file() and sha(paths['public_receipt']) ==
          receipt_sha and not labelled.exists() and not e2.destinations(failing_retry, 2)['preparation'].exists() and
          left.get('partial_outputs_renamed') == [] and
          [item.get('renamed_to') for item in left.get('partial_outputs_left_in_place') or []] ==
          ['prepared_receipt_attempt1.json'],
          'partial outputs (power loss): a retry refused by its preflight renames nothing (its private refusal record '
          'lists the receipt as left in place)')
    labelled.write_bytes(b'{"in the way": true}\n')
    blocked = refused(lambda: e2.run(synthetic_config('E2d', world, out, host_processes=lambda: [],
                                                      technical_retry=arguments)), 'technical_retry_not_allowed')
    labelled.unlink()
    check(blocked and paths['public_receipt'].is_file(),
          'partial outputs (power loss): a retry whose rename target exists is refused; nothing is overwritten')
    retry = synthetic_config('E2d', world, out, host_processes=lambda: [], technical_retry=arguments)
    code, refusal = run_arm(retry)
    second = e2.destinations(retry, 2)
    retry_record = load(second['public_preflight'])['technical_retry'] if second['public_preflight'].is_file() else {}
    check(code == 0 and refusal is None and labelled.is_file() and sha(labelled) == receipt_sha and
          retry_record.get('of_outcome') == 'no_run_record' and
          retry_record.get('partial_outputs_renamed') == [{'output': 'prepared_receipt.json',
                                                           'renamed_to': 'prepared_receipt_attempt1.json',
                                                           'sha256': receipt_sha, 'of_attempt': 1}] and
          retry_record.get('partial_output_rule') == e2.PARTIAL_OUTPUT_RULE and second['manifest'].is_file() and
          second['public_receipt'].is_file() and load(second['public_receipt'])['sources'][0]['verification'].get(
              'preparation_attempt') == 2,
          'partial outputs (power loss): the retry renames the leftover receipt to prepared_receipt_attempt1.json '
          'once its checks passed, lists it in its technical-retry record and completes')
    if code == 0:
        validate_public_record(retry, world, 2, 'completed', None, 'partial outputs (power-loss retry)')


def part_source_changed_before_run(world):
    heart = world['names']['Task02_Heart']
    target = world['priv'] / 'Task02_Heart' / 'labelsTr' / heart[14]
    original = target.read_bytes()
    alter(target)
    config = synthetic_config('E2d', world, world['folder'] / 'out')
    code, refusal = run_arm(config)
    paths = e2.destinations(config)
    files = refusal_files(config)
    record = load(files[0]) if len(files) == 1 else {}
    check(code == 2 and refusal is None and record.get('passed') is False and
          record['checks']['no_source_differs_from_its_bound_sha256'] is False and
          record['checks']['records_sha256_equal_and_consistent'] is True and
          record['sources']['differ'] == [{'id': unit_id('Task02_Heart', heart[14]), 'image': 'equal',
                                           'mask': 'sha256_mismatch'}],
          'hash mismatch before the run: the launch is refused and recorded (privately) with the unit identifier')
    check(not paths['preparation'].exists() and not paths['public_preflight'].exists() and not paths['manifest'].exists()
          and not paths['public_receipt'].exists() and not paths['public_record'].exists(),
          'hash mismatch before the run: no source decoded, no output of the arm written')
    code, refusal = run_arm(config)
    check(code == 2 and refusal is None and len(refusal_files(config)) == 2,
          'hash mismatch before the run: a second launch is refused again for the same reason (no lock)')
    target.unlink()
    target.write_bytes(original)
    code, refusal = run_arm(config)
    check(code == 0 and paths['manifest'].exists() and load(paths['public_preflight'])['attempt'] == 1,
          'hash mismatch before the run: once the bound file is back, the first attempt runs')


def part_e2c_context_failure(world):
    """A failure while writing one 10-mm replica is a technical failure, not a difference: the run stops before any
    30/60-mm crop as frozen_10mm_replication_not_established, which admits a technical retry. In the retry, a failure
    while writing one 60-mm crop is recorded for that entry and the run continues, as in prepare()."""
    lung = world['names']['Task06_Lung']
    failed = unit_id('Task06_Lung', lung[1]) + '_ctx60'
    replica_source = unit_id('Task06_Lung', lung[4])
    original = nib.save

    def failing(names):
        def save_or_fail(image, path):
            if Path(path).name in names:
                raise OSError('synthetic failure for ' + FAKE_WINDOWS_PATH)
            return original(image, path)
        return save_or_fail

    config = synthetic_config('E2c', world, world['folder'] / 'out')
    with mock.patch.object(nib, 'save', failing({replica_source + '_replica10_mask.nii.gz'})):
        code, _ = run_arm(config)
    first = e2.destinations(config, 1)
    replication = load(first['preparation'] / 'replication_check.json')
    row = next(item for item in replication['sources'] if item['id'] == replica_source)
    check(code == 2 and replication['technical_failures'] == [replica_source] and
          replication['technical_failures_blocking'] == [replica_source] and replication['differing_sources'] == [] and
          len(replication['equal_sources']) == 11 and row['outcome'] == 'technical_failure' and
          row['exception_type'] == 'OSError' and row['source_unavailable_at_launch'] is False and
          not (first['preparation'] / 'crops').exists() and not first['manifest'].exists(),
          'E2c replica failure: an operating-system error of a 10-mm replica is a technical failure, not a difference; '
          'the run stops before any 30/60-mm crop')
    validate_public_record(config, world, 1, 'stopped', 'frozen_10mm_replication_not_established',
                           'E2c replica failure')
    retry = synthetic_config('E2c', world, world['folder'] / 'out', technical_retry={
        'of_preflight_sha256': sha(first['public_preflight']), 'reason': 'file_write_error'})
    with mock.patch.object(nib, 'save', failing({failed + '_image.nii.gz'})):
        code, _ = run_arm(retry)
    check(code == 0, 'E2c replica failure: a technical retry runs (attempt 2); the crop failure keeps every planned entry')
    if code != 0:
        return
    paths = e2.destinations(retry, 2)
    replication = load(paths['preparation'] / 'replication_check.json')
    check(replication['gate_passed'] and len(replication['equal_sources']) == 12 and
          load(paths['public_preflight'])['technical_retry']['of_stop']['code'] == 'frozen_10mm_replication_not_established',
          'E2c replica failure: in the retry all 12 replicas reproduce the frozen records; the retry names the stop it follows')
    manifest = load(paths['manifest'])
    entry = next(item for item in manifest['sources'] if item['id'] == failed)
    check(entry['eligible'] is False and entry['reason_code'] == 'preparation_or_verification_failed' and
          entry['verification']['crop']['exception_type'] == 'OSError' and entry['image'] is None and
          sum(not item['eligible'] for item in manifest['sources']) == 1 and len(manifest['sources']) == 24,
          'E2c crop failure: the entry stays with preparation_or_verification_failed; the other 23 are prepared')
    text = paths['public_receipt'].read_text(encoding='utf-8') + paths['public_preflight'].read_text(encoding='utf-8') + \
        paths['public_record'].read_text(encoding='utf-8')
    check('private-person' not in text and not e2.PATH_PATTERN.search(text),
          'E2c crop failure: no exception text or path in the public records')
    check(failed not in load(paths['preparation'] / 'cropped_inputs.json'),
          'E2c crop failure: the failed crop is absent from the private path manifest')
    check(all(item['verification']['frozen_10mm_replication']['outcome'] == 'equal'
              for item in manifest['sources'] if item['eligible']),
          'E2c crop failure: every prepared context crop carries a reproduced frozen 10-mm record')
    validate_interface(manifest, load(paths['public_receipt']), 'E2c', retry, world, preparation='preparation_attempt2',
                       attempt=2)


def part_source_changed_during_e2d(world):
    lung = world['names']['Task06_Lung']
    last, target = unit_id('Task06_Lung', lung[15]), world['priv'] / 'Task06_Lung' / 'imagesTr' / lung[14]
    original = e2.assess_eligibility

    def changing(selector, unit):
        result = original(selector, unit)
        if unit['id'] == last:
            alter(target)
        return result

    config = synthetic_config('E2d', world, world['folder'] / 'out')
    with mock.patch.object(e2, 'assess_eligibility', changing):
        code, _ = run_arm(config)
    paths = e2.destinations(config)
    records = load(paths['preparation'] / 'crop_receipt.json')['records']
    check(code == 2 and [record['status'] for record in records] ==
          ['prepared_and_verified', 'source_excluded', 'source_excluded', 'prepared_and_verified', 'preparation_failed',
           'preparation_failed', 'not_reached'],
          'E2d source changed during the run: frozen prepare() records the failure and stops')
    check(records[5]['reason_code'] == 'source_hash_mismatch' and records[4]['reason_code'] ==
          'preparation_or_verification_failed', 'E2d source changed during the run: reason codes')
    check(not paths['manifest'].exists() and not paths['public_receipt'].exists() and
          load(paths['preparation'] / 'preparation_record.json')['stop']['code'] == 'source_sha256_changed_during_preparation',
          'E2d source changed during the run: no manifest, no public receipt, stop recorded')
    validate_public_record(config, world, 1, 'stopped', 'source_sha256_changed_during_preparation',
                           'E2d source changed during the run')
    retry = synthetic_config('E2d', world, world['folder'] / 'out', technical_retry={
        'of_preflight_sha256': sha(paths['public_preflight']), 'reason': 'host_restart'})
    check(refused(lambda: e2.run(retry), 'technical_retry_not_allowed'),
          'retry: refused after a stop for a changed source (not an infrastructure failure)')


def part_source_changed_during_e2c(world):
    lung = world['names']['Task06_Lung']
    target = world['priv'] / 'Task06_Lung' / 'labelsTr' / lung[3]
    original = e2.replicate_frozen_10mm

    def changing(*args, **kwargs):
        result = original(*args, **kwargs)
        alter(target)
        return result

    config = synthetic_config('E2c', world, world['folder'] / 'out')
    with mock.patch.object(e2, 'replicate_frozen_10mm', changing):
        code, _ = run_arm(config)
    paths = e2.destinations(config)
    records = load(paths['preparation'] / 'crop_receipt.json')['records']
    statuses = [record['status'] for record in records]
    check(code == 2 and statuses == ['prepared_and_verified'] * 6 + ['preparation_failed'] + ['not_reached'] * 17 and
          records[6]['reason_code'] == 'source_hash_mismatch',
          'E2c source changed during the run: failure recorded at the changed source, later records not reached')
    check(not paths['manifest'].exists() and not paths['public_receipt'].exists() and
          load(paths['preparation'] / 'preparation_record.json')['stop']['code'] == 'source_sha256_changed_during_preparation',
          'E2c source changed during the run: no manifest, no public receipt, stop recorded')
    validate_public_record(config, world, 1, 'stopped', 'source_sha256_changed_during_preparation',
                           'E2c source changed during the run')


def part_unavailable_sources(world):
    lung, heart = world['names']['Task06_Lung'], world['names']['Task02_Heart']
    e2d_unit, e2c_unit = unit_id('Task06_Lung', lung[14]), unit_id('Task06_Lung', lung[1])
    bound_mask = sha(world['priv'] / 'Task06_Lung' / 'labelsTr' / lung[14])
    bound_image = sha(world['priv'] / 'Task06_Lung' / 'imagesTr' / lung[1])
    (world['priv'] / 'Task06_Lung' / 'labelsTr' / lung[14]).unlink()
    (world['priv'] / 'Task06_Lung' / 'imagesTr' / lung[1]).unlink()
    out = world['folder'] / 'out'
    for arm, identity, missing in (('E2d', e2d_unit, 'mask'), ('E2c', e2c_unit, 'image')):
        config = synthetic_config(arm, world, out)
        code, refusal = run_arm(config)
        paths = e2.destinations(config)
        files = refusal_files(config)
        record = load(files[0]) if len(files) == 1 else {}
        expected = {'id': identity, 'image': 'missing' if missing == 'image' else 'equal',
                    'mask': 'missing' if missing == 'mask' else 'equal'}
        check(code == 2 and refusal is None and
              record.get('checks', {}).get('every_source_available_or_recorded') is False and
              record['checks']['no_source_differs_from_its_bound_sha256'] is True and
              record['sources']['unavailable'] == [expected] and not paths['preparation'].exists() and
              not paths['public_preflight'].exists(),
              f'{arm} unavailable source: by default the launch is refused before any output of the arm')

    config = synthetic_config('E2d', world, out, record_unavailable=True)
    code, refusal = run_arm(config)
    check(code == 0 and refusal is None, 'E2d unavailable source, recorded per unit: the run completes')
    if code == 0:
        paths = e2.destinations(config)
        manifest = load(paths['manifest'])
        validate_interface(manifest, load(paths['public_receipt']), 'E2d', config, world)
        entry = next(item for item in manifest['sources'] if item['id'] == e2d_unit)
        ledger = [json.loads(line) for line in
                  (paths['preparation'] / 'selected_inputs.jsonl').read_text(encoding='utf-8').splitlines()]
        row = next(item for item in ledger if item['source_basename'] == lung[14])
        record = next(item for item in load(paths['preparation'] / 'crop_receipt.json')['records']
                      if item['id'] == e2d_unit)
        check(row['mask_sha256'] is None and record['source_mask_sha256'] is None and
              row['exclusion_reasons'] == ['mask:source_hash_unavailable', 'mask:source_read_failed'],
              'E2d unavailable source, recorded: the private ledger and crop receipt keep the frozen selector null hash')
        check(entry['eligible'] is False and entry['reason_code'] == 'source_excluded' and
              entry['source_mask_sha256'] == bound_mask and
              entry['source_image_sha256'] == sha(world['priv'] / 'Task06_Lung' / 'imagesTr' / lung[14]) and
              entry['verification']['eligibility']['exclusion_reasons'] ==
              ['mask:source_hash_unavailable', 'mask:source_read_failed'] and
              entry['verification']['source_sha256']['before_any_output'] == {'image': 'equal', 'mask': 'missing'} and
              entry['verification']['source_sha256']['before_eligibility'] == {'image': 'equal', 'mask': 'unavailable'}
              and entry['verification']['crop']['status'] == 'source_excluded',
              'E2d unavailable source, recorded: the unit stays as source_excluded with the frozen selector codes')
        check([item['eligible'] for item in manifest['sources']] == [True, False, False, True, False, False, True],
              'E2d unavailable source, recorded: the other units are as in the complete world')
        preflight = load(paths['public_preflight'])
        check(preflight['passed'] and preflight['record_unavailable_sources'] is True and
              preflight['sources']['unavailable'] == [{'id': e2d_unit, 'image': 'equal', 'mask': 'missing'}],
              'E2d unavailable source, recorded: the rule and the unit are in the public preflight')

    config = synthetic_config('E2c', world, out, record_unavailable=True)
    code, refusal = run_arm(config)
    check(code == 0 and refusal is None, 'E2c unavailable source, recorded per unit: the run completes')
    if code == 0:
        paths = e2.destinations(config)
        manifest = load(paths['manifest'])
        validate_interface(manifest, load(paths['public_receipt']), 'E2c', config, world)
        failed = [item for item in manifest['sources'] if not item['eligible']]
        check([item['id'] for item in failed] == [e2c_unit + '_ctx30', e2c_unit + '_ctx60'] and all(
            item['reason_code'] == 'preparation_or_verification_failed' and
            item['verification']['crop']['exception_type'] == 'FileNotFoundError' and
            item['verification']['source_sha256']['before_any_output'] == {'image': 'missing', 'mask': 'equal'} and
            item['source_image_sha256'] == bound_image for item in failed),
            'E2c unavailable source, recorded: both context crops stay as preparation_failed (FileNotFoundError); '
            'the other 22 are prepared')
        replication = load(paths['preparation'] / 'replication_check.json')
        row = next(item for item in replication['sources'] if item['id'] == e2c_unit)
        check(replication['technical_failures'] == [e2c_unit] and replication['technical_failures_blocking'] == [] and
              row['source_unavailable_at_launch'] is True and len(replication['equal_sources']) == 11 and
              replication['gate_passed'], 'E2c unavailable source, recorded: its 10-mm replica failure is recorded '
                                          'only; the replication guard passes on the other 11')

    # During the run: eligibility of a file that cannot be read, and of a file whose bytes differ.
    selector = e2.load_frozen_code('E2d')['selector']
    image = world['priv'] / 'Task02_Heart' / 'imagesTr' / heart[12]
    mask = world['priv'] / 'Task02_Heart' / 'labelsTr' / heart[12]
    unit = {'id': 'synthetic_unit', 'image_path': world['folder'] / 'absent_image.nii.gz', 'mask_path': mask,
            'image_sha256': sha(image), 'mask_sha256': sha(mask)}
    reasons, _, observed = e2.assess_eligibility(selector, unit)
    check(observed == {'image': None, 'mask': sha(mask)} and
          reasons == ['image:source_hash_unavailable', 'image:source_read_failed'],
          'eligibility during the run: an unreadable file adds the frozen selector codes instead of ending the run')
    changed = dict(unit, image_path=image, image_sha256='0' * 64)
    check(refused(lambda: e2.assess_eligibility(selector, changed), 'source_sha256_changed_during_preparation'),
          'eligibility during the run: a file whose SHA-256 differs from its bound value stops the run')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--scratch', type=Path,
                        help='new or empty folder for every file this self-test writes (inside REVPRIV/selftest/)')
    parser.add_argument('--roots', type=Path, help='the private roots manifest (read only; adds Part 1b)')
    args = parser.parse_args()
    if args.scratch is None and args.roots is None:
        parser.error('give --scratch, --roots or both')
    roots = load(args.roots) if args.roots is not None else None
    # Private test output only under REVPRIV/selftest/ (REVPRIV holds the repository folder).
    revpriv = Path(roots['roots']['REVPRIV']) if roots is not None else ROOT.parent
    allowed = (revpriv / 'selftest').resolve()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    sandbox = (args.scratch if args.scratch is not None else allowed / f'e2pc_{stamp}').resolve()
    if not sandbox.is_relative_to(allowed) or sandbox == allowed or sandbox.is_relative_to(ROOT) or \
            (sandbox.exists() and any(sandbox.iterdir())):
        raise SystemExit('Use a new or empty scratch folder inside REVPRIV/selftest/, outside the repository.')
    sandbox.mkdir(parents=True, exist_ok=True)
    indexed = not_content_indexed(sandbox)
    revision_results = ROOT / 'results' / 'revision_2026_12'
    before = {name: (revision_results / name).exists() for name in ('E2c', 'E2d', '_e2_guard')}
    print(json.dumps({'selftest': 'e2_prepare_crops', 'output': 'REVPRIV/selftest/' + sandbox.relative_to(allowed).as_posix(),
                      'not_content_indexed': indexed, 'study_records': roots is not None}), flush=True)
    skipped = []
    if roots is not None:
        check(os.path.samefile(sys.executable, roots['environments']['ENV_ORACLE']), 'running in ENV_ORACLE')
    else:
        skipped.append('running in ENV_ORACLE (named in the roots manifest, which is not read without --roots)')
    part_frozen_code(sandbox)
    if args.roots is not None:
        part_study_records(args.roots, sandbox)
    else:
        skipped.append('Part 1b: the frozen study records and the read-only revision preflight (needs --roots)')
    part_study_configuration(sandbox)
    part_command_line(sandbox)
    part_atomic_records(sandbox)
    part_gate(sandbox)
    part_binding(sandbox)
    world = build_world(sandbox / 'A', 990101)
    part_mirror(world, world['folder'] / 'mirror')
    part_e2c(world, world['folder'] / 'out')
    part_e2d(world, world['folder'] / 'out')
    part_refusals(world, sandbox)
    part_technical_retry(world)
    part_host_processes(world)
    part_partial_outputs(world)
    check(not list(world['folder'].rglob('*.partial')), 'records: no temporary file left in world A')
    world_b = build_world(sandbox / 'B', 990102)
    part_source_changed_before_run(world_b)
    part_e2c_context_failure(world_b)
    part_source_changed_during_e2d(build_world(sandbox / 'C', 990103))
    part_source_changed_during_e2c(build_world(sandbox / 'D', 990104))
    part_unavailable_sources(build_world(sandbox / 'E', 990105))
    after = {name: (revision_results / name).exists() for name in before}
    check(after == before, 'nothing written to results/revision_2026_12 in the repository')
    check(not any((ROOT / 'scripts').rglob('__pycache__')), 'no __pycache__ under scripts/ in the repository')
    check('radaccord' not in sys.modules, 'radaccord never imported')
    complete = not skipped
    print(json.dumps({'passed': not FAILURES, 'complete': complete, 'skipped': skipped, 'failures': FAILURES},
                     indent=1), flush=True)
    return 1 if FAILURES else 0 if complete else 3


if __name__ == '__main__':
    raise SystemExit(main())
