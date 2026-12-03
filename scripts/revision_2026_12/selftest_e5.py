"""Self-test of the E5 code on synthetic inputs only; no study image is opened.

Groups:
  common    (any interpreter): the slot list reimplemented in e5_common equals the frozen planned_slots.json
            for the frozen coverage plan; the partner map derived from the frozen ranks equals Appendix B.3;
            the planned E5 counts (1,224 pairs, 72 SPV units) from the frozen plan without running anything;
            the status, final-state, workflow and route helpers; the interpretations bound in the plan and the
            amendment entry and refusal; the ledger reader (a final line cut short, a damaged ledger); attempt
            evidence and attempt folders; the host-wide check of other revision processes on fabricated and
            live process listings.
  spv       (ENV_PYR): e5_spv on synthetic image files (two MR and two CT sources, one with nearest-
            neighbour ties): every unit against an independent audit_pyradiomics run on the same input
            (loaded-input state, observed frame and evidence equal the standalone check; internal-route
            digest equals a direct extraction); identity units satisfied on the input files; the
            externalised-route gate passes; a lossy writer and an altered externalised configuration
            give gate_failed; the exactness rules of the gate; an altered input fails its hash check; an
            unsupported declaration gives unavailable; image and mask grids differing by 1e-9 mm give
            no declaration, as in audit_pyradiomics; the MetaImage save format reproduces arbitrary
            double-precision geometry exactly; the SPV controller end to end (ledger, path-free and labelled
            output, refusals, per-unit timeout); a worker whose code differs from the controller's digest.
  launcher  (ENV_TOOLS, --roots for the engine interpreters): launch checks that refuse before anything is
            written; run_e5.execute on a synthetic plan of the same shape as the frozen one (two collections
            x two sources, the six frozen workflows): 17 harness controllers (PyRadiomics P0-P7 in ENV_PYR,
            MIRP P0-P6 in ENV_MIRP_B) and the SPV controller, at most 6 jobs (so at most 6 workers) at a time,
            every job started with exit code 0 (shared output parents created first); the plan record and its
            SHA-256 before the first worker, the partner map, the job records, the code watch, the job
            object, path-free public output, no stray file, the refusal to run over existing output, the
            launcher's input refusals; a changed E5 file that stops the run; a terminated launcher that takes
            its controllers with it; --close-out on a copy (lock, live processes, a final ledger line cut
            short); --technical-retry on a copy (refusals, the controllers with pairs without a record only);
            and a start refused by preflight, with every data root pointing to a missing scratch path, that
            records its refusal under REVPRIV/E5/refused_starts/ without blocking a later start.
  analysis  (ENV_TOOLS, after launcher): frozen-harness and revision-harness reference runs of the same
            synthetic plan stand in for the frozen ledger and E0b; e5_analysis on the launcher output (P0
            gate, verdicts, cross-tabulations recomputed independently, the sensitivity view, the headline
            proportion and its breakdown, the tie-slot comparison, spread-group completeness, SPV consistency,
            feature impact against an independent computation, P7, existing-evidence rows on fabricated
            records, path-free labelled outputs, no overwrite); the analysis guards (run records, ENV_TOOLS
            inventory, code against the run record, new output folder); the analysis of the technical-retry
            copy; then the same analysis on a copy with injected faults whose effects are known (P0 mismatch,
            P0 timeout and P0 without a record, and exclusion of those slots from every endpoint with the
            sensitivity view; satisfied INT under an active perturbation; INT violated with SPV F or G;
            changed MIRP export; not_constructible; native failure after and before the injection call;
            worker timeout; started_without_record; unstarted controller; a final ledger line cut short; an
            observed-inactive pair; SPV gate failure and unit failure; nonfinite and missing perturbed
            features; a nonfinite spread value; a vector hash mismatch; changed loaded-input evidence; an
            altered plan record; E0b ledger and gate hash refusals; a frozen coverage violation); the
            dispatch-test record parser on six record layouts.
  all       (ENV_TOOLS): common, spv (as an ENV_PYR child process), launcher, analysis.
Public output that the harness and the SPV controller must write under results/revision_2026_12/ is
moved to the private scratch folder and removed from the repository.

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e5.py --group all --roots <REVPRIV/roots.json>
        --scratch <private folder>
"""
import argparse
from contextlib import contextmanager
import copy
import csv
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e5_common as common  # noqa: E402
import run_e5  # noqa: E402

ROOT = common.ROOT
RESULTS = ROOT/'results'/'revision_2026_12'
GROUPS = ('common', 'spv', 'launcher', 'analysis')
OBSERVED_FIELDS = ('frame_sha256', 'image_sha256', 'affine_sha256', 'selected_roi_sha256', 'shape', 'selected_voxels',
                   'source_dtype')
ADAPTER_ONLY = ('checkpoint', 'observed', 'changed_declared_setting_keys', 'missing_declared_setting_keys',
                'declared_bounding_box', 'observed_bounding_box', 'bounding_box_status')


def check(condition, message):
    if not condition:
        raise SystemExit(f'SELFTEST FAILED: {message}')
    print(f'ok  {message}', flush=True)


def run(command, cwd=None, timeout=7200):
    process = subprocess.run(command, cwd=cwd, env=run_e5.child_environment(), capture_output=True, text=True,
                             encoding='utf-8', timeout=timeout)
    if process.returncode not in (0, 2):
        print(process.stdout[-4000:], process.stderr[-4000:], sep='\n', flush=True)
    return process


@contextmanager
def public_folder(name):
    """A temporary public folder under results/revision_2026_12/, removed again afterwards."""
    created = not RESULTS.exists()
    folder = RESULTS/f'_selftest_e5_{os.getpid()}_{name}'
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if created and RESULTS.exists() and not any(RESULTS.iterdir()):
            RESULTS.rmdir()


def tree_text(folder):
    return ''.join(path.read_text(encoding='utf-8', errors='replace') for path in Path(folder).rglob('*')
                   if path.is_file())


def listing(*folders):
    return sorted(str(path) for folder in folders if Path(folder).exists() for path in Path(folder).rglob('*'))


def no_cache_in_repository():
    """No __pycache__ in the repository and no public folder of this process left behind (folders of other
    self-test processes running at the same time are listed, not counted)."""
    caches = [path for path in ROOT.rglob('__pycache__') if '.git' not in path.parts]
    leftovers = list(RESULTS.glob(f'_selftest_e5_{os.getpid()}_*')) if RESULTS.exists() else []
    others = sorted(path.name for path in RESULTS.glob('_selftest_e5_*')) if RESULTS.exists() else []
    if others:
        print(f'note: self-test folders of other processes present: {others}', flush=True)
    check(not caches and not leftovers, f'repository clean: no __pycache__ ({len(caches)}) and no self-test output '
                                        f'of this process left under results/revision_2026_12 ({len(leftovers)})')


# ---------------------------------------------------------------- synthetic inputs (ENV_PYR or ENV_MIRP_B)

def make_inputs(folder):
    """Synthetic image files, private manifest, plan with the six frozen workflows and freeze."""
    import numpy as np
    import revision_harness as harness
    sitk = harness.sitk
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    entries, manifest = [], {}

    def add(name, collection, modality, rank, image, mask):
        paths = {'image': folder/f'{name}_image.nii.gz', 'mask': folder/f'{name}_mask.nii.gz'}
        sitk.WriteImage(image, str(paths['image']))
        sitk.WriteImage(mask, str(paths['mask']))
        entries.append({'id': name, 'kind': 'image', 'modality': modality, 'collection': collection,
                        'selection_rank': rank, 'image_sha256': harness.digest(paths['image']),
                        'mask_sha256': harness.digest(paths['mask'])})
        manifest[name] = {key: str(value) for key, value in paths.items()}

    def axis_aligned(values, roi, spacing):
        image, label = sitk.GetImageFromArray(values.astype(np.float32)), sitk.GetImageFromArray(roi.astype(np.uint8))
        for item in (image, label):
            item.SetSpacing(spacing)
            item.SetOrigin((-20., 15., -7.5))
        return image, label

    image, mask = harness.pair_synthetic(4101)
    add('synth_heart_a', 'synthetic_heart', 'mr', 1, sitk.Cast(image, sitk.sitkFloat32), mask)
    rng = np.random.default_rng(7)
    z, y, x = np.indices((26, 28, 30), dtype=float)
    roi = ((x-14.3)/8.5)**2+((y-13.1)/7.2)**2+((z-12.4)/6.1)**2 < 1
    values = 200+30*np.sin(x/4)+20*np.cos(y/5)+10*z/26+rng.normal(0, 4, roi.shape)
    add('synth_heart_b', 'synthetic_heart', 'mr', 2, *axis_aligned(values, roi, (1., 1., 1.)))
    z, y, x = np.indices((14, 44, 46), dtype=float)
    roi = ((x*0.72-16.5)/9.)**2+((y*0.72-15.8)/8.)**2+((z*2.4-16.)/7.)**2 < 1
    values = np.round(-750+520*roi+40*np.sin(x/5)+25*np.cos(y/7)+rng.normal(0, 12, roi.shape))
    add('synth_lung_a', 'synthetic_lung', 'ct', 1, *axis_aligned(values, roi, (0.72, 0.72, 2.4)))
    image, mask = harness.pair_synthetic(4202)
    integral = sitk.GetImageFromArray(np.round(sitk.GetArrayFromImage(image)*4.).astype(np.float32))
    integral.CopyInformation(image)
    add('synth_lung_b', 'synthetic_lung', 'ct', 2, integral, mask)
    manifest_path = folder/'manifest.json'
    manifest_path.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    frozen_plan = json.loads((ROOT/run_e5.FROZEN['coverage_plan']).read_text(encoding='utf-8'))
    frozen_freeze = json.loads((ROOT/run_e5.FROZEN['coverage_freeze']).read_text(encoding='utf-8'))
    plan = {'schema_version': harness.SCHEMA, 'mode': 'coverage', 'repeats': 1, 'warmup_pairs_per_worker': 0,
            'native_threads': 1, 'timeout_seconds_per_pair': 300, 'inputs': entries,
            'workflows': frozen_plan['workflows']}
    plan_path, freeze_path = folder/'plan.json', folder/'freeze.json'
    plan_path.write_text(json.dumps(plan, indent=2)+'\n', encoding='utf-8')
    harness.create_freeze(plan_path, frozen_freeze['environments'], freeze_path, private_inputs=manifest_path)
    return {'plan': str(plan_path), 'freeze': str(freeze_path), 'manifest': str(manifest_path), 'folder': str(folder)}


def small_plan(info, folder, inputs):
    """A plan and freeze over a subset of the synthetic inputs (ENV_PYR)."""
    import revision_harness as harness
    plan = json.loads(Path(info['plan']).read_text(encoding='utf-8'))
    plan['inputs'] = [item for item in plan['inputs'] if item['id'] in inputs]
    frozen_freeze = json.loads((ROOT/run_e5.FROZEN['coverage_freeze']).read_text(encoding='utf-8'))
    plan_path, freeze_path = Path(folder)/'small_plan.json', Path(folder)/'small_freeze.json'
    plan_path.write_text(json.dumps(plan, indent=2)+'\n', encoding='utf-8')
    harness.create_freeze(plan_path, frozen_freeze['environments'], freeze_path, private_inputs=Path(info['manifest']))
    return plan_path, freeze_path


# ---------------------------------------------------------------- common

def group_common(scratch, state, roots):
    plan = json.loads((ROOT/run_e5.FROZEN['coverage_plan']).read_text(encoding='utf-8'))
    for engine in common.ENGINES:
        frozen = json.loads((ROOT/run_e5.FROZEN[f'planned_slots_{engine}']).read_text(encoding='utf-8'))
        check(common.planned_slots(plan, engine) == frozen,
              f'{engine}: the slot list of e5_common equals the frozen planned_slots.json ({len(frozen)} slots)')
    twin = run_e5.protocol_twin()
    derived, written = common.next_rank_partners(plan), common.appendix_b3_partners(twin, plan)
    check(derived == written and set(derived) == {item['id'] for item in plan['inputs']},
          'P5 partners: next frozen rank within the collection, cyclically, equals Appendix B.3 for all 24 inputs')
    inputs = {item['id']: item for item in plan['inputs']}
    check(all(derived[key] != key and inputs[derived[key]]['collection'] == inputs[key]['collection']
              for key in derived), 'P5 partners: another source of the same collection for every input')
    for start in ('Task02_Heart_la_014', 'Task06_Lung_lung_037'):
        seen, current = [], start
        while current not in seen:
            seen.append(current)
            current = derived[current]
        check(len(seen) == 12 and current == start, f'P5 partners: one cycle of 12 sources from {start}')
    slots = {engine: common.planned_slots(plan, engine) for engine in common.ENGINES}
    record = run_e5.plan_record({}, plan, {'plan_sha256': 'not computed', 'freeze_sha256': 'not computed',
                                           'private_manifest_sha256': 'not computed', 'checks': {}},
                                slots, derived, {'rule': 'test'}, 'not computed')
    counts = record['counts']
    check(counts['pairs'] == 1224 and counts['pairs_P0_to_P6'] == 1152 and counts['pairs_P7'] == 72
          and counts['pairs_per_engine'] == {'pyradiomics': 648, 'mirp': 576} and counts['spv_units'] == 72
          and counts['harness_controllers'] == 17,
          f'planned E5 units from the frozen plan: {counts}')
    routes = [unit['route'] for unit in record['spv_units']]
    check(routes.count('identity_input_files') == 24 and routes.count('externalised_resampling') == 48,
          'SPV units: 24 identity (input files) and 48 resampled (externalised resampling)')
    check([entry['job'] for entry in record['controllers']][:9] ==
          ['mirp_P0', 'mirp_P1a', 'mirp_P1b', 'mirp_P2', 'mirp_P3', 'mirp_P4', 'mirp_P5', 'mirp_P6', 'pyradiomics_spv']
          and all(pair['partner_input_id'] == derived[pair['input_id']] for pair in record['pairs']
                  if pair['perturbation'] == 'P5')
          and all('partner_input_id' not in pair for pair in record['pairs'] if pair['perturbation'] != 'P5'),
          'plan record: job order (MIRP first, then SPV, then PyRadiomics) and partners on the P5 pairs only')
    check(len({(pair['engine'], pair['perturbation'], pair['slot']) for pair in record['pairs']}) == 1224,
          'plan record: every pair is listed once')
    check(common.aggregate_status([]) == 'unavailable' and common.aggregate_status(['satisfied']) == 'satisfied'
          and common.aggregate_status(['satisfied', 'indeterminate']) == 'indeterminate'
          and common.aggregate_status(['indeterminate', 'unavailable']) == 'unavailable'
          and common.aggregate_status(['unavailable', 'violated']) == 'violated',
          'checkpoint aggregation follows radaccord.evidence.overall_status')
    check(common.final_state(None, False) == ('unstarted', None)
          and common.final_state(None, True) == ('started_without_record', None)
          and common.final_state({'completed': True}, True) == ('completed', None)
          and common.final_state({'completed': False, 'reason_code': 'not_constructible'}, True)[0] == 'not_constructible'
          and common.final_state({'completed': False, 'reason_code': 'worker_timeout'}, True)[0] == 'timeout'
          and common.final_state({'completed': False, 'reason_code': 'coverage_pair_incomplete'}, True)
          == ('failed', 'coverage_pair_incomplete'), 'final states of Section 1.5 item 1')
    configs = {workflow['id']: workflow['configs']['pyradiomics'] for workflow in plan['workflows']}
    check([common.is_resampled(configs[name]) for name in sorted(configs)] ==
          [True, True, False, False, True, True]
          and common.is_resampled({'setting': {'resampledPixelSpacing': [2, 2, 2]}})
          and not common.is_resampled({'setting': {'resampledPixelSpacing': [2, 2, 2], 'interpolator': None}})
          and [common.workflow_family(name) for name in ('identity_ct', 'linear_1p5_mr', 'cubic_2_ct')]
          == ['identity', 'linear_1p5', 'cubic_2'], 'route and workflow-family helpers')
    definitions = common.harness_constants({'PERTURBATION_DEFINITIONS'})['PERTURBATION_DEFINITIONS']
    check(set(definitions) >= set(common.PERTURBATIONS['pyradiomics']), 'every E5 perturbation is defined in the harness')
    check(record['interpretations_sha256'] == run_e5.interpretations_sha256()
          and [entry['id'] for entry in record['interpretations']] == [f'E5-I{n:02d}' for n in range(1, 11)]
          and {'denominator', 'p0_gate', 'feature_impact', 'expected_structure', 'attempts'} <= set(
              record['analysis_rules']), 'plan record binds the analysis rules and the E5 interpretations (SHA-256)')
    pure_helpers(scratch)


