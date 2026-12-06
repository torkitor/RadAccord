"""E2 plans, freezes and harness input manifests (REVISION_PROTOCOL.md Section 7; Appendix B.2, B.4, C.3, C.5).

One plan set is written per call. Plans are cut per engine and per collection, and per context or ROI
label where the protocol crosses them, so no run summary pools collections (Section 7, "Not pooled"):

  plan set          plans
  E2a               E2a_<heart|lung>_<engine>: the 24 frozen full volumes x identity, under the memory rule (7.2)
  E2b               E2b_<engine>: the 12 Heart full volumes x {linear 1.5 mm, cubic 2 mm} (7.3)
  E2c               E2c_ctx30_<engine>, E2c_ctx60_<engine>: the 12 Lung context crops x {linear, cubic} (7.4)
  E2c_full          E2c_full_<engine>: the 12 Lung full volumes x {linear, cubic}, under the memory rule (7.4);
                    planned without the context crops, so a refused context preparation does not block it
  E2d               E2d_<heart|lung>_<engine>: the eligible never-used Heart and Lung crops x 3 workflows (7.5)
  E2e_hippocampus   E2e_hippocampus_label<L>_<engine>: the eligible labels L of the 24 selected volumes (7.6)
  E2e_prostate      E2e_prostate_label<L>_<engine>: the eligible labels L of the Task05_Prostate pairs (7.6)

Every plan has the schema of the frozen harness (operational-benchmark-1): coverage mode, one repeat,
no warm-up, one native thread, image inputs bound by file SHA-256 with their collection and frozen
selection rank, and the frozen workflow configurations of
protocol/prospective_operational/coverage_plan.json copied unchanged (each plan keeps only the
configuration of its own engine, so the other engine has no slot in it). Plans are validated, cut into
slots and frozen with validate_plan, planned_slots, create_freeze and verify_freeze executed from the
frozen harness scripts/run_operational_benchmark.py (SHA-256 checked). The same functions in
revision_harness.py, which runs the plans, must be identical to them; otherwise nothing is written.

A slot excluded before execution is left out of the plans and listed with its rule, reason code,
final state and source eligibility in the not-planned record of the set, so every intention-to-evaluate
denominator stays complete (Section 1.5 item 1). Source ineligibility, preparation failure and native
failure remain distinct, as frozen (prospective_native_validation.md):
  memory_rule_appendix_B4  not_attempted       predicted peak above 12,288 MiB (Appendix B.4)
  source_eligibility       not_attempted       E2d (Section 7.5) and Task05_Prostate (Section 7.6): the frozen
                                               eligibility rules are not met (fixed reason codes)
  label_eligibility        not_attempted       Section 7.6: fewer than 8 voxels or an extent below 2
  preparation_failure      not_constructible   the input could not be prepared and verified (the crop or the
                                               Prostate T2 file); never "failed", which is a native failure
A not-planned record cites only the rules of its own plan set, each with the text of that set (RULE_TEXT).

Prepared inputs (E2c, E2d, E2e) come from REVPRIV/<arm>/prepared_manifest.json and its public receipt
(shared interface radaccord-revision-e2-prepared-1). Every source record must be a study-mode record of
this protocol for its section with the Section 0.2 label (E2e: and its exposure label). reason_code is a
status category in every prepared arm, as in scripts/build_prospective_plans.py: null, source_excluded
(frozen eligibility not met) or preparation_or_verification_failed; the specific codes are in the source's
verification (E2d: eligibility.exclusion_reasons; E2e: eligibility.source_reasons, and the category must be
the one those codes give) and are copied to the not-planned record. Every eligible crop must carry the
frozen crop record of scripts/prepare_clinical_crops.py (verification.crop: status prepared_and_verified,
label 1, its own context, bounds equal to the header dimensions, image and mask verification blocks with
exact decoded values and dtype, corner error at most 0.0001 mm at the frozen tolerance, every label-1 voxel
retained), as scripts/build_prospective_plans.py checks it; E2c crops must contain the frozen 10-mm
box and be a proper part of the frozen full shape. E2d and Prostate exclusions use the fixed codes of
scripts/select_msd_validation.py (Prostate also the codes of the T2 file: a pair without a verified extracted
T2 image, the released image missing included, is a preparation failure whose eligibility was not assessed,
Section 7.6 order). Every eligible Prostate source must carry the T2 re-read checks. The Prostate units are the
training pairs of the public inventory, read through the preparation, extraction and download records
(chained by SHA-256, archive MD5 equal to the pinned value); these records are bound in the freezes.
Hippocampus: Section 7.6 defines eligibility per label only, so every Hippocampus source must be source-
eligible with reason_code null; the frozen source-domain codes of the preparation are information only
(verification.eligibility.frozen_source_domain_codes), and any source-level exclusion stops plan generation
(it would be a deviation).

Study mode (command line; E2_PREPARATION_READINGS E2-PR01 and E2-PR07). Writing and --dry-run first refuse,
before any private file (the roots manifest included) is read, while another revision launcher, harness or
worker runs on the host (other_revision_processes(); a process whose command line cannot be read counts as one)
and when results/revision_2026_12/E2P/predictions.json exists (a plan written after E2-P would have no
prediction). The generator then runs preflight() of preflight.py with every file of the preparers' gate
E2_REQUIRED_FILES required (identical in e2_prepare_crops.py and e2e_prepare.py, read from their syntax trees),
requires that gate (every file of the launcher list run_e2.E2_CODE among them, an analysis script committed, no
untracked E2 file), requires the committed DEVIATIONS.md (working file equal to HEAD) to hold one entry with the
SHA-256 of E2_PREPARATION_READINGS (the readings of the E2 preparation and of this generator, a pre-execution
amendment) and every reading line verbatim, and requires the committed CLARIFICATIONS.md to record that SHA-256
inside its section 'E2 — Coverage extension (Section 7)'. Every plan set needs at least one passed study-mode
preflight record of the preparers in results/revision_2026_12/{E2c,E2d,E2e} (a prepared set: one of its own
preparation). The SHA-256 of every E2 file is compared with every earlier passed E2 record (preparation
preflights, plan indexes, predictions.json, run metadata; e2_freeze_state): from the first E2 preparation on the
E2 code is frozen, so a difference refuses generation unless the entries named with --deviation (repeatable)
together cover every changed file, each committed, dated after the records that bind another SHA-256 of the files
it covers, naming E2, listing their new SHA-256 and not one of the readings amendments. The record of these
checks is written into the plan index (study_gate). Run each plan set with --dry-run right after its preparation.

Shared E2 helpers (standard library only; run_e2.py, predict_states.py and analysis/e2_analysis.py import them,
the preparers import them lazily): E2_SECTION_HEADING and clarification_section(), committed_text() and pushed()
(read-only git, GIT_OPTIONAL_LOCKS=0, never a fetch), amendment_recorded(), cited_deviation(), e2_freeze_state(),
d6_prerequisites(), other_revision_processes(), readings_sha256(), READINGS_TITLES and OUTCOME_PARTLY.

Memory rule (Appendix B.4): predicted peak = slope x source megavoxels, megavoxels = product of the
NIfTI header dimensions / 1e6; a slot is attempted if and only if the prediction is at most
12,288 MiB. The predictions use the header-derived shapes of the frozen eligibility record; they are
checked against the crop receipt, the header of every full-volume file used, Appendix B.4 and Section
7 of both protocol files. Any disagreement stops plan generation. The runtime watchdog (Section 1.4
item 6, Section 7.2) is given to every uncropped volume: the E2a, E2b and E2c full volumes and the
E2e volumes ("full volume, no crop"; stricter reading), whose predicted peaks must all be below the cap.

Outputs (new files only; existing files are never overwritten):
  public, path-free:  results/revision_2026_12/<E2a|E2b|E2c|E2d|E2e>/plans/
                      <plan>_plan.json, <plan>_freeze.json, <set>_not_planned.json, <set>_plan_index.json
  private:            REVPRIV/<set>/plans/<plan>_inputs.json (harness input manifest, absolute paths) and
                      <set>_plans_private.json (paths and harness commands)
The plan index lists the SHA-256 of every plan, freeze and input manifest and the run settings each
plan needs; it is recorded before the first worker of the set starts. A set in which no plan has an
input still writes its not-planned record and index. Every check runs before the first file is
written; every recorded SHA-256 is checked again against the freezes before the index is written; if
a write or a check fails, the files written by that call are removed again.

No image is decoded and no extraction is run: full-volume files are hashed and their NIfTI header
dimensions read; prepared files are hashed.

    python -I -B -X utf8 scripts/revision_2026_12/e2_plans.py --roots <REVPRIV/roots.json> --plan-set E2a
        [--dry-run | --verify] [--deviation D<k> ...]
    python -I -B -X utf8 scripts/revision_2026_12/e2_plans.py --print-amendment | --print-clarification
  (without -I, -B or -X utf8 the command is refused before anything is read)
  --dry-run   every check (the study gate included), nothing written;
  --deviation (repeatable) a committed DEVIATIONS.md entry that covers E2 files changed since an earlier E2 record;
  --print-amendment, --print-clarification   the DEVIATIONS.md entry that records E2_PREPARATION_READINGS, and the
              block of the CLARIFICATIONS.md section 'E2 — Coverage extension (Section 7)' that records its SHA-256
              (no section heading); nothing else runs;
  --verify    before the first worker: index, plans, freezes, input manifests, not-planned record, bound
              files, prepared manifest and preparation records unchanged, freezes verified with the frozen
              verify_freeze, every input file still has its planned SHA-256, and the private record holds
              exactly the plans of the index with the harness commands rebuilt from their run settings;
              the study gate runs again and the index must record a passed study gate with the current
              readings. The launcher runs the commands of the verified private record, whose SHA-256 is
              reported.
"""
from __future__ import annotations

import argparse
import ast
import builtins
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parents[1]

PROTOCOL_ID = 'radaccord-revision-2026-12'
LABEL = 'Revision-stage, post hoc relative to the original frozen evaluation.'
SCHEMA_INDEX = 'radaccord-revision-e2-plan-index-1'
SCHEMA_NOT_PLANNED = 'radaccord-revision-e2-not-planned-1'
SCHEMA_PRIVATE = 'radaccord-revision-e2-plans-private-1'
SCHEMA_PREPARED = 'radaccord-revision-e2-prepared-1'

GENERATOR = 'scripts/revision_2026_12/e2_plans.py'
HARNESS = 'scripts/revision_2026_12/revision_harness.py'
FROZEN_HARNESS = 'scripts/run_operational_benchmark.py'
PROTOCOL_MD = 'protocol/revision_2026-12/REVISION_PROTOCOL.md'
PROTOCOL_JSON = 'protocol/revision_2026-12/revision_protocol.json'
REVISION_FREEZE = 'protocol/revision_2026-12/revision_freeze.json'
COVERAGE_PLAN = 'protocol/prospective_operational/coverage_plan.json'
COVERAGE_FREEZE = 'protocol/prospective_operational/coverage_freeze.json'
SELECTION_ORDER = 'protocol/sources/heldout_clinical/selection_order.json'
CROP_RECEIPT = 'protocol/sources/heldout_clinical/crop_receipt.json'
ELIGIBILITY = 'protocol/sources/heldout_clinical/selected_source_eligibility.json'
COHORT_RULES = 'protocol/new_cohort_selection.md'
CROP_PROCEDURE = 'scripts/prepare_clinical_crops.py'
SELECTOR = 'scripts/select_msd_validation.py'
HIPPOCAMPUS_DATASET = 'protocol/sources/Task04_Hippocampus_dataset.json'
FROZEN_SLOTS = {'pyradiomics': 'results/prospective_coverage/pyradiomics/planned_slots.json',
                'mirp': 'results/prospective_coverage/mirp/planned_slots.json'}
RESULTS = 'results/revision_2026_12'
# Preparation code of the shared interface (code_sha256 of each prepared manifest).
CROP_PREPARER = 'scripts/revision_2026_12/e2_prepare_crops.py'
E2E_PREPARER = 'scripts/revision_2026_12/e2e_prepare.py'
PREFLIGHT = 'scripts/revision_2026_12/preflight.py'

# Appendix C.1 and the revision freeze record. The SHA-256 of REVISION_PROTOCOL.md and
# revision_protocol.json are read from the revision freeze record once its own SHA-256 is checked.
FROZEN_SHA256 = {
    FROZEN_HARNESS: '6f59270cbb718fdcc54b9704354daba9e6afa19d370df8efbc9c74252e75caa5',
    CROP_PROCEDURE: '58316ab3cb29addb366b44fd109ab91484f77a9837489e65a4ca85c043119f99',
    SELECTOR: 'e619e7b32c58f6a1ead5dbdaaccbbab1666c613c83ccbe488e18ba9a9d21a304',
    COHORT_RULES: 'b039bf2361e520ab1e45b4b3226be8bbdcefcc142352ce9f80fa16a2e00ac25c',
    COVERAGE_PLAN: '5cb2e34b41c2217f8dea91ddabd411f05478702b75222d530319826f0003a983',
    COVERAGE_FREEZE: 'a6aa681e92833019bb13124d62e6094013ffd115384cc754c613a2e9afba2b37',
    SELECTION_ORDER: '4d205d8edb72289f4eb50c708e15203b942b057b8a11ebc01b9a6dbb2cadd593',
    CROP_RECEIPT: '9756050d585e1e0b0502c95526955ddddf66d98c180a8777c70acc97d8001387',
    ELIGIBILITY: '78c5aa0e30137144963eb40ff1039985ec527eef32840e826c40bfe249d36040',
    HIPPOCAMPUS_DATASET: '5ad98d4c7146d434badcdf4051d9ca98291056fc66083bee7904fdbceb0c356e',
    FROZEN_SLOTS['pyradiomics']: 'b0d66a2212c8d68569ddd6f4abb3da01f6067921017fab6a17a54de1e568d2a5',
    FROZEN_SLOTS['mirp']: 'd85ec07b1159efbb30f576451cba8975bd7f80ced53ab3f4860ea9645fdd78bf',
    REVISION_FREEZE: 'e84010bac762b8ec3f5e5f18579f26c074737a073e5ed986fc9e4a7b0b17d4be',
}
# The preparation code each prepared manifest must bind (more files may be listed). The two frozen
# procedures must carry their Appendix C.1 SHA-256.
PREPARATION_CODE = {
    'E2c': (CROP_PREPARER, PREFLIGHT, CROP_PROCEDURE),
    'E2d': (CROP_PREPARER, PREFLIGHT, CROP_PROCEDURE, SELECTOR),
    'E2e_hippocampus': (E2E_PREPARER, PREFLIGHT, SELECTOR),
    'E2e_prostate': (E2E_PREPARER, PREFLIGHT, SELECTOR, CROP_PROCEDURE),
}

PLAN_SETS = ('E2a', 'E2b', 'E2c', 'E2c_full', 'E2d', 'E2e_hippocampus', 'E2e_prostate')
ARM_FOLDER = {'E2a': 'E2a', 'E2b': 'E2b', 'E2c': 'E2c', 'E2c_full': 'E2c', 'E2d': 'E2d', 'E2e_hippocampus': 'E2e',
              'E2e_prostate': 'E2e'}
SECTION = {'E2a': '7.2', 'E2b': '7.3', 'E2c': '7.4', 'E2c_full': '7.4', 'E2d': '7.5', 'E2e_hippocampus': '7.6',
           'E2e_prostate': '7.6'}
FULL_VOLUME_SETS = ('E2a', 'E2b', 'E2c_full')
ENGINES = ('pyradiomics', 'mirp')
ENVIRONMENTS = {'pyradiomics': 'ENV_PYR', 'mirp': 'ENV_MIRP_B'}
MODALITY = {'Task02_Heart': 'mr', 'Task06_Lung': 'ct', 'Task04_Hippocampus': 'mr', 'Task05_Prostate': 'mr'}
FULL_VOLUME_COLLECTIONS = ('Task02_Heart', 'Task06_Lung')
COLLECTION_NAME = {'Task02_Heart': 'heart', 'Task06_Lung': 'lung'}
WORKFLOWS = {'mr': ('identity_mr', 'linear_1p5_mr', 'cubic_2_mr'), 'ct': ('identity_ct', 'linear_1p5_ct', 'cubic_2_ct')}
WORKFLOW_CLASS = {'identity_mr': 'identity', 'identity_ct': 'identity', 'linear_1p5_mr': 'resampled',
                  'linear_1p5_ct': 'resampled', 'cubic_2_mr': 'resampled', 'cubic_2_ct': 'resampled'}

# Appendix B.4 and Section 7.2. Resampled workflows use the cubic-probe slopes.
MEMORY_CAP_MIB = 12288
SLOPES = {('pyradiomics', 'identity'): Decimal('47.587'), ('pyradiomics', 'resampled'): Decimal('97.664'),
          ('mirp', 'identity'): Decimal('173.901'), ('mirp', 'resampled'): Decimal('212.630')}
THRESHOLDS_MVOX = {('pyradiomics', 'identity'): Decimal('258.22'), ('pyradiomics', 'resampled'): Decimal('125.82'),
                   ('mirp', 'identity'): Decimal('70.66'), ('mirp', 'resampled'): Decimal('57.79')}
PROBE_MVOX = Decimal('12.288')
B4_NAMES = {('pyradiomics', 'identity'): 'PyRadiomics identity', ('pyradiomics', 'resampled'): 'PyRadiomics resampled',
            ('mirp', 'identity'): 'MIRP identity', ('mirp', 'resampled'): 'MIRP resampled'}
MEMORY_REASON = 'not_attempted: predicted to exceed host memory'

# Section 1.5 items 4 and 5.
TIMEOUT_FULL_OR_CONTEXT = 1800
TIMEOUT_CROP_OR_SMALL = 300
MAX_CONCURRENT_CROP_WORKERS = 6
# Section 7.6: per-label eligibility.
LABEL_MIN_VOXELS = 8
LABEL_MIN_EXTENT = 2

# Statements of REVISION_PROTOCOL.md that the computed memory rule must reproduce.
PROTOCOL_STATEMENTS = (
    'Otherwise it is recorded as `not_attempted: predicted to exceed host memory`.',
    '4 MIRP Lung identity slots are not attempted (lung_074, lung_020, lung_025, lung_073), so **44 slots are attempted**.',
    '= **48 slots**, all attempted. The largest predicted peak is 2,831 MiB (MIRP resampled, 13.312 Mvox).',
    'PyRadiomics: 22 attempted (lung_073 not attempted, 2 slots);',
    'MIRP: 6 attempted (lung_037, lung_038, lung_078; the other 9 sources × 2 not attempted).',
    'In total **28 of 48 attempted** (Appendix B.4).',
    'contexts **{30 mm, 60 mm} = 96 new slots**',
    '59 sources × 3 workflows × 2 engines = **354 slots**.',
    '24 × 2 labels × 3 workflows × 2 engines = **288 slots**.',
    '**Eligibility per label:** ≥ 8 voxels and bounding-box extent ≥ 2 on each axis.',
)

HARNESS_FUNCTIONS = ('identifier', 'validate_plan', 'planned_slots', 'create_freeze', 'verify_freeze', 'load_pair')
EXECUTED_FUNCTIONS = ('identifier', 'validate_plan', 'planned_slots', 'create_freeze', 'verify_freeze')
HARNESS_CONSTANTS = ('SCHEMA', 'ENGINES', 'REQUIRED_FREEZE_FILES')

PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/|file:')
IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}')
HEX64 = re.compile(r'[0-9a-f]{64}')
REASON_CODE = re.compile(r'[a-z0-9_]+(?::[a-z0-9_]+)*')
RELATIVE_FILE = re.compile(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*')
BASENAME = re.compile(r'([a-z]+_[0-9]+)\.nii\.gz')

PREPARED_TOP_KEYS = {'schema', 'arm', 'created_utc', 'code_sha256', 'sources'}
PREPARED_SOURCE_KEYS = {'id', 'collection', 'source_basename', 'modality', 'selection_rank', 'context_mm', 'image',
                        'mask', 'image_sha256', 'mask_sha256', 'source_image_sha256', 'source_mask_sha256', 'eligible',
                        'reason_code', 'labels', 'verification'}
PREPARED_LABEL_KEYS = {'eligible', 'voxels', 'bbox_extent', 'reason_code'}
# verify_crop of scripts/prepare_clinical_crops.py: fixed corner-error bound and tolerance.
GEOMETRY_TOLERANCE_MM = 1e-4
# Fixed reason codes of the frozen selector scripts/select_msd_validation.py (every reasons.append of the
# file; checked against its source). The label-1 support codes are applied per label in E2e (Section 7.6).
FROZEN_ELIGIBILITY_CODES = frozenset(
    [f'{kind}:{code}' for kind in ('image', 'mask') for code in (
        'not_scalar_3d_domain', 'not_real_numeric', 'units_not_mm', 'nonfinite_affine', 'singular_affine',
        'nonorthogonal_axes', 'no_active_transform', 'qform_sform_conflict', 'source_read_failed',
        'source_hash_unavailable', 'nonfinite_decoded_values')] +
    ['paired_shape_mismatch', 'paired_affine_mismatch', 'mask:nonintegral_labels', 'mask:foreground_fewer_than_8_voxels',
     'mask:foreground_not_3d_extent', 'content:eligibility_read_failed'])
LABEL_FEWER_THAN_8 = 'mask:foreground_fewer_than_8_voxels'
LABEL_NOT_3D = 'mask:foreground_not_3d_extent'
LABEL_READ_FAILED = 'content:eligibility_read_failed'
LABEL_SUPPORT_CODES = frozenset({LABEL_FEWER_THAN_8, LABEL_NOT_3D})
SOURCE_HASH_CODES = frozenset({'image:source_hash_unavailable', 'mask:source_hash_unavailable'})
# reason_code of a prepared source is a status category in every arm (scripts/build_prospective_plans.py): null,
# SOURCE_EXCLUDED (frozen eligibility not met) or PREPARATION_FAILED (the frozen crop procedure of E2c and E2d,
# or the Section 7.6 T2 file of Task05_Prostate, could not prepare and verify the input).
SOURCE_EXCLUDED = 'source_excluded'
PREPARATION_FAILED = 'preparation_or_verification_failed'
CATEGORY_CODES = (SOURCE_EXCLUDED, PREPARATION_FAILED)
# Task05_Prostate (e2e_prepare.py), in the order of Section 7.6: the T2 channel is extracted first and the frozen
# scalar-3D eligibility is then applied to the extracted 3D image. A code of E2E_PREPARATION_CODES means that there
# is no verified extracted T2 image (the released image missing or its SHA-256 unreadable included), so the frozen
# eligibility was not assessed on the harness input: preparation_or_verification_failed, whatever other codes the
# inspection of the released files found. Every other code is a frozen exclusion of the extracted T2 image and the
# released label file (mask:source_hash_unavailable included, as in the frozen selector). The label-1 support codes
# apply to each label (Section 7.6), never to a source.
E2E_PREPARATION_CODES = ('image:source_hash_unavailable', 'image:t2_channel_not_identified',
                         'image:t2_channel_unavailable', PREPARATION_FAILED)
PROSTATE_SOURCE_CODES = (FROZEN_ELIGIBILITY_CODES-LABEL_SUPPORT_CODES) | frozenset(E2E_PREPARATION_CODES)
# Task04_Hippocampus: Section 7.6 defines eligibility per label only, so no source is excluded. The frozen
# source-domain codes of inspect() are recorded as information in verification.eligibility.frozen_source_domain_codes
# (the files are hash-checked against Appendix C.5 before they are read, so their hashes cannot be unavailable).
HIPPOCAMPUS_RECORDED_CODES = FROZEN_ELIGIBILITY_CODES-LABEL_SUPPORT_CODES-SOURCE_HASH_CODES
HIPPOCAMPUS_NO_EXCLUSION = ('Section 7.6 defines no source-level exclusion for Hippocampus (eligibility per label '
                            'only); a source-level exclusion must be recorded as a deviation.')
E2E_EXPOSURE = {'E2e_hippocampus': 'development-exposed', 'E2e_prostate': 'never used by this project'}
# Section 7.6 T2 file: re-read checks of e2e_prepare.py verify_t2 that every eligible source must carry.
T2_REQUIRED_CHECKS = ('frozen_verify_crop', 'output_nifti1_3d', 'shape_equal', 'decoded_values_equal',
                      'decoded_dtype_equal', 'unit_scaling_stored', 'stored_spatial_fields_unchanged', 'affine_equal')
# Public Prostate records written by e2e_prepare.py (Section 7.6: download, extraction, inventory, preparation).
E2E_RESULTS = f'{RESULTS}/E2e'
PROSTATE_RECORD = f'{E2E_RESULTS}/prostate_preparation_record.json'
PROSTATE_MD5 = '35138f08b1efaef89d7424d2bcc928db'
PROSTATE_SCHEMAS = {'record': 'radaccord-revision-e2e-preparation-record-1',
                    'inventory': 'radaccord-revision-e2e-prostate-inventory-1',
                    'extraction': 'radaccord-revision-e2e-prostate-extraction-1',
                    'download': 'radaccord-revision-e2e-download-1'}
PLAIN_JSON_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,120}\.json')
# REVPRIV/<arm>/prepared_manifest.json (shared interface) and its public receipt. Both E2e arms map
# to results/revision_2026_12/E2e/; the receipt is found among these names by its arm field.
RECEIPT_CANDIDATES = {
    'E2c': ('E2c/prepared_receipt.json',),
    'E2d': ('E2d/prepared_receipt.json',),
    'E2e_hippocampus': ('E2e/prepared_receipt.json', 'E2e/hippocampus/prepared_receipt.json',
                        'E2e/E2e_hippocampus/prepared_receipt.json', 'E2e/prepared_receipt_hippocampus.json',
                        'E2e/hippocampus_prepared_receipt.json', 'E2e/E2e_hippocampus_prepared_receipt.json'),
    'E2e_prostate': ('E2e/prepared_receipt.json', 'E2e/prostate/prepared_receipt.json',
                     'E2e/E2e_prostate/prepared_receipt.json', 'E2e/prepared_receipt_prostate.json',
                     'E2e/prostate_prepared_receipt.json', 'E2e/E2e_prostate_prepared_receipt.json'),
}

