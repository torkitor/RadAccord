"""The -I launcher for the frozen MIRP writer-regression script (REVISION_PROTOCOL.md Section 11.1).

    python -I -B -X utf8 e6a_regression_launcher.py --root R --expected-version V --out O --identity-out I

Under -I, `python -m scripts.reproduce_mirp_nifti_regression` no longer finds the repository,
because the working directory is not added to sys.path. This launcher therefore inserts --root
at the front of sys.path and checks the identity the protocol requires before anything runs:
radaccord must be imported from --root, mirp must have the expected version and must be imported
from the running environment, and the operator checker and the frozen script are hashed. It then
runs the frozen script unchanged with runpy, as __main__, with the script path as __file__, so the
hashes the script records about itself are unaffected. The identity record is path-free.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import runpy
import sys


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--expected-version', required=True, choices=('2.4.1', '2.4.2'))
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--identity-out', required=True, type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    script = root/'scripts'/'reproduce_mirp_nifti_regression.py'
    sys.path.insert(0, str(root))
    import mirp
    import radaccord
    import radaccord.operators
    radaccord_path = Path(radaccord.__file__).resolve()
    mirp_path = Path(mirp.__file__).resolve()
    environment = Path(sys.prefix).resolve()
    inside = root in radaccord_path.parents
    identity = {'schema': 'radaccord-revision-e6a-identity-1', 'python': platform.python_version(),
                'expected_mirp_version': args.expected_version,
                'mirp_version': importlib.metadata.version('mirp'),
                'mirp_imported_from_running_environment': environment in mirp_path.parents,
                'radaccord_imported_from_root': inside,
                'radaccord_relative_path': radaccord_path.relative_to(root).as_posix() if inside else None,
                'operator_checker_sha256': sha256_file(radaccord.operators.__file__),
                'reproduction_script_sha256': sha256_file(script)}
    identity['identity_checks_pass'] = identity['mirp_version'] == args.expected_version and \
        identity['mirp_imported_from_running_environment'] and inside
    args.identity_out.parent.mkdir(parents=True, exist_ok=True)
    with args.identity_out.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(identity, indent=2, sort_keys=True)+'\n')
    if not identity['identity_checks_pass']:
        raise SystemExit(3)
    sys.argv = [str(script), '--expected-version', args.expected_version, '--out', str(args.out)]
    runpy.run_path(str(script), run_name='__main__')


if __name__ == '__main__':
    main()