def pure_helpers(scratch):
    """Launcher and ledger helpers without any process or image (standard library only)."""
    text = run_e5.deviations_text()
    entry = run_e5.amendment_entry(text, utc='2026-12-03T00:00:00Z')
    check(common.path_free(entry) and run_e5.interpretations_sha256() in entry
          and entry.startswith(f'### D{run_e5.next_entry_number(text)}: E5 pre-execution amendment')
          and all(item['id'] in entry for item in run_e5.E5_INTERPRETATIONS),
          'amendment entry: path-free, next entry number, every interpretation and its SHA-256')
    check(run_e5.amendment_refusal(text+'\n'+entry) is None and run_e5.amendment_refusal('### D1: other\n') is not None
          and (run_e5.amendment_recorded(text) == (run_e5.amendment_refusal(text) is None)),
          'the launch refuses unless DEVIATIONS.md records the interpretations SHA-256 '
          f'(recorded now: {run_e5.amendment_recorded(text)})')
    folder = Path(tempfile.mkdtemp(prefix='helpers_', dir=scratch))
    ledger = folder/'cases.jsonl'
    ledger.write_text('{"slot": 0}\n{"slot": 1}\n{"slot": 2, "comp', encoding='utf-8')
    rows, info = common.read_ledger(ledger)
    check([row['slot'] for row in rows] == [0, 1] and info == {'records': 2, 'truncated_final_line': True},
          'ledger reader: a final line cut short is reported and is not a record')
    ledger.write_text('{"slot": 0}\n{"slot": 1, "comp\n{"slot": 2}\n', encoding='utf-8')
    try:
        common.read_ledger(ledger)
        damaged = False
    except ValueError:
        damaged = True
    rows, info = common.ledger_or_empty(folder/'absent.jsonl')
    check(damaged and rows == [] and info['present'] is False,
          'ledger reader: a damaged line before the last refuses; a missing ledger is empty and marked absent')
    public, private = folder/'public_E5', folder/'REVPRIV_E5'
    (private/'refused_starts'/'20261203T000000000000Z').mkdir(parents=True)
    (private/'attempt.lock').write_bytes(b'')
    check(run_e5.attempt_evidence(public, private) == [], 'attempt evidence: the lock and refused-start records are none')
    (private/'logs_private').mkdir()
    check(run_e5.attempt_evidence(public, private) == ['logs_private'], 'attempt evidence: any other private entry is')
    public.mkdir()
    (public/'technical_retry_1').mkdir()
    check([label for _, label, _, _ in common.existing_attempts(public, private)] == ['first', 'technical_retry_1']
          and common.attempt_folders(public, private, 2) == (public/'technical_retry_2', private/'technical_retry_2'),
          'attempts: the first attempt and technical_retry_<n> inside both E5 folders')
    plan_value = {'controllers': [{'job': 'mirp_P0', 'kind': 'harness', 'engine': 'mirp', 'perturbation': 'P0'}],
                  'pairs': [{'engine': 'mirp', 'perturbation': 'P0', 'slot': slot} for slot in range(3)], 'spv_units': []}
    output = public/'mirp'/'P0'
    output.mkdir(parents=True)
    (output/'attempt_starts.jsonl').write_text('{"slot": 0}\n{"slot": 1}\n{"slot": 2}\n', encoding='utf-8')
    (output/'cases.jsonl').write_text('{"slot": 0}\n{"slot": 1, "comp', encoding='utf-8')
    attempts = common.existing_attempts(public, private)[:1]
    missing = run_e5.attempt_jobs_missing(public, plan_value, attempts)
    (output/'cases.jsonl').write_text('{"slot": 0}\n{"slot": 1, "comp\n{"slot": 2}\n', encoding='utf-8')
    try:
        run_e5.attempt_jobs_missing(public, plan_value, attempts)
        refused = False
    except SystemExit:
        refused = True
    check(missing == {'mirp_P0': {1: 'started_without_record', 2: 'started_without_record'}} and refused,
          'retry planning: a final line cut short leaves its pair without a record; a damaged ledger refuses')
    me, parent, child, grandchild, other, unreadable, unrelated = 100, 99, 101, 102, 200, 300, 400
    listing = [{'pid': parent, 'parent': 1, 'command': 'python.exe -I scripts/revision_2026_12/run_e5.py --roots r'},
               {'pid': me, 'parent': parent, 'command': 'python.exe -I scripts/revision_2026_12/run_e5.py --roots r'},
               {'pid': child, 'parent': me, 'command': r'python.exe C:\x\scripts\revision_2026_12\revision_harness.py'},
               {'pid': grandchild, 'parent': child, 'command': r'python.exe C:\x\scripts\revision_2026_12\e5_spv.py'},
               {'pid': other, 'parent': 1, 'command': r'"C:\venv\python.exe" -I C:\x\scripts\revision_2026_12\run_e1.py'},
               {'pid': unreadable, 'parent': 1, 'command': None},
               {'pid': unrelated, 'parent': 1, 'command': 'python.exe -m http.server'}]
    others = run_e5.other_revision_processes(listing=listing, own_pid=me)
    check(others == [{'pid': other, 'script': 'run_e1.py'}, {'pid': unreadable, 'script': 'command line not readable'}]
          and all(common.path_free(json.dumps(item)) for item in others),
          'host check: the launcher, its descendants and its redirector are excluded; another revision launcher and an '
          'unreadable command line count; an unrelated Python process does not')
    check(run_e5.other_revision_processes(listing=[], own_pid=me) == [] and run_e5.processes_naming(
        [r'C:\x\results\revision_2026_12\E5'], listing=[{'pid': 7, 'parent': 1, 'command':
                                                         r'python.exe h.py --output C:\X\results\revision_2026_12\E5\mirp\P1a'}],
        own_pid=me) == [{'pid': 7, 'script': 'h.py'}],
          'host check: an empty host passes; close-out sees a process that names the attempt folder (case-insensitive)')
    if sys.platform == 'win32':
        live = run_e5.python_processes()
        own = [item for item in live or [] if item['pid'] == os.getpid()]
        check(live is not None and len(own) == 1 and 'selftest_e5.py' in (own[0]['command'] or '')
              and all(item['pid'] != os.getpid() for item in run_e5.other_revision_processes()),
              f'host listing: {len(live or [])} Python processes read with command lines; this process is excluded')


# ---------------------------------------------------------------- spv (ENV_PYR)

def strip_adapter(item):
    return {key: value for key, value in item.items() if key not in ADAPTER_ONLY}


def distinct_grids(work, plan, manifest, e5_spv, harness, audit_pyradiomics):
    """A source whose mask origin differs from the image origin by 1e-9 mm (inside the native geometry tolerance, so
    PyRadiomics extracts): audit_pyradiomics declares nothing, and the standalone check abstains with the same reason
    (the SPV source boundary mirrors the adapter's)."""
    import numpy as np
    sitk = harness.sitk
    folder = Path(work)/'distinct_grids'
    folder.mkdir()
    image, mask = harness.pair_synthetic(4303)
    shifted = sitk.Image(mask)
    shifted.SetOrigin(tuple(np.asarray(mask.GetOrigin())+np.asarray([1e-9, 0., 0.])))
    # MetaImage keeps the double-precision origin (NIfTI would round the 1e-9 mm difference away).
    paths = {'image': folder/'image.mha', 'mask': folder/'mask.mha'}
    sitk.WriteImage(image, str(paths['image']))
    sitk.WriteImage(shifted, str(paths['mask']))
    check(sitk.ReadImage(str(paths['mask'])).GetOrigin() != sitk.ReadImage(str(paths['image'])).GetOrigin(),
          'distinct-grid input: the stored image and mask origins differ by 1e-9 mm')
    item = {'id': 'synth_distinct', 'kind': 'image', 'modality': 'mr', 'collection': 'synthetic_heart',
            'selection_rank': 9, 'image_sha256': harness.digest(paths['image']),
            'mask_sha256': harness.digest(paths['mask'])}
    entries = json.loads(Path(manifest).read_text(encoding='utf-8'))
    entries['synth_distinct'] = {key: str(value) for key, value in paths.items()}
    manifest_path = folder/'manifest.json'
    manifest_path.write_text(json.dumps(entries), encoding='utf-8')
    altered = copy.deepcopy(plan)
    altered['inputs'] = [item]
    for slot in harness.planned_slots(altered, 'pyradiomics'):
        config = next(value for value in altered['workflows'] if value['id'] == slot['workflow'])['configs']['pyradiomics']
        loaded_image, loaded_mask = harness.load_pair(item, manifest_path)
        audit = audit_pyradiomics(sitk.Image(loaded_image), sitk.Image(loaded_mask), config=copy.deepcopy(config), label=1)
        states = {entry['checkpoint']: entry for entry in audit['report']['checkpoints']}
        public, _ = e5_spv.spv_unit(altered, slot, manifest_path, folder/f"private_{slot['slot']}")
        check(states['loaded_input']['status'] == 'unavailable' and public['spv_status'] == 'unavailable'
              and public['standalone_check']['reason_code'] == states['loaded_input']['reason_code']
              == e5_spv.SOURCE_REASON and public['declaration'] is None and public['source'] is None
              and audit['report']['source'] is None and audit['report']['declarations'] == {}
              and public['spv_verdict'] in ('unavailable', 'gate_failed'),
              f"{slot['workflow']}: image and mask grids that differ by 1e-9 mm give no declaration, as in "
              f"audit_pyradiomics (SPV unavailable, verdict {public['spv_verdict']})")


def save_format_round_trip(work, harness, e5_spv, cases=60):
    """The saved externalised resampling must reproduce the in-memory output exactly. MetaImage keeps every stored
    value, the pixel type and double-precision origin, spacing and direction in SimpleITK 2.2.1 (NRRD, shown for
    comparison, rounds geometry)."""
    import math
    import numpy as np
    sitk = harness.sitk
    folder = Path(work)/'save_format'
    folder.mkdir()
    rng = np.random.default_rng(11)

    def rotation(a, b, c):
        rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
        rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
        return rz @ ry @ rx

    exact = {'mha': 0, 'nrrd': 0}
    total = 0
    for case in range(cases):
        for values in (rng.normal(0, 100, (6, 7, 8)).astype(np.float32), rng.integers(-1024, 3000, (6, 7, 8)).astype(
                np.int16), rng.integers(0, 2, (6, 7, 8)).astype(np.uint32), rng.normal(0, 1, (6, 7, 8))):
            image = sitk.GetImageFromArray(values)
            image.SetOrigin(tuple(float(value) for value in rng.normal(0, 200, 3)/3.))
            image.SetSpacing(tuple(float(value) for value in rng.uniform(0.3, 3., 3)/7.))
            image.SetDirection(tuple(float(value) for value in rotation(*rng.uniform(-0.3, 0.3, 3)).ravel()))
            total += 1
            for suffix in exact:
                path = folder/f'case.{suffix}'
                sitk.WriteImage(image, str(path), True)
                exact[suffix] += e5_spv.same_image(image, sitk.ReadImage(str(path)))
    check(exact['mha'] == total, f"MetaImage round trip exact for {exact['mha']}/{total} images with arbitrary "
                                 f"double-precision geometry (NRRD for comparison: {exact['nrrd']}/{total})")


