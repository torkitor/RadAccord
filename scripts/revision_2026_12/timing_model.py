"""E4 timing models (REVISION_PROTOCOL.md Section 9.2, items 1, 2, 3 and 5; Section 9.1 E4c).

Pure functions on the public E4 records; no image is opened and no extraction is run. The analysis
runs in ENV_TOOLS (Section 12). pandas, scipy and statsmodels are imported only inside the functions
that need them, so the record helpers also import in the extraction environments.

  * Group summaries in the Table 4 format (item 1): for each collection x engine x workflow, the
    median, quartiles and range of the source-level medians of the native, audited, added (paired
    difference) and paired log-ratio times. The aggregation is the frozen one
    (scripts/build_prospective_plans.py): the median of each source's measured pairs, then
    numpy.percentile with linear interpolation over sources. Times recorded in unresolved and in
    satisfied executions are summarised descriptively within each engine x workflow.
  * Mixed-effects model (item 2): MixedLM.from_formula("log_ratio ~ 0 + C(group)", groups=source,
    re_formula="1", vc_formula={"cell": "0 + C(cell)"}), fitted by REML; optimisers lbfgs, then
    powell, then nm, each attempt recorded. Estimand exp(beta_g). 95 % CI by a source-level cluster
    bootstrap that resamples sources within collection (B = 2,000, seed 20261201, percentile
    method); non-converged refits are recorded and excluded, and if more than 10 % fail the Wald CI
    becomes primary. Wald CIs and the variance components are also reported.
  * Empirical scaling (item 3): for each engine x workflow, OLS of log(source-median added seconds)
    on log N_g with a collection fixed effect; the same on log N_r; both jointly, with the
    correlation of log N_g and log N_r. Slope CIs: the source bootstrap of item 3 (B = 2,000, seed
    20261202; all fitted sources resampled with replacement, unstratified; a replicate whose design
    is rank-deficient, for example one that draws no source of a collection, is counted as
    degenerate and left out) and the t-based CI. A bootstrap with sources resampled within
    collection (the scheme item 2 names for the mixed model) is reported as a secondary,
    descriptive CI and enters no classification. Sources with a non-positive median added time are
    excluded from the log fits and counted. A slope whose CI includes 1 is "consistent with linear
    cost"; a CI wholly above or below 1 is a departure. The protocol names two CIs without saying
    which one the rule uses; the stricter reading is applied: "consistent with linear cost" only if
    both CIs include 1, and a departure if either CI lies wholly above or below 1. Each CI's own
    classification is kept.
  * Throughput and 1,000-case projections (item 5): S(W) = T(1)/T(W) from the E4c batches, T(W) the
    median of the valid batch makespans (a batch with a mid-batch AC refusal wait has controller
    waiting time inside its makespan and is not a valid T(W); it is listed); the memory-feasible
    pool W_mem = floor(0.8 x 31.12 GiB / maximum observed per-job peak), capped at 12; serial and
    parallel planning arithmetic, labelled [X]. The parallel projection uses the largest measured
    pool not above W_mem (no interpolation between pools); the values for every measured pool are
    kept as well.
"""
from __future__ import annotations

import math
import warnings

import numpy as np

LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
ENGINE_ORDER = ('pyradiomics', 'mirp')
WORKFLOW_ORDER = ('identity', 'linear_1p5', 'cubic_2')
MODALITY_SUFFIXES = ('mr', 'ct', 'generic')
STATES = ('satisfied', 'violated', 'indeterminate', 'unavailable')
UNRESOLVED = ('indeterminate', 'unavailable')
METRICS = ('native', 'audited', 'added', 'log_ratio')

MIXED_FORMULA = 'log_ratio ~ 0 + C(group)'
MIXED_RE_FORMULA = '1'
MIXED_VC_FORMULA = {'cell': '0 + C(cell)'}
OPTIMISERS = ('lbfgs', 'powell', 'nm')
MIXED_BOOTSTRAP_REPLICATES = 2000
MIXED_BOOTSTRAP_SEED = 20261201
WALD_PRIMARY_ABOVE_FAILED_FRACTION = 0.10
SCALING_BOOTSTRAP_REPLICATES = 2000
SCALING_BOOTSTRAP_SEED = 20261202
CI_PERCENTILES = (2.5, 97.5)
HOST_MEMORY_GIB = 31.12
MEMORY_FRACTION = 0.8
WORKER_CAP = 12
PROJECTION_CASES = 1000
BOOTSTRAP_GENERATOR = 'numpy.random.default_rng(seed) (PCG64)'


# ---------------------------------------------------------------- records

def percentile(values, q):
    """Section 12: numpy.percentile with linear interpolation (Hyndman-Fan type 7)."""
    return np.percentile(np.asarray(values, dtype=float), q, method='linear')


