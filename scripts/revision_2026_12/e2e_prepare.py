"""E2e preparation of the multi-label sources (REVISION_PROTOCOL.md Section 7.6): Hippocampus and Task05_Prostate.

No RadAccord checker and no native feature extractor is used. Every subcommand runs with ENV_ORACLE as
python -I -B -X utf8 (without one of these flags the script refuses before any other module is imported, so
no __pycache__ is written), requires the roots manifest to have its SHA-256 of the revision freeze, and
starts with preflight() (Sections 1.2-1.4), which runs git without optional index locks. Committed code
(Section 1.4, stricter reading, the same gate as e2_prepare_crops.py): E2 preparation is the first step of
E2, so every file of E2_REQUIRED_FILES (the two preparers, e2_plans.py, predict_states.py, run_e2.py and
analysis/e2_analysis.py, each with its self-test, preflight.py and revision_harness.py) must be tracked and
unmodified, the list must contain every file of the launcher list E2_CODE of run_e2.py, at least one tracked file
must match E2_ANALYSIS_PATTERN, no untracked file may match E2_FILE_PATTERN, and e2_prepare_crops.py must define
the identical gate. From the first E2 preparation on, a change to any E2 file is a deviation.
Pre-execution amendment (Sections 0.4 and 14): the readings this preparation applies are listed in
E2_PREPARATION_READINGS of e2_plans.py (read from its syntax tree). The committed DEVIATIONS.md must hold exactly one
entry with their SHA-256 and every reading verbatim as whole lines (the rule of e2_plans.amendment_recorded; print
the entry with e2_plans.py --print-amendment), and the committed CLARIFICATIONS.md must record the SHA-256
inside its section headed exactly "## E2 — Coverage extension (Section 7)" (E2_SECTION_HEADING, one such line);
the section runs from that line to the next line that equals "---" or starts with "## ", and later sections are
never searched. Host processes (E2-PR07): no step starts in study mode while another revision launcher, harness or
worker runs on the host, as listed by other_revision_processes() of e2_plans.py (imported lazily: standard library,
same folder; a process whose command line cannot be read counts as one, and a listing that is unavailable refuses
too). The processes found are recorded path-free (count, process id and script name) in the preflight records, and
the run is refused before any output of the step is written, like every other preflight refusal. Every preflight
record holds the power state at the start of the step, and every final or failure record the power state at its
start and end (Section 1.5 item 7; descriptive). Outputs are never overwritten. In a self-test (--selftest-root, a
folder inside REVPRIV/selftest/) the preflight, the gate, the amendment, the clarification section and the host
processes are recorded but not required to pass, every output is written under the self-test root, and only
synthetic inputs inside REVPRIV/selftest/ are accepted: every input file must resolve inside it (no link may lead
elsewhere) and a released C.5 hash is refused.

Runs, retries and deviations (Sections 0.4 and 1.5 item 2). Every run that reaches its preflight writes a
public preflight record (time-stamped name); a run that stops after it also writes a failure record. A run
whose preflight failed in study mode was not started, and its record cites no deviation entry (the entry can
be cited again). Once a run of a step has started without producing the step's outputs, a new run of that
step needs exactly one of:
  --technical-retry-of <public preflight record of the latest started run>: only after an interrupted run
      (no failure record) or a stop with reason unexpected_exception, and only with the same code SHA-256
      and the same configuration (arguments and roots manifest); the inputs are verified against their
      recorded hashes as in every run;
  --deviation D<k>: an entry of protocol/revision_2026-12/DEVIATIONS.md (self-test: --selftest-deviations,
      a synthetic file inside REVPRIV/selftest/) that is a single "### D<k>:" entry with one "- UTC time:"
      line later than the end of the run it follows and not in the future, names E2e and the step's command
      (hippocampus, prostate-download, prostate-extract, prostate-prepare) and is cited by no earlier E2e
      record. Every other stop (source, archive, dataset.json or protocol findings) allows only this.
Every record of a run carries run_attempt (first, technical_retry or deviation_rerun; its number; the run it
follows with the record names and SHA-256; the deviation entry's time and SHA-256 and the file's SHA-256).
The final records list every earlier run of the step and its final state.
Partial outputs (E2-PR07). A run that stops or is interrupted after its preflight first renames every final output
it has already written under its canonical name, and the temporary file of an output it was writing, to
"<stem>_attempt<n><suffix>" (n: its run number); its failure record lists the renames (outputs_renamed_at_stop),
and the renamed files are kept. A step has produced its outputs only once its last output exists (hippocampus and
prostate-prepare: the public preparation record; prostate-extract: the private inventory); these are never
overwritten or renamed (a stop after it renames nothing). Canonical outputs found without it (a run that ended without any record, for example after a power
loss) are refused for a first run; a technical retry or deviation rerun lists them in its preflight record
(partial_outputs_found) and, once that preflight has passed, renames them in the same way (n: the number of the
latest started run), so it writes fresh canonical names. Every preflight record lists the files kept under such
names (partial_outputs_kept) with their SHA-256. The download step names its outputs by attempt
(download_attempt<N>/, prostate_download_record[_attempt<N>].json), so a later attempt never meets them.

  hippocampus        The 24 Hippocampus volumes of Appendix C.5 (development-exposed; labelled as such in
                     every output). REVISION_PROTOCOL.md and revision_protocol.json must equal the revision
                     freeze and the C.5 table of the Markdown file must equal the twin. The released
                     dataset.json must have its frozen SHA-256 and the label names "Anterior" and
                     "Posterior". The documented salted ranking, recomputed from dataset.json, must
                     reproduce C.5; no other selection is made. The 48 files are hashed and compared with
                     C.5 before any voxel is read; any difference stops the step. Full released
                     subvolumes, no crop. Section 7.6 defines eligibility per label only: every source
                     is source-eligible with reason_code null, and the frozen source-domain codes are
                     recorded as information only (see Eligibility).
  prostate-download  One GET of the Task05_Prostate archive from the MSD mirror listed in MONAI commit
                     20df602, into the new empty folder REVPRIV/E2e_prostate/download_attempt<N>/. The only
                     header set is the generic User-Agent radaccord-revision-download/1; no redirect is
                     followed and nothing is retried. The full-archive MD5 must equal the pinned value; on a
                     mismatch the step stops and the bytes are kept, unextracted, as
                     Task05_Prostate.tar.md5_mismatch. The record holds the byte size, the local SHA-256,
                     the Content-Length, Last-Modified and ETag response headers (also of a refused redirect
                     or an HTTP error), the UTC access time, and the size, MD5 and SHA-256 of any bytes kept
                     (archive, .md5_mismatch or .part). Attempt N > 1 (any second attempt) requires
                     --deviation D<k> under the rule above, and lists every earlier attempt and its state.
  prostate-extract   Re-verifies the archive (size, MD5, SHA-256) and that the private download record
                     equals the public one, validates every tar member before anything is written
                     (regular files and directories only; no absolute path, no "..", no
                     backslash, colon or NUL; no link, special or sparse member; no duplicate destination;
                     one Task05_Prostate root; names valid on Windows; Apple metadata members are counted
                     and skipped), extracts member by member (never extractall) into the new empty folder
                     REVPRIV/E2e_prostate/extracted_<UTC time>/, and then hashes dataset.json and every
                     training image and label listed in it (inventory) before any voxel is read. The
                     extraction counts as complete only once extraction_record.json and inventory.json are
                     written; these are never overwritten, and the folder of an interrupted attempt is kept.
  prostate-prepare   Uses the private inventory and extraction record only if each equals its public
                     record apart from private-only keys, checks the inventoried listing against
                     dataset.json and re-verifies every inventoried file. For every training pair listed in
                     dataset.json, the T2 channel (the channel whose dataset.json modality is exactly "T2")
                     is written into the new folder REVPRIV/E2e_prostate/t2_<UTC time>/ with nibabel as a 3D
                     NIfTI with unit scaling, in the byte order of the decoded channel; the stored qform and
                     sform fields are copied unchanged, so the spatial affine is the same. It is verified by
                     re-reading: exact decoded values and dtype (byte order included) against a fresh decode
                     of the released 4D file, the frozen verify_crop of scripts/prepare_clinical_crops.py
                     (corner error <= 0.0001 mm), unit scaling, unchanged stored spatial fields, and a scalar
                     3D read with SimpleITK equal at every finite position, with the decoded dtype in native
                     byte order (its NIfTI reader returns native values, and non-finite values as 0;
                     non-finite intensities make the source ineligible under the frozen rule). The released
                     label file is the mask. Full volume, no crop.

Eligibility. Per label (Section 7.6, both collections): label L (1 and 2) is eligible if mask == L has at
least 8 voxels and a bounding-box extent of at least 2 voxels along every axis of the stored array; a label
whose statistics cannot be read is not eligible (content:eligibility_read_failed). Hippocampus: Section 7.6
defines eligibility per label only. The frozen source-domain checks (inspect() of the frozen
scripts/select_msd_validation.py) are run and their codes recorded in
verification.eligibility.frozen_source_domain_codes as information; they exclude no source and no unit, every
source is source-eligible with reason_code null, and source_reasons is empty. Task05_Prostate, in the order of
Section 7.6 (channel selection first, then the frozen scalar-3D eligibility applied to the extracted 3D image):
the frozen source-domain eligibility (protocol/new_cohort_selection.md, as implemented by inspect()) is applied
to the extracted T2 image and the released label file the harness reads, with its label-1 support criterion
replaced by the per-label criterion. As in the frozen selection, every applicable reason is recorded where
inspection can complete: for a pair without an extracted T2 image the released image is inspected, and a
missing file is inspected too (source_read_failed). The source-level "eligible" flag holds the
label-independent checks (and the preparation). reason_code is a status category, as for E2c and E2d
(scripts/build_prospective_plans.py): null; preparation_or_verification_failed when there is no verified
extracted T2 image (a code of T2_PREPARATION_REASONS: the released image missing or its SHA-256 unreadable, the
T2 channel not identified or not extractable, a failed extraction or re-read check), so the frozen eligibility,
which applies to the extracted 3D image, was not assessed on the harness input, whatever codes the inspection
of the released files found; otherwise source_excluded when the frozen eligibility is not met (a frozen code
of select_msd_validation.py, including mask:source_hash_unavailable for a label file whose SHA-256 cannot be
read, which the frozen selector records as an exclusion). The specific codes are kept in
verification.eligibility.source_reasons (the codes of this preparation first, in the order of
PREPARATION_REASONS, then the sorted codes of the frozen inspect()) and, per label, in
verification.eligibility.label_reasons: the frozen codes of select_msd_validation.py, plus
image:source_hash_unavailable, mask:source_hash_unavailable, image:t2_channel_not_identified (dataset.json
has no single "T2" modality over channels 0..n-1), image:t2_channel_unavailable (the image is not a NIfTI-1
4D volume with one channel per declared modality, or exceeds the size cap) and
preparation_or_verification_failed (the frozen code of prepare_clinical_crops.py). labels[L].eligible holds
the final decision for the (source, label) unit and is false whenever the source-level flag is false;
labels[L].reason_code is then the category of the source, otherwise the frozen label-1 code applied to
label L. Ineligible sources and units stay in the denominator with their reason codes (Section 1.5 item 1).

Outputs (shared E2 interface, schema radaccord-revision-e2-prepared-1, exactly the top-level keys schema,
arm, created_utc, code_sha256 and sources). Private manifests, the only records with absolute paths
(fields "image" and "mask"): REVPRIV/E2e_hippocampus/prepared_manifest.json and
REVPRIV/E2e_prostate/prepared_manifest.json. Public receipts, the same content without "image" and
"mask": results/revision_2026_12/E2e/hippocampus_prepared_receipt.json and
prostate_prepared_receipt.json. Every source's "verification" carries the Section 0.2 label, the exposure
label ("development-exposed" for Hippocampus), the mode and run_attempt. Every other record, public or
private, and every console line carries the Section 0.2 label and the exposure label. The public
preparation records (hippocampus_preparation_record.json, prostate_preparation_record.json) hold the
same labels, the preflight, the earlier runs, the provenance and the summary, and bind the receipt and
the private manifest by SHA-256. Also public: the preflight records, the download, extraction and
inventory records and the failure record of a stopped step. Every public record is checked before it is
written with the plan builder's path rule (no look-behind; only the download URL is exempt), the
concrete private roots of the roots manifest and a contact-address rule.

    python -I -B -X utf8 scripts/revision_2026_12/e2e_prepare.py hippocampus --roots <REVPRIV/roots.json>
    python -I -B -X utf8 scripts/revision_2026_12/e2e_prepare.py prostate-download --roots <REVPRIV/roots.json>
    python -I -B -X utf8 scripts/revision_2026_12/e2e_prepare.py prostate-extract --roots <REVPRIV/roots.json>
    python -I -B -X utf8 scripts/revision_2026_12/e2e_prepare.py prostate-prepare --roots <REVPRIV/roots.json>
    (a second download attempt: --attempt 2 --deviation D<k>; a new run of another step after a started
    run: --technical-retry-of <preflight record> or --deviation D<k>)
"""
import sys

PROTOCOL_ID = 'radaccord-revision-2026-12'
EXPOSURES = {'hippocampus': 'development-exposed', 'prostate-download': 'never used by this project',
             'prostate-extract': 'never used by this project', 'prostate-prepare': 'never used by this project'}


def json_text(value):
    """A JSON string or null for the refusal line below (plain ASCII values without quotes)."""
    return 'null' if value is None else '"' + value + '"'


if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    # Section 1.2: isolated mode and no __pycache__, checked before any other module is imported (json included,
    # so the refusal line is written here by hand). Like every refusal it carries the Section 0.2 label, the
    # protocol id and the exposure label of the step.
    _step = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in EXPOSURES else None
    print('{"step": ' + json_text(_step) + ', "status": "refused", "reason": "interpreter_flags: run with python -I '
          '-B -X utf8", "label": "Revision-stage, post hoc relative to the original frozen evaluation.", '
          '"protocol_id": ' + json_text(PROTOCOL_ID) + ', "exposure": ' + json_text(EXPOSURES.get(_step)) + '}',
          flush=True)
    raise SystemExit(2)
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import ast  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import gzip  # noqa: E402
import hashlib  # noqa: E402
import http.client  # noqa: E402
import importlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
from pathlib import Path, PurePosixPath  # noqa: E402
import re  # noqa: E402
import ssl  # noqa: E402
import tarfile  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
import types  # noqa: E402
import urllib.error  # noqa: E402
import urllib.request  # noqa: E402

import nibabel as nib  # noqa: E402
import numpy as np  # noqa: E402
import SimpleITK as sitk  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from preflight import LABEL, ROOT, preflight  # noqa: E402
from preflight import power_state as preflight_power_state  # noqa: E402

EXPERIMENT = 'E2e'
SCHEMA = 'radaccord-revision-e2-prepared-1'
RECORD_SCHEMA = 'radaccord-revision-e2e-preparation-record-1'
PROTOCOL_DIR = ROOT/'protocol'/'revision_2026-12'
PROTOCOL_FILES = ('protocol/revision_2026-12/REVISION_PROTOCOL.md', 'protocol/revision_2026-12/revision_protocol.json')
ORACLE = 'ENV_ORACLE'
CODE_FILES = ('scripts/revision_2026_12/e2e_prepare.py', 'scripts/revision_2026_12/preflight.py')
# Section 1.4, stricter reading: E2 preparation is the first step of E2, so all E2 code is committed before any E2
# preparation starts. The 14 files of E2_REQUIRED_FILES (the two preparers, e2_plans.py, predict_states.py,
# run_e2.py and analysis/e2_analysis.py, each with its self-test, preflight.py and revision_harness.py: item 1 of
# the cross-component contract) must be tracked and unmodified, the list must contain every file of the launcher
# list E2_CODE of run_e2.py (read from its syntax tree), at least one tracked file must match E2_ANALYSIS_PATTERN and
# no untracked file may match E2_FILE_PATTERN. These three literals are identical, character for character and in
# this order, in e2_prepare_crops.py (E2_GATE_PEER), which e2_code_rule() checks at run time; e2_plans.study_gate
# compares the two literals as well.
E2_REQUIRED_FILES = (
    'scripts/revision_2026_12/e2_prepare_crops.py', 'scripts/revision_2026_12/selftest_e2_prepare_crops.py',
    'scripts/revision_2026_12/e2e_prepare.py', 'scripts/revision_2026_12/selftest_e2e_prepare.py',
    'scripts/revision_2026_12/e2_plans.py', 'scripts/revision_2026_12/selftest_e2_plans.py',
    'scripts/revision_2026_12/predict_states.py', 'scripts/revision_2026_12/selftest_e2p.py',
    'scripts/revision_2026_12/run_e2.py', 'scripts/revision_2026_12/selftest_e2_launcher.py',
    'scripts/revision_2026_12/analysis/e2_analysis.py', 'scripts/revision_2026_12/selftest_e2_analysis.py',
    'scripts/revision_2026_12/preflight.py', 'scripts/revision_2026_12/revision_harness.py')
