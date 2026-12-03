"""E1 analysis: feature instability under unresolved states (REVISION_PROTOCOL.md Sections 6.4-6.8 and 12).

Runs in ENV_TOOLS after the E1 launcher has finished, or after its --close-out of an interrupted first attempt.
Inputs, each verified before use:
  * results/revision_2026_12/E1/: plan.json (SHA-256 equal to run_metadata.json) and ledger.jsonl (SHA-256 equal to
    run_record.json), with exactly one final state for every planned item; this file and run_e1.py, the only code the
    analysis runs (its ENV_TOOLS inventory check is self-contained and does not import preflight.py), must equal the
    SHA-256 recorded in run_record.json (Section 1.4) unless a DEVIATIONS.md entry is named with --deviation, the
    revision freeze record must have its frozen SHA-256, and the inventory probe must be the one the run used;
  * REVPRIV/E1/vectors/NNNNN.json: the stored native outputs, each equal to the SHA-256 in the ledger; the private
    worker record of any item whose public record the launcher withheld, accepted only if equal to the ledger's
    record SHA-256;
  * results/revision_2026_12/E0b/gate.json, equal to the committed E0b record and passing 144/144 slots, and
    <engine>/cases.jsonl, equal to the SHA-256 in gate.json; REVPRIV/E0b/vectors/<engine>/: the realised (observed
    arm, B) native values of the 12 sources of each native group ("from E0" = from E0b, Section 5.1), only for slots
    the E0b gate marks as usable spread units, each vector checked against its gate row (a shortfall is reported).
Definitions (Section 6.4):
  * primary width W_fs = |f(U) - f(L)| (PyRadiomics, anatomical arm), |f(I_hi) - f(I_lo)| (MIRP);
  * spread IQR_fg = Q3 - Q1 over the group's spread units, numpy.percentile(method="linear");
  * reuse-safe in unit s: W_fs < 0.10 x IQR_fg (strict); in a stratum or any other set of units: in every unit;
  * special cases, decided per (feature, unit) pair in this order: a nonfinite (or missing) realised value excludes
    the pair; a nonfinite value under any member of the full admissible set where the realised value is finite fails
    the pair (not reuse-safe), whatever the spread; a missing or nonfinite spread excludes the pair; a zero IQR
    excludes the pair (widths listed, a non-zero width flagged). In a set of units a feature is not reuse-safe if any
    pair fails; it is excluded from the fraction's denominator only if no pair fails and some pair is excluded; it is
    reuse-safe only if every pair passes. A pooled row is therefore never more favourable than its group rows. The
    flags at 0.01, 0.05 and 0.25 x IQR follow the same three-state rule ('pass', 'fail' or 'excluded');
  * ICC(2,1) between the L- and U-based values (MIRP: I_lo, I_hi), pingouin.intraclass_corr type ICC2, for the groups
    with at least 10 unresolved (planned) sources (PyRadiomics Heart linear and cubic, MIRP Heart linear and cubic),
    estimated only when at least 10 of their sources are evaluated with finite values (n reported; otherwise "not
    estimable (n < 10)", also in T-E1.1); "not estimable (n < 10)" for the Lung groups and the anatomical arm; a
    feature with W = 0 in every source is reported as perfect agreement (ICC 1, CI not defined); Koo and Li bands of
    the point estimate and of the CI lower bound; pingouin's display rounding of the CI is switched off;
  * secondary endpoints: thresholds 0.01, 0.05, 0.25; full-set range / IQR; W/|f(realised)|; P_s = fraction of
    features with W > 0.10 x IQR (a nonfinite W counts as exceeding), with the fraction not reuse-safe next to it;
    Spearman rho of the source rankings under L and U; would-be coverage of the L, nominal and U crops; erosion and
    dilation widths / IQR (run_e1.POSITIVE_CONTROL_GRID).
Strata: (a) float32 storage ties, the MIRP slots (linear and cubic also separately; slots with exact float32
midpoints and straddles, M3a+M3b, and straddle-only slots, M3b, recomputed and compared with the Section 6.1 table
and [03]); (b) nearest-neighbour mask ties, the PyRadiomics slots; (c) crop dependence, recomputed as bbox(L) !=
bbox(U), crop-dependent against crop-invariant PyRadiomics slots. A slot without a passing bounds gate keeps its
planned stratum (Appendix B.1, Section 6.1 table) and stays in that denominator as not evaluated. The agreement of the
recomputed strata with Appendix B.1 and [03] is counted, every disagreement listed, in T-E1.1 and decision.json
(stratum_recomputation); the recomputed stratum is used. The anatomical arm
is reported separately by engine and grid; controls of a grid whose spread gate failed stay in the pooled
denominator as not analysed. Every row keeps its intention-to-evaluate denominator (Section 0.4): units planned,
evaluated (primary pair), fully evaluated (complete admissible set), and every unit not evaluated with its state.
Decision rule (Section 6.6): the sentence says "across all admissible alternatives", so k counts a feature only if it
is reuse-safe in every evaluated unit and its full-set range is below 0.10 x IQR in every fully evaluated unit; [m] is
written as "m fully evaluated of the M" when m < M, and [mechanism] names the group. A row with evaluated features but
no fully evaluated unit gets no sentence: the full-set criterion cannot be assessed, k is not computable, and the row
is marked "template not applicable" with the primary-pair k and n. "Empirically inconsequential" is used only for a
complete row (every planned unit fully evaluated) with every feature reuse-safe and k = n. Otherwise the
non-reuse-safe families (primary pair) and, separately, the families failing the full-set criterion are named (the
rule is labelled "not reuse-safe" only if a feature fails the primary criterion, otherwise "full admissible range
reached 0.10 x IQR"); a row without any failing feature that is not complete is reported as not fully evaluable.
PyRadiomics rows and sentences flag original_shape_VoxelVolume as known in advance (Section 3, item 5).
Hypotheses and Section 6.7: H1 fails when any MIRP feature is not reuse-safe (then "float32 storage abstentions can be
consequential", and a storage-aware tolerance is not described as harmless); H1 is confirmed only if its three parts
hold (100 % reuse-safe with every planned MIRP unit evaluated; every fixed-bin-number feature W = 0 exactly; every
raw-intensity feature max W < 1e-6 in its own units, "of the order of 1e-7"), and each part's verdict is reported. H2
is tested without VoxelVolume, which is reported as known in advance; its second claim ("shape and size-dependent
features most affected") is assessed descriptively against run_e1.SIZE_DEPENDENT_PYRADIOMICS. The PyRadiomics
statement of Section 6.7 is issued when its literal trigger is met (every planned PyRadiomics unit evaluated and 100 %
of the evaluated features reuse-safe), with a pre-specified qualifier when the full-set criterion is not met; when it
is withheld, the reason is recorded.
MIRP 2.5.0 computes morph_moran_i and morph_geary_c for ROIs of 1000 voxels or more with a Monte Carlo estimator
seeded from the dispatched image and mask, so every alternative re-seeds it; these two features are flagged
descriptively (run_e1.ANALYSIS_REPORTING_NOTES). Widths, criteria, sentences and statements are unchanged by the flag.
Gate failures are reported with the slots affected: T-E1.3 (primary units and anatomical controls) and T-E1.4 (one row
per negative control and per regenerated anatomical candidate: item states, gate criteria, recomputed against recorded
counts, and whether the candidate is a spread unit for each engine).

Attempts: the first attempt (results/revision_2026_12/E1) or, with --attempt technical_retry_<n>, a technical retry
(Section 1.5 item 2), analysed from its own folders; every earlier attempt must be closed and interrupted, is listed
with its states in decision.json, and its completed extractions are compared with the analysed attempt (vector SHA-256).

Outputs (public, path-free, each labelled; nonfinite numbers are written as the strings 'inf', '-inf' or 'nan',
never as null): <attempt folder>/analysis/: T-E1.1 to T-E1.4 (JSON and CSV; T-E1.4_gates.csv), F-E1 (PDF and PNG,
174 mm wide, at most 234 mm high, every character at least 8 pt) with its caption, decision.json (Section 6.6
sentences, Section 6.5 hypotheses, Section 6.7 statements, stratum recomputation, execution states) and
analysis_record.json. They are written to a staging folder, checked for path-like text, and only then renamed to
analysis/.

    python -I -B -X utf8 scripts/revision_2026_12/analysis/e1_analysis.py --roots <REVPRIV/roots.json> [--attempt A]
"""
import argparse
import ast
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import warnings

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(SCRIPTS))
import run_e1  # noqa: E402  (plan constants and conditions; standard library only)

LABEL = run_e1.LABEL
FREEZE_SHA256 = 'e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be'
LABEL_FULL = (LABEL + ' (designed after peer review and after the frozen results were known; prespecified in the '
              f'revision protocol, SHA-256 {FREEZE_SHA256}, before its own execution; author-run)')
MIRP_PREFIXES = ('morph_', 'loc_', 'stat_', 'ivh_', 'ih_', 'cm_', 'rlm_', 'szm_', 'dzm_', 'ngt_', 'ngl_')
PYRADIOMICS_FAMILIES = ('shape', 'firstorder', 'glcm', 'glrlm', 'glszm', 'gldm', 'ngtdm')
BANDS = ('poor', 'moderate', 'good', 'excellent')
THRESHOLDS = (0.01, 0.05, 0.10, 0.25)
PRIMARY_THRESHOLD = 0.10
ICC_MINIMUM = 10
RAW_INTENSITY_ORDER_LIMIT = 1e-6  # H1: "of the order of 1e-7 units" = max W below 1e-6 in the feature's own units
SPREAD_MINIMUM, SPREAD_OF = 30, 41
NATIVE_SPREAD_UNITS = 12
EXPECTED_FEATURES = {'pyradiomics': 107, 'mirp': 177}
# results/revision_2026_12/E0b/gate.json exactly as committed with the E0b results (144/144 slots reproduced).
E0B_GATE_SHA256 = 'e1113aee0a35f8a1a3d3ffdabe1ccfe0ffa0bc62873bdf6f2f2a1a5bbb95dde2'
E0B_SLOTS = 144
ANALYSIS_CODE = ('scripts/revision_2026_12/analysis/e1_analysis.py', 'scripts/revision_2026_12/run_e1.py')
FIGURE_WIDTH_MM, MAX_FIGURE_HEIGHT_MM = 174., 234.
PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/|file:')
MECHANISMS = {'a': 'float32 storage ties (M3)', 'b': 'nearest-neighbour mask ties (M1)',
              'c_dependent': 'nearest-neighbour mask ties with crop dependence (bbox(L) differs from bbox(U))',
              'c_invariant': 'nearest-neighbour mask ties without crop dependence (bbox(L) equals bbox(U))',
              'anatomical': 'nearest-neighbour mask ties along z in the anatomical challenge (SimpleITK)'}
ENGINE_NAMES = {'pyradiomics': 'PyRadiomics', 'mirp': 'MIRP'}
VOXEL_VOLUME = 'original_shape_VoxelVolume'
# Section 6.1 table, equal per slot to [03]: MIRP Heart linear slots hold exact float32 midpoints and straddles
# (M3a+M3b); MIRP Heart cubic slots hold straddles only (M3b).
M3_EXPECTED = {('Task02_Heart', 'linear_1p5_mr'): 'M3a+M3b', ('Task02_Heart', 'cubic_2_mr'): 'M3b'}
# MIRP 2.5.0, mirp/_features/morph_3d_data.py, Data3DSpatial.compute_spatial_information: for 1000 ROI voxels or more
# (and no_approximation False, the default kept by the frozen configurations) Moran's I and Geary's C are Monte Carlo
# estimates; the generator is numpy.random.default_rng(int(sha1(image.update_hash + roi_morphology.update_hash))), and
# update_hash covers every voxel of the grid and the export attributes (mirp/_images/generic_image.py).
MIRP_MONTE_CARLO_FEATURES = ('morph_moran_i', 'morph_geary_c')
MONTE_CARLO_MINIMUM_VOXELS = 1000
MONTE_CARLO_QUALIFIER = ("every feature that failed here is a Monte Carlo estimate of MIRP 2.5.0 (Moran's I or Geary's "
                         "C) whose random generator is re-seeded by any change of the dispatched image or mask, so its "
                         "width includes estimator noise as well as the effect of the admissible alternative")
# Raw-intensity MIRP features (H1): not discretised (IVH uses ivh_discretisation_method 'none', the MIRP 2.5.0
# default kept by the frozen configurations) and intensity-dependent; every other morph_ feature is pure geometry.
MIRP_INTENSITY_MORPHOLOGY = ('morph_com', 'morph_integ_int', 'morph_moran_i', 'morph_geary_c')
STATEMENT_H1_FAILED = 'float32 storage abstentions can be consequential'
STATEMENT_PYRADIOMICS = 'nearest-neighbour tie abstentions were conservative for these features at between-source scale'
INCONSEQUENTIAL = 'empirically inconsequential at between-source scale in this evaluation'
ADVICE = 'users are advised to report the admissible interval or choose a tie-free grid'
VALUE_CONVENTION = "nonfinite numbers are written as the strings 'inf', '-inf' or 'nan'; null means not applicable"
KNOWN_IN_ADVANCE_NOTE = ('original_shape_VoxelVolume: its admissible width under nearest-neighbour ties is derivable from '
                         'frozen records and is reported as known in advance, not as a test (Section 3, item 5)')
STORAGE_TOLERANCE_NOTE = ('Section 6.7: when H1 fails, a storage-aware tolerance is not described as harmless; in every '
                          'case Section 0.3 limits a storage-aware tolerance to future scope or a clearly labelled '
                          'illustration')


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


