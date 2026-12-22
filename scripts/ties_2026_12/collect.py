"""Turn the raw outputs of the jobs into the public records of the tie experiments.

    python collect.py <run folder> <results folder>

Every attempted job is represented. Feature values are written only where they differ from the reference input of the
same scan; "equal_features" counts the values that are identical bit for bit. The raw error output of failed jobs, which
can name local folders, stays in the logs; the records say what kind of failure it was.
"""
import csv
import gzip
import hashlib
import io
import itertools
import json
from pathlib import Path
import sys

import numpy as np

import admissible
from worker_libraries import PROGRAM

STATE = ('state', 'ambiguous_roi_voxels', 'ambiguous_intensity_voxels', 'violating_roi_voxels', 'violating_intensity_voxels', 'coverage')
TARGETS = (1., 1.5, 2., 3., .997, 1.499, 1.999, 2.999)
MASK = ('voxels', 'changed_voxels', 'changed_at_near_ties_only', 'undecided_voxels', 'undecided_voxels_exact', 'inadmissible_voxels')


def write(path, rows):
    """A compressed CSV file whose columns are the union of the keys, in order of appearance."""
    columns = list(dict.fromkeys(k for row in rows for k in row))
    with gzip.GzipFile(path, 'wb', mtime=0) as raw, io.TextIOWrapper(raw, encoding='utf-8', newline='') as text:
        table = csv.DictWriter(text, columns, lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    print(path.name, len(rows), 'rows')


def state(audit):
    """RadAccord's state with the largest count of each kind over the checkpoints."""
    if not audit:
        return {}
    if 'error' in audit:
        return {'state': 'error', 'state_error': audit['error']}
    points = audit['checkpoints']
    counts = {k: max((c[k] for c in points if c.get(k) is not None), default=None) for k in STATE[1:5]}
    coverage = sorted({(c.get('coverage') or {}).get('status', 'not reported') for c in points})
    return dict(state=audit['state'], **counts, coverage='/'.join(coverage))


def equal(a, b):
    return sum(a[k] == b[k] or (a[k] != a[k] and b[k] != b[k]) for k in a)


def log(folder):
    """Every started attempt of a stage, with its end if there was one."""
    starts, ends = ([json.loads(line) for line in (folder / name).read_text(encoding='utf-8').splitlines()] for name in ('starts.jsonl', 'attempts.jsonl'))
    ends = {(e['job'], e['attempt']): e for e in ends}
    return [ends.get((s['job'], s['attempt']), dict(s, ended=None, exit_code=None, failure='interrupted', sha256=None)) for s in starts]


def attempts(folder):
    """The last attempt of every job of a stage, with its parsed output if it completed."""
    for entry in {e['job']: e for e in log(folder)}.values():
        yield entry, json.loads((folder / f"{entry['job']}.json").read_text(encoding='utf-8')) if entry['exit_code'] == 0 else None


def pyradiomics(folder):
    """One row per region and input; "planned settings" is RadAccord's check of the reference with divided intensities."""
    for entry, record in attempts(folder):
        if record is None:
            yield {'job': entry['job'], 'error': 'job failed'}
            continue
        plan = record['plan']
        base = {'job': entry['job'], 'name': record['name'], 'target': record['target'], 'interpolator': record['interpolator'], 'divided_by': record['divided_by'],
                'tied_planes': plan['mask_ties']['tied'], 'nearly_tied_planes': plan['mask_ties']['nearly_tied'], 'undecided_axes': plan['size_ties']['undecided']}
        for roi, content in record['rois'].items():
            reference = content['inputs']['reference'].get('features')
            for name, found in content['inputs'].items():
                row = dict(base, roi=roi, input=name, error=found.get('error'), mask_error=found.get('mask_error'), **{k: found.get(k) for k in MASK})
                values = found.get('features')
                same = equal(reference, values) if reference and values else None
                row['equal_features'] = same
                row.update(state(content['radaccord'].get(name)))
                if values and (name == 'reference' or same != len(values)):
                    row.update(values)
                yield row
            if 'planned settings' in content['radaccord']:
                yield dict(base, roi=roi, input='planned settings', **state(content['radaccord']['planned settings']))


def mirp_formats(folder):
    for entry, record in attempts(folder):
        if record is None:
            yield {'job': entry['job'], 'error': 'job failed'}
            continue
        for name, found in record['inputs'].items():
            for zone in '1234':
                row = {'job': entry['job'], 'error': found.get('error'), 'feature_error': found.get('feature_error'), 'name': record['name'], 'target': record['target'], 'zone': zone, 'input': name,
                       'listed_axes': ''.join('zyx'[i] for i, u in enumerate(record['size_undecided']) if u) or 'none'}
                if 'grid' in found:
                    row.update({f'planes_{a}': n for a, n in zip('zyx', found['grid'])}, **{f'planes_near_a_face_{a}': n for a, n in zip('zyx', found['planes_near_a_face'])},
                               voxels=found['voxels'].get(zone), changed_voxels=record.get('changed_voxels', {}).get(zone), displacement_mm=record.get('displacement_mm'),
                               same_masks_with_features=found.get('same_masks_with_features'))
                audit = found.get('radaccord')
                if audit and zone == '1':
                    row.update(state(audit), audited_as_in_the_file=None if 'error' in audit else int(audit['grid'] == found['grid'] and audit['voxels'] == found['voxels']['1']))
                row.update(found.get('features', {}).get(zone, {}))
                yield row


def mirp_audits(folder):
    for entry, record in attempts(folder):
        if record is None:
            yield {'job': entry['job'], 'error': 'job failed'}
            continue
        yield dict(job=entry['job'], error=None, **{k: record[k] for k in ('name', 'target', 'spline_order', 'divided_by', 'voxels')}, **state(record), **record['features'])


def scans(folders):
    """Spacing, size, obliquity and largest intensity of every scan and crop."""
    seen = {}
    for folder in folders:
        for _, record in attempts(folder):
            if record and record['divided_by'] == 1:
                source, normal = record['source'], np.abs(np.array(record['source']['direction']).reshape(3, 3))
                seen[record['name']] = dict(name=record['name'], **{f'spacing_{a}': v for a, v in zip('xyz', source['spacing'])},
                                            **{f'size_{a}': v for a, v in zip('xyz', source['size'])},
                                            obliquity_degrees=float(np.degrees(np.arccos(min(1., normal.max(axis=0).min())))), largest_intensity=source['largest_intensity'])
    return [seen[k] for k in sorted(seen)]


def copies(folders):
    """What writing and reading a file changed: voxel values (expected: nothing) and header numbers."""
    return [dict(job=entry['job'], name=record['name'], file_format=name, **found) for folder in folders for entry, record in attempts(folder) if record
            for name, found in record['copies'].items()]


def library_attempts(folder):
    """The attempts of run_libraries.sh in the form of launch.py's log."""
    for path in sorted(folder.glob('*.attempts')):
        lines = [line.split(' ', 1) for line in path.read_text(encoding='utf-8').splitlines()]
        starts, output = [i for i, line in enumerate(lines) if line[1] == 'start'], path.with_suffix('.npz')
        for attempt, i in enumerate(starts, 1):
            end = lines[i + 1] if i + 1 < len(lines) and i + 1 not in starts else [None, None]
            code = None if end[1] is None else int(end[1].split()[1])
            failure = {None: 'interrupted', 0: None, 124: 'time limit', 137: 'memory'}.get(code, 'error')
            yield {'stage': 'libraries', 'job': path.stem, 'attempt': attempt, 'begun': lines[i][0], 'ended': end[0], 'exit_code': code, 'failure': failure,
                   'sha256': hashlib.sha256(output.read_bytes()).hexdigest() if code == 0 else None}


def libraries(folder):
    """Voxels in which the implementations differ, at ties and at the image border, and voxels with a label that is not admissible."""
    results, sources, wrong = {}, {}, {}
    for path in sorted(folder.glob('*.npz')):
        stored = np.load(path)
        for key in stored.files:
            parts = key.split('|')
            if parts[0] == 'source':
                sources[parts[1]] = stored[key][:3], stored[key][3:].astype(int)
                for target in TARGETS:  # an input without any result still has its rows
                    results.setdefault((parts[1], target), {})
            elif len(parts) == 3:
                results.setdefault((parts[1], float(parts[2])), {})[parts[0]] = stored[key], stored[key + '|first']
                wrong[tuple(parts)] = stored[key + '|inadmissible']
    for (name, target), found in sorted(results.items()):
        spacing, size = sources[name]
        filled = [v for v in found.values() if v[0].size]
        low = np.min([f for _, f in filled], axis=0) if filled else np.zeros(3, int)
        high = np.max([f + np.array(a.shape) for a, f in filled], axis=0) if filled else np.ones(3, int)
        whole = {}
        if not found:
            yield {'name': name, 'target': target, 'implementations': 0}
            continue
        for library, (array, first) in found.items():
            whole[library] = np.zeros(high - low, np.uint8)
            if array.size:
                whole[library][tuple(slice(f, f + n) for f, n in zip(first - low, array.shape))] = array
        stack = np.stack([whole[k] for k in sorted(whole)])
        differ, border = (stack != stack[0]).any(axis=0), admissible.at_border(size, spacing, target, low, high - low)
        within = np.zeros(differ.shape, bool)  # two implementations that rest on the same program differ
        for program in set(PROGRAM.values()):
            same = [whole[k] for k in whole if PROGRAM[k] == program]
            within |= np.any([w != same[0] for w in same], axis=0) if same else False
        inadmissible = {library: wrong[library, name, str(target)] for library in found}
        pairs = {f'{a} / {b}': int(((whole[a] != whole[b]) & ~border).sum()) for a, b in itertools.combinations(sorted(whole), 2)}  # border left out
        yield {'name': name, 'target': target, 'implementations': len(found), 'different_results': len({w.tobytes() for w in whole.values()}),
               'differ_at_ties': int((differ & ~border).sum()), 'differ_at_ties_within_a_program': int((within & ~border).sum()),
               'differ_at_the_border': int((differ & border).sum()), 'differ_at_the_border_within_a_program': int((within & border).sum()),
               'inadmissible_elsewhere': int(sum(v[1] for v in inadmissible.values())), 'inadmissible_at_the_border': int(sum(v[0] for v in inadmissible.values())),
               **{f'voxels {k}': int((w > 0).sum()) for k, w in sorted(whole.items())}, **pairs}


def main(run, results):
    run, results = Path(run), Path(results)
    results.mkdir(parents=True, exist_ok=True)
    stages = [s for s in ('prostate_pyradiomics', 'prostate_mirp', 'sources_pyradiomics', 'sources_mirp') if (run / s).exists()]
    readers = {'prostate_pyradiomics': pyradiomics, 'prostate_mirp': mirp_formats, 'sources_pyradiomics': pyradiomics, 'sources_mirp': mirp_audits}
    for stage in stages:
        write(results / f'{stage}.csv.gz', list(readers[stage](run / stage)))
    tried = [dict(stage=s, **{k: e.get(k) for k in ('job', 'attempt', 'begun', 'ended', 'exit_code', 'failure', 'sha256')}) for s in stages for e in log(run / s)]
    write(results / 'attempts.csv.gz', tried + list(library_attempts(run / 'libraries')))
    folders = [run / s for s in stages if s.endswith('pyradiomics')]
    write(results / 'scans.csv.gz', scans(folders))
    write(results / 'copies.csv.gz', copies(folders))
    if (run / 'converter.csv').exists():
        with open(run / 'converter.csv', newline='', encoding='utf-8') as handle:
            write(results / 'converter.csv.gz', list(csv.DictReader(handle)))
    if (run / 'libraries').exists():
        write(results / 'libraries.csv.gz', list(libraries(run / 'libraries')))


if __name__ == '__main__':
    main(*sys.argv[1:3])
