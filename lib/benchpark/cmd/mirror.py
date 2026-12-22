# Copyright 2023 Lawrence Livermore National Security, LLC and other
# Benchpark Project Developers. See the top-level COPYRIGHT file for details.
#
# Copyright 2013-2023 Spack Project Developers.
#
# SPDX-License-Identifier: Apache-2.0

import json
import os
import os.path
import pathlib
import re
import shlex
import shutil
import sys
import tempfile

from benchpark.paths import paths
from benchpark.runtime import run_command, working_dir


def _dry_run_command(cmd, *args, **kwargs):
    print(cmd)
    if args:
        print(f"\n\t{args}")
    if kwargs:
        print(f"\n\t{kwargs}")
    # Match run_command's (stdout, stderr) so callers can unpack the result
    return "", ""


def copytree_part_of(basedir, dest, include):
    def _ignore(dirpath, dirlist):
        if pathlib.Path(dirpath) == pathlib.Path(basedir):
            return sorted(set(dirlist) - set(include))
        else:
            return []

    shutil.copytree(basedir, dest, ignore=_ignore)


def delete_configs_in(basedir):
    if not os.path.isdir(basedir):
        # e.g. under --dry-run, where the tracked files were never copied
        return
    collected = []
    for fname in os.listdir(basedir):
        if fname.endswith(".yaml"):
            collected.append(os.path.join(basedir, fname))
    for path in collected:
        run_command(f"rm {path}")


def copytree_tracked(basedir, dest):
    tracked = set()
    with working_dir(basedir):
        if not os.path.isdir(os.path.join(basedir, ".git")):
            raise RuntimeError(f"Not a git repo: {basedir}")
        with tempfile.TemporaryDirectory() as tempdir:
            results_path = os.path.join(tempdir, "output.txt")
            with open(results_path, "w") as f:
                run_command("git ls-files", stdout=f)
            with open(results_path, "r") as f:
                for line in f.readlines():
                    tracked.add(pathlib.Path(line.strip()).parts[0])

    tracked = sorted(tracked)
    copytree_part_of(basedir, dest, include=tracked + [".git"])


def locate_benchpark_workspace_parent_of_ramble_workspace(ramble_workspace_dir):
    ramble_workspace = pathlib.Path(ramble_workspace_dir)
    found_parent = None
    for parent in ramble_workspace.parents:
        if {"setup.sh", "spack", "ramble"} <= set(os.listdir(parent)):
            found_parent = parent
            break
    if not found_parent:
        raise RuntimeError(
            "Cannot locate Benchpark workspace as a parent of Ramble workspace"
        )
    return found_parent, ramble_workspace.relative_to(found_parent)


def find_one(basedir, basename):
    for root, dirs, files in os.walk(basedir):
        for x in dirs + files:
            if re.match(basename, x):
                return os.path.join(root, x)


_CACHE_MARKER = ".benchpark-mirror-dir"


