"""Pre-run checks shared by the revision launchers (REVISION_PROTOCOL.md Sections 1.2, 1.3, 1.4 and 14).

Before an experiment starts, a launcher calls preflight(), which verifies:
  * the revision freeze record and the private roots manifest have their frozen SHA-256 values;
  * the freeze is complete: the tag revision-plan-2026-12 is an ancestor of HEAD and both
    RFC 3161 tokens are present;
  * the evaluated checker files have their frozen SHA-256 values (Section 1.2);
  * the environments the experiment uses still have the inventories bound at the freeze,
    re-recorded now with the freeze probe (Section 1.3);
  * the experiment code is committed (Section 1.4): no tracked file under
    scripts/revision_2026_12/ or protocol/revision_2026-12/ differs from HEAD, and every file
    the experiment runs is tracked. Untracked drafts of later experiments are listed by name.
It returns (passed, public record without paths, private record with paths). It runs no
extraction and opens no image.
"""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROTOCOL_DIR = ROOT/'protocol'/'revision_2026-12'
FREEZE_COMMIT = '2c3b9ca48ea784538daf098fdac84e8095c0ac9d'
LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def harness_constants():
    """Read the constants of revision_harness.py without importing it (no native libraries needed)."""
    wanted = {'INVENTORY_PROBE', 'REVISION_FREEZE_SHA256', 'ENGINE_ENVIRONMENTS', 'REVISION_PROTOCOL_ID'}
    values = {}
    for node in ast.parse((HERE/'revision_harness.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in wanted:
            values[node.targets[0].id] = ast.literal_eval(node.value)
    if set(values) != wanted:
        raise ValueError('The revision harness constants could not be read.')
    return values


def git(*arguments):
    return subprocess.run(['git', '-C', str(ROOT), *arguments], capture_output=True, text=True,
                          encoding='utf-8', check=True).stdout.strip()


def probe_inventory(python, probe):
    with tempfile.TemporaryDirectory(prefix='radaccord_inventory_') as cwd:
        process = subprocess.run([str(python), '-I', '-B', '-X', 'utf8', '-c', probe], cwd=cwd, check=True,
                                 capture_output=True, text=True, encoding='utf-8')
    return json.loads(process.stdout)


def power_state():
    """Section 1.5 item 7 for launchers that do not use the harness (same fields as revision_harness.power_state)."""
    import sys
    state = {'utc': datetime.now(timezone.utc).isoformat(), 'available': False}
    if sys.platform != 'win32':
        return state
    import ctypes
    from ctypes import wintypes
    constants = harness_constants_power()
    class Status(ctypes.Structure):
        _fields_ = [('ACLineStatus', ctypes.c_ubyte), ('BatteryFlag', ctypes.c_ubyte),
                    ('BatteryLifePercent', ctypes.c_ubyte), ('SystemStatusFlag', ctypes.c_ubyte),
                    ('BatteryLifeTime', wintypes.DWORD), ('BatteryFullLifeTime', wintypes.DWORD)]
    class Guid(ctypes.Structure):
        _fields_ = [('Data1', wintypes.DWORD), ('Data2', wintypes.WORD), ('Data3', wintypes.WORD),
                    ('Data4', ctypes.c_ubyte*8)]
    def text(guid):
        tail = bytes(guid.Data4)
        return f'{guid.Data1:08x}-{guid.Data2:04x}-{guid.Data3:04x}-{tail[:2].hex()}-{tail[2:].hex()}'
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    status = Status()
    if kernel.GetSystemPowerStatus(ctypes.byref(status)):
        state.update(available=True, ac_line={0: 'offline', 1: 'online'}.get(status.ACLineStatus, 'unknown'),
                     battery_percent=None if status.BatteryLifePercent == 255 else int(status.BatteryLifePercent),
                     battery_saver=bool(status.SystemStatusFlag & 1))
    try:
        powrprof = ctypes.WinDLL('powrprof', use_last_error=True)
        active = ctypes.POINTER(Guid)()
        if powrprof.PowerGetActiveScheme(None, ctypes.byref(active)) == 0 and active:
            scheme = text(active.contents)
            kernel.LocalFree.argtypes = (ctypes.c_void_p,)
            kernel.LocalFree(ctypes.cast(active, ctypes.c_void_p))
            state['power_scheme'] = {'guid': scheme, 'name': constants['POWER_SCHEMES'].get(scheme, 'custom')}
        overlay = Guid()
        getter = getattr(powrprof, 'PowerGetEffectiveOverlayScheme', None)
        if getter is not None and getter(ctypes.byref(overlay)) == 0:
            mode = text(overlay)
            state['power_mode_overlay'] = {'guid': mode, 'name': constants['POWER_OVERLAYS'].get(mode, 'other')}
    except OSError:
        pass
    return state


def harness_constants_power():
    values = {}
    for node in ast.parse((HERE/'revision_harness.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in ('POWER_SCHEMES', 'POWER_OVERLAYS'):
            values[node.targets[0].id] = ast.literal_eval(node.value)
    return values


def preflight(roots_path, experiment, environments, required_files=()):
    """required_files: the code the experiment runs; each must be tracked and unmodified at HEAD."""
    started = datetime.now(timezone.utc).isoformat()
    constants = harness_constants()
    checks, public, private = {}, {}, {'roots_path': str(Path(roots_path).resolve())}
    freeze_path = PROTOCOL_DIR/'revision_freeze.json'
    checks['revision_freeze_sha256_frozen'] = sha256_file(freeze_path) == constants['REVISION_FREEZE_SHA256']
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    roots_bytes = Path(roots_path).read_bytes()
    checks['roots_manifest_sha256_frozen'] = \
        hashlib.sha256(roots_bytes).hexdigest() == freeze['private_roots_manifest']['sha256']
    roots = json.loads(roots_bytes.decode('utf-8'))
    checks['roots_clone_is_this_repository'] = Path(roots['roots']['CLONE']).resolve() == ROOT
    checks['protocol_files_frozen'] = all(
        sha256_file(ROOT/relative) == expected for relative, expected in freeze['protocol_files_sha256'].items()
        if not relative.endswith('DEVIATIONS.md'))
    try:
        git('merge-base', '--is-ancestor', FREEZE_COMMIT, 'HEAD')
        ancestor = True
    except subprocess.CalledProcessError:
        ancestor = False
    checks['freeze_tag_commit_is_ancestor_of_head'] = ancestor and \
        git('rev-parse', 'revision-plan-2026-12^{commit}') == FREEZE_COMMIT
    checks['rfc3161_tokens_present'] = all(
        (PROTOCOL_DIR/'timestamp'/authority/'revision_freeze.json.tsr').is_file() for authority in ('freetsa', 'digicert'))
    checker_files = freeze['evaluated_checker_files_in_CLONE']['files_sha256']
    package = {f'radaccord/{path.name}' for path in (ROOT/'radaccord').glob('*.py')}
    checks['evaluated_checker_files_frozen'] = package <= checker_files.keys() and all(
        sha256_file(ROOT/relative) == expected for relative, expected in checker_files.items())
    inventories, private_inventories = {}, {}
    probe_sha = hashlib.sha256(constants['INVENTORY_PROBE'].encode('utf-8')).hexdigest()
    for name in environments:
        record = probe_inventory(roots['environments'][name], constants['INVENTORY_PROBE'])
        expected = freeze['environment_inventories_at_freeze'][name]
        equal = record['python'] == expected['python'] and record['inventory_sha256'] == expected['inventory_sha256']
        inventories[name] = {'python': record['python'], 'n_packages': record['n_packages'],
                             'inventory_sha256': record['inventory_sha256'], 'equal_to_freeze': equal}
        private_inventories[name] = {'interpreter': str(roots['environments'][name]), **record}
    checks['inventories_equal_to_freeze'] = all(value['equal_to_freeze'] for value in inventories.values())
    # Tracked code and protocol files must equal HEAD; the experiment's own files must be tracked.
    # Untracked drafts of later experiments are allowed, listed by name and never hashed as run code.
    status = git('status', '--porcelain', '--untracked-files=no', '--', 'scripts/revision_2026_12',
                 'protocol/revision_2026-12')
    tracked = set(git('ls-files', '--', 'scripts/revision_2026_12').splitlines())
    untracked = sorted(git('ls-files', '--others', '--exclude-standard', '--', 'scripts/revision_2026_12').splitlines())
    required = {Path(path).resolve().relative_to(ROOT).as_posix() for path in required_files}
    checks['experiment_code_committed'] = status == '' and required <= tracked
    head = git('rev-parse', 'HEAD')
    code = {relative: sha256_file(ROOT/relative) for relative in sorted(tracked)}
    public.update({
        'schema': 'radaccord-revision-preflight-1', 'protocol_id': constants['REVISION_PROTOCOL_ID'],
        'experiment': experiment, 'label': LABEL, 'checked_utc': started,
        'revision_freeze_sha256': constants['REVISION_FREEZE_SHA256'],
        'protocol_files_sha256_now': {relative: sha256_file(ROOT/relative) for relative in freeze['protocol_files_sha256']},
        'code_commit': head, 'code_files_sha256': code,
        'experiment_files': sorted(required), 'untracked_files_not_part_of_this_run': untracked,
        'environments': inventories, 'inventory_probe_sha256': probe_sha,
        'checker_files_checked': len(checker_files), 'checks': checks, 'passed': all(checks.values())})
    private.update({'inventories': private_inventories, 'git_status_porcelain': status})
    return public['passed'], public, private