# Rules of the not-planned record and the final state each gives (Section 1.5 item 1). The text of a rule is that of
# the arm whose record cites it; a set can cite only the rules listed for it in RULE_TEXT.
RULES = {'memory_rule_appendix_B4': 'not_attempted', 'source_eligibility': 'not_attempted',
         'label_eligibility': 'not_attempted', 'preparation_failure': 'not_constructible'}
MEMORY_RULE_TEXT = ('Appendix B.4 and Section 7.2: predicted peak = slope x source megavoxels (product of the NIfTI '
                    'header dimensions / 1e6); attempted if and only if the prediction is at most 12,288 MiB; resampled '
                    'workflows use the cubic-probe slopes.')
LABEL_RULE_TEXT = ('Section 7.6: a label is eligible with at least 8 voxels and a bounding-box extent of at least 2 on '
                   'each axis.')
CROP_FAILURE_TEXT = ('The input of the slot, a crop made by the frozen procedure of scripts/prepare_clinical_crops.py, '
                     'could not be prepared and verified, so the slot cannot be constructed. It is neither a source '
                     'exclusion nor a native failure (source ineligibility, preparation failure and native failure remain '
                     'distinct, as frozen); source_eligible gives the eligibility of the source.')
RULE_TEXT = {
    'E2a': {'memory_rule_appendix_B4': MEMORY_RULE_TEXT},
    'E2b': {'memory_rule_appendix_B4': MEMORY_RULE_TEXT},
    'E2c_full': {'memory_rule_appendix_B4': MEMORY_RULE_TEXT},
    'E2c': {'preparation_failure': CROP_FAILURE_TEXT+' Every E2c source is eligible in the frozen eligibility record '
                                                     '(Section 7.4).'},
    'E2d': {'source_eligibility': ('Section 7.5: the source does not meet the frozen eligibility rules of '
                                   'protocol/new_cohort_selection.md, assessed without RadAccord with the fixed reason '
                                   'codes of scripts/select_msd_validation.py; it stays in the denominator (Section 1.5 '
                                   'item 1) with the reason code source_excluded and its frozen codes in '
                                   'detailed_reason_codes.'),
            'preparation_failure': CROP_FAILURE_TEXT},
    'E2e_hippocampus': {'label_eligibility': LABEL_RULE_TEXT},
    'E2e_prostate': {
        'source_eligibility': ('Section 7.6: the frozen scalar-3D eligibility (protocol/new_cohort_selection.md, fixed '
                               'reason codes of scripts/select_msd_validation.py, with its label-1 support criterion '
                               'replaced by the per-label criterion), applied to the extracted 3D T2 image and the '
                               'released label file, is not met; the source stays in the denominator (Section 1.5 item '
                               '1) with the reason code source_excluded and its frozen codes in detailed_reason_codes.'),
        'label_eligibility': LABEL_RULE_TEXT,
        'preparation_failure': ('The Section 7.6 T2 file of the slot could not be prepared and verified (the released '
                                'image missing or its SHA-256 unreadable, no single T2 modality in dataset.json, a channel '
                                'that cannot be extracted, or a failed extraction or re-read check), so the slot cannot '
                                'be constructed and the frozen eligibility, which Section 7.6 applies to the extracted 3D '
                                'image, was not assessed (source_eligible null). It is neither a source exclusion nor a '
                                'native failure.')},
}


def rule_text(plan_set, rule):
    """The text of a not-planned rule as the record of plan_set cites it (RULE_TEXT)."""
    require(rule in RULE_TEXT[plan_set], f'{plan_set}: the rule {rule} does not apply to this plan set.')
    return RULE_TEXT[plan_set][rule]


# Readings of the protocol text that the E2 preparation (e2_prepare_crops.py, e2e_prepare.py) and this generator apply,
# fixed before execution as a pre-execution amendment (Sections 0.4 and 14): in study mode the two preparers and this
# generator refuse to start unless the committed DEVIATIONS.md holds an entry with the SHA-256 of the canonical JSON of
# this list (readings_sha256) and every reading line verbatim, and the committed CLARIFICATIONS.md records that SHA-256
# in its E2 section. The preparers read this literal from the syntax tree of this file. Print the entry with
# --print-amendment and the CLARIFICATIONS.md block with --print-clarification.
E2_PREPARATION_READINGS = (
    {'id': 'E2-PR01', 'sections': '1.4, 0.4, 4, 14', 'rule': (
        'Committed code and order: E2 preparation is the first step of E2 and runs before E2-P, so that E2-P covers '
        'every planned slot (Section 7.1); E2-P is committed before any E2 extraction (Section 4, step 4). Preparation '
        'starts only after E5, E6b, E3 and E4 have their run records (Section 4 as amended by D6 and D7) and after the '
        'E2 code has passed its self-tests. Before any E2 preparation starts (e2_prepare_crops.py e2c and e2d; '
        'e2e_prepare.py hippocampus, prostate-download, prostate-extract and prostate-prepare), every file of '
        'E2_REQUIRED_FILES (the two preparers, e2_plans.py, predict_states.py, run_e2.py and analysis/e2_analysis.py, '
        'each with its self-test, preflight.py and revision_harness.py) is tracked and unmodified at HEAD, and the list '
        'contains every file of the launcher list run_e2.E2_CODE; at least one analysis/e2*.py is tracked; no E2 file '
        'under scripts/revision_2026_12/ is untracked; DEVIATIONS.md records the SHA-256 of these readings and '
        "CLARIFICATIONS.md records it in the section 'E2 — Coverage extension (Section 7)'. From the first E2 "
        'preparation on, the E2 code is frozen. A later change to any E2 file (the plan generator and the E2 analysis '
        'script included) is a deviation whose DEVIATIONS.md entry is dated after the passed preparation preflight '
        'records, names E2, lists the new SHA-256 of every changed file and is not one of the readings amendments; it '
        'is recorded before the changed code runs and is named with --deviation (repeatable). Plan generation, E2-P '
        'and every arm launch compare the SHA-256 of every E2 file with every earlier passed E2 record (preparation '
        'preflights, plan indexes, predictions.json, run metadata), refuse on a difference that no named entry covers, '
        'and record the comparison. Every plan set, prepared or not, requires at least one passed study-mode '
        'preparation preflight record, and each plan set is checked with e2_plans.py --dry-run right after its '
        'preparation.')},
    {'id': 'E2-PR02', 'sections': '1.5 item 1, 7.4-7.6', 'rule': (
        'Status categories and final states: reason_code of a prepared source is a status category, as in '
        'scripts/build_prospective_plans.py: null for an eligible source, source_excluded when the frozen eligibility '
        'is not met, preparation_or_verification_failed when the input could not be prepared and verified. The '
        'specific codes stay in the source verification and are copied to the not-planned record '
        '(detailed_reason_codes). The plan generator gives a source_excluded source not_attempted slots (rule '
        'source_eligibility, source_eligible false; E2d and Task05_Prostate only), a preparation failure '
        'not_constructible slots (rule preparation_failure; source_eligible true where the frozen eligibility was met, '
        'null where it was not assessed) and an ineligible label not_attempted slots (rule label_eligibility); a '
        'not-planned record cites only the rules of its own plan set, with the text of that set. Source '
        'ineligibility, preparation failure and native failure stay distinct.')},
    {'id': 'E2-PR03', 'sections': '7.4', 'rule': (
        'E2c context series: the 12 frozen Lung rows of the frozen private ledger are prepared by prepare() of '
        'scripts/prepare_clinical_crops.py with only context_mm changed (30 and 60 mm), each frozen function called '
        'unchanged. Every E2c source is eligible in the frozen eligibility record, so only the crop preparation can '
        'fail (not_constructible). Replication guard, an addition to Section 7.4: before any 30- or 60-mm crop is '
        'written, the frozen 10-mm crops are made again from the same rows under the identifiers '
        'TASK_BASENAME_replica10 and compared with the frozen crop_receipt.json in every deterministic field; a '
        'difference, or a replica that failed for a reason other than an operating-system or memory error, stops the '
        'arm as frozen_10mm_replication_differs (no technical retry); a replica of a source available at launch that '
        'failed with such an error, or no comparable replica, stops it as frozen_10mm_replication_not_established '
        '(technical retry allowed). A 30- or 60-mm crop that equals the whole released volume stops plan generation. '
        'A per-record exception while one source is prepared makes that source preparation_or_verification_failed '
        '(its slots not_constructible); it does not stop the arm.')},
    {'id': 'E2-PR04', 'sections': '7.5, B.2', 'rule': (
        'E2d: the 8 Heart and 51 Lung never-used pairs in the frozen hash order of Appendix B.2. Eligibility is '
        'assessed without RadAccord as main() of scripts/select_msd_validation.py assesses it: inspect() and the '
        'SHA-256 of both files, taken immediately before it; a SHA-256 that cannot be read adds '
        '<kind>:source_hash_unavailable. Eligible sources are then cropped by the frozen prepare() with the 10-mm '
        'context and its verification. A released file whose SHA-256 differs from Appendix C.3 refuses the launch of '
        'E2c or E2d; a file missing or unreadable at launch refuses it unless --record-unavailable-sources is given, '
        'which applies the frozen per-unit rule (E2d: source_excluded with the frozen codes; E2c: preparation_failed). '
        'A per-record exception while one source is prepared makes that source preparation_or_verification_failed '
        '(its slots not_constructible); it does not stop the arm.')},
    {'id': 'E2-PR05', 'sections': '7.6', 'rule': (
        'Hippocampus: Section 7.6 defines eligibility per label only, so no Hippocampus source is excluded and every '
        'source has reason_code null. The 48 released files are compared with Appendix C.5 before any voxel is read; a '
        'difference stops the step. The frozen source-domain checks of inspect() of scripts/select_msd_validation.py '
        'are run and their codes are recorded as information (verification.eligibility.frozen_source_domain_codes); '
        'they exclude no source and no slot. Label L (1 and 2) is eligible if mask == L has at least 8 voxels and a '
        'bounding-box extent of at least 2 voxels along every axis of the stored array; a label whose statistics cannot '
        'be read (no three-dimensional mask array) is not eligible (content:eligibility_read_failed). The plan '
        'generator refuses any Hippocampus source-level exclusion and requires every Hippocampus image and mask to have '
        'equal three-dimensional header dimensions; otherwise it stops, and how to proceed is a recorded deviation.')},
    {'id': 'E2-PR06', 'sections': '7.6', 'rule': (
        'Task05_Prostate, in the order of Section 7.6 (channel selection first, then the frozen scalar-3D eligibility '
        'applied to the extracted 3D image): a pair without a verified extracted T2 image (the released image file '
        'missing or its SHA-256 unreadable, no single T2 modality over channels 0..n-1 in dataset.json, a channel that '
        'cannot be extracted, or a failed extraction or re-read check) is preparation_or_verification_failed: its slots '
        'are not_constructible and its eligibility is not assessed (source_eligible null), also when a frozen code of '
        'the released label file is found; the frozen inspection of the released files is still run where it can '
        'complete and its codes are recorded. A pair with a verified T2 image is source_excluded if the frozen '
        'eligibility of protocol/new_cohort_selection.md (inspect() of scripts/select_msd_validation.py), applied to '
        'the extracted T2 image and the released label file with its label-1 support criterion replaced by the '
        'per-label criterion, is not met (mask:source_hash_unavailable and mask:source_read_failed included); '
        'otherwise its labels follow the Hippocampus label rule.')},
    {'id': 'E2-PR07', 'sections': '1.5 items 2 and 7, 0.4, 7.6', 'rule': (
        'Runs and retries: there is no automatic retry. E2c and E2d: a technical retry (--technical-retry-of, '
        '--retry-reason) only after an attempt that ended without a run record, with an operating-system, memory or '
        'keyboard-interrupt error (for example a transient file lock on the frozen receipt write, which is not '
        'changed), or with frozen_10mm_replication_not_established; it uses the same code, records and configuration '
        'in new attempt folders, and earlier attempts are kept. E2e: once a run of a step has started, a new run is a '
        'technical retry (after an interrupted run or an unexpected exception; identical code and configuration) or a '
        'deviation rerun whose own DEVIATIONS.md entry is dated after the run it follows; a run refused by its '
        'preflight was not started and uses up no entry; any second Prostate download is a deviation. Partial outputs: '
        'a run that stops or is interrupted after its preflight, before the last output of its step is written, '
        'renames every final output it has already written under its canonical name to <stem>_attempt<n><suffix> '
        '(content unchanged) and records the renames with their SHA-256; outputs left under canonical names by a run '
        'that ended without any record (for example after a power loss) are renamed in the same way by the next '
        'technical retry (or, for E2e, deviation rerun) once its checks have passed and before it writes anything, so '
        'that every new run writes fresh canonical names. Once the last output of a step exists under its canonical '
        'name (E2c and E2d: the prepared manifest; E2e: the public preparation record, or the private inventory for '
        'prostate-extract), the step has produced its outputs and no new run of it starts. Every '
        'preparation step records its UTC times and the power state (Section 1.5 item 7) at its start and end, '
        'descriptively. A stop that admits no technical retry (for example frozen_10mm_replication_differs or a '
        'Prostate archive MD5 mismatch) interrupts the arm: its slots are not_constructible with the stop code, and any '
        'rerun is a deviation. No preparation step and no plan generation starts in study mode while another revision '
        'launcher, harness or worker runs on the host (a process whose command line cannot be read counts as one); the '
        'processes found are recorded.')},
)
DEVIATIONS_FILE = 'protocol/revision_2026-12/DEVIATIONS.md'
CLARIFICATIONS_FILE = 'protocol/revision_2026-12/CLARIFICATIONS.md'
DEVIATION_ID = re.compile(r'D[1-9][0-9]*')
# Shared binding constants of the four E2 readings amendments (cross-component contract): the one E2 section of
# CLARIFICATIONS.md that records their SHA-256, their titles and the outcome sentence they share.
E2_SECTION_HEADING = '## E2 — Coverage extension (Section 7)'
READINGS_TITLES = ('E2 preparation pre-execution amendment: readings bound before execution',
                   'E2-P pre-execution amendment: interpretations bound before execution',
                   'E2 launcher pre-execution amendment: readings bound before execution',
                   'E2 analysis pre-execution amendment: readings bound before execution')
OUTCOME_PARTLY = ('partly. Section 3 items 1, 2 and 4 of REVISION_PROTOCOL.md disclose E2 exposures from before this '
                  'protocol: the la_014 PyRadiomics full-volume identity probe (pair state, checkpoint states and '
                  'ambiguity counts), the la_005 timing-only full-volume probes, and geometry-only facts (tie-plane '
                  'counts of the frozen declarations, crop-versus-full grid offsets and Lung full-volume voxel counts). '
                  'No E2 preparation, plan, E2-P prediction or E2 extraction had been run on study data.')
# The readings lists of the four E2 components (file, literal name). An entry named for an E2 code change must not be
# one of their amendments (E2-PR01); the lists that are plain literals are read from their syntax trees.
READINGS_SOURCES = (('scripts/revision_2026_12/e2_plans.py', 'E2_PREPARATION_READINGS'),
                    ('scripts/revision_2026_12/predict_states.py', 'E2P_READINGS'),
                    ('scripts/revision_2026_12/run_e2.py', 'LAUNCH_READINGS'),
                    ('scripts/revision_2026_12/analysis/e2_analysis.py', 'ANALYSIS_READINGS'))
READING_LINE = re.compile(r'^  - (?:E2-PR|E2P-R|E2-L|E2-AN)[0-9]+ \(Section ', re.MULTILINE)
# CLARIFICATIONS.md, section E2_SECTION_HEADING: the summary items of the preparation readings (the exact wording is
# the DEVIATIONS.md entry).
CLARIFICATION_ITEMS = (
    '1. **Order and committed code.** Preparation is the first step of E2 and runs before E2-P, so that E2-P covers '
    'every planned slot (Section 7.1). It covers the 30- and 60-mm Lung crops, the 10-mm E2d crops, the Hippocampus '
    'label eligibility, and the Prostate download, T2 extraction and eligibility. E2-P is still committed before any '
    'E2 extraction (Section 4, step 4). Preparation starts only after E5, E6b, E3 and E4 have their run records (D6, '
    'D7) and after all E2 code has passed its self-tests. All E2 code is committed before the first preparation and is '
    'frozen from then on. A later change to any E2 file is a deviation, recorded before the changed code runs. Every '
    'later step (plans, E2-P, each arm) compares the E2 code with every earlier E2 record and refuses on a difference '
    'that no such entry covers.',
    '2. **Final states.** source_excluded gives not_attempted (E2d and Task05_Prostate only). A preparation failure '
    'gives not_constructible. An ineligible label gives not_attempted. Each not-planned record cites only the rules '
    'of its own plan set.',
    '3. **E2c.** The frozen crop procedure with only context_mm changed, after a replication of the frozen 10-mm crops '
    '(an addition to Section 7.4); a difference stops the arm.',
    '4. **E2d.** The frozen selector and crop procedure on the 59 never-used pairs, in Appendix B.2 order. In E2c and '
    'E2d, an exception while one source is prepared makes that source not constructible and does not stop the arm.',
    '5. **Hippocampus.** Eligibility is per label only. The frozen source-domain codes are recorded and exclude '
    'nothing; a Hippocampus source-level exclusion is refused.',
    '6. **Task05_Prostate.** T2 extraction comes first. Without a verified T2 image (a missing image file included), a '
    'pair is not constructible and its eligibility is not assessed. With one, the frozen eligibility is applied to the '
    'T2 image and the released label file.',
    '7. **Runs.**',
    '   - No automatic retry. Technical retries only after infrastructure failures, a transient file lock included.',
    '   - A stop that admits no technical retry (for example a failed replication or a Prostate checksum mismatch) '
    'interrupts the arm: its slots are not constructible with the stop code, and any rerun is a deviation.',
    '   - A run refused by its preflight uses up no deviation entry.',
    '   - The outputs of a run that did not complete are kept under attempt-labelled names, so every new run writes '
    'fresh canonical names; a step whose last output exists is not run again.',
    '   - No preparation or plan generation starts while another revision process runs on the host.',
    '   - UTC times and power state are recorded at start and end.',
)


def readings_sha256(readings=E2_PREPARATION_READINGS):
    """SHA-256 of the canonical JSON of a readings list (the rule shared by the four E2 readings amendments)."""
    text = json.dumps(list(readings), sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def reading_lines(readings):
    """The lines of a readings amendment that give each reading verbatim (format of DEVIATIONS.md)."""
    return [f"  - {entry['id']} (Section {entry['sections']}): {entry['rule']}" for entry in readings]


def next_entry_number(deviations_text):
    numbers = [int(value) for value in re.findall(r'^### D(\d+):', deviations_text or '', re.MULTILINE)]
    return max(numbers, default=0)+1


def amendment_entry(deviations_text, utc=None):
    """The DEVIATIONS.md entry (format of that file) recording the E2 preparation readings before execution: exactly
    one '### D<next>:' block."""
    stamp = utc or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    lines = [f'### D{next_entry_number(deviations_text)}: {READINGS_TITLES[0]}',
             f'- UTC time: {stamp}',
             f'- Outcome of the affected arm seen before the change: {OUTCOME_PARTLY}',
             '- Reason: Sections 1.4 and 7.2-7.6 leave the following open, or the E2 preparation applies a stricter '
             'reading than their literal text (E2-PR03 adds the replication guard to Section 7.4). They are fixed before '
             'execution as a versioned amendment (Section 14). The E2 preparation preflight records and plan indexes '
             f'bind them with SHA-256 {readings_sha256()} (canonical JSON of the list below, '
             'e2_plans.E2_PREPARATION_READINGS); e2_prepare_crops.py, e2e_prepare.py and e2_plans.py refuse to start in '
             'study mode unless this file records that SHA-256.']
    lines += reading_lines(E2_PREPARATION_READINGS)
    lines += ['- Changed files: none of the protocol files; the readings are implemented in '
              'scripts/revision_2026_12/e2_prepare_crops.py, e2e_prepare.py and e2_plans.py, committed before the first '
              'E2 preparation (Section 1.4), whose SHA-256 values the preparation preflight records and plan indexes '
              'list.',
              '- Results affected: E2 (preparation records, plan sets and not-planned records of E2a to E2e; T-E2.1 to '
              'T-E2.4); no other experiment.']
    text = '\n'.join(lines)+'\n'
    require(not PATH_PATTERN.search(text), 'The amendment entry must be path-free.')
    return text


def clarification_block(deviations_text):
    """The block of the CLARIFICATIONS.md section E2_SECTION_HEADING that records the preparation readings: a bold lead
    naming the component, its DEVIATIONS.md entry and the SHA-256, then the summary items. It holds no '## ' line (the
    section heading is written once for the four E2 components)."""
    digest = readings_sha256()
    number = amendment_recorded(deviations_text, E2_PREPARATION_READINGS, digest) or \
        f'D{next_entry_number(deviations_text)}'
    lines = ['**Preparation and plans (scripts/revision_2026_12/e2_prepare_crops.py, e2e_prepare.py, e2_plans.py).** '
             f'The readings are bound with SHA-256 `{digest}` in {number} (outcome seen: partly, Section 3 items 1, 2 '
             'and 4); the three scripts refuse to start in study mode unless DEVIATIONS.md records it.',
             *CLARIFICATION_ITEMS]
    text = '\n'.join(lines)+'\n'
    require(not PATH_PATTERN.search(text) and not any(line.startswith('## ') for line in lines),
            'The clarification block must be path-free and hold no section heading.')
    return text


def clarification_section(text):
    """The E2 section of CLARIFICATIONS.md: exactly one line equal to E2_SECTION_HEADING, up to the next line that
    equals '---' or starts with '## ' (later sections are never searched); None otherwise."""
    lines = (text or '').splitlines()
    starts = [number for number, line in enumerate(lines) if line == E2_SECTION_HEADING]
    if len(starts) != 1:
        return None
    end = next((number for number in range(starts[0]+1, len(lines))
                if lines[number] == '---' or lines[number].startswith('## ')), len(lines))
    return '\n'.join(lines[starts[0]:end])+'\n'


def deviation_block(text, identifier):
    """The text of the single '### D<k>:' entry of DEVIATIONS.md, or None."""
    starts = [match for match in re.finditer(r'^### (D[0-9]+):', text or '', re.MULTILINE) if match.group(1) == identifier]
    if len(starts) != 1:
        return None
    following = re.compile(r'^#{1,3} ', re.MULTILINE).search(text, starts[0].end())
    return text[starts[0].start():following.start() if following else len(text)]


def amendment_recorded(text, readings, digest):
    """The identifier D<n> of the single '### D<n>:' entry (bounds as deviation_block) that contains digest and every
    reading of readings verbatim as whole lines (a reading whose rule has sub-bullets as those consecutive whole lines);
    None if there is no such entry or more than one."""
    wanted = reading_lines(readings)
    found = []
    for identifier in dict.fromkeys(re.findall(r'^### (D[0-9]+):', text or '', re.MULTILINE)):
        block = deviation_block(text, identifier)
        if block is None or digest not in block:
            continue
        lines = '\n'+'\n'.join(block.splitlines())+'\n'
        if all(f'\n{line}\n' in lines for line in wanted):
            found.append(identifier)
    return found[0] if len(found) == 1 else None


# Section 3 exposure flags; workflows None means every workflow of the plan.
LA026_EXPOSURE = ('Section 3 item 2 (byte-identical image): the released image of la_026 has the same SHA-256 as '
                  'that of la_005 (Appendix C.3). The timing-only full-volume scoping probe on la_005 under {probe} '
                  'printed timings, memory, the ROI voxel count and the declared grid shapes for the la_005 image and '
                  'label before the protocol; no decision state or feature value was printed. The memory and duration '
                  'endpoints of this slot were therefore partly exposed through the identical image.')
FLAGS = (
    {'plan_set': 'E2a', 'engine': 'pyradiomics', 'input_id': 'Task02_Heart_la_014_full', 'workflows': None,
     'flag': 'Section 3 item 1: the full-volume identity probe on la_014 (PyRadiomics) printed the pair state, '
             'checkpoint states, ambiguity counts, preservation, feature count, timings and memory before the '
             'protocol; no feature value was printed and crop-versus-full equality was not computed.'},
    {'plan_set': 'E2d', 'engine': None, 'input_id': 'Task02_Heart_la_005', 'workflows': None,
     'flag': 'Section 3 item 2: timing-only full-volume scoping probes on la_005 (PyRadiomics cubic, MIRP identity, '
             'MIRP cubic); no decision state or feature value was printed and no E2d endpoint was seen.'},
    {'plan_set': 'E2a', 'engine': 'mirp', 'input_id': 'Task02_Heart_la_026_full', 'workflows': ('identity_mr',),
     'flag': LA026_EXPOSURE.format(probe='MIRP identity')},
    {'plan_set': 'E2b', 'engine': 'pyradiomics', 'input_id': 'Task02_Heart_la_026_full', 'workflows': ('cubic_2_mr',),
     'flag': LA026_EXPOSURE.format(probe='PyRadiomics cubic 2 mm')},
    {'plan_set': 'E2b', 'engine': 'mirp', 'input_id': 'Task02_Heart_la_026_full', 'workflows': ('cubic_2_mr',),
     'flag': LA026_EXPOSURE.format(probe='MIRP cubic 2 mm')},
)
DEVELOPMENT_EXPOSED = ('development-exposed: all 260 Task04_Hippocampus volumes entered the anatomical challenge as a '
                       'positive-label union, so this is not a held-out evaluation (Section 7.6).')
LABEL_IMPLEMENTATION = ('PyRadiomics receives the label natively in both arms; for MIRP the harness builds the binary '
                        'mask from mask == label, so MIRP label handling is not exercised (Section 7.6).')


class PlanError(ValueError):
    """A check failed; plan generation stops before anything is written."""


def require(condition, message):
    if not condition:
        raise PlanError(message)


def sha256_file(path):
    """Identical to run_native_study.digest (SHA-256 of the file bytes), streamed."""
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8*1024*1024), b''):
            value.update(block)
    return value.hexdigest()


