"""E5: standalone validation versus runtime interception (REVISION_PROTOCOL.md Section 10), launcher.

Launch checks. Before anything is written to the E5 output folders the launcher runs every launch check in
memory: preflight() (every E5 file committed; ENV_PYR, ENV_MIRP_B and ENV_TOOLS inventories equal to the
freeze); the Section 4 gate (E0 passed, 144/144, record bound in the freeze); the protocol twin against the
freeze; the frozen inputs (the coverage plan and coverage freeze against Appendix C.1, the frozen private
manifest PRIV/cropped_inputs.json against the plan and the freeze, read only, and the slot list against the
frozen results/prospective_coverage/<engine>/planned_slots.json); the P5 partner map derived from the frozen
selection ranks (next rank within the collection, cyclically) against Appendix B.3; the complete plan record;
the E5 code on disk against the SHA-256 values of the committed files in the preflight record; the E5
pre-execution amendment in DEVIATIONS.md (E5_INTERPRETATIONS, below); and the absence of any other revision
launcher or worker on the host (Section 1.5 item 5, read as a host-wide limit). A refused start writes its
record to REVPRIV/E5/refused_starts/<UTC time>/ and nothing else, so it never blocks the first attempt: only
a public E5 folder, or a private record other than the attempt lock and refused-start records, shows that an
attempt began.

First attempt. The launcher holds REVPRIV/E5/attempt.lock (released by the operating system when the
launcher ends, however it ends) from before its checks until its run record is written. It then
  1. writes results/revision_2026_12/E5/preflight.json and REVPRIV/E5/preflight_private.json;
  2. writes the path-free partner map results/revision_2026_12/E5/partner_map.json (a flat map, the format
     revision_harness.read_partner_map requires);
  3. writes the plan record results/revision_2026_12/E5/plan.json: the 17 harness controllers (PyRadiomics
     P0-P7, MIRP P0-P6, one per engine x perturbation, each over the frozen coverage plan), all 1,224 planned
     pairs (24 crops x 3 workflows x (P0 + P1a-P6) x 2 engines = 1,152, plus 72 PyRadiomics P7 pairs), the 72
     PyRadiomics SPV units, the analysis rules and the interpretations with their SHA-256; then
     run_metadata.json with the SHA-256 of the plan record and of the partner map, before the first worker
     starts (Section 1.5 item 1);
  4. creates the shared parent folders of the controllers' outputs (<engine>/ in both E5 folders, and
     logs_private/<engine>/ and vectors/<engine>/ privately), so that no controller resolves its new output
     folder while another controller creates their common parent;
  5. runs 18 jobs, at most 6 at a time, in a fixed order (the longer MIRP controllers first, then the SPV
     controller, then the PyRadiomics controllers); each job runs one worker at a time, so at most 6 workers
     run concurrently (Section 1.5 item 5):
       * revision_harness.py in coverage mode, one controller per engine x perturbation, with the frozen
         coverage plan, coverage freeze and private manifest, --vector-dir and --perturbation (and
         --partner-map for P5); PyRadiomics in ENV_PYR, MIRP in ENV_MIRP_B. Each controller runs its 72 pairs
         serially, one fresh worker per pair, one native thread, with the plan's frozen 300 s timeout per pair;
       * e5_spv.py (ENV_PYR), the PyRadiomics standalone checks, one fresh worker per unit, 300 s each.
     Controllers run in a Windows job object, so they and their workers end with the launcher. At every poll
     (2 s) and once at the end the launcher re-hashes the E5 code; on a difference no further job starts,
     running jobs are stopped with their workers and the attempt is recorded as interrupted
     (code_changed_during_run). At every poll it also lists the other revision processes on the host and
     records them with the host-wide peak. There is no retry. A job that fails keeps its records; the
     analysis gives every planned pair a final state. Child processes inherit PYTHONDONTWRITEBYTECODE=1;
     every other PYTHON* variable is removed. Each job runs in a new, empty working folder, so a stray file is
     visible;
  6. writes REVPRIV/E5/execution_private.json and results/revision_2026_12/E5/run_record.json.

Close-out (Sections 0.4 and 4). If a launcher ended without writing its run record (host restart, power loss,
closed console), --close-out [--attempt first|technical_retry_<n>] takes the attempt lock (so it refuses while
a launcher runs), refuses while any process still names the attempt's folders, starts no worker and writes
the run record of that attempt from its plan, run metadata, attempt starts and ledgers, marked interrupted.
It refuses, writing nothing, when the attempt has no run metadata.

Technical retry (Section 1.5 item 2). After an interruption caused by an infrastructure failure unrelated to
the units, --technical-retry "<reason>" runs, with identical inputs, code and configuration (the plan record
and partner map built now must equal the first attempt's byte for byte, and the E5 code must equal the first
attempt's SHA-256 values), every controller that has a planned pair, or SPV unit, without a ledger record in
all earlier attempts, into results/revision_2026_12/E5/technical_retry_<n>/ and REVPRIV/E5/technical_retry_<n>/.
It refuses unless every earlier attempt has its run record. Earlier attempts are kept unchanged; the analysis
takes a pair's first-attempt record where one exists and otherwise the retry's record, labelled.

Public, path-free outputs: results/revision_2026_12/E5/ (preflight.json, partner_map.json, plan.json,
run_metadata.json, <engine>/<perturbation>/, spv/, run_record.json). Private outputs: REVPRIV/E5/ (attempt
lock, refused starts, harness logs and native vectors per engine x perturbation, SPV records, saved .mha files,
controller output, execution record with paths).

    python -I -B -X utf8 scripts/revision_2026_12/run_e5.py --print-amendment
    python -I -B -X utf8 scripts/revision_2026_12/run_e5.py --roots <REVPRIV/roots.json>
    python -I -B -X utf8 scripts/revision_2026_12/run_e5.py --roots <REVPRIV/roots.json> --close-out [--attempt A]
    python -I -B -X utf8 scripts/revision_2026_12/run_e5.py --roots <REVPRIV/roots.json> --technical-retry "<reason>"

During the run nothing in this repository may be edited, committed, stashed or cleaned. This module uses the
standard library only.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e5_common as common  # noqa: E402
from e5_common import ENGINES, EXPERIMENT, LABEL, PERTURBATIONS, ROOT  # noqa: E402

PLAN_SCHEMA = 'radaccord-revision-e5-plan-1'
E5_FILES = [HERE/'run_e5.py', HERE/'e5_common.py', HERE/'e5_spv.py', HERE/'analysis'/'e5_analysis.py',
            HERE/'selftest_e5.py', HERE/'revision_harness.py', HERE/'preflight.py']
PREFLIGHT_ENVIRONMENTS = ['ENV_PYR', 'ENV_MIRP_B', 'ENV_TOOLS']
FROZEN = {'coverage_plan': 'protocol/prospective_operational/coverage_plan.json',
          'coverage_freeze': 'protocol/prospective_operational/coverage_freeze.json',
          'planned_slots_pyradiomics': 'results/prospective_coverage/pyradiomics/planned_slots.json',
          'planned_slots_mirp': 'results/prospective_coverage/mirp/planned_slots.json'}
MANIFEST_LABEL = 'PRIV/cropped_inputs.json (frozen private manifest, read only)'
JOB_ORDER_RULE = ('MIRP controllers P0-P6 first (longest), then the PyRadiomics SPV controller, then the '
                  'PyRadiomics controllers P0-P7; a job starts when fewer than 6 jobs are running; each job runs '
                  'one worker at a time, so at most 6 workers run concurrently')
# Command-line markers of the protocol's launchers and workers (Section 1.5 item 5, host-wide reading).
REVISION_PROCESS_MARKERS = ('revision_2026_12', 'run_operational_benchmark.py', 'run_native_study.py',
                            'run_sampling_study.py', 'reproduce_mirp_nifti_regression.py', 'prepare_clinical_crops.py')
CODE_CHANGED = 'code_changed_during_run'
ANALYSIS_RULES = {
    'int_verdict': 'status of the feature-input checkpoint in the audited arm (PyRadiomics feature_input:original; '
                   'MIRP original_feature_input), aggregated over its entries as radaccord.evidence.overall_status; '
                   'F when the pair did not complete',
    'spv_verdict': {'pyradiomics': 'e5_spv.py unit of the slot (identity: input files; resampled: externalised '
                                   'resampling, used only if the externalised-route gate passed, else G), computed '
                                   'once per slot x workflow and used for every perturbation, because the '
                                   'perturbations act inside the extractor after loadImage',
                    'mirp': 'status of original_image_export_after_extraction (the standalone check of the native '
                            'export after extraction) in the audited arm of the same pair; F when the pair did not '
                            'complete'},
    'active': 'the perturbed argument differs from the unperturbed one in an array element or geometry field in '
              'both arms (revision_perturbation arms, determined independently of RadAccord); arms that disagree '
              'are listed and not counted as active',
    'denominator': 'per cell, the active pairs plus every pair of P1a-P7 that did not complete and whose activity '
                   'was not observed (it failed before the injection point, timed out, was started without a record '
                   'or was never started), counted as INT = F and flagged activity_not_observed (Sections 0.4 and '
                   '10.3: failures stay in the denominator); observed-inactive, arm-inconsistent (listed) and '
                   'not_constructible pairs are outside it; the recorded-active-only figures are reported alongside',
    'p0_gate': 'every P0 slot must reproduce the frozen ledger record in every field E0 compares and in the full '
               'record (durations, memory and revision-only fields excluded), its native vectors must equal the E0b '
               'vectors in both arms, and the hooks must be inactive at every call; the status of each slot is '
               'reproduced, not_reproduced (completed but different), p0_failed (record without completion) or '
               'p0_absent (no record); the perturbation pairs of a slot whose P0 is not reproduced are listed and '
               'excluded from the primary cross-tabulation, the feature impact and the P7 endpoint, and a '
               'sensitivity cross-tabulation including them is reported; each engine\'s gate status (n/72) is '
               'printed in T-E5.1',
    'primary': 'among the denominator pairs of slots that passed the P0 gate, per engine x workflow x perturbation: '
               'SPV x INT cross-tabulation (S/V/I/U; F no verdict; G resampled SPV gate failed); the proportion '
               'detected only by interception = (INT V and SPV not V) / denominator (Section 10.5), broken down '
               'into SPV S, I or U and SPV without a verdict (F, G); INT decidability rate = (S + V) / (S + V + I '
               '+ U), with (S + V) / denominator alongside',
    'feature_impact': '|f_pert - f_P0| / IQR_f (audited-arm values of the same slot) for every completed pair of a '
                      'slot whose P0 passed the gate, whatever its activity (activity kept per pair; active pairs '
                      'summarised separately); IQR over the usable E0b spread units of the collection x engine x '
                      'workflow group, numpy.percentile method linear, a group with other than 12 units flagged; '
                      'fraction of features with impact > 0.10; zero or non-computable IQR and nonfinite f_P0 '
                      'excluded and listed; a nonfinite or missing f_pert with finite f_P0 counts as above 0.10',
    'p7': 'shape-dispatch verdict of the P7 pairs over the same denominator and the impact on shape features (and '
          'on the other features) over every completed P7 pair',
    'expected_structure': 'the PyRadiomics resampled tie slots are those of the frozen ledger whose '
                          'feature_input:original is unavailable with reason roi_crop_depends_on_ambiguous_membership '
                          '(33 expected); per perturbation the completed resampled pairs with INT = U are compared '
                          'with that set, slot by slot',
    'attempts': 'a pair takes the record of the first attempt where one exists, otherwise that of the earliest '
                'technical retry that has one (labelled); a ledger line cut short at the end is reported and its '
                'pair is started_without_record'}
# Interpretations bound before execution (Sections 0.4 and 14): what the frozen text leaves open and the stricter
# readings E5 applies. Their SHA-256 is bound in the plan, and the launcher starts only if DEVIATIONS.md records it.
E5_INTERPRETATIONS = (
    {'id': 'E5-I01', 'sections': '10.3, 10.5, 0.4', 'rule': 'Denominator of the primary endpoint and of the P7 '
     'endpoint: ' + ANALYSIS_RULES['denominator'] + '.'},
    {'id': 'E5-I02', 'sections': '10.5', 'rule': 'Proportion detected only by interception: (INT = V and SPV != V) '
     '/ denominator, the definition of Section 10.5, is the headline; it is broken down into SPV S, I or U and SPV '
     'without a verdict (F: the unit or pair did not complete; G: the PyRadiomics externalised-route gate failed). '
     'The INT decidability rate is (S + V) / (S + V + I + U); (S + V) / denominator is reported alongside.'},
    {'id': 'E5-I03', 'sections': '10.3, 5, 5.1, 0.4', 'rule': 'P0 gate, stricter reading of "reproduce the '
     'frozen/E0 digests and states": ' + ANALYSIS_RULES['p0_gate'] + '.'},
    {'id': 'E5-I04', 'sections': '10.5', 'rule': 'Secondary endpoint: ' + ANALYSIS_RULES['feature_impact'] + '.'},
    {'id': 'E5-I05', 'sections': '10.5', 'rule': 'Expected structure: ' + ANALYSIS_RULES['expected_structure']
     + '.'},
    {'id': 'E5-I06', 'sections': '10.4', 'rule': 'SPV: ' + ANALYSIS_RULES['spv_verdict']['pyradiomics'] + '; the '
     'loaded-input and shape-dispatch evidence of every PyRadiomics pair is compared with P0 and every difference '
     'is listed. MIRP: ' + ANALYSIS_RULES['spv_verdict']['mirp'] + '.'},
    {'id': 'E5-I07', 'sections': '1.5 item 5', 'rule': 'The limit of 6 concurrent workers is read as host-wide: E5 '
     'starts only when no other revision launcher or worker runs on the host, and other revision processes seen '
     'during the run are recorded with the host-wide peak (E5 jobs plus other revision processes).'},
    {'id': 'E5-I08', 'sections': '1.4, 1.5 items 1, 2 and 6, 4, 0.4', 'rule': 'Execution: every launch check runs '
     'before anything is written; a refused start is recorded under REVPRIV/E5/refused_starts/ and does not block '
     'the first attempt; the launcher holds REVPRIV/E5/attempt.lock until its run record is written; controllers '
     'run in a Windows job object; the E5 code is re-hashed at every poll and at the end, and on a difference no '
     'further job starts, running jobs are stopped and the attempt is interrupted (code_changed_during_run); each '
     'SPV worker compares its code with the controller\'s; --close-out writes the run record of an attempt whose '
     'launcher ended without one; --technical-retry "<reason>" runs, with the byte-identical plan, code and '
     'configuration, the controllers with planned pairs or units without a record into E5/technical_retry_<n>/ '
     '(public) and REVPRIV/E5/technical_retry_<n>/ (private), only after every earlier attempt has its run record; '
     + ANALYSIS_RULES['attempts'] + '.'},
    {'id': 'E5-I09', 'sections': '12, 1.3, 1.4', 'rule': 'The analysis runs only in ENV_TOOLS with the inventory of '
     'the freeze, only after every attempt has its run record, with its code (analysis/e5_analysis.py and '
     'e5_common.py) equal to the SHA-256 values of the first attempt\'s run record unless a DEVIATIONS.md entry '
     'is named, with the E0b gate record equal to the SHA-256 recorded at launch and each E0b ledger equal to the '
     'SHA-256 in that gate record; it writes into a new folder results/revision_2026_12/E5/analysis/.'},
    {'id': 'E5-I10', 'sections': '13 item 1, 0.2', 'rule': 'Labels: every E5 record written by the launcher, the '
     'SPV module and the analysis carries the Section 0.2 label; the harness ledgers (unchanged harness) and the '
     'flat partner map (the format the harness reads) rely on results/revision_2026_12/README.md, which receives '
     'an E5 row when the E5 results are committed.'},
)


def now():
    return datetime.now(timezone.utc).isoformat()


def interpretations_sha256():
    """SHA-256 of the canonical JSON of E5_INTERPRETATIONS (bound in the plan and recorded in DEVIATIONS.md)."""
    text = json.dumps(list(E5_INTERPRETATIONS), sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return common.sha256_bytes(text.encode('utf-8'))


# ------------------------------------------------------------------ pre-execution amendment (Sections 0.4 and 14)

def deviations_text():
    path = common.PROTOCOL_DIR/'DEVIATIONS.md'
    return path.read_text(encoding='utf-8') if path.is_file() else ''


def amendment_recorded(text):
    return interpretations_sha256() in (text or '')


def next_entry_number(text):
    numbers = [int(value) for value in re.findall(r'^### D(\d+):', text or '', re.MULTILINE)]
    return max(numbers, default=0)+1


def amendment_entry(text, utc=None):
    """The DEVIATIONS.md entry (format of that file) recording the E5 interpretations before execution; path-free."""
    stamp = utc or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    lines = [f'### D{next_entry_number(text)}: E5 pre-execution amendment: interpretations bound before execution',
             f'- UTC time: {stamp}',
             '- Outcome of the affected arm seen before the change: no. E5 had not been executed; no E5 pair, SPV unit '
             'or analysis had been run on study data.',
             '- Reason: Section 10 leaves the following open, or E5 applies a stricter reading than its literal text. '
             'They are fixed before execution as a versioned amendment (Section 14). Each E5 plan binds them in '
             f'interpretations with SHA-256 {interpretations_sha256()} (canonical JSON of the list below, '
             'run_e5.E5_INTERPRETATIONS); the launcher refuses to start unless this file records that SHA-256.']
    for entry in E5_INTERPRETATIONS:
        lines.append(f"  - {entry['id']} (Section {entry['sections']}): {entry['rule']}")
    lines += ['- Changed files: none of the protocol files; the interpretations are implemented in '
              'scripts/revision_2026_12/run_e5.py, e5_common.py, e5_spv.py and analysis/e5_analysis.py, committed '
              'before E5 starts (Section 1.4), whose SHA-256 values the E5 run record lists.',
              '- Results affected: E5 (T-E5.1 to T-E5.3); no other experiment.']
    entry_text = '\n'.join(lines)+'\n'
    if not common.path_free(entry_text):
        raise ValueError('The amendment entry must be path-free.')
    return entry_text


def amendment_refusal(text):
    if amendment_recorded(text):
        return None
    return ('DEVIATIONS.md does not record the E5 pre-execution amendment (interpretations SHA-256 '
            f'{interpretations_sha256()}); print it with --print-amendment, append it to DEVIATIONS.md, commit it, and '
            'push it before launching for a public timestamp')


# ------------------------------------------------------------------ frozen references

def protocol_twin():
    """The JSON twin of the protocol; its SHA-256 must equal the value bound in the revision freeze."""
    freeze = json.loads((common.PROTOCOL_DIR/'revision_freeze.json').read_text(encoding='utf-8'))
    relative = 'protocol/revision_2026-12/revision_protocol.json'
    if common.sha256_file(ROOT/relative) != freeze['protocol_files_sha256'][relative]:
        raise SystemExit('The protocol twin differs from the revision freeze.')
    return json.loads((ROOT/relative).read_text(encoding='utf-8'))


def appendix_c1(twin):
    groups = twin['appendix_C_input_hashes']['C.1_frozen_repository_files']['groups']
    return {entry['path']: entry['sha256'] for group in groups.values() for entry in group['files']}


def e0_gate(roots):
    """Section 4, step 6: E0 passed for each engine (freeze record: PASS, 144/144, record SHA-256 bound)."""
    freeze = json.loads((common.PROTOCOL_DIR/'revision_freeze.json').read_text(encoding='utf-8'))
    record = freeze['e0_record']
    path = Path(roots['roots']['REVPRIV'])/'replay'/'replay_gate.json'
    checks = {'verdict_pass': record.get('verdict') == 'PASS',
              'slots_144_of_144': record.get('slots_passing_all_checks') == 144 and record.get('slots_total') == 144,
              'record_sha256_equals_freeze': path.is_file() and common.sha256_file(path) == record.get('sha256')}
    return {'record': 'REVPRIV/replay/replay_gate.json', 'sha256': record.get('sha256'), 'checks': checks,
            'passed': all(checks.values())}


def e0b_gate_summary():
    """Spread units of the feature-impact endpoint (Section 5.1); its SHA-256 is recorded here and re-checked by the
    analysis."""
    path = ROOT/'results'/'revision_2026_12'/'E0b'/'gate.json'
    if not path.is_file():
        return {'available': False}
    gate = json.loads(path.read_text(encoding='utf-8'))
    return {'available': True, 'sha256': common.sha256_file(path), 'slots_total': gate.get('slots_total'),
            'protocol_gate_pass': gate.get('protocol_gate_pass'), 'usable_spread_units': gate.get('usable_spread_units'),
            'per_engine': {engine: {key: value.get(key) for key in ('protocol_gate_pass', 'usable_spread_units',
                                                                    'e0b_cases_sha256')}
                           for engine, value in gate.get('engines', {}).items()}}


# ------------------------------------------------------------------ attempts, lock and refused starts

def attempt_evidence(public, private):
    """What shows that an E5 attempt began: a public E5 folder, or any private entry other than the attempt lock and
    the refused-start records."""
    evidence = []
    if Path(public).exists():
        evidence.append('public E5 folder')
    if Path(private).is_dir():
        evidence += sorted(path.name for path in Path(private).iterdir() if path.name not in common.PRIVATE_ROOT_ENTRIES)
    elif Path(private).exists():
        evidence.append('private E5 path is not a folder')
    return evidence


def refuse_existing(public_base, private_base):
    evidence = attempt_evidence(public_base, private_base)
    if evidence:
        raise SystemExit('An E5 attempt already exists (' + ', '.join(evidence[:5]) + '); E5 is never re-run over a '
                         'first attempt (use --close-out, or --technical-retry after an infrastructure failure).')


class AttemptLock:
    """An exclusive lock on REVPRIV/E5/attempt.lock. A launcher (first attempt or technical retry) holds it from
    before its checks until its run record is written; --close-out takes it before reading anything. The operating
    system releases the lock when the holding process ends, also on a hard termination, so a close-out never runs
    beside a live launcher and two launchers never run at once."""

    def __init__(self, folder):
        self.path = Path(folder)/'attempt.lock'
        self.handle = None

    def acquire(self, create_folder=True):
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


def record_refusal(private_root, kind, problems, public_preflight=None, private_preflight=None, extra=None):
    """A refused start: its record goes to REVPRIV/E5/refused_starts/<UTC time>/ and nowhere else."""
    folder = Path(private_root)/'refused_starts'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    common.write_json(folder/'refusal.json', {'schema': 'radaccord-revision-e5-refused-start-1', 'experiment': EXPERIMENT,
                                              'label': LABEL, 'kind': kind, 'utc': now(), 'problems': problems,
                                              **(extra or {})})
    if public_preflight is not None:
        common.write_json(folder/'preflight.json', public_preflight)
    if private_preflight is not None:
        common.write_json(folder/'preflight_private.json', private_preflight)
    return folder


# ------------------------------------------------------------------ host processes (Section 1.5 item 5)

def python_processes():
    """[{pid, parent, command}] of every Python process on the host (Windows API: process snapshot and
    ProcessCommandLineInformation); None if the listing is unavailable."""
    if sys.platform != 'win32':
        return None
    try:
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        ntdll = ctypes.WinDLL('ntdll')

        class Entry(ctypes.Structure):
            _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ProcessID', wintypes.DWORD),
                        ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', wintypes.DWORD),
                        ('cntThreads', wintypes.DWORD), ('th32ParentProcessID', wintypes.DWORD),
                        ('pcPriClassBase', ctypes.c_long), ('dwFlags', wintypes.DWORD),
                        ('szExeFile', ctypes.c_wchar*260)]

        class UnicodeString(ctypes.Structure):
            _fields_ = [('Length', wintypes.USHORT), ('MaximumLength', wintypes.USHORT), ('Buffer', ctypes.c_void_p)]

        kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
        kernel.Process32FirstW.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
        kernel.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        ntdll.NtQueryInformationProcess.restype = ctypes.c_long
        ntdll.NtQueryInformationProcess.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.ULONG,
                                                    ctypes.POINTER(wintypes.ULONG))
        snapshot = kernel.CreateToolhelp32Snapshot(0x2, 0)
        if not snapshot or snapshot == wintypes.HANDLE(-1).value:
            return None
        entries = []
        try:
            entry = Entry()
            entry.dwSize = ctypes.sizeof(Entry)
            found = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
            while found:
                entries.append((entry.th32ProcessID, entry.th32ParentProcessID, entry.szExeFile))
                found = kernel.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            kernel.CloseHandle(snapshot)
        processes = []
        for pid, parent, name in entries:
            if not name.lower().startswith('python'):
                continue
            command = None
            handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if handle:
                try:
                    size = wintypes.ULONG(0)
                    ntdll.NtQueryInformationProcess(handle, 60, None, 0, ctypes.byref(size))
                    if size.value:
                        buffer = ctypes.create_string_buffer(size.value)
                        if ntdll.NtQueryInformationProcess(handle, 60, buffer, size, ctypes.byref(size)) == 0:
                            text = UnicodeString.from_buffer(buffer)
                            command = ctypes.wstring_at(text.Buffer, text.Length//2) if text.Buffer else ''
                finally:
                    kernel.CloseHandle(handle)
            processes.append({'pid': int(pid), 'parent': int(parent), 'command': command})
        return processes
    except (OSError, AttributeError, ValueError):
        return None


def script_name(command):
    """The name of the first .py file on a command line (path-free), or 'python'."""
    for token in re.findall(r'"[^"]*"|\S+', command or ''):
        token = token.strip('"')
        if token.lower().endswith('.py'):
            return re.split(r'[\\/]', token)[-1]
    return 'python'


def other_revision_processes(listing=None, own_pid=None, markers=REVISION_PROCESS_MARKERS):
    """Revision launchers and workers on the host other than this process, its descendants and the interpreter
    redirectors it was started through (ancestors with the same command line); None if the listing is unavailable.
    A process whose command line cannot be read counts as a revision process (stricter reading)."""
    processes = python_processes() if listing is None else listing
    if processes is None:
        return None
    own = os.getpid() if own_pid is None else own_pid
    by_pid = {item['pid']: item for item in processes}
    children = {}
    for item in processes:
        children.setdefault(item['parent'], []).append(item['pid'])
    excluded, stack = set(), [own]
    while stack:
        pid = stack.pop()
        if pid not in excluded:
            excluded.add(pid)
            stack += children.get(pid, [])
    command, parent, seen = (by_pid.get(own) or {}).get('command'), (by_pid.get(own) or {}).get('parent'), set()
    while command is not None and parent in by_pid and parent not in seen and by_pid[parent]['command'] == command:
        seen.add(parent)
        excluded.add(parent)
        parent = by_pid[parent]['parent']
    others = []
    for item in processes:
        if item['pid'] in excluded:
            continue
        text = (item['command'] or '').lower()
        if item['command'] is None or any(marker.lower() in text for marker in markers):
            others.append({'pid': item['pid'], 'script': script_name(item['command']) if item['command'] is not None
                           else 'command line not readable'})
    return others


def processes_naming(folders, listing=None, own_pid=None):
    """Live processes (other than this process tree) whose command line names one of the folders."""
    processes = python_processes() if listing is None else listing
    if processes is None:
        return None
    names = [str(Path(folder)).lower() for folder in folders]
    own = os.getpid() if own_pid is None else own_pid
    return [{'pid': item['pid'], 'script': script_name(item['command'])} for item in processes
            if item['pid'] != own and item['command'] is not None and any(name in item['command'].lower()
                                                                          for name in names)]


# ------------------------------------------------------------------ launch checks

def check_plan(plan):
    """The launcher's own conditions on the coverage plan (the harness validates it in full)."""
    problems = []
    if plan.get('schema_version') != 'operational-benchmark-1' or plan.get('mode') != 'coverage' or \
            plan.get('repeats') != 1 or plan.get('warmup_pairs_per_worker') != 0 or plan.get('native_threads') != 1:
        problems.append('not a one-pair coverage plan with one native thread')
    if plan.get('timeout_seconds_per_pair') != common.TIMEOUT_SECONDS_PER_PAIR:
        problems.append('per-pair timeout differs from the frozen 300 s')
    if any(item.get('kind') != 'image' for item in plan.get('inputs', [])):
        problems.append('every input must be an image input with frozen file hashes')
    for engine in ENGINES:
        if not common.planned_slots(plan, engine):
            problems.append(f'no {engine} slot')
    if problems:
        raise SystemExit('The coverage plan is unsuitable for E5: '+'; '.join(problems)+'.')


