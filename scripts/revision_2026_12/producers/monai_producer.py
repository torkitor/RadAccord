"""MONAI 1.5.1 producer, CPU (ENV_TOOLS): F1 only.

  LoadImage(reader="NibabelReader", image_only=True, ensure_channel_first=True, dtype=float64)
  SpatialResample(mode, padding_mode="border", align_corners=False, dtype=float64)(img,
      dst_affine=target affine, spatial_size=target shape): the explicit target grid; MONAI
      computes xform = solve(src_affine, dst_affine) and samples with torch grid_sample.
  Image: mode="bilinear". Control mask: mode="nearest". Fault mask: mode="bilinear", then >= 0.5.
  NibabelWriter(output_dtype) with set_metadata({"affine", "original_affine"}, resample=False);
      write(path, header=...) with a header that declares millimetre units (MONAI's writer sets
      sform = qform, code 1, but leaves the units unknown, which RadAccord's readers refuse). This
      non-default writer setting is disclosed: every arm also writes the same arrays with the default
      write(path) call into default_writer/, and the check stage records RadAccord's reader verdict on
      those files (Section 8.7, T-E3.1).
Documented MONAI semantics kept as is: the computation is float64 but "the output data type is
always float32" (SpatialResample docstring); the image is written as float32 and declared float32
(e3_design.OUTPUT_DTYPE).
padding_mode="border" (MONAI's default) replicates the edge sample; every target centre lies inside
the source grid.
"""
from pathlib import Path
import os

os.environ.setdefault('CUDA_VISIBLE_DEVICES', '')

import nibabel as nib  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402

torch.set_num_threads(1)
try:
    torch.set_num_interop_threads(1)
except RuntimeError:
    pass

import monai  # noqa: E402
from monai.data import NibabelWriter  # noqa: E402
from monai.transforms import LoadImage, SpatialResample  # noqa: E402

from . import common  # noqa: E402


def versions():
    return {'monai': monai.__version__, 'torch': torch.__version__, 'nibabel': nib.__version__,
            'numpy': np.__version__, 'torch_threads': torch.get_num_threads(), 'device': 'cpu'}


def _load(path):
    return LoadImage(reader='NibabelReader', image_only=True, ensure_channel_first=True, dtype=np.float64)(str(path))


def _write(array, affine, dtype, path, millimetre_header=True):
    writer = NibabelWriter(output_dtype=dtype)
    writer.set_data_array(array, channel_dim=None)
    writer.set_metadata({'affine': affine, 'original_affine': affine}, resample=False)
    if millimetre_header:
        header = nib.Nifti1Header()
        header.set_xyzt_units('mm')
        header.set_data_dtype(dtype)
        writer.write(str(path), verbose=False, header=header)
    else:
        writer.write(str(path), verbose=False)  # MONAI's default call (no header)


def produce(fault, arm, source, out_image, out_mask, partner_mask=None, producer='monai'):
    if producer != 'monai' or fault != 'F1' or arm not in ('control', 'fault'):
        raise ValueError('This producer implements F1 only.')
    grid = common.f1_target_grid_from_file(source['image'])
    destination = torch.as_tensor(grid['affine'], dtype=torch.float64)
    size = tuple(int(n) for n in grid['shape'])
    image, mask = _load(source['image']), _load(source['mask'])
    linear = SpatialResample(mode='bilinear', padding_mode='border', align_corners=False, dtype=np.float64)
    nearest = SpatialResample(mode='nearest', padding_mode='border', align_corners=False, dtype=np.float64)
    resampled = linear(image, dst_affine=destination, spatial_size=size)
    labels = (linear if arm == 'fault' else nearest)(mask, dst_affine=destination, spatial_size=size)
    image_array = resampled.detach().cpu().numpy()[0]
    label_array = labels.detach().cpu().numpy()[0]
    selected = label_array >= common.MASK_THRESHOLD if arm == 'fault' else label_array
    output_affine = resampled.affine.detach().cpu().numpy()
    label_affine = labels.affine.detach().cpu().numpy()
    mask_array = np.asarray(selected).astype(np.uint8)
    _write(image_array, output_affine, np.float32, out_image)
    _write(mask_array, label_affine, np.uint8, out_mask)
    # Disclosure of the non-default writer setting: the same arrays written with MONAI's default call.
    default_dir = Path(out_image).parent / 'default_writer'
    default_dir.mkdir(parents=True, exist_ok=True)
    default_image, default_mask = default_dir / 'candidate_image.nii.gz', default_dir / 'candidate_mask.nii.gz'
    _write(image_array, output_affine, np.float32, default_image, millimetre_header=False)
    _write(mask_array, label_affine, np.uint8, default_mask, millimetre_header=False)
    calls = ['LoadImage(reader="NibabelReader", image_only=True, ensure_channel_first=True, dtype=float64)',
             'SpatialResample(mode="bilinear", padding_mode="border", align_corners=False, dtype=float64)'
             '(image, dst_affine, spatial_size)',
             'SpatialResample(mode="' + ('bilinear' if arm == 'fault' else 'nearest') + '", padding_mode="border", '
             'align_corners=False, dtype=float64)(mask, dst_affine, spatial_size)' + (' then >= 0.5' if arm == 'fault'
                                                                                       else ''),
             'NibabelWriter(output_dtype).set_data_array/set_metadata(resample=False)/write(header with mm units)',
             'default_writer/: the same arrays with NibabelWriter(output_dtype).write(path) (MONAI defaults)']
    return {'calls': calls, 'library_versions': versions(),
            'non_default_settings': ['NibabelWriter.write(header=Nifti1Header with xyzt units "mm") '
                                     '(default: no header, units unknown)',
                                     'LoadImage(dtype=float64) (default: float32; SpatialResample computes in '
                                     'float64 by default and its output stays float32)'],
            'default_writer': common.candidate_files_record(default_image, default_mask),
            'operation': {'target_shape': grid['shape'], 'target_affine_ras': grid['affine'],
                          'index_map': grid['index_map'], 'grid_mm': grid['grid_mm'],
                          'source_spacing_mm': grid['source_spacing_mm'], 'padding_mode': 'border',
                          'align_corners': False, 'computation_dtype': 'float64',
                          'output_dtype_image': str(resampled.dtype), 'image_mode': 'bilinear',
                          'mask_mode': 'bilinear' if arm == 'fault' else 'nearest',
                          'mask_threshold': common.MASK_THRESHOLD if arm == 'fault' else None,
                          'output_affine_minus_target_max_abs': float(np.max(np.abs(output_affine - grid['affine'])))}}