def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def config_digest(value):
    """radaccord.evidence.config_digest for JSON-parsed values (json_value leaves them unchanged)."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode('utf-8')).hexdigest()


def render(value):
    """The serialization of the frozen plans (scripts/build_prospective_plans.py write_json)."""
    return json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+'\n'


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def quantize(value, places):
    return value.quantize(Decimal(places), rounding=ROUND_HALF_UP)


def number(value):
    require(not isinstance(value, bool) and isinstance(value, (int, float, str)), 'A protocol value is not numeric.')
    return Decimal(str(value).replace(',', ''))


def inside(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    return path == root or root in path.parents


def finite_number(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def int_triple(value):
    return isinstance(value, list) and len(value) == 3 and all(type(item) is int for item in value)


def read_document(path):
    """(parsed JSON, SHA-256) of one read of the file bytes."""
    data = Path(path).read_bytes()
    try:
        return json.loads(data.decode('utf-8')), hashlib.sha256(data).hexdigest()
    except ValueError:
        raise PlanError(f'{Path(path).name} is not valid JSON.') from None


def public_text(value):
    text = render(value)
    require(not PATH_PATTERN.search(text), 'A public record would contain a path.')
    return text


def nifti_dimensions(path):
    """Array dimensions from a NIfTI-1 or NIfTI-2 header (plain or gzip); no voxel data are read."""
    path = Path(path)
    opener = gzip.open if path.name.lower().endswith('.gz') else open
    try:
        with opener(path, 'rb') as stream:
            header = stream.read(540)
    except (OSError, EOFError) as error:
        raise PlanError(f'The NIfTI header of {path.name} could not be read ({type(error).__name__}).') from None
    require(len(header) >= 348, f'{path.name} is shorter than a NIfTI header.')
    dims = None
    for order in '<>':
        size = struct.unpack(order+'i', header[:4])[0]
        if size == 348:
            require(header[344:348] in (b'n+1\x00', b'ni1\x00'), f'{path.name}: NIfTI-1 magic is missing.')
            dims = struct.unpack(order+'8h', header[40:56])
            break
        if size == 540:
            require(len(header) == 540 and header[4:12] in (b'n+2\x00\r\n\x1a\n', b'ni2\x00\r\n\x1a\n'),
                    f'{path.name}: NIfTI-2 magic is missing.')
            dims = struct.unpack(order+'8q', header[16:80])
            break
    require(dims is not None, f'{path.name} has no NIfTI-1 or NIfTI-2 header.')
    rank = dims[0]
    require(1 <= rank <= 7 and all(value >= 1 for value in dims[1:rank+1]), f'{path.name}: invalid header dimensions.')
    return tuple(int(value) for value in dims[1:rank+1])


# ---------------------------------------------------------------------------------------------
# Frozen harness functions
# ---------------------------------------------------------------------------------------------

def harness_definitions(path):
    tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    functions, constants = {}, {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in HARNESS_FUNCTIONS:
            require(node.name not in functions, f'{node.name} is defined twice in the harness.')
            functions[node.name] = node
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in HARNESS_CONSTANTS:
            constants[node.targets[0].id] = ast.literal_eval(node.value)
    require(set(functions) == set(HARNESS_FUNCTIONS) and set(constants) == set(HARNESS_CONSTANTS),
            'The harness plan and freeze definitions are incomplete.')
    return functions, constants


def load_harness(clone):
    """validate_plan, planned_slots, create_freeze and verify_freeze from the frozen harness source.

    The functions are executed unchanged with ROOT set to the repository, digest = SHA-256 of the file
    bytes and the standard-library config_digest; native libraries are not imported. The same
    definitions in revision_harness.py must be identical (abstract syntax trees compared).
    """
    functions, constants = harness_definitions(clone/FROZEN_HARNESS)
    try:
        revised, revised_constants = harness_definitions(clone/HARNESS)
    except (OSError, SyntaxError, ValueError) as error:
        raise PlanError(f'{HARNESS} could not be read ({type(error).__name__}).') from None
    differing = sorted(name for name in HARNESS_FUNCTIONS if ast.dump(functions[name]) != ast.dump(revised[name]))
    require(not differing and constants == revised_constants,
            f'The plan and freeze functions of {HARNESS} differ from the frozen harness: {differing}.')
    namespace = {'__builtins__': builtins, '__name__': 'frozen_harness_plan_functions', 'json': json, 're': re,
                 'hashlib': hashlib, 'Path': Path, 'datetime': datetime, 'timezone': timezone, 'ROOT': clone,
                 'digest': sha256_file, 'config_digest': config_digest, **deepcopy(constants)}
    module = ast.Module(body=[functions[name] for name in EXECUTED_FUNCTIONS], type_ignores=[])
    exec(compile(module, FROZEN_HARNESS, 'exec'), namespace)  # noqa: S102 (frozen, hash-checked source)
    return namespace


def frozen_eligibility_codes(path):
    """Every reason code appended by the frozen selector (reasons.append of a string, or of kind + a string
    for kind in image and mask); any other form stops generation."""
    codes = set()
    for node in ast.walk(ast.parse(Path(path).read_text(encoding='utf-8'))):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'append'
                and isinstance(node.func.value, ast.Name) and node.func.value.id == 'reasons'):
            continue
        argument = node.args[0] if len(node.args) == 1 and not node.keywords else None
        if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
            codes.add(argument.value)
        elif isinstance(argument, ast.BinOp) and isinstance(argument.op, ast.Add) and \
                isinstance(argument.left, ast.Name) and argument.left.id == 'kind' and \
                isinstance(argument.right, ast.Constant) and isinstance(argument.right.value, str):
            codes |= {'image'+argument.right.value, 'mask'+argument.right.value}
        else:
            raise PlanError(f'{SELECTOR} appends a reason code of an unexpected form.')
    return frozenset(codes)


# ---------------------------------------------------------------------------------------------
# Protocol records
# ---------------------------------------------------------------------------------------------

def md_section(text, start, end):
    begin = text.find('\n'+start)
    finish = text.find('\n'+end, begin+1)
    require(begin >= 0 and finish > begin, f'Protocol section {start.strip()} was not found.')
    return text[begin:finish]


def parse_markdown(text):
    c3 = md_section(text, '### C.3 ', '### C.4 ')
    rows = re.findall(r'^\| (Task02_Heart|Task06_Lung) \| (\d+) \| ((?:la|lung)_\d{3}) \| (yes|no) \| '
                      r'`([0-9a-f]{64})` \| `([0-9a-f]{64})` \|$', c3, re.M)
    data = {'c3': [{'task': task, 'rank': int(rank), 'source': source, 'frozen_selected': selected == 'yes',
                    'image_sha256': image, 'label_sha256': label}
                   for task, rank, source, selected, image, label in rows]}
    c5 = md_section(text, '### C.5 ', '### C.6 ')
    rows = re.findall(r'^\| (\d+) \| (hippocampus_\d{3}) \| `([0-9a-f]{64})` \| `([0-9a-f]{64})` \| '
                      r'`([0-9a-f]{64})` \|$', c5, re.M)
    data['c5'] = [{'rank': int(rank), 'source': source, 'selection_key': key, 'image_sha256': image,
                   'label_sha256': label} for rank, source, key, image, label in rows]
    b2 = md_section(text, '### B.2 ', '### B.3 ')
    data['b2'] = {}
    for task, name in (('Task02_Heart', 'Heart'), ('Task06_Lung', 'Lung')):
        line = re.search(r'^- \*\*'+name+r' \((\d+)\):\*\* (.+)$', b2, re.M)
        require(line is not None, f'Appendix B.2 lists no {name} cohort.')
        data['b2'][task] = {'count': int(line.group(1)),
                            'ranks': [(int(rank), source) for rank, source in
                                      re.findall(r'(\d+) ((?:la|lung)_\d{3})', line.group(2))]}
    b4 = md_section(text, '### B.4 ', '### B.5 ')
    cap = re.search(r'\(cap ([\d,]+) MiB;', b4)
    thresholds = re.search(r'The voxel thresholds are therefore ([\d.]+), ([\d.]+), ([\d.]+) and ([\d.]+) Mvox\.', b4)
    heart = re.search(r'All (\d+) Heart full volumes \(([\d.]+)–([\d.]+) Mvox\) are attempted in every workflow\.', b4)
    require(cap is not None and thresholds is not None and heart is not None, 'Appendix B.4 could not be read.')
    names = {'PyRadiomics': 'pyradiomics', 'MIRP': 'mirp'}
    slopes = {}
    for engine, kind, value in re.findall(r'^- (PyRadiomics|MIRP) (identity|resampled) ([\d.]+)', b4, re.M):
        require((names[engine], kind) not in slopes, 'Appendix B.4 lists a slope twice.')
        slopes[(names[engine], kind)] = number(value)
    lung = []
    for source, rank, x, y, z, mvox, excluded in re.findall(
            r'^\| (lung_\d{3}) \((\d+)\) \| (\d+)×(\d+)×(\d+) \| ([\d.]+) \| (.+?) \|$', b4, re.M):
        excluded = excluded.strip()
        lung.append({'source': source, 'rank': int(rank), 'shape': (int(x), int(y), int(z)), 'mvox': number(mvox),
                     'not_attempted': frozenset() if excluded == '—' else
                     frozenset(part.strip() for part in excluded.split(','))})
    order = (('pyradiomics', 'identity'), ('pyradiomics', 'resampled'), ('mirp', 'identity'), ('mirp', 'resampled'))
    data['b4'] = {'cap': int(cap.group(1).replace(',', '')), 'slopes': slopes,
                  'thresholds': {key: number(value) for key, value in zip(order, thresholds.groups(), strict=True)},
                  'lung': lung, 'heart_count': int(heart.group(1)),
                  'heart_range': (number(heart.group(2)), number(heart.group(3)))}
    return data


def parse_twin(twin):
    try:
        appendix_c, appendix_b = twin['appendix_C_input_hashes'], twin['appendix_B_unit_lists']
        data = {'c3': [{'task': row['task'], 'rank': row['rank'], 'source': row['source'],
                        'frozen_selected': row['frozen_selected'], 'image_sha256': row['image_sha256'],
                        'label_sha256': row['label_sha256']}
                       for row in appendix_c['C.3_heart_lung_training_pairs']['pairs_list']],
                'c5': [{'rank': row['rank'], 'source': row['source'], 'selection_key': row['selection_key'],
                        'image_sha256': row['image_sha256'], 'label_sha256': row['label_sha256']}
                       for row in appendix_c['C.5_hippocampus_selection']['selection_list']]}
        cohort = appendix_b['B.2_E2d_extension_cohort']
        data['b2'] = {task: {'count': cohort[key]['count'],
                             'ranks': [(row['rank'], row['source']) for row in cohort[key]['by_rank']]}
                      for task, key in (('Task02_Heart', 'heart'), ('Task06_Lung', 'lung'))}
        rule = appendix_b['B.4_E2_full_volume_memory_rule']
        slope_keys = {'pyradiomics_identity': ('pyradiomics', 'identity'),
                      'pyradiomics_resampled_cubic_probe': ('pyradiomics', 'resampled'),
                      'mirp_identity': ('mirp', 'identity'), 'mirp_resampled_cubic_probe': ('mirp', 'resampled')}
        threshold_keys = {'pyradiomics_identity': ('pyradiomics', 'identity'),
                          'pyradiomics_resampled': ('pyradiomics', 'resampled'),
                          'mirp_identity': ('mirp', 'identity'), 'mirp_resampled': ('mirp', 'resampled')}
        require(set(rule['slopes_MiB_per_Mvox']) == set(slope_keys) and
                set(rule['voxel_thresholds_Mvox']) == set(threshold_keys), 'Twin Appendix B.4 keys differ.')
        data['b4'] = {'cap': rule['cap_MiB'],
                      'slopes': {slope_keys[key]: number(value) for key, value in rule['slopes_MiB_per_Mvox'].items()},
                      'thresholds': {threshold_keys[key]: number(value)
                                     for key, value in rule['voxel_thresholds_Mvox'].items()},
                      'lung': [{'source': row['source'], 'rank': row['rank'], 'shape': tuple(row['shape']),
                                'mvox': number(row['Mvox']), 'not_attempted': frozenset(row['not_attempted'])}
                               for row in rule['lung_sources']],
                      'heart_count': rule['heart']['full_volumes'],
                      'heart_range': tuple(number(value) for value in rule['heart']['Mvox_range']),
                      'probe_mvox': number(rule['probe_Mvox'])}
        data['e2'] = twin['experiments']['E2']
        data['execution'] = twin['software_and_rules']['common_execution_rules']
        data['c1'] = {entry['path']: entry['sha256'] for group in
                      appendix_c['C.1_frozen_repository_files']['groups'].values() for entry in group['files']}
        data['prostate_md5'] = twin['inputs']['prostate']['md5']
    except (KeyError, TypeError, IndexError, AttributeError) as error:
        raise PlanError(f'The protocol twin could not be read ({type(error).__name__}: {error}).') from None
    return data


def protocol_data(md_text, twin):
    """Appendix B.2, B.4, C.3 and C.5 from both protocol files; they must agree with each other and with
    the constants of this script."""
    md, js = parse_markdown(md_text), parse_twin(twin)
    for key in ('c3', 'c5', 'b2'):
        require(md[key] == js[key], f'REVISION_PROTOCOL.md and revision_protocol.json disagree on {key.upper()}.')
    for key in ('cap', 'slopes', 'thresholds', 'lung', 'heart_count', 'heart_range'):
        require(md['b4'][key] == js['b4'][key],
                f'REVISION_PROTOCOL.md and revision_protocol.json disagree on Appendix B.4 ({key}).')
    for statement in PROTOCOL_STATEMENTS:
        require(statement in md_text, f'REVISION_PROTOCOL.md does not state: {statement}')
    b4 = js['b4']
    require(b4['cap'] == MEMORY_CAP_MIB and b4['slopes'] == SLOPES and b4['thresholds'] == THRESHOLDS_MVOX
            and b4['probe_mvox'] == PROBE_MVOX, 'Appendix B.4 differs from the memory rule of this script.')
    require(len(js['c3']) == 83 and len(js['c5']) == 24, 'Appendix C.3 or C.5 has an unexpected number of rows.')
    for relative, value in FROZEN_SHA256.items():
        if relative != REVISION_FREEZE:
            require(js['c1'].get(relative) == value, f'Appendix C.1 does not bind {relative} to the SHA-256 of this script.')
    e2 = js['e2']
    try:
        require(js['prostate_md5'] == e2['E2e']['prostate']['checksum']['full_archive_md5_must_equal'] == PROSTATE_MD5
                and f'`{PROSTATE_MD5}`' in md_text, 'Section 7.6 pinned Task05_Prostate MD5 differs from this script.')
        rule = e2['E2a']['memory_rule']
        require(rule['attempt_iff_predicted_peak_at_most_MiB'] == MEMORY_CAP_MIB and rule['else'] == MEMORY_REASON
                and rule['runtime_cap']['working_set_above_MiB'] == MEMORY_CAP_MIB,
                'Section 7.2 attempt rule differs from this script.')
        twin_slopes = {('pyradiomics', 'identity'): rule['slopes_MiB_per_Mvox']['pyradiomics_identity'],
                       ('mirp', 'identity'): rule['slopes_MiB_per_Mvox']['mirp_identity'],
                       ('pyradiomics', 'resampled'): rule['slopes_MiB_per_Mvox']['pyradiomics_resampled_cubic'],
                       ('mirp', 'resampled'): rule['slopes_MiB_per_Mvox']['mirp_resampled_cubic']}
        require({key: number(value) for key, value in twin_slopes.items()} == SLOPES,
                'Section 7.2 slopes differ from Appendix B.4.')
        timeouts = js['execution']['timeouts_per_complete_subprocess_s']
        require(timeouts['crop_based_and_Hippocampus_Prostate_slots'] == TIMEOUT_CROP_OR_SMALL and
                timeouts['full_volume_and_context_series_slots'] == TIMEOUT_FULL_OR_CONTEXT,
                'Section 1.5 timeouts differ from this script.')
        concurrency = js['execution']['concurrency']['crop_based_coverage_mode']
        require(concurrency['max_workers'] == MAX_CONCURRENT_CROP_WORKERS and
                {'E2d', 'E2e'} <= set(concurrency['experiments']), 'Section 1.5 concurrency differs from this script.')
        label_rule = e2['E2e']['hippocampus']['eligibility_per_label']
        require(label_rule['min_voxels'] == LABEL_MIN_VOXELS and
                label_rule['min_bbox_extent_per_axis'] == LABEL_MIN_EXTENT,
                'Section 7.6 label eligibility differs from this script.')
        require(e2['E2e']['hippocampus']['units']['slots'] == 288 and e2['E2d']['units']['slots'] == 354 and
                e2['E2c']['context_series']['new_slots'] == 96 and e2['E2c']['context_series']['contexts_mm'] == [30, 60]
                and e2['E2d']['crop_context_mm'] == 10, 'Section 7 slot counts differ from this script.')
    except (KeyError, TypeError) as error:
        raise PlanError(f'Section 7 of the protocol twin could not be read ({type(error).__name__}).') from None
    for task, ranks in ((('Task02_Heart', range(13, 21))), (('Task06_Lung', range(13, 64)))):
        cohort = js['b2'][task]
        expected = [(row['rank'], row['source']) for row in js['c3'] if row['task'] == task and not row['frozen_selected']]
        require(cohort['count'] == len(ranks) and cohort['ranks'] == expected and
                [rank for rank, _ in expected] == list(ranks), f'Appendix B.2 and C.3 disagree for {task}.')
    keys = [row['selection_key'] for row in js['c5']]
    require([row['rank'] for row in js['c5']] == list(range(1, 25)) and keys == sorted(keys) and all(
        row['selection_key'] == sha256_text('RadAccord-revision-2026-12-multilabel-v1|Task04_Hippocampus|'
                                            + row['source']+'.nii.gz') for row in js['c5']),
            'Appendix C.5 selection keys or ranks are inconsistent.')
    return js


def frozen_sources(clone, protocol):
    """The 83 ranked Heart/Lung training pairs (C.3), bound to the frozen selection order, crop receipt and
    eligibility record; the 24 frozen-selected sources carry their header-derived shapes."""
    selection = read_json(clone/SELECTION_ORDER)
    receipt = read_json(clone/CROP_RECEIPT)
    eligibility = read_json(clone/ELIGIBILITY)
    require(selection.get('schema') == 'radaccord-new-clinical-selection-1' and
            receipt.get('schema_version') == 'clinical-crop-receipt-1' and
            eligibility.get('schema') == 'radaccord-new-clinical-eligibility-1', 'Unexpected frozen record schema.')
    ranked = {}
    for row in selection['all_ranked_training']:
        key = (row['task'], row['source_basename'])
        require(key not in ranked, 'The frozen selection order lists a source twice.')
        ranked[key] = row
    require(len(ranked) == 83, 'The frozen selection order does not list 83 training pairs.')
    sources = {}
    for row in protocol['c3']:
        basename = row['source']+'.nii.gz'
        entry = ranked.get((row['task'], basename))
        require(entry is not None and entry['selection_rank'] == row['rank'] and
                entry['selected'] is row['frozen_selected'] and row['frozen_selected'] is (row['rank'] <= 12) and
                entry['image_relative'] == './imagesTr/'+basename and entry['mask_relative'] == './labelsTr/'+basename,
                f'Appendix C.3 and the frozen selection order disagree for {row["task"]} {row["source"]}.')
        sources[(row['task'], row['source'])] = {
            'collection': row['task'], 'source': row['source'], 'basename': basename, 'rank': row['rank'],
            'frozen_selected': row['frozen_selected'], 'modality': MODALITY[row['task']],
            'image_sha256': row['image_sha256'], 'label_sha256': row['label_sha256'],
            'image_relative': entry['image_relative'][2:], 'mask_relative': entry['mask_relative'][2:]}
    for task, count in (('Task02_Heart', 20), ('Task06_Lung', 63)):
        require(sorted(value['rank'] for value in sources.values() if value['collection'] == task) ==
                list(range(1, count+1)), f'Appendix C.3 ranks of {task} are not contiguous.')
    crops = {row['id']: row for row in receipt['records']}
    checked = {row['case_id']: row for row in eligibility['records']}
    require(len(crops) == len(receipt['records']) == 24 and len(checked) == len(eligibility['records']) == 24 and
            eligibility['eligible_slots'] == 24, 'The frozen crop receipt or eligibility record is incomplete.')
    for (task, name), source in sources.items():
        if not source['frozen_selected']:
            continue
        crop, check = crops.get(f'{task}_{name}'), checked.get(f'{task}:{name}')
        require(crop is not None and check is not None, f'{task} {name} is missing from the frozen records.')
        metadata = check['source_metadata']
        require(crop['task'] == task and crop['selection_rank'] == source['rank'] and
                crop['source_image_sha256'] == source['image_sha256'] and
                crop['source_mask_sha256'] == source['label_sha256'] and crop['source_eligible'] is True and
                crop['status'] == 'prepared_and_verified' and crop['label'] == 1 and crop['context_mm'] == 10.0,
                f'The frozen crop receipt and Appendix C.3 disagree for {task} {name}.')
        require(check['task'] == task and check['source_basename'] == source['basename'] and
                check['selection_rank'] == source['rank'] and check['image_sha256'] == source['image_sha256'] and
                check['mask_sha256'] == source['label_sha256'] and check['source_eligible'] is True and
                check['exclusion_reasons'] == [] and check['label'] == 1,
                f'The frozen eligibility record and Appendix C.3 disagree for {task} {name}.')
        shape = tuple(metadata['image_shape'])
        require(len(shape) == 3 and all(type(value) is int and value >= 2 for value in shape) and
                tuple(metadata['mask_shape']) == shape and tuple(crop['original_shape']) == shape,
                f'The frozen header-derived shapes of {task} {name} disagree.')
        source['shape'] = shape
        # The frozen 10-mm crop box; a 30- or 60-mm crop of the same procedure contains it (padding grows with
        # context_mm and the box is clipped to the same field of view).
        lower, upper = crop['lower_index'], crop['upper_index_exclusive']
        require(int_triple(lower) and int_triple(upper) and
                all(0 <= low < high <= size for low, high, size in zip(lower, upper, shape)) and
                list(crop['crop_shape']) == [high-low for low, high in zip(lower, upper)],
                f'The frozen crop box of {task} {name} is malformed.')
        source['frozen_box'] = (tuple(lower), tuple(upper))
    return sources


def memory_rule(protocol, sources):
    """Appendix B.4 for the 24 frozen full volumes, computed from the frozen header-derived shapes and
    compared with Appendix B.4 and Section 7 (both protocol files)."""
    rows = {}
    for key, source in sources.items():
        if not source['frozen_selected']:
            continue
        x, y, z = source['shape']
        mvox = Decimal(x*y*z)/Decimal(1000000)
        predicted = {cell: slope*mvox for cell, slope in SLOPES.items()}
        rows[key] = {'shape': source['shape'], 'mvox': mvox, 'predicted': predicted,
                     'attempted': {cell: value <= MEMORY_CAP_MIB for cell, value in predicted.items()}}
    b4, e2 = protocol['b4'], protocol['e2']
    table = {row['source']: row for row in b4['lung']}
    lung = sorted((key for key in rows if key[0] == 'Task06_Lung'), key=lambda key: sources[key]['rank'])
    heart = [key for key in rows if key[0] == 'Task02_Heart']
    require(len(table) == len(b4['lung']) == 12 and set(table) == {name for _, name in lung} and len(heart) == 12,
            'Appendix B.4 does not list the 12 frozen Lung sources.')
    for key in lung:
        row, reference = rows[key], table[key[1]]
        computed = frozenset(B4_NAMES[cell] for cell, value in row['attempted'].items() if not value)
        require(reference['rank'] == sources[key]['rank'] and reference['shape'] == row['shape'] and
                quantize(row['mvox'], '0.001') == reference['mvox'] and computed == reference['not_attempted'],
                f'Appendix B.4 disagrees with the memory rule for {key[1]}.')
    heart_mvox = [rows[key]['mvox'] for key in heart]
    require(b4['heart_count'] == 12 and
            (quantize(min(heart_mvox), '0.01'), quantize(max(heart_mvox), '0.01')) == b4['heart_range'] and
            all(all(rows[key]['attempted'].values()) for key in heart),
            'Appendix B.4 disagrees with the memory rule for the Heart full volumes.')
    for cell, slope in SLOPES.items():
        require(quantize(Decimal(MEMORY_CAP_MIB)/slope, '0.01') == THRESHOLDS_MVOX[cell],
                'Appendix B.4 voxel thresholds differ from cap / slope.')
    try:
        probe = e2['E2a']['memory_rule']['probe_values']
        require(number(probe['at_Mvox']) == PROBE_MVOX and
                quantize(SLOPES[('pyradiomics', 'identity')]*PROBE_MVOX, '0.01') == number(probe['pyradiomics_identity_MiB'])
                and quantize(SLOPES[('mirp', 'identity')]*PROBE_MVOX, '0.1') == number(probe['mirp_identity_MiB']),
                'Section 7.2 probe values differ from the slopes.')
        largest = e2['E2b']['largest_predicted_peak']
        peak = max(rows[key]['predicted'][('mirp', 'resampled')] for key in heart)
        require(quantize(peak, '1') == number(largest['MiB']) and quantize(max(heart_mvox), '0.001') ==
                number(largest['Mvox']) and largest['case'] == 'MIRP resampled',
                'Section 7.3 largest predicted peak differs from the memory rule.')
        e2a = e2['E2a']
        attempted = sum(rows[key]['attempted'][(engine, 'identity')] for key in rows for engine in ENGINES)
        skipped = {key[1] for key in rows if not rows[key]['attempted'][('mirp', 'identity')]}
        require(attempted == e2a['attempted_slots'] == 44 and e2a['units']['slots'] == 48 == 2*len(rows) and
                skipped == set(e2a['not_attempted']['sources']) and len(skipped) == e2a['not_attempted']['slots'] and
                all(key[0] == 'Task06_Lung' for key in rows if not rows[key]['attempted'][('mirp', 'identity')]) and
                all(rows[key]['attempted'][('pyradiomics', 'identity')] for key in rows),
                'Section 7.2 attempted slots differ from the memory rule.')
        e2b = e2['E2b']
        require(e2b['units']['slots'] == 48 and e2b['units']['all_attempted'] is True and
                e2b['timeout_s'] == TIMEOUT_FULL_OR_CONTEXT, 'Section 7.3 differs from the memory rule.')
        full = e2['E2c']['full_volume']
        pyr = [key[1] for key in lung if rows[key]['attempted'][('pyradiomics', 'resampled')]]
        mirp = [key[1] for key in lung if rows[key]['attempted'][('mirp', 'resampled')]]
        require(2*len(pyr) == full['pyradiomics']['attempted'] == 22 and
                set(name for _, name in lung)-set(pyr) == {full['pyradiomics']['not_attempted']['source']} and
                2*len(mirp) == full['mirp']['attempted'] == 6 and set(mirp) == set(full['mirp']['attempted_sources']) and
                12-len(mirp) == full['mirp']['not_attempted_sources'] and
                2*len(pyr)+2*len(mirp) == full['attempted_total'] == 28 and full['of'] == full['slots'] == 48,
                'Section 7.4 attempted full-volume slots differ from the memory rule.')
    except (KeyError, TypeError) as error:
        raise PlanError(f'Section 7 memory statements could not be read ({type(error).__name__}).') from None
    return rows


def memory_record(row):
    """Public, full-precision record of one source's predictions."""
    return {'header_dimensions': list(row['shape']), 'source_mvox': float(row['mvox']),
            'predicted_peak_mib': {f'{engine}_{kind}': float(value) for (engine, kind), value in row['predicted'].items()},
            'attempted': {f'{engine}_{kind}': value for (engine, kind), value in row['attempted'].items()}}