def read_lines(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def decode(value):
    """Independent decoder of the lossless value form of revision_harness.encode_value.

    A value kept only by its repr (not a real number, for example a complex PyRadiomics shape value) decodes
    to NaN, so the special cases for nonfinite values of Section 6.4 apply to it.
    """
    if isinstance(value, dict):
        if set(value) == {'nonfinite'}:
            return float(value['nonfinite'])
        if 'ndarray' in value:
            return decode(value['values'])
        if 'unsupported_type' in value:
            return math.nan
        raise ValueError('unsupported stored value')
    if isinstance(value, list):
        return [decode(item) for item in value]
    return value


def scalar(value):
    value = decode(value)
    if isinstance(value, list) or isinstance(value, str) or value is None:
        return math.nan
    return float(value)


def features_of(output):
    """Feature name -> float: PyRadiomics' 107 values; MIRP's columns with the 11 feature prefixes (Section 1.5)."""
    if output['kind'] == 'mapping':
        return {key: scalar(value) for key, value in output['entries'] if not key.startswith('diagnostics_')}
    row = output['rows'][0]
    return {name: scalar(row[index]) for index, name in enumerate(output['columns']) if name.startswith(MIRP_PREFIXES)}


def family(engine, name):
    if engine == 'pyradiomics':
        part = name.split('_')[1] if name.count('_') >= 2 else 'other'
        return part if part in PYRADIOMICS_FAMILIES else 'other'
    for prefix in MIRP_PREFIXES:
        if name.startswith(prefix):
            return prefix[:-1]
    return 'other'


def finite(value):
    return value is not None and isinstance(value, float) and math.isfinite(value)


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def raw_intensity(name):
    return '_fbn_' not in name and (name.startswith(('stat_', 'loc_', 'ivh_')) or name in MIRP_INTENSITY_MORPHOLOGY)


def quartiles(values):
    q1, q3 = np.percentile(np.asarray(values, dtype=float), [25, 75], method='linear')
    return float(q1), float(q3)


def koo_li(value):
    """Koo and Li 2016 bands: <0.50 poor; 0.50 to <0.75 moderate; 0.75 to 0.90 good; >0.90 excellent."""
    if value is None or not math.isfinite(value):
        return None
    if value < .5:
        return 'poor'
    if value < .75:
        return 'moderate'
    if value <= .9:
        return 'good'
    return 'excellent'


def family_list(families, empty='no family'):
    if not families:
        return empty
    return families[0] if len(families) == 1 else ', '.join(families[:-1])+' and '+families[-1]


# Inputs.

def resolve_record(entry, records_dir):
    """The worker record of a ledger entry: its public view or, where the launcher withheld that view, the private
    record, accepted only if its SHA-256 equals the ledger's; the private part is dropped either way."""
    record = entry.get('record')
    if not (isinstance(record, dict) and 'public_record_withheld' in record):
        return record
    if records_dir is None or not entry.get('record_sha256'):
        return None
    data = (Path(records_dir)/f"{entry['index']:05d}.json").read_bytes()
    if sha256_bytes(data) != entry['record_sha256']:
        raise ValueError('A private worker record differs from its ledger SHA-256.')
    full = json.loads(data.decode('utf-8'))
    return {key: value for key, value in full.items() if key != 'private'}


def resolved_ledger(ledger, records_dir):
    return [dict(entry, record=resolve_record(entry, records_dir)) for entry in ledger]


def ledger_completeness(plan, ledger):
    """Section 1.5 item 1: exactly one final state, from the defined set, for every planned item."""
    planned = [item['item'] for item in plan['items']]
    names = [entry['item'] for entry in ledger]
    problems = []
    if len(set(names)) != len(names):
        problems.append('duplicate ledger entries')
    if set(names) != set(planned):
        problems.append(f'{len(set(planned)-set(names))} planned items without an entry, '
                        f'{len(set(names)-set(planned))} entries not in the plan')
    unknown = sorted({str(entry.get('final_state')) for entry in ledger} - set(run_e1.FINAL_STATES))
    if unknown:
        problems.append(f'unknown final states {unknown}')
    if problems:
        raise ValueError('The E1 ledger does not give one final state to every planned item: '+'; '.join(problems)+
                         '. Close out an interrupted attempt with run_e1.py --close-out first.')
    counts = {}
    for entry in ledger:
        counts[entry['final_state']] = counts.get(entry['final_state'], 0)+1
    return {'planned_items': len(planned), 'ledger_entries': len(names), 'final_state_counts': counts}


def load_vector(directory, record, check_sha):
    vector = (record or {}).get('result', {}).get('vector')
    if not vector:
        return None
    data = (Path(directory)/vector['file']).read_bytes()
    if check_sha and sha256_bytes(data) != vector['sha256']:
        raise ValueError('A stored E1 vector differs from its ledger SHA-256.')
    return json.loads(data.decode('utf-8'))


def item_valid(entry):
    record = entry.get('record') or {}
    result = record.get('result') or {}
    if entry['final_state'] != 'completed' or not result.get('valid'):
        return False
    return bool(result.get('route_gate_passed')) if entry['stage'] == 'G' else True


def extraction_values(plan, ledger, vector_dir, check_sha=True):
    """(unit_key, engine, alternative) -> feature values of every valid extraction; plus item states."""
    values, states = {}, {}
    for entry in ledger:
        if not entry['kind'].startswith('extract'):
            continue
        alternative = entry['alternative'].split('@')[0]
        key = (entry['unit_key'], entry['engine'], alternative)
        state = {'final_state': entry['final_state'], 'reason_code': entry['reason_code'], 'stage': entry['stage'],
                 'valid': item_valid(entry)}
        if entry['stage'] == 'G' and key in states and states[key]['valid']:
            continue
        states[key] = state
        payload = load_vector(vector_dir, entry['record'], check_sha) if state['valid'] else None
        if payload is not None:
            values[key] = features_of(payload['output'])
        elif state['valid']:
            state['valid'] = False
    return values, states


def verify_e0b(gate_bytes, ledger_bytes, expected_gate_sha256=E0B_GATE_SHA256):
    """The E0b inputs are the committed E0b record (144/144 slots) and the ledgers it was computed from."""
    if sha256_bytes(gate_bytes) != expected_gate_sha256:
        raise ValueError('The E0b gate record differs from the committed E0b record.')
    gate = json.loads(gate_bytes.decode('utf-8'))
    if gate.get('protocol_gate_pass') != E0B_SLOTS or gate.get('slots_total') != E0B_SLOTS:
        raise ValueError('The E0b gate record does not pass 144/144 slots.')
    for engine, data in ledger_bytes.items():
        if sha256_bytes(data) != gate['engines'][engine]['e0b_cases_sha256']:
            raise ValueError('An E0b ledger differs from the SHA-256 recorded in the E0b gate record.')
    return gate


def native_spread(gate, e0b_ledgers, e0b_vectors, check_sha=True):
    """group -> {'usable': [...], 'values': {feature: [values]}} from the E0b observed arm (B); every vector is checked
    against its gate row (engine, slot, input_id, workflow) and its ledger SHA-256."""
    groups = {}
    for row in gate['slots']:
        group = f"{row['engine']}|{row['collection']}|{row['workflow']}"
        entry = groups.setdefault(group, {'planned': 0, 'usable': [], 'unusable': [], 'values': {}})
        entry['planned'] += 1
        if not row.get('usable_spread_unit'):
            entry['unusable'].append(row['input_id'])
            continue
        ledger_row = e0b_ledgers[row['engine']][row['slot']]
        if (ledger_row.get('slot'), ledger_row.get('input_id'), ledger_row.get('workflow')) != \
                (row['slot'], row['input_id'], row['workflow']):
            raise ValueError('An E0b ledger row does not belong to its gate row.')
        vector = ledger_row['native_vectors']
        data = (Path(e0b_vectors)/row['engine']/vector['file']).read_bytes()
        if check_sha and sha256_bytes(data) != vector['sha256']:
            raise ValueError('An E0b vector differs from its ledger SHA-256.')
        payload = json.loads(data.decode('utf-8'))
        identity = {key: payload.get(key) for key in ('engine', 'slot', 'input_id', 'workflow')}
        if identity != {key: row[key] for key in ('engine', 'slot', 'input_id', 'workflow')} or \
                payload['arms']['B'].get('role') != 'audited':
            raise ValueError('An E0b vector does not belong to its gate row, or arm B is not the observed arm.')
        entry['usable'].append(row['input_id'])
        for name, value in features_of(payload['arms']['B']).items():
            entry['values'].setdefault(name, []).append(value)
    for entry in groups.values():
        entry['shortfall'] = max(NATIVE_SPREAD_UNITS-len(entry['usable']), 0)
    return groups


def anatomical_spread(plan, ledger, values):
    """group (engine|Task09_Spleen|grid) -> realised values of the candidates passing the regeneration and
    witness gates with a valid realised extraction; spread gate of Section 6.1 (>= 30 of 41)."""
    regenerated = {entry['unit_key']: entry for entry in ledger if entry['stage'] == 'R'}
    groups = {}
    for unit in plan['units']:
        if unit['arm'] != 'anatomical':
            continue
        passed = run_e1.passed(regenerated.get(unit['unit_key']), 'gate_passed')
        for engine in run_e1.ENGINES:
            group = f"{engine}|{unit['collection']}|{unit['grid']}"
            entry = groups.setdefault(group, {'planned': 0, 'gate_passed': 0, 'usable': [], 'unusable': [],
                                              'values': {}})
            entry['planned'] += 1
            entry['gate_passed'] += bool(passed)
            realised = values.get((unit['unit_key'], engine, 'realised'))
            if passed and realised is not None:
                entry['usable'].append(unit['volume_id'])
                for name, value in realised.items():
                    entry['values'].setdefault(name, []).append(value)
            else:
                entry['unusable'].append(unit['volume_id'])
    for entry in groups.values():
        entry['spread_gate_passed'] = len(entry['usable']) >= SPREAD_MINIMUM and entry['planned'] == SPREAD_OF
    return groups


def group_iqr(spread):
    """feature -> {'iqr', 'q1', 'q3', 'n', 'status'}; status 'ok', 'zero', 'nonfinite' or 'missing'."""
    out = {}
    for name in sorted(spread['values']):
        values = spread['values'][name]
        if len(values) != len(spread['usable']):
            out[name] = {'iqr': None, 'n': len(values), 'status': 'missing'}
        elif not all(finite(value) for value in values):
            out[name] = {'iqr': None, 'n': len(values), 'status': 'nonfinite'}
        else:
            q1, q3 = quartiles(values)
            iqr = q3-q1
            out[name] = {'iqr': iqr, 'q1': q1, 'q3': q3, 'n': len(values), 'status': 'ok' if iqr > 0 else 'zero'}
    return out


# Units.

def unit_metrics(unit_key, engine, kind, values, states, applicable):
    """Primary width, full-set range, positive-control widths and flags of one unit and engine."""
    realised_name = 'realised' if kind == 'anatomical' else 'obs'
    first, second = run_e1.PRIMARY_PAIR[kind]
    realised = values.get((unit_key, engine, realised_name))
    a, b = values.get((unit_key, engine, first)), values.get((unit_key, engine, second))
    members = [name for name in run_e1.FULL_SET[kind] if name in applicable]
    available = {name: values[(unit_key, engine, name)] for name in members if (unit_key, engine, name) in values}
    record = {'unit_key': unit_key, 'engine': engine, 'evaluable': realised is not None and a is not None and b is not None,
              'full_set_applicable': members, 'full_set_available': sorted(available),
              'full_set_missing': [name for name in members if name not in available],
              'full_set_complete': len(available) == len(members),
              'states': {name: states.get((unit_key, engine, name), {}).get('final_state') for name in
                         run_e1.FULL_SET[kind]+run_e1.POSITIVE}}
    if not record['evaluable']:
        return record
    names = sorted(realised)
    record['features'] = names
    width, full_range, relative, nonfinite_alternative, positive = {}, {}, {}, {}, {}
    for name in names:
        x, y, f = a.get(name, math.nan), b.get(name, math.nan), realised[name]
        width[name] = abs(y-x) if finite(x) and finite(y) else math.nan
        member_values = [available[member].get(name, math.nan) for member in available]
        full_range[name] = (max(member_values)-min(member_values)) \
            if member_values and all(finite(v) for v in member_values) else math.nan
        nonfinite_alternative[name] = finite(f) and not all(finite(v) for v in member_values+[x, y])
        relative[name] = width[name]/abs(f) if finite(f) and f != 0 and finite(width[name]) else None
        for control in run_e1.POSITIVE:
            control_values = values.get((unit_key, engine, control))
            if control_values is None or not finite(f):
                continue
            value = control_values.get(name, math.nan)
            positive.setdefault(control, {})[name] = abs(value-f) if finite(value) else math.inf
    record.update(width=width, full_range=full_range, relative_width=relative,
                  nonfinite_alternative=nonfinite_alternative, realised=realised, positive=positive,
                  primary_values={first: a, second: b})
    return record


def state_of(entry):
    return 'missing' if entry is None else entry['final_state']


def pair_problem(unit_key, engine, kind, states):
    """Why the realised value or the primary pair of an otherwise applicable unit is not available."""
    first, second = run_e1.PRIMARY_PAIR[kind]
    parts = []
    for name in ('realised' if kind == 'anatomical' else 'obs', first, second):
        state = states.get((unit_key, engine, name))
        if not state or not state['valid']:
            text = f"{name} {(state or {}).get('final_state', 'missing')}"
            if state and state['final_state'] == 'completed':
                text += ' (not valid)'
            parts.append(text)
    return 'not_evaluable: '+', '.join(parts)


def native_state(unit, by_item, metrics, states):
    """State of a primary native unit (Sections 6.1-6.3): evaluated, or why not."""
    key = unit['unit_key']
    bounds = by_item.get(f'{key}#B')
    if not run_e1.passed(bounds):
        if state_of(bounds) != 'completed':
            return f'not_evaluable: bounds item {state_of(bounds)}'
        return 'not_evaluable: bounds gate'
    gate_alternative = run_e1.ALTERNATIVES[(unit['engine'], unit['role'])][0]
    gates = [entry for entry in (by_item.get(f'{key}#G:{gate_alternative}@{route}') for route in ('primary', 'fallback'))
             if entry is not None]
    route = next((entry for entry in gates if run_e1.passed(entry, 'route_gate_passed')), None)
    if route is None:
        if any(run_e1.gate_evaluated_and_failed(entry) for entry in gates):
            return 'not_evaluable: native gate'
        return f'not_evaluable: native gate item {state_of(gates[0] if gates else None)}'
    if not route['record']['result'].get('containment_holds'):
        return 'not_evaluable: containment'
    if not metrics['evaluable']:
        return pair_problem(key, unit['engine'], unit['engine'], states)
    return 'evaluated'


def anatomical_state(unit, engine, by_item, metrics, states, spread_ok):
    """State of an anatomical control for one engine (Section 6.1): evaluated, not applicable, or why not."""
    key = unit['unit_key']
    regeneration = by_item.get(f'{key}#R')
    if not run_e1.passed(regeneration):
        if state_of(regeneration) != 'completed':
            return f'not_applicable: regeneration item {state_of(regeneration)}'
        return 'not_applicable: regeneration or witness gate'
    if not regeneration['record']['result'].get('L_and_U_nonempty'):
        return 'not_applicable: empty L or U'
    validity = [by_item.get(f'{key}#V:{name}') for name in run_e1.ENGINES]
    incomplete = [entry for entry in validity if state_of(entry) != 'completed']
    if incomplete:
        return f'not_applicable: validity item {state_of(incomplete[0])}'
    if not all(run_e1.passed(entry, 'valid') for entry in validity):
        return 'not_applicable: native ROI validity'
    if not spread_ok:
        return f"not analysed: spread gate failed ({unit['grid']})"
    if not metrics['evaluable']:
        return pair_problem(key, engine, 'anatomical', states)
    return 'evaluated'


def build_units(plan, ledger, values, states, anatomical_groups):
    """Units with metrics and states: native primary units, and anatomical controls x engine."""
    by_item = {entry['item']: entry for entry in ledger}
    units = []
    for unit in plan['units']:
        key = unit['unit_key']
        if unit['arm'] == 'native' and unit['role'] == 'primary':
            applicable = set(run_e1.FULL_SET[unit['engine']])
            for name in ('I_lo', 'I_hi'):
                entry = by_item.get(f'{key}#X:{name}')
                if unit['engine'] == 'pyradiomics' and entry and entry['reason_code'] == \
                        'no_intensity_ambiguous_voxel_inside_bbox_U':
                    applicable.discard(name)
            gate = next((entry for entry in by_item.values() if entry['unit_key'] == key and entry['stage'] == 'G'
                         and run_e1.passed(entry, 'route_gate_passed')), None)
            record = {'unit_key': key, 'engine': unit['engine'], 'group': unit['group'],
                      'collection': unit['collection'], 'workflow': unit['workflow'], 'kind': unit['engine'],
                      'bounds': (by_item.get(f'{key}#B') or {}).get('record'), 'plan': unit,
                      'roi_voxels': ((((gate or {}).get('record') or {}).get('result') or {}).get('alternative') or {})
                      .get('roi_voxels')}
            record['metrics'] = unit_metrics(key, unit['engine'], unit['engine'], values, states, applicable)
            record['state'] = native_state(unit, by_item, record['metrics'], states)
        elif unit['arm'] == 'anatomical' and unit['role'] == 'control':
            regeneration = (by_item.get(f'{key}#R') or {}).get('record')
            for engine in run_e1.ENGINES:
                group = f"{engine}|{unit['collection']}|{unit['grid']}"
                spread_ok = bool(anatomical_groups.get(group, {}).get('spread_gate_passed'))
                record = {'unit_key': key, 'engine': engine, 'group': group, 'collection': unit['collection'],
                          'workflow': unit['grid'], 'kind': 'anatomical', 'regeneration': regeneration, 'plan': unit,
                          'roi_voxels': ((regeneration or {}).get('result') or {}).get('realised_voxels')}
                record['metrics'] = unit_metrics(key, engine, 'anatomical', values, states,
                                                 set(run_e1.FULL_SET['anatomical']))
                record['state'] = anatomical_state(unit, engine, by_item, record['metrics'], states, spread_ok)
                record['analysable'] = bool(record['metrics']['evaluable'] and record['state'] == 'evaluated')
                units.append(record)
            continue
        else:
            continue
        record['analysable'] = bool(record['metrics']['evaluable'] and record['state'] == 'evaluated')
        units.append(record)
    return units


def stratum_of(unit):
    """Recomputed strata (Section 6.1), used only from a passing bounds gate. Otherwise the planned stratum is kept
    (Appendix B.1 crop dependence; Section 6.1 table and [03] for the MIRP slot label), so the unit stays in its
    stratum's denominator as not evaluated."""
    if unit['kind'] == 'anatomical':
        regeneration = ((unit.get('regeneration') or {}).get('result') or {})
        return {'crop_dependent': regeneration.get('crop_dependent')}
    result = ((unit.get('bounds') or {}).get('result') or {})
    recomputed = (result.get('recomputed') or {}) if result.get('gate_passed') else {}
    if unit['kind'] == 'pyradiomics':
        planned = unit['plan'].get('b1_crop_dependent')
        value = recomputed.get('crop_dependent')
        if value is None:
            return {'crop_dependent': planned, 'crop_dependent_source': 'appendix_B1 (not recomputed)',
                    'appendix_b1_crop_dependent': planned, 'agrees_appendix_b1': None}
        return {'crop_dependent': value, 'crop_dependent_source': 'recomputed', 'appendix_b1_crop_dependent': planned,
                'agrees_appendix_b1': None if planned is None else value == planned}
    expected = M3_EXPECTED.get((unit['collection'], unit['workflow']))
    detail = recomputed.get('ambiguous_intensity') or {}
    m3a, m3b = detail.get('exact_float32_midpoint_M3a'), detail.get('straddle_M3b')
    if m3a is None or m3b is None:
        return {'M3a_voxels': None, 'M3b_voxels': None, 'slot_label': expected,
                'slot_label_source': 'Section 6.1 table and [03] (not recomputed)', 'expected_label': expected,
                'agrees_section_6_1_and_03': None}
    label = 'M3a+M3b' if m3a and m3b else 'M3a' if m3a else 'M3b' if m3b else 'none'
    return {'M3a_voxels': m3a, 'M3b_voxels': m3b, 'slot_label': label, 'slot_label_source': 'recomputed',
            'expected_label': expected, 'agrees_section_6_1_and_03': None if expected is None else label == expected}


def stratum_agreement(units):
    """Section 6.1: "The stratum is recomputed in E1. Any disagreement with [03] is reported, and the recomputed stratum
    is used." Counts of recomputed strata that agree or disagree with the planned ones (crop dependence: Appendix B.1;
    MIRP slot label M3a+M3b or M3b: Section 6.1 table, equal per slot to [03]), with every disagreeing or not recomputed
    slot listed."""
    out = {}
    for kind, name, source_key, agree_key, recomputed_key, expected_key in (
            ('pyradiomics', 'pyradiomics_crop_dependence', 'crop_dependent_source', 'agrees_appendix_b1', 'crop_dependent',
             'appendix_b1_crop_dependent'),
            ('mirp', 'mirp_m3_slot_label', 'slot_label_source', 'agrees_section_6_1_and_03', 'slot_label',
             'expected_label')):
        entry = {'units': 0, 'recomputed': 0, 'agree': 0, 'disagree': [], 'no_planned_value': [], 'not_recomputed': []}
        for unit in units:
            if unit['kind'] != kind:
                continue
            stratum = unit['stratum']
            entry['units'] += 1
            if stratum.get(source_key) != 'recomputed':
                entry['not_recomputed'].append({'unit_key': unit['unit_key'], 'unit_state': unit.get('state'),
                                                'planned_value_used': stratum.get(recomputed_key)})
                continue
            entry['recomputed'] += 1
            agrees = stratum.get(agree_key)
            if agrees is None:
                entry['no_planned_value'].append(unit['unit_key'])
            elif agrees:
                entry['agree'] += 1
            else:
                entry['disagree'].append({'unit_key': unit['unit_key'], 'recomputed': stratum.get(recomputed_key),
                                          'planned': stratum.get(expected_key)})
        entry['disagreements'] = len(entry['disagree'])
        out[name] = entry
    out['rule'] = ('the recomputed stratum is used (Section 6.1); a slot without a passing bounds gate keeps its planned '
                   'stratum and stays in that denominator as not evaluated')
    return out


def subsets(units, anatomical_groups):
    """Every row of T-E1.1: dicts with stratum, label, mechanism key, engine, units, level and status.

    level 'stratum' rows pool the groups of a stratum; level 'group' rows are one collection x engine x workflow (in
    stratum c, the crop-dependent or crop-invariant part of one group). Anatomical groups whose spread gate failed keep
    their row, marked "spread gate failed"; their controls stay in the pooled anatomical row as not analysed."""
    out = []
    mirp = [u for u in units if u['kind'] == 'mirp']
    pyr = [u for u in units if u['kind'] == 'pyradiomics']

    def add(stratum, label, mechanism, engine, selection, level, status='analysed'):
        out.append({'stratum': stratum, 'label': label, 'mechanism': mechanism, 'engine': engine, 'units': selection,
                    'level': level, 'status': status if selection else 'no unit planned in this row'})

    def by_group(selection, stratum, mechanism, engine, suffix='', status=lambda group: 'analysed'):
        for group in sorted({u['group'] for u in selection}):
            add(stratum, group+suffix, mechanism, engine, [u for u in selection if u['group'] == group], 'group',
                status(group))

    add('a', 'MIRP all', 'a', 'mirp', mirp, 'stratum')
    by_group(mirp, 'a', 'a', 'mirp')
    for label in ('M3a+M3b', 'M3b', 'M3a'):
        selection = [u for u in mirp if u['stratum'].get('slot_label') == label]
        if selection:
            add('a', f'MIRP slots {label}', 'a', 'mirp', selection, 'stratum')
    add('b', 'PyRadiomics all', 'b', 'pyradiomics', pyr, 'stratum')
    by_group(pyr, 'b', 'b', 'pyradiomics')
    for flag, key in ((True, 'c_dependent'), (False, 'c_invariant')):
        selection = [u for u in pyr if u['stratum'].get('crop_dependent') is flag]
        name = 'crop-dependent' if flag else 'crop-invariant'
        add('c', f'PyRadiomics {name}', key, 'pyradiomics', selection, 'stratum')
        by_group(selection, 'c', key, 'pyradiomics', f' {name}')
    for engine in run_e1.ENGINES:
        everything = [u for u in units if u['kind'] == 'anatomical' and u['engine'] == engine]
        add('anatomical', f'Anatomical {ENGINE_NAMES[engine]} all grids', 'anatomical', engine, everything, 'stratum')
        by_group(everything, 'anatomical', 'anatomical', engine, '',
                 lambda group: 'analysed' if anatomical_groups.get(group, {}).get('spread_gate_passed')
                 else 'spread gate failed')
    return out


def pair_status(unit, name, iqr_by_group, threshold=PRIMARY_THRESHOLD):
    """(status, reason, iqr) of one (feature, unit) pair at a threshold (multiple of the IQR); status 'pass', 'fail' or
    'excluded' (Section 6.4; the special cases are the same at every threshold)."""
    metrics = unit['metrics']
    if name not in metrics['realised']:
        return 'excluded', 'feature_missing_in_unit', None
    if not finite(metrics['realised'][name]):
        return 'excluded', 'nonfinite_realised_value', None
    spread = iqr_by_group.get(unit['group'], {}).get(name)
    iqr = spread['iqr'] if spread and spread['status'] == 'ok' else None
    if metrics['nonfinite_alternative'].get(name):
        return 'fail', 'nonfinite_alternative', iqr
    if spread is None or spread['status'] in ('missing', 'nonfinite'):
        return 'excluded', 'spread_unavailable_or_nonfinite', None
    if spread['status'] == 'zero':
        return 'excluded', 'zero_iqr', None
    w = metrics['width'].get(name, math.nan)
    if not finite(w):
        return 'fail', 'nonfinite_width', iqr
    if w >= threshold*iqr:
        return 'fail', f'width_at_or_above_{threshold:.2f}_iqr', iqr
    return 'pass', None, iqr


def set_state(statuses):
    """Three-state rule over the pairs of a set of units: 'fail' if any pair fails, 'excluded' if none fails and some
    pair is excluded, otherwise 'pass' (Section 6.4)."""
    statuses = set(statuses)
    return 'fail' if 'fail' in statuses else 'excluded' if 'excluded' in statuses else 'pass'


def analysable(unit):
    return bool(unit.get('analysable', unit['metrics']['evaluable']))


def evaluate_subset(units, iqr_by_group, engine):
    """Section 6.4 primary criterion, special cases and secondary endpoints over one set of units of one engine."""
    evaluated = [unit for unit in units if analysable(unit)]
    full_units = [unit for unit in evaluated if unit['metrics'].get('full_set_complete', True)]
    names = sorted(set().union(*[set(unit['metrics']['features']) for unit in evaluated])) if evaluated else []
    rows, excluded = {}, {}
    for name in names:
        pairs = [(unit,)+pair_status(unit, name, iqr_by_group) for unit in evaluated]
        failing = {unit['unit_key']: reason for unit, status, reason, _ in pairs if status == 'fail'}
        excluded_pairs = {unit['unit_key']: reason for unit, status, reason, _ in pairs if status == 'excluded'}
        widths = {unit['unit_key']: unit['metrics']['width'].get(name, math.nan) for unit in evaluated}
        if not failing and excluded_pairs:
            reasons = sorted(set(excluded_pairs.values()))
            excluded[name] = {'reason': reasons[0] if len(reasons) == 1 else 'several: '+', '.join(reasons),
                              'reasons_by_unit': excluded_pairs, 'family': family(engine, name),
                              'widths': list(widths.values()), 'widths_by_unit': widths,
                              'nonzero_width_flag': any(not finite(w) or w != 0 for w in widths.values())}
            continue
        ratios, full_ratios, relative, nonfinite_units, nonfinite_width_units = {}, {}, [], [], []
        positives = {control: [] for control in run_e1.POSITIVE}
        # Secondary thresholds: the same special cases and the same three-state rule as at 0.10 (Section 6.4).
        at = {threshold: set_state(pair_status(unit, name, iqr_by_group, threshold)[0] for unit in evaluated)
              for threshold in THRESHOLDS}
        iqr_of = {}
        for unit, status, reason, iqr in pairs:
            metrics = unit['metrics']
            w = metrics['width'].get(name, math.nan)
            r = metrics['full_range'].get(name, math.nan)
            alternative_nonfinite = bool(metrics['nonfinite_alternative'].get(name))
            iqr_of[unit['unit_key']] = iqr
            if alternative_nonfinite:
                nonfinite_units.append(unit['unit_key'])
            if not finite(w):
                nonfinite_width_units.append(unit['unit_key'])
            if metrics['relative_width'].get(name) is not None:
                relative.append(metrics['relative_width'][name])
            if iqr is None:
                continue
            ratios[unit['unit_key']] = w/iqr if finite(w) else math.inf
            full_ratios[unit['unit_key']] = r/iqr if finite(r) else math.inf
            for control in run_e1.POSITIVE:
                value = metrics['positive'].get(control, {}).get(name)
                if value is not None:
                    positives[control].append(value/iqr if finite(value) else math.inf)
        reuse_safe = not failing
        if at[PRIMARY_THRESHOLD] != ('pass' if reuse_safe else 'fail'):
            raise RuntimeError('Inconsistent reuse-safe classification.')
        # The full-set criterion needs at least one fully evaluated unit; with none it cannot be assessed (None), never
        # vacuously met. reuse_safe first: a reuse-safe feature has a passing pair, with a positive IQR, in every unit.
        full_flag = (reuse_safe and all(
            finite(unit['metrics']['full_range'].get(name, math.nan))
            and unit['metrics']['full_range'][name] < PRIMARY_THRESHOLD*iqr_of[unit['unit_key']]
            for unit in full_units)) if full_units else None
        defined, full_defined = list(ratios.values()), list(full_ratios.values())
        monte_carlo = engine == 'mirp' and name in MIRP_MONTE_CARLO_FEATURES
        rows[name] = {'family': family(engine, name), 'units': len(evaluated), 'units_with_defined_ratio': len(defined),
                      'w_over_iqr_max': float(max(defined)) if defined else None,
                      'w_over_iqr_median': float(np.median(defined)) if defined else None,
                      'w_over_iqr_per_unit': ratios, 'w_nonfinite_units': nonfinite_width_units,
                      'reuse_safe': reuse_safe, 'reuse_safe_at': {str(t): at[t] for t in THRESHOLDS},
                      'reuse_safe_at_states': "'pass', 'fail' or 'excluded' (three-state rule of Section 6.4)",
                      'failing_units': failing, 'excluded_pairs': excluded_pairs,
                      'full_set_range_over_iqr_max': float(max(full_defined)) if full_defined else None,
                      'full_set_range_over_iqr_median': float(np.median(full_defined)) if full_defined else None,
                      'below_threshold_across_full_set': full_flag,
                      'nonfinite_alternative_units': nonfinite_units,
                      'relative_width': {'units_defined': len(relative),
                                         'median': float(np.median(relative)) if relative else None,
                                         'max': float(max(relative)) if relative else None,
                                         'note': 'W / |f(realised)|; unavailable where the realised value is 0'},
                      'positive_control_over_iqr': {control: {'median': float(np.median(v)) if v else None,
                                                              'max': float(max(v)) if v else None, 'n': len(v),
                                                              'nonfinite': sum(not math.isfinite(x) for x in v)}
                                                    for control, v in positives.items()},
                      'native_monte_carlo_estimate': monte_carlo,
                      'monte_carlo_estimator_units': sum((unit.get('roi_voxels') or 0) >= MONTE_CARLO_MINIMUM_VOXELS
                                                         for unit in evaluated) if monte_carlo else 0,
                      'raw_intensity_feature': engine == 'mirp' and raw_intensity(name)}
        # Section 3, item 5: VoxelVolume of the native PyRadiomics slots is known in advance (not the anatomical arm).
        known = engine == 'pyradiomics' and name == VOXEL_VOLUME and \
            all(unit.get('kind', 'pyradiomics') == 'pyradiomics' for unit in evaluated)
        rows[name].update(known_in_advance=known, known_in_advance_note=KNOWN_IN_ADVANCE_NOTE if known else None)
    safe = sum(row['reuse_safe'] for row in rows.values())
    assessable = bool(full_units)
    full = sum(row['below_threshold_across_full_set'] is True for row in rows.values()) if assessable else None
    maxima = [row['w_over_iqr_max'] for row in rows.values() if row['w_over_iqr_max'] is not None]
    by_family = {}
    for row in rows.values():
        entry = by_family.setdefault(row['family'], {'evaluated': 0, 'reuse_safe': 0,
                                                     'below_threshold_across_full_set': 0 if assessable else None})
        entry['evaluated'] += 1
        entry['reuse_safe'] += row['reuse_safe']
        if assessable:
            entry['below_threshold_across_full_set'] += row['below_threshold_across_full_set'] is True
    complete = bool(units) and len(full_units) == len(units)
    return {'units_planned': len(units), 'units_evaluated': len(evaluated), 'units_fully_evaluated': len(full_units),
            'complete': complete,
            'units_not_evaluated': [{'unit_key': unit['unit_key'], 'state': unit.get('state', 'not evaluated')}
                                    for unit in units if not analysable(unit)],
            'incomplete_full_sets': [{'unit_key': unit['unit_key'], 'missing': unit['metrics'].get('full_set_missing', [])}
                                     for unit in evaluated if not unit['metrics'].get('full_set_complete', True)],
            'features_evaluated': len(rows), 'features_excluded': len(excluded), 'reuse_safe': safe,
            'reuse_safe_fraction': safe/len(rows) if rows else None,
            'full_set_criterion_assessable': assessable,
            'below_threshold_across_full_set': full,
            'full_set_fraction': full/len(rows) if rows and assessable else None,
            'features_with_nonfinite_width': sum(bool(row['w_nonfinite_units']) for row in rows.values()),
            'features_with_nonfinite_alternative': sum(bool(row['nonfinite_alternative_units']) for row in rows.values()),
            'features_without_defined_ratio': sum(row['w_over_iqr_max'] is None for row in rows.values()),
            'max_over_units_w_over_iqr': {'median_over_features': float(np.median(maxima)) if maxima else None,
                                          'max_over_features': float(max(maxima)) if maxima else None},
            'families_with_features_not_reuse_safe': sorted({row['family'] for row in rows.values()
                                                             if not row['reuse_safe']}),
            'families_with_features_not_below_threshold_across_full_set': sorted(
                {row['family'] for row in rows.values() if row['below_threshold_across_full_set'] is False}),
            'not_reuse_safe_features': sorted(name for name, row in rows.items() if not row['reuse_safe']),
            'not_below_threshold_across_full_set_features': sorted(
                name for name, row in rows.items() if row['below_threshold_across_full_set'] is False),
            'by_family': by_family, 'features': rows, 'excluded': excluded}


def icc_for_group(units, names, planned, anatomical=False):
    """ICC(2,1) per feature between the primary-pair values across a group's evaluated sources (Section 6.4).

    Only for groups with at least 10 unresolved (planned) sources, and only when at least 10 of them are evaluated;
    otherwise "not estimable (n < 10)" with n reported (also for the smaller groups and the anatomical arm)."""
    import pandas as pd
    import pingouin
    pingouin.options['round.column.CI95%'] = None
    evaluated = [unit for unit in units if analysable(unit)]
    out = {}
    for name in names:
        base = {'n': len(evaluated), 'n_planned': planned}
        if anatomical or planned < ICC_MINIMUM:
            out[name] = dict(base, status='not estimable (n < 10)')
            continue
        pairs = [tuple(unit['metrics']['primary_values'][alternative].get(name, math.nan)
                       for alternative in unit['metrics']['primary_values']) for unit in evaluated]
        if len(pairs) < ICC_MINIMUM:
            out[name] = dict(base, status='not estimable (n < 10)',
                             note=f'{len(pairs)} of {planned} unresolved sources evaluated')
            continue
        if not all(finite(x) and finite(y) for x, y in pairs):
            out[name] = dict(base, status='not estimable (nonfinite value)')
            continue
        if float(np.var([(x+y)/2 for x, y in pairs])) == 0.:
            out[name] = dict(base, status='not estimable (zero between-source variance)')
            continue
        if all(x == y for x, y in pairs):
            out[name] = dict(base, status='perfect agreement (W = 0 in every source)', icc=1.0, band=koo_li(1.0),
                             ci95=None, ci_lower_band=None,
                             ci95_status='not defined: W = 0 in every source (zero residual and between-alternative '
                                         'variance)')
            continue
        n = len(pairs)
        data = pd.DataFrame({'target': list(range(n))*2, 'rater': ['first']*n+['second']*n,
                             'value': [x for x, _ in pairs]+[y for _, y in pairs]})
        with warnings.catch_warnings(record=True) as caught, np.errstate(all='ignore'):
            warnings.simplefilter('always')
            table = pingouin.intraclass_corr(data=data, targets='target', raters='rater', ratings='value')
        row = table.set_index('Type').loc['ICC2']
        icc = float(row['ICC'])
        low, high = (float(v) for v in row['CI95%'])
        if not math.isfinite(icc):
            out[name] = dict(base, status='not estimable (undefined)')
            continue
        entry = dict(base, icc=icc, band=koo_li(icc), numerical_warnings=len(caught))
        if math.isfinite(low) and math.isfinite(high) and low <= high:
            entry.update(status='estimated', ci95=[low, high], ci_lower_band=koo_li(low))
        else:
            entry.update(status='estimated (CI not defined)', ci95=None, ci_lower_band=None,
                         ci95_status='not defined: degenerate F statistic (residual variance near 0)')
        out[name] = entry
    return out


def icc_summary(names, estimates, n_evaluated=None, n_planned=None):
    """T-E1.1 ICC counts over the evaluated features of a row: point-estimate bands, CI-lower-bound bands, statuses, and
    the number of evaluated and planned sources the estimates rest on."""
    statuses, bands, lower = {}, {band: 0 for band in BANDS}, {band: 0 for band in BANDS}
    for name in names:
        estimate = estimates.get(name) or {'status': 'not computed'}
        statuses[estimate['status']] = statuses.get(estimate['status'], 0)+1
        if estimate.get('band') in bands:
            bands[estimate['band']] += 1
        if estimate.get('ci_lower_band') in lower:
            lower[estimate['ci_lower_band']] += 1
    return {'features': len(names), 'point_estimate_band': bands, 'ci_lower_bound_band': lower, 'status': statuses,
            'n_evaluated_sources': n_evaluated, 'n_planned_sources': n_planned}


def spearman_for_group(units, names):
    from scipy.stats import spearmanr
    evaluated = [unit for unit in units if analysable(unit)]
    out = {}
    for name in names:
        pairs = [tuple(unit['metrics']['primary_values'][alternative].get(name, math.nan)
                       for alternative in unit['metrics']['primary_values']) for unit in evaluated]
        if len(pairs) < 3 or not all(finite(x) and finite(y) for x, y in pairs) or \
                len({x for x, _ in pairs}) < 2 or len({y for _, y in pairs}) < 2:
            out[name] = None
            continue
        rho = spearmanr([x for x, _ in pairs], [y for _, y in pairs]).statistic
        out[name] = float(rho) if math.isfinite(rho) else None
    return out


def p_s(unit, iqr_by_group):
    """Section 6.4: P_s = fraction of features with W > 0.10 x IQR in unit s (a nonfinite W counts as exceeding), over
    the features with a positive, finite IQR and a finite realised value. The fraction of features not reuse-safe in
    the unit (W >= 0.10 x IQR, a nonfinite W, or a nonfinite admissible value) is reported next to it."""
    metrics = unit['metrics']
    if not analysable(unit):
        return None
    counted = exceeded = 0
    statuses = []
    for name in metrics['features']:
        status, _, iqr = pair_status(unit, name, iqr_by_group)
        if status != 'excluded':
            statuses.append(status)
        if iqr is None or not finite(metrics['realised'].get(name, math.nan)):
            continue
        counted += 1
        w = metrics['width'].get(name, math.nan)
        exceeded += (not finite(w)) or w > PRIMARY_THRESHOLD*iqr
    failing = sum(status == 'fail' for status in statuses)
    return {'features': counted, 'exceeding': exceeded, 'P_s': exceeded/counted if counted else None,
            'definition': 'W > 0.10 x IQR; a nonfinite W counts as exceeding',
            'features_classified': len(statuses), 'not_reuse_safe': failing,
            'fraction_not_reuse_safe': failing/len(statuses) if statuses else None}


# Assembly.

def series_label(series):
    if '|' not in series:
        return series.replace('PyRadiomics ', '')
    engine, collection, workflow = series.split('|')
    collection = collection.split('_', 1)[-1]
    workflow = workflow.replace('linear_1p5', 'linear 1.5 mm').replace('cubic_2', 'cubic 2 mm').replace('_mr', '') \
        .replace('_ct', '').replace('isotropic_0p8mm', '0.8 mm').replace('isotropic_1mm', '1 mm') \
        .replace('isotropic_2mm', '2 mm')
    return f'{ENGINE_NAMES.get(engine, engine)} {collection} {workflow}'


def describe(spec, group):
    """The group written into [mechanism] of the Section 6.6 sentence."""
    label = spec['label']
    if spec['level'] == 'group' and group:
        text = series_label(group)
        if spec['stratum'] == 'c':
            text += ', '+('crop-dependent' if 'crop-dependent' in label else 'crop-invariant')+' slots'
        return text
    fixed = {'MIRP all': 'MIRP, all Heart groups',
             'MIRP slots M3a+M3b': 'MIRP slots with exact float32 midpoints and straddles (M3a+M3b)',
             'MIRP slots M3b': 'MIRP slots with straddles only (M3b)',
             'MIRP slots M3a': 'MIRP slots with exact float32 midpoints only (M3a)',
             'PyRadiomics all': 'PyRadiomics, all groups',
             'PyRadiomics crop-dependent': 'PyRadiomics crop-dependent slots, all groups',
             'PyRadiomics crop-invariant': 'PyRadiomics crop-invariant slots, all groups'}
    if label in fixed:
        return fixed[label]
    return label.replace('Anatomical ', 'the anatomical challenge, ')


def sentence(mechanism, descriptor, summary, engine):
    """Section 6.6 fixed template and empirical rule wording (see the module docstring for k, m and the wording)."""
    n, k = summary['features_evaluated'], summary['below_threshold_across_full_set']
    planned, m = summary['units_planned'], summary['units_fully_evaluated']
    full_families = summary['families_with_features_not_below_threshold_across_full_set']
    primary_families = summary['families_with_features_not_reuse_safe']
    slots = f'{m}' if m == planned else f'{m} fully evaluated of the {planned}'
    text, status = None, None
    if n and m:
        percent = f'{100*k/n:.1f}'
        text = (f'Under {mechanism} in {descriptor}, {k}/{n} features ({percent} %) varied by less than 10 % of the '
                f'between-source interquartile range across all admissible alternatives in all {slots} unresolved '
                f'slots; {family_list(full_families)} contained features that did not.')
        status = 'template written'
    elif n:
        # No unit has its complete admissible set: "across all admissible alternatives" cannot be assessed, k is not
        # computable, and no sentence is written; the primary-pair k and n are reported instead.
        status = (f'template not applicable: no unresolved slot fully evaluated (0 of {planned}); k (full set) not '
                  f'computable; primary pair: {summary["reuse_safe"]}/{n} features reuse-safe in '
                  f'{summary["units_evaluated"]} evaluated of the {planned} slots')
    full_text = family_list(full_families, 'none') if k is not None else \
        'not assessable (no unresolved slot fully evaluated)'
    if summary['complete'] and n and summary['reuse_safe'] == n and k == n:
        rule, wording = 'empirically inconsequential', INCONSEQUENTIAL
    elif n and (summary['reuse_safe'] < n or (k is not None and k < n)):
        # 'not reuse-safe' only if a feature fails the Section 6.4 (primary-pair) criterion; a row whose features are all
        # reuse-safe but whose full admissible range reached 0.10 x IQR is labelled by that criterion instead.
        rule = 'not reuse-safe' if summary['reuse_safe'] < n else 'full admissible range reached 0.10 x IQR'
        wording = (f'not reuse-safe families: {family_list(primary_families, "none")}; families with features whose '
                   f'full admissible range reached 0.10 x IQR: {full_text}; {ADVICE}')
        if not summary['complete']:
            wording += f' ({m} of {planned} unresolved slots fully evaluated)'
    else:
        rule = 'not fully evaluable'
        wording = (f'not fully evaluable ({m} of {planned} unresolved slots fully evaluated); not described as '
                   f'empirically inconsequential; {ADVICE}')
    failing = set(summary['not_reuse_safe_features']) | set(summary['not_below_threshold_across_full_set_features'])
    qualifier = MONTE_CARLO_QUALIFIER if engine == 'mirp' and failing and \
        failing <= set(MIRP_MONTE_CARLO_FEATURES) else None
    return {'sentence': text, 'sentence_status': status, 'empirical_rule': rule, 'empirical_rule_wording': wording,
            'monte_carlo_qualifier': qualifier, 'descriptor': descriptor, 'k_full_set': k,
            'k_primary_pair': summary['reuse_safe'], 'n_features': n, 'm_slots_fully_evaluated': m,
            'M_slots_planned': planned, 'units_evaluated_primary_pair': summary['units_evaluated'],
            'units_not_evaluated': summary['units_not_evaluated'], 'incomplete_full_sets': summary['incomplete_full_sets'],
            'not_reuse_safe_families': primary_families, 'families_failing_full_set_criterion': full_families,
            'full_set_criterion_assessable': summary['full_set_criterion_assessable']}


def analyse_all(plan, ledger, values, states, native_groups, anatomical_groups):
    passing = {group: spread for group, spread in anatomical_groups.items() if spread.get('spread_gate_passed')}
    iqr = {group: group_iqr(spread) for group, spread in {**native_groups, **passing}.items()}
    units = build_units(plan, ledger, values, states, anatomical_groups)
    for unit in units:
        unit['stratum'] = stratum_of(unit)
    planned_by_group = {}
    for unit in units:
        planned_by_group[unit['group']] = planned_by_group.get(unit['group'], 0)+1
    icc, spearman = {}, {}
    for group in sorted(planned_by_group):
        members = [u for u in units if u['group'] == group]
        names = sorted(set().union(*[set(u['metrics'].get('features', [])) for u in members]))
        icc[group] = icc_for_group(members, names, len(members), anatomical=members[0]['kind'] == 'anatomical')
        spearman[group] = spearman_for_group(members, names)
    rows, per_feature, sentences = [], [], []
    for spec in subsets(units, anatomical_groups):
        selection, level, status, stratum = spec['units'], spec['level'], spec['status'], spec['stratum']
        groups = sorted({u['group'] for u in selection})
        group = groups[0] if level == 'group' and len(groups) == 1 else None
        whole_group = group is not None and len(selection) == planned_by_group.get(group, -1)
        collection_workflow = group.split('|')[1:] if group else ['several', 'several']
        descriptor = describe(spec, group)
        summary = evaluate_subset(selection, iqr, spec['engine'])
        row = {'stratum': stratum, 'subset': spec['label'], 'level': level, 'group': group,
               'mechanism': MECHANISMS[spec['mechanism']], 'engine': ENGINE_NAMES[spec['engine']],
               'collection': collection_workflow[0], 'workflow': collection_workflow[1], 'status': status,
               'descriptor': descriptor}
        if stratum == 'anatomical':
            icc_bands = 'not estimable (n < 10)'
        elif whole_group:
            planned_sources = planned_by_group[group]
            evaluated_sources = sum(analysable(unit) for unit in selection)
            if planned_sources < ICC_MINIMUM:
                icc_bands = 'not estimable (n < 10)'
            elif evaluated_sources < ICC_MINIMUM:
                icc_bands = (f'not estimable (n < 10): {evaluated_sources} of {planned_sources} unresolved sources '
                             'evaluated')
            else:
                icc_bands = icc_summary(sorted(summary['features']), icc.get(group, {}), evaluated_sources,
                                        planned_sources)
        elif any(planned_by_group.get(g, 0) >= ICC_MINIMUM for g in groups):
            icc_bands = 'computed per collection x engine x workflow group (see the group rows)'
        else:
            icc_bands = 'not estimable (n < 10)'
        if status != 'analysed':
            row.update(units_planned=summary['units_planned'], units_evaluated=0, units_fully_evaluated=0,
                       complete=False, units_not_evaluated=summary['units_not_evaluated'], features_evaluated=0,
                       reuse_safe=None, icc_band_counts=icc_bands)
            rows.append(row)
            sentences.append({'stratum': stratum, 'subset': spec['label'], 'level': level, 'descriptor': descriptor,
                              'mechanism': MECHANISMS[spec['mechanism']], 'engine': ENGINE_NAMES[spec['engine']],
                              'sentence': None, 'sentence_status': f'template not applicable: {status}',
                              'status': status, 'units_planned': summary['units_planned'],
                              'units_not_evaluated': summary['units_not_evaluated']})
            continue
        series = spec['label'] if level == 'stratum' else group
        estimates = icc.get(group, {}) if whole_group else {}
        for name, feature_row in summary['features'].items():
            per_feature.append({'stratum': stratum, 'subset': spec['label'], 'level': level, 'series': series,
                                'group': group, 'feature': name, **feature_row,
                                'icc': estimates.get(name) if whole_group else None,
                                'spearman_rho': spearman.get(group, {}).get(name) if whole_group else None})
        row.update({k: v for k, v in summary.items() if k not in ('features', 'excluded')})
        row.update(excluded_features=summary['excluded'], icc_band_counts=icc_bands)
        rows.append(row)
        record = {'stratum': stratum, 'subset': spec['label'], 'level': level, 'mechanism': MECHANISMS[spec['mechanism']],
                  'engine': ENGINE_NAMES[spec['engine']]}
        if summary['features_evaluated']:
            record.update(status='analysed', **sentence(MECHANISMS[spec['mechanism']], descriptor, summary,
                                                        spec['engine']))
        else:
            record.update(status='no feature evaluated', sentence=None, descriptor=descriptor,
                          sentence_status='template not applicable: no feature evaluated',
                          units_planned=summary['units_planned'], units_not_evaluated=summary['units_not_evaluated'])
        if spec['engine'] == 'pyradiomics' and stratum in ('b', 'c'):
            record['known_in_advance'] = known_in_advance_state(summary)
        sentences.append(record)
    return units, iqr, icc, rows, per_feature, sentences


def known_in_advance_state(summary):
    """The note placed next to a PyRadiomics Section 6.6 sentence: VoxelVolume is known in advance (Section 3, item 5)."""
    if VOXEL_VOLUME in summary['features']:
        state = 'reuse-safe' if summary['features'][VOXEL_VOLUME]['reuse_safe'] else 'not reuse-safe'
    elif VOXEL_VOLUME in summary['excluded']:
        state = f"excluded ({summary['excluded'][VOXEL_VOLUME]['reason']})"
    else:
        state = 'not evaluated'
    return {'feature': VOXEL_VOLUME, 'state_in_row': state, 'note': KNOWN_IN_ADVANCE_NOTE,
            'counted_in_k_and_n': VOXEL_VOLUME in summary['features']}


def unit_table(units, iqr, ledger, plan):
    by_unit = {}
    for entry in ledger:
        by_unit.setdefault(entry['unit_key'], []).append(entry)
    rows = []
    for unit in units:
        entries = by_unit.get(unit['unit_key'], [])
        metrics = unit['metrics']
        row = {'unit_key': unit['unit_key'], 'engine': ENGINE_NAMES[unit['engine']], 'group': unit['group'],
               'arm': 'anatomical' if unit['kind'] == 'anatomical' else 'native', 'stratum': unit['stratum'],
               'unit_state': unit['state'], 'evaluable': analysable(unit),
               'full_set_complete': metrics['full_set_complete'], 'full_set_available': len(metrics['full_set_available']),
               'full_set_applicable': len(metrics['full_set_applicable']), 'full_set_missing': metrics['full_set_missing'],
               'P_s': p_s(unit, iqr), 'roi_voxels_realised': unit.get('roi_voxels'), 'item_states': {}}
        for entry in entries:
            if entry['engine'] in (unit['engine'], None) or entry['stage'] in ('B', 'R'):
                row['item_states'][entry['item'].split('#', 1)[1]] = entry['final_state']
        if unit['kind'] != 'anatomical':
            result = ((unit['bounds'] or {}).get('result') or {})
            recomputed = result.get('recomputed') or {}
            gates = {}
            for entry in entries:
                if entry['stage'] == 'G':
                    gate = (entry.get('record') or {}).get('result') or {}
                    gates[entry['alternative']] = {'final_state': entry['final_state'], 'reason_code': entry['reason_code'],
                                                   'route': entry['route'], 'route_gate_passed': gate.get('route_gate_passed'),
                                                   'frame_gate_passed': gate.get('frame_gate_passed'),
                                                   'identity': gate.get('identity'),
                                                   'containment_holds': gate.get('containment_holds')}
            row.update(bounds_gate_passed=result.get('gate_passed'), recomputed_counts=recomputed.get('counts'),
                       recorded_counts=recomputed.get('recorded_counts'),
                       counts_equal_recorded=result.get('counts_equal_recorded'),
                       source_frame_equal=result.get('source_frame_equal'),
                       declaration_equal=result.get('declaration_equal'),
                       ambiguous_intensity=recomputed.get('ambiguous_intensity'), bbox=recomputed.get('bbox'),
                       would_be_coverage=result.get('crop_coverage'),
                       crop_dependent_agrees_appendix_b1=result.get('crop_dependent_agrees_appendix_b1'),
                       route_gates=gates,
                       route=next((entry['route'] for entry in entries if entry['stage'] == 'G'
                                   and run_e1.passed(entry, 'route_gate_passed')), None))
            if unit['kind'] == 'mirp':
                row['M3_label_agrees_section_6_1_and_03'] = unit['stratum'].get('agrees_section_6_1_and_03')
        else:
            result = ((unit['regeneration'] or {}).get('result') or {})
            regeneration = next((entry for entry in entries if entry['stage'] == 'R'), None)
            validity = {entry['engine']: {'final_state': entry['final_state'], 'reason_code': entry['reason_code'],
                                          'valid': ((entry.get('record') or {}).get('result') or {}).get('valid')}
                        for entry in entries if entry['stage'] == 'V'}
            applicable = bool(run_e1.passed(regeneration) and result.get('L_and_U_nonempty') and
                              len(validity) == len(run_e1.ENGINES) and
                              all(v['final_state'] == 'completed' and v['valid'] for v in validity.values()))
            row.update(regeneration_gate=result.get('regeneration_gate'), witness_gate=result.get('witness_gate'),
                       recomputed_counts=result.get('counts'),
                       recorded_counts=unit['plan']['frozen']['sampling'], bbox=result.get('bbox'),
                       applicable=applicable, validity=validity,
                       not_applicable_reasons=sorted({e['reason_code'] for e in entries if e['stage'] == 'X'
                                                      and e['engine'] == unit['engine'] and e['reason_code']}))
        rows.append(row)
    return rows


def controls_table(plan, ledger, units, iqr, anatomical_groups):
    by_item = {entry['item']: entry for entry in ledger}
    negative = []
    for unit in plan['units']:
        if unit['arm'] != 'native' or unit['role'] != 'negative_control':
            continue
        bounds = by_item.get(f"{unit['unit_key']}#B") or {}
        gates = [by_item.get(f"{unit['unit_key']}#G:L@{route}") for route in ('primary', 'fallback')]
        gate = next((g for g in gates if g and run_e1.passed(g, 'route_gate_passed')), None)
        result = ((bounds.get('record') or {}).get('result') or {})
        recomputed = result.get('recomputed') or {}
        negative.append({'unit_key': unit['unit_key'], 'engine': ENGINE_NAMES[unit['engine']], 'group': unit['group'],
                         'bounds_gate_passed': result.get('gate_passed'),
                         'bounds_item_state': bounds.get('final_state'),
                         'bounds_reason_code': bounds.get('reason_code'),
                         'source_frame_equal': result.get('source_frame_equal'),
                         'declaration_equal': result.get('declaration_equal'),
                         'recomputed_counts': recomputed.get('counts'),
                         'recorded_counts': recomputed.get('recorded_counts'),
                         'counts_equal_recorded': result.get('counts_equal_recorded'),
                         'L_equals_U_and_no_ambiguous_intensity': result.get('negative_control_bounds'),
                         'extraction_reproduces_frozen_digest': gate is not None,
                         'route': gate['route'] if gate else None,
                         'gate_identity': ((gate or {}).get('record') or {}).get('result', {}).get('identity'),
                         'width_exactly_zero': bool(gate is not None and result.get('gate_passed')),
                         'states': {('primary', 'fallback')[i]: (g or {}).get('final_state') for i, g in enumerate(gates)},
                         'reason_codes': {('primary', 'fallback')[i]: (g or {}).get('reason_code')
                                          for i, g in enumerate(gates)}})
    positive = []
    for unit in units:
        metrics = unit['metrics']
        if not analysable(unit):
            positive.append({'unit_key': unit['unit_key'], 'engine': ENGINE_NAMES[unit['engine']], 'group': unit['group'],
                             'evaluable': False, 'unit_state': unit['state']})
            continue
        entry = {'unit_key': unit['unit_key'], 'engine': ENGINE_NAMES[unit['engine']], 'group': unit['group'],
                 'evaluable': True}
        for control in run_e1.POSITIVE:
            widths = metrics['positive'].get(control, {})
            ratios = [w/iqr[unit['group']][name]['iqr'] if finite(w) else math.inf for name, w in widths.items()
                      if iqr.get(unit['group'], {}).get(name, {}).get('status') == 'ok']
            entry[control] = {'features': len(ratios), 'median_over_iqr': float(np.median(ratios)) if ratios else None,
                              'max_over_iqr': float(max(ratios)) if ratios else None,
                              'features_at_or_above_0.10': sum(r >= PRIMARY_THRESHOLD for r in ratios),
                              'nonfinite': sum(not math.isfinite(r) for r in ratios),
                              'state': metrics['states'].get(control)}
        positive.append(entry)
    spread = [{'group': group, 'planned': value['planned'], 'regeneration_and_witness_gate_passed': value['gate_passed'],
               'usable_spread_units': len(value['usable']), 'spread_gate_passed': value['spread_gate_passed'],
               'status': 'analysed' if value['spread_gate_passed'] else 'spread gate failed'}
              for group, value in sorted(anatomical_groups.items())]
    candidates = candidate_rows(plan, by_item, anatomical_groups)
    summary = {'negative_controls': len(negative),
               'negative_controls_width_exactly_zero': sum(row['width_exactly_zero'] for row in negative),
               'anatomical_candidates': len(candidates),
               'anatomical_candidates_gate_passed': sum(bool(row['gate_passed']) for row in candidates)}
    return {'negative_controls': negative, 'positive_controls': positive, 'anatomical_spread_gate': spread,
            'anatomical_candidates': candidates, 'positive_control_grid': run_e1.POSITIVE_CONTROL_GRID,
            'summary': summary}


RECORDED_COUNT_KEYS = ('candidate_roi_voxels', 'ambiguous_roi_voxels', 'ambiguous_intensity_voxels',
                       'nominal_mismatched_roi_voxels', 'nominal_mismatched_intensity_voxels', 'violating_roi_voxels',
                       'violating_intensity_voxels')


def candidate_rows(plan, by_item, anatomical_groups):
    """One row per regenerated anatomical candidate (Section 6.1; Section 6.7 "any gate failure is reported with the
    slots affected"): item state, regeneration and witness gate criteria, recomputed against recorded counts, NIfTI
    re-read, the realised extraction per engine and whether the candidate is a spread unit for that engine."""
    rows = []
    for unit in plan['units']:
        if unit['arm'] != 'anatomical':
            continue
        key = unit['unit_key']
        regeneration = by_item.get(f'{key}#R') or {}
        result = ((regeneration.get('record') or {}).get('result') or {})
        recorded = ((unit.get('frozen') or {}).get('sampling') or {})
        counts = result.get('counts') or {}
        witness = result.get('frozen_witness') or {}
        row = {'unit_key': key, 'volume_id': unit.get('volume_id'), 'grid': unit.get('grid'), 'role': unit['role'],
               'regeneration_item_state': regeneration.get('final_state', 'missing'),
               'regeneration_reason_code': regeneration.get('reason_code'),
               'regeneration_gate': result.get('regeneration_gate'), 'witness_gate': result.get('witness_gate'),
               'nifti_reread_equal': result.get('nifti_reread_equal'), 'gate_passed': run_e1.passed(regeneration),
               'recomputed_counts': {name: counts.get(name) for name in RECORDED_COUNT_KEYS} if counts else None,
               'recorded_counts': {name: recorded.get(name) for name in RECORDED_COUNT_KEYS},
               'counts_equal_recorded': {name: counts.get(name) == recorded.get(name) for name in RECORDED_COUNT_KEYS}
               if counts else None,
               'witness_status_equal_recorded': witness.get('status') == recorded.get('status') if witness else None,
               'realised_extraction': {}, 'spread_unit': {}, 'validity': {}}
        for engine in run_e1.ENGINES:
            entry = by_item.get(f'{key}#X:{engine}:realised') or {}
            row['realised_extraction'][engine] = {'final_state': entry.get('final_state', 'missing'),
                                                  'reason_code': entry.get('reason_code'),
                                                  'valid': item_valid(entry) if entry else False}
            group = anatomical_groups.get(f"{engine}|{unit['collection']}|{unit['grid']}") or {}
            row['spread_unit'][engine] = unit.get('volume_id') in (group.get('usable') or [])
            if unit['role'] == 'control':
                validity = by_item.get(f'{key}#V:{engine}') or {}
                row['validity'][engine] = {'final_state': validity.get('final_state', 'missing'),
                                           'reason_code': validity.get('reason_code'),
                                           'valid': ((validity.get('record') or {}).get('result') or {}).get('valid')}
        rows.append(row)
    return rows


def gate_csv_rows(controls):
    """Flat rows of T-E1.4_gates.csv: one per negative control and per regenerated anatomical candidate."""
    out = []
    for row in controls['negative_controls']:
        out.append({'unit_key': row['unit_key'], 'kind': 'negative control', 'engine': row['engine'],
                    'item_state': row['bounds_item_state'], 'reason_code': row['bounds_reason_code'],
                    'gate_passed': row['bounds_gate_passed'], 'counts_equal_recorded': row['counts_equal_recorded'],
                    'route_gate_states': row['states'], 'route_gate_reason_codes': row['reason_codes'],
                    'width_exactly_zero': row['width_exactly_zero']})
    for row in controls['anatomical_candidates']:
        out.append({'unit_key': row['unit_key'], 'kind': f"anatomical {row['role']}", 'engine': None,
                    'item_state': row['regeneration_item_state'], 'reason_code': row['regeneration_reason_code'],
                    'gate_passed': row['gate_passed'], 'counts_equal_recorded': row['counts_equal_recorded'],
                    'regeneration_gate_passed': (row['regeneration_gate'] or {}).get('passed'),
                    'witness_gate_passed': (row['witness_gate'] or {}).get('passed'),
                    'realised_extraction': row['realised_extraction'], 'spread_unit': row['spread_unit']})
    return out


def width_maximum(widths):
    values = [w for w in widths if finite(w)]
    if len(values) != len(widths):
        return math.inf
    return max(values) if values else None


def raw_feature(name, units):
    widths = [unit['metrics']['width'].get(name, math.nan) for unit in units]
    relative = [unit['metrics']['relative_width'].get(name) for unit in units
                if unit['metrics']['relative_width'].get(name) is not None]
    maximum = width_maximum(widths)
    order = None if maximum is None or not math.isfinite(maximum) or maximum == 0 else math.floor(math.log10(maximum))
    return {'family': family('mirp', name), 'units': len(widths), 'max_W': maximum,
            'nonfinite_W_units': sum(not finite(w) for w in widths), 'W_exactly_0_in_every_unit': all(w == 0 for w in widths),
            'order_of_magnitude_of_max_W': order, 'max_relative_width': max(relative) if relative else None}


def hypotheses(rows, per_feature, units):
    def row_for(subset):
        return next((row for row in rows if row['subset'] == subset), None)

    def failing_in(subset):
        return sorted({f['feature'] for f in per_feature if f['subset'] == subset and not f['reuse_safe']})

    def complete(row):
        return bool(row and row.get('status') == 'analysed' and row.get('units_evaluated') == row.get('units_planned')
                    and row.get('units_planned'))

    out = {}
    mirp_units = [u for u in units if u['kind'] == 'mirp']
    mirp = row_for('MIRP all')
    if mirp is not None and mirp_units:
        failing = failing_in('MIRP all')
        evaluated = mirp.get('features_evaluated') or 0
        failed = bool(failing)
        reuse_part = 'failed' if failed else 'confirmed' if complete(mirp) and evaluated else 'not fully evaluable'
        group_failing = sorted({f['feature'] for f in per_feature if f['stratum'] == 'a' and f['level'] == 'group'
                                and not f['reuse_safe']})
        monte_carlo = [name for name in failing if name in MIRP_MONTE_CARLO_FEATURES]
        only_monte_carlo = failed and len(monte_carlo) == len(failing)
        evaluated_units = [u for u in mirp_units if analysable(u)]
        names = sorted(set().union(*[set(u['metrics']['width']) for u in evaluated_units])) if evaluated_units else []
        fbn = [name for name in names if '_fbn_' in name]
        fbn_widths = {name: [u['metrics']['width'].get(name, math.nan) for u in evaluated_units] for name in fbn}
        fbn_not_zero = {name: width_maximum(w) for name, w in fbn_widths.items() if not all(x == 0 for x in w)}
        raw = {name: raw_feature(name, evaluated_units) for name in names if raw_intensity(name)}
        by_family = {}
        for name, value in raw.items():
            entry = by_family.setdefault(value['family'], {'features': 0, 'max_W': 0., 'max_W_feature': None,
                                                           'max_relative_width': None})
            entry['features'] += 1
            if value['max_W'] is not None and (entry['max_W_feature'] is None or value['max_W'] > entry['max_W']):
                entry['max_W'], entry['max_W_feature'] = value['max_W'], name
            if value['max_relative_width'] is not None:
                entry['max_relative_width'] = max(entry['max_relative_width'] or 0., value['max_relative_width'])
        small = [name for name, value in raw.items()
                 if value['max_W'] is not None and value['max_W'] < RAW_INTENSITY_ORDER_LIMIT]
        large = [name for name, value in raw.items()
                 if value['max_W'] is not None and not value['max_W'] < RAW_INTENSITY_ORDER_LIMIT]

        def part_verdict(violations, available):
            """H1 parts (ii) and (iii) over the evaluated MIRP units: not confirmed on any violation; confirmed only when
            every planned MIRP unit is evaluated; otherwise not fully evaluable."""
            if violations:
                return 'not confirmed'
            if not available:
                return 'not evaluable'
            return 'confirmed' if complete(mirp) else 'not fully evaluable'
        fbn_part = part_verdict(fbn_not_zero, fbn)
        raw_part = part_verdict(large, raw and len(small)+len(large) == len(raw))
        verdicts = {'100_percent_reuse_safe': reuse_part, 'fixed_bin_number_W_exactly_0': fbn_part,
                    'raw_intensity_of_the_order_of_1e-7': raw_part}
        labels = {'fixed_bin_number_W_exactly_0': 'fixed-bin-number part',
                  'raw_intensity_of_the_order_of_1e-7': 'raw-intensity part'}
        if reuse_part == 'failed':
            status = 'failed'
        elif all(value == 'confirmed' for value in verdicts.values()):
            status = 'confirmed'
        elif reuse_part == 'confirmed':
            status = 'reuse-safe part confirmed; ' + '; '.join(f'{labels[key]} {value}' for key, value in verdicts.items()
                                                               if key in labels and value != 'confirmed')
        else:
            status = 'not fully evaluable'
        geometry = [name for name in names if name.startswith('morph_') and name not in MIRP_INTENSITY_MORPHOLOGY]
        geometry_not_zero = {name: width_maximum([u['metrics']['width'].get(name, math.nan) for u in evaluated_units])
                             for name in geometry if not all(u['metrics']['width'].get(name) == 0 for u in evaluated_units)}
        unit_details = []
        for unit in mirp_units:
            detail = ((((unit.get('bounds') or {}).get('result') or {}).get('recomputed') or {})
                      .get('ambiguous_intensity') or {})
            unit_details.append({'unit_key': unit['unit_key'], 'unit_state': unit['state'],
                                 'dispatched_roi_voxels': unit.get('roi_voxels'),
                                 'monte_carlo_estimator_used': None if unit.get('roi_voxels') is None else
                                 unit['roi_voxels'] >= MONTE_CARLO_MINIMUM_VOXELS,
                                 'ambiguous_intensity_voxels_inside_nominal_roi': detail.get('inside_nominal_roi'),
                                 'not_reuse_safe_monte_carlo_features': sorted(
                                     f['feature'] for f in per_feature if f['subset'] == 'MIRP all' and
                                     f['feature'] in MIRP_MONTE_CARLO_FEATURES and unit['unit_key'] in f['failing_units'])})
        out['H1'] = {
            'status': status, 'part_verdicts': verdicts, 'all_mirp_features_reuse_safe': reuse_part == 'confirmed',
            'rule': 'failed only if a MIRP feature is shown not reuse-safe (Section 6.7 trigger); confirmed only if all '
                    'three parts hold: (i) every planned MIRP unit is evaluated and every evaluated feature is '
                    'reuse-safe, (ii) every fixed-bin-number feature has W = 0 exactly, (iii) every raw-intensity '
                    f'feature has a maximum W below {RAW_INTENSITY_ORDER_LIMIT:g} in its own units (of the order of 1e-7 '
                    'or smaller); otherwise the verdict of each part is reported',
            'storage_aware_tolerance_not_described_as_harmless': failed,
            'storage_aware_tolerance_note': STORAGE_TOLERANCE_NOTE,
            'reuse_safe': mirp.get('reuse_safe'), 'features_evaluated': evaluated,
            'units_planned': mirp.get('units_planned'), 'units_evaluated': mirp.get('units_evaluated'),
            'units_not_evaluated': mirp.get('units_not_evaluated'), 'not_reuse_safe_features': failing,
            'group_rows_agree_with_pooled_row': group_failing == failing,
            'statement_if_failed': STATEMENT_H1_FAILED if failed else None,
            'statement_qualifier': MONTE_CARLO_QUALIFIER if only_monte_carlo else None,
            'monte_carlo': {'features': list(MIRP_MONTE_CARLO_FEATURES), 'minimum_roi_voxels': MONTE_CARLO_MINIMUM_VOXELS,
                            'not_reuse_safe_monte_carlo_features': monte_carlo,
                            'not_reuse_safe_only_monte_carlo_estimates': only_monte_carlo,
                            'note': run_e1.ANALYSIS_REPORTING_NOTES['mirp_monte_carlo_features'], 'units': unit_details},
            'fixed_bin_number': {'features': len(fbn), 'checked_over': 'every _fbn_ feature, including features excluded '
                                                                       'from the reuse-safe fraction (zero IQR)',
                                 'units': len(evaluated_units), 'with_W_exactly_0_in_every_unit': len(fbn)-len(fbn_not_zero),
                                 'every_feature_W_exactly_0': bool(fbn) and not fbn_not_zero,
                                 'features_with_nonzero_or_nonfinite_W': fbn_not_zero},
            'raw_intensity': {'definition': 'non-discretised, intensity-dependent features: stat_, loc_, ivh_ (IVH not '
                                            'discretised), morph_com, morph_integ_int, morph_moran_i, morph_geary_c',
                              'features': len(raw), 'units': len(evaluated_units),
                              'order_limit': RAW_INTENSITY_ORDER_LIMIT,
                              'features_with_max_W_below_1e-6': len(small),
                              'features_with_max_W_at_least_1e-6': {name: raw[name]['max_W'] for name in raw
                                                                    if name not in small},
                              'by_family': by_family, 'per_feature': raw,
                              'units_note': 'W is in the units of each feature (intensity, intensity squared, voxels, '
                                            'mm and so on); compare within a feature, or use the relative width'},
            'pure_geometry_morphology': {'features': len(geometry), 'every_feature_W_exactly_0': not geometry_not_zero,
                                         'features_with_nonzero_W': geometry_not_zero}}
    heart = [row for row in rows if row['stratum'] == 'b' and row['level'] == 'group'
             and (row.get('group') or '').startswith('pyradiomics|Task02_Heart')]
    if heart:
        groups, test_failing, inclusive_failing = {}, {}, {}
        for row in heart:
            features = [f for f in per_feature if f['stratum'] == 'b' and f['group'] == row['group']]
            test = [f for f in features if f['feature'] != VOXEL_VOLUME]
            for f in features:
                if not f['reuse_safe']:
                    inclusive_failing[f['family']] = inclusive_failing.get(f['family'], 0)+1
                    if f['feature'] != VOXEL_VOLUME:
                        test_failing[f['family']] = test_failing.get(f['family'], 0)+1
            groups[row['group']] = {'features_evaluated_without_VoxelVolume': len(test),
                                    'reuse_safe_without_VoxelVolume': sum(f['reuse_safe'] for f in test),
                                    'features_evaluated': row.get('features_evaluated'), 'reuse_safe': row.get('reuse_safe'),
                                    'units_planned': row.get('units_planned'), 'units_evaluated': row.get('units_evaluated')}
        fewer = any(value['reuse_safe_without_VoxelVolume'] < value['features_evaluated_without_VoxelVolume']
                    for value in groups.values())
        status = 'supported' if fewer else 'not supported' if all(complete(row) for row in heart) else \
            'not fully evaluable'
        affected = {row['group']: most_affected([f for f in per_feature if f['stratum'] == 'b' and
                                                 f['group'] == row['group'] and f['feature'] != VOXEL_VOLUME])
                    for row in heart}
        group_verdicts = [value['verdict'] for value in affected.values()]
        overall = 'not evaluable' if not group_verdicts or None in group_verdicts else \
            group_verdicts[0] if len(set(group_verdicts)) == 1 else 'mixed'
        out['H2'] = {'test': f'fewer than 100 % reuse-safe among the features other than {VOXEL_VOLUME}',
                     'status': status, 'fewer_than_100_percent_reuse_safe': fewer, 'groups': groups,
                     'shape_and_size_dependent_most_affected': {
                         'status': 'descriptive; not tested', 'overall': overall, 'groups': affected,
                         'size_dependent_features': list(run_e1.SIZE_DEPENDENT_PYRADIOMICS),
                         'size_dependent_rule': run_e1.SIZE_DEPENDENT_RULE,
                         'rule': 'per Heart group, without VoxelVolume: the shape and size-dependent features against '
                                 'the other features, by the fraction not reuse-safe and by the median of the maximum '
                                 'W/IQR over units; consistent if both are higher, not consistent if neither is, '
                                 'otherwise mixed; overall consistent or not consistent only if every group agrees'},
                     'not_reuse_safe_features_by_family': test_failing,
                     'including_VoxelVolume_known_in_advance': {
                         'fewer_than_100_percent_reuse_safe': any((row.get('reuse_safe') or 0) <
                                                                  (row.get('features_evaluated') or 0) for row in heart),
                         'not_reuse_safe_features_by_family': inclusive_failing},
                     'VoxelVolume': {f['group']: {'w_over_iqr_max': f['w_over_iqr_max'], 'reuse_safe': f['reuse_safe']}
                                     for f in per_feature if f['stratum'] == 'b' and f['level'] == 'group' and
                                     f['feature'] == VOXEL_VOLUME},
                     'VoxelVolume_note': 'known in advance from frozen records (Section 3, item 5); reported as known, '
                                         'not as a test'}
    pyr = row_for('PyRadiomics all')
    if pyr and pyr.get('status') == 'analysed':
        out.update(pyradiomics_statement(pyr))
    dependent, invariant = row_for('PyRadiomics crop-dependent'), row_for('PyRadiomics crop-invariant')
    changes = []
    for unit in units:
        coverage = (((unit.get('bounds') or {}).get('result') or {}).get('crop_coverage')) or {}
        statuses = {name: (value or {}).get('source_roi_definitely_outside_candidate_fov') for name, value in coverage.items()}
        if unit['kind'] == 'pyradiomics' and len(set(statuses.values())) > 1:
            changes.append({'unit_key': unit['unit_key'], 'definitely_outside_L_nominal_U': statuses})
    out['H3'] = {'status': 'descriptive; not tested',
                 'units_with_coverage_changing_across_L_nominal_U_crops': changes,
                 'crop_dependent': None if not dependent else dependent.get('max_over_units_w_over_iqr'),
                 'crop_dependent_units': None if not dependent else
                 {key: dependent.get(key) for key in ('units_planned', 'units_evaluated')},
                 'crop_invariant': None if not invariant else invariant.get('max_over_units_w_over_iqr'),
                 'crop_invariant_units': None if not invariant else
                 {key: invariant.get(key) for key in ('units_planned', 'units_evaluated')}}
    h4 = {}
    for row in rows:
        if row['stratum'] != 'anatomical':
            continue
        failing = failing_in(row['subset'])
        entry = {'status': row['status'], 'reuse_safe': row.get('reuse_safe'),
                 'features_evaluated': row.get('features_evaluated'), 'units_planned': row.get('units_planned'),
                 'units_evaluated': row.get('units_evaluated'), 'complete': row.get('complete'),
                 'not_reuse_safe_features': failing}
        if row['engine'] == 'MIRP':
            entry['not_reuse_safe_only_monte_carlo_estimates'] = bool(failing) and \
                set(failing) <= set(MIRP_MONTE_CARLO_FEATURES)
        h4[row['subset']] = entry
    out['H4'] = {'status': 'no directional prediction', 'rows': h4}
    return out


def most_affected(features):
    """H2, second claim, for one Heart group (descriptive): the shape and size-dependent features (shape family and
    run_e1.SIZE_DEPENDENT_PYRADIOMICS) against the other features, by the fraction not reuse-safe and by the median of
    the maximum W/IQR over units (a nonfinite maximum counts as infinite); with the per-family ranking."""
    size_dependent = set(run_e1.SIZE_DEPENDENT_PYRADIOMICS)

    def focus(row):
        return row['family'] == 'shape' or row['feature'] in size_dependent

    def describe_set(rows):
        ratios = [float(row['w_over_iqr_max']) for row in rows if number(row['w_over_iqr_max'])]
        return {'features': len(rows), 'not_reuse_safe': sum(not row['reuse_safe'] for row in rows),
                'fraction_not_reuse_safe': sum(not row['reuse_safe'] for row in rows)/len(rows) if rows else None,
                'median_max_w_over_iqr': float(np.median(ratios)) if ratios else None,
                'features_with_defined_ratio': len(ratios)}
    shape_size, other = describe_set([f for f in features if focus(f)]), describe_set([f for f in features if not focus(f)])
    comparisons = {}
    for key in ('fraction_not_reuse_safe', 'median_max_w_over_iqr'):
        left, right = shape_size[key], other[key]
        comparisons[key] = None if left is None or right is None else left > right
    if None in comparisons.values():
        verdict = None
    else:
        higher = sum(comparisons.values())
        verdict = 'consistent' if higher == 2 else 'not consistent' if higher == 0 else 'mixed'
    families = {}
    for row in features:
        families.setdefault(row['family'], []).append(row)
    ranking = sorted(({'family': name, **describe_set(rows)} for name, rows in families.items()),
                     key=lambda entry: (-(entry['fraction_not_reuse_safe'] or 0.),
                                        -(entry['median_max_w_over_iqr'] if entry['median_max_w_over_iqr'] is not None
                                          else -math.inf), entry['family']))
    return {'shape_and_size_dependent': shape_size, 'other_features': other, 'higher_for_shape_and_size_dependent':
            comparisons, 'verdict': verdict, 'family_ranking': ranking}


def pyradiomics_statement(row):
    """Section 6.7: "If 100 % of PyRadiomics features are reuse-safe under M1" (the literal trigger: every planned
    PyRadiomics unit evaluated and every evaluated feature reuse-safe), the statement is issued; when the full-set
    criterion of Section 6.6 is not met, the pre-specified qualifier is attached; when withheld, the reason is given."""
    n = row.get('features_evaluated') or 0
    planned, evaluated = row.get('units_planned') or 0, row.get('units_evaluated') or 0
    safe = row.get('reuse_safe') or 0
    every_unit = bool(planned) and evaluated == planned
    trigger = bool(n) and every_unit and safe == n
    k_full, m, complete = row.get('below_threshold_across_full_set'), row.get('units_fully_evaluated'), row.get('complete')
    full_met = bool(trigger and complete and k_full == n)
    qualifier = None
    if trigger and not full_met:
        families = family_list(row.get('families_with_features_not_below_threshold_across_full_set') or [], 'none')
        qualifier = (f'qualifier: across the full admissible set (every member, including the 20 random joint draws) '
                     f'{k_full}/{n} features stayed below 0.10 x IQR in {m} fully evaluated of the {planned} slots; '
                     f'families with features whose full admissible range reached 0.10 x IQR: {families}'
                     if k_full is not None else
                     'qualifier: the full admissible range could not be assessed (no slot fully evaluated)')
    reason = None
    if not trigger:
        reason = (f'not every planned PyRadiomics unit was evaluated ({evaluated} of {planned})' if not every_unit else
                  'no feature evaluated' if not n else f'{n - safe} of {n} evaluated features not reuse-safe')
    return {'statement_if_all_pyradiomics_reuse_safe': STATEMENT_PYRADIOMICS if trigger else None,
            'section_6_7_pyradiomics': {
                'literal_trigger_met': trigger, 'statement': STATEMENT_PYRADIOMICS if trigger else None,
                'qualifier': qualifier, 'full_set_criterion_met': full_met, 'reason_withheld': reason,
                'reuse_safe': safe, 'features_evaluated': n, 'units_planned': planned, 'units_evaluated': evaluated,
                'units_fully_evaluated': m, 'k_full_set': k_full,
                'rule': 'issued when every planned PyRadiomics unit is evaluated and 100 % of the evaluated features are '
                        'reuse-safe (Section 6.4 primary criterion); a pre-specified qualifier is attached when the '
                        'full-set criterion of Section 6.6 is not met; otherwise withheld with its reason'}}


# Outputs.

def write_json(path, value):
    path.write_text(json.dumps(value, indent=1, sort_keys=True, allow_nan=False, default=str)+'\n', encoding='utf-8')


def write_csv(path, rows, columns):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator='\n')
    writer.writerow(columns)
    for row in rows:
        writer.writerow([json.dumps(row.get(column), sort_keys=True, allow_nan=False, default=str)
                         if isinstance(row.get(column), (dict, list)) else row.get(column) for column in columns])
    # Footnote (Section 0.2), written as a comment line after the table body.
    path.write_text(buffer.getvalue()+f'# {LABEL}\n', encoding='utf-8')


