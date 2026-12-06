"""Self-test of e2e_prepare.py on synthetic data only: no study image is opened and the archive URL of the
protocol is never contacted.

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e2e_prepare.py --roots <REVPRIV/roots.json>

Run with ENV_ORACLE and PYTHONDONTWRITEBYTECODE=1; without -I, -B or -X utf8 the self-test stops before it
imports anything else. Everything is written into a new folder REVPRIV/selftest/e2e_<UTC time>/, which is marked
not-indexed (attrib +I, operator decision 6; recorded in the summary). Parts:
  1. Protocol records: the C.5 selection of the twin equals the Markdown table; the documented salted ranking,
     recomputed from the public Hippocampus dataset.json, reproduces C.5; altered copies of either record are
     refused. The study-mode paths, expected hashes and download target are computed (not used) and checked.
     Interpreter flags and committed code: copies of e2e_prepare.py and of this self-test outside the repository
     refuse to run without -I, -B or -X utf8 before importing anything from their folder (no __pycache__);
     E2_REQUIRED_FILES is the 14-file tuple of cross-component contract item 1, in its order, identical in
     e2_prepare_crops.py; the launcher list E2_CODE of run_e2.py (read here and by e2_plans.launcher_code) is a
     subset of it and the E2 code rule reports launcher_code_files_not_required == []; the E2 code rule (Section 1.4,
     stricter reading) on synthetic preflight records, peers and launcher lists; the preflight of a run called with
     every E2 file and without optional git index locks; in study mode a failing E2 code rule, readings entry
     missing from DEVIATIONS.md, readings SHA-256 missing from (or only outside) the CLARIFICATIONS.md section
     "## E2 - Coverage extension (Section 7)" (an em dash in the file), other revision processes on the host or an
     unavailable process listing each refuse the run, which then wrote nothing but its preflight records (the
     processes recorded path-free) and is not counted as started; in a self-test they are recorded only.
  1d. Pre-execution amendment and host processes: the readings SHA-256 (contract formula, equal to
     e2_plans.readings_sha256, allow_nan=False) is found in an amended synthetic DEVIATIONS file and not before, in
     one entry with every reading verbatim (a changed, extended or missing reading line and the entry recorded twice
     are refused, as by e2_plans.amendment_recorded, also for a reading with sub-bullets); the
     clarification section rule (one exact heading; to the next "---" or "## " line; later sections, a second
     heading, another dash, trailing text and text before the heading never count; a section may run to the end
     of the file); the heading equals e2_plans.E2_SECTION_HEADING; cited_deviations skips the preflight record of a
     refused study-mode run and cites a passed one, a self-test run, a failure record and a download record;
     revision_processes() on synthetic listers (empty, unavailable, raising, path-like names stripped) and
     e2_plans.other_revision_processes on a synthetic listing (contract item 6).
  2. Helpers: strict JSON, the dataset path rule, the T2 channel rule, the public-record check (the plan
     builder's path rule without look-behind, the download URL as the only exemption, concrete private root
     markers), the tar member policy on crafted members (absolute path, '..', symbolic link, hard link, FIFO,
     character device, backslash, colon, NUL, duplicate destination, foreign root, Windows-invalid names, size
     cap; Apple metadata members skipped), and the deviation-entry rule on a synthetic file (absent or
     duplicated entry, no or two UTC times, dated too early or in the future, E2e or the step not named,
     already cited, malformed identifier).
  3. T2 extraction of synthetic 4D NIfTI files (int16; float32 on an oblique grid; scaled int16; a vector intent;
     no active coordinate form; differing qform and sform; big-endian int16, float32, uint16 and scaled int16):
     exact values and dtype (byte order included), stored spatial fields unchanged, unit scaling, scalar
     SimpleITK read, and the frozen eligibility still seeing the source's coordinate forms; refusals for a 3D
     image and a channel-count mismatch; altered outputs fail verification.
  4. Per-label eligibility edge cases: 8 voxels in 2x2x2, 7 voxels, 8 voxels in a line, 3 voxels in a line, a
     flat label, an absent label, non-integral labels, a shifted mask grid, non-mm units, a non-finite intensity;
     the reason-code category of every source-code combination.
  5. Hippocampus end to end through e2e_prepare.py, with the public dataset.json and synthetic volumes named as
     the 24 C.5 sources: manifest and receipt with exactly the shared keys, the shared-interface rules a plan
     builder applies (restated here, not imported), labels and codes (Section 7.6, eligibility per label only:
     every source source-eligible with reason_code null and no source reason, the frozen source-domain codes of
     the non-mm and non-integral sources recorded as information only; 24 source-eligible sources, 23 and 21
     eligible units), the preparation record and run label;
     refusals for a wrong file hash, an altered dataset.json and existing outputs; after a stop for a source
     finding, a new run only as a recorded deviation (not as a technical retry), labelled and citing the stop;
     in-process refusals for a self-test root outside REVPRIV/selftest/, self-test options without a self-test
     root and released C.5 hashes; links that lead outside REVPRIV/selftest/ (removed afterwards).
  5b. Partial outputs (E2-PR07), in process: a run that stops (a source finding, an unexpected exception while an
     output is being written) or is interrupted renames the canonical outputs it wrote, and the temporary file of
     the output it was writing, to <stem>_attempt<n><suffix>, listed in its failure record; a technical retry then
     writes fresh canonical names and its preflight record lists the kept files; outputs left by a run that ended
     without any record are refused for a new run without a label and for a first run, listed in the preflight
     record of a technical retry and renamed once it has passed; once the last output (the completion signal)
     exists nothing is renamed and every new run is refused.
  6. Prostate end to end through a local http.server on 127.0.0.1: download (headers sent and recorded, kept
     bytes hashed), MD5 mismatch (bytes kept, extraction refused), second and third attempts only under their
     own deviation entries, redirect, short body and HTTP 404 (headers and kept bytes recorded), in-process
     refusals for URLs other than 127.0.0.1 and for self-test options without a self-test root; extraction of a
     benign archive, and four malicious archives (absolute path, '..', symbolic link, hard link) refused before
     anything is written; preparation (T2 values, big-endian sources, eligibility with every applicable reason,
     label names, units, receipt; a pair whose image and label files are missing is
     preparation_or_verification_failed with every label so, its eligibility not assessed); private download
     record or inventory differing from the public record; after an altered extracted file, a new run only as a
     recorded deviation; after a run that ended without a record and left a receipt and a temporary manifest
     behind, a technical retry only with the same code and configuration, which renames them once its preflight
     has passed and writes fresh canonical names.
  7. Hygiene: no __pycache__ in the repository, no E2e output in results/, no stray file in the working
     directory, no local path in the public outputs or in the two E2e files, and the Section 0.2 and exposure
     labels in every public and private record (receipts and manifests kept under attempt names included).
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import contextlib  # noqa: E402
import copy  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402
import hashlib  # noqa: E402
import http.server  # noqa: E402
import importlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tarfile  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from unittest import mock  # noqa: E402

import nibabel as nib  # noqa: E402
import numpy as np  # noqa: E402
import SimpleITK as sitk  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import e2e_prepare as e2e  # noqa: E402

FAILURES = []
SOURCE_KEYS = {'id', 'collection', 'source_basename', 'modality', 'selection_rank', 'context_mm', 'image', 'mask',
               'image_sha256', 'mask_sha256', 'source_image_sha256', 'source_mask_sha256', 'eligible', 'reason_code',
               'labels', 'verification'}
TOP_KEYS = {'schema', 'arm', 'created_utc', 'code_sha256', 'sources'}
LABEL_KEYS = {'eligible', 'voxels', 'bbox_extent', 'reason_code'}
FEWER = 'mask:foreground_fewer_than_8_voxels'
FLAT = 'mask:foreground_not_3d_extent'
EXCLUDED = 'source_excluded'
FAILED = 'preparation_or_verification_failed'
ALLOWED_REQUEST_HEADERS = {'host', 'user-agent', 'accept-encoding', 'connection'}
# Restated rules of a plan builder that reads the prepared manifests (stricter path pattern: no look-behind;
# reason_code a status category of E2c/E2d, given by the specific codes of verification.eligibility).
CONSUMER_REASON = re.compile(r'[a-z0-9_]+(?::[a-z0-9_]+)*')
CONSUMER_PATH = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/')
CONSUMER_CATEGORIES = (EXCLUDED, FAILED)
# The codes of a Task05_Prostate source without a verified extracted T2 image (e2_plans.E2E_PREPARATION_CODES): the
# released image file missing or its SHA-256 unreadable included.
CONSUMER_T2_CODES = ('image:source_hash_unavailable', 'image:t2_channel_not_identified', 'image:t2_channel_unavailable',
                     FAILED)
# Cross-component contract item 1: the E2 file list, character for character and in this order.
CONTRACT_REQUIRED_FILES = tuple('scripts/revision_2026_12/' + name for name in (
    'e2_prepare_crops.py', 'selftest_e2_prepare_crops.py', 'e2e_prepare.py', 'selftest_e2e_prepare.py', 'e2_plans.py',
    'selftest_e2_plans.py', 'predict_states.py', 'selftest_e2p.py', 'run_e2.py', 'selftest_e2_launcher.py',
    'analysis/e2_analysis.py', 'selftest_e2_analysis.py', 'preflight.py', 'revision_harness.py'))
# Cross-component contract item 2: the heading of the E2 section of CLARIFICATIONS.md (an em dash, U+2014).
CONTRACT_HEADING = '## E2 ' + chr(0x2014) + ' Coverage extension (Section 7)'
# Receipts and manifests, also when kept under attempt names (E2-PR07): exactly the shared top-level keys, the labels
# in every source's verification.
MANIFEST_LIKE = re.compile(r'(?:prepared_manifest|[a-z]+_prepared_receipt)(?:_attempt[0-9]+(?:_[0-9]+)?)?\.json')
# Synthetic path-like and contact strings for the public-record check, assembled at run time so that this file
# holds no path or address literal.
SYNTHETIC_DRIVE = 'Q' + ':'
SYNTHETIC_PUBLIC_LEAKS = (SYNTHETIC_DRIVE + '\\' + 'synthetic-person', 'R' + ':/' + 'synthetic-data',
                          'x' + SYNTHETIC_DRIVE + '/synthetic-data', '/' + 'home' + '/synthetic-person',
                          '/' + 'Users' + '/synthetic-person', 'synthetic-person' + '@' + 'example' + '.org',
                          'file' + ':///synthetic')
SYNTHETIC_ABSOLUTE_TARGET = '/' + 'synthetic-root' + '/target'


def check(condition, message):
    print(('ok   ' if condition else 'FAIL ')+message, flush=True)
    if not condition:
        FAILURES.append(message)
    return bool(condition)


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    environment['GIT_OPTIONAL_LOCKS'] = '0'
    return environment


class Runner:
    def __init__(self, interpreter, roots, cwd):
        self.interpreter, self.roots, self.cwd = interpreter, roots, cwd

    def __call__(self, command, *arguments):
        process = subprocess.run([str(self.interpreter), '-I', '-B', '-X', 'utf8', str(HERE/'e2e_prepare.py'), command,
                                  '--roots', str(self.roots), *[str(value) for value in arguments]],
                                 cwd=str(self.cwd), env=child_environment(), capture_output=True, text=True,
                                 encoding='utf-8', errors='replace', timeout=900)
        if process.returncode not in (0, 2, 3) or 'Traceback' in process.stderr:
            print(process.stdout[-3000:], process.stderr[-3000:], flush=True)
        return process


def expect_raises(function, exception, message, reason=None, text=None):
    try:
        function()
    except exception as error:
        return check((reason is None or getattr(error, 'reason', None) == reason)
                     and (text is None or text in str(error)),
                     f'{message} ({getattr(error, "reason", None) or str(error)[:90]})')
    except Exception as error:
        return check(False, f'{message} (raised {type(error).__name__}: {error})')
    return check(False, f'{message} (nothing raised)')


def refused(process, text=None):
    """A refusal: exit 2, one JSON line with status refused, the Section 0.2 label and the exposure label."""
    lines = [line for line in process.stdout.splitlines() if line.startswith('{"step"')]
    try:
        record = json.loads(lines[-1]) if lines else {}
    except ValueError:
        record = {}
    return (process.returncode == 2 and record.get('status') == 'refused' and record.get('label') == e2e.LABEL
            and record.get('exposure') in e2e.EXPOSURES.values() and (text is None or text in record.get('reason', '')))


# ---------------------------------------------------------------- committed code, amendment and host processes

PLANS = []


def plans_module():
    """e2_plans.py (standard library only, same folder), imported once for the interface checks of the
    cross-component contract; None if it cannot be imported (the exception type is printed)."""
    if not PLANS:
        try:
            PLANS.append(importlib.import_module('e2_plans'))
        except Exception as error:
            print(f'note e2_plans.py cannot be imported ({type(error).__name__})', flush=True)
            PLANS.append(None)
    return PLANS[0]


def contract_digest(readings):
    """SHA-256 of a readings list by the rule of cross-component contract item 2 (restated here, not imported)."""
    text = json.dumps(list(readings), sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def fake_preflight(tracked, calls=None):
    """preflight() replaced: a passed revision preflight with the given code-file record; every call is recorded."""
    def preflight(roots, experiment, environments, required_files=()):
        if calls is not None:
            calls.append({'experiment': experiment, 'environments': list(environments),
                          'required_files': [Path(path) for path in required_files],
                          'git_optional_locks': os.environ.get('GIT_OPTIONAL_LOCKS')})
        return True, {'schema': 'radaccord-revision-preflight-1', 'protocol_id': e2e.PROTOCOL_ID, 'label': e2e.LABEL,
                      'experiment': experiment, 'checked_utc': e2e.now(), 'checks': {'synthetic_check': True},
                      'passed': True, **tracked}, {'synthetic': True}
    return preflight


def synthetic_launcher(folder, names, file_name):
    """A launcher whose E2_CODE has the form used by run_e2.py: tuple(f'{CODE_DIRECTORY}/{name}' for name in (...))."""
    path = Path(folder)/file_name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("CODE_DIRECTORY = 'scripts/revision_2026_12'\n"
                    "E2_CODE = tuple(f'{CODE_DIRECTORY}/{name}' for name in (\n    "
                    + ', '.join(repr(name) for name in names) + '))\n', encoding='utf-8')
    return path


# The synthetic readings of the self-test (a non-ASCII character included).
SYNTHETIC_READINGS = ({'id': 'E2-PR01', 'sections': '1.4, 0.4', 'rule': 'Synthetic reading of the self-test.'},
                      {'id': 'E2-PR02', 'sections': '7.6', 'rule': 'Synthetic reading ' + chr(0x2014) + ' with an em dash.'})


def synthetic_readings(folder, readings=SYNTHETIC_READINGS):
    """A synthetic E2_PREPARATION_READINGS literal (with a non-ASCII character) in a file of its own."""
    path = Path(folder)/'synthetic_readings.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('"""Synthetic readings (self-test)."""\nE2_PREPARATION_READINGS = ' + repr(readings) + '\n',
                    encoding='utf-8')
    return path, readings


def contract_reading_lines(readings):
    """The reading lines of a DEVIATIONS.md entry by the format of cross-component contract item 2 (restated here)."""
    return [f"  - {entry['id']} (Section {entry['sections']}): {entry['rule']}" for entry in readings]


def amended_deviations(digest, readings=SYNTHETIC_READINGS):
    """A synthetic DEVIATIONS file whose entry D9 records the readings SHA-256 and every reading line (D8 does not)."""
    return (DEVIATIONS_HEADER + '\n### D8: E6b technical retry (synthetic)\n- UTC time: 2026-12-04T00:00:00Z\n'
            '- Reason: synthetic entry without the readings.\n'
            '\n### D9: E2 preparation pre-execution amendment: readings bound before execution\n'
            '- UTC time: 2026-12-05T00:00:00Z\n'
            f'- Reason: the readings of the E2 preparation (SHA-256 {digest}) are bound before execution.\n'
            + ''.join(line+'\n' for line in contract_reading_lines(readings)) +
            '- Changed files: none of the protocol files.\n- Results affected: none (synthetic).\n')


def clarifications_text(body):
    """A synthetic CLARIFICATIONS file: an earlier section, then body."""
    return ('# Clarifications (synthetic self-test file)\n\n## E1 ' + chr(0x2014) + ' Another section\n\nText.\n\n---\n\n'
            + body)


def section_with(digest):
    """A synthetic CLARIFICATIONS file whose E2 section records digest; a later section follows."""
    return clarifications_text(f'{CONTRACT_HEADING}\n\n1. **E2 preparation (D9, `{digest}`).** Synthetic item.\n\n'
                               '---\n\n## E2-P ' + chr(0x2014) + ' Header-only source data types (Section 7.1)\n\nText.\n')


def study_patches(tracked, launcher, readings_path, deviations, clarifications, lister, calls=None):
    """Every outside input of Context.start replaced: the revision preflight, the peer gate (the literals of
    e2e_prepare.py itself), the launcher list, the readings file, DEVIATIONS.md, CLARIFICATIONS.md and the host
    process listing (revision_processes() keeps its own code; only the listing is synthetic)."""
    stack = contextlib.ExitStack()
    original = e2e.revision_processes
    stack.enter_context(mock.patch.object(e2e, 'preflight', fake_preflight(tracked, calls)))
    stack.enter_context(mock.patch.object(e2e, 'E2_GATE_PEER', 'scripts/revision_2026_12/e2e_prepare.py'))
    stack.enter_context(mock.patch.object(e2e, 'E2_LAUNCHER', str(launcher)))
    stack.enter_context(mock.patch.object(e2e, 'READINGS_SOURCE', str(readings_path)))
    stack.enter_context(mock.patch.object(e2e, 'read_deviations', lambda: deviations))
    stack.enter_context(mock.patch.object(e2e, 'read_clarifications', lambda: clarifications))
    stack.enter_context(mock.patch.object(e2e, 'revision_processes', lambda: original(lister=lister)))
    return stack


# ---------------------------------------------------------------- synthetic deviation entries

DEVIATIONS_HEADER = ('# Deviations (synthetic self-test file)\n\nNot the protocol\'s DEVIATIONS.md; entries follow its '
                     'format.\n\n## Recorded deviations\n')


def entry_time(after=None):
    """A whole-second UTC time later than now and than `after` (ISO), waited out so that it is not in the future."""
    stamp = (datetime.now(timezone.utc)+timedelta(seconds=1)).replace(microsecond=0)
    if after is not None:
        stamp = max(stamp, (datetime.fromisoformat(after)+timedelta(seconds=1)).replace(microsecond=0))
    while datetime.now(timezone.utc) <= stamp:
        time.sleep(0.1)
    return stamp.strftime('%Y-%m-%dT%H:%M:%SZ')


def add_deviation(path, identifier, title, utc):
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(DEVIATIONS_HEADER, encoding='utf-8', newline='\n')
    with path.open('a', encoding='utf-8', newline='\n') as handle:
        handle.write(f'\n### {identifier}: {title}\n- UTC time: {utc}\n'
                     '- Outcome of the affected arm seen before the change: no\n'
                     f'- Reason: synthetic self-test entry ({title}).\n- Changed files: none\n- Results affected: none\n')
    return path


# ---------------------------------------------------------------- synthetic NIfTI files (no study data)

def save_nifti(values, affine, path, units='mm', qcode=1, scode=1, qaffine=None, slope=None, inter=None, intent=None,
               endianness='<'):
    header = nib.Nifti1Header(endianness=endianness)
    header.set_data_dtype(values.dtype)
    header.set_xyzt_units(units, 'sec')
    image = nib.Nifti1Image(values, affine, header)
    image.set_sform(affine, code=scode)
    image.set_qform(affine if qaffine is None else qaffine, code=qcode)
    if slope is not None:
        image.header.set_slope_inter(slope, inter)
    if intent is not None:
        image.header.set_intent(intent)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    nib.save(image, str(path))
    return Path(path)


def grid(spacing, origin, angle=0.0):
    rotation = np.array([[np.cos(angle), -np.sin(angle), 0.], [np.sin(angle), np.cos(angle), 0.], [0., 0., 1.]])
    affine = np.eye(4)
    affine[:3, :3] = rotation @ np.diag(spacing)
    affine[:3, 3] = origin
    return affine


def decoded(path):
    return np.asanyarray(nib.load(str(path)).dataobj)


# ---------------------------------------------------------------- 1. protocol records

def part_protocol():
    print('\n== 1. protocol records', flush=True)
    twin, markdown = e2e.protocol_records()
    rows, excluded, checks = e2e.hippocampus_protocol(twin, markdown)
    check(len(rows) == 24 and all(checks.values()) and len(excluded) == 15,
          'C.5: 24 rows, twin equal to the Markdown table, 15 excluded volumes, thresholds and names')
    public_dataset = ROOT/'protocol'/'sources'/'Task04_Hippocampus_dataset.json'
    check(sha256_file(public_dataset) == e2e.HIPPOCAMPUS_DATASET_SHA256,
          'the public copy of the Hippocampus dataset.json has the frozen SHA-256')
    document = e2e.strict_json(public_dataset.read_bytes())
    names = [Path(row['image']).name for row in document['training']]
    pool = sorted((e2e.selection_key(name), name) for name in names if name[:-7] not in excluded)
    check(len(names) == 260 and len(pool) == 245, '260 training pairs and a pool of 245')
    check([name[:-7] for _, name in pool[:24]] == [row['source'] for row in rows]
          and [key for key, _ in pool[:24]] == [row['selection_key'] for row in rows],
          'the salted ranking recomputed from dataset.json reproduces the 24 C.5 sources and keys')
    check(e2e.selection_key('hippocampus_320.nii.gz') == rows[0]['selection_key'],
          'BASENAME in the selection key includes .nii.gz')
    bad_markdown = markdown.replace(rows[4]['image_sha256'], '0'*64)
    expect_raises(lambda: e2e.hippocampus_protocol(twin, bad_markdown), e2e.Refusal,
                  'a Markdown C.5 table with an altered file hash is refused')
    bad_twin = copy.deepcopy(twin)
    selection = bad_twin['appendix_C_input_hashes']['C.5_hippocampus_selection']['selection_list']
    selection[0], selection[1] = selection[1], selection[0]
    expect_raises(lambda: e2e.hippocampus_protocol(bad_twin, markdown), e2e.Refusal,
                  'a twin with two C.5 rows exchanged is refused')
    bad_twin = copy.deepcopy(twin)
    bad_twin['experiments']['E2']['E2e']['hippocampus']['pool']['excluded']['native_subset']['volumes'][0] = \
        'hippocampus_002'
    expect_raises(lambda: e2e.hippocampus_protocol(bad_twin, markdown), e2e.Refusal,
                  'a twin whose excluded list differs from C.5 is refused')
    prostate_checks, scoping = e2e.prostate_protocol(twin, markdown)
    check(all(prostate_checks.values()) and scoping == 239839232,
          'Prostate URL, MD5, MONAI record, T2 rule, labels and thresholds agree with the twin')
    bad_twin = copy.deepcopy(twin)
    bad_twin['experiments']['E2']['E2e']['prostate']['checksum']['full_archive_md5_must_equal'] = '0'*32
    expect_raises(lambda: e2e.prostate_protocol(bad_twin, markdown), e2e.Refusal, 'a twin with another MD5 is refused')
    return twin, rows


def part_study_configuration(roots_path, roots, rows):
    """Study-mode paths, hashes and download target, computed without reading or writing any study file."""
    print('\n== 1b. study configuration (computed only; nothing is read from or written to study folders)', flush=True)
    revpriv = Path(roots['roots']['REVPRIV']).resolve()
    watched = [revpriv/'E2e_hippocampus', revpriv/'E2e_prostate', ROOT/'results'/'revision_2026_12'/'E2e']
    before = [path.exists() for path in watched]
    parser = e2e.build_parser()
    args = parser.parse_args(['hippocampus', '--roots', str(roots_path)])
    ctx = e2e.Context(args, e2e.HIPPOCAMPUS_ARM, 'hippocampus', e2e.HIPPOCAMPUS_EXPOSURE)
    check(ctx.mode == 'study' and ctx.private_base == revpriv/'E2e_hippocampus'
          and ctx.public_base == ROOT/'results'/'revision_2026_12'/'E2e',
          'study: Hippocampus manifest in REVPRIV/E2e_hippocampus, receipt in results/revision_2026_12/E2e')
    data_root, expected, source = e2e.hippocampus_inputs(ctx, args, rows)
    check(data_root == Path(roots['roots']['UPG']).resolve()/'Task04_Hippocampus' and source == 'Appendix C.5'
          and expected == {row['source']+'.nii.gz': (row['image_sha256'], row['label_sha256']) for row in rows},
          'study: the 24 released files are read from UPG/Task04_Hippocampus and compared with the C.5 hashes')
    args = parser.parse_args(['prostate-download', '--roots', str(roots_path)])
    ctx = e2e.Context(args, e2e.PROSTATE_ARM, 'prostate-download', e2e.PROSTATE_EXPOSURE)
    check(e2e.download_target(ctx, args) == (e2e.PROSTATE_URL, e2e.PROSTATE_MD5)
          and e2e.PROSTATE_URL == 'https://msd-for-monai.s3-us-west-2.amazonaws.com/Task05_Prostate.tar'
          and e2e.PROSTATE_MD5 == '35138f08b1efaef89d7424d2bcc928db',
          'study: the download uses the protocol URL and the pinned MD5 (no override possible)')
    check(e2e.attempt_folder(ctx, 1) == revpriv/'E2e_prostate'/'download_attempt1'
          and ctx.private_base/'prepared_manifest.json' == revpriv/'E2e_prostate'/'prepared_manifest.json',
          'study: download into REVPRIV/E2e_prostate/download_attempt1; manifest REVPRIV/E2e_prostate/prepared_manifest.json')
    check([path.exists() for path in watched] == before, 'study configuration: nothing was created')


# ---------------------------------------------------------------- 1c. interpreter flags and committed code

def part_flags_and_code_gate(base, roots_path, cwd):
    print('\n== 1c. interpreter flags and committed code', flush=True)
    loose = {key: value for key, value in child_environment().items() if key != 'PYTHONDONTWRITEBYTECODE'}
    # Copies outside the repository: without -I, -B or -X utf8 nothing is imported from their folder.
    probe = base/'flags_probe'/'scripts'/'revision_2026_12'
    probe.mkdir(parents=True)
    for name in ('e2e_prepare.py', 'preflight.py'):
        shutil.copyfile(HERE/name, probe/name)
    results = []
    for flags in (['-I', '-X', 'utf8'], ['-B', '-X', 'utf8'], ['-I', '-B']):
        process = subprocess.run([sys.executable, *flags, str(probe/'e2e_prepare.py'), 'hippocampus', '--roots',
                                  str(roots_path)], cwd=str(cwd), env=loose, capture_output=True, text=True,
                                 encoding='utf-8', errors='replace', timeout=120)
        results.append(refused(process, 'interpreter_flags') and not process.stderr)
    check(all(results) and not (probe/'__pycache__').exists() and not any(cwd.iterdir()),
          'e2e_prepare.py (copy outside the repository) run without -I, -B or -X utf8 is refused with a labelled '
          'refusal before anything is imported from its folder; no __pycache__')
    copy = base/'flags_probe_selftest'
    copy.mkdir()
    for name in ('selftest_e2e_prepare.py', 'e2e_prepare.py', 'preflight.py'):
        shutil.copyfile(HERE/name, copy/name)
    results = []
    for flags in (['-I', '-X', 'utf8'], ['-I', '-B']):
        process = subprocess.run([sys.executable, *flags, str(copy/'selftest_e2e_prepare.py'), '--roots',
                                  str(roots_path)], cwd=str(cwd), env=loose, capture_output=True, text=True,
                                 encoding='utf-8', errors='replace', timeout=120)
        results.append(process.returncode == 1 and 'Run with python -I -B -X utf8' in process.stderr)
    check(all(results) and not (copy/'__pycache__').exists() and not any(cwd.iterdir()),
          'this self-test (copy) run without -B or -X utf8 stops before importing e2e_prepare.py; no __pycache__')

    # The E2 code rule (Section 1.4, stricter reading): the 14 files of cross-component contract item 1, the same
    # gate as e2_prepare_crops.py, the launcher list of run_e2.py among them.
    own = {name: getattr(e2e, name) for name in e2e.E2_GATE_NAMES}
    check(e2e.E2_REQUIRED_FILES == CONTRACT_REQUIRED_FILES and len(set(e2e.E2_REQUIRED_FILES)) == 14
          and e2e.gate_constants(HERE/'e2e_prepare.py') == own,
          'E2 code gate: E2_REQUIRED_FILES is the 14-file tuple of cross-component contract item 1, in its order (the '
          'two preparers, e2_plans.py, predict_states.py, run_e2.py and analysis/e2_analysis.py, each with its '
          'self-test, preflight.py and revision_harness.py), read back from the syntax tree of e2e_prepare.py')
    check(e2e.gate_constants(HERE/'e2_prepare_crops.py') == own,
          'E2 code gate: e2_prepare_crops.py (E2_GATE_PEER) defines the three literals identically')
    listed = e2e.launcher_code(HERE/'run_e2.py')
    check(listed is not None and set(listed) <= set(e2e.E2_REQUIRED_FILES),
          f'the launcher list E2_CODE of run_e2.py ({None if listed is None else len(listed)} files, read from its '
          'syntax tree) is a subset of E2_REQUIRED_FILES')
    plans = plans_module()
    theirs = plans.launcher_code(HERE/'run_e2.py') if hasattr(plans, 'launcher_code') else None
    check(theirs is not None and set(theirs) <= set(e2e.E2_REQUIRED_FILES) and list(theirs) == list(listed or []),
          'e2_plans.launcher_code(run_e2.py) is a subset of E2_REQUIRED_FILES and equals the list read here')
    complete = {'code_files_sha256': {path: '0'*64 for path in e2e.E2_REQUIRED_FILES},
                'untracked_files_not_part_of_this_run': ['scripts/revision_2026_12/run_e9.py']}
    committed = e2e.e2_code_rule(complete)
    check(committed['launcher_code_files_not_required'] == [] and committed['launcher_code_files'] == list(listed or []),
          'E2 code rule with the committed launcher run_e2.py: launcher_code_files_not_required == []')
    check(committed['same_gate'] is True and committed['passed'] is True,
          'E2 code rule with the committed peer e2_prepare_crops.py and launcher run_e2.py passes on a complete record')
    # The rule itself, on synthetic peers and launcher lists (independent of the other components' files).
    peers = base/'gate_peers'
    peers.mkdir()
    text = (HERE/'e2e_prepare.py').read_text(encoding='utf-8')
    removed = " 'scripts/revision_2026_12/run_e2.py',"
    (peers/'fewer_files.py').write_text(text.replace(removed, '', 1), encoding='utf-8')
    (peers/'no_gate.py').write_text('"""Synthetic module without the gate."""\n', encoding='utf-8')
    names = [path.removeprefix('scripts/revision_2026_12/') for path in CONTRACT_REQUIRED_FILES]
    launcher = synthetic_launcher(peers, names, 'launcher_all.py')
    extra = synthetic_launcher(peers, names+['e2_extra_tool.py'], 'launcher_extra.py')
    (peers/'launcher_literal.py').write_text(f'E2_CODE = {list(CONTRACT_REQUIRED_FILES[:3])!r}\n', encoding='utf-8')
    (peers/'launcher_without_list.py').write_text('E2_CODE = None\n', encoding='utf-8')

    def without(suffix):
        return dict(complete, code_files_sha256={path: value for path, value in complete['code_files_sha256'].items()
                                                 if not path.endswith(suffix)})

    def untracked(path):
        return dict(complete, untracked_files_not_part_of_this_run=[path])

    def rule(public, peer=HERE/'e2e_prepare.py', listing=launcher):
        return e2e.e2_code_rule(public, peer=peer, launcher=listing)
    rules = [rule(complete), rule(complete, listing=peers/'launcher_literal.py'),
             rule(without('/predict_states.py')), rule(without('/run_e2.py')), rule(without('/analysis/e2_analysis.py')),
             rule(without('/selftest_e2_plans.py')), rule(without('/selftest_e2_launcher.py')),
             rule(without('/selftest_e2p.py')), rule(without('/selftest_e2_analysis.py')),
             rule(untracked('scripts/revision_2026_12/selftest_predict_states.py')),
             rule(untracked('scripts/revision_2026_12/analysis/e2_tables.py')), rule({'error_type': 'CalledProcessError'}),
             rule(complete, peer=peers/'fewer_files.py'), rule(complete, peer=peers/'no_gate.py'),
             rule(complete, peer=peers/'absent.py'), rule(complete, listing=extra),
             rule(complete, listing=peers/'launcher_without_list.py'), rule(complete, listing=peers/'absent_launcher.py')]
    check(text.count(removed) == 1 and [item['passed'] for item in rules] == [True, True]+[False]*16
          and rules[2]['required_files_not_committed'] == ['scripts/revision_2026_12/predict_states.py']
          and rules[6]['required_files_not_committed'] == ['scripts/revision_2026_12/selftest_e2_launcher.py']
          and rules[9]['e2_files_not_committed'] == ['scripts/revision_2026_12/selftest_predict_states.py']
          and rules[0]['same_gate'] and not rules[12]['same_gate'] and not rules[14]['same_gate']
          and rules[0]['launcher_code_files'] == list(CONTRACT_REQUIRED_FILES)
          and rules[0]['launcher_code_files_not_required'] == []
          and rules[15]['launcher_code_files_not_required'] == ['scripts/revision_2026_12/e2_extra_tool.py']
          and rules[16]['launcher_code_files'] is None and rules[17]['launcher_code_files_not_required'] is None,
          'E2 code rule: passes only with every required E2 file committed, no untracked E2 file, the identical gate in '
          'the peer and every launcher file among the required ones (refused: predict_states.py, run_e2.py, the '
          'analysis script or a self-test missing; an untracked E2 file; a failed preflight record; a peer gate that '
          'differs, is missing or is absent; a launcher list with another file, without a literal list, or absent)')
    gate_start(base, roots_path, complete, without('/predict_states.py'), launcher)


def gate_start(base, roots_path, complete, incomplete, launcher):
    """Context.start on synthetic inputs. The preflight of a run is called with every E2 file and without optional
    git index locks. In study mode every check must pass: a failing E2 code rule, the readings SHA-256 missing from
    DEVIATIONS.md, missing from (or only outside) the E2 section of CLARIFICATIONS.md, other revision processes on
    the host, and a process listing that is unavailable or fails each refuse the run, which then wrote nothing but its
    two preflight records and is not counted as started. In a self-test all of them are recorded only. The preflight,
    the peer gate, the launcher list, the readings, both protocol files and the process listing are replaced here,
    and the study-mode outputs are redirected into REVPRIV/selftest/ (nothing is read from or written to study
    folders)."""
    calls = []
    readings_path, readings = synthetic_readings(base/'synthetic'/'gate_readings')
    digest = contract_digest(readings)
    first = {'kind': 'first', 'number': 1, 'follows': None, 'deviation': None}
    parser = e2e.build_parser()

    def patches(tracked=complete, deviations=amended_deviations(digest), clarifications=section_with(digest),
                lister=lambda: []):
        return study_patches(tracked, launcher, readings_path, deviations, clarifications, lister, calls)

    def context(root=None):
        args = parser.parse_args(['hippocampus', '--roots', str(roots_path)]
                                 + ([] if root is None else ['--selftest-root', str(root)]))
        return e2e.Context(args, e2e.HIPPOCAMPUS_ARM, 'hippocampus', e2e.HIPPOCAMPUS_EXPOSURE), args

    def preflight_record(ctx):
        records = sorted(ctx.public_base.glob('hippocampus_preflight_*.json'))
        return json.loads(records[-1].read_text(encoding='utf-8')) if records else {}

    # Self-test mode: the preflight and every rule are recorded, not required.
    ctx, args = context(base/'run_gate_selftest')
    ctx.plan_run(args, 'hippocampus', 'hippocampus', frozen=('select',))
    with patches(lister=lambda: [{'pid': 4242, 'name': 'run_e9.py', 'reason': 'revision_marker'}]), \
            mock.patch.dict(os.environ, {'GIT_OPTIONAL_LOCKS': '1'}):
        ctx.start('hippocampus')
    record = preflight_record(ctx)
    check(len(calls) == 1 and calls[0]['required_files'] == [ROOT/path for path in e2e.E2_REQUIRED_FILES]
          and calls[0]['git_optional_locks'] == '0' and calls[0]['environments'] == ['ENV_ORACLE']
          and record.get('revision_preflight_passed') is True and record['e2_code_rule']['passed'] is True
          and record['preparation_readings']['recorded_in'] == 'D9' and record['clarification_section']['passed'] is True
          and record.get('mode') == 'selftest',
          'the preflight of a run is called with every file of E2_REQUIRED_FILES and GIT_OPTIONAL_LOCKS=0; the E2 code '
          'rule, the readings entry and the clarification section are recorded in the public preflight record')
    check(record['other_revision_processes']['count'] == 1 and record.get('passed') is False and ctx.started
          and record['other_revision_processes']['processes'] == [{'pid': 4242, 'name': 'run_e9.py',
                                                                   'reason': 'revision_marker'}],
          'self-test mode: another revision process on the host is recorded (passed = false) and the run still starts')

    def study_context(name):
        """A study-mode context whose outputs are redirected into REVPRIV/selftest/."""
        ctx, args = context()
        folder = base/name
        ctx.public_base, ctx.private_base = folder/'public'/'E2e', folder/'private'/e2e.HIPPOCAMPUS_ARM
        return ctx, args

    def written(ctx):
        return sorted(path.name for folder in (ctx.public_base, ctx.private_base) if folder.is_dir()
                      for path in folder.rglob('*') if path.is_file())

    def refused_study(name, message, text, **changes):
        ctx, args = study_context(name)
        ctx.plan_run(args, 'hippocampus', 'hippocampus', frozen=('select',))
        with patches(**changes):
            expect_raises(lambda: ctx.start('hippocampus'), e2e.Refusal, message, text=text)
        record = preflight_record(ctx)
        check(record.get('passed') is False and record.get('mode') == 'study' and not ctx.started
              and written(ctx) == sorted([f'hippocampus_preflight_{ctx.stamp}.json',
                                          f'hippocampus_preflight_private_{ctx.stamp}.json']),
              f'{message}: passed = false; nothing but the public and private preflight records was written')
        return record
    record = refused_study('run_gate_study_refused', 'study mode: a failing E2 code rule (predict_states.py not '
                           'committed) refuses the run although the revision preflight passed',
                           'E2 code rule passed: False', tracked=incomplete)
    check(record.get('revision_preflight_passed') is True
          and record['e2_code_rule']['required_files_not_committed'] == ['scripts/revision_2026_12/predict_states.py'],
          'study mode: the refused run records the failed rule')
    ctx, args = study_context('run_gate_study_refused')
    ctx.plan_run(args, 'hippocampus', 'hippocampus', frozen=('select',))
    check(ctx.run_attempt == first and [run['state'] for run in ctx.earlier_runs] == ['not_started'],
          'study mode: after the refusal the next run is a first run (the refused run was not started)')
    record = refused_study('run_gate_no_readings', 'study mode: DEVIATIONS.md without the readings SHA-256 refuses the '
                           'run', 'recorded in protocol/revision_2026-12/DEVIATIONS.md: False',
                           deviations=amended_deviations('0'*64))
    check(record['preparation_readings']['recorded_in'] is None and record['preparation_readings']['readings_sha256']
          == digest and record['clarification_section']['passed'] is True and record['e2_code_rule']['passed'] is True,
          'study mode: the missing readings entry is recorded with the readings SHA-256')
    record = refused_study('run_gate_no_section', 'study mode: CLARIFICATIONS.md without the E2 section refuses the run',
                           'of protocol/revision_2026-12/CLARIFICATIONS.md: False',
                           clarifications=clarifications_text(f'Digest {digest} outside any E2 section.\n'))
    check(record['clarification_section']['section_found'] is False and record['preparation_readings']['passed'],
          'study mode: the missing section is recorded (section_found = false)')
    record = refused_study('run_gate_sha_outside_section', 'study mode: the readings SHA-256 only after the end of the E2 '
                           'section refuses the run', 'of protocol/revision_2026-12/CLARIFICATIONS.md: False',
                           clarifications=clarifications_text(f'{CONTRACT_HEADING}\n\nNo digest.\n\n---\n\n{digest}\n'))
    check(record['clarification_section']['section_found'] is True
          and record['clarification_section']['heading'] == CONTRACT_HEADING,
          'study mode: a section without the SHA-256 is recorded (section_found = true, passed = false)')
    process_name = SYNTHETIC_DRIVE + '\\' + 'synthetic-clone' + '\\' + 'run_e9.py'
    record = refused_study('run_gate_processes', 'study mode: other revision processes on the host refuse the run',
                           'other revision processes on the host: 2',
                           lister=lambda: [{'pid': 4242, 'name': process_name, 'reason': 'names ' + process_name},
                                           {'pid': 4343, 'script': 'command line not readable'}])
    check(record['other_revision_processes']['count'] == 2 and record['other_revision_processes']['listing_available']
          and record['other_revision_processes']['processes'] == [
              {'pid': 4242, 'name': 'run_e9.py', 'reason': None},
              {'pid': 4343, 'name': 'command line not readable', 'reason': None}],
          'study mode: the processes found are recorded path-free (count, process id, script name)')
    record = refused_study('run_gate_listing_unavailable', 'study mode: an unavailable process listing refuses the run',
                           'other revision processes on the host: listing unavailable', lister=lambda: None)
    check(record['other_revision_processes']['listing_available'] is False
          and record['other_revision_processes']['count'] is None, 'study mode: the unavailable listing is recorded')

    def failing():
        raise OSError('synthetic listing failure')
    record = refused_study('run_gate_listing_failed', 'study mode: a process listing that fails refuses the run',
                           'listing unavailable', lister=failing)
    check(record['other_revision_processes']['error_type'] == 'OSError', 'study mode: the failed listing is recorded')
    ctx, args = study_context('run_gate_study_passed')
    ctx.plan_run(args, 'hippocampus', 'hippocampus', frozen=('select',))
    with patches():
        ctx.start('hippocampus')
    record = preflight_record(ctx)
    check(ctx.started and record.get('passed') is True and record['other_revision_processes']['count'] == 0
          and record['preparation_readings']['recorded_in'] == 'D9' and record['clarification_section']['passed']
          and record.get('partial_outputs_found') == [] and record.get('partial_outputs_kept') == [],
          'study mode: with the revision preflight, the E2 code rule, the readings entry, the clarification section '
          'and no other revision process on the host, the run starts')


# ---------------------------------------------------------------- 1d. amendment, clarification section, processes

def part_amendment(base):
    print('\n== 1d. pre-execution amendment, clarification section, cited deviations, host processes', flush=True)
    plans = plans_module()
    readings_path, readings = synthetic_readings(base/'synthetic'/'amendment')
    digest = contract_digest(readings)
    check(e2e.preparation_readings(readings_path) == readings and e2e.readings_sha256(readings) == digest,
          'readings SHA-256: the canonical JSON of cross-component contract item 2 (sorted keys, compact separators, '
          'ensure_ascii=False; a non-ASCII reading included), the readings read from the syntax tree')
    expect_raises(lambda: e2e.readings_sha256([{'id': 'E2-PR99', 'sections': '0', 'rule': float('nan')}]), ValueError,
                  'readings SHA-256: a non-finite value is refused (allow_nan=False)')
    real = e2e.preparation_readings()
    check(real is not None and hasattr(plans, 'readings_sha256')
          and e2e.readings_sha256(real) == plans.readings_sha256(plans.E2_PREPARATION_READINGS) == contract_digest(real)
          and [entry['id'] for entry in real] == [entry['id'] for entry in plans.E2_PREPARATION_READINGS],
          'E2_PREPARATION_READINGS of e2_plans.py, read from its syntax tree, gives the SHA-256 of '
          'e2_plans.readings_sha256')
    preamble = DEVIATIONS_HEADER.replace('## Recorded deviations\n', f'Digest {digest} in the preamble.\n\n'
                                         '## Recorded deviations\n')
    rules = [e2e.readings_rule(text, readings_path) for text in
             (amended_deviations('0'*64), amended_deviations(digest), preamble, '')]
    check([item['passed'] for item in rules] == [False, True, False, False] and rules[1]['recorded_in'] == 'D9'
          and rules[0]['recorded_in'] is None and all(item['readings_sha256'] == digest for item in rules)
          and rules[1]['entries'] == ['E2-PR01', 'E2-PR02'] and rules[1]['file'] == e2e.DEVIATIONS_FILE,
          'readings rule: the SHA-256 is found in the amended synthetic DEVIATIONS file (entry D9) and not before it was '
          'amended; a SHA-256 outside every entry does not count')
    check(e2e.readings_rule(amended_deviations(digest), base/'synthetic'/'absent_readings.py')['passed'] is False,
          'readings rule: readings that cannot be read never pass')
    # Every reading verbatim as whole lines in the single entry with the SHA-256 (cross-component contract item 2):
    # the same results as e2_plans.amendment_recorded, also for a reading with sub-bullets.
    amended = amended_deviations(digest)
    line = contract_reading_lines(readings)[1]
    entry = amended[amended.index('\n### D9:')+1:]
    cases = {'recorded': (amended, 'D9'),
             'a reading line changed': (amended.replace(line, line[:-1]+';', 1), None),
             'a reading line extended': (amended.replace(line, line+' Extra.', 1), None),
             'a reading line missing': (amended.replace(line+'\n', '', 1), None),
             'the entry recorded twice': (amended+'\n'+entry.replace('### D9:', '### D10:', 1), None)}
    results = {name: e2e.readings_rule(text, readings_path)['recorded_in'] for name, (text, _) in cases.items()}
    shared = {name: plans.amendment_recorded(text, readings, digest) for name, (text, _) in cases.items()} \
        if hasattr(plans, 'amendment_recorded') else None
    check(results == {name: expected for name, (_, expected) in cases.items()} == shared,
          'readings rule: one entry with the SHA-256 and every reading verbatim (a changed, extended or missing reading '
          'line and the entry recorded twice are refused), as e2_plans.amendment_recorded')
    bulleted = SYNTHETIC_READINGS+({'id': 'E2-PR03', 'sections': '7.2',
                                    'rule': 'Synthetic lead:\n    - first point;\n    - second point.'},)
    bulleted_path, _ = synthetic_readings(base/'synthetic'/'amendment_bulleted', bulleted)
    bulleted_digest = contract_digest(bulleted)
    recorded = amended_deviations(bulleted_digest, bulleted)
    swapped = recorded.replace('    - first point;\n    - second point.', '    - second point.\n    - first point;', 1)
    check(e2e.readings_rule(recorded, bulleted_path)['recorded_in'] == 'D9' and swapped != recorded and
          e2e.readings_rule(swapped, bulleted_path)['recorded_in'] is None and
          (not hasattr(plans, 'amendment_recorded') or
           (plans.amendment_recorded(recorded, bulleted, bulleted_digest) == 'D9' and
            plans.amendment_recorded(swapped, bulleted, bulleted_digest) is None)),
          'readings rule: a reading with sub-bullets is recorded as its consecutive whole lines (reordered sub-bullets '
          'are refused), as e2_plans.amendment_recorded')

    # The E2 section of CLARIFICATIONS.md (cross-component contract item 2).
    check(e2e.E2_SECTION_HEADING == CONTRACT_HEADING and e2e.SECTION_END == '---'
          and e2e.CLARIFICATIONS_FILE == 'protocol/revision_2026-12/CLARIFICATIONS.md',
          'clarification section: the exact heading of cross-component contract item 2 (with an em dash), ended by '
          '"---" or the next "## " line')
    check(getattr(plans, 'E2_SECTION_HEADING', None) == e2e.E2_SECTION_HEADING,
          'the heading equals e2_plans.E2_SECTION_HEADING')
    later = '## E2-P ' + chr(0x2014) + ' Header-only source data types (Section 7.1)'
    item = f'1. **E2 preparation (D9, `{digest}`).** Synthetic item.'
    cases = [
        ('a section with the SHA-256 before its "---"', f'{CONTRACT_HEADING}\n\n{item}\n\n---\n\n{later}\n', True),
        ('a section that runs to the end of the file', f'{CONTRACT_HEADING}\n\n{item}\n', True),
        ('a "### " heading inside the section', f'{CONTRACT_HEADING}\n\n### Items\n\n{item}\n\n---\n', True),
        ('CRLF line ends', f'{CONTRACT_HEADING}\r\n\r\n{item}\r\n\r\n---\r\n', True),
        ('no E2 section', f'{item}\n', False),
        ('the SHA-256 after the "---" that ends the section', f'{CONTRACT_HEADING}\n\nNo digest.\n\n---\n\n{item}\n',
         False),
        ('the SHA-256 in a later "## " section', f'{CONTRACT_HEADING}\n\nNo digest.\n\n{later}\n\n{item}\n', False),
        ('the SHA-256 before the heading', f'{item}\n\n{CONTRACT_HEADING}\n\nNo digest.\n', False),
        ('two E2 headings', f'{CONTRACT_HEADING}\n\n{item}\n\n---\n\n{CONTRACT_HEADING}\n\nNo digest.\n', False),
        ('a hyphen instead of the em dash', CONTRACT_HEADING.replace(chr(0x2014), '-') + f'\n\n{item}\n', False),
        ('trailing text after the heading', f'{CONTRACT_HEADING} (amended)\n\n{item}\n', False),
        ('a trailing space after the heading', f'{CONTRACT_HEADING} \n\n{item}\n', False),
        ('a level-3 heading', f'#{CONTRACT_HEADING}\n\n{item}\n', False),
    ]
    theirs = getattr(plans, 'clarification_section', None)
    agree = []
    for name, body, expected in cases:
        text = clarifications_text(body)
        result = e2e.clarification_rule(text, readings_path)
        section = e2e.clarification_section(text)
        check(result['passed'] is expected and result['readings_sha256'] == digest
              and result['section_found'] is (section is not None),
              f'clarification section: {name} ({"passes" if expected else "does not pass"})')
        other = theirs(text) if callable(theirs) else None
        agree.append(callable(theirs) and (isinstance(other, str) and digest in other) is expected
                     and (other is None) is (section is None))
    check(e2e.clarification_section(clarifications_text(cases[0][1])) == f'{CONTRACT_HEADING}\n\n{item}\n',
          'clarification section: the section runs from its heading to the line before "---"')
    check(all(agree), f'e2_plans.clarification_section agrees on every case ({agree.count(False)} disagree)')

    # Deviation entries already cited (E2PREP-06): the preflight record of a refused study-mode run cites nothing.
    folder = base/'unit_cited'/'public'/'E2e'
    folder.mkdir(parents=True)

    def cite(identifier):
        return {'kind': 'deviation_rerun', 'number': 2, 'follows': {}, 'deviation': {'id': identifier}}
    records = {'hippocampus_preflight_20261201T000000000000Z.json': {'mode': 'study', 'passed': False,
                                                                     'run_attempt': cite('D21')},
               'hippocampus_preflight_20261201T000001000000Z.json': {'mode': 'study', 'passed': True,
                                                                     'run_attempt': cite('D22')},
               'prostate_prepare_preflight_20261201T000002000000Z.json': {'mode': 'selftest', 'passed': False,
                                                                          'run_attempt': cite('D23')},
               'hippocampus_failure_20261201T000001000000Z.json': {'mode': 'study', 'run_attempt': cite('D24')},
               'prostate_download_record_attempt2.json': {'mode': 'study', 'deviation': 'D25', 'run_attempt': None},
               'prostate_extract_preflight_20261201T000003000000Z.json': {'mode': 'study', 'run_attempt': cite('D26')}}
    for name, value in records.items():
        (folder/name).write_text(json.dumps(value), encoding='utf-8')
    (folder/'unreadable.json').write_text('{"run_attempt": ', encoding='utf-8')
    (folder/'a_list.json').write_text('["D27"]', encoding='utf-8')
    check(e2e.cited_deviations(folder) == {'D22', 'D23', 'D24', 'D25'} and e2e.cited_deviations(base/'absent') == set(),
          'cited deviations: the preflight records of refused study-mode runs (passed false or absent) cite nothing, so '
          'their entries can be cited again; a passed study-mode preflight, a self-test run, a failure record and a '
          'download record cite theirs; unreadable records are ignored')

    # Host processes (E2-PR07): revision_processes() on synthetic listers.
    path_name = SYNTHETIC_DRIVE + '\\' + 'synthetic-clone' + '\\' + 'scripts' + '\\' + 'run_e9.py'
    empty, unavailable = e2e.revision_processes(lister=lambda: []), e2e.revision_processes(lister=lambda: None)

    def failing():
        raise ImportError('synthetic import failure')
    failed = e2e.revision_processes(lister=failing)
    found = e2e.revision_processes(lister=lambda: [{'pid': 7, 'name': path_name, 'reason': 'names ' + path_name},
                                                   {'pid': 8, 'script': 'command line not readable'},
                                                   {'pid': True, 'name': None}, 'not a process entry'])
    check(empty['passed'] is True and empty['count'] == 0 and empty['listing_available'] is True
          and unavailable['passed'] is False and unavailable['listing_available'] is False and unavailable['count'] is None
          and failed['passed'] is False and failed['error_type'] == 'ImportError' and failed['listing_available'] is False,
          'host processes: passed only for an available, empty listing; an unavailable or failing listing fails')
    check(found['passed'] is False and found['count'] == 4 and found['processes'] == [
              {'pid': 7, 'name': 'run_e9.py', 'reason': None}, {'pid': 8, 'name': 'command line not readable', 'reason': None},
              {'pid': None, 'name': 'name not recorded', 'reason': None},
              {'pid': None, 'name': 'name not recorded', 'reason': None}],
          'host processes: each process is recorded path-free (process id, the script name without folders, a reason '
          'without a path)')
    e2e.assert_public_text(json.dumps(found))
    check(True, 'host processes: the record passes the public-record check')
    function = getattr(plans, 'other_revision_processes', None)
    command = 'python -I -B -X utf8 '
    listing = [{'pid': 99, 'parent': 1, 'command': command + 'scripts/revision_2026_12/e2e_prepare.py hippocampus'},
               {'pid': 100, 'parent': 99, 'command': command + 'scripts/revision_2026_12/revision_harness.py'},
               {'pid': 10, 'parent': 1, 'command': command + SYNTHETIC_DRIVE + '\\' + 'synthetic-clone' + '\\scripts'
                + '\\revision_2026_12\\run_e6.py --roots synthetic'},
               {'pid': 11, 'parent': 1, 'command': None},
               {'pid': 20, 'parent': 1, 'command': 'python unrelated_tool.py'}]
    if check(callable(function), 'e2_plans.other_revision_processes exists (cross-component contract item 6)'):
        record = e2e.revision_processes(lister=lambda: function(listing=listing, own_pid=99))
        check(record['count'] == 2 and record['listing_available'] and [entry['pid'] for entry in record['processes']]
              == [10, 11] and record['processes'][0]['name'] == 'run_e6.py'
              and not e2e.PATH_PATTERN.search(json.dumps(record)),
              'e2_plans.other_revision_processes on a synthetic listing: this process tree is excluded, a revision '
              'script and a process whose command line cannot be read are found; recorded path-free')
    live = e2e.revision_processes()
    check(live['listing_available'] is True and live['error_type'] is None and live['count'] == len(live['processes'])
          and not e2e.PATH_PATTERN.search(json.dumps(live)),
          f'host processes: the listing of e2_plans.py, imported lazily, is available here ({live["count"]} other '
          'revision processes found; recorded only)')


# ---------------------------------------------------------------- 2. helpers and the tar member policy

def member(name, kind='file', size=1, linkname=''):
    info = tarfile.TarInfo(name)
    info.type = {'file': tarfile.REGTYPE, 'dir': tarfile.DIRTYPE, 'sym': tarfile.SYMTYPE, 'hard': tarfile.LNKTYPE,
                 'fifo': tarfile.FIFOTYPE, 'chr': tarfile.CHRTYPE}[kind]
    info.size = size if kind == 'file' else 0
    info.linkname = linkname
    return info


def part_helpers(base):
    print('\n== 2. helpers and the tar member policy', flush=True)
    expect_raises(lambda: e2e.strict_json(b'{"a": 1, "a": 2}'), ValueError, 'strict JSON refuses duplicate keys')
    expect_raises(lambda: e2e.strict_json(b'{"a": NaN}'), ValueError, 'strict JSON refuses non-finite constants')
    check(e2e.strict_json('\ufeff{"a": 1}'.encode('utf-8')) == {'a': 1}, 'strict JSON accepts a UTF-8 BOM')
    check(e2e.safe_relative('./imagesTr/prostate_00.nii.gz').parts == ('imagesTr', 'prostate_00.nii.gz'),
          'a dataset-relative path is accepted')
    for value in ('../x.nii.gz', '/abs/x.nii.gz', 'imagesTr\\x.nii.gz', 'C:x.nii.gz', '', './', 'a/../../b'):
        expect_raises(lambda value=value: e2e.safe_relative(value), e2e.DatasetError,
                      f'dataset path {value!r} is refused', 'unsafe_dataset_path')
    cases = [({'0': 'T2', '1': 'ADC'}, 0), ({'0': 'ADC', '1': 'T2'}, 1), ({'0': 't2', '1': 'ADC'}, None),
             ({'0': 'T2', '1': 'T2'}, None), ({'1': 'T2'}, None), ({'00': 'T2'}, None), ({}, None), (None, None),
             ({'0': 'T2 ', '1': 'ADC'}, None)]
    check(all(e2e.t2_channel({'modality': modality} if modality is not None else {})[0] == index
              for modality, index in cases), 'T2 channel rule: exact "T2", a single match, channel keys 0..n-1')
    check(e2e.t2_channel({'modality': {'0': 'ADC', '1': 'T2'}})[1] == 2, 'the channel count is read from dataset.json')
    e2e.assert_public_text(json.dumps({'url': e2e.PROSTATE_URL}), allowed=(e2e.PROSTATE_URL,))
    check(True, 'the archive URL passes the public-record check as the one exempted string')
    expect_raises(lambda: e2e.assert_public_text(json.dumps({'url': e2e.PROSTATE_URL})), ValueError,
                  'without the exemption the URL is flagged (the plan builder\'s path rule has no look-behind)')
    expect_raises(lambda: e2e.assert_public_text(json.dumps({'1': 'zone http://x', 'url': e2e.PROSTATE_URL}),
                                                 allowed=(e2e.PROSTATE_URL,)), ValueError,
                  'a URL inside another value (e.g. a label name) is flagged')
    for number, text in enumerate(SYNTHETIC_PUBLIC_LEAKS, 1):
        expect_raises(lambda text=text: e2e.assert_public_text(json.dumps(text)), ValueError,
                      f'public-record check flags synthetic leak {number} of {len(SYNTHETIC_PUBLIC_LEAKS)} (drive '
                      'letter, home folder, contact address or file URI)')
    expect_raises(lambda: e2e.assert_public_text(json.dumps('a PrivateRootName b'), markers=('privaterootname',)),
                  ValueError, 'a concrete private root marker is flagged (case-insensitive)')
    part_deviation_rule(base)
    check(e2e.json_safe({'a': float('nan'), 'b': np.float32(1.5), 'c': np.int64(3), 'd': (1, 2)})
          == {'a': 'NaN', 'b': 1.5, 'c': 3, 'd': [1, 2]}, 'records encode NaN as text and numpy scalars as numbers')

    benign = [member('Task05_Prostate', 'dir'), member('Task05_Prostate/dataset.json', size=10),
              member('Task05_Prostate/imagesTr', 'dir'), member('Task05_Prostate/imagesTr/prostate_00.nii.gz', size=20),
              member('./Task05_Prostate/labelsTr', 'dir'), member('Task05_Prostate/labelsTr/prostate_00.nii.gz', size=5),
              member('Task05_Prostate/._dataset.json', size=4), member('Task05_Prostate/imagesTr/._prostate_00.nii.gz'),
              member('Task05_Prostate/.DS_Store', size=3), member('__MACOSX/Task05_Prostate/x', size=2)]
    selected, ignored = e2e.validate_members(benign)
    check(len(selected) == 6 and len(ignored) == 4, f'benign members: 6 selected, 4 Apple metadata skipped '
                                                     f'({len(selected)}, {len(ignored)})')
    check([parts for _, parts in selected][1] == ('dataset.json',), 'the archive root is stripped from destinations')
    malicious = [
        ([member('/abs_evil.txt')], 'absolute_member_path'),
        ([member('//double/evil.txt')], 'absolute_member_path'),
        ([member('Task05_Prostate/../dotdot_evil.txt')], 'traversal_member_path'),
        ([member('Task05_Prostate/imagesTr/../../evil.txt')], 'traversal_member_path'),
        ([member('Task05_Prostate/imagesTr/link.nii.gz', 'sym', linkname='../../outside.txt')], 'link_or_special_member'),
        ([member('Task05_Prostate/imagesTr/hard.nii.gz', 'hard', linkname='Task05_Prostate/dataset.json')],
         'link_or_special_member'),
        ([member('Task05_Prostate/fifo', 'fifo')], 'link_or_special_member'),
        ([member('Task05_Prostate/device', 'chr')], 'link_or_special_member'),
        ([member('Task05_Prostate/._link', 'sym', linkname=SYNTHETIC_ABSOLUTE_TARGET)], 'link_or_special_member'),
        ([member('Task05_Prostate\\evil.txt')], 'unsafe_member_path'),
        ([member('Task05_Prostate/C:evil.txt')], 'unsafe_member_path'),
        ([member('Task05_Prostate/a\x00b')], 'unsafe_member_path'),
        ([member('task05_prostate/DATASET.json')], 'duplicate_member_destination'),
        ([member('Other/x.txt')], 'unexpected_archive_root'),
        ([member('Task05_Prostate/CON.json')], 'unsafe_windows_name'),
        ([member('Task05_Prostate/imagesTr/name.')], 'unsafe_windows_name'),
        ([member('Task05_Prostate/a?b')], 'unsafe_windows_name'),
        ([member('Task05_Prostate/tab\tname')], 'unsafe_windows_name'),
    ]
    for extra, reason in malicious:
        expect_raises(lambda extra=extra: e2e.validate_members(benign+extra), e2e.UnsafeArchive,
                      f'tar member {extra[0].name!r} ({extra[0].type!r}) is refused', reason)
    expect_raises(lambda: e2e.validate_members(benign, max_total_bytes=30), e2e.UnsafeArchive,
                  'the total extracted size cap is enforced', 'extracted_size_exceeds_cap')


def part_deviation_rule(base):
    """The deviation-entry rule on a synthetic file (the protocol's DEVIATIONS.md is not used by the self-test)."""
    path = base/'synthetic'/'deviation_rule.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    entries = [('D1', 'E2e prostate-download, attempt 2', ['2026-12-01T00:00:00Z']),
               ('D2', 'E2e prostate-download, first copy', ['2026-12-01T00:00:00Z']),
               ('D2', 'E2e prostate-download, second copy', ['2026-12-01T00:00:00Z']),
               ('D3', 'E2e prostate-download without a time', []),
               ('D4', 'E2e prostate-download with two times', ['2026-12-01T00:00:00Z', '2026-12-01T00:00:01Z']),
               ('D5', 'E2e prostate-download dated in the future', ['2099-01-01T00:00:00Z']),
               ('D6', 'Task05_Prostate download, no experiment named', ['2026-12-01T00:00:00Z']),
               ('D7', 'E2e prostate-extract, another step', ['2026-12-01T00:00:00Z'])]
    text = DEVIATIONS_HEADER+''.join(f'\n### {identifier}: {title}\n'+''.join(f'- UTC time: {utc}\n' for utc in times)
                                     +'- Results affected: none\n' for identifier, title, times in entries)
    path.write_text(text, encoding='utf-8', newline='\n')
    before = '2026-11-30T12:00:00+00:00'
    entry = e2e.deviation_entry(path, 'synthetic', 'D1', 'prostate-download', before, set())
    block = text[text.index('### D1:'):text.index('### D2:')]
    check(entry == {'id': 'D1', 'utc_time': '2026-12-01T00:00:00Z', 'file': 'synthetic',
                    'entry_sha256': hashlib.sha256(block.encode('utf-8')).hexdigest(), 'file_sha256': sha256_file(path)},
          'deviation rule: a valid entry is accepted and its text and the file are bound by SHA-256')
    cases = [('D1', 'prostate-download', '2026-12-01T00:00:00+00:00', set(), 'dated after'),
             ('D1', 'prostate-download', before, {'D1'}, 'already cited'),
             ('D2', 'prostate-download', before, set(), 'exactly one entry'),
             ('D3', 'prostate-download', before, set(), 'exactly one "- UTC time'),
             ('D4', 'prostate-download', before, set(), 'exactly one "- UTC time'),
             ('D5', 'prostate-download', before, set(), 'not in the future'),
             ('D6', 'prostate-download', before, set(), 'name E2e'),
             ('D7', 'prostate-download', before, set(), 'name E2e'),
             ('D9', 'prostate-download', before, set(), 'exactly one entry'),
             ('D01', 'prostate-download', before, set(), 'form D<k>'),
             ('X1', 'prostate-download', before, set(), 'form D<k>')]
    for identifier, command, after, cited, reason in cases:
        expect_raises(lambda identifier=identifier, command=command, after=after, cited=cited:
                      e2e.deviation_entry(path, 'synthetic', identifier, command, after, cited), e2e.Refusal,
                      f'deviation rule: {identifier} refused ({reason})', text=reason)