def input_checks(settings, plan):
    """SHA-256 of the plan, freeze and private manifest; frozen references where they are given."""
    plan_sha, freeze_sha = common.sha256_file(settings['plan']), common.sha256_file(settings['freeze'])
    manifest_sha = common.sha256_file(settings['manifest'])
    freeze = json.loads(Path(settings['freeze']).read_text(encoding='utf-8'))
    checks = {'freeze_binds_plan': freeze.get('plan_sha256') == plan_sha,
              'freeze_binds_private_manifest': freeze.get('private_inputs_sha256') == manifest_sha}
    expected = settings.get('expected_hashes') or {}
    if 'plan' in expected:
        checks['plan_equals_appendix_c1'] = plan_sha == expected['plan']
    if 'freeze' in expected:
        checks['freeze_equals_appendix_c1'] = freeze_sha == expected['freeze']
    provenance = plan.get('provenance', {}).get('private_manifest_sha256')
    if provenance is not None:
        checks['private_manifest_equals_plan_provenance'] = manifest_sha == provenance
    if not all(checks.values()):
        raise SystemExit('A frozen E5 input differs from its recorded SHA-256: '+json.dumps(checks))
    return {'plan_sha256': plan_sha, 'freeze_sha256': freeze_sha, 'private_manifest_sha256': manifest_sha,
            'checks': checks}