def clean(value):
    """JSON-ready copy. Nonfinite numbers become the strings 'inf', '-inf' or 'nan', so that they stay distinct from
    null ("not applicable") and are kept and counted, never imputed (Section 12); numpy scalars become Python ones."""
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (float, np.floating)):
        value = float(value)
        if math.isfinite(value):
            return value
        return 'nan' if math.isnan(value) else ('inf' if value > 0 else '-inf')
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def decade_label(value, _position=None):
    """Plain-text label of a decade tick (no mathtext superscripts, so every character keeps the 8 pt size)."""
    if not number(value) or not value > 0 or not math.isfinite(value):
        return ''
    exponent = math.log10(value)
    rounded = round(exponent)
    if abs(exponent-rounded) > 1e-9:
        return ''
    return f'{10.0**rounded:g}' if -2 <= rounded <= 2 else f'1e{rounded}'


def nonfinite_case(row):
    """A feature drawn at the upper marker: a nonfinite width, or a nonfinite value under an admissible alternative."""
    value = row['w_over_iqr_max']
    return (number(value) and not math.isfinite(value)) or bool(row['nonfinite_alternative_units'])


FIGURE_PANELS = (('a', 'a', 'group', None, 'MIRP, float32 storage ties (M3), by group'),
                 ('b', 'b', 'group', None, 'PyRadiomics, nearest-neighbour mask ties (M1), by group'),
                 ('c', 'c', 'stratum', None, 'PyRadiomics, crop-dependent against crop-invariant slots'),
                 ('anatomical_pyradiomics', 'anatomical', 'group', 'pyradiomics|',
                  'anatomical challenge (SimpleITK ties along z), PyRadiomics, by grid'),
                 ('anatomical_mirp', 'anatomical', 'group', 'mirp|',
                  'anatomical challenge (SimpleITK ties along z), MIRP, by grid'))