# ---------------------------------------------------------------- 3. T2 extraction

def four_d(rng, dtype, channels=2, shape=(7, 6, 5)):
    values = np.stack([rng.integers(0, 100, size=shape)+400*channel for channel in range(channels)], axis=-1)
    return values.astype(dtype)


def part_t2(base, select, crops):
    print('\n== 3. T2 extraction', flush=True)
    folder = base/'t2_unit'
    rng = np.random.default_rng(20261202)
    straight = grid((0.6, 0.6, 3.0), (-90.0, -100.0, -30.0))
    oblique = grid((0.6, 0.7, 3.0), (-90.3, -100.7, -30.1), angle=0.3)
    shifted = straight.copy()
    shifted[0, 3] += 0.5
    sources = {
        'int16': save_nifti(four_d(rng, np.int16), straight, folder/'int16_4d.nii.gz'),
        'float32_oblique': save_nifti(four_d(rng, np.float32)+np.float32(0.25), oblique, folder/'float32_4d.nii.gz'),
        'int16_scaled': save_nifti(four_d(rng, np.int16), straight, folder/'scaled_4d.nii.gz', slope=0.5, inter=3.0),
        'uint8_vector': save_nifti(four_d(rng, np.uint8) % 200, straight, folder/'vector_4d.nii.gz', intent='vector'),
        'no_coordinate_form': save_nifti(four_d(rng, np.int16), straight, folder/'noform_4d.nii.gz', qcode=0, scode=0),
        'qform_differs': save_nifti(four_d(rng, np.int16), straight, folder/'differs_4d.nii.gz', qcode=1, scode=2,
                                    qaffine=shifted),
        'float32_nan': save_nifti(np.where(np.arange(420).reshape(7, 6, 5, 2) == 9, np.nan,
                                           four_d(rng, np.float32)).astype(np.float32), straight, folder/'nan_4d.nii.gz'),
        'int16_big_endian': save_nifti(four_d(rng, np.int16), straight, folder/'be_int16_4d.nii.gz', endianness='>'),
        'float32_big_endian_oblique': save_nifti(four_d(rng, np.float32)+np.float32(0.25), oblique,
                                                 folder/'be_float32_4d.nii.gz', endianness='>'),
        'uint16_big_endian': save_nifti(four_d(rng, np.uint16), straight, folder/'be_uint16_4d.nii.gz', endianness='>'),
        'int16_big_endian_scaled': save_nifti(four_d(rng, np.int16), straight, folder/'be_scaled_4d.nii.gz', slope=0.5,
                                              inter=3.0, endianness='>'),
    }
    check(all(str(nib.load(str(sources[name])).get_data_dtype()) == stored for name, stored in
              (('int16_big_endian', '>i2'), ('float32_big_endian_oblique', '>f4'), ('uint16_big_endian', '>u2'),
               ('int16_big_endian_scaled', '>i2'))), 'synthetic big-endian sources are stored big-endian')
    mask_values = np.zeros((7, 6, 5), dtype=np.uint8)
    mask_values[1:5, 1:5, 1:4] = 1
    mask_values[5:7, 1:4, 1:4] = 2
    masks = {'straight': save_nifti(mask_values, straight, folder/'mask_straight.nii.gz'),
             'oblique': save_nifti(mask_values, oblique, folder/'mask_oblique.nii.gz')}
    outputs = {}
    for name, source in sources.items():
        destination = folder/f'{name}_t2.nii.gz'
        details = e2e.write_t2(source, 1, 2, destination)
        result = e2e.verify_t2(source, 1, destination, crops)
        expected = decoded(source)[..., 1]
        observed = decoded(destination)
        stored_source, stored_output = e2e.raw_header(source), e2e.raw_header(destination)
        check(observed.dtype == expected.dtype and np.array_equal(observed, expected, equal_nan=True)
              and observed.shape == (7, 6, 5), f'{name}: T2 channel values and dtype exact ({observed.dtype})')
        check(all(result['checks'].values()) and result['maximum_world_error_mm'] == 0.0,
              f'{name}: all re-read checks pass and the corner error is 0 mm')
        check(all(e2e.stored_equal(stored_source[field], stored_output[field]) for field in e2e.SPATIAL_FIELDS)
              and float(stored_output['scl_slope']) == 1.0 and float(stored_output['scl_inter']) == 0.0
              and int(stored_output['intent_code']) == 0 and int(stored_output['dim'][0]) == 3,
              f'{name}: stored qform/sform fields and codes unchanged; unit scaling; no intent; 3D')
        image = sitk.ReadImage(str(destination))
        check(image.GetDimension() == 3 and image.GetNumberOfComponentsPerPixel() == 1
              and image.GetPixelID() in e2e.SCALAR_PIXEL_IDS, f'{name}: SimpleITK reads a scalar 3D image')
        outputs[name] = (destination, details)
    check(outputs['int16_scaled'][1]['decoded_dtype'] == 'float64' and outputs['int16_scaled'][1]['source_scl_slope'] == 0.5,
          'scaled int16: the decoded (scaled) values are stored as float64 with unit scaling')
    check(all(str(decoded(outputs[name][0]).dtype) == dtype and outputs[name][1]['output_header_byte_order'] == order
              for name, dtype, order in (('int16_big_endian', '>i2', '>'), ('float32_big_endian_oblique', '>f4', '>'),
                                         ('uint16_big_endian', '>u2', '>'), ('int16_big_endian_scaled', 'float64', '<'))),
          'big-endian sources: unscaled values keep their byte order; scaled (decoded) values are written natively')
    check(all(e2e.verify_t2(sources[name], 1, outputs[name][0], crops)['simpleitk_dtype'] == dtype
              for name, dtype in (('int16_big_endian', 'int16'), ('float32_big_endian_oblique', 'float32'),
                                  ('uint16_big_endian', 'uint16'), ('int16_big_endian_scaled', 'float64'))),
          'big-endian sources: SimpleITK reads native values equal to the decoded channel')
    reasons, _ = select.inspect(outputs['int16_big_endian'][0], masks['straight'])
    check(reasons == [], 'big-endian extracted T2 image and its mask are eligible under the frozen rule')
    check(outputs['uint8_vector'][1]['source_intent_code'] == 1007, 'vector intent of the source is recorded and cleared')
    nan_output = outputs['float32_nan'][0]
    check(np.isnan(decoded(nan_output)).sum() == 1 and np.isnan(decoded(nan_output)[0, 0, 4])
          and sitk.GetArrayFromImage(sitk.ReadImage(str(nan_output)))[4, 0, 0] == 0
          and e2e.verify_t2(sources['float32_nan'], 1, nan_output, crops)['nonfinite_voxels'] == 1,
          'a NaN in the T2 channel is kept exactly; SimpleITK reads it as 0; the count is recorded')
    reasons, _ = select.inspect(nan_output, masks['straight'])
    check(reasons == ['image:nonfinite_decoded_values'], 'a NaN in the extracted T2 image makes it ineligible (frozen rule)')
    reasons, _ = select.inspect(outputs['no_coordinate_form'][0], masks['straight'])
    check('image:no_active_transform' in reasons,
          'no active coordinate form in the source: the frozen eligibility still flags the extracted image')
    reasons, _ = select.inspect(outputs['qform_differs'][0], masks['straight'])
    check('image:qform_sform_conflict' in reasons,
          'differing qform and sform in the source: the frozen eligibility still flags the extracted image')
    reasons, _ = select.inspect(outputs['float32_oblique'][0], masks['oblique'])
    check(reasons == [], 'oblique orthogonal grid: the extracted image and its mask are eligible')

    three_d = save_nifti(rng.normal(size=(7, 6, 5)).astype(np.float32), straight, folder/'three_d.nii.gz')
    expect_raises(lambda: e2e.write_t2(three_d, 1, 2, folder/'three_d_t2.nii.gz'), e2e.ChannelUnavailable,
                  'a 3D image has no T2 channel to select')
    three = save_nifti(four_d(rng, np.float32, channels=3), straight, folder/'three_channels.nii.gz')
    expect_raises(lambda: e2e.write_t2(three, 1, 2, folder/'three_channels_t2.nii.gz'), e2e.ChannelUnavailable,
                  'a channel count different from the declared modalities is refused')
    check(not (folder/'three_d_t2.nii.gz').exists() and not (folder/'three_channels_t2.nii.gz').exists(),
          'no output is written for an unavailable channel')
    expect_raises(lambda: e2e.write_t2(sources['int16'], 1, 2, outputs['int16'][0]), FileExistsError,
                  'an existing T2 output is never overwritten')

    original, _ = outputs['int16']
    altered = nib.load(str(original))
    values = np.asanyarray(altered.dataobj).copy()
    values[0, 0, 0] += 1
    changed = folder/'altered_value_t2.nii.gz'
    nib.save(nib.Nifti1Image(values, None, altered.header.copy()), str(changed))
    try:
        e2e.verify_t2(sources['int16'], 1, changed, crops)
        check(False, 'an output with one altered voxel fails verification')
    except e2e.VerificationFailed as error:
        check(not error.details['checks']['decoded_values_equal'] and not error.details['checks']['frozen_verify_crop'],
              'an output with one altered voxel fails verification (values; frozen verify_crop)')
    moved = nib.load(str(original))
    affine = moved.affine.copy()
    affine[0, 3] += 0.001
    header = moved.header.copy()
    header.set_sform(affine, code=1)
    changed = folder/'altered_sform_t2.nii.gz'
    nib.save(nib.Nifti1Image(np.asanyarray(moved.dataobj), None, header), str(changed))
    try:
        e2e.verify_t2(sources['int16'], 1, changed, crops)
        check(False, 'an output with a 0.001 mm sform shift fails verification')
    except e2e.VerificationFailed as error:
        check(not error.details['checks']['stored_spatial_fields_unchanged'] and not error.details['checks']['affine_equal']
              and not error.details['checks']['frozen_verify_crop'],
              'an output with a 0.001 mm sform shift fails verification (stored fields; affine; 0.0001 mm bound)')
    changed = folder/'altered_channel_t2.nii.gz'
    e2e.write_t2(sources['int16'], 0, 2, changed)
    try:
        e2e.verify_t2(sources['int16'], 1, changed, crops)
        check(False, 'the other channel fails verification against the T2 channel')
    except e2e.VerificationFailed:
        check(True, 'the other channel fails verification against the T2 channel')