def finite(value):
    return value is not None and not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def summary(values):
    """n, median, quartiles and range of the finite values; missing or nonfinite values are counted."""
    values = list(values)
    kept = [float(value) for value in values if finite(value)]
    record = {'n': len(kept), 'n_missing_or_nonfinite': len(values)-len(kept)}
    if not kept:
        return {**record, 'median': None, 'q1': None, 'q3': None, 'minimum': None, 'maximum': None}
    q1, median, q3 = percentile(kept, [25, 50, 75])
    return {**record, 'median': float(median), 'q1': float(q1), 'q3': float(q3),
            'minimum': min(kept), 'maximum': max(kept)}


def median(values):
    kept = [float(value) for value in values if finite(value)]
    return float(percentile(kept, 50)) if kept else None


def workflow_kind(workflow):
    """identity_mr -> identity; linear_1p5_ct -> linear_1p5; cubic_2_mr -> cubic_2."""
    head, _, tail = workflow.rpartition('_')
    return head if head and tail in MODALITY_SUFFIXES else workflow


def grid_voxels(report):
    """N_g of one report: the total declared candidate-grid voxels over its verified checkpoints.

    A checkpoint counts as verified when its record holds the contract that the reference
    computation was evaluated on (radaccord/operators.py verify_operation returns it with every
    evaluated result); an unavailable checkpoint without a contract (for example PyRadiomics
    feature_input:original with roi_crop_depends_on_ambiguous_membership) is not counted.
    """
    total = verified = without = 0
    for checkpoint in (report or {}).get('checkpoints', []) or []:
        contract = checkpoint.get('contract') if isinstance(checkpoint, dict) else None
        shape = contract.get('candidate_shape') if isinstance(contract, dict) else None
        if not isinstance(shape, (list, tuple)) or len(shape) != 3:
            without += 1
            continue
        total += math.prod(int(value) for value in shape)
        verified += 1
    return {'n_g': total if verified else None, 'verified_checkpoints': verified,
            'checkpoints_without_contract': without}


def pair_rows(records):
    """One row per timing-ledger record with the fields used by the models."""
    rows = []
    for record in records:
        report = record.get('report') if isinstance(record.get('report'), dict) else {}
        grid = grid_voxels(report)
        session = record.get('revision_e4_session') if isinstance(record.get('revision_e4_session'), dict) else {}
        warmup = record.get('warmup_comparison') if isinstance(record.get('warmup_comparison'), dict) else {}
        memory = record.get('pair_peak_memory_after') if isinstance(record.get('pair_peak_memory_after'), dict) else {}
        collection = record.get('collection', 'unspecified')
        kind = workflow_kind(record['workflow'])
        native, audited = record.get('baseline_seconds'), record.get('audited_seconds')
        added, log_ratio = record.get('absolute_overhead_seconds'), record.get('paired_log_ratio')
        consistent = None
        if all(finite(value) for value in (native, audited, added, log_ratio)) and native > 0 and audited > 0:
            consistent = added == audited-native and math.isclose(log_ratio, math.log(audited/native),
                                                                  rel_tol=1e-12, abs_tol=1e-12)
        rows.append({
            'slot': record.get('slot'), 'source': record['input_id'], 'collection': collection,
            'engine': record['engine'], 'workflow': record['workflow'], 'workflow_kind': kind,
            'group': f"{collection}|{record['engine']}|{record['workflow']}", 'cell': f"{record['engine']}|{kind}",
            'repeat': record.get('repeat'), 'order': record.get('order'),
            'completed': record.get('completed') is True, 'reason_code': record.get('reason_code'),
            'native': native, 'audited': audited, 'added': added, 'log_ratio': log_ratio,
            'metrics_consistent': consistent, 'state': report.get('status'),
            'n_g': grid['n_g'], 'verified_checkpoints': grid['verified_checkpoints'],
            'checkpoints_without_contract': grid['checkpoints_without_contract'],
            'n_r': (report.get('source') or {}).get('selected_voxels') if isinstance(report.get('source'), dict) else None,
            'measured_unchanged': record.get('native_values_unchanged'),
            'warmup_completed': warmup.get('completed') is True, 'warmup_unchanged': warmup.get('native_values_unchanged'),
            'peak_bytes': memory.get('bytes'),
            'power_compromised': session.get('power_compromised'),
            'background_load_flagged': session.get('background_load_flagged')})
    return rows


def analysable(row):
    """A completed measured pair with finite positive arm times and consistent derived metrics."""
    return row['completed'] and row['metrics_consistent'] is True


def group_key(row):
    return (ENGINE_ORDER.index(row['engine']) if row['engine'] in ENGINE_ORDER else len(ENGINE_ORDER),
            row['collection'],
            WORKFLOW_ORDER.index(row['workflow_kind']) if row['workflow_kind'] in WORKFLOW_ORDER else len(WORKFLOW_ORDER),
            row['workflow'])