E2_ANALYSIS_PATTERN = r'scripts/revision_2026_12/analysis/e2[A-Za-z0-9_]*\.py'
E2_FILE_PATTERN = r'scripts/revision_2026_12/(?:analysis/)?(?:selftest_)?(?:e2|run_e2|predict_states)[A-Za-z0-9_.-]*'
E2_GATE_NAMES = ('E2_REQUIRED_FILES', 'E2_ANALYSIS_PATTERN', 'E2_FILE_PATTERN')
E2_GATE_PEER = 'scripts/revision_2026_12/e2_prepare_crops.py'
E2_LAUNCHER = 'scripts/revision_2026_12/run_e2.py'
# Pre-execution amendment (Sections 0.4 and 14): E2_PREPARATION_READINGS of e2_plans.py (read from its syntax tree)
# must be recorded in the committed DEVIATIONS.md by one entry with its SHA-256 and every reading verbatim
# (amendment_recorded), and by its SHA-256 inside the section of the committed CLARIFICATIONS.md headed exactly
# E2_SECTION_HEADING, before a study-mode step starts. Contract rule: the file has
# exactly one line equal to the heading, and the section runs from it to the next line that equals SECTION_END or
# starts with '## ' (later sections are never searched).
READINGS_SOURCE = 'scripts/revision_2026_12/e2_plans.py'
READINGS_NAME = 'E2_PREPARATION_READINGS'
CLARIFICATIONS_FILE = 'protocol/revision_2026-12/CLARIFICATIONS.md'
E2_SECTION_HEADING = '## E2 — Coverage extension (Section 7)'
SECTION_END = '---'
# Host processes (E2-PR07): other_revision_processes() of e2_plans.py (standard library, same folder), imported lazily
# when a step starts; it returns the revision launchers, harnesses and workers outside this process tree (a process
# whose command line cannot be read counts as one), or None when the listing is unavailable.
PROCESS_MODULE = 'e2_plans'
PROCESS_FUNCTION = 'other_revision_processes'
FROZEN_SCRIPTS = {
    'select': ('scripts/select_msd_validation.py', 'e619e7b32c58f6a1ead5dbdaaccbbab1666c613c83ccbe488e18ba9a9d21a304'),
    'crops': ('scripts/prepare_clinical_crops.py', '58316ab3cb29addb366b44fd109ab91484f77a9837489e65a4ca85c043119f99'),
}
PUBLIC_FOLDER = 'E2e'
HIPPOCAMPUS = 'Task04_Hippocampus'
PROSTATE = 'Task05_Prostate'
HIPPOCAMPUS_ARM = 'E2e_hippocampus'
PROSTATE_ARM = 'E2e_prostate'
HIPPOCAMPUS_EXPOSURE = 'development-exposed'
PROSTATE_EXPOSURE = 'never used by this project'
SALT = 'RadAccord-revision-2026-12-multilabel-v1'
HIPPOCAMPUS_DATASET_SHA256 = '5ad98d4c7146d434badcdf4051d9ca98291056fc66083bee7904fdbceb0c356e'
HIPPOCAMPUS_LABEL_NAMES = {'1': 'Anterior', '2': 'Posterior'}
HIPPOCAMPUS_COUNTS = {'training_pairs': 260, 'pool': 245, 'excluded': 15, 'selected': 24}
HIPPOCAMPUS_DISCLOSURE = ('All 260 volumes entered the anatomical challenge as a positive-label union, so this is '
                          'not a held-out evaluation.')
PROSTATE_URL = 'https://msd-for-monai.s3-us-west-2.amazonaws.com/Task05_Prostate.tar'
PROSTATE_MD5 = '35138f08b1efaef89d7424d2bcc928db'
MONAI_COMMIT = '20df60253d364be69601114adae3bd609e0cb6f6'
MONAI_RECORD = ('protocol/sources/heldout_clinical/MONAI_20df602_datasets.py.txt',
                '9ac4f9f01a07950150a43e13c7e09387002491a528c283593a0707d131e0d2ed')
ARCHIVE_NAME = 'Task05_Prostate.tar'
USER_AGENT = 'radaccord-revision-download/1'
T2_MODALITY = 'T2'
LABELS = (1, 2)
MIN_VOXELS = 8
MIN_EXTENT = 2
CORNER_TOLERANCE_MM = 1e-4
READ_TIMEOUT_SECONDS = 120
MAX_ARCHIVE_BYTES = 2 * 1024**3
MAX_EXTRACTED_BYTES = 4 * 1024**3
MAX_DATASET_JSON_BYTES = 16 * 1024**2
MAX_DECODED_VOXELS = 2**28
IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}')
SELFTEST_URL = re.compile(r'http://127\.0\.0\.1:[0-9]{1,5}/[A-Za-z0-9_./-]*')
# The path rule of the plan builder (no look-behind), plus 'file:'. The download URL is the only exemption.
PATH_PATTERN = re.compile(r'[A-Za-z]:[\\/]|\\\\|/Users/|/home/|file:')
CONTACT_PATTERN = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}')
DEVIATIONS_FILE = 'protocol/revision_2026-12/DEVIATIONS.md'
DEVIATION_ID = re.compile(r'D[1-9][0-9]*')
DEVIATION_HEADING = re.compile(r'^### (D[0-9]+):', re.M)
ANY_HEADING = re.compile(r'^#{1,3} ', re.M)
DEVIATION_TIME = re.compile(r'^- UTC time: ([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z)[ \t]*$', re.M)
STAMP = re.compile(r'[0-9]{8}T[0-9]{12}Z')
# Stops that can come from an infrastructure failure unrelated to the units (Section 1.5 item 2). Every other
# stop is a source, archive or protocol finding; a new run after it is a recorded deviation.
RETRYABLE_STOPS = ('unexpected_exception',)
RUN_OPTIONS = ('technical_retry_of', 'deviation', 'selftest_deviations')
WINDOWS_RESERVED = re.compile(r'(?i)(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?')
WINDOWS_FORBIDDEN = set('<>:"|?*\\')
APPLE_METADATA = ('.DS_Store', '__MACOSX')
# The frozen label-1 support criterion of select_msd_validation.inspect(); replaced per label here.
LABEL1_REASONS = {'mask:foreground_fewer_than_8_voxels', 'mask:foreground_not_3d_extent'}
LABEL1_DETAILS = {'label', 'foreground_voxels', 'foreground_bbox_extent_voxels', 'proposed_10mm_crop_lower_index',
                  'proposed_10mm_crop_shape'}
PREPARATION_REASONS = ('image:source_hash_unavailable', 'mask:source_hash_unavailable', 'image:t2_channel_not_identified',
                       'image:t2_channel_unavailable', 'preparation_or_verification_failed')
# Status categories of reason_code of a Task05_Prostate source, as for E2c and E2d
# (scripts/build_prospective_plans.py), in the order of Section 7.6 (the T2 channel is extracted first, the frozen
# eligibility is then applied to the extracted 3D image). A source with one of T2_PREPARATION_REASONS has no verified
# extracted T2 image (the released image missing or its SHA-256 unreadable included), so its frozen eligibility was
# not assessed on the harness input; any other code is a frozen exclusion of the extracted T2 image and the released
# label file (mask:source_hash_unavailable is one in the frozen selector). Hippocampus sources have no category
# (Section 7.6: eligibility per label only).
SOURCE_EXCLUDED = 'source_excluded'
PREPARATION_FAILED = 'preparation_or_verification_failed'
T2_PREPARATION_REASONS = ('image:source_hash_unavailable', 'image:t2_channel_not_identified',
                          'image:t2_channel_unavailable', 'preparation_or_verification_failed')
REASON_CODE_RULE = ('reason_code is a status category, as for E2c and E2d, in the order of Section 7.6 (the T2 '
                    'channel is extracted first and the frozen scalar-3D eligibility is then applied to the extracted '
                    '3D image): null for an eligible source; preparation_or_verification_failed when there is no '
                    'verified extracted T2 image (the released image file missing or its SHA-256 unreadable, no single '
                    'T2 modality in dataset.json, a channel that cannot be extracted, or a failed extraction or re-read '
                    'check), so the frozen eligibility was not assessed on the harness input, whatever codes the '
                    'inspection of the released files found; otherwise source_excluded when the frozen eligibility of '
                    'the extracted T2 image and the released label file is not met (a frozen code of '
                    'scripts/select_msd_validation.py, mask:source_hash_unavailable included). Every specific code is '
                    'in verification.eligibility (source_reasons, label_reasons). A label of an ineligible source '
                    'carries the category of the source; a label of an eligible source carries the frozen label-1 code '
                    'applied to that label.')
ELIGIBILITY_RULE = ('Frozen source-domain eligibility (protocol/new_cohort_selection.md, as implemented by inspect() of '
                    'scripts/select_msd_validation.py), assessed without RadAccord on the extracted T2 image and the '
                    'released label file the harness reads; its label-1 support criterion is replaced by the per-label '
                    'criterion of Section 7.6 for labels 1 and 2: at least 8 voxels and a bounding-box extent of at '
                    'least 2 voxels along every axis.')
HIPPOCAMPUS_ELIGIBILITY_RULE = (
    'Section 7.6: eligibility per label only. Label L (1 and 2) is eligible if mask == L of the released label file '
    'has at least 8 voxels and a bounding-box extent of at least 2 voxels along every axis of the stored array; a '
    'label whose statistics cannot be read (no three-dimensional mask array) is not eligible '
    '(content:eligibility_read_failed). The frozen source-domain checks (inspect() of scripts/select_msd_validation.py) '
    'are run and their codes recorded in verification.eligibility.frozen_source_domain_codes as information; they '
    'exclude no source and no unit.')
HIPPOCAMPUS_REASON_CODE_RULE = ('reason_code of every Hippocampus source is null: Section 7.6 defines no source-level '
                                'exclusion for Hippocampus. labels[L].reason_code is the frozen label-1 code applied to '
                                'label L, or null for an eligible label.')
UNIT_RULE = ('A (source, label) unit is eligible only if labels[label].eligible is true. That flag requires the '
             'label-independent source checks (the source-level eligible flag; Task05_Prostate only) and the label '
             'criterion. Ineligible sources and units stay in the denominator with their reason codes.')
ROI_DEFINITION = ('Labels 1 and 2 are separate binary ROIs, mask == label, formed by the harness from the released '
                  'label file (--label); the label file is not changed.')
SPATIAL_FIELDS = ('qform_code', 'sform_code', 'quatern_b', 'quatern_c', 'quatern_d', 'qoffset_x', 'qoffset_y',
                  'qoffset_z', 'srow_x', 'srow_y', 'srow_z')
SCALAR_PIXEL_IDS = {sitk.sitkUInt8, sitk.sitkInt8, sitk.sitkUInt16, sitk.sitkInt16, sitk.sitkUInt32, sitk.sitkInt32,
                    sitk.sitkUInt64, sitk.sitkInt64, sitk.sitkFloat32, sitk.sitkFloat64}
FROZEN_VERIFY_MESSAGES = ('Crop changed decoded values or their dtype.',
                          'Serialized crop geometry exceeds the fixed 0.0001 mm bound.',
                          'Crop bounds must be nonempty, integral and inside the source grid.')


class Refusal(Exception):
    """The step was not started; nothing was written."""


class StepFailure(Exception):
    """The step stopped after its preflight; a failure record is written."""

    def __init__(self, reason, public=None, private=None, exit_code=2):
        super().__init__(reason)
        self.reason, self.public, self.private, self.exit_code = reason, public or {}, private or {}, exit_code


class ProtocolError(StepFailure):
    """A frozen record or a released file differs from the protocol."""


class SourceIntegrityError(StepFailure):
    """Bound source bytes differ; stop rather than evaluate another source."""


class DatasetError(StepFailure):
    """The released dataset.json cannot define the units safely."""


class UnsafeArchive(StepFailure):
    """A tar member breaks the safe-extraction policy; nothing is extracted."""

    def __init__(self, reason, index=None, name=None):
        super().__init__(reason, {'member_index': index}, {'member_index': index, 'member_name': repr(name)})


class DownloadError(Exception):
    def __init__(self, reason, http_status=None, private=None, headers=None):
        super().__init__(reason)
        self.reason, self.http_status, self.private, self.headers = reason, http_status, private, headers


class ChannelUnavailable(Exception):
    def __init__(self, details):
        super().__init__('T2 channel unavailable')
        self.details = details


class VerificationFailed(Exception):
    def __init__(self, details):
        super().__init__('T2 verification failed')
        self.details = details


# ---------------------------------------------------------------- small helpers

def now():
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def sha256_file_or_none(path):
    path = Path(path)
    try:
        if path.is_symlink() or not path.is_file():
            return None
        return sha256_file(path)
    except OSError:
        return None


def inside(path, base):
    path, base = Path(path).resolve(), Path(base).resolve()
    return path != base and path.is_relative_to(base)


def json_safe(value):
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, np.ndarray):
        return json_safe(value.tolist())
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return 'NaN' if math.isnan(value) else ('Infinity' if value > 0 else '-Infinity')
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    raise TypeError(f'Unsupported value in a record: {type(value).__name__}')


def assert_public_text(text, markers=(), allowed=()):
    """No local path (the plan builder's rule without look-behind, plus 'file:'), no concrete private root and
    no contact address. allowed: exact strings exempted, used only for the download URL."""
    for value in allowed:
        text = text.replace(json.dumps(value)[1:-1], '')
    folded = text.casefold()
    if PATH_PATTERN.search(text) or CONTACT_PATTERN.search(text) or \
            any(marker and marker.casefold() in folded for marker in markers):
        raise ValueError('A public record would contain a local path or a contact address.')


def rename_new(source, destination, attempts=60):
    """os.rename to a new name (it fails if the destination exists). A PermissionError from a file briefly held
    by another process, such as a virus scanner, is waited out; the file itself is not changed."""
    for attempt in range(attempts):
        try:
            os.rename(source, destination)
            return
        except PermissionError:
            if attempt == attempts-1:
                raise
            time.sleep(0.5)


def write_json(path, value, public, markers=(), allowed=()):
    """Exclusive write; an existing record is never replaced."""
    path = Path(path)
    text = json.dumps(json_safe(value), indent=1, sort_keys=True, allow_nan=False)+'\n'
    if public:
        assert_public_text(text, markers, allowed)
    if path.exists():
        raise Refusal(f'Output already exists: {path.name}')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name+'.tmp')
    with temporary.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    rename_new(temporary, path)
    return sha256_file(path)


def strict_json(data):
    """dataset.json is untrusted: duplicate keys and non-finite constants are rejected."""
    def pairs(items):
        keys = [key for key, _ in items]
        if len(keys) != len(set(keys)):
            raise ValueError('duplicate key')
        return dict(items)

    def constant(name):
        raise ValueError('non-finite constant')
    return json.loads(data.decode('utf-8-sig'), object_pairs_hook=pairs, parse_constant=constant)


def read_regular_file(path, cap, reason):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > cap:
        raise DatasetError(reason)
    return path.read_bytes()


def safe_relative(value):
    """The frozen manifest-path rule: relative POSIX path, no '..', no backslash, colon or NUL."""
    if not isinstance(value, str) or not value or '\x00' in value or '\\' in value or ':' in value:
        raise DatasetError('unsafe_dataset_path')
    relative = PurePosixPath(value)
    if relative.is_absolute() or '..' in relative.parts or not relative.parts:
        raise DatasetError('unsafe_dataset_path')
    return relative


def contained(root, relative):
    root = Path(root).resolve()
    path = root.joinpath(*relative.parts).resolve()
    if path == root or not path.is_relative_to(root):
        raise DatasetError('unsafe_dataset_path')
    return path


def raw_header(path):
    """The stored NIfTI-1 header fields (nibabel moves the scaling of a loaded image into its data proxy)."""
    opener = gzip.open if str(path).endswith('.gz') else open
    with opener(path, 'rb') as handle:
        return nib.Nifti1Header.from_fileobj(handle)