# ---------------------------------------------------------------- 4. per-label eligibility

def part_labels(base, select):
    print('\n== 4. per-label eligibility', flush=True)
    folder = base/'labels_unit'
    rng = np.random.default_rng(7)
    affine = grid((1.0, 1.0, 1.0), (-10.0, -12.0, -8.0))
    image_values = (rng.normal(size=(12, 12, 10))*50+300).astype(np.float32)
    image = save_nifti(image_values, affine, folder/'image.nii.gz')
    cube8 = (slice(1, 3), slice(1, 3), slice(1, 3))
    big = (slice(5, 9), slice(5, 10), slice(4, 8))

    def mask(name, fill, dtype=np.uint8, mask_affine=affine):
        values = np.zeros((12, 12, 10), dtype=dtype)
        fill(values)
        return save_nifti(values, mask_affine, folder/f'{name}.nii.gz')

    def cube_and_seven(values):
        values[cube8] = 1
        values[5:7, 5:7, 4:6] = 2
        values[5, 5, 4] = 0

    def line_and_flat(values):
        values[1:9, 2, 2] = 1
        values[5:9, 5:9, 6] = 2

    def absent(values):
        values[big] = 1

    def three_line(values):
        values[1:4, 2, 2] = 1
        values[big] = 2

    def both(values):
        values[cube8] = 1
        values[big] = 2

    def nonintegral(values):
        both(values)
        values[0, 0, 0] = 1.5
    shifted = affine.copy()
    shifted[0, 3] += 1.0
    cases = {
        'cube8_seven': (image, mask('m_cube_seven', cube_and_seven), [],
                        {'1': (True, 8, [2, 2, 2], None), '2': (False, 7, [2, 2, 2], FEWER)}),
        'line8_flat': (image, mask('m_line_flat', line_and_flat), [],
                       {'1': (False, 8, [8, 1, 1], FLAT), '2': (False, 16, [4, 4, 1], FLAT)}),
        'absent': (image, mask('m_absent', absent), [], {'1': (True, 80, [4, 5, 4], None), '2': (False, 0, [0, 0, 0], FEWER)}),
        'three_line': (image, mask('m_three', three_line), [],
                       {'1': (False, 3, [3, 1, 1], FEWER), '2': (True, 80, [4, 5, 4], None)}),
        'nonintegral': (image, mask('m_nonintegral', nonintegral, np.float32), ['mask:nonintegral_labels'],
                        {'1': (False, 8, [2, 2, 2], EXCLUDED), '2': (False, 80, [4, 5, 4], EXCLUDED)}),
        'shifted_grid': (image, mask('m_shifted', both, mask_affine=shifted), ['paired_affine_mismatch'],
                         {'1': (False, 8, [2, 2, 2], EXCLUDED), '2': (False, 80, [4, 5, 4], EXCLUDED)}),
        'units_meter': (save_nifti(image_values, affine, folder/'image_meter.nii.gz', units='meter'),
                        mask('m_both_a', both), ['image:units_not_mm'],
                        {'1': (False, 8, [2, 2, 2], EXCLUDED), '2': (False, 80, [4, 5, 4], EXCLUDED)}),
        'nonfinite': (save_nifti(np.where(np.arange(image_values.size).reshape(image_values.shape) == 5, np.nan,
                                          image_values).astype(np.float32), affine, folder/'image_nan.nii.gz'),
                      mask('m_both_b', both), ['image:nonfinite_decoded_values'],
                      {'1': (False, 8, [2, 2, 2], EXCLUDED), '2': (False, 80, [4, 5, 4], EXCLUDED)}),
    }
    for name, (image_path, mask_path, expected_domain, expected_labels) in cases.items():
        domain, details, statistics, failed = e2e.assess(select, image_path, mask_path)
        reasons = e2e.ordered_reasons([], domain)
        labels, label_reasons = e2e.label_entries(e2e.reason_category(reasons), statistics, failed)
        observed = {label: (entry['eligible'], entry['voxels'], entry['bbox_extent'], entry['reason_code'])
                    for label, entry in labels.items()}
        check(domain == expected_domain and observed == expected_labels and not failed
              and e2e.reason_category(reasons) == (EXCLUDED if expected_domain else None)
              and all(set(entry) == LABEL_KEYS for entry in labels.values())
              and not (e2e.LABEL1_DETAILS & set(details)),
              f'{name}: source reasons {domain} (category {e2e.reason_category(reasons)}) and labels {observed}')
    domain, _, statistics, _ = e2e.assess(select, image, folder/'m_three.nii.gz')
    check(statistics['1']['reasons'] == [FEWER, FLAT], '3 voxels in a line: both label reasons are kept, in order')
    labels, label_reasons = e2e.label_entries(EXCLUDED, statistics, False)
    check(all(entry['reason_code'] == EXCLUDED and not entry['eligible'] for entry in labels.values())
          and label_reasons == {'1': [FEWER, FLAT], '2': []},
          'labels of an ineligible source carry its category; their own codes are kept in label_reasons')
    # reason_code is the status category of E2c/E2d (scripts/build_prospective_plans.py).
    categories = [([], None), (['image:units_not_mm'], EXCLUDED),
                  (['image:source_hash_unavailable', 'image:source_read_failed'], FAILED),
                  (['mask:source_hash_unavailable', 'image:units_not_mm', 'mask:source_read_failed'], EXCLUDED),
                  (['mask:source_hash_unavailable'], EXCLUDED),
                  (['image:t2_channel_unavailable'], FAILED),
                  (['image:t2_channel_not_identified', 'image:not_scalar_3d_domain'], FAILED),
                  (['mask:source_hash_unavailable', 'image:t2_channel_unavailable'], FAILED),
                  ([FAILED, 'paired_shape_mismatch'], FAILED)]
    plans = plans_module()
    check(all(e2e.reason_category(reasons) == category for reasons, category in categories)
          and e2e.T2_PREPARATION_REASONS == CONSUMER_T2_CODES
          and (e2e.SOURCE_EXCLUDED, e2e.PREPARATION_FAILED) == CONSUMER_CATEGORIES,
          'reason_code categories: preparation_or_verification_failed iff there is no verified extracted T2 image (a '
          'code of T2_PREPARATION_REASONS: the released image file missing or its SHA-256 unreadable, the T2 channel not '
          'identified or not extractable, a failed extraction or re-read check), otherwise source_excluded (a label '
          'file whose SHA-256 cannot be read included, as in the frozen selector)')
    check(tuple(getattr(plans, 'E2E_PREPARATION_CODES', ())) == CONSUMER_T2_CODES,
          'the preparation codes equal e2_plans.E2E_PREPARATION_CODES (the codes its plan builder maps to '
          'not_constructible)')