def slot_lists(settings, plan):
    """planned_slots per engine; equal to the frozen planned_slots.json where that reference is given."""
    lists, checks = {}, {}
    for engine in ENGINES:
        lists[engine] = common.planned_slots(plan, engine)
        reference = (settings.get('frozen_planned_slots') or {}).get(engine)
        if reference is not None:
            path, expected = reference
            frozen = json.loads(Path(path).read_text(encoding='utf-8'))
            checks[engine] = {'frozen_file_sha256_expected': common.sha256_file(path) == expected,
                              'slots_equal_frozen': frozen == lists[engine]}
    if not all(value for check in checks.values() for value in check.values()):
        raise SystemExit('The E5 slot list differs from the frozen planned slots: '+json.dumps(checks))
    return lists, checks


def partner_map(settings, plan):
    derived = common.next_rank_partners(plan)
    details = {'rule': 'next frozen selection rank within the collection, cyclically (Section 10.3 P5, Appendix B.3)'}
    if settings.get('twin') is not None:
        written = common.appendix_b3_partners(settings['twin'], plan)
        details['equals_appendix_b3'] = written == derived
        if written != derived:
            raise SystemExit('The partner map derived from the frozen ranks differs from Appendix B.3.')
    if set(derived) != {item['id'] for item in plan['inputs']}:
        raise SystemExit('The partner map must name every plan input.')
    return derived, details


