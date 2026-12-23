"""How do features change if MRI intensities and a fixed bin width are divided by the same power of two?

    python check_bin_width.py <prostate folder> <folder with primary crops> <folder with remaining crops> <output.csv>

Written after the freeze and not part of the protocol, whose experiments use a fixed number of 32 bins for MRI. It runs
unmodified PyRadiomics with its default, a bin width of 25, on the three development patients (divisor 2, four zones) and on
the 20 Heart MRI sources (divisor 4) at prime targets. Each region is extracted from the original intensities, from divided
intensities with a divided bin width, and from divided intensities with the bin width left as it was. The output gives, for
each region, the number of texture features that differ from the first extraction, the largest relative difference, and the
number of first-order features that differ by anything but the factor that their unit implies: the divisor for features in
units of intensity, its square for energy and variance, and 1 for entropy, uniformity, skewness and kurtosis.
"""
import csv
import logging
from multiprocessing import Pool
from pathlib import Path
import sys

from radiomics import featureextractor

import sources

logging.getLogger('radiomics').setLevel(logging.CRITICAL)
TEXTURE = ('glcm', 'glrlm', 'glszm', 'gldm', 'ngtdm')
WIDTH = 25
SQUARED, WITHOUT_UNIT = ('Energy', 'TotalEnergy', 'Variance'), ('Entropy', 'Uniformity', 'Skewness', 'Kurtosis')


def features(image, mask, target, interpolator, width):
    config = {'setting': {'resampledPixelSpacing': [target] * 3, 'interpolator': interpolator, 'binWidth': width}, 'imageType': {'Original': {}}}
    values = featureextractor.RadiomicsFeatureExtractor(config).execute(image, mask, label=1)
    return {k[9:]: float(v) for k, v in values.items() if k.startswith('original_')}


def factor(feature, divisor):
    """By how much a first-order feature shrinks when the intensities are divided."""
    name = feature.split('_')[1]
    return divisor ** 2 if name in SQUARED else 1 if name in WITHOUT_UNIT else divisor


def check(job):
    kind, folder, name, target, interpolator = job
    image, masks = getattr(sources, kind)(folder, name)
    divisor, rows = sources.DIVISOR[kind], []
    smaller = sources.divided(image, divisor)
    for label, mask in masks.items():
        first = features(image, mask, target, interpolator, WIDTH)
        texture, order = [k for k in first if k.startswith(TEXTURE)], [k for k in first if k.startswith('firstorder')]
        for width in (WIDTH / divisor, WIDTH):
            other = features(smaller, mask, target, interpolator, width)
            differ = [k for k in texture if other[k] != first[k]]
            largest = max((abs(other[k] - first[k]) / abs(first[k]) for k in differ if first[k]), default=0.)
            rows.append({'name': name, 'roi': label, 'target': target, 'divided_by': divisor, 'bin_width': width, 'texture_features': len(texture),
                         'that_differ': len(differ), 'largest_relative_difference': f'{largest:.4g}', 'first_order_features': len(order),
                         'not_changed_by_the_factor': sum(other[k] * factor(k, divisor) != first[k] for k in order)})
    return rows


def main(prostate, primary, remaining, output):
    jobs = [('prostate', prostate, p, t, 'sitkLinear') for p in sources.development(q.name for q in (Path(prostate) / 'dicom').iterdir()) for t in (0.997, 1.499, 1.999)]
    for folder in (primary, remaining):
        names = sorted(p.name[:-len('_image.nii.gz')] for p in Path(folder).glob('*Heart*_image.nii.gz'))
        jobs += [('crop', folder, n, t, i) for n in names for t, i in ((1.499, 'sitkLinear'), (1.999, 'sitkBSpline'))]
    with Pool(8) as pool:
        rows = [row for part in pool.imap(check, jobs, chunksize=1) for row in part]
    with open(output, 'w', newline='', encoding='utf-8') as f:
        table = csv.DictWriter(f, rows[0], lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    for width, kept in (('divided', lambda r: r['bin_width'] != WIDTH), ('not divided', lambda r: r['bin_width'] == WIDTH)):
        part = [r for r in rows if kept(r)]
        print(f"bin width {width}: {len(part)} regions, texture features that differ {min(r['that_differ'] for r in part)}-{max(r['that_differ'] for r in part)} of {part[0]['texture_features']}, "
              f"largest relative difference {max(float(r['largest_relative_difference']) for r in part):.3g}; first-order features not changed by the factor "
              f"{min(r['not_changed_by_the_factor'] for r in part)}-{max(r['not_changed_by_the_factor'] for r in part)} of {part[0]['first_order_features']}")


if __name__ == '__main__':
    main(*sys.argv[1:5])