# ---------------------------------------------------------------- 5. Hippocampus end to end

HIPPOCAMPUS_KINDS = {1: 'both', 2: 'label2_absent', 3: 'cube8_and_7', 4: 'label2_flat', 5: 'units_meter',
                     6: 'nonintegral', 7: 'line8'}


def hippocampus_mask(kind):
    values = np.zeros((14, 16, 12), dtype=np.uint8)
    big1 = (slice(2, 6), slice(2, 7), slice(2, 6))
    big2 = (slice(7, 11), slice(8, 13), slice(6, 10))
    if kind in ('both', 'label2_absent', 'units_meter', 'nonintegral', 'label2_flat'):
        values[big1] = 1
    if kind in ('both', 'units_meter', 'nonintegral', 'line8'):
        values[big2] = 2
    if kind == 'label2_flat':
        values[7:11, 8:13, 6] = 2
    if kind == 'cube8_and_7':
        values[2:4, 2:4, 2:4] = 1
        values[7:9, 8:10, 6:8] = 2
        values[7, 8, 6] = 0
    if kind == 'line8':
        values[2:10, 3, 3] = 1
    if kind == 'nonintegral':
        values = values.astype(np.float32)
        values[0, 0, 0] = 1.5
    return values


def hippocampus_expected(kind):
    """(eligible, reason_code, labels, source reasons, frozen source-domain codes) of a synthetic Hippocampus source.
    Section 7.6 defines eligibility per label only: every source is source-eligible with reason_code null and no
    source reason; the frozen source-domain codes are recorded as information only."""
    eligible80 = (True, 80, [4, 5, 4], None)
    return {
        'both': (True, None, {'1': eligible80, '2': eligible80}, [], []),
        'label2_absent': (True, None, {'1': eligible80, '2': (False, 0, [0, 0, 0], FEWER)}, [], []),
        'cube8_and_7': (True, None, {'1': (True, 8, [2, 2, 2], None), '2': (False, 7, [2, 2, 2], FEWER)}, [], []),
        'label2_flat': (True, None, {'1': eligible80, '2': (False, 20, [4, 5, 1], FLAT)}, [], []),
        'units_meter': (True, None, {'1': eligible80, '2': eligible80}, [], ['image:units_not_mm']),
        'nonintegral': (True, None, {'1': eligible80, '2': eligible80}, [], ['mask:nonintegral_labels']),
        'line8': (True, None, {'1': (False, 8, [8, 1, 1], FLAT), '2': eligible80}, [], []),
    }[kind]


