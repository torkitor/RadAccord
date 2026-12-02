"""Pre-run checks shared by the revision launchers (REVISION_PROTOCOL.md Sections 1.2, 1.3, 1.4 and 14).

Before an experiment starts, a launcher calls preflight(), which verifies:
  * the revision freeze record and the private roots manifest have their frozen SHA-256 values;
  * the freeze is complete: the tag revision-plan-2026-12 is an ancestor of HEAD and both
    RFC 3161 tokens are present;
  * the evaluated checker files have their frozen SHA-256 values (Section 1.2);
  * the environments the experiment uses still have the inventories bound at the freeze,
    re-recorded now with the freeze probe (Section 1.3);
  * the experiment code is committed: nothing under scripts/revision_2026_12/ or
    protocol/revision_2026-12/ differs from HEAD (Section 1.4).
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


def preflight(roots_path, experiment, environments):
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
    status = git('status', '--porcelain', '--untracked-files=all', '--', 'scripts/revision_2026_12',
                 'protocol/revision_2026-12')
    checks['experiment_code_committed'] = status == ''
    head = git('rev-parse', 'HEAD')
    code = {path.relative_to(ROOT).as_posix(): sha256_file(path)
            for path in sorted((ROOT/'scripts'/'revision_2026_12').rglob('*')) if path.is_file()}
    public.update({
        'schema': 'radaccord-revision-preflight-1', 'protocol_id': constants['REVISION_PROTOCOL_ID'],
        'experiment': experiment, 'label': LABEL, 'checked_utc': started,
        'revision_freeze_sha256': constants['REVISION_FREEZE_SHA256'],
        'protocol_files_sha256_now': {relative: sha256_file(ROOT/relative) for relative in freeze['protocol_files_sha256']},
        'code_commit': head, 'code_files_sha256': code,
        'environments': inventories, 'inventory_probe_sha256': probe_sha,
        'checker_files_checked': len(checker_files), 'checks': checks, 'passed': all(checks.values())})
    private.update({'inventories': private_inventories, 'git_status_porcelain': status})
    return public['passed'], public, private