def source_medians(rows, metric):
    """{source: median of the metric over the source's rows}, sources in sorted order."""
    values = {}
    for row in rows:
        values.setdefault(row['source'], []).append(row[metric])
    return {source: median(items) for source, items in sorted(values.items())}


# ---------------------------------------------------------------- item 1: Table 4 format

def group_summaries(rows, slot_states=None):
    """Table 4 format per collection x engine x workflow, on the completed measured pairs.

    slot_states: optional [{'group': ..., 'final_state': ...}] from the ledger accounting, adding the
    planned and final-state counts of Section 1.5 item 1 to each group. Every planned group is
    listed, also one without any record (for example when its controller did not run).
    """
    keys = {}
    for row in rows:
        keys.setdefault(row['group'], (row['collection'], row['engine'], row['workflow']))
    for state in slot_states or []:
        collection, engine, workflow = state['group'].split('|')
        keys.setdefault(state['group'], (collection, engine, workflow))
    order = sorted(keys, key=lambda name: group_key({'collection': keys[name][0], 'engine': keys[name][1],
                                                     'workflow': keys[name][2],
                                                     'workflow_kind': workflow_kind(keys[name][2])}))
    groups = []
    for group in order:
        members = [row for row in rows if row['group'] == group]
        used = [row for row in members if analysable(row)]
        collection, engine, workflow = keys[group]
        record = {'group': group, 'collection': collection, 'engine': engine,
                  'workflow': workflow, 'workflow_kind': workflow_kind(workflow),
                  'recorded_pairs': len(members), 'completed_pairs': sum(row['completed'] for row in members),
                  'analysed_pairs': len(used), 'sources': len({row['source'] for row in used}),
                  'exact_preservation_measured': sum(row['measured_unchanged'] is True for row in members if row['completed']),
                  'warmup_pairs_completed': sum(row['warmup_completed'] for row in members),
                  'exact_preservation_warmup': sum(row['warmup_unchanged'] is True for row in members if row['warmup_completed']),
                  'relationship_outcomes': {state: sum(row['state'] == state for row in members if row['completed'])
                                            for state in STATES},
                  'power_compromised_pairs': sum(row['power_compromised'] is True for row in members),
                  'background_load_flagged_pairs': sum(row['background_load_flagged'] is True for row in members),
                  'outside_python_overlap_pairs': (sum(row.get('outside_python_overlap') is True for row in members)
                                                   if any(row.get('outside_python_overlap') is not None for row in members)
                                                   else None),
                  'inconsistent_metric_pairs': sum(row['completed'] and row['metrics_consistent'] is not True
                                                   for row in members)}
        record['source_medians'] = {metric: summary(source_medians(used, metric).values()) for metric in METRICS}
        record['source_medians']['pair_peak_mib'] = summary(
            value/2**20 if finite(value) else None for value in source_medians(used, 'peak_bytes').values())
        if slot_states is not None:
            states = [state for state in slot_states if state['group'] == group]
            record['planned_pairs'] = len(states)
            record['final_states'] = {name: sum(state['final_state'] == name for state in states)
                                      for name in ('completed', 'failed', 'timeout', 'started_without_record',
                                                   'unstarted')}
        groups.append(record)
    return groups


def state_summaries(rows):
    """Descriptive times of satisfied versus unresolved (indeterminate or unavailable) executions."""
    out = []
    cells = sorted({(row['engine'], row['workflow_kind']) for row in rows},
                   key=lambda cell: (ENGINE_ORDER.index(cell[0]) if cell[0] in ENGINE_ORDER else 9,
                                     WORKFLOW_ORDER.index(cell[1]) if cell[1] in WORKFLOW_ORDER else 9))
    categories = (('satisfied', ('satisfied',)), ('unresolved', UNRESOLVED), ('violated', ('violated',)))
    for engine, kind in cells:
        used = [row for row in rows if row['engine'] == engine and row['workflow_kind'] == kind and analysable(row)]
        for name, states in categories:
            members = [row for row in used if row['state'] in states]
            out.append({'engine': engine, 'workflow_kind': kind, 'category': name, 'states': list(states),
                        'pairs': len(members), 'sources': len({row['source'] for row in members}),
                        'source_medians': {metric: summary(source_medians(members, metric).values())
                                           for metric in METRICS}})
    return out


# ---------------------------------------------------------------- item 2: mixed-effects model

def mixed_frame(rows):
    import pandas as pd
    data = [{'log_ratio': float(row['log_ratio']), 'group': row['group'], 'source': row['source'],
             'cell': row['cell'], 'collection': row['collection']} for row in rows if analysable(row)]
    return pd.DataFrame(data, columns=['log_ratio', 'group', 'source', 'cell', 'collection'])


def default_fit(model, method):
    return model.fit(reml=True, method=method)