def build_hippocampus(base, rows):
    upg = base/'synthetic'/'upg'
    task = upg/e2e.HIPPOCAMPUS
    (task/'imagesTr').mkdir(parents=True)
    (task/'labelsTr').mkdir(parents=True)
    shutil.copyfile(ROOT/'protocol'/'sources'/'Task04_Hippocampus_dataset.json', task/'dataset.json')
    rng = np.random.default_rng(4)
    hashes = {}
    for row in rows:
        kind = HIPPOCAMPUS_KINDS.get(row['rank'], 'both')
        name = row['source']+'.nii.gz'
        affine = grid((1.0, 1.0, 1.0), (-20.0+row['rank'], -30.0, -15.0))
        image = (rng.normal(size=(14, 16, 12))*40+500).astype(np.float32)
        save_nifti(image, affine, task/'imagesTr'/name, units='meter' if kind == 'units_meter' else 'mm')
        save_nifti(hippocampus_mask(kind), affine, task/'labelsTr'/name)
        hashes[name] = {'image_sha256': sha256_file(task/'imagesTr'/name),
                        'label_sha256': sha256_file(task/'labelsTr'/name)}
    path = base/'synthetic'/'hippocampus_hashes.json'
    path.write_text(json.dumps(hashes, indent=1), encoding='utf-8')
    return upg, path, hashes


def consumer_constraints(manifest, receipt, arm):
    """The shared-interface rules a plan builder applies to a prepared manifest, restated here (no other
    experiment's file is imported): exact keys, label rule, reason codes, hashes, paths and identifiers."""
    problems = []
    multilabel_rule = lambda entry: (entry['voxels'] is not None and entry['voxels'] >= 8 and entry['bbox_extent'] is not None
                                     and all(value >= 2 for value in entry['bbox_extent']))
    for source in manifest['sources']:
        identity, eligible = source['id'], source['eligible']
        stem = re.fullmatch(r'([a-z]+_[0-9]+)\.nii\.gz', source['source_basename'])
        if not stem or identity != f'{source["collection"]}_{stem.group(1)}':
            problems.append(f'{identity}: identifier convention')
        if (source['reason_code'] is None) is not eligible or (source['reason_code'] is not None and not (
                len(source['reason_code']) <= 80 and CONSUMER_REASON.fullmatch(source['reason_code']))):
            problems.append(f'{identity}: source reason code')
        reasons = source['verification']['eligibility']['source_reasons']
        category = None if not reasons else (FAILED if set(reasons) & set(CONSUMER_T2_CODES) else EXCLUDED)
        if source['reason_code'] not in (None, *CONSUMER_CATEGORIES) or source['reason_code'] != category or \
                (arm == 'E2e_hippocampus' and source['reason_code'] == FAILED):
            problems.append(f'{identity}: reason code is not the status category of its specific codes')
        if arm == 'E2e_hippocampus':
            # Section 7.6: eligibility per label only; the frozen source-domain codes are information only.
            codes = source['verification']['eligibility'].get('frozen_source_domain_codes')
            if not eligible or source['reason_code'] is not None or reasons != [] or not isinstance(codes, list) \
                    or codes != sorted(set(codes)) or not all(isinstance(code, str) and CONSUMER_REASON.fullmatch(code)
                                                              for code in codes):
                problems.append(f'{identity}: a Hippocampus source must be source-eligible with reason_code null, no '
                                'source reason and sorted, unique frozen source-domain codes')
        for name in ('source_image_sha256', 'source_mask_sha256', 'image_sha256', 'mask_sha256'):
            value = source[name]
            if not ((value is None and not eligible) or (isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value))):
                problems.append(f'{identity}: {name}')
        for label, entry in source['labels'].items():
            if (entry['reason_code'] is None) is not entry['eligible'] or \
                    (entry['reason_code'] is not None and not CONSUMER_REASON.fullmatch(entry['reason_code'])):
                problems.append(f'{identity}: label {label} reason code')
            if eligible and entry['eligible'] is not multilabel_rule(entry):
                problems.append(f'{identity}: label {label} contradicts the Section 7.6 rule')
            if not eligible and (entry['eligible'] or entry['reason_code'] != source['reason_code']):
                problems.append(f'{identity}: label {label} of an ineligible source without the source category')
        if eligible:
            for name in ('image', 'mask'):
                path = Path(source[name])
                if not path.is_absolute() or not path.is_file() or sha256_file(path) != source[name+'_sha256'] \
                        or path.resolve().is_relative_to(ROOT):
                    problems.append(f'{identity}: {name} path or hash')
            verification_values = dict(walk(source['verification']))
            for key in ('decoded_array_equal', 'decoded_dtype_equal'):
                if key in verification_values and verification_values[key] is not True:
                    problems.append(f'{identity}: {key}')
            for key in ('maximum_world_error_mm', 'geometry_tolerance_mm'):
                if key in verification_values and not 0 <= verification_values[key] <= 1e-4:
                    problems.append(f'{identity}: {key}')
            if arm == 'E2e_hippocampus' and (source['image_sha256'] != source['source_image_sha256']
                                             or source['mask_sha256'] != source['source_mask_sha256']):
                problems.append(f'{identity}: not the released files')
            if arm == 'E2e_prostate' and source['mask_sha256'] != source['source_mask_sha256']:
                problems.append(f'{identity}: not the released label')
    if CONSUMER_PATH.search(json.dumps(receipt)):
        problems.append('receipt matches the path pattern of the plan builder')
    return problems


def walk(value):
    if isinstance(value, dict):
        for key, item in value.items():
            yield key, item
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


def check_common(manifest, receipt, arm, exposure, files, record_path):
    check(set(manifest) == TOP_KEYS and manifest['schema'] == e2e.SCHEMA and manifest['arm'] == arm,
          f'{arm}: exactly the five shared top-level keys; schema and arm')
    check(manifest['code_sha256'] == {relative: sha256_file(ROOT/relative) for relative in files},
          f'{arm}: code_sha256 lists the code that ran with its current SHA-256')
    check(all(source['verification']['exposure'] == exposure and source['verification']['label'] == e2e.LABEL
              and source['verification']['mode'] == 'selftest' and source['verification']['protocol_section'] == '7.6'
              for source in manifest['sources']),
          f'{arm}: every source carries the Section 0.2 label, "{exposure}" and the mode')
    problems = consumer_constraints(manifest, receipt, arm)
    check(not problems, f'{arm}: shared-interface rules of the plan builder hold ({problems[:3]})')
    record = json.loads(record_path.read_text(encoding='utf-8')) if record_path.is_file() else {}
    receipt_path = record_path.with_name(record.get('receipt', 'missing'))
    check(record.get('label') == e2e.LABEL and record.get('exposure') == exposure and record.get('mode') == 'selftest'
          and record.get('arm') == arm and receipt_path.is_file() and record['receipt_sha256'] == sha256_file(receipt_path)
          and record['private_manifest_sha256'] == sha256_file(record_path.parents[2]/'private'/arm/'prepared_manifest.json')
          and record['code_sha256'] == manifest['code_sha256'] and record['preflight']['record'],
          f'{arm}: the preparation record carries the labels and binds the receipt and the manifest by SHA-256')
    check(all(set(source) == SOURCE_KEYS for source in manifest['sources'])
          and all(set(entry) == LABEL_KEYS for source in manifest['sources'] for entry in source['labels'].values())
          and all(set(source['labels']) == {'1', '2'} for source in manifest['sources']),
          f'{arm}: every source has exactly the shared fields; labels 1 and 2 with the shared fields')
    check(all(e2e.IDENTIFIER.fullmatch(source['id']) for source in manifest['sources'])
          and len({source['id'] for source in manifest['sources']}) == len(manifest['sources']),
          f'{arm}: public identifiers are unique and match the harness pattern')
    check(receipt == e2e.json_safe(e2e.receipt_of(manifest)), f'{arm}: the receipt is the manifest without image and mask')
    check(all(source['labels'][label]['eligible'] <= source['eligible'] for source in manifest['sources']
              for label in ('1', '2')), f'{arm}: no label unit is eligible when its source is not')
    check(all(source['verification']['attempt_labels'] == [int(label) for label in ('1', '2')
                                                           if source['labels'][label]['eligible']]
              for source in manifest['sources']), f'{arm}: attempt_labels lists the eligible label units')
    first = {'kind': 'first', 'number': 1, 'follows': None, 'deviation': None}
    check(record.get('run_attempt') == first and record.get('earlier_runs') == []
          and all(source['verification']['run_attempt'] == first for source in manifest['sources']),
          f'{arm}: a first run is labelled as such in the record and in every source; no earlier run')
    return record


def part_hippocampus(base, run, rows, roots_path):
    print('\n== 5. Hippocampus end to end', flush=True)
    upg, hashes_path, hashes = build_hippocampus(base, rows)
    root = base/'run_hippocampus'
    process = run('hippocampus', '--selftest-root', root, '--selftest-upg', upg, '--selftest-hashes', hashes_path)
    check(process.returncode == 0, f'hippocampus self-test run exits 0 ({process.returncode})')
    check(process.stdout.count(e2e.LABEL) >= 2 and 'development-exposed' in process.stdout,
          'the console output carries the Section 0.2 label and the exposure label')
    manifest_path = root/'private'/'E2e_hippocampus'/'prepared_manifest.json'
    receipt_path = root/'public'/'E2e'/'hippocampus_prepared_receipt.json'
    if not check(manifest_path.is_file() and receipt_path.is_file(), 'manifest and receipt written at the shared paths'):
        return
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    record = check_common(manifest, receipt, 'E2e_hippocampus', 'development-exposed',
                          ('scripts/revision_2026_12/e2e_prepare.py', 'scripts/revision_2026_12/preflight.py',
                           'scripts/select_msd_validation.py'),
                          root/'public'/'E2e'/'hippocampus_preparation_record.json')
    sources = manifest['sources']
    check([source['id'] for source in sources] == [f'Task04_Hippocampus_{row["source"]}' for row in rows]
          and [source['selection_rank'] for source in sources] == list(range(1, 25)),
          '24 sources in C.5 rank order with their ranks')
    task = upg/e2e.HIPPOCAMPUS
    check(all(source['image'] == str((task/'imagesTr'/source['source_basename']).resolve())
              and source['mask'] == str((task/'labelsTr'/source['source_basename']).resolve())
              and source['image_sha256'] == source['source_image_sha256'] == hashes[source['source_basename']]['image_sha256']
              and source['mask_sha256'] == source['source_mask_sha256'] == hashes[source['source_basename']]['label_sha256']
              for source in sources), 'image and mask are the released files themselves (no crop), with their hashes')
    check(all(source['context_mm'] is None and source['modality'] == 'mr' and source['collection'] == e2e.HIPPOCAMPUS
              for source in sources), 'context_mm null, modality mr, collection Task04_Hippocampus')
    for source in sources:
        kind = HIPPOCAMPUS_KINDS.get(source['selection_rank'], 'both')
        eligible, code, labels, specific, frozen = hippocampus_expected(kind)
        observed = {label: (entry['eligible'], entry['voxels'], entry['bbox_extent'], entry['reason_code'])
                    for label, entry in source['labels'].items()}
        eligibility = source['verification']['eligibility']
        if kind != 'both' or source['selection_rank'] in (1, 8, 24):
            check(source['eligible'] == eligible and source['reason_code'] == code and observed == labels
                  and eligibility['source_reasons'] == specific
                  and eligibility.get('frozen_source_domain_codes') == frozen,
                  f'rank {source["selection_rank"]} ({kind}): source {source["eligible"]}/{source["reason_code"]} '
                  f'{eligibility["source_reasons"]}, frozen codes (information only) '
                  f'{eligibility.get("frozen_source_domain_codes")}, labels {observed}')
    excluded = [source for source in sources if not source['eligible']]
    check(not excluded and all(source['eligible'] is True and source['reason_code'] is None
                               and source['verification']['eligibility']['source_reasons'] == [] for source in sources),
          'Section 7.6 (eligibility per label only): no Hippocampus source is excluded; every source is source-eligible '
          'with reason_code null and no source reason')
    informational = {source['source_basename']: source['verification']['eligibility']['frozen_source_domain_codes']
                     for source in sources if source['verification']['eligibility']['frozen_source_domain_codes']}
    check(sorted(informational.values()) == [['image:units_not_mm'], ['mask:nonintegral_labels']]
          and record.get('provenance', {}).get('sources_with_frozen_source_domain_codes') == 2,
          'the frozen source-domain codes of the non-mm and the non-integral source are recorded as information only')
    plans = plans_module()
    recorded = getattr(plans, 'HIPPOCAMPUS_RECORDED_CODES', None)
    check(recorded is not None and all(set(codes) <= set(recorded) for codes in informational.values()),
          'the recorded frozen codes are among e2_plans.HIPPOCAMPUS_RECORDED_CODES')
    others = [source for source in sources if HIPPOCAMPUS_KINDS.get(source['selection_rank'], 'both') == 'both']
    check(len(others) == 18 and all(source['eligible'] and source['labels']['1']['eligible']
                                    and source['labels']['2']['eligible'] for source in others),
          'the other 18 synthetic sources are eligible for both labels')
    check(record.get('summary') == {'sources': 24, 'source_eligible': 24, 'units_planned_per_label': {'1': 24, '2': 24},
                                    'units_eligible_per_label': {'1': 23, '2': 21}},
          f'summary counts {record.get("summary")}')
    preflights = sorted((root/'public'/'E2e').glob('hippocampus_preflight_*.json'))
    preflight = json.loads(preflights[-1].read_text(encoding='utf-8')) if preflights else {}
    processes = preflight.get('other_revision_processes') or {}
    check(record.get('partial_outputs_renamed_at_start') == [] and preflight.get('partial_outputs_found') == []
          and preflight.get('partial_outputs_kept') == [] and isinstance(processes.get('listing_available'), bool)
          and processes.get('count') == (len(processes['processes']) if processes.get('listing_available') else None)
          and preflight.get('clarification_section', {}).get('heading') == CONTRACT_HEADING
          and isinstance(preflight.get('preparation_readings', {}).get('passed'), bool),
          'the preflight record holds the host processes (path-free), the readings entry and the clarification section '
          '(recorded only in a self-test) and the partial outputs found and kept (none); the record lists no renames')
    provenance = record.get('provenance', {'selection': {}})
    check(provenance['selection']['recomputed_equal_to_appendix_c5'] and provenance['pool'] == 245
          and provenance['training_pairs'] == 260 and provenance['label_names'] == {'1': 'Anterior', '2': 'Posterior'}
          and provenance['file_hashes_expected_from'].startswith('self-test'),
          'provenance: recomputed selection, pool, label names, expected-hash source')
    check(any(path.name.startswith('hippocampus_preflight_') for path in (root/'public'/'E2e').iterdir()),
          'a public preflight record is written')

    before = sha256_file(manifest_path)
    process = run('hippocampus', '--selftest-root', root, '--selftest-upg', upg, '--selftest-hashes', hashes_path)
    check(refused(process, 'never overwritten') and sha256_file(manifest_path) == before,
          'a second run into existing outputs is refused (labelled refusal) and changes nothing')

    wrong = json.loads(hashes_path.read_text(encoding='utf-8'))
    third = rows[2]['source']+'.nii.gz'
    wrong[third]['image_sha256'] = '0'*64
    wrong_path = base/'synthetic'/'hippocampus_hashes_wrong.json'
    wrong_path.write_text(json.dumps(wrong), encoding='utf-8')
    root_bad = base/'run_hippocampus_wrong_hash'
    process = run('hippocampus', '--selftest-root', root_bad, '--selftest-upg', upg, '--selftest-hashes', wrong_path)
    failures = list((root_bad/'public'/'E2e').glob('hippocampus_failure_*.json'))
    record = json.loads(failures[0].read_text(encoding='utf-8')) if failures else {}
    check(process.returncode == 2 and not (root_bad/'private'/'E2e_hippocampus'/'prepared_manifest.json').exists()
          and record.get('reason_code') == 'source_hash_mismatch'
          and record['details']['mismatches'][0]['id'] == f'Task04_Hippocampus_{rows[2]["source"]}'
          and record.get('exposure') == 'development-exposed',
          'a file hash differing from the expected value stops the step before any voxel is read; no manifest')
    hippocampus_rerun(base, run, root_bad, upg, hashes_path, failures)

    upg_altered = base/'synthetic'/'upg_altered'
    shutil.copytree(upg, upg_altered)
    dataset = upg_altered/e2e.HIPPOCAMPUS/'dataset.json'
    dataset.write_bytes(dataset.read_bytes()+b'\n')
    root_bad = base/'run_hippocampus_altered_dataset'
    process = run('hippocampus', '--selftest-root', root_bad, '--selftest-upg', upg_altered, '--selftest-hashes',
                  hashes_path)
    failures = list((root_bad/'public'/'E2e').glob('hippocampus_failure_*.json'))
    check(process.returncode == 2 and failures
          and json.loads(failures[0].read_text(encoding='utf-8'))['reason_code'] == 'dataset_json_hash_mismatch',
          'an altered dataset.json (one byte added) is refused')

    # Refusals that come before anything is read or written are tested in-process at the point where they are
    # raised, so that no study-mode run can start from the self-test.
    parser = e2e.build_parser()
    outside = ROOT.parent/'not_selftest_e2e_run'
    args = parser.parse_args(['hippocampus', '--roots', str(roots_path), '--selftest-root', str(outside),
                              '--selftest-upg', str(upg), '--selftest-hashes', str(hashes_path)])
    expect_raises(lambda: e2e.Context(args, e2e.HIPPOCAMPUS_ARM, 'hippocampus', e2e.HIPPOCAMPUS_EXPOSURE), e2e.Refusal,
                  'a self-test root outside REVPRIV/selftest/ is refused', text='inside REVPRIV/selftest')
    check(not outside.exists(), 'nothing was created outside REVPRIV/selftest/')
    args = parser.parse_args(['hippocampus', '--roots', str(roots_path), '--selftest-upg', str(upg),
                              '--selftest-hashes', str(hashes_path)])
    expect_raises(lambda: e2e.Context(args, e2e.HIPPOCAMPUS_ARM, 'hippocampus', e2e.HIPPOCAMPUS_EXPOSURE), e2e.Refusal,
                  'self-test options without a self-test root are refused before anything is read or written',
                  text='Self-test options require --selftest-root')
    moved = json.loads(Path(roots_path).read_text(encoding='utf-8'))
    moved['roots']['REVPRIV'] = str(base/'synthetic'/'revpriv')
    moved_path = base/'synthetic'/'roots_not_frozen.json'
    moved_path.write_text(json.dumps(moved, indent=2), encoding='utf-8')
    args = parser.parse_args(['hippocampus', '--roots', str(moved_path), '--selftest-root', str(base/'run_moved_roots'),
                              '--selftest-upg', str(upg), '--selftest-hashes', str(hashes_path)])
    expect_raises(lambda: e2e.Context(args, e2e.HIPPOCAMPUS_ARM, 'hippocampus', e2e.HIPPOCAMPUS_EXPOSURE), e2e.Refusal,
                  'a roots manifest other than the frozen one is refused, in a self-test too', text='revision freeze')
    released = json.loads(hashes_path.read_text(encoding='utf-8'))
    released[rows[0]['source']+'.nii.gz']['label_sha256'] = rows[0]['label_sha256']
    released_path = base/'synthetic'/'hippocampus_hashes_released.json'
    released_path.write_text(json.dumps(released), encoding='utf-8')
    expect_raises(lambda: e2e.selftest_hashes(released_path, rows), e2e.Refusal,
                  'self-test hashes equal to a released C.5 hash are refused', text='synthetic files only')
    hippocampus_links(base, run, rows, roots_path, upg, hashes_path)


def hippocampus_rerun(base, run, root, upg, hashes_path, failures):
    """After a stop for a source finding, a new run is refused unless it is a recorded deviation."""
    preflights = sorted((root/'public'/'E2e').glob('hippocampus_preflight_*.json'))
    process = run('hippocampus', '--selftest-root', root, '--selftest-upg', upg, '--selftest-hashes', hashes_path)
    check(refused(process, '--technical-retry-of') and len(preflights) == 1,
          'after a started run, a new run without --technical-retry-of or --deviation is refused')
    process = run('hippocampus', '--selftest-root', root, '--selftest-upg', upg, '--selftest-hashes', hashes_path,
                  '--technical-retry-of', preflights[0].name)
    check(refused(process, 'source_hash_mismatch'), 'a stop for a source finding cannot be retried as a technical retry')
    process = run('hippocampus', '--selftest-root', root, '--selftest-upg', upg, '--selftest-hashes', hashes_path,
                  '--deviation', 'D21')
    check(refused(process, '--selftest-deviations'), 'a self-test deviation needs the synthetic deviations file')
    stop = json.loads(failures[0].read_text(encoding='utf-8'))
    deviations = add_deviation(root/'deviations'/'DEVIATIONS_selftest.md', 'D21',
                               'E2e hippocampus rerun after source_hash_mismatch', entry_time(stop['utc']))
    process = run('hippocampus', '--selftest-root', root, '--selftest-upg', upg, '--selftest-hashes', hashes_path,
                  '--deviation', 'D21', '--selftest-deviations', deviations)
    record_path = root/'public'/'E2e'/'hippocampus_preparation_record.json'
    record = json.loads(record_path.read_text(encoding='utf-8')) if record_path.is_file() else {}
    attempt = record.get('run_attempt') or {}
    earlier = record.get('earlier_runs') or [{}]
    check(process.returncode == 0 and attempt.get('kind') == 'deviation_rerun' and attempt.get('number') == 2
          and attempt['follows']['failure_record'] == failures[0].name
          and attempt['follows']['failure_record_sha256'] == sha256_file(failures[0])
          and attempt['follows']['preflight_record'] == preflights[0].name
          and attempt['deviation']['id'] == 'D21' and attempt['deviation']['file_sha256'] == sha256_file(deviations)
          and earlier[0].get('state') == 'stopped' and earlier[0].get('reason_code') == 'source_hash_mismatch'
          and failures[0].is_file(),
          'with a recorded deviation the new run prepares; it is labelled deviation_rerun, cites the stopped run '
          'and its failure record (kept) and binds the entry by SHA-256')
    manifest = json.loads((root/'private'/'E2e_hippocampus'/'prepared_manifest.json').read_text(encoding='utf-8'))
    check(all(source['verification']['run_attempt'] == attempt for source in manifest['sources']),
          'every source of the new run carries its run_attempt label')