def mirror_create(args):
    if args.dry_run:
        global run_command
        run_command = _dry_run_command

    dest = os.path.abspath(args.destdir)
    marker = os.path.join(dest, _CACHE_MARKER)

    ramble_workspace = os.path.realpath(os.path.abspath(args.workspace))

    workspace, ramble_workspace_relative = (
        locate_benchpark_workspace_parent_of_ramble_workspace(ramble_workspace)
    )
    spack_instance = os.path.join(workspace, "spack")
    ramble_instance = os.path.join(workspace, "ramble")

    if not os.path.isdir(workspace):
        raise RuntimeError(f"{workspace} does not exist")

    if not os.path.exists(dest):
        os.makedirs(dest)
        with open(marker, "w"):
            pass
    elif not os.path.isdir(dest):
        raise RuntimeError(f"{dest} is not a directory")
    elif not os.path.exists(marker):
        raise RuntimeError(
            f"{dest} was not created by `benchpark mirror` (no {marker})"
        )

    cache_storage = os.path.join(dest, "pip-cache")
    benchpark_pip_reqs = os.path.join(paths.benchpark_root, "requirements.txt")
    ramble_pip_reqs = os.path.join(ramble_instance, "requirements.txt")
    if not os.path.exists(cache_storage):
        run_command(
            shlex.join(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "download",
                    "-r",
                    benchpark_pip_reqs,
                    "-r",
                    ramble_pip_reqs,
                    "-d",
                    cache_storage,
                ]
            )
        )

    ramble_workspace_dest = os.path.join(dest, ramble_workspace_relative)
    penultimate = pathlib.Path(*pathlib.Path(ramble_workspace_dest).parts[:-1])
    os.makedirs(penultimate, exist_ok=True)

    def _ignore(path, dir_list):
        if pathlib.Path(path) == pathlib.Path(ramble_workspace):
            # The ramble workspace contains a copy of the experiment binaries
            # in 'software/', and also puts dynamically generated logs for
            # workspace commands in 'logs/' (if the latter is not removed,
            # it generates an error on the destination)
            return ["software", "logs"]
        else:
            return []

    if not os.path.exists(ramble_workspace_dest):
        shutil.copytree(ramble_workspace, ramble_workspace_dest, ignore=_ignore)

    known_bad_paths = [
        "lib/spack/docs/_static/spack-logo-text.svg",
        "lib/spack/docs/_static/spack-logo-white-text.svg",
    ]

    for relpath in known_bad_paths:
        (pathlib.Path(spack_instance) / relpath).unlink(missing_ok=True)

    spack_dest = os.path.join(dest, "spack")
    if not os.path.exists(spack_dest):
        copytree_tracked(spack_instance, spack_dest)

    pkgs_wkp = os.path.join(workspace, "spack-packages")
    pkgs_dest = os.path.join(dest, "spack-packages")
    if not os.path.exists(pkgs_dest):
        copytree_tracked(pkgs_wkp, pkgs_dest)

    ramble_dest = os.path.join(dest, "ramble")
    if not os.path.exists(ramble_dest):
        copytree_tracked(ramble_instance, ramble_dest)

    setup_dest = os.path.join(dest, "setup.sh")
    if not os.path.exists(setup_dest):
        with open(setup_dest, "w", encoding="utf-8") as f:
            f.write("""\
this_script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# Disable local spack configuration to ensure mirror isolation
export SPACK_DISABLE_LOCAL_CONFIG=1

# Activate the mirror's Python virtual environment
venv_dir="$this_script_dir/mirror-venv"
if [ -d "$venv_dir" ]; then
    . "$venv_dir/bin/activate"
else
    echo "Warning: mirror-venv not found. Run first-time.sh to set up the mirror." >&2
fi

. $this_script_dir/spack/share/spack/setup-env.sh
. $this_script_dir/ramble/share/ramble/setup-env.sh
""")

    spack_yaml = find_one(ramble_workspace, "spack.yaml")
    if spack_yaml is None:
        raise RuntimeError(
            f"No spack.yaml found in {ramble_workspace}: run "
            "`ramble workspace setup` before creating a mirror"
        )
    env_dir = os.path.dirname(spack_yaml)

    # Get commit requirements for branch-based git packages
    repo_copy_script = os.path.join(
        paths.benchpark_root, "lib", "scripts", "env-collect-branch-tips.py"
    )
    out, err = run_command(f"spack -e {env_dir} python {repo_copy_script}")

    # Write git-commit-info.json into this workspace directory
    workspace_dest_path = os.path.join(dest, ramble_workspace_relative)
    commit_info_file = os.path.join(workspace_dest_path, "git-commit-info.json")

    # Parse data from this workspace
    commit_data = json.loads(out) if out.strip() else {}

    # Write commit info for this workspace
    with open(commit_info_file, "w") as f:
        json.dump(commit_data, f, indent=2)

    # Track workspace in workspace-list.json for first-time.sh processing
    workspace_list_file = os.path.join(dest, "workspace-list.json")
    workspace_list = []
    if os.path.exists(workspace_list_file):
        with open(workspace_list_file, "r") as f:
            try:
                workspace_list = json.load(f)
            except json.JSONDecodeError:
                workspace_list = []

    # Add this workspace if not already tracked (convert Path to string for JSON)
    workspace_str = str(ramble_workspace_relative)
    if workspace_str not in workspace_list:
        workspace_list.append(workspace_str)

    # Write updated workspace list
    with open(workspace_list_file, "w") as f:
        json.dump(workspace_list, f, indent=2)

    # Create/update central spack download mirror (shared by all workspaces)
    spack_mirror_dest = os.path.join(dest, "spack-download-mirror")
    spack_bin = os.path.join(spack_instance, "bin", "spack")
    run_command(f"{spack_bin} -e {env_dir} mirror create -d {spack_mirror_dest} -a")

    git_redirect_script = os.path.join(
        paths.benchpark_root, "lib", "scripts", "redirect-git-urls.py"
    )
    shutil.copyfile(git_redirect_script, os.path.join(dest, "redirect-git-urls.py"))

    delete_configs_in(os.path.join(spack_dest, "etc", "spack"))
    delete_configs_in(os.path.join(ramble_dest, "etc", "ramble"))

    first_time_dest = os.path.join(dest, "first-time.sh")
    if not os.path.exists(first_time_dest):
        with open(first_time_dest, "w", encoding="utf-8") as f:
            f.write("""\
this_script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# Disable local spack configuration to ensure mirror isolation
export SPACK_DISABLE_LOCAL_CONFIG=1

venv_dir="$this_script_dir/mirror-venv"
python3 -m venv $venv_dir && . $venv_dir/bin/activate
pip install --no-index --find-links="$this_script_dir/pip-cache" "$this_script_dir/pip-cache"/*

. $this_script_dir/setup.sh

spack uninstall -ay
spack repo add --scope=spack $this_script_dir/spack-packages/repos/spack_repo/builtin/
spack repo add --scope=spack $this_script_dir/repos/spack_repo/benchpark/
spack config --scope=spack add "config:misc_cache:$this_script_dir/spack-misc-cache"
spack bootstrap add --scope=spack --trust local-sources "$this_script_dir/spack-bootstrap-mirror/metadata/sources/"

# Add central spack download mirror (shared by all workspaces)
if [ -d "$this_script_dir/spack-download-mirror" ]; then
    echo "Adding spack download mirror"
    spack mirror add --scope=site benchpark-downloads "file://$this_script_dir/spack-download-mirror"
fi

# Process each ramble workspace to add commit requirements to packages.yaml
if [ -f "$this_script_dir/workspace-list.json" ]; then
    for workspace in $(python3 -c "import json; print('\\n'.join(json.load(open('$this_script_dir/workspace-list.json'))))"); do
        workspace_path="$this_script_dir/$workspace"
        commit_info="$workspace_path/git-commit-info.json"
        if [ -f "$commit_info" ]; then
            echo "Processing workspace: $workspace"
            spack python $this_script_dir/redirect-git-urls.py "$workspace_path/configs" "$commit_info"
        fi
    done
fi

# We deleted the repo config because it may have absolute paths;
# it is reinstantiated here
ramble repo add --scope=site $this_script_dir/repos/ramble_applications/
ramble repo add -t modifiers --scope=site $this_script_dir/modifiers
ramble config --scope=site add "config:disable_progress_bar:true"
ramble config --scope=site add \"config:spack:global:args:'-d'\"
""")

    modifiers_dest = os.path.join(dest, "modifiers")
    modifiers_src = os.path.join(paths.benchpark_root, "modifiers")
    if not os.path.exists(modifiers_dest):
        shutil.copytree(modifiers_src, modifiers_dest)

    bp_repo_dest = os.path.join(dest, "repos")
    bp_repo_src = os.path.join(paths.benchpark_root, "repos")
    if not os.path.exists(bp_repo_dest):
        shutil.copytree(bp_repo_src, bp_repo_dest)

    spack_bootstrap_mirror_dest = os.path.join(dest, "spack-bootstrap-mirror")
    if not os.path.exists(spack_bootstrap_mirror_dest):
        run_command(f"spack bootstrap mirror {spack_bootstrap_mirror_dest}")

    ramble_workspace_mirror_dest = os.path.join(dest, "ramble-workspace-mirror")
    # Always run ramble mirror to add/update sources for this workspace
    # (ramble will add to existing mirror if it already exists)
    run_command(
        f"ramble --workspace-dir {ramble_workspace} workspace mirror -d file://{ramble_workspace_mirror_dest}"
    )


def setup_parser(root_parser):
    mirror_subparser = root_parser.add_subparsers(
        dest="system_subcommand", required=True
    )

    create_parser = mirror_subparser.add_parser("create")
    create_parser.add_argument(
        "--dry-run", action="store_true", default=False, help="For debugging"
    )
    create_parser.add_argument(
        "workspace", help="A benchpark workspace you want to copy"
    )
    create_parser.add_argument("destdir", help="Put all needed resources here")


def command(args):
    actions = {
        "create": mirror_create,
    }
    if args.system_subcommand in actions:
        actions[args.system_subcommand](args)
