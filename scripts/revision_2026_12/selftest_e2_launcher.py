"""Self-test of run_e2.py (the E2 extraction launcher) on synthetic inputs only. No study image and no private study
record is opened, and nothing is written outside --scratch.

  A. logic, in process: the plans and expectations of every plan set; the run settings re-derived from the protocol
     against e2_plans.run_settings, and the rebuilt run folders and harness command against e2_plans.run_paths and
     e2_plans.harness_command, for every plan of every set; every refusal of the run-settings check; the
     predictions check (list and object forms, missing plan, other plan SHA-256, missing, unplanned, duplicate and
     incomplete slot entries, a violated or missing predicted state, another protocol or label, an extra plan at the
     first launch, an integer written as a float); the code rule; the committed-state rule; the order of Section 4
     as amended by D6 (E2-L05: the run records of E5, E6b, E3 and E4 through e2_plans.d6_prerequisites, earlier E2
     plan sets and their technical retries, a later set with an attempt, --order-exception ITEM=D<k> through
     e2_plans.cited_deviation and ITEM=absent through predictions.json, and the parsing of the option); the analysis
     cut-off with an injected clock (E2-L11); the E2 code freeze through e2_plans.e2_freeze_state with --deviation
     (E2-L07); the binding of the readings (E2-L12: the DEVIATIONS.md entry that --print-amendment prints and the
     CLARIFICATIONS.md section); the host-process filter; the launcher lock; the tolerant ledger reader; the final
     states in the terms of the frozen aggregator (E2-L08) and across attempts (E2-L06); the harness-record checks;
     the watch (E2-L07: expected values, re-reads of an unreadable file, the final check after the last controller);
     a refusal whose harness folder cannot be moved; the launcher readings and the interfaces shared with e2_plans.py;
  B. stand-in harness in a sandbox repository (copies of the repository files the launcher reads, a stand-in
     controller at the harness path, synthetic plans written in the format of e2_plans.py with freezes made by the
     harness's create_freeze, synthetic run records of E5, E6b, E3 and E4, a DEVIATIONS.md and a CLARIFICATIONS.md
     that record the readings, and a predictions file covering every plan set): every launch refusal through
     launch(), each recorded under REVPRIV/<set>/launch_refusals/ with no arm output and without blocking the next
     launch; E2d with four controllers, the first alone until its first ledger row (E2-L04); a second E2d launch
     refused; changed predictions refused after the first attempt; E2e Hippocampus whose controllers all refuse at
     their start (recorded as refused, then launched, with --label and --memory-cap-mib); E2e Prostate with a stray
     file and a plan without input; E2a refused without a D6 run record, then launched in order, one controller at a
     time with --vector-dir and --memory-cap-mib, one controller failing after its first worker; E2b stopped when a
     watched file changes; E2c whose launcher process is killed (the job object ends its controller), then closed
     out, with the close-out refusals (lock, processes, code that differs from the run metadata); a close-out of an
     attempt without run metadata, which moves a leftover harness folder; E2c_full with every earlier run record; a
     technical retry with a known answer (E2-L06: launcher killed, close-out, refused retries, the retry, a second
     retry with nothing to retry, close-out --attempt); the job object (E2-L07: creation failure, assignment
     failure); a file listed by the plan freezes that changes during a run;
  C. revision harness, byte-identical copy in a sandbox repository, synthetic two-label image files: an E2e
     Hippocampus-like set with label 2 in both engines (PyRadiomics in ENV_PYR, MIRP in ENV_MIRP_B), and an E2a-like
     set run by a copy of the harness whose memory watchdog uses a 40 MiB test cap (the command line still carries
     the protocol's 12,288 MiB), so that its slot is recorded as memory_cap;
  D. this repository, read only: committed_state on committed and absent files, the real preflight and the code rule
     on its record, e2_plans.verify_plan_set through load_plan_set, the frozen helper check, a predictions.json
     assembled by the functions of predict_states.py (strict: any exception fails), the host listing, command-line
     refusals that write nothing (interpreter flags, foreign roots manifest, invalid --order-exception, --deviation,
     --technical-retry or --attempt, --attempt without --close-out, close-out with an order exception, a deviation
     or a technical retry, a non-protocol interpreter, no arm), and the texts of --print-amendment and
     --print-clarifications.
At the end no bytecode exists in the repository and no E2 folder was created in the repository or in REVPRIV.

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e2_launcher.py --roots <REVPRIV/roots.json>
        --scratch <REVPRIV/selftest/e2_launcher_...> [--parts ABCD]
"""
import sys

if not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    # Checked before run_e2 and e2_plans are imported, so no bytecode is written next to them.
    raise SystemExit('Run the self-test with python -I -B -X utf8.')

import argparse  # noqa: E402
import contextlib  # noqa: E402
from copy import deepcopy  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import shutil  # noqa: E402
import struct  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from types import SimpleNamespace  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_e2 as L  # noqa: E402
import e2_plans  # noqa: E402

REPOSITORY = L.ROOT
STUB_VARIABLE = 'RADACCORD_E2_SELFTEST_STUB'
PASSED = []
REAL = {}
ENVIRONMENT_PINS = {}
COPIED = ('pyproject.toml', 'radaccord_sampling.py', 'software/physical_contracts.py', 'software/sampling_contracts.py',
          'scripts/run_operational_benchmark.py', 'scripts/run_native_study.py', 'scripts/run_sampling_study.py',
          'scripts/tests/test_operational_benchmark.py', 'protocol/operational_benchmark.md',
          'protocol/revision_2026-12/revision_freeze.json', 'protocol/revision_2026-12/revision_protocol.json',
          'protocol/revision_2026-12/REVISION_PROTOCOL.md', 'protocol/prospective_operational/coverage_plan.json')
PLACEHOLDER = '"""Synthetic placeholder written by the E2 launcher self-test (sandbox repository only)."""\n'
TINY_CAP = ('self.cap_bytes = cap_mib*2**20', 'self.cap_bytes = 40*2**20  # sandbox copy of the self-test: 40 MiB cap')
# Every sandbox launch runs with this clock, before the analysis cut-off of the revision freeze (E2-L11).
SANDBOX_NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)
# DEVIATIONS.md of a synthetic repository (sandbox_deviations): D1 records the launcher readings, then these entries.
DEVIATIONS_HEAD = '# Deviations (synthetic sandbox of the E2 launcher self-test)\n\n'
SYNTHETIC_ENTRIES = (('Synthetic order exception', 'it names E2d, E2e_hippocampus, E2e_prostate and E2a.'),
                     ('Synthetic entry', 'it names no item.'))

STUB_HARNESS = r'''"""Stand-in for revision_harness.py in the sandbox repository of the E2 launcher self-test.

It accepts the controller command line of the revision harness and writes the files the harness controller writes,
with a behaviour chosen per plan by the self-test: normal, startup_fail, crash_after_first, hang, hang_after_first
(slot 0 completes, then it hangs), stray, modify, memory_cap. It runs no extraction.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def config_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def planned_slots(plan, engine):
    slots = []
    for item in plan['inputs']:
        for workflow in plan['workflows']:
            if engine not in workflow['configs'] or item['modality'] not in workflow['modalities']:
                continue
            offset = int(hashlib.sha256((item['id']+'|'+workflow['id']).encode()).hexdigest(), 16) % 2
            for repeat in range(plan['repeats']):
                slots.append({'slot': len(slots), 'mode': plan['mode'], 'input_id': item['id'], 'source_kind': item['kind'],
                              'modality': item['modality'], 'engine': engine, 'workflow': workflow['id'],
                              'collection': item.get('collection', 'unspecified'), 'repeat': repeat,
                              'order': 'AB' if (repeat+offset) % 2 == 0 else 'BA',
                              'config_sha256': config_digest(workflow['configs'][engine])})
    return slots


def emit(handle, record):
    handle.write(json.dumps(record, sort_keys=True)+'\n')
    handle.flush()


def main():
    parser = argparse.ArgumentParser()
    for name in ('--engine', '--plan', '--freeze', '--private-inputs', '--output', '--private-log-dir', '--vector-dir',
                 '--revision-freeze'):
        parser.add_argument(name)
    parser.add_argument('--timeout-seconds', type=float)
    parser.add_argument('--label', type=int, default=1)
    parser.add_argument('--memory-cap-mib', type=float)
    args = parser.parse_args()
    plan = json.loads(Path(args.plan).read_text(encoding='utf-8'))
    plan_id = plan['revision']['plan_id']
    control = json.loads(Path(os.environ['RADACCORD_E2_SELFTEST_STUB']).read_text(encoding='utf-8'))
    behaviour = control['plans'].get(plan_id, {})
    mode, pause = behaviour.get('mode', 'normal'), float(behaviour.get('sleep', 0.5))
    log = Path(control['log_dir'])/(plan_id+'.json')
    invocation = {'plan_id': plan_id, 'argv': sys.argv[1:], 'pid': os.getpid(), 'cwd': os.getcwd(), 'started': time.time(),
                  'ended': None, 'python_variables': sorted(key for key in os.environ if key.upper().startswith('PYTHON')),
                  'dont_write_bytecode': os.environ.get('PYTHONDONTWRITEBYTECODE'),
                  'threads': {key: os.environ.get(key) for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS',
                              'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS')},
                  'flags': [sys.flags.isolated, sys.flags.dont_write_bytecode, sys.flags.utf8_mode]}
    log.write_text(json.dumps(invocation), encoding='utf-8')
    output, logs = Path(args.output), Path(args.private_log_dir)
    vectors = Path(args.vector_dir) if args.vector_dir else None
    if mode == 'startup_fail' or output.exists() or logs.exists():
        print(json.dumps({'completed': False, 'reason_code': 'benchmark_preflight_failed',
                          'exception_type': 'ValueError'}), flush=True)
        return 2
    output.mkdir(parents=True)
    logs.mkdir(parents=True)
    if vectors is not None:
        vectors.mkdir(parents=True)
    slots = planned_slots(plan, args.engine)
    (output/'planned_slots.json').write_text(json.dumps(slots, indent=2)+'\n', encoding='utf-8')
    timeout = plan['timeout_seconds_per_pair'] if args.timeout_seconds is None else args.timeout_seconds
    options = {'label': args.label, 'memory_cap_mib': args.memory_cap_mib, 'e4_session': False, 'perturbation': None,
               'partner_map_sha256': None}
    metadata = {'schema_version': 'operational-benchmark-1', 'mode': plan['mode'], 'engine': args.engine,
                'planned': len(slots), 'started_utc': now(), 'plan_sha256': digest(args.plan),
                'freeze_sha256': digest(args.freeze),
                'revision': {'protocol_id': 'radaccord-revision-2026-12',
                             'label': 'Revision-stage, post hoc relative to the original frozen evaluation.',
                             'harness': 'scripts/revision_2026_12/revision_harness.py',
                             'harness_sha256': digest(Path(__file__).resolve()), 'timeout_seconds_per_pair': timeout,
                             'native_vectors_retained': vectors is not None, 'options': options}}
    (output/'run_metadata.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
    if mode == 'stray':
        Path('stray.txt').write_text('stray', encoding='utf-8')
    rows = []
    with (output/'cases.jsonl').open('w', encoding='utf-8', newline='\n') as ledger, \
            (output/'attempt_starts.jsonl').open('w', encoding='utf-8', newline='\n') as starts:
        for slot in slots:
            emit(starts, dict(slot, attempt_started_utc=now()))
            (logs/('%05d.log' % slot['slot'])).write_text('stand-in worker\n', encoding='utf-8')
            if mode == 'hang' or (mode == 'hang_after_first' and slot['slot'] >= 1):
                time.sleep(600)
            if mode == 'crash_after_first':
                os._exit(1)
            time.sleep(pause)
            window = {'power_before': {'utc': now(), 'available': False}, 'power_after': {'utc': now(), 'available': False}}
            record = dict(slot, completed=True, native_values_unchanged=True, report={'status': 'indeterminate'},
                          revision_environment={'environment': 'stand-in'}, revision_imports={},
                          revision_worker_window=window, worker_wall_seconds=pause)
            if mode == 'memory_cap':
                record.update(completed=False, reason_code='memory_cap')
                record.pop('native_values_unchanged')
                record.pop('report')
            if args.label != 1:
                record['revision_label'] = args.label
            if args.memory_cap_mib is not None:
                record['revision_memory_watchdog'] = {'cap_mib': args.memory_cap_mib, 'terminated': mode == 'memory_cap',
                                                      'cap_exceeded': mode == 'memory_cap',
                                                      'cap_check': 'sample_during_run' if mode == 'memory_cap' else None}
            (logs/('%05d.json' % slot['slot'])).write_text(json.dumps(record), encoding='utf-8')
            if vectors is not None and record['completed']:
                (vectors/('%05d.json' % slot['slot'])).write_text('{}', encoding='utf-8')
            rows.append(record)
            emit(ledger, record)
            if mode == 'modify' and slot['slot'] == 0:
                target = Path(behaviour['target'])
                target.write_bytes(target.read_bytes()+b'\n# changed by the stand-in harness\n')
    summary = {'planned': len(rows), 'completed': sum(row['completed'] for row in rows), 'finished_utc': now(),
               'revision': {'workers_with_ac_line_not_online': 0,
                            'memory_watchdog': {'memory_cap_slots': sum(row.get('reason_code') == 'memory_cap'
                                                                        for row in rows)}}}
    (output/'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    invocation['ended'] = time.time()
    log.write_text(json.dumps(invocation), encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
'''

DRIVER = '''import sys
sys.path.insert(0, sys.argv[1])
import selftest_e2_launcher as test
raise SystemExit(test.driver_main(sys.argv[2]))
'''