# ---------------------------------------------------------------------------------------------
# Repository context
# ---------------------------------------------------------------------------------------------

class Context:
    """Every check that needs only repository files (no private data)."""

    def __init__(self, clone, expected=None):
        self.clone = Path(clone).resolve()
        self.expected = dict(FROZEN_SHA256 if expected is None else expected)
        require(set(self.expected) == set(FROZEN_SHA256), 'The expected frozen record list is incomplete.')
        self.hashes = {}
        for relative, value in sorted(self.expected.items()):
            path = self.clone/relative
            require(path.is_file() and sha256_file(path) == value, f'{relative} differs from its frozen SHA-256.')
            self.hashes[relative] = value
        record = read_json(self.clone/REVISION_FREEZE)
        require(record.get('protocol_id') == PROTOCOL_ID, 'The revision freeze record names another protocol.')
        self.revision_freeze = record
        for relative in (PROTOCOL_MD, PROTOCOL_JSON):
            value = record['protocol_files_sha256'].get(relative)
            require(value is not None and sha256_file(self.clone/relative) == value,
                    f'{relative} differs from the revision freeze record.')
            self.hashes[relative] = value
        for relative in (GENERATOR, HARNESS):
            require((self.clone/relative).is_file(), f'{relative} is missing.')
            self.hashes[relative] = sha256_file(self.clone/relative)
        require(sha256_file(Path(__file__).resolve()) == self.hashes[GENERATOR],
                f'The running generator differs from {GENERATOR} in the repository.')
        self.harness = load_harness(self.clone)
        # Raw bytes (no newline translation), so the byte-for-byte comparisons below are exact.
        self.coverage_text = (self.clone/COVERAGE_PLAN).read_bytes().decode('utf-8')
        self.workflows = self._workflows()
        self.environments = self._environments()
        md_text = (self.clone/PROTOCOL_MD).read_text(encoding='utf-8')
        self.protocol = protocol_data(md_text, read_json(self.clone/PROTOCOL_JSON))
        self.sources = frozen_sources(self.clone, self.protocol)
        self.memory = memory_rule(self.protocol, self.sources)
        self.by_rank = {(value['collection'], value['rank']): value for value in self.sources.values()}
        require(frozen_eligibility_codes(self.clone/SELECTOR) == FROZEN_ELIGIBILITY_CODES,
                f'The fixed reason codes of {SELECTOR} differ from this script.')
        # Premise of the la_026 flags: its released image is the same file content as that of la_005.
        require(self.sources[('Task02_Heart', 'la_026')]['image_sha256'] ==
                self.sources[('Task02_Heart', 'la_005')]['image_sha256'],
                'Appendix C.3 no longer gives la_005 and la_026 the same image SHA-256.')
        self.hippocampus = {row['source']: row for row in self.protocol['c5']}
        dataset = read_json(self.clone/HIPPOCAMPUS_DATASET)
        listed = {Path(row['image']).name for row in dataset['training']}
        excluded = set(self.protocol['e2']['E2e']['hippocampus']['pool']['excluded']['calibration']['volumes']) | \
            set(self.protocol['e2']['E2e']['hippocampus']['pool']['excluded']['native_subset']['volumes'])
        require(dataset['labels'] == {'0': 'background', '1': 'Anterior', '2': 'Posterior'} and
                len(excluded) == 15 and all(name+'.nii.gz' in listed and name not in excluded
                                            for name in self.hippocampus),
                'Appendix C.5 and the Task04_Hippocampus dataset record disagree.')

    def _workflows(self):
        plan = json.loads(self.coverage_text)
        require(render(plan) == self.coverage_text, f'{COVERAGE_PLAN} does not re-serialize byte for byte.')
        self.harness['validate_plan'](plan)
        for engine in ENGINES:
            require(self.harness['planned_slots'](plan, engine) == read_json(self.clone/FROZEN_SLOTS[engine]),
                    f'The frozen planned slots of {engine} are not reproduced by the frozen plan functions.')
        workflows = {workflow['id']: workflow for workflow in plan['workflows']}
        require(len(workflows) == 6 and set(workflows) == set(WORKFLOWS['mr']+WORKFLOWS['ct']),
                'The frozen coverage plan does not hold the six frozen workflows.')
        for modality, identities in WORKFLOWS.items():
            for identity in identities:
                require(workflows[identity]['modalities'] == [modality] and
                        set(workflows[identity]['configs']) == set(ENGINES), f'Frozen workflow {identity} is unexpected.')
        return workflows

    def _environments(self):
        """Package pins of the frozen coverage freeze; the revision harness gates on the inventory SHA-256
        of the revision freeze record instead (Section 1.3)."""
        pins = read_json(self.clone/COVERAGE_FREEZE)['environments']
        inventories = self.revision_freeze['environment_inventories_at_freeze']
        environments = {}
        for engine, name in ENVIRONMENTS.items():
            entry = deepcopy(pins[engine])
            require(entry.get('python') == inventories[name]['python'] and
                    {engine, 'numpy', 'SimpleITK'} <= entry.get('packages', {}).keys(),
                    f'The frozen {engine} pins and the {name} inventory disagree.')
            entry.update(revision_environment=name, revision_inventory_sha256=inventories[name]['inventory_sha256'])
            environments[engine] = entry
        return environments

    def engine_workflow(self, identity, engine):
        workflow = self.workflows[identity]
        return {'id': workflow['id'], 'modalities': deepcopy(workflow['modalities']),
                'configs': {engine: deepcopy(workflow['configs'][engine])}}


def config_block(engine, config):
    """Text of one configuration as rendered at its depth in a plan (workflows[i].configs.<engine>)."""
    lines = json.dumps(config, indent=2, sort_keys=True, allow_nan=False).split('\n')
    return f'"{engine}": '+'\n'.join([lines[0]]+[' '*8+line for line in lines[1:]])


# ---------------------------------------------------------------------------------------------
# Private roots and inputs
# ---------------------------------------------------------------------------------------------

def load_roots(roots_path, ctx):
    roots_path = Path(roots_path)
    data = roots_path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == ctx.revision_freeze['private_roots_manifest']['sha256'],
            'The roots manifest differs from the one bound in the revision freeze record.')
    roots = json.loads(data.decode('utf-8'))
    require(Path(roots['roots']['CLONE']).resolve() == ctx.clone, 'The roots manifest names another repository.')
    # REVPRIV holds the repository folder itself; private records go to REVPRIV/<set>/, outside it.
    for name in ('PRIV', 'UPG', 'REVPRIV'):
        require(not inside(roots['roots'][name], ctx.clone), f'{name} lies inside the repository.')
    require(all(isinstance(roots.get('environments', {}).get(name), str) for name in ENVIRONMENTS.values()),
            'The roots manifest does not name the ENV_PYR and ENV_MIRP_B interpreters.')
    return roots


def private_roots(roots):
    return [Path(roots['roots'][name]).resolve() for name in ('PRIV', 'UPG', 'REVPRIV')]


def full_volume_units(ctx, roots, collections):
    """Frozen full-volume sources: released files hashed against Appendix C.3 and their header
    dimensions compared with the frozen header-derived shapes."""
    units = []
    for collection in collections:
        for rank in range(1, 13):
            source = ctx.by_rank[(collection, rank)]
            base = Path(roots['roots']['PRIV'])/collection
            image, mask = (base/source['image_relative']).resolve(), (base/source['mask_relative']).resolve()
            label = f'{collection} {source["source"]}'
            require(image.is_file() and mask.is_file(), f'The full volume of {label} is missing.')
            require(not inside(image, ctx.clone) and not inside(mask, ctx.clone), f'{label} lies inside the repository.')
            require(sha256_file(image) == source['image_sha256'] and sha256_file(mask) == source['label_sha256'],
                    f'The full volume of {label} differs from Appendix C.3.')
            dims = (nifti_dimensions(image), nifti_dimensions(mask))
            require(dims[0] == dims[1] == source['shape'],
                    f'The header dimensions of {label} differ from the frozen header-derived shape.')
            row = ctx.memory[(collection, source['source'])]
            identity = f'{collection}_{source["source"]}_full'
            units.append({
                'input': {'id': identity, 'kind': 'image', 'collection': collection, 'modality': source['modality'],
                          'image_sha256': source['image_sha256'], 'mask_sha256': source['label_sha256'],
                          'selection_rank': rank},
                'source_id': f'{collection}_{source["source"]}', 'collection': collection, 'selection_rank': rank,
                'source_basename': source['basename'], 'extent': 'full_volume', 'context_mm': None,
                'source_image_sha256': source['image_sha256'], 'source_mask_sha256': source['label_sha256'],
                # Eligible in the frozen eligibility record (24 of 24); no preparation.
                'source_eligible': True, 'exclusion': None, 'labels': None,
                'paths': (str(image), str(mask)), 'memory': row, 'header_dimensions': list(dims[0])})
    return units


def walk(value):
    if isinstance(value, dict):
        for key, item in value.items():
            yield key, item
            yield from walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


def check_frozen_block(block, identity, name, roi):
    """One verify_crop result of scripts/prepare_clinical_crops.py, checked as scripts/build_prospective_plans.py
    checks the frozen crops: exact decoded values and dtype, corner error at most 0.0001 mm at the frozen
    tolerance of 0.0001 mm; for a mask, every label-1 voxel retained."""
    require(isinstance(block, dict), f'{identity}: the verification block {name} is missing.')
    require(block.get('decoded_array_equal') is True and block.get('decoded_dtype_equal') is True,
            f'{identity}: {name} does not establish exact decoded values and dtype.')
    error, tolerance = block.get('maximum_world_error_mm'), block.get('geometry_tolerance_mm')
    require(finite_number(error) and 0 <= error <= GEOMETRY_TOLERANCE_MM and finite_number(tolerance) and
            tolerance == GEOMETRY_TOLERANCE_MM,
            f'{identity}: {name} does not establish a corner error of at most 0.0001 mm at the frozen tolerance.')
    if roi:
        before, after = block.get('selected_roi_voxels_before'), block.get('selected_roi_voxels_after')
        require(block.get('selected_roi_completely_retained') is True and type(before) is int and
                type(after) is int and before == after > 0,
                f'{identity}: {name} does not establish that every label-1 voxel was retained.')


def check_crop_record(verification, identity, context, dims):
    """verification.crop of an eligible E2c/E2d input: the frozen crop record of a prepared and verified crop
    of label 1 with its own context, bounds equal to the crop file's header dimensions and both verify_crop
    blocks; made by the frozen procedure."""
    crop = verification.get('crop')
    require(isinstance(crop, dict), f'{identity}: verification.crop (the frozen crop record) is missing.')
    require(crop.get('status') == 'prepared_and_verified', f'{identity}: the crop record is not prepared_and_verified.')
    require(type(crop.get('label')) is int and crop['label'] == 1, f'{identity}: the crop record does not crop label 1.')
    require(finite_number(crop.get('context_mm')) and float(crop['context_mm']) == float(context),
            f'{identity}: the crop record context differs from context_mm {context}.')
    lower, upper, original, shape = (crop.get(key) for key in ('lower_index', 'upper_index_exclusive',
                                                               'original_shape', 'crop_shape'))
    require(all(int_triple(value) for value in (lower, upper, original, shape)) and
            all(0 <= low < high <= size for low, high, size in zip(lower, upper, original)) and
            shape == [high-low for low, high in zip(lower, upper)] and shape == list(dims),
            f'{identity}: the crop bounds, crop shape and header dimensions disagree.')
    check_frozen_block(crop.get('image_verification'), identity, 'image_verification', roi=False)
    check_frozen_block(crop.get('mask_verification'), identity, 'mask_verification', roi=True)
    procedure = verification.get('procedure')
    require(isinstance(procedure, dict) and procedure.get('file') == CROP_PROCEDURE and
            procedure.get('sha256') == FROZEN_SHA256[CROP_PROCEDURE],
            f'{identity}: the crop was not made by the frozen procedure {CROP_PROCEDURE}.')
    return crop


def check_eligibility_evidence(verification, identity, source_eligible):
    """verification.eligibility of an E2d source: the frozen assessment (inspect() of the frozen selector,
    rules of new_cohort_selection.md, without RadAccord) and its fixed reason codes."""
    evidence = verification.get('eligibility')
    procedure = evidence.get('procedure') if isinstance(evidence, dict) else None
    require(isinstance(procedure, dict) and evidence.get('rules') == COHORT_RULES and
            evidence.get('rules_sha256') == FROZEN_SHA256[COHORT_RULES] and procedure.get('file') == SELECTOR and
            procedure.get('sha256') == FROZEN_SHA256[SELECTOR] and evidence.get('radaccord_imported') is False,
            f'{identity}: verification.eligibility does not record the frozen eligibility assessment ({SELECTOR}).')
    reasons = evidence.get('exclusion_reasons')
    require(evidence.get('source_eligible') is source_eligible and isinstance(reasons, list) and
            all(isinstance(code, str) for code in reasons) and (reasons == []) is source_eligible and
            reasons == sorted(set(reasons)),
            f'{identity}: the frozen eligibility assessment does not match the reason code of the source.')
    unknown = sorted(set(reasons)-FROZEN_ELIGIBILITY_CODES)
    require(not unknown, f'{identity}: exclusion reasons outside the fixed codes of {SELECTOR}: {unknown}.')
    return evidence


def check_t2(verification, identity):
    """verification.t2_verification of an eligible Prostate source (Section 7.6: verified by re-reading, exact
    decoded values and dtype, corner error at most 0.0001 mm; unit scaling and the same spatial affine)."""
    block = verification.get('t2_verification')
    check_frozen_block(block, identity, 't2_verification', roi=False)
    checks = block.get('checks')
    require(isinstance(checks, dict) and set(T2_REQUIRED_CHECKS) <= set(checks) and
            all(value is True for value in checks.values()),
            f'{identity}: the T2 re-read checks are incomplete or not all true.')


def e2e_category(reasons):
    """The status category that the specific source codes of a Task05_Prostate source give (e2e_prepare.py)."""
    if not reasons:
        return None
    return PREPARATION_FAILED if set(reasons) & set(E2E_PREPARATION_CODES) else SOURCE_EXCLUDED


def source_exclusion(arm, identity, eligible, code, verification):
    """(exclusion, source_eligible) of one manifest source. exclusion is None or (rule, reason code);
    source_eligible is True, False, or None where eligibility was not assessed. Every source must be a study-mode
    record of this protocol for the arm's section, with the Section 0.2 label (E2e: and its exposure label)."""
    expected = {'label': LABEL, 'protocol_id': PROTOCOL_ID, 'protocol_section': SECTION[arm], 'mode': 'study'}
    if arm in E2E_EXPOSURE:
        expected['exposure'] = E2E_EXPOSURE[arm]
    require(all(verification.get(key) == value for key, value in expected.items()),
            f'{identity}: the source record is not a study-mode record of {PROTOCOL_ID} for Section {SECTION[arm]} '
            f'with its labels ({", ".join(sorted(expected))}).')
    if arm in ('E2c', 'E2d'):
        require(code != 'source_hash_mismatch', f'{identity}: a changed source stops the frozen crop procedure '
                                                '(SourceIntegrityError); it is not an exclusion.')
        crop = verification.get('crop')
        require(isinstance(crop, dict), f'{identity}: verification.crop (the frozen crop record) is missing.')
    if arm == 'E2c':
        # Every E2c source is eligible in the frozen eligibility record (bound by SHA-256); Section 7.4 makes no
        # new assessment, so only the crop preparation can fail.
        if eligible:
            return None, True
        require(code == PREPARATION_FAILED, f'{identity}: an E2c context crop can only fail its preparation '
                                            f'({PREPARATION_FAILED}); every E2c source is eligible in the frozen record.')
        require(crop.get('status') == 'preparation_failed' and crop.get('reason_code') == code,
                f'{identity}: the crop record does not record the preparation failure.')
        return ('preparation_failure', code), True
    if arm == 'E2d':
        require(code in (None, *CATEGORY_CODES),
                f'{identity}: E2d reason codes are {SOURCE_EXCLUDED} (frozen eligibility) or {PREPARATION_FAILED}.')
        check_eligibility_evidence(verification, identity, code != SOURCE_EXCLUDED)
        if eligible:
            return None, True
        if code == SOURCE_EXCLUDED:
            require(crop.get('status') == 'source_excluded',
                    f'{identity}: the crop record does not record the source exclusion.')
            return ('source_eligibility', code), False
        require(crop.get('status') == 'preparation_failed' and crop.get('reason_code') == code,
                f'{identity}: the crop record does not record the preparation failure.')
        return ('preparation_failure', code), True
    evidence = verification.get('eligibility')
    reasons = evidence.get('source_reasons') if isinstance(evidence, dict) else None
    require(isinstance(reasons, list) and all(isinstance(value, str) for value in reasons) and
            len(set(reasons)) == len(reasons) and (reasons == []) is eligible,
            f'{identity}: verification.eligibility.source_reasons does not match the eligibility of the source.')
    if arm == 'E2e_hippocampus':
        # Section 7.6: eligibility per label only. The frozen source-domain codes are recorded as information and
        # exclude nothing; any source-level exclusion is refused.
        require(eligible and code is None and reasons == [], f'{identity}: {HIPPOCAMPUS_NO_EXCLUSION}')
        recorded = evidence.get('frozen_source_domain_codes')
        require(isinstance(recorded, list) and all(isinstance(value, str) for value in recorded) and
                recorded == sorted(set(recorded)),
                f'{identity}: verification.eligibility.frozen_source_domain_codes must list the recorded frozen codes.')
        unknown = sorted(set(recorded)-HIPPOCAMPUS_RECORDED_CODES)
        require(not unknown, f'{identity}: recorded frozen source-domain codes outside the fixed codes: {unknown}.')
        return None, True
    # Task05_Prostate: the category of the specific codes (verification.eligibility.source_reasons), as for E2c and E2d.
    require(code == e2e_category(reasons),
            f'{identity}: the reason code is not the status category of verification.eligibility.source_reasons '
            f'({SOURCE_EXCLUDED}: frozen eligibility of the extracted T2 image not met; {PREPARATION_FAILED}: no verified '
            'extracted T2 image).')
    if eligible:
        return None, True
    require(not set(reasons) & LABEL_SUPPORT_CODES, f'{identity}: a label-support code cannot exclude a source; '
                                                    'Section 7.6 applies it to each label.')
    unknown = sorted(set(reasons)-PROSTATE_SOURCE_CODES)
    require(not unknown, f'{identity}: source reasons outside the fixed codes of {arm}: {unknown}.')
    if code == PREPARATION_FAILED:
        # The frozen eligibility applies to the extracted 3D image, which does not exist: not assessed.
        return ('preparation_failure', code), None
    # Section 1.5 item 1: an excluded source stays in the denominator as not_attempted.
    return ('source_eligibility', code), False


def detailed_codes(verification):
    """Reason codes listed inside a source's verification (frozen exclusion codes; per-label codes)."""
    source, labels = set(), {1: set(), 2: set()}
    for key, value in walk(verification if isinstance(verification, (dict, list)) else {}):
        if key in ('exclusion_reasons', 'source_reasons') and isinstance(value, list):
            source |= {code for code in value if isinstance(code, str)}
        if key == 'label_reasons' and isinstance(value, dict):
            for label, codes in value.items():
                if str(label) in ('1', '2') and isinstance(codes, list):
                    labels[int(label)] |= {code for code in codes if isinstance(code, str)}
    return sorted(source), {label: sorted(codes) for label, codes in labels.items()}


def find_receipt(ctx, arm):
    """(repository-relative path, parsed receipt, SHA-256 of the same bytes) of the one public receipt of arm."""
    found = []
    for candidate in RECEIPT_CANDIDATES[arm]:
        path = ctx.clone/RESULTS/candidate
        if not path.is_file():
            continue
        receipt, value = read_document(path)
        if isinstance(receipt, dict) and receipt.get('arm') == arm:
            found.append((f'{RESULTS}/{candidate}', receipt, value))
    require(len(found) == 1, f'Exactly one public receipt of {arm} is required; found {len(found)}.')
    return found[0]


def prostate_records(ctx, receipt_path, receipt_sha256, manifest_sha256, code):
    """The public Task05_Prostate records of e2e_prepare.py, chained by SHA-256: the preparation record binds the
    receipt, the private manifest, the inventory and the extraction record; the archive record names the download
    record. The archive MD5 must be the pinned value and the inventory lists the units (Section 7.6: all training
    pairs listed in the downloaded dataset.json, their number read from that file)."""
    path = ctx.clone/PROSTATE_RECORD
    require(path.is_file(), f'{PROSTATE_RECORD} is missing.')
    record, record_sha256 = read_document(path)

    def header(document, kind, name):
        require(isinstance(document, dict) and document.get('schema') == PROSTATE_SCHEMAS[kind] and
                document.get('protocol_id') == PROTOCOL_ID and document.get('arm') == 'E2e_prostate' and
                document.get('mode') == 'study', f'{name}: schema, protocol, arm or mode differ.')

    def linked(name, value, owner):
        require(isinstance(name, str) and PLAIN_JSON_NAME.fullmatch(name) is not None and isinstance(value, str) and
                HEX64.fullmatch(value) is not None, f'{owner} names a malformed record.')
        relative = f'{E2E_RESULTS}/{name}'
        require((ctx.clone/relative).is_file(), f'{relative} is missing.')
        document, observed = read_document(ctx.clone/relative)
        require(observed == value, f'{relative} differs from the SHA-256 recorded in {owner}.')
        return relative, document

    header(record, 'record', PROSTATE_RECORD)
    require(receipt_path == f'{E2E_RESULTS}/{record.get("receipt")}' and record.get('receipt_sha256') == receipt_sha256
            and record.get('private_manifest_sha256') == manifest_sha256 and record.get('code_sha256') == code,
            f'{PROSTATE_RECORD} does not bind the public receipt, the private manifest and the preparation code.')
    provenance = record.get('provenance')
    require(isinstance(provenance, dict), f'{PROSTATE_RECORD} has no provenance.')
    files = {PROSTATE_RECORD: record_sha256}
    inventory_path, inventory = linked(provenance.get('inventory_record'), provenance.get('inventory_record_sha256'),
                                       PROSTATE_RECORD)
    extraction_path, extraction = linked(provenance.get('extraction_record'),
                                         provenance.get('extraction_record_sha256'), PROSTATE_RECORD)
    header(inventory, 'inventory', inventory_path)
    header(extraction, 'extraction', extraction_path)
    archive = provenance.get('archive')
    require(isinstance(archive, dict) and archive == inventory.get('archive') == extraction.get('archive'),
            'The Prostate preparation, inventory and extraction records name different archives.')
    require(archive.get('md5') == PROSTATE_MD5 and archive.get('md5_equal_to_pinned') is True and
            isinstance(archive.get('sha256'), str) and HEX64.fullmatch(archive['sha256']) is not None,
            f'The Task05_Prostate archive MD5 is not the pinned {PROSTATE_MD5} (Section 7.6).')
    download_path, download = linked(archive.get('download_record'), archive.get('download_record_sha256'),
                                     extraction_path)
    header(download, 'download', download_path)
    require(download.get('status') == 'verified' and download.get('md5') == download.get('md5_expected') ==
            PROSTATE_MD5 and download.get('md5_equal') is True and download.get('sha256') == archive['sha256'] and
            download.get('bytes') == archive.get('bytes') and download.get('attempt') == archive.get('download_attempt')
            and download.get('url') == ctx.protocol['e2']['E2e']['prostate']['source']['url'],
            f'{download_path} does not record the verified archive from the protocol mirror with the pinned MD5.')
    files.update({inventory_path: provenance['inventory_record_sha256'],
                  extraction_path: provenance['extraction_record_sha256'], download_path: archive['download_record_sha256']})
    training, listed = inventory.get('training'), inventory.get('training_pairs_listed')
    require(isinstance(training, list) and type(listed) is int and listed == len(training) >= 1 and
            listed == provenance.get('training_pairs_listed') and inventory.get('collection') == 'Task05_Prostate' and
            isinstance(inventory.get('dataset_json_sha256'), str) and
            HEX64.fullmatch(inventory['dataset_json_sha256']) is not None and
            inventory['dataset_json_sha256'] == provenance.get('dataset_json_sha256'),
            f'{inventory_path} does not list the training pairs of the downloaded dataset.json.')
    pairs = {}
    for entry in training:
        basename = entry.get('source_basename') if isinstance(entry, dict) else None
        match = BASENAME.fullmatch(basename) if isinstance(basename, str) else None
        require(match is not None and match.group(1) not in pairs and
                entry.get('id') == f'Task05_Prostate_{match.group(1)}' and
                all(entry.get(key) is None or (isinstance(entry[key], str) and HEX64.fullmatch(entry[key]) is not None)
                    for key in ('image_sha256', 'label_sha256')),
                f'{inventory_path}: a training entry is malformed or listed twice.')
        pairs[match.group(1)] = entry
    return {'files': files, 'pairs': pairs, 'training_pairs_listed': listed}


