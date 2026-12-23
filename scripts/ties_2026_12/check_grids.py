"""Which grid do other resampling functions build for a target spacing, and do the last digits of the voxel spacing change it?

    python check_grids.py <output.csv>

Written after the freeze and not part of the protocol. TorchIO (Resample), MONAI (Spacing) and SciPy (ndimage.zoom, with the
centers or the outer edges of both grids aligned) resample an axis whose voxel values are their own indices, so that every
output value of a linear interpolation is the position that was sampled. This is done for 13 common combinations of matrix size
and voxel spacing, for eight targets, and again with the voxel spacing smaller and larger by one part in ten million, about the
rounding of a 32-bit number. The output gives the number of planes for the three spacings, the first position (in source voxels
from the outer corner of the first voxel), the spacing of the resulting grid, the largest shift of a sample between the three
spacings (in target voxels) and the number of planes at which nearest-neighbor sampling takes another source voxel.
"""
import csv
import importlib.metadata as versions
import logging
import sys
import warnings

from monai.data import MetaTensor
from monai.transforms import Spacing
import numpy as np
from scipy.ndimage import zoom
import torch
import torchio

logging.disable(logging.CRITICAL)
warnings.filterwarnings('ignore')
AXES = ((512, 0.9765625), (512, 0.78125), (512, 0.703125), (512, 0.5), (384, 0.5), (320, 0.625), (256, 0.9375), (640, 0.3125), (320, 0.4), (256, 1.0), (60, 3.0), (100, 2.5), (60, 5.0))
TARGETS = (1.0, 1.5, 2.0, 3.0, 0.997, 1.499, 1.999, 2.999)
NUDGE = 1e-7


def with_torchio(size, spacing, target, linear):
    index = torch.arange(size, dtype=torch.float32).reshape(1, size, 1, 1).expand(1, size, 4, 4).clone()
    image = torchio.ScalarImage(tensor=index, affine=np.diag([spacing, 1, 1, 1]))
    out = torchio.Resample((target, 1, 1), image_interpolation='linear' if linear else 'nearest')(image)
    return out.data[0, :, 1, 1].numpy(), out.spacing[0]


def with_monai(size, spacing, target, linear):
    index = torch.arange(size, dtype=torch.float32).reshape(1, size, 1, 1).expand(1, size, 4, 4).clone()
    out = Spacing(pixdim=(target, 1, 1), mode='bilinear' if linear else 'nearest')(MetaTensor(index, affine=np.diag([spacing, 1, 1, 1.])))
    return np.asarray(out)[0, :, 1, 1], float(out.affine[0, 0])


def with_zoom(edges):
    def resample(size, spacing, target, linear):
        out = zoom(np.arange(size, dtype=np.float64), spacing / target, order=int(linear), mode='nearest', grid_mode=edges)
        return out, spacing * size / len(out) if edges else spacing * (size - 1) / (len(out) - 1)
    return resample


SOFTWARE = {f"TorchIO {versions.version('torchio')}, Resample": with_torchio, f"MONAI {versions.version('monai')}, Spacing": with_monai,
            f"SciPy {versions.version('scipy')}, zoom, centers aligned": with_zoom(False), f"SciPy {versions.version('scipy')}, zoom, edges aligned": with_zoom(True)}


def main(output):
    rows = []
    for name, resample in SOFTWARE.items():
        for size, spacing in AXES:
            for target in TARGETS:
                same, less, more = ([resample(size, spacing * (1 + k), target, linear) for linear in (True, False)] for k in (0, -NUDGE, NUDGE))
                planes = [len(v[0][0]) for v in (less, same, more)]
                shift, other = 0., 0
                for v in (less, more):
                    m = min(len(v[0][0]), planes[1])
                    a, b = v[0][0][:m], same[0][0][:m]
                    inside = (a > 0) & (a < size - 1) & (b > 0) & (b < size - 1)  # positions beyond the outermost centers are clamped
                    shift = max(shift, float(np.abs(a - b)[inside].max(initial=0)) * spacing / target)
                    other = max(other, int((v[1][0][:m] != same[1][0][:m]).sum()))
                rows.append({'software': name, 'source_voxels': size, 'source_spacing': spacing, 'target': target, 'planes_if_smaller': planes[0], 'planes': planes[1], 'planes_if_larger': planes[2],
                             'first_position': f'{same[0][0][0] + 0.5:.4f}', 'resulting_spacing': f'{same[0][1]:.6f}', 'largest_shift_in_target_voxels': f'{shift:.4f}', 'nearest_neighbor_planes_that_change': other})
    with open(output, 'w', newline='', encoding='utf-8') as f:
        table = csv.DictWriter(f, rows[0], lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    for name in SOFTWARE:
        for kind, prime in (('usual targets', False), ('prime targets', True)):
            part = [r for r in rows if r['software'] == name and (r['target'] in TARGETS[4:]) == prime]
            print(f"{name}, {kind}: of {len(part)} axes, {sum(len({r['planes_if_smaller'], r['planes'], r['planes_if_larger']}) > 1 for r in part)} change their number of planes, "
                  f"{sum(float(r['largest_shift_in_target_voxels']) > 0.01 for r in part)} their samples (largest shift {max(float(r['largest_shift_in_target_voxels']) for r in part):.2f}) and "
                  f"{sum(r['nearest_neighbor_planes_that_change'] > 0 for r in part)} a nearest-neighbor label; resulting spacing differs from the target in {sum(abs(float(r['resulting_spacing']) - r['target']) > 1e-5 for r in part)}")


if __name__ == '__main__':
    main(sys.argv[1])