def check(condition, message):
    if not condition:
        raise SystemExit(f'SELFTEST FAILED: {message}')
    PASSED.append(message)
    print(f'ok  {message}', flush=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def render(value):
    return json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+'\n'


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def utc(value):
    return datetime.fromisoformat(value)


def frozen_workflow(identity, engine):
    plan = read(REPOSITORY/'protocol'/'prospective_operational'/'coverage_plan.json')
    workflow = next(item for item in plan['workflows'] if item['id'] == identity)
    return {'id': identity, 'modalities': list(workflow['modalities']), 'configs': {engine: deepcopy(workflow['configs'][engine])}}


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    return environment


def predictions_document(expected, layout='plans', states=None, carried=()):
    """predictions.json in the layout of predict_states.py for expected: {plan_set: {'index_sha256', 'not_planned_sha256',
    'private_record_sha256', 'plans': {plan_id: {'plan_sha256', 'freeze_sha256', 'harness_input_manifest_sha256',
    'planned_slots', 'slots', 'engine', 'roi_label'}}}}. states: {(plan_id, slot): final state} of slots that E2-P did
    not complete. layout 'plans' (plan_set_records, plans keyed by plan_id with their predicted slots, unpredicted_slots,
    not_planned_slots, every descriptor field and predicted_pair_state) or 'flat' (plan_sets and one slots list with
    eight descriptor fields and prediction.pair_state, as an earlier version wrote it). carried: not-planned entries."""
    states = states or {}
    records, heads, unpredicted, flat = {}, {}, [], []
    for plan_set in L.PLAN_SETS:
        want = expected.get(plan_set)
        if want is None:
            records[plan_set] = {'status': 'absent', 'note': 'no plan index existed when E2-P ran (--absent-set)'}
            continue
        records[plan_set] = {
            'status': 'present', 'index_sha256': want['index_sha256'], 'not_planned_sha256': want['not_planned_sha256'],
            'private_plan_record_sha256': want['private_record_sha256'],
            'plans': [{'plan_id': plan_id, 'engine': plan.get('engine'), 'roi_label': plan.get('roi_label'),
                       **{key: plan[key] for key in ('plan_sha256', 'freeze_sha256', 'harness_input_manifest_sha256',
                                                     'planned_slots')}} for plan_id, plan in want['plans'].items()]}
        for plan_id, plan in want['plans'].items():
            heads[plan_id] = {'plan_id': plan_id, 'plan_set': plan_set, 'engine': plan.get('engine'),
                              'roi_label': plan.get('roi_label'), 'plan_sha256': plan['plan_sha256'],
                              'planned_slots': plan['planned_slots'], 'slots': []}
            for slot in plan['slots']:
                state = states.get((plan_id, slot['slot']), 'completed')
                entry = dict(slot, plan_set=plan_set, plan_id=plan_id, planned=True, final_state=state, reason_code=None)
                if state == 'completed':
                    entry.update(predicted_pair_state='indeterminate', checkpoints=[])
                    heads[plan_id]['slots'].append(entry)
                else:
                    unpredicted.append(entry)
                old = {key: slot[key] for key in L.PREDICTION_SLOT_FIELDS}
                old.update(plan_set=plan_set, plan_id=plan_id, planned=True, final_state=state,
                           prediction={'pair_state': 'indeterminate', 'checkpoints': []} if state == 'completed' else None)
                flat.append(old)
    head = {'schema': L.SCHEMA_PREDICTIONS, 'protocol_id': L.PROTOCOL_ID, 'label': L.LABEL, 'experiment': 'E2-P'}
    if layout == 'flat':
        return {**head, 'plan_sets': records, 'slots': flat+[dict(item) for item in carried]}
    return {**head, 'plan_set_records': records, 'plans': heads, 'unpredicted_slots': unpredicted,
            'not_planned_slots': [dict(item) for item in carried]}


# ------------------------------------------------------------------ synthetic image files (NIfTI-1, standard library)

def write_nifti(path, dims, spacing, datatype, data):
    """Uncompressed NIfTI-1 with qform and sform equal to the diagonal spacing matrix, millimetre units."""
    bitpix = {2: 8, 4: 16}[datatype]
    header = bytearray(348)
    struct.pack_into('<i', header, 0, 348)
    header[38] = ord('r')
    struct.pack_into('<8h', header, 40, 3, dims[0], dims[1], dims[2], 1, 1, 1, 1)
    struct.pack_into('<hh', header, 70, datatype, bitpix)
    struct.pack_into('<8f', header, 76, 1., spacing[0], spacing[1], spacing[2], 0., 0., 0., 0.)
    struct.pack_into('<f', header, 108, 352.)
    header[123] = 2 | 8
    struct.pack_into('<hh', header, 252, 1, 1)
    struct.pack_into('<4f', header, 280, spacing[0], 0., 0., 0.)
    struct.pack_into('<4f', header, 296, 0., spacing[1], 0., 0.)
    struct.pack_into('<4f', header, 312, 0., 0., spacing[2], 0.)
    header[344:348] = b'n+1\x00'
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(bytes(header)+b'\x00'*4+data)


def two_label_pair(folder):
    """A 24 x 24 x 10 MR-like int16 image (spacing 1 x 1 x 2 mm) and a mask with a label-1 block (6 x 6 x 4 voxels)
    and a label-2 block (7 x 7 x 5 voxels)."""
    dims, spacing = (24, 24, 10), (1., 1., 2.)
    image, mask = bytearray(), bytearray()
    for z in range(dims[2]):
        for y in range(dims[1]):
            for x in range(dims[0]):
                image += struct.pack('<h', 200+((x*7+y*13+z*29+(x*y) % 11) % 500))
                label = 1 if (3 <= x < 9 and 3 <= y < 9 and 2 <= z < 6) else 2 if (13 <= x < 20 and 12 <= y < 19 and
                                                                                   3 <= z < 8) else 0
                mask.append(label)
    paths = {'image': Path(folder)/'synthetic_two_label_image.nii', 'mask': Path(folder)/'synthetic_two_label_mask.nii'}
    write_nifti(paths['image'], dims, spacing, 4, bytes(image))
    write_nifti(paths['mask'], dims, spacing, 2, bytes(mask))
    return paths


# ------------------------------------------------------------------ sandbox repositories

def environment_pins():
    if not ENVIRONMENT_PINS:
        ENVIRONMENT_PINS.update(e2_plans.Context(REPOSITORY).environments)
    return ENVIRONMENT_PINS


class Sandbox:
    """A synthetic repository (rp/clone) inside a synthetic REVPRIV (rp), as in the real layout."""

    def __init__(self, base, name, harness):
        self.base = Path(base)/name
        self.rp = self.base/'rp'
        self.clone = self.rp/'clone'
        self.roots_path = self.base/'roots.json'
        self.harness = harness
        self.control_path = self.base/'stub_control.json'
        self.stub_logs = self.base/'stub_logs'

    @classmethod
    def create(cls, base, name, harness):
        box = cls(base, name, harness)
        box.base.mkdir(parents=True)
        files = list(COPIED)+sorted(path.relative_to(REPOSITORY).as_posix() for path in (REPOSITORY/'radaccord').glob('*.py'))
        for relative in files:
            target = box.clone/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPOSITORY/relative, target)
        code = set(L.E2_CODE) | {path.relative_to(REPOSITORY).as_posix()
                                 for path in (REPOSITORY/L.CODE_DIRECTORY/'analysis').glob('e2*.py')}
        if not any(L.E2_ANALYSIS.fullmatch(path) for path in code):
            code.add(f'{L.CODE_DIRECTORY}/analysis/e2_analysis.py')
        for relative in sorted(code-{L.HARNESS}):
            target = box.clone/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if (REPOSITORY/relative).is_file():
                shutil.copyfile(REPOSITORY/relative, target)
            else:
                write_text(target, PLACEHOLDER)
        harness = box.clone/L.HARNESS
        if harness_kind_is(box, 'copy'):
            shutil.copyfile(REPOSITORY/L.HARNESS, harness)
        elif harness_kind_is(box, 'tiny_cap'):
            data = (REPOSITORY/L.HARNESS).read_bytes()
            check(data.count(TINY_CAP[0].encode()) == 1, f'{name}: the watchdog cap line occurs once in the harness')
            harness.write_bytes(data.replace(TINY_CAP[0].encode(), TINY_CAP[1].encode()))
        else:
            write_text(harness, STUB_HARNESS)
        deviations = sandbox_deviations()
        write_text(box.clone/L.DEVIATIONS, deviations)
        write_text(box.clone/L.CLARIFICATIONS, '# Pre-execution clarifications (synthetic sandbox)\n\n'
                   f'{e2_plans.E2_SECTION_HEADING}\n\n'+L.clarifications_text(deviations))
        write_d6_records(box.clone)
        roots = {'schema': 'radaccord-revision-roots-1', 'protocol_id': L.PROTOCOL_ID,
                 'roots': {'CLONE': str(box.clone), 'REVPRIV': str(box.rp), 'PRIV': str(box.base/'priv'),
                           'UPG': str(box.base/'upg')},
                 'environments': {name: REAL['environments'][name] for name in ('ENV_PYR', 'ENV_MIRP_B', 'ENV_TOOLS',
                                                                              'ENV_ORACLE')},
                 'visibility': 'synthetic self-test roots'}
        write_text(box.roots_path, json.dumps(roots, indent=2)+'\n')
        box.stub_logs.mkdir()
        box.control({})
        return box

    @classmethod
    def attach(cls, base, name, harness):
        return cls(base, name, harness)

    @property
    def roots(self):
        return read(self.roots_path)

    def control(self, plans):
        write_text(self.control_path, json.dumps({'log_dir': str(self.stub_logs), 'plans': plans}))
        os.environ[STUB_VARIABLE] = str(self.control_path)

    def add_plan_set(self, plan_set, specs):
        """Plans, freezes, input manifests, not-planned record, index and private record in the format of e2_plans.py;
        the private entries and commands are written with e2_plans.private_entry, run_paths and harness_command."""
        arm = L.ARM_FOLDER[plan_set]
        public, private = self.clone/L.RESULTS/arm/'plans', self.rp/plan_set/'plans'
        functions = e2_plans.load_harness(REPOSITORY)
        functions['ROOT'] = self.clone.resolve()
        roots, clone = self.roots, self.clone.resolve()
        entries, private_entries, counts = [], [], {}
        for order, plan_id in enumerate(L.expected_plan_ids(plan_set), start=1):
            spec = specs.get(plan_id, {'created': False})
            expectation = L.plan_expectation(plan_set, plan_id)
            engine = expectation['engine']
            settings = e2_plans.run_settings(plan_set, {'kind': expectation['kind'], 'engine': engine,
                                                        'roi_label': expectation['roi_label']})
            not_attempted, not_constructible = spec.get('not_attempted', 0), spec.get('not_constructible', 0)
            entry = {'plan_id': plan_id, 'order': order, 'engine': engine, 'collection': expectation['collection'],
                     'kind': expectation['kind'], 'roi_label': expectation['roi_label'],
                     'context_mm': expectation['context_mm'], 'run_settings': settings,
                     'outputs': {'public': f'{L.RESULTS}/{arm}/{plan_id}',
                                 'private_logs': f'REVPRIV/{plan_set}/logs_private/{plan_id}',
                                 'native_vectors': f'REVPRIV/{plan_set}/vectors/{plan_id}'
                                 if settings['retain_native_vectors'] else None}}
            if not spec['created']:
                entry.update(created=False, reason='no attempted or eligible input; every slot of this plan is in the '
                                                   'not-planned record', planned_pairs=0)
            else:
                plan = {'schema_version': 'operational-benchmark-1', 'mode': 'coverage', 'repeats': 1,
                        'warmup_pairs_per_worker': 0, 'native_threads': 1,
                        'timeout_seconds_per_pair': settings['timeout_seconds_per_pair'], 'inputs': spec['inputs'],
                        'workflows': [frozen_workflow(identity, engine) for identity in spec['workflows']],
                        'revision': {'protocol_id': L.PROTOCOL_ID, 'label': L.LABEL, 'experiment': 'E2',
                                     'plan_set': plan_set, 'plan_id': plan_id, 'run_settings': settings,
                                     'units': [{'input_id': item['id'], 'source_id': item['id'],
                                                'collection': item.get('collection'),
                                                'selection_rank': item.get('selection_rank'), 'source_basename': None,
                                                'extent': expectation['kind'], 'context_mm': expectation['context_mm']}
                                               for item in spec['inputs']],
                                     'flags': spec.get('flags', [])}}
                plan_path, freeze_path = public/f'{plan_id}_plan.json', public/f'{plan_id}_freeze.json'
                manifest_path = private/f'{plan_id}_inputs.json'
                write_text(plan_path, render(plan))
                write_text(manifest_path, render(spec.get('manifest', {})))
                functions['create_freeze'](plan_path, {engine: deepcopy(environment_pins()[engine])}, freeze_path,
                                           private_inputs=manifest_path,
                                           extra_files=[L.HARNESS, L.PROTOCOL_TWIN, L.REVISION_FREEZE])
                slots = functions['planned_slots'](functions['validate_plan'](read(plan_path)), engine)
                entry.update(created=True, plan=f'{L.RESULTS}/{arm}/plans/{plan_id}_plan.json', plan_sha256=sha(plan_path),
                             freeze=f'{L.RESULTS}/{arm}/plans/{plan_id}_freeze.json', freeze_sha256=sha(freeze_path),
                             harness_input_manifest=f'REVPRIV/{plan_set}/plans/{plan_id}_inputs.json',
                             harness_input_manifest_sha256=sha(manifest_path), inputs=len(plan['inputs']),
                             workflows=list(spec['workflows']), planned_slots=len(slots), planned_pairs=len(slots))
                paths = e2_plans.run_paths(SimpleNamespace(clone=clone), roots, plan_set, plan_id)
                command = e2_plans.harness_command(roots, plan_set, {'settings': settings}, paths)
                private_entries.append((entry, paths, command))
            entry.update(not_attempted_pairs=not_attempted, not_constructible_pairs=not_constructible,
                         not_planned_pairs=not_attempted+not_constructible,
                         intention_to_evaluate_pairs=entry['planned_pairs']+not_attempted+not_constructible)
            counts[plan_id] = {key: entry[key] for key in ('intention_to_evaluate_pairs', 'planned_pairs',
                                                           'not_planned_pairs', 'not_attempted_pairs',
                                                           'not_constructible_pairs')}
            entries.append(entry)
        not_planned_path = public/f'{plan_set}_not_planned.json'
        write_text(not_planned_path, render({'schema': 'radaccord-revision-e2-not-planned-1', 'protocol_id': L.PROTOCOL_ID,
                                             'label': L.LABEL, 'plan_set': plan_set, 'counts': counts, 'slots': []}))
        totals = {key: sum(value[key] for value in counts.values()) for key in next(iter(counts.values()))}
        index = {'schema': L.SCHEMA_INDEX, 'protocol_id': L.PROTOCOL_ID, 'label': L.LABEL, 'status_label': None,
                 'experiment': 'E2', 'plan_set': plan_set, 'protocol_section': L.SECTION[plan_set],
                 'created_utc': '2026-12-03T00:00:00+00:00',
                 'generator': {'file': f'{L.CODE_DIRECTORY}/e2_plans.py', 'sha256': sha(self.clone/L.CODE_DIRECTORY/'e2_plans.py')},
                 'harness': {'file': L.HARNESS, 'sha256': sha(self.clone/L.HARNESS)},
                 'revision_freeze_sha256': L.REVISION_FREEZE_SHA256,
                 'bound_files_sha256': {relative: sha(self.clone/relative) for relative in (L.PROTOCOL_TWIN, L.REVISION_FREEZE)},
                 'prepared': None, 'memory_rule': None, 'denominators': {**totals, 'by_plan': counts},
                 'not_planned_record': {'file': f'{L.RESULTS}/{arm}/plans/{plan_set}_not_planned.json',
                                        'sha256': sha(not_planned_path)},
                 'plans': entries}
        index_path = public/f'{plan_set}_plan_index.json'
        write_text(index_path, render(index))
        record = {'schema': L.SCHEMA_PRIVATE_PLANS, 'protocol_id': L.PROTOCOL_ID, 'plan_set': plan_set,
                  'created_utc': '2026-12-03T00:00:00+00:00', 'roots_manifest': str(self.roots_path),
                  'roots_manifest_sha256': sha(self.roots_path), 'public_index': str(index_path),
                  'public_index_sha256': sha(index_path), 'not_planned_record': str(not_planned_path),
                  'not_planned_record_sha256': sha(not_planned_path), 'prepared_manifest': None,
                  'prepared_manifest_sha256': None,
                  'plans': [e2_plans.private_entry(entry, paths, command) for entry, paths, command in private_entries]}
        write_text(private/f'{plan_set}_plans_private.json', render(record))

    def index_path(self, plan_set):
        return self.clone/L.index_relative(plan_set)

    def private_path(self, plan_set):
        return self.rp/plan_set/'plans'/f'{plan_set}_plans_private.json'

    def expectation(self, plan_set):
        """The plan set as predictions.json must bind it (launcher's set_expectation on the sandbox, with engine and
        ROI label for the plans entries)."""
        functions = e2_plans.load_harness(REPOSITORY)
        settings = {'root': self.clone.resolve(), 'revpriv': self.rp}
        value = L.set_expectation(settings, functions, plan_set)
        for plan_id, plan in value['plans'].items():
            expectation = L.plan_expectation(plan_set, plan_id)
            plan.update(engine=expectation['engine'], roi_label=expectation['roi_label'])
        return value

    def write_predictions(self, plan_sets, mutate=None, layout='plans'):
        """predictions.json in the layout of predict_states.py: every planned slot completed with a pair state, the
        not-planned slots of plans without input carried, every other plan set absent."""
        expected = {plan_set: self.expectation(plan_set) for plan_set in plan_sets if self.index_path(plan_set).is_file()}
        carried = []
        for plan_set in expected:
            for entry in read(self.index_path(plan_set))['plans']:
                carried += [{'plan_set': plan_set, 'plan_id': entry['plan_id'], 'engine': entry['engine'],
                             'planned': False, 'final_state': 'not_attempted',
                             'carried_over': {'final_state': 'not_attempted'}}
                            for _ in range(0 if entry.get('created') else entry.get('not_attempted_pairs') or 0)]
        predictions = predictions_document(expected, layout, carried=carried)
        if mutate is not None:
            mutate(predictions)
        write_text(self.clone/L.PREDICTIONS, render(predictions))
        return predictions

    def settings(self, plan_set, **overrides):
        """make_settings of the sandbox: stand-ins for preflight, verification, git, the host listing, the code freeze
        and the study-gate check of the index; the real e2_plans.d6_prerequisites and cited_deviation on the sandbox
        files; a fixed clock before the analysis cut-off."""
        clone = self.clone.resolve()
        values = dict(preflight=fake_preflight(self), verify_plans=fake_verify(self, plan_set),
                      committed_state=fake_committed(self.clone), host_processes=lambda: [], process_listing=lambda: [],
                      repository_status=lambda: [], push_state=lambda: {'remote_branches_containing_head': []},
                      poll_seconds=0.25, launcher_environment='ENV_TOOLS', now=lambda: SANDBOX_NOW,
                      committed_text=lambda relative: working_text(clone, relative), pushed=lambda relative: True,
                      cited_deviation=working_cited(clone), freeze_state=fake_freeze_state,
                      check_study_index=lambda name, verified: None)
        if self.harness == 'stub':
            values['harness_functions'] = lambda: e2_plans.load_harness(REPOSITORY)
        values.update(overrides)
        return L.make_settings(plan_set, self.clone, self.roots_path, self.roots, **values)

    def refusals(self, plan_set):
        folder = self.rp/plan_set/'launch_refusals'
        return sorted(folder.iterdir()) if folder.is_dir() else []

    def run_folders(self, plan_set, attempt=None):
        return L.run_folders({'root': self.clone.resolve(), 'revpriv': self.rp}, plan_set, attempt)

    def run_record(self, plan_set, attempt=None):
        return read(self.run_folders(plan_set, attempt)['public']/'run_record.json')

    def run_metadata(self, plan_set, attempt=None):
        return read(self.run_folders(plan_set, attempt)['public']/'run_metadata.json')

    def invocation(self, plan_id):
        path = self.stub_logs/f'{plan_id}.json'
        return read(path) if path.is_file() else None

    def evidence(self, plan_set):
        return L.attempt_evidence(self.settings(plan_set))


def harness_kind_is(box, kind):
    return box.harness == kind


def fake_preflight(box, passed=True, drop=(), untracked=(), wrong=None, not_required=()):
    """Stand-in for preflight.preflight: the sandbox's E2 code as committed files, every E2 file required."""
    def run():
        code = {path.relative_to(box.clone).as_posix(): sha(path)
                for path in sorted((box.clone/L.CODE_DIRECTORY).rglob('*.py'))}
        for relative in drop:
            code.pop(relative, None)
        code.update(wrong or {})
        required = sorted((set(L.E2_CODE) | {path for path in code if L.E2_FILE.fullmatch(path)})-set(not_required))
        public = {'schema': 'radaccord-revision-preflight-1', 'protocol_id': L.PROTOCOL_ID, 'experiment': 'synthetic',
                  'label': L.LABEL, 'checked_utc': L.now(), 'revision_freeze_sha256': L.REVISION_FREEZE_SHA256,
                  'protocol_files_sha256_now': {L.DEVIATIONS: '0'*64, L.PROTOCOL_MD: sha(box.clone/L.PROTOCOL_MD)},
                  'code_commit': 'd'*40, 'code_files_sha256': code, 'experiment_files': required,
                  'untracked_files_not_part_of_this_run': list(untracked),
                  'environments': {'ENV_PYR': {'equal_to_freeze': True}}, 'inventory_probe_sha256': 'e'*64,
                  'checks': {'synthetic_check': passed}, 'passed': passed}
        return passed, public, {'roots_path': 'synthetic'}
    return run


def fake_verify(box, plan_set, error=None):
    """Stand-in for e2_plans.verify_plan_set (whose own self-test covers it): the SHA-256 of the index and record."""
    def run():
        if error is not None:
            raise e2_plans.PlanError(error)
        index = read(box.index_path(plan_set))
        return {'summary': {'plan_set': plan_set, 'verified_plans': sum(bool(entry.get('created')) for entry in index['plans']),
                            'index_sha256': sha(box.index_path(plan_set)),
                            'private_record_sha256': sha(box.private_path(plan_set))}}
    return run


def fake_committed(root, overrides=None, branch=L.BRANCH):
    """Stand-in for committed_state: every existing file committed unchanged, with overrides per file."""
    def run(relatives):
        states = {}
        for relative in relatives:
            value = sha(Path(root)/relative) if (Path(root)/relative).is_file() else None
            states[relative] = {'in_head': value is not None, 'head_blob_sha256': value, 'worktree_sha256': value,
                                'status': '' if value else None, 'last_commit': 'c'*40 if value else None}
        for relative, change in (overrides or {}).items():
            if relative in states:
                states[relative].update(change)
        return {'commit': 'd'*40, 'branch': branch}, states
    return run


def working_text(root, relative):
    """Stand-in for e2_plans.committed_text in a synthetic repository without git: the working file is its HEAD blob."""
    try:
        return (Path(root)/relative).read_bytes().decode('utf-8')
    except (OSError, UnicodeDecodeError):
        return None


def with_working_text(function):
    """An e2_plans function that reads committed files (cited_deviation, e2_freeze_state), called in a synthetic
    repository without git: e2_plans.committed_text reads the working file for the duration of the call."""
    def call(*arguments, **options):
        original = e2_plans.committed_text
        e2_plans.committed_text = working_text
        try:
            return function(*arguments, **options)
        finally:
            e2_plans.committed_text = original
    return call


def working_cited(root):
    """settings['cited_deviation'] of a synthetic repository: e2_plans.cited_deviation on its working DEVIATIONS.md."""
    return lambda identifier, **options: with_working_text(e2_plans.cited_deviation)(root, identifier, **options)


def sandbox_deviations(utc='2026-12-04T00:00:00Z'):
    """DEVIATIONS.md of a synthetic repository: D1 records the launcher readings (the entry --print-amendment prints),
    D2 names E2d, E2e_hippocampus, E2e_prostate and E2a, D3 names no item."""
    text = DEVIATIONS_HEAD+L.amendment_text(DEVIATIONS_HEAD, utc=utc)
    for title, reason in SYNTHETIC_ENTRIES:
        text += (f'\n### D{e2_plans.next_entry_number(text)}: {title}\n- UTC time: 2026-12-05T00:00:00Z\n'
                 f'- Reason: synthetic entry of the launcher self-test; {reason}\n')
    return text


def write_d6_records(root, changes=None):
    """Synthetic run records of E5, E6b, E3 and E4 (D6), in the schema each launcher writes
    (e2_plans.RUN_RECORD_SCHEMAS; E6b a started study-mode run). changes: {item: fields to change, or None to remove
    the record}."""
    for item in e2_plans.D6_ITEMS:
        change = (changes or {}).get(item, {})
        path = Path(root)/L.RESULTS/item/'run_record.json'
        if change is None:
            path.unlink(missing_ok=True)
            continue
        record = {'schema': e2_plans.RUN_RECORD_SCHEMAS[item], 'protocol_id': L.PROTOCOL_ID, 'experiment': item,
                  'note': 'synthetic run record of the E2 launcher self-test'}
        if item == 'E6b':
            record.update(mode='study', started=True)
        record.update(change)
        write_text(path, render(record))


def fake_freeze_state(current, named):
    """Stand-in for e2_plans.e2_freeze_state in a sandbox (test A runs the real function on a synthetic repository):
    no earlier passed E2 record binds other SHA-256 values, so a --deviation refuses."""
    problems = ['--deviation applies only when an E2 file differs from an earlier passed E2 record'] if named else []
    return {'records': [], 'differing': {}, 'covered_by': {}, 'deviations': [], 'problems': problems,
            'passed': not problems}


class UncreatedJob:
    """A required job object that could not be created (a ControllerJob without a handle)."""

    required, handle, created = True, None, False

    def __init__(self):
        self.errors = ['CreateJobObjectW:synthetic']

    def creationflags(self):
        return 0

    def assign(self, process):
        return False

    def close(self):
        pass

    def record(self, started=None):
        return {'required': True, 'created': self.created, 'controllers_assigned': 0, 'controllers_started': started,
                'errors': list(self.errors)}


class FlakyJob(UncreatedJob):
    """A required job object whose assignment fails from controller fail_from on; that process is killed, as
    ControllerJob kills a suspended controller it cannot assign. No real job object (created False)."""

    handle = 'synthetic'

    def __init__(self, fail_from=2):
        super().__init__()
        self.errors, self.fail_from, self.calls = [], fail_from, 0

    def assign(self, process):
        self.calls += 1
        if self.calls < self.fail_from:
            return True
        self.errors.append('AssignProcessToJobObject')
        process.kill()
        process.wait()
        return False


def launch_in_driver(box, plan_set, ready, order_exceptions=None):
    """launch() of plan_set in a launcher process of its own (driver_main), polled until ready() holds (at most 90 s)
    or the process ends. Returns the process and its open output file."""
    description = box.base/'driver.json'
    write_text(description, json.dumps({'base': str(box.base.parent), 'name': box.base.name, 'harness': box.harness,
                                        'plan_set': plan_set, 'order_exceptions': order_exceptions or {},
                                        'pid_file': str(box.base/'driver.pid')}))
    write_text(box.base/'driver.py', DRIVER)
    environment = child_environment()
    environment[STUB_VARIABLE] = str(box.control_path)
    stdout = (box.base/'driver_stdout.txt').open('wb')
    driver = subprocess.Popen([REAL['environments']['ENV_TOOLS'], '-I', '-B', '-X', 'utf8', str(box.base/'driver.py'),
                               str(HERE), str(description)], env=environment, stdout=stdout, stderr=subprocess.STDOUT)
    deadline = time.time()+90
    while time.time() < deadline and not ready() and driver.poll() is None:
        time.sleep(0.5)
    return driver, stdout


