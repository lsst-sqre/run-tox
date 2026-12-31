"""Implementation of the run-tox action's steps.

The action passes its inputs to this script as INPUT_* environment variables.
The values are split into words the way a POSIX shell splits them (quotes
group words) and passed to pip and tox as arguments. They are never evaluated
by a shell, so variables, command substitutions and globs in an input are
passed on literally. The INPUT_* variables are removed from the environment
before pip or tox runs.

This script runs with the Python that the caller asked for, so it must stay
compatible with every Python version that actions/setup-python can install.
"""

import hashlib
import os
import re
import shlex
import shutil
import subprocess
import sys

CONSTRAINTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "constraints"
)

# Pins for pip and setuptools, used for every install.
BOOTSTRAP_CONSTRAINTS = "bootstrap.txt"

# Pin for tox, used when the caller leaves tox-package at its default.
TOX_CONSTRAINTS = "tox.txt"

DEFAULT_TOX_PACKAGE = ["tox"]


def fail(message):
    """Report an error as a workflow annotation and exit."""
    print("::error title=run-tox::" + message, flush=True)
    sys.exit(1)


def take_input(name):
    """Remove an input from the environment and return its value."""
    return os.environ.pop("INPUT_" + name.upper().replace("-", "_"), "")


def split(name, value):
    """Split an input into words without expanding anything in it."""
    try:
        return shlex.split(value)
    except ValueError as e:
        fail("Cannot parse the {} input: {}".format(name, e))


def run(command):
    """Run a command, echoing it first, and return its exit status."""
    print("+ " + " ".join(shlex.quote(arg) for arg in command), flush=True)
    return subprocess.call(command)


def pip_install(requirements, constraints=()):
    """Install requirements with pip, pinned by the given constraints files.

    The pins must not stop an install that would otherwise succeed, for
    example when the caller asks for a plugin release that needs a different
    version of tox. If the install fails with the pins, it is repeated
    without them and a warning is raised.
    """
    pip = [sys.executable, "-m", "pip", "install", "--upgrade"]
    if constraints:
        pinned = list(pip)
        for name in constraints:
            path = os.path.join(CONSTRAINTS_DIR, name)
            if not os.path.isfile(path):
                fail("Constraints file {} is missing.".format(path))
            pinned += ["--constraint", path]
        if run(pinned + requirements) == 0:
            return
        print(
            "::warning title=run-tox::pip could not install '{}' with the"
            " versions pinned by run-tox. Installing without the pins.".format(
                " ".join(requirements)
            ),
            flush=True,
        )
    status = run(pip + requirements)
    if status != 0:
        sys.exit(status)


def install():
    """Install pip, setuptools, tox and any tox plugins."""
    tox_package = split("tox-package", take_input("tox-package"))
    tox_plugins = split("tox-plugins", take_input("tox-plugins"))
    tox_requirements = take_input("tox-requirements")

    if tox_requirements:
        # The caller's requirements file decides the tox and plugin versions.
        pip_install(["pip", "setuptools"], [BOOTSTRAP_CONSTRAINTS])
        pip_install(["-r"] + split("tox-requirements", tox_requirements))
        return

    constraints = [BOOTSTRAP_CONSTRAINTS]
    if tox_package == DEFAULT_TOX_PACKAGE:
        constraints.append(TOX_CONSTRAINTS)
    pip_install(["pip"], [BOOTSTRAP_CONSTRAINTS])
    pip_install(["setuptools"] + tox_package + tox_plugins, constraints)


def cache_scope():
    """Set the ``scope`` step output: the part of the cache key that ties a
    cache to the runner platform, the job and the Git ref of the run.

    The ref is hashed because cache keys cannot contain every character that
    a ref name can.
    """
    ref = os.environ["GITHUB_REF"].encode("utf-8")
    parts = [
        os.environ["RUNNER_OS"],
        os.environ["RUNNER_ARCH"],
        os.environ["GITHUB_JOB"],
        hashlib.sha256(ref).hexdigest()[:16],
    ]
    scope = "-".join(re.sub(r"[^A-Za-z0-9_.-]", "_", part) for part in parts)
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        output.write("scope={}\n".format(scope))
    print("Cache scope: {}".format(scope), flush=True)


def run_tox():
    """Run tox in the current directory."""
    tox_envs = split("tox-envs", take_input("tox-envs"))
    tox_posargs = split("tox-posargs", take_input("tox-posargs"))
    tox = shutil.which("tox") or "tox"
    sys.exit(run([tox, "run", "-e"] + tox_envs + ["--"] + tox_posargs))


COMMANDS = {
    "install": install,
    "cache-scope": cache_scope,
    "run": run_tox,
}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        sys.exit("usage: run_tox.py {}".format("|".join(sorted(COMMANDS))))
    COMMANDS[sys.argv[1]]()