def figure(per_feature, path_pdf, path_png):
    """F-E1: per-feature maximum over units of W/IQR, by family and stratum (log scale; zero widths at a marked floor;
    nonfinite widths and nonfinite admissible values as filled markers at a marked ceiling), with the 0.10 line and
    the erosion and dilation reference distributions (per family: range over features of the maximum over units of
    the positive-control width / IQR, median marked). Panels are lettered; their content is given in the caption."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import ticker
    from matplotlib.lines import Line2D
    from matplotlib.text import Text
    plt.rcParams.update({'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8, 'xtick.labelsize': 8,
                         'ytick.labelsize': 8, 'legend.fontsize': 8, 'pdf.fonttype': 42, 'ps.fonttype': 42,
                         'font.family': 'DejaVu Sans', 'axes.formatter.use_mathtext': False})
    chosen = {key: [f for f in per_feature if f['stratum'] == stratum and f['level'] == level
                    and not (stratum == 'c' and 'crop-' not in f['subset'])
                    and (prefix is None or (f['group'] or '').startswith(prefix))]
              for key, stratum, level, prefix, _ in FIGURE_PANELS}
    present = [(key, text) for key, _, _, _, text in FIGURE_PANELS if chosen[key]]
    letters = 'abcdefgh'
    order = list(PYRADIOMICS_FAMILIES)+[prefix[:-1] for prefix in MIRP_PREFIXES]+['other']
    values = [f['w_over_iqr_max'] for f in per_feature if number(f['w_over_iqr_max'])]
    references = [f['positive_control_over_iqr'][c]['max'] for f in per_feature for c in run_e1.POSITIVE
                  if number(f['positive_control_over_iqr'][c]['max'])]
    positive = [v for v in values+references if math.isfinite(v) and v > 0]
    floor = 10**math.floor(math.log10(min(positive)))/10 if positive else 1e-6
    top = max(positive+[PRIMARY_THRESHOLD])
    ceiling = 10**(math.floor(math.log10(top))+2)
    markers = ['o', 's', '^', 'D', 'v', 'P', 'X', '*']
    colours = ['#1b6ca8', '#c0392b', '#2e8b57', '#7d3c98', '#d68910', '#555555']
    count = max(len(present), 1)
    panel_height = min(2.1, ((MAX_FIGURE_HEIGHT_MM-4.)/25.4-.3)/count)  # 4 mm margin below the 234 mm maximum
    fig, axes = plt.subplots(count, 1, figsize=(FIGURE_WIDTH_MM/25.4, panel_height*count+.3), squeeze=False)
    drawn_nonfinite = not_drawn = 0
    for number_panel, (axis, (key, _)) in enumerate(zip(axes[:, 0], present)):
        rows = chosen[key]
        families = [name for name in order if any(f['family'] == name for f in rows)]
        series = sorted({f['series'] for f in rows})
        panel_nonfinite = False
        for index, name in enumerate(series):
            selected = [f for f in rows if f['series'] == name]
            offset = (index-(len(series)-1)/2)*.6/max(len(series), 1)
            marker, colour = markers[index % len(markers)], colours[index % len(colours)]
            regular = [f for f in selected if not nonfinite_case(f) and number(f['w_over_iqr_max'])]
            special = [f for f in selected if nonfinite_case(f)]
            not_drawn += sum(not nonfinite_case(f) and not number(f['w_over_iqr_max']) for f in selected)
            axis.scatter([families.index(f['family'])+offset-.1 for f in regular],
                         [floor if f['w_over_iqr_max'] <= 0 else f['w_over_iqr_max'] for f in regular], s=9,
                         marker=marker, facecolors='none', edgecolors=colour, linewidths=.7, label=series_label(name))
            if special:
                panel_nonfinite = True
                drawn_nonfinite += len(special)
                axis.scatter([families.index(f['family'])+offset-.1 for f in special], [ceiling]*len(special), s=14,
                             marker=marker, facecolors=colour, edgecolors=colour, linewidths=.7)
        for control, style, shift in (('erosion', '--', .3), ('dilation', ':', .38)):
            for index, name in enumerate(families):
                spread = [f['positive_control_over_iqr'][control]['max'] for f in rows if f['family'] == name
                          and number(f['positive_control_over_iqr'][control]['max'])
                          and math.isfinite(f['positive_control_over_iqr'][control]['max'])]
                if spread:
                    low, mid, high = (max(float(v), floor) for v in (min(spread), np.median(spread), max(spread)))
                    axis.vlines(index+shift, low, high, colors='black', linestyles=style, linewidth=.9)
                    axis.plot([index+shift-.04, index+shift+.04], [mid, mid], color='black', linewidth=.9)
        axis.axhline(PRIMARY_THRESHOLD, color='black', linewidth=1.1, linestyle='-')
        axis.axhline(floor, color='grey', linewidth=.6, linestyle='-.')
        if panel_nonfinite:
            axis.axhline(ceiling, color='grey', linewidth=.6, linestyle=':')
        axis.set_yscale('log')
        axis.set_ylim(floor/3, ceiling*3 if panel_nonfinite else max(top, PRIMARY_THRESHOLD)*3)
        axis.yaxis.set_major_locator(ticker.LogLocator(base=10, numticks=6))
        axis.yaxis.set_minor_locator(ticker.NullLocator())
        axis.yaxis.set_major_formatter(ticker.FuncFormatter(decade_label))
        axis.set_xticks(range(len(families)))
        axis.set_xticklabels(families)
        axis.set_xlim(-.6, len(families)-.4)
        axis.set_ylabel('max W / IQR')
        axis.text(-.09, 1., letters[number_panel], transform=axis.transAxes, fontsize=8, fontweight='bold',
                  va='bottom', ha='right')
        handles, labels = axis.get_legend_handles_labels()
        handles += [Line2D([0], [0], color='black', linewidth=1.1), Line2D([0], [0], color='black', linestyle='--'),
                    Line2D([0], [0], color='black', linestyle=':'), Line2D([0], [0], color='grey', linestyle='-.')]
        labels += ['0.10 x IQR', 'erosion reference', 'dilation reference', 'W = 0 (floor)']
        if panel_nonfinite:
            handles.append(Line2D([0], [0], color='grey', linestyle=':', marker='o', markerfacecolor='black',
                                  markeredgecolor='black', markersize=4))
            labels.append('filled: nonfinite (ceiling)')
        axis.legend(handles, labels, loc='upper left', bbox_to_anchor=(1.01, 1.), frameon=False, borderaxespad=0.)
    fig.tight_layout()
    fig.savefig(path_pdf, metadata={'Title': 'F-E1', 'Subject': LABEL})
    fig.savefig(path_png, dpi=300, metadata={'Title': 'F-E1', 'Description': LABEL})
    texts = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    size = fig.get_size_inches().tolist()
    record = {'width_mm': size[0]*25.4, 'height_mm': size[1]*25.4, 'maximum_height_mm': MAX_FIGURE_HEIGHT_MM,
              'zero_floor': floor, 'nonfinite_ceiling': ceiling, 'features_drawn_at_nonfinite_ceiling': drawn_nonfinite,
              'features_without_defined_ratio_not_drawn': not_drawn,
              'minimum_font_pt_measured': min(t.get_fontsize() for t in texts) if texts else None,
              'mathtext_labels': any(t.get_text().count('$') >= 2 for t in texts),
              'panels': [{'letter': letters[i], 'content': text} for i, (_, text) in enumerate(present)]}
    plt.close(fig)
    return record


def caption_text(figure_record):
    panels = ' '.join(f"({panel['letter']}) {panel['content'][0].upper()}{panel['content'][1:]}."
                      for panel in figure_record['panels'])
    return (f'{LABEL} Per-feature maximum over unresolved units of the primary admissible width W divided by the '
            'between-source interquartile range (IQR), by feature family (log scale). Zero widths are drawn at the '
            'dash-dot floor; features with a nonfinite width or a nonfinite value under an admissible alternative are '
            'drawn as filled markers at the dotted ceiling. Solid line: 0.10 x IQR. Dashed and dotted vertical lines: '
            'range over the features of a family of the maximum one-voxel erosion and dilation widths / IQR, with the '
            f'median marked ({run_e1.POSITIVE_CONTROL_GRID.rstrip(".")}). {panels}')


def feature_counts(plan, values):
    """Feature counts per engine of every stored output, against Section 1.5 item 8 (107 and 177)."""
    engines = {unit['unit_key']: unit.get('engine') for unit in plan['units']}
    counts = {}
    for (unit_key, engine, _), features in values.items():
        name = engine or engines.get(unit_key)
        counts.setdefault(name, {}).setdefault(len(features), 0)
        counts[name][len(features)] += 1
    return {engine: {'counts': {str(k): v for k, v in sorted(found.items())}, 'expected': EXPECTED_FEATURES.get(engine),
                     'all_expected': set(found) == {EXPECTED_FEATURES.get(engine)}}
            for engine, found in counts.items()}


def run_analysis(inputs, output_dir, *, check_sha=True, environment=None):
    output_dir = Path(output_dir)
    staging = output_dir.with_name(output_dir.name+'.staging')
    if output_dir.exists() or staging.exists():
        raise ValueError('The E1 analysis folder or its staging folder already exists.')
    plan = inputs['plan']
    ledger = resolved_ledger(inputs['ledger'], inputs.get('records_dir'))
    completeness = ledger_completeness(plan, ledger) if 'items' in plan else None
    values, states = extraction_values(plan, ledger, inputs['vector_dir'], check_sha)
    native_groups = native_spread(inputs['e0b_gate'], inputs['e0b_ledgers'], inputs['e0b_vector_dir'], check_sha)
    anatomical_groups = anatomical_spread(plan, ledger, values)
    units, iqr, icc, rows, per_feature, sentences = analyse_all(plan, ledger, values, states, native_groups,
                                                                anatomical_groups)
    units_rows = unit_table(units, iqr, ledger, plan)
    controls = controls_table(plan, ledger, units, iqr, anatomical_groups)
    strata = stratum_agreement(units)
    run_execution = inputs.get('execution') or {}
    execution = dict({'attempt': 'first', 'interrupted': None, 'closed_out_utc': None, 'final_state_counts': None},
                     **run_execution)
    execution.update(ledger_completeness=completeness,
                     note='every planned item keeps its final state; units whose items did not complete stay in their '
                          'denominators as not evaluated')
    decision = {'label': LABEL, 'label_full': LABEL_FULL, 'protocol_sections': ['6.5', '6.6', '6.7'],
                'decision_sentences': sentences, 'hypotheses': hypotheses(rows, per_feature, units),
                'execution': execution, 'stratum_recomputation': strata, 'value_convention': VALUE_CONVENTION,
                'status_semantics': 'unchanged; an empirically benign unresolved state is not an accepted state'}
    spread_summary = {group: {'planned': value['planned'], 'usable': len(value['usable']), 'unusable': value['unusable'],
                              'shortfall_from_12': value.get('shortfall'),
                              'spread_gate_passed': value.get('spread_gate_passed')}
                      for group, value in {**native_groups, **anatomical_groups}.items()}
    staging.mkdir(parents=True)
    tables = {
        'T-E1.1': {'label': LABEL, 'label_full': LABEL_FULL, 'content': 'Per stratum x engine x collection x workflow',
                   'rows': rows, 'spread_units': spread_summary, 'execution': execution,
                   'stratum_recomputation': strata, 'value_convention': VALUE_CONVENTION},
        'T-E1.2': {'label': LABEL, 'label_full': LABEL_FULL, 'content': 'Per feature', 'rows': per_feature,
                   'value_convention': VALUE_CONVENTION},
        'T-E1.3': {'label': LABEL, 'label_full': LABEL_FULL, 'content': 'Per unit', 'rows': units_rows,
                   'value_convention': VALUE_CONVENTION},
        'T-E1.4': {'label': LABEL, 'label_full': LABEL_FULL, 'content': 'Negative and positive controls', **controls,
                   'value_convention': VALUE_CONVENTION}}
    for name, table in tables.items():
        write_json(staging/f'{name}.json', clean(table))
    write_csv(staging/'T-E1.1.csv', clean(rows), ['stratum', 'subset', 'level', 'group', 'status', 'mechanism', 'engine',
                                                  'collection', 'workflow', 'units_planned', 'units_evaluated',
                                                  'units_fully_evaluated', 'complete', 'features_evaluated',
                                                  'features_excluded', 'reuse_safe', 'reuse_safe_fraction',
                                                  'below_threshold_across_full_set', 'features_with_nonfinite_width',
                                                  'max_over_units_w_over_iqr', 'icc_band_counts', 'by_family',
                                                  'units_not_evaluated', 'incomplete_full_sets'])
    write_csv(staging/'T-E1.2.csv', clean(per_feature), ['stratum', 'subset', 'level', 'group', 'feature', 'family',
                                                         'units', 'w_over_iqr_max', 'w_over_iqr_median', 'icc',
                                                         'reuse_safe', 'reuse_safe_at', 'full_set_range_over_iqr_max',
                                                         'full_set_range_over_iqr_median',
                                                         'below_threshold_across_full_set', 'positive_control_over_iqr',
                                                         'relative_width', 'nonfinite_alternative_units',
                                                         'w_nonfinite_units', 'excluded_pairs',
                                                         'native_monte_carlo_estimate', 'known_in_advance',
                                                         'spearman_rho'])
    write_csv(staging/'T-E1.3.csv', clean(units_rows), ['unit_key', 'engine', 'group', 'arm', 'unit_state', 'stratum',
                                                        'evaluable', 'recomputed_counts', 'recorded_counts', 'P_s',
                                                        'would_be_coverage', 'route', 'full_set_available',
                                                        'full_set_applicable', 'item_states'])
    write_csv(staging/'T-E1.4.csv', clean(controls['negative_controls']+controls['positive_controls']),
              ['unit_key', 'engine', 'group', 'bounds_gate_passed', 'extraction_reproduces_frozen_digest',
               'width_exactly_zero', 'erosion', 'dilation'])
    write_csv(staging/'T-E1.4_gates.csv', clean(gate_csv_rows(controls)),
              ['unit_key', 'kind', 'engine', 'item_state', 'reason_code', 'gate_passed', 'regeneration_gate_passed',
               'witness_gate_passed', 'counts_equal_recorded', 'route_gate_states', 'route_gate_reason_codes',
               'width_exactly_zero', 'realised_extraction', 'spread_unit'])
    write_json(staging/'decision.json', clean(decision))
    figure_record = figure(per_feature, staging/'F-E1.pdf', staging/'F-E1.png')
    (staging/'F-E1_caption.txt').write_text(caption_text(figure_record)+'\n', encoding='utf-8')
    record = {'schema': 'radaccord-revision-e1-analysis-record-1', 'label': LABEL, 'label_full': LABEL_FULL,
              'analysed_utc': datetime.now(timezone.utc).isoformat(), 'inputs': inputs.get('hashes', {}),
              'analysis_code_sha256': sha256_file(Path(__file__)), 'run_e1_sha256': sha256_file(SCRIPTS/'run_e1.py'),
              'analysis_code_files': list(ANALYSIS_CODE), 'code_check': inputs.get('code_check'),
              'environment': environment, 'execution': execution, 'figure': figure_record,
              'counts': {'units': len(units), 'rows_T_E1_1': len(rows), 'rows_T_E1_2': len(per_feature)},
              'feature_counts_per_output': feature_counts(plan, values), 'value_convention': VALUE_CONVENTION,
              'outputs_sha256': {path.name: sha256_file(path) for path in sorted(staging.iterdir())}}
    write_json(staging/'analysis_record.json', clean(record))
    leaked = [path.name for path in staging.iterdir() if path.suffix in ('.json', '.csv', '.txt')
              and PATH_PATTERN.search(path.read_text(encoding='utf-8'))]
    if leaked:
        raise ValueError('An analysis output contains a path-like string; the outputs stay in the staging folder and '
                         'are not published.')
    staging.rename(output_dir)
    return {'rows': rows, 'per_feature': per_feature, 'units': units_rows, 'controls': controls, 'decision': decision,
            'figure': figure_record}


def inventory_probe():
    """INVENTORY_PROBE of revision_harness.py, read without importing it (as preflight.py reads it). Its SHA-256 is
    checked against the probe bound in the plan, so a changed probe is refused rather than used."""
    for node in ast.parse((SCRIPTS/'revision_harness.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id == 'INVENTORY_PROBE':
            return ast.literal_eval(node.value)
    raise ValueError('INVENTORY_PROBE is missing from revision_harness.py.')


def environment_check(expected_probe_sha256=None):
    """Section 1.3 for ENV_TOOLS: the inventory, re-recorded now with the run's probe, equals the revision freeze. The
    check is self-contained (preflight.py is not imported), so the analysis runs only code that its own code check
    covers: this file and run_e1.py."""
    freeze_path = ROOT/'protocol'/'revision_2026-12'/'revision_freeze.json'
    probe = inventory_probe()
    probe_sha256 = sha256_bytes(probe.encode('utf-8'))
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory(prefix='radaccord_inventory_') as cwd:
        process = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', '-c', probe], cwd=cwd, check=True,
                                 capture_output=True, text=True, encoding='utf-8')
    record = json.loads(process.stdout)
    expected = freeze['environment_inventories_at_freeze']['ENV_TOOLS']
    return {'environment': 'ENV_TOOLS', 'python': record['python'], 'inventory_sha256': record['inventory_sha256'],
            'inventory_probe_sha256': probe_sha256,
            'inventory_probe_equal_to_run': expected_probe_sha256 is None or probe_sha256 == expected_probe_sha256,
            'revision_freeze_sha256_equal': sha256_file(freeze_path) == FREEZE_SHA256,
            'equal_to_freeze': record['python'] == expected['python']
                               and record['inventory_sha256'] == expected['inventory_sha256']}


def code_check(run_record, deviation=None):
    """Section 1.4: the analysis code (this file and run_e1.py, which supplies the plan constants and conditions) equals
    the SHA-256 recorded in the run record before the run, unless a recorded deviation is named."""
    recorded = run_record.get('code_files_sha256') or {}
    observed = {relative: sha256_file(ROOT/relative) for relative in ANALYSIS_CODE}
    differs = [relative for relative in ANALYSIS_CODE if recorded.get(relative) != observed[relative]]
    recorded_deviation = None
    if differs and deviation:
        text = (ROOT/'protocol'/'revision_2026-12'/'DEVIATIONS.md').read_text(encoding='utf-8')
        recorded_deviation = re.search(rf'^### {re.escape(deviation)}:', text, re.MULTILINE) is not None
    return {'observed': observed, 'recorded_in_run_record': {relative: recorded.get(relative) for relative in ANALYSIS_CODE},
            'differs': differs, 'deviation': deviation if differs else None, 'deviation_recorded': recorded_deviation,
            'passed': not differs or bool(recorded_deviation)}


def earlier_attempts(public_root, private_root, attempt):
    """Section 1.5 item 2: for a technical retry, every earlier attempt must be closed (run record) and interrupted;
    their states are reported with the analysed attempt."""
    if attempt == 'first':
        return []
    number = int(run_e1.attempt_name(attempt).rsplit('_', 1)[1])
    out = []
    for label in ['first']+[f'technical_retry_{k}' for k in range(1, number)]:
        public, _ = run_e1.attempt_folders(public_root, private_root, label)
        state = run_e1.attempt_closed_state(public)
        if state is None or not state['interrupted']:
            raise ValueError(f'The earlier E1 attempt {label} is not closed or was not interrupted.')
        out.append(dict(state, attempt=label, folder=public.name))
    return out


def attempt_reproduction(analysed_ledger, earlier_ledgers):
    """Descriptive check that a technical retry reproduces the extractions an earlier attempt completed: the vector
    SHA-256 of every item completed with a stored vector in both attempts (the vector files name the item)."""
    def vectors(ledger):
        out = {}
        for entry in ledger:
            vector = (((entry.get('record') or {}).get('result') or {}).get('vector') or {})
            if entry.get('final_state') == 'completed' and vector.get('sha256'):
                out[entry['item']] = vector['sha256']
        return out
    analysed = vectors(analysed_ledger)
    result = {}
    for label, ledger in earlier_ledgers.items():
        earlier = vectors(ledger)
        common = sorted(set(earlier) & set(analysed))
        differing = [item for item in common if earlier[item] != analysed[item]]
        result[label] = {'extractions_compared': len(common), 'identical': len(common)-len(differing),
                         'differing_items': differing}
    return result


def study_inputs(roots, attempt='first'):
    revpriv = Path(roots['roots']['REVPRIV'])
    public_root = ROOT/'results'/'revision_2026_12'
    public, private = run_e1.attempt_folders(public_root, revpriv, attempt)
    e0b = ROOT/'results'/'revision_2026_12'/'E0b'
    metadata = json.loads((public/'run_metadata.json').read_text(encoding='utf-8'))
    if metadata.get('attempt', 'first') != attempt:
        raise ValueError('The run metadata belong to another E1 attempt.')
    if sha256_file(public/'plan.json') != metadata['plan_sha256']:
        raise ValueError('The E1 plan differs from the SHA-256 recorded before the first worker.')
    run_record = json.loads((public/'run_record.json').read_text(encoding='utf-8'))
    if sha256_file(public/'ledger.jsonl') != run_record['ledger_sha256']:
        raise ValueError('The E1 ledger differs from its run record.')
    earlier = earlier_attempts(public_root, revpriv, attempt)
    if earlier and any(entry['plan_sha256'] != metadata['plan_sha256'] for entry in earlier):
        raise ValueError('A technical retry must bind the plan of the first attempt (Section 1.5 item 2).')
    earlier_ledgers = {entry['attempt']: read_lines(public_root/entry['folder']/'ledger.jsonl') for entry in earlier}
    plan = run_e1.validate_study_plan(json.loads((public/'plan.json').read_text(encoding='utf-8')))
    ledger = read_lines(public/'ledger.jsonl')
    ledger_completeness(plan, ledger)
    gate_bytes = (e0b/'gate.json').read_bytes()
    ledger_bytes = {engine: (e0b/engine/'cases.jsonl').read_bytes() for engine in run_e1.ENGINES}
    gate = verify_e0b(gate_bytes, ledger_bytes)
    ledgers = {engine: {row['slot']: row for row in (json.loads(line) for line in data.decode('utf-8').splitlines()
                                                     if line.strip())} for engine, data in ledger_bytes.items()}
    hashes = {'plan_sha256': metadata['plan_sha256'], 'ledger_sha256': run_record['ledger_sha256'],
              'e0b_gate_sha256': sha256_bytes(gate_bytes),
              'e0b_ledgers_sha256': {engine: sha256_bytes(data) for engine, data in ledger_bytes.items()}}
    return {'plan': plan, 'ledger': ledger, 'vector_dir': private/'vectors', 'records_dir': private/'records',
            'e0b_gate': gate, 'e0b_ledgers': ledgers, 'e0b_vector_dir': revpriv/'E0b'/'vectors', 'hashes': hashes,
            'run_record': run_record,
            'execution': {'attempt': attempt, 'interrupted': run_record.get('interrupted'),
                          'closed_out_utc': run_record.get('closed_out_utc'),
                          'final_state_counts': run_record.get('final_state_counts'),
                          'launch_stop': run_record.get('launch_stop'),
                          'technical_retry': metadata.get('technical_retry'), 'earlier_attempts': earlier,
                          'earlier_attempts_reproduced_by_this_attempt': attempt_reproduction(ledger, earlier_ledgers)
                          if earlier else None}}, public/'analysis'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--deviation', help='D<n> of the DEVIATIONS.md entry recording a change of the analysis code '
                                            'after the run record was written')
    parser.add_argument('--attempt', default='first', help='first (default) or technical_retry_<n> (Section 1.5 item 2)')
    args = parser.parse_args()
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    inputs, output = study_inputs(roots, args.attempt)
    environment = environment_check(inputs['plan']['code']['inventory_probe_sha256'])
    if not (environment['equal_to_freeze'] and environment['inventory_probe_equal_to_run']
            and environment['revision_freeze_sha256_equal']):
        raise SystemExit('The analysis environment differs from ENV_TOOLS at the revision freeze, the inventory probe '
                         'differs from the one the run used, or the revision freeze record differs.')
    code = code_check(inputs['run_record'], args.deviation)
    if not code['passed']:
        raise SystemExit('The analysis code differs from the SHA-256 recorded in run_record.json; record a deviation '
                         'in DEVIATIONS.md and name it with --deviation.')
    inputs['code_check'] = code
    if output.exists():
        raise SystemExit('The E1 analysis folder already exists.')
    result = run_analysis(inputs, output, environment=environment)
    print(json.dumps({'rows': len(result['rows']), 'decision_sentences': len(result['decision']['decision_sentences'])},
                     indent=1))


if __name__ == '__main__':
    main()
