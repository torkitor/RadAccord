"""Self-test of the revision harness on synthetic inputs only; no study image is opened.

For the engine installed in the running interpreter it checks:
  1. lossless storage of native outputs: the digest recomputed from a stored output
     equals the digest of the original, including non-finite values, 0-d arrays,
     integers and, when pandas is installed, MIRP-style tables;
  2. one synthetic coverage slot run end to end through the controller: the worker
     passes the revision gates, keeps both arms' outputs, and the stored outputs
     reproduce the ledger digests;
  3. refusals: public output outside results/revision_2026_12/, private logs inside
     the repository, and an altered revision freeze record.
The public output of step 2 has to lie under results/revision_2026_12/; it is copied
to the private scratch folder and removed from the repository afterwards.

    python -I -B -X utf8 scripts/revision_2026_12/selftest_revision_harness.py --engine E --scratch <private folder>
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import revision_harness as harness  # noqa: E402  (inserts the repository root)
import numpy as np  # noqa: E402

PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/')


def check(condition, message):
    if not condition:
        raise SystemExit(f'SELFTEST FAILED: {message}')
    print(f'ok  {message}', flush=True)


def storage_checks():
    mapping = {'array0d': np.asarray(1.25), 'nan': np.float64('nan'), 'inf': float('inf'), 'ninf': -float('inf'),
               'int64': np.int64(7), 'int': 3, 'vector': np.asarray([1.0, float('nan')]), 'sum': 0.1+0.2,
               'float32': np.float32(1/3), 'flag': np.bool_(True)}
    stored = json.loads(json.dumps(harness.native_output_payload(mapping), allow_nan=False))
    check(harness.payload_digest(stored) == harness.feature_digest(mapping), 'mapping: stored values reproduce the digest')
    check(dict(stored['entries'])['sum'] == 0.1+0.2, 'mapping: finite floats are stored exactly')
    check(dict(stored['entries'])['nan'] == {'nonfinite': 'nan'} and dict(stored['entries'])['ninf'] == {'nonfinite': '-inf'},
          'mapping: non-finite values keep their kind')
    try:
        import pandas as pd
    except ImportError:
        print('--  pandas is not installed here; table storage is checked in the MIRP environment')
        return
    table = pd.DataFrame({'sample_name': ['x'], 'morph_volume': [12.5], 'stat_mean': [float('nan')],
                          'count': [np.int64(3)], 'flag': [True], 'ratio': [np.float32(0.1)]})
    stored = json.loads(json.dumps(harness.native_output_payload(table), allow_nan=False))
    numeric = table.select_dtypes(include=np.number)
    expected = harness.feature_digest({str(column): numeric[column].iloc[0] for column in numeric})
    check(harness.payload_digest(stored) == expected, 'table: stored values reproduce the frozen record() digest')
    check(stored['columns'] == [str(column) for column in table.columns], 'table: column names and order are kept')


def plan():
    return {'schema_version': harness.SCHEMA, 'mode': 'coverage', 'repeats': 1, 'warmup_pairs_per_worker': 0,
            'native_threads': 1, 'timeout_seconds_per_pair': 300,
            'inputs': [{'id': 'synthetic_selftest', 'kind': 'synthetic', 'seed': 987654, 'modality': 'mr'}],
            'workflows': [{'id': 'identity', 'modalities': ['mr'], 'configs': {
                'pyradiomics': {'setting': {'binCount': 16}, 'imageType': {'Original': {}},
                                'featureClass': {'firstorder': ['Mean'], 'shape': ['VoxelVolume']}},
                'mirp': {'base_feature_families': ['statistics']}}}]}


def run(command, cwd):
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    return subprocess.run(command, cwd=cwd, env=environment, capture_output=True, text=True, encoding='utf-8',
                          timeout=1200)


def end_to_end(engine, scratch):
    work = Path(tempfile.mkdtemp(prefix=f'selftest_{engine}_', dir=scratch))
    plan_path, freeze_path = work/'plan.json', work/'freeze.json'
    plan_path.write_text(json.dumps(plan(), indent=2)+'\n', encoding='utf-8')
    placeholder = {'python': platform.python_version(), 'packages': {'numpy': 'x', 'SimpleITK': 'x'}}
    harness.create_freeze(plan_path, {name: {**placeholder, 'packages': {**placeholder['packages'], name: 'x'}}
                                      for name in harness.ENGINES}, freeze_path)
    script = str(HERE/'revision_harness.py')
    base = [sys.executable, '-I', '-X', 'utf8', '-B', script, '--engine', engine, '--plan', str(plan_path),
            '--freeze', str(freeze_path)]
    results = harness.ROOT/'results'/'revision_2026_12'
    public = results/f'_selftest_{engine}_{os.getpid()}'
    logs, vectors = work/'logs', work/'vectors'
    created_results = not results.exists()
    try:
        process = run(base+['--output', str(public), '--private-log-dir', str(logs), '--vector-dir', str(vectors)], work)
        check(process.returncode == 0, f'controller finished with exit code 0 (got {process.returncode})')
        shutil.copytree(public, work/'public_copy')
    finally:
        shutil.rmtree(public, ignore_errors=True)
        if created_results and results.exists() and not any(results.iterdir()):
            results.rmdir()
    public = work/'public_copy'
    rows = [json.loads(line) for line in (public/'cases.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    metadata = json.loads((public/'run_metadata.json').read_text(encoding='utf-8'))
    summary = json.loads((public/'summary.json').read_text(encoding='utf-8'))
    check(len(rows) == 1, 'one planned slot, one ledger record')
    row = rows[0]
    check(row.get('completed') is True and row.get('native_values_unchanged') is True,
          'pair completed with exact output preservation')
    check(row.get('report', {}).get('status') in harness.STATES, f"pair state recorded ({row.get('report', {}).get('status')})")
    vectors_record = row.get('native_vectors', {})
    check(vectors_record.get('completed') is True and set(vectors_record.get('arms', {})) == {'A', 'B'},
          'both arms kept in the private vector file')
    check(all(arm['digest_equals_record'] is True for arm in vectors_record['arms'].values()),
          'stored values of both arms reproduce the ledger digests')
    data = (vectors/vectors_record['file']).read_bytes()
    check(hashlib.sha256(data).hexdigest() == vectors_record['sha256'], 'vector file SHA-256 equals the ledger value')
    check(row['revision_environment']['environment'] == harness.ENGINE_ENVIRONMENTS[engine]
          and row['revision_environment']['python'] == platform.python_version(), 'environment gate recorded')
    check(all(value['inside_repository'] for value in row['revision_imports'].values()),
          'radaccord and the frozen helpers imported from the repository')
    window = row['revision_worker_window']
    check(window['power_before']['available'] and 'ac_line' in window['power_after'],
          f"power state recorded (AC line {window['power_before'].get('ac_line')}, "
          f"scheme {window['power_before'].get('power_scheme', {}).get('name')}, "
          f"mode {window['power_before'].get('power_mode_overlay', {}).get('name')})")
    check('constructed_tasks' in row and len(row['constructed_tasks']) == 2, 'constructed tasks ran on the first slot')
    check(metadata['revision']['harness'] == 'scripts/revision_2026_12/revision_harness.py'
          and metadata['revision']['checker']['all_equal'] is True, 'run metadata records the harness and checker gate')
    check(summary['revision']['native_vector_arms_reproducing_record_digest'] == 2, 'summary counts both arms')
    public_text = ''.join(path.read_text(encoding='utf-8') for path in public.iterdir())
    check(not PATH_PATTERN.search(public_text), 'public outputs contain no absolute path')

    outside = run(base+['--output', str(work/'outside'), '--private-log-dir', str(work/'logs_2')], work)
    check(outside.returncode == 2 and not (work/'outside').exists(),
          'refused: public output outside results/revision_2026_12/')
    inside = run(base+['--output', str(results/f'_selftest_refusal_{os.getpid()}'),
                       '--private-log-dir', str(harness.ROOT/'work'/f'_selftest_logs_{os.getpid()}')], work)
    check(inside.returncode == 2 and not (harness.ROOT/'work'/f'_selftest_logs_{os.getpid()}').exists()
          and not (results/f'_selftest_refusal_{os.getpid()}').exists(), 'refused: private logs inside the repository')
    if created_results and results.exists() and not any(results.iterdir()):
        results.rmdir()
    altered = work/'revision_freeze_altered.json'
    altered.write_bytes(harness.REVISION_FREEZE.read_bytes()+b' ')
    tampered = run(base+['--revision-freeze', str(altered), '--output', str(work/'never'),
                         '--private-log-dir', str(work/'logs_3')], work)
    check(tampered.returncode == 2 and not (work/'never').exists(), 'refused: altered revision freeze record')
    return work


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', required=True, choices=harness.ENGINES)
    parser.add_argument('--scratch', required=True, type=Path)
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    if scratch == harness.ROOT or harness.ROOT in scratch.parents:
        raise SystemExit('Use a scratch folder outside the repository.')
    scratch.mkdir(parents=True, exist_ok=True)
    print(f'revision harness self-test: engine {args.engine}, Python {platform.python_version()}', flush=True)
    storage_checks()
    work = end_to_end(args.engine, scratch)
    print(f'SELFTEST PASSED ({args.engine}); private outputs kept in the scratch folder: {work.name}')


if __name__ == '__main__':
    main()