def sandbox_processes(box):
    """Python processes other than this one whose command line names the sandbox (not processes_naming: a killed
    launcher and its controllers are descendants of this process)."""
    return [item['pid'] for item in L.python_processes() or [] if item['pid'] != os.getpid() and
            item['command'] and str(box.base).lower() in item['command'].lower()]


def end_driver(box, driver, stdout):
    """Kill the launcher process of launch_in_driver (its job object ends the controllers); returns the processes that
    still name the sandbox after at most 30 s."""
    pid = int((box.base/'driver.pid').read_text(encoding='utf-8'))
    subprocess.run(['taskkill', '/F', '/PID', str(pid)], capture_output=True, check=False)
    driver.wait(timeout=60)
    stdout.close()
    deadline = time.time()+30
    while time.time() < deadline and sandbox_processes(box):
        time.sleep(0.5)
    return sandbox_processes(box)


def driver_main(description):
    """Launcher process of test B8: launch() in the sandbox, so that the self-test can end this process."""
    desc = read(description)
    box = Sandbox.attach(desc['base'], desc['name'], desc['harness'])
    os.environ[STUB_VARIABLE] = str(box.control_path)
    write_text(desc['pid_file'], str(os.getpid()))
    return L.launch(box.settings(desc['plan_set'], order_exceptions=desc['order_exceptions']))


# ------------------------------------------------------------------ A: logic

def part_a(scratch):
    folder = scratch/'A'
    folder.mkdir()
    roots = {'roots': {'CLONE': str(folder/'clone'), 'REVPRIV': str(folder)},
             'environments': {'ENV_PYR': str(folder/'env'/'pyr'/'python.exe'),
                              'ENV_MIRP_B': str(folder/'env'/'mirp'/'python.exe')}}
    (folder/'clone').mkdir()
    write_text(folder/'roots.json', json.dumps(roots))
    plan_count = 0
    for plan_set in L.PLAN_SETS:
        ids = L.expected_plan_ids(plan_set)
        check(len(ids) == (2 if plan_set in ('E2b', 'E2c_full') else 4) and len(set(ids)) == len(ids),
              f'A: {plan_set}: {len(ids)} plans in index order')
        settings = L.make_settings(plan_set, folder/'clone', folder/'roots.json', roots, preflight=None, verify_plans=None,
                                   committed_state=None, host_processes=None)
        for plan_id in ids:
            expectation = L.plan_expectation(plan_set, plan_id)
            item = {'kind': expectation['kind'], 'engine': expectation['engine'], 'roi_label': expectation['roi_label']}
            generated = e2_plans.run_settings(plan_set, item)
            wanted = L.expected_run_settings(plan_set, expectation)
            check(all(L.canonical(generated[key]) == L.canonical(value) for key, value in wanted.items()) and
                  not L.run_settings_problems(plan_set, expectation, generated),
                  f'A: {plan_id}: the protocol run settings equal e2_plans.run_settings '
                  f"(timeout {wanted['timeout_seconds_per_pair']} s, cap {wanted['memory_cap_mib']}, "
                  f"vectors {wanted['retain_native_vectors']}, workers {wanted['max_concurrent_workers']}, "
                  f"options {wanted['harness_options']})")
            ours = L.run_paths(settings, plan_id)
            theirs = e2_plans.run_paths(SimpleNamespace(clone=(folder/'clone').resolve()), roots, plan_set, plan_id)
            command = e2_plans.harness_command(roots, plan_set, {'settings': generated}, theirs)
            check(ours == theirs and L.expected_command(settings, plan_set, expectation, ours) == command,
                  f'A: {plan_id}: run folders and harness command equal those of e2_plans.py')
            plan_count += 1
    check(plan_count == 24, 'A: 24 plans across the 7 plan sets')
    expectation = L.plan_expectation('E2e_prostate', 'E2e_prostate_label2_mirp')
    check(expectation == {'engine': 'mirp', 'environment': 'ENV_MIRP_B', 'collection': 'Task05_Prostate',
                          'kind': 'full_released_volume', 'roi_label': 2, 'context_mm': None} and
          L.plan_expectation('E2c', 'E2c_ctx60_pyradiomics')['context_mm'] == 60 and
          L.plan_expectation('E2d', 'E2d_lung_mirp')['collection'] == 'Task06_Lung' and
          L.plan_expectation('E2d', 'E2d_lung_mirp')['context_mm'] == 10, 'A: plan expectations (label, context, collection)')

    # Every refusal of the run-settings check.
    base = L.expected_run_settings('E2d', L.plan_expectation('E2d', 'E2d_heart_pyradiomics'))
    def problems(plan_set, plan_id, change):
        value = deepcopy(L.expected_run_settings(plan_set, L.plan_expectation(plan_set, plan_id)))
        change(value)
        return L.run_settings_problems(plan_set, L.plan_expectation(plan_set, plan_id), value)
    cases = [
        ('E2d', 'E2d_heart_pyradiomics', lambda value: value.update(timeout_seconds_per_pair=1800), 'timeout'),
        ('E2a', 'E2a_lung_mirp', lambda value: value.update(timeout_seconds_per_pair=300), 'timeout'),
        ('E2c', 'E2c_ctx30_mirp', lambda value: value.update(timeout_seconds_per_pair=1800.0), 'timeout float'),
        ('E2d', 'E2d_heart_pyradiomics', lambda value: value['harness_options'].extend(['--vector-dir', '<vector_dir>']),
         'vector dir in E2d'),
        ('E2e_hippocampus', 'E2e_hippocampus_label2_pyradiomics',
         lambda value: value.update(harness_options=['--memory-cap-mib', '12288', '--label', '1']), 'wrong label'),
        ('E2e_prostate', 'E2e_prostate_label1_mirp', lambda value: value.update(harness_options=['--memory-cap-mib', '12288']),
         'label missing'),
        ('E2a', 'E2a_heart_pyradiomics', lambda value: value.update(harness_options=['--vector-dir', '<vector_dir>'],
                                                                     memory_cap_mib=None), 'cap missing'),
        ('E2c', 'E2c_ctx60_pyradiomics', lambda value: value.update(harness_options=['--vector-dir', '<vector_dir>',
                                                                                      '--memory-cap-mib', '12288']),
         'cap on a context crop'),
        ('E2b', 'E2b_mirp', lambda value: value.update(environment='ENV_MIRP_A'), 'environment'),
        ('E2c_full', 'E2c_full_pyradiomics', lambda value: value['harness_options'].extend(['--timeout-seconds', '1800']),
         '--timeout-seconds given'),
        ('E2b', 'E2b_pyradiomics', lambda value: value.update(retain_native_vectors=1), 'vectors flag not boolean'),
        ('E2d', 'E2d_lung_mirp', lambda value: value.update(max_concurrent_workers=1), 'concurrency'),
        ('E2e_prostate', 'E2e_prostate_label2_pyradiomics', lambda value: value.update(roi_label=1), 'ROI label'),
    ]
    for plan_set, plan_id, change, name in cases:
        check(problems(plan_set, plan_id, change), f'A: run settings refused: {name} ({plan_id})')
    check(L.run_settings_problems('E2d', L.plan_expectation('E2d', 'E2d_heart_pyradiomics'), None) and
          not L.run_settings_problems('E2d', L.plan_expectation('E2d', 'E2d_heart_pyradiomics'), base),
          'A: run settings: missing refused, protocol values accepted')

    # Predictions.
    slots = [{'slot': index, 'mode': 'coverage', 'input_id': f'in_{index//2}', 'source_kind': 'image', 'modality': 'mr',
              'engine': 'pyradiomics', 'workflow': ('identity_mr', 'cubic_2_mr')[index % 2], 'collection': 'Task02_Heart',
              'repeat': 0, 'order': 'AB', 'config_sha256': 'a'*64} for index in range(4)]
    expected = {'E2d': {'index_sha256': 'a'*64, 'not_planned_sha256': 'b'*64, 'private_record_sha256': 'c'*64,
                        'plans': {'P1': {'plan_sha256': '1'*64, 'freeze_sha256': '2'*64,
                                         'harness_input_manifest_sha256': '3'*64, 'planned_slots': 4, 'slots': slots},
                                  'P2': {'plan_sha256': '4'*64, 'freeze_sha256': '5'*64,
                                         'harness_input_manifest_sha256': '6'*64, 'planned_slots': 1,
                                         'slots': slots[:1]}}}}
    carried = [{'plan_set': 'E2d', 'plan_id': 'P3', 'planned': False, 'final_state': 'not_attempted'}]
    def predictions(layout='plans', states=None):
        return predictions_document(expected, layout, states, carried)
    for layout in ('plans', 'flat'):
        found, covered = L.check_predictions(predictions(layout), expected, complete=True)
        check(found == [] and covered == {
            'P1': {'planned_slots': 4, 'covered': 4, 'predicted': 4, 'covered_without_prediction': {}},
            'P2': {'planned_slots': 1, 'covered': 1, 'predicted': 1, 'covered_without_prediction': {}}},
              f'A: predictions ({layout} layout of predict_states.py) bind the plan set and cover every planned slot; '
              'absent sets and carried not-planned slots are not read')
        found, covered = L.check_predictions(predictions(layout, {('P1', 1): 'failed'}), expected, complete=True)
        check(found == [] and covered['P1']['predicted'] == 3 and
              covered['P1']['covered_without_prediction'] == {'failed': 1},
              f'A: predictions ({layout} layout): a slot that E2-P did not complete is covered without prediction')
    def refused_predictions(change, fragment, name, complete=True, layout='plans'):
        value = predictions(layout)
        change(value)
        found, _ = L.check_predictions(value, expected, complete=complete)
        check(any(fragment in text for text in found), f'A: predictions refused ({layout} layout): {name} ({fragment!r})')
    record = lambda value: value['plan_set_records']['E2d']
    plan_entry = lambda value, plan_id: next(item for item in record(value)['plans'] if item['plan_id'] == plan_id)
    entries = lambda value, plan_id: value['plans'][plan_id]['slots']
    flat_entries = lambda value, plan_id: [item for item in value['slots'] if item.get('plan_id') == plan_id and
                                           item['planned']]
    for change, fragment, name in (
            (lambda value: value['plans'].pop('P2'), 'P2: the plans entry of predictions.json is missing',
             'a plans entry missing'),
            (lambda value: value['plans']['P1'].update(plan_sha256='9'*64), 'P1: the plans entry of predictions.json',
             'a plans entry with another plan SHA-256'),
            (lambda value: value['plans']['P1'].update(plan_set='E2a'), 'P1: the plans entry of predictions.json',
             'a plans entry of another plan set'),
            (lambda value: value['plans']['P1'].update(planned_slots=3), 'P1: the plans entry of predictions.json',
             'a plans entry with another slot count'),
            (lambda value: value['unpredicted_slots'].append(dict(entries(value, 'P2')[0], final_state='failed',
                                                                   predicted_pair_state=None)),
             'duplicate planned slot entries', 'a slot both predicted and unpredicted'),
            (lambda value: entries(value, 'P1')[0].update(final_state='failed', predicted_pair_state=None),
             'listed among the predicted slots', 'a slot E2-P did not complete among the predicted slots'),
            (lambda value: value['unpredicted_slots'].append(dict(carried[0])), 'not planned slot entries of their plan',
             'a carried slot among the unpredicted slots'),
            (lambda value: entries(value, 'P1').append(dict(entries(value, 'P2')[0])),
             'not planned slot entries of their plan', 'a slot listed under another plan'),
            (lambda value: entries(value, 'P1')[0].update(prediction={'pair_state': 'satisfied'}),
             'without a predicted pair state', 'conflicting predicted_pair_state and prediction.pair_state'),
            (lambda value: value.update(plans=7), 'neither a list nor an object', 'plans neither list nor object'),
            (lambda value: value.update(unpredicted_slots={}), 'unpredicted_slots is not a list', 'unpredicted not a list'),
            (lambda value: value.update(plan_sets={}), 'both plan_set_records and plan_sets', 'both record names'),
            (lambda value: value.pop('plan_set_records'), 'no plan-set records', 'no plan-set records'),
            (lambda value: value['plans'].update(P9={'plan_id': 'P9', 'plan_set': 'E2d', 'slots': []}),
             'holds plans that no plan index lists: P9', 'a plans entry of an unknown plan, at the first launch')):
        refused_predictions(change, fragment, name)
    for change, fragment, name in (
            (lambda value: value['slots'].remove(flat_entries(value, 'P1')[0]), 'P1: 1 of 4 planned slots are not in '
             'predictions.json', 'a planned slot missing'),
            (lambda value: flat_entries(value, 'P1')[0].update(final_state='failed'), 'did not complete but that carry a '
             'prediction', 'a failed slot with a prediction'),
            (lambda value: flat_entries(value, 'P1')[0]['prediction'].update(pair_state='violated'),
             'predicting violated', 'violated predicted'),
            (lambda value: value['slots'].append(dict(flat_entries(value, 'P2')[0], plan_id='P9')),
             'holds plans that no plan index lists: P9', 'slots of an unknown plan, at the first launch'),
            (lambda value: value.pop('slots'), 'no plans and no slots list', 'no slot list')):
        refused_predictions(change, fragment, name, layout='flat')
    for change, fragment, name in (
            (lambda value: value['plan_set_records'].pop('E2d'), 'E2d: predictions.json does not hold this plan set',
             'plan set missing'),
            (lambda value: record(value).update(status='absent'), 'does not hold this plan set', 'plan set absent'),
            (lambda value: record(value).update(index_sha256='9'*64), 'binds another index_sha256', 'plan index'),
            (lambda value: record(value).update(private_plan_record_sha256='9'*64),
             'binds another private_plan_record_sha256', 'private plan record'),
            (lambda value: record(value).update(not_planned_sha256='9'*64), 'binds another not_planned_sha256',
             'not-planned record'),
            (lambda value: plan_entry(value, 'P1').update(plan_sha256='9'*64), 'P1: predictions.json binds another '
             'plan_sha256', 'plan SHA-256'),
            (lambda value: plan_entry(value, 'P1').update(freeze_sha256='9'*64), 'freeze_sha256', 'freeze SHA-256'),
            (lambda value: plan_entry(value, 'P2').update(harness_input_manifest_sha256='9'*64),
             'harness_input_manifest_sha256', 'input manifest SHA-256'),
            (lambda value: plan_entry(value, 'P1').update(planned_slots=5), 'planned_slots', 'planned-slot count'),
            (lambda value: record(value)['plans'].append({'plan_id': 'P9'}), 'differ from the created plans',
             'an extra plan in the plan-set record'),
            (lambda value: record(value)['plans'].pop(), 'differ from the created plans', 'a plan missing from the record'),
            (lambda value: entries(value, 'P1').pop(0), 'P1: 1 of 4 planned slots are not in predictions.json',
             'a planned slot missing'),
            (lambda value: entries(value, 'P1').append(dict(entries(value, 'P1')[0])), 'duplicate planned slot entries',
             'a duplicate slot entry'),
            (lambda value: entries(value, 'P1')[1].update(order='BA'), 'not planned slots of the plan',
             'descriptor differs (order)'),
            (lambda value: entries(value, 'P1')[2].update(slot=2.0), 'not planned slots of the plan',
             'slot index written as a float'),
            (lambda value: entries(value, 'P1')[0].update(slot_descriptor=dict(slots[0], repeat=1)),
             'not planned slots of the plan', 'a slot_descriptor that differs (repeat)'),
            (lambda value: entries(value, 'P1')[0].update(mode='timing'), 'not planned slots of the plan',
             'descriptor differs (mode given)'),
            (lambda value: entries(value, 'P1')[0].pop('config_sha256'), 'without the descriptor fields',
             'a descriptor field missing'),
            (lambda value: entries(value, 'P1')[0].update(plan_set='E2a'), 'of another plan set', 'another plan set'),
            (lambda value: entries(value, 'P1')[0].update(predicted_pair_state='violated'),
             'predicting violated, which is never predicted', 'violated predicted'),
            (lambda value: entries(value, 'P1')[0].pop('predicted_pair_state'), 'completed slot entries without a '
             'predicted pair state', 'a completed slot without prediction'),
            (lambda value: entries(value, 'P1')[0].update(predicted_pair_state='U'), 'without a predicted pair state',
             'an abbreviated pair state'),
            (lambda value: entries(value, 'P1')[0].update(final_state='failed'), 'did not complete but that carry a '
             'prediction', 'a failed slot with a prediction'),
            (lambda value: entries(value, 'P1')[0].update(final_state='done'), 'without an E2-P final state',
             'an unknown final state'),
            (lambda value: entries(value, 'P1')[0].pop('planned'), 'not planned slot entries of their plan',
             'no planned flag'),
            (lambda value: value.update(schema='radaccord-revision-e2-predictions-1'), 'schema', 'another schema'),
            (lambda value: value.update(protocol_id='other'), 'another protocol', 'another protocol'),
            (lambda value: value.update(label=L.LABEL+' (draft)'), 'Section 0.2 label', 'another label'),
            (lambda value: value['plan_set_records'].update(E2b={'status': 'present', 'plans': []}),
             'plan sets without a plan index: E2b', 'a plan set without index, at the first launch')):
        refused_predictions(change, fragment, name)
    for layout in ('plans', 'flat'):
        value = predictions(layout)
        value['plan_set_records' if layout == 'plans' else 'plan_sets']['E2b'] = {'status': 'present', 'plans': []}
        if layout == 'plans':
            value['plans']['P9'] = {'plan_id': 'P9', 'plan_set': 'E2b', 'slots': []}
        else:
            value['slots'].append(dict(value['slots'][0], plan_id='P9'))
        check(L.check_predictions(value, expected, complete=False)[0] == [], f'A: predictions ({layout} layout): other '
              'plan sets and plans are not read after the first launch (the SHA-256 is then fixed)')
    check(L.check_predictions([], expected, True)[0] == ['predictions.json is not a JSON object'], 'A: predictions: not '
          'an object')

    # Code rule.
    code = {relative: '0'*64 for relative in L.E2_CODE}
    code[f'{L.CODE_DIRECTORY}/analysis/e2_analysis.py'] = '1'*64
    code[L.LAUNCHER] = sha(HERE/'run_e2.py')
    required = sorted(code)
    settings = {'e2_code': L.E2_CODE, 'launcher_file': HERE/'run_e2.py'}
    public = {'code_files_sha256': code, 'experiment_files': required, 'untracked_files_not_part_of_this_run': []}
    check(L.code_rule(public, settings)['passed'], 'A: code rule: every E2 file committed and required')
    def refused_code(change, fragment, name):
        value = deepcopy(public)
        change(value)
        rule = L.code_rule(value, settings)
        check(not rule['passed'] and any(fragment in text for text in rule['problems']), f'A: code rule refused: {name}')
    refused_code(lambda value: value['code_files_sha256'].pop(f'{L.CODE_DIRECTORY}/predict_states.py'), 'not committed',
                 'predict_states.py not committed')
    refused_code(lambda value: value['untracked_files_not_part_of_this_run'].append(f'{L.CODE_DIRECTORY}/e2_draft.py'),
                 'untracked E2 files', 'an untracked E2 file')
    refused_code(lambda value: value['untracked_files_not_part_of_this_run'].append(
        f'{L.CODE_DIRECTORY}/analysis/e2_tables.py'), 'untracked E2 files', 'an untracked E2 analysis file')
    refused_code(lambda value: value['code_files_sha256'].pop(f'{L.CODE_DIRECTORY}/analysis/e2_analysis.py'),
                 'no E2 analysis script', 'no E2 analysis script')
    refused_code(lambda value: value['experiment_files'].remove(f'{L.CODE_DIRECTORY}/e2_plans.py'),
                 'preflight did not require', 'a file preflight did not require')
    refused_code(lambda value: value['code_files_sha256'].update({L.LAUNCHER: '2'*64}), 'running launcher differs',
                 'the running launcher differs from its committed bytes')
    check(not L.code_rule(None, settings)['passed'], 'A: code rule refused: no preflight record')

    # Committed-state rule.
    good = {'in_head': True, 'head_blob_sha256': '3'*64, 'worktree_sha256': '3'*64, 'status': ''}
    check(L.is_committed(good), 'A: committed: in HEAD, clean, bytes equal')
    for change, name, words in ((dict(in_head=False, head_blob_sha256=None), 'not in HEAD', 'not in HEAD'),
                                (dict(status='M '), 'staged change', 'status M'),
                                (dict(status=' M'), 'working-tree change', 'status M'),
                                (dict(status='?? x'), 'untracked', 'status ??'),
                                (dict(worktree_sha256='4'*64), 'bytes differ from the HEAD blob',
                                 'working file differs from HEAD'),
                                (dict(worktree_sha256=None, in_head=False, head_blob_sha256=None), 'missing', 'missing')):
        state = dict(good, **change)
        check(not L.is_committed(state) and L.describe_state(state) == words, f'A: committed refused: {name}')

    # Order (E2-L05), the analysis cut-off (E2-L11), the code freeze (E2-L07) and the binding of the readings (E2-L12).
    order_checks(folder)
    cutoff_checks(folder)
    freeze_checks(folder)
    binding_checks(folder)

    # Host processes.
    interpreter, scripts = folder/'env'/'python.exe', folder/'clone'/'scripts'
    own = f'{interpreter} -I -B -X utf8 {scripts/"revision_2026_12"/"run_e2.py"} e2d --roots x'
    listing = [{'pid': 100, 'parent': 1, 'command': own}, {'pid': 101, 'parent': 100, 'command': own},
               {'pid': 102, 'parent': 101, 'command': f'python -I {scripts/"revision_2026_12"/"revision_harness.py"} -x'},
               {'pid': 103, 'parent': 102, 'command': 'python revision_harness.py --worker-slot 0'},
               {'pid': 200, 'parent': 1, 'command': f'{interpreter} {scripts/"revision_2026_12"/"run_e1.py"}'},
               {'pid': 201, 'parent': 1, 'command': None},
               {'pid': 202, 'parent': 1, 'command': 'python -m http.server'},
               {'pid': 203, 'parent': 1, 'command': f'python {scripts/"run_operational_benchmark.py"} --engine x'}]
    others = L.other_revision_processes(listing, own_pid=101)
    check(sorted(item['pid'] for item in others) == [200, 201, 203] and
          {item['script'] for item in others} == {'run_e1.py', 'command line not readable', 'run_operational_benchmark.py'}
          and all(set(item) == {'pid', 'name', 'reason', 'script'} and item['name'] == item['script'] for item in others),
          'A: host: own process tree and its redirector excluded; other launchers, frozen harness and unreadable '
          'command lines counted; unrelated Python processes ignored (e2_plans.other_revision_processes, items '
          '{pid, name, reason, script})')
    check(L.other_revision_processes([], own_pid=1) == [], 'A: host: an empty listing gives no process')
    attempt = folder/'rp'/'E2d'/'run'
    naming = L.processes_naming([attempt], listing=[
        {'pid': 300, 'parent': 1, 'command': f'python x.py --output {str(attempt).upper()}{os.sep}x'},
        {'pid': 301, 'parent': 1, 'command': 'python y.py'}, {'pid': 302, 'parent': 1, 'command': None},
        {'pid': 303, 'parent': 999, 'command': f'python z.py --output {attempt}'}], own_pid=999)
    check([item['pid'] for item in naming] == [300], 'A: close-out: processes naming the attempt folders are found '
          '(case-insensitive); the own process tree is not counted')
    check(L.script_name(f'"{folder/"a b"/"python.exe"}" "{folder/"x y"/"run_e2.py"}" e2d') == 'run_e2.py' and
          L.script_name('python -c pass') == 'python', 'A: host: script names are path-free')

    # Launcher lock.
    first, second = L.LauncherLock(folder), L.LauncherLock(folder)
    check(first.acquire() and not second.acquire(), 'A: lock: a second holder is refused')
    first.release()
    check(second.acquire(), 'A: lock: released, then acquired again')
    second.release()

    # Tolerant ledger reader.
    ledger = folder/'cases.jsonl'
    ledger.write_bytes(b'{"slot": 0}\n{"slot": 1}\nnot json\n{"slot": 2')
    records, info = L.read_jsonl(ledger)
    check([item['slot'] for item in records] == [0, 1] and info['unreadable_lines'] == 1 and info['truncated_final_line'],
          'A: ledger reader: complete lines read, an unreadable line counted, a truncated final line flagged')
    check(L.read_jsonl(folder/'absent.jsonl') == ([], {'exists': False, 'records': 0, 'unreadable_lines': 0,
                                                       'truncated_final_line': False}), 'A: ledger reader: absent file')

    # Final states in the terms of the frozen aggregator (E2-L08) and harness-record checks.
    expectation = L.plan_expectation('E2a', 'E2a_heart_pyradiomics')
    plan_slots = [dict(slots[0], slot=index, input_id=f'in_{index}', workflow='identity_mr') for index in range(8)]
    output, logs = folder/'out'/'E2a_heart_pyradiomics', folder/'logs'/'E2a_heart_pyradiomics'
    output.mkdir(parents=True)
    logs.mkdir(parents=True)
    window = {'power_before': {}, 'power_after': {}}
    watchdog = {'cap_mib': 12288.0}
    common = {'revision_worker_window': window, 'revision_memory_watchdog': watchdog}
    rows = [dict(plan_slots[0], completed=True, **common),
            dict(plan_slots[1], completed=False, reason_code='worker_timeout', **common),
            dict(plan_slots[2], completed=False, reason_code='memory_cap', **common),
            dict(plan_slots[3], completed=False, reason_code='worker_incomplete', worker_exit_code=1, **common),
            dict(plan_slots[4], completed=False, reason_code='worker_record_unavailable', **common),
            dict(plan_slots[5], completed=False, **common)]
    write_text(output/'cases.jsonl', ''.join(json.dumps(row)+'\n' for row in rows))
    write_text(output/'attempt_starts.jsonl', ''.join(json.dumps(dict(slot))+'\n' for slot in plan_slots[:7]))
    write_text(output/'planned_slots.json', json.dumps(plan_slots, indent=2))
    write_text(output/'run_metadata.json', json.dumps({
        'plan_sha256': '5'*64, 'freeze_sha256': '6'*64, 'engine': 'pyradiomics', 'mode': 'coverage', 'planned': 8,
        'revision': {'harness_sha256': '7'*64, 'timeout_seconds_per_pair': 1800, 'native_vectors_retained': True,
                     'options': {'label': 1, 'memory_cap_mib': 12288.0, 'e4_session': False, 'perturbation': None}}}))
    controller = {'plan_id': 'E2a_heart_pyradiomics', 'order': 1, 'engine': 'pyradiomics', 'environment': 'ENV_PYR',
                  'paths': {'output': str(output), 'logs': str(logs), 'vectors': str(folder/'vectors'/'none')},
                  'stdout': folder/'absent.txt', 'exit_code': 0, 'started_utc': L.now()}
    plan = {'plan_id': 'E2a_heart_pyradiomics', 'engine': 'pyradiomics', 'expectation': expectation,
            'plan_sha256': '5'*64, 'freeze_sha256': '6'*64, 'slots': plan_slots, 'index_harness': {'sha256': '7'*64}}
    outcome = L.plan_outcome({'plan_set': 'E2a'}, controller, plan)
    failed = {'memory_cap': 1, 'reason_code_missing': 1, 'worker_incomplete': 1, 'worker_record_unavailable': 1}
    check(outcome['final_state_counts'] == {'completed': 1, 'failed': 4, 'timeout': 1, 'started_without_record': 1,
                                            'unstarted': 1} and outcome['failed_reason_codes'] == failed and
          outcome['reason_codes_by_final_state'] == {
              'failed': failed, 'timeout': {'worker_timeout': 1},
              'started_without_record': {'attempt_start_without_ledger_row': 1}, 'unstarted': {'not_started': 1}} and
          [item['final_state'] for item in outcome['slots']] == ['completed', 'timeout', 'failed', 'failed', 'failed',
                                                                 'failed', 'started_without_record', 'unstarted'],
          'A: final states in the terms of the frozen aggregator (E2-L08): completed; timeout (worker_timeout); failed '
          'with the code of its row (memory_cap, worker_incomplete, worker_record_unavailable; reason_code_missing for '
          'a row without one); started_without_record only for an attempt start without a ledger row; unstarted')
    check(outcome['harness_record_checks_passed'] and outcome['worker_started'] and
          outcome['harness_record_checks']['summary_planned_equals_plan'] is None,
          'A: harness-record checks pass on consistent records (summary absent: not assessed)')
    metadata = read(output/'run_metadata.json')
    for change, key in ((lambda value: value['revision']['options'].update(label=2), 'options_as_planned'),
                        (lambda value: value['revision']['options'].update(memory_cap_mib=None), 'options_as_planned'),
                        (lambda value: value['revision'].update(timeout_seconds_per_pair=300), 'timeout_equals_protocol'),
                        (lambda value: value['revision'].update(native_vectors_retained=False),
                         'vectors_retained_as_planned'),
                        (lambda value: value.update(freeze_sha256='8'*64), 'run_metadata_binds_plan_and_freeze'),
                        (lambda value: value['revision'].update(harness_sha256='9'*64), 'harness_sha256_equals_index')):
        changed = deepcopy(metadata)
        change(changed)
        result = L.harness_record_checks({'plan_set': 'E2a'}, plan, rows, changed, plan_slots, None)
        check(result[key] is False, f'A: harness-record check fails when the records differ: {key}')
    result = L.harness_record_checks({'plan_set': 'E2a'}, plan, [dict(rows[0], revision_label=2)], metadata, plan_slots, None)
    check(result['ledger_rows_label'] is False, 'A: harness-record check: a label-1 plan with revision_label fails')
    plan_e2e = dict(plan, expectation=L.plan_expectation('E2e_hippocampus', 'E2e_hippocampus_label2_pyradiomics'))
    result = L.harness_record_checks({'plan_set': 'E2e_hippocampus'}, plan_e2e, rows, None, None, None)
    check(result['ledger_rows_label'] is False and result['run_metadata_binds_plan_and_freeze'] is None,
          'A: harness-record check: a label-2 plan without revision_label 2 fails')

    precedence_checks(folder)
    watch_checks(folder)
    refusal_move_checks(folder)
    interface_checks()
    text = L.clarifications_text(sandbox_deviations())
    lines = text.splitlines()
    # One numbered item per reading; the sub-bullets of E2-L07 and E2-L08 (indented by four spaces) stay nested.
    numbered = [line for line in lines[2:] if not line.startswith('    ')]
    check(f'`{L.readings_sha256()}` in D1' in lines[0] and L.E2_SECTION_NAME in lines[0] and lines[1] == '' and
          not L.PATH_PATTERN.search(text) and not any(line.startswith('## ') for line in lines) and
          [line.split('**')[1] for line in numbered] == [entry['id'] for entry in L.LAUNCH_READINGS] ==
          [f'E2-L{number:02d}' for number in range(1, 13)] and
          [line.split('. ', 1)[0] for line in numbered] == [str(number) for number in range(1, 13)] and
          '\n'.join(lines[2:]) == '\n'.join(f"{position}. **{entry['id']}** (Section {entry['sections']}): "
                                            f"{entry['rule']}" for position, entry in
                                            enumerate(L.LAUNCH_READINGS, start=1)) and
          [entry['id'] for entry in L.LAUNCH_READINGS if '\n' in entry['rule']] == ['E2-L07', 'E2-L08'] and
          L.clarifications_text(DEVIATIONS_HEAD) == text,
          f'A: launcher readings: 12 readings (E2-L01 to E2-L12; E2-L07 and E2-L08 with sub-bullets), SHA-256 '
          f'{L.readings_sha256()[:12]}...; the CLARIFICATIONS.md block numbers them verbatim, names its entry (D1) and '
          'the E2 section, holds no section heading and is path-free')


