"""E6a: the MIRP writer regression re-run (REVISION_PROTOCOL.md Section 11.1).

E6a-0 (environment gate) runs the frozen script scripts/reproduce_mirp_nifti_regression.py from a
git-archive export of v1.2.0rc3 (commit 09b6a15...) made under REVPRIV, whose radaccord/operators.py
has SHA-256 3fd1162b... (Section 1.2, writer-regression exception; the export is used nowhere else).
E6a-1 runs the same frozen script from this repository, whose checker files are those of v1.3.0rc1
(operators.py fe2ee695...). Each stage runs in ENV_HIST_241 (MIRP 2.4.1) and ENV_HIST_242 (MIRP 2.4.2)
through the -I launcher, each with a new --out path, one fresh process per run, with a timeout of
3 x 300 s (three exports per run; Section 1.5 item 4). There is no retry.

The evidence records are path-free, like the stored records in results/mirp_nifti_regression/, and
are public: results/revision_2026_12/E6a/<stage>/<version>.json and <version>.identity.json.

    python -I -B -X utf8 scripts/revision_2026_12/run_e6a.py --roots <REVPRIV/roots.json>
"""
import argparse
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from preflight import LABEL, ROOT, power_state, preflight, sha256_file  # noqa: E402

EXPERIMENT = 'E6a'
HISTORICAL_TAG, HISTORICAL_COMMIT = 'v1.2.0rc3', '09b6a15a48f87569957787db6a9fb7e0e8657ebb'
SCRIPT = 'scripts/reproduce_mirp_nifti_regression.py'
SCRIPT_SHA256 = '7d7ce0ec09978a29c31042c78f3949dd8a08930a3b317774d3a4db97209ea6fb'
OPERATORS_SHA256 = {'E6a-0': '3fd1162b34ee806481a2e13daad7f8ddfae0ced3f473439582a5ffa1d5a0dbf2',
                    'E6a-1': 'fe2ee69516be4f3abd265ea5f5d199ef97397f9dec222173f778fabfe66eb8b7'}
VERSIONS = (('2.4.1', 'ENV_HIST_241'), ('2.4.2', 'ENV_HIST_242'))
TIMEOUT_SECONDS = 900


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(value, indent=1, sort_keys=True, allow_nan=False)+'\n')