def controllers():
    """The 17 harness controllers in launch order (longest first), then the SPV controller."""
    order = [('mirp', p) for p in PERTURBATIONS['mirp']]+[('pyradiomics', 'SPV')]+\
            [('pyradiomics', p) for p in PERTURBATIONS['pyradiomics']]
    return order


def plan_record(settings, plan, inputs, slots, partners, partner_details, partner_sha):
    harness_path = HERE/'revision_harness.py'
    definitions = common.harness_constants({'PERTURBATION_DEFINITIONS', 'PERTURBATIONS'}, harness_path)
    for engine, identifiers in PERTURBATIONS.items():
        if not set(identifiers) <= set(definitions['PERTURBATIONS']):
            raise SystemExit('The revision harness does not define every E5 perturbation.')
    pairs, entries = [], []
    order = 0
    for engine, perturbation in controllers():
        order += 1
        if perturbation == 'SPV':
            entries.append({'order': order, 'job': 'pyradiomics_spv', 'kind': 'spv', 'engine': 'pyradiomics',
                            'environment': ENGINES['pyradiomics'], 'module': 'scripts/revision_2026_12/e5_spv.py',
                            'units': len(slots['pyradiomics']), 'public_output': 'spv'})
            continue
        entries.append({'order': order, 'job': f'{engine}_{perturbation}', 'kind': 'harness', 'engine': engine,
                        'environment': ENGINES[engine], 'perturbation': perturbation,
                        'definition': definitions['PERTURBATION_DEFINITIONS'][perturbation],
                        'pairs': len(slots[engine]), 'public_output': f'{engine}/{perturbation}',
                        'partner_map': perturbation == 'P5'})
        for slot in slots[engine]:
            pair = {'engine': engine, 'perturbation': perturbation, 'controller': f'{engine}_{perturbation}',
                    **{key: slot[key] for key in ('slot', 'input_id', 'collection', 'modality', 'workflow',
                                                  'config_sha256', 'order')}}
            if perturbation == 'P5':
                pair['partner_input_id'] = partners[slot['input_id']]
            pairs.append(pair)
    configs = {workflow['id']: workflow['configs'].get('pyradiomics') for workflow in plan['workflows']}
    units = [{'engine': 'pyradiomics', **{key: slot[key] for key in ('slot', 'input_id', 'collection', 'modality',
                                                                     'workflow', 'config_sha256')},
              'route': common.SPV_ROUTES['resampled' if common.is_resampled(configs[slot['workflow']]) else 'identity']}
             for slot in slots['pyradiomics']]
    per_engine = {engine: sum(pair['engine'] == engine for pair in pairs) for engine in ENGINES}
    return {
        'schema': PLAN_SCHEMA, 'protocol_id': common.PROTOCOL_ID, 'experiment': EXPERIMENT, 'label': LABEL,
        'protocol_section': '10',
        'inputs': {'coverage_plan': {'file': settings.get('plan_label', FROZEN['coverage_plan']),
                                     'sha256': inputs['plan_sha256']},
                   'coverage_freeze': {'file': settings.get('freeze_label', FROZEN['coverage_freeze']),
                                       'sha256': inputs['freeze_sha256']},
                   'private_manifest': {'file': settings.get('manifest_label', MANIFEST_LABEL),
                                        'sha256': inputs['private_manifest_sha256']},
                   'partner_map': {'file': 'partner_map.json (this folder)', 'sha256': partner_sha},
                   'harness': {'file': 'scripts/revision_2026_12/revision_harness.py',
                               'sha256': common.sha256_file(harness_path)},
                   'spv_module': {'file': 'scripts/revision_2026_12/e5_spv.py',
                                  'sha256': common.sha256_file(HERE/'e5_spv.py')}},
        'input_checks': inputs['checks'],
        'partners': {**partner_details, 'map': partners},
        'controllers': entries,
        'pairs': pairs,
        'spv_units': units,
        'counts': {'pairs': len(pairs), 'pairs_P0_to_P6': sum(pair['perturbation'] != 'P7' for pair in pairs),
                   'pairs_P7': sum(pair['perturbation'] == 'P7' for pair in pairs), 'pairs_per_engine': per_engine,
                   'spv_units': len(units), 'harness_controllers': sum(entry['kind'] == 'harness' for entry in entries)},
        'execution': {'max_concurrent_jobs': settings.get('max_jobs', common.MAX_CONCURRENT_JOBS),
                      'job_order_rule': JOB_ORDER_RULE, 'timeout_seconds_per_pair': plan['timeout_seconds_per_pair'],
                      'spv_timeout_seconds_per_unit': common.SPV_TIMEOUT_SECONDS, 'native_threads': 1,
                      'retry': 'none (Section 1.5 item 2); a technical retry only after an infrastructure failure, '
                               'labelled separately (--technical-retry)',
                      'mode': 'coverage, one direct-versus-observed pair per slot',
                      'host_wide_worker_limit': 'E5 starts only when no other revision process runs on the host'},
        'final_states': list(common.FINAL_STATES),
        'analysis_rules': ANALYSIS_RULES,
        'interpretations': list(E5_INTERPRETATIONS), 'interpretations_sha256': interpretations_sha256()}


def relative_name(path):
    path = Path(path).resolve()
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.name


def code_hashes(files):
    """SHA-256 of each watched file now (None if it cannot be read), keyed by its repository path."""
    hashes = {}
    for path in files:
        try:
            hashes[relative_name(path)] = common.sha256_file(path)
        except OSError:
            hashes[relative_name(path)] = None
    return hashes


def code_watch(settings):
    """The E5 code watched during the run. With a preflight record, the files on disk must equal the committed
    SHA-256 values it lists; otherwise (self-test) the values at the start are watched."""
    files = [Path(path) for path in settings.get('watch_files', E5_FILES)]
    current = code_hashes(files)
    committed = ((settings.get('preflight') or {}).get('public') or {}).get('code_files_sha256')
    if committed is not None:
        differing = sorted(name for name, value in current.items() if committed.get(name) != value)
        if differing:
            raise SystemExit('E5 code on disk differs from the committed files of the preflight record: '
                             + ', '.join(differing))
    expected = settings.get('expected_code') or current
    differing = sorted(name for name, value in current.items() if expected.get(name) != value)
    if differing:
        raise SystemExit('E5 code on disk differs from the expected SHA-256 values: ' + ', '.join(differing))
    return {'files': files, 'expected': current}


