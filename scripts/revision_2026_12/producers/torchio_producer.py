"""TorchIO 1.2.1 producer (ENV_TORCHIO): F1 and F2.

TorchIO reads with SimpleITK (ScalarImage/LabelMap from a path keep the stored dtype) and writes
with Image.save (SimpleITK writer, compressed NIfTI).
  F1: Resample(target=(target shape, target affine), image_interpolation="linear",
      label_interpolation="nearest") on a Subject: the documented (spatial_shape, affine) target,
      which TorchIO hands to a SimpleITK ResampleImageFilter (identity transform, default value 0,
      output pixel type = input pixel type). The image is resampled as a float64 ScalarImage so
      that the linear values are not cast back to the stored type. Control mask: LabelMap (nearest
      neighbour). Fault mask: the label resampled as a float64 ScalarImage (linear), then >= 0.5.
  F2: fault ScalarImage(tensor=data) / LabelMap(tensor=data) without an affine (identity affine);
      control with affine=image.affine, for image and mask alike.
"""
import os

os.environ.setdefault('CUDA_VISIBLE_DEVICES', '')

import numpy as np  # noqa: E402
import torch  # noqa: E402

torch.set_num_threads(1)
try:
    torch.set_num_interop_threads(1)
except RuntimeError:
    pass

import SimpleITK as sitk  # noqa: E402
import torchio as tio  # noqa: E402

from . import common  # noqa: E402

sitk.ProcessObject.SetGlobalDefaultNumberOfThreads(1)


def versions():
    import nibabel
    return {'torchio': tio.__version__, 'torch': torch.__version__, 'SimpleITK': sitk.Version_VersionString(),
            'nibabel': nibabel.__version__, 'numpy': np.__version__, 'torch_threads': torch.get_num_threads(),
            'device': 'cpu'}


def _f1(arm, source, out_image, out_mask):
    grid = common.f1_target_grid_from_file(source['image'])
    loaded_image = tio.ScalarImage(str(source['image']))
    loaded_mask = tio.LabelMap(str(source['mask']))
    image = tio.ScalarImage(tensor=loaded_image.data.to(torch.float64), affine=loaded_image.affine)
    if arm == 'control':
        mask = tio.LabelMap(tensor=loaded_mask.data, affine=loaded_mask.affine)
    else:
        mask = tio.ScalarImage(tensor=loaded_mask.data.to(torch.float64), affine=loaded_mask.affine)
    target = (tuple(int(n) for n in grid['shape']), np.asarray(grid['affine'], dtype=np.float64))
    transform = tio.Resample(target=target, image_interpolation='linear', label_interpolation='nearest')
    resampled = transform(tio.Subject(image=image, mask=mask))
    out_image_object = resampled['image']
    out_mask_object = resampled['mask']
    if arm == 'fault':
        selected = (out_mask_object.data >= common.MASK_THRESHOLD).to(torch.uint8)
        out_mask_object = tio.LabelMap(tensor=selected, affine=out_mask_object.affine)
    out_image_object.save(str(out_image))
    out_mask_object.save(str(out_mask))
    calls = ['tio.ScalarImage(path); tio.LabelMap(path)',
             'tio.ScalarImage(tensor=data.to(float64), affine)',
             ('tio.LabelMap(tensor=mask, affine)' if arm == 'control'
              else 'tio.ScalarImage(tensor=mask.to(float64), affine) [label resampled as intensity]'),
             'tio.Resample(target=(shape, affine), image_interpolation="linear", label_interpolation="nearest")'
             '(tio.Subject(image, mask))' + (' then >= 0.5 -> LabelMap' if arm == 'fault' else ''),
             'Image.save (image, mask)']
    return {'calls': calls, 'library_versions': versions(),
            'non_default_settings': ['image converted to a float64 ScalarImage before Resample (default: stored type)'],
            'operation': {'target_shape': grid['shape'], 'target_affine_ras': grid['affine'],
                          'index_map': grid['index_map'], 'grid_mm': grid['grid_mm'],
                          'source_spacing_mm': grid['source_spacing_mm'], 'image_interpolation': 'linear',
                          'mask_interpolation': 'linear then >= 0.5' if arm == 'fault' else 'nearest',
                          'image_dtype_resampled': str(out_image_object.data.dtype),
                          'mask_dtype_written': str(out_mask_object.data.dtype)}}


def _f2(arm, source, out_image, out_mask):
    loaded_image = tio.ScalarImage(str(source['image']))
    loaded_mask = tio.LabelMap(str(source['mask']))
    if arm == 'fault':
        image = tio.ScalarImage(tensor=loaded_image.data)
        mask = tio.LabelMap(tensor=loaded_mask.data)
    else:
        image = tio.ScalarImage(tensor=loaded_image.data, affine=loaded_image.affine)
        mask = tio.LabelMap(tensor=loaded_mask.data, affine=loaded_mask.affine)
    image.save(str(out_image))
    mask.save(str(out_mask))
    calls = ['tio.ScalarImage(path); tio.LabelMap(path)',
             'tio.ScalarImage(tensor=data); tio.LabelMap(tensor=data) [no affine]' if arm == 'fault' else
             'tio.ScalarImage(tensor=data, affine=image.affine); tio.LabelMap(tensor=data, affine=mask.affine)',
             'Image.save (image, mask)']
    return {'calls': calls, 'library_versions': versions(), 'operation': {'kind': 'identity_round_trip'}}


def produce(fault, arm, source, out_image, out_mask, partner_mask=None, producer='torchio'):
    if producer != 'torchio' or arm not in ('control', 'fault'):
        raise ValueError('Unknown producer or arm.')
    if fault == 'F1':
        return _f1(arm, source, out_image, out_mask)
    if fault == 'F2':
        return _f2(arm, source, out_image, out_mask)
    raise ValueError('This producer implements F1 and F2 only.')