def order_checks(folder):
    """E2-L05 (Section 4 as amended by D6 and D7) on a synthetic repository: the D6 run records through
    e2_plans.d6_prerequisites, earlier E2 plan sets and their technical retries, a later set with an attempt, and
    --order-exception ITEM=D<k> (e2_plans.cited_deviation on the working DEVIATIONS.md) or ITEM=absent (the committed
    predictions.json); then the parsing of --order-exception."""
    root, revpriv = folder/'order', folder/'order_rp'
    write_d6_records(root)
    write_text(root/L.DEVIATIONS, DEVIATIONS_HEAD+L.amendment_text(DEVIATIONS_HEAD, utc='2026-12-04T00:00:00Z')+''.join(
        f'\n### D{number}: Synthetic entry {number}\n- UTC time: 2026-12-05T00:00:00Z\n- Reason: {reason}\n'
        for number, reason in ((30, 'synthetic order exception; it names E2d and E2a.'),
                               (31, 'synthetic entry; it names no item.'))))
    where = {'root': root, 'revpriv': revpriv}

    def settings(plan_set, exceptions=None):
        return {'plan_set': plan_set, 'root': root, 'revpriv': revpriv, 'order_exceptions': dict(exceptions or {}),
                'd6_prerequisites': lambda: e2_plans.d6_prerequisites(root), 'cited_deviation': working_cited(root),
                'committed_text': lambda relative: working_text(root, relative)}

    def order_refused(plan_set, exceptions, fragment, name):
        found = L.order_state(settings(plan_set, exceptions))['problems']
        check(len(found) == 1 and fragment in found[0], f'A: order refused: {name} ({fragment!r})')

    def run_record(plan_set, attempt=None):
        write_text(L.run_folders(where, plan_set, attempt)['public']/'run_record.json',
                   render({'schema': L.SCHEMA_RUN_RECORD, 'protocol_id': L.PROTOCOL_ID, 'plan_set': plan_set}))

    def predictions(**statuses):
        write_text(root/L.PREDICTIONS, render({'schema': L.SCHEMA_PREDICTIONS, 'plans': {}, 'plan_set_records': {
            plan_set: {'status': status} for plan_set, status in statuses.items()}}))

    d6 = e2_plans.d6_prerequisites(root)
    check(set(d6) == set(L.D6_ITEMS) and all(set(value) == {'file', 'sha256', 'status', 'problems'} and
                                             value['status'] == 'run_record' for value in d6.values()),
          'A: contract item 5: e2_plans.d6_prerequisites gives {file, sha256, status, problems} for E5, E6b, E3, E4')
    state = L.order_state(settings('E2d'))
    check(state['problems'] == [] and state['launched_after'] == list(L.D6_ITEMS) and
          all(state['items'][item] == {'status': 'run_record', 'file': f'{L.RESULTS}/{item}/run_record.json',
                                       'run_record_sha256': sha(root/L.RESULTS/item/'run_record.json'), 'cites': 'D6'}
              for item in L.D6_ITEMS) and state['deviations_file_sha256'] == sha(root/L.DEVIATIONS),
          'A: order: E2d after the run records of E5, E6b, E3 and E4 (D6), each recorded with its SHA-256')
    for changes, fragment, name in (({'E6b': {'mode': 'selftest'}}, 'not a started study-mode run',
                                     'an E6b run record of a self-test'),
                                    ({'E4': None}, 'E4 precedes E2d', 'no E4 run record'),
                                    ({'E3': {'schema': L.SCHEMA_RUN_RECORD}}, 'radaccord-revision-run-record-2',
                                     'an E3 run record in another schema than its launcher writes')):
        write_d6_records(root, changes)
        order_refused('E2d', None, fragment, f'{name} (D6)')
        write_d6_records(root)
    retry = root/L.RESULTS/'E6b_technical_retry_1'
    retry.mkdir(parents=True)
    order_refused('E2d', None, 'technical retry without its run record', 'an E6b technical retry without its run '
                  'record (D6)')
    write_text(retry/'run_record.json', render({'schema': e2_plans.RUN_RECORD_SCHEMAS['E6b'],
                                                'protocol_id': L.PROTOCOL_ID, 'experiment': 'E6b', 'mode': 'study',
                                                'started': True}))
    check(L.order_state(settings('E2d'))['problems'] == [],
          'A: order: an E6b technical retry with its run record is accepted (D6)')

    order_refused('E2e_hippocampus', None, 'E2d precedes E2e_hippocampus', 'E2e Hippocampus before the E2d run record')
    state = L.order_state(settings('E2e_hippocampus', {'E2d': 'D30'}))
    check(state['problems'] == [] and state['items']['E2d']['status'] == 'exception' and
          state['items']['E2d']['deviation']['id'] == 'D30' and
          state['items']['E2d']['deviation']['heading'] == 'D30: Synthetic entry 30' and
          state['exceptions'] == {'E2d': 'D30'} and state['launched_after'] == list(L.D6_ITEMS),
          'A: order: --order-exception E2d=D30 (a committed entry that names E2d) accepted and recorded with the entry')
    for exceptions, fragment, name in (
            ({'E2d': 'D31'}, 'does not name E2d', 'an entry that does not name the item'),
            ({'E2d': 'D1'}, 'readings', 'the readings amendment named as an order exception'),
            ({'E2d': 'D99'}, 'exactly one entry', 'an entry that DEVIATIONS.md does not hold'),
            ({'E2d': 'absent'}, 'does not record E2d as absent', 'E2d=absent while no predictions.json records it'),
            ({'E2d': 'D30', 'E2e_hippocampus': 'D30'}, 'the plan set of this launch', 'the plan set of the launch named'),
            ({'E2d': 'D30', 'E5': 'D30'}, 'which has its run records', 'an item with its run records named'),
            ({'E2d': 'D30', 'E2c': 'D30'}, 'neither an earlier item', 'a later item without an attempt named')):
        order_refused('E2e_hippocampus', exceptions, fragment, name)
    predictions(E2d='absent', E2e_hippocampus='present')
    state = L.order_state(settings('E2e_hippocampus', {'E2d': 'absent'}))
    check(state['problems'] == [] and state['items']['E2d'] == {'status': 'absent',
                                                                'predictions_sha256': sha(root/L.PREDICTIONS)},
          'A: order: --order-exception E2d=absent accepted, as the committed predictions.json records E2d absent')

    run_record('E2d')
    run_record('E2e_hippocampus')
    predictions(E2d='present', E2e_hippocampus='present', E2e_prostate='absent', E2a='present')
    state = L.order_state(settings('E2a', {'E2e_prostate': 'absent'}))
    check(state['problems'] == [] and state['items']['E2e_prostate']['status'] == 'absent' and
          state['items']['E2d']['status'] == 'run_record' and state['launched_after'] == list(L.ORDER[:6]),
          'A: order: E2a after the E2d and E2e Hippocampus run records, with E2e_prostate=absent (predictions.json)')
    predictions(E2d='present', E2e_hippocampus='present', E2e_prostate='present', E2a='present')
    order_refused('E2a', {'E2e_prostate': 'absent'}, 'does not record E2e_prostate as absent',
                  'E2e_prostate=absent while predictions.json records it present')
    predictions(E2e_prostate='absent')
    (L.run_folders(where, 'E2e_hippocampus', 'technical_retry_1')['public']).mkdir(parents=True)
    order_refused('E2a', {'E2e_prostate': 'absent'}, 'technical_retry_1',
                  'an earlier E2 plan set whose technical retry has no run record')
    run_record('E2e_hippocampus', 'technical_retry_1')
    check(L.order_state(settings('E2a', {'E2e_prostate': 'absent'}))['problems'] == [],
          'A: order: an earlier E2 plan set with the run records of its first attempt and of its technical retry')

    write_text(L.run_folders(where, 'E2a')['public']/'run_metadata.json',
               render({'schema': L.SCHEMA_RUN_METADATA, 'plan_set': 'E2a'}))
    order_refused('E2d', None, 'E2a follows E2d', 'E2d after E2a has an attempt (its run metadata exists)')
    state = L.order_state(settings('E2d', {'E2a': 'D30'}))
    check(state['problems'] == [] and state['items']['E2a']['status'] == 'later_item_exception' and
          state['items']['E2a']['deviation']['id'] == 'D30' and state['later_items_with_attempt'] == ['E2a'],
          'A: order: E2d after E2a has an attempt, with --order-exception E2a=D30 (an entry that names E2a)')
    order_refused('E2d', {'E2a': 'absent'}, 'E2a follows E2d', 'a later item with an attempt named absent')
    order_refused('E2d', {'E2a': 'D31'}, 'does not name E2a', 'a later item named with an entry that does not name it')

    check(L.parse_order_exceptions(['E5=D6', 'E2e_prostate=absent', 'E2c_full=D12']) ==
          {'E5': 'D6', 'E2e_prostate': 'absent', 'E2c_full': 'D12'},
          'A: --order-exception parsed: ITEM=D<k> and ITEM=absent')
    for values, name in ((['E7=D1'], 'an unknown item'), (['E5=synthetic reason'], 'a free-text reason'),
                         (['E5=D0'], 'D0'), (['E5=d3'], 'a lower-case entry'), (['E5=D3 '], 'a trailing space'),
                         (['E5=absent'], 'absent for a D6 item'), (['E5'], 'no value'), (['E2d=D3=D4'], 'two values'),
                         (['E5=D1', 'E5=D2'], 'an item named twice')):
        try:
            L.parse_order_exceptions(values)
            refused = False
        except L.EarlyRefusal as error:
            refused = error.code == 'order_exception_argument'
        check(refused, f'A: --order-exception refused: {name}')


