"""E6b analysis (REVISION_PROTOCOL.md Section 11.2): control gates, endpoints, T-E6.2 and F-E6; run in ENV_TOOLS.

    python -I -B -X utf8 scripts/revision_2026_12/analysis/e6b_analysis.py --roots <REVPRIV/roots.json>
    (self-test outputs: add --selftest-root <REVPRIV/selftest/...>)
    [--attempt first|technical_retry_<n>]  the attempt analysed (default first; Section 1.5 item 2)
    [--launcher-terminated]  only for a run whose launcher died before writing summary.json and run_record.json
                             (an attempt closed out with run_e6b.py --close-out has both and takes no flag)
    [--deviation-recorded]   only if the analysis code differs from the SHA-256 in the plan and the change is
                             recorded in protocol/revision_2026-12/DEVIATIONS.md (Sections 0.4 and 1.4)

Attempts (Section 1.5 item 2). The first attempt lies in results/revision_2026_12/E6b/ and REVPRIV/E6b/, technical
retry n in results/revision_2026_12/E6b_technical_retry_<n>/ and REVPRIV/E6b_technical_retry_<n>/ (self-test:
<root>/public and <root>/private, <root>/public_technical_retry_<n> and <root>/private_technical_retry_<n>). The
analysis reads the records of the attempt chosen with --attempt, writes into that attempt's analysis/ and
analysis_private/ folders, and checks the analysis code against the plan of that attempt. An attempt closed out by
run_e6b.py --close-out is analysed like any other run: its run record is accepted with closed_out true in place of
a finish time. If the close-out wrote summary.json from the ledgers (the launcher was terminated before its summary),
the final-state counts and the state and reason code of every unit in the summary (final_states_by_unit,
units_without_ledger_line) must equal those derived from its ledgers, and a last ledger line cut short by the
termination is not used, as in the close-out. If the launcher wrote summary.json and was terminated before its run
record, the close-out's run record must name the launcher as the summary's writer, hold the summary's SHA-256 and
repeat its interruption, stop and final states. For a technical retry the analysis also reads the first attempt:
its records are checked as those of the analysed attempt, and its plan.json, summary.json and run_record.json (and
those of every earlier retry) must have the SHA-256 values the retry recorded at its launch. The analysis then
checks the plan identity itself on the two hash-checked plans: every field of plan.json equal except the
code_sha256 entries of the files the workers do not run (run_e6b.py and analysis/e6b_analysis.py, same files
listed), the private plans equal except for the fields that name an attempt's own folders, the plan comparison of
the retry's run metadata equal to that of its run record with identical_inputs_worker_code_and_configuration true,
and, if run_e6b.py differs, the launcher run path recorded identical at the retry's launch; a code file that
differs between the attempts is a deviation, so DEVIATIONS.md must differ from its SHA-256 at the start of the first
attempt. It then writes reproducibility.json and reproducibility_by_unit.csv: every unit completed in both attempts,
compared on its RadAccord verdict, export digests (constructed input, exported file, affine and array, mapped mask),
source-array digests, PyRadiomics feature-vector digest and feature values (bitwise, from the private vectors that
pass their checks; differing values and names present in one vector only are listed), Dice and centroid shift, with
the counts of identical and different units and every difference listed; every unit with an outcome (completed,
failed, timeout or not constructible) in both attempts whose final state or reason code differs (status
state_differs); and every planned unit with its state in both attempts (outcome in both, in one only, in neither).
analysis.json, the T-E6.2 footnote, the F-E6 caption and reproducibility.json state that each earlier attempt was
interrupted (with its stop reason, every final state and, if closed out, the close-out reason), was closed out from
its ledgers if its launcher was terminated before its summary, and is retained unchanged and reported; that the
endpoints come from the technical retry (and, if that retry was itself interrupted, that it was); the code files
that differ; and the reproducibility counts, including units whose state differs and units with an outcome in one
attempt only.

Refusals, before any output is written: the analysis interpreter must equal ENV_TOOLS of the freeze, with
the revision freeze record and the evaluated checker files frozen and radaccord imported from this
repository; the attempt must exist (run_metadata.json); e6b_analysis.py and e6b_common.py must have the
SHA-256 recorded in the plan of the analysed attempt before its first worker (unless --deviation-recorded);
plan.json and plan_private.json must have the SHA-256 of run_metadata.json; cases.jsonl and
attempt_starts.jsonl must have the SHA-256 recorded in summary.json and run_record.json, which must both exist
(a run still in progress, or a launcher killed before writing them and not closed out, is analysed only with
--launcher-terminated, which is recorded); every ledger and attempt unit is planned once; the close-out records
must agree with the ledgers as above; for a technical retry, the first attempt must pass the same checks (without
--launcher-terminated), the plan.json, summary.json and run_record.json of the first attempt and of every earlier
retry must have the SHA-256 values the retry recorded at its launch, the plan identity must hold and DEVIATIONS.md
must record a code change as above; and a close-out or technical-retry reason must not name this host, an e-mail
address or a backslash path. Outputs are written into a temporary sibling folder and renamed into place at the end,
so a failure leaves a retained partial folder and blocks nothing.

Inputs: the public E6b records (plan, run metadata, attempt starts, ledger, summary, run record) and the
private worker records and feature vectors, each checked against the SHA-256 held in the public ledger;
every feature vector is also checked against its evidence digest (radaccord.evidence.feature_digest,
imported from this repository). A record that is missing or fails its check is reported as unavailable,
never as a difference.

Final states: each planned unit keeps its ledger state; a unit with an attempt start but no ledger line
is started_without_record, a unit with neither is unstarted (Section 1.5 item 1).

Gates (gate failures are reported and their units are not analysed):
  * 2.4.2 control, per source and case: the 2.4.2 export completed; its exported array equals the source
    array bitwise and its mapped mask equals the source mask exactly (compared by the worker); its features
    equal those of (source image, source mask) bitwise, with identical NaN positions and identical feature
    names. A failure excludes the 2.4.2 unit and the 2.4.1 unit of that source and case, which has no valid
    reference.
  * 2.4.1 at 0 degrees, per source: both 0-degree exports completed with identical exported arrays,
    exported affines and mapped masks, and bitwise equal features. A failure excludes every 2.4.1 unit of
    that source, because its axis-aligned control did not hold.
  * Construction check, per source and case: both versions exported the same constructed input (decoded
    arrays and affine). It is reported; a failure excludes the 2.4.1 unit.
Endpoints, over units that are not excluded:
  * RadAccord verdict and corner error (verification status and max_corner_error_mm) of each export whose
    MIRP stage completed; an exception raised by verify_operation is counted separately ('raised'), never
    as a verdict;
  * Dice between the mapped and source masks and the ROI-centroid shift (mm) of each export whose mask
    mapping completed, also when the extraction then failed (for example on an empty mapped ROI);
  * per feature r = |f(2.4.1) - f(2.4.2)| / IQR_f, with IQR_f over the sources at 0 degrees (2.4.2 exports
    passing their control), numpy.percentile(method="linear"). IEEE arithmetic is kept: IQR_f = 0 gives
    r = inf for a positive difference and NaN for a zero difference; NaN is kept and counted, never imputed;
  * per source and case, the fraction of features with r >= 0.10 among the features whose r is not NaN
    (r = inf counts as reaching), summarised per case as the median (range) over sources.
Pairs (2.4.1 versus 2.4.2 of one source and case) are also described by what the exports show: whether
MIRP 2.4.1 wrote the same affine as 2.4.2 (bitwise), whether its affine was displaced (corner error of the
2.4.1 export against the declared affine > position_atol_mm = 1e-4 mm), whether both have features, and
how many feature values changed with a ratio that cannot be classified (bitwise different, r = NaN, the
difference not zero: for example a feature finite in one version and NaN in the other). T-E6.2 and the F-E6
caption give, per obliquity, how many compared pairs had a displaced 2.4.1 affine and how many identical
affines, so that a flat dose-response is explained by the observed exports; the transposition of the
direction matrix by MIRP 2.4.1 is reported only as an interpretation, next to these observations.
Negative result (Section 11.2): the wording "the displaced affine did not propagate to features in this
construction" is used only if no feature reaches 0.10 IQR in any analysed pair, at least one analysed pair
has a displaced 2.4.1 affine, every pair not excluded by a gate has features in both versions, and no
feature changed with an unclassifiable ratio. Otherwise the negative result is reported as not evaluable,
with its reasons and counts. Values are rounded only in the presentation files.

Public, path-free outputs in results/revision_2026_12/E6b/analysis/ (a technical retry: in
results/revision_2026_12/E6b_technical_retry_<n>/analysis/): analysis.json, T-E6.2.csv/.json/.md,
per_unit_endpoints.csv, fraction_by_source_and_case.csv, feature_ratios_by_case.csv, F-E6.pdf/.png/.tif
and F-E6_caption.txt (its first sentence is the label, continued as Section 0.2 allows); for a technical retry
also reproducibility.json and reproducibility_by_unit.csv. Private: REVPRIV/E6b/analysis_private/
analysis_private.json (IQR values, per-feature differences and ratios; for a technical retry also the feature
values that differ between the attempts), in REVPRIV/E6b_technical_retry_<n>/ for a retry.
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import argparse  # noqa: E402
import csv  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
from pathlib import Path  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import struct  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

HERE = Path(__file__).resolve().parent
CODE = HERE.parent
ROOT = CODE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(CODE))
import e6b_common as common  # noqa: E402
from preflight import harness_constants  # noqa: E402

CASE_LABELS = {'z00': '0°', 'z02': '2°', 'z05': '5°', 'z10': '10°', 'z20': '20°', 'xyz': 'xyz'}
VERSIONS = [version for version, _ in common.VERSIONS]
STATUSES = ('satisfied', 'violated', 'indeterminate', 'unavailable')
ENVIRONMENT_CHECKS = ('inventory_equal_to_freeze', 'revision_freeze_sha256_frozen', 'evaluated_checker_files_frozen',
                      'radaccord_imported_from_repository')
DEVIATIONS = 'protocol/revision_2026-12/DEVIATIONS.md'
REASON_TEXT = {'no_pair_analysed': 'no pair analysed',
               'no_analysed_pair_with_displaced_2_4_1_affine': 'no analysed pair with a displaced MIRP 2.4.1 affine',
               'pairs_without_features': 'pairs without features',
               'feature_changes_with_unclassifiable_ratio': 'feature changes with an unclassifiable ratio'}
STOP_TEXT = {'run_stopped_identity_mismatch': 'stopped on a worker identity mismatch',
             'run_stopped_run_inputs_changed': 'stopped because a run code or plan file changed',
             'launcher_interrupted': 'interrupted by the operator', 'launcher_exception': 'stopped by a launcher error',
             'launcher_terminated': 'the launcher was terminated without writing its summary'}
RETRY_LABEL = re.compile(r'technical_retry_([1-9][0-9]*)')
LAUNCHER_FILE = f'{common.CODE_DIRECTORY}/run_e6b.py'
# Section 1.5 item 2: the code files a technical retry may change, since the workers run neither (as in run_e6b.py).
NOT_RUN_BY_WORKERS = tuple(sorted((set(common.RUN_CODE_FILES) | set(common.ANALYSIS_CODE_FILES))
                                  - (set(common.RUN_CODE_FILES) - {LAUNCHER_FILE})))
OUTCOME_STATES = ('completed', 'failed', 'timeout', 'not_constructible')
STATE_WORDS = (('completed', 'completed'), ('failed', 'failed'), ('timeout', 'timeout'),
               ('not_constructible', 'not constructible'), ('started_without_record', 'started without record'),
               ('unstarted', 'unstarted'), ('not_attempted', 'not attempted'))
EMAIL = re.compile(r'\b[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}\b')
CONSTRUCTION_DIGESTS = ('constructed_image_sha256', 'independent_mask_sha256', 'constructed_image_content_sha256',
                        'constructed_affine_sha256', 'constructed_affine_read_sha256', 'independent_mask_content_sha256')
EXPORT_DIGESTS = ('exported_sha256', 'exported_affine_sha256', 'exported_content_sha256')
ARRAY_DIGESTS = ('exported_array_sha256', 'mapped_mask_array_sha256')
REPRODUCIBILITY_FIELDS = ('state', 'verdict', 'export_digests', 'source_array_digests', 'feature_vector_digest',
                          'feature_values', 'dice', 'centroid_shift_mm')


def now():
    return datetime.now(timezone.utc).isoformat()


def load_jsonl(path):
    path = Path(path)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def load_ledger(path):
    """The JSON lines of a ledger; a last line cut short when a launcher was terminated is not used and is counted, as
    by run_e6b.py --close-out. A damaged line other than the last refuses."""
    path = Path(path)
    if not path.is_file():
        return [], 0
    lines = path.read_text(encoding='utf-8').splitlines()
    rows, damaged = [], 0
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            if index != len(lines)-1:
                raise SystemExit(f'{path.name}: a line other than the last does not parse; nothing was written.')
            damaged += 1
    return rows, damaged


def attempt_label(text):
    """'first' or 'technical_retry_<n>' (n >= 1, without a leading zero)."""
    if text == 'first' or (isinstance(text, str) and RETRY_LABEL.fullmatch(text)):
        return text
    raise SystemExit(f'Unknown E6b attempt {text!r}; use first or technical_retry_<n>.')


def attempt_order(label):
    return 0 if label == 'first' else int(RETRY_LABEL.fullmatch(label).group(1))


def attempt_name(label):
    return 'the first attempt' if label == 'first' else f'technical retry {attempt_order(label)}'


def attempt_folders(roots, label, selftest_root=None):
    """(public folder, private folder) of an attempt, as run_e6b.attempt_folders."""
    suffix = '' if attempt_label(label) == 'first' else '_'+label
    if selftest_root is not None:
        return Path(selftest_root)/f'public{suffix}', Path(selftest_root)/f'private{suffix}'
    return ROOT/'results'/'revision_2026_12'/f'{common.EXPERIMENT}{suffix}', \
        Path(roots['roots']['REVPRIV'])/f'{common.EXPERIMENT}{suffix}'


def read_json_or_none(path):
    path = Path(path)
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def sha256_or_none(path):
    path = Path(path)
    return common.sha256_file(path) if path.is_file() else None


def names_host(text):
    """True if the text names this host (platform.node()) as a whole token, in any case (as run_e6b.names_host)."""
    host = platform.node()
    return bool(host) and re.search(r'(?<![A-Za-z0-9-])'+re.escape(host)+r'(?![A-Za-z0-9-])', text or '', re.I) is not None


def environment_record():
    """The analysis interpreter against the ENV_TOOLS inventory of the freeze; radaccord from this repository."""
    constants = harness_constants()
    freeze_path = ROOT/'protocol'/'revision_2026-12'/'revision_freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    files = freeze['evaluated_checker_files_in_CLONE']['files_sha256']
    package = {f'radaccord/{path.name}' for path in (ROOT/'radaccord').glob('*.py')}
    with tempfile.TemporaryDirectory(prefix='radaccord_inventory_') as cwd:
        process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-c', constants['INVENTORY_PROBE']],
                                 cwd=cwd, check=True, capture_output=True, text=True, encoding='utf-8')
    inventory = json.loads(process.stdout)
    expected = freeze['environment_inventories_at_freeze'][common.ANALYSIS_ENVIRONMENT]
    import radaccord
    radaccord_path = Path(radaccord.__file__).resolve()
    return {'environment': common.ANALYSIS_ENVIRONMENT, 'python': inventory['python'],
            'inventory_sha256': inventory['inventory_sha256'],
            'inventory_equal_to_freeze': inventory['python'] == expected['python']
            and inventory['inventory_sha256'] == expected['inventory_sha256'],
            'revision_freeze_sha256_frozen': common.sha256_file(freeze_path) == constants['REVISION_FREEZE_SHA256'],
            'evaluated_checker_files_frozen': package <= files.keys() and all(
                common.sha256_file(ROOT/relative) == value for relative, value in files.items()),
            'radaccord_imported_from_repository': ROOT in radaccord_path.parents}


def git_state():
    def git(*arguments):
        return subprocess.run(['git', '-C', str(ROOT), *arguments], capture_output=True, text=True,
                              encoding='utf-8', check=True).stdout.strip()
    script = Path(__file__).resolve().relative_to(ROOT).as_posix()
    return {'head': git('rev-parse', 'HEAD'), 'analysis_script': script,
            'analysis_script_committed_unchanged': git('status', '--porcelain', '--', script) == ''}


def bits(value):
    value = float(value)
    return 'nan' if math.isnan(value) else struct.pack('<d', value).hex()


def compare_features(left, right):
    """Bitwise equality of two feature vectors (Section 12), NaN positions identical, same names."""
    if left is None or right is None:
        return None
    differing = sorted(key for key in left.keys() & right.keys() if bits(left[key]) != bits(right[key]))
    unmatched = sorted(left.keys() ^ right.keys())
    return {'names_equal': not unmatched, 'n_differing': len(differing), 'n_unmatched_names': len(unmatched),
            'equal': not unmatched and not differing, 'differing_features': differing}


def summary(values):
    """Median (numpy.percentile, linear) and range of the finite values; counts of the rest."""
    import numpy as np
    finite = [float(value) for value in values if value is not None and math.isfinite(float(value))]
    record = {'n': len(finite), 'n_missing_or_nonfinite': len(values)-len(finite)}
    if finite:
        record.update(median=float(np.percentile(finite, 50, method='linear')), minimum=min(finite),
                      maximum=max(finite))
    else:
        record.update(median=None, minimum=None, maximum=None)
    return record


class Run:
    """The public and private E6b records of one launcher run, with every file hash-checked before use."""

    def __init__(self, public_base, private_base, launcher_terminated=False, attempt='first'):
        from radaccord.evidence import feature_digest
        self.feature_digest = feature_digest
        self.public_base, self.private_base, self.attempt = public_base, private_base, attempt
        self.metadata = json.loads((public_base/'run_metadata.json').read_text(encoding='utf-8'))
        plan_bytes = (public_base/'plan.json').read_bytes()
        private_bytes = (private_base/'plan_private.json').read_bytes()
        self.checks = {'plan_sha256_equals_run_metadata': common.sha256_bytes(plan_bytes) == self.metadata['plan_sha256'],
                       'private_plan_sha256_equals_run_metadata':
                           common.sha256_bytes(private_bytes) == self.metadata['plan_private_sha256'],
                       # A first attempt launched before attempts were labelled carries no label.
                       'attempt_equals_run_metadata': self.metadata.get('attempt', 'first') == attempt}
        self.plan, self.private_plan = json.loads(plan_bytes), json.loads(private_bytes)
        self.ledger_rows, damaged_rows = load_ledger(public_base/'cases.jsonl')
        self.attempts, damaged_starts = load_ledger(public_base/'attempt_starts.jsonl')
        self.damaged_last_lines = {'cases.jsonl': damaged_rows, 'attempt_starts.jsonl': damaged_starts}
        self.ledger = {row['unit']: row for row in self.ledger_rows}
        planned = {unit['unit'] for unit in self.plan['units']}
        attempted = [row['unit'] for row in self.attempts]
        self.checks['ledger_units_planned_once'] = len(self.ledger) == len(self.ledger_rows) and set(self.ledger) <= planned
        self.checks['attempt_units_planned_once'] = len(set(attempted)) == len(attempted) and set(attempted) <= planned
        self.hashes = {'cases_sha256': sha256_or_none(public_base/'cases.jsonl'),
                       'attempt_starts_sha256': sha256_or_none(public_base/'attempt_starts.jsonl'),
                       'summary_sha256': sha256_or_none(public_base/'summary.json'),
                       'run_record_sha256': sha256_or_none(public_base/'run_record.json')}
        self.summary = read_json_or_none(public_base/'summary.json')
        self.run_record = read_json_or_none(public_base/'run_record.json')
        self.states = common.derive_final_states(self.plan['units'], set(attempted), self.ledger)
        counts = {state: sum(value[0] == state for value in self.states.values()) for state in common.STATES}
        if self.summary is not None:
            self.checks['cases_sha256_equals_summary'] = self.hashes['cases_sha256'] == self.summary.get('cases_sha256')
            self.checks['attempt_starts_sha256_equals_summary'] = \
                self.hashes['attempt_starts_sha256'] == self.summary.get('attempt_starts_sha256')
            recorded = self.summary.get('damaged_last_ledger_lines') or {}
            self.checks['damaged_last_ledger_lines_as_in_summary'] = all(
                recorded.get(name, 0) == value for name, value in self.damaged_last_lines.items())
        self.closed_out = (self.summary or {}).get('closed_out') is True or (self.run_record or {}).get('closed_out') is True
        # Who wrote summary.json: the launcher, or the close-out after the launcher was terminated before writing it.
        self.summary_written_by = None if self.summary is None else \
            ('close-out' if self.summary.get('closed_out') is True else 'launcher')
        if self.run_record is not None:
            # A launcher writes its finish time; a close-out (run_e6b.py --close-out) writes closed_out instead.
            self.checks['run_record_started_and_finished'] = self.run_record.get('started') is True and (
                bool(self.run_record.get('finished_utc'))
                or (self.run_record.get('closed_out') is True and bool(self.run_record.get('close_out_utc'))))
            self.checks['run_record_plan_sha256_equal_run_metadata'] = \
                (self.run_record.get('plan_sha256'), self.run_record.get('plan_private_sha256')) == \
                (self.metadata['plan_sha256'], self.metadata['plan_private_sha256'])
            self.checks['run_record_ledger_sha256_equal_files'] = \
                (self.run_record.get('cases_sha256'), self.run_record.get('attempt_starts_sha256')) == \
                (self.hashes['cases_sha256'], self.hashes['attempt_starts_sha256'])
        complete = self.summary is not None and self.run_record is not None
        if self.closed_out and self.summary_written_by == 'launcher':
            # The launcher wrote its summary and was terminated before its run record, which the close-out wrote.
            self.checks['closed_out_run_record_of_the_launcher_summary'] = complete and \
                self.run_record.get('closed_out') is True and bool(self.run_record.get('close_out_utc')) and \
                self.run_record.get('summary_written_by') == 'launcher' and \
                self.run_record.get('summary_sha256') == self.hashes['summary_sha256'] and \
                all(self.run_record.get(key) == self.summary.get(key) for key in ('interrupted', 'stop', 'final_states'))
            self.checks['closed_out_final_states_equal_ledgers'] = complete and \
                self.summary.get('final_states') == counts == self.run_record.get('final_states')
        elif self.closed_out:
            self.checks['closed_out_in_summary_and_run_record'] = complete and \
                self.summary.get('closed_out') is True and self.run_record.get('closed_out') is True and \
                self.run_record.get('summary_written_by', 'close-out') == 'close-out' and \
                self.summary.get('close_out_utc') == self.run_record.get('close_out_utc') and \
                self.summary.get('interrupted') is True and self.run_record.get('interrupted') is True
            # Counts and every unit's state, as the close-out derived them from the same ledgers.
            by_unit = (self.summary or {}).get('final_states_by_unit') or {}
            without = [entry.get('unit') for entry in (self.summary or {}).get('units_without_ledger_line') or []]
            self.checks['closed_out_final_states_equal_ledgers'] = complete and \
                self.summary.get('final_states') == counts == self.run_record.get('final_states') and \
                {name: (entry.get('final_state'), entry.get('reason_code')) for name, entry in by_unit.items()} == \
                self.states and without == [unit['unit'] for unit in self.plan['units'] if unit['unit'] not in self.ledger]
        if complete and launcher_terminated:
            raise SystemExit('--launcher-terminated applies only to a run without summary.json and run_record.json.')
        if not complete and not launcher_terminated:
            raise SystemExit('summary.json or run_record.json is missing: the launcher is still running or was '
                             'terminated. A terminated run is closed out with run_e6b.py --close-out, or analysed '
                             'with --launcher-terminated.')
        if not all(self.checks.values()):
            raise SystemExit(f'The E6b records are not consistent with their run metadata and summary: {self.checks}')
        self.launcher_terminated = not complete
        self.run_state = {'launcher_terminated_without_summary': self.launcher_terminated,
                          'summary_present': self.summary is not None, 'run_record_present': self.run_record is not None,
                          'interrupted': None if self.summary is None else self.summary.get('interrupted'),
                          'stop': None if self.summary is None else self.summary.get('stop'),
                          'code_and_plan_unchanged_during_run':
                              None if self.summary is None else self.summary.get('code_and_plan_unchanged_during_run'),
                          'attempt': attempt, 'closed_out': self.closed_out,
                          'summary_written_by': self.summary_written_by,
                          'close_out_utc': (self.run_record or self.summary or {}).get('close_out_utc'),
                          'close_out_reason': (self.run_record or self.summary or {}).get('close_out_reason'),
                          'damaged_last_ledger_lines': self.damaged_last_lines}
        self.problems = []
        self.info = {unit['unit']: self.load_unit(unit) for unit in self.plan['units']}

    def analysis_code(self):
        """Section 1.4: the analysis code now against the SHA-256 recorded in the plan before the first worker."""
        recorded = self.plan.get('code_sha256') or {}
        files = {relative: {'now': common.sha256_file(ROOT/relative), 'recorded_in_plan': recorded.get(relative)}
                 for relative in common.ANALYSIS_CODE_FILES}
        return {'files': files, 'equal_to_run': all(value['now'] == value['recorded_in_plan'] for value in files.values())}

    def load_unit(self, unit):
        state, reason = self.states[unit['unit']]
        row = self.ledger.get(unit['unit'])
        directory = Path(self.private_plan['units'][unit['unit']]['unit_dir'])
        records = {}
        for stage in unit['stages']:
            entry = (row or {}).get('stages', {}).get(stage) or {}
            records[stage] = None
            if entry.get('record_sha256'):
                path = directory/common.STAGE_RECORDS[stage]
                data = path.read_bytes() if path.is_file() else b''
                if common.sha256_bytes(data) != entry['record_sha256']:
                    self.problems.append({'unit': unit['unit'], 'stage': stage, 'problem': 'record_sha256_mismatch'})
                else:
                    records[stage] = json.loads(data.decode('utf-8'))
        pyradiomics = records.get('pyradiomics_mapped') or records.get('pyradiomics_source')
        features = self.load_features(unit['unit'], pyradiomics, directory)
        return {'unit': unit, 'state': state, 'reason': reason, 'mirp': records.get('mirp_export'),
                'pyr': pyradiomics, 'features': features}

    def load_features(self, name, record, directory):
        information = (record or {}).get('features')
        if not information:
            return None
        path = directory/information['file']
        data = path.read_bytes() if path.is_file() else b''
        if common.sha256_bytes(data) != information['sha256']:
            self.problems.append({'unit': name, 'problem': 'vector_sha256_mismatch'})
            return None
        payload = json.loads(data.decode('utf-8'))
        values = {key: common.restore(value) for key, value in payload['features']['entries']}
        if self.feature_digest(values) != information['digest']:
            self.problems.append({'unit': name, 'problem': 'vector_digest_mismatch'})
            return None
        return {key: float(value) for key, value in values.items()}


def private_plan_identity(private_plan):
    """What the private plans of two attempts share: everything except the fields that name an attempt's own folders
    (units.*.unit_dir, public_plan_path), the hash of its own public plan and the code_sha256 entries of the files the
    workers do not run (as run_e6b.private_plan_identity)."""
    view = {key: value for key, value in private_plan.items()
            if key not in ('public_plan_path', 'public_plan_sha256', 'code_sha256', 'units')}
    view['code_sha256'] = {relative: value for relative, value in (private_plan.get('code_sha256') or {}).items()
                           if relative not in NOT_RUN_BY_WORKERS}
    view['units'] = {name: {key: value for key, value in unit.items() if key != 'unit_dir'}
                     for name, unit in (private_plan.get('units') or {}).items()}
    return view


def plan_identity(first, run):
    """Section 1.5 item 2, checked by the analysis on the two hash-checked plans: the plan fields, the code files and the
    private-plan fields that differ between the first attempt and a technical retry. Only the code_sha256 entries of
    the files the workers do not run (NOT_RUN_BY_WORKERS) may differ, with the same files listed."""
    fields = sorted(key for key in set(first.plan) | set(run.plan) if key != 'code_sha256' and (
        key not in first.plan or key not in run.plan
        or common.canonical_json(first.plan[key]) != common.canonical_json(run.plan[key])))
    first_code, run_code = first.plan.get('code_sha256') or {}, run.plan.get('code_sha256') or {}
    code = sorted(relative for relative in set(first_code) | set(run_code) if first_code.get(relative) != run_code.get(relative))
    if set(first_code) != set(run_code):
        fields.append('code_sha256 (files listed)')
    left, right = private_plan_identity(first.private_plan), private_plan_identity(run.private_plan)
    private = sorted(key for key in set(left) | set(right)
                     if common.canonical_json(left.get(key)) != common.canonical_json(right.get(key)))
    return {'plan_fields_differing': fields, 'code_files_differing': code,
            'worker_code_files_differing': sorted(set(code) - set(NOT_RUN_BY_WORKERS)),
            'private_plan_fields_differing': private}


def earlier_attempts(roots, selftest_root, run, label):
    """For technical retry <label>: the first attempt as a Run, the summaries and run records of every earlier attempt,
    each the one the retry recorded at its launch (plan.json, summary.json and run_record.json SHA-256), and the plan
    identity checked here on the two plans (plan_identity). Refuses otherwise."""
    retry = run.metadata.get('technical_retry') or {}
    if retry.get('attempt') != label or run.metadata.get('attempt') != label:
        raise SystemExit(f'The run metadata of {label} does not record that technical retry; nothing was written.')
    recorded = {entry.get('attempt'): entry for entry in retry.get('earlier_attempts') or []}
    expected = ['first']+[f'technical_retry_{number}' for number in range(1, attempt_order(label))]
    if sorted(recorded, key=attempt_order) != expected:
        raise SystemExit(f'The earlier attempts recorded by {label} are not {expected}; nothing was written.')
    earlier = []
    for name in expected:
        public, private = attempt_folders(roots, name, selftest_root)
        hashes = {key: sha256_or_none(public/file) for key, file in (('plan_sha256', 'plan.json'),
                                                                    ('summary_sha256', 'summary.json'),
                                                                    ('run_record_sha256', 'run_record.json'))}
        if any(hashes[key] is None or hashes[key] != recorded[name].get(key) for key in hashes):
            raise SystemExit(f'The plan, summary or run record of {attempt_name(name)} differs from the SHA-256 that '
                             f'{attempt_name(label)} recorded at its launch; nothing was written.')
        earlier.append({'attempt': name, 'folder': public.name, **hashes,
                        'summary': json.loads((public/'summary.json').read_text(encoding='utf-8')),
                        'run_record': json.loads((public/'run_record.json').read_text(encoding='utf-8'))})
    if earlier[0]['plan_sha256'] != run.metadata.get('first_attempt_plan_sha256'):
        raise SystemExit('The first attempt\'s plan.json differs from first_attempt_plan_sha256 of the technical retry; '
                         'nothing was written.')
    first_public, first_private = attempt_folders(roots, 'first', selftest_root)
    first = Run(first_public, first_private, attempt='first')
    if [unit['unit'] for unit in first.plan['units']] != [unit['unit'] for unit in run.plan['units']]:
        raise SystemExit('The first attempt and the technical retry do not plan the same units in the same order; nothing '
                         'was written.')
    identity = plan_identity(first, run)
    comparison = run.metadata.get('plan_comparison') or {}
    if identity['plan_fields_differing'] or identity['worker_code_files_differing'] or \
            identity['private_plan_fields_differing'] or \
            comparison.get('identical_inputs_worker_code_and_configuration') is not True or \
            (run.run_record is not None and run.run_record.get('plan_comparison') != comparison) or \
            (LAUNCHER_FILE in identity['code_files_differing'] and
             (comparison.get('launcher_run_path') or {}).get('launcher_run_path_identical_to_first_attempt') is not True):
        raise SystemExit(f'{attempt_name(label)} did not run the first attempt\'s plan with identical inputs, worker code '
                         f'and configuration ({identity}; launcher run path and plan comparison as recorded at its '
                         'launch); nothing was written.')
    deviations = {'deviations_md_sha256_now': common.sha256_file(ROOT/DEVIATIONS),
                  'deviations_md_sha256_at_start_of_first_attempt': (first.run_record or {}).get(
                      'deviations_md_sha256_at_start')}
    if identity['code_files_differing'] and \
            deviations['deviations_md_sha256_now'] == deviations['deviations_md_sha256_at_start_of_first_attempt']:
        raise SystemExit(f"{', '.join(identity['code_files_differing'])} of {attempt_name(label)} differ from the first "
                         'attempt\'s, a deviation after execution began, but DEVIATIONS.md is unchanged since the first '
                         'attempt started; record the deviation (Section 0.4) first. Nothing was written.')
    identity.update(deviations, plan_identity_verified_by_analysis=True,
                    launcher_run_path=comparison.get('launcher_run_path'))
    return first, earlier, identity


def outcome_fields(row):
    """The outcome of a unit as its public ledger line records it, without the times, durations, power readings and
    record hashes (which hold the worker's start time) that differ between attempts by construction."""
    stages = row.get('stages') or {}
    mirp = (stages.get('mirp_export') or {}).get('record') or {}
    pyradiomics = ((stages.get('pyradiomics_mapped') or stages.get('pyradiomics_source') or {}).get('record')) or {}
    features = pyradiomics.get('features') or {}
    fields = {'state': {'final_state': row.get('final_state'), 'reason_code': row.get('reason_code')}}
    if row.get('kind') == 'export':
        construction, export = mirp.get('construction') or {}, mirp.get('export') or {}
        arrays, metrics = pyradiomics.get('arrays') or {}, pyradiomics.get('mask_metrics') or {}
        fields['verdict'] = mirp.get('verdict')
        fields['export_digests'] = {**{key: construction.get(key) for key in CONSTRUCTION_DIGESTS},
                                    **{key: export.get(key) for key in EXPORT_DIGESTS},
                                    **{key: arrays.get(key) for key in ARRAY_DIGESTS},
                                    'mapped_mask_file_sha256': (pyradiomics.get('mapped_mask_file') or {}).get('sha256')}
        fields['dice'] = metrics.get('dice')
        fields['centroid_shift_mm'] = metrics.get('centroid_shift_mm')
    else:
        fields['source_array_digests'] = pyradiomics.get('source_arrays')
    fields['feature_vector_digest'] = {key: features.get(key) for key in ('digest', 'count', 'sha256')}
    return fields


def compare_attempts(units, first_states, retry_states, first_ledger, retry_ledger, first_features, retry_features):
    """Section 1.5 item 2: the units of the first attempt against those of a technical retry.

    Every unit completed in both attempts is compared field by field on its public ledger outcome (outcome_fields:
    state, RadAccord verdict, export digests, source-array digests, feature-vector digest, Dice, centroid shift; the
    stored JSON values, so numbers compare exactly) and on its feature values (bitwise, NaN positions and names
    identical; every differing value and every name present in one vector only is listed) from the private vectors
    that passed their checks; a vector that is unavailable in an attempt leaves the unit's values uncompared, never
    different. Every unit with an outcome in both attempts (completed, failed, timeout or not constructible) whose final
    state or reason code differs is counted and listed (status state_differs), and every planned unit is listed with
    its state in both attempts (by_unit) and counted by the pair of states. Returns the public record and the differing
    feature values (private).
    """
    transitions, by_unit, differences, state_changes, private = {}, [], [], [], {}
    for unit in units:
        name = unit['unit']
        first_state, retry_state = first_states[name], retry_states[name]
        key = f'{first_state[0]}|{retry_state[0]}'
        transitions[key] = transitions.get(key, 0)+1
        entry = {'unit': name, 'unit_index': unit['unit_index'], 'kind': unit['kind'],
                 'first_attempt_state': first_state[0], 'first_attempt_reason_code': first_state[1],
                 'technical_retry_state': retry_state[0], 'technical_retry_reason_code': retry_state[1],
                 'fields_differing': []}
        by_unit.append(entry)
        first_outcome, retry_outcome = first_state[0] in OUTCOME_STATES, retry_state[0] in OUTCOME_STATES
        if not (first_outcome and retry_outcome):
            entry['status'] = 'outcome_in_first_attempt_only' if first_outcome else \
                'outcome_in_technical_retry_only' if retry_outcome else 'outcome_in_neither'
            continue
        if first_state != retry_state:
            entry.update(status='state_differs', fields_differing=['state'])
            state_changes.append({'unit': name, 'unit_index': unit['unit_index'],
                                  'first_attempt': {'final_state': first_state[0], 'reason_code': first_state[1]},
                                  'technical_retry': {'final_state': retry_state[0], 'reason_code': retry_state[1]}})
            continue
        if first_state[0] != 'completed':
            entry['status'] = 'same_state_not_completed'
            continue
        left, right = outcome_fields(first_ledger[name]), outcome_fields(retry_ledger[name])
        differing = {field: {'first_attempt': left.get(field), 'technical_retry': right.get(field)}
                     for field in sorted(set(left) | set(right))
                     if common.canonical_json(left.get(field)) != common.canonical_json(right.get(field))}
        first_vector, retry_vector = first_features.get(name), retry_features.get(name)
        values = compare_features(first_vector, retry_vector)
        if values is not None and not values['equal']:
            unmatched = sorted(first_vector.keys() ^ retry_vector.keys())
            differing['feature_values'] = {'n_differing': values['n_differing'],
                                           'n_unmatched_names': values['n_unmatched_names'],
                                           'differing_features': values['differing_features'], 'unmatched_names': unmatched}
            private[name] = {feature: [first_vector.get(feature), retry_vector.get(feature)]
                             for feature in values['differing_features']+unmatched}
        entry.update(status='different' if differing else ('identical' if values is not None
                                                            else 'feature_values_unavailable'),
                     fields_differing=sorted(differing))
        if differing:
            differences.append({'unit': name, 'unit_index': unit['unit_index'], 'kind': unit['kind'],
                                'fields': differing})

    def count(*statuses):
        return sum(item['status'] in statuses for item in by_unit)
    record = {'fields_compared': list(REPRODUCIBILITY_FIELDS),
              'rule': 'units completed in both attempts; public ledger outcomes compared as stored (exact), feature '
                      'values bitwise with identical NaN positions and names; times, durations, power readings and '
                      'record hashes are not compared. Units with an outcome (completed, failed, timeout or not '
                      'constructible) in both attempts are compared on their final state and reason code',
              'units_planned': len(units), 'states_first_attempt_vs_retry': dict(sorted(transitions.items())),
              'units_with_an_outcome_in_both': count('state_differs', 'same_state_not_completed', 'identical',
                                                     'different', 'feature_values_unavailable'),
              'units_with_an_outcome_in_both_and_a_different_state': state_changes,
              'different_state': len(state_changes),
              'units_with_the_same_outcome_not_completed_in_both': count('same_state_not_completed'),
              'units_with_an_outcome_in_the_first_attempt_only': count('outcome_in_first_attempt_only'),
              'units_with_an_outcome_in_the_technical_retry_only': count('outcome_in_technical_retry_only'),
              'units_with_an_outcome_in_neither': count('outcome_in_neither'),
              'units_completed_in_both': count('identical', 'different', 'feature_values_unavailable'),
              'identical': count('identical'), 'different': count('different'),
              'feature_values_unavailable': count('feature_values_unavailable'),
              'differences': differences, 'by_unit': by_unit}
    return record, private


def states_text(final_states):
    """Every final state with its count (zero included), in a fixed order: '85 completed, 2 failed, 0 timeout, ...'."""
    return ', '.join(f'{(final_states or {}).get(state, 0)} {words}' for state, words in STATE_WORDS)


def attempts_record(label, run, earlier, reproducibility, identity):
    """What the outputs of technical retry <label> state about the earlier attempts (every final state, the stop and,
    if closed out, the close-out), the attempt the endpoints come from (and whether it was itself cut short), the plan
    identity that the analysis checked (plan_identity) and the reproducibility comparison with the first attempt
    (units completed in both; units with an outcome in both whose state differs; units with an outcome in one only)."""
    texts, attempts = [], []
    for entry in earlier:
        summary, record = entry['summary'], entry.get('run_record') or {}
        stop = (summary.get('stop') or {}).get('reason')
        closed = summary.get('closed_out') is True
        record_closed = not closed and record.get('closed_out') is True
        text = f"{attempt_name(entry['attempt'])} was interrupted ({STOP_TEXT.get(stop, stop)}"
        if closed:
            text += f"; close-out reason: “{summary.get('close_out_reason')}”"
        elif record_closed:
            text += f"; its run record was written by the close-out, reason: “{record.get('close_out_reason')}”"
        text += (f") with the final states of its {summary.get('planned_units')} planned units "
                 f"({states_text(summary.get('final_states'))}), ")
        text += 'was closed out from its ledgers and ' if closed else ''
        texts.append(text+'is retained unchanged and reported')
        attempts.append({'attempt': entry['attempt'], 'folder': entry['folder'], 'interrupted': summary.get('interrupted'),
                         'stop_reason': stop, 'closed_out': closed or record_closed,
                         'summary_written_by': 'close-out' if closed else 'launcher',
                         'close_out_utc': record.get('close_out_utc') if record_closed else summary.get('close_out_utc'),
                         'close_out_reason': record.get('close_out_reason') if record_closed else
                         summary.get('close_out_reason'), 'final_states': summary.get('final_states'),
                         'planned_units': summary.get('planned_units'), 'retained': True,
                         **{key: entry[key] for key in ('plan_sha256', 'summary_sha256', 'run_record_sha256')}})
    changed = sorted(relative.rsplit('/', 1)[-1] for relative in identity['code_files_differing'])
    if changed:
        identity_text = (f"with identical inputs, worker code and configuration (only {' and '.join(changed)}, which the "
                         f"workers do not run, {'differs' if len(changed) == 1 else 'differ'} from the first attempt, a "
                         'deviation recorded in DEVIATIONS.md'
                         + ('; the run path of the launcher is unchanged' if 'run_e6b.py' in changed else '') + ')')
    else:
        identity_text = 'with identical inputs, code and configuration'
    reason = run.metadata.get('technical_retry_reason')
    state = run.run_state
    if state.get('interrupted') or state.get('launcher_terminated_without_summary'):
        stop = (state.get('stop') or {}).get('reason') or 'launcher_terminated'
        completed = sum(value[0] == 'completed' for value in run.states.values())
        ran = (f'which was launched to run the complete plan again in new folders {identity_text} and was itself '
               f'interrupted ({STOP_TEXT.get(stop, stop)}; {completed} of {len(run.states)} planned units completed)')
    else:
        ran = f'which ran the complete plan again in new folders {identity_text}'
    unavailable = reproducibility['feature_values_unavailable']
    changes = {}
    for item in reproducibility['units_with_an_outcome_in_both_and_a_different_state']:
        before, after = item['first_attempt'], item['technical_retry']
        key = f"{before['final_state']} → {after['final_state']}" + \
            (' (reason code differs)' if before['final_state'] == after['final_state'] else '')
        changes.setdefault(key, []).append(item['unit'])
    retry_name = attempt_name(label)
    only = [(reproducibility['units_with_an_outcome_in_the_technical_retry_only'], f'only in {retry_name}'),
            (reproducibility['units_with_an_outcome_in_the_first_attempt_only'], 'only in the first attempt'),
            (reproducibility['units_with_an_outcome_in_neither'], 'in neither attempt')]
    statement = (f"Attempts (Section 1.5 item 2): {'; '.join(texts)}. The endpoints come from {retry_name} (reason: "
                 f"“{reason}”), {ran}. Of the {reproducibility['units_completed_in_both']} units completed in both the "
                 f"first attempt and {retry_name}, {reproducibility['identical']} were identical and "
                 f"{reproducibility['different']} differed in RadAccord verdict, export or source-array digests, "
                 'feature vector, Dice or centroid shift'
                 + (f'; the feature values of {unavailable} could not be compared' if unavailable else '')
                 + f"; of the {reproducibility['units_with_an_outcome_in_both']} units with an outcome (completed, "
                 f"failed, timeout or not constructible) in both attempts, {reproducibility['different_state']} had a "
                 'different final state or reason code'
                 + (' (' + '; '.join(f"{key}: {', '.join(names)}" for key, names in changes.items()) + ')'
                    if changes else '')
                 + ''.join(f'; {number} units had an outcome {where}' for number, where in only if number)
                 + ' (reproducibility.json).')
    comparison = run.metadata.get('plan_comparison') or {}
    return {'analysed_attempt': label, 'technical_retry_reason': reason,
            'first_attempt_plan_sha256': run.metadata.get('first_attempt_plan_sha256'),
            'plan_sha256': run.metadata.get('plan_sha256'),
            'identical_inputs_worker_code_and_configuration': comparison.get('identical_inputs_worker_code_and_configuration'),
            'plan_identity_checked_by_analysis': identity,
            'code_sha256_comparison': ((comparison.get('public_plan') or {}).get('fields') or {}).get('code_sha256'),
            'endpoint_attempt_interrupted': bool(state.get('interrupted') or state.get('launcher_terminated_without_summary')),
            'earlier_attempts': attempts, 'endpoints_from': label, 'statement': statement}


def mirp_completed(item):
    return (item['mirp'] or {}).get('state') == 'completed'


def export_corner_error(item):
    """Corner error of a completed export against the declared affine (frozen _corner_error; else the verdict's)."""
    if not mirp_completed(item):
        return None
    value = (item['mirp'].get('export') or {}).get('export_corner_error_mm')
    if value is None:
        value = (item['mirp'].get('verdict') or {}).get('max_corner_error_mm')
    return None if value is None else float(value)


def nested(item, *keys):
    node = item
    for key in keys:
        node = (node or {}).get(key) if isinstance(node, dict) or node is None else None
    return node


def analyse(run):
    import numpy as np
    atol = common.POSITION_ATOL_MM
    sources = [source['id'] for source in run.plan['sources']]
    cases = common.case_ids()
    export = {(unit['source_id'], unit['case'], unit['mirp_version']): run.info[unit['unit']]
              for unit in run.plan['units'] if unit['kind'] == 'export'}
    source_info = {unit['source_id']: run.info[unit['unit']] for unit in run.plan['units']
                   if unit['kind'] == 'source_extraction'}

    gate_242, gate_241, construction = {}, {}, {}
    for source in sources:
        for case in cases:
            unit, reference = export[(source, case, '2.4.2')], source_info[source]
            reasons, comparison = [], None
            if unit['state'] != 'completed':
                reasons.append('2.4.2_export_not_completed')
            if reference['state'] != 'completed':
                reasons.append('source_extraction_not_completed')
            if unit['state'] == 'completed':
                if unit['mirp'] is None or unit['pyr'] is None:
                    # A completed unit whose private record is missing or fails its hash: unavailable, not different.
                    reasons.append('stage_record_unavailable')
                else:
                    control = unit['pyr'].get('control') or {}
                    if control.get('exported_array_equals_source_array') is not True:
                        reasons.append('exported_array_differs_from_source_array')
                    if control.get('mapped_mask_equals_source_mask') is not True:
                        reasons.append('mapped_mask_differs_from_source_mask')
                comparison = compare_features(unit['features'], reference['features'])
                if comparison is None:
                    reasons.append('features_unavailable')
                elif not comparison['equal']:
                    reasons.append('features_differ_from_source_features')
            gate_242[(source, case)] = {'passed': not reasons, 'reasons': reasons,
                                        'n_features_differing': None if comparison is None else
                                        comparison['n_differing']+comparison['n_unmatched_names']}
            left, right = (export[(source, case, version)]['mirp'] for version in VERSIONS)
            keys = ('constructed_image_content_sha256', 'constructed_affine_read_sha256',
                    'independent_mask_content_sha256', 'constructed_affine_sha256')
            if left and right and left.get('construction') and right.get('construction'):
                same = all(left['construction'][key] == right['construction'][key] for key in keys)
                construction[(source, case)] = {
                    'evaluable': True, 'same_constructed_input': same,
                    'same_constructed_files': all(left['construction'][key] == right['construction'][key] for key in
                                                  ('constructed_image_sha256', 'independent_mask_sha256'))}
            else:
                construction[(source, case)] = {'evaluable': False, 'same_constructed_input': None,
                                                'same_constructed_files': None}
        older, newer = export[(source, 'z00', '2.4.1')], export[(source, 'z00', '2.4.2')]
        reasons = []
        if older['state'] != 'completed':
            reasons.append('2.4.1_0deg_export_not_completed')
        if newer['state'] != 'completed':
            reasons.append('2.4.2_0deg_export_not_completed')
        if not reasons:
            if any(item[key] is None for item in (older, newer) for key in ('mirp', 'pyr')):
                reasons.append('stage_record_unavailable')
            else:
                for label, path in (('exported_arrays_differ', ('pyr', 'arrays', 'exported_array_sha256')),
                                    ('exported_affines_differ', ('mirp', 'export', 'exported_affine_sha256')),
                                    ('mapped_masks_differ', ('pyr', 'arrays', 'mapped_mask_array_sha256'))):
                    values = [nested(item, *path) for item in (older, newer)]
                    if values[0] is None or values[0] != values[1]:
                        reasons.append(label)
            comparison = compare_features(older['features'], newer['features'])
            if comparison is None:
                reasons.append('features_unavailable')
            elif not comparison['equal']:
                reasons.append('features_differ')
        gate_241[source] = {'passed': not reasons, 'reasons': reasons}

    excluded = {}
    for source in sources:
        for case in cases:
            excluded[(source, case, '2.4.2')] = list(gate_242[(source, case)]['reasons'])
            reasons = []
            if not gate_242[(source, case)]['passed']:
                reasons.append('2.4.2_control_failed_for_this_source_and_case')
            if not gate_241[source]['passed']:
                reasons.append('axis_aligned_control_failed_for_this_source')
            if construction[(source, case)]['same_constructed_input'] is False:
                reasons.append('constructed_inputs_differ_between_versions')
            excluded[(source, case, '2.4.1')] = reasons

    # IQR over the sources at 0 degrees (2.4.2 exports that passed their control).
    iqr_sources = [source for source in sources if not excluded[(source, 'z00', '2.4.2')]
                   and export[(source, 'z00', '2.4.2')]['features'] is not None]
    names = sorted({name for source in iqr_sources for name in export[(source, 'z00', '2.4.2')]['features']} |
                   {name for item in export.values() if item['features'] for name in item['features']})
    iqr = {}
    for name in names:
        values = [export[(source, 'z00', '2.4.2')]['features'].get(name, math.nan) for source in iqr_sources]
        if len(values) >= 2:
            q1, q3 = np.percentile(np.asarray(values, dtype=np.float64), [25, 75], method='linear')
            iqr[name] = float(q3-q1)
        else:
            iqr[name] = math.nan

    pairs, ratios = {}, {}
    for source in sources:
        for case in cases:
            older, newer = export[(source, case, '2.4.1')], export[(source, case, '2.4.2')]
            error_241 = export_corner_error(older)
            both_exports = mirp_completed(older) and mirp_completed(newer)
            affines = [nested(item, 'mirp', 'export', 'exported_affine_sha256') for item in (older, newer)]
            masks = [nested(item, 'pyr', 'arrays', 'mapped_mask_array_sha256') for item in (older, newer)]
            features_equal = compare_features(older['features'], newer['features'])
            shift = nested(newer, 'mirp', 'construction', 'corner_shift_if_direction_transposed_mm')
            if shift is None:
                shift = nested(older, 'mirp', 'construction', 'corner_shift_if_direction_transposed_mm')
            record = {'analysable': False, 'n_features': len(names), 'n_classifiable': 0, 'n_reaching': 0,
                      'n_infinite_ratio': 0, 'n_nan_ratio': 0, 'n_changed': 0, 'n_unclassified_change': 0,
                      'fraction_reaching': None, 'reason': None,
                      'corner_error_2_4_1_mm': error_241,
                      'displaced_2_4_1': None if error_241 is None else error_241 > atol,
                      'same_exported_affine': None if not both_exports or None in affines else affines[0] == affines[1],
                      'same_mapped_mask': None if None in masks else masks[0] == masks[1],
                      'same_features': None if features_equal is None else features_equal['equal'],
                      'corner_shift_if_direction_transposed_mm': shift,
                      'predicted_unaffected_by_transposition': None if shift is None else float(shift) <= atol}
            if excluded[(source, case, '2.4.1')] or excluded[(source, case, '2.4.2')]:
                record['reason'] = 'excluded_by_gate'
            elif older['features'] is None or newer['features'] is None:
                record['reason'] = 'features_unavailable'
            else:
                record['analysable'] = True
                with np.errstate(divide='ignore', invalid='ignore'):
                    left = np.asarray([older['features'].get(name, math.nan) for name in names], dtype=np.float64)
                    right = np.asarray([newer['features'].get(name, math.nan) for name in names], dtype=np.float64)
                    scale = np.asarray([iqr[name] for name in names], dtype=np.float64)
                    delta = np.abs(left-right)
                    ratio = delta/scale
                classifiable = ~np.isnan(ratio)
                reaching = classifiable & (ratio >= common.THRESHOLD_IQR_FRACTION)
                changed = np.asarray([bits(a) != bits(b) for a, b in zip(left, right)], dtype=bool)
                # A change whose ratio is NaN although the difference is not zero (e.g. finite versus NaN).
                unclassified = changed & ~classifiable & ~(delta == 0)
                record.update(n_classifiable=int(classifiable.sum()), n_reaching=int(reaching.sum()),
                              n_infinite_ratio=int(np.isinf(ratio).sum()), n_nan_ratio=int((~classifiable).sum()),
                              n_changed=int(changed.sum()), n_unclassified_change=int(unclassified.sum()),
                              fraction_reaching=float(reaching.sum()/classifiable.sum()) if classifiable.any() else None)
                ratios[(source, case)] = {'delta': delta.tolist(), 'ratio': ratio.tolist()}
            pairs[(source, case)] = record

    units = []
    for source in sources:
        for case in cases:
            for version in VERSIONS:
                item = export[(source, case, version)]
                mirp, pyr = item['mirp'] or {}, item['pyr'] or {}
                metrics = pyr.get('mask_metrics') or {}
                verdict = mirp.get('verdict') if mirp.get('state') == 'completed' else None
                construction_record = mirp.get('construction') or {}
                units.append({
                    'lps_direction_symmetric': construction_record.get('lps_direction_symmetric'),
                    'corner_shift_if_direction_transposed_mm':
                        construction_record.get('corner_shift_if_direction_transposed_mm'),
                    'unit': item['unit']['unit'], 'source_id': source, 'case': case, 'mirp_version': version,
                    'final_state': item['state'], 'reason_code': item['reason'],
                    'excluded': bool(excluded[(source, case, version)]),
                    'exclusion_reasons': excluded[(source, case, version)],
                    'verdict_status': None if verdict is None else verdict.get('status'),
                    'verdict_exception_type': None if verdict is None else verdict.get('exception_type'),
                    'max_corner_error_mm': None if verdict is None else verdict.get('max_corner_error_mm'),
                    'export_corner_error_mm': export_corner_error(item),
                    'mapping_completed': bool(metrics.get('computed')),
                    'dice': metrics.get('dice') if metrics.get('computed') else None,
                    'centroid_shift_mm': metrics.get('centroid_shift_mm') if metrics.get('computed') else None,
                    'mapped_roi_voxels': metrics.get('mapped_roi_voxels'),
                    'source_roi_voxels': metrics.get('source_roi_voxels'),
                    'extraction_completed': bool((pyr.get('extraction') or {}).get('completed')),
                    'features_available': item['features'] is not None})

    table = []
    for case in cases:
        for version in VERSIONS:
            rows = [row for row in units if row['case'] == case and row['mirp_version'] == version]
            kept = [row for row in rows if not row['excluded']]
            with_verdict = [row for row in kept if row['verdict_status'] in STATUSES]
            with_mapping = [row for row in kept if row['mapping_completed']]
            entry = {'case': case, 'case_label': CASE_LABELS[case], 'mirp_version': version, 'planned': len(rows),
                     'completed': sum(row['final_state'] == 'completed' for row in rows),
                     'excluded_by_gates': len(rows)-len(kept), 'analysed_exports': len(kept),
                     'verdict_counts': {status: sum(row['verdict_status'] == status for row in with_verdict)
                                        for status in STATUSES},
                     'verdicts_available': len(with_verdict),
                     'verdict_raised': sum(row['verdict_status'] == 'raised' for row in kept),
                     'corner_error_mm': summary([row['max_corner_error_mm'] for row in with_verdict]),
                     'dice': summary([row['dice'] for row in with_mapping]),
                     'centroid_shift_mm': summary([row['centroid_shift_mm'] for row in with_mapping]),
                     'mapped_roi_empty': sum(row['mapped_roi_voxels'] == 0 for row in with_mapping),
                     'extraction_failed_after_mapping': sum(row['mapping_completed'] and not row['extraction_completed']
                                                            for row in kept),
                     'constructions_with_symmetric_lps_direction': sum(row['lps_direction_symmetric'] is True
                                                                       for row in rows)}
            if version == '2.4.1':
                case_pairs = [pairs[(source, case)] for source in sources]
                kept_pairs = [record for record in case_pairs if record['reason'] != 'excluded_by_gate']
                analysed = [record for record in case_pairs if record['analysable']]
                fractions = [record['fraction_reaching'] for record in analysed]
                entry['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2'] = summary(fractions)
                entry['sources_with_fraction'] = sum(value is not None for value in fractions)
                entry['sources_without_fraction'] = {
                    'excluded_by_gate': sum(record['reason'] == 'excluded_by_gate' for record in case_pairs),
                    'features_unavailable': sum(record['reason'] == 'features_unavailable' for record in case_pairs)}
                entry['sources_with_any_feature_reaching'] = sum(record['n_reaching'] > 0 for record in case_pairs)
                entry['pairs'] = {
                    'planned': len(case_pairs), 'excluded_by_gate': len(case_pairs)-len(kept_pairs),
                    'exports_compared': sum(record['same_exported_affine'] is not None for record in kept_pairs),
                    'same_exported_affine': sum(record['same_exported_affine'] is True for record in kept_pairs),
                    'same_affine_mask_and_features': sum(
                        record['same_exported_affine'] is True and record['same_mapped_mask'] is True
                        and record['same_features'] is True for record in kept_pairs),
                    'displaced_2_4_1_affine': sum(record['displaced_2_4_1'] is True for record in kept_pairs),
                    'predicted_unaffected_by_transposition': sum(
                        record['predicted_unaffected_by_transposition'] is True for record in kept_pairs),
                    'analysed': len(analysed),
                    'analysed_with_displaced_2_4_1_affine': sum(record['displaced_2_4_1'] is True for record in analysed),
                    'without_features': sum(record['reason'] == 'features_unavailable' for record in case_pairs),
                    'with_any_feature_reaching': sum(record['n_reaching'] > 0 for record in analysed),
                    'feature_changes_with_unclassifiable_ratio': sum(record['n_unclassified_change'] for record in analysed)}
            table.append(entry)

    # Negative result (Section 11.2), stated only when the data can support it.
    all_pairs = list(pairs.values())
    analysed = [record for record in all_pairs if record['analysable']]
    without = [record for record in all_pairs if record['reason'] == 'features_unavailable']
    displaced_analysed = [record for record in analysed if record['displaced_2_4_1'] is True]
    unclassified = sum(record['n_unclassified_change'] for record in analysed)
    reaching_pairs = sum(record['n_reaching'] > 0 for record in analysed)
    any_reaching = (reaching_pairs > 0) if analysed else None
    reasons = []
    if not any_reaching:
        if not analysed:
            reasons.append('no_pair_analysed')
        if not displaced_analysed:
            reasons.append('no_analysed_pair_with_displaced_2_4_1_affine')
        if without:
            reasons.append('pairs_without_features')
        if unclassified:
            reasons.append('feature_changes_with_unclassifiable_ratio')
    negative = {'statement': common.NEGATIVE_RESULT_WORDING if any_reaching is False and not reasons else None,
                'evaluable': any_reaching is True or (any_reaching is False and not reasons),
                'any_feature_reaches_threshold': any_reaching, 'reasons_not_evaluable': reasons,
                'pairs_planned': len(all_pairs),
                'pairs_excluded_by_gate': sum(record['reason'] == 'excluded_by_gate' for record in all_pairs),
                'pairs_analysed': len(analysed),
                'pairs_analysed_with_displaced_2_4_1_affine': len(displaced_analysed),
                'pairs_without_features': len(without), 'pairs_with_any_feature_reaching': reaching_pairs,
                'feature_changes_with_unclassifiable_ratio': unclassified,
                'displacement_rule': f'corner error of the MIRP 2.4.1 export against the declared affine > {atol} mm '
                                     '(position_atol_mm of the frozen identity declaration)'}

    # What the exports show where MIRP 2.4.1 and 2.4.2 could differ: oblique pairs not excluded by a gate whose two
    # exports completed (compared); every count below is over these pairs.
    oblique = [pairs[(source, case)] for source in sources for case in cases if case != 'z00'
               and pairs[(source, case)]['reason'] != 'excluded_by_gate']
    compared = [record for record in oblique if record['same_exported_affine'] is not None]
    geometry = {
        'oblique_pairs_not_excluded': len(oblique),
        'oblique_pairs_compared': len(compared),
        'same_exported_affine': sum(record['same_exported_affine'] is True for record in compared),
        'same_affine_mask_and_features': sum(record['same_exported_affine'] is True and record['same_mapped_mask'] is True
                                             and record['same_features'] is True for record in compared),
        'displaced_2_4_1_affine': sum(record['displaced_2_4_1'] is True for record in compared),
        'predicted_unaffected_by_transposition': sum(record['predicted_unaffected_by_transposition'] is True
                                                     for record in compared),
        'predicted_unaffected_and_same_affine': sum(record['predicted_unaffected_by_transposition'] is True
                                                    and record['same_exported_affine'] is True for record in compared),
        'predicted_unaffected_but_displaced': sum(record['predicted_unaffected_by_transposition'] is True
                                                  and record['displaced_2_4_1'] is True for record in compared),
        'predicted_affected': sum(record['predicted_unaffected_by_transposition'] is False for record in compared),
        'predicted_affected_and_displaced': sum(record['predicted_unaffected_by_transposition'] is False
                                                and record['displaced_2_4_1'] is True for record in compared),
        'counted_over': 'oblique source x obliquity pairs not excluded by a gate whose two exports completed',
        'prediction_rule': 'corner shift that transposing the (LPS) direction matrix of the declared constructed '
                           f'affine would cause <= {atol} mm (interpretation of the MIRP 2.4.1 defect, from the header)'}
    degenerate = sorted(name for name in names if not (math.isfinite(iqr[name]) and iqr[name] > 0))

    by_feature = []
    for index, name in enumerate(names):
        for case in cases:
            values = [ratios[(source, case)]['ratio'][index] for source in sources if (source, case) in ratios]
            classifiable = [value for value in values if not math.isnan(value)]
            finite = [value for value in classifiable if math.isfinite(value)]
            by_feature.append({'feature': name, 'case': case, 'n_sources': len(values),
                               'n_classifiable': len(classifiable), 'n_infinite_ratio': len(classifiable)-len(finite),
                               'n_reaching': sum(value >= common.THRESHOLD_IQR_FRACTION for value in classifiable),
                               'median_finite_ratio': float(np.percentile(finite, 50, method='linear')) if finite else None,
                               'maximum_finite_ratio': max(finite) if finite else None})
    return {'sources': sources, 'cases': cases, 'names': names, 'iqr': iqr, 'iqr_sources': iqr_sources,
            'gate_242': gate_242, 'gate_241': gate_241, 'construction': construction, 'excluded': excluded,
            'pairs': pairs, 'ratios': ratios, 'units': units, 'table': table, 'negative': negative,
            'geometry': geometry, 'degenerate_iqr_features': degenerate, 'by_feature': by_feature,
            'private_file_problems': len(getattr(run, 'problems', []))}


def presentation(value, kind):
    if value is None:
        return 'n/a'
    if kind == 'mm':
        return f'{value:.3g}'
    return f'{value:.3f}'


def median_range(record, kind):
    if not record['n']:
        return 'n/a'
    return f"{presentation(record['median'], kind)} ({presentation(record['minimum'], kind)}–" \
           f"{presentation(record['maximum'], kind)})"


def footnote_lines(result, n_features, notes=None):
    """The T-E6.2 footnote, one paragraph per line (label first, Section 0.2)."""
    notes = notes or {}
    label = notes.get('label', common.LABEL)
    atol = f'{common.POSITION_ATOL_MM:g}'
    gate_records = list(result['gate_242'].values())
    gates_failed = sum(not value['passed'] for value in gate_records)
    unavailable_242 = sum('stage_record_unavailable' in value['reasons'] for value in gate_records)
    failed_241 = sum(not value['passed'] for value in result['gate_241'].values())
    lines = [f'{label} {common.REPORTING_LABEL}',
             'Values are median (range) over sources. S / V / I / U: RadAccord 1.3.0rc1 verdicts satisfied, violated, '
             'indeterminate and unavailable (verify_operation with the identity declaration of '
             'scripts/reproduce_mirp_nifti_regression.py); corner error: max_corner_error_mm. Obliquity: rotation of the '
             'image affine about world z, or the three-axis case xyz (x = 0.23, y = −0.17, z = 0.31 rad; R = Rz·Ry·Rx); '
             'arrays unchanged. Dice and centroid shift compare the independent mask resampled onto the exported grid '
             '(SimpleITK, nearest neighbour, identity transform, default 0) with the source mask on the common voxel grid; '
             'empty mapped ROI and failed extraction count exports whose mapping completed. '
             f'Features: the {n_features} PyRadiomics 3.0.1 features of the frozen identity_mr configuration; IQR over the '
             f"{len(result['iqr_sources'])} sources at 0° exported by MIRP 2.4.2 (numpy.percentile, linear). Pairs: the "
             'MIRP 2.4.1 and 2.4.2 exports of one source and obliquity; displaced: corner error of the 2.4.1 export '
             f'against the declared affine > {atol} mm; unclassifiable change: a feature value that differs between the '
             'versions with an undefined ratio (for example finite in one version and NaN in the other).',
             f'Control gates: the 2.4.2 control did not pass for {gates_failed} of {len(gate_records)} source × obliquity '
             f'combinations ({unavailable_242} of them because a private record was unavailable); 2.4.1 at 0° differed '
             f"from 2.4.2 at 0°, or could not be compared, for {failed_241} of {len(result['gate_241'])} sources. Units "
             'failing a gate are reported and not analysed.']
    geometry = result['geometry']
    if geometry['oblique_pairs_compared']:
        per_case = '; '.join(
            f"{entry['case_label']}: {entry['pairs']['displaced_2_4_1_affine']} displaced, "
            f"{entry['pairs']['same_exported_affine']} identical, of {entry['pairs']['exports_compared']}"
            for entry in result['table'] if entry['mirp_version'] == '2.4.1' and entry['case'] != 'z00')
        lines.append(
            f"Observed in the {geometry['oblique_pairs_compared']} oblique source × obliquity pairs compared (not "
            f"excluded by a gate): the MIRP 2.4.1 affine was displaced in {geometry['displaced_2_4_1_affine']}; MIRP "
            f"2.4.1 wrote the same affine as MIRP 2.4.2 (bitwise) in {geometry['same_exported_affine']}, with identical "
            f"mapped masks and features in {geometry['same_affine_mask_and_features']} of these ({per_case}). "
            'Interpretation: the MIRP 2.4.1 defect transposes the direction matrix of the image; transposing the (LPS) '
            f"direction matrix of the declared constructed affine would move no corner by more than {atol} mm in "
            f"{geometry['predicted_unaffected_by_transposition']} of these pairs (a matrix symmetric to that "
            f"tolerance), of which {geometry['predicted_unaffected_and_same_affine']} had identical affines and "
            f"{geometry['predicted_unaffected_but_displaced']} a displaced 2.4.1 affine; in the other "
            f"{geometry['predicted_affected']} pairs it would, and {geometry['predicted_affected_and_displaced']} had a "
            'displaced 2.4.1 affine.')
    negative = result['negative']
    if negative['statement']:
        lines.append(f"No feature reached 0.10 IQR at any angle in the {negative['pairs_analysed']} analysed pairs, "
                     f"{negative['pairs_analysed_with_displaced_2_4_1_affine']} of them with a displaced MIRP 2.4.1 "
                     f"affine ({negative['pairs_excluded_by_gate']} pairs excluded by gates): {negative['statement']}.")
    elif negative['any_feature_reaches_threshold']:
        lines.append(f"At least one feature reached 0.10 IQR in {negative['pairs_with_any_feature_reaching']} of the "
                     f"{negative['pairs_analysed']} analysed pairs.")
    else:
        empty = sum(entry['mapped_roi_empty'] for entry in result['table'] if entry['mirp_version'] == '2.4.1')
        failed = sum(entry['extraction_failed_after_mapping'] for entry in result['table']
                     if entry['mirp_version'] == '2.4.1')
        lines.append('Negative result not evaluable (' +
                     '; '.join(REASON_TEXT.get(reason, reason) for reason in negative['reasons_not_evaluable']) +
                     f"): no feature reached 0.10 IQR in the {negative['pairs_analysed']} analysed pairs, of which "
                     f"{negative['pairs_analysed_with_displaced_2_4_1_affine']} had a displaced MIRP 2.4.1 affine; "
                     f"{negative['pairs_without_features']} pairs not excluded by a gate lack features (MIRP 2.4.1: "
                     f'{empty} exports with an empty mapped ROI, {failed} failed extractions after mapping); '
                     f"{negative['feature_changes_with_unclassifiable_ratio']} feature changes have an unclassifiable "
                     f"ratio; {negative['pairs_excluded_by_gate']} pairs were excluded by gates.")
    if result['degenerate_iqr_features']:
        lines.append(f"Features with zero or non-finite IQR: {len(result['degenerate_iqr_features'])} (listed in analysis.json).")
    raised = sum(entry['verdict_raised'] for entry in result['table'])
    if raised:
        lines.append(f'verify_operation raised an exception for {raised} analysed exports; these count under no verdict.')
    if result['private_file_problems']:
        lines.append(f"Private records unavailable or failing their SHA-256 or digest check: {result['private_file_problems']} "
                     '(listed in analysis.json); the affected units count as unavailable.')
    run_state = notes.get('run_state') or {}
    if run_state.get('launcher_terminated_without_summary'):
        lines.append('The launcher ended without writing its summary; the ledger is analysed as retained, units without a '
                     'ledger line as started_without_record or unstarted.')
    elif run_state.get('closed_out') and run_state.get('summary_written_by') != 'launcher':
        lines.append('The run was interrupted: its launcher was terminated without writing its summary (close-out '
                     f"reason: {run_state.get('close_out_reason')}). summary.json and run_record.json were written "
                     'afterwards from the ledgers by the close-out, which ran no unit and changed no ledger; all records '
                     'are retained, a unit with an attempt start but no ledger line is reported as started_without_record '
                     'and every unit never started as unstarted.')
    else:
        if run_state.get('closed_out'):
            lines.append('The launcher was terminated after writing its summary and before writing its run record; '
                         'run_record.json was written afterwards by the close-out (close-out reason: '
                         f"{run_state.get('close_out_reason')}), which ran no unit and changed no ledger or summary.")
        if run_state.get('interrupted'):
            stop = run_state.get('stop') or {}
            lines.append(f"The run was interrupted ({STOP_TEXT.get(stop.get('reason'), stop.get('reason'))}); all records "
                         'are retained and units not run are reported as unstarted.')
        elif run_state.get('code_and_plan_unchanged_during_run') is False:
            lines.append('A run code or plan file differed from its recorded SHA-256 after the last stage (summary.json); '
                         'the launcher had verified these files before every stage, and each worker before it ran.')
    if notes.get('deviation_declared'):
        lines.append('The analysis code differs from the code hashed before the run; the change is a deviation recorded in '
                     'DEVIATIONS.md.')
    if notes.get('attempts_statement'):
        lines.append(notes['attempts_statement'])
    return lines


def table_markdown(result, n_features, notes=None):
    lines = ['# T-E6.2. Dose-response of the MIRP 2.4.1 writer regression over constructed obliquity (E6b)', '',
             '| Obliquity | MIRP | Completed / planned | Excluded by gates | Verdict S / V / I / U | Corner error, mm | '
             'Dice | Centroid shift, mm | Empty mapped ROI / extraction failed | Features ≥ 0.10 IQR (2.4.1 vs 2.4.2), '
             'fraction | Sources (fraction) |',
             '|---|---|---|---|---|---|---|---|---|---|---|']
    for entry in result['table']:
        counts = entry['verdict_counts']
        verdicts = ' / '.join(str(counts[status]) for status in STATUSES)
        if entry['mirp_version'] == '2.4.1':
            fraction = median_range(entry['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2'], 'ratio')
            sources = str(entry['sources_with_fraction'])
        else:
            fraction, sources = '', ''
        lines.append(f"| {entry['case_label']} | {entry['mirp_version']} | {entry['completed']} / {entry['planned']} "
                     f"| {entry['excluded_by_gates']} | {verdicts} | {median_range(entry['corner_error_mm'], 'mm')} | "
                     f"{median_range(entry['dice'], 'ratio')} | {median_range(entry['centroid_shift_mm'], 'mm')} | "
                     f"{entry['mapped_roi_empty']} / {entry['extraction_failed_after_mapping']} | {fraction} | {sources} |")
    lines += ['', 'Pairs of exports (MIRP 2.4.1 versus MIRP 2.4.2, one source and obliquity):', '',
              '| Obliquity | Pairs | Excluded by gates | 2.4.1 affine identical to 2.4.2 / compared | 2.4.1 affine displaced '
              '| Analysed (features in both) | Analysed, displaced | Without features | Any feature ≥ 0.10 IQR | '
              'Unclassifiable changes |',
              '|---|---|---|---|---|---|---|---|---|---|']
    for entry in result['table']:
        if entry['mirp_version'] != '2.4.1':
            continue
        pairs = entry['pairs']
        lines.append(f"| {entry['case_label']} | {pairs['planned']} | {pairs['excluded_by_gate']} | "
                     f"{pairs['same_exported_affine']} / {pairs['exports_compared']} | {pairs['displaced_2_4_1_affine']} | "
                     f"{pairs['analysed']} | {pairs['analysed_with_displaced_2_4_1_affine']} | {pairs['without_features']} | "
                     f"{pairs['with_any_feature_reaching']} | {pairs['feature_changes_with_unclassifiable_ratio']} |")
    lines += ['', *footnote_lines(result, n_features, notes)]
    return '\n'.join(lines)+'\n'


def csv_text(rows, columns):
    handle = io.StringIO()
    writer = csv.DictWriter(handle, fieldnames=columns, lineterminator='\n', extrasaction='ignore')
    writer.writeheader()
    for row in rows:
        writer.writerow({column: ('' if row.get(column) is None else row.get(column)) for column in columns})
    return handle.getvalue()


def write_text(path, text):
    if not common.path_free(text):
        raise ValueError('A public E6b analysis output would contain an absolute path.')
    with Path(path).open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def figure(result, directory):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    matplotlib.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'DejaVu Sans'],
                                'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8, 'xtick.labelsize': 8,
                                'ytick.labelsize': 8, 'legend.fontsize': 8, 'pdf.fonttype': 42, 'ps.fonttype': 42,
                                'axes.linewidth': 0.8, 'svg.fonttype': 'none'})
    cases = result['cases']
    x = np.arange(len(cases), dtype=float)
    entries = {(entry['case'], entry['mirp_version']): entry for entry in result['table']}
    width_mm, height_mm = 174.0, 70.0
    fig, axes = plt.subplots(1, 2, figsize=(width_mm/25.4, height_mm/25.4), constrained_layout=True)
    styles = {'2.4.1': {'color': '#0072B2', 'linestyle': '-', 'marker': 'o', 'offset': -0.09},
              '2.4.2': {'color': '#D55E00', 'linestyle': '--', 'marker': 's', 'offset': 0.09}}

    def draw(axis, records, style, label):
        """Median and range; the five angles about z are joined, the three-axis case stands alone."""
        medians = np.array([np.nan if record['median'] is None else record['median'] for record in records])
        low = np.array([np.nan if record['minimum'] is None else record['minimum'] for record in records])
        high = np.array([np.nan if record['maximum'] is None else record['maximum'] for record in records])
        positions = x+style['offset']
        below, above = np.clip(medians-low, 0, None), np.clip(high-medians, 0, None)
        joined = np.array([case != 'xyz' for case in cases])
        common_style = dict(color=style['color'], marker=style['marker'], markersize=4.5, elinewidth=0.8, capsize=2.5)
        axis.errorbar(positions[joined], medians[joined], yerr=[below[joined], above[joined]],
                      linestyle=style['linestyle'], linewidth=1.0, label=label, **common_style)
        axis.errorbar(positions[~joined], medians[~joined], yerr=[below[~joined], above[~joined]],
                      linestyle='none', **common_style)

    fraction_axis, dice_axis = axes
    records = [entries[(case, '2.4.1')]['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2'] for case in cases]
    labelled = False
    for index, case in enumerate(cases):
        values = [result['pairs'][(source, case)]['fraction_reaching'] for source in result['sources']
                  if result['pairs'][(source, case)]['analysable'] and result['pairs'][(source, case)]['fraction_reaching'] is not None]
        if values:
            spread = np.linspace(-0.05, 0.05, len(values)) if len(values) > 1 else np.zeros(1)
            fraction_axis.scatter(x[index]+0.12+spread, values, s=9, facecolors='none', edgecolors='0.45',
                                  linewidths=0.6, zorder=1, label=None if labelled else 'Individual sources')
            labelled = True
    draw(fraction_axis, records, {**styles['2.4.1'], 'offset': -0.06}, 'MIRP 2.4.1 vs 2.4.2')
    fraction_axis.set_ylabel('Features ≥ 0.10 IQR (fraction)')
    fraction_axis.set_ylim(-0.03, 1.03)
    for version in VERSIONS:
        draw(dice_axis, [entries[(case, version)]['dice'] for case in cases], styles[version], f'MIRP {version}')
    dice_axis.set_ylabel('Dice, mapped vs source mask')
    dice_axis.set_ylim(-0.03, 1.05)
    for letter, axis in zip('ab', axes):
        axis.set_xticks(x)
        axis.set_xticklabels([CASE_LABELS[case] for case in cases])
        axis.set_xlabel('Constructed obliquity')
        axis.axvline(len(cases)-1.5, color='0.6', linestyle=':', linewidth=0.8)
        axis.set_xlim(-0.5, len(cases)-0.5)
        axis.spines['top'].set_visible(False)
        axis.spines['right'].set_visible(False)
        axis.text(-0.16, 1.02, letter, transform=axis.transAxes, fontsize=9, fontweight='bold', va='bottom')
        # Above the axes, so that no result can be hidden behind a legend.
        axis.legend(frameon=False, loc='lower left', bbox_to_anchor=(0.0, 1.01), borderaxespad=0.0, ncol=2,
                    handlelength=2.2, columnspacing=1.0, handletextpad=0.5)
    outputs = {}
    metadata = {'Title': 'F-E6', 'Subject': common.LABEL}
    fig.savefig(directory/'F-E6.pdf', metadata={**metadata, 'CreationDate': None})
    fig.savefig(directory/'F-E6.png', dpi=600, metadata={'Title': 'F-E6', 'Description': common.LABEL})
    fig.savefig(directory/'F-E6.tif', dpi=600, pil_kwargs={'compression': 'tiff_lzw', 'description': common.LABEL})
    plt.close(fig)
    for name in ('F-E6.pdf', 'F-E6.png', 'F-E6.tif'):
        outputs[name] = common.sha256_file(directory/name)
    return outputs, {'width_mm': width_mm, 'height_mm': height_mm, 'minimum_font_pt': 8,
                     'encoding': 'colour plus line style (solid 2.4.1, dashed 2.4.2) and marker (circle, square)'}