def host_check_at_start(settings):
    """Section 1.5 item 5, host-wide reading: no other revision process may run when E5 starts."""
    host = settings.get('host_processes', other_revision_processes)
    others = host()
    if others is None:
        raise SystemExit('The host process listing is unavailable; E5 starts only when it can confirm that no other '
                         'revision process runs.')
    if others:
        raise SystemExit('Other revision processes are running on the host (' + ', '.join(
            sorted({item['script'] for item in others})) + '); E5 starts only when none runs (Section 1.5 item 5).')
    return others


def prepare(settings):
    """Every launch check, in memory; returns what the launch writes and runs. Raises SystemExit on a refusal and
    writes nothing."""
    plan = json.loads(Path(settings['plan']).read_text(encoding='utf-8'))
    check_plan(plan)
    inputs = input_checks(settings, plan)
    slots, slot_checks = slot_lists(settings, plan)
    partners, partner_details = partner_map(settings, plan)
    partner_bytes = common.json_bytes(partners)
    partner_sha = common.sha256_bytes(partner_bytes)
    record = plan_record(settings, plan, inputs, slots, partners, partner_details, partner_sha)
    record['slot_list_checks'] = slot_checks
    plan_bytes = common.json_bytes(record)
    watch = code_watch(settings)
    host = host_check_at_start(settings)
    return {'plan': plan, 'record': record, 'plan_bytes': plan_bytes, 'plan_sha256': common.sha256_bytes(plan_bytes),
            'partner_bytes': partner_bytes, 'partner_sha256': partner_sha, 'slots': slots, 'watch': watch,
            'host_at_start': host}


# ------------------------------------------------------------------ jobs

def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    return environment


def build_jobs(settings, partner_path, only=None):
    public, private = Path(settings['public_base']), Path(settings['private_base'])
    harness, spv = HERE/'revision_harness.py', HERE/'e5_spv.py'
    common_args = ['--plan', str(settings['plan']), '--freeze', str(settings['freeze']),
                   '--private-inputs', str(settings['manifest'])]
    if settings.get('revision_freeze') is not None:
        common_args += ['--revision-freeze', str(settings['revision_freeze'])]
    jobs = []
    for engine, perturbation in controllers():
        interpreter = str(settings['environments'][engine])
        if perturbation == 'SPV':
            name = 'pyradiomics_spv'
            command = [interpreter, '-I', '-X', 'utf8', '-B', str(spv), *common_args,
                       '--output', str(public/'spv'), '--private-dir', str(private/'spv')]
            kind = 'spv'
        else:
            name = f'{engine}_{perturbation}'
            command = [interpreter, '-I', '-X', 'utf8', '-B', str(harness), '--engine', engine, *common_args,
                       '--output', str(public/engine/perturbation),
                       '--private-log-dir', str(private/'logs_private'/engine/perturbation),
                       '--vector-dir', str(private/'vectors'/engine/perturbation), '--perturbation', perturbation]
            if perturbation == 'P5':
                command += ['--partner-map', str(partner_path)]
            kind = 'harness'
        if only is not None and name not in only:
            continue
        jobs.append({'name': name, 'kind': kind, 'engine': engine,
                     'perturbation': None if kind == 'spv' else perturbation,
                     'environment': ENGINES[engine], 'command': command, 'cwd': private/'run_cwd'/name,
                     'stdout': private/'controller_output'/f'{name}.txt'})
    return jobs


def shared_parents(settings, jobs):
    """Create the common parents of the controllers' new output folders (Section 1.5 item 5 runs several
    controllers at once). Each controller requires only its own leaf folder to be new; resolving that leaf while
    another controller creates the missing parent can leave the long-path prefix on the resolved path, which the
    harness's location rule then refuses."""
    public, private = Path(settings['public_base']), Path(settings['private_base'])
    engines = sorted({job['engine'] for job in jobs if job['kind'] == 'harness'})
    created = []
    for folder in [public/engine for engine in engines]+[private/name/engine for name in ('logs_private', 'vectors')
                                                         for engine in engines]:
        folder.mkdir(parents=True, exist_ok=True)
        created.append(folder)
    return created


class ControllerJob:
    """A Windows job object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE: every controller and its workers end when the
    launcher ends, including on TerminateProcess or a closed console, so no orphaned controller keeps writing.
    A controller is created suspended, assigned to the job and only then resumed, so that a process it starts at
    once (the interpreter redirector of a virtual environment starts the base interpreter) is always in the job."""

    CREATE_SUSPENDED = 0x00000004

    def __init__(self):
        self.handle, self.kernel, self.ntdll, self.assigned, self.errors = None, None, None, 0, []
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

            ntdll = ctypes.WinDLL('ntdll')
            ntdll.NtResumeProcess.restype = ctypes.c_long
            ntdll.NtResumeProcess.argtypes = (wintypes.HANDLE,)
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
            self.handle, self.kernel, self.ntdll = handle, kernel, ntdll
        except (OSError, AttributeError, ValueError) as error:
            self.errors.append(type(error).__name__)

    def creationflags(self):
        """Create controllers suspended only when they can be assigned and resumed."""
        return self.CREATE_SUSPENDED if self.handle is not None else 0

    def assign(self, process):
        """Assign a process created with creationflags() to the job, then resume it. Returns whether it was
        assigned; a process that cannot be resumed is stopped and reported (OSError)."""
        if self.handle is None:
            return False
        assigned = bool(self.kernel.AssignProcessToJobObject(self.handle, int(process._handle)))
        if assigned:
            self.assigned += 1
        else:
            self.errors.append('AssignProcessToJobObject')
        if self.ntdll.NtResumeProcess(int(process._handle)) != 0:
            self.errors.append('NtResumeProcess')
            process.kill()
            process.wait()
            raise OSError('A controller created suspended could not be resumed.')
        return assigned

    def close(self):
        if self.handle is not None:
            self.kernel.CloseHandle(self.handle)
            self.handle = None

    def record(self):
        return {'kill_on_launcher_exit': self.handle is not None, 'controllers_assigned': self.assigned,
                'errors': self.errors[:20]}


def terminate_tree(process):
    """Stop a job and its worker processes."""
    if process.poll() is not None:
        return
    if sys.platform == 'win32':
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(process.pid)], capture_output=True, check=False)
    else:
        process.kill()
    process.wait()


def run_jobs(jobs, max_jobs, poll_seconds=2.0, watch=None, host=None, job_object=None):
    """Start jobs in order while fewer than max_jobs run; no retry.

    watch: {'files', 'expected'}: the E5 code, re-hashed before every start round and once at the end; on a
    difference no further job starts and the running jobs are stopped with their workers. host: a function
    returning the other revision processes, sampled at every poll. Returns (jobs, interrupted, monitor). If the
    launcher itself is interrupted or fails, the running jobs are stopped with their workers, the jobs not yet
    started are marked, and the records are still written.
    """
    environment = child_environment()
    pending, running, interrupted = list(jobs), [], False
    code = {'checks': 0, 'unchanged': True, 'first_change': None, 'watched_files': None}
    hosts = {'samples': 0, 'unavailable_samples': 0, 'other_revision_processes_seen': {}, 'host_wide_peak': 0}

    def code_unchanged():
        if watch is None:
            return True
        current = code_hashes(watch['files'])
        code['checks'] += 1
        code['watched_files'] = sorted(current)
        changed = sorted(name for name, value in current.items() if watch['expected'].get(name) != value)
        if changed and code['first_change'] is None:
            code.update(unchanged=False, first_change={'utc': now(), 'files': changed})
        return not changed

    def sample_host():
        if host is None:
            return
        others = host()
        hosts['samples'] += 1
        if others is None:
            hosts['unavailable_samples'] += 1
            return
        for item in others:
            hosts['other_revision_processes_seen'].setdefault(str(item['pid']), item['script'])
        hosts['host_wide_peak'] = max(hosts['host_wide_peak'], len(running)+len(others))

    def stop(job, reason):
        terminate_tree(job['process'])
        job.update(exit_code=job['process'].returncode, terminated_by_launcher=True, termination_reason=reason,
                   finished_utc=now(), wall_seconds=time.perf_counter()-job['t0'])
        job['handle'].close()

    try:
        while pending or running:
            if not code_unchanged():
                interrupted = CODE_CHANGED
                for job in running:
                    stop(job, CODE_CHANGED)
                running = []
                for job in pending:
                    job['not_started_reason'] = CODE_CHANGED
                break
            while pending and len(running) < max_jobs:
                job = pending.pop(0)
                running.append(job)
                job['started_utc'], job['t0'] = now(), time.perf_counter()
                job['cwd'].mkdir(parents=True)
                job['stdout'].parent.mkdir(parents=True, exist_ok=True)
                job['handle'] = job['stdout'].open('wb')
                job['process'] = subprocess.Popen(
                    job['command'], cwd=job['cwd'], env=environment, stdout=job['handle'], stderr=subprocess.STDOUT,
                    creationflags=job_object.creationflags() if job_object is not None else 0)
                if job_object is not None:
                    job['job_object_assigned'] = job_object.assign(job['process'])
                print(json.dumps({'started': job['name'], 'running': len(running), 'pending': len(pending)}),
                      flush=True)
            sample_host()
            for job in list(running):
                exit_code = job['process'].poll()
                if exit_code is not None:
                    job.update(exit_code=exit_code, finished_utc=now(), wall_seconds=time.perf_counter()-job['t0'])
                    job['handle'].close()
                    running.remove(job)
                    print(json.dumps({'finished': job['name'], 'exit_code': exit_code,
                                      'wall_seconds': round(job['wall_seconds'], 1)}), flush=True)
            if pending or running:
                time.sleep(poll_seconds)
        if interrupted is False:
            code_unchanged()
    except (KeyboardInterrupt, Exception) as error:
        interrupted = type(error).__name__
        for job in running:
            process = job.get('process')
            if process is None:
                job['start_failed'] = True
            elif process.poll() is None:
                terminate_tree(process)
                job.update(exit_code=process.returncode, terminated_by_launcher=True, termination_reason=interrupted)
            else:
                job['exit_code'] = process.returncode
            job.update(finished_utc=now(), wall_seconds=time.perf_counter()-job['t0'])
            if job.get('handle') is not None:
                job['handle'].close()
    for job in pending:
        job['not_started'] = True
    return jobs, interrupted, {'code': code, 'host': hosts}


