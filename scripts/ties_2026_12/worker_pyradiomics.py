"""One source and one target spacing: PyRadiomics on inputs that describe the same scan, and RadAccord's state for it.

    python worker_pyradiomics.py <crop|prostate> <folder> <name> <target mm> <interpolator> <output.json> [divided]

For every region of interest (ROI) and input, the resampled mask is compared with the labels that admissible.py allows
and with the mask of the reference input before any feature is calculated. Errors are recorded where they occur. For
prostate scans at prime targets, RadAccord also checks the reference with divided intensities (the planned settings).
"""
import json
import logging
from pathlib import Path
import sys
import tempfile
import time

import numpy as np
from radiomics import featureextractor, imageoperations
import SimpleITK as sitk

from radaccord import audit_pyradiomics
import admissible
import sources

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import plan_spacing  # noqa: E402

logging.getLogger('radiomics').setLevel(logging.CRITICAL)
PADDING = (3, 8, 12, 20)                                       # target voxels; the default is 5
ORIENTATION = ((0, 0, 5), (0, 0, 20), (10, 0, 0), (7, -12, 25))  # rotation of the stored axes about x, y and z, degrees
FORMATS = {'NIfTI': 'nii.gz', 'NRRD': 'nrrd', 'MetaImage': 'mha'}
CHECKPOINT = ('checkpoint', 'status', 'reason_code', 'ambiguous_roi_voxels', 'ambiguous_intensity_voxels',
              'violating_roi_voxels', 'violating_intensity_voxels', 'coverage')


def rotated(image, degrees):
    a, b, c = np.radians(degrees)
    x = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    out = sitk.Image(image)
    out.SetDirection((z @ y @ x @ np.array(image.GetDirection()).reshape(3, 3)).ravel().tolist())
    return out


def stored(image, masks, suffix, copies, name):
    """Write image and masks in a file format, read them back, and record what the round trip changed."""
    with tempfile.TemporaryDirectory() as folder:
        def roundtrip(item, label):
            path = str(Path(folder) / f'{label}.{suffix}')
            sitk.WriteImage(item, path)
            return sitk.ReadImage(path)
        out = roundtrip(image, 'image'), {label: roundtrip(mask, f'mask{label}') for label, mask in masks.items()}
    both = [(image, out[0])] + [(masks[k], out[1][k]) for k in masks]
    header = lambda item: np.r_[item.GetSpacing(), item.GetOrigin(), item.GetDirection()]
    copies[name] = {'voxel_values_identical': all(np.array_equal(sitk.GetArrayViewFromImage(a), sitk.GetArrayViewFromImage(b)) for a, b in both),
                    'largest_header_difference': max(float(np.abs(header(a) - header(b)).max()) for a, b in both)}
    return out


def descriptions(kind, image, masks, copies):
    """Every input that describes the same scan, the reference first: its name and a function that returns image, masks and
    padding."""
    def turned(degrees):
        return rotated(image, degrees), {k: rotated(m, degrees) for k, m in masks.items()}
    yield 'reference', lambda: (image, masks, 5)
    if kind == 'crop':
        for padding in PADDING:
            yield f'padding {padding}', lambda padding=padding: (image, masks, padding)
        for degrees in ORIENTATION:
            yield f'orientation {degrees}', lambda degrees=degrees: (*turned(degrees), 5)
        yield f'orientation {ORIENTATION[-1]} as NIfTI', lambda: (*stored(*turned(ORIENTATION[-1]), 'nii.gz', copies, 'NIfTI'), 5)
    else:
        for name, suffix in FORMATS.items():
            yield name, lambda name=name, suffix=suffix: (*stored(image, masks, suffix, copies, name), 5)
        yield 'reversed rows', lambda: (image[:, ::-1, :], {k: m[:, ::-1, :] for k, m in masks.items()}, 5)  # every voxel keeps its position


def resampled_mask(image, mask, settings):
    """PyRadiomics' own resampled mask, the index of its first voxel on the full target grid, in x, y, z order, and its
    spacing. Along an axis on which the ROI has a single slice, PyRadiomics keeps the source spacing."""
    out = imageoperations.resampleImage(image, mask, label=1, **settings)[1]
    corner = mask.TransformPhysicalPointToContinuousIndex(out.GetOrigin())  # source voxels
    ratio = np.array(out.GetSpacing()) / np.array(mask.GetSpacing())
    return sitk.GetArrayFromImage(out).transpose(2, 1, 0) == 1, np.round((np.array(corner) + .5) / ratio - .5).astype(int), out.GetSpacing()


