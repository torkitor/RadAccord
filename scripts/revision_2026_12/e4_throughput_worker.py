"""E4c throughput job: one arm on one source, cubic 2 mm, in a fresh process (REVISION_PROTOCOL.md Section 9.1).

e4_throughput.py starts each job with python -I -B -X utf8 in the engine's environment (PyRadiomics:
ENV_PYR; MIRP: ENV_MIRP_B), one native thread. Before the arm the job checks, as a revision-harness
worker does:
  * the E4 timing plan and its freeze, every file the freeze binds and the private manifest's SHA-256;
  * the evaluated checker files against the revision freeze record (Section 1.2);
  * the installed package versions against the environment recorded in the E4 freeze (the freeze
    holds the inventory re-recorded by preflight before the run; the full inventory probe runs once
    per environment when the throughput stage starts);
  * that radaccord and the frozen study helpers are imported from this repository.
It then loads the source through the private manifest, with its frozen hashes, and runs one arm with
the frozen harness callbacks (revision_harness.native_callbacks): arm A is the native extraction,
arm B the audited extraction. The timer scope is the frozen one: loading and copying are excluded;
extractor construction, execution, checking and report construction are included. There is no
warm-up: every job is a cold process, as a case in a batch would be.

The record (private; e4_throughput.py moves its path-free fields to the public job ledger) holds the
arm time, the process's PeakWorkingSetSize (revision_harness.peak_memory, the frozen definition),
its processor time, the ledger digest of the native output and, for the audited arm, the report.

    python -I -B -X utf8 e4_throughput_worker.py --plan P --freeze F --private-inputs M --engine E
           --input-id I --workflow W --arm {A,B} --result R [--revision-freeze RF]
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import argparse  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import time  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import revision_harness as harness  # noqa: E402  (one native thread is set before numpy is imported)

SCHEMA = 'radaccord-revision-e4-throughput-job-1'
ROLES = {'A': 'native', 'B': 'audited'}


def output_digest(engine, features):
    """The frozen ledger digest of one native output (the baseline digest of feature_comparison)."""
    return harness.feature_comparison(engine, features, features)[1]


def write(path, record):
    temporary = path.with_suffix('.tmp')
    temporary.write_bytes((json.dumps(harness.json_value(record), sort_keys=True, allow_nan=False)+'\n').encode('utf-8'))
    temporary.replace(path)


def run_job(args):
    """Return (record, exit code); the record is written by the caller."""
    record = {'schema': SCHEMA, 'input_id': args.input_id, 'engine': args.engine, 'workflow': args.workflow,
              'arm': args.arm, 'role': ROLES[args.arm], 'completed': False}
    try:
        plan = harness.validate_plan(json.loads(args.plan.read_text(encoding='utf-8')))
        freeze = harness.verify_freeze(args.freeze, args.plan, args.private_inputs)
        gates = {'freeze_and_bound_files_verified': True,
                 'checker': harness.checker_hash_gate(args.revision_freeze)}
        harness.verify_environment(freeze, args.engine)
        gates['package_versions_equal_e4_freeze'] = True
        gates['imports'] = harness.import_locations()
        record['gates'] = gates
        item = next(value for value in plan['inputs'] if value['id'] == args.input_id)
        workflow = next(value for value in plan['workflows'] if value['id'] == args.workflow)
        if args.engine not in workflow['configs'] or item['modality'] not in workflow['modalities']:
            raise ValueError('The workflow does not apply to this input and engine.')
    except Exception as error:
        record.update(reason_code='job_preflight_failed', exception_type=type(error).__name__)
        return record, 2
    try:
        pair = harness.load_pair(item, args.private_inputs)
    except Exception as error:
        record.update(reason_code='input_load_failed', exception_type=type(error).__name__)
        return record, 0
    try:
        prepare, callbacks = harness.native_callbacks(args.engine, pair, item['modality'], item['id'],
                                                      workflow['configs'][args.engine])
        inputs = prepare()
        started = time.perf_counter()
        features, report = callbacks[args.arm](inputs)
        seconds = time.perf_counter()-started
        del inputs
    except Exception as error:
        record.update(reason_code='native_arm_failed', exception_type=type(error).__name__,
                      peak_memory=harness.peak_memory())
        return record, 0
    record.update(completed=True, seconds=seconds, peak_memory=harness.peak_memory())
    times = os.times()
    record['process_cpu_seconds'] = {'user': times.user, 'system': times.system}
    try:
        record['output_digest'] = output_digest(args.engine, features)
    except Exception as error:
        record['output_digest'] = {'available': False, 'exception_type': type(error).__name__}
    if report is not None:
        record['report'] = report
    return record, 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--freeze', required=True, type=Path)
    parser.add_argument('--private-inputs', type=Path)
    parser.add_argument('--revision-freeze', type=Path, default=harness.REVISION_FREEZE)
    parser.add_argument('--engine', required=True, choices=harness.ENGINES)
    parser.add_argument('--input-id', required=True)
    parser.add_argument('--workflow', required=True)
    parser.add_argument('--arm', required=True, choices=tuple(ROLES))
    parser.add_argument('--result', required=True, type=Path)
    args = parser.parse_args(argv)
    record, code = run_job(args)
    write(args.result, record)
    return code


if __name__ == '__main__':
    try:
        code = main()
    except Exception as error:
        # Do not echo exception text, input filenames or native traces.
        print(json.dumps({'completed': False, 'reason_code': 'job_worker_failed', 'exception_type': type(error).__name__}),
              flush=True)
        code = 2
    raise SystemExit(code)