def prepared_expectations(ctx, arm, prostate=None):
    """(collection, stem, context_mm) -> rank, basename and released file SHA-256 of every unit of arm."""
    if arm == 'E2c':
        return {('Task06_Lung', value['source'], context): value
                for value in ctx.sources.values() if value['collection'] == 'Task06_Lung' and value['frozen_selected']
                for context in (30, 60)}
    if arm == 'E2d':
        return {(value['collection'], value['source'], 10): value
                for value in ctx.sources.values() if not value['frozen_selected']}
    if arm == 'E2e_hippocampus':
        return {('Task04_Hippocampus', row['source'], None):
                {'rank': row['rank'], 'image_sha256': row['image_sha256'], 'label_sha256': row['label_sha256'],
                 'basename': row['source']+'.nii.gz', 'collection': 'Task04_Hippocampus'}
                for row in ctx.protocol['c5']}
    return {('Task05_Prostate', stem, None):
            {'rank': None, 'image_sha256': entry['image_sha256'], 'label_sha256': entry['label_sha256'],
             'basename': entry['source_basename'], 'collection': 'Task05_Prostate'}
            for stem, entry in prostate['pairs'].items()}


def check_labels(labels, identity, eligible, multilabel, dims=None, source_code=None):
    """Label entries of a source. For an eligible E2e source each label follows Section 7.6 with the frozen
    label-1 codes applied per label: fewer than 8 voxels gives mask:foreground_fewer_than_8_voxels, otherwise an
    extent below 2 gives mask:foreground_not_3d_extent; statistics that could not be read give
    content:eligibility_read_failed. Every label of an ineligible E2e source is ineligible with the reason code
    (category) of the source."""
    if not multilabel:
        if labels is None:
            return None
        require(isinstance(labels, dict) and set(labels) == {'1'} and isinstance(labels['1'], dict) and
                labels['1'].get('eligible') is eligible, f'{identity}: labels must be null or label 1 only.')
        return None
    require(isinstance(labels, dict) and set(labels) == {'1', '2'}, f'{identity}: labels 1 and 2 are required.')
    result = {}
    for name in ('1', '2'):
        entry = labels[name]
        require(isinstance(entry, dict) and set(entry) == PREPARED_LABEL_KEYS, f'{identity}: label {name} fields differ.')
        voxels, extent, ok, code = entry['voxels'], entry['bbox_extent'], entry['eligible'], entry['reason_code']
        require(type(ok) is bool and (voxels is None) is (extent is None) and
                (voxels is None or (type(voxels) is int and voxels >= 0 and int_triple(extent) and
                                    all(value >= 0 for value in extent) and
                                    (voxels == 0) is (extent == [0, 0, 0]) and voxels <= math.prod(extent))),
                f'{identity}: label {name} values are malformed.')
        require((code is None) is ok and (code is None or (isinstance(code, str) and len(code) <= 80 and
                                                           REASON_CODE.fullmatch(code))),
                f'{identity}: label {name} reason code does not match its eligibility.')
        if eligible:
            if voxels is None:
                expected = LABEL_READ_FAILED
            elif voxels < LABEL_MIN_VOXELS:
                expected = LABEL_FEWER_THAN_8
            elif min(extent) < LABEL_MIN_EXTENT:
                expected = LABEL_NOT_3D
            else:
                expected = None
            require(ok is (expected is None) and code == expected,
                    f'{identity}: label {name} eligibility or reason code contradicts the Section 7.6 rule.')
            require(voxels is None or dims is None or all(value <= size for value, size in zip(extent, dims)),
                    f'{identity}: label {name} bounding box exceeds the header dimensions.')
        else:
            require(ok is False and code == source_code,
                    f'{identity}: label {name} of an ineligible source must be ineligible with the reason code of the '
                    'source.')
        result[int(name)] = {'eligible': ok, 'reason_code': code, 'voxels': voxels, 'bbox_extent': extent}
    return result


def prepared_code(ctx, arm, code):
    """code_sha256 of a prepared manifest: existing repository files with their SHA-256, including the arm's
    preparation code; the frozen procedures with their Appendix C.1 SHA-256."""
    require(isinstance(code, dict) and code, f'{arm}: the preparation code must be bound by SHA-256.')
    for relative, value in code.items():
        require(isinstance(relative, str) and RELATIVE_FILE.fullmatch(relative) and '..' not in relative.split('/')
                and isinstance(value, str) and HEX64.fullmatch(value), f'{arm}: malformed code_sha256 entry.')
        require((ctx.clone/relative).is_file() and inside(ctx.clone/relative, ctx.clone) and
                sha256_file(ctx.clone/relative) == value, f'{arm}: preparation code {relative} differs from its SHA-256.')
    missing = [relative for relative in PREPARATION_CODE[arm] if relative not in code]
    require(not missing, f'{arm}: the preparation code does not bind {missing}.')
    for relative in (CROP_PROCEDURE, SELECTOR):
        require(relative not in code or code[relative] == FROZEN_SHA256[relative],
                f'{arm}: {relative} is not the frozen file of Appendix C.1.')


def prepared_units(ctx, roots, arm):
    """Units of REVPRIV/<arm>/prepared_manifest.json (shared interface), checked against the protocol lists
    (E2c, E2d: Appendix C.3; Hippocampus: C.5; Prostate: the public inventory), the public receipt, the frozen
    crop records and eligibility evidence, and the bytes of every eligible file."""
    path = Path(roots['roots']['REVPRIV'])/arm/'prepared_manifest.json'
    require(path.is_file(), f'REVPRIV/{arm}/prepared_manifest.json is missing.')
    manifest, manifest_sha256 = read_document(path)
    require(isinstance(manifest, dict) and set(manifest) == PREPARED_TOP_KEYS, f'{arm}: prepared manifest fields differ.')
    require(manifest['schema'] == SCHEMA_PREPARED and manifest['arm'] == arm, f'{arm}: prepared manifest schema or arm.')
    require(isinstance(manifest['created_utc'], str) and re.match(r'\d{4}-\d{2}-\d{2}T', manifest['created_utc']),
            f'{arm}: created_utc is malformed.')
    code = manifest['code_sha256']
    prepared_code(ctx, arm, code)
    receipt_path, receipt, receipt_sha256 = find_receipt(ctx, arm)
    view = deepcopy(manifest)
    for source in view['sources'] if isinstance(view['sources'], list) else []:
        if isinstance(source, dict):
            source.pop('image', None)
            source.pop('mask', None)
    require(receipt == view, f'{receipt_path} differs from the private manifest without image and mask paths.')
    require(not PATH_PATTERN.search(json.dumps(receipt)), f'{receipt_path} contains a path.')
    prostate = prostate_records(ctx, receipt_path, receipt_sha256, manifest_sha256, code) \
        if arm == 'E2e_prostate' else None
    expected = prepared_expectations(ctx, arm, prostate)
    multilabel = arm.startswith('E2e')
    contexts = {'E2c': (30, 60), 'E2d': (10,), 'E2e_hippocampus': (None,), 'E2e_prostate': (None,)}[arm]
    collections = {'E2c': ('Task06_Lung',), 'E2d': ('Task02_Heart', 'Task06_Lung'),
                   'E2e_hippocampus': ('Task04_Hippocampus',), 'E2e_prostate': ('Task05_Prostate',)}[arm]
    sources = manifest['sources']
    require(isinstance(sources, list) and sources, f'{arm}: the manifest lists no source.')
    units, seen, folded, boxes, crop_images = [], set(), set(), {}, []
    allowed_roots = private_roots(roots)
    for source in sources:
        require(isinstance(source, dict) and set(source) == PREPARED_SOURCE_KEYS, f'{arm}: source fields differ.')
        identity = source['id']
        require(isinstance(identity, str) and IDENTIFIER.fullmatch(identity) and identity.casefold() not in folded,
                f'{arm}: source identifiers must be unique public identifiers.')
        folded.add(identity.casefold())
        collection, basename = source['collection'], source['source_basename']
        match = BASENAME.fullmatch(basename) if isinstance(basename, str) else None
        require(collection in collections and match is not None, f'{identity}: collection or basename.')
        stem = match.group(1)
        context = source['context_mm']
        require(context is None or (not isinstance(context, bool) and isinstance(context, (int, float)) and
                                    float(context).is_integer()), f'{identity}: context_mm is malformed.')
        context = None if context is None else int(context)
        require(context in contexts, f'{identity}: context_mm {context} is not part of {arm}.')
        key = (collection, stem, context)
        require(key not in seen, f'{identity}: the source is listed twice.')
        seen.add(key)
        suffix = f'_ctx{context}' if arm == 'E2c' else ''
        require(identity == f'{collection}_{stem}{suffix}', f'{identity}: identifier convention.')
        require(source['modality'] == MODALITY[collection], f'{identity}: modality.')
        eligible = source['eligible']
        require(type(eligible) is bool, f'{identity}: eligible must be true or false.')
        code_value = source['reason_code']
        require((code_value is None) is eligible and (code_value is None or (
            isinstance(code_value, str) and len(code_value) <= 80 and REASON_CODE.fullmatch(code_value))),
            f'{identity}: reason_code must be null exactly when the source is eligible.')
        rank = source['selection_rank']
        for name in ('source_image_sha256', 'source_mask_sha256', 'image_sha256', 'mask_sha256'):
            value = source[name]
            require((value is None and not eligible) or (isinstance(value, str) and HEX64.fullmatch(value)),
                    f'{identity}: {name} must be a SHA-256 value.')
        reference = expected.get(key)
        require(reference is not None, f'{identity}: not a unit of {arm} in the protocol lists.')
        require(rank == reference['rank'] and (rank is None or type(rank) is int), f'{identity}: selection rank differs.')
        require(basename == reference['basename'] and source['source_image_sha256'] == reference['image_sha256'] and
                source['source_mask_sha256'] == reference['label_sha256'],
                f'{identity}: released file name or SHA-256 differs from the protocol list.')
        verification = source['verification']
        require(isinstance(verification, dict), f'{identity}: verification must be an object.')
        exclusion, source_eligible = source_exclusion(arm, identity, eligible, code_value, verification)
        if arm == 'E2e_hippocampus':
            # The released files themselves (no crop).
            require(source['image_sha256'] == source['source_image_sha256'] and
                    source['mask_sha256'] == source['source_mask_sha256'],
                    f'{identity}: Hippocampus inputs must be the released files (no crop).')
        paths, dims = None, None
        if eligible:
            paths = []
            for name in ('image', 'mask'):
                value = source[name]
                require(isinstance(value, str) and Path(value).is_absolute(), f'{identity}: {name} must be an absolute path.')
                target = Path(value).resolve()
                require(target.is_file() and not inside(target, ctx.clone) and
                        any(inside(target, root) for root in allowed_roots),
                        f'{identity}: {name} must be a private file outside the repository.')
                require(sha256_file(target) == source[name+'_sha256'], f'{identity}: {name} differs from its SHA-256.')
                paths.append(str(target))
            # The harness reads image and mask as one scalar 3D grid (the frozen eligibility requires it for the crops
            # and the Prostate T2 files); a mismatch stops generation (no exclusion). For Hippocampus, which Section 7.6
            # gives no source-level eligibility, a mismatch is a decision recorded as a deviation.
            dims = [nifti_dimensions(value) for value in paths]
            require(len(dims[0]) == 3 and dims[0] == dims[1],
                    f'{identity}: image and mask header dimensions differ or are not three-dimensional.')
            if arm in ('E2c', 'E2d'):
                crop = check_crop_record(verification, identity, context, dims[0])
                require(source['image_sha256'] != source['source_image_sha256'] and
                        source['mask_sha256'] != source['source_mask_sha256'],
                        f'{identity}: a prepared crop cannot be the released file itself.')
                crop_images.append(source['image_sha256'])
                if arm == 'E2c':
                    frozen_lower, frozen_upper = reference['frozen_box']
                    require(crop['original_shape'] == list(reference['shape']),
                            f'{identity}: the crop record names another full shape than the frozen header-derived one.')
                    require(crop['crop_shape'] != crop['original_shape'],
                            f'{identity}: a context crop must be a proper part of the released volume.')
                    require(all(low <= frozen and high >= frozen_high for low, high, frozen, frozen_high in
                                zip(crop['lower_index'], crop['upper_index_exclusive'], frozen_lower, frozen_upper)),
                            f'{identity}: the crop does not contain the frozen 10-mm crop box.')
                    replication = verification.get('frozen_10mm_replication')
                    require(verification['procedure'].get('changed_parameters') == {'context_mm': float(context)} and
                            isinstance(replication, dict) and replication.get('record_fields_equal') is True,
                            f'{identity}: the crop does not record the frozen procedure with only context_mm changed '
                            'and the frozen 10-mm replication.')
                    boxes[(stem, context)] = (crop['lower_index'], crop['upper_index_exclusive'])
                else:
                    metadata = verification['eligibility'].get('source_metadata')
                    require(isinstance(metadata, dict) and metadata.get('image_shape') == crop['original_shape'],
                            f'{identity}: the crop record and the frozen eligibility assessment name different shapes.')
            elif arm == 'E2e_prostate':
                require(source['mask_sha256'] == source['source_mask_sha256'],
                        f'{identity}: the Prostate label must be the released label file.')
                check_t2(verification, identity)
        else:
            for name in ('image', 'mask'):
                require(source[name] is None or isinstance(source[name], str), f'{identity}: {name} is malformed.')
        labels = check_labels(source['labels'], identity, eligible, multilabel, None if dims is None else dims[1],
                              code_value)
        item = {'id': identity, 'kind': 'image', 'collection': collection, 'modality': MODALITY[collection],
                'image_sha256': source['image_sha256'], 'mask_sha256': source['mask_sha256']}
        if rank is not None:
            item['selection_rank'] = rank
        units.append({
            'input': item, 'source_id': f'{collection}_{stem}', 'collection': collection, 'selection_rank': rank,
            'source_basename': basename, 'extent': 'context_crop' if arm == 'E2c' else 'crop' if arm == 'E2d'
            else 'full_released_volume', 'context_mm': context, 'source_image_sha256': source['source_image_sha256'],
            'source_mask_sha256': source['source_mask_sha256'], 'eligible': eligible, 'reason_code': code_value,
            'source_eligible': source_eligible, 'exclusion': exclusion,
            'labels': labels, 'paths': None if paths is None else tuple(paths),
            'header_dimensions': None if paths is None else list(dims[0]),
            'detailed_reason_codes': detailed_codes(verification)})
    require(seen == set(expected), f'{arm}: the manifest does not list exactly the {len(expected)} units of the '
                                   'protocol lists.')
    for (stem, context), (lower, upper) in boxes.items():
        if context == 30 and (stem, 60) in boxes:
            wider = boxes[(stem, 60)]
            require(all(outer <= inner for outer, inner in zip(wider[0], lower)) and
                    all(outer >= inner for outer, inner in zip(wider[1], upper)),
                    f'Task06_Lung_{stem}: the 60-mm crop does not contain the 30-mm crop.')
    require(len(set(crop_images)) == len(crop_images), f'{arm}: two prepared crops have the same image SHA-256.')
    order = {'Task02_Heart': 0, 'Task06_Lung': 1, 'Task04_Hippocampus': 2, 'Task05_Prostate': 3}
    units.sort(key=lambda unit: (unit['context_mm'] or 0, order[unit['collection']], unit['selection_rank'] or 0,
                                 int(BASENAME.fullmatch(unit['source_basename']).group(1).split('_')[-1]),
                                 unit['input']['id']))
    info = {'manifest_path': path, 'manifest_sha256': manifest_sha256, 'receipt': receipt_path,
            'receipt_sha256': receipt_sha256, 'code_sha256': dict(sorted(code.items())),
            'records_sha256': {} if prostate is None else dict(sorted(prostate['files'].items())),
            'training_pairs_listed': None if prostate is None else prostate['training_pairs_listed']}
    return units, info


# ---------------------------------------------------------------------------------------------
# Plan sets
# ---------------------------------------------------------------------------------------------

def spec(plan_id, engine, kind, collection, workflows, planned, excluded, roi_label=1, context_mm=None):
    """excluded: list of (unit, reason, rule, reason_code); the rule gives the final state (RULES)."""
    return {'plan_id': plan_id, 'engine': engine, 'kind': kind, 'collection': collection, 'workflows': workflows,
            'planned': planned, 'excluded': excluded, 'roi_label': roi_label, 'context_mm': context_mm}


def memory_split(units, engine, kind):
    planned = [unit for unit in units if unit['memory']['attempted'][(engine, kind)]]
    excluded = [(unit, MEMORY_REASON, 'memory_rule_appendix_B4', None) for unit in units
                if not unit['memory']['attempted'][(engine, kind)]]
    return planned, excluded


def eligibility_split(units, label=None):
    planned, excluded = [], []
    for unit in units:
        if unit['exclusion'] is not None:
            rule, code = unit['exclusion']
            reason = (f'not_constructible: preparation failed ({code})' if rule == 'preparation_failure'
                      else f'not_attempted: ineligible ({code})')
            excluded.append((unit, reason, rule, code))
        elif label is not None and not unit['labels'][label]['eligible']:
            code = unit['labels'][label]['reason_code']
            excluded.append((unit, f'not_attempted: label ineligible ({code})', 'label_eligibility', code))
        else:
            planned.append(unit)
    return planned, excluded


def plan_set_specs(ctx, roots, plan_set):
    """Plans of one set (per engine and collection), the expected denominators and the prepared-source information."""
    info = None
    if plan_set == 'E2a':
        units = full_volume_units(ctx, roots, FULL_VOLUME_COLLECTIONS)
        specs = [spec(f'E2a_{COLLECTION_NAME[collection]}_{engine}', engine, 'full_volume', collection,
                      (WORKFLOWS[MODALITY[collection]][0],),
                      *memory_split([unit for unit in units if unit['collection'] == collection], engine, 'identity'))
                 for collection in FULL_VOLUME_COLLECTIONS for engine in ENGINES]
        totals = {'intention_to_evaluate_pairs': 48, 'planned_pairs': 44}
    elif plan_set == 'E2b':
        units = full_volume_units(ctx, roots, ('Task02_Heart',))
        specs = [spec(f'E2b_{engine}', engine, 'full_volume', 'Task02_Heart', ('linear_1p5_mr', 'cubic_2_mr'),
                      *memory_split(units, engine, 'resampled')) for engine in ENGINES]
        totals = {'intention_to_evaluate_pairs': 48, 'planned_pairs': 48}
    elif plan_set == 'E2c':
        crops, info = prepared_units(ctx, roots, 'E2c')
        specs = [spec(f'E2c_ctx{context}_{engine}', engine, 'context_crop', 'Task06_Lung', ('linear_1p5_ct', 'cubic_2_ct'),
                      *eligibility_split([unit for unit in crops if unit['context_mm'] == context]),
                      context_mm=context) for context in (30, 60) for engine in ENGINES]
        totals = {'intention_to_evaluate_pairs': 96, 'planned_pairs': None}
    elif plan_set == 'E2c_full':
        units = full_volume_units(ctx, roots, ('Task06_Lung',))
        specs = [spec(f'E2c_full_{engine}', engine, 'full_volume', 'Task06_Lung', ('linear_1p5_ct', 'cubic_2_ct'),
                      *memory_split(units, engine, 'resampled')) for engine in ENGINES]
        totals = {'intention_to_evaluate_pairs': 48, 'planned_pairs': 28}
    elif plan_set == 'E2d':
        units, info = prepared_units(ctx, roots, 'E2d')
        specs = [spec(f'E2d_{COLLECTION_NAME[collection]}_{engine}', engine, 'crop', collection,
                      WORKFLOWS[MODALITY[collection]],
                      *eligibility_split([unit for unit in units if unit['collection'] == collection]), context_mm=10)
                 for collection in FULL_VOLUME_COLLECTIONS for engine in ENGINES]
        totals = {'intention_to_evaluate_pairs': 354, 'planned_pairs': None}
    else:
        units, info = prepared_units(ctx, roots, plan_set)
        collection = {'E2e_hippocampus': 'Task04_Hippocampus', 'E2e_prostate': 'Task05_Prostate'}[plan_set]
        specs = [spec(f'{plan_set}_label{label}_{engine}', engine, 'full_released_volume', collection, WORKFLOWS['mr'],
                      *eligibility_split(units, label), roi_label=label) for label in (1, 2) for engine in ENGINES]
        # Section 7.6: Hippocampus 288 slots; Prostate: training pairs of the inventory x 2 labels x 3 workflows x 2.
        totals = {'intention_to_evaluate_pairs': 288 if plan_set == 'E2e_hippocampus'
                  else 12*info['training_pairs_listed'], 'planned_pairs': None}
    return specs, totals, info


def run_settings(plan_set, item):
    """Section 1.4 items 3 and 6, Section 1.5 items 4 and 5, Sections 7.2-7.6."""
    # Runtime memory watchdog on every uncropped volume: E2a/E2b/E2c full volumes and the E2e volumes
    # (Section 7.6 "full volume, no crop"; stricter reading of Section 1.4 item 6).
    capped = item['kind'] in ('full_volume', 'full_released_volume')
    serial = item['kind'] in ('full_volume', 'context_crop')
    vectors = plan_set in ('E2a', 'E2b', 'E2c', 'E2c_full')
    options = []
    if vectors:
        options += ['--vector-dir', '<vector_dir>']
    if capped:
        options += ['--memory-cap-mib', str(MEMORY_CAP_MIB)]
    if plan_set.startswith('E2e'):
        options += ['--label', str(item['roi_label'])]
    return {
        'engine': item['engine'], 'environment': ENVIRONMENTS[item['engine']], 'harness': HARNESS,
        'mode': 'coverage', 'repeats': 1, 'warmup_pairs_per_worker': 0, 'native_threads': 1,
        'timeout_seconds_per_pair': TIMEOUT_FULL_OR_CONTEXT if serial else TIMEOUT_CROP_OR_SMALL,
        'timeout_source': 'the plan (timeout_seconds_per_pair); --timeout-seconds is not given',
        'roi_label': item['roi_label'], 'memory_cap_mib': MEMORY_CAP_MIB if capped else None,
        'retain_native_vectors': vectors,
        'max_concurrent_workers': 1 if serial else MAX_CONCURRENT_CROP_WORKERS,
        'execution': ('serial: one worker at a time, never alongside any other worker (Section 1.5 item 5)'
                      if serial else 'up to 6 workers concurrently across controllers (Section 1.5 item 5); '
                                     'each controller runs its slots one at a time'),
        'harness_options': options}


def flags_for(plan_set, engine, input_id, workflows):
    """Section 3 flags of one input in one plan: [{'workflows': [...] or None, 'flag': text}]."""
    found = []
    for flag in FLAGS:
        if flag['plan_set'] != plan_set or flag['engine'] not in (None, engine) or flag['input_id'] != input_id:
            continue
        if flag['workflows'] is None:
            found.append({'workflows': None, 'flag': flag['flag']})
        elif set(flag['workflows']) & set(workflows):
            found.append({'workflows': [name for name in workflows if name in flag['workflows']], 'flag': flag['flag']})
    return found