def difference(a, b):
    """Voxels in which two masks, each given with its first index, differ, in the box that holds both."""
    low = np.minimum(a[1], b[1])
    size = np.maximum(a[1] + a[0].shape, b[1] + b[0].shape) - low
    both = []
    for mask, first, _ in (a, b):
        whole = np.zeros(size, bool)
        whole[tuple(slice(f, f + n) for f, n in zip(first - low, mask.shape))] = mask
        both.append(whole)
    return both[0] ^ both[1], low


def checked(image, mask, config):
    """RadAccord's report, reduced to its states and counts."""
    begin = time.perf_counter()
    try:
        report = audit_pyradiomics(image, mask, config=config, label=1)['report']
    except Exception as error:
        return {'error': sources.message(error)}
    return {'state': report['status'], 'seconds': round(time.perf_counter() - begin, 3),
            'checkpoints': [{k: c.get(k) for k in CHECKPOINT} for c in report['checkpoints']]}


def main(kind, folder, name, target, interpolator, output, divided=False):
    started = time.perf_counter()
    image, masks = getattr(sources, kind)(folder, name)
    mri, target = kind == 'prostate' or 'Heart' in name, float(target)
    if divided:
        image = sources.divided(image, sources.DIVISOR[kind])
    settings = {'resampledPixelSpacing': [target] * 3, 'interpolator': interpolator}
    settings.update({'binCount': 32} if mri else {'binWidth': 25})
    record = {'kind': kind, 'name': name, 'target': target, 'interpolator': interpolator, 'divided_by': sources.DIVISOR[kind] if divided else 1,
              'source': {'spacing': image.GetSpacing(), 'size': image.GetSize(), 'direction': image.GetDirection(),
                         'largest_intensity': float(np.abs(sitk.GetArrayViewFromImage(image)).max())},
              'plan': plan_spacing.assess([image.GetSpacing()], [image.GetSize()], [target] * 3), 'copies': {}, 'rois': {}}
    planned = sources.divided(image, sources.DIVISOR[kind]) if kind == 'prostate' and target in sources.PRIME else None
    reference = {}
    for description, build in descriptions(kind, image, masks, record['copies']):
        try:
            im, ms, padding = build()
        except Exception as error:  # recorded and counted, never replaced; the other inputs go on
            for label in masks:
                record['rois'].setdefault(str(label), {'inputs': {}, 'radaccord': {}})['inputs'][description] = dict.fromkeys(('mask_error', 'error'), sources.message(error))
            continue
        used = dict(settings, padDistance=padding)
        config = {'setting': used, 'imageType': {'Original': {}}}
        for label, mask in ms.items():
            roi = record['rois'].setdefault(str(label), {'inputs': {}, 'radaccord': {}})
            found = roi['inputs'][description] = {}
            try:
                source = sitk.GetArrayViewFromImage(mask).transpose(2, 1, 0) == 1
                current = resampled_mask(im, mask, used)
                near, exact = (admissible.labels(source, im.GetSpacing(), current[2], current[1], current[0].shape, w) for w in (admissible.NEAR, admissible.EXACT))
                found.update(voxels=int(current[0].sum()), inadmissible_voxels=int((~admissible.allowed(current[0], near)).sum()),
                             undecided_voxels=int((near == 3).sum()), undecided_voxels_exact=int((exact == 3).sum()))
                if description == 'reference':
                    reference[label] = current, source
                elif description != 'reversed rows' and label in reference:  # that grid starts at the other end
                    differs, low = difference(reference[label][0], current)
                    exact = admissible.labels(reference[label][1], image.GetSpacing(), reference[label][0][2], low, differs.shape, admissible.EXACT)
                    found.update(changed_voxels=int(differs.sum()), changed_at_near_ties_only=int((differs & (exact != 3)).sum()))
            except Exception as error:
                found['mask_error'] = sources.message(error)
            try:
                values = featureextractor.RadiomicsFeatureExtractor(config).execute(im, mask, label=1)
                found['features'] = {k[9:]: float(v) for k, v in values.items() if k.startswith('original_')}
            except Exception as error:
                found['error'] = sources.message(error)
            if description in ('reference', 'NIfTI'):
                roi['radaccord'][description] = checked(im, mask, config)
            if description == 'reference' and planned is not None:
                roi['radaccord']['planned settings'] = checked(planned, mask, config)
    record['seconds'] = round(time.perf_counter() - started, 3)
    Path(output).write_text(json.dumps(record), encoding='utf-8')


if __name__ == '__main__':
    main(*sys.argv[1:7], divided='divided' in sys.argv[7:])
