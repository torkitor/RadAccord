"""E0b: realised native feature vectors of the 144 frozen coverage slots (REVISION_PROTOCOL.md Section 5.1).

After preflight() passes, the launcher starts the revision harness in controller mode, one
controller per engine, together, as in E0 and in the frozen coverage run. It passes the frozen
coverage plan, the frozen coverage freeze and the frozen private manifest unchanged (read only;
the harness verifies the manifest's SHA-256 against the frozen freeze). PyRadiomics runs in
ENV_PYR and MIRP in ENV_MIRP_B; each slot is one fresh worker process with one native thread.
Child processes inherit PYTHONDONTWRITEBYTECODE=1; every other PYTHON* variable is removed. The
working directory is a new, empty folder, so a stray file written by a native library is visible.

Public, path-free outputs: results/revision_2026_12/E0b/{pyradiomics,mirp}/, preflight.json and
run_record.json. Private outputs: REVPRIV/E0b/ (worker logs, native vectors, records with paths).

    python -I -B -X utf8 scripts/revision_2026_12/run_e0b.py --roots <REVPRIV/roots.json>
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from preflight import LABEL, ROOT, preflight, sha256_file  # noqa: E402

EXPERIMENT = 'E0b'
ENGINES = {'pyradiomics': 'ENV_PYR', 'mirp': 'ENV_MIRP_B'}


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(value, indent=1, sort_keys=True, allow_nan=False)+'\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    args = parser.parse_args()
    passed, public_preflight, private_preflight = preflight(args.roots, EXPERIMENT, list(ENGINES.values()))
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    private_base = Path(roots['roots']['REVPRIV'])/EXPERIMENT
    public_base = ROOT/'results'/'revision_2026_12'/EXPERIMENT
    if private_base.exists() or public_base.exists():
        raise SystemExit('E0b output folders already exist; E0b is never re-run over a first attempt.')
    write_json(public_base/'preflight.json', public_preflight)
    write_json(private_base/'preflight_private.json', private_preflight)
    print(json.dumps({'preflight_passed': passed, 'checks': public_preflight['checks']}, indent=1), flush=True)
    if not passed:
        raise SystemExit('Preflight failed; E0b was not started.')

    operational = ROOT/'protocol'/'prospective_operational'
    plan, freeze = operational/'coverage_plan.json', operational/'coverage_freeze.json'
    manifest = Path(roots['roots']['PRIV'])/'cropped_inputs.json'
    harness = HERE/'revision_harness.py'
    cwd = private_base/'run_cwd'
    cwd.mkdir(parents=True)
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    runs = {}
    for engine, name in ENGINES.items():
        command = [str(roots['environments'][name]), '-I', '-X', 'utf8', '-B', str(harness), '--engine', engine,
                   '--plan', str(plan), '--freeze', str(freeze), '--private-inputs', str(manifest),
                   '--output', str(public_base/engine), '--private-log-dir', str(private_base/'logs_private'/engine),
                   '--vector-dir', str(private_base/'vectors'/engine)]
        handle = (private_base/f'{engine}_controller_stdout.txt').open('wb')
        runs[engine] = {'environment': name, 'command': command, 'started_utc': now(), 't0': time.perf_counter(),
                        'handle': handle, 'process': subprocess.Popen(command, cwd=cwd, env=environment,
                                                                      stdout=handle, stderr=subprocess.STDOUT)}
    pending = set(runs)
    while pending:
        for engine in sorted(pending):
            run = runs[engine]
            code = run['process'].poll()
            if code is not None:
                run.update(exit_code=code, finished_utc=now(), wall_seconds=time.perf_counter()-run['t0'])
                run['handle'].close()
                pending.discard(engine)
        time.sleep(2)
    stray = sorted(path.relative_to(cwd).as_posix() for path in cwd.rglob('*'))
    controllers = {engine: {key: run[key] for key in ('environment', 'started_utc', 'finished_utc', 'wall_seconds',
                                                       'exit_code')} for engine, run in runs.items()}
    write_json(private_base/'execution_private.json', {
        'schema': 'radaccord-revision-execution-private-1', 'experiment': EXPERIMENT,
        'controllers': {engine: {**controllers[engine], 'command': run['command']} for engine, run in runs.items()},
        'working_directory': str(cwd), 'stray_files_in_working_directory': stray})
    write_json(public_base/'run_record.json', {
        'schema': 'radaccord-revision-run-record-1', 'protocol_id': public_preflight['protocol_id'],
        'experiment': EXPERIMENT, 'label': LABEL, 'protocol_section': '5.1',
        'revision_freeze_sha256': public_preflight['revision_freeze_sha256'],
        'code_commit': public_preflight['code_commit'], 'code_files_sha256': public_preflight['code_files_sha256'],
        'deviations_md_sha256_at_start': public_preflight['protocol_files_sha256_now'][
            'protocol/revision_2026-12/DEVIATIONS.md'],
        'inputs': {'plan': 'protocol/prospective_operational/coverage_plan.json', 'plan_sha256': sha256_file(plan),
                   'freeze': 'protocol/prospective_operational/coverage_freeze.json', 'freeze_sha256': sha256_file(freeze),
                   'private_manifest': 'PRIV/cropped_inputs.json (frozen, read only)',
                   'private_manifest_sha256': sha256_file(manifest)},
        'concurrency': 'one controller per engine, started together; slots run serially within each controller',
        'controllers': controllers, 'stray_files_in_working_directory': len(stray),
        'preflight_passed': passed})
    print(json.dumps({'controllers': controllers, 'stray_files': len(stray)}, indent=1))


if __name__ == '__main__':
    main()