def released_images(ctx, specs):
    """Released image SHA-256 -> source identifiers (Appendix C.3, C.5 and the units of this set)."""
    images = {}
    for value in ctx.sources.values():
        images.setdefault(value['image_sha256'], set()).add(f'{value["collection"]}_{value["source"]}')
    for row in ctx.protocol['c5']:
        images.setdefault(row['image_sha256'], set()).add(f'Task04_Hippocampus_{row["source"]}')
    for item in specs:
        for unit in item['planned']+[entry[0] for entry in item['excluded']]:
            if unit['source_image_sha256'] is not None:
                images.setdefault(unit['source_image_sha256'], set()).add(unit['source_id'])
    return images


def unit_record(unit, images):
    record = {'input_id': unit['input']['id'], 'source_id': unit['source_id'], 'collection': unit['collection'],
              'selection_rank': unit['selection_rank'], 'source_basename': unit['source_basename'],
              'extent': unit['extent'], 'context_mm': unit['context_mm'],
              'source_image_sha256': unit['source_image_sha256'], 'source_mask_sha256': unit['source_mask_sha256']}
    shared = sorted(images.get(unit['source_image_sha256'], set())-{unit['source_id']})
    if shared:
        # Byte-identical released image files (equal SHA-256), recorded as a fact; labels may differ.
        record['released_image_shared_with'] = shared
    if 'memory' in unit:
        record.update(memory_record(unit['memory']))
    elif unit.get('header_dimensions') is not None:
        record['header_dimensions'] = unit['header_dimensions']
    if unit.get('labels') is not None:
        record['labels'] = {str(key): value for key, value in unit['labels'].items()}
    return record


def build_outputs(ctx, roots, plan_set):
    """All plan texts, manifests and records of one set, checked, in memory."""
    specs, totals, info = plan_set_specs(ctx, roots, plan_set)
    arm_folder = ARM_FOLDER[plan_set]
    public_dir = f'{RESULTS}/{arm_folder}/plans'
    private_dir = Path(roots['roots']['REVPRIV'])/plan_set/'plans'
    require(not inside(private_dir, ctx.clone), 'The private plan folder lies inside the repository.')
    harness = ctx.harness
    images = released_images(ctx, specs)
    bound_files = {GENERATOR, HARNESS, PROTOCOL_MD, PROTOCOL_JSON, REVISION_FREEZE, COVERAGE_PLAN, COVERAGE_FREEZE}
    if plan_set in ('E2a', 'E2b', 'E2c', 'E2c_full', 'E2d'):
        bound_files |= {SELECTION_ORDER, CROP_RECEIPT, ELIGIBILITY}
    if plan_set in ('E2c', 'E2d'):
        bound_files |= {COHORT_RULES, CROP_PROCEDURE}
    if plan_set == 'E2d':
        bound_files |= {SELECTOR}
    if plan_set == 'E2e_hippocampus':
        bound_files |= {HIPPOCAMPUS_DATASET}
    # Every repository file the preparation is bound by (receipt, code, Prostate records) and its SHA-256.
    prepared_hashes = {} if info is None else {info['receipt']: info['receipt_sha256'], **info['code_sha256'],
                                                **info['records_sha256']}
    not_planned_path = f'{public_dir}/{plan_set}_not_planned.json'
    status = DEVELOPMENT_EXPOSED if plan_set == 'E2e_hippocampus' else None
    memory_e2e = None
    if plan_set.startswith('E2e'):
        # Appendix B.4 slopes applied to the E2e header dimensions: every prediction must be below the cap, so
        # the attempt rule excludes no E2e slot and only the runtime watchdog applies.
        mvox = [Decimal(math.prod(unit['header_dimensions']))/Decimal(1000000) for item in specs for unit in item['planned']]
        largest = max(mvox, default=Decimal(0))
        peak = max(SLOPES.values())*largest
        require(peak <= MEMORY_CAP_MIB, f'{plan_set}: a predicted peak exceeds 12,288 MiB; the memory rule was not '
                                        'specified for E2e and needs a recorded decision.')
        memory_e2e = {'largest_source_mvox': float(largest), 'largest_predicted_peak_mib': float(peak)}
    # Not-planned record (no timestamp, so the plans that cite it are reproducible).
    slots, counts = [], {}
    for item in specs:
        workflows = [ctx.engine_workflow(identity, item['engine']) for identity in item['workflows']]
        planned_pairs = sum(sum(unit['input']['modality'] in flow['modalities'] for flow in workflows)
                            for unit in item['planned'])
        states = {'not_attempted': 0, 'not_constructible': 0}
        for unit, reason, rule, code in item['excluded']:
            for flow in workflows:
                if unit['input']['modality'] not in flow['modalities']:
                    continue
                state = RULES[rule]
                states[state] += 1
                entry = {'plan_set': plan_set, 'plan_id': item['plan_id'], 'engine': item['engine'],
                         'workflow': flow['id'], 'input_id': unit['input']['id'], 'source_id': unit['source_id'],
                         'collection': unit['collection'], 'selection_rank': unit['selection_rank'],
                         'source_basename': unit['source_basename'], 'extent': unit['extent'],
                         'context_mm': unit['context_mm'], 'roi_label': item['roi_label'],
                         'final_state': state, 'reason': reason, 'rule': rule, 'reason_code': code,
                         'source_eligible': unit['source_eligible'],
                         'flags': [flag['flag'] for flag in flags_for(plan_set, item['engine'], unit['input']['id'],
                                                                      [flow['id']])]}
                if unit.get('detailed_reason_codes') is not None:
                    # Codes recorded inside the source's verification (public receipt), for reporting by reason.
                    source_codes, label_codes = unit['detailed_reason_codes']
                    entry['detailed_reason_codes'] = label_codes[item['roi_label']] if rule == 'label_eligibility' \
                        else source_codes
                if rule == 'memory_rule_appendix_B4':
                    cell = (item['engine'], WORKFLOW_CLASS[flow['id']])
                    entry.update(source_mvox=float(unit['memory']['mvox']),
                                 predicted_peak_mib=float(unit['memory']['predicted'][cell]),
                                 slope_mib_per_mvox=float(SLOPES[cell]), cap_mib=MEMORY_CAP_MIB,
                                 header_dimensions=list(unit['memory']['shape']))
                slots.append(entry)
        counts[item['plan_id']] = {'engine': item['engine'], 'collection': item['collection'],
                                   'roi_label': item['roi_label'], 'context_mm': item['context_mm'], 'kind': item['kind'],
                                   'intention_to_evaluate_pairs': planned_pairs+sum(states.values()),
                                   'planned_pairs': planned_pairs, 'not_planned_pairs': sum(states.values()),
                                   'not_attempted_pairs': states['not_attempted'],
                                   'not_constructible_pairs': states['not_constructible']}
    intention = sum(value['intention_to_evaluate_pairs'] for value in counts.values())
    planned_total = sum(value['planned_pairs'] for value in counts.values())
    require(intention == totals['intention_to_evaluate_pairs'],
            f'{plan_set}: {intention} intention-to-evaluate pairs instead of {totals["intention_to_evaluate_pairs"]}.')
    require(totals['planned_pairs'] is None or planned_total == totals['planned_pairs'],
            f'{plan_set}: {planned_total} planned pairs instead of {totals["planned_pairs"]}.')
    used = sorted({entry['rule'] for entry in slots})
    not_planned = {
        'schema': SCHEMA_NOT_PLANNED, 'protocol_id': PROTOCOL_ID, 'label': LABEL, 'status_label': status,
        'experiment': 'E2', 'plan_set': plan_set, 'protocol_section': SECTION[plan_set],
        'final_state_rule': ('Section 1.5 item 1: each listed slot keeps the final state given with it and stays in '
                             'its intention-to-evaluate denominator: not_attempted for a pre-specified rule of the '
                             'protocol (the Appendix B.4 memory rule, the frozen source eligibility of Sections 7.5 and '
                             '7.6 for E2d and Task05_Prostate, the Section 7.6 label eligibility) and not_constructible '
                             'when its input could not be prepared and verified. Source ineligibility, preparation '
                             'failure and native failure remain distinct. The rules cited in this record are listed '
                             'below with the text of this plan set.'),
        'rules': {name: {'final_state': RULES[name], 'rule': rule_text(plan_set, name)} for name in used},
        'sources': None if info is None else source_summary(specs),
        'counts': counts,
        'totals': {'intention_to_evaluate_pairs': intention, 'planned_pairs': planned_total,
                   'not_planned_pairs': len(slots),
                   'not_attempted_pairs': sum(value['not_attempted_pairs'] for value in counts.values()),
                   'not_constructible_pairs': sum(value['not_constructible_pairs'] for value in counts.values())},
        'slots': slots}
    require(intention == planned_total+len(slots), f'{plan_set}: denominators do not add up.')
    not_planned_text = public_text(not_planned)
    not_planned_sha = sha256_text(not_planned_text)
    plans = []
    for order, item in enumerate(specs, start=1):
        engine, plan_id = item['engine'], item['plan_id']
        settings = run_settings(plan_set, item)
        record = {'plan_id': plan_id, 'order': order, 'engine': engine, 'collection': item['collection'],
                  'kind': item['kind'], 'roi_label': item['roi_label'], 'context_mm': item['context_mm'],
                  'run_settings': settings,
                  **{key: counts[plan_id][key] for key in ('intention_to_evaluate_pairs', 'planned_pairs',
                                                           'not_planned_pairs', 'not_attempted_pairs',
                                                           'not_constructible_pairs')}}
        if not item['planned']:
            record.update(created=False, reason='no attempted or eligible input; every slot of this plan is in the '
                                                'not-planned record')
            plans.append({'record': record})
            continue
        manifest = {unit['input']['id']: {'image': unit['paths'][0], 'mask': unit['paths'][1]} for unit in item['planned']}
        require(len(manifest) == len(item['planned']), f'{plan_id}: duplicate input identifiers.')
        manifest_text = render(manifest)
        workflows = [ctx.engine_workflow(identity, engine) for identity in item['workflows']]
        flags = [{'input_id': unit['input']['id'], **flag} for unit in item['planned']
                 for flag in flags_for(plan_set, engine, unit['input']['id'], item['workflows'])]
        provenance = {
            'bound_files_sha256': {relative: ctx.hashes[relative] for relative in sorted(bound_files)},
            'workflows': {'file': COVERAGE_PLAN, 'sha256': ctx.hashes[COVERAGE_PLAN],
                          'config_sha256': {flow['id']: config_digest(flow['configs'][engine]) for flow in workflows},
                          'copied': 'the frozen configuration of this engine, unchanged'},
            'environment_pins': {'file': COVERAGE_FREEZE, 'sha256': ctx.hashes[COVERAGE_FREEZE]},
            'prepared_receipt': None if info is None else {'file': info['receipt'], 'sha256': info['receipt_sha256']},
            'prepared_manifest_sha256': None if info is None else info['manifest_sha256'],
            'prepared_code_sha256': None if info is None else info['code_sha256'],
            'prepared_records_sha256': None if info is None else info['records_sha256'],
            'harness_input_manifest_sha256': sha256_text(manifest_text),
            'not_planned_record': {'file': not_planned_path, 'sha256': not_planned_sha}}
        plan = {
            'schema_version': harness['SCHEMA'], 'mode': 'coverage', 'repeats': 1, 'warmup_pairs_per_worker': 0,
            'native_threads': 1, 'timeout_seconds_per_pair': settings['timeout_seconds_per_pair'],
            'inputs': [deepcopy(unit['input']) for unit in item['planned']], 'workflows': workflows,
            'intention_to_evaluate_pairs': counts[plan_id]['intention_to_evaluate_pairs'],
            'native_planned_pairs': counts[plan_id]['planned_pairs'],
            'not_native_planned_pairs': counts[plan_id]['not_planned_pairs'],
            'provenance': provenance,
            'revision': {'protocol_id': PROTOCOL_ID, 'label': LABEL, 'status_label': status, 'experiment': 'E2',
                         'plan_set': plan_set, 'plan_id': plan_id, 'protocol_section': SECTION[plan_set],
                         'engine': engine, 'collection': item['collection'], 'kind': item['kind'],
                         'extent': item['planned'][0]['extent'],
                         'context_mm': item['context_mm'], 'roi_label': item['roi_label'],
                         'label_implementation': LABEL_IMPLEMENTATION if plan_set.startswith('E2e') else None,
                         'run_settings': settings, 'units': [unit_record(unit, images) for unit in item['planned']],
                         'not_planned': [{'input_id': unit['input']['id'], 'reason': reason,
                                          'final_state': RULES[rule]} for unit, reason, rule, _ in item['excluded']],
                         'flags': flags}}
        harness['validate_plan'](plan)
        planned = harness['planned_slots'](plan, engine)
        other = [name for name in ENGINES if name != engine]
        require(len(planned) == counts[plan_id]['planned_pairs'] and
                all(not harness['planned_slots'](plan, name) for name in other),
                f'{plan_id}: planned slots differ from the plan specification.')
        for unit in item['planned']:
            if 'memory' in unit:
                require(all(unit['memory']['attempted'][(engine, WORKFLOW_CLASS[flow['id']])] for flow in workflows
                            if unit['input']['modality'] in flow['modalities']),
                        f'{plan_id}: a planned slot is excluded by the memory rule.')
        plan_text = public_text(plan)
        for flow in workflows:
            frozen = ctx.workflows[flow['id']]['configs'][engine]
            block = config_block(engine, frozen)
            require(flow['configs'][engine] == frozen and block in ctx.coverage_text and block in plan_text,
                    f'{plan_id}: workflow {flow["id"]} is not the frozen configuration byte for byte.')
            require(config_digest(flow['configs'][engine]) ==
                    next(slot['config_sha256'] for slot in read_json(ctx.clone/FROZEN_SLOTS[engine])
                         if slot['workflow'] == flow['id']), f'{plan_id}: configuration digest differs from the frozen run.')
        extra = sorted(bound_files | set(prepared_hashes) | {not_planned_path})
        plans.append({'record': record, 'plan': plan, 'plan_text': plan_text, 'slots': planned,
                      'manifest_text': manifest_text, 'extra_files': extra, 'settings': settings,
                      'public_plan': f'{public_dir}/{plan_id}_plan.json',
                      'public_freeze': f'{public_dir}/{plan_id}_freeze.json',
                      'private_manifest': private_dir/f'{plan_id}_inputs.json'})
    # Every SHA-256 the plans and the index record for a repository file; each freeze must bind the same values.
    recorded = {**{relative: ctx.hashes[relative] for relative in bound_files}, **prepared_hashes,
                not_planned_path: not_planned_sha}
    return {'plan_set': plan_set, 'specs': specs, 'plans': plans, 'info': info, 'totals': totals,
            'not_planned': not_planned, 'not_planned_text': not_planned_text,
            'not_planned_path': not_planned_path, 'public_dir': public_dir, 'private_dir': private_dir,
            'bound_files': sorted(bound_files), 'status': status, 'counts': counts, 'images': images,
            'recorded': recorded, 'memory_e2e': memory_e2e}


def source_summary(specs):
    """Sources of a prepared set by collection and context (Table 3 counts: listed, source-eligible, inputs
    ready, i.e. prepared and verified or, for Hippocampus, the released files; preparation failed)."""
    units = {}
    for item in specs:
        for unit in item['planned']+[entry[0] for entry in item['excluded']]:
            units[unit['input']['id']] = unit
    groups = {}
    for unit in units.values():
        key = unit['collection']+(f'_ctx{unit["context_mm"]}' if unit['extent'] == 'context_crop' else '')
        group = groups.setdefault(key, {'listed': 0, 'source_eligible': 0, 'source_ineligible': 0,
                                        'source_eligibility_not_assessed': 0, 'input_ready': 0,
                                        'preparation_failed': 0})
        group['listed'] += 1
        group[{True: 'source_eligible', False: 'source_ineligible', None: 'source_eligibility_not_assessed'}[
            unit['source_eligible']]] += 1
        rule = None if unit['exclusion'] is None else unit['exclusion'][0]
        if rule == 'preparation_failure':
            group['preparation_failed'] += 1
        elif rule is None:
            group['input_ready'] += 1
    return dict(sorted(groups.items()))