def stored_equal(first, second):
    """Exact equality of stored header values (float32 to float64 is exact), independent of byte order."""
    return bool(np.array_equal(np.asarray(first, dtype=np.float64), np.asarray(second, dtype=np.float64),
                               equal_nan=True))


def training_pairs(document):
    if not isinstance(document, dict) or not isinstance(document.get('training'), list) or not document['training']:
        raise DatasetError('dataset_json_without_training_pairs')
    pairs = []
    for index, row in enumerate(document['training']):
        if not isinstance(row, dict) or not isinstance(row.get('image'), str) or not isinstance(row.get('label'), str):
            raise DatasetError('dataset_json_entry_invalid', {'entry_index': index})
        image, label = safe_relative(row['image']), safe_relative(row['label'])
        if not image.name.endswith('.nii.gz'):
            raise DatasetError('training_image_not_nii_gz', {'entry_index': index})
        pairs.append({'index': index, 'image_relative': row['image'], 'label_relative': row['label'],
                      'image_parts': image, 'label_parts': label, 'source_basename': image.name})
    if len({pair['source_basename'].casefold() for pair in pairs}) != len(pairs):
        raise DatasetError('duplicate_source_basename')
    return pairs


def label_names(document):
    labels = document.get('labels') if isinstance(document, dict) else None
    if not isinstance(labels, dict):
        return {str(label): None for label in LABELS}
    return {str(label): labels.get(str(label)) if isinstance(labels.get(str(label)), str) else None for label in LABELS}


# ---------------------------------------------------------------- frozen records

def protocol_records():
    """REVISION_PROTOCOL.md and revision_protocol.json, each equal to its SHA-256 in the revision freeze."""
    freeze = json.loads((PROTOCOL_DIR/'revision_freeze.json').read_text(encoding='utf-8'))
    texts = {}
    for relative in PROTOCOL_FILES:
        data = (ROOT/relative).read_bytes()
        if sha256_bytes(data) != freeze['protocol_files_sha256'][relative]:
            raise Refusal(f'{relative} differs from the revision freeze.')
        texts[relative] = data.decode('utf-8')
    return json.loads(texts[PROTOCOL_FILES[1]]), texts[PROTOCOL_FILES[0]]


def appendix_c1(twin):
    groups = twin['appendix_C_input_hashes']['C.1_frozen_repository_files']['groups']
    return {entry['path']: entry['sha256'] for group in groups.values() for entry in group['files']}


def load_frozen(name, twin):
    """Execute a frozen script from the bytes whose SHA-256 was checked (Appendix C.1); the file is not changed."""
    relative, expected = FROZEN_SCRIPTS[name]
    if appendix_c1(twin).get(relative) != expected:
        raise Refusal(f'Appendix C.1 does not bind {relative} to the expected SHA-256.')
    path = ROOT/relative
    data = path.read_bytes()
    if sha256_bytes(data) != expected:
        raise Refusal(f'{relative} differs from Appendix C.1.')
    module = types.ModuleType('frozen_'+path.stem)
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec', dont_inherit=True), module.__dict__)
    return module


C5_ROW = re.compile(r'\| ([0-9]+) \| (hippocampus_[0-9]{3}) \| `([0-9a-f]{64})` \| `([0-9a-f]{64})` \| `([0-9a-f]{64})` \|')


def hippocampus_protocol(twin, markdown):
    """Appendix C.5 from the twin, checked against the Markdown table and the Section 7.6 entries of the twin."""
    c5 = twin['appendix_C_input_hashes']['C.5_hippocampus_selection']
    section = twin['experiments']['E2']['E2e']['hippocampus']
    keys = ('rank', 'source', 'selection_key', 'image_sha256', 'label_sha256')
    rows = [{key: row[key] for key in keys} for row in c5['selection_list']]
    text = markdown.split('### C.5 Hippocampus selection', 1)[-1].split('### C.6', 1)[0]
    table = [dict(zip(keys, (int(match[1]), *match.groups()[1:]))) for match in map(C5_ROW.fullmatch, text.splitlines())
             if match]
    pool = section['pool']['excluded']
    excluded = list(pool['calibration']['volumes'])+list(pool['native_subset']['volumes'])
    rule = section['eligibility_per_label']
    checks = {
        'twin_selection_equal_to_markdown_table': rows == table,
        'ranks_1_to_24_unique_sources': [row['rank'] for row in rows] == list(range(1, 25))
        and len({row['source'] for row in rows}) == 24,
        'counts': (len(rows), c5['selected'], section['selection']['selected']) == (24,)*3
        and (c5['pool'], section['pool']['training_pairs']) == (245, 245)
        and (c5['training_pairs'], section['volumes_total']) == (260, 260),
        'excluded_lists_equal': sorted(excluded) == sorted(c5['excluded_list'])
        and len(set(excluded)) == c5['excluded'] == pool['count'] == 15,
        'dataset_json_sha256': c5['dataset_json_sha256'] == twin['inputs']['hippocampus']['dataset_json_sha256']
        == section['roi_definitions']['dataset_json_sha256'] == HIPPOCAMPUS_DATASET_SHA256
        and HIPPOCAMPUS_DATASET_SHA256 in markdown,
        'selection_key_rule': f'{SALT}|{HIPPOCAMPUS}|BASENAME' in c5['selection_key']
        and f'{SALT}|{HIPPOCAMPUS}|BASENAME' in markdown,
        'label_names': section['roi_definitions']['labels'] == HIPPOCAMPUS_LABEL_NAMES,
        'eligibility_thresholds': (rule['min_voxels'], rule['min_bbox_extent_per_axis']) == (MIN_VOXELS, MIN_EXTENT),
    }
    failed = sorted(name for name, passed in checks.items() if not passed)
    if failed:
        raise Refusal('The Hippocampus records of the protocol disagree: '+', '.join(failed))
    return rows, sorted(excluded), checks


def prostate_protocol(twin, markdown):
    """Section 7.6 Prostate entries of the twin and the pinned MONAI record, checked against this script."""
    section = twin['experiments']['E2']['E2e']['prostate']
    inputs = twin['inputs']['prostate']
    rule = twin['experiments']['E2']['E2e']['hippocampus']['eligibility_per_label']
    record = (ROOT/MONAI_RECORD[0]).read_bytes()
    monai = record.decode('utf-8', errors='replace')
    checks = {
        'url': section['source']['url'] == PROSTATE_URL and PROSTATE_URL in markdown,
        'monai_commit': section['source']['monai_commit'] == inputs['md5_pinned_in_monai_commit'] == MONAI_COMMIT,
        'md5': section['checksum']['full_archive_md5_must_equal'] == inputs['md5'] == PROSTATE_MD5
        and PROSTATE_MD5 in markdown,
        'monai_record': inputs['monai_file']['sha256'] == MONAI_RECORD[1] == sha256_bytes(record)
        and f'"{PROSTATE}": "{PROSTATE_URL}"' in monai and f'"{PROSTATE}": "{PROSTATE_MD5}"' in monai,
        't2_rule': section['channel']['modality'] == T2_MODALITY
        and section['channel']['corner_error_mm_at_most'] == CORNER_TOLERANCE_MM,
        'labels': section['units']['labels'] == list(LABELS),
        'eligibility_thresholds': (rule['min_voxels'], rule['min_bbox_extent_per_axis']) == (MIN_VOXELS, MIN_EXTENT),
    }
    failed = sorted(name for name, passed in checks.items() if not passed)
    if failed:
        raise Refusal('The Prostate records of the protocol disagree: '+', '.join(failed))
    return checks, section['checksum']['scoping_head_request']['reported_bytes']


# ---------------------------------------------------------------- runs, retries and deviations

def run_configuration(args, roots_sha256):
    """The step's arguments (paths resolved) and the roots manifest; a technical retry must repeat them."""
    arguments = {key: (str(Path(value).resolve()) if isinstance(value, Path) else value)
                 for key, value in sorted(vars(args).items()) if key not in RUN_OPTIONS}
    return {'arguments': arguments, 'roots_manifest_sha256': roots_sha256}


def run_history(ctx, prefix):
    """Earlier runs of a step in this output folder. Every run that reaches its preflight writes a public preflight
    record named by its time stamp; a run that stops after it also writes a failure record with the same stamp.
    A run whose preflight failed in study mode was not started; a started run with neither a failure record nor
    the step's final outputs ended without a record (for example an interrupted process)."""
    history = []
    if not ctx.public_base.is_dir():
        return history
    for path in sorted(ctx.public_base.glob(f'{prefix}_preflight_*.json')):
        stamp = path.name[len(prefix)+len('_preflight_'):-len('.json')]
        if not STAMP.fullmatch(stamp):
            raise Refusal(f'Unexpected record name {path.name}.')
        record = json.loads(path.read_text(encoding='utf-8'))
        started = record.get('passed') is True or record.get('mode') == 'selftest'
        run = {'stamp': stamp, 'preflight_record': path.name, 'preflight_record_sha256': sha256_file(path),
               'preflight_passed': record.get('passed'), 'started_utc': record.get('checked_utc'),
               'run_attempt': record.get('run_attempt'), 'step_code_sha256': record.get('step_code_sha256'),
               'state': 'started_without_record' if started else 'not_started', 'reason_code': None,
               'failure_record': None, 'failure_record_sha256': None, 'ended_utc': record.get('checked_utc')}
        failure = ctx.public_base/f'{prefix}_failure_{stamp}.json'
        if failure.is_file():
            stop = json.loads(failure.read_text(encoding='utf-8'))
            run.update(state='stopped', reason_code=stop.get('reason_code'), failure_record=failure.name,
                       failure_record_sha256=sha256_file(failure), ended_utc=stop.get('utc'))
        history.append(run)
    return history


def cited_deviations(public_base):
    """Deviation identifiers already cited by an E2e record of this output folder. The preflight record of a run that
    was not started (study mode, preflight not passed; run_history counts it as not_started) cites nothing: such a run
    used no deviation entry, so the next run may cite the same entry."""
    cited = set()
    for path in sorted(Path(public_base).glob('*.json')) if Path(public_base).is_dir() else []:
        try:
            record = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(record, dict):
            continue
        if re.fullmatch(r'[a-z_]+_preflight_' + STAMP.pattern + r'\.json', path.name) and \
                record.get('passed') is not True and record.get('mode') != 'selftest':
            continue
        attempt = record.get('run_attempt')
        if isinstance(attempt, dict) and isinstance(attempt.get('deviation'), dict):
            cited.add(attempt['deviation'].get('id'))
        if isinstance(record.get('deviation'), str):
            cited.add(record['deviation'])
    return cited