def fit_mixed(frame, optimisers=OPTIMISERS, fit=default_fit):
    """REML fit with the optimiser fallback; returns (result or None, attempts).

    Each optimiser starts from the statsmodels default start values. An attempt that raises, that
    reports converged = False or that gives a nonfinite fixed effect is recorded and the next
    optimiser is tried. Warning messages are recorded with each attempt.
    """
    from statsmodels.regression.mixed_linear_model import MixedLM
    attempts = []
    for method in optimisers:
        result, error = None, None
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            try:
                model = MixedLM.from_formula(MIXED_FORMULA, groups='source', re_formula=MIXED_RE_FORMULA,
                                             vc_formula=MIXED_VC_FORMULA, data=frame)
                result = fit(model, method)
                converged = bool(result.converged) and bool(np.all(np.isfinite(np.asarray(result.fe_params, float))))
            except Exception as exception:  # recorded; the next optimiser is tried
                converged, error = False, type(exception).__name__
        attempts.append({'method': method, 'converged': converged, 'exception_type': error,
                         'warnings': sorted({f'{type(item.message).__name__}: {item.message}' for item in caught})})
        if converged:
            return result, attempts
    return None, attempts


def group_of(name):
    prefix = 'C(group)['
    return name[len(prefix):-1] if name.startswith(prefix) and name.endswith(']') else name


def mixed_estimates(result):
    """Fixed effects, exp(beta) with Wald 95 % CIs, and the variance components (log scale)."""
    from scipy.stats import norm
    z = float(norm.ppf(0.975))
    names = list(result.fe_params.index)
    beta = np.asarray(result.fe_params, dtype=float)
    se = np.asarray(result.bse_fe, dtype=float)
    estimates = {}
    for name, value, error in zip(names, beta, se):
        low, high = value-z*error, value+z*error
        estimates[group_of(name)] = {'beta': float(value), 'se': float(error), 'ratio': math.exp(value),
                                     'beta_wald_ci': [float(low), float(high)],
                                     'wald_ci': [math.exp(low), math.exp(high)]}
    variance = {'source_intercept': float(np.asarray(result.cov_re)[0, 0]),
                'source_engine_workflow': float(np.asarray(result.vcomp)[0]),
                'residual_repeat': float(result.scale)}
    return {'estimates': estimates, 'variance_components': variance, 'wald_z': z, 'log_likelihood': float(result.llf)}


def resample_sources(frame, rng, strata, parts):
    """One cluster-bootstrap replicate: sources drawn with replacement within each collection.

    Each draw becomes a new cluster (source label 'collection|draw|source'), so a source drawn
    twice contributes two independent clusters.
    """
    import pandas as pd
    pieces, draw = [], 0
    for collection in sorted(strata):
        sources = strata[collection]
        for index in rng.integers(0, len(sources), size=len(sources)):
            piece = parts[sources[index]].copy()
            piece['source'] = f'{collection}|{draw}|{sources[index]}'
            pieces.append(piece)
            draw += 1
    return pd.concat(pieces, ignore_index=True)


def bootstrap_strata(frame):
    strata = {collection: sorted(frame.loc[frame['collection'] == collection, 'source'].unique().tolist())
              for collection in sorted(frame['collection'].unique().tolist())}
    parts = {source: frame[frame['source'] == source] for sources in strata.values() for source in sources}
    return strata, parts


def bootstrap_mixed(frame, groups, replicates=MIXED_BOOTSTRAP_REPLICATES, seed=MIXED_BOOTSTRAP_SEED,
                    fit=default_fit):
    """Source-level cluster bootstrap within collection; returns the replicate ratios and their record."""
    rng = np.random.default_rng(seed)
    strata, parts = bootstrap_strata(frame)
    ratios = np.full((replicates, len(groups)), np.nan)
    methods, failed, absent = {}, [], 0
    for replicate in range(replicates):
        sample = resample_sources(frame, rng, strata, parts)
        result, attempts = fit_mixed(sample, fit=fit)
        if result is None:
            failed.append(replicate)
            continue
        used = attempts[-1]['method']
        methods[used] = methods.get(used, 0)+1
        values = {group_of(name): float(value) for name, value in result.fe_params.items()}
        for column, group in enumerate(groups):
            if group in values:
                ratios[replicate, column] = math.exp(values[group])
            else:
                absent += 1
    return ratios, {'replicates': replicates, 'seed': seed, 'generator': BOOTSTRAP_GENERATOR,
                    'resampling': 'sources with replacement within collection; each draw a new cluster',
                    'strata': {collection: len(sources) for collection, sources in strata.items()},
                    'converged_replicates': replicates-len(failed), 'failed_replicates': len(failed),
                    'failed_replicate_indices': failed, 'failed_fraction': len(failed)/replicates if replicates else None,
                    'optimiser_used_counts': dict(sorted(methods.items())), 'group_estimates_absent': absent}