def make_link(link, target):
    """A directory junction (Windows) or symbolic link pointing outside REVPRIV/selftest/."""
    if sys.platform == 'win32':
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def hippocampus_links(base, run, rows, roots_path, upg, hashes_path):
    """A link inside the self-test folder that leads outside it is refused before any file behind it is hashed.
    The link target is the public protocol/sources folder of this repository; it is never read."""
    target = ROOT/'protocol'/'sources'
    links = []
    try:
        upg_link = base/'synthetic'/'upg_link'
        upg_link.mkdir(parents=True)
        links.append(upg_link/e2e.HIPPOCAMPUS)
        make_link(links[-1], target)
        args = e2e.build_parser().parse_args(['hippocampus', '--roots', str(roots_path), '--selftest-root',
                                              str(base/'run_hippocampus_link'), '--selftest-upg', str(upg_link),
                                              '--selftest-hashes', str(hashes_path)])
        ctx = e2e.Context(args, e2e.HIPPOCAMPUS_ARM, 'hippocampus', e2e.HIPPOCAMPUS_EXPOSURE)
        expect_raises(lambda: e2e.hippocampus_inputs(ctx, args, rows), e2e.Refusal,
                      'a Task04_Hippocampus folder linked outside REVPRIV/selftest/ is refused',
                      text='inside REVPRIV/selftest')
        check(not (base/'run_hippocampus_link').exists(), 'nothing was written for the linked folder')
        upg_files = base/'synthetic'/'upg_file_link'
        task = upg_files/e2e.HIPPOCAMPUS
        task.mkdir(parents=True)
        shutil.copyfile(upg/e2e.HIPPOCAMPUS/'dataset.json', task/'dataset.json')
        shutil.copytree(upg/e2e.HIPPOCAMPUS/'labelsTr', task/'labelsTr')
        links.append(task/'imagesTr')
        make_link(links[-1], target)
        root = base/'run_hippocampus_file_link'
        process = run('hippocampus', '--selftest-root', root, '--selftest-upg', upg_files, '--selftest-hashes',
                      hashes_path)
        failures = list((root/'public'/'E2e').glob('hippocampus_failure_*.json'))
        check(process.returncode == 2 and len(failures) == 1
              and json.loads(failures[0].read_text(encoding='utf-8'))['reason_code'] == 'unsafe_dataset_path'
              and not (root/'private'/'E2e_hippocampus'/'prepared_manifest.json').exists(),
              'image files reached through a link inside the task folder are refused before they are hashed')
    except OSError as error:
        check(False, f'the link test could not be set up ({type(error).__name__})')
    finally:
        for link in links:
            if not os.path.lexists(link):
                continue
            if sys.platform == 'win32':
                os.rmdir(link)
            else:
                os.unlink(link)
    check(all(not os.path.lexists(link) for link in links) and target.is_dir(),
          'the links are removed again; their target is unchanged')


# ---------------------------------------------------------------- 5b. partial outputs (E2-PR07)

def part_partial_outputs(base, roots_path):
    """Context.plan_run, start and guarded of e2e_prepare.py on the Hippocampus step with synthetic outputs, in
    process: the preflight and the process listing are replaced (as in gate_start) and every output lies under
    REVPRIV/selftest/. A hard kill (no rename, no record) is simulated by leaving outputs behind after a started run."""
    print('\n== 5b. partial outputs (E2-PR07; in process)', flush=True)
    parser = e2e.build_parser()
    complete = {'code_files_sha256': {path: '0'*64 for path in e2e.E2_REQUIRED_FILES},
                'untracked_files_not_part_of_this_run': []}
    synthetic = base/'synthetic'/'partial'
    launcher = synthetic_launcher(synthetic, [path.removeprefix('scripts/revision_2026_12/')
                                              for path in CONTRACT_REQUIRED_FILES], 'launcher_all.py')
    readings_path, readings = synthetic_readings(synthetic)
    digest = contract_digest(readings)

    def context(name, *extra):
        args = parser.parse_args(['hippocampus', '--roots', str(roots_path), '--selftest-root', str(base/name), *extra])
        ctx = e2e.Context(args, e2e.HIPPOCAMPUS_ARM, 'hippocampus', e2e.HIPPOCAMPUS_EXPOSURE)
        outputs = {'manifest': ctx.private_base/'prepared_manifest.json',
                   'receipt': ctx.public_base/'hippocampus_prepared_receipt.json',
                   'record': ctx.public_base/'hippocampus_preparation_record.json'}
        return ctx, args, outputs

    def plan(ctx, args, outputs):
        ctx.plan_run(args, 'hippocampus', 'hippocampus', frozen=('select',), outputs=outputs, complete='record')

    def begin(name, *extra):
        ctx, args, outputs = context(name, *extra)
        plan(ctx, args, outputs)
        with study_patches(complete, launcher, readings_path, amended_deviations(digest), section_with(digest),
                           lambda: []):
            ctx.start('hippocampus')
        return ctx, outputs

    def write(ctx, outputs, *keys):
        for key in keys:
            value = {'synthetic_output': key, 'label': e2e.LABEL, 'exposure': e2e.HIPPOCAMPUS_EXPOSURE}
            if key == 'manifest':
                e2e.write_json(outputs[key], value, public=False)
            else:
                ctx.write_public(outputs[key], value)
        return 0

    def temporary(path):
        return path.with_name(path.name+'.tmp')

    def none_left(outputs):
        return not any(os.path.lexists(path) or os.path.lexists(temporary(path)) for path in outputs.values())

    def failure_record(ctx):
        path = ctx.public_base/f'hippocampus_failure_{ctx.stamp}.json'
        return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}

    def preflight_of(ctx):
        path = ctx.public_base/f'hippocampus_preflight_{ctx.stamp}.json'
        return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}

    def summary(entries):
        return [(entry.get('output'), entry.get('location'), entry.get('renamed_to'), entry.get('error_type'))
                for entry in entries]

    # A stop for a source finding: the canonical outputs written are renamed and listed.
    ctx, outputs = begin('unit_partial_stop')

    def stop_body():
        write(ctx, outputs, 'manifest', 'receipt')
        raise e2e.SourceIntegrityError('source_changed_during_preparation', {'id': 'synthetic'})
    code = ctx.guarded('hippocampus', stop_body)
    record = failure_record(ctx)
    renamed = record.get('outputs_renamed_at_stop') or []
    check(code == 2 and record.get('reason_code') == 'source_changed_during_preparation'
          and summary(renamed) == [('prepared_manifest.json', 'private', 'prepared_manifest_attempt1.json', None),
                                   ('hippocampus_prepared_receipt.json', 'public',
                                    'hippocampus_prepared_receipt_attempt1.json', None)]
          and none_left(outputs) and record.get('partial_outputs_renamed_at_start') == []
          and all(sha256_file(outputs[key].with_name(entry['renamed_to'])) == entry['sha256']
                  for key, entry in zip(('manifest', 'receipt'), renamed)),
          'a stop for a source finding renames the canonical outputs it wrote to <stem>_attempt1<suffix> (unchanged, '
          'with their SHA-256) and lists them in its failure record')

    # An unexpected exception while an output is written; a technical retry then writes fresh canonical names.
    ctx, outputs = begin('unit_partial_exception')

    def exception_body():
        write(ctx, outputs, 'manifest', 'receipt')
        temporary(outputs['record']).write_text('{"partial": ', encoding='utf-8')
        raise OSError('synthetic write failure')
    code = ctx.guarded('hippocampus', exception_body)
    record = failure_record(ctx)
    names = [entry['renamed_to'] for entry in record.get('outputs_renamed_at_stop') or []]
    check(code == 2 and record.get('reason_code') == 'unexpected_exception'
          and names == ['prepared_manifest_attempt1.json', 'hippocampus_prepared_receipt_attempt1.json',
                        'hippocampus_preparation_record_attempt1.json.tmp'] and none_left(outputs),
          'an unexpected exception while an output is written renames the outputs written and the temporary file of '
          'the output being written (.tmp kept)')
    retry, retry_outputs = begin('unit_partial_exception', '--technical-retry-of',
                                 f'hippocampus_preflight_{ctx.stamp}.json')
    code = retry.guarded('hippocampus', lambda: write(retry, retry_outputs, 'manifest', 'receipt', 'record'))
    preflight = preflight_of(retry)
    kept = preflight.get('partial_outputs_kept') or []
    check(code == 0 and retry.run_attempt['kind'] == 'technical_retry' and retry.run_attempt['number'] == 2
          and retry.renamed == [] and preflight.get('partial_outputs_found') == []
          and all(path.is_file() for path in retry_outputs.values())
          and sorted(entry['file'] for entry in kept) == sorted(names) and all(entry['attempt'] == 1 for entry in kept)
          and all(entry['sha256'] == sha256_file(retry_outputs['manifest'].parent/entry['file'] if entry['location'] ==
                                                 'private' else retry_outputs['record'].parent/entry['file'])
                  for entry in kept),
          'the technical retry writes fresh canonical names; its preflight record lists the kept files with their '
          'attempt number and SHA-256')

    # An interruption: the outputs written are renamed, no failure record; the run ended without a record.
    ctx, outputs = begin('unit_partial_interrupt')

    def interrupted_body():
        write(ctx, outputs, 'manifest')
        raise KeyboardInterrupt
    expect_raises(lambda: ctx.guarded('hippocampus', interrupted_body), KeyboardInterrupt,
                  'an interruption (KeyboardInterrupt) ends the run without a failure record')
    check(none_left(outputs) and outputs['manifest'].with_name('prepared_manifest_attempt1.json').is_file()
          and not failure_record(ctx), 'an interruption renames the outputs written; no failure record')
    nxt, nxt_args, nxt_outputs = context('unit_partial_interrupt')
    expect_raises(lambda: plan(nxt, nxt_args, nxt_outputs), e2e.Refusal,
                  'after an interruption a new run without a label is refused', text='started_without_record')

    # A run that ended without any record and left outputs behind (a hard kill: nothing renamed).
    ctx, outputs = begin('unit_partial_killed')
    write(ctx, outputs, 'manifest')
    temporary(outputs['receipt']).write_text('{"partial": ', encoding='utf-8')
    killed = f'hippocampus_preflight_{ctx.stamp}.json'
    nxt, nxt_args, nxt_outputs = context('unit_partial_killed')
    expect_raises(lambda: plan(nxt, nxt_args, nxt_outputs), e2e.Refusal,
                  'outputs left behind by a run that ended without any record: a new run without a label is refused and '
                  'told that the next run renames them',
                  text='Partial outputs of that run are present (prepared_manifest.json, '
                       'hippocampus_prepared_receipt.json.tmp)')
    retry, retry_args, retry_outputs = context('unit_partial_killed', '--technical-retry-of', killed)
    plan(retry, retry_args, retry_outputs)
    check(len(retry.leftovers) == 2 and retry.leftover_number == 1 and os.path.lexists(outputs['manifest']),
          'the technical retry finds the two outputs left behind; nothing is renamed before its preflight')
    with study_patches(complete, launcher, readings_path, amended_deviations(digest), section_with(digest),
                       lambda: []):
        retry.start('hippocampus')
    found = preflight_of(retry).get('partial_outputs_found') or []
    check([(entry['output'], entry['location']) for entry in found]
          == [('prepared_manifest.json', 'private'), ('hippocampus_prepared_receipt.json.tmp', 'public')]
          and summary(retry.renamed) == [('prepared_manifest.json', 'private', 'prepared_manifest_attempt1.json', None),
                                         ('hippocampus_prepared_receipt.json.tmp', 'public',
                                          'hippocampus_prepared_receipt_attempt1.json.tmp', None)]
          and [entry['sha256'] for entry in retry.renamed] == [entry['sha256'] for entry in found]
          and all(entry['sha256'] for entry in found) and none_left(retry_outputs),
          'its preflight record lists them with their SHA-256 (partial_outputs_found); once the preflight has passed '
          'they are renamed to attempt-1 names')
    code = retry.guarded('hippocampus', lambda: write(retry, retry_outputs, 'manifest', 'receipt', 'record'))
    check(code == 0 and all(path.is_file() for path in retry_outputs.values()),
          'the technical retry then writes fresh canonical names')
    again, again_args, again_outputs = context('unit_partial_killed', '--technical-retry-of',
                                               f'hippocampus_preflight_{retry.stamp}.json')
    expect_raises(lambda: plan(again, again_args, again_outputs), e2e.Refusal,
                  'once the last output (the completion signal) exists every new run is refused, a technical retry '
                  'included', text='never overwritten')

    # A stop after the completion signal renames nothing; a name already taken gets _2.
    ctx, outputs = begin('unit_partial_after_completion')

    def late_body():
        write(ctx, outputs, 'manifest', 'receipt', 'record')
        raise RuntimeError('synthetic failure after the last output')
    code = ctx.guarded('hippocampus', late_body)
    check(code == 2 and failure_record(ctx).get('outputs_renamed_at_stop') == []
          and all(path.is_file() for path in outputs.values()),
          'a stop after the last output (the completion signal) renames nothing: the outputs are final')
    ctx, outputs = begin('unit_partial_collision')
    occupied = outputs['manifest'].with_name('prepared_manifest_attempt1.json')
    occupied.write_text('occupied', encoding='utf-8')

    def collision_body():
        write(ctx, outputs, 'manifest')
        raise e2e.StepFailure('synthetic_stop')
    ctx.guarded('hippocampus', collision_body)
    check([entry['renamed_to'] for entry in failure_record(ctx).get('outputs_renamed_at_stop') or []]
          == ['prepared_manifest_attempt1_2.json'] and occupied.read_text(encoding='utf-8') == 'occupied',
          'a stop whose attempt name is already taken renames to <stem>_attempt1_2<suffix>; the file there is unchanged')

    # A first run never meets outputs of the step.
    first, first_args, first_outputs = context('unit_partial_first_run')
    first_outputs['receipt'].parent.mkdir(parents=True)
    first_outputs['receipt'].write_text('{}\n', encoding='utf-8')
    expect_raises(lambda: plan(first, first_args, first_outputs), e2e.Refusal,
                  'an output present although no run of the step was started is refused for a first run',
                  text='although no run of the step was started')


# ---------------------------------------------------------------- 6. Prostate end to end

class LocalServer:
    """http.server on 127.0.0.1 with fixed routes; it records every request it receives."""

    def __init__(self, routes):
        self.routes, self.requests, self.lock = routes, [], threading.Lock()
        server = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.0'

            def record(self):
                with server.lock:
                    server.requests.append({'path': self.path, 'method': self.command,
                                            'headers': [(key, value) for key, value in self.headers.items()]})

            def do_GET(self):
                self.record()
                kind, value = server.routes.get(self.path, ('status', 404))
                if kind == 'ok':
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/x-tar')
                    self.send_header('Content-Length', str(len(value)))
                    self.send_header('Last-Modified', 'Tue, 01 Dec 2026 00:00:00 GMT')
                    self.send_header('ETag', '"selftest-'+hashlib.md5(value).hexdigest()+'"')
                    self.end_headers()
                    self.wfile.write(value)
                elif kind == 'short':
                    self.send_response(200)
                    self.send_header('Content-Length', str(len(value)+1000))
                    self.end_headers()
                    self.wfile.write(value)
                elif kind == 'redirect':
                    self.send_response(302)
                    self.send_header('Location', value)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                else:
                    self.send_response(int(value))
                    self.send_header('Content-Length', '0')
                    self.end_headers()

            def do_HEAD(self):
                self.record()
                self.send_response(405)
                self.end_headers()

            def log_message(self, format, *arguments):
                pass

        self.httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def url(self, path):
        return f'http://127.0.0.1:{self.port}{path}'

    def requests_for(self, path):
        with self.lock:
            return [request for request in self.requests if request['path'] == path]

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


PROSTATE_CASES = ['p00_int16', 'p01_float32_oblique_label_edges', 'p02_scaled_label2_absent', 'p03_three_d_image',
                  'p04_three_channels', 'p05_vector_intent', 'p06_nonfinite_t2', 'p07_shifted_label_grid',
                  'p08_missing_files', 'p09_big_endian', 'p10_big_endian_scaled', 'p11_label_missing_image_meter',
                  'p12_three_d_image_mask_meter']


def build_prostate_tree(base):
    tree = base/'synthetic'/'prostate_tree'
    task = tree/e2e.PROSTATE
    rng = np.random.default_rng(55)
    straight = grid((0.6, 0.6, 3.0), (-80.0, -90.0, -20.0))
    oblique = grid((0.6, 0.6, 3.0), (-80.5, -90.5, -20.5), angle=-0.2)
    shape = (10, 11, 6)

    def labels(kind):
        values = np.zeros(shape, dtype=np.uint8)
        if kind == 'cube8_big':
            values[1:3, 1:3, 1:3] = 1
            values[4:8, 4:9, 2:5] = 2
        elif kind == 'seven_flat':
            values[1:3, 1:3, 1:3] = 1
            values[1, 1, 1] = 0
            values[4:8, 4:9, 3] = 2
        elif kind == 'label2_absent':
            values[2:6, 2:6, 1:4] = 1
        else:
            values[2:6, 2:6, 1:4] = 1
            values[6:9, 6:10, 2:5] = 2
        return values

    def channels(dtype, count=2):
        return np.stack([rng.integers(0, 90, size=shape)+300*channel for channel in range(count)], axis=-1).astype(dtype)
    training = []
    for index, case in enumerate(PROSTATE_CASES):
        name = f'prostate_{index:02d}.nii.gz'
        training.append({'image': f'./imagesTr/{name}', 'label': f'./labelsTr/{name}'})
        image, label = task/'imagesTr'/name, task/'labelsTr'/name
        if case == 'p00_int16':
            save_nifti(channels(np.int16), straight, image)
            save_nifti(labels('cube8_big'), straight, label)
        elif case == 'p01_float32_oblique_label_edges':
            save_nifti(channels(np.float32)+np.float32(0.5), oblique, image)
            save_nifti(labels('seven_flat'), oblique, label)
        elif case == 'p02_scaled_label2_absent':
            save_nifti(channels(np.int16), straight, image, slope=0.5, inter=3.0)
            save_nifti(labels('label2_absent'), straight, label)
        elif case == 'p03_three_d_image':
            save_nifti(rng.normal(size=shape).astype(np.float32), straight, image)
            save_nifti(labels('both'), straight, label)
        elif case == 'p04_three_channels':
            save_nifti(channels(np.float32, 3), straight, image)
            save_nifti(labels('both'), straight, label)
        elif case == 'p05_vector_intent':
            save_nifti(channels(np.uint8) % 250, straight, image, intent='vector')
            save_nifti(labels('both'), straight, label)
        elif case == 'p06_nonfinite_t2':
            values = channels(np.float32)
            values[0, 0, 0, 1] = np.nan
            save_nifti(values, straight, image)
            save_nifti(labels('both'), straight, label)
        elif case == 'p07_shifted_label_grid':
            moved = straight.copy()
            moved[0, 3] += 1.0
            save_nifti(channels(np.int16), straight, image)
            save_nifti(labels('both'), moved, label)
        elif case == 'p09_big_endian':
            save_nifti(channels(np.int16), straight, image, endianness='>')
            save_nifti(labels('both'), straight, label, endianness='>')
        elif case == 'p10_big_endian_scaled':
            save_nifti(channels(np.int16), straight, image, slope=0.5, inter=3.0, endianness='>')
            save_nifti(labels('both'), straight, label)
        elif case == 'p11_label_missing_image_meter':
            save_nifti(channels(np.int16), straight, image, units='meter')
        elif case == 'p12_three_d_image_mask_meter':
            save_nifti(rng.normal(size=shape).astype(np.float32), straight, image)
            save_nifti(labels('both'), straight, label, units='meter')
    save_nifti(channels(np.float32), straight, task/'imagesTs'/'prostate_90.nii.gz')
    dataset = {'name': 'PROSTATE (synthetic self-test)', 'tensorImageSize': '4D',
               'modality': {'0': 'ADC', '1': 'T2'}, 'labels': {'0': 'background', '1': 'PZ', '2': 'TZ'},
               'numTraining': len(training), 'numTest': 1, 'training': training,
               'test': ['./imagesTs/prostate_90.nii.gz']}
    (task/'dataset.json').write_text(json.dumps(dataset, indent=1), encoding='utf-8')
    (task/'._dataset.json').write_bytes(b'\x00\x05\x16\x07apple')
    (task/'imagesTr'/'._prostate_00.nii.gz').write_bytes(b'\x00\x05\x16\x07apple')
    (task/'.DS_Store').write_bytes(b'Bud1')
    return tree


def build_tar(tree, extra=()):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w', format=tarfile.PAX_FORMAT) as tar:
        for path in sorted(tree.rglob('*')):
            info = tar.gettarinfo(str(path), arcname=path.relative_to(tree).as_posix())
            info.uid = info.gid = 0
            info.uname = info.gname = ''
            info.mtime = 0
            if path.is_file():
                with path.open('rb') as handle:
                    tar.addfile(info, handle)
            else:
                tar.addfile(info)
        for info, data in extra:
            tar.addfile(info, io.BytesIO(data) if data is not None else None)
    return buffer.getvalue()