def export_historical(destination):
    """git archive of v1.2.0rc3 into a new folder; members are checked to stay inside it."""
    commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', f'{HISTORICAL_TAG}^{{commit}}'], check=True,
                            capture_output=True, text=True).stdout.strip()
    if commit != HISTORICAL_COMMIT:
        raise SystemExit('The historical tag does not point to the frozen commit.')
    archive = subprocess.run(['git', '-C', str(ROOT), 'archive', '--format=tar', HISTORICAL_COMMIT], check=True,
                             capture_output=True).stdout
    destination.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            target = (destination/member.name).resolve()
            if target != destination.resolve() and destination.resolve() not in target.parents:
                raise SystemExit('Unsafe archive member.')
        tar.extractall(destination, filter='data')
    return commit


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    args = parser.parse_args()
    passed, public_preflight, private_preflight = preflight(
        args.roots, EXPERIMENT, [name for _, name in VERSIONS],
        required_files=[HERE/'run_e6a.py', HERE/'e6a_regression_launcher.py', HERE/'preflight.py',
                        HERE/'analysis'/'e6a_compare.py'])
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    private_base = Path(roots['roots']['REVPRIV'])/EXPERIMENT
    public_base = ROOT/'results'/'revision_2026_12'/EXPERIMENT
    if private_base.exists() or public_base.exists():
        raise SystemExit('E6a output folders already exist; E6a is never re-run over a first attempt.')
    write_json(public_base/'preflight.json', public_preflight)
    write_json(private_base/'preflight_private.json', private_preflight)
    print(json.dumps({'preflight_passed': passed, 'checks': public_preflight['checks']}, indent=1), flush=True)
    if not passed:
        raise SystemExit('Preflight failed; E6a was not started.')
    freeze = json.loads((ROOT/'protocol'/'revision_2026-12'/'revision_freeze.json').read_text(encoding='utf-8'))
    if freeze['evaluated_checker_files_in_CLONE']['files_sha256']['radaccord/operators.py'] != OPERATORS_SHA256['E6a-1']:
        raise SystemExit('The evaluated operators.py hash differs from the revision freeze record.')
    export = private_base/'export_v1.2.0rc3'
    commit = export_historical(export)
    roots_by_stage = {'E6a-0': export, 'E6a-1': ROOT}
    stage_identity = {stage: {'operators_sha256': sha256_file(root/'radaccord'/'operators.py'),
                              'script_sha256': sha256_file(root/SCRIPT)} for stage, root in roots_by_stage.items()}
    stage_identity['E6a-0']['source'] = f'git archive of {HISTORICAL_TAG} ({commit})'
    stage_identity['E6a-1']['source'] = 'this repository (evaluated checker files of v1.3.0rc1)'
    for stage, identity in stage_identity.items():
        identity['operators_expected'] = identity['operators_sha256'] == OPERATORS_SHA256[stage]
        identity['script_expected'] = identity['script_sha256'] == SCRIPT_SHA256
    if not all(identity['operators_expected'] and identity['script_expected'] for identity in stage_identity.values()):
        write_json(public_base/'run_record.json', {'experiment': EXPERIMENT, 'label': LABEL, 'started': False,
                                                   'stage_identity': stage_identity})
        raise SystemExit('A stage root does not hold the expected checker or script; E6a was not started.')
    cwd = private_base/'run_cwd'
    cwd.mkdir(parents=True)
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    runs, private_runs = [], []
    for stage, root in roots_by_stage.items():
        for version, name in VERSIONS:
            out = public_base/stage/f'{version}.json'
            identity_out = public_base/stage/f'{version}.identity.json'
            command = [str(roots['environments'][name]), '-I', '-B', '-X', 'utf8', str(HERE/'e6a_regression_launcher.py'),
                       '--root', str(root), '--expected-version', version, '--out', str(out),
                       '--identity-out', str(identity_out)]
            power_before = power_state()
            started, t0 = now(), time.perf_counter()
            log_path = private_base/'logs_private'/f'{stage}_{version}.log'
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open('wb') as log:
                try:
                    process = subprocess.run(command, cwd=cwd, env=environment, stdout=log, stderr=subprocess.STDOUT,
                                             timeout=TIMEOUT_SECONDS, check=False)
                    state = 'completed' if process.returncode == 0 and out.is_file() else 'failed'
                    exit_code = process.returncode
                except subprocess.TimeoutExpired:
                    state, exit_code = 'timeout', None
            run = {'stage': stage, 'mirp_version': version, 'environment': name, 'final_state': state,
                   'exit_code': exit_code, 'started_utc': started, 'finished_utc': now(),
                   'wall_seconds': time.perf_counter()-t0, 'power_before': power_before, 'power_after': power_state(),
                   'record_sha256': sha256_file(out) if out.is_file() else None}
            runs.append(run)
            private_runs.append({**run, 'command': command, 'log': str(log_path)})
            print(json.dumps({k: run[k] for k in ('stage', 'mirp_version', 'final_state', 'exit_code')}), flush=True)
    stray = sorted(path.relative_to(cwd).as_posix() for path in cwd.rglob('*'))
    write_json(private_base/'execution_private.json', {'schema': 'radaccord-revision-execution-private-1',
                                                       'experiment': EXPERIMENT, 'runs': private_runs,
                                                       'export_root': str(export), 'working_directory': str(cwd),
                                                       'stray_files_in_working_directory': stray})
    write_json(public_base/'run_record.json', {
        'schema': 'radaccord-revision-run-record-1', 'protocol_id': public_preflight['protocol_id'],
        'experiment': EXPERIMENT, 'label': LABEL, 'protocol_section': '11.1',
        'revision_freeze_sha256': public_preflight['revision_freeze_sha256'],
        'code_commit': public_preflight['code_commit'], 'code_files_sha256': public_preflight['code_files_sha256'],
        'deviations_md_sha256_at_start': public_preflight['protocol_files_sha256_now'][
            'protocol/revision_2026-12/DEVIATIONS.md'],
        'stage_identity': stage_identity, 'timeout_seconds_per_run': TIMEOUT_SECONDS, 'runs': runs,
        'stray_files_in_working_directory': len(stray), 'preflight_passed': passed})


if __name__ == '__main__':
    main()