def cutoff_checks(folder):
    """E2-L11 with an injected clock, on a synthetic repository holding the revision freeze record."""
    root, revpriv = folder/'cutoff', folder/'cutoff_rp'
    (root/L.PROTOCOL_DIRECTORY).mkdir(parents=True)
    shutil.copyfile(REPOSITORY/L.REVISION_FREEZE, root/L.REVISION_FREEZE)
    cutoff = L.analysis_cutoff(root)
    second = timedelta(seconds=1)

    def state(plan_set, moment, retry=None):
        return L.cutoff_state({'plan_set': plan_set, 'root': root, 'revpriv': revpriv, 'now': lambda: moment,
                               'technical_retry': retry, 'attempt': L.FIRST})

    def started(plan_set, moment):
        write_text(L.run_folders({'root': root, 'revpriv': revpriv}, plan_set)['public']/'run_metadata.json',
                   render({'schema': L.SCHEMA_RUN_METADATA, 'plan_set': plan_set,
                           'recorded_before_first_worker_utc': moment.isoformat()}))
    check(cutoff.strftime(L.CUTOFF_FORMAT) == read(root/L.REVISION_FREEZE)['analysis_cutoff']['utc'] and
          state('E2a', cutoff)['passed'] and not state('E2a', cutoff+second)['passed'],
          f'A: cut-off (E2-L11): E2a may start until {cutoff.isoformat()} and is refused 1 s later')
    record = state('E2c_full', cutoff+second)
    check(not record['passed'] and record['other_parts_started_utc'] == {'E2c': None},
          'A: cut-off: E2c_full after it is refused while E2c has no attempt')
    started('E2c', cutoff-timedelta(hours=1))
    record = state('E2c_full', cutoff+timedelta(days=2))
    check(record['passed'] and record['allowed_by'] == 'E2c',
          'A: cut-off: E2c_full after it is accepted, as E2c had an attempt started before it')
    check(not state('E2c_full', cutoff+second, retry='host_restart')['passed'] and
          not state('E2c', cutoff+second, retry='host_restart')['passed'] and
          state('E2c', cutoff, retry='host_restart')['passed'],
          'A: cut-off: no technical retry starts after it, also in an arm with an earlier attempt')
    started('E2e_hippocampus', cutoff+second)
    check(not state('E2e_prostate', cutoff+timedelta(seconds=2))['passed'],
          'A: cut-off: E2e Prostate after it is refused when E2e Hippocampus also started after it')


def freeze_checks(folder):
    """E2-L07 (contract item 4): the code freeze through the real e2_plans.e2_freeze_state on a synthetic repository
    whose passed study-mode preparation preflight binds the E2 files."""
    root = folder/'freeze'
    relative = f'{L.CODE_DIRECTORY}/e2_plans.py'
    bound = {path: 'a'*64 for path in L.E2_CODE}
    changed = dict(bound, **{relative: 'b'*64})
    write_text(root/L.RESULTS/'E2d'/'prepare_preflight.json', render({
        'schema': e2_plans.CROP_PREFLIGHT_SCHEMA, 'passed': True, 'mode': 'study',
        'checked_utc': '2026-12-03T00:00:00+00:00', 'revision_preflight': {'checks': {'code_files_sha256': bound}}}))
    entry = '\n### D{}: Synthetic E2 code change\n- UTC time: {}\n- Reason: synthetic entry; it changes the E2 file {}{}\n'
    write_text(root/L.DEVIATIONS, DEVIATIONS_HEAD+L.amendment_text(DEVIATIONS_HEAD, utc='2026-12-04T00:00:00Z') +
               entry.format(40, '2026-12-05T00:00:00Z', relative, f' (new SHA-256 {"b"*64}).') +
               entry.format(41, '2026-12-05T00:00:00Z', relative, ' (no SHA-256 given).') +
               entry.format(42, '2026-12-02T00:00:00Z', relative, f' (new SHA-256 {"b"*64}, dated before the record).'))
    gate = {'E2_REQUIRED_FILES': list(L.E2_CODE), 'E2_ANALYSIS_PATTERN': L.E2_ANALYSIS.pattern,
            'E2_FILE_PATTERN': L.E2_FILE.pattern}
    digests = L.readings_digests(REPOSITORY)

    def state(current, named):
        return L.code_freeze_state({'deviations': named, 'freeze_state': lambda files, names: with_working_text(
            e2_plans.e2_freeze_state)(root, files, names, readings_digests=digests, gate=gate)},
            {'e2_files_sha256': current})
    found = state(bound, [])
    check(found['passed'] and found['differing'] == {} and len(found['records']) == 1,
          'A: code freeze (E2-L07): E2 files equal to those of an earlier passed preparation preflight')
    found = state(changed, [])
    check(not found['passed'] and found['differing'] == {relative: 'b'*64} and
          any('covers' in text for text in found['problems']),
          'A: code freeze refused: an E2 file changed after a passed preparation preflight, without --deviation')
    found = state(changed, ['D40'])
    check(found['passed'] and found['covered_by'] == {relative: ['D40']} and
          [item['id'] for item in found['deviations']] == ['D40'],
          'A: code freeze: --deviation D40 (names E2, lists the new SHA-256, dated after the record) accepted and recorded')
    for named, fragment, name in ((['D41'], 'lists the current SHA-256 of no changed E2 file',
                                   'an entry without the new SHA-256'),
                                  (['D42'], 'not after', 'an entry dated before the record it must follow'),
                                  (['D1'], 'readings', 'the readings amendment named as a deviation'),
                                  (['D40', 'D40'], 'named twice', 'an entry named twice')):
        found = state(changed, named)
        check(not found['passed'] and any(fragment in text for text in found['problems']),
              f'A: code freeze refused: {name}')
    found = state(bound, ['D40'])
    check(not found['passed'] and any('applies only' in text for text in found['problems']),
          'A: code freeze refused: a --deviation although no E2 file differs')


def binding_checks(folder):
    """E2-L12: the readings bound by a committed and pushed DEVIATIONS.md entry (every reading line verbatim, the
    SHA-256) and the E2 section of a committed and pushed CLARIFICATIONS.md; the --print-amendment entry."""
    root = folder/'binding'
    deviations = sandbox_deviations()
    clarifications = '# Pre-execution clarifications\n\n'+e2_plans.E2_SECTION_HEADING+'\n\n'+L.clarifications_text(
        deviations)
    digest = L.readings_sha256()

    def state(deviations_text=deviations, clarifications_text=clarifications, pushed=True, committed=None):
        write_text(root/L.DEVIATIONS, deviations_text)
        write_text(root/L.CLARIFICATIONS, clarifications_text)
        return L.binding_state({'root': root, 'pushed': lambda relative: pushed,
                                'committed_text': committed or (lambda relative: working_text(root, relative))})
    found = state()
    check(found['passed'] and found['readings_entry'] == 'D1' and found['readings_sha256'] == digest and
          found['deviations_file_sha256'] == sha(root/L.DEVIATIONS) and
          found['clarifications_sha256'] == sha(root/L.CLARIFICATIONS) and found['clarifications']['section_found'] and
          found['clarifications']['records_sha256'],
          'A: binding (E2-L12): DEVIATIONS.md entry D1 with the SHA-256 and every reading line, the SHA-256 in the E2 '
          'section of CLARIFICATIONS.md, both committed and pushed; their SHA-256 values recorded')
    entry = L.amendment_text(DEVIATIONS_HEAD, utc='2026-12-04T00:00:00Z')
    line = e2_plans.reading_lines(L.LAUNCH_READINGS)[2]
    for change, fragment, name in (
            ({'deviations_text': DEVIATIONS_HEAD}, 'holds no single entry', 'DEVIATIONS.md without the launcher entry'),
            ({'deviations_text': deviations.replace(line, line+' (changed)')}, 'holds no single entry',
             'one reading line changed'),
            ({'deviations_text': deviations+'\n'+entry.replace('### D1:', '### D4:')}, 'holds no single entry',
             'the entry recorded twice'),
            ({'clarifications_text': clarifications.replace(digest, '0'*64)+'\n## E2-P — Predictions\n\n'+digest+'\n'},
             'inside its one section', "the SHA-256 only in a later section ('## E2-P —')"),
            ({'clarifications_text': clarifications+'\n'+e2_plans.E2_SECTION_HEADING+'\n'}, 'inside its one section',
             'two E2 sections'),
            ({'pushed': False}, 'not on the pushed branch', 'files not pushed'),
            ({'committed': lambda relative: None}, 'is not committed', 'files not committed'),
            ({'committed': lambda relative: (working_text(root, relative) or '')+'\n'}, 'is not committed',
             'working files that differ from their HEAD blobs')):
        found = state(**change)
        check(not found['passed'] and any(fragment in text for text in found['problems']),
              f'A: binding refused: {name}')
    lines = entry.splitlines()
    check(lines[0] == f'### D1: {e2_plans.READINGS_TITLES[2]}' and lines[1] == '- UTC time: 2026-12-04T00:00:00Z' and
          lines[2] == f'- Outcome of the affected arm seen before the change: {e2_plans.OUTCOME_PARTLY}' and
          all(f'\n{text}\n' in entry for text in e2_plans.reading_lines(L.LAUNCH_READINGS)) and digest in entry and
          not L.PATH_PATTERN.search(entry) and
          e2_plans.amendment_recorded(DEVIATIONS_HEAD+entry, L.LAUNCH_READINGS, digest) == 'D1' and
          e2_plans.amendment_recorded(DEVIATIONS_HEAD+entry.replace(
              '\n    - timeout: reason code worker_timeout;', '\n    - timeout: worker_timeout;', 1),
              L.LAUNCH_READINGS, digest) is None,
          'A: --print-amendment: one DEVIATIONS.md entry (title, UTC time, outcome partly, the SHA-256 and every E2-L '
          'reading verbatim as whole lines, the sub-bullets of E2-L07 and E2-L08 included), path-free; a changed '
          'sub-bullet is not recorded')


def precedence_checks(folder):
    """E2-L06 and E2-L08 across attempts (PRECEDENCE_RULE): the first attempt's ledger row, else the earliest technical
    retry's (labelled); without a row, started_without_record from the earliest attempt start, else unstarted with
    the reason of the latest attempt."""
    root, revpriv = folder/'precedence', folder/'precedence_rp'
    settings = {'plan_set': 'E2d', 'root': root, 'revpriv': revpriv, 'attempt': 'technical_retry_2'}
    plan_id = 'E2d_heart_pyradiomics'
    for attempt, rows, starts in ((L.FIRST, [{'slot': 0, 'completed': False, 'reason_code': 'memory_cap'}], [0, 1]),
                                  ('technical_retry_1', [{'slot': 0, 'completed': True}, {'slot': 1, 'completed': True}],
                                   [0, 1, 2])):
        output = Path(L.attempt_paths(settings, plan_id, attempt)['output'])
        write_text(output/'cases.jsonl', ''.join(json.dumps(row)+'\n' for row in rows))
        write_text(output/'attempt_starts.jsonl', ''.join(json.dumps({'slot': number})+'\n' for number in starts))
    current = {plan_id: [{'slot': 0, 'final_state': 'completed', 'reason_code': None},
                         {'slot': 1, 'final_state': 'completed', 'reason_code': None},
                         {'slot': 2, 'final_state': 'started_without_record',
                          'reason_code': 'attempt_start_without_ledger_row'},
                         {'slot': 3, 'final_state': 'unstarted', 'reason_code': 'job_object_assignment_failed'}]}
    across = L.final_states_across_attempts(settings, [{'plan_id': plan_id, 'slots': [{'slot': number}
                                                                                     for number in range(4)]}],
                                            current, (2, 1))
    found = [(item['final_state'], item['reason_code'], item['attempt']) for item in across['by_plan'][plan_id]['slots']]
    check(across['attempts'] == ['first', 'technical_retry_1', 'technical_retry_2'] and found == [
        ('failed', 'memory_cap', 'first'), ('completed', None, 'technical_retry_1'),
        ('started_without_record', 'attempt_start_without_ledger_row', 'technical_retry_1'),
        ('unstarted', 'job_object_assignment_failed', 'technical_retry_2')] and
          across['final_state_counts'] == {'completed': 1, 'failed': 1, 'timeout': 0, 'started_without_record': 1,
                                           'unstarted': 1, 'not_attempted': 2, 'not_constructible': 1},
          "A: final states across attempts (E2-L06, E2-L08): the first attempt's row, else the earliest retry's "
          "(labelled); then the earliest attempt start; else unstarted with the latest attempt's reason")


def watch_checks(folder):
    """E2-L07: the watch compares with expected SHA-256 values, re-reads an unreadable file before it counts as
    changed, and checks once more after the last controller ended."""
    base = folder/'watch'
    watched = base/'watched.txt'
    write_text(watched, 'watched\n')
    digest = sha(watched)
    check(L.Watch({'w': watched}, {'w': digest}).changed() == [] and
          L.Watch({'w': watched}, {'w': '0'*64}).changed() == ['w'],
          'A: watch: compared with the expected SHA-256 values, not with a first reading')
    try:
        L.Watch({'w': watched}, {})
        refused = False
    except ValueError:
        refused = True
    check(refused, 'A: watch: every watched file needs an expected SHA-256')
    for failures, changed, transient, name in (
            (2, [], 1, 'a file unreadable for two reads (about 1 s) is not changed; one transient read failure'),
            (4, ['w'], 0, 'a file unreadable for the read and its 3 re-reads is changed')):
        calls, sleeps = [], []

        def reader(path, calls=calls, failures=failures):
            calls.append(path)
            return None if len(calls) <= failures else L.sha256_or_none(path)
        watch = L.Watch({'w': watched}, {'w': digest}, reader=reader, sleep=sleeps.append)
        found = watch.changed()
        record = watch.record()
        check(found == changed and record['transient_read_failures'] == transient and
              sleeps == [L.WATCH_RETRY_SECONDS]*min(failures, L.WATCH_RETRIES) and
              (record['first_change'] is None) == (not changed), f'A: watch: {name} (re-reads 0.5 s apart)')

    def controller(name):
        return {'plan_id': name, 'order': 1, 'engine': 'pyradiomics', 'environment': 'ENV_TOOLS',
                'command': [sys.executable, '-I', '-B', '-X', 'utf8', '-c', 'pass'],
                'paths': {key: str(base/name/key) for key in ('output', 'logs', 'vectors')},
                'cwd': base/name/'cwd', 'stdout': base/name/'stdout.txt'}
    settings = {'host_processes': lambda: [], 'poll_seconds': 0.05}
    late = controller('late')
    watch = L.Watch({'w': watched}, {'w': digest},
                    reader=lambda path: '0'*64 if late.get('finished_utc') else L.sha256_or_none(path))
    run = L.run_controllers(settings, [late], 1, watch, L.NoJob())
    check(run['interrupted'] == L.CODE_CHANGED and run['stop']['detected'] == 'final_check' and
          late['exit_code'] == 0 and run['watch']['first_change']['detected'] == 'final_check' and
          run['watch']['checks'] >= 2,
          "A: watch: a file that differs only after the last controller ended is found by the final check "
          "(interrupted, detected 'final_check')")
    early = controller('early')
    run = L.run_controllers(settings, [early], 1, L.Watch({'w': watched}, {'w': '0'*64}), L.NoJob())
    check(run['interrupted'] == L.CODE_CHANGED and run['stop']['detected'] == 'poll' and
          early.get('not_started_reason') == L.CODE_CHANGED and early.get('started_utc') is None,
          "A: watch: a file that differs at a poll stops the run before the next controller starts (detected 'poll')")


def refusal_move_checks(folder):
    """E2L-ADD-02: a launch without a worker whose harness folder cannot be moved keeps its private run folder in place,
    with a note, so that the attempt stays visible to a close-out."""
    settings = {'plan_set': 'E2b', 'root': folder/'move', 'revpriv': folder/'move_rp', 'attempt': L.FIRST}
    folders = L.run_folders(settings)
    write_text(folders['public']/'run_metadata.json', '{}\n')
    write_text(folders['private']/'execution_plan_private.json', '{}\n')
    paths = L.attempt_paths(settings, 'E2b_pyradiomics')
    write_text(Path(paths['output'])/'planned_slots.json', '[]\n')
    original = L.move_aside

    def failing(source, destination, moved, failures, name):
        if name == 'E2b_pyradiomics output folder':
            failures.append(f'{name}: PermissionError')
            return
        original(source, destination, moved, failures, name)
    L.move_aside = failing
    try:
        target, failures = L.convert_to_refusal(settings, [{'plan_id': 'E2b_pyradiomics', 'paths': paths}],
                                                'no_worker_started', {'synthetic': True})
    finally:
        L.move_aside = original
    record = read(target/'refusal.json')
    notes = sorted(folders['private'].glob('refusal_conversion_failed_*.json'))
    check(failures == ['E2b_pyradiomics output folder: PermissionError'] and not folders['public'].exists() and
          (target/'public_run'/'run_metadata.json').is_file() and folders['private'].is_dir() and len(notes) == 1 and
          read(notes[0])['refusal_record'] == f'REVPRIV/E2b/launch_refusals/{target.name}' and
          record['private_run_folder_kept'] == 'REVPRIV/E2b/run' and record['move_failures'] == failures and
          Path(paths['output']).is_dir(),
          'A: refusal conversion (E2L-ADD-02): a harness folder that cannot be moved keeps the private run folder in '
          'place with a note')


def interface_checks():
    """Interfaces shared with e2_plans.py (cross-component contract items 1, 2, 3, 5 and 6)."""
    check(e2_plans.launcher_code(HERE/'run_e2.py') == L.E2_CODE and len(L.E2_CODE) == 14,
          'A: contract item 1: e2_plans.launcher_code reads the 14 E2 files of run_e2.E2_CODE from its syntax tree')
    text = json.dumps(list(L.LAUNCH_READINGS), sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False)
    check(L.readings_sha256() == hashlib.sha256(text.encode('utf-8')).hexdigest() ==
          e2_plans.readings_sha256(L.LAUNCH_READINGS) and
          L.readings_sha256() in e2_plans.known_readings_digests(REPOSITORY),
          'A: contract item 2: the readings SHA-256 is that of their canonical JSON with ensure_ascii=False '
          '(e2_plans.readings_sha256); e2_plans reads the readings from the syntax tree of run_e2.py')
    check(L.ORDER == e2_plans.ORDER and L.D6_ITEMS == e2_plans.D6_ITEMS and
          L.REVISION_PROCESS_MARKERS == e2_plans.REVISION_PROCESS_MARKERS and
          L.python_processes is e2_plans.python_processes and L.READINGS_TITLE == e2_plans.READINGS_TITLES[2],
          'A: contract items 3, 5 and 6: the order, the D6 items, the readings title and the host-process code are '
          'those of e2_plans.py')


# ------------------------------------------------------------------ B: stand-in harness

def synthetic_input(identity, modality, seed):
    return {'id': identity, 'kind': 'synthetic', 'seed': seed, 'modality': modality, 'collection': 'Synthetic'}


def spec(inputs, workflows, **extra):
    return {'created': True, 'inputs': inputs, 'workflows': workflows, **extra}


def arm_listing(box, plan_set):
    """Every file of the arm's run folders (public and private), with its SHA-256."""
    folders = [L.run_folders({'root': box.clone.resolve(), 'revpriv': box.rp}, plan_set)['public'].parent,
               box.rp/plan_set]
    found = {}
    for folder in folders:
        if folder.is_dir():
            for path in folder.rglob('*'):
                if path.is_file() and 'launch_refusals' not in path.parts and 'plans' not in path.parts:
                    found[path.relative_to(box.base).as_posix()] = sha(path)
    return found


def launch_refused(box, plan_set, check_name, message, settings=None, detail=None):
    before, files = len(box.refusals(plan_set)), arm_listing(box, plan_set)
    code = L.launch(settings or box.settings(plan_set))
    refusals = box.refusals(plan_set)
    record = read(refusals[-1]/'refusal.json') if len(refusals) > before else {}
    checks = [item['check'] for item in record.get('refusals', [])]
    details = ' '.join(item['detail'] for item in record.get('refusals', []))
    check(code == 2 and len(refusals) == before+1 and check_name in checks and
          (detail is None or detail in details) and arm_listing(box, plan_set) == files,
          f'B: {plan_set} refused ({check_name}): {message}; recorded under REVPRIV/{plan_set}/launch_refusals/, '
          'no arm file written or changed')
    return record


def restore_after(path, change):
    original = Path(path).read_bytes()
    change()
    return lambda: Path(path).write_bytes(original)


def tamper_index(box, plan_set, change):
    index_path, private_path = box.index_path(plan_set), box.private_path(plan_set)
    originals = (index_path.read_bytes(), private_path.read_bytes())
    index = read(index_path)
    change(index)
    write_text(index_path, render(index))
    record = read(private_path)
    record['public_index_sha256'] = sha(index_path)
    write_text(private_path, render(record))

    def restore():
        index_path.write_bytes(originals[0])
        private_path.write_bytes(originals[1])
    return restore


def public_records_path_free(box):
    texts = [path for path in (box.clone/L.RESULTS).rglob('*.json*')]
    return all(not L.PATH_PATTERN.search(path.read_text(encoding='utf-8')) for path in texts), len(texts)