def mixed_model(rows, replicates=MIXED_BOOTSTRAP_REPLICATES, seed=MIXED_BOOTSTRAP_SEED, fit=default_fit):
    """Item 2 in full: primary REML fit, Wald CIs, variance components and the cluster bootstrap."""
    frame = mixed_frame(rows)
    record = {'formula': MIXED_FORMULA, 'groups': 'source', 're_formula': MIXED_RE_FORMULA,
              'vc_formula': MIXED_VC_FORMULA, 'reml': True, 'optimisers': list(OPTIMISERS),
              'observations': int(len(frame)), 'sources': int(frame['source'].nunique()) if len(frame) else 0,
              'estimand': 'exp(beta_g), the geometric-mean audited/native ratio of group g'}
    if not len(frame):
        return {**record, 'primary_fit': {'converged': False, 'attempts': []}, 'estimates': {},
                'primary_ci': None, 'bootstrap': None}
    result, attempts = fit_mixed(frame, fit=fit)
    record['primary_fit'] = {'converged': result is not None, 'attempts': attempts,
                             'optimiser_used': attempts[-1]['method'] if result is not None else None}
    if result is None:
        return {**record, 'estimates': {}, 'variance_components': None, 'primary_ci': None, 'bootstrap': None}
    record.update(mixed_estimates(result))
    groups = list(record['estimates'])
    ratios, boot = bootstrap_mixed(frame, groups, replicates, seed, fit)
    converged = ~np.all(np.isnan(ratios), axis=1)
    for column, group in enumerate(groups):
        values = ratios[converged, column]
        values = values[np.isfinite(values)]
        record['estimates'][group]['bootstrap_ci'] = ([float(value) for value in percentile(values, CI_PERCENTILES)]
                                                      if len(values) else None)
        record['estimates'][group]['bootstrap_estimates'] = int(len(values))
    wald_primary = boot['failed_fraction'] is None or boot['failed_fraction'] > WALD_PRIMARY_ABOVE_FAILED_FRACTION
    record['bootstrap'] = boot
    record['primary_ci'] = 'wald' if wald_primary else 'bootstrap'
    record['primary_ci_rule'] = ('cluster bootstrap percentile CI, unless more than 10 % of the refits fail to '
                                 'converge, in which case the Wald CI is primary')
    if wald_primary:
        record['primary_ci_statement'] = (f"{boot['failed_replicates']} of {boot['replicates']} bootstrap refits did not "
                                          'converge (more than 10 %); the Wald CI is primary.')
    return record


# ---------------------------------------------------------------- item 3: empirical scaling

def ols(y, X):
    """Least squares with classical standard errors; None if X is rank-deficient."""
    y, X = np.asarray(y, dtype=float), np.asarray(X, dtype=float)
    n, p = X.shape
    if n <= p or np.linalg.matrix_rank(X) < p:
        return None
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    residual = y-X@beta
    df = n-p
    sigma2 = float(residual@residual)/df
    covariance = sigma2*np.linalg.inv(X.T@X)
    return {'beta': beta, 'se': np.sqrt(np.diag(covariance)), 'df': df, 'sigma2': sigma2}


def classify(ci):
    """Section 9.2 item 3 interpretation rule for a slope CI."""
    if ci is None or any(not finite(value) for value in ci):
        return 'not_estimable'
    if ci[0] <= 1. <= ci[1]:
        return 'consistent_with_linear_cost'
    return 'departure_above_linear' if ci[0] > 1. else 'departure_below_linear'


def classify_both(bootstrap_ci, t_ci):
    """The stricter reading of the rule over both CIs.

    Consistent with linear cost only if both CIs include 1; a departure if either CI lies wholly
    above or below 1 (departure_conflicting if one lies above and the other below); otherwise not
    estimable.
    """
    classes = [classify(bootstrap_ci), classify(t_ci)]
    departures = sorted({value for value in classes if value.startswith('departure')})
    if departures:
        return departures[0] if len(departures) == 1 else 'departure_conflicting'
    if all(value == 'consistent_with_linear_cost' for value in classes):
        return 'consistent_with_linear_cost'
    return 'not_estimable'


def scaling_units(rows, engine, kind):
    """Per source: median added time over its measured pairs, N_g and N_r from its reports."""
    used = [row for row in rows if row['engine'] == engine and row['workflow_kind'] == kind and analysable(row)]
    units = []
    for source in sorted({row['source'] for row in used}):
        members = [row for row in used if row['source'] == source]
        grids = sorted({row['n_g'] for row in members if row['n_g'] is not None})
        rois = sorted({row['n_r'] for row in members if row['n_r'] is not None})
        units.append({'source': source, 'collection': members[0]['collection'],
                      'added_median': median(row['added'] for row in members),
                      'n_g': float(percentile(grids, 50)) if grids else None,
                      'n_r': float(percentile(rois, 50)) if rois else None,
                      'n_g_values': len(grids), 'n_r_values': len(rois), 'pairs': len(members)})
    return units