def deviation_entry(path, file_name, identifier, command, after_utc, cited):
    """The DEVIATIONS.md entry that authorises a new run (Sections 0.4 and 7.6): exactly one '### D<k>:' entry with
    exactly one '- UTC time:' line, dated after the end of the run it follows and not in the future, naming E2e
    and the step (its command name), and cited by no earlier E2e record. Its text and the file are bound by
    SHA-256 in every record of the new run."""
    if not isinstance(identifier, str) or not DEVIATION_ID.fullmatch(identifier):
        raise Refusal('--deviation must have the form D<k>.')
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise Refusal('The deviations file is missing.')
    data = path.read_bytes()
    text = data.decode('utf-8')
    starts = [match for match in DEVIATION_HEADING.finditer(text) if match.group(1) == identifier]
    if len(starts) != 1:
        raise Refusal(f'{identifier} must be exactly one entry of {file_name}.')
    if identifier in cited:
        raise Refusal(f'{identifier} is already cited by an earlier E2e record; every new run needs its own entry.')
    following = ANY_HEADING.search(text, starts[0].end())
    block = text[starts[0].start():following.start() if following else len(text)]
    times = DEVIATION_TIME.findall(block)
    if len(times) != 1:
        raise Refusal(f'{identifier} must give exactly one "- UTC time: YYYY-MM-DDThh:mm:ssZ" line.')
    entry_time = datetime.strptime(times[0], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    if after_utc is None or entry_time <= datetime.fromisoformat(after_utc) or entry_time > datetime.now(timezone.utc):
        raise Refusal(f'{identifier} must be dated after the end of the run it follows ({after_utc}) and not in the '
                      'future.')
    if 'E2e' not in block or command.casefold() not in block.casefold():
        raise Refusal(f'{identifier} must name E2e and the step {command}.')
    return {'id': identifier, 'utc_time': times[0], 'entry_sha256': sha256_bytes(block.encode('utf-8')),
            'file': file_name, 'file_sha256': sha256_bytes(data)}


# ---------------------------------------------------------------- committed code (Section 1.4)

def gate_constants(path):
    """The literals of E2_GATE_NAMES in a preparer, read from its syntax tree (the file is not imported); None if
    the file cannot be read or does not define each of them once as a literal."""
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    except (OSError, SyntaxError, ValueError):
        return None
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in E2_GATE_NAMES:
            if node.targets[0].id in values:
                return None
            try:
                values[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError, RecursionError):
                return None
    return values if set(values) == set(E2_GATE_NAMES) else None


def launcher_code(path):
    """E2_CODE of run_e2.py, read from its syntax tree (not imported): a literal list of repository-relative files, or
    tuple(f'{CODE_DIRECTORY}/{name}' for name in (...)) with CODE_DIRECTORY a literal; None otherwise."""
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


def e2_code_rule(public, peer=None, launcher=None):
    """Section 1.4, stricter reading (E2_REQUIRED_FILES), from the tracked and untracked file lists of the revision
    preflight record; the same gate in e2_prepare_crops.py and every file of the launcher list run_e2.E2_CODE among
    E2_REQUIRED_FILES (peer, launcher: other files, for the self-test)."""
    public = public if isinstance(public, dict) else {}
    tracked = public.get('code_files_sha256')
    tracked = set(tracked) if isinstance(tracked, dict) else set()
    untracked = public.get('untracked_files_not_part_of_this_run')
    untracked = [str(path) for path in untracked] if isinstance(untracked, list) else []
    missing = sorted(set(E2_REQUIRED_FILES)-tracked)
    analysis = sorted(path for path in tracked if re.fullmatch(E2_ANALYSIS_PATTERN, path))
    uncommitted = sorted(path for path in untracked if re.fullmatch(E2_FILE_PATTERN, path))
    own = {'E2_REQUIRED_FILES': E2_REQUIRED_FILES, 'E2_ANALYSIS_PATTERN': E2_ANALYSIS_PATTERN,
           'E2_FILE_PATTERN': E2_FILE_PATTERN}
    same = gate_constants(ROOT/E2_GATE_PEER if peer is None else peer) == own
    listed = launcher_code(ROOT/E2_LAUNCHER if launcher is None else launcher)
    outside = None if listed is None else sorted(set(listed)-set(E2_REQUIRED_FILES))
    return {'reading': 'REVISION_PROTOCOL.md Section 1.4, stricter reading: E2 preparation is the first step of E2, '
                       'so all E2 code (the two preparers, e2_plans.py, predict_states.py, run_e2.py and '
                       'analysis/e2_analysis.py, each with its self-test, preflight.py and revision_harness.py) is '
                       'committed before it',
            'required_files': list(E2_REQUIRED_FILES), 'required_files_not_committed': missing,
            'analysis_scripts_committed': analysis, 'e2_files_not_committed': uncommitted,
            'same_gate_as': E2_GATE_PEER, 'same_gate': same,
            'launcher_code_files': None if listed is None else list(listed),
            'launcher_code_files_not_required': outside,
            'passed': not missing and bool(analysis) and not uncommitted and same and outside == []}


def preparation_readings(path=None):
    """E2_PREPARATION_READINGS of e2_plans.py, read from its syntax tree (not imported); None if unreadable."""
    try:
        tree = ast.parse(Path(ROOT/READINGS_SOURCE if path is None else path).read_text(encoding='utf-8'))
    except (OSError, SyntaxError, ValueError):
        return None
    values = [node.value for node in tree.body if isinstance(node, ast.Assign) and len(node.targets) == 1
              and isinstance(node.targets[0], ast.Name) and node.targets[0].id == READINGS_NAME]
    if len(values) != 1:
        return None
    try:
        readings = ast.literal_eval(values[0])
    except (ValueError, TypeError, SyntaxError, RecursionError):
        return None
    if not isinstance(readings, tuple) or not readings or not all(
            isinstance(entry, dict) and set(entry) == {'id', 'sections', 'rule'} and
            all(isinstance(value, str) for value in entry.values()) for entry in readings):
        return None
    return readings


def readings_sha256(readings):
    """SHA-256 of the canonical JSON of the readings (as e2_plans.readings_sha256; cross-component contract item 2)."""
    text = json.dumps(list(readings), sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return sha256_bytes(text.encode('utf-8'))


def read_deviations():
    """The committed DEVIATIONS.md (preflight requires the protocol folder to equal HEAD)."""
    try:
        return (ROOT/DEVIATIONS_FILE).read_text(encoding='utf-8')
    except OSError:
        return ''


def reading_lines(readings):
    """The line of each reading in its DEVIATIONS.md entry, as e2_plans.py --print-amendment prints it (a reading with
    sub-bullets spans several lines)."""
    return [f"  - {entry['id']} (Section {entry['sections']}): {entry['rule']}" for entry in readings]


def deviation_block(text, identifier):
    """The text of the single '### D<k>:' entry of DEVIATIONS.md (up to the next heading of level 1 to 3, as
    e2_plans.deviation_block), or None."""
    starts = [match for match in re.finditer(r'^### (D[0-9]+):', text, re.MULTILINE) if match.group(1) == identifier]
    if len(starts) != 1:
        return None
    following = re.compile(r'^#{1,3} ', re.MULTILINE).search(text, starts[0].end())
    return text[starts[0].start():following.start() if following else len(text)]


def amendment_recorded(text, readings, digest):
    """The D<n> of the single '### D<n>:' entry of DEVIATIONS.md that contains digest and every reading verbatim as
    whole lines (a reading whose rule has sub-bullets as those consecutive whole lines; cross-component contract item
    2, as e2_plans.amendment_recorded); None otherwise."""
    text = text or ''
    expected = reading_lines(readings)
    found = []
    for identifier in dict.fromkeys(re.findall(r'^### (D[0-9]+):', text, re.MULTILINE)):
        block = deviation_block(text, identifier)
        if block is not None and digest in block:
            lines = '\n'+'\n'.join(block.splitlines())+'\n'
            if all(f'\n{line}\n' in lines for line in expected):
                found.append(identifier)
    return found[0] if len(found) == 1 else None


def readings_rule(deviations_text, path=None):
    """Pre-execution amendment (Sections 0.4 and 14): DEVIATIONS.md holds exactly one '### D<n>:' entry with the
    SHA-256 of E2_PREPARATION_READINGS and every reading verbatim (e2_plans.py --print-amendment; the rule of
    e2_plans.amendment_recorded, which e2_prepare_crops.py and the plan generator apply too)."""
    readings = preparation_readings(path)
    digest = None if readings is None else readings_sha256(readings)
    recorded = None if readings is None else amendment_recorded(deviations_text, readings, digest)
    return {'reading': 'E2_PREPARATION_READINGS of e2_plans.py, recorded in DEVIATIONS.md as a pre-execution amendment: '
                       'one entry with their SHA-256 and every reading verbatim (print it with e2_plans.py '
                       '--print-amendment)',
            'readings_sha256': digest, 'entries': None if readings is None else [entry['id'] for entry in readings],
            'file': DEVIATIONS_FILE, 'recorded_in': recorded, 'passed': recorded is not None}


def clarification_section(text):
    """The section of CLARIFICATIONS.md headed exactly E2_SECTION_HEADING (cross-component contract item 2): the text
    has exactly one line equal to the heading, and the section runs from that line to the next line that equals
    SECTION_END or starts with '## '; later sections are never searched. None without exactly one such heading."""
    lines = (text or '').splitlines()
    starts = [index for index, line in enumerate(lines) if line == E2_SECTION_HEADING]
    if len(starts) != 1:
        return None
    end = next((index for index in range(starts[0]+1, len(lines))
                if lines[index] == SECTION_END or lines[index].startswith('## ')), len(lines))
    return '\n'.join(lines[starts[0]:end])


def read_clarifications():
    """The committed CLARIFICATIONS.md (preflight requires the protocol folder to equal HEAD)."""
    try:
        return (ROOT/CLARIFICATIONS_FILE).read_text(encoding='utf-8')
    except OSError:
        return ''


def clarification_rule(clarifications_text, path=None):
    """Pre-execution amendment (Sections 0.4 and 14): the section of CLARIFICATIONS.md headed exactly
    E2_SECTION_HEADING records the SHA-256 of E2_PREPARATION_READINGS."""
    readings = preparation_readings(path)
    digest = None if readings is None else readings_sha256(readings)
    section = clarification_section(clarifications_text)
    return {'reading': 'E2_PREPARATION_READINGS of e2_plans.py, recorded by its SHA-256 inside the section of '
                       'CLARIFICATIONS.md headed exactly by this heading (to the next line that equals "---" or starts '
                       'with "## ")',
            'readings_sha256': digest, 'file': CLARIFICATIONS_FILE, 'heading': E2_SECTION_HEADING,
            'section_found': section is not None,
            'passed': digest is not None and section is not None and digest in section}


def process_entry(item):
    """One entry of other_revision_processes(), path-free: the process id, the script name (the last component of a
    name that has folders) and the reason, if one is given."""
    item = item if isinstance(item, dict) else {}
    pid = item.get('pid')
    name = item.get('name', item.get('script'))
    name = re.split(r'[\\/]', name)[-1] if isinstance(name, str) else None
    if not name or PATH_PATTERN.search(name) or CONTACT_PATTERN.search(name):
        name = 'name not recorded'
    reason = item.get('reason')
    if not isinstance(reason, str) or PATH_PATTERN.search(reason) or CONTACT_PATTERN.search(reason) \
            or '/' in reason or '\\' in reason:
        reason = None
    return {'pid': pid if type(pid) is int else None, 'name': name, 'reason': reason}


def revision_processes(lister=None):
    """Host processes (E2-PR07): the other revision launchers, harnesses and workers on the host, from
    other_revision_processes() of e2_plans.py (imported lazily; standard library, same folder; lister: another
    function, for the self-test). passed only when the listing is available and empty; a listing that is unavailable,
    or that cannot be imported, fails (the host cannot be shown to be free of them)."""
    record = {'reading': 'E2-PR07: no preparation step starts in study mode while another revision launcher, harness '
                         'or worker runs on the host (e2_plans.other_revision_processes; a process whose command line '
                         'cannot be read counts as one)',
              'utc': now(), 'listing_available': False, 'error_type': None, 'count': None, 'processes': [],
              'passed': False}
    try:
        if lister is None:
            lister = getattr(importlib.import_module(PROCESS_MODULE), PROCESS_FUNCTION)
        found = lister()
    except Exception as error:
        return {**record, 'error_type': type(error).__name__}
    if not isinstance(found, (list, tuple)):
        return record
    processes = [process_entry(item) for item in found]
    return {**record, 'listing_available': True, 'count': len(processes), 'processes': processes,
            'passed': not processes}


def power_state():
    """Section 1.5 item 7 fields (preflight.power_state); descriptive only, never a reason to stop."""
    try:
        return preflight_power_state()
    except Exception as error:
        return {'utc': now(), 'available': False, 'error_type': type(error).__name__}


# ---------------------------------------------------------------- run context

class Context:
    def __init__(self, args, arm, step, exposure):
        self.arm, self.step, self.exposure = arm, step, {'exposure': exposure}
        self.started, self.power_start = False, None
        self.stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        self.run_attempt, self.earlier_runs, self.code, self.configuration = None, [], None, None
        # Canonical final outputs of the step (plan_run) and the key of the one written last (the completion signal),
        # partial outputs of an earlier run found before the preflight and renamed once it has passed, and the outputs
        # present when the body starts (never renamed by this run).
        self.outputs, self.complete, self.leftovers, self.leftover_number = {}, None, [], None
        self.renamed, self.preexisting = [], set()
        self.roots_path = Path(args.roots).resolve()
        roots_bytes = self.roots_path.read_bytes()
        freeze = json.loads((PROTOCOL_DIR/'revision_freeze.json').read_text(encoding='utf-8'))
        self.roots_sha256 = sha256_bytes(roots_bytes)
        if self.roots_sha256 != freeze['private_roots_manifest']['sha256']:
            raise Refusal('The roots manifest differs from its SHA-256 in the revision freeze.')
        self.roots = json.loads(roots_bytes.decode('utf-8'))
        if Path(self.roots['roots']['CLONE']).resolve() != ROOT:
            raise Refusal('The roots manifest does not map CLONE to this repository.')
        oracle = Path(self.roots['environments'][ORACLE])
        if os.path.normcase(str(Path(sys.executable).resolve())) != os.path.normcase(str(oracle.resolve())):
            raise Refusal('Run this script with ENV_ORACLE.')
        self.revpriv = Path(self.roots['roots']['REVPRIV']).resolve()
        self.selftest_base = self.revpriv/'selftest'
        self.selftest = args.selftest_root is not None
        self.mode = 'selftest' if self.selftest else 'study'
        if self.selftest:
            root = Path(args.selftest_root).resolve()
            if not inside(root, self.selftest_base):
                raise Refusal('The self-test root must be a folder inside REVPRIV/selftest/.')
            self.private_base = root/'private'/arm
            self.public_base = root/'public'/PUBLIC_FOLDER
            if not inside(self.private_base, self.selftest_base) or not inside(self.public_base, self.selftest_base):
                raise Refusal('Self-test outputs must lie inside REVPRIV/selftest/.')
        else:
            given = [name for name in vars(args) if name.startswith('selftest_') and getattr(args, name) is not None]
            if given:
                raise Refusal('Self-test options require --selftest-root.')
            self.private_base = self.revpriv/arm
            self.public_base = ROOT/'results'/'revision_2026_12'/PUBLIC_FOLDER
        if self.private_base.resolve().is_relative_to(ROOT):
            raise Refusal('Private outputs must lie outside the repository.')
        concrete = {str(Path(value)) for value in self.roots['roots'].values()} | \
            {str(Path(value)) for value in self.roots['environments'].values()} | \
            {str(Path.home()), str(self.roots_path), str(Path(sys.executable))}
        self.markers = sorted({form for value in concrete for form in
                               (value, json.dumps(value)[1:-1], value.replace('\\', '/'))})
        self.twin, self.markdown = protocol_records()

    def selftest_input(self, path):
        if not inside(path, self.selftest_base):
            raise Refusal('Self-test inputs must lie inside REVPRIV/selftest/.')
        return Path(path).resolve()

    def confine(self, path):
        """Self-test: the resolved file must lie inside REVPRIV/selftest/ (no link may lead elsewhere)."""
        if self.selftest and not inside(path, self.selftest_base):
            raise Refusal('Self-test inputs must lie inside REVPRIV/selftest/.')
        return path

    def header(self):
        return {'protocol_id': PROTOCOL_ID, 'label': LABEL, 'arm': self.arm, 'step': self.step, 'mode': self.mode,
                **self.exposure, 'run_attempt': self.run_attempt}

    def source_labels(self):
        """Carried in every source's verification, since the shared manifest has exactly five top-level keys."""
        return {'label': LABEL, 'protocol_id': PROTOCOL_ID, 'protocol_section': '7.6', 'mode': self.mode,
                **self.exposure, 'run_attempt': self.run_attempt}

    def console(self, values):
        print(json.dumps({'step': self.step, 'mode': self.mode, 'label': LABEL, **self.exposure, **values}, indent=1),
              flush=True)

    def write_public(self, path, value, allowed=()):
        return write_json(path, value, public=True, markers=self.markers, allowed=allowed)

    def deviations_file(self, args):
        """Study: protocol/revision_2026-12/DEVIATIONS.md. Self-test: a synthetic file inside REVPRIV/selftest/."""
        if self.selftest:
            if getattr(args, 'selftest_deviations', None) is None:
                raise Refusal('A self-test deviation needs --selftest-deviations, a synthetic file inside '
                              'REVPRIV/selftest/.')
            return self.selftest_input(args.selftest_deviations), 'self-test deviations file'
        return ROOT/DEVIATIONS_FILE, DEVIATIONS_FILE

    def plan_run(self, args, prefix, command, frozen=(), outputs=None, complete=None):
        """Code, configuration and the run's place among earlier runs of the step (Section 1.5 item 2). A new run
        after a started one is either a technical retry (--technical-retry-of naming the latest started run:
        an interrupted run or an unexpected exception, identical code and configuration) or a recorded deviation
        (--deviation D<k>); every record of the new run says which, and the final record lists all earlier runs.
        outputs: the step's canonical final outputs, in the order they are written; complete: the key of the output
        written last. Once it exists the step has produced its outputs, which are never overwritten. Canonical outputs
        (or their temporary files) present without it are partial outputs of the latest started run, which ended
        without any record: a first run is refused; a technical retry or deviation rerun renames them to
        '<stem>_attempt<n><suffix>' once its preflight has passed (start), n being the number of that run."""
        self.outputs, self.complete = dict(outputs or {}), complete
        if complete is not None and os.path.lexists(self.outputs[complete]):
            raise Refusal(f'An output of this step already exists ({self.outputs[complete].name}); it is never '
                          'overwritten.')
        self.code = code_sha256(*frozen)
        self.configuration = run_configuration(args, self.roots_sha256)
        history = run_history(self, prefix)
        started = [run for run in history if run['state'] != 'not_started']
        retry_of, deviation = getattr(args, 'technical_retry_of', None), getattr(args, 'deviation', None)
        self.earlier_runs = [{key: value for key, value in run.items() if key != 'stamp'} for run in history]
        present = self.present_outputs()
        if not started:
            if retry_of is not None or deviation is not None:
                raise Refusal('No earlier run of this step was started; --technical-retry-of and --deviation do not '
                              'apply.')
            if present:
                raise Refusal(f'An output of this step already exists ({present[0][2].name}) although no run of the '
                              'step was started; it is never overwritten.')
            self.run_attempt = {'kind': 'first', 'number': 1, 'follows': None, 'deviation': None}
            return
        latest = started[-1]
        written_by = latest['run_attempt'].get('number') if isinstance(latest['run_attempt'], dict) else None
        self.leftovers = present
        self.leftover_number = written_by if type(written_by) is int and written_by >= 1 else len(started)
        follows = {key: latest[key] for key in ('preflight_record', 'preflight_record_sha256', 'state', 'reason_code',
                                                'failure_record', 'failure_record_sha256')}
        if (retry_of is None) == (deviation is None):
            stop = f', {latest["reason_code"]}' if latest['reason_code'] else ''
            partial = (f' Partial outputs of that run are present ({", ".join(item[2].name for item in present)}); the '
                       'new run renames them once its preflight has passed.') if present else ''
            raise Refusal(f'An earlier run of this step was started ({latest["preflight_record"]}: {latest["state"]}'
                          f'{stop}). A new run needs exactly one of --technical-retry-of {latest["preflight_record"]} '
                          '(an infrastructure failure unrelated to the units; identical code and configuration) or '
                          f'--deviation D<k> (an entry of {DEVIATIONS_FILE} that names E2e and {command}, is dated '
                          f'after that run and is cited by no earlier record).{partial}')
        number = len(started)+1
        if retry_of is not None:
            if retry_of != latest['preflight_record']:
                raise Refusal(f'--technical-retry-of must name the latest started run, {latest["preflight_record"]}.')
            if latest['state'] == 'stopped' and latest['reason_code'] not in RETRYABLE_STOPS:
                raise Refusal(f'{latest["preflight_record"]} stopped with {latest["reason_code"]}, a source, archive or '
                              'protocol finding rather than an infrastructure failure; a new run is a recorded deviation.')
            if latest['step_code_sha256'] != self.code:
                raise Refusal('A technical retry uses identical code; the code differs from the run it retries.')
            private = self.private_base/f'{prefix}_preflight_private_{latest["stamp"]}.json'
            earlier = json.loads(private.read_text(encoding='utf-8')).get('configuration') if private.is_file() else None
            if earlier is None or earlier != json_safe(self.configuration):
                raise Refusal('A technical retry uses identical configuration; it differs from the run it retries.')
            self.run_attempt = {'kind': 'technical_retry', 'number': number, 'follows': follows, 'deviation': None}
        else:
            path, name = self.deviations_file(args)
            entry = deviation_entry(path, name, deviation, command, latest['ended_utc'],
                                    cited_deviations(self.public_base))
            self.run_attempt = {'kind': 'deviation_rerun', 'number': number, 'follows': follows, 'deviation': entry}

    def start(self, prefix):
        """The host processes (E2-PR07), preflight() with the committed E2 code (E2_REQUIRED_FILES), the E2 code rule
        and the pre-execution amendment (DEVIATIONS.md, and the CLARIFICATIONS.md section headed E2_SECTION_HEADING,
        record the SHA-256 of E2_PREPARATION_READINGS): recorded publicly (path-free) and privately with the power state
        at the start and the partial outputs found and kept; all must pass unless this is a self-test. The record's
        "passed" is the combined result, so a run refused by any of them was not started and wrote nothing but its
        preflight records. Once it has passed, partial outputs of an earlier run are renamed (plan_run)."""
        if self.code is None or self.run_attempt is None:
            raise RuntimeError('The run was not planned before its preflight.')
        self.power_start = power_state()
        # Host processes first, so that a refused study-mode run starts nothing else and writes no output of the step.
        processes = revision_processes()
        # Git runs without optional index locks: other workflows share the repository.
        os.environ['GIT_OPTIONAL_LOCKS'] = '0'
        try:
            checked, public, private = preflight(self.roots_path, EXPERIMENT, [ORACLE],
                                                 required_files=[ROOT/relative for relative in E2_REQUIRED_FILES])
        except Exception as error:
            checked = False
            public = {'schema': 'radaccord-revision-preflight-1', 'protocol_id': PROTOCOL_ID, 'experiment': EXPERIMENT,
                      'label': LABEL, 'checked_utc': now(), 'passed': False, 'error_type': type(error).__name__}
            private = {'error': repr(error), 'traceback': traceback.format_exc()}
        rule = e2_code_rule(public)
        readings = readings_rule(read_deviations())
        clarification = clarification_rule(read_clarifications())
        found = [{'output': candidate.name, 'location': self.location(candidate),
                  'sha256': sha256_file_or_none(candidate)} for _, _, candidate, _ in self.leftovers]
        passed = bool(checked) and rule['passed'] and readings['passed'] and clarification['passed'] \
            and processes['passed']
        public = {**public, **self.header(), 'step_code_sha256': self.code, 'revision_preflight_passed': bool(checked),
                  'e2_code_rule': rule, 'preparation_readings': readings, 'clarification_section': clarification,
                  'other_revision_processes': processes, 'partial_outputs_found': found,
                  'partial_outputs_kept': self.kept_outputs(), 'power_state_start': self.power_start, 'passed': passed}
        name = f'{prefix}_preflight_{self.stamp}.json'
        digest = self.write_public(self.public_base/name, public)
        write_json(self.private_base/f'{prefix}_preflight_private_{self.stamp}.json',
                   {**private, **self.header(), 'step_code_sha256': self.code, 'configuration': self.configuration,
                    'public_record': name, 'public_record_sha256': digest}, public=False)
        self.console({'preflight_passed': passed, 'revision_preflight_passed': bool(checked),
                      'e2_code_rule_passed': rule['passed'], 'preparation_readings_recorded': readings['passed'],
                      'clarification_section_recorded': clarification['passed'],
                      'other_revision_processes': processes['count'], 'partial_outputs_found': len(found),
                      'checks': public.get('checks'), 'run_attempt': self.run_attempt})
        if not passed and not self.selftest:
            others = 'listing unavailable' if not processes['listing_available'] else processes['count']
            raise Refusal('Preflight failed (revision preflight passed: '
                          f'{bool(checked)}; E2 code rule passed: {rule["passed"]}; preparation readings recorded in '
                          f'{DEVIATIONS_FILE}: {readings["passed"]}, SHA-256 {readings["readings_sha256"]}, print the '
                          'entry with e2_plans.py --print-amendment; recorded in the section '
                          f'"{E2_SECTION_HEADING}" of {CLARIFICATIONS_FILE}: {clarification["passed"]}; other revision '
                          f'processes on the host: {others}); the step was not started.')
        self.started = True
        self.renamed = self.rename_outputs(self.leftovers, self.leftover_number) if self.leftovers else []
        self.preexisting = {candidate for _, _, candidate, _ in self.present_outputs()}
        self.preflight = {'record': name, 'record_sha256': digest, 'passed': passed,
                          'code_commit': public.get('code_commit'),
                          'preparation_readings_sha256': readings['readings_sha256'],
                          'preparation_readings_recorded_in': readings['recorded_in']}
        return self.preflight

    def location(self, path):
        return 'public' if inside(path, self.public_base) else 'private'

    def present_outputs(self):
        """(key, canonical path, present file, temporary) of every canonical output of the step, and of its temporary
        file '<name>.tmp', that exists now, in the order the outputs are written."""
        present = []
        for key, path in self.outputs.items():
            for temporary in (False, True):
                candidate = path.with_name(path.name+'.tmp') if temporary else path
                if os.path.lexists(candidate):
                    present.append((key, path, candidate, temporary))
        return present

    def kept_outputs(self):
        """Files of the step kept under '<stem>_attempt<n><suffix>' names (also '_<k>' and '.tmp' variants), with their
        SHA-256, so that every preflight record lists what earlier runs left behind."""
        kept = []
        for path in self.outputs.values():
            pattern = re.compile(re.escape(path.stem)+r'_attempt([1-9][0-9]*)(?:_[0-9]+)?'+re.escape(path.suffix)
                                 + r'(?:\.tmp)?')
            for candidate in sorted(path.parent.glob(f'{path.stem}_attempt*')) if path.parent.is_dir() else []:
                match = pattern.fullmatch(candidate.name)
                if match:
                    kept.append({'file': candidate.name, 'location': self.location(candidate),
                                 'attempt': int(match.group(1)), 'sha256': sha256_file_or_none(candidate)})
        return kept

    def rename_outputs(self, present, number):
        """Rename each present canonical output (or temporary file) to '<stem>_attempt<n><suffix>' ('.tmp' kept; a
        name already taken gets '_<k>'); the files themselves are not changed. Never raises: a file that cannot be
        renamed is listed with its error type."""
        renamed = []
        for _, path, candidate, temporary in present:
            entry = {'output': candidate.name, 'location': self.location(candidate), 'sha256': None,
                     'renamed_to': None, 'error_type': None}
            try:
                entry['sha256'] = sha256_file_or_none(candidate)
                for variant in range(1, 1000):
                    tail = f'_{variant}' if variant > 1 else ''
                    destination = path.with_name(f'{path.stem}_attempt{number}{tail}{path.suffix}'
                                                 + ('.tmp' if temporary else ''))
                    if not os.path.lexists(destination):
                        break
                else:
                    raise FileExistsError('no free attempt name')
                rename_new(candidate, destination)
                entry['renamed_to'] = destination.name
            except Exception as error:
                entry['error_type'] = type(error).__name__
            renamed.append(entry)
        return renamed

    def keep_partial(self):
        """A run that stops or is interrupted after its preflight renames every canonical output it has written, and
        the temporary file of an output it was writing, to '<stem>_attempt<n><suffix>' (n: its run number), so that a
        technical retry or deviation rerun writes fresh canonical names (E2-PR07). Once the output written last (the
        completion signal) exists, the step has produced its outputs: they are final and nothing is renamed. Never
        raises."""
        try:
            if not self.started or not self.outputs:
                return []
            if self.complete is not None and os.path.lexists(self.outputs[self.complete]):
                return []
            present = [item for item in self.present_outputs() if item[2] not in self.preexisting]
            return self.rename_outputs(present, (self.run_attempt or {}).get('number'))
        except Exception as error:
            return [{'output': None, 'renamed_to': None, 'error_type': type(error).__name__}]

    def power(self):
        """Section 1.5 item 7 (descriptive): the power state at the start of the step and now."""
        return {'start': self.power_start, 'end': power_state()}

    def failure(self, prefix, failure, renamed=()):
        """The failure record of a run that stopped after its preflight; it lists the partial outputs of an earlier
        run renamed when this run started and the outputs of this run renamed when it stopped."""
        record = {'schema': 'radaccord-revision-e2e-failure-1', **self.header(), 'utc': now(), 'status': 'stopped',
                  'reason_code': failure.reason, 'details': failure.public, 'power_state': self.power(),
                  'partial_outputs_renamed_at_start': self.renamed, 'outputs_renamed_at_stop': list(renamed)}
        try:
            self.write_public(self.public_base/f'{prefix}_failure_{self.stamp}.json', record)
        except ValueError:
            self.write_public(self.public_base/f'{prefix}_failure_{self.stamp}.json', {**record, 'details': {}})
        write_json(self.private_base/f'{prefix}_failure_private_{self.stamp}.json',
                   {**record, 'private': failure.private}, public=False)
        self.console({'status': 'stopped', 'reason_code': failure.reason,
                      'outputs_renamed_at_stop': [entry.get('renamed_to') for entry in renamed]})
        return failure.exit_code

    def guarded(self, prefix, function):
        """The body of a started run. A stop (StepFailure or an unexpected exception) writes a failure record; a
        refusal or an interruption (KeyboardInterrupt, SystemExit) ends the run without one. In every case the canonical
        outputs this run has written are renamed first (keep_partial); the failure record lists them, and the next
        preflight record lists every kept file."""
        try:
            return function()
        except StepFailure as failure:
            return self.failure(prefix, failure, self.keep_partial())
        except Refusal:
            self.keep_partial()
            raise
        except Exception as error:
            stop = StepFailure('unexpected_exception', {'exception_type': type(error).__name__},
                               {'traceback': traceback.format_exc()})
            return self.failure(prefix, stop, self.keep_partial())
        except BaseException:
            self.keep_partial()
            raise


def refuse_existing(*paths):
    for path in paths:
        if Path(path).exists():
            raise Refusal(f'An output of this step already exists ({Path(path).name}); it is never overwritten.')


def code_sha256(*frozen):
    files = list(CODE_FILES)+[FROZEN_SCRIPTS[name][0] for name in frozen]
    return {relative: sha256_file(ROOT/relative) for relative in files}


def receipt_of(manifest):
    return {**manifest, 'sources': [{key: value for key, value in source.items() if key not in ('image', 'mask')}
                                    for source in manifest['sources']]}


def write_prepared(ctx, manifest, record, manifest_path, receipt_path, record_path):
    """Manifest (private) and receipt (public) have exactly the shared top-level keys. The preparation record
    (public) holds the labels, preflight, provenance and summary and binds the receipt and manifest by SHA-256.
    Both public files are checked before anything is written, with the plan builder's path rule (no
    look-behind) and the concrete private roots of the roots manifest."""
    if set(manifest) != {'schema', 'arm', 'created_utc', 'code_sha256', 'sources'}:
        raise RuntimeError('The prepared manifest must have exactly the shared top-level keys.')
    receipt = receipt_of(manifest)
    assert_public_text(json.dumps(json_safe([receipt, record])), ctx.markers)
    write_json(manifest_path, manifest, public=False)
    receipt_sha = ctx.write_public(receipt_path, receipt)
    record = {**record, 'receipt': receipt_path.name, 'receipt_sha256': receipt_sha,
              'private_manifest_sha256': sha256_file(manifest_path)}
    return receipt_sha, ctx.write_public(record_path, record)


# ---------------------------------------------------------------- eligibility

def label_statistics(mask_path):
    """Voxel count and bounding-box extent (index axes of the stored array) of mask == L, for L = 1 and 2."""
    mask = nib.load(mask_path)
    if len(mask.shape) != 3:
        return None
    values = np.asanyarray(mask.dataobj)
    statistics = {}
    for label in LABELS:
        roi = values == label
        voxels = int(np.count_nonzero(roi))
        extent = [int(axis.max()-axis.min()+1) for axis in np.nonzero(roi)] if voxels else [0, 0, 0]
        reasons = []
        if voxels < MIN_VOXELS:
            reasons.append('mask:foreground_fewer_than_8_voxels')
        if voxels and min(extent) < MIN_EXTENT:
            reasons.append('mask:foreground_not_3d_extent')
        statistics[str(label)] = {'voxels': voxels, 'bbox_extent': extent, 'reasons': reasons}
    return statistics


def assess(select, image_path, mask_path, mask_available=True):
    """Frozen inspect() with its label-1 support criterion replaced by the per-label criterion. inspect() checks
    each file's header on its own and records source_read_failed for a file it cannot read, so it is run even
    when one file is missing; the per-label statistics need the mask."""
    frozen_reasons, frozen_details = select.inspect(Path(image_path), Path(mask_path))
    domain = sorted(set(frozen_reasons)-LABEL1_REASONS)
    details = {key: value for key, value in frozen_details.items() if key not in LABEL1_DETAILS}
    if not mask_available:
        return domain, details, None, False
    try:
        statistics, failed = label_statistics(mask_path), False
    except Exception:
        statistics, failed = None, True
    if statistics is not None and 'foreground_voxels' in frozen_details:
        first = statistics['1']
        if (frozen_details['foreground_voxels'] != first['voxels']
                or sorted(set(frozen_reasons) & LABEL1_REASONS) != sorted(first['reasons'])
                or frozen_details.get('foreground_bbox_extent_voxels', [0, 0, 0]) != first['bbox_extent']):
            raise RuntimeError('The per-label statistics disagree with the frozen label-1 computation.')
    return domain, details, statistics, failed


def label_entries(category, statistics, failed):
    """labels[L] of a source with reason_code category. A label of an ineligible source carries the category of
    the source; otherwise the frozen label-1 codes apply to label L (content:eligibility_read_failed when the
    statistics could not be read). The label's own codes are returned for verification.eligibility.label_reasons."""
    entries, reasons = {}, {}
    for label in (str(value) for value in LABELS):
        if statistics is None:
            own, voxels, extent = (['content:eligibility_read_failed'] if failed else []), None, None
        else:
            own, voxels, extent = list(statistics[label]['reasons']), statistics[label]['voxels'], \
                statistics[label]['bbox_extent']
        eligible = statistics is not None and category is None and not own
        code = None if eligible else (category if category is not None else
                                      (own[0] if own else 'content:eligibility_read_failed'))
        entries[label] = {'eligible': eligible, 'voxels': voxels, 'bbox_extent': extent, 'reason_code': code}
        reasons[label] = own
    return entries, reasons


def ordered_reasons(preparation, domain):
    return [code for code in PREPARATION_REASONS if code in preparation]+sorted(set(domain)-set(preparation))


def reason_category(reasons):
    """reason_code of a Task05_Prostate source with these specific codes (REASON_CODE_RULE): null, source_excluded
    or preparation_or_verification_failed."""
    if not reasons:
        return None
    return PREPARATION_FAILED if set(reasons) & set(T2_PREPARATION_REASONS) else SOURCE_EXCLUDED


def summary(sources):
    return {'sources': len(sources), 'source_eligible': sum(source['eligible'] for source in sources),
            'units_planned_per_label': {str(label): len(sources) for label in LABELS},
            'units_eligible_per_label': {str(label): sum(source['labels'][str(label)]['eligible'] for source in sources)
                                         for label in LABELS}}


# ---------------------------------------------------------------- hippocampus

def selection_key(basename):
    return hashlib.sha256(f'{SALT}|{HIPPOCAMPUS}|{basename}'.encode('utf-8')).hexdigest()


def selftest_hashes(path, rows):
    values = json.loads(Path(path).read_text(encoding='utf-8'))
    wanted = {row['source']+'.nii.gz' for row in rows}
    if set(values) != wanted or any(not re.fullmatch('[0-9a-f]{64}', str(values[name].get(kind, '')))
                                    for name in values for kind in ('image_sha256', 'label_sha256')):
        raise Refusal('The self-test hashes must list the 24 C.5 basenames with image and label SHA-256.')
    released = {row[kind] for row in rows for kind in ('image_sha256', 'label_sha256')}
    if any(values[name][kind] in released for name in values for kind in ('image_sha256', 'label_sha256')):
        raise Refusal('A self-test uses synthetic files only; a released C.5 hash is refused.')
    return {name: (values[name]['image_sha256'], values[name]['label_sha256']) for name in values}


def hippocampus_inputs(ctx, args, rows):
    """Study: UPG and the C.5 file hashes. Self-test: synthetic folder and hashes inside REVPRIV/selftest/; the
    Task04_Hippocampus folder must also resolve inside it (each file is checked again before it is hashed)."""
    if ctx.selftest:
        if args.selftest_upg is None or args.selftest_hashes is None:
            raise Refusal('A Hippocampus self-test needs --selftest-upg and --selftest-hashes.')
        expected = selftest_hashes(ctx.selftest_input(args.selftest_hashes), rows)
        data_root = ctx.selftest_input(args.selftest_upg)/HIPPOCAMPUS
        ctx.confine(data_root)
        return data_root, expected, 'self-test hashes of synthetic files'
    expected = {row['source']+'.nii.gz': (row['image_sha256'], row['label_sha256']) for row in rows}
    return Path(ctx.roots['roots']['UPG']).resolve()/HIPPOCAMPUS, expected, 'Appendix C.5'


def run_hippocampus(args):
    ctx = Context(args, HIPPOCAMPUS_ARM, 'hippocampus', HIPPOCAMPUS_EXPOSURE)
    # In the order they are written; the public preparation record, written last, is the completion signal.
    outputs = {'manifest': ctx.private_base/'prepared_manifest.json',
               'receipt': ctx.public_base/'hippocampus_prepared_receipt.json',
               'record': ctx.public_base/'hippocampus_preparation_record.json'}
    rows, excluded, protocol_checks = hippocampus_protocol(ctx.twin, ctx.markdown)
    select = load_frozen('select', ctx.twin)
    data_root, expected, hash_source = hippocampus_inputs(ctx, args, rows)
    ctx.plan_run(args, 'hippocampus', 'hippocampus', frozen=('select',), outputs=outputs, complete='record')
    ctx.start('hippocampus')
    return ctx.guarded('hippocampus', lambda: hippocampus_body(
        ctx, select, rows, excluded, protocol_checks, expected, hash_source, data_root, outputs))


def hippocampus_body(ctx, select, rows, excluded, protocol_checks, expected, hash_source, data_root, outputs):
    data = read_regular_file(ctx.confine(data_root/'dataset.json'), MAX_DATASET_JSON_BYTES, 'dataset_json_unreadable')
    if sha256_bytes(data) != HIPPOCAMPUS_DATASET_SHA256:
        raise ProtocolError('dataset_json_hash_mismatch', {'observed_sha256': sha256_bytes(data),
                                                           'expected_sha256': HIPPOCAMPUS_DATASET_SHA256})
    document = strict_json(data)
    names = label_names(document)
    if names != HIPPOCAMPUS_LABEL_NAMES:
        raise ProtocolError('label_names_differ', {'observed': names, 'expected': HIPPOCAMPUS_LABEL_NAMES})
    pairs = {pair['source_basename']: pair for pair in training_pairs(document)}
    excluded_names = {name+'.nii.gz' for name in excluded}
    if len(pairs) != HIPPOCAMPUS_COUNTS['training_pairs'] or not excluded_names <= set(pairs):
        raise ProtocolError('training_pairs_differ', {'training_pairs': len(pairs)})
    pool = sorted((selection_key(name), name) for name in pairs if name not in excluded_names)
    recomputed = [{'rank': rank, 'source': name.removesuffix('.nii.gz'), 'selection_key': key}
                  for rank, (key, name) in enumerate(pool[:HIPPOCAMPUS_COUNTS['selected']], 1)]
    frozen = [{key: row[key] for key in ('rank', 'source', 'selection_key')} for row in rows]
    if len(pool) != HIPPOCAMPUS_COUNTS['pool'] or recomputed != frozen:
        raise ProtocolError('recomputed_selection_differs_from_appendix_c5', {'pool': len(pool)})

    # Inventory: every selected file is located (self-test: inside REVPRIV/selftest/), then hashed and compared
    # before any voxel is read.
    located, observed, mismatches = {}, {}, []
    for row in rows:
        pair = pairs[row['source']+'.nii.gz']
        located[pair['source_basename']] = (ctx.confine(contained(data_root, pair['image_parts'])),
                                            ctx.confine(contained(data_root, pair['label_parts'])))
    for row in rows:
        name = row['source']+'.nii.gz'
        observed[name] = tuple(sha256_file_or_none(path) for path in located[name])
        for kind, seen, wanted in zip(('image', 'label'), observed[name], expected[name]):
            if seen != wanted:
                mismatches.append({'id': f'{HIPPOCAMPUS}_{row["source"]}', 'kind': kind, 'expected_sha256': wanted,
                                   'observed_sha256': seen})
    if mismatches:
        raise SourceIntegrityError('source_hash_mismatch', {'mismatches': mismatches, 'expected_from': hash_source})

    sources = []
    for row in rows:
        name = row['source']+'.nii.gz'
        image_path, label_path = located[name]
        # Section 7.6: eligibility per label only. The frozen source-domain codes are recorded as information; they
        # exclude no source and no unit (every source is source-eligible with reason_code null).
        domain, details, statistics, failed = assess(select, image_path, label_path)
        labels, label_reasons = label_entries(None, statistics, failed)
        if tuple(sha256_file_or_none(path) for path in located[name]) != observed[name]:
            raise SourceIntegrityError('source_changed_during_preparation', {'id': f'{HIPPOCAMPUS}_{row["source"]}'})
        image_sha, label_sha = observed[name]
        sources.append({
            'id': f'{HIPPOCAMPUS}_{row["source"]}', 'collection': HIPPOCAMPUS, 'source_basename': name,
            'modality': 'mr', 'selection_rank': row['rank'], 'context_mm': None,
            'image': str(image_path), 'mask': str(label_path),
            'image_sha256': image_sha, 'mask_sha256': label_sha,
            'source_image_sha256': image_sha, 'source_mask_sha256': label_sha,
            'eligible': True, 'reason_code': None, 'labels': labels,
            'verification': {
                **ctx.source_labels(), 'extent': 'full released subvolume, no crop',
                'selection': {'rank': row['rank'], 'selection_key': row['selection_key'],
                              'recomputed_selection_key': selection_key(name), 'recomputed_key_equal': True},
                'source_hashes': {'expected_from': hash_source, 'image_equal': True, 'label_equal': True,
                                  'unchanged_after_reading': True},
                'label_names': HIPPOCAMPUS_LABEL_NAMES,
                'eligibility': {'source_reasons': [], 'label_reasons': label_reasons,
                                'frozen_source_domain_codes': sorted(set(domain)), 'frozen_details': details},
                'attempt_labels': [int(label) for label, entry in labels.items() if entry['eligible']],
            },
        })
    manifest = {'schema': SCHEMA, 'arm': HIPPOCAMPUS_ARM, 'created_utc': now(), 'code_sha256': ctx.code,
                'sources': sources}
    record = {
        'schema': RECORD_SCHEMA, **ctx.header(), 'protocol_section': '7.6', 'created_utc': manifest['created_utc'],
        'preflight': ctx.preflight, 'code_sha256': manifest['code_sha256'], 'earlier_runs': ctx.earlier_runs,
        'provenance': {
            'collection': HIPPOCAMPUS, 'dataset_json_sha256': HIPPOCAMPUS_DATASET_SHA256,
            'dataset_json_equal_to_appendix_c5': True, 'label_names': names, 'label_names_equal_to_protocol': True,
            'training_pairs': len(pairs), 'pool': len(pool), 'excluded': excluded,
            'selection': {'key_format': f'{SALT}|{HIPPOCAMPUS}|BASENAME', 'order': 'ascending; ties by basename',
                          'selected': len(rows), 'recomputed_equal_to_appendix_c5': True,
                          'protocol_checks': protocol_checks},
            'file_hashes_expected_from': hash_source, 'files_hashed_before_any_voxel_read': 2*len(rows),
            'disclosure': HIPPOCAMPUS_DISCLOSURE, 'extent': 'full released subvolumes, no crop',
            'eligibility_rule': HIPPOCAMPUS_ELIGIBILITY_RULE, 'reason_code_rule': HIPPOCAMPUS_REASON_CODE_RULE,
            'unit_rule': UNIT_RULE, 'roi_definition': ROI_DEFINITION,
            'sources_with_frozen_source_domain_codes': sum(bool(source['verification']['eligibility'][
                'frozen_source_domain_codes']) for source in sources)},
        'summary': summary(sources), 'partial_outputs_renamed_at_start': ctx.renamed, 'power_state': ctx.power(),
    }
    receipt_sha, record_sha = write_prepared(ctx, manifest, record, outputs['manifest'], outputs['receipt'],
                                             outputs['record'])
    write_json(ctx.private_base/f'hippocampus_run_private_{ctx.stamp}.json', {
        **ctx.header(), 'upg_task_folder': str(data_root), 'roots_path': str(ctx.roots_path),
        'interpreter': sys.executable, 'outputs': {key: str(path) for key, path in outputs.items()},
        'receipt_sha256': receipt_sha, 'record_sha256': record_sha,
        'manifest_sha256': sha256_file(outputs['manifest'])}, public=False)
    ctx.console({'status': 'prepared', 'summary': record['summary'], 'receipt_sha256': receipt_sha})
    return 0


# ---------------------------------------------------------------- prostate: download

RECORDED_HEADERS = ('Content-Length', 'Last-Modified', 'ETag')


def recorded_headers(headers):
    return None if headers is None else {key: headers.get(key) for key in RECORDED_HEADERS}


class RefuseRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect could lead to another host or mirror; it is refused, not followed. Its Content-Length,
    Last-Modified and ETag headers are recorded publicly and its Location only privately."""

    def redirect_request(self, request, fp, code, message, headers, new_url):
        raise DownloadError('redirect_refused', code, {'redirect_location': new_url}, recorded_headers(headers))


def fetch(url, folder, direct):
    """One GET; the body is streamed to <folder>/Task05_Prostate.tar.part while MD5 and SHA-256 are computed."""
    handlers = [RefuseRedirect(), urllib.request.HTTPSHandler(context=ssl.create_default_context())]
    if direct:
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)
    opener.addheaders = []
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT}, method='GET')
    partial = folder/(ARCHIVE_NAME+'.part')
    result = {'accessed_utc': now(), 'http_status': None, 'response_headers': None, 'bytes': 0, 'md5': None,
              'sha256': None, 'reason_code': None, 'error_type': None, 'private_error': None}
    md5, sha = hashlib.md5(usedforsecurity=False), hashlib.sha256()
    try:
        with opener.open(request, timeout=READ_TIMEOUT_SECONDS) as response:
            result['http_status'] = response.status
            result['response_headers'] = recorded_headers(response.headers)
            if response.status != 200:
                raise DownloadError('http_status')
            if response.geturl() != url:
                raise DownloadError('redirect_refused')
            declared = result['response_headers']['Content-Length']
            declared = int(declared) if declared is not None and re.fullmatch('[0-9]{1,15}', declared) else None
            if declared is not None and declared > MAX_ARCHIVE_BYTES:
                raise DownloadError('archive_too_large')
            with partial.open('xb') as output:
                while True:
                    block = response.read(1024 * 1024)
                    if not block:
                        break
                    result['bytes'] += len(block)
                    if result['bytes'] > MAX_ARCHIVE_BYTES:
                        raise DownloadError('archive_too_large')
                    md5.update(block)
                    sha.update(block)
                    output.write(block)
                output.flush()
                os.fsync(output.fileno())
            if declared is not None and result['bytes'] != declared:
                raise DownloadError('size_differs_from_content_length')
            if result['response_headers']['Content-Length'] is not None and declared is None:
                raise DownloadError('content_length_invalid')
        result['md5'], result['sha256'] = md5.hexdigest(), sha.hexdigest()
    except DownloadError as error:
        result.update(reason_code=error.reason, error_type='DownloadError', private_error=error.private)
        if error.http_status is not None:
            result['http_status'] = error.http_status
        if error.headers is not None:
            result['response_headers'] = error.headers
    except urllib.error.HTTPError as error:
        result.update(reason_code='http_status', error_type=type(error).__name__, http_status=error.code,
                      response_headers=recorded_headers(error.headers), private_error=repr(error))
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as error:
        result.update(reason_code='transport_failed', error_type=type(error).__name__, private_error=repr(error))
    result['completed_utc'] = now()
    return result, partial


def attempt_folder(ctx, attempt):
    return ctx.private_base/f'download_attempt{attempt}'


def public_download_name(attempt):
    return 'prostate_download_record.json' if attempt == 1 else f'prostate_download_record_attempt{attempt}.json'


def download_target(ctx, args):
    """Study: the protocol URL and pinned MD5. Self-test: only http://127.0.0.1 and the synthetic archive's MD5."""
    if not ctx.selftest:
        return PROSTATE_URL, PROSTATE_MD5
    if args.selftest_url is None or args.selftest_md5 is None:
        raise Refusal('A download self-test needs --selftest-url and --selftest-md5.')
    if not SELFTEST_URL.fullmatch(args.selftest_url) or not re.fullmatch('[0-9a-f]{32}', args.selftest_md5):
        raise Refusal('A self-test downloads only from http://127.0.0.1 with a 32-digit MD5.')
    return args.selftest_url, args.selftest_md5


def download_history(ctx, attempt):
    """Attempts 1..attempt-1 and their final states: the status of the attempt's private download record, or else
    the state of its started run (stopped, or started_without_record for an interrupted attempt)."""
    runs = {}
    for run in run_history(ctx, 'prostate_download'):
        number = run['run_attempt'].get('number') if isinstance(run['run_attempt'], dict) else None
        if run['state'] != 'not_started' and isinstance(number, int):
            runs.setdefault(number, []).append(run)
    history = []
    for number in range(1, attempt):
        record_path = attempt_folder(ctx, number)/'download_record.json'
        public = ctx.public_base/public_download_name(number)
        started = runs.get(number, [])
        entry = {'attempt': number, 'preflight_records': [run['preflight_record'] for run in started],
                 'public_record': public.name if public.is_file() else None,
                 'public_record_sha256': sha256_file(public) if public.is_file() else None}
        if record_path.is_file():
            record = json.loads(record_path.read_text(encoding='utf-8'))
            entry.update(state=record.get('status'), reason_code=record.get('reason_code'),
                         deviation=record.get('deviation'), ended_utc=record.get('completed_utc'))
        elif started:
            entry.update(state=started[-1]['state'], reason_code=started[-1]['reason_code'], deviation=None,
                         ended_utc=started[-1]['ended_utc'])
        else:
            entry.update(state='started_without_record', reason_code=None, deviation=None, ended_utc=None)
        history.append(entry)
    return history, set(runs)


def run_download(args):
    ctx = Context(args, PROSTATE_ARM, 'prostate-download', PROSTATE_EXPOSURE)
    protocol_checks, scoping_bytes = prostate_protocol(ctx.twin, ctx.markdown)
    attempt = args.attempt
    if attempt < 1:
        raise Refusal('The attempt number starts at 1.')
    if attempt == 1 and args.deviation is not None:
        raise Refusal('The first attempt takes no deviation identifier.')
    if attempt > 1 and args.deviation is None:
        raise Refusal(f'A second attempt requires --deviation D<k>, an entry of {DEVIATIONS_FILE} that names E2e and '
                      'prostate-download, is dated after the previous attempt ended and is cited by no earlier record '
                      '(Section 7.6: any second attempt is a recorded deviation).')
    history, started = download_history(ctx, attempt)
    started |= {number for number in range(1, attempt+1) if attempt_folder(ctx, number).is_dir()}
    if attempt in started:
        raise Refusal('This attempt was already started; a new attempt takes the next number and a recorded deviation.')
    if attempt > 1 and attempt-1 not in started:
        raise Refusal('Attempts are numbered without gaps.')
    for earlier in range(1, attempt):
        record = attempt_folder(ctx, earlier)/'download_record.json'
        if record.is_file() and json.loads(record.read_text(encoding='utf-8')).get('status') == 'verified':
            raise Refusal('A verified archive already exists; no further download is made.')
    folder = attempt_folder(ctx, attempt)
    public_path = ctx.public_base/public_download_name(attempt)
    refuse_existing(folder, public_path)
    url, expected_md5 = download_target(ctx, args)
    ctx.code, ctx.configuration, ctx.earlier_runs = code_sha256(), run_configuration(args, ctx.roots_sha256), history
    if attempt == 1:
        ctx.run_attempt = {'kind': 'first', 'number': 1, 'follows': None, 'deviation': None}
    else:
        previous = history[-1]
        path, name = ctx.deviations_file(args)
        entry = deviation_entry(path, name, args.deviation, 'prostate-download', previous['ended_utc'],
                                cited_deviations(ctx.public_base))
        ctx.run_attempt = {'kind': 'deviation_rerun', 'number': attempt, 'deviation': entry,
                           'follows': {key: previous[key] for key in ('attempt', 'state', 'reason_code', 'public_record',
                                                                      'public_record_sha256')}}
    ctx.start('prostate_download')
    return ctx.guarded('prostate_download', lambda: download_body(
        ctx, url, expected_md5, attempt, args.deviation, folder, public_path, protocol_checks, scoping_bytes))


def download_body(ctx, url, expected_md5, attempt, deviation, folder, public_path, protocol_checks, scoping_bytes):
    folder.mkdir(parents=True, exist_ok=False)
    result, partial = fetch(url, folder, direct=ctx.selftest)
    private_error = result.pop('private_error')
    if result['reason_code'] is None:
        if result['md5'] == expected_md5:
            rename_new(partial, folder/ARCHIVE_NAME)
            status, archive = 'verified', ARCHIVE_NAME
        else:
            rename_new(partial, folder/(ARCHIVE_NAME+'.md5_mismatch'))
            status, archive = 'md5_mismatch', ARCHIVE_NAME+'.md5_mismatch'
    else:
        status, archive = 'failed', (partial.name if partial.exists() else None)
    # Whatever bytes are kept (archive, .md5_mismatch or .part) are hashed from the file itself.
    kept = None
    if archive is not None:
        size, md5, sha = archive_digests(folder/archive)
        kept = {'file': archive, 'bytes': size, 'md5': md5, 'sha256': sha}
    record = {
        'schema': 'radaccord-revision-e2e-download-1', **ctx.header(), 'protocol_section': '7.6',
        'collection': PROSTATE, 'attempt': attempt, 'deviation': deviation, 'url': url,
        'url_source': f'MSD AWS mirror listed in MONAI commit {MONAI_COMMIT} (protocol Section 7.6)',
        'request': {'method': 'GET', 'headers_set': {'User-Agent': USER_AGENT},
                    'library': 'urllib.request of Python '+sys.version.split()[0],
                    'redirects': 'refused', 'retries': 0, 'cookies_or_credentials': 'none',
                    'proxy': 'none (self-test, direct to 127.0.0.1)' if ctx.selftest else 'system default',
                    'personal_data_sent': False},
        **result, 'md5_expected': expected_md5,
        'md5_equal': result['md5'] == expected_md5 if result['md5'] else False,
        'status': status, 'archive_file': archive, 'kept_file': kept, 'earlier_attempts': ctx.earlier_runs,
        'scoping_head_request_bytes_informational': scoping_bytes,
        'protocol_checks': protocol_checks, 'preflight': ctx.preflight, 'power_state': ctx.power(),
        'rule': 'The MD5 is binding. On a mismatch the step stops; there is no retry and no other mirror. Any second '
                'attempt is a recorded deviation.',
    }
    public_sha = ctx.write_public(public_path, record, allowed=(url,))
    write_json(folder/'download_record.json', {**record, 'public_record': public_path.name,
                                               'public_record_sha256': public_sha,
                                               'private_error': private_error, 'folder': str(folder)}, public=False)
    ctx.console({'status': status, 'bytes': result['bytes'], 'md5_equal': record['md5_equal'],
                 'reason_code': result['reason_code']})
    return {'verified': 0, 'md5_mismatch': 3}.get(status, 2)


# ---------------------------------------------------------------- prostate: safe extraction and inventory

def unsafe_windows_part(part):
    return (any(character in WINDOWS_FORBIDDEN or ord(character) < 32 or ord(character) == 127 for character in part)
            or part.endswith(('.', ' ')) or bool(WINDOWS_RESERVED.fullmatch(part)))


def validate_members(members, root_name=PROSTATE, max_total_bytes=MAX_EXTRACTED_BYTES):
    """The frozen safe-extraction policy, applied to every member before anything is written."""
    selected, ignored, seen, total = [], [], set(), 0
    for index, member in enumerate(members):
        name = member.name
        if not isinstance(name, str) or not name:
            raise UnsafeArchive('empty_member_name', index, name)
        if '\x00' in name or '\\' in name or ':' in name:
            raise UnsafeArchive('unsafe_member_path', index, name)
        path = PurePosixPath(name)
        if path.is_absolute():
            raise UnsafeArchive('absolute_member_path', index, name)
        if '..' in path.parts:
            raise UnsafeArchive('traversal_member_path', index, name)
        if not (member.isfile() or member.isdir()):
            raise UnsafeArchive('link_or_special_member', index, name)
        if member.isfile() and member.issparse():
            raise UnsafeArchive('sparse_member', index, name)
        key = path.as_posix().casefold()
        if key in seen:
            raise UnsafeArchive('duplicate_member_destination', index, name)
        seen.add(key)
        if not path.parts:
            continue
        if any(part.startswith('._') or part in APPLE_METADATA for part in path.parts):
            ignored.append(path.as_posix())
            continue
        if path.parts[0] != root_name:
            raise UnsafeArchive('unexpected_archive_root', index, name)
        if any(unsafe_windows_part(part) for part in path.parts):
            raise UnsafeArchive('unsafe_windows_name', index, name)
        if member.isfile():
            if member.size < 0:
                raise UnsafeArchive('member_size_invalid', index, name)
            total += member.size
            if total > max_total_bytes:
                raise UnsafeArchive('extracted_size_exceeds_cap', index, name)
        selected.append((member, path.parts[1:]))
    return selected, ignored


def extract_members(tar, selected, folder):
    """Member by member into the new empty folder; regular files are opened exclusively and size-checked."""
    base = folder.resolve()
    extracted = []
    for member, parts in selected:
        destination = folder.joinpath(*parts)
        resolved = destination.resolve()
        if resolved != base and not resolved.is_relative_to(base):
            raise UnsafeArchive('extraction_escaped_folder', None, member.name)
        if member.isdir():
            destination.mkdir(parents=True, exist_ok=True)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        source = tar.extractfile(member)
        if source is None:
            raise UnsafeArchive('member_not_readable', None, member.name)
        digest, size = hashlib.sha256(), 0
        with source, destination.open('xb') as output:
            while True:
                block = source.read(4 * 1024 * 1024)
                if not block:
                    break
                size += len(block)
                if size > member.size:
                    raise UnsafeArchive('member_size_mismatch', None, member.name)
                digest.update(block)
                output.write(block)
        if size != member.size:
            raise UnsafeArchive('member_size_mismatch', None, member.name)
        extracted.append({'member': '/'.join(parts), 'bytes': size, 'sha256': digest.hexdigest()})
    return extracted


PRIVATE_ONLY_KEYS = {
    'download': ('public_record', 'public_record_sha256', 'private_error', 'folder'),
    'extraction': ('public_record_sha256', 'extracted_root', 'platform_metadata_members'),
    'inventory': ('public_record_sha256', 'extracted_root', 'extraction_record_sha256'),
}


def equals_public(private, kind, public_path):
    """The private twin of a public record, without its private-only keys, must equal the public record, whose
    SHA-256 the private twin holds; only then is its content used."""
    if sha256_file_or_none(public_path) != private.get('public_record_sha256'):
        return False
    public = json.loads(Path(public_path).read_text(encoding='utf-8'))
    return {key: value for key, value in private.items() if key not in PRIVATE_ONLY_KEYS[kind]} == public


def verified_download(ctx, attempt, expected_md5):
    folder = attempt_folder(ctx, attempt)
    record_path = folder/'download_record.json'
    if not record_path.is_file():
        raise Refusal('No download record exists for this attempt.')
    record = json.loads(record_path.read_text(encoding='utf-8'))
    archive = folder/ARCHIVE_NAME
    if record.get('status') != 'verified' or record.get('mode') != ctx.mode or record.get('attempt') != attempt \
            or record.get('md5') != expected_md5 or record.get('md5_expected') != expected_md5 \
            or not archive.is_file() or archive.is_symlink():
        raise Refusal('The download of this attempt is not a verified archive; nothing is extracted.')
    if record.get('public_record') != public_download_name(attempt) or \
            not equals_public(record, 'download', ctx.public_base/public_download_name(attempt)):
        raise Refusal('The private download record differs from the public download record; nothing is extracted.')
    return record, archive


def archive_digests(path):
    md5, sha, size = hashlib.md5(usedforsecurity=False), hashlib.sha256(), 0
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            md5.update(block)
            sha.update(block)
            size += len(block)
    return size, md5.hexdigest(), sha.hexdigest()


def run_extract(args):
    ctx = Context(args, PROSTATE_ARM, 'prostate-extract', PROSTATE_EXPOSURE)
    prostate_protocol(ctx.twin, ctx.markdown)
    if ctx.selftest:
        if args.selftest_md5 is None or not re.fullmatch('[0-9a-f]{32}', args.selftest_md5):
            raise Refusal('An extraction self-test needs --selftest-md5.')
        expected_md5 = args.selftest_md5
    else:
        expected_md5 = PROSTATE_MD5
    record, archive = verified_download(ctx, args.attempt, expected_md5)
    final = ctx.private_base/f'extracted_{ctx.stamp}'
    # In the order they are written; the private inventory, written last, is the completion signal (prostate-prepare
    # reads it). The folder of an interrupted extraction is kept under its time-stamped name.
    outputs = {'public_extraction': ctx.public_base/'prostate_extraction_record.json',
               'private_extraction': ctx.private_base/'extraction_record.json',
               'public_inventory': ctx.public_base/'prostate_inventory.json',
               'private_inventory': ctx.private_base/'inventory.json'}
    refuse_existing(final)
    ctx.plan_run(args, 'prostate_extract', 'prostate-extract', outputs=outputs, complete='private_inventory')
    ctx.start('prostate_extract')
    return ctx.guarded('prostate_extract', lambda: extract_body(ctx, args.attempt, record, archive, expected_md5,
                                                                final, outputs))


def extract_body(ctx, attempt, record, archive, expected_md5, final, outputs):
    size, md5, sha = archive_digests(archive)
    if (size, md5, sha) != (record['bytes'], expected_md5, record['sha256']):
        raise SourceIntegrityError('archive_differs_from_download_record', {'bytes': size, 'md5': md5, 'sha256': sha})
    with tarfile.open(archive, 'r:*') as tar:
        members = tar.getmembers()
        selected, ignored = validate_members(members)
        final.mkdir(exist_ok=False)
        extracted = extract_members(tar, selected, final)
    archive_record = {'file': ARCHIVE_NAME, 'download_attempt': attempt, 'bytes': size, 'md5': md5, 'sha256': sha,
                      'md5_equal_to_pinned': md5 == expected_md5,
                      'download_record': public_download_name(attempt),
                      'download_record_sha256': record.get('public_record_sha256')}
    extraction = {
        'schema': 'radaccord-revision-e2e-prostate-extraction-1', **ctx.header(), 'protocol_section': '7.6',
        'created_utc': now(), 'archive': archive_record, 'members_total': len(members),
        'members_extracted': len(selected), 'files_extracted': len(extracted),
        'platform_metadata_members_skipped': len(ignored), 'extracted_files': extracted,
        'policy': {'members_validated_before_extraction': True, 'regular_files_and_directories_only': True,
                   'absolute_paths_rejected': True, 'traversal_rejected': True, 'links_and_special_members_rejected': True,
                   'sparse_members_rejected': True, 'duplicate_destinations_rejected': True,
                   'single_root': PROSTATE, 'windows_invalid_names_rejected': True, 'extractall_used': False,
                   'extracted_member_by_member_into_new_empty_folder': True, 'content_treated_as_untrusted': True},
        'preflight': ctx.preflight, 'earlier_runs': ctx.earlier_runs,
        'partial_outputs_renamed_at_start': ctx.renamed, 'power_state': ctx.power(),
    }
    inventory = prostate_inventory(ctx, final, archive_record)
    assert_public_text(json.dumps(json_safe([extraction, inventory])), ctx.markers)
    extraction_sha = ctx.write_public(outputs['public_extraction'], extraction)
    write_json(outputs['private_extraction'], {**extraction, 'public_record_sha256': extraction_sha,
                                               'extracted_root': str(final),
                                               'platform_metadata_members': [repr(name) for name in ignored]},
               public=False)
    inventory_sha = ctx.write_public(outputs['public_inventory'], inventory)
    write_json(outputs['private_inventory'], {**inventory, 'public_record_sha256': inventory_sha,
                                              'extracted_root': str(final), 'extraction_record_sha256': extraction_sha},
               public=False)
    ctx.console({'status': 'extracted', 'files': len(extracted),
                 'training_pairs_listed': inventory['training_pairs_listed'],
                 'training_files_missing': inventory['training_files_missing']})
    return 0


def prostate_inventory(ctx, final, archive_record):
    """dataset.json and every listed training image and label are hashed; no voxel data are read."""
    data = read_regular_file(final/'dataset.json', MAX_DATASET_JSON_BYTES, 'dataset_json_unreadable')
    try:
        document = strict_json(data)
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise DatasetError('dataset_json_invalid') from None
    entries, identities = [], set()
    for pair in training_pairs(document):
        identity = f'{PROSTATE}_{pair["source_basename"].removesuffix(".nii.gz")}'
        if not IDENTIFIER.fullmatch(identity) or identity.casefold() in identities:
            raise DatasetError('training_identifier_invalid', {'entry_index': pair['index']})
        identities.add(identity.casefold())
        image_path, label_path = contained(final, pair['image_parts']), contained(final, pair['label_parts'])
        entries.append({'index': pair['index'], 'id': identity, 'source_basename': pair['source_basename'],
                        'image': pair['image_relative'], 'label': pair['label_relative'],
                        'image_sha256': sha256_file_or_none(image_path), 'label_sha256': sha256_file_or_none(label_path)})
    metadata = {key: document[key] for key in ('name', 'tensorImageSize', 'modality', 'labels', 'numTraining', 'numTest')
                if key in document}
    test = document.get('test')
    return {
        'schema': 'radaccord-revision-e2e-prostate-inventory-1', **ctx.header(), 'protocol_section': '7.6',
        'created_utc': now(), 'collection': PROSTATE, 'archive': archive_record,
        'dataset_json_sha256': sha256_bytes(data), 'dataset_json_bytes': len(data), 'metadata': metadata,
        'training_pairs_listed': len(entries), 'numTraining_field': document.get('numTraining'),
        'numTraining_equal_to_listing': document.get('numTraining') == len(entries),
        'test_images_listed': len(test) if isinstance(test, list) else None,
        'training_files_missing': sum((entry['image_sha256'] is None)+(entry['label_sha256'] is None)
                                      for entry in entries),
        'training': entries,
        'inspection_scope': 'dataset.json and file SHA-256 values only; no voxel data were read.',
    }


# ---------------------------------------------------------------- prostate: T2 channel and preparation

def t2_channel(document):
    """The channel whose dataset.json modality is exactly "T2"; channel keys must be 0..n-1."""
    modality = document.get('modality') if isinstance(document, dict) else None
    details = {'modality': modality if isinstance(modality, dict) else None, 'rule': 'modality value exactly "T2"'}
    if not isinstance(modality, dict) or not modality or \
            any(not re.fullmatch('0|[1-9][0-9]{0,2}', str(key)) for key in modality) or \
            sorted(int(key) for key in modality) != list(range(len(modality))):
        return None, len(modality) if isinstance(modality, dict) else None, details
    keys = [key for key, value in modality.items() if value == T2_MODALITY]
    if len(keys) != 1:
        return None, len(modality), details
    return int(keys[0]), len(modality), {**details, 'index': int(keys[0]), 'channels': len(modality)}


def native_order():
    return '<' if sys.byteorder == 'little' else '>'


def write_t2(source_path, index, channels, destination):
    """The decoded T2 channel as a 3D NIfTI-1: unit scaling, no intent, stored qform and sform copied unchanged.
    The output is written in the byte order of the decoded channel (that of an unscaled source; native for
    scaled values), so that the decoded dtype, byte order included, is the same when the output is read back."""
    source = nib.load(source_path)
    shape = tuple(int(size) for size in source.shape)
    details = {'source_class': type(source).__name__, 'source_shape': list(shape),
               'source_stored_dtype': str(source.get_data_dtype()), 'channel_index': index, 'channels_declared': channels}
    if type(source) is not nib.Nifti1Image or len(shape) != 4 or shape[3] != channels or not 0 <= index < shape[3] \
            or min(shape[:3]) < 1:
        raise ChannelUnavailable(details)
    if math.prod(shape) > MAX_DECODED_VOXELS:
        raise ChannelUnavailable({**details, 'declared_voxels_exceed_cap': True})
    stored = raw_header(source_path)
    details.update(source_scl_slope=float(stored['scl_slope']), source_scl_inter=float(stored['scl_inter']),
                   source_intent_code=int(stored['intent_code']), source_qform_code=int(stored['qform_code']),
                   source_sform_code=int(stored['sform_code']), source_header_byte_order=source.header.endianness)
    channel = np.array(np.asanyarray(source.dataobj)[..., index], copy=True)
    header = source.header.copy()
    order = channel.dtype.byteorder
    target = native_order() if order == '=' else (header.endianness if order == '|' else order)
    if header.endianness != target:
        # Byte swapping changes the storage of the header fields, not their values.
        header = header.as_byteswapped(target)
    header.set_data_dtype(channel.dtype)
    header.set_slope_inter(1.0, 0.0)
    header.set_intent('none')
    # With affine=None nibabel keeps the copied qform and sform fields unchanged.
    output = nib.Nifti1Image(channel, None, header)
    if destination.exists():
        raise FileExistsError('T2 output exists')
    nib.save(output, destination)
    details.update(decoded_dtype=str(channel.dtype), output_shape=list(channel.shape),
                   output_header_byte_order=header.endianness)
    return details


def verify_t2(source_path, index, output_path, crops):
    """Re-read checks; any failed check raises VerificationFailed."""
    source = nib.load(source_path)
    expected = np.asanyarray(source.dataobj)[..., index]
    reread = nib.load(output_path)
    observed = np.asanyarray(reread.dataobj)
    stored_source, stored_output = raw_header(source_path), raw_header(output_path)
    checks, result = {}, {}
    try:
        result = crops.verify_crop(nib.Nifti1Image(expected, source.affine, dtype=expected.dtype), reread,
                                   np.zeros(3, dtype=np.int64), np.array(expected.shape, dtype=np.int64))
        checks['frozen_verify_crop'] = True
    except ValueError as error:
        checks['frozen_verify_crop'] = False
        result = {'frozen_message': str(error) if str(error) in FROZEN_VERIFY_MESSAGES else 'other'}
    itk = sitk.ReadImage(str(output_path))
    itk_values = sitk.GetArrayFromImage(itk)
    # The NIfTI reader of SimpleITK returns non-finite values as 0. Non-finite intensities make the source
    # ineligible under the frozen rule (image:nonfinite_decoded_values), so the SimpleITK read is compared
    # at finite positions and the non-finite count is recorded. SimpleITK returns values in native byte order,
    # so its dtype is compared with the decoded dtype in native byte order.
    finite = np.transpose(np.isfinite(expected), (2, 1, 0)) if expected.dtype.kind in 'fc' else None
    transposed = np.transpose(expected, (2, 1, 0))
    same_shape = itk_values.shape == transposed.shape
    if finite is None:
        itk_equal = same_shape and bool(np.array_equal(itk_values, transposed))
    else:
        itk_equal = same_shape and bool(np.array_equal(itk_values[finite], transposed[finite]))
    result['nonfinite_voxels'] = 0 if finite is None else int(finite.size-np.count_nonzero(finite))
    result['simpleitk_dtype'] = str(itk_values.dtype)
    checks.update({
        'output_nifti1_3d': type(reread) is nib.Nifti1Image and len(reread.shape) == 3
        and int(stored_output['dim'][0]) == 3,
        'shape_equal': tuple(observed.shape) == tuple(expected.shape),
        'decoded_dtype_equal': observed.dtype == expected.dtype,
        'decoded_values_equal': observed.shape == expected.shape and bool(np.array_equal(observed, expected,
                                                                                          equal_nan=True)),
        'unit_scaling_stored': float(stored_output['scl_slope']) == 1.0 and float(stored_output['scl_inter']) == 0.0,
        'intent_none': int(stored_output['intent_code']) == 0,
        'stored_spatial_fields_unchanged': all(stored_equal(stored_source[field], stored_output[field])
                                               for field in SPATIAL_FIELDS)
        and stored_equal(stored_source['pixdim'][:4], stored_output['pixdim'][:4])
        and stored_source.get_xyzt_units()[0] == stored_output.get_xyzt_units()[0],
        'affine_equal': bool(np.array_equal(reread.affine, source.affine)),
        'simpleitk_scalar_3d': itk.GetDimension() == 3 and itk.GetNumberOfComponentsPerPixel() == 1
        and itk.GetPixelID() in SCALAR_PIXEL_IDS,
        'simpleitk_values_equal_where_finite': itk_values.dtype == expected.dtype.newbyteorder('=') and itk_equal,
    })
    record = {**result, 'checks': checks, 'tolerance_mm': CORNER_TOLERANCE_MM}
    if not all(checks.values()):
        raise VerificationFailed(record)
    return record


def prepare_pair(ctx, select, crops, entry, final, t2_dir, t2_index, channels, names):
    image_path = contained(final, safe_relative(entry['image']))
    label_path = contained(final, safe_relative(entry['label']))
    preparation, verification, output = [], {}, None
    if entry['image_sha256'] is None:
        preparation.append('image:source_hash_unavailable')
    if entry['label_sha256'] is None:
        preparation.append('mask:source_hash_unavailable')
    if entry['image_sha256'] is not None:
        if t2_index is None:
            preparation.append('image:t2_channel_not_identified')
        else:
            destination = t2_dir/f'{entry["id"]}_image.nii.gz'
            try:
                verification['t2_extraction'] = write_t2(image_path, t2_index, channels, destination)
                verification['t2_verification'] = verify_t2(image_path, t2_index, destination, crops)
                output = destination
            except ChannelUnavailable as error:
                preparation.append('image:t2_channel_unavailable')
                verification['t2_extraction'] = error.details
            except VerificationFailed as error:
                preparation.append('preparation_or_verification_failed')
                verification['t2_verification'] = error.details
            except Exception as error:
                preparation.append('preparation_or_verification_failed')
                verification['t2_failure'] = {'exception_type': type(error).__name__}
    # The frozen inspection records every applicable reason where it can complete: it is applied to the
    # extracted T2 image or, without one, to the released image, and to the label path even when the label is
    # missing (source_read_failed, as in the frozen selection). The preparation codes come first.
    inspected = output if output is not None else image_path
    domain, details, statistics, failed = assess(select, inspected, label_path, entry['label_sha256'] is not None)
    verification['inspected_image'] = 'extracted T2 image' if output is not None else \
        'released image (no extracted T2 image)'
    reasons = ordered_reasons(preparation, domain)
    category = reason_category(reasons)
    labels, label_reasons = label_entries(category, statistics, failed)
    if sha256_file_or_none(image_path) != entry['image_sha256'] or sha256_file_or_none(label_path) != entry['label_sha256']:
        raise SourceIntegrityError('source_changed_during_preparation', {'id': entry['id']})
    image_sha = sha256_file(output) if output is not None else None
    verification.update({
        **ctx.source_labels(), 'extent': 'full volume, no crop',
        'inventory_index': entry['index'], 'inventory_hashes_equal': True, 'unchanged_after_reading': True,
        'label_names': names,
        'eligibility': {'source_reasons': reasons, 'label_reasons': label_reasons, 'frozen_details': details},
        'attempt_labels': [int(label) for label, value in labels.items() if value['eligible']],
    })
    return {
        'id': entry['id'], 'collection': PROSTATE, 'source_basename': entry['source_basename'], 'modality': 'mr',
        'selection_rank': None, 'context_mm': None,
        'image': str(output.resolve()) if output is not None else None,
        'mask': str(label_path) if entry['label_sha256'] is not None else None,
        'image_sha256': image_sha, 'mask_sha256': entry['label_sha256'],
        'source_image_sha256': entry['image_sha256'], 'source_mask_sha256': entry['label_sha256'],
        'eligible': not reasons, 'reason_code': category, 'labels': labels,
        'verification': verification,
    }


def run_prepare(args):
    ctx = Context(args, PROSTATE_ARM, 'prostate-prepare', PROSTATE_EXPOSURE)
    prostate_protocol(ctx.twin, ctx.markdown)
    inventory_path = ctx.private_base/'inventory.json'
    extraction_path = ctx.private_base/'extraction_record.json'
    t2_dir = ctx.private_base/f't2_{ctx.stamp}'
    # In the order they are written; the public preparation record, written last, is the completion signal.
    outputs = {'manifest': ctx.private_base/'prepared_manifest.json',
               'receipt': ctx.public_base/'prostate_prepared_receipt.json',
               'record': ctx.public_base/'prostate_preparation_record.json'}
    if not inventory_path.is_file() or not extraction_path.is_file():
        raise Refusal('The extraction and inventory of prostate-extract are required first.')
    final = Path(json.loads(inventory_path.read_text(encoding='utf-8'))['extracted_root']).resolve()
    if not inside(final, ctx.private_base) or not final.is_dir():
        raise Refusal('The inventoried extraction folder is missing or outside the arm folder.')
    refuse_existing(t2_dir)
    select, crops = load_frozen('select', ctx.twin), load_frozen('crops', ctx.twin)
    ctx.plan_run(args, 'prostate_prepare', 'prostate-prepare', frozen=('select', 'crops'), outputs=outputs,
                 complete='record')
    ctx.start('prostate_prepare')
    return ctx.guarded('prostate_prepare', lambda: prepare_body(ctx, select, crops, final, inventory_path,
                                                                extraction_path, t2_dir, outputs))


LISTING_KEYS = ('index', 'id', 'source_basename', 'image', 'label')


def prepare_body(ctx, select, crops, final, inventory_path, extraction_path, t2_dir, outputs):
    inventory = json.loads(inventory_path.read_text(encoding='utf-8'))
    extraction = json.loads(extraction_path.read_text(encoding='utf-8'))
    public_inventory = ctx.public_base/'prostate_inventory.json'
    public_extraction = ctx.public_base/'prostate_extraction_record.json'
    # The private inventory and extraction record are used only if each equals its public record (whose
    # SHA-256 it holds) apart from its private-only keys.
    if inventory.get('mode') != ctx.mode or Path(inventory['extracted_root']).resolve() != final.resolve() \
            or Path(extraction['extracted_root']).resolve() != final.resolve() \
            or not equals_public(inventory, 'inventory', public_inventory) \
            or not equals_public(extraction, 'extraction', public_extraction) \
            or inventory['extraction_record_sha256'] != extraction['public_record_sha256'] \
            or inventory['archive'] != extraction['archive']:
        raise SourceIntegrityError('inventory_records_differ')
    data = read_regular_file(final/'dataset.json', MAX_DATASET_JSON_BYTES, 'dataset_json_unreadable')
    if sha256_bytes(data) != inventory['dataset_json_sha256']:
        raise SourceIntegrityError('dataset_json_differs_from_inventory')
    document = strict_json(data)
    listing = [{'index': pair['index'], 'id': f'{PROSTATE}_{pair["source_basename"].removesuffix(".nii.gz")}',
                'source_basename': pair['source_basename'], 'image': pair['image_relative'],
                'label': pair['label_relative']} for pair in training_pairs(document)]
    if listing != [{key: entry.get(key) for key in LISTING_KEYS} for entry in inventory['training']]:
        raise SourceIntegrityError('training_listing_differs_from_inventory')
    changed = [entry['id'] for entry in inventory['training']
               if sha256_file_or_none(contained(final, safe_relative(entry['image']))) != entry['image_sha256']
               or sha256_file_or_none(contained(final, safe_relative(entry['label']))) != entry['label_sha256']]
    if changed:
        raise SourceIntegrityError('training_files_differ_from_inventory', {'ids': changed})
    t2_index, channels, t2_details = t2_channel(document)
    names = label_names(document)
    t2_dir.mkdir(parents=True, exist_ok=False)
    sources = [prepare_pair(ctx, select, crops, entry, final, t2_dir, t2_index, channels, names)
               for entry in inventory['training']]
    manifest = {'schema': SCHEMA, 'arm': PROSTATE_ARM, 'created_utc': now(), 'code_sha256': ctx.code,
                'sources': sources}
    record = {
        'schema': RECORD_SCHEMA, **ctx.header(), 'protocol_section': '7.6', 'created_utc': manifest['created_utc'],
        'preflight': ctx.preflight, 'code_sha256': manifest['code_sha256'], 'earlier_runs': ctx.earlier_runs,
        'provenance': {
            'collection': PROSTATE, 'archive': extraction['archive'],
            'extraction_record': public_extraction.name, 'extraction_record_sha256': extraction['public_record_sha256'],
            'inventory_record': public_inventory.name, 'inventory_record_sha256': inventory['public_record_sha256'],
            'dataset_json_sha256': inventory['dataset_json_sha256'],
            'training_pairs_listed': inventory['training_pairs_listed'],
            'numTraining_field': inventory['numTraining_field'],
            'units': 'all training pairs listed in the downloaded dataset.json',
            't2_channel': t2_details, 'label_names_from_dataset_json': names,
            'channel_selection': 'Declared step outside the frozen scalar-3D eligibility: the T2 channel is written as a '
                                 '3D NIfTI (unit scaling, stored qform and sform unchanged), and the frozen eligibility '
                                 'is then applied to the extracted 3D image with the released label file.',
            'label_values_used': list(LABELS), 'extent': 'full volume, no crop',
            'eligibility_rule': ELIGIBILITY_RULE, 'reason_code_rule': REASON_CODE_RULE, 'unit_rule': UNIT_RULE,
            'roi_definition': ROI_DEFINITION},
        'summary': summary(sources), 'partial_outputs_renamed_at_start': ctx.renamed, 'power_state': ctx.power(),
    }
    receipt_sha, record_sha = write_prepared(ctx, manifest, record, outputs['manifest'], outputs['receipt'],
                                             outputs['record'])
    write_json(ctx.private_base/f'prostate_prepare_run_private_{ctx.stamp}.json', {
        **ctx.header(), 'extracted_root': str(final), 't2_folder': str(t2_dir), 'roots_path': str(ctx.roots_path),
        'interpreter': sys.executable, 'outputs': {key: str(path) for key, path in outputs.items()},
        'receipt_sha256': receipt_sha, 'record_sha256': record_sha,
        'manifest_sha256': sha256_file(outputs['manifest'])}, public=False)
    ctx.console({'status': 'prepared', 'summary': record['summary'], 'receipt_sha256': receipt_sha})
    return 0


# ---------------------------------------------------------------- command line

STEPS = {'hippocampus': run_hippocampus, 'prostate-download': run_download, 'prostate-extract': run_extract,
         'prostate-prepare': run_prepare}


def build_parser():
    parser = argparse.ArgumentParser(description='E2e preparation (REVISION_PROTOCOL.md Section 7.6).')
    commands = parser.add_subparsers(dest='command', required=True)
    parsers = {name: commands.add_parser(name) for name in STEPS}
    for name, sub in parsers.items():
        sub.add_argument('--roots', type=Path, required=True, help='Private roots manifest (REVPRIV/roots.json).')
        sub.add_argument('--selftest-root', type=Path, help='Self-test output folder inside REVPRIV/selftest/.')
        sub.add_argument('--deviation', help='DEVIATIONS.md entry (D<k>) authorising this run: a download attempt '
                                             'after the first, or a new run after a started run of the step.')
        sub.add_argument('--selftest-deviations', type=Path,
                         help='Self-test only: synthetic deviations file inside REVPRIV/selftest/.')
        if name != 'prostate-download':
            sub.add_argument('--technical-retry-of', help='Public preflight record of the latest started run of this '
                                                          'step, retried after an infrastructure failure.')
    parsers['hippocampus'].add_argument('--selftest-upg', type=Path, help='Self-test only: synthetic UPG folder.')
    parsers['hippocampus'].add_argument('--selftest-hashes', type=Path, help='Self-test only: synthetic file hashes.')
    parsers['prostate-download'].add_argument('--attempt', type=int, default=1)
    parsers['prostate-download'].add_argument('--selftest-url', help='Self-test only: http://127.0.0.1 URL.')
    parsers['prostate-download'].add_argument('--selftest-md5', help='Self-test only: MD5 of the synthetic archive.')
    parsers['prostate-extract'].add_argument('--attempt', type=int, default=1)
    parsers['prostate-extract'].add_argument('--selftest-md5', help='Self-test only: MD5 of the synthetic archive.')
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return STEPS[args.command](args)
    except Refusal as refusal:
        print(json.dumps({'step': args.command, 'status': 'refused', 'reason': str(refusal), 'label': LABEL,
                          'protocol_id': PROTOCOL_ID, 'exposure': EXPOSURES[args.command]}), flush=True)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