def group_spv(scratch, state, roots):
    from copy import deepcopy
    import numpy as np
    import e5_spv
    import revision_harness as harness
    from radiomics.featureextractor import RadiomicsFeatureExtractor
    from radaccord.pyradiomics import audit_pyradiomics
    sitk = harness.sitk
    work = Path(tempfile.mkdtemp(prefix='spv_', dir=scratch))
    info = make_inputs(work/'inputs')
    plan = harness.validate_plan(json.loads(Path(info['plan']).read_text(encoding='utf-8')))
    manifest = Path(info['manifest'])
    units = harness.planned_slots(plan, 'pyradiomics')
    states = {'identity_input_files': set(), 'externalised_resampling': set()}
    private = work/'unit_private'
    for slot in units:
        item = next(value for value in plan['inputs'] if value['id'] == slot['input_id'])
        config = next(value for value in plan['workflows'] if value['id'] == slot['workflow'])['configs']['pyradiomics']
        public, private_record = e5_spv.spv_unit(plan, slot, manifest, private)
        image, mask = harness.load_pair(item, manifest)
        audit = audit_pyradiomics(sitk.Image(image), sitk.Image(mask), config=deepcopy(config), label=1)
        loaded = {entry['checkpoint']: entry for entry in audit['report']['checkpoints']}['loaded_input']
        cell = f"{slot['input_id']} {slot['workflow']}"
        states[public['route']].add(public['spv_status'])
        if public['roi_label'] != 1 or 'label' in public:
            check(False, f'{cell}: the ROI label value is recorded as roi_label (label is reserved for the Section 0.2 text)')
        check(public['spv_status'] == loaded['status'] and public['declaration'] == audit['report']['declarations']
              ['loaded_input'], f"{cell}: SPV state {public['spv_status']} and declaration equal the loaded-input "
                                f"checkpoint of an independent audit_pyradiomics run")
        check(all(public['candidate'][key] == loaded['observed'][key] for key in OBSERVED_FIELDS)
              and strip_adapter(public['standalone_check']) == strip_adapter(loaded),
              f'{cell}: the standalone candidate and the whole check equal the loaded-input observation')
        check(public['source'] == audit['report']['source'], f'{cell}: retained source equals the adapter source')
        if public['route'] == 'identity_input_files':
            check(not common.is_resampled(config) and public['candidate'] == public['source']
                  and public['spv_verdict'] == public['spv_status'] == 'satisfied'
                  and 'externalised_route_gate' not in public,
                  f'{cell}: identity route checks the input files themselves (satisfied)')
            continue
        gate = public['externalised_route_gate']
        direct = RadiomicsFeatureExtractor(deepcopy(config)).execute(sitk.Image(image), sitk.Image(mask), label=1)
        digest = harness.feature_digest({key: value for key, value in direct.items() if not key.startswith('diagnostics_')})
        files = public['externalisation']['files']
        check(all(public['externalisation']['round_trip_exact'].values()) and gate['passed'] and gate['route_valid']
              and gate['differing_values'] == 0 and gate['features_internal'] == 107
              and gate['internal_route_digest'] == digest and public['spv_verdict'] == public['spv_status']
              and files['mask']['pixel_type'] == '32-bit unsigned integer'
              and all(Path(path).suffix == '.mha' for path in private_record['saved_files'].values()),
              f"{cell}: externalised resampling saved as .mha with an exact round trip; gate passed "
              f"({gate['features_internal']} features equal the internal route, which equals a direct extraction)")
        stored = json.loads((private/'vectors'/public['vectors']['file']).read_text(encoding='utf-8'))
        check(harness.payload_digest(stored['routes']['internal']) == gate['internal_route_digest']
              and harness.payload_digest(stored['routes']['externalised']) == gate['externalised_route_digest'],
              f'{cell}: stored route vectors reproduce both digests')
    check(states['identity_input_files'] == {'satisfied'} and 'indeterminate' in states['externalised_resampling']
          and 'satisfied' in states['externalised_resampling'],
          f"SPV states seen: identity {sorted(states['identity_input_files'])}, resampled "
          f"{sorted(states['externalised_resampling'])} (the 1-mm source samples 2-mm ties)")

    resampled = next(slot for slot in units if slot['workflow'] == 'linear_1p5_mr' and slot['input_id'] == 'synth_heart_a')
    original = sitk.WriteImage

    def lossy(image, path, *args):
        changed = sitk.Image(image)
        changed.SetOrigin(tuple(np.asarray(image.GetOrigin())+1e-7))
        return original(changed, path, *args)

    sitk.WriteImage = lossy
    try:
        public, _ = e5_spv.spv_unit(plan, resampled, manifest, work/'lossy_private')
    finally:
        sitk.WriteImage = original
    check(public['externalisation']['round_trip_exact'] == {'image': False, 'mask': False}
          and public['externalised_route_gate']['round_trip_exact'] is False
          and public['externalised_route_gate']['route_valid'] is False and public['spv_verdict'] == 'gate_failed',
          f"a lossy writer breaks the save round trip: verdict gate_failed (standalone status {public['spv_status']} "
          f"kept for the record)")
    reduce = e5_spv.externalised_configuration

    def altered(config):
        value = reduce(config)
        value['setting'] = {**value['setting'], 'binCount': 16}
        return value

    e5_spv.externalised_configuration = altered
    try:
        public, _ = e5_spv.spv_unit(plan, resampled, manifest, work/'altered_private')
    finally:
        e5_spv.externalised_configuration = reduce
    gate = public['externalised_route_gate']
    check(gate['passed'] is False and gate['differing_values'] > 0 and gate['round_trip_exact'] is True
          and public['spv_verdict'] == 'gate_failed',
          f"an externalised route that differs from the internal route fails the gate "
          f"({gate['differing_values']} differing features): verdict gate_failed")
    nan, zero = float('nan'), 0.0
    gate = e5_spv.route_gate({'a': 1.0, 'b': nan, 'c': np.asarray(2.0)}, {'a': 1.0, 'b': nan, 'c': np.asarray(2.0)})
    check(gate['passed'], 'gate: identical values pass, NaN equals NaN, 0-d arrays compared with their type')
    check(not e5_spv.route_gate({'a': -zero}, {'a': zero})['passed'], 'gate: -0.0 and 0.0 differ (bitwise equality)')
    check(not e5_spv.route_gate({'a': np.asarray(2.0)}, {'a': 2.0})['passed'], 'gate: a 0-d array and a float differ')
    missing = e5_spv.route_gate({'a': 1.0, 'b': 2.0}, {'a': 1.0})
    check(not missing['passed'] and not missing['names_identical'], 'gate: a missing feature fails the gate')
    order = e5_spv.route_gate({'a': 1.0, 'b': 2.0}, {'b': 2.0, 'a': 1.0})
    check(order['passed'] and not order['name_order_identical'], 'gate: equality is by name; the order is recorded')
    first = sitk.GetImageFromArray(np.arange(24, dtype=np.float32).reshape(2, 3, 4))
    check(e5_spv.same_image(first, sitk.Image(first)), 'same_image: a copy is identical')
    for change in ('origin', 'pixel', 'type'):
        second = sitk.Image(first)
        if change == 'origin':
            second.SetOrigin((0., 0., 1e-12))
        elif change == 'pixel':
            second.SetPixel(0, 0, 0, 5.)
        else:
            second = sitk.Cast(first, sitk.sitkFloat64)
        check(not e5_spv.same_image(first, second), f'same_image: a change of {change} is detected')
    tampered = json.loads(manifest.read_text(encoding='utf-8'))
    copy_path = work/'inputs'/'synth_heart_a_mask_altered.nii.gz'
    altered_mask = sitk.ReadImage(tampered['synth_heart_a']['mask'])
    altered_mask.SetPixel(0, 0, 0, 1)
    sitk.WriteImage(altered_mask, str(copy_path))
    tampered['synth_heart_a']['mask'] = str(copy_path)
    tampered_path = work/'manifest_altered.json'
    tampered_path.write_text(json.dumps(tampered), encoding='utf-8')
    try:
        e5_spv.spv_unit(plan, units[0], tampered_path, work/'tampered_private')
        reason = None
    except e5_spv.UnitFailure as failure:
        reason = failure.reason_code
    check(reason == 'input_hash_mismatch', 'an input file that fails its hash check stops the unit before any check')
    unsupported = copy.deepcopy(plan)
    workflow = next(value for value in unsupported['workflows'] if value['id'] == 'identity_mr')
    workflow['configs']['pyradiomics']['setting']['normalize'] = True
    public, _ = e5_spv.spv_unit(unsupported, units[0], manifest, work/'unsupported_private')
    check(public['spv_status'] == 'unavailable' and public['declaration'] is None
          and public['standalone_check']['reason_code'] == 'source_or_configuration_outside_native_profile',
          'a configuration outside the native profile gives an unavailable standalone check')
    distinct_grids(work, plan, manifest, e5_spv, harness, audit_pyradiomics)
    save_format_round_trip(work, harness, e5_spv)

    script = str(HERE/'e5_spv.py')
    base = [sys.executable, '-I', '-B', '-X', 'utf8', script, '--plan', info['plan'], '--freeze', info['freeze'],
            '--private-inputs', info['manifest']]
    with public_folder('spv') as public:
        target = public/'spv'
        command = base+['--output', str(target), '--private-dir', str(work/'controller_private')]
        process = run(command)
        check(process.returncode == 0, f'SPV controller finished with exit code 0 (got {process.returncode})')
        shutil.copytree(target, work/'controller_public')
        before = listing(target, work/'controller_private')
        again = run(command)
        check(again.returncode == 2 and listing(target, work/'controller_private') == before,
              'SPV controller refuses existing output folders before writing anything')
        # A private folder inside the repository, under the public scratch folder that public_folder() removes.
        inside_private = public/'private_inside'
        inside = run(base+['--output', str(public/'spv_2'), '--private-dir', str(inside_private)])
        check(inside.returncode == 2 and not inside_private.exists() and not (public/'spv_2').exists(),
              'SPV controller refuses private records inside the repository')
    outside = run(base+['--output', str(work/'outside'), '--private-dir', str(work/'private_3')])
    check(outside.returncode == 2 and not (work/'outside').exists(),
          'SPV controller refuses public output outside results/revision_2026_12/')
    rows = common.read_lines(work/'controller_public'/'cases.jsonl')
    summary = json.loads((work/'controller_public'/'summary.json').read_text(encoding='utf-8'))
    check(len(rows) == len(units) and all(row['completed'] for row in rows)
          and summary['externalised_route_gate_passed'] == summary['externalised_route_units'] == 8
          and summary['routes'] == {'identity_input_files': 4, 'externalised_resampling': 8},
          f"SPV controller: {len(rows)} units completed, verdicts {summary['spv_verdicts']}, gate passed in 8/8")
    check(common.path_free(tree_text(work/'controller_public')), 'SPV controller: public output contains no absolute path')
    check(all(row['revision_worker_window']['power_before'].get('available') for row in rows)
          and all(row['revision_environment']['environment'] == 'ENV_PYR' for row in rows),
          'SPV controller: power state and environment gate recorded per unit')
    planned_units = json.loads((work/'controller_public'/'planned_units.json').read_text(encoding='utf-8'))
    starts = common.read_lines(work/'controller_public'/'attempt_starts.jsonl')
    metadata = json.loads((work/'controller_public'/'run_metadata.json').read_text(encoding='utf-8'))
    check(planned_units['label'] == common.LABEL and planned_units['units'] == units
          and all(row['label'] == common.LABEL and row['roi_label'] == 1 for row in rows)
          and all(row['label'] == common.LABEL for row in starts) and metadata['label'] == common.LABEL
          and summary['label'] == common.LABEL,
          'SPV controller: planned units, ledger rows, attempt starts, metadata and summary carry the Section 0.2 label')
    files, digest = e5_spv.code_record()
    check(metadata['worker_code_sha256'] == digest and metadata['worker_code_files_sha256'] == files,
          'SPV controller: the worker code SHA-256 values are recorded in the run metadata')
    result_path = work/'worker_code_check.json'
    e5_spv.main(['--plan', info['plan'], '--freeze', info['freeze'], '--private-inputs', info['manifest'],
                 '--private-dir', str(work/'worker_code_private'), '--worker-slot', '0', '--worker-result',
                 str(result_path), '--expected-code-sha256', '0'*64])
    changed = json.loads(result_path.read_text(encoding='utf-8'))['public']
    e5_spv.main(['--plan', info['plan'], '--freeze', info['freeze'], '--private-inputs', info['manifest'],
                 '--private-dir', str(work/'worker_code_private_2'), '--worker-slot', '0', '--worker-result',
                 str(work/'worker_code_check_2.json'), '--expected-code-sha256', digest])
    same = json.loads((work/'worker_code_check_2.json').read_text(encoding='utf-8'))['public']
    check(changed['completed'] is False and changed['reason_code'] == 'worker_code_changed'
          and 'standalone_check' not in changed and changed['worker_code_sha256'] == files
          and same['completed'] is True and same['spv_status'] == 'satisfied',
          'SPV worker: code on disk that differs from the controller\'s digest computes nothing (worker_code_changed); '
          'the matching digest computes the unit')
    synthetic = copy.deepcopy(json.loads(Path(info['plan']).read_text(encoding='utf-8')))
    synthetic['inputs'] = [{'id': 'synthetic_x', 'kind': 'synthetic', 'seed': 5, 'modality': 'mr'}]
    plan_path, freeze_path = work/'synthetic_plan.json', work/'synthetic_freeze.json'
    plan_path.write_text(json.dumps(synthetic), encoding='utf-8')
    harness.create_freeze(plan_path, json.loads((ROOT/run_e5.FROZEN['coverage_freeze']).read_text(
        encoding='utf-8'))['environments'], freeze_path, private_inputs=manifest)
    with public_folder('spv_synthetic') as public:
        refused = run([sys.executable, '-I', '-B', '-X', 'utf8', script, '--plan', str(plan_path), '--freeze',
                       str(freeze_path), '--private-inputs', info['manifest'], '--output', str(public/'spv'),
                       '--private-dir', str(work/'private_4')])
        check(refused.returncode == 2 and not (public/'spv').exists(),
              'SPV controller refuses plan inputs without files')
    plan_path, freeze_path = small_plan(info, work, {'synth_heart_a'})
    with public_folder('spv_timeout') as public:
        process = run([sys.executable, '-I', '-B', '-X', 'utf8', script, '--plan', str(plan_path), '--freeze',
                       str(freeze_path), '--private-inputs', info['manifest'], '--output', str(public/'spv'),
                       '--private-dir', str(work/'private_5'), '--timeout-seconds', '0.3'])
        rows = common.read_lines(public/'spv'/'cases.jsonl') if (public/'spv'/'cases.jsonl').is_file() else []
    check(process.returncode == 0 and len(rows) == 3 and all(row.get('reason_code') == 'worker_timeout' for row in rows),
          'SPV controller: a unit that exceeds its timeout is recorded as worker_timeout and kept in the ledger')


# ---------------------------------------------------------------- launcher (ENV_TOOLS)

def interpreters(roots):
    return {engine: roots['environments'][name] for engine, name in common.ENGINES.items()}


def group_launcher(scratch, state, roots):
    environments = interpreters(roots)
    work = Path(tempfile.mkdtemp(prefix='launcher_', dir=scratch))
    process = run([environments['pyradiomics'], '-I', '-B', '-X', 'utf8', str(HERE/'selftest_e5.py'),
                   '--make-inputs', str(work/'inputs')])
    check(process.returncode == 0, 'synthetic inputs written in ENV_PYR')
    info = json.loads(process.stdout.strip().splitlines()[-1])
    private_base = work/'REVPRIV_E5'
    settings = {'plan': Path(info['plan']), 'freeze': Path(info['freeze']), 'manifest': Path(info['manifest']),
                'private_base': private_base, 'environments': environments, 'plan_label': 'synthetic coverage plan',
                'freeze_label': 'synthetic coverage freeze', 'manifest_label': 'synthetic private manifest',
                'max_jobs': common.MAX_CONCURRENT_JOBS, 'poll_seconds': 0.5,
                # Other self-tests may run on this host; the host-wide check is tested on fabricated listings.
                'host_processes': lambda: []}
    started = time.perf_counter()
    with public_folder('launcher') as folder:
        settings['public_base'] = folder/'E5'
        refused_checks(settings, folder/'E5', private_base)
        record = run_e5.execute(settings)
        shutil.copytree(folder/'E5', work/'public_E5')
        before = listing(folder/'E5', private_base)
        try:
            run_e5.execute(settings)
            refused = False
        except SystemExit:
            refused = True
        check(refused and listing(folder/'E5', private_base) == before,
              'launcher refuses to run over existing E5 output before writing anything')
    seconds = time.perf_counter()-started
    public = work/'public_E5'
    jobs = record['jobs']
    check(len(jobs) == 18 and all(job['exit_code'] == 0 and job['ledger_records'] == 12 and job['summary_written']
                                  and job['controller_started'] and not job['startup_failed']
                                  and job['attempt_starts'] == 12 and job['job_object_assigned'] for job in jobs)
          and record['controller_startup_failures'] == [] and record['ledgers_with_truncated_final_line'] == []
          and record['ledgers_damaged'] == [],
          f'18 jobs (17 harness controllers and the SPV controller) started, finished with exit code 0, 12 attempt '
          f'starts, 12 records and a summary each in {seconds:.0f} s; no start-up failure')
    plan = json.loads((public/'plan.json').read_text(encoding='utf-8'))
    metadata = json.loads((public/'run_metadata.json').read_text(encoding='utf-8'))
    check(plan['counts']['pairs'] == 204 and plan['counts']['spv_units'] == 12
          and plan['counts']['pairs_per_engine'] == {'pyradiomics': 108, 'mirp': 96},
          f"plan record: {plan['counts']['pairs']} pairs (12 slots x 17 controllers) and 12 SPV units")
    check(common.sha256_file(public/'plan.json') == metadata['plan_sha256']
          and common.sha256_file(public/'partner_map.json') == metadata['partner_map_sha256']
          == plan['inputs']['partner_map']['sha256'] and metadata['interpretations_sha256']
          == plan['interpretations_sha256'] == run_e5.interpretations_sha256(),
          'plan record, partner map and interpretations SHA-256 in the run metadata')
    check(json.loads((public/'partner_map.json').read_text(encoding='utf-8')) ==
          {'synth_heart_a': 'synth_heart_b', 'synth_heart_b': 'synth_heart_a', 'synth_lung_a': 'synth_lung_b',
           'synth_lung_b': 'synth_lung_a'}, 'partner map: next rank within the collection, cyclically')
    written = datetime.fromisoformat(metadata['written_before_first_worker_utc'])
    starts = [datetime.fromisoformat(row['attempt_started_utc']) for path in public.rglob('attempt_starts.jsonl')
              for row in common.read_lines(path)]
    check(len(starts) == 216 and min(starts) > written,
          f'the plan record was written before the first of {len(starts)} workers started')
    check(2 <= record['max_concurrent_jobs_observed'] <= 6,
          f"at most 6 jobs, hence at most 6 workers, at a time ({record['max_concurrent_jobs_observed']} observed)")
    check(record['stray_files_in_working_directories'] == 0 and record['interrupted'] is False,
          'no stray file in any job working folder; not interrupted')
    watch = record['code_watch']
    check(record['code_unchanged_during_run'] is True and watch['checks'] >= 3 and watch['first_change'] is None
          and set(watch['watched_files']) == {run_e5.relative_name(path) for path in run_e5.E5_FILES}
          and metadata['code_watched_sha256'] == run_e5.code_hashes(run_e5.E5_FILES),
          f"E5 code re-hashed {watch['checks']} times during the run and at the end: unchanged")
    check(record['controller_job_object']['kill_on_launcher_exit'] is True
          and record['controller_job_object']['controllers_assigned'] == 18
          and record['host_check']['during_run']['samples'] >= 3,
          'controllers ran in a job object that ends them with the launcher; the host was sampled at every poll')
    repository = record['repository_at_end']
    check(repository['available'] is True and len(repository['head']) == 40 and 'head_equals_start' not in repository
          and all(common.path_free(line) for line in repository['tracked_changes']),
          f"repository recorded at the end of the attempt (HEAD and {len(repository['tracked_changes'])} tracked "
          'change(s) under the revision folders; no start commit without a preflight record)')
    check(common.path_free(tree_text(public)), 'public E5 output contains no absolute path')
    for engine, identifiers in common.PERTURBATIONS.items():
        for perturbation in identifiers:
            meta = json.loads((public/engine/perturbation/'run_metadata.json').read_text(encoding='utf-8'))
            options = meta['revision']['options']
            if options['perturbation'] != perturbation or (options['partner_map_sha256'] is not None) != (perturbation == 'P5'):
                check(False, f'{engine} {perturbation}: controller options {options}')
    check(True, 'every controller ran its own perturbation; only P5 received the partner map')
    state['launcher'] = {'work': str(work), 'public': str(public), 'private': str(private_base), 'info': info}
    (work/'state.json').write_text(json.dumps(state['launcher'], indent=1), encoding='utf-8')
    plan_value = json.loads(Path(info['plan']).read_text(encoding='utf-8'))
    refusals = []
    for name, change in (('timeout', lambda value: value.update(timeout_seconds_per_pair=600)),
                         ('synthetic_input', lambda value: value['inputs'].append(
                             {'id': 'synthetic_x', 'kind': 'synthetic', 'seed': 1, 'modality': 'mr'}))):
        altered = copy.deepcopy(plan_value)
        change(altered)
        try:
            run_e5.check_plan(altered)
            refusals.append(False)
        except SystemExit:
            refusals.append(True)
    check(all(refusals), 'launcher refuses a plan with another timeout or an input without files')
    settings_bad = {**settings, 'expected_hashes': {'plan': '0'*64}}
    try:
        run_e5.input_checks(settings_bad, plan_value)
        refused = False
    except SystemExit:
        refused = True
    check(refused, 'launcher refuses inputs whose SHA-256 differs from the frozen value')
    try:
        run_e5.partner_map({'twin': run_e5.protocol_twin()}, plan_value)
        refused = False
    except (SystemExit, ValueError):
        refused = True
    check(refused, 'launcher refuses partners that do not match Appendix B.3')
    reference = work/'wrong_planned_slots.json'
    reference.write_text('[]', encoding='utf-8')
    try:
        run_e5.slot_lists({'frozen_planned_slots': {'pyradiomics': (reference, common.sha256_file(reference))}},
                          plan_value)
        refused = False
    except SystemExit:
        refused = True
    check(refused, 'launcher refuses a slot list that differs from the frozen planned slots')
    code_change_stops_jobs(work)
    job_object_ends_jobs(work)
    close_out_checks(work, public, private_base)
    technical_retry_checks(work, settings, public, private_base, state)
    refused_start(work, roots)