def design(units, predictors, collections):
    columns = [np.ones(len(units))]+[np.log([unit[name] for unit in units]) for name in predictors]
    columns += [np.array([unit['collection'] == collection for unit in units], dtype=float)
                for collection in collections[1:]]
    return np.column_stack(columns), np.log([unit['added_median'] for unit in units])


def bootstrap_indices(units, rng, within_collection=False):
    """One bootstrap replicate of source indices.

    Primary (Section 9.2 item 3, 'source bootstrap'): len(units) draws with replacement from all
    sources. Secondary (within_collection): as many draws per collection as it has sources.
    """
    if not within_collection:
        return [int(index) for index in rng.integers(0, len(units), size=len(units))]
    picked = []
    for collection in sorted({unit['collection'] for unit in units}):
        indices = [index for index, unit in enumerate(units) if unit['collection'] == collection]
        picked.extend(indices[int(position)] for position in rng.integers(0, len(indices), size=len(indices)))
    return picked


def bootstrap_slopes(units, X, y, predictors, replicates, seed, within_collection=False):
    """Slope draws of the OLS refits over bootstrap replicates; rank-deficient replicates are counted, not used."""
    rng = np.random.default_rng(seed)
    draws, degenerate = [], 0
    for _ in range(replicates):
        picked = bootstrap_indices(units, rng, within_collection)
        refit = ols(y[picked], X[picked])
        if refit is None:
            degenerate += 1
            continue
        draws.append([float(refit['beta'][position]) for position in range(1, len(predictors)+1)])
    return np.asarray(draws, dtype=float).reshape(-1, len(predictors)), degenerate


def scaling_fit(units, predictors, replicates=SCALING_BOOTSTRAP_REPLICATES, seed=SCALING_BOOTSTRAP_SEED):
    """OLS of log(added) on the log predictors with a collection fixed effect; t and bootstrap CIs.

    The classification uses the t CI and the unstratified source bootstrap CI (item 3). The
    within-collection bootstrap CI is computed from its own generator with the same seed and is
    reported only.
    """
    from scipy.stats import t as student
    collections = sorted({unit['collection'] for unit in units})
    record = {'predictors': list(predictors), 'sources': len(units), 'collections': collections,
              'collection_fixed_effect': len(collections) > 1}
    X, y = design(units, predictors, collections) if units else (None, None)
    fit = ols(y, X) if units else None
    if fit is None:
        return {**record, 'estimable': False}
    quantile = float(student.ppf(0.975, fit['df']))
    slopes = {}
    for position, name in enumerate(predictors, start=1):
        value, error = float(fit['beta'][position]), float(fit['se'][position])
        slopes[name] = {'slope': value, 'se': error, 't_ci': [value-quantile*error, value+quantile*error]}
    draws, degenerate = bootstrap_slopes(units, X, y, predictors, replicates, seed)
    within, within_degenerate = bootstrap_slopes(units, X, y, predictors, replicates, seed, within_collection=True)
    for position, name in enumerate(predictors):
        values, secondary = draws[:, position], within[:, position]
        slopes[name]['bootstrap_ci'] = [float(value) for value in percentile(values, CI_PERCENTILES)] if len(values) else None
        slopes[name]['bootstrap_ci_within_collection'] = (
            [float(value) for value in percentile(secondary, CI_PERCENTILES)] if len(secondary) else None)
        slopes[name]['classification_bootstrap_ci'] = classify(slopes[name]['bootstrap_ci'])
        slopes[name]['classification_t_ci'] = classify(slopes[name]['t_ci'])
        slopes[name]['classification'] = classify_both(slopes[name]['bootstrap_ci'], slopes[name]['t_ci'])
        slopes[name]['classifications_agree'] = \
            slopes[name]['classification_bootstrap_ci'] == slopes[name]['classification_t_ci']
        slopes[name]['classification_within_collection_ci'] = classify(slopes[name]['bootstrap_ci_within_collection'])
    effects = {f'collection[{collection}]': float(fit['beta'][1+len(predictors)+index])
               for index, collection in enumerate(collections[1:])}
    return {**record, 'estimable': True, 'df': fit['df'], 't_quantile': quantile, 'intercept': float(fit['beta'][0]),
            'collection_effects': effects, 'residual_variance': fit['sigma2'], 'slopes': slopes,
            'bootstrap': {'replicates': replicates, 'seed': seed, 'generator': BOOTSTRAP_GENERATOR,
                          'resampling': 'source bootstrap (Section 9.2 item 3): all fitted sources drawn with '
                                        'replacement, unstratified; rank-deficient replicates counted as degenerate',
                          'degenerate_replicates': degenerate, 'used_replicates': int(len(draws)),
                          'secondary_within_collection': {
                              'role': 'descriptive; not used for the classification',
                              'resampling': 'sources drawn with replacement within collection',
                              'seed': seed, 'degenerate_replicates': within_degenerate,
                              'used_replicates': int(len(within))}}}


