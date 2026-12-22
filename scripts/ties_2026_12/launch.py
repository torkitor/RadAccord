"""Run the jobs of the tie experiments once each, several at a time, and log every attempt.

    python launch.py <config.json> <stage> [development]

The configuration, which is not part of this repository, names the interpreters, the data folders and the output folder.
Every start is logged before the job runs, every end after it. A job that has a start on record is never started again,
with one exception: an attempt that did not complete, because of an interruption or a lack of memory, may be repeated once
if "repeat" of the configuration names it as "<stage>/<job>". The repeat is logged as a second attempt.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

HERE = Path(__file__).resolve().parent
USUAL, PRIME = {'linear': 1.5, 'cubic': 2.0}, {'linear': 1.499, 'cubic': 1.999}
PROSTATE_TARGETS = (1.0, 1.5, 2.0, 0.997, 1.499, 1.999)
INTERPOLATOR, ORDER = {'linear': 'sitkLinear', 'cubic': 'sitkBSpline'}, {'linear': 1, 'cubic': 3}


def smallest_hashes(names, n=3):
    return sorted(names, key=lambda p: hashlib.sha256(p.encode()).hexdigest())[:n]


def jobs(config, stage, development):
    """(identifier, interpreter, script, arguments) of every job of a stage, in a fixed order."""
    pyradiomics, mirp = config['pyradiomics_python'], config['mirp_python']
    if stage.startswith('prostate'):
        with open(Path(config['prostate']) / 'selection.csv', newline='', encoding='utf-8') as handle:
            patients = sorted(row['pid'] for row in csv.DictReader(handle))
        held_out = smallest_hashes(patients)
        for patient in (held_out if development else [p for p in patients if p not in held_out]):
            for target in PROSTATE_TARGETS:
                name = f'{patient}_{target}'
                if stage == 'prostate_pyradiomics':
                    yield name, pyradiomics, 'worker_pyradiomics.py', ['prostate', config['prostate'], patient, target, 'sitkLinear', None]
                else:
                    yield name, mirp, 'worker_mirp.py', ['formats', config['prostate'], patient, target, None] + ['features'] * (target in (1.0, 0.997))
        return
    for group in ('primary', 'remaining'):
        names = sorted(p.name[:-13] for p in Path(config[group]).glob('*_image.nii.gz'))
        if development:
            names = [n for c in ('Heart', 'Lung') for n in smallest_hashes([n for n in names if c in n], 2)] if group == 'primary' else []
        for source in names:
            for workflow in ('linear', 'cubic'):
                for target, options in [(USUAL[workflow], []), (PRIME[workflow], [])] + [(PRIME[workflow], ['divided'])] * ('Heart' in source):
                    name = '_'.join([group, source, workflow, str(target)] + options)
                    if stage == 'sources_pyradiomics':
                        yield name, pyradiomics, 'worker_pyradiomics.py', ['crop', config[group], source, target, INTERPOLATOR[workflow], None] + options
                    elif target != USUAL[workflow]:  # MIRP's states at the usual spacing are recorded in the earlier experiments
                        yield name, mirp, 'worker_mirp.py', ['audit', config[group], source, target, ORDER[workflow], None] + options


def main(path, stage, development=False):
    config = json.loads(Path(path).read_text(encoding='utf-8'))
    folder = Path(config['run']) / stage
    folder.mkdir(parents=True, exist_ok=True)
    starts, ends = folder / 'starts.jsonl', folder / 'attempts.jsonl'
    started, ended = ([json.loads(line) for line in p.read_text(encoding='utf-8').splitlines()] if p.exists() else [] for p in (starts, ends))
    tried, completed = Counter(e['job'] for e in started), {e['job'] for e in ended if e['exit_code'] == 0}
    repeat = {name.split('/', 1)[1] for name in config.get('repeat', []) if name.split('/', 1)[0] == stage}
    todo = [job for job in jobs(config, stage, development)
            if not tried[job[0]] or (job[0] in repeat and tried[job[0]] == 1 and job[0] not in completed)]
    environment = {**os.environ, **{k: '1' for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
                                                     'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS', 'PYTHONDONTWRITEBYTECODE')}}
    lock, now = threading.Lock(), lambda: datetime.now(timezone.utc).isoformat(timespec='seconds')

    def run(job):
        name, interpreter, script, arguments = job
        output, start = folder / f'{name}.json', {'job': name, 'attempt': tried[name] + 1, 'begun': now()}
        with lock, open(starts, 'a', encoding='utf-8', newline='\n') as handle:
            handle.write(json.dumps(start) + '\n')
        command = [interpreter, '-B', '-X', 'utf8', str(HERE / script)] + [str(output) if a is None else str(a) for a in arguments]
        try:
            done = subprocess.run(command, env=environment, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=3600)
            code, message = done.returncode, done.stderr.strip()[-400:] if done.returncode else ''
        except subprocess.TimeoutExpired:
            code, message = None, 'more than 3600 s'
        failure = None if code == 0 else 'time limit' if code is None else 'memory' if 'MemoryError' in message or 'bad alloc' in message.lower() else 'error'
        entry = dict(start, ended=now(), exit_code=code, failure=failure, message=message,
                     sha256=hashlib.sha256(output.read_bytes()).hexdigest() if output.exists() else None)
        with lock, open(ends, 'a', encoding='utf-8', newline='\n') as handle:
            handle.write(json.dumps(entry) + '\n')
        return code

    with ThreadPoolExecutor(config['processes']) as pool:
        codes = list(pool.map(run, todo))
    print(stage, len(todo), 'jobs started,', sum(c == 0 for c in codes), 'completed')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], 'development' in sys.argv[3:])