def refused_checks(settings, public, private):
    """Launch checks run before anything is written: a refused check leaves no attempt evidence (at most the lock
    file), so the first attempt can still start."""
    for name, change in (('frozen plan hash', {'expected_hashes': {'plan': '0'*64}}),
                         ('other revision process', {'host_processes': lambda: [{'pid': 1, 'script': 'run_e1.py'}]}),
                         ('host listing unavailable', {'host_processes': lambda: None}),
                         ('code differs from the committed files', {'preflight': {'public': {'code_files_sha256': {}}}})):
        try:
            run_e5.execute({**settings, **change})
            refused = False
        except SystemExit:
            refused = True
        check(refused and not Path(public).exists() and run_e5.attempt_evidence(public, private) == [],
              f'launch refused ({name}) before writing anything: no public E5 folder and no attempt evidence')


def fake_job(work, name, seconds, pid_file=None):
    """A stand-in job (a sleeping interpreter) for the run_jobs checks; it writes its process id if asked."""
    folder = Path(work)/'fake_jobs'
    statements = ['import os, time']
    if pid_file is not None:
        statements.append(f'open({str(pid_file)!r}, "w").write(str(os.getpid()))')
    statements.append(f'time.sleep({seconds})')
    return {'name': name, 'kind': 'harness', 'engine': 'mirp', 'perturbation': name, 'environment': 'ENV_TOOLS',
            'command': [sys.executable, '-I', '-B', '-X', 'utf8', '-c', '; '.join(statements)],
            'cwd': folder/'cwd'/name, 'stdout': folder/'out'/f'{name}.txt'}


def code_change_stops_jobs(work):
    """A watched file that changes during the run stops the run: no further job starts and running jobs end."""
    watched = Path(work)/'watched_code.py'
    watched.write_text('# version 1\n', encoding='utf-8')
    watch = {'files': [watched], 'expected': run_e5.code_hashes([watched])}
    jobs = [fake_job(work, f'code_{index}', 60) for index in range(3)]

    def host():
        if host.calls == 2:
            watched.write_text('# version 2\n', encoding='utf-8')
        host.calls += 1
        return []

    host.calls = 0
    started = time.perf_counter()
    jobs, interrupted, monitor = run_e5.run_jobs(jobs, 2, poll_seconds=0.3, watch=watch, host=host)
    seconds = time.perf_counter()-started
    check(interrupted == run_e5.CODE_CHANGED and monitor['code']['unchanged'] is False
          and monitor['code']['first_change']['files'] == [run_e5.relative_name(watched)]
          and [job.get('terminated_by_launcher', False) for job in jobs] == [True, True, False]
          and jobs[2].get('not_started') is True and jobs[2].get('not_started_reason') == run_e5.CODE_CHANGED
          and seconds < 30,
          f'a changed E5 file stops the run within one poll ({seconds:.1f} s): running jobs stopped, the pending job not '
          'started, the change recorded')


def job_object_ends_jobs(work):
    """A launcher ended by TerminateProcess (the interpreter that holds the job object, not its redirector) takes its
    controllers with it."""
    if sys.platform != 'win32':
        return
    folder = Path(work)/'fake_jobs'
    child_file, launcher_file = folder/'child.pid', folder/'launcher.pid'
    helper = Path(work)/'job_object_helper.py'
    command = fake_job(work, 'orphan', 120, child_file)['command']
    helper.write_text(
        'import os, sys\n'
        f'sys.path.insert(0, {str(HERE)!r})\n'
        'import run_e5\n'
        f'open({str(launcher_file)!r}, "w").write(str(os.getpid()))\n'
        f'jobs = [{{"name": "orphan", "kind": "harness", "engine": "mirp", "perturbation": "orphan", '
        f'"environment": "ENV_TOOLS", "command": {command!r}, '
        f'"cwd": run_e5.Path({str(folder/"cwd"/"orphan")!r}), "stdout": run_e5.Path({str(folder/"out"/"orphan.txt")!r})}}]\n'
        'job_object = run_e5.ControllerJob()\n'
        'run_e5.run_jobs(jobs, 1, poll_seconds=0.5, job_object=job_object)\n', encoding='utf-8')
    process = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', str(helper)], env=run_e5.child_environment(),
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.time()+60
    while not (child_file.is_file() and launcher_file.is_file()) and time.time() < deadline:
        time.sleep(0.2)

    def alive(pid):
        return pid is not None and any(item['pid'] == pid for item in run_e5.python_processes() or [])

    child = int(child_file.read_text(encoding='utf-8')) if child_file.is_file() else None
    launcher = int(launcher_file.read_text(encoding='utf-8')) if launcher_file.is_file() else None
    alive_before = alive(child) and alive(launcher)
    subprocess.run(['taskkill', '/F', '/PID', str(launcher)], capture_output=True, check=False)
    deadline = time.time()+20
    while alive(child) and time.time() < deadline:
        time.sleep(0.2)
    alive_after = alive(child)
    if alive_after:
        for pid in (child, process.pid):
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(pid)], capture_output=True, check=False)
    process.wait(timeout=30)
    check(alive_before and not alive(launcher) and not alive_after,
          'a controller started in the job object ends when its launcher is terminated (no orphaned controller)')


def copy_attempt(public, private, target):
    """A copy of an attempt's public and private folders, for the close-out and retry checks."""
    shutil.copytree(public, Path(target)/'public_E5')
    shutil.copytree(private, Path(target)/'REVPRIV_E5')
    return Path(target)/'public_E5', Path(target)/'REVPRIV_E5'


def truncate_last_line(path):
    data = Path(path).read_bytes()
    Path(path).write_bytes(data[:-40])


def close_out_checks(work, public, private):
    """--close-out on a copy of the synthetic attempt whose launcher 'ended' before its run record."""
    copy_public, copy_private = copy_attempt(public, private, Path(work)/'closeout')
    (copy_public/'run_record.json').unlink()
    truncate_last_line(copy_public/'mirp'/'P3'/'cases.jsonl')
    shutil.rmtree(copy_public/'pyradiomics'/'P7')
    lock = run_e5.AttemptLock(copy_private)
    check(lock.acquire(create_folder=False), 'close-out check: the attempt lock of the copy can be taken')
    try:
        try:
            run_e5.close_out(copy_public, copy_private, 'first', listing=[])
            refused = False
        except SystemExit:
            refused = True
        check(refused and not (copy_public/'run_record.json').exists(),
              'close-out refuses while the attempt lock is held (a launcher still running); nothing written')
    finally:
        lock.release()
    for name, kwargs in (('a process still names the attempt folder',
                          {'listing': [{'pid': 9, 'parent': 1, 'command': f'python.exe h.py --output {copy_public}'}]}),
                         ('the process listing is unavailable', {'listing': None}),
                         ('an unknown attempt label', {'attempt': 'retry_1', 'listing': []}),
                         ('an attempt that does not exist', {'attempt': 'technical_retry_1', 'listing': []})):
        if name == 'the process listing is unavailable' and sys.platform != 'win32':
            continue
        try:
            if kwargs.get('listing', []) is None:
                original = run_e5.python_processes
                run_e5.python_processes = lambda: None
                try:
                    run_e5.close_out(copy_public, copy_private, 'first')
                finally:
                    run_e5.python_processes = original
            else:
                run_e5.close_out(copy_public, copy_private, **kwargs)
            refused = False
        except SystemExit:
            refused = True
        check(refused and not (copy_public/'run_record.json').exists(), f'close-out refuses when {name}; nothing written')
    record = run_e5.close_out(copy_public, copy_private, 'first', listing=[])
    jobs = {job['name']: job for job in record['jobs']}
    check(record['interrupted'] == 'launcher_ended_without_run_record' and record['closed_out_utc'] and len(jobs) == 18
          and jobs['mirp_P3']['ledger_records'] == 11 and jobs['mirp_P3']['ledger_truncated_final_line'] is True
          and record['ledgers_with_truncated_final_line'] == ['mirp_P3'] and jobs['pyradiomics_P7']['ledger_records']
          is None and jobs['pyradiomics_P7']['controller_started'] is False
          and record['repository_at_close_out']['available'] is True
          and (copy_public/'run_record.json').is_file() and common.path_free((copy_public/'run_record.json').read_text(
              encoding='utf-8')), 'close-out writes the run record of the interrupted attempt from its ledgers: a '
                                  'final line cut short is reported (11 records), a controller without output has none')
    try:
        run_e5.close_out(copy_public, copy_private, 'first', listing=[])
        refused = False
    except SystemExit:
        refused = True
    check(refused, 'close-out refuses an attempt that already has its run record')


def technical_retry_checks(work, settings, public, private, state):
    """--technical-retry on a copy of the synthetic attempt: a controller that never started (MIRP P6) and a pair
    started without a record (PyRadiomics P4, slot 11) are run again under identical code and configuration."""
    with public_folder('retry') as folder:
        copy_public = folder/'E5'
        shutil.copytree(public, copy_public)
        copy_private = Path(work)/'retry'/'REVPRIV_E5'
        shutil.copytree(private, copy_private)
        shutil.rmtree(copy_public/'mirp'/'P6')
        rewrite_lines(copy_public/'pyradiomics'/'P4'/'cases.jsonl', lambda row: None if row['slot'] == 11 else row)
        retry_settings = {**settings, 'public_base': copy_public, 'private_base': copy_private}
        (copy_public/'run_record.json').rename(copy_public/'run_record.saved')
        try:
            run_e5.run_retry(retry_settings, 'simulated host restart', copy_public, copy_private)
            refused = False
        except SystemExit:
            refused = True
        check(refused and not (copy_public/'technical_retry_1').exists(),
              'technical retry refuses while an earlier attempt has no run record; nothing written')
        (copy_public/'run_record.saved').rename(copy_public/'run_record.json')
        for name, change in (('configuration differs', {'max_jobs': 5}), ('no reason given', {})):
            try:
                run_e5.run_retry({**retry_settings, **change}, '' if name == 'no reason given' else 'restart',
                                 copy_public, copy_private)
                refused = False
            except SystemExit:
                refused = True
            check(refused and not (copy_public/'technical_retry_1').exists()
                  and not (copy_private/'technical_retry_1').exists(),
                  f'technical retry refuses when the {name}; nothing written')
        record = run_e5.run_retry(retry_settings, 'simulated host restart', copy_public, copy_private)
        retry = json.loads((copy_public/'technical_retry_1'/'retry.json').read_text(encoding='utf-8'))
        jobs = {job['name']: job for job in record['jobs']}
        check(record['attempt'] == 'technical_retry_1' and set(jobs) == {'mirp_P6', 'pyradiomics_P4'}
              and all(job['exit_code'] == 0 and job['ledger_records'] == 12 for job in jobs.values())
              and retry['pairs_without_record'] == {'mirp_P6': {str(slot): 'unstarted' for slot in range(12)},
                                                    'pyradiomics_P4': {'11': 'started_without_record'}}
              and retry['earlier_attempts'][0]['run_record_sha256'] == common.sha256_file(copy_public/'run_record.json')
              and record['technical_retry']['reason'] == 'simulated host restart'
              and common.path_free(tree_text(copy_public/'technical_retry_1')),
              'technical retry: only the controllers with pairs without a record ran (MIRP P6, PyRadiomics P4), '
              'labelled technical_retry_1, with the reason and the first attempt\'s run record SHA-256')
        try:
            run_e5.run_retry(retry_settings, 'another restart', copy_public, copy_private)
            refused = False
        except SystemExit:
            refused = True
        check(refused and not (copy_public/'technical_retry_2').exists(),
              'a further technical retry refuses when every pair has a record (failures are never retried)')
        shutil.copytree(copy_public, Path(work)/'retry'/'public_E5')
    state['retry'] = {'public': str(Path(work)/'retry'/'public_E5'), 'private': str(copy_private)}


def refused_start(work, roots):
    """run_e5.py with a roots manifest that fails preflight: every data root points to a scratch path that does not
    exist and REVPRIV to the scratch folder, and the manifest is confirmed in-process to fail its frozen SHA-256
    before the launcher runs. Nothing is attempted, no public E5 folder is created, the refused start is recorded
    under REVPRIV/E5/refused_starts/, and a later start is not blocked by it."""
    public_e5 = RESULTS/'E5'
    if public_e5.exists():
        print('note: results/revision_2026_12/E5 exists; the refused-start test is not applicable', flush=True)
        return
    fake_revpriv = Path(work)/'fake_REVPRIV'
    fake_path = Path(work)/'fake_roots.json'
    missing = Path(work)/'no_such_root'
    fake_roots = {**roots, 'roots': {**roots['roots'], 'REVPRIV': str(fake_revpriv),
                                     **{name: str(missing/name) for name in ('PRIV', 'VAL', 'UPG', 'INTL', 'REPO')}}}
    fake_path.write_text(json.dumps(fake_roots), encoding='utf-8')
    freeze = json.loads((common.PROTOCOL_DIR/'revision_freeze.json').read_text(encoding='utf-8'))
    if common.sha256_file(fake_path) == freeze['private_roots_manifest']['sha256'] or missing.exists():
        raise SystemExit('SELFTEST FAILED: the fake roots manifest would pass preflight; the refused-start test stops.')
    outcomes = []
    for _ in range(2):
        process = run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE/'run_e5.py'), '--roots', str(fake_path)])
        outcomes.append(process.returncode)
    records = sorted((fake_revpriv/'E5'/'refused_starts').glob('*/refusal.json'))
    refusal = json.loads(records[-1].read_text(encoding='utf-8')) if records else {}
    preflight_record = json.loads((records[-1].parent/'preflight.json').read_text(encoding='utf-8')) if records else {}
    check(all(code not in (0, None) for code in outcomes) and not public_e5.exists() and len(records) == 2
          and sorted(path.name for path in (fake_revpriv/'E5').iterdir()) == ['attempt.lock', 'refused_starts']
          and preflight_record.get('passed') is False
          and preflight_record.get('checks', {}).get('roots_manifest_sha256_frozen') is False
          and preflight_record.get('e0_gate', {}).get('passed') is False and refusal.get('problems')
          and common.path_free(json.dumps(preflight_record)) and common.path_free(json.dumps(refusal)),
          'a start refused by preflight creates no public E5 folder and records the refusal under REVPRIV/E5/'
          'refused_starts/ (path-free); a second start is refused for its own reasons, not blocked by the first')