def correlation(units):
    """Pearson correlation of log N_g and log N_r, overall and within collection (collection-centred)."""
    if len(units) < 3:
        return {'pearson': None, 'within_collection': None, 'sources': len(units)}
    x, y = np.log([unit['n_g'] for unit in units]), np.log([unit['n_r'] for unit in units])
    def pearson(a, b):
        a, b = a-a.mean(), b-b.mean()
        scale = math.sqrt(float(a@a)*float(b@b))
        return float(a@b)/scale if scale > 0 else None
    groups = np.array([unit['collection'] for unit in units])
    xc, yc = x.copy(), y.copy()
    for collection in set(groups.tolist()):
        selected = groups == collection
        xc[selected] -= x[selected].mean()
        yc[selected] -= y[selected].mean()
    return {'pearson': pearson(x, y), 'within_collection': pearson(xc, yc), 'sources': len(units)}


def scaling(rows, replicates=SCALING_BOOTSTRAP_REPLICATES, seed=SCALING_BOOTSTRAP_SEED):
    """Item 3 for every engine x workflow: models on N_g, on N_r and joint.

    The six cells of the E4 design are always listed (a cell without sources is not estimable),
    together with any further cell found in the rows.
    """
    out = []
    design_cells = {(engine, kind) for engine in ENGINE_ORDER for kind in WORKFLOW_ORDER}
    cells = sorted(design_cells | {(row['engine'], row['workflow_kind']) for row in rows},
                   key=lambda cell: (ENGINE_ORDER.index(cell[0]) if cell[0] in ENGINE_ORDER else 9,
                                     WORKFLOW_ORDER.index(cell[1]) if cell[1] in WORKFLOW_ORDER else 9, cell))
    for engine, kind in cells:
        units = scaling_units(rows, engine, kind)
        positive = [unit for unit in units if finite(unit['added_median']) and unit['added_median'] > 0
                    and finite(unit['n_g']) and unit['n_g'] > 0 and finite(unit['n_r']) and unit['n_r'] > 0]
        excluded = {'non_positive_median_added_time': sum(finite(unit['added_median']) and unit['added_median'] <= 0
                                                          for unit in units),
                    'missing_median_added_time': sum(not finite(unit['added_median']) for unit in units),
                    'missing_n_g_or_n_r': sum(finite(unit['added_median']) and unit['added_median'] > 0
                                              and not (finite(unit['n_g']) and unit['n_g'] > 0
                                                       and finite(unit['n_r']) and unit['n_r'] > 0) for unit in units)}
        out.append({'engine': engine, 'workflow_kind': kind, 'sources_with_pairs': len(units), 'sources_fitted': len(positive),
                    'excluded': excluded, 'excluded_sources': [unit['source'] for unit in units if unit not in positive],
                    'n_g_varies_within_source': sum(unit['n_g_values'] > 1 for unit in units),
                    'models': {'n_g': scaling_fit(positive, ('n_g',), replicates, seed),
                               'n_r': scaling_fit(positive, ('n_r',), replicates, seed),
                               'joint': scaling_fit(positive, ('n_g', 'n_r'), replicates, seed)},
                    'log_n_g_log_n_r_correlation': correlation(positive),
                    'units': positive})
    return out


# ---------------------------------------------------------------- item 5 and E4c: throughput and projections

def memory_feasible_workers(max_peak_bytes, host_gib=HOST_MEMORY_GIB, fraction=MEMORY_FRACTION, cap=WORKER_CAP):
    """W_mem = floor(0.8 x 31.12 GiB / maximum observed per-job peak), capped at 12."""
    if not finite(max_peak_bytes) or max_peak_bytes <= 0:
        return None
    return int(min(cap, math.floor(fraction*host_gib*2**30/max_peak_bytes)))


def makespan_valid(run):
    """A batch makespan is a valid T(W) unless the batch had a mid-batch AC refusal wait (e4_throughput.py)."""
    return run.get('makespan_valid_for_T', True) is not False