def write_new(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def harness_command(roots, plan_set, value, paths):
    """Harness command for one plan (launcher conventions of run_e0b.py)."""
    settings = value['settings']
    command = [str(roots['environments'][settings['environment']]), '-I', '-X', 'utf8', '-B', paths['harness'],
               '--engine', settings['engine'], '--plan', paths['plan'], '--freeze', paths['freeze'],
               '--private-inputs', paths['manifest'], '--output', paths['output'],
               '--private-log-dir', paths['logs']]
    options = list(settings['harness_options'])
    if '<vector_dir>' in options:
        options[options.index('<vector_dir>')] = paths['vectors']
    return command+options


ENVIRONMENT_VARIABLES = {'PYTHONDONTWRITEBYTECODE': '1', 'removed': 'every other PYTHON* variable'}


def run_paths(ctx, roots, plan_set, plan_id):
    """Absolute paths of one plan's files and run folders (private record and harness command)."""
    revpriv = Path(roots['roots']['REVPRIV'])
    public = ctx.clone/RESULTS/ARM_FOLDER[plan_set]/'plans'
    return {'harness': str(ctx.clone/HARNESS), 'plan': str(public/f'{plan_id}_plan.json'),
            'freeze': str(public/f'{plan_id}_freeze.json'),
            'manifest': str(revpriv/plan_set/'plans'/f'{plan_id}_inputs.json'),
            'output': str(ctx.clone/RESULTS/ARM_FOLDER[plan_set]/plan_id),
            'logs': str(revpriv/plan_set/'logs_private'/plan_id), 'vectors': str(revpriv/plan_set/'vectors'/plan_id)}


def private_entry(entry, paths, command):
    """One plan of the private record, from its index entry."""
    return {'plan_id': entry['plan_id'], 'order': entry['order'], 'plan': paths['plan'],
            'plan_sha256': entry['plan_sha256'], 'freeze': paths['freeze'], 'freeze_sha256': entry['freeze_sha256'],
            'harness_input_manifest': paths['manifest'],
            'harness_input_manifest_sha256': entry['harness_input_manifest_sha256'],
            'output': paths['output'], 'private_log_dir': paths['logs'],
            'vector_dir': paths['vectors'] if entry['run_settings']['retain_native_vectors'] else None,
            'command': command, 'environment_variables': dict(ENVIRONMENT_VARIABLES)}


def check_recorded(ctx, recorded, freeze=None, name=None):
    """Every SHA-256 the plans and the index record for a repository file equals the freeze (given one) or the
    file now, so a file changed during generation stops it."""
    for relative, value in sorted(recorded.items()):
        if freeze is not None:
            require(freeze['files'].get(relative) == value,
                    f'{name}: the freeze binds {relative} with another SHA-256 than the plans record; '
                    'a file changed during generation.')
        else:
            require((ctx.clone/relative).is_file() and sha256_file(ctx.clone/relative) == value,
                    f'{relative} differs from its recorded SHA-256.')


def build_plan_set(plan_set, roots_path, expected=None, write=True, study=None):
    """Check everything, then (write=True) write the plans, manifests, freezes and index of one set. study: the record
    of study_gate() (command line), written into the index; None when the generator is called as a library."""
    require(plan_set in PLAN_SETS, f'Unknown plan set {plan_set}.')
    roots_bytes = Path(roots_path).read_bytes()
    clone = Path(json.loads(roots_bytes.decode('utf-8'))['roots']['CLONE']).resolve()
    ctx = Context(clone, expected)
    roots = load_roots(roots_path, ctx)
    built = build_outputs(ctx, roots, plan_set)
    created = [value for value in built['plans'] if 'plan' in value]
    public_dir = ctx.clone/built['public_dir']
    targets = [ctx.clone/built['not_planned_path'], public_dir/f'{plan_set}_plan_index.json',
               built['private_dir']/f'{plan_set}_plans_private.json']
    for value in created:
        targets += [ctx.clone/value['public_plan'], ctx.clone/value['public_freeze'], value['private_manifest']]
    for value in created:
        name = value['record']['plan_id']
        for folder in (ctx.clone/RESULTS/ARM_FOLDER[plan_set]/name,
                       Path(roots['roots']['REVPRIV'])/plan_set/'logs_private'/name,
                       Path(roots['roots']['REVPRIV'])/plan_set/'vectors'/name):
            require(not folder.exists(), f'The run folder of {name} already exists; plans precede the first worker.')
    require(not any(path.exists() for path in targets), f'{plan_set}: plan outputs already exist; nothing is overwritten.')
    totals = built['not_planned']['totals']
    summary = {'plan_set': plan_set, 'written': False, 'created_plans': len(created),
               'plans': [{key: value['record'][key] for key in ('plan_id', 'engine', 'collection', 'roi_label',
                                                                'context_mm', 'planned_pairs', 'not_planned_pairs')}
                         for value in built['plans']],
               **{key: totals[key] for key in ('intention_to_evaluate_pairs', 'planned_pairs', 'not_planned_pairs',
                                               'not_attempted_pairs', 'not_constructible_pairs')}}
    commands = {}
    for value in created:
        name = value['record']['plan_id']
        paths = run_paths(ctx, roots, plan_set, name)
        require(paths['plan'] == str(ctx.clone/value['public_plan']) and paths['freeze'] ==
                str(ctx.clone/value['public_freeze']) and paths['manifest'] == str(value['private_manifest']),
                f'{name}: plan file locations disagree.')
        commands[name] = (paths, harness_command(roots, plan_set, value, paths))
    # The index must be path-free; checked before anything is written (freeze hashes are filled in later).
    index_record(ctx, built, plan_set, {name: '0'*64 for name in commands}, '', study)
    if not write:
        return {'summary': summary, 'built': built, 'ctx': ctx}
    # Study mode (E2-PR01): a plan written after E2-P would have no prediction; checked again just before writing.
    require(study is None or not (ctx.clone/PREDICTIONS).exists(),
            f'{PREDICTIONS} exists, so E2-P has run and a plan written now would have no prediction; plan generation '
            'is refused (E2-PR01).')
    harness = ctx.harness
    written = []

    def create(path, action):
        """Run one write; a file this call created is removed again if a later step fails."""
        try:
            action()
        except FileExistsError:
            raise
        except BaseException:
            if Path(path).exists():
                written.append(Path(path))
            raise
        written.append(Path(path))

    try:
        create(ctx.clone/built['not_planned_path'],
               lambda: write_new(ctx.clone/built['not_planned_path'], built['not_planned_text']))
        for value in created:
            create(value['private_manifest'], lambda value=value: write_new(value['private_manifest'], value['manifest_text']))
            create(ctx.clone/value['public_plan'],
                   lambda value=value: write_new(ctx.clone/value['public_plan'], value['plan_text']))
        freeze_hashes = {}
        for value in created:
            engine, name = value['record']['engine'], value['record']['plan_id']
            create(ctx.clone/value['public_freeze'], lambda value=value, engine=engine: harness['create_freeze'](
                ctx.clone/value['public_plan'], {engine: deepcopy(ctx.environments[engine])},
                ctx.clone/value['public_freeze'], private_inputs=value['private_manifest'],
                extra_files=value['extra_files']))
            freeze = harness['verify_freeze'](ctx.clone/value['public_freeze'], ctx.clone/value['public_plan'],
                                              value['private_manifest'])
            require(freeze['plan_sha256'] == sha256_text(value['plan_text']) and
                    freeze['private_inputs_sha256'] == sha256_text(value['manifest_text']) and
                    set(value['extra_files']) <= set(freeze['files']), f'{name}: freeze check.')
            check_recorded(ctx, built['recorded'], freeze, name)
            public_text(freeze)
            freeze_hashes[name] = sha256_file(ctx.clone/value['public_freeze'])
        # Last check before the index: every recorded repository file and the prepared manifest are unchanged.
        check_recorded(ctx, built['recorded'])
        info = built['info']
        require(info is None or sha256_file(info['manifest_path']) == info['manifest_sha256'],
                f'REVPRIV/{plan_set}/prepared_manifest.json changed during generation.')
        created_utc = datetime.now(timezone.utc).isoformat()
        index, index_text, entries = index_record(ctx, built, plan_set, freeze_hashes, created_utc, study)
        index_path = public_dir/f'{plan_set}_plan_index.json'
        create(index_path, lambda: write_new(index_path, index_text))
        private = {'schema': SCHEMA_PRIVATE, 'protocol_id': PROTOCOL_ID, 'plan_set': plan_set, 'created_utc': created_utc,
                   'roots_manifest': str(Path(roots_path).resolve()),
                   'roots_manifest_sha256': hashlib.sha256(roots_bytes).hexdigest(),
                   'public_index': str(index_path), 'public_index_sha256': sha256_text(index_text),
                   'not_planned_record': str(ctx.clone/built['not_planned_path']),
                   'not_planned_record_sha256': sha256_text(built['not_planned_text']),
                   'prepared_manifest': None if info is None else str(info['manifest_path']),
                   'prepared_manifest_sha256': None if info is None else info['manifest_sha256'],
                   'plans': [private_entry(entry, *commands[entry['plan_id']]) for entry in entries if entry['created']]}
        private_text = render(private)
        private_path = built['private_dir']/f'{plan_set}_plans_private.json'
        create(private_path, lambda: write_new(private_path, private_text))
    except BaseException:
        for path in reversed(written):
            try:
                path.unlink()
            except OSError:
                pass
        for folder in (public_dir, built['private_dir']):
            try:
                folder.rmdir()
            except OSError:
                pass
        raise
    summary.update(written=True, index=f'{built["public_dir"]}/{plan_set}_plan_index.json',
                   index_sha256=sha256_text(index_text), private_record_sha256=sha256_text(private_text),
                   plan_sha256={entry['plan_id']: entry.get('plan_sha256') for entry in entries})
    return {'summary': summary, 'built': built, 'ctx': ctx, 'index': index}


def index_record(ctx, built, plan_set, freeze_hashes, created_utc, study=None):
    """The public plan index of one set (path-free), its text and its plan entries."""
    entries = []
    for value in built['plans']:
        record = deepcopy(value['record'])
        name = record['plan_id']
        record['outputs'] = {'public': f'{RESULTS}/{ARM_FOLDER[plan_set]}/{name}',
                             'private_logs': f'REVPRIV/{plan_set}/logs_private/{name}',
                             'native_vectors': f'REVPRIV/{plan_set}/vectors/{name}'
                             if record['run_settings']['retain_native_vectors'] else None}
        if 'plan' in value:
            record.update(created=True, plan=value['public_plan'], plan_sha256=sha256_text(value['plan_text']),
                          freeze=value['public_freeze'], freeze_sha256=freeze_hashes[name],
                          harness_input_manifest=f'REVPRIV/{plan_set}/plans/{name}_inputs.json',
                          harness_input_manifest_sha256=sha256_text(value['manifest_text']),
                          inputs=len(value['plan']['inputs']),
                          workflows=[flow['id'] for flow in value['plan']['workflows']],
                          planned_slots=len(value['slots']))
        entries.append(record)
    info = built['info']
    memory = None
    if plan_set in FULL_VOLUME_SETS:
        memory = {'rule': ('predicted peak = slope x source megavoxels; attempted if and only if the prediction is at '
                           'most 12,288 MiB (Appendix B.4); megavoxels = product of the NIfTI header dimensions / 1e6, '
                           'from the frozen eligibility record and equal to the header of every full-volume file used'),
                  'cap_mib': MEMORY_CAP_MIB,
                  'slopes_mib_per_mvox': {f'{engine}_{kind}': float(value) for (engine, kind), value in SLOPES.items()},
                  'agrees_with_appendix_B4_and_section_7': True,
                  'sources': {f'{key[0]}_{key[1]}': memory_record(row) for key, row in sorted(
                      ctx.memory.items(), key=lambda item: (item[0][0] != 'Task02_Heart', ctx.sources[item[0]]['rank']))}}
    elif built['memory_e2e'] is not None:
        memory = {'rule': ('runtime watchdog of Section 1.4 item 6 and Section 7.2 (12,288 MiB) on every E2e slot: '
                           'the E2e volumes are uncropped ("full volume, no crop"; stricter reading of "E2 full-volume '
                           'slots"); the Appendix B.4 slopes applied to their header megavoxels give predicted peaks '
                           'far below the cap, so the attempt rule excludes no slot'),
                  'cap_mib': MEMORY_CAP_MIB, **built['memory_e2e']}
    units = {unit['source_id'] for item in built['specs'] for unit in item['planned']+[entry[0] for entry in item['excluded']]}
    totals = built['not_planned']['totals']
    index = {
        'schema': SCHEMA_INDEX, 'protocol_id': PROTOCOL_ID, 'label': LABEL, 'status_label': built['status'],
        'experiment': 'E2', 'plan_set': plan_set, 'protocol_section': SECTION[plan_set], 'created_utc': created_utc,
        'recording_rule': ('The SHA-256 of this index, and through it of every plan, freeze and harness input manifest '
                           'listed here, is recorded before the first worker of the set starts (Section 1.5 item 1). '
                           'Plans are run in the listed order where execution is serial.'),
        'generator': {'file': GENERATOR, 'sha256': ctx.hashes[GENERATOR]},
        'harness': {'file': HARNESS, 'sha256': ctx.hashes[HARNESS],
                    'plan_and_freeze_functions': f'identical to {FROZEN_HARNESS} '
                                                 f'(SHA-256 {ctx.hashes[FROZEN_HARNESS]})'},
        'revision_freeze_sha256': ctx.hashes[REVISION_FREEZE],
        'study_gate': study,
        'bound_files_sha256': {relative: ctx.hashes[relative] for relative in built['bound_files']},
        'prepared': None if info is None else {'receipt': info['receipt'], 'receipt_sha256': info['receipt_sha256'],
                                               'private_manifest_sha256': info['manifest_sha256'],
                                               'code_sha256': info['code_sha256'],
                                               'records_sha256': info['records_sha256'],
                                               'training_pairs_listed': info['training_pairs_listed']},
        'memory_rule': memory,
        'denominators': {**{key: totals[key] for key in ('intention_to_evaluate_pairs', 'planned_pairs',
                                                         'not_planned_pairs', 'not_attempted_pairs',
                                                         'not_constructible_pairs')},
                         'by_plan': built['counts']},
        'not_planned_record': {'file': built['not_planned_path'], 'sha256': sha256_text(built['not_planned_text'])},
        'reused_reference': ({'context_mm': 10, 'slots': 48, 'source': f'{RESULTS}/E0b (the E0b re-extraction of the '
                              'frozen crops; reused and not re-run, Section 7.4)'} if plan_set == 'E2c' else None),
        'shared_released_images': [{'sha256': key, 'source_ids': sorted(names),
                                    'note': 'byte-identical released image files (equal SHA-256); labels may differ'}
                                   for key, names in sorted(built['images'].items()) if len(names) > 1 and names & units],
        'plans': entries}
    return index, public_text(index), entries


def verify_plan_set(plan_set, roots_path, expected=None):
    """Before the first worker: the index, plans, freezes, input manifests, not-planned record, bound files,
    prepared manifest and preparation records are unchanged, the freezes verify, every input file still has its
    planned SHA-256, and the private record holds exactly the created plans of the index, with the paths and
    harness commands rebuilt from the index run settings and the roots manifest."""
    require(plan_set in PLAN_SETS, f'Unknown plan set {plan_set}.')
    roots_bytes = Path(roots_path).read_bytes()
    ctx = Context(Path(json.loads(roots_bytes.decode('utf-8'))['roots']['CLONE']), expected)
    roots = load_roots(roots_path, ctx)
    public_dir = ctx.clone/RESULTS/ARM_FOLDER[plan_set]/'plans'
    index_path = public_dir/f'{plan_set}_plan_index.json'
    require(index_path.is_file(), f'The plan index of {plan_set} is missing.')
    index, index_sha256 = read_document(index_path)
    require(isinstance(index, dict) and index.get('schema') == SCHEMA_INDEX and index.get('plan_set') == plan_set and
            index.get('protocol_id') == PROTOCOL_ID, 'Plan index schema or set.')
    record = index['not_planned_record']
    require(record['file'] == f'{RESULTS}/{ARM_FOLDER[plan_set]}/plans/{plan_set}_not_planned.json' and
            (ctx.clone/record['file']).is_file() and sha256_file(ctx.clone/record['file']) == record['sha256'],
            'The not-planned record differs from the index.')
    require(index['generator']['sha256'] == ctx.hashes[GENERATOR] and index['harness']['sha256'] == ctx.hashes[HARNESS],
            'The generator or harness differs from the one recorded in the index.')
    check_recorded(ctx, index['bound_files_sha256'])
    prepared = index['prepared']
    if prepared is not None:
        manifest_path = Path(roots['roots']['REVPRIV'])/plan_set/'prepared_manifest.json'
        require(manifest_path.is_file() and sha256_file(manifest_path) == prepared['private_manifest_sha256'],
                f'REVPRIV/{plan_set}/prepared_manifest.json differs from the plan index.')
        check_recorded(ctx, {prepared['receipt']: prepared['receipt_sha256'], **prepared['code_sha256'],
                             **prepared['records_sha256']})
    private_path = Path(roots['roots']['REVPRIV'])/plan_set/'plans'/f'{plan_set}_plans_private.json'
    require(private_path.is_file(), f'The private record of {plan_set} is missing.')
    private, private_sha256 = read_document(private_path)
    created = [entry for entry in index['plans'] if entry.get('created')]
    require(isinstance(private, dict) and private.get('schema') == SCHEMA_PRIVATE and
            private.get('protocol_id') == PROTOCOL_ID and private.get('plan_set') == plan_set and
            private.get('public_index') == str(index_path) and private.get('public_index_sha256') == index_sha256 and
            private.get('not_planned_record') == str(ctx.clone/record['file']) and
            private.get('not_planned_record_sha256') == record['sha256'] and
            private.get('roots_manifest_sha256') == hashlib.sha256(roots_bytes).hexdigest() and
            private.get('prepared_manifest_sha256') == (None if prepared is None else prepared['private_manifest_sha256'])
            and isinstance(private.get('plans'), list) and len(private['plans']) == len(created),
            f'The private record of {plan_set} does not bind this index, its not-planned record and roots manifest.')
    checked = 0
    for entry, stored in zip(created, private['plans']):
        name = entry['plan_id']
        paths = run_paths(ctx, roots, plan_set, name)
        require(entry['plan'] == f'{RESULTS}/{ARM_FOLDER[plan_set]}/plans/{name}_plan.json' and
                entry['freeze'] == f'{RESULTS}/{ARM_FOLDER[plan_set]}/plans/{name}_freeze.json',
                f'{name}: plan file names differ from the convention.')
        plan_path, freeze_path, manifest_path = Path(paths['plan']), Path(paths['freeze']), Path(paths['manifest'])
        require(sha256_file(plan_path) == entry['plan_sha256'] and sha256_file(freeze_path) == entry['freeze_sha256']
                and sha256_file(manifest_path) == entry['harness_input_manifest_sha256'],
                f'{name}: a file differs from the plan index.')
        plan = ctx.harness['validate_plan'](read_json(plan_path))
        ctx.harness['verify_freeze'](freeze_path, plan_path, manifest_path)
        require(plan['revision']['plan_id'] == name and plan['revision']['run_settings'] == entry['run_settings'],
                f'{name}: the run settings of the plan differ from the index.')
        manifest = read_json(manifest_path)
        require(set(manifest) == {item['id'] for item in plan['inputs']}, f'{name}: manifest identifiers.')
        for item in plan['inputs']:
            require([sha256_file(manifest[item['id']][key]) for key in ('image', 'mask')] ==
                    [item['image_sha256'], item['mask_sha256']], f'{item["id"]}: an input file differs from the plan.')
        require(len(ctx.harness['planned_slots'](plan, entry['engine'])) == entry['planned_slots'],
                f'{name}: planned slots differ from the index.')
        command = harness_command(roots, plan_set, {'settings': entry['run_settings']}, paths)
        require(stored == private_entry(entry, paths, command),
                f'{name}: the private record (paths or harness command) differs from the plan index.')
        checked += 1
    return {'summary': {'plan_set': plan_set, 'verified_plans': checked, 'index_sha256': index_sha256,
                        'private_record_sha256': private_sha256}}


# ---------------------------------------------------------------------------------------------
# Study mode (command line) and the shared E2 helpers: committed code, readings binding, host processes, E2 code
# freeze and D6 prerequisites (standard library only; read-only git with GIT_OPTIONAL_LOCKS=0, never a fetch)
# ---------------------------------------------------------------------------------------------

LAUNCHER = 'scripts/revision_2026_12/run_e2.py'
E2_GATE_NAMES = ('E2_REQUIRED_FILES', 'E2_ANALYSIS_PATTERN', 'E2_FILE_PATTERN')
CROP_PREFLIGHT_SCHEMA = 'radaccord-revision-e2-preparation-preflight-1'
REVISION_PREFLIGHT_SCHEMA = 'radaccord-revision-preflight-1'
PREPARATION_FOLDERS = ('E2c', 'E2d', 'E2e')
# The preflight records a prepared plan set needs at least one of (passed, study mode): the step that wrote its manifest.
ARM_PREFLIGHT = {'E2c': re.compile(r'E2c/prepare_preflight(?:_attempt[0-9]+)?\.json'),
                 'E2d': re.compile(r'E2d/prepare_preflight(?:_attempt[0-9]+)?\.json'),
                 'E2e_hippocampus': re.compile(r'E2e/hippocampus_preflight_[0-9]{8}T[0-9]{12}Z\.json'),
                 'E2e_prostate': re.compile(r'E2e/prostate_prepare_preflight_[0-9]{8}T[0-9]{12}Z\.json')}
# E2-P output (predict_states.py): a plan written after it would have no prediction.
PREDICTIONS = f'{RESULTS}/E2P/predictions.json'
PUSHED_REF = 'refs/remotes/github/revision-2026-12'
GIT_SECONDS = 120
# E2_FILE_PATTERN of the preparers' gate (unchanged by the contract); used only where the gate cannot be read from them.
E2_FILE_PATTERN_DEFAULT = r'scripts/revision_2026_12/(?:analysis/)?(?:selftest_)?(?:e2|run_e2|predict_states)[A-Za-z0-9_.-]*'
RETRY_NAME = re.compile(r'technical_retry_([1-9][0-9]*)')
# Section 4 as amended by D6 and D7: E5, E6b, E3 and E4 have their run records before E2 (the schema each launcher
# writes), then the E2 plan sets in this order; an order exception may name any item.
D6_ITEMS = ('E5', 'E6b', 'E3', 'E4')
RUN_RECORD_SCHEMAS = {'E5': 'radaccord-revision-run-record-1', 'E6b': 'radaccord-revision-run-record-1',
                      'E3': 'radaccord-revision-run-record-2', 'E4': 'radaccord-revision-run-record-1'}
ORDER = ('E5', 'E6b', 'E3', 'E4', 'E2d', 'E2e_hippocampus', 'E2e_prostate', 'E2a', 'E2b', 'E2c', 'E2c_full')
# Command-line markers of revision launchers, harnesses and workers (moved unchanged from run_e2.py).
REVISION_PROCESS_MARKERS = ('revision_2026_12', 'run_operational_benchmark.py', 'run_native_study.py',
                            'run_sampling_study.py', 'reproduce_mirp_nifti_regression.py', 'prepare_clinical_crops.py')


def module_literals(path, names):
    """Literal module-level assignments of another script, read from its syntax tree (not imported); None if the file
    cannot be read or does not define each name exactly once as a literal."""
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    except (OSError, SyntaxError, ValueError):
        return None
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in names:
            if node.targets[0].id in values:
                return None
            try:
                values[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError, RecursionError):
                return None
    return values if set(values) == set(names) else None


def launcher_code(path):
    """run_e2.E2_CODE, read from the syntax tree of the launcher (not imported): a literal list of repository-relative
    files, or tuple(f'{CODE_DIRECTORY}/{name}' for name in (...)) with CODE_DIRECTORY a literal; None otherwise."""
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    except (OSError, SyntaxError, ValueError):
        return None
    assigned = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            assigned.setdefault(node.targets[0].id, []).append(node.value)

    def literal(node):
        try:
            return ast.literal_eval(node)
        except (ValueError, TypeError, SyntaxError, RecursionError):
            return None
    if len(assigned.get('E2_CODE', [])) != 1:
        return None
    value = assigned['E2_CODE'][0]
    files = literal(value)
    if isinstance(files, (list, tuple)) and files and all(isinstance(item, str) for item in files):
        return tuple(files)
    if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == 'tuple' and
            len(value.args) == 1 and not value.keywords and isinstance(value.args[0], ast.GeneratorExp) and
            len(value.args[0].generators) == 1):
        return None
    loop, element = value.args[0].generators[0], value.args[0].elt
    names = literal(loop.iter)
    if loop.ifs or loop.is_async or not isinstance(loop.target, ast.Name) or not isinstance(names, (list, tuple)) or \
            not names or not all(isinstance(item, str) for item in names) or \
            not (isinstance(element, ast.JoinedStr) and len(element.values) == 3):
        return None
    first, middle, last = element.values
    if not (isinstance(first, ast.FormattedValue) and isinstance(first.value, ast.Name) and first.conversion == -1 and
            first.format_spec is None and isinstance(middle, ast.Constant) and middle.value == '/' and
            isinstance(last, ast.FormattedValue) and isinstance(last.value, ast.Name) and
            last.value.id == loop.target.id and last.conversion == -1 and last.format_spec is None):
        return None
    directory = assigned.get(first.value.id, [])
    directory = literal(directory[0]) if len(directory) == 1 else None
    if not isinstance(directory, str):
        return None
    return tuple(f'{directory}/{name}' for name in names)


def e2_gate(clone):
    """The committed-code gate of the two preparers (E2_REQUIRED_FILES, E2_ANALYSIS_PATTERN, E2_FILE_PATTERN), read
    from their syntax trees; None unless both define it identically."""
    gates = [module_literals(Path(clone)/relative, E2_GATE_NAMES) for relative in (E2E_PREPARER, CROP_PREPARER)]
    return gates[0] if gates[0] is not None and gates[0] == gates[1] else None


def known_readings_digests(clone=REPOSITORY):
    """The SHA-256 of the E2 readings lists (READINGS_SOURCES): this module's own list and every other list that is a
    plain literal in its file under clone (a list that cannot be read that way is left out)."""
    found = {readings_sha256()}
    for relative, name in READINGS_SOURCES:
        values = module_literals(Path(clone)/relative, (name,))
        readings = None if values is None else values[name]
        if isinstance(readings, (list, tuple)) and readings and all(isinstance(entry, dict) for entry in readings):
            try:
                found.add(readings_sha256(readings))
            except (TypeError, ValueError):
                pass
    return tuple(sorted(found))


# ------------------------------------------------------------------ git (read only, no optional locks, no fetch)

def git_bytes(clone, *arguments):
    """Standard output of one read-only git call in clone (GIT_OPTIONAL_LOCKS=0, no prompt, never a fetch); None if
    git fails or exits with another code than 0."""
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    try:
        process = subprocess.run(['git', '-C', str(clone), *arguments], capture_output=True, env=environment,
                                 timeout=GIT_SECONDS, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return process.stdout if process.returncode == 0 else None


def head_blob(clone, relative):
    """The bytes of the HEAD blob of a repository file; None if HEAD does not hold it as a file."""
    items = [item for item in (git_bytes(clone, 'ls-tree', '-z', 'HEAD', '--', relative) or b'').split(b'\0') if item]
    if len(items) != 1:
        return None
    meta, _, name = items[0].partition(b'\t')
    fields = meta.split()
    if name != relative.encode('utf-8') or len(fields) != 3 or fields[1] != b'blob':
        return None
    return git_bytes(clone, 'cat-file', 'blob', fields[2].decode('ascii', 'replace'))


def committed_text(clone, relative):
    """The UTF-8 text of the HEAD blob of a repository file; None unless HEAD holds the file and the working file
    equals that blob byte for byte."""
    blob = head_blob(clone, relative)
    try:
        working = (Path(clone)/relative).read_bytes()
    except OSError:
        return None
    if blob is None or working != blob:
        return None
    try:
        return blob.decode('utf-8')
    except UnicodeDecodeError:
        return None


def pushed(clone, relative):
    """True if the last commit that touched the file (reachable from HEAD) is an ancestor of
    refs/remotes/github/revision-2026-12 (git merge-base --is-ancestor; as last fetched or pushed, no fetch)."""
    commit = (git_bytes(clone, 'log', '-1', '--format=%H', 'HEAD', '--', relative) or b'').decode('ascii', 'replace')
    commit = commit.strip()
    if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', commit):
        return False
    return git_bytes(clone, 'merge-base', '--is-ancestor', commit, PUSHED_REF) is not None


# ------------------------------------------------------------------ DEVIATIONS.md entries named on the command line

def parse_utc(value):
    """An aware UTC time from an ISO 8601 text (a final Z or an offset; a time without one is read as UTC) or from a
    datetime; None if unreadable."""
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, str) and value.strip():
        text = value.strip()
        try:
            moment = datetime.fromisoformat(text[:-1]+'+00:00' if text.endswith(('Z', 'z')) else text)
        except ValueError:
            return None
    else:
        return None
    return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment.astimezone(timezone.utc)


def cited_deviation(clone, identifier, *, after_utc=None, must_name=(), must_list_sha256=(), readings_digests=()):
    """A DEVIATIONS.md entry named on a command line (--deviation, --order-exception). The identifier has the form
    D<k>; the committed DEVIATIONS.md (working file equal to HEAD) holds exactly one '### D<k>:' entry with it, whose
    one '- UTC time:' line is later than after_utc; the entry contains every string of must_name and every SHA-256 of
    must_list_sha256, and none of readings_digests. Returns {'id', 'heading', 'utc', 'entry_sha256', 'file_sha256'}
    (heading: the heading line without its '### '); raises PlanError otherwise."""
    require(isinstance(identifier, str) and DEVIATION_ID.fullmatch(identifier) is not None,
            f'{identifier!r} is not a DEVIATIONS.md entry of the form D<k>.')
    text = committed_text(clone, DEVIATIONS_FILE)
    require(text is not None, f'{DEVIATIONS_FILE} must be committed, with the working file equal to HEAD, before '
                              f'{identifier} can be cited.')
    block = deviation_block(text, identifier)
    require(block is not None, f'{identifier} must be exactly one entry of the committed {DEVIATIONS_FILE}.')
    times = re.findall(r'^- UTC time: *(\S+) *$', block, re.MULTILINE)
    moment = parse_utc(times[0]) if len(times) == 1 else None
    require(moment is not None, f'{identifier} must give exactly one readable "- UTC time:" line.')
    if after_utc is not None:
        reference = parse_utc(after_utc)
        require(reference is not None, f'{identifier}: the reference time {after_utc!r} cannot be read.')
        require(moment > reference, f'{identifier} is dated {times[0]}, not after {reference.isoformat()} (the newest '
                                    'earlier record it must follow).')
    missing = [value for value in must_name if value not in block]
    require(not missing, f'{identifier} does not name {", ".join(missing)}.')
    unlisted = [value for value in must_list_sha256 if value not in block]
    require(not unlisted, f'{identifier} does not list the SHA-256 {", ".join(unlisted)}.')
    readings = [value for value in readings_digests if value and value in block]
    require(not readings, f'{identifier} records the SHA-256 of a readings list ({", ".join(readings)}); a readings '
                          'amendment cannot be cited here.')
    return {'id': identifier, 'heading': block.splitlines()[0][len('### '):], 'utc': times[0],
            'entry_sha256': sha256_text(block), 'file_sha256': sha256_text(text)}


# ------------------------------------------------------------------ E2 code freeze (contract item 4)

def preparation_preflights(clone):
    """Passed study-mode preflight records of the E2 preparers in results/revision_2026_12/{E2c,E2d,E2e}: [{'file'
    (repository-relative), 'sha256', 'utc' (checked_utc), 'files' (the code SHA-256 values it binds)}]."""
    found = []
    for folder in PREPARATION_FOLDERS:
        base = Path(clone)/RESULTS/folder
        for path in sorted(base.glob('*.json')) if base.is_dir() else []:
            document, digest = read_document(path)
            if not isinstance(document, dict) or document.get('passed') is not True or document.get('mode') != 'study':
                continue
            if document.get('schema') == CROP_PREFLIGHT_SCHEMA and folder in ('E2c', 'E2d'):
                code = ((document.get('revision_preflight') or {}).get('checks') or {}).get('code_files_sha256')
            elif document.get('schema') == REVISION_PREFLIGHT_SCHEMA and folder == 'E2e' and \
                    document.get('experiment') == 'E2e':
                code = document.get('code_files_sha256')
            else:
                continue
            require(isinstance(code, dict) and code, f'{RESULTS}/{folder}/{path.name}: a passed preparation preflight '
                                                     'record without the code SHA-256 values.')
            found.append({'file': f'{RESULTS}/{folder}/{path.name}', 'sha256': digest,
                          'utc': document.get('checked_utc'), 'files': code})
    return found


def reference_records(clone):
    """The earlier passed E2 records that bind the SHA-256 of the E2 files (contract item 4): passed study-mode
    preparation preflights; plan indexes with a passed study gate (study_gate.e2_files_sha256); predictions.json
    (code.e2_files_sha256); run metadata of the E2 launcher (e2_files_sha256) in <arm>/<set>_run/ and
    <arm>/<set>_technical_retry_<n>/run/. [{'kind', 'file', 'sha256', 'utc', 'files'}]."""
    clone = Path(clone)
    found = [{'kind': 'preparation_preflight', **record} for record in preparation_preflights(clone)]

    def bound(relative, files, what):
        require(isinstance(files, dict) and files and all(isinstance(key, str) for key in files),
                f'{relative} is a passed E2 record without {what}.')
        return files
    for plan_set in PLAN_SETS:
        relative = f'{RESULTS}/{ARM_FOLDER[plan_set]}/plans/{plan_set}_plan_index.json'
        if (clone/relative).is_file():
            document, digest = read_document(clone/relative)
            gate = document.get('study_gate') if isinstance(document, dict) else None
            if isinstance(gate, dict) and gate.get('passed') is True:
                found.append({'kind': 'plan_index', 'file': relative, 'sha256': digest, 'utc': document.get('created_utc'),
                              'files': bound(relative, gate.get('e2_files_sha256'), 'study_gate.e2_files_sha256')})
    if (clone/PREDICTIONS).is_file():
        document, digest = read_document(clone/PREDICTIONS)
        code = document.get('code') if isinstance(document, dict) else None
        found.append({'kind': 'predictions', 'file': PREDICTIONS, 'sha256': digest,
                      'utc': document.get('created_utc') if isinstance(document, dict) else None,
                      'files': bound(PREDICTIONS, code.get('e2_files_sha256') if isinstance(code, dict) else None,
                                     'code.e2_files_sha256')})
    for plan_set in PLAN_SETS:
        arm = clone/RESULTS/ARM_FOLDER[plan_set]
        folders = [arm/f'{plan_set}_run']
        if arm.is_dir():
            folders += sorted(path/'run' for path in arm.iterdir() if path.is_dir() and path.name.startswith(
                f'{plan_set}_technical_retry_') and RETRY_NAME.fullmatch(path.name[len(plan_set)+1:]))
        for folder in folders:
            path = folder/'run_metadata.json'
            if path.is_file():
                relative = path.relative_to(clone).as_posix()
                document, digest = read_document(path)
                found.append({'kind': 'run_metadata', 'file': relative, 'sha256': digest,
                              'utc': document.get('recorded_before_first_worker_utc') if isinstance(document, dict)
                              else None,
                              'files': bound(relative, document.get('e2_files_sha256') if isinstance(document, dict)
                                             else None, 'e2_files_sha256')})
    return found