def repository_state():
    """Descriptive record of the repository when an attempt ends: git HEAD and the tracked changes under the revision
    code and protocol folders (the run itself is guarded by the re-hash of the E5 code at every poll)."""
    try:
        head = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True,
                              encoding='utf-8', check=True).stdout.strip()
        status = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', '--untracked-files=no', '--',
                                 'scripts/revision_2026_12', 'protocol/revision_2026-12'], capture_output=True,
                                text=True, encoding='utf-8', check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        return {'available': False}
    return {'available': True, 'utc': now(), 'head': head, 'tracked_changes': sorted(line.strip() for line in status)}


def max_concurrency(jobs):
    events = []
    for job in jobs:
        if job.get('t0') is not None and job.get('wall_seconds') is not None:
            events += [(job['t0'], 1), (job['t0']+job['wall_seconds'], -1)]
    level = peak = 0
    for _, step in sorted(events, key=lambda event: (event[0], event[1])):
        level += step
        peak = max(peak, level)
    return peak


def ledger_state(path):
    """(records, truncated final line, damaged) of a ledger; (None, False, False) if it does not exist."""
    if not Path(path).is_file():
        return None, False, False
    try:
        records, info = common.read_ledger(path)
    except ValueError:
        return None, False, True
    return len(records), info['truncated_final_line'], False


def job_summary(public, job, planned):
    """Public summary of one job of an attempt, from the launcher's job record and the files on disk."""
    output = common.job_output(public, job['kind'], job['engine'], job.get('perturbation'))
    records, truncated, damaged = ledger_state(output/'cases.jsonl')
    starts, _, starts_damaged = ledger_state(output/'attempt_starts.jsonl')
    started = (output/common.planned_file(job['kind'])).is_file()
    exit_code = job.get('exit_code')
    return {**{key: job.get(key) for key in ('name', 'kind', 'engine', 'perturbation', 'environment', 'started_utc',
                                             'finished_utc', 'wall_seconds', 'exit_code')},
            'not_started': job.get('not_started', False), 'not_started_reason': job.get('not_started_reason'),
            'start_failed': job.get('start_failed', False),
            'terminated_by_launcher': job.get('terminated_by_launcher', False),
            'termination_reason': job.get('termination_reason'),
            'job_object_assigned': job.get('job_object_assigned'),
            'controller_started': started,
            'startup_failed': exit_code is not None and exit_code != 0 and not started,
            'planned': planned, 'attempt_starts': starts, 'ledger_records': records,
            'ledger_truncated_final_line': truncated, 'ledger_damaged': damaged or starts_damaged,
            'summary_written': (output/'summary.json').is_file()}


def launch(settings, prepared):
    """Write the attempt's records and run its jobs; returns the public run record. The caller holds the lock."""
    public, private = Path(settings['public_base']), Path(settings['private_base'])
    attempt = settings.get('attempt', 'first')
    retry = settings.get('retry')
    public.mkdir(parents=True, exist_ok=False)
    private.mkdir(parents=True, exist_ok=attempt == 'first')
    preflight_record = settings.get('preflight') or {}
    if preflight_record.get('public') is not None:
        common.write_json(public/'preflight.json', preflight_record['public'])
    if preflight_record.get('private') is not None:
        common.write_json(private/'preflight_private.json', preflight_record['private'])
    record = prepared['record']
    if retry is None:
        partner_path = public/'partner_map.json'
        with partner_path.open('xb') as handle:
            handle.write(prepared['partner_bytes'])
        with (public/'plan.json').open('xb') as handle:
            handle.write(prepared['plan_bytes'])
        if common.sha256_file(public/'plan.json') != prepared['plan_sha256'] or \
                common.sha256_file(partner_path) != prepared['partner_sha256']:
            raise SystemExit('The written plan record or partner map differs from the checked one.')
        plan_reference = 'plan.json'
    else:
        partner_path = Path(retry['partner_map_path'])
        common.write_json(public/'retry.json', retry['record'])
        plan_reference = '../plan.json (first attempt)'
    jobs = build_jobs(settings, partner_path, only=None if retry is None else set(retry['jobs']))
    started = now()
    public_preflight = preflight_record.get('public') or {}
    metadata = {'schema': 'radaccord-revision-e5-run-metadata-1', 'protocol_id': common.PROTOCOL_ID,
                'experiment': EXPERIMENT, 'label': LABEL, 'protocol_section': '10', 'attempt': attempt,
                'written_before_first_worker_utc': started, 'plan_record': plan_reference,
                'plan_sha256': prepared['plan_sha256'], 'partner_map': 'partner_map.json (first attempt)',
                'partner_map_sha256': prepared['partner_sha256'],
                'interpretations_sha256': record['interpretations_sha256'],
                'pairs_planned': record['counts']['pairs'], 'spv_units_planned': record['counts']['spv_units'],
                'jobs': [{key: job[key] for key in ('name', 'kind', 'engine', 'perturbation', 'environment')}
                         for job in jobs],
                'max_concurrent_jobs': settings.get('max_jobs', common.MAX_CONCURRENT_JOBS),
                'e0_gate': settings.get('e0_gate'), 'e0b_gate': settings.get('e0b_gate'),
                'code_commit': public_preflight.get('code_commit'), 'preflight_passed': public_preflight.get('passed'),
                'code_watched_sha256': {relative_name(path): prepared['watch']['expected'][relative_name(path)]
                                        for path in prepared['watch']['files']},
                'host_other_revision_processes_at_start': prepared['host_at_start']}
    common.write_json(public/'run_metadata.json', metadata)
    print(json.dumps({'attempt': attempt, 'plan_sha256': prepared['plan_sha256'],
                      'partner_map_sha256': prepared['partner_sha256'], 'jobs': len(jobs)}), flush=True)
    shared_parents(settings, jobs)
    job_object = ControllerJob()
    host = settings.get('host_processes', other_revision_processes)
    try:
        jobs, interrupted, monitor = run_jobs(jobs, settings.get('max_jobs', common.MAX_CONCURRENT_JOBS),
                                              settings.get('poll_seconds', 2.0), watch=prepared['watch'], host=host,
                                              job_object=job_object)
    finally:
        job_record = job_object.record()
        job_object.close()
    stray = {job['name']: sorted(path.relative_to(job['cwd']).as_posix() for path in job['cwd'].rglob('*'))
             for job in jobs if job['cwd'].exists()}
    slots = prepared['slots']
    summary_jobs = [job_summary(public, job, len(slots[job['engine']])) for job in jobs]
    common.write_json(private/'execution_private.json', {
        'schema': 'radaccord-revision-execution-private-1', 'experiment': EXPERIMENT, 'attempt': attempt,
        'jobs': [{**entry, 'command': job['command'], 'cwd': str(job['cwd']), 'stdout': str(job['stdout'])}
                 for entry, job in zip(summary_jobs, jobs)],
        'stray_files_in_working_directories': stray, 'interrupted': interrupted})
    repository = repository_state()
    if public_preflight.get('code_commit') is not None and repository.get('available'):
        repository['head_equals_start'] = repository['head'] == public_preflight['code_commit']
    run_record = {
        'schema': 'radaccord-revision-run-record-1', 'protocol_id': common.PROTOCOL_ID, 'experiment': EXPERIMENT,
        'label': LABEL, 'protocol_section': '10', 'attempt': attempt,
        'revision_freeze_sha256': public_preflight.get('revision_freeze_sha256'),
        'code_commit': public_preflight.get('code_commit'),
        'code_files_sha256': public_preflight.get('code_files_sha256'),
        'deviations_md_sha256_at_start': (public_preflight.get('protocol_files_sha256_now') or {}).get(
            'protocol/revision_2026-12/DEVIATIONS.md'),
        'plan_sha256': prepared['plan_sha256'], 'partner_map_sha256': prepared['partner_sha256'],
        'interpretations_sha256': record['interpretations_sha256'], 'inputs': record['inputs'],
        'concurrency': JOB_ORDER_RULE, 'max_concurrent_jobs_observed': max_concurrency(jobs),
        'jobs': summary_jobs, 'interrupted': interrupted, 'finished_utc': now(),
        'code_unchanged_during_run': monitor['code']['unchanged'], 'code_watch': monitor['code'],
        'repository_at_end': repository,
        'host_check': {'other_revision_processes_at_start': prepared['host_at_start'], 'during_run': monitor['host']},
        'controller_job_object': job_record,
        'controller_startup_failures': [entry['name'] for entry in summary_jobs if entry['startup_failed']],
        'ledgers_with_truncated_final_line': [entry['name'] for entry in summary_jobs
                                              if entry['ledger_truncated_final_line']],
        'ledgers_damaged': [entry['name'] for entry in summary_jobs if entry['ledger_damaged']],
        'stray_files_in_working_directories': sum(len(value) for value in stray.values()),
        'preflight_passed': public_preflight.get('passed')}
    if retry is not None:
        run_record['technical_retry'] = {key: retry['record'][key] for key in ('number', 'reason', 'earlier_attempts')}
    common.write_json(public/'run_record.json', run_record)
    print(json.dumps({'jobs': [{key: entry[key] for key in ('name', 'exit_code', 'ledger_records')}
                               for entry in summary_jobs], 'interrupted': interrupted,
                      'code_unchanged_during_run': monitor['code']['unchanged'],
                      'stray_files': run_record['stray_files_in_working_directories']}, indent=1), flush=True)
    return run_record


