"""Check what the action installed and ran, for the Test workflow.

Run with the Python that the action set up, after the action, from the
repository root. The expectations come from environment variables:

EXPECT_PINNED
    Packages (space-separated) that must be installed at the version pinned
    in constraints/, on the Python versions that the pin applies to.
EXPECT_VERSIONS
    Requirements (space-separated, for example ``tox<4.70``) that the
    installed packages must satisfy.
EXPECT_ENVS
    tox environments (comma-separated) that must have run.
EXPECT_POSARGS
    JSON list of the positional arguments that each environment must have
    received.
PROJECT
    Directory that tox ran in.
"""

import glob
import json
import os
import sys

from importlib.metadata import version
from packaging.requirements import Requirement

failures = []


def check(condition, message):
    print("{}: {}".format("ok" if condition else "FAILED", message))
    if not condition:
        failures.append(message)


def pinned_requirements():
    """Read the pins in constraints/ that apply to the running Python."""
    pins = {}
    for path in sorted(glob.glob(os.path.join("constraints", "*.txt"))):
        with open(path) as constraints:
            for line in constraints:
                line = line.split("#", 1)[0].strip()
                if not line:
                    continue
                requirement = Requirement(line)
                if requirement.marker is None or requirement.marker.evaluate():
                    pins[requirement.name] = requirement
    return pins


print("Python {}".format(sys.version))
pins = pinned_requirements()
for name in os.environ.get("EXPECT_PINNED", "").split():
    if name in pins:
        check(
            pins[name].specifier.contains(version(name)),
            "{} {} is the pinned {}".format(name, version(name), pins[name]),
        )
    else:
        print("ok: {} {} (no pin for this Python)".format(name, version(name)))

for text in os.environ.get("EXPECT_VERSIONS", "").split():
    requirement = Requirement(text)
    installed = version(requirement.name)
    check(
        requirement.specifier.contains(installed, prereleases=True),
        "{} {} satisfies {}".format(requirement.name, installed, text),
    )

project = os.environ["PROJECT"]
expected_posargs = json.loads(os.environ.get("EXPECT_POSARGS") or "[]")
for env_name in os.environ["EXPECT_ENVS"].split(","):
    path = os.path.join(project, "posargs-{}.json".format(env_name))
    if not os.path.isfile(path):
        check(False, "tox environment {} ran".format(env_name))
        continue
    with open(path) as record:
        posargs = json.load(record)
    check(
        posargs == expected_posargs,
        "tox environment {} received {!r}".format(env_name, posargs),
    )

# Nothing in an input is evaluated by a shell, so no case creates this file.
for directory in sorted({".", project}):
    check(
        not os.path.exists(os.path.join(directory, "EVALUATED")),
        "no input was evaluated by a shell in {}".format(directory),
    )

sys.exit(1 if failures else 0)