def evil_member(name, kind, linkname=''):
    info = member(name, kind, size=5, linkname=linkname)
    return info, (b'evil!' if kind == 'file' else None)


def part_prostate(base, run, roots_path):
    print('\n== 6. Prostate end to end (local server on 127.0.0.1)', flush=True)
    tree = build_prostate_tree(base)
    benign = build_tar(tree)
    evil = {
        'abs': (build_tar(tree, [evil_member('/abs_evil_e2e_selftest.txt', 'file')]), 'absolute_member_path'),
        'dotdot': (build_tar(tree, [evil_member('Task05_Prostate/../dotdot_evil.txt', 'file')]), 'traversal_member_path'),
        'symlink': (build_tar(tree, [evil_member('Task05_Prostate/imagesTr/evil_link.nii.gz', 'sym',
                                                 '../../outside_evil.txt')]), 'link_or_special_member'),
        'hardlink': (build_tar(tree, [evil_member('Task05_Prostate/imagesTr/evil_hard.nii.gz', 'hard',
                                                  'Task05_Prostate/dataset.json')]), 'link_or_special_member'),
    }
    for name, (data, _) in evil.items():
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as tar:
            last = tar.getmembers()[-1]
        check(last.name.endswith(('abs_evil_e2e_selftest.txt', 'dotdot_evil.txt', 'evil_link.nii.gz', 'evil_hard.nii.gz'))
              and (last.name.startswith('/') if name == 'abs' else True), f'malicious archive {name}: crafted member present')
    md5 = {name: hashlib.md5(data).hexdigest() for name, data in [('ok', benign)]+[(k, v[0]) for k, v in evil.items()]}
    routes = {'/ok.tar': ('ok', benign), '/short.tar': ('short', benign), '/missing.tar': ('status', 404),
              **{f'/evil_{name}.tar': ('ok', data) for name, (data, _) in evil.items()}}
    server = LocalServer(routes)
    routes['/redirect.tar'] = ('redirect', server.url('/ok.tar'))
    try:
        prostate_runs(base, run, server, tree, benign, evil, md5, roots_path)
    finally:
        server.close()


def folders(root, prefix):
    base = root/'private'/'E2e_prostate'
    return sorted(base.glob(prefix+'_*')) if base.is_dir() else []


def download_record(root, attempt=1):
    name = 'prostate_download_record.json' if attempt == 1 else f'prostate_download_record_attempt{attempt}.json'
    path = root/'public'/'E2e'/name
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}


def prostate_runs(base, run, server, tree, benign, evil, md5, roots_path):
    private = 'private', 'E2e_prostate'
    root = base/'run_prostate'
    process = run('prostate-download', '--selftest-root', root, '--selftest-url', server.url('/ok.tar'),
                  '--selftest-md5', md5['ok'])
    record = download_record(root)
    folder = root.joinpath(*private)/'download_attempt1'
    check(process.returncode == 0 and record.get('status') == 'verified' and record['md5'] == md5['ok']
          and record['md5_equal'] and record['bytes'] == len(benign)
          and record['sha256'] == hashlib.sha256(benign).hexdigest()
          and (folder/'Task05_Prostate.tar').read_bytes() == benign and not (folder/'Task05_Prostate.tar.part').exists(),
          'download: verified; bytes, MD5 and SHA-256 recorded; archive kept as Task05_Prostate.tar')
    check(record.get('kept_file') == {'file': 'Task05_Prostate.tar', 'bytes': len(benign), 'md5': md5['ok'],
                                      'sha256': hashlib.sha256(benign).hexdigest()}
          and record.get('run_attempt') == {'kind': 'first', 'number': 1, 'follows': None, 'deviation': None}
          and record.get('earlier_attempts') == [] and record.get('label') == e2e.LABEL,
          'download: the kept file is hashed from disk; the attempt is labelled first; the record carries the label')
    headers = record.get('response_headers') or {}
    check(headers.get('Content-Length') == str(len(benign)) and headers.get('Last-Modified') == 'Tue, 01 Dec 2026 00:00:00 GMT'
          and headers.get('ETag') == '"selftest-'+md5['ok']+'"' and record['accessed_utc'] and record['completed_utc'],
          'download: Content-Length, Last-Modified, ETag and UTC access time recorded')
    requests = server.requests_for('/ok.tar')
    sent = {key.lower(): value for key, value in requests[0]['headers']} if requests else {}
    check(len(requests) == 1 and requests[0]['method'] == 'GET' and sent.get('user-agent') == e2e.USER_AGENT
          and set(sent) <= ALLOWED_REQUEST_HEADERS,
          f'download: one GET with the generic User-Agent only; headers sent {sorted(sent)}')
    check(record['request']['headers_set'] == {'User-Agent': e2e.USER_AGENT} and record['request']['retries'] == 0
          and record['request']['personal_data_sent'] is False, 'download: request description recorded')
    process = run('prostate-download', '--selftest-root', root, '--selftest-url', server.url('/ok.tar'),
                  '--selftest-md5', md5['ok'])
    check(refused(process, 'already started') and len(server.requests_for('/ok.tar')) == 1,
          'download: a second run of attempt 1 is refused without any request')
    process = run('prostate-download', '--selftest-root', root, '--attempt', '2', '--selftest-url',
                  server.url('/ok.tar'), '--selftest-md5', md5['ok'])
    check(refused(process, '--deviation'), 'download: attempt 2 without --deviation is refused')
    process = run('prostate-download', '--selftest-root', root, '--attempt', '2', '--deviation', 'D1',
                  '--selftest-url', server.url('/ok.tar'), '--selftest-md5', md5['ok'])
    check(refused(process, 'verified archive already exists') and len(server.requests_for('/ok.tar')) == 1,
          'download: no further attempt once an archive is verified')

    process = run('prostate-extract', '--selftest-root', root, '--selftest-md5', md5['ok'])
    extracted_folders = folders(root, 'extracted')
    check(process.returncode == 0 and len(extracted_folders) == 1,
          f'extract: benign archive extracted into one new extracted_<UTC time> folder ({process.returncode})')
    if not extracted_folders:
        return
    extracted = extracted_folders[0]
    private_inventory = json.loads(root.joinpath(*private, 'inventory.json').read_text(encoding='utf-8'))
    check(Path(private_inventory['extracted_root']) == extracted.resolve(),
          'extract: the private inventory names the extraction folder')
    expected_files = sorted(path.relative_to(tree/e2e.PROSTATE).as_posix() for path in (tree/e2e.PROSTATE).rglob('*')
                            if path.is_file() and not path.name.startswith('._') and path.name != '.DS_Store')
    present = sorted(path.relative_to(extracted).as_posix() for path in extracted.rglob('*') if path.is_file())
    check(present == expected_files and all((extracted/name).read_bytes() == (tree/e2e.PROSTATE/name).read_bytes()
                                            for name in present),
          'extract: every regular member written byte for byte; Apple metadata not written')
    extraction = json.loads((root/'public'/'E2e'/'prostate_extraction_record.json').read_text(encoding='utf-8'))
    inventory = json.loads((root/'public'/'E2e'/'prostate_inventory.json').read_text(encoding='utf-8'))
    check(extraction['platform_metadata_members_skipped'] == 3 and extraction['policy']['extractall_used'] is False
          and extraction['archive']['md5'] == md5['ok'] and extraction['files_extracted'] == len(expected_files)
          and extraction['earlier_runs'] == [] and extraction['run_attempt']['kind'] == 'first',
          'extract: record lists 3 skipped metadata members, the archive identity, the policy and the run')
    listed = inventory['training']
    check(inventory['training_pairs_listed'] == len(PROSTATE_CASES) and inventory['numTraining_equal_to_listing']
          and inventory['training_files_missing'] == 3
          and all(entry['image_sha256'] == (sha256_file(extracted/entry['image']) if (extracted/entry['image']).is_file()
                                            else None) for entry in listed)
          and inventory['dataset_json_sha256'] == sha256_file(extracted/'dataset.json'),
          'inventory: dataset.json and every listed training file hashed; missing files recorded as null')
    process = run('prostate-extract', '--selftest-root', root, '--selftest-md5', md5['ok'])
    check(refused(process, 'never overwritten') and len(folders(root, 'extracted')) == 1,
          'extract: a second extraction is refused once the records exist; no new folder')

    process = run('prostate-prepare', '--selftest-root', root)
    check(process.returncode == 0 and e2e.LABEL in process.stdout, f'prepare: exits 0 ({process.returncode})')
    manifest_path = root.joinpath(*private)/'prepared_manifest.json'
    receipt_path = root/'public'/'E2e'/'prostate_prepared_receipt.json'
    if check(manifest_path.is_file() and receipt_path.is_file(), 'prepare: manifest and receipt at the shared paths'):
        check_prostate_manifest(root, extracted, manifest_path, receipt_path)
    process = run('prostate-prepare', '--selftest-root', root)
    check(refused(process, 'never overwritten') and len(folders(root, 't2')) == 1,
          'prepare: a second preparation is refused once the manifest exists; no new folder')

    prostate_attempts(base, run, server, benign, md5)
    prostate_failed_downloads(base, run, server, benign, md5)
    prostate_refusals_in_process(base, server, md5, roots_path)

    for name, (data, reason) in evil.items():
        root_evil = base/f'run_prostate_evil_{name}'
        process = run('prostate-download', '--selftest-root', root_evil, '--selftest-url', server.url(f'/evil_{name}.tar'),
                      '--selftest-md5', md5[name])
        check(process.returncode == 0, f'malicious archive {name}: downloaded and MD5-verified')
        process = run('prostate-extract', '--selftest-root', root_evil, '--selftest-md5', md5[name])
        failures = list((root_evil/'public'/'E2e').glob('prostate_extract_failure_*.json'))
        record = json.loads(failures[0].read_text(encoding='utf-8')) if failures else {}
        prostate_private = root_evil.joinpath(*private)
        check(process.returncode == 2 and record.get('reason_code') == reason
              and not folders(root_evil, 'extracted')
              and not (prostate_private/'dotdot_evil.txt').exists() and not (prostate_private/'outside_evil.txt').exists()
              and not (root_evil/'outside_evil.txt').exists()
              and not Path(Path(prostate_private).anchor, 'abs_evil_e2e_selftest.txt').exists(),
              f'malicious archive {name}: refused ({record.get("reason_code")}) before anything is written')

    prostate_private_records(base, run, server, md5)
    prostate_rerun_after_stop(base, run, server, md5)
    prostate_technical_retry(base, run, server, md5)


def download_and_extract(run, server, md5, root):
    run('prostate-download', '--selftest-root', root, '--selftest-url', server.url('/ok.tar'), '--selftest-md5', md5['ok'])
    run('prostate-extract', '--selftest-root', root, '--selftest-md5', md5['ok'])
    return folders(root, 'extracted')


def prostate_attempts(base, run, server, benign, md5):
    """Any second download attempt is a recorded deviation: a new entry, dated after the previous attempt, naming
    E2e and prostate-download, and cited by no earlier record."""
    private = 'private', 'E2e_prostate'
    root = base/'run_prostate_md5_mismatch'
    deviations = root/'deviations'/'DEVIATIONS_selftest.md'
    process = run('prostate-download', '--selftest-root', root, '--selftest-url', server.url('/ok.tar'),
                  '--selftest-md5', '0'*32)
    first = download_record(root)
    folder = root.joinpath(*private)/'download_attempt1'
    check(process.returncode == 3 and first.get('status') == 'md5_mismatch' and not first['md5_equal']
          and (folder/'Task05_Prostate.tar.md5_mismatch').read_bytes() == benign
          and not (folder/'Task05_Prostate.tar').exists()
          and first.get('kept_file') == {'file': 'Task05_Prostate.tar.md5_mismatch', 'bytes': len(benign),
                                         'md5': md5['ok'], 'sha256': hashlib.sha256(benign).hexdigest()},
          'MD5 mismatch: exit 3, status md5_mismatch, bytes kept and hashed as .md5_mismatch, no archive to extract')
    process = run('prostate-extract', '--selftest-root', root, '--selftest-md5', '0'*32)
    check(refused(process, 'not a verified archive') and not folders(root, 'extracted'),
          'MD5 mismatch: extraction refused; nothing extracted')

    def attempt(number, deviation, expected_md5=md5['ok']):
        return run('prostate-download', '--selftest-root', root, '--attempt', str(number), '--deviation', deviation,
                   '--selftest-deviations', deviations, '--selftest-url', server.url('/ok.tar'),
                   '--selftest-md5', expected_md5)
    add_deviation(deviations, 'D11', 'E2e prostate-download attempt 2, dated before attempt 1 ended',
                  '2026-12-01T00:00:00Z')
    requests = len(server.requests_for('/ok.tar'))
    check(refused(attempt(2, 'D99'), 'exactly one entry'), 'attempt 2 naming an entry absent from the deviations file '
                                                           'is refused')
    check(refused(attempt(2, 'D11'), 'dated after'), 'attempt 2 naming an entry dated before attempt 1 ended is refused')
    add_deviation(deviations, 'D12', 'Task05_Prostate download attempt 2, no experiment named',
                  entry_time(first['completed_utc']))
    check(refused(attempt(2, 'D12'), 'name E2e'), 'attempt 2 naming an entry that does not name E2e is refused')
    add_deviation(deviations, 'D13', 'E2e prostate-extract, another step', entry_time(first['completed_utc']))
    check(refused(attempt(2, 'D13'), 'name E2e'), 'attempt 2 naming an entry about another step is refused')
    check(len(server.requests_for('/ok.tar')) == requests, 'refused attempts send no request')
    add_deviation(deviations, 'D14', 'E2e prostate-download attempt 2 after md5_mismatch',
                  entry_time(first['completed_utc']))
    process = attempt(2, 'D14', '0'*32)
    second = download_record(root, 2)
    attempt_label = second.get('run_attempt') or {}
    check(process.returncode == 3 and second.get('status') == 'md5_mismatch' and second.get('attempt') == 2
          and second.get('deviation') == 'D14' and attempt_label.get('kind') == 'deviation_rerun'
          and attempt_label.get('number') == 2 and attempt_label['deviation']['id'] == 'D14'
          and attempt_label['deviation']['file_sha256'] == sha256_file(deviations)
          and attempt_label['follows']['public_record'] == 'prostate_download_record.json'
          and attempt_label['follows']['public_record_sha256'] == sha256_file(root/'public'/'E2e'/
                                                                               'prostate_download_record.json')
          and [entry['state'] for entry in second.get('earlier_attempts', [])] == ['md5_mismatch'],
          'attempt 2 with a valid entry runs; it is labelled deviation_rerun and cites attempt 1 and the entry')
    check(refused(attempt(3, 'D14'), 'already cited'), 'an entry already cited by an earlier attempt is refused')
    add_deviation(deviations, 'D15', 'E2e prostate-download attempt 3', entry_time(second['completed_utc']))
    process = attempt(3, 'D15')
    third = download_record(root, 3)
    check(process.returncode == 0 and third.get('status') == 'verified'
          and [entry['state'] for entry in third.get('earlier_attempts', [])] == ['md5_mismatch', 'md5_mismatch']
          and (root.joinpath(*private)/'download_attempt3'/'Task05_Prostate.tar').is_file(),
          'attempt 3 with its own entry is verified, into download_attempt3/; both earlier attempts are listed')
    check(refused(attempt(5, 'D16'), 'without gaps'), 'attempt numbers have no gaps')
    check(refused(attempt(1, 'D16'), 'no deviation'), 'attempt 1 takes no deviation')
    check(refused(attempt(4, 'D16'), 'verified archive already exists'), 'no attempt after a verified archive')


def prostate_failed_downloads(base, run, server, benign, md5):
    private = 'private', 'E2e_prostate'
    for name, path, reasons, status in (('redirect', '/redirect.tar', ('redirect_refused',), 302),
                                        ('short', '/short.tar', ('size_differs_from_content_length', 'transport_failed'),
                                         200),
                                        ('missing', '/missing.tar', ('http_status',), 404)):
        root_failed = base/f'run_prostate_{name}'
        before_ok = len(server.requests_for('/ok.tar'))
        process = run('prostate-download', '--selftest-root', root_failed, '--selftest-url', server.url(path),
                      '--selftest-md5', md5['ok'])
        record = download_record(root_failed)
        folder = root_failed.joinpath(*private)/'download_attempt1'
        check(process.returncode == 2 and record.get('status') == 'failed' and record.get('reason_code') in reasons
              and record.get('http_status') == status
              and not (folder/'Task05_Prostate.tar').exists() and len(server.requests_for(path)) == 1
              and len(server.requests_for('/ok.tar')) == before_ok,
              f'{name}: download fails without retry ({record.get("reason_code")}, HTTP {record.get("http_status")})')
    for name in ('redirect', 'missing'):
        record = download_record(base/f'run_prostate_{name}')
        check(record.get('response_headers') == {'Content-Length': '0', 'Last-Modified': None, 'ETag': None}
              and record.get('kept_file') is None,
              f'{name}: the response headers are recorded; no bytes kept')
    redirect_private = json.loads((base/'run_prostate_redirect').joinpath(*private, 'download_attempt1',
                                                                          'download_record.json').read_text(encoding='utf-8'))
    check('redirect_location' not in json.dumps(download_record(base/'run_prostate_redirect'))
          and redirect_private['private_error']['redirect_location'] == server.url('/ok.tar'),
          'redirect: the target only in the private record')
    short = download_record(base/'run_prostate_short')
    check((base/'run_prostate_short').joinpath(*private, 'download_attempt1', 'Task05_Prostate.tar.part').is_file()
          and short.get('kept_file') == {'file': 'Task05_Prostate.tar.part', 'bytes': len(benign), 'md5': md5['ok'],
                                         'sha256': hashlib.sha256(benign).hexdigest()}
          and short.get('md5') is None and (short.get('response_headers') or {}).get('Content-Length')
          == str(len(benign)+1000),
          'short body: the partial bytes are kept as .part with their size, MD5 and SHA-256; never extracted')


def prostate_refusals_in_process(base, server, md5, roots_path):
    """Refusals raised before anything is read or written, tested where they are raised: no study-mode run and no
    request to another host can start from the self-test."""
    parser = e2e.build_parser()
    root = base/'run_prostate_foreign_url'
    for url in ('http://192.0.2.1/x.tar', 'http://127.0.0.2:8000/x.tar', 'https://127.0.0.1:8000/x.tar',
                'http://127.0.0.1.example.org:80/x.tar'):
        args = parser.parse_args(['prostate-download', '--roots', str(roots_path), '--selftest-root', str(root),
                                  '--selftest-url', url, '--selftest-md5', md5['ok']])
        ctx = e2e.Context(args, e2e.PROSTATE_ARM, 'prostate-download', e2e.PROSTATE_EXPOSURE)
        expect_raises(lambda ctx=ctx, args=args: e2e.download_target(ctx, args), e2e.Refusal,
                      f'a self-test URL other than http://127.0.0.1 is refused ({url})', text='127.0.0.1')
    check(not root.exists(), 'nothing was written for a refused URL')
    args = parser.parse_args(['prostate-download', '--roots', str(roots_path), '--selftest-url', server.url('/ok.tar'),
                              '--selftest-md5', md5['ok']])
    expect_raises(lambda: e2e.Context(args, e2e.PROSTATE_ARM, 'prostate-download', e2e.PROSTATE_EXPOSURE), e2e.Refusal,
                  'self-test download options without a self-test root are refused',
                  text='Self-test options require --selftest-root')


def prostate_private_records(base, run, server, md5):
    """A private record is used only if it equals its public record."""
    private = 'private', 'E2e_prostate'
    root = base/'run_prostate_download_record_altered'
    run('prostate-download', '--selftest-root', root, '--selftest-url', server.url('/ok.tar'), '--selftest-md5', md5['ok'])
    path = root.joinpath(*private, 'download_attempt1', 'download_record.json')
    record = json.loads(path.read_text(encoding='utf-8'))
    record['bytes'] += 1
    path.write_text(json.dumps(record, indent=1, sort_keys=True)+'\n', encoding='utf-8')
    process = run('prostate-extract', '--selftest-root', root, '--selftest-md5', md5['ok'])
    check(refused(process, 'differs from the public download record') and not folders(root, 'extracted'),
          'a private download record that differs from the public one is refused; nothing extracted')

    root = base/'run_prostate_inventory_altered'
    download_and_extract(run, server, md5, root)
    path = root.joinpath(*private, 'inventory.json')
    inventory = json.loads(path.read_text(encoding='utf-8'))
    entries = inventory['training']
    entries[0]['image'], entries[0]['image_sha256'] = entries[5]['image'], entries[5]['image_sha256']
    path.write_text(json.dumps(inventory, indent=1, sort_keys=True)+'\n', encoding='utf-8')
    process = run('prostate-prepare', '--selftest-root', root)
    failures = list((root/'public'/'E2e').glob('prostate_prepare_failure_*.json'))
    check(process.returncode == 2 and len(failures) == 1
          and json.loads(failures[0].read_text(encoding='utf-8'))['reason_code'] == 'inventory_records_differ'
          and not folders(root, 't2') and not root.joinpath(*private, 'prepared_manifest.json').exists(),
          'a private inventory edited after extraction (another file and hash) stops the preparation; no manifest')