def execute(settings, check_new=True):
    """prepare() and launch() for the given settings (first attempt); returns the public run record. Takes the
    attempt lock in settings['private_root'] (default: the private base) unless settings['lock'] is held."""
    public, private = Path(settings['public_base']), Path(settings['private_base'])
    lock = settings.get('lock')
    own_lock = None
    if lock is None:
        own_lock = AttemptLock(settings.get('private_root', private))
        if not own_lock.acquire():
            raise SystemExit('Another E5 launcher or close-out holds the attempt lock; nothing was written.')
    try:
        if check_new:
            refuse_existing(public, private)
        prepared = prepare(settings)
        return launch(settings, prepared)
    finally:
        if own_lock is not None:
            own_lock.release()


# ------------------------------------------------------------------ main: first attempt, close-out, technical retry

def real_settings(roots, public_base, private_base, public_preflight, private_preflight, gate):
    twin = protocol_twin()
    hashes = appendix_c1(twin)
    return {'plan': ROOT/FROZEN['coverage_plan'], 'freeze': ROOT/FROZEN['coverage_freeze'],
            'manifest': Path(roots['roots']['PRIV'])/'cropped_inputs.json',
            'public_base': public_base, 'private_base': private_base,
            'private_root': Path(roots['roots']['REVPRIV'])/EXPERIMENT,
            'environments': {engine: roots['environments'][name] for engine, name in ENGINES.items()},
            'twin': twin, 'expected_hashes': {'plan': hashes[FROZEN['coverage_plan']],
                                              'freeze': hashes[FROZEN['coverage_freeze']]},
            'frozen_planned_slots': {engine: (ROOT/FROZEN[f'planned_slots_{engine}'],
                                              hashes[FROZEN[f'planned_slots_{engine}']]) for engine in ENGINES},
            'max_jobs': common.MAX_CONCURRENT_JOBS, 'poll_seconds': 2.0,
            'preflight': {'public': public_preflight, 'private': private_preflight}, 'e0_gate': gate,
            'e0b_gate': e0b_gate_summary()}


def checked_start(roots, public_base, private_base, kind, extra_checks=None):
    """preflight, the E0 gate, the amendment and every launch check, in memory. Returns (settings, prepared); on a
    refusal records it under REVPRIV/E5/refused_starts/ and raises SystemExit."""
    from preflight import preflight
    private_root = Path(roots['roots']['REVPRIV'])/EXPERIMENT
    passed, public_preflight, private_preflight = preflight(roots['_path'], EXPERIMENT, PREFLIGHT_ENVIRONMENTS,
                                                            required_files=E5_FILES)
    gate = e0_gate(roots)
    public_preflight['e0_gate'] = gate
    print(json.dumps({'preflight_passed': passed, 'checks': public_preflight['checks'], 'e0_gate': gate['checks']},
                     indent=1), flush=True)
    problems = []
    if not passed:
        problems.append('preflight failed')
    if not gate['passed']:
        problems.append('the E0 gate failed')
    refusal = amendment_refusal(deviations_text())
    if refusal is not None:
        problems.append(refusal)
    settings = prepared = None
    try:
        settings = real_settings(roots, public_base, private_base, public_preflight, private_preflight, gate)
        prepared = prepare(settings)
        if extra_checks is not None:
            problems += extra_checks(settings, prepared)
    except SystemExit as error:
        problems.append(str(error))
    except Exception as error:  # noqa: BLE001  (recorded by type; nothing is written to the E5 output folders)
        problems.append(f'launch check failed: {type(error).__name__}')
    if problems:
        folder = record_refusal(private_root, kind, problems, public_preflight, private_preflight)
        raise SystemExit(f'E5 was not started ({len(problems)} problem(s): ' + '; '.join(problems) +
                         f'). The refusal is recorded privately in refused_starts/{folder.name}; nothing was written to '
                         'the E5 output folders.')
    return settings, prepared


def first_attempt(roots):
    public_base = ROOT/'results'/'revision_2026_12'/EXPERIMENT
    private_base = Path(roots['roots']['REVPRIV'])/EXPERIMENT
    refuse_existing(public_base, private_base)
    lock = AttemptLock(private_base)
    if not lock.acquire():
        raise SystemExit('Another E5 launcher or close-out holds REVPRIV/E5/attempt.lock; nothing was written.')
    try:
        refuse_existing(public_base, private_base)
        settings, prepared = checked_start(roots, public_base, private_base, 'first_attempt')
        settings['lock'] = lock
        return launch(settings, prepared)
    finally:
        lock.release()


def attempt_jobs_missing(public_root, plan_record_value, attempts):
    """Per job of the plan: the planned pairs (or SPV units) without a ledger record in every given attempt, with
    their state in those attempts (started_without_record or unstarted)."""
    missing = {}
    for entry in plan_record_value['controllers']:
        kind, engine, perturbation = entry['kind'], entry['engine'], entry.get('perturbation')
        if kind == 'spv':
            planned = [unit['slot'] for unit in plan_record_value['spv_units']]
        else:
            planned = [pair['slot'] for pair in plan_record_value['pairs']
                       if pair['engine'] == engine and pair['perturbation'] == perturbation]
        recorded, started = set(), set()
        for _, label, public, _ in attempts:
            output = common.job_output(public, kind, engine, perturbation)
            try:
                rows, _ = common.ledger_or_empty(output/'cases.jsonl')
                starts, _ = common.ledger_or_empty(output/'attempt_starts.jsonl')
            except ValueError:
                raise SystemExit(f"A ledger of the E5 attempt {label} ({entry['job']}) is damaged (a line other than the "
                                 'last does not parse); nothing was written.')
            recorded |= {row.get('slot') for row in rows}
            started |= {row.get('slot') for row in starts}
        absent = {slot: ('started_without_record' if slot in started else 'unstarted') for slot in planned
                  if slot not in recorded}
        if absent:
            missing[entry['job']] = absent
    return missing


def retry_plan(public_root, private_root, reason):
    """Section 1.5 item 2: the number and folders of the next technical retry, the earlier attempts and the jobs to
    run. Raises SystemExit (nothing written) unless the first attempt exists and every earlier attempt has its run
    record."""
    if not reason.strip():
        raise SystemExit('--technical-retry needs the reason: the infrastructure failure (for example a host restart).')
    attempts = common.existing_attempts(public_root, private_root)
    first_public = attempts[0][2]
    if not (first_public/'run_metadata.json').is_file() or not (first_public/'plan.json').is_file():
        raise SystemExit('There is no first E5 attempt; a technical retry follows an interrupted attempt. Nothing was '
                         'written.')
    earlier = []
    for number, label, public, _ in attempts:
        if not (public/'run_record.json').is_file():
            raise SystemExit(f'The E5 attempt {label} has no run record; close it out first (--close-out --attempt '
                             f'{label}). Nothing was written.')
        record = json.loads((public/'run_record.json').read_text(encoding='utf-8'))
        earlier.append({'attempt': label, 'run_record_sha256': common.sha256_file(public/'run_record.json'),
                        'interrupted': record.get('interrupted'), 'closed_out_utc': record.get('closed_out_utc')})
    number = len(attempts)
    public, private = common.attempt_folders(public_root, private_root, number)
    if public.exists() or private.exists():
        raise SystemExit('The folders of the next technical retry already exist; nothing was written.')
    plan_value = json.loads((first_public/'plan.json').read_text(encoding='utf-8'))
    missing = attempt_jobs_missing(public_root, plan_value, attempts)
    if not missing:
        raise SystemExit('Every planned pair and SPV unit has a ledger record; there is nothing to retry (recorded '
                         'failures and timeouts are never retried). Nothing was written.')
    first_preflight = json.loads((first_public/'preflight.json').read_text(encoding='utf-8')) \
        if (first_public/'preflight.json').is_file() else {}
    return {'number': number, 'public': public, 'private': private, 'earlier': earlier, 'missing': missing,
            'first_public': first_public, 'first_preflight': first_preflight,
            'first_metadata': json.loads((first_public/'run_metadata.json').read_text(encoding='utf-8'))}