def caption(result, n_features, source_noun='Heart crops', label=common.LABEL, attempts_statement=None):
    gates = sum(not value['passed'] for value in result['gate_242'].values())
    geometry = result['geometry']
    same = ''
    if geometry['oblique_pairs_compared']:
        # Observed counts per obliquity, so that a flat line (2.4.1 export not displaced) is explained by the data.
        per_case = '; '.join(f"{entry['case_label']} {entry['pairs']['displaced_2_4_1_affine']} of "
                             f"{entry['pairs']['exports_compared']}" for entry in result['table']
                             if entry['mirp_version'] == '2.4.1' and entry['case'] != 'z00')
        same = (f'The MIRP 2.4.1 export was displaced (corner error > {common.POSITION_ATOL_MM:g} mm against the declared '
                f"affine) in {geometry['displaced_2_4_1_affine']} of the {geometry['oblique_pairs_compared']} oblique "
                f'source × obliquity combinations compared ({per_case}); MIRP 2.4.1 wrote the same affine as MIRP 2.4.2 '
                f"(bitwise) in {geometry['same_exported_affine']} of them, with identical mapped masks and features in "
                f"{geometry['same_affine_mask_and_features']}. ")
    missing = ''
    if result['negative']['pairs_without_features']:
        # Missing points of panel (a) are counted, never left unexplained (Section 12).
        older = [entry for entry in result['table'] if entry['mirp_version'] == '2.4.1']
        missing = (f"{result['negative']['pairs_without_features']} source × obliquity pairs not excluded by a gate have "
                   'no fraction because features are missing in a version (MIRP 2.4.1: '
                   f"{sum(entry['extraction_failed_after_mapping'] for entry in older)} extractions failed after mapping; "
                   f"{sum(entry['mapped_roi_empty'] for entry in older)} exports had an empty mapped ROI; per obliquity in "
                   'T-E6.2). ')
    unavailable = ''
    if result['private_file_problems']:
        unavailable = (f" {result['private_file_problems']} private records were unavailable or failed their check; "
                       'their units count as unavailable (T-E6.2).')
    return (f'{label} {common.REPORTING_LABEL} '
            f'(a) Fraction of the {n_features} PyRadiomics features (frozen identity_mr configuration) with '
            '|f(MIRP 2.4.1) − f(MIRP 2.4.2)| ≥ 0.10 × IQR, the interquartile range over the '
            f"{len(result['iqr_sources'])} {source_noun} at 0° exported by MIRP 2.4.2; circles and bars show the median and "
            'range over sources, open grey markers individual sources. (b) Dice coefficient between the independent mask '
            'resampled onto each exported image grid (SimpleITK, nearest neighbour, identity transform) and the source mask, '
            'for exports written by MIRP 2.4.1 (solid line, circles) and MIRP 2.4.2 (dashed line, squares); median and range '
            'over sources. Obliquity is a rotation of the image affine about world z by the angle shown, or the three-axis '
            f'case xyz (x = 0.23, y = −0.17, z = 0.31 rad); image arrays are unchanged. {same}{missing}Exports failing a control '
            f'gate are excluded ({gates} of {len(result["gate_242"])} source × obliquity combinations did not pass the 2.4.2 '
            f"control; {sum(not value['passed'] for value in result['gate_241'].values())} of {len(result['gate_241'])} "
            f'sources did not pass the 0° control).{unavailable}'
            + (f' {attempts_statement}' if attempts_statement else '')+'\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--selftest-root', type=Path)
    parser.add_argument('--attempt', default='first',
                        help='The attempt analysed: first (default) or technical_retry_<n> (Section 1.5 item 2).')
    parser.add_argument('--launcher-terminated', action='store_true',
                        help='Analyse a run whose launcher ended without summary.json and run_record.json.')
    parser.add_argument('--deviation-recorded', action='store_true',
                        help='Allow analysis code that differs from the plan; the change must be in DEVIATIONS.md.')
    args = parser.parse_args()
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    revpriv = Path(roots['roots']['REVPRIV'])
    label = attempt_label(args.attempt)
    selftest_root = None
    if args.selftest_root is not None:
        selftest_root = args.selftest_root.resolve()
        if (revpriv/'selftest').resolve() not in selftest_root.parents:
            raise SystemExit('Self-test outputs lie inside REVPRIV/selftest/.')
    public_base, private_base = attempt_folders(roots, label, selftest_root)
    if not (public_base/'run_metadata.json').is_file():
        raise SystemExit(f'There is no E6b attempt {label} to analyse (no run_metadata.json); nothing was written.')
    output, private_output = public_base/'analysis', private_base/'analysis_private'
    if output.exists() or private_output.exists():
        raise SystemExit('E6b analysis outputs already exist; they are never overwritten.')
    environment = environment_record()
    failed = [key for key in ENVIRONMENT_CHECKS if environment.get(key) is not True]
    if failed:
        raise SystemExit(f'The analysis environment fails {failed}; nothing was written.')
    run = Run(public_base, private_base, launcher_terminated=args.launcher_terminated, attempt=label)
    # Section 1.5 item 2: a technical retry is reported with the earlier attempts, which it must match.
    first, earlier, identity = earlier_attempts(roots, selftest_root, run, label) if label != 'first' else (None, [], None)
    code = run.analysis_code()
    deviation = {'declared': bool(args.deviation_recorded), 'deviations_md_sha256_now': common.sha256_file(ROOT/DEVIATIONS),
                 'deviations_md_sha256_at_start': (run.run_record or {}).get('deviations_md_sha256_at_start')}
    if not code['equal_to_run']:
        if not args.deviation_recorded:
            raise SystemExit('The analysis code differs from the SHA-256 recorded in the plan before the run (Section '
                             '1.4). Record the change in DEVIATIONS.md (Section 0.4) and pass --deviation-recorded.')
        if deviation['deviations_md_sha256_at_start'] is not None and \
                deviation['deviations_md_sha256_now'] == deviation['deviations_md_sha256_at_start']:
            raise SystemExit('--deviation-recorded: DEVIATIONS.md is unchanged since the start of the run.')
    elif args.deviation_recorded:
        raise SystemExit('--deviation-recorded applies only when the analysis code differs from the plan.')
    result = analyse(run)
    n_features = len(result['names'])
    label_full = common.label_full(harness_constants()['REVISION_FREEZE_SHA256'])
    reproducibility, attempts, feature_differences = None, None, {}
    if first is not None:
        reproducibility, feature_differences = compare_attempts(
            run.plan['units'], first.states, run.states, first.ledger, run.ledger,
            {name: item['features'] for name, item in first.info.items()},
            {name: item['features'] for name, item in run.info.items()})
        attempts = attempts_record(label, run, earlier, reproducibility, identity)
    notes = {'label': label_full, 'run_state': run.run_state, 'deviation_declared': not code['equal_to_run'],
             'attempts_statement': None if attempts is None else attempts['statement']}
    # Reasons typed by the operator go into the footnote and caption: no host name, e-mail address or backslash.
    typed = [notes['attempts_statement'] or '', str(run.run_state.get('close_out_reason') or '')]
    if any(names_host(text) or EMAIL.search(text) or '\N{REVERSE SOLIDUS}' in text for text in typed):
        raise SystemExit('A close-out or technical-retry reason names this host, an e-mail address or a backslash path; '
                         'public outputs hold none. Nothing was written.')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    # Written into temporary siblings and renamed at the end: a failure leaves a retained partial folder only.
    staging = output.with_name(f'{output.name}.partial-{stamp}')
    private_staging = private_output.with_name(f'{private_output.name}.partial-{stamp}')
    staging.mkdir(parents=True)
    private_staging.mkdir(parents=True)
    states = {state: sum(value[0] == state for value in run.states.values()) for state in common.STATES}
    records = {
        'per_unit_endpoints.csv': csv_text(result['units'], [
            'unit', 'source_id', 'case', 'mirp_version', 'final_state', 'reason_code', 'excluded', 'verdict_status',
            'verdict_exception_type', 'max_corner_error_mm', 'export_corner_error_mm', 'mapping_completed', 'dice',
            'centroid_shift_mm', 'mapped_roi_voxels', 'source_roi_voxels', 'extraction_completed', 'features_available',
            'lps_direction_symmetric', 'corner_shift_if_direction_transposed_mm']),
        'fraction_by_source_and_case.csv': csv_text(
            [{'source_id': source, 'case': case, **result['pairs'][(source, case)]}
             for source in result['sources'] for case in result['cases']],
            ['source_id', 'case', 'analysable', 'reason', 'n_features', 'n_classifiable', 'n_reaching',
             'n_infinite_ratio', 'n_nan_ratio', 'n_changed', 'n_unclassified_change', 'fraction_reaching',
             'corner_error_2_4_1_mm', 'displaced_2_4_1', 'same_exported_affine', 'same_mapped_mask', 'same_features',
             'corner_shift_if_direction_transposed_mm', 'predicted_unaffected_by_transposition']),
        'feature_ratios_by_case.csv': csv_text(result['by_feature'], [
            'feature', 'case', 'n_sources', 'n_classifiable', 'n_infinite_ratio', 'n_reaching', 'median_finite_ratio',
            'maximum_finite_ratio']),
        'T-E6.2.csv': csv_text([{**{key: entry[key] for key in ('case', 'case_label', 'mirp_version', 'planned', 'completed',
                                                                 'excluded_by_gates', 'analysed_exports', 'verdicts_available',
                                                                 'verdict_raised', 'mapped_roi_empty',
                                                                 'extraction_failed_after_mapping',
                                                                 'constructions_with_symmetric_lps_direction')},
                                 **{f'verdict_{status}': entry['verdict_counts'][status] for status in STATUSES},
                                 **{f'{metric}_{part}': entry[metric][part] for metric in ('corner_error_mm', 'dice',
                                                                                          'centroid_shift_mm')
                                    for part in ('n', 'median', 'minimum', 'maximum')},
                                 **({f'fraction_{part}': entry['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2'][part]
                                     for part in ('n', 'median', 'minimum', 'maximum')}
                                    if entry['mirp_version'] == '2.4.1' else {}),
                                 **({f'pairs_{key}': value for key, value in entry['pairs'].items()}
                                    if entry['mirp_version'] == '2.4.1' else {})}
                                for entry in result['table']],
                               ['case', 'case_label', 'mirp_version', 'planned', 'completed', 'excluded_by_gates',
                                'analysed_exports', 'verdicts_available', 'verdict_raised'] +
                               [f'verdict_{status}' for status in STATUSES] +
                               [f'{metric}_{part}' for metric in ('corner_error_mm', 'dice', 'centroid_shift_mm')
                                for part in ('n', 'median', 'minimum', 'maximum')] +
                               ['mapped_roi_empty', 'extraction_failed_after_mapping',
                                'constructions_with_symmetric_lps_direction'] +
                               [f'fraction_{part}' for part in ('n', 'median', 'minimum', 'maximum')] +
                               [f'pairs_{key}' for key in ('planned', 'excluded_by_gate', 'exports_compared',
                                                            'same_exported_affine', 'same_affine_mask_and_features',
                                                            'displaced_2_4_1_affine',
                                                            'predicted_unaffected_by_transposition', 'analysed',
                                                            'analysed_with_displaced_2_4_1_affine', 'without_features',
                                                            'with_any_feature_reaching',
                                                            'feature_changes_with_unclassifiable_ratio')]),
        'T-E6.2.md': table_markdown(result, n_features, notes),
        'F-E6_caption.txt': caption(result, n_features,
                                    'Heart crops' if run.plan['mode'] == 'study' else 'synthetic sources', label_full,
                                    notes['attempts_statement'])}
    if reproducibility is not None:
        records['reproducibility_by_unit.csv'] = csv_text(
            [dict(item, fields_differing=';'.join(item['fields_differing'])) for item in reproducibility['by_unit']],
            ['unit', 'unit_index', 'kind', 'status', 'fields_differing', 'first_attempt_state',
             'first_attempt_reason_code', 'technical_retry_state', 'technical_retry_reason_code'])
    for name, text in records.items():
        write_text(staging/name, text if name.endswith(('.md', '.txt')) else
                   f'# {common.LABEL} {common.REPORTING_LABEL}\n'+text)
    figure_hashes, figure_format = figure(result, staging)
    table_json = {'id': 'T-E6.2', 'label': common.LABEL, 'label_full': label_full,
                  'reporting_label': common.REPORTING_LABEL,
                  'footnote': '\n'.join(footnote_lines(result, n_features, notes)), 'rows': result['table']}
    common.write_json(staging/'T-E6.2.json', table_json, public=True)
    written = ['T-E6.2.json']
    if reproducibility is not None:
        common.write_json(staging/'reproducibility.json', {
            'schema': 'radaccord-revision-e6b-reproducibility-1', 'protocol_id': common.PROTOCOL_ID,
            'experiment': common.EXPERIMENT, 'label': common.LABEL, 'label_full': label_full,
            'reporting_label': common.REPORTING_LABEL, 'mode': run.plan['mode'], 'analysed_attempt': label,
            'compared_with': 'first', 'statement': attempts['statement'], 'attempts': attempts,
            'first_attempt_inputs': {'plan_sha256': first.metadata['plan_sha256'], **first.hashes,
                                     'checks': first.checks, 'private_file_problems': first.problems},
            **reproducibility}, public=True)
        written.append('reproducibility.json')
    hashes = {name: common.sha256_file(staging/name) for name in sorted(records)+written}
    hashes.update(figure_hashes)
    analysis = {
        'schema': 'radaccord-revision-e6b-analysis-1', 'protocol_id': common.PROTOCOL_ID, 'experiment': common.EXPERIMENT,
        'protocol_section': common.PROTOCOL_SECTION, 'label': common.LABEL, 'label_full': label_full,
        'reporting_label': common.REPORTING_LABEL,
        'mode': run.plan['mode'], 'analysed_utc': now(), 'analysis_environment': environment, 'git': git_state(),
        'analysis_script_sha256': common.sha256_file(Path(__file__)),
        'analysis_code': code, 'deviation': deviation,
        'attempt': label, 'attempt_folder': public_base.name, 'attempts': attempts,
        'reproducibility': None if reproducibility is None else {
            **{key: reproducibility[key] for key in (
                'units_completed_in_both', 'identical', 'different', 'feature_values_unavailable',
                'units_with_an_outcome_in_both', 'units_with_the_same_outcome_not_completed_in_both',
                'units_with_an_outcome_in_the_first_attempt_only', 'units_with_an_outcome_in_the_technical_retry_only',
                'units_with_an_outcome_in_neither', 'states_first_attempt_vs_retry')},
            'units_with_an_outcome_in_both_and_a_different_state': reproducibility['different_state']},
        'inputs': {'plan_sha256': run.metadata['plan_sha256'], 'plan_private_sha256': run.metadata['plan_private_sha256'],
                   **run.hashes, 'checks': run.checks, 'private_file_problems': run.problems,
                   **({} if first is None else {'first_attempt': {
                       'plan_sha256': first.metadata['plan_sha256'], **first.hashes, 'checks': first.checks,
                       'private_file_problems': first.problems}})},
        'run_state': run.run_state,
        'final_states': states,
        'final_states_by_unit': {name: {'state': value[0], 'reason_code': value[1]} for name, value in run.states.items()},
        'gates': {
            'control_2_4_2': {f'{source}|{case}': value for (source, case), value in result['gate_242'].items()},
            'control_2_4_1_at_0deg': result['gate_241'],
            'construction': {f'{source}|{case}': value for (source, case), value in result['construction'].items()},
            'control_2_4_2_failed': sum(not value['passed'] for value in result['gate_242'].values()),
            'control_2_4_1_at_0deg_failed': sum(not value['passed'] for value in result['gate_241'].values())},
        'iqr': {'sources': result['iqr_sources'], 'n_sources': len(result['iqr_sources']),
                'method': 'numpy.percentile(method="linear"), q75 - q25, over the 2.4.2 exports at 0 degrees passing their control',
                'features_with_zero_or_nonfinite_iqr': result['degenerate_iqr_features']},
        'features': {'n_names': n_features, 'expected': common.EXPECTED_PYRADIOMICS_FEATURES,
                     'threshold_iqr_fraction': common.THRESHOLD_IQR_FRACTION},
        'fraction_by_source_and_case': {f'{source}|{case}': value for (source, case), value in result['pairs'].items()},
        'table_T_E6_2': result['table'], 'negative_result': result['negative'],
        'geometry_2_4_1_vs_2_4_2': result['geometry'],
        'figure_F_E6': {'files': figure_hashes, **figure_format,
                        'caption_first_sentence': common.LABEL},
        'output_sha256': hashes}
    common.write_json(staging/'analysis.json', analysis, public=True)
    private = {'schema': 'radaccord-revision-e6b-analysis-private-1', 'feature_names': result['names'],
               'iqr': result['iqr'], 'iqr_sources': result['iqr_sources'],
               'per_pair': {f'{source}|{case}': value for (source, case), value in result['ratios'].items()},
               'public_analysis_sha256': common.sha256_file(staging/'analysis.json')}
    if reproducibility is not None:
        private['reproducibility_feature_values_first_attempt_and_retry'] = feature_differences
    common.write_json(private_staging/'analysis_private.json', private, public=False)
    staging.rename(output)
    private_staging.rename(private_output)
    print(json.dumps({'attempt': label, 'reproducibility': analysis['reproducibility'],
                      'final_states': states, 'gates': {key: analysis['gates'][key] for key in
                                                        ('control_2_4_2_failed', 'control_2_4_1_at_0deg_failed')},
                      'iqr_sources': len(result['iqr_sources']), 'negative_result': result['negative'],
                      'geometry': result['geometry'], 'run_state': run.run_state,
                      'problems': run.problems, 'checks': run.checks}, indent=1))
    print(table_markdown(result, n_features, notes))


if __name__ == '__main__':
    main()