def part_b(scratch):
    box = Sandbox.create(scratch, 'B', 'stub')
    mr = [synthetic_input('Synthetic_mr_01', 'mr', 11)]
    mr_two = [synthetic_input('Synthetic_mr_01', 'mr', 11), synthetic_input('Synthetic_mr_02', 'mr', 12)]
    ct = [synthetic_input('Synthetic_ct_01', 'ct', 21)]
    box.add_plan_set('E2d', {'E2d_heart_pyradiomics': spec(mr, ('identity_mr', 'cubic_2_mr')),
                             'E2d_heart_mirp': spec(mr, ('identity_mr', 'cubic_2_mr')),
                             'E2d_lung_pyradiomics': spec(ct, ('identity_ct', 'cubic_2_ct')),
                             'E2d_lung_mirp': spec(ct, ('identity_ct', 'cubic_2_ct'))})
    box.add_plan_set('E2e_hippocampus', {plan_id: spec(mr, ('identity_mr',))
                                         for plan_id in L.expected_plan_ids('E2e_hippocampus')})
    box.add_plan_set('E2e_prostate', {'E2e_prostate_label1_pyradiomics': spec(mr, ('identity_mr',)),
                                      'E2e_prostate_label1_mirp': spec(mr, ('identity_mr',)),
                                      'E2e_prostate_label2_pyradiomics': {'created': False, 'not_attempted': 1},
                                      'E2e_prostate_label2_mirp': spec(mr, ('identity_mr',))})
    box.add_plan_set('E2a', {'E2a_heart_pyradiomics': spec(mr_two, ('identity_mr',)),
                             'E2a_heart_mirp': spec(mr, ('identity_mr',)),
                             'E2a_lung_mirp': {'created': False, 'not_attempted': 1}})
    box.add_plan_set('E2b', {plan_id: spec(mr, ('linear_1p5_mr', 'cubic_2_mr')) for plan_id in L.expected_plan_ids('E2b')})
    box.add_plan_set('E2c', {plan_id: spec(ct, ('linear_1p5_ct', 'cubic_2_ct')) for plan_id in L.expected_plan_ids('E2c')})
    box.add_plan_set('E2c_full', {plan_id: spec(ct, ('linear_1p5_ct',)) for plan_id in L.expected_plan_ids('E2c_full')})
    box.write_predictions(L.PLAN_SETS)
    predictions_bytes = (box.clone/L.PREDICTIONS).read_bytes()
    check(not box.evidence('E2d'), 'B: sandbox with 7 plan sets (21 created plans) and predictions for all of them')

    # Refusals before the first attempt; each is recorded and blocks nothing.
    launch_refused(box, 'E2e_hippocampus', 'order', 'E2e Hippocampus before E2d', detail='E2d precedes E2e_hippocampus')
    launch_refused(box, 'E2d', 'order', 'an --order-exception naming an item that has its run records (E5)',
                   box.settings('E2d', order_exceptions={'E5': 'D2'}), detail='which has its run records')
    write_d6_records(box.clone, {'E4': None})
    launch_refused(box, 'E2d', 'order', 'the E4 run record is missing (D6)', detail='E4 precedes E2d')
    write_d6_records(box.clone)
    launch_refused(box, 'E2d', 'cutoff', 'a launch after the analysis cut-off (E2-L11)', box.settings(
        'E2d', now=lambda: L.analysis_cutoff(box.clone)+timedelta(seconds=1)), detail='analysis cut-off')
    launch_refused(box, 'E2d', 'technical_retry', 'a technical retry before any attempt (E2-L06)',
                   box.settings('E2d', technical_retry='host_restart'), detail='no run metadata')
    launch_refused(box, 'E2d', 'host', 'another revision process runs', box.settings(
        'E2d', host_processes=lambda: [{'pid': 4242, 'name': 'run_e1.py', 'reason': 'revision_marker',
                                        'script': 'run_e1.py'}]), detail='run_e1.py')
    launch_refused(box, 'E2d', 'host', 'the host listing is unavailable', box.settings('E2d', host_processes=lambda: None))
    holder = L.LauncherLock(box.rp)
    check(holder.acquire(), 'B: lock held by another holder')
    launch_refused(box, 'E2d', 'lock', 'the E2 launcher lock is held')
    holder.release()
    launch_refused(box, 'E2d', 'preflight', 'preflight failed', box.settings('E2d', preflight=fake_preflight(box, False)),
                   detail='synthetic_check')
    launch_refused(box, 'E2d', 'preflight', 'preflight raised', box.settings(
        'E2d', preflight=lambda: (_ for _ in ()).throw(RuntimeError('synthetic'))), detail='RuntimeError')
    launch_refused(box, 'E2d', 'code', 'predict_states.py not committed', box.settings('E2d', preflight=fake_preflight(
        box, drop=[f'{L.CODE_DIRECTORY}/predict_states.py'])), detail='predict_states.py')
    launch_refused(box, 'E2d', 'code', 'an untracked E2 file', box.settings('E2d', preflight=fake_preflight(
        box, untracked=[f'{L.CODE_DIRECTORY}/e2_scratch_notes.py'])), detail='untracked E2 files')
    launch_refused(box, 'E2d', 'code', 'the running launcher differs', box.settings('E2d', preflight=fake_preflight(
        box, wrong={L.LAUNCHER: '0'*64})), detail='running launcher')
    restore = restore_after(box.clone/L.CLARIFICATIONS, lambda: write_text(box.clone/L.CLARIFICATIONS, '## E2\n\nnone\n'))
    launch_refused(box, 'E2d', 'binding', 'CLARIFICATIONS.md lacks the readings SHA-256 in its E2 section (E2-L12)',
                   detail=L.readings_sha256())
    restore()
    restore = restore_after(box.clone/L.DEVIATIONS, lambda: write_text(box.clone/L.DEVIATIONS, DEVIATIONS_HEAD))
    launch_refused(box, 'E2d', 'binding', 'DEVIATIONS.md without the entry of the launcher readings (E2-L12)',
                   detail='holds no single entry')
    restore()
    launch_refused(box, 'E2d', 'binding', 'DEVIATIONS.md and CLARIFICATIONS.md not on the pushed branch (E2-L12)',
                   box.settings('E2d', pushed=lambda relative: False), detail='not on the pushed branch')
    launch_refused(box, 'E2d', 'code_freeze', 'a --deviation although no E2 file differs (E2-L07)',
                   box.settings('E2d', deviations=['D3']), detail='applies only')
    launch_refused(box, 'E2d', 'plans', 'e2_plans.py --verify refused', box.settings(
        'E2d', verify_plans=fake_verify(box, 'E2d', 'The plan index of E2d is missing.')), detail='index of E2d is missing')
    launch_refused(box, 'E2d', 'plans', 'an index without a passed study gate, through the real '
                   'e2_plans.check_study_index (E2-L02)', box.settings(
                       'E2d', check_study_index=lambda name, verified: e2_plans.check_study_index(
                           name, verified, clone=box.clone.resolve())), detail='not written through the study gate')
    restore = tamper_index(box, 'E2d', lambda index: index['plans'][0]['run_settings'].update(timeout_seconds_per_pair=1800))
    launch_refused(box, 'E2d', 'plans', 'an index timeout of 1,800 s for a 10-mm crop', detail='timeout_seconds_per_pair')
    restore()
    restore = tamper_index(box, 'E2d', lambda index: index['plans'][2]['run_settings']['harness_options'].extend(
        ['--vector-dir', '<vector_dir>']))
    launch_refused(box, 'E2d', 'plans', 'an index that retains vectors for E2d', detail='harness_options')
    restore()
    private_path = box.private_path('E2d')
    def add_timeout():
        record = read(private_path)
        record['plans'][1]['command'] += ['--timeout-seconds', '300']
        write_text(private_path, render(record))
    restore = restore_after(private_path, add_timeout)
    launch_refused(box, 'E2d', 'plans', 'a private command with --timeout-seconds', detail='command')
    restore()
    def other_output():
        record = read(private_path)
        record['plans'][0]['output'] = record['plans'][0]['output']+'_elsewhere'
        write_text(private_path, render(record))
    restore = restore_after(private_path, other_output)
    launch_refused(box, 'E2d', 'plans', 'a private record with another output folder', detail='output')
    restore()
    restore = restore_after(box.clone/'scripts'/'run_native_study.py',
                            lambda: (box.clone/'scripts'/'run_native_study.py').write_bytes(
                                (box.clone/'scripts'/'run_native_study.py').read_bytes()+b'\n'))
    launch_refused(box, 'E2d', 'frozen_helpers', 'a frozen helper differs from Appendix C.1', detail='run_native_study.py')
    restore()
    plan_file = f'{L.RESULTS}/E2d/plans/E2d_heart_mirp_plan.json'
    launch_refused(box, 'E2d', 'committed', 'predictions.json not in HEAD', box.settings('E2d', committed_state=fake_committed(
        box.clone, {L.PREDICTIONS: {'in_head': False, 'head_blob_sha256': None, 'status': '?? x'}})), detail='not in HEAD')
    launch_refused(box, 'E2d', 'committed', 'a plan file whose bytes differ from HEAD', box.settings(
        'E2d', committed_state=fake_committed(box.clone, {plan_file: {'worktree_sha256': '0'*64}})),
        detail='working file differs from HEAD')
    launch_refused(box, 'E2d', 'committed', 'a staged change of the plan index', box.settings(
        'E2d', committed_state=fake_committed(box.clone, {L.index_relative('E2d'): {'status': 'M '}})), detail='status M')
    launch_refused(box, 'E2d', 'committed', 'HEAD on another branch', box.settings(
        'E2d', committed_state=fake_committed(box.clone, branch='main')), detail='revision-2026-12')
    launch_refused(box, 'E2d', 'committed', 'the repository state cannot be read', box.settings(
        'E2d', committed_state=lambda relatives: (_ for _ in ()).throw(OSError('synthetic'))), detail='OSError')
    def slot_entries(value, plan_id):
        return value['plans'][plan_id]['slots']

    def plan_record(value, plan_set, plan_id):
        return next(item for item in value['plan_set_records'][plan_set]['plans'] if item['plan_id'] == plan_id)
    for mutate, name, detail in (
            (lambda value: slot_entries(value, 'E2d_heart_pyradiomics').pop(0), 'a planned E2d slot not in predictions.json',
             'E2d_heart_pyradiomics: 1 of 2 planned slots are not in predictions.json'),
            (lambda value: slot_entries(value, 'E2d_lung_mirp')[0].update(predicted_pair_state='violated'),
             'a violated prediction', 'violated'),
            (lambda value: value['plans'].update(E2x_extra={'plan_id': 'E2x_extra', 'plan_set': 'E2d', 'slots': []}),
             'a plan that no index lists, at the first launch', 'no plan index lists'),
            (lambda value: plan_record(value, 'E2d', 'E2d_heart_mirp').update(plan_sha256='0'*64), 'another plan SHA-256',
             'E2d_heart_mirp: predictions.json binds another plan_sha256'),
            (lambda value: value['plan_set_records']['E2d'].update(index_sha256='0'*64), 'another plan-index SHA-256',
             'E2d: predictions.json binds another index_sha256'),
            (lambda value: slot_entries(value, 'E2a_heart_mirp')[0].update(order='XY'),
             'an E2a slot descriptor that differs, at the first launch', 'E2a_heart_mirp'),
            (lambda value: value['plan_set_records'].update(E2b={'status': 'absent'}),
             'E2b absent from predictions.json at the first E2 launch', 'E2b: predictions.json does not hold this plan set')):
        box.write_predictions(L.PLAN_SETS, mutate)
        launch_refused(box, 'E2d', 'predictions', name, detail=detail)
        (box.clone/L.PREDICTIONS).write_bytes(predictions_bytes)
    launch_refused(box, 'E2d', 'changed_during_checks', 'a file that differs from its checked SHA-256', box.settings(
        'E2d', preflight=fake_preflight(box, wrong={f'{L.CODE_DIRECTORY}/e2_plans.py': '1'*64})), detail='e2_plans.py')
    check(len(box.refusals('E2d')) == 36 and not box.evidence('E2d') and not (box.rp/'E2d'/'logs_private').exists(),
          'B: 36 refused E2d launches recorded; none wrote an arm output')

    # B1: E2d: the first controller alone until its first ledger row (E2-L04), then four controllers at once.
    box.control({plan_id: {'mode': 'normal', 'sleep': 2.5} for plan_id in L.expected_plan_ids('E2d')})
    code = L.launch(box.settings('E2d'))
    record, metadata = box.run_record('E2d'), box.run_metadata('E2d')
    invocations = {plan_id: box.invocation(plan_id) for plan_id in L.expected_plan_ids('E2d')}
    intervals = sorted((value['started'], value['ended']) for value in invocations.values())
    check(code == 0 and record['exit'] == 'completed' and record['interrupted'] is None and
          record['final_state_counts']['completed'] == 8 and record['concurrency']['observed_peak_controllers'] == 4 and
          max(start for start, _ in intervals) < min(end for _, end in intervals),
          'B1: E2d: four controllers ran at once (Section 1.5 item 5), 8 of 8 slots completed, exit 0')
    gate, first_id = record['concurrency']['first_controller_gate'], L.expected_plan_ids('E2d')[0]
    later = [value['started'] for plan_id, value in invocations.items() if plan_id != first_id]
    check(gate['first_controller_alone'] and gate['opened_by'] == 'first_ledger_row' and gate['opened_utc'] and
          metadata['concurrency']['first_controller_alone'] and min(later) >= invocations[first_id]['started']+2.0,
          'B1: the first controller ran alone until it had written its first ledger row; then the others started '
          '(E2-L04)')
    across = record['final_states_across_attempts']
    check(record['attempt'] == 'first' and record['technical_retry'] is None and across['attempts'] == ['first'] and
          record['attempt_final_state_counts'] == record['final_state_counts'] and
          all(item['attempt'] == 'first' for plan in across['by_plan'].values() for item in plan['slots']) and
          record['job_object']['created'] and record['job_object']['kill_on_launcher_exit'] and
          record['job_object']['controllers_assigned'] == 4,
          'B1: run record of a first attempt: its own final states (E2-L08), every slot labelled first; every '
          'controller assigned to the job object (E2-L07)')
    check(metadata['readings_entry'] == 'D1' and metadata['binding']['passed'] and
          metadata['cutoff']['before_cutoff'] and metadata['code_freeze']['passed'] and metadata['deviations'] == [] and
          metadata['order_exceptions'] == {} and metadata['launched_after'] == list(L.D6_ITEMS) and
          all(metadata['order'][item]['cites'] == 'D6' and
              metadata['order'][item]['run_record_sha256'] == sha(box.clone/L.RESULTS/item/'run_record.json')
              for item in L.D6_ITEMS),
          'B1: run metadata records the binding of the readings (D1), the cut-off, the code freeze and the order (the '
          'D6 run records with their SHA-256)')
    check(all('--vector-dir' not in value['argv'] and '--memory-cap-mib' not in value['argv'] and
              '--label' not in value['argv'] and '--timeout-seconds' not in value['argv'] for value in invocations.values()),
          'B1: E2d commands carry no --vector-dir, --memory-cap-mib, --label or --timeout-seconds')
    check(all(value['python_variables'] == ['PYTHONDONTWRITEBYTECODE'] and value['dont_write_bytecode'] == '1' and
              set(value['threads'].values()) == {'1'} and value['flags'] == [1, 1, 1] and
              Path(value['cwd']) == box.rp/'E2d'/'run'/'run_cwd'/plan_id for plan_id, value in invocations.items()),
          'B1: controllers ran with -I -B -X utf8, PYTHONDONTWRITEBYTECODE=1 only, one native thread, each in its own '
          'new working folder')
    engines = {plan_id: invocations[plan_id]['argv'][invocations[plan_id]['argv'].index('--engine')+1]
               for plan_id in invocations}
    check(engines == {plan_id: plan_id.rsplit('_', 1)[1] for plan_id in invocations},
          'B1: each controller ran its own engine')
    check(all(outcome['harness_record_checks_passed'] and outcome['exit_code'] == 0 for outcome in record['controllers']),
          'B1: harness records match the plans and the protocol settings')
    check(metadata['predictions']['first_e2_launch'] and metadata['predictions']['plans_checked'] == 21 and
          metadata['predictions']['arm_slots_covered'] == 8 and metadata['predictions']['arm_slots_predicted'] == 8 and
          metadata['predictions']['schema'] == L.SCHEMA_PREDICTIONS and
          metadata['predictions']['sha256'] == sha(box.clone/L.PREDICTIONS) and
          metadata['plans']['index_sha256'] == sha(box.index_path('E2d')) and
          metadata['plans']['private_record_sha256'] == sha(box.private_path('E2d')) and
          metadata['launch_readings_sha256'] == L.readings_sha256(),
          'B1: run metadata (before the first worker) records the predictions, index and private-record SHA-256 '
          'and the first launch covered all 21 plans')
    check(record['stray_file_check']['passed'] and record['stray_file_check']['all_parts_assessed'] and
          record['label'] == L.LABEL and metadata['label'] == L.LABEL,
          'B1: stray-file check passed with every part assessed; run metadata and run record labelled')
    check(all(item['command'][0] == f"<{item['environment']}>" for item in metadata['controllers']) and
          public_records_path_free(box)[0], 'B1: public records are path-free (commands with symbolic paths)')
    launch_refused(box, 'E2d', 'attempt_exists', 'a second E2d launch', detail='never re-run')

    # Changed predictions are refused once an attempt recorded them.
    (box.clone/L.PREDICTIONS).write_bytes(predictions_bytes.replace(b'\n  ', b'\n   ', 1))
    launch_refused(box, 'E2e_hippocampus', 'predictions', 'predictions.json changed after the first attempt',
                   detail='differs from the SHA-256 recorded')
    (box.clone/L.PREDICTIONS).write_bytes(predictions_bytes)

    # B4: E2e Hippocampus: every controller refuses at its start; the launch is recorded as refused.
    box.control({plan_id: {'mode': 'startup_fail'} for plan_id in L.expected_plan_ids('E2e_hippocampus')})
    before = len(box.refusals('E2e_hippocampus'))
    code = L.launch(box.settings('E2e_hippocampus'))
    refusals = box.refusals('E2e_hippocampus')
    moved = read(refusals[-1]/'refusal.json') if len(refusals) > before else {}
    check(code == 2 and moved.get('kind') == 'no_worker_started' and 'public run folder' in moved.get('moved', []) and
          (refusals[-1]/'public_run'/'run_metadata.json').is_file() and not box.evidence('E2e_hippocampus') and
          not (box.rp/'E2e_hippocampus'/'logs_private').exists(),
          'B4: E2e Hippocampus: no worker started, so the launch was recorded as refused (its records moved to '
          'launch_refusals) and nothing blocks the next launch')
    box.control({plan_id: {'mode': 'normal', 'sleep': 0.5} for plan_id in L.expected_plan_ids('E2e_hippocampus')})
    code = L.launch(box.settings('E2e_hippocampus'))
    record = box.run_record('E2e_hippocampus')
    argv = {plan_id: box.invocation(plan_id)['argv'] for plan_id in L.expected_plan_ids('E2e_hippocampus')}
    check(code == 0 and record['final_state_counts']['completed'] == 4 and
          all(value[value.index('--label')+1] == plan_id.split('_label')[1][0] and
              value[value.index('--memory-cap-mib')+1] == '12288' and '--vector-dir' not in value
              for plan_id, value in argv.items()),
          'B4: E2e Hippocampus launched after the refusal: --label 1 / --label 2 and --memory-cap-mib 12288 passed, '
          'no --vector-dir')
    check(all(outcome['harness_record_checks']['ledger_rows_label'] and
              outcome['harness_record_checks']['ledger_rows_memory_watchdog'] for outcome in record['controllers']) and
          box.run_metadata('E2e_hippocampus')['predictions']['recorded_by_earlier_attempts'] == {
              'E2d': sha(box.clone/L.PREDICTIONS)},
          'B4: ledgers carry the label and the watchdog record; the predictions SHA-256 equals that of the E2d attempt')

    # B6: E2e Prostate: a stray file, a plan without input.
    box.control({'E2e_prostate_label1_pyradiomics': {'mode': 'stray', 'sleep': 0.3}})
    code = L.launch(box.settings('E2e_prostate'))
    record = box.run_record('E2e_prostate')
    check(code == 0 and len(record['controllers']) == 3 and
          record['plans']['not_created'][0]['plan_id'] == 'E2e_prostate_label2_pyradiomics' and
          record['final_state_counts']['not_attempted'] == 1 and record['final_state_counts']['completed'] == 3,
          'B6: E2e Prostate: the plan without input is not run and its slot keeps not_attempted')
    check(not record['stray_file_check']['passed'] and record['stray_file_check']['controller_working_folder_files'] == 1,
          'B6: the stray file written in a controller working folder is found')

    # B5: E2a: refused without the E3 run record (D6), then launched in order; one controller at a time; a controller
    # fails.
    write_d6_records(box.clone, {'E3': None})
    launch_refused(box, 'E2a', 'order', 'E2a without the E3 run record (D6)', detail='E3 precedes E2a')
    write_d6_records(box.clone)
    box.control({'E2a_heart_pyradiomics': {'mode': 'crash_after_first'}, 'E2a_heart_mirp': {'mode': 'normal', 'sleep': 0.5}})
    code = L.launch(box.settings('E2a'))
    record = box.run_record('E2a')
    first, second = record['controllers']
    check(code == 3 and record['exit'] == 'controllers_failed' and first['exit_code'] == 1 and second['exit_code'] == 0 and
          first['final_state_counts']['started_without_record'] == 1 and first['final_state_counts']['unstarted'] == 1 and
          second['final_state_counts']['completed'] == 1 and record['final_state_counts']['not_attempted'] == 1,
          'B5: E2a: the failed controller keeps its records (started_without_record, unstarted); no retry; the next '
          'controller ran; exit 3')
    check(utc(first['finished_utc']) <= utc(second['started_utc']) and
          record['concurrency']['max_concurrent_controllers'] == 1 and record['concurrency']['observed_peak_controllers'] == 1,
          'B5: E2a controllers ran one at a time in index order')
    for plan_id in ('E2a_heart_pyradiomics', 'E2a_heart_mirp'):
        argv = box.invocation(plan_id)['argv']
        check(argv[argv.index('--vector-dir')+1] == str(box.rp/'E2a'/'vectors'/plan_id) and
              argv[argv.index('--memory-cap-mib')+1] == '12288' and '--label' not in argv,
              f'B5: {plan_id}: --vector-dir REVPRIV/E2a/vectors/<plan> and --memory-cap-mib 12288, no --label')
    check(record['order_exceptions'] == {} and record['launched_after'] == list(L.ORDER[:7]) and
          record['order']['E3'] == {'status': 'run_record', 'file': f'{L.RESULTS}/E3/run_record.json',
                                    'run_record_sha256': sha(box.clone/L.RESULTS/'E3'/'run_record.json'), 'cites': 'D6'}
          and record['code_watch']['unchanged'] and record['code_watch']['checks'] >= 2,
          'B5: E2a launched in order after the D6 run records and those of E2d, E2e Hippocampus and E2e Prostate; the '
          'watch compared the files at every poll and once after the last controller (unchanged)')

    # B7: E2b: a watched file changes while a controller runs.
    target = box.clone/L.CODE_DIRECTORY/'e2_plans.py'
    original = target.read_bytes()
    box.control({'E2b_pyradiomics': {'mode': 'modify', 'sleep': 3, 'target': str(target)}})
    code = L.launch(box.settings('E2b'))
    record = box.run_record('E2b')
    first, second = record['controllers']
    check(code == 3 and record['interrupted'] == L.CODE_CHANGED and record['launch_stop']['detected'] == 'poll' and
          f'{L.CODE_DIRECTORY}/e2_plans.py' in record['launch_stop']['files'] and first['terminated_by_launcher'] and
          second['not_started_reason'] == L.CODE_CHANGED and second['final_state_counts']['unstarted'] == 2,
          'B7: E2b: a watched file changed (found at a poll), the running controller was stopped and no further '
          'controller started')
    target.write_bytes(original)

    # B8: E2c: the launcher process is killed while a controller runs; then close-out (E2-L10).
    box.control({'E2c_ctx30_pyradiomics': {'mode': 'hang'}})
    starts = box.clone/L.RESULTS/'E2c'/'E2c_ctx30_pyradiomics'/'attempt_starts.jsonl'
    driver, stdout = launch_in_driver(box, 'E2c', lambda: starts.is_file() and starts.stat().st_size > 0)
    check(starts.is_file() and starts.stat().st_size > 0 and driver.poll() is None,
          'B8: E2c launcher running in its own process (in order, without --order-exception); its controller started '
          'a worker')
    code = L.close_out(box.settings('E2c'))
    check(code == 2 and not (box.clone/L.RESULTS/'E2c'/'E2c_run'/'run_record.json').exists(),
          'B8: close-out refused while the launcher holds the E2 launcher lock')
    stub_pid = (box.invocation('E2c_ctx30_pyradiomics') or {}).get('pid')
    remaining = end_driver(box, driver, stdout)
    check(remaining == [] and stub_pid is not None and
          all(item['pid'] != stub_pid for item in L.python_processes() or []),
          'B8: the controller ended with the killed launcher process (job object kill on close)')
    fake = lambda: [{'pid': 999999, 'parent': 1, 'command': 'python revision_harness.py --output '+str(
        box.clone/L.RESULTS/'E2c'/'E2c_ctx30_pyradiomics')}]
    code = L.close_out(box.settings('E2c', process_listing=fake))
    check(code == 2 and not (box.clone/L.RESULTS/'E2c'/'E2c_run'/'run_record.json').exists(),
          'B8: close-out refused while a process names the folders of the attempt')
    e2_plans_file = box.clone/L.E2_PLANS
    restore = restore_after(e2_plans_file, lambda: e2_plans_file.write_bytes(
        e2_plans_file.read_bytes()+b'\n# changed after the attempt\n'))
    code, printed = close_out_printed(box.settings('E2c', process_listing=L.python_processes))
    restore()
    check(code == 2 and printed.get('refused') == 'code_differs_from_run_metadata' and
          printed.get('files') == [L.E2_PLANS] and
          not (box.clone/L.RESULTS/'E2c'/'E2c_run'/'run_record.json').exists(),
          'B8: close-out refused while e2_plans.py differs from the SHA-256 in the run metadata (E2-L10: the close-out '
          'runs the code that ran the attempt)')
    code = L.close_out(box.settings('E2c', process_listing=L.python_processes))
    record = box.run_record('E2c')
    first = record['controllers'][0]
    check(code == 0 and record['interrupted'] == 'launcher_ended_without_run_record' and record['exit'] == 'interrupted'
          and first['final_state_counts']['started_without_record'] == 1 and first['final_state_counts']['unstarted'] == 1
          and all(item['final_state_counts']['unstarted'] == 2 for item in record['controllers'][1:]) and
          record['closed_out_utc'] and public_records_path_free(box)[0],
          'B8: close-out wrote the run record from the records on disk, marked interrupted '
          '(started_without_record 1, unstarted 7); the close-out started no worker')
    check(set(record['closed_out_by']) == {'utc', 'run_e2_sha256', 'revision_harness_sha256', 'e2_plans_sha256'} and
          record['closed_out_by']['run_e2_sha256'] == sha(HERE/'run_e2.py') and
          record['closed_out_by']['revision_harness_sha256'] == sha(box.clone/L.HARNESS) and
          record['closed_out_by']['e2_plans_sha256'] == sha(e2_plans_file) and
          all(set(item['reason_codes_by_final_state'].get('unstarted', {})) == {'launcher_interrupted'}
              for item in record['controllers']) and
          all(item['not_started_reason'] == 'launcher_ended_without_run_record' for item in record['controllers'][1:]),
          'B8: closed_out_by records the SHA-256 of run_e2.py, revision_harness.py and e2_plans.py; the unstarted slots '
          'carry the reason launcher_interrupted')
    check(L.close_out(box.settings('E2c', process_listing=L.python_processes)) == 2,
          'B8: a second close-out is refused (the run record exists)')

    # Close-out of an attempt without run metadata (its leftover harness folder moves with it); close-out without an
    # attempt.
    leftover_id = L.expected_plan_ids('E2c_full')[0]
    leftover = Path(L.attempt_paths({'root': box.clone.resolve(), 'revpriv': box.rp}, leftover_id, L.FIRST,
                                    'E2c_full')['output'])
    write_text(leftover/'planned_slots.json', '[]\n')
    (box.clone/L.RESULTS/'E2c'/'E2c_full_run').mkdir()
    code = L.close_out(box.settings('E2c_full', process_listing=L.python_processes))
    refusals = box.refusals('E2c_full')
    refusal = read(refusals[-1]/'refusal.json') if refusals else {}
    check(code == 0 and not box.evidence('E2c_full') and refusal.get('kind') == 'attempt_without_run_metadata' and
          (refusal.get('details') or {}).get('leftover_harness_folders_moved') == [f'{leftover_id} output folder'] and
          not leftover.exists() and (refusals[-1]/'private_run'/'leftover_harness_folders'/'output'/leftover_id /
                                     'planned_slots.json').is_file(),
          'B: close-out of an attempt without run metadata records it as refused (no worker can have started); its '
          'leftover harness folder moved with it (E2-L10)')
    check(L.close_out(box.settings('E2c_full', process_listing=L.python_processes)) == 2,
          'B: close-out refused when the arm has no attempt (nothing written)')

    # B9: E2c_full with every earlier run record (the D6 items and every earlier E2 plan set).
    box.control({plan_id: {'mode': 'normal', 'sleep': 0.3} for plan_id in L.expected_plan_ids('E2c_full')})
    code = L.launch(box.settings('E2c_full'))
    record = box.run_record('E2c_full')
    check(code == 0 and record['order_exceptions'] == {} and record['launched_after'] == list(L.ORDER[:10]) and
          set(record['order']) == set(L.ORDER[:10]) and
          all(value['status'] == 'run_record' for value in record['order'].values()) and
          record['final_state_counts']['completed'] == 2,
          'B9: E2c_full: every earlier item (E5, E6b, E3, E4, E2d, E2e x 2, E2a, E2b, E2c) has its run record; launched '
          'without exception; E2c_full and E2c share the folder results/revision_2026_12/E2c')
    check(public_records_path_free(box)[0] and L.bytecode_in(box.clone) == [],
          'B: every public record of the sandbox is path-free; no bytecode in the sandbox repository')
    retry_checks(scratch)
    job_checks(scratch)