def retry_identity_problems(plan_info, settings, prepared):
    """The retry runs identical inputs, code and configuration: the plan record and partner map built now equal the
    first attempt's byte for byte, and the E5 code equals the SHA-256 values the first attempt watched (equal to its
    committed files, which its launch checked) and, where recorded, its committed files."""
    problems = []
    first = plan_info['first_public']
    if (first/'plan.json').read_bytes() != prepared['plan_bytes']:
        problems.append('the plan record built now differs from the first attempt\'s plan.json')
    if (first/'partner_map.json').read_bytes() != prepared['partner_bytes']:
        problems.append('the partner map built now differs from the first attempt\'s partner_map.json')
    current = prepared['watch']['expected']
    watched = plan_info['first_metadata'].get('code_watched_sha256') or {}
    committed = plan_info['first_preflight'].get('code_files_sha256')
    differing = sorted(name for name in set(current) | set(watched) if current.get(name) != watched.get(name))
    if committed is not None:
        differing += sorted(name for name in current if committed.get(name) != current[name] and name not in differing)
    if differing:
        problems.append('E5 code differs from the first attempt: ' + ', '.join(differing))
    return problems


def retry_record(plan_info, reason, settings):
    return {'schema': 'radaccord-revision-e5-technical-retry-1', 'experiment': EXPERIMENT, 'label': LABEL,
            'number': plan_info['number'], 'attempt': common.attempt_label(plan_info['number']), 'reason': reason,
            'utc': now(), 'rule': ANALYSIS_RULES['attempts'] + '; the retry runs every controller with a planned pair or '
            'unit without a record, over its whole frozen plan, with identical inputs, code and configuration',
            'earlier_attempts': plan_info['earlier'],
            'code_commit_now': ((settings.get('preflight') or {}).get('public') or {}).get('code_commit'),
            'code_commit_first_attempt': plan_info['first_preflight'].get('code_commit'),
            'jobs': sorted(plan_info['missing']),
            'pairs_without_record': {job: {str(slot): state for slot, state in sorted(states.items())}
                                     for job, states in sorted(plan_info['missing'].items())}}


def technical_retry(roots, reason):
    public_root = ROOT/'results'/'revision_2026_12'/EXPERIMENT
    private_root = Path(roots['roots']['REVPRIV'])/EXPERIMENT
    plan_info = retry_plan(public_root, private_root, reason)
    lock = AttemptLock(private_root)
    if not lock.acquire(create_folder=False):
        raise SystemExit('Another E5 launcher or close-out holds REVPRIV/E5/attempt.lock; nothing was written.')
    try:
        plan_info = retry_plan(public_root, private_root, reason)
        settings, prepared = checked_start(roots, plan_info['public'], plan_info['private'], 'technical_retry',
                                           extra_checks=lambda s, p: retry_identity_problems(plan_info, s, p))
        settings.update(lock=lock, attempt=common.attempt_label(plan_info['number']),
                        retry={'jobs': sorted(plan_info['missing']), 'record': retry_record(plan_info, reason, settings),
                               'partner_map_path': plan_info['first_public']/'partner_map.json'})
        return launch(settings, prepared)
    finally:
        lock.release()


def run_retry(settings, reason, public_root, private_root):
    """Technical retry for given settings without preflight (self-test): the same plan, identity checks and launch."""
    lock = AttemptLock(private_root)
    if not lock.acquire(create_folder=False):
        raise SystemExit('Another E5 launcher or close-out holds the attempt lock; nothing was written.')
    try:
        plan_info = retry_plan(public_root, private_root, reason)
        settings = {**settings, 'public_base': plan_info['public'], 'private_base': plan_info['private'], 'lock': lock}
        prepared = prepare(settings)
        problems = retry_identity_problems(plan_info, settings, prepared)
        if problems:
            raise SystemExit('Technical retry refused: ' + '; '.join(problems))
        settings.update(attempt=common.attempt_label(plan_info['number']),
                        retry={'jobs': sorted(plan_info['missing']), 'record': retry_record(plan_info, reason, settings),
                               'partner_map_path': plan_info['first_public']/'partner_map.json'})
        return launch(settings, prepared)
    finally:
        lock.release()


def close_out(public_root, private_root, attempt='first', listing=None):
    """The run record of an attempt whose launcher ended without writing one (Sections 0.4 and 4); starts no worker.
    Refuses, writing nothing, while the attempt lock is held or a process still names the attempt's folders, when
    the attempt has no run metadata, or when it already has its run record."""
    match = re.fullmatch(r'first|technical_retry_([1-9][0-9]*)', attempt or '')
    if not match:
        raise SystemExit(f'Unknown E5 attempt {attempt!r}; use first or technical_retry_<n>.')
    number = 0 if attempt == 'first' else int(match.group(1))
    public, private = common.attempt_folders(public_root, private_root, number)
    if not (public/'run_metadata.json').is_file() or not private.is_dir():
        raise SystemExit(f'The E5 attempt {attempt} has no run metadata; there is nothing to close out. Nothing was '
                         'written.')
    if (public/'run_record.json').exists():
        raise SystemExit(f'The E5 attempt {attempt} already has its run record; nothing was written.')
    lock = AttemptLock(private_root)
    if not lock.acquire(create_folder=False):
        raise SystemExit('The attempt lock is held: an E5 launcher is still running. Nothing was written.')
    try:
        if (public/'run_record.json').exists():
            raise SystemExit(f'The E5 attempt {attempt} already has its run record; nothing was written.')
        alive = processes_naming([public, private], listing=listing)
        if alive is None or alive:
            raise SystemExit('Processes still name the attempt folders (or the process listing is unavailable): '
                             + json.dumps(alive) + '. Nothing was written.')
        metadata = json.loads((public/'run_metadata.json').read_text(encoding='utf-8'))
        plan_path = public/'plan.json' if number == 0 else public.parent/'plan.json'
        plan_value = json.loads(plan_path.read_text(encoding='utf-8'))
        planned = {engine: len([pair for pair in plan_value['pairs'] if pair['engine'] == engine
                                and pair['perturbation'] == 'P0']) for engine in ENGINES}
        preflight_record = json.loads((public/'preflight.json').read_text(encoding='utf-8')) \
            if (public/'preflight.json').is_file() else {}
        jobs = [job_summary(public, {**job, 'exit_code': None}, planned[job['engine']]) for job in metadata['jobs']]
        retry = json.loads((public/'retry.json').read_text(encoding='utf-8')) if (public/'retry.json').is_file() else None
        run_record = {
            'schema': 'radaccord-revision-run-record-1', 'protocol_id': common.PROTOCOL_ID, 'experiment': EXPERIMENT,
            'label': LABEL, 'protocol_section': '10', 'attempt': attempt,
            'revision_freeze_sha256': preflight_record.get('revision_freeze_sha256'),
            'code_commit': preflight_record.get('code_commit'),
            'code_files_sha256': preflight_record.get('code_files_sha256'),
            'deviations_md_sha256_at_start': (preflight_record.get('protocol_files_sha256_now') or {}).get(
                'protocol/revision_2026-12/DEVIATIONS.md'),
            'plan_sha256': metadata.get('plan_sha256'), 'partner_map_sha256': metadata.get('partner_map_sha256'),
            'interpretations_sha256': metadata.get('interpretations_sha256'), 'inputs': plan_value.get('inputs'),
            'concurrency': JOB_ORDER_RULE, 'max_concurrent_jobs_observed': None, 'jobs': jobs,
            'interrupted': 'launcher_ended_without_run_record', 'closed_out_utc': now(), 'finished_utc': None,
            'code_unchanged_during_run': None,
            'code_watch': 'not available: the launcher ended before writing its run record',
            'repository_at_close_out': repository_state(),
            'controller_startup_failures': [entry['name'] for entry in jobs if entry['startup_failed']],
            'ledgers_with_truncated_final_line': [entry['name'] for entry in jobs
                                                  if entry['ledger_truncated_final_line']],
            'ledgers_damaged': [entry['name'] for entry in jobs if entry['ledger_damaged']],
            'preflight_passed': preflight_record.get('passed'),
            'close_out_rule': 'written by --close-out from the plan, run metadata, attempt starts and ledgers; no '
                              'worker was started; every planned pair keeps the state its ledger records give'}
        if retry is not None:
            run_record['technical_retry'] = {key: retry.get(key) for key in ('number', 'reason', 'earlier_attempts')}
        common.write_json(public/'run_record.json', run_record)
        common.write_json(private/'close_out_private.json', {'schema': 'radaccord-revision-e5-close-out-private-1',
                                                             'attempt': attempt, 'utc': run_record['closed_out_utc'],
                                                             'public': str(public), 'private': str(private)})
        return run_record
    finally:
        lock.release()


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', type=Path)
    parser.add_argument('--print-amendment', action='store_true')
    parser.add_argument('--close-out', action='store_true')
    parser.add_argument('--attempt', default='first')
    parser.add_argument('--technical-retry', metavar='REASON')
    args = parser.parse_args(argv)
    if args.print_amendment:
        print(amendment_entry(deviations_text()), end='')
        return
    if args.roots is None:
        raise SystemExit('--roots is required.')
    if args.close_out and args.technical_retry is not None:
        raise SystemExit('Choose one of --close-out and --technical-retry.')
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    roots['_path'] = args.roots
    public_root = ROOT/'results'/'revision_2026_12'/EXPERIMENT
    private_root = Path(roots['roots']['REVPRIV'])/EXPERIMENT
    if args.close_out:
        record = close_out(public_root, private_root, args.attempt)
        print(json.dumps({'closed_out': args.attempt, 'jobs': [{key: job[key] for key in (
            'name', 'ledger_records', 'attempt_starts')} for job in record['jobs']]}, indent=1))
        return
    if args.technical_retry is not None:
        technical_retry(roots, args.technical_retry)
        return
    first_attempt(roots)


if __name__ == '__main__':
    main()