def e2_freeze_state(clone, current, deviations=(), *, readings_digests=None, gate=None):
    """E2-PR01 (contract item 4): the current E2 files (current: {repository file: SHA-256}) against every earlier
    passed E2 record of reference_records(). A file differs if a record binds another SHA-256 for it (a file added or
    removed since included). Every entry named in deviations must pass cited_deviation: it names E2, lists the current
    SHA-256 of each changed file it covers (a removed file: its name), is dated after every record that binds another
    SHA-256 of those files, and is no readings amendment (none of the readings SHA-256 values, no readings title, no
    reading line); it must cover a changed file, and together the entries must cover every changed file. Returns
    {'records': [{'file', 'sha256', 'kind', 'utc', 'e2_files_differing'}], 'differing': {file: current SHA-256 or
    None}, 'covered_by': {file: [D<k>]}, 'deviations': [{'id', 'heading', 'utc', 'entry_sha256', 'file_sha256'}],
    'problems': [text], 'passed': bool}; passed only if nothing differs or every difference is covered, with no
    problem. gate: the preparers' gate (read from clone when None)."""
    clone = Path(clone)
    gate = gate if gate is not None else e2_gate(clone)
    required = set(gate['E2_REQUIRED_FILES']) if gate else set()
    pattern = gate['E2_FILE_PATTERN'] if gate else E2_FILE_PATTERN_DEFAULT
    current = {path: value for path, value in dict(current or {}).items() if isinstance(path, str)}

    def e2_file(path):
        return path in required or path in current or re.fullmatch(pattern, path) is not None
    records, earlier = [], {}
    for item in reference_records(clone):
        theirs = {path: value for path, value in item['files'].items() if e2_file(path)}
        differing = sorted(path for path in set(theirs) | set(current) if theirs.get(path) != current.get(path))
        records.append({'file': item['file'], 'sha256': item['sha256'], 'kind': item['kind'], 'utc': item['utc'],
                        'e2_files_differing': differing})
        for path in differing:
            earlier.setdefault(path, []).append(parse_utc(item['utc']))
    differing = {path: current.get(path) for path in sorted(earlier)}
    covered_by = {path: [] for path in differing}
    digests = tuple(readings_digests) if readings_digests is not None else known_readings_digests(clone)
    names = list(deviations or ())
    cited, problems = [], []
    if names and not differing:
        problems.append('--deviation applies only when an E2 file differs from an earlier passed E2 record')
    for position, identifier in enumerate(names):
        if identifier in names[:position]:
            problems.append(f'{identifier} is named twice')
            continue
        try:
            first = cited_deviation(clone, identifier, readings_digests=digests)
        except PlanError as error:
            problems.append(str(error))
            continue
        if not differing:
            continue
        block = deviation_block(committed_text(clone, DEVIATIONS_FILE) or '', identifier) or ''
        if any(title in first['heading'] for title in READINGS_TITLES) or READING_LINE.search(block):
            problems.append(f'{identifier} is a readings amendment; it cannot cover a change of the E2 code')
            continue
        covers = [path for path, value in differing.items()
                  if (value is not None and value in block) or (value is None and path in block)]
        if not covers:
            problems.append(f'{identifier} lists the current SHA-256 of no changed E2 file')
            continue
        moments = [moment for path in covers for moment in earlier[path]]
        if any(moment is None for moment in moments):
            problems.append(f'{identifier}: an earlier record that binds another SHA-256 of {", ".join(covers)} has no '
                            'readable time, so no entry can be shown to follow it')
            continue
        try:
            record = cited_deviation(clone, identifier, after_utc=max(moments), must_name=('E2',),
                                     must_list_sha256=[differing[path] for path in covers if differing[path]],
                                     readings_digests=digests)
        except PlanError as error:
            problems.append(str(error))
            continue
        cited.append(record)
        for path in covers:
            covered_by[path].append(identifier)
    uncovered = [path for path, entries in covered_by.items() if not entries]
    return {'records': records, 'differing': differing, 'covered_by': covered_by, 'deviations': cited,
            'problems': problems, 'passed': not problems and not uncovered}


# ------------------------------------------------------------------ D6 prerequisites (contract item 5)

def run_record_problems(path, relative, item):
    """(SHA-256, problems) of one run record of a D6 item: a JSON object with the schema its launcher writes, this
    protocol and the item as experiment; E6b also in study mode and started."""
    try:
        document, digest = read_document(path)
    except (OSError, PlanError):
        return None, [f'{relative} cannot be read as JSON']
    if not isinstance(document, dict):
        return digest, [f'{relative} is not a JSON object']
    problems = []
    if document.get('schema') != RUN_RECORD_SCHEMAS[item]:
        problems.append(f'{relative}: schema {document.get("schema")!r}, not {RUN_RECORD_SCHEMAS[item]}')
    if document.get('protocol_id') != PROTOCOL_ID:
        problems.append(f'{relative}: protocol_id {document.get("protocol_id")!r}, not {PROTOCOL_ID}')
    if document.get('experiment') != item:
        problems.append(f'{relative}: experiment {document.get("experiment")!r}, not {item}')
    if item == 'E6b' and (document.get('mode') != 'study' or document.get('started') is not True):
        problems.append(f'{relative}: mode {document.get("mode")!r} and started {document.get("started")!r}, not a '
                        'started study-mode run')
    return digest, problems


def retry_folders(clone, item):
    """(repository-relative run-record file, path) of every technical-retry folder of a D6 item, and the names of
    folders that look like retry folders without the canonical name. E5 and E4: <item>/technical_retry_<n>/; E6b:
    E6b_technical_retry_<n>/ beside E6b/; E3: none (one run record covers the first attempt and its retries)."""
    if item == 'E3':
        return [], []
    base = Path(clone)/RESULTS
    parent, prefix = (base, 'E6b_technical_retry_') if item == 'E6b' else (base/item, 'technical_retry_')
    found, odd = [], []
    for path in sorted(parent.iterdir()) if parent.is_dir() else []:
        if not path.name.startswith(prefix):
            continue
        name = path.name[len(prefix)-len('technical_retry_'):]
        if path.is_dir() and RETRY_NAME.fullmatch(name):
            found.append((path.relative_to(Path(clone)).as_posix()+'/run_record.json', path/'run_record.json'))
        else:
            odd.append(path.relative_to(Path(clone)).as_posix())
    return found, odd


def d6_prerequisites(clone):
    """Section 4 as amended by D6 and D7 (contract item 5): the run records of E5, E6b, E3 and E4 under
    results/revision_2026_12/ (E5, E4: also every <item>/technical_retry_<n>/run_record.json; E6b: also every
    E6b_technical_retry_<n>/run_record.json; E3: one record). {item: {'file', 'sha256', 'status', 'problems'}}: status
    'run_record' when the record and every retry record exist without a problem, otherwise 'missing' (a consumer that
    applies an order exception records 'exception' itself)."""
    result = {}
    for item in D6_ITEMS:
        relative = f'{RESULTS}/{item}/run_record.json'
        path = Path(clone)/relative
        digest, problems = (None, [f'{relative} is missing']) if not path.is_file() else \
            run_record_problems(path, relative, item)
        retries, odd = retry_folders(clone, item)
        for retry_relative, retry_path in retries:
            if retry_path.is_file():
                problems += run_record_problems(retry_path, retry_relative, item)[1]
            else:
                problems.append(f'{retry_relative} is missing (a technical retry without its run record)')
        problems += [f'{name}: a technical-retry folder without the canonical name' for name in odd]
        result[item] = {'file': relative, 'sha256': digest,
                        'status': 'run_record' if path.is_file() and not problems else 'missing', 'problems': problems}
    return result


# ------------------------------------------------------------------ host processes (moved unchanged from run_e2.py)

def python_processes():
    """[{pid, parent, command}] of every Python process on the host (process snapshot and
    ProcessCommandLineInformation); None if the listing is unavailable."""
    if sys.platform != 'win32':
        return None
    try:
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        ntdll = ctypes.WinDLL('ntdll')

        class Entry(ctypes.Structure):
            _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ProcessID', wintypes.DWORD),
                        ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', wintypes.DWORD),
                        ('cntThreads', wintypes.DWORD), ('th32ParentProcessID', wintypes.DWORD),
                        ('pcPriClassBase', ctypes.c_long), ('dwFlags', wintypes.DWORD),
                        ('szExeFile', ctypes.c_wchar*260)]

        class UnicodeString(ctypes.Structure):
            _fields_ = [('Length', wintypes.USHORT), ('MaximumLength', wintypes.USHORT), ('Buffer', ctypes.c_void_p)]

        kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
        kernel.Process32FirstW.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
        kernel.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        ntdll.NtQueryInformationProcess.restype = ctypes.c_long
        ntdll.NtQueryInformationProcess.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.ULONG,
                                                    ctypes.POINTER(wintypes.ULONG))
        snapshot = kernel.CreateToolhelp32Snapshot(0x2, 0)
        if not snapshot or snapshot == wintypes.HANDLE(-1).value:
            return None
        entries = []
        try:
            entry = Entry()
            entry.dwSize = ctypes.sizeof(Entry)
            found = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
            while found:
                entries.append((entry.th32ProcessID, entry.th32ParentProcessID, entry.szExeFile))
                found = kernel.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            kernel.CloseHandle(snapshot)
        processes = []
        for pid, parent, name in entries:
            if not name.lower().startswith('python'):
                continue
            command = None
            handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if handle:
                try:
                    size = wintypes.ULONG(0)
                    ntdll.NtQueryInformationProcess(handle, 60, None, 0, ctypes.byref(size))
                    if size.value:
                        buffer = ctypes.create_string_buffer(size.value)
                        if ntdll.NtQueryInformationProcess(handle, 60, buffer, size, ctypes.byref(size)) == 0:
                            text = UnicodeString.from_buffer(buffer)
                            command = ctypes.wstring_at(text.Buffer, text.Length//2) if text.Buffer else ''
                finally:
                    kernel.CloseHandle(handle)
            processes.append({'pid': int(pid), 'parent': int(parent), 'command': command})
        return processes
    except (OSError, AttributeError, ValueError):
        return None


def script_name(command):
    """The name of the first .py file on a command line (path-free), or 'python'."""
    for token in re.findall(r'"[^"]*"|\S+', command or ''):
        token = token.strip('"')
        if token.lower().endswith('.py'):
            return re.split(r'[\\/]', token)[-1]
    return 'python'


def own_tree(processes, own):
    """This process, its descendants and the interpreter redirectors it was started through (ancestors with the
    same command line)."""
    by_pid = {item['pid']: item for item in processes}
    children = {}
    for item in processes:
        children.setdefault(item['parent'], []).append(item['pid'])
    excluded, stack = set(), [own]
    while stack:
        pid = stack.pop()
        if pid not in excluded:
            excluded.add(pid)
            stack += children.get(pid, [])
    command, parent, seen = (by_pid.get(own) or {}).get('command'), (by_pid.get(own) or {}).get('parent'), set()
    while command is not None and parent in by_pid and parent not in seen and by_pid[parent]['command'] == command:
        seen.add(parent)
        excluded.add(parent)
        parent = by_pid[parent]['parent']
    return excluded


def other_revision_processes(listing=None, own_pid=None, markers=REVISION_PROCESS_MARKERS):
    """Revision launchers, harnesses and workers on the host outside this process tree; None if the listing is
    unavailable. A process whose command line cannot be read counts as a revision process (stricter reading). Each is
    given path-free as {'pid', 'name', 'reason', 'script'}: name (and script, its earlier key) is the first .py file
    of its command line or 'command line not readable'; reason is revision_marker or command_line_not_readable."""
    processes = python_processes() if listing is None else listing
    if processes is None:
        return None
    excluded = own_tree(processes, os.getpid() if own_pid is None else own_pid)
    others = []
    for item in processes:
        if item['pid'] in excluded:
            continue
        text = (item['command'] or '').lower()
        if item['command'] is None or any(marker.lower() in text for marker in markers):
            name = script_name(item['command']) if item['command'] is not None else 'command line not readable'
            others.append({'pid': item['pid'], 'name': name,
                           'reason': 'revision_marker' if item['command'] is not None else 'command_line_not_readable',
                           'script': name})
    return others


def host_processes_rule(listing=None, own_pid=None):
    """E2-PR07: no study-mode plan generation starts while another revision launcher, harness or worker runs on the
    host (a process whose command line cannot be read counts as one). Returns the path-free record {'count',
    'processes'}; raises PlanError if any is found or the listing is unavailable."""
    found = other_revision_processes(listing, own_pid)
    require(found is not None, 'Study gate: the host process listing is unavailable, so it cannot be shown that no '
                               'other revision launcher, harness or worker runs (E2-PR07).')
    record = {'count': len(found), 'processes': [{key: item[key] for key in ('pid', 'name', 'reason')} for item in found]}
    require(not found, f'Study gate: {len(found)} other revision process(es) run on the host ('
                       + ', '.join(f'{item["name"]} (pid {item["pid"]})' for item in found)
                       + '); no plan generation starts while another revision launcher, harness or worker runs '
                         '(E2-PR07).')
    return record


# ------------------------------------------------------------------ the study gate

def study_gate(roots_path, plan_set, deviations=(), clone=REPOSITORY, run_preflight=None, *, mode='write', host=None,
               listing=None, own_pid=None):
    """Study mode (command line), E2_PREPARATION_READINGS E2-PR01 and E2-PR07. mode 'write' or 'dry_run' first
    requires, before any private file is read, that no other revision launcher, harness or worker runs on the host
    (host: the record of host_processes_rule() if main() took it already; listing and own_pid for tests) and that
    results/revision_2026_12/E2P/predictions.json does not exist. Then: preflight() of preflight.py (freeze, roots
    manifest, tag and timestamp files, checker files, committed code) with every file of the preparers' gate
    E2_REQUIRED_FILES (identical in both preparers) required; the gate itself (launcher list included, no untracked E2
    file, an analysis script committed); the committed DEVIATIONS.md (working file equal to HEAD) holds one entry with
    the SHA-256 of E2_PREPARATION_READINGS and every reading line verbatim (amendment_recorded); the committed
    CLARIFICATIONS.md records that SHA-256 inside its section E2_SECTION_HEADING (clarification_section); at least one
    passed study-mode preparation preflight record exists (a prepared set: one of its own preparation); and every E2
    file equals every earlier passed E2 record unless the entries named in deviations cover each difference
    (e2_freeze_state). Returns the path-free record written into the plan index; raises PlanError otherwise."""
    require(mode in ('write', 'dry_run', 'verify'), f'Unknown study-gate mode {mode!r}.')
    require(plan_set in PLAN_SETS, f'Unknown plan set {plan_set}.')
    clone = Path(clone).resolve()
    if mode != 'verify':
        if host is None:
            host = host_processes_rule(listing, own_pid)
        require(not (clone/PREDICTIONS).exists(),
                f'Study gate: {PREDICTIONS} exists, so E2-P has run and a plan written now would have no prediction; '
                'plan generation is refused (E2-PR01).')
    gate = e2_gate(clone)
    require(gate is not None, 'The two E2 preparers do not define the same committed-code gate (E2_REQUIRED_FILES).')
    required = tuple(gate['E2_REQUIRED_FILES'])
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    if run_preflight is None:
        if str(HERE) not in sys.path:
            sys.path.insert(0, str(HERE))
        import preflight as revision_preflight
        run_preflight = revision_preflight.preflight
    try:
        checked, public, _ = run_preflight(Path(roots_path), 'E2-plans', [], [clone/relative for relative in required])
    except Exception as error:
        checked, public = False, {'error_type': type(error).__name__}
    public = public if isinstance(public, dict) else {}
    tracked = public.get('code_files_sha256') if isinstance(public.get('code_files_sha256'), dict) else {}
    untracked = [str(path) for path in public.get('untracked_files_not_part_of_this_run') or []]
    launcher = launcher_code(clone/LAUNCHER)
    rule = {'reading': 'E2-PR01', 'required_files': list(required),
            'required_files_not_committed': sorted(set(required)-set(tracked)),
            'analysis_scripts_committed': sorted(path for path in tracked if re.fullmatch(gate['E2_ANALYSIS_PATTERN'], path)),
            'e2_files_not_committed': sorted(path for path in untracked if re.fullmatch(gate['E2_FILE_PATTERN'], path)),
            'launcher_code_files': None if launcher is None else list(launcher),
            'launcher_code_files_not_required': None if launcher is None else sorted(set(launcher)-set(required))}
    rule['passed'] = (not rule['required_files_not_committed'] and bool(rule['analysis_scripts_committed']) and
                      not rule['e2_files_not_committed'] and launcher is not None and
                      not rule['launcher_code_files_not_required'])
    # Binding (E2-PR01): the HEAD blobs of DEVIATIONS.md and CLARIFICATIONS.md, each equal to its working file.
    digest = readings_sha256()
    deviations_text = committed_text(clone, DEVIATIONS_FILE)
    clarifications_text = committed_text(clone, CLARIFICATIONS_FILE)
    section = clarification_section(clarifications_text)
    readings = {'sha256': digest, 'entries': [entry['id'] for entry in E2_PREPARATION_READINGS],
                'file': DEVIATIONS_FILE, 'committed': deviations_text is not None,
                'file_sha256': None if deviations_text is None else sha256_text(deviations_text),
                'recorded_in': None if deviations_text is None else
                amendment_recorded(deviations_text, E2_PREPARATION_READINGS, digest),
                'clarifications': {'file': CLARIFICATIONS_FILE, 'section': E2_SECTION_HEADING[len('## '):],
                                   'committed': clarifications_text is not None,
                                   'file_sha256': None if clarifications_text is None else sha256_text(clarifications_text),
                                   'section_found': section is not None,
                                   'records_sha256': section is not None and digest in section}}
    readings['passed'] = readings['recorded_in'] is not None and readings['clarifications']['records_sha256']
    # The E2 files now (HEAD; the working tree equals it when the revision preflight passes) against every earlier
    # passed E2 record.
    current = {path: value for path, value in sorted(tracked.items())
               if path in required or re.fullmatch(gate['E2_FILE_PATTERN'], path)}
    freeze = e2_freeze_state(clone, current, deviations, gate=gate)
    preflights = [{key: record[key] for key in ('file', 'sha256', 'utc', 'e2_files_differing')}
                  for record in freeze['records'] if record['kind'] == 'preparation_preflight']
    arm_record = bool(preflights) and (plan_set not in ARM_PREFLIGHT or any(
        ARM_PREFLIGHT[plan_set].fullmatch(record['file'][len(RESULTS)+1:]) for record in preflights))
    problems = []
    if not checked:
        failed = sorted(name for name, value in (public.get('checks') or {}).items() if not value)
        problems.append(f'the revision preflight failed ({", ".join(failed) or public.get("error_type") or "no record"})')
    if not rule['passed']:
        problems.append('the E2 code is not committed as E2-PR01 requires (required not committed: '
                        f'{rule["required_files_not_committed"]}; untracked E2 files: {rule["e2_files_not_committed"]}; '
                        f'analysis scripts: {rule["analysis_scripts_committed"]}; launcher files outside the gate: '
                        f'{rule["launcher_code_files_not_required"]})')
    if deviations_text is None:
        problems.append(f'{DEVIATIONS_FILE} is not committed with its working file equal to HEAD')
    elif readings['recorded_in'] is None:
        problems.append(f'the committed {DEVIATIONS_FILE} holds no single entry with the SHA-256 {digest} of the E2 '
                        'preparation readings and every reading line verbatim; print the entry with --print-amendment, '
                        'append it, commit and push it')
    if clarifications_text is None:
        problems.append(f'{CLARIFICATIONS_FILE} is not committed with its working file equal to HEAD')
    elif not readings['clarifications']['records_sha256']:
        problems.append(f'the committed {CLARIFICATIONS_FILE} does not record the SHA-256 {digest} inside its one '
                        f'section "{E2_SECTION_HEADING[len("## "):]}"; print the block with --print-clarification')
    if not arm_record:
        problems.append(f'no passed study-mode preparation preflight record of {plan_set} exists' if plan_set in
                        ARM_PREFLIGHT else 'no passed study-mode preparation preflight record exists; every plan set, '
                                           'prepared or not, requires one (E2-PR01)')
    problems += freeze['problems']
    uncovered = [path for path, entries in freeze['covered_by'].items() if not entries]
    if uncovered:
        problems.append('the E2 code differs from an earlier passed E2 record ('
                        + '; '.join(f'{record["file"]}: {record["e2_files_differing"]}' for record in freeze['records']
                                    if record['e2_files_differing'])
                        + f'); not covered: {uncovered}; a change after the first E2 preparation is a deviation: name '
                          'its entries with --deviation')
    require(not problems, 'Study gate: '+'; '.join(problems)+'.')
    record = {'reading': 'E2_PREPARATION_READINGS E2-PR01 and E2-PR07 (Sections 1.4, 0.4, 4, 14; 1.5 items 2 and 7)',
              'mode': mode, 'host_processes': host,
              'predictions_absent': None if mode == 'verify' else True,
              'revision_preflight': {'passed': True, 'code_commit': public.get('code_commit'),
                                     'checked_utc': public.get('checked_utc'), 'checks': public.get('checks')},
              'e2_code_rule': rule, 'preparation_readings': readings, 'e2_files_sha256': current,
              'preparation_preflight_records': preflights,
              'e2_freeze': {key: freeze[key] for key in ('records', 'differing', 'covered_by', 'passed')},
              'code_differs_from_earlier_records': bool(freeze['differing']), 'deviations': freeze['deviations'],
              'passed': True}
    public_text(record)
    return record


def check_study_index(plan_set, verified, clone=REPOSITORY):
    """--verify (command line) and the launcher: the plan index under clone is the verified one and was written
    through a passed study gate with the current E2 preparation readings."""
    require(plan_set in PLAN_SETS, f'Unknown plan set {plan_set}.')
    path = Path(clone)/RESULTS/ARM_FOLDER[plan_set]/'plans'/f'{plan_set}_plan_index.json'
    require(path.is_file(), f'The plan index of {plan_set} is missing.')
    index, digest = read_document(path)
    recorded = index.get('study_gate') if isinstance(index, dict) else None
    require(digest == verified['summary']['index_sha256'] and isinstance(recorded, dict) and
            recorded.get('passed') is True and (recorded.get('preparation_readings') or {}).get('sha256') ==
            readings_sha256(), f'The plan index of {plan_set} was not written through the study gate with the current '
                               'E2 preparation readings.')


def main(argv=None):
    # Section 1.2: isolated mode, no __pycache__ and UTF-8 mode, checked before anything is read.
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode,
            'Run with python -I -B -X utf8.')
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--roots', type=Path)
    parser.add_argument('--plan-set', choices=PLAN_SETS)
    parser.add_argument('--deviation', action='append', default=[], metavar='D<k>',
                        help='(repeatable) a committed DEVIATIONS.md entry that covers E2 files changed since an earlier '
                             'passed E2 record')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--dry-run', action='store_true', help='run every check and write nothing')
    mode.add_argument('--verify', action='store_true', help='verify a written plan set before its first worker')
    mode.add_argument('--print-amendment', action='store_true',
                      help='print the DEVIATIONS.md entry that records E2_PREPARATION_READINGS; nothing else runs')
    mode.add_argument('--print-clarification', action='store_true',
                      help='print the block of the E2 section of CLARIFICATIONS.md for the preparation readings; '
                           'nothing else runs')
    args = parser.parse_args(argv)
    if args.print_amendment or args.print_clarification:
        if args.roots is not None or args.plan_set is not None or args.deviation:
            parser.error('--print-amendment and --print-clarification take no other option')
        text = (REPOSITORY/DEVIATIONS_FILE).read_text(encoding='utf-8')
        print(amendment_entry(text) if args.print_amendment else clarification_block(text), end='', flush=True)
        return
    if args.roots is None or args.plan_set is None:
        parser.error('--roots and --plan-set are required')
    mode = 'verify' if args.verify else 'dry_run' if args.dry_run else 'write'
    # E2-PR07: writing and --dry-run refuse before any private file (the roots manifest included) is read.
    host = None if mode == 'verify' else host_processes_rule()
    clone = Path(json.loads(args.roots.read_text(encoding='utf-8'))['roots']['CLONE']).resolve()
    require(clone == REPOSITORY, 'The roots manifest names another repository.')
    study = study_gate(args.roots, args.plan_set, args.deviation, mode=mode, host=host)
    if args.verify:
        result = verify_plan_set(args.plan_set, args.roots)
        check_study_index(args.plan_set, result)
    else:
        result = build_plan_set(args.plan_set, args.roots, write=mode == 'write', study=study)
    print(json.dumps({**result['summary'], 'study_gate_passed': study['passed']}, indent=1, sort_keys=True), flush=True)


if __name__ == '__main__':
    try:
        main()
    except PlanError as error:
        # Messages name study identifiers and repository-relative files only.
        print(json.dumps({'completed': False, 'reason': str(error)}), flush=True)
        raise SystemExit(2) from None
    except Exception as error:
        # As in the harness: no exception text, which may hold private paths.
        print(json.dumps({'completed': False, 'reason': 'unexpected_error', 'exception_type': type(error).__name__}),
              flush=True)
        raise SystemExit(2) from None