def close_out_printed(settings):
    """L.close_out with what it prints captured (and echoed): (exit code, the JSON object it printed, or {})."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = L.close_out(settings)
    text = buffer.getvalue()
    sys.stdout.write(text)
    sys.stdout.flush()
    try:
        printed = json.loads(text)
    except ValueError:
        printed = {}
    return code, printed if isinstance(printed, dict) else {}


def starts_of(box, plan_set, plan_id, attempt=None):
    """The attempt starts that the stand-in harness wrote for a plan in an attempt (default: the first)."""
    paths = L.attempt_paths({'root': box.clone.resolve(), 'revpriv': box.rp}, plan_id, attempt or L.FIRST, plan_set)
    return len(L.read_jsonl(Path(paths['output'])/'attempt_starts.jsonl')[0])


def retry_checks(scratch):
    """E2-L06 with a known answer, in a sandbox of its own. An E2d launcher is killed while its first plan has completed
    one slot and hangs in the next and its second plan hangs in its first slot. A technical retry before the
    close-out is refused; the close-out records the attempt; a retry after the cut-off, with other E2 code or with a
    reason that is not a reason code is refused. The retry reruns both plans whole with the verified commands, only
    the attempt folders changed; the combined final states take the first attempt's ledger row where it exists; a
    second retry has nothing to retry; the retry's own close-out (--attempt technical_retry_1) refuses while e2_plans.py
    differs and then writes the same final states."""
    box = Sandbox.create(scratch, 'R', 'stub')
    mr = [synthetic_input('Synthetic_mr_01', 'mr', 11)]
    workflows = ('identity_mr', 'linear_1p5_mr', 'cubic_2_mr')
    first_id, second_id = 'E2d_heart_pyradiomics', 'E2d_heart_mirp'
    box.add_plan_set('E2d', {first_id: spec(mr, workflows), second_id: spec(mr, workflows)})
    box.write_predictions(['E2d'])
    box.control({first_id: {'mode': 'hang_after_first', 'sleep': 0.3}, second_id: {'mode': 'hang'}})
    driver, stdout = launch_in_driver(box, 'E2d', lambda: starts_of(box, 'E2d', first_id) == 2 and
                                      starts_of(box, 'E2d', second_id) == 1)
    check(starts_of(box, 'E2d', first_id) == 2 and starts_of(box, 'E2d', second_id) == 1 and driver.poll() is None,
          'B: technical retry: E2d launcher running in its own process; its first plan completed one slot and hangs in '
          'the next, its second plan hangs in its first slot')
    check(end_driver(box, driver, stdout) == [],
          'B: technical retry: the launcher process was killed; its controllers ended with it (job object)')
    launch_refused(box, 'E2d', 'technical_retry', 'a technical retry before the close-out of the first attempt',
                   box.settings('E2d', technical_retry='host_restart'), detail='--close-out')
    code = L.close_out(box.settings('E2d', process_listing=L.python_processes))
    record = box.run_record('E2d')
    counts = {item['plan_id']: item['final_state_counts'] for item in record['controllers']}
    check(code == 0 and record['interrupted'] == 'launcher_ended_without_run_record' and
          [counts[first_id][name] for name in ('completed', 'started_without_record', 'unstarted')] == [1, 1, 1] and
          [counts[second_id][name] for name in ('completed', 'started_without_record', 'unstarted')] == [0, 1, 2],
          'B: technical retry: the close-out recorded the first attempt (first plan: completed 1, started_without_record '
          '1, unstarted 1; second plan: started_without_record 1, unstarted 2)')
    cutoff = L.analysis_cutoff(box.clone)
    for overrides, check_name, detail, name in (
            ({'now': lambda: cutoff+timedelta(seconds=1)}, 'cutoff', 'no technical retry starts after it',
             'after the analysis cut-off (E2-L11)'),
            ({'preflight': fake_preflight(box, wrong={f'{L.CODE_DIRECTORY}/selftest_e2_plans.py': '2'*64})},
             'technical_retry', 'e2_files_sha256', 'with E2 code that differs from the first attempt, without --deviation'),
            ({'technical_retry': 'Host restart'}, 'technical_retry', 'reason code',
             'with a reason that is not a reason code')):
        launch_refused(box, 'E2d', check_name, f'a technical retry {name}',
                       box.settings('E2d', **{'technical_retry': 'host_restart', **overrides}), detail=detail)
    retry = 'technical_retry_1'
    box.control({first_id: {'mode': 'normal', 'sleep': 0.3}, second_id: {'mode': 'normal', 'sleep': 0.3}})
    code = L.launch(box.settings('E2d', technical_retry='host_restart'))
    record, metadata = box.run_record('E2d', retry), box.run_metadata('E2d', retry)
    across = record['final_states_across_attempts']
    labels = [item['attempt'] for plan_id in (first_id, second_id) for item in across['by_plan'][plan_id]['slots']]
    check(code == 0 and record['attempt'] == retry and record['exit'] == 'completed' and
          across['attempts'] == ['first', retry] and labels == ['first']+[retry]*5 and
          record['final_state_counts']['completed'] == 6 and
          sum(record['final_state_counts'][name] for name in L.RUN_FINAL_STATES) == 6 and
          record['attempt_final_state_counts']['completed'] == 6 and record['stray_file_check']['passed'],
          'B: technical retry: both plans rerun whole; each slot counted once in the combined final states, slot 0 of '
          'the first plan from the first attempt (its ledger row takes precedence), the others from the retry '
          '(E2-L06, E2-L08)')
    entry = metadata['technical_retry']
    check(entry['reason'] == 'host_restart' and entry['attempt'] == retry and
          entry['plans_rerun'] == [first_id, second_id] and
          entry['slots_without_ledger_row'] == {first_id: 2, second_id: 3} and
          [item['attempt'] for item in entry['earlier_run_records']] == ['first'] and
          all(value is True for value in entry['identity_with_first_attempt'].values()),
          'B: technical retry: its run metadata records the reason, the plans rerun, the slots without a ledger row, the '
          'earlier run record and the identity with the first attempt')
    commands = {item['plan_id']: item['command']
                for item in read(box.rp/'E2d'/'run'/'execution_plan_private.json')['controllers']}
    where = {'root': box.clone.resolve(), 'revpriv': box.rp}
    check(all(box.invocation(plan_id)['argv'] == L.retry_command(
        commands[plan_id], L.attempt_paths(where, plan_id, retry, 'E2d'))[6:] for plan_id in (first_id, second_id)),
          'B: technical retry: each controller ran the verified command of the first attempt with only --output and '
          '--private-log-dir replaced by the folders of the retry')
    launch_refused(box, 'E2d', 'technical_retry', 'a second technical retry when every planned slot has a ledger row',
                   box.settings('E2d', technical_retry='host_restart'), detail='nothing_to_retry')
    record_path = box.run_folders('E2d', retry)['public']/'run_record.json'
    os.replace(record_path, box.base/'launcher_run_record_technical_retry_1.json')
    e2_plans_file = box.clone/L.E2_PLANS
    restore = restore_after(e2_plans_file, lambda: e2_plans_file.write_bytes(
        e2_plans_file.read_bytes()+b'\n# changed after the attempt\n'))
    code, printed = close_out_printed(box.settings('E2d', attempt=retry, process_listing=L.python_processes))
    restore()
    check(code == 2 and printed.get('refused') == 'code_differs_from_run_metadata' and not record_path.exists(),
          'B: technical retry: its close-out is refused while e2_plans.py differs from its run metadata (nothing '
          'written)')
    code = L.close_out(box.settings('E2d', attempt=retry, process_listing=L.python_processes))
    closed = box.run_record('E2d', retry)
    closed_labels = [item['attempt'] for plan_id in (first_id, second_id)
                     for item in closed['final_states_across_attempts']['by_plan'][plan_id]['slots']]
    check(code == 0 and closed['attempt'] == retry and closed['interrupted'] == 'launcher_ended_without_run_record' and
          set(closed['closed_out_by']) == {'utc', 'run_e2_sha256', 'revision_harness_sha256', 'e2_plans_sha256'} and
          closed['closed_out_by']['e2_plans_sha256'] == sha(e2_plans_file) and
          closed['final_state_counts'] == record['final_state_counts'] and closed_labels == labels and
          closed['technical_retry'] == metadata['technical_retry'],
          'B: technical retry: close-out --attempt technical_retry_1 writes its run record from the records on disk '
          '(the combined final states and labels of the launcher record), with closed_out_by')
    check(public_records_path_free(box)[0], 'B: technical retry: every public record of its sandbox is path-free')


def job_checks(scratch):
    """E2-L07 in a sandbox of its own: no controller starts without a job object; a controller that cannot be assigned
    to it is stopped, the running controller is stopped and no further controller starts; a file listed by the plan
    freezes that changes during a run stops the run at the next poll."""
    box = Sandbox.create(scratch, 'J', 'stub')
    mr, ct = [synthetic_input('Synthetic_mr_01', 'mr', 11)], [synthetic_input('Synthetic_ct_01', 'ct', 21)]
    box.add_plan_set('E2d', {'E2d_heart_pyradiomics': spec(mr, ('identity_mr', 'cubic_2_mr')),
                             'E2d_heart_mirp': spec(mr, ('identity_mr', 'cubic_2_mr')),
                             'E2d_lung_pyradiomics': spec(ct, ('identity_ct', 'cubic_2_ct')),
                             'E2d_lung_mirp': spec(ct, ('identity_ct', 'cubic_2_ct'))})
    box.add_plan_set('E2e_hippocampus', {plan_id: spec(mr, ('identity_mr',))
                                         for plan_id in L.expected_plan_ids('E2e_hippocampus')})
    box.write_predictions(['E2d', 'E2e_hippocampus'])
    launch_refused(box, 'E2d', 'job_object', 'the job object cannot be created (E2-L07)',
                   box.settings('E2d', job_factory=UncreatedJob), detail='no controller starts without it')
    launch_refused(box, 'E2d', 'job_object', 'creating the job object raises (E2-L07)', box.settings(
        'E2d', job_factory=lambda: (_ for _ in ()).throw(OSError('synthetic'))), detail='OSError')
    flaky = FlakyJob()
    box.control({'E2d_heart_pyradiomics': {'mode': 'normal', 'sleep': 2.0}})
    code = L.launch(box.settings('E2d', job_factory=lambda: flaky))
    record = box.run_record('E2d')
    first, second, *rest = record['controllers']
    check(code == 3 and record['interrupted'] == 'job_object_assignment_failed' and
          record['launch_stop']['reason'] == 'job_object_assignment_failed' and
          record['launch_stop']['plan_id'] == 'E2d_heart_mirp' and
          second['start_failed'] == 'job_object_assignment_failed' and second['job_object_assigned'] is False and
          first['terminated_by_launcher'] and first['final_state_counts']['completed'] >= 1 and len(rest) == 2 and
          all(item['not_started_reason'] == 'job_object_assignment_failed' and
              item['final_state_counts']['unstarted'] == 2 for item in rest) and
          record['job_object']['kill_on_launcher_exit'] is False,
          'B: job object: a controller that cannot be assigned to it is stopped, the running controller is stopped and '
          'no further controller starts (E2-L07)')
    target = box.clone/'protocol'/'operational_benchmark.md'
    restore = restore_after(target, lambda: None)
    box.control({L.expected_plan_ids('E2e_hippocampus')[0]: {'mode': 'modify', 'sleep': 0.5, 'target': str(target)}})
    code = L.launch(box.settings('E2e_hippocampus'))
    restore()
    record = box.run_record('E2e_hippocampus')
    check(code == 3 and record['interrupted'] == L.CODE_CHANGED and record['launch_stop']['detected'] == 'poll' and
          record['launch_stop']['files'] == ['protocol/operational_benchmark.md'],
          'B: a file listed by the plan freezes (protocol/operational_benchmark.md) changed during a run: the run '
          'stopped at the next poll (E2-L07)')
    check(public_records_path_free(box)[0], 'B: job object: every public record of its sandbox is path-free')


# ------------------------------------------------------------------ C: revision harness on synthetic images

def part_c(scratch):
    pair = two_label_pair(scratch/'C_inputs')
    inputs = [{'id': 'Synthetic_two_label', 'kind': 'image', 'modality': 'mr', 'image_sha256': sha(pair['image']),
               'mask_sha256': sha(pair['mask']), 'collection': 'Synthetic', 'selection_rank': 1}]
    manifest = {'Synthetic_two_label': {'image': str(pair['image']), 'mask': str(pair['mask'])}}
    box = Sandbox.create(scratch, 'C1', 'copy')
    check(sha(box.clone/L.HARNESS) == sha(REPOSITORY/L.HARNESS), 'C1: the sandbox harness is byte-identical')
    # One heavy worker at a time on the shared host: PyRadiomics label 2 in an E2e Hippocampus-like set, then MIRP
    # label 2 in an E2e Prostate-like set (whose order rule needs the Hippocampus run record). E2d has no plan index
    # here and predictions.json records it absent, so it is named with --order-exception E2d=absent (E2-L05).
    without = {'created': False, 'not_attempted': 1}
    box.add_plan_set('E2e_hippocampus', {'E2e_hippocampus_label1_pyradiomics': without,
                                         'E2e_hippocampus_label1_mirp': without,
                                         'E2e_hippocampus_label2_pyradiomics': spec(inputs, ('identity_mr',),
                                                                                    manifest=manifest),
                                         'E2e_hippocampus_label2_mirp': without})
    box.add_plan_set('E2e_prostate', {'E2e_prostate_label1_pyradiomics': without, 'E2e_prostate_label1_mirp': without,
                                      'E2e_prostate_label2_pyradiomics': without,
                                      'E2e_prostate_label2_mirp': spec(inputs, ('identity_mr',), manifest=manifest)})
    box.write_predictions(['E2e_hippocampus', 'E2e_prostate'])
    for plan_set, plan_id, engine in (('E2e_hippocampus', 'E2e_hippocampus_label2_pyradiomics', 'PyRadiomics'),
                                      ('E2e_prostate', 'E2e_prostate_label2_mirp', 'MIRP')):
        started = time.time()
        code = L.launch(box.settings(plan_set, order_exceptions={'E2d': 'absent'}))
        record = box.run_record(plan_set)
        check(code == 0 and record['exit'] == 'completed' and [item['exit_code'] for item in record['controllers']] == [0],
              f'C1: {plan_set}: the revision harness ran {plan_id} ({engine}, label 2) in {time.time()-started:.0f} s, '
              'exit 0')
        item = record['controllers'][0]
        rows, _ = L.read_jsonl(box.clone/L.RESULTS/'E2e'/plan_id/'cases.jsonl')
        row = rows[0] if rows else {}
        watch = row.get('revision_memory_watchdog') or {}
        check(item['final_state_counts']['completed'] == 1 and row.get('completed') is True and
              row.get('revision_label') == 2 and watch.get('cap_mib') == 12288 and watch.get('cap_exceeded') is False and
              all(value is True for value in item['harness_record_checks'].values()),
              f'C1: {plan_id}: completed with revision_label 2 and the 12,288 MiB watchdog record; every harness-record '
              'check passed (planned slots of the harness equal those computed by the launcher)')
        check(record['stray_file_check']['passed'] and record['final_state_counts']['not_attempted'] == 3,
              f'C1: {plan_set}: stray-file check passed; the 3 plans without input keep not_attempted')
    record = box.run_record('E2e_prostate')
    check(record['order']['E2e_hippocampus']['status'] == 'run_record' and record['order_exceptions'] ==
          {'E2d': 'absent'} and record['order']['E2d'] == {'status': 'absent',
                                                           'predictions_sha256': sha(box.clone/L.PREDICTIONS)} and
          record['predictions']['recorded_by_earlier_attempts'] == {'E2e_hippocampus': sha(box.clone/L.PREDICTIONS)},
          'C1: E2e Prostate followed the E2e Hippocampus run record, with E2d absent in predictions.json; the '
          'predictions SHA-256 was unchanged')

    box = Sandbox.create(scratch, 'C2', 'tiny_cap')
    box.add_plan_set('E2a', {'E2a_heart_pyradiomics': spec(inputs, ('identity_mr',), manifest=manifest),
                             'E2a_lung_mirp': {'created': False, 'not_attempted': 1}})
    box.write_predictions(['E2a'])
    code = L.launch(box.settings('E2a', order_exceptions={item: 'absent'
                                                          for item in ('E2d', 'E2e_hippocampus', 'E2e_prostate')}))
    record = box.run_record('E2a')
    item = record['controllers'][0]
    rows, _ = L.read_jsonl(box.clone/L.RESULTS/'E2a'/'E2a_heart_pyradiomics'/'cases.jsonl')
    check(code == 0 and item['exit_code'] == 0 and item['final_state_counts']['failed'] == 1 and
          item['failed_reason_codes'] == {'memory_cap': 1} and item['memory_cap_slots'] == 1 and
          rows[0].get('reason_code') == 'memory_cap' and rows[0]['revision_memory_watchdog']['cap_exceeded'] is True,
          'C2: a worker above the 40 MiB test cap was terminated and recorded as failed: memory_cap')
    vector_folder = box.rp/'E2a'/'vectors'/'E2a_heart_pyradiomics'
    check(vector_folder.is_dir() and not any(vector_folder.iterdir()) and item['harness_record_checks_passed'] and
          record['stray_file_check']['passed'],
          'C2: --vector-dir folder created by the harness and empty (no vector of a terminated worker); records consistent')


# ------------------------------------------------------------------ D: this repository, read only

def predict_states_conformance(scratch):
    """predictions.json assembled by the functions of predict_states.py, as present in this working tree, for a
    synthetic plan set: the launcher's check accepts it, and refuses it once a planned slot is removed. Nothing is run
    by predict_states.py: only its enumeration and record functions are called. Strict: the self-test fails if the
    module is absent or its functions cannot be called with the documented inputs."""
    check((HERE/'predict_states.py').is_file(), 'D: predict_states.py is present, so its output format is checked')
    box = Sandbox.create(scratch, 'P', 'stub')
    mr, ct = [synthetic_input('Synthetic_mr_01', 'mr', 11)], [synthetic_input('Synthetic_ct_01', 'ct', 21)]
    box.add_plan_set('E2d', {'E2d_heart_pyradiomics': spec(mr, ('identity_mr', 'cubic_2_mr')),
                             'E2d_heart_mirp': spec(mr, ('identity_mr',)),
                             'E2d_lung_pyradiomics': spec(ct, ('identity_ct', 'linear_1p5_ct')),
                             'E2d_lung_mirp': spec(ct, ('cubic_2_ct',))})
    functions = e2_plans.load_harness(REPOSITORY)
    try:
        import importlib
        module = importlib.import_module('predict_states')
        index = read(box.index_path('E2d'))
        not_planned = index['not_planned_record']['file']
        sets = {plan_set: {'status': 'absent'} for plan_set in module.PLAN_SETS}
        sets['E2d'] = {
            'status': 'present', 'index': index, 'index_file': L.index_relative('E2d'),
            'index_sha256': sha(box.index_path('E2d')), 'not_planned': read(box.clone/not_planned),
            'not_planned_file': not_planned, 'not_planned_sha256': index['not_planned_record']['sha256'],
            'private_record_sha256': sha(box.private_path('E2d')), 'verification': {'synthetic': True},
            'plans': [{'entry': entry, 'plan': read(box.clone/entry['plan']), 'plan_file': entry['plan'],
                       'plan_path': str(box.clone/entry['plan']),
                       'manifest_path': str(box.rp/'E2d'/'plans'/f"{entry['plan_id']}_inputs.json")}
                      for entry in index['plans'] if entry.get('created')]}
        items, carried = module.enumerate_slots(sets, functions['planned_slots'])
        prediction = {'pair_state': 'unavailable', 'checkpoints': [], 'declaration_status': 'derived', 'refusal': None,
                      'source': None, 'header': None, 'grids': [], 'tie_rule': None}
        ledger = [{'item': item['item'], 'final_state': 'failed' if position == 0 else 'completed',
                   'reason_code': 'worker_failed' if position == 0 else None, 'memory_watchdog': {}, 'window': {},
                   'record_sha256': None} for position, item in enumerate(items)]
        work_plan = {'mode': 'selftest', 'items': items, 'carried': carried, 'code': {}, 'memory': {},
                     'plan_set_records': module.plan_set_records(sets), 'plan_sets': module.plan_set_records(sets)}
        result = {'ledger': ledger, 'records': {item['item']: {'prediction': dict(prediction), 'memory': {}}
                                                for item in items[1:]}}
        predictions = json.loads(json.dumps(module.assemble_predictions(work_plan, 'f'*64, result, {}, {}, [])))
    except Exception as error:  # noqa: BLE001  (strict: any exception fails the self-test)
        check(False, 'D: the functions of predict_states.py assemble a synthetic predictions.json '
                     f'({type(error).__name__}: {str(error)[:160]})')
    expected = {'E2d': box.expectation('E2d')}
    problems, coverage = L.check_predictions(predictions, expected, complete=True)
    check(problems == [] and sum(value['covered'] for value in coverage.values()) == len(items) and
          sum(value['predicted'] for value in coverage.values()) == len(items)-1,
          f'D: a predictions.json assembled by predict_states.py ({len(items)} planned slots, one not completed) is '
          f'accepted by the launcher (problems: {problems[:2]})')
    plans = predictions.get('plans')
    if isinstance(plans, dict) and plans.get('E2d_lung_mirp', {}).get('slots'):
        plans['E2d_lung_mirp']['slots'].pop()
    elif isinstance(predictions.get('slots'), list):
        predictions['slots'] = [entry for entry in predictions['slots'] if entry.get('plan_id') != 'E2d_lung_mirp']
    problems, _ = L.check_predictions(predictions, expected, complete=True)
    check(any('E2d_lung_mirp' in text for text in problems),
          'D: the same predictions.json without one planned slot is refused')


def part_d(scratch, roots_path):
    head, states = L.committed_state(REPOSITORY, [L.REVISION_FREEZE, f'{L.RESULTS}/E2P/__selftest_absent__.json'])
    check(head['branch'] == L.BRANCH and len(head['commit']) == 40 and L.is_committed(states[L.REVISION_FREEZE]) and
          states[L.REVISION_FREEZE]['head_blob_sha256'] == L.REVISION_FREEZE_SHA256,
          'D: committed_state: the revision freeze record is committed unchanged on branch revision-2026-12')
    absent = states[f'{L.RESULTS}/E2P/__selftest_absent__.json']
    check(not L.is_committed(absent) and L.describe_state(absent) == 'missing', 'D: committed_state: an absent file')
    tracked = L.git_output(REPOSITORY, 'ls-files', '--', L.LAUNCHER).strip() == L.LAUNCHER
    _, states = L.committed_state(REPOSITORY, [L.LAUNCHER])
    check(L.is_committed(states[L.LAUNCHER]) == (tracked and states[L.LAUNCHER]['status'] == ''),
          f"D: committed_state of run_e2.py agrees with git ({L.describe_state(states[L.LAUNCHER]) if not tracked else 'tracked'})")
    settings = L.study_settings(roots_path, 'E2d')
    check(settings['launcher_environment'] in L.LAUNCHER_ENVIRONMENTS and settings['root'] == REPOSITORY,
          f"D: study_settings accepts this interpreter ({settings['launcher_environment']}) and writes nothing")
    passed, public, _ = settings['preflight']()
    rule = L.code_rule(public, settings)
    untracked = [path for path in public.get('untracked_files_not_part_of_this_run') or [] if L.E2_FILE.fullmatch(path)]
    check(isinstance(passed, bool) and isinstance(public.get('checks'), dict) and (not untracked or not rule['passed']),
          f"D: real preflight ran (passed {passed}); the code rule "
          f"{'passed' if rule['passed'] else 'refuses: ' + rule['problems'][0][:100]}")
    try:
        L.load_plan_set(settings)
        plans = 'verified'
    except L.CheckFailed as error:
        plans = str(error)
    check(plans == 'verified' or plans.startswith(('e2_plans.py --verify refused the plan set',
                                                   'e2_plans.check_study_index refused the plan index')),
          f'D: e2_plans.verify_plan_set and e2_plans.check_study_index through load_plan_set: {plans[:100]}')
    check(L.frozen_helper_problems(REPOSITORY) == [], 'D: the frozen helper scripts equal Appendix C.1')
    predict_states_conformance(scratch)
    listing = L.python_processes()
    others = L.other_revision_processes(listing)
    check(isinstance(listing, list) and any(item['pid'] == os.getpid() for item in listing) and
          all(item['pid'] != os.getpid() for item in others or []),
          f'D: host listing works; this process is excluded ({len(others or [])} other revision processes now)')
    script = str(HERE/'run_e2.py')
    tools = REAL['environments']['ENV_TOOLS']
    def cli(arguments, environment=None, interpreter=tools, flags=('-I', '-B', '-X', 'utf8')):
        process = subprocess.run([interpreter, *flags, script, *arguments], capture_output=True, text=True,
                                 encoding='utf-8', env=environment or child_environment(), cwd=str(scratch))
        lines = [line for line in process.stdout.splitlines() if line.startswith('{')]
        return process.returncode, json.loads(lines[-1]) if lines else {}, process
    code, value, _ = cli(['e2d', '--roots', str(roots_path)], flags=('-I', '-X', 'utf8'))
    check(code == 2 and value.get('refused') == 'interpreter' and '-B' in value.get('unmet', []),
          'D: command line refused without -B, before any repository module is imported')
    environment = child_environment()
    environment.pop('PYTHONDONTWRITEBYTECODE')
    code, value, _ = cli(['e2d', '--roots', str(roots_path)], environment=environment)
    check(code == 2 and value.get('refused') == 'interpreter' and 'PYTHONDONTWRITEBYTECODE=1' in value.get('unmet', []),
          'D: command line refused without PYTHONDONTWRITEBYTECODE=1')
    code, value, _ = cli(['e2d', '--roots', str(scratch/'B'/'roots.json')])
    check(code == 2 and value.get('refused') == 'roots_manifest_sha256_differs_from_freeze',
          'D: command line refused with a roots manifest that the revision freeze does not bind')
    for arguments, refusal, name in (
            (['--order-exception', 'E9=D1'], 'order_exception_argument', 'an --order-exception with an unknown item'),
            (['--order-exception', 'E5=synthetic reason'], 'order_exception_argument',
             'an --order-exception with a free-text reason'),
            (['--order-exception', 'E5=absent'], 'order_exception_argument', 'absent for a D6 item'),
            (['--deviation', 'd1'], 'deviation_argument', 'a --deviation that is not D<k>'),
            (['--technical-retry', 'Host restart'], 'technical_retry_argument',
             'a --technical-retry reason that is not a reason code'),
            (['--attempt', 'technical_retry_1'], 'attempt_without_close_out', '--attempt without --close-out'),
            (['--close-out', '--attempt', 'second'], 'attempt_argument', 'an --attempt that names no attempt'),
            (['--close-out', '--order-exception', 'E5=D1'], 'close_out_takes_no_order_exception',
             'close-out with an order exception'),
            (['--close-out', '--deviation', 'D1'], 'close_out_takes_no_deviation', 'close-out with a deviation'),
            (['--close-out', '--technical-retry', 'host_restart'], 'close_out_takes_no_technical_retry',
             'close-out with a technical retry')):
        code, value, _ = cli(['e2a', '--roots', str(roots_path), *arguments])
        check(code == 2 and value.get('refused') == refusal and value.get('written') == 'nothing',
              f'D: command line refused before anything is written: {name} ({refusal})')
    base = getattr(sys, '_base_executable', None)
    if base and Path(base).is_file() and not any(os.path.samefile(base, value) for value in REAL['environments'].values()
                                                 if Path(value).is_file()):
        code, value, _ = cli(['e2d', '--roots', str(roots_path)], interpreter=base)
        check(code == 2 and value.get('refused') == 'interpreter_is_not_a_protocol_environment',
              'D: command line refused in an interpreter that is not a protocol environment')
    code, _, process = cli(['--roots', str(roots_path)])
    check(code == 2 and 'give an arm' in process.stderr, 'D: command line refused without an arm')
    process = subprocess.run([tools, '-I', '-B', '-X', 'utf8', script, '--print-clarifications'], capture_output=True,
                             text=True, encoding='utf-8', env=child_environment(), cwd=str(scratch))
    check(process.returncode == 0 and process.stdout == L.clarifications_text(),
          'D: --print-clarifications prints the readings block')
    process = subprocess.run([tools, '-I', '-B', '-X', 'utf8', script, '--print-amendment'], capture_output=True,
                             text=True, encoding='utf-8', env=child_environment(), cwd=str(scratch))
    text, lines = process.stdout, process.stdout.splitlines()
    number = e2_plans.next_entry_number((REPOSITORY/L.DEVIATIONS).read_text(encoding='utf-8'))
    check(process.returncode == 0 and lines and lines[0] == f'### D{number}: {e2_plans.READINGS_TITLES[2]}' and
          lines[2:] == L.amendment_text().splitlines()[2:] and not L.PATH_PATTERN.search(text) and
          e2_plans.amendment_recorded(DEVIATIONS_HEAD+text.replace(f'### D{number}:', '### D1:', 1),
                                      L.LAUNCH_READINGS, L.readings_sha256()) == 'D1',
          f'D: --print-amendment prints one DEVIATIONS.md entry (D{number}) with the readings SHA-256 and every reading '
          'line verbatim, path-free')
    process = subprocess.run([tools, '-I', '-B', '-X', 'utf8', script, '--print-amendment', '--roots', 'x'],
                             capture_output=True, text=True, encoding='utf-8', env=child_environment(), cwd=str(scratch))
    check(process.returncode == 2 and process.stdout == '',
          'D: --print-amendment with another argument is refused and prints nothing')


# ------------------------------------------------------------------ main

def e2_entries():
    """E2 folders of the repository results and of REVPRIV (none may be created by this self-test)."""
    revpriv = Path(REAL['roots']['REVPRIV'])
    found = sorted(path.name for path in (REPOSITORY/L.RESULTS).iterdir() if path.name.startswith('E2'))
    found += sorted('REVPRIV/'+path.name for path in revpriv.iterdir() if path.name.startswith('E2'))
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--scratch', required=True, type=Path)
    parser.add_argument('--parts', default='ABCD')
    args = parser.parse_args()
    REAL.update(read(args.roots))
    revpriv = Path(REAL['roots']['REVPRIV']).resolve()
    scratch = args.scratch.resolve()
    if (revpriv/'selftest') not in scratch.parents or L.inside(scratch, REPOSITORY) or \
            (scratch.exists() and any(scratch.iterdir())):
        raise SystemExit('Give --scratch as a new or empty folder strictly inside REVPRIV/selftest/, outside the repository.')
    scratch.mkdir(parents=True, exist_ok=True)
    tested = {name: sha(HERE/name) for name in ('run_e2.py', 'selftest_e2_launcher.py')}
    print(json.dumps({'tested_files_sha256': tested, 'python': sys.version.split()[0]}), flush=True)
    before = e2_entries()
    started = time.time()
    if 'A' in args.parts:
        part_a(scratch)
    if 'B' in args.parts:
        part_b(scratch)
    if 'C' in args.parts:
        part_c(scratch)
    if 'D' in args.parts:
        if 'B' not in args.parts:
            Sandbox.create(scratch, 'B', 'stub')
        part_d(scratch, args.roots.resolve())
    check(L.bytecode_in(REPOSITORY) == [], 'hygiene: no __pycache__ or .pyc in the repository')
    check(e2_entries() == before, f'hygiene: no E2 folder created in the repository results or in REVPRIV ({before})')
    check({name: sha(HERE/name) for name in tested} == tested, 'hygiene: the tested files did not change during the run')
    print(json.dumps({'passed': len(PASSED), 'parts': args.parts, 'seconds': round(time.time()-started, 1),
                      'tested_files_sha256': tested}), flush=True)


if __name__ == '__main__':
    main()