# ---------------------------------------------------------------- analysis (ENV_TOOLS)

def references(state, roots, work):
    """Frozen-harness (frozen ledger) and revision-harness (E0b) runs of the synthetic plan."""
    environments, info = interpreters(roots), state['launcher']['info']
    processes = []
    with public_folder('references') as folder:
        for engine, interpreter in environments.items():
            frozen = [interpreter, '-I', '-X', 'utf8', '-B', str(ROOT/'scripts'/'run_operational_benchmark.py'),
                      '--engine', engine, '--plan', info['plan'], '--freeze', info['freeze'],
                      '--private-inputs', info['manifest'], '--output', str(work/'frozen'/engine),
                      '--private-log-dir', str(work/'frozen_logs'/engine)]
            revision = [interpreter, '-I', '-X', 'utf8', '-B', str(HERE/'revision_harness.py'), '--engine', engine,
                        '--plan', info['plan'], '--freeze', info['freeze'], '--private-inputs', info['manifest'],
                        '--output', str(folder/engine), '--private-log-dir', str(work/'e0b_logs'/engine),
                        '--vector-dir', str(work/'e0b_vectors'/engine)]
            for command in (frozen, revision):
                processes.append(subprocess.Popen(command, cwd=work, env=run_e5.child_environment(),
                                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        codes = [process.wait(timeout=7200) for process in processes]
        check(codes == [0, 0, 0, 0], f'reference runs (frozen harness and revision harness, both engines): {codes}')
        for engine in environments:
            shutil.copytree(folder/engine, work/'e0b_public'/engine)
    write_e0b_gate(work/'e0b_public')
    record = {'recorded_paired_subset': [
        {'test': 'test_other', 'modality': 'ct', 'checkpoints': []},
        *[{'test': 'test_dispatch_observer_detects_input_fault_hidden_by_clean_export', 'modality': modality,
           'new_spacing': spacing, 'source_dtype': 'float64', 'native_table_exact': True,
           'relationship_acceptance': False, 'status': 'violated',
           'checkpoints': [{'checkpoint': 'original_feature_input', 'status': 'violated',
                            'violating_intensity_voxels': count, 'violating_roi_voxels': 0},
                           {'checkpoint': 'original_image_export_after_extraction', 'status': 'satisfied',
                            'violating_intensity_voxels': 0, 'violating_roi_voxels': 0}]}
          for modality, spacing, count in (('mr', None, 1287), ('ct', 1.3, 990))]],
        'source_sha256': {name: common.sha256_file(ROOT/name) for name in
                          ('radaccord/mirp.py', 'radaccord/numerics.py', 'radaccord/operators.py', 'tests/test_mirp.py')}}
    path = work/'dispatch_record.json'
    path.write_text(json.dumps(record), encoding='utf-8')
    return path


def write_e0b_gate(folder):
    """The stand-in E0b gate record: every reference slot usable, with the SHA-256 of each E0b ledger (as the E0b gate
    records them); returns its SHA-256 (as run_metadata records it at launch)."""
    folder = Path(folder)
    gate = {'slots': [{'engine': row['engine'], 'slot': row['slot'], 'usable_spread_unit': True}
                      for engine in common.ENGINES for row in common.read_lines(folder/engine/'cases.jsonl')],
            'engines': {engine: {'e0b_cases_sha256': common.sha256_file(folder/engine/'cases.jsonl')}
                        for engine in common.ENGINES}}
    (folder/'gate.json').write_text(json.dumps(gate), encoding='utf-8')
    return common.sha256_file(folder/'gate.json')


def context(public, private, work, output, e0b_public=None):
    e0b_public = Path(e0b_public or work/'e0b_public')
    return {'public_base': Path(public), 'private_base': Path(private), 'e0b_public': e0b_public,
            'e0b_vectors': work/'e0b_vectors', 'e0b_gate_sha256': common.sha256_file(e0b_public/'gate.json'),
            'frozen_coverage': work/'frozen', 'frozen_ledger_sha256': None,
            'dispatch_record': work/'dispatch_record.json', 'dispatch_record_name': 'synthetic dispatch-test record',
            'dispatch_record_sha256': common.sha256_file(work/'dispatch_record.json'), 'checker_root': ROOT,
            'output_dir': Path(output),
            'expected': {'pairs': 204, 'spv_units': 12, 'frozen_coverage_violations': None,
                         'restoration_sources_per_engine': 4, 'dispatch_violating_voxels': [1287, 990],
                         'pyradiomics_resampled_tie_slots': 1, 'spread_units_per_group': 2}}


def independent_impact(ctx, engine, collection, workflow, p0_payload, payload, gate_rows):
    """Straightforward re-computation of the impact counts of one pair (audited arms)."""
    import numpy as np

    def values(body):
        if body['kind'] == 'mapping':
            return dict(body['entries'])
        return {name: value for name, value in zip(body['columns'], body['rows'][0])
                if name.startswith(common.MIRP_FEATURE_PREFIXES)}

    def real(value):
        if isinstance(value, dict) and 'nonfinite' in value:
            return float('nan')
        if isinstance(value, dict):
            value = value['values']
        return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None

    spread = []
    for row in common.read_lines(ctx['e0b_public']/engine/'cases.jsonl'):
        if row['collection'] == collection and row['workflow'] == workflow and (engine, row['slot']) in gate_rows:
            body = json.loads((ctx['e0b_vectors']/engine/row['native_vectors']['file']).read_text(encoding='utf-8'))
            spread.append({name: real(value) for name, value in values(body['arms']['B']).items()})
    reference, perturbed = values(p0_payload['arms']['B']), values(payload['arms']['B'])
    evaluated = above = 0
    for name, value in reference.items():
        column = [unit.get(name) for unit in spread]
        if any(item is None or not np.isfinite(item) for item in column):
            continue
        q1, q3 = np.percentile(column, [25, 75], method='linear')
        f0, fp = real(value), real(perturbed[name]) if name in perturbed else None
        if f0 is None or not np.isfinite(f0) or q3-q1 == 0:
            continue
        evaluated += 1
        above += fp is None or not np.isfinite(fp) or abs(fp-f0)/(q3-q1) > 0.10
    return evaluated, above


def recompute_cells(cells, rows, label, sensitivity=False):
    """Independent recomputation of every engine x collection x workflow x perturbation cell from the pair rows:
    the denominator is the active pairs plus the pairs that did not complete without an injection record (from the
    final state and the harness record directly), over the slots that passed the P0 gate (all slots for the
    sensitivity view)."""
    from collections import Counter
    for cell in cells:
        key = (cell['engine'], cell['collection'], cell['workflow'], cell['perturbation'])
        members = [row for row in rows if (row['engine'], row['collection'], row['workflow'], row['perturbation']) == key]
        endpoint = members if sensitivity else [row for row in members if row['p0_gate_pass']]
        active = [row for row in endpoint if row['active_arm_a'] is True and row['active_arm_b'] is True]
        unobserved = [row for row in endpoint if row['final_state'] in ('failed', 'timeout', 'started_without_record',
                                                                         'unstarted')
                      and not row['injection_calls'] and row['activity'] not in ('inactive', 'not_constructible')
                      and not (row['active_arm_a'] or row['active_arm_b'])]
        denominator = active+unobserved
        crosstab = Counter((row['spv'], row['int']) for row in denominator)
        observed = {(spv.split('=')[1], value.split('=')[1]): count for spv, values in cell['crosstab'].items()
                    for value, count in values.items() if count}
        ints = Counter(row['int'] for row in denominator)
        decided, total = ints['S']+ints['V'], ints['S']+ints['V']+ints['I']+ints['U']
        literal = sum(row['int'] == 'V' and row['spv'] != 'V' for row in denominator)
        strict = sum(row['int'] == 'V' and row['spv'] in ('S', 'I', 'U') for row in denominator)
        active_literal = sum(row['int'] == 'V' and row['spv'] != 'V' for row in active)
        expected = {'planned': len(members), 'excluded_p0_gate_failed': len(members)-len(endpoint),
                    'endpoint_pairs': len(endpoint), 'active': len(active), 'activity_not_observed': len(unobserved),
                    'denominator': len(denominator), 'int_failed': ints['F'],
                    'detected_only_by_interception': literal,
                    'proportion_detected_only_by_interception': literal/len(denominator) if denominator else None,
                    'detected_only_by_interception_spv_s_i_u': strict,
                    'detected_only_by_interception_spv_without_verdict': literal-strict,
                    'int_decidability_rate': decided/total if total else None,
                    'int_decidable_over_denominator': decided/len(denominator) if denominator else None,
                    'not_constructible': sum(row['final_state'] == 'not_constructible' for row in members)}
        recorded = cell['recorded_active_only']
        if observed != dict(crosstab) or any(cell[name] != value for name, value in expected.items()) or \
                recorded['pairs'] != len(active) or recorded['detected_only_by_interception'] != active_literal:
            check(False, f'{label}: cross-tabulation cell {key} differs from the recomputation {expected}: {cell}')
    check(True, f'{label}: all {len(cells)} cross-tabulation cells recomputed independently from the pair rows '
                f'(denominator with failures whose activity was not observed, P0-gate exclusions, detection only by '
                f'interception and its breakdown, decidability, failures, recorded-active-only figures)')


def rewrite_lines(path, change):
    rows = common.read_lines(path)
    rows = [row for row in (change(row) for row in rows) if row is not None]
    Path(path).write_text(''.join(json.dumps(row, sort_keys=True)+'\n' for row in rows), encoding='utf-8')


def set_checkpoint(record, name, **fields):
    for item in record['report']['checkpoints']:
        if item['checkpoint'] == name:
            item.update(fields)
    return record


def group_analysis(scratch, state, roots):
    sys.path.insert(0, str(HERE/'analysis'))
    import e5_analysis
    if 'launcher' not in state:
        raise SystemExit('The analysis group needs the launcher output of this invocation (or --from-launcher).')
    work = Path(tempfile.mkdtemp(prefix='analysis_', dir=scratch))
    references(state, roots, work)
    public, private = Path(state['launcher']['public']), Path(state['launcher']['private'])
    ctx = context(public, private, work, work/'clean_output')
    result = e5_analysis.analyse(ctx)
    e5_analysis.write_outputs(ctx, result)
    integrity = result['integrity']
    check(all(integrity['plan'].values()) and all(all(value.values()) for value in integrity['controllers'].values())
          and all(integrity['spv'].values()), 'integrity: plan record, 17 controllers and the SPV ledger verified')
    check(not integrity['pairs_whose_recorded_perturbation_or_partner_differs_from_plan']
          and all(row['recorded_perturbation_matches_plan'] is True for row in result['pairs'])
          and not result['p0_activity_anomalies'],
          'every pair recorded its own perturbation (and the Appendix B.3 partner for P5); every P0 pair inactive')
    check(all(result['p0_gate']['per_engine'][engine] == {
        'slots': 12, 'passed': 12, 'engine_passes': True, 'gate_status_text': '12/12',
        'status_counts': {'reproduced': 12, 'not_reproduced': 0, 'p0_failed': 0, 'p0_absent': 0}}
        for engine in common.ENGINES)
          and result['p0_gate']['full_record_identical'] == 24 and result['p0_gate']['vectors_equal_e0b'] == 24,
          'P0 gate: 12/12 per engine against the frozen-harness ledger; full records and vectors identical')
    rows = result['pairs']
    check(len(rows) == 204 and all(row['final_state'] == 'completed' for row in rows),
          'every planned pair completed')
    perturbed = [row for row in rows if row['perturbation'] != 'P0']
    check(all(row['activity'] == 'active' and row['active_arm_a'] and row['active_arm_b'] and row['arm_calls_identical']
              for row in perturbed) and not result['activity_anomalies'],
          'every perturbation was active in both arms with identical calls')
    by_key = {(row['engine'], row['perturbation'], row['slot']): row for row in rows}
    decidable = [row for row in perturbed if row['perturbation'] != 'P7'
                 and by_key[(row['engine'], 'P0', row['slot'])]['int'] in ('S', 'V')]
    check(decidable and all(row['int'] == 'V' for row in decidable),
          f'INT violated for every active P1a-P6 pair at a decidable slot ({len(decidable)} pairs)')
    abstaining = [row for row in perturbed if by_key[(row['engine'], 'P0', row['slot'])]['int'] == 'U']
    check(abstaining and all(row['int'] == 'U' for row in abstaining if row['perturbation'] != 'P7'),
          f'INT stays unavailable at the PyRadiomics tie slots under every perturbation ({len(abstaining)} pairs)')
    check(all(row['spv'] != 'V' and row['spv'] == by_key[(row['engine'], 'P0', row['slot'])]['spv'] for row in perturbed),
          'SPV never violated and identical to P0 for every pair')
    counts = result['negative_results']['counts']
    check(counts == {'active_perturbation_at_decidable_int_reported_satisfied': 0, 'p0_hook_control_not_reproduced': 0,
                     'p0_hook_control_failed_or_absent': 0, 'spv_verdict_changed_under_perturbation': 0,
                     'spv_relevant_evidence_changed_under_perturbation': 0},
          f'no negative result on the synthetic run ({counts})')
    spv = result['spv_consistency']
    check(spv['externalised_route_gate_passed'] == spv['externalised_route_units'] == 8
          and spv['internal_route_reproduces_frozen_digest'] == 8 and spv['candidate_equals_p0_loaded_input'] == 12
          and spv['candidate_equals_frozen_loaded_input'] == 12 and spv['check_equals_p0_loaded_input_evidence'] == 12
          and spv['spv_state_equals_frozen_loaded_input_state'] == 12,
          'SPV consistency: externalised gate 8/8; internal route reproduces the ledger digest; standalone candidate '
          'and evidence equal the P0 loaded-input checkpoint in 12/12 units')
    cells = result['primary']['by_perturbation']
    check(len(cells) == 6*8+6*7 and all(cell['active'] == cell['denominator'] == 2 and cell['excluded_p0_gate_failed'] == 0
                                        and cell['activity_not_observed'] == 0 and cell['endpoint_pairs'] == 2
                                        and cell['p0_gate_engine'] == '12/12' for cell in cells),
          f'cross-tabulation: {len(cells)} engine x collection x workflow x perturbation cells of 2 active pairs, each '
          'with its engine\'s P0 gate status (12/12)')
    recompute_cells(cells, rows, 'clean run')
    check(result['primary']['sensitivity_by_perturbation'] == [{**cell, 'p0_gate_rule': 'every slot (sensitivity)'}
                                                               for cell in cells],
          'sensitivity view (every slot) equals the primary view when every slot passed the P0 gate')
    check(all(cell['proportion_detected_only_by_interception'] == cell['detected_only_by_interception']/cell['denominator']
              and cell['detected_only_by_interception'] == cell['detected_only_by_interception_spv_s_i_u']
              + cell['detected_only_by_interception_spv_without_verdict'] for cell in cells),
          'headline: (INT = V and SPV != V) / denominator, the sum of its S/I/U and no-verdict breakdown')
    structure = result['expected_structure']
    comparison = structure['pyradiomics_resampled_int_unavailable_against_tie_slots']
    check(structure['pyradiomics_resampled_tie_slots_found'] == 1 and structure['pyradiomics_resampled_tie_slots_as_expected']
          and all(value['matches_tie_slots'] and value['int_unavailable_at_tie_slots'] == 1
                  and not value['int_unavailable_at_other_slots'] and not value['tie_slots_not_unavailable']
                  for value in comparison.values()) and len(comparison) == 9,
          'expected structure: the frozen tie slot (reason roi_crop_depends_on_ambiguous_membership) is exactly the '
          'set of resampled PyRadiomics pairs with INT = U under every perturbation, P0-P7')
    check(all(group['complete'] and group['spread_units'] == 2 == group['usable_in_e0b_gate']
              for group in result['feature_impact']['spread_groups'])
          and result['feature_impact']['spread_groups_incomplete'] == []
          and result['inputs']['e0b']['gate_sha256_equals_launch_record'] is True,
          'spread groups: every group has its expected number of E0b units; the E0b gate and ledgers are hash-checked')
    family = result['primary']['by_workflow_family']
    check(len(family) == 2*3*8-3 and all(cell['active'] == 4 for cell in family),
          'by engine x workflow: collections summed (4 active pairs per cell)')
    impact = result['feature_impact']
    gate_rows = {(row['engine'], row['slot']) for row in result['p0_gate']['slots'] if row['gate_pass']}
    compared = 0
    for entry in impact['per_pair']:
        if 'not_evaluated' in entry or entry['activity'] != 'active':
            check(False, f'impact evaluated for every completed pair ({entry})')
        control = json.loads((private/'vectors'/entry['engine']/'P0'/f"{entry['slot']:05d}.json").read_text(encoding='utf-8'))
        payload = json.loads((private/'vectors'/entry['engine']/entry['perturbation']/f"{entry['slot']:05d}.json")
                             .read_text(encoding='utf-8'))
        evaluated, above = independent_impact(ctx, entry['engine'], entry['collection'], entry['workflow'], control,
                                              payload, gate_rows)
        if (evaluated, above) != (entry['features_evaluated'], entry['features_above_threshold']):
            check(False, f"impact counts {entry['engine']} {entry['perturbation']} slot {entry['slot']}: "
                         f"{(evaluated, above)} versus {(entry['features_evaluated'], entry['features_above_threshold'])}")
        compared += 1
    check(compared == 12*8+12*7, f'feature impact equals an independent computation for all {compared} perturbation pairs')
    p1a = [entry for entry in impact['per_pair'] if entry['engine'] == 'pyradiomics' and entry['perturbation'] == 'P1a']
    p2 = [entry for entry in impact['per_pair'] if entry['perturbation'] == 'P2']
    check(all(entry['exact_feature_differences'] == 0 for entry in p1a) and
          result['expected_structure']['pyradiomics_p1a_pairs_with_any_exact_feature_difference'] == 0,
          'P1a: no PyRadiomics feature changed (geometry only), while INT was violated where decidable')
    shifts = []
    for entry in p2:
        values = {}
        for perturbation in ('P0', 'P2'):
            body = json.loads((private/'vectors'/entry['engine']/perturbation/f"{entry['slot']:05d}.json")
                              .read_text(encoding='utf-8'))['arms']['B']
            values[perturbation] = dict(body['entries']) if body['kind'] == 'mapping' else \
                dict(zip(body['columns'], body['rows'][0]))
        name = 'original_firstorder_Mean' if entry['engine'] == 'pyradiomics' else 'stat_mean'
        shifts.append(e5_analysis.number(values['P2'][name])-e5_analysis.number(values['P0'][name]))
    check(all(entry['exact_feature_differences'] > 0 for entry in p2) and all(abs(shift-2.) < 1e-6 for shift in shifts),
          f'P2: features change in every pair and the mean shifts by +2 ({min(shifts):.9f} to {max(shifts):.9f}); '
          f"pairs above 0.10 IQR: {sum(entry['features_above_threshold'] > 0 for entry in p2)}/{len(p2)}")
    p7 = result['p7']['table']
    check(len(p7) == 6 and all(cell['pairs_with_any_non_shape_feature_above'] == 0 for cell in p7)
          and all(cell['feature_input_verdict_equals_p0'] == cell['active'] == cell['denominator'] == 2 for cell in p7)
          and sum(cell['shape_feature_fraction_above_0_10_iqr']['max'] or 0 for cell in p7) > 0
          and all(set(cell['shape_dispatch_verdicts']) <= {'S', 'I'} for cell in p7),
          'P7: shape dispatch S or I, feature-input verdict as P0, only shape features above 0.10 IQR')
    evidence = {(row['row'], row['engine']): row for row in result['existing_evidence']}
    frozen_rows = common.read_lines(work/'frozen'/'pyradiomics'/'cases.jsonl')
    violations = sum(((next(item for item in row['report']['checkpoints'] if item['checkpoint'] == 'feature_input:original')
                       .get('coverage') or {}).get('status') == 'violated') for row in frozen_rows)
    check(evidence[(1, 'pyradiomics')]['count'] == violations and evidence[(1, 'pyradiomics')]['label'] ==
          'frozen records; not re-run', f'existing evidence 1: coverage violations counted ({violations})')
    check(evidence[(2, 'mirp')]['violating_intensity_voxels'] == [1287, 990]
          and evidence[(2, 'mirp')]['all_exports_satisfied'] and evidence[(2, 'mirp')]['all_tables_exact']
          and evidence[(2, 'mirp')]['sha256_verified'] and all(evidence[(2, 'mirp')]
                                                               ['recorded_sources_equal_evaluated_files'].values()),
          'existing evidence 2: dispatch-test scenarios, export states, exact tables and recorded source hashes')
    check(all(evidence[(3, engine)]['sources_with_tasks'] == evidence[(3, engine)]['sources_all_faults_detected'] == 4
              for engine in common.ENGINES), 'existing evidence 3: restoration faults detected on 4/4 sources per engine')
    consistency = result['constructed_task_consistency']
    check(len(consistency) == 17 and all(value == {'compared': 4, 'identical_to_frozen': 4}
                                         for value in consistency.values()),
          'constructed tasks of every controller equal the frozen-harness tasks')
    outputs = sorted(path.name for path in (work/'clean_output').iterdir())
    text = tree_text(work/'clean_output')
    check({'e5_analysis.json', 'T-E5.1.json', 'T-E5.2.json', 'T-E5.3.json', 'T-E5.1_by_perturbation.csv',
           'T-E5.3_pairs.csv'} <= set(outputs) and common.path_free(text) and common.LABEL in text,
          f'analysis outputs written, labelled and path-free ({len(outputs)} files)')
    with (work/'clean_output'/'T-E5.1_by_perturbation.csv').open(encoding='utf-8') as handle:
        lines = [line for line in handle if not line.startswith('#')]
    table = list(csv.DictReader(lines))
    check(len(table) == len(cells) and list(table[0])[4:8] == ['p0_gate_engine', 'p0_gate_rule', 'planned', 'completed']
          and all(row['p0_gate_engine'] == '12/12' for row in table)
          and (work/'clean_output'/'T-E5.1_sensitivity_by_perturbation.csv').is_file()
          and (work/'clean_output'/'T-E5.1_p0_gate_by_engine.csv').is_file(),
          'T-E5.1 CSV: one row per cell after the label line, the engine\'s P0 gate status on every row; sensitivity and '
          'gate-status tables written')
    try:
        e5_analysis.write_outputs(ctx, result)
        refused = False
    except SystemExit:
        refused = True
    check(refused and sorted(path.name for path in (work/'clean_output').iterdir()) == outputs
          and not (work/'.clean_output_staging').exists(),
          'the analysis refuses to overwrite an existing output folder (nothing rewritten)')
    analysis_guards(work, ctx, e5_analysis, state)
    if 'retry' in state:
        retry_analysis(work, state, result, e5_analysis)
    mutations(state, work, ctx, result, e5_analysis)


def analysis_guards(work, ctx, e5_analysis, state):
    """main()'s conditions before analysing: every attempt has its run record, the interpreter is ENV_TOOLS with the
    frozen inventory, the analysis code equals the run record's SHA-256 (or a recorded deviation is named), and the
    output folder is new."""
    environment = e5_analysis.environment_check()
    check(environment['equal_to_freeze'] and environment['revision_freeze_sha256_equal']
          and environment['python'] == sys.version.split()[0] and environment['numpy_version'],
          f"analysis environment: ENV_TOOLS inventory equal to the freeze (Python {environment['python']}, numpy "
          f"{environment['numpy_version']})")
    observed = {relative: common.sha256_file(ROOT/relative) for relative in common.ANALYSIS_CODE}
    good = e5_analysis.code_check({'code_files_sha256': observed})
    bad = e5_analysis.code_check({'code_files_sha256': {**observed, common.ANALYSIS_CODE[0]: '0'*64}})
    named = e5_analysis.code_check({'code_files_sha256': {}}, 'D1')
    unknown = e5_analysis.code_check({'code_files_sha256': {}}, 'D999')
    check(good['passed'] and good['analysis_code_equals_committed_at_start'] and not bad['passed']
          and bad['differs'] == [common.ANALYSIS_CODE[0]] and named['passed'] and named['deviation_recorded']
          and not unknown['passed'],
          'analysis code check: equal SHA-256 passes; a difference refuses unless a recorded DEVIATIONS.md entry is named')
    guard_public = Path(work)/'guard_public'
    shutil.copytree(ctx['public_base'], guard_public)
    (guard_public/'run_record.json').unlink()
    guard_ctx = {**ctx, 'public_base': guard_public, 'output_dir': Path(work)/'guard_output'}
    outcomes = {}
    for name, change in (('no run record', None), ('analysis code differs', {}),
                         ('output folder exists', observed), ('all conditions met', observed)):
        if change is not None:
            record = json.loads((Path(ctx['public_base'])/'run_record.json').read_text(encoding='utf-8'))
            (guard_public/'run_record.json').write_text(json.dumps({**record, 'code_files_sha256': change}),
                                                        encoding='utf-8')
        if name == 'output folder exists':
            guard_ctx['output_dir'].mkdir()
        elif name == 'all conditions met':
            guard_ctx['output_dir'].rmdir()
        try:
            outcomes[name] = e5_analysis.guards(guard_ctx)
        except SystemExit:
            outcomes[name] = None
    passed = outcomes['all conditions met']
    check(outcomes['no run record'] is None and outcomes['analysis code differs'] is None
          and outcomes['output folder exists'] is None and passed is not None
          and set(passed['run_records_sha256']) == {'first'} and passed['code']['passed']
          and passed['environment']['equal_to_freeze'],
          'analysis guards: refuses without a run record, with changed analysis code or an existing output folder; '
          'records the run record SHA-256, the environment and the code check otherwise')


def retry_analysis(work, state, clean, e5_analysis):
    """The analysis of the technical-retry copy: the pairs without a first-attempt record take the retry's record,
    labelled, and every endpoint equals the clean run's (the synthetic recomputation is deterministic)."""
    public, private = Path(state['retry']['public']), Path(state['retry']['private'])
    ctx = context(public, private, work, Path(work)/'retry_output')
    result = e5_analysis.analyse(ctx)
    rows = {(row['engine'], row['perturbation'], row['slot']): row for row in result['pairs']}
    controllers = result['integrity']['controllers']
    check(result['attempts'] == ['first', 'technical_retry_1'] and len(result['pairs_from_technical_retries']) == 13
          and all(rows[('mirp', 'P6', slot)]['attempt'] == 'technical_retry_1'
                  and rows[('mirp', 'P6', slot)]['first_attempt_state'] == 'unstarted' for slot in range(12))
          and rows[('pyradiomics', 'P4', 11)]['attempt'] == 'technical_retry_1'
          and rows[('pyradiomics', 'P4', 11)]['first_attempt_state'] == 'started_without_record'
          and rows[('pyradiomics', 'P4', 10)]['attempt'] == 'first'
          and all(row['final_state'] == 'completed' for row in result['pairs'])
          and controllers['mirp_P6']['output_present'] is False
          and all(value for name, value in controllers['mirp_P6'].items() if name.startswith('technical_retry_1.'))
          and all(value for name, value in controllers['pyradiomics_P4'].items())
          and all(result['integrity']['plan'].values()),
          'retry analysis: the 13 pairs without a first-attempt record take the retry\'s record (labelled, with their '
          'first-attempt state); the first attempt\'s records are kept where they exist')

    def view(cells):
        return [{key: value for key, value in cell.items() if key != 'attempts'} for cell in cells]

    check(view(result['primary']['by_perturbation']) == view(clean['primary']['by_perturbation'])
          and [entry.get('features_above_threshold') for entry in result['feature_impact']['per_pair']]
          == [entry.get('features_above_threshold') for entry in clean['feature_impact']['per_pair']]
          and result['p0_gate']['per_engine'] == clean['p0_gate']['per_engine']
          and [item['attempt'] for item in result['execution']['attempts']] == ['first', 'technical_retry_1']
          and result['execution']['attempts'][1]['technical_retry']['reason'] == 'simulated host restart',
          'retry analysis: every cross-tabulation cell, feature impact and the P0 gate equal the clean run; both attempts '
          'reported with the retry\'s reason')


def mutations(state, work, clean_ctx, clean, e5_analysis):
    public, private = work/'mutated_public', work/'mutated_private'
    shutil.copytree(clean_ctx['public_base'], public)
    shutil.copytree(clean_ctx['private_base'], private)
    for name in ('e0b_public', 'e0b_vectors', 'frozen'):
        shutil.copytree(work/name, work/f'mutated_{name}')
    ctx = {**clean_ctx, 'public_base': public, 'private_base': private, 'e0b_public': work/'mutated_e0b_public',
           'e0b_vectors': work/'mutated_e0b_vectors', 'frozen_coverage': work/'mutated_frozen',
           'output_dir': work/'mutated_output'}
    clean_rows = {(row['engine'], row['perturbation'], row['slot']): row for row in clean['pairs']}

    def by_slot(slot, change):
        return lambda row: change(row) if row['slot'] == slot else row

    # M1: P0 digest mismatch (MIRP slot 1).
    rewrite_lines(public/'mirp'/'P0'/'cases.jsonl', by_slot(1, lambda row: {**row, 'baseline_values': {
        **row['baseline_values'], 'sha256': 'f'*64}}))
    # M2: satisfied INT under an active perturbation (PyRadiomics P2, slot 9; the other pair of its cell, slot 6,
    # loses its SPV verdict through M9).
    rewrite_lines(public/'pyradiomics'/'P2'/'cases.jsonl', by_slot(9, lambda row: set_checkpoint(
        row, 'feature_input:original', status='satisfied')))
    # M3: changed MIRP export (P3, slot 0).
    rewrite_lines(public/'mirp'/'P3'/'cases.jsonl', by_slot(0, lambda row: set_checkpoint(
        row, common.MIRP_EXPORT_CHECKPOINT, status='violated')))

    def not_constructible(row):
        keep = {key: row[key] for key in ('slot', 'mode', 'input_id', 'source_kind', 'modality', 'engine', 'workflow',
                                          'collection', 'repeat', 'order', 'config_sha256', 'revision_environment',
                                          'revision_imports', 'worker_wall_seconds', 'revision_worker_window')}
        placement = {'partner_roi_voxels': 10, 'offset_xyz': [0, 0, 0], 'placed_roi_voxels': 0}
        return {**keep, 'completed': False, 'reason_code': 'not_constructible',
                'native_vectors': {'completed': False, 'reason_code': 'no_native_outputs'},
                'revision_perturbation': {
                    'id': 'P5', 'injection_points': ['feature_input'], 'partner_input_id': 'synth_lung_b',
                    'constructible': False, 'not_constructible': {'reason': 'empty_placed_roi', 'arm': 'A',
                                                                  'point': 'feature_input', **placement},
                    'active': False, 'arms': {'A': {'active': False, 'calls': [
                        {'point': 'feature_input', 'placement': placement, 'not_constructible': 'empty_placed_roi'}]},
                        'B': {'active': False, 'calls': []}}}}

    # M4: not_constructible (PyRadiomics P5, slot 6).
    rewrite_lines(public/'pyradiomics'/'P5'/'cases.jsonl', by_slot(6, not_constructible))
    # M14: a P5 record naming another partner than the plan (PyRadiomics P5, slot 9).
    rewrite_lines(public/'pyradiomics'/'P5'/'cases.jsonl', by_slot(9, lambda row: {
        **row, 'revision_perturbation': {**row['revision_perturbation'], 'partner_input_id': 'synth_lung_x'}}))

    def native_failure(row):
        row = {key: value for key, value in row.items()
               if key not in ('report', 'baseline_values', 'observed_values', 'comparison_details',
                              'native_values_unchanged')}
        failed = {'completed': False, 'exception_type': 'ValueError', 'reason_code': 'native_arm_failed'}
        return {**row, 'completed': False, 'reason_code': 'coverage_pair_incomplete',
                'extractions': {'A': dict(failed), 'B': dict(failed)},
                'native_vectors': {'completed': False, 'reason_code': 'no_native_outputs'}}

    # M5: native failure in both arms (PyRadiomics P3, slot 9).
    rewrite_lines(public/'pyradiomics'/'P3'/'cases.jsonl', by_slot(9, native_failure))
    # M6: started without record (PyRadiomics P4, slot 11).
    rewrite_lines(public/'pyradiomics'/'P4'/'cases.jsonl', lambda row: None if row['slot'] == 11 else row)
    # M7: an unstarted controller (MIRP P6).
    shutil.rmtree(public/'mirp'/'P6')
    # M8 and M9: SPV gate failure (slot 4) and SPV unit failure (slot 6).
    rewrite_lines(public/'spv'/'cases.jsonl', lambda row: {
        **row, 'spv_verdict': 'gate_failed', 'externalised_route_gate': {
            **row['externalised_route_gate'], 'passed': False, 'route_valid': False}} if row['slot'] == 4 else (
        {key: row[key] for key in ('slot', 'mode', 'input_id', 'source_kind', 'modality', 'engine', 'workflow',
                                   'collection', 'repeat', 'order', 'config_sha256')} | {
            'completed': False, 'reason_code': 'spv_unit_failed', 'exception_type': 'RuntimeError'}
        if row['slot'] == 6 else row))

    # M10: nonfinite and missing perturbed features (PyRadiomics P2, slot 3).
    def edit_vector(engine, perturbation, slot, change):
        path = private/'vectors'/engine/perturbation/f'{slot:05d}.json'
        payload = json.loads(path.read_text(encoding='utf-8'))
        change(payload)
        data = (json.dumps(payload, separators=(',', ':'))+'\n').encode('utf-8')
        path.write_bytes(data)
        rewrite_lines(public/engine/perturbation/'cases.jsonl', by_slot(slot, lambda row: {
            **row, 'native_vectors': {**row['native_vectors'], 'sha256': common.sha256_bytes(data)}}))

    def nonfinite_and_missing(payload):
        entries = payload['arms']['B']['entries']
        payload['arms']['B']['entries'] = [[key, {'nonfinite': 'nan'}] if key == 'original_firstorder_Mean' else
                                           [key, value] for key, value in entries
                                           if key != 'original_firstorder_Median']

    edit_vector('pyradiomics', 'P2', 3, nonfinite_and_missing)
    # A nonfinite spread value (E0b, PyRadiomics slot 0): the feature's IQR is not computable for that group.
    e0b_vector = ctx['e0b_vectors']/'pyradiomics'/'00000.json'
    payload = json.loads(e0b_vector.read_text(encoding='utf-8'))
    payload['arms']['B']['entries'] = [[key, {'nonfinite': 'nan'}] if key == 'original_glcm_Autocorrelation'
                                       else [key, value] for key, value in payload['arms']['B']['entries']]
    data = (json.dumps(payload, separators=(',', ':'))+'\n').encode('utf-8')
    e0b_vector.write_bytes(data)
    rewrite_lines(ctx['e0b_public']/'pyradiomics'/'cases.jsonl', by_slot(0, lambda row: {
        **row, 'native_vectors': {**row['native_vectors'], 'sha256': common.sha256_bytes(data)}}))
    # M11: vector hash mismatch (PyRadiomics P1b, slot 5).
    target = private/'vectors'/'pyradiomics'/'P1b'/'00005.json'
    target.write_bytes(target.read_bytes()+b' ')
    # M12: altered plan record.
    (public/'plan.json').write_bytes((public/'plan.json').read_bytes()+b'\n')
    # M13: changed loaded-input evidence (PyRadiomics P6, slot 2).
    rewrite_lines(public/'pyradiomics'/'P6'/'cases.jsonl', by_slot(2, lambda row: set_checkpoint(
        row, 'loaded_input', max_corner_error_mm=0.5)))
    # A frozen coverage violation on PyRadiomics slot 0, whose feature-input coverage is satisfied (slot 0 already
    # fails the P0 gate through the altered E0b vector; the changed frozen checkpoint is a second failed criterion).
    def feature_coverage(row):
        return next(item for item in row['report']['checkpoints'] if item['checkpoint'] == 'feature_input:original'
                    ).get('coverage') or {}

    frozen_slot0 = next(row for row in common.read_lines(ctx['frozen_coverage']/'pyradiomics'/'cases.jsonl')
                        if row['slot'] == 0)
    check(feature_coverage(frozen_slot0).get('status') == 'satisfied', 'frozen slot 0 has satisfied feature-input coverage')
    rewrite_lines(ctx['frozen_coverage']/'pyradiomics'/'cases.jsonl', by_slot(0, lambda row: set_checkpoint(
        row, 'feature_input:original', coverage={**feature_coverage(row), 'status': 'violated'})))

    def inactive(row):
        perturbation = copy.deepcopy(row['revision_perturbation'])
        perturbation['active'] = False
        for arm in perturbation['arms'].values():
            arm['active'] = False
            for call in arm['calls']:
                call.update(active=False, image_elements_changed=0, mask_elements_changed=0, geometry_fields_changed=[])
        return {**row, 'revision_perturbation': perturbation}

    # M15: a completed pair whose perturbation was observed to be inactive (MIRP P1b, slot 7).
    rewrite_lines(public/'mirp'/'P1b'/'cases.jsonl', by_slot(7, inactive))

    def failed_before_injection(row):
        row = native_failure(row)
        return {**row, 'revision_perturbation': {**row['revision_perturbation'], 'active': False, 'arms': {
            'A': {'active': False, 'calls': []}, 'B': {'active': False, 'calls': []}}}}

    # M16: both arms failed before the injection point recorded its call (MIRP P2, slot 8).
    rewrite_lines(public/'mirp'/'P2'/'cases.jsonl', by_slot(8, failed_before_injection))

    def timeout(row):
        keep = {key: row[key] for key in ('slot', 'mode', 'input_id', 'source_kind', 'modality', 'engine', 'workflow',
                                          'collection', 'repeat', 'order', 'config_sha256', 'worker_wall_seconds',
                                          'revision_worker_window')}
        return {**keep, 'completed': False, 'reason_code': 'worker_timeout'}

    # M17: a worker timeout, recorded by the controller without any worker record (PyRadiomics P1a, slot 7).
    rewrite_lines(public/'pyradiomics'/'P1a'/'cases.jsonl', by_slot(7, timeout))
    # M18: a P0 pair that timed out (PyRadiomics P0, slot 10): P0 gate status p0_failed.
    rewrite_lines(public/'pyradiomics'/'P0'/'cases.jsonl', by_slot(10, timeout))
    # M19: a P0 pair started without a record (MIRP P0, slot 5): P0 gate status p0_absent.
    rewrite_lines(public/'mirp'/'P0'/'cases.jsonl', lambda row: None if row['slot'] == 5 else row)
    # M21: a final ledger line cut short when its writer ended (MIRP P4, slot 11).
    truncate_last_line(public/'mirp'/'P4'/'cases.jsonl')
    # E0b: the altered E0b ledger (M10) no longer matches the SHA-256 of the gate record, and a rewritten gate record
    # no longer matches the SHA-256 recorded at launch: both refuse the analysis.
    refusals = []
    for step in ('ledger', 'gate'):
        if step == 'gate':
            new_gate = write_e0b_gate(ctx['e0b_public'])
        try:
            e5_analysis.analyse(ctx)
            refusals.append(False)
        except SystemExit:
            refusals.append(True)
    check(all(refusals) and new_gate != clean_ctx['e0b_gate_sha256'],
          'E0b inputs: a ledger that differs from the gate record, or a gate record that differs from the launch record, '
          'refuses the analysis')
    ctx['e0b_gate_sha256'] = new_gate

    result = e5_analysis.analyse(ctx)
    e5_analysis.write_outputs(ctx, result)
    rows = {(row['engine'], row['perturbation'], row['slot']): row for row in result['pairs']}
    gate = {(row['engine'], row['slot']): row for row in result['p0_gate']['slots']}
    negative = result['negative_results']
    cells_by_key = {(item['engine'], item['collection'], item['workflow'], item['perturbation']): item
                    for item in result['primary']['by_perturbation']}
    sensitivity = {(item['engine'], item['collection'], item['workflow'], item['perturbation']): item
                   for item in result['primary']['sensitivity_by_perturbation']}
    impact = {(entry['engine'], entry['perturbation'], entry['slot']): entry for entry in result['feature_impact']['per_pair']}
    check(result['integrity']['plan']['plan_sha256_equals_run_metadata'] is False,
          'M12: an altered plan record is reported by the integrity check')
    check([(item['engine'], item['perturbation'], item['slot'])
           for item in result['integrity']['pairs_whose_recorded_perturbation_or_partner_differs_from_plan']]
          == [('pyradiomics', 'P5', 9)], 'M14: a P5 record naming another partner than the plan is reported')
    check(not gate[('mirp', 1)]['gate_pass'] and gate[('mirp', 1)]['gate_status'] == 'not_reproduced'
          and 'native_output_digest_identical' in next(
              item['failed_criteria'] for item in negative['p0_hook_control_not_reproduced'] if item['engine'] == 'mirp'
              and item['slot'] == 1), 'M1: a P0 digest mismatch fails the P0 gate for that slot (not_reproduced), listed')
    failed_slot0 = next(item['failed_criteria'] for item in negative['p0_hook_control_not_reproduced']
                        if item['engine'] == 'pyradiomics' and item['slot'] == 0)
    check(not gate[('pyradiomics', 0)]['gate_pass'] and gate[('pyradiomics', 0)]['vectors']['arms_equal_e0b'] is False
          and {'checkpoint_fields_identical', 'full_record_identical_excluding_run_specific'} <= set(failed_slot0)
          and 'checkpoint_states_identical' not in failed_slot0,
          'P0 gate: stored vectors that differ from E0b fail the gate (E0b slot 0 altered); a changed frozen checkpoint '
          f'field (coverage only, state unchanged) fails the checkpoint-field and full-record criteria {failed_slot0}')
    check(gate[('pyradiomics', 10)]['gate_status'] == 'p0_failed' and gate[('pyradiomics', 10)]['p0_final_state']
          == 'timeout' and gate[('mirp', 5)]['gate_status'] == 'p0_absent'
          and gate[('mirp', 5)]['p0_final_state'] == 'started_without_record'
          and sorted((item['engine'], item['slot'], item['gate_status'])
                     for item in negative['p0_hook_control_failed_or_absent'])
          == [('mirp', 5, 'p0_absent'), ('pyradiomics', 10, 'p0_failed')]
          and sorted((item['engine'], item['slot']) for item in negative['p0_hook_control_not_reproduced'])
          == [('mirp', 1), ('pyradiomics', 0)],
          'M18 and M19: a P0 that timed out (p0_failed) and a P0 without a record (p0_absent) fail the gate and are listed '
          'apart from the P0 controls that completed but did not reproduce')
    check(all(result['p0_gate']['per_engine'][engine]['gate_status_text'] == '10/12'
              and result['p0_gate']['per_engine'][engine]['passed'] == 10 for engine in common.ENGINES)
          and all(cell['p0_gate_engine'] == '10/12' for cell in result['primary']['by_perturbation']),
          'P0 gate status per engine (10/12) printed on every T-E5.1 row')
    excluded = {(row['engine'], row['slot']) for row in result['pairs'] if not row['p0_gate_pass']}
    check(excluded == {('mirp', 1), ('mirp', 5), ('pyradiomics', 0), ('pyradiomics', 10)}
          and result['p0_gate']['passing'] == sorted([engine, slot] for engine in ('mirp', 'pyradiomics')
                                                     for slot in range(12) if (engine, slot) not in excluded),
          f'P0 gate: exactly the failing slots are excluded ({sorted(excluded)})')
    check(all(cells_by_key[('mirp', 'synthetic_heart', 'linear_1p5_mr', perturbation)]['excluded_p0_gate_failed'] == 1
              and cells_by_key[('mirp', 'synthetic_heart', 'cubic_2_mr', perturbation)]['excluded_p0_gate_failed'] == 1
              for perturbation in common.PERTURBATIONS['mirp'][1:])
          and all(cells_by_key[('pyradiomics', 'synthetic_heart', 'identity_mr', perturbation)]['excluded_p0_gate_failed']
                  == 1 and cells_by_key[('pyradiomics', 'synthetic_heart', 'identity_mr', perturbation)]['endpoint_pairs']
                  == 1 and cells_by_key[('pyradiomics', 'synthetic_lung', 'linear_1p5_ct', perturbation)]
                  ['excluded_p0_gate_failed'] == 1 for perturbation in common.PERTURBATIONS['pyradiomics'][1:])
          and all(row['excluded_p0_gate_failed'] == 1 for row in result['p7']['table']
                  if row['workflow'] in ('identity_mr', 'linear_1p5_ct')),
          'P0 gate: the pairs of slots without a reproduced P0 are excluded from every endpoint cell and counted')
    recompute_cells(result['primary']['by_perturbation'], result['pairs'], 'mutated run')
    recompute_cells(result['primary']['sensitivity_by_perturbation'], result['pairs'], 'mutated run, sensitivity view',
                    sensitivity=True)
    check(all(sensitivity[key]['excluded_p0_gate_failed'] == 0 and sensitivity[key]['endpoint_pairs']
              == cell['planned'] and sensitivity[key]['denominator'] >= cell['denominator']
              for key, cell in cells_by_key.items())
          and sensitivity[('pyradiomics', 'synthetic_lung', 'linear_1p5_ct', 'P1a')]['denominator'] == 2,
          'sensitivity view: the slots that failed the P0 gate enter the cross-tabulation')
    check(all(impact[('mirp', perturbation, 1)].get('not_evaluated') == 'p0_gate_failed_for_slot'
              for perturbation in ('P1a', 'P1b', 'P2', 'P3', 'P4', 'P5')),
          'M1: the perturbation pairs of a slot that fails the P0 gate are excluded from the feature impact')
    check(rows[('pyradiomics', 'P2', 9)]['int'] == 'S' and rows[('pyradiomics', 'P2', 9)]['p0_gate_pass'] and any(
        (item['engine'], item['perturbation'], item['slot']) == ('pyradiomics', 'P2', 9)
        for item in negative['active_perturbation_at_decidable_int_reported_satisfied'])
          and negative['counts']['active_perturbation_at_decidable_int_reported_satisfied'] == 1,
          'M2: a satisfied INT under an active perturbation is listed as a negative result')
    cell = cells_by_key[('pyradiomics', 'synthetic_lung', 'identity_ct', 'P2')]
    clean_cell = next(item for item in clean['primary']['by_perturbation'] if (item['engine'], item['workflow'],
                      item['perturbation']) == ('pyradiomics', 'identity_ct', 'P2'))
    check(clean_cell['int_counts']['V'] == 2 and clean_cell['detected_only_by_interception'] == 2
          and clean_cell['detected_only_by_interception_spv_s_i_u'] == 2
          and cell['int_counts']['S'] == 1 and cell['int_counts']['V'] == 1
          and cell['detected_only_by_interception'] == 1 and cell['proportion_detected_only_by_interception'] == 0.5
          and cell['detected_only_by_interception_spv_s_i_u'] == 0
          and cell['detected_only_by_interception_spv_without_verdict'] == 1 and cell['spv_counts']['F'] == 1,
          'M2 and M9: one pair moves from INT=V to INT=S; the other INT=V pair, whose SPV unit failed (F), counts in '
          'INT = V and SPV != V (headline 1/2) and in the no-verdict breakdown, not in the S/I/U breakdown')
    cell = cells_by_key[('pyradiomics', 'synthetic_heart', 'linear_1p5_mr', 'P2')]
    check(rows[('pyradiomics', 'P2', 4)]['spv'] == 'G' and rows[('pyradiomics', 'P2', 4)]['int'] == 'V'
          and cell['detected_only_by_interception'] == 2 and cell['proportion_detected_only_by_interception'] == 1.0
          and cell['detected_only_by_interception_spv_without_verdict'] == 1
          and cell['detected_only_by_interception_spv_s_i_u'] == 1,
          'M20: INT = V with SPV = G (route gate failed) counts in the headline and in the no-verdict breakdown')
    check(rows[('mirp', 'P3', 0)]['spv'] == 'V' and negative['counts']['spv_verdict_changed_under_perturbation'] == 1
          and any(item['checkpoint'] == common.MIRP_EXPORT_CHECKPOINT and item['slot'] == 0
                  for item in negative['spv_relevant_evidence_changed_under_perturbation']),
          'M3: a changed MIRP export state is listed as an SPV change')
    row = rows[('pyradiomics', 'P5', 6)]
    p5 = cells_by_key[('pyradiomics', 'synthetic_lung', 'identity_ct', 'P5')]
    check(row['final_state'] == 'not_constructible' and row['activity'] == 'not_constructible'
          and not row['in_denominator'] and row['not_constructible_reason'] == 'empty_placed_roi'
          and p5['not_constructible'] == 1 and p5['active'] == p5['denominator'] == 1 and p5['inactive'] == 0,
          'M4: a not_constructible pair has its own final state and leaves the denominator')
    row = rows[('pyradiomics', 'P3', 9)]
    p3 = cells_by_key[('pyradiomics', 'synthetic_lung', 'identity_ct', 'P3')]
    check(row['final_state'] == 'failed' and row['reason_code'] == 'coverage_pair_incomplete' and row['int'] == 'F'
          and row['activity'] == 'active' and p3['int_failed'] == 1 and p3['active'] == p3['denominator'] == 2
          and impact[('pyradiomics', 'P3', 9)]['not_evaluated'] == 'pair_not_completed',
          'M5: a native failure in both arms after the injection stays in the denominator as INT=F')
    row = rows[('pyradiomics', 'P4', 11)]
    p4 = cells_by_key[('pyradiomics', 'synthetic_lung', 'cubic_2_ct', 'P4')]
    check(row['final_state'] == 'started_without_record' and row['activity'] == 'unknown' and row['int'] == 'F'
          and row['activity_not_observed'] and row['in_denominator'] and p4['denominator'] == 2 and p4['active'] == 1
          and p4['activity_not_observed'] == 1 and p4['int_failed'] == 1 and p4['recorded_active_only']['pairs'] == 1,
          'M6: a pair started without a record is counted in its cell\'s denominator as INT=F (activity not observed)')
    row = rows[('mirp', 'P2', 8)]
    p2 = cells_by_key[('mirp', 'synthetic_lung', 'cubic_2_ct', 'P2')]
    check(row['final_state'] == 'failed' and row['activity'] == 'unknown' and row['activity_not_observed']
          and row['int'] == 'F' and p2['denominator'] == 2 and p2['active'] == 1 and p2['int_failed'] == 1
          and any((item['engine'], item['perturbation'], item['slot']) == ('mirp', 'P2', 8)
                  for item in result['pairs_activity_not_observed']),
          'M16: both arms failing before the injection call stay in the denominator as INT=F (activity not observed)')
    row = rows[('pyradiomics', 'P1a', 7)]
    p1a = cells_by_key[('pyradiomics', 'synthetic_lung', 'linear_1p5_ct', 'P1a')]
    check(row['final_state'] == 'timeout' and row['activity_not_observed'] and row['in_denominator']
          and p1a['denominator'] == 1 and p1a['active'] == 0 and p1a['int_failed'] == 1
          and p1a['proportion_detected_only_by_interception'] == 0.0 and p1a['int_decidability_rate'] is None,
          'M17: a worker timeout stays in the denominator as INT=F (headline 0/1; decidability not defined)')
    check(all(rows[('mirp', 'P6', slot)]['final_state'] == 'unstarted' and rows[('mirp', 'P6', slot)]['in_denominator']
              for slot in range(12)) and result['integrity']['controllers']['mirp_P6']['output_present'] is False
          and all(cell['active'] == 0 and cell['denominator'] == cell['endpoint_pairs'] == cell['int_failed']
                  and cell['recorded_active_only']['pairs'] == 0
                  for key, cell in cells_by_key.items() if key[0] == 'mirp' and key[3] == 'P6'),
          'M7: the pairs of a controller that never ran are unstarted and stay in their denominators as INT=F')
    row = rows[('mirp', 'P4', 11)]
    cell = cells_by_key[('mirp', 'synthetic_lung', 'cubic_2_ct', 'P4')]
    check(row['final_state'] == 'started_without_record' and row['activity_not_observed']
          and result['integrity']['ledgers']['mirp_P4']['first']['truncated_final_line'] is True
          and result['integrity']['ledgers']['mirp_P4']['first']['records'] == 11
          and cell['denominator'] == 2 and cell['active'] == 1,
          'M21: a final ledger line cut short is reported, and its pair is started_without_record in the denominator')
    row = rows[('mirp', 'P1b', 7)]
    cell = cells_by_key[('mirp', 'synthetic_lung', 'linear_1p5_ct', 'P1b')]
    table = next(item for item in result['feature_impact']['table'] if (item['engine'], item['collection'],
                 item['workflow'], item['perturbation']) == ('mirp', 'synthetic_lung', 'linear_1p5_ct', 'P1b'))
    check(row['activity'] == 'inactive' and not row['in_denominator'] and cell['inactive'] == 1
          and cell['active'] == cell['denominator'] == 1
          and impact[('mirp', 'P1b', 7)].get('features_evaluated') and impact[('mirp', 'P1b', 7)]['activity'] == 'inactive'
          and table['pairs_evaluated'] == 2 and table['pairs_evaluated_by_activity'] == {'active': 1, 'inactive': 1}
          and table['active_only']['pairs_evaluated'] == 1,
          'M15: an observed-inactive completed pair leaves the denominator but its feature impact is evaluated '
          '(activity kept; active-only summary apart)')
    check(all(rows[('pyradiomics', perturbation, 4)]['spv'] == 'G' for perturbation in common.PERTURBATIONS['pyradiomics'])
          and result['spv_consistency']['externalised_route_gate_passed'] == 7,
          'M8: an externalised-route gate failure gives SPV=G for every PyRadiomics pair of the slot')
    check(all(rows[('pyradiomics', perturbation, 6)]['spv'] == 'F' for perturbation in common.PERTURBATIONS['pyradiomics'])
          and next(unit for unit in result['spv_consistency']['units'] if unit['slot'] == 6)['final_state'] == 'failed',
          'M9: a failed SPV unit gives SPV=F for every PyRadiomics pair of the slot')
    entry = impact[('pyradiomics', 'P2', 3)]
    cases = {item['feature']: item['case'] for item in entry['listed']}
    clean_entry = next(item for item in clean['feature_impact']['per_pair'] if (item['engine'], item['perturbation'],
                       item['slot']) == ('pyradiomics', 'P2', 3))
    check(cases.get('original_firstorder_Mean') == 'nonfinite_or_non_numeric_perturbed'
          and cases.get('original_firstorder_Median') == 'missing_in_perturbed'
          and entry['excluded'].get('iqr_not_computable') == 1
          and entry['features_evaluated'] == clean_entry['features_evaluated']-1,
          'M10: nonfinite and missing perturbed features are counted above 0.10 IQR and listed; a nonfinite spread '
          'value removes the feature from the denominator')
    group = next(item for item in result['feature_impact']['spread_groups'] if (item['engine'], item['collection'],
                 item['workflow']) == ('pyradiomics', 'synthetic_heart', 'identity_mr'))
    check(group['iqr_not_computable'] == ['original_glcm_Autocorrelation'],
          'M10: the spread group lists the feature whose IQR is not computable')
    check(impact[('pyradiomics', 'P1b', 5)]['not_evaluated'] == 'perturbed_vectors_sha256_mismatch',
          'M11: a vector file that fails its hash check is not used')
    check(any(item['engine'] == 'pyradiomics' and item['perturbation'] == 'P6' and item['slot'] == 2
              and item['checkpoint'] == 'loaded_input'
              for item in negative['spv_relevant_evidence_changed_under_perturbation'])
          and rows[('pyradiomics', 'P6', 2)]['spv'] == clean_rows[('pyradiomics', 'P6', 2)]['spv'],
          'M13: changed loaded-input evidence under a perturbation is listed (the reused SPV verdict is unchanged)')
    evidence = {(item['row'], item['engine']): item for item in result['existing_evidence']}
    clean_evidence = {(item['row'], item['engine']): item for item in clean['existing_evidence']}
    check(evidence[(1, 'pyradiomics')]['count'] == clean_evidence[(1, 'pyradiomics')]['count']+1,
          'existing evidence 1: an injected frozen coverage violation is counted')
    check(common.path_free(tree_text(work/'mutated_output')), 'mutated analysis outputs are path-free')
    ignored = ('exact_feature_differences', 'p0_gate_pass')
    changed_controllers = {('mirp', 'P0'), ('pyradiomics', 'P2'), ('mirp', 'P3'), ('pyradiomics', 'P5'),
                           ('pyradiomics', 'P3'), ('pyradiomics', 'P4'), ('mirp', 'P6'), ('pyradiomics', 'P6')}
    changed_pairs = {('mirp', 'P1b', 7), ('mirp', 'P2', 8), ('pyradiomics', 'P1a', 7), ('pyradiomics', 'P0', 10),
                     ('mirp', 'P4', 11)}
    unchanged = [key for key, row in rows.items() if key[:2] not in changed_controllers and key not in changed_pairs
                 and key[2] not in (4, 6)
                 and {k: v for k, v in row.items() if not k.startswith('impact') and k not in ignored}
                 != {k: v for k, v in clean_rows[key].items() if not k.startswith('impact') and k not in ignored}]
    check(not unchanged, f'pairs outside the injected faults keep their clean summary ({len(unchanged)} differ)')
    dispatch_variants(work, ctx, e5_analysis)


def dispatch_variants(work, ctx, e5_analysis):
    """Existing-evidence row 2 reads the private dispatch-test record, whose nesting is not documented in the
    repository: the parser must find the two scenarios whether the subset is a list of entries naming the test
    (at the top or nested) or a mapping from the test name to its entries, with the source hashes keyed by path or
    by file name, at the top level or nested; a record without the entries or with a violated export is reported."""
    test = 'test_dispatch_observer_detects_input_fault_hidden_by_clean_export'
    base = json.loads(Path(ctx['dispatch_record']).read_text(encoding='utf-8'))
    scenarios = [entry for entry in base['recorded_paired_subset'] if entry['test'] == test]
    sources = base['source_sha256']
    variants = {
        'list_naming_the_test': (base, True),
        'nested_report_and_sources': ({'scope': 'synthetic', 'recorded_paired_subset': [
            {'name': f'tests/test_mirp.py::NativeMirpTests::{test}', 'scenario': {
                'modality': entry['modality'], 'new_spacing': entry['new_spacing']}, 'native_table_exact': True,
             'report': {'checkpoints': entry['checkpoints'], 'relationship_acceptance': False}} for entry in scenarios],
            'provenance': {'source_sha256': sources}}, True),
        'mapping_by_test_name': ({'recorded_paired_subset': {
            test: [{key: value for key, value in entry.items() if key != 'test'} for entry in scenarios],
            'test_other': [{'checkpoints': []}]}, 'source_sha256': {Path(name).name: value
                                                                    for name, value in sources.items()}}, True),
        'with_summary_entry': ({**base, 'recorded_paired_subset': base['recorded_paired_subset']+[
            {'test': test, 'outcome': 'ok', 'scenarios': 2}]}, True),
        'no_dispatch_entries': ({'recorded_paired_subset': [{'test': 'test_other', 'checkpoints': []}],
                                 'source_sha256': sources}, False),
        'violated_export': ({**base, 'recorded_paired_subset': [
            {**entry, 'checkpoints': [dict(item, status='violated') if 'export' in item['checkpoint'] else item
                                      for item in entry['checkpoints']]} for entry in scenarios]}, False)}
    for name, (record, complete) in variants.items():
        path = Path(work)/f'dispatch_{name}.json'
        path.write_text(json.dumps(record), encoding='utf-8')
        variant = {**ctx, 'dispatch_record': path, 'dispatch_record_sha256': common.sha256_file(path)}
        frozen_rows, _ = e5_analysis.frozen_references(variant)
        row = next(item for item in e5_analysis.existing_evidence(variant, frozen_rows) if item['row'] == 2)
        found = (row['scenarios_found'] == 2 and row['violating_intensity_voxels'] == [1287, 990]
                 and row['counts_equal_expected'] is True and row['all_feature_inputs_violated']
                 and row['sha256_verified'] and all(row['recorded_sources_equal_evaluated_files'].values()))
        if complete:
            check(found and row['all_exports_satisfied'] and row['all_tables_exact']
                  and row['entries_naming_the_test'] == (3 if name == 'with_summary_entry' else 2),
                  f'existing evidence 2, record variant {name}: both scenarios, counts, states and source hashes found '
                  f"({row['entries_naming_the_test']} entries name the test)")
        elif name == 'no_dispatch_entries':
            check(row['scenarios_found'] == 0 and row['counts_equal_expected'] is False
                  and not row['all_feature_inputs_violated'] and not row['all_exports_satisfied'],
                  'existing evidence 2: a record without dispatch entries is reported as such (0 scenarios)')
        else:
            check(found and row['all_exports_satisfied'] is False,
                  'existing evidence 2: a violated export in the record is reported (exports not all satisfied)')


# ---------------------------------------------------------------- main

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--group', help='comma-separated subset of: '+', '.join(GROUPS)+', or all')
    parser.add_argument('--roots', type=Path)
    parser.add_argument('--scratch', type=Path)
    parser.add_argument('--from-launcher', type=Path, help='state.json of an earlier launcher group')
    parser.add_argument('--make-inputs', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.make_inputs is not None:
        print(json.dumps(make_inputs(args.make_inputs)))
        return
    if args.scratch is None or args.group is None:
        raise SystemExit('Specify --group and a private --scratch folder.')
    scratch = args.scratch.resolve()
    if scratch == ROOT or ROOT in scratch.parents:
        raise SystemExit('Use a scratch folder outside the repository.')
    scratch.mkdir(parents=True, exist_ok=True)
    selected = list(GROUPS) if args.group == 'all' else args.group.split(',')
    if set(selected)-set(GROUPS):
        raise SystemExit('Unknown self-test group.')
    roots = json.loads(args.roots.read_text(encoding='utf-8')) if args.roots else None
    state = {}
    if args.from_launcher is not None:
        state['launcher'] = json.loads(args.from_launcher.read_text(encoding='utf-8'))
    started = time.perf_counter()
    print(f'E5 self-test: groups {selected}, Python {sys.version.split()[0]}', flush=True)
    tests = {'common': group_common, 'spv': group_spv, 'launcher': group_launcher, 'analysis': group_analysis}
    for group in selected:
        print(f'== {group}', flush=True)
        if group == 'spv' and args.group == 'all':
            if roots is None:
                raise SystemExit('The spv group of --group all runs in ENV_PYR; supply --roots.')
            process = subprocess.run([roots['environments']['ENV_PYR'], '-I', '-B', '-X', 'utf8', str(Path(__file__)),
                                      '--group', 'spv', '--scratch', str(scratch)], env=run_e5.child_environment())
            check(process.returncode == 0, 'spv group passed in ENV_PYR')
            continue
        if group in ('launcher', 'analysis') and roots is None:
            raise SystemExit(f'The {group} group needs --roots for the engine interpreters.')
        tests[group](scratch, state, roots)
    no_cache_in_repository()
    print(f'SELFTEST PASSED (groups {", ".join(selected)}; {time.perf_counter()-started:.0f} s); private outputs '
          f'kept in the scratch folder', flush=True)


if __name__ == '__main__':
    main()