def speedups(runs, pools, batches=('native_only', 'audited_only'), exclude=None):
    """T(W) per batch type: the median (two passes: their mean) of the valid batch makespans; S(W) = T(1)/T(W).

    A batch whose makespan holds a mid-batch AC refusal wait is never used (runs_invalid_makespan);
    exclude: optional predicate on a run record (the sensitivity analysis); excluded runs are listed.
    """
    out = {}
    for batch in batches:
        rows = {}
        for workers in pools:
            members = [run for run in runs if run['batch'] == batch and run['workers'] == workers]
            used = [run for run in members if finite(run.get('makespan_seconds')) and makespan_valid(run)
                    and not (exclude and exclude(run))]
            makespans = {f"pass_{run['pass']}": run['makespan_seconds'] for run in used}
            rows[workers] = {'workers': workers, 'runs': len(members), 'runs_used': len(used),
                             'runs_excluded': [run['run'] for run in members if run not in used],
                             'runs_invalid_makespan': [run['run'] for run in members if not makespan_valid(run)],
                             'passes_invalid_makespan': sorted(f"pass_{run['pass']}" for run in members
                                                               if not makespan_valid(run)),
                             'makespan_seconds_by_pass': makespans,
                             'makespan_seconds_by_pass_all_recorded': {f"pass_{run['pass']}": run.get('makespan_seconds')
                                                                       for run in members},
                             'T_seconds': median(run['makespan_seconds'] for run in used),
                             'completed_jobs_by_pass': {f"pass_{run['pass']}": run.get('completed_jobs') for run in members},
                             'planned_jobs': max((run.get('planned_jobs', 0) for run in members), default=0)}
        base = rows.get(1, {}).get('T_seconds')
        for workers, row in rows.items():
            value = row['T_seconds']
            row['S'] = base/value if finite(base) and finite(value) and value > 0 else None
            row['jobs_per_hour'] = row['planned_jobs']*3600./value if finite(value) and value > 0 else None
            row['S_by_pass'] = {}
            for name, makespan in row['makespan_seconds_by_pass'].items():
                first = rows.get(1, {}).get('makespan_seconds_by_pass', {}).get(name)
                row['S_by_pass'][name] = first/makespan if finite(first) and finite(makespan) and makespan > 0 else None
        out[batch] = [rows[workers] for workers in pools]
    return out


def concurrent_peak_bound(jobs):
    """Largest sum of per-job lifetime peaks over jobs whose [launch, end] intervals overlap (an upper bound)."""
    events = []
    for job in jobs:
        if finite(job.get('launch_offset_seconds')) and finite(job.get('end_offset_seconds')) and finite(job.get('peak_memory_bytes')):
            events.append((job['launch_offset_seconds'], 1, job['peak_memory_bytes']))
            events.append((job['end_offset_seconds'], 0, job['peak_memory_bytes']))
    current = best = 0
    for _, kind, value in sorted(events):
        current += value if kind == 1 else -value
        best = max(best, current)
    return best if events else None


def max_concurrency(jobs):
    events = sorted([(job['launch_offset_seconds'], 1) for job in jobs if finite(job.get('launch_offset_seconds'))] +
                    [(job['end_offset_seconds'], 0) for job in jobs if finite(job.get('end_offset_seconds'))])
    current = best = 0
    for _, kind in events:
        current += 1 if kind == 1 else -1
        best = max(best, current)
    return best


def projection_workers(w_mem, speedup_rows):
    """The largest measured pool W <= W_mem with a measured speedup (no interpolation between pools)."""
    if w_mem is None:
        return None
    candidates = [row['workers'] for row in speedup_rows if row['workers'] <= w_mem and finite(row.get('S'))]
    return max(candidates) if candidates else None


def projections(groups, speedup_rows, w_mem, cases=PROJECTION_CASES):
    """1,000-case planning arithmetic per group, labelled [X] (Section 9.2 item 5).

    Serial: cases x the group median of the source medians, with the range cases x the minimum to
    the maximum source median. Parallel: serial / S(W) at the largest measured pool not above W_mem;
    the same arithmetic for every measured pool is kept with its memory feasibility.
    """
    w = projection_workers(w_mem, speedup_rows)
    speed = next((row['S'] for row in speedup_rows if row['workers'] == w), None) if w is not None else None
    pools = [(row['workers'], row['S']) for row in speedup_rows if finite(row.get('S')) and row['S'] > 0]
    def divided(value, factor):
        return value/factor if finite(value) and finite(factor) and factor > 0 else None
    out = []
    for group in groups:
        record = {'group': group['group'], 'collection': group['collection'], 'engine': group['engine'],
                  'workflow': group['workflow'], 'label': '[X] planning arithmetic for this host'}
        for metric in ('added', 'audited'):
            values = group['source_medians'][metric]
            serial = {key: (cases*values[key]/3600. if finite(values[key]) else None)
                      for key in ('median', 'minimum', 'maximum')}
            record[metric] = {'serial_hours': serial['median'],
                              'serial_hours_range': [serial['minimum'], serial['maximum']],
                              'parallel_workers': w, 'speedup': speed,
                              'parallel_hours': divided(serial['median'], speed),
                              'parallel_hours_range': [divided(serial[key], speed) for key in ('minimum', 'maximum')],
                              'parallel_hours_by_pool': [
                                  {'workers': workers, 'speedup': factor,
                                   'memory_feasible': w_mem is not None and workers <= w_mem,
                                   'hours': divided(serial['median'], factor),
                                   'hours_range': [divided(serial[key], factor) for key in ('minimum', 'maximum')]}
                                  for workers, factor in pools]}
        out.append(record)
    return {'cases': cases, 'memory_feasible_workers': w_mem, 'projection_workers': w, 'speedup_at_projection_workers': speed,
            'speedup_batch': 'audited_only', 'rows': out}