def stop_with_altered_label(run, root, extracted):
    """Alter one extracted label, run prostate-prepare (it stops), restore the label."""
    label = extracted[0]/'labelsTr'/'prostate_00.nii.gz'
    original = label.read_bytes()
    label.write_bytes(original+b'\x00')
    process = run('prostate-prepare', '--selftest-root', root)
    label.write_bytes(original)
    failures = list((root/'public'/'E2e').glob('prostate_prepare_failure_*.json'))
    preflights = sorted((root/'public'/'E2e').glob('prostate_prepare_preflight_*.json'))
    return process, failures, preflights


def prostate_rerun_after_stop(base, run, server, md5):
    """After a stop for a source finding, a new run of prostate-prepare needs a recorded deviation."""
    private = 'private', 'E2e_prostate'
    root = base/'run_prostate_altered'
    extracted = download_and_extract(run, server, md5, root)
    check(refused(run('prostate-prepare', '--selftest-root', root, '--deviation', 'D1'), 'No earlier run')
          and refused(run('prostate-prepare', '--selftest-root', root, '--technical-retry-of', 'x.json'),
                      'No earlier run')
          and not list((root/'public'/'E2e').glob('prostate_prepare_preflight_*.json')),
          'a first run takes neither --deviation nor --technical-retry-of; nothing is written')
    process, failures, preflights = stop_with_altered_label(run, root, extracted)
    check(process.returncode == 2 and len(failures) == 1
          and json.loads(failures[0].read_text(encoding='utf-8'))['reason_code'] == 'training_files_differ_from_inventory'
          and not folders(root, 't2') and not root.joinpath(*private, 'prepared_manifest.json').exists(),
          'an extracted file altered after the inventory stops the preparation before any voxel is read')
    check(refused(run('prostate-prepare', '--selftest-root', root), '--technical-retry-of'),
          'once the file is restored, a new run without a label is refused')
    check(refused(run('prostate-prepare', '--selftest-root', root, '--technical-retry-of', preflights[0].name),
                  'training_files_differ_from_inventory'),
          'a stop for a source finding cannot be retried as a technical retry')
    stop = json.loads(failures[0].read_text(encoding='utf-8'))
    deviations = add_deviation(root/'deviations'/'DEVIATIONS_selftest.md', 'D31',
                               'E2e prostate-prepare after training_files_differ_from_inventory', entry_time(stop['utc']))
    process = run('prostate-prepare', '--selftest-root', root, '--deviation', 'D31', '--selftest-deviations', deviations)
    record_path = root/'public'/'E2e'/'prostate_preparation_record.json'
    record = json.loads(record_path.read_text(encoding='utf-8')) if record_path.is_file() else {}
    attempt = record.get('run_attempt') or {}
    check(process.returncode == 0 and root.joinpath(*private, 'prepared_manifest.json').is_file()
          and len(folders(root, 't2')) == 1 and failures[0].is_file()
          and attempt.get('kind') == 'deviation_rerun' and attempt['follows']['failure_record'] == failures[0].name
          and attempt['deviation']['id'] == 'D31'
          and [run_['state'] for run_ in record.get('earlier_runs', [])] == ['stopped'],
          'with a recorded deviation a separate run prepares; it cites the stop, whose failure record is kept')


def prostate_technical_retry(base, run, server, md5):
    """A run that ended without a record (simulated by removing the failure records of a stopped run, which is what
    an interrupted process leaves, and by placing the receipt and the temporary manifest file such a process can leave
    behind) may be retried as a technical retry, with identical code and configuration. The retry lists the outputs
    left behind in its preflight record, renames them to attempt-1 names once its preflight has passed and writes
    fresh canonical outputs (E2-PR07)."""
    private = 'private', 'E2e_prostate'
    root = base/'run_prostate_interrupted'
    process, failures, preflights = stop_with_altered_label(run, root, download_and_extract(run, server, md5, root))
    stamp = preflights[0].name.removeprefix('prostate_prepare_preflight_').removesuffix('.json')
    for path in failures+[root.joinpath(*private, f'prostate_prepare_failure_private_{stamp}.json')]:
        path.unlink()
    receipt = root/'public'/'E2e'/'prostate_prepared_receipt.json'
    temporary = root.joinpath(*private, 'prepared_manifest.json.tmp')
    receipt.write_text(json.dumps({'schema': e2e.SCHEMA, 'arm': e2e.PROSTATE_ARM, 'created_utc': e2e.now(),
                                   'code_sha256': {}, 'sources': []}, indent=1)+'\n', encoding='utf-8')
    temporary.write_bytes(b'{"partial": ')
    planted = {temporary.name: sha256_file(temporary), receipt.name: sha256_file(receipt)}
    process = run('prostate-prepare', '--selftest-root', root)
    check(refused(process, 'started_without_record') and refused(process, 'Partial outputs of that run are present '
                                                                          '(prepared_manifest.json.tmp, '
                                                                          'prostate_prepared_receipt.json)'),
          'after a run that ended without a record, a new run without a label is refused; the refusal names the '
          'outputs left behind, which the next run renames')
    check(refused(run('prostate-prepare', '--selftest-root', root, '--technical-retry-of', 'other.json'),
                  'latest started run'), 'a technical retry must name the latest started run')
    for path, change, reason in ((preflights[0], ('step_code_sha256', 'scripts/revision_2026_12/e2e_prepare.py'),
                                  'identical code'),
                                 (root.joinpath(*private, f'prostate_prepare_preflight_private_{stamp}.json'),
                                  ('configuration', 'roots_manifest_sha256'), 'identical configuration')):
        original = path.read_bytes()
        altered = json.loads(original)
        altered[change[0]][change[1]] = '0'*64
        path.write_text(json.dumps(altered), encoding='utf-8')
        check(refused(run('prostate-prepare', '--selftest-root', root, '--technical-retry-of', preflights[0].name),
                      reason), f'a technical retry is refused when the {reason.split()[1]} differs')
        path.write_bytes(original)
    process = run('prostate-prepare', '--selftest-root', root, '--technical-retry-of', preflights[0].name)
    record_path = root/'public'/'E2e'/'prostate_preparation_record.json'
    record = json.loads(record_path.read_text(encoding='utf-8')) if record_path.is_file() else {}
    attempt = record.get('run_attempt') or {}
    check(process.returncode == 0 and attempt.get('kind') == 'technical_retry' and attempt.get('number') == 2
          and attempt['follows']['preflight_record'] == preflights[0].name
          and attempt['follows']['state'] == 'started_without_record' and attempt.get('deviation') is None
          and [run_['state'] for run_ in record.get('earlier_runs', [])] == ['started_without_record'],
          'the technical retry prepares and is labelled technical_retry, citing the run it retries')
    renamed = record.get('partial_outputs_renamed_at_start') or []
    retry_preflights = sorted((root/'public'/'E2e').glob('prostate_prepare_preflight_*.json'))
    retry_preflight = json.loads(retry_preflights[-1].read_text(encoding='utf-8')) if len(retry_preflights) > 1 else {}
    kept = {temporary.name: root.joinpath(*private, 'prepared_manifest_attempt1.json.tmp'),
            receipt.name: root/'public'/'E2e'/'prostate_prepared_receipt_attempt1.json'}
    check([(entry['output'], entry['location'], entry['renamed_to'], entry['error_type']) for entry in renamed] == [
              (temporary.name, 'private', kept[temporary.name].name, None),
              (receipt.name, 'public', kept[receipt.name].name, None)]
          and {entry['output']: entry['sha256'] for entry in renamed} == planted
          and all(path.is_file() and sha256_file(path) == planted[name] for name, path in kept.items())
          and [(entry['output'], entry['sha256']) for entry in retry_preflight.get('partial_outputs_found', [])]
          == list(planted.items()) and retry_preflight.get('passed') is not None
          and not temporary.exists() and receipt.is_file() and record.get('receipt_sha256') == sha256_file(receipt),
          'the technical retry lists the receipt and temporary manifest left behind in its preflight record, renames '
          'them to attempt-1 names once its preflight has passed (kept unchanged, listed in the preparation record) and '
          'writes fresh canonical outputs')
    later = sorted((root/'public'/'E2e').glob('prostate_prepare_preflight_*.json'))
    process = run('prostate-prepare', '--selftest-root', root, '--technical-retry-of', later[-1].name)
    check(refused(process, 'never overwritten') and len(sorted((root/'public'/'E2e').glob(
              'prostate_prepare_preflight_*.json'))) == len(later),
          'once the preparation record (the completion signal) exists, a further technical retry is refused before its '
          'preflight')


def check_prostate_manifest(root, extracted, manifest_path, receipt_path):
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    record = check_common(manifest, receipt, 'E2e_prostate', 'never used by this project',
                          ('scripts/revision_2026_12/e2e_prepare.py', 'scripts/revision_2026_12/preflight.py',
                           'scripts/select_msd_validation.py', 'scripts/prepare_clinical_crops.py'),
                          root/'public'/'E2e'/'prostate_preparation_record.json')
    sources = {source['id'].removeprefix('Task05_Prostate_'): source for source in manifest['sources']}
    count = len(PROSTATE_CASES)
    check(list(sources) == [f'prostate_{index:02d}' for index in range(count)],
          f'units: all {count} training pairs listed in dataset.json, in listing order')
    check(all(source['selection_rank'] is None and source['context_mm'] is None and source['modality'] == 'mr'
              for source in manifest['sources']), 'selection_rank and context_mm null; modality mr')
    eligible80 = (True, 48, [4, 4, 3], None)
    big2 = (True, 36, [3, 4, 3], None)
    # reason_code is the status category (E2c/E2d); the specific codes are checked below (source_reasons).
    expected = {
        'prostate_00': (True, None, {'1': (True, 8, [2, 2, 2], None), '2': (True, 60, [4, 5, 3], None)}),
        'prostate_01': (True, None, {'1': (False, 7, [2, 2, 2], FEWER), '2': (False, 20, [4, 5, 1], FLAT)}),
        'prostate_02': (True, None, {'1': eligible80, '2': (False, 0, [0, 0, 0], FEWER)}),
        'prostate_03': (False, FAILED, {'1': (False, 48, [4, 4, 3], FAILED), '2': (False, 36, [3, 4, 3], FAILED)}),
        'prostate_04': (False, FAILED, {'1': (False, 48, [4, 4, 3], FAILED), '2': (False, 36, [3, 4, 3], FAILED)}),
        'prostate_05': (True, None, {'1': eligible80, '2': big2}),
        'prostate_06': (False, EXCLUDED, {'1': (False, 48, [4, 4, 3], EXCLUDED), '2': (False, 36, [3, 4, 3], EXCLUDED)}),
        'prostate_07': (False, EXCLUDED, {'1': (False, 48, [4, 4, 3], EXCLUDED), '2': (False, 36, [3, 4, 3], EXCLUDED)}),
        'prostate_08': (False, FAILED, {'1': (False, None, None, FAILED), '2': (False, None, None, FAILED)}),
        'prostate_09': (True, None, {'1': eligible80, '2': big2}),
        'prostate_10': (True, None, {'1': eligible80, '2': big2}),
        'prostate_11': (False, EXCLUDED, {'1': (False, None, None, EXCLUDED), '2': (False, None, None, EXCLUDED)}),
        'prostate_12': (False, FAILED, {'1': (False, 48, [4, 4, 3], FAILED), '2': (False, 36, [3, 4, 3], FAILED)}),
    }
    for name, (eligible, code, labels) in expected.items():
        source = sources[name]
        observed = {label: (entry['eligible'], entry['voxels'], entry['bbox_extent'], entry['reason_code'])
                    for label, entry in source['labels'].items()}
        check(source['eligible'] == eligible and source['reason_code'] == code and observed == labels,
              f'{name}: source {source["eligible"]}/{source["reason_code"]}, labels {observed}')
    # Every applicable frozen reason is recorded where inspection can complete (a missing file, or no T2 image).
    expected_reasons = {
        'prostate_03': ['image:t2_channel_unavailable'],
        'prostate_04': ['image:t2_channel_unavailable', 'image:not_scalar_3d_domain', 'paired_shape_mismatch'],
        'prostate_06': ['image:nonfinite_decoded_values'],
        'prostate_07': ['paired_affine_mismatch'],
        'prostate_08': ['image:source_hash_unavailable', 'mask:source_hash_unavailable', 'image:source_read_failed',
                        'mask:source_read_failed'],
        'prostate_11': ['mask:source_hash_unavailable', 'image:units_not_mm', 'mask:source_read_failed'],
        'prostate_12': ['image:t2_channel_unavailable', 'mask:units_not_mm'],
    }
    for name, reasons in expected_reasons.items():
        observed = sources[name]['verification']['eligibility']['source_reasons']
        check(observed == reasons, f'{name}: all applicable reasons recorded, preparation codes first ({observed})')
    check(sources['prostate_08']['image'] is None and sources['prostate_08']['mask'] is None,
          'missing pair: no image, no mask')
    check(sources['prostate_11']['image'] is not None and sources['prostate_11']['mask'] is None
          and sources['prostate_11']['verification']['inspected_image'] == 'extracted T2 image'
          and sources['prostate_12']['verification']['inspected_image'].startswith('released image'),
          'missing label: the extracted T2 image is still inspected; without a T2 image the released image is')
    prepared = [name for name in sources if name not in ('prostate_03', 'prostate_04', 'prostate_08', 'prostate_11',
                                                         'prostate_12')]
    for name in prepared:
        source = sources[name]
        if not check(source['image'] is not None, f'{name}: a T2 image was prepared'):
            continue
        image = Path(source['image'])
        released = extracted/'imagesTr'/f'{name}.nii.gz'
        expected_t2 = decoded(released)[..., 1]
        observed_t2 = decoded(image)
        stored = e2e.raw_header(image)
        check(image.is_file() and image.parent.name.startswith('t2_') and source['image_sha256'] == sha256_file(image)
              and source['source_image_sha256'] == sha256_file(released)
              and source['mask'] == str((extracted/'labelsTr'/f'{name}.nii.gz').resolve())
              and source['mask_sha256'] == source['source_mask_sha256'] == sha256_file(extracted/'labelsTr'/f'{name}.nii.gz')
              and observed_t2.dtype == expected_t2.dtype and np.array_equal(observed_t2, expected_t2, equal_nan=True)
              and int(stored['dim'][0]) == 3 and float(stored['scl_slope']) == 1.0 and int(stored['intent_code']) == 0
              and all(source['verification']['t2_verification']['checks'].values()),
              f'{name}: T2 image = channel 1 of the released file (values, dtype), 3D, unit scaling; hashes recorded')
    for name in ('prostate_03', 'prostate_04', 'prostate_12'):
        check(sources[name]['image'] is None and sources[name]['image_sha256'] is None
              and sources[name]['mask'] is not None, f'{name}: no T2 image; the mask is still listed')
    check(sources['prostate_09']['verification']['t2_extraction']['source_stored_dtype'] == '>i2'
          and str(decoded(sources['prostate_09']['image']).dtype) == '>i2'
          and sources['prostate_10']['verification']['t2_extraction']['decoded_dtype'] == 'float64'
          and sources['prostate_10']['verification']['t2_extraction']['output_header_byte_order'] == '<',
          'big-endian pairs are prepared and eligible: unscaled values keep their byte order, scaled ones are native')
    provenance = record.get('provenance', {'t2_channel': {}})
    check(provenance['t2_channel'].get('index') == 1
          and provenance.get('label_names_from_dataset_json') == {'1': 'PZ', '2': 'TZ'}
          and provenance.get('training_pairs_listed') == count and provenance.get('numTraining_field') == count
          and all(source['verification']['label_names'] == {'1': 'PZ', '2': 'TZ'} for source in manifest['sources']),
          'provenance: T2 is channel 1; label names PZ and TZ recorded from dataset.json')
    check(record.get('summary') == {'sources': count, 'source_eligible': 6,
                                    'units_planned_per_label': {'1': count, '2': count},
                                    'units_eligible_per_label': {'1': 5, '2': 4}}, f'summary {record.get("summary")}')


# ---------------------------------------------------------------- 7. hygiene

def results_snapshot():
    folder = ROOT/'results'/'revision_2026_12'/'E2e'
    return sorted((path.relative_to(folder).as_posix(), path.stat().st_size, path.stat().st_mtime_ns)
                  for path in folder.rglob('*')) if folder.exists() else None


def part_hygiene(base, roots, snapshot, cwd):
    print('\n== 7. hygiene', flush=True)
    caches = [path for path in ROOT.rglob('__pycache__') if '.git' not in path.parts]
    check(not caches, f'no __pycache__ in the repository ({len(caches)})')
    check(results_snapshot() == snapshot, 'nothing written to results/revision_2026_12/E2e by the self-test')
    check(not any(cwd.iterdir()), 'no stray file in the working directory of the runs')
    concrete = {str(Path(value)) for value in roots['roots'].values()} | \
               {str(Path(value)) for value in roots['environments'].values()} | {str(Path.home())}
    concrete |= {value.replace('\\', '/') for value in concrete} | {value.replace('\\', '\\\\') for value in concrete}
    public = sorted(base.glob('run_*/public/E2e/*.json'))

    def public_text(path):
        """The record text; a download record's own URL (127.0.0.1 here) is its one exempted string."""
        text = path.read_text(encoding='utf-8')
        url = json.loads(text).get('url') if path.name.startswith('prostate_download_record') else None
        return text.replace(json.dumps(url)[1:-1], '') if isinstance(url, str) else text
    leaks = [path.name for path in public
             if e2e.PATH_PATTERN.search(public_text(path)) or any(value in public_text(path) for value in concrete)]
    check(public and not leaks, f'{len(public)} public outputs contain no local path ({leaks[:3]})')
    code = [HERE/'e2e_prepare.py', HERE/'selftest_e2e_prepare.py']
    check(not any(value in path.read_text(encoding='utf-8') for path in code for value in concrete),
          'the two E2e files contain no local root, interpreter or home path')
    # Every record, public or private, carries the Section 0.2 label and the exposure label; a prepared manifest
    # and its receipt (exactly the shared top-level keys; also when kept under an attempt name) carry both in every
    # source's verification.
    records = sorted(set(base.glob('run_*/public/E2e/*.json')) | set(base.glob('run_*/private/*/*.json'))
                     | set(base.glob('run_*/private/*/download_attempt*/download_record.json')))
    unlabelled = []
    for path in records:
        record = json.loads(path.read_text(encoding='utf-8'))
        if MANIFEST_LIKE.fullmatch(path.name):
            labelled = all(source['verification'].get('label') == e2e.LABEL and source['verification'].get('exposure')
                           in e2e.EXPOSURES.values() for source in record['sources'])
        else:
            labelled = record.get('label') == e2e.LABEL and record.get('exposure') in e2e.EXPOSURES.values()
        if not labelled:
            unlabelled.append(path.name)
    preflight_private = [path for path in records if '_preflight_private_' in path.name]
    check(records and preflight_private and not unlabelled,
          f'{len(records)} records ({len(preflight_private)} private preflight records) all carry the Section 0.2 and '
          f'exposure labels ({unlabelled[:3]})')


def mark_not_indexed(folder):
    """Operator decision 6: the self-test marks its own scratch folder not-indexed (attrib +I), so that the search
    indexer does not open its files while they are renamed; files created inside inherit the attribute. No antivirus
    exclusion is made. Returns the record kept in the summary."""
    if sys.platform != 'win32':
        return {'applied': False, 'reason': 'not Windows'}
    system = os.environ.get('SystemRoot')
    attrib = Path(system)/'System32'/'attrib.exe' if system else None
    if attrib is None or not attrib.is_file():
        return {'applied': False, 'reason': 'attrib.exe not found'}
    try:
        process = subprocess.run([str(attrib), '+I', str(folder)], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as error:
        return {'applied': False, 'reason': type(error).__name__}
    return {'applied': process.returncode == 0, 'returncode': process.returncode, 'command': 'attrib +I <scratch folder>'}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--roots', required=True, type=Path)
    args = parser.parse_args()
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    interpreter = Path(roots['environments']['ENV_ORACLE'])
    check(os.path.normcase(str(Path(sys.executable).resolve())) == os.path.normcase(str(interpreter.resolve())),
          'the self-test runs in ENV_ORACLE')
    base = Path(roots['roots']['REVPRIV']).resolve()/'selftest'/f'e2e_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}'
    base.mkdir(parents=True, exist_ok=False)
    not_indexed = mark_not_indexed(base)
    print(json.dumps({'scratch_folder_not_indexed': not_indexed}), flush=True)
    cwd = base/'cwd'
    cwd.mkdir()
    snapshot = results_snapshot()
    run = Runner(interpreter, args.roots.resolve(), cwd)
    twin, rows = part_protocol()
    part_study_configuration(args.roots.resolve(), roots, rows)
    part_flags_and_code_gate(base, args.roots.resolve(), cwd)
    part_amendment(base)
    select, crops = e2e.load_frozen('select', twin), e2e.load_frozen('crops', twin)
    part_helpers(base)
    part_t2(base, select, crops)
    part_labels(base, select)
    part_hippocampus(base, run, rows, args.roots.resolve())
    part_partial_outputs(base, args.roots.resolve())
    part_prostate(base, run, args.roots.resolve())
    part_hygiene(base, roots, snapshot, cwd)
    summary = {'failures': FAILURES, 'passed': not FAILURES, 'utc': datetime.now(timezone.utc).isoformat(),
               'scratch_folder_not_indexed': not_indexed}
    (base/'selftest_summary.json').write_text(json.dumps(summary, indent=1)+'\n', encoding='utf-8')
    print(json.dumps({'selftest_folder': base.name, 'failures': len(FAILURES)}, indent=1), flush=True)
    return 1 if FAILURES else 0


if __name__ == '__main__':
    raise SystemExit(main())
