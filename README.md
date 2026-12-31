# run-tox

This is a [composite GitHub Action](https://docs.github.com/en/actions/creating-actions/creating-a-composite-action) for running CI tasks through [tox](https://tox.wiki/en/latest/index.html#).

The action:

1. Sets up Python
2. Installs pip, setuptools and tox at [pinned versions](#pinned-versions), along with any other tox plugins such as tox-docker
3. Caches the tox environment
4. Runs tox with the environments you specify

## Example usage

```yaml
name: Python CI

"on":
  push:
    tags:
      - "*"
    branches:
      - "main"
  pull_request: {}

jobs:
  tests:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python:
          - "3.8"
          - "3.9"
          - "3.10"

    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0 # full history for setuptools_scm

      - name: Run tox
        uses: lsst-sqre/run-tox@e6a58bead3e6e08ec59381fc12c2287a0a8733fb # v1.4.6
        with:
          python-version: ${{ matrix.python }}
          tox-envs: "typing,py"
```

## Pinning the action

Reference the action by the full commit SHA of a release, with the version in a trailing comment:

```yaml
- uses: lsst-sqre/run-tox@e6a58bead3e6e08ec59381fc12c2287a0a8733fb # v1.4.6
```

A commit SHA names one immutable commit, so the step runs exactly the code of that release. The floating major tag (`v1`) moves with every release, and `lsst-sqre/run-tox@v1` picks up each new release without a change in your repository.

The SHA of each release is the commit its `vX.Y.Z` tag points to, shown on the [releases page](https://github.com/lsst-sqre/run-tox/releases) and by:

```sh
gh api repos/lsst-sqre/run-tox/commits/v1.4.6 --jq .sha
```

Let Dependabot keep the pin current. With the version comment in place it updates the SHA and the comment together:

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "monthly"
```

## Inputs

- `python-version` (string, required) the Python version.
- `tox-envs` (string, required) the tox environments to run, as a comma-delimited list. Example: `typing,py` to run a type checking environment and the Python environment.
- `tox-package` (string, optional) Pip requirement for tox itself (argument to `pip install`). Default is `tox`, which installs the [version of tox pinned by the action](#pinned-versions). Any other value, such as `tox<4.70`, is installed as given.
- `tox-plugins` (string, optional) Pip requirements for any tox plugins (arguments to `pip install`). Default is an empty string, but can be set to `tox-docker` to install Docker support, for example.
- `tox-requirements` (string, optional) Pip requirements file for the tox package and any plugins. If set, `tox-package` and `tox-plugins` are ignored, and instead all dependencies in this file are installed. This should include the `tox` package and any desired plugins. Default is an empty string.
- `tox-posargs` (string, optional) Command line arguments to pass to the tox command. The positional arguments are made available as the `{posargs}` substitution to tox environments. Default is an empty string.
- `cache-key-prefix` (string, optional) Prefix for the tox environment cache key. Set to distinguish from other caches. Default is `tox`.
- `use-cache` (boolean, optional) Flag is enable caching of the tox environment. Default is `true`.
- `working-directory` (string, optional) Directory to run tox in. Default is the repository root.

`tox-envs`, `tox-package`, `tox-plugins`, `tox-requirements` and `tox-posargs` are split into words the way a shell splits them, so quotes group words: `tox-posargs: "-k 'first or second'"` passes two arguments to tox.
The words are then passed to pip and tox as they are.
They are not evaluated by a shell, so `$VARIABLE`, `$(command)` and wildcards in an input are not expanded.
To use a value from the workflow, write it as an expression, such as `${{ env.NAME }}` or `${{ runner.temp }}`.

## Outputs

No outputs.

## Pinned versions

The action installs specific versions of pip, setuptools and tox, listed in the [constraints](constraints) directory, in place of the newest release at the time of each run.
Dependabot proposes updates to them, and they reach you with a release of the action.

- pip and setuptools are always installed at the pinned versions before anything else.
- tox is installed at the pinned version when `tox-package` is left at its default. Set `tox-package` to choose your own version.
- Plugins from `tox-plugins` are resolved by pip alongside the pinned versions. If your requirements cannot be met together with a pin (for example, a plugin release that needs a different tox), the action repeats the install without the pins and adds a warning to the run.
- With `tox-requirements`, your requirements file decides the versions of tox and its plugins, and of pip and setuptools if it lists them.
- Each pin applies to the Python versions that the pinned release supports. On an older Python, pip installs the newest release available for that Python.

The action does not pin the dependencies of tox.
To pin everything that is installed, use `tox-requirements` with a compiled requirements file ([see below](#install-tox-and-plugins-from-a-requirementstxt-file)).

## Caching

The `.tox` directory is cached with [actions/cache](https://github.com/actions/cache) unless `use-cache` is `false`.
A cache is restored only by the same job, on the same Git ref (branch, tag or pull request), runner operating system and architecture, and Python version, and only while the root `pyproject.toml` and `setup.cfg` are unchanged.
The first run of a job on a new branch, tag or pull request therefore builds its tox environments from scratch.

## Usage tips

### Docker support for tox

[tox-docker](https://github.com/tox-dev/tox-docker) is a plugin that lets you run Docker containers during your tox environment runs.
This is a great way for your tests to use services like Postgres or Redis.
To make `tox-docker` available, specify it in the `tox-plugins` argument:

```yaml
name: Python CI

"on":
  push:
    tags:
      - "*"
    branches:
      - "main"
  pull_request: {}

jobs:
  tests:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python:
          - "3.11"
          - "3.12"

    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1

      - name: Run tox
        uses: lsst-sqre/run-tox@e6a58bead3e6e08ec59381fc12c2287a0a8733fb # v1.4.6
        with:
          python-version: ${{ matrix.python }}
          tox-envs: "typing,py"
          tox-plugins: "tox-docker"
```

### Install tox and plugins from a requirements.txt file

Alternately, you can specify tox and tox plugin dependencies from a `requirements.txt` file referenced with `tox-requirements`.
When you use `tox-requirements`, the `tox-package` and `tox-plugins` options are ignored:

```yaml
name: Python CI

"on":
  push:
    tags:
      - "*"
    branches:
      - "main"
  pull_request: {}

jobs:
  tests:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python:
          - "3.11"
          - "3.12"

    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1

      - name: Run tox
        uses: lsst-sqre/run-tox@e6a58bead3e6e08ec59381fc12c2287a0a8733fb # v1.4.6
        with:
          python-version: ${{ matrix.python }}
          tox-requirements: "requirements/tox.txt"
```

This requirements file may a frozen dependency file, such as that generated by `uv pip compile`, in order to pin tox and any plugins to a specific tested version.

### tox-uv

[uv](https://github.com/astral-sh/uv) is a fast reimplementation of pip and several related programs.
Using it may speed up creation of the tox virtual environments.
To do so, add the [tox-uv](https://github.com/tox-dev/tox-uv) plugin to either `tox-plugins` or the requirements file referenced by `tox-requirements`.

## Developer guide

This repository provides a **composite** GitHub Action, a type of action that packages multiple regular actions into a single step.
We do this to make the GitHub Actions workflows of all our software projects more consistent and easier to maintain.
[You can learn more about composite actions in the GitHub documentation.](https://docs.github.com/en/actions/creating-actions/creating-a-composite-action)

The steps of the action are in `action.yaml`. Its install, cache-key and tox steps are implemented in `scripts/run_tox.py`, which receives the action's inputs as `INPUT_*` environment variables. Do not expand an input into a `run:` script with `${{ inputs.* }}`.

### Lint hooks

[prek](https://prek.j178.dev) runs the hooks in `.pre-commit-config.yaml`.
It reads the same configuration file as pre-commit and runs the same hook repositories at the same versions.
The `Lint` workflow installs prek at the version pinned in `.github/requirements/prek.txt`, which Dependabot keeps current, and runs `prek run --all-files`.
`make init` installs the same prek version with pip and then runs `prek install`, so that the hooks run on each commit in your clone.
To run every hook yourself, run `prek run --all-files`.
prek runs the `trailing-whitespace` and `check-yaml` hooks with its own built-in implementations, and the two check-jsonschema hooks from the pinned commit.

Each hook repository is pinned to a commit, with the tag of that commit in a comment (`rev: <commit SHA>  # frozen: <tag>`).
The pin covers the hook repository only: when prek builds the environment of a hook, it still installs the Python packages that the hook depends on from PyPI.

Dependabot updates the commit and the comment together each month, once a release is seven days old.
Every Dependabot version update in `.github/dependabot.yml` waits those seven days; a Dependabot security update does not wait.

To update the hooks by hand, run:

```sh
prek autoupdate --freeze --cooldown-days 7 \
    --exclude-tag '*-{alpha,beta,rc}*' \
    --exclude-tag '*[0-9]{a,b,rc}[0-9]*' \
    --exclude-tag '*.dev[0-9]*'
```

This moves each hook to its newest tag that is at least seven days old, and updates the commit and the comment together.
The `--exclude-tag` patterns skip pre-release tags, such as `v4.0.0-alpha.8`, `10.0.0b4`, `1.0rc1` and `1.0.dev1`.
Do not run a plain `prek autoupdate`: it replaces the commits with tags, and takes a pre-release when it is the newest tag.

### Testing

The `Test` workflow runs the action from the checkout against the small tox project in `tests/project`, across Python versions, runner operating systems and input combinations, and `tests/check.py` checks what was installed and run.
When a Dependabot update raises the Python version that a pinned release requires, the workflow fails until the marker in the constraints file is raised to match.

### Releasing

Create new releases using the GitHub Releases UI and assign a tag with a [semantic version](https://semver.org), including a `v` prefix. Choose the semantic version based on compatibility for users of this workflow. If backwards compatibility is broken, bump the major version.

1. Publish the release from the GitHub Releases UI with a new tag `vX.Y.Z` on `main`. The tag must have exactly that form and point to a commit on `main`. Pushing the tag starts the `Release` workflow:
   - `verify` checks the form of the tag and that it is on `main`;
   - `test` runs the `Test` workflow on the tagged commit;
   - `release` waits for approval in the `release` environment, then moves the floating major version tag (`v1`, `v2`) to the tagged commit.
2. Approve the `release` job from the workflow run page (**Review deployments**).
3. Update the pinned SHA in this README's examples to the new release.

Many users track the major version tags, so a release reaches them when the `release` job moves the tag.

Only a repository administrator can create a `vX.Y.Z` tag, so an administrator publishes the release. Release tags are permanent: a tag ruleset blocks moving or deleting `vX.Y.Z` tags, and releases are immutable. If a release is wrong, fix it in a new version.

#### Release configuration

The `release` job runs no code from the repository or its dependencies; the checks happen in `verify` and `test`, which have a read-only token and no secrets. The pieces it depends on are repository settings:

| Setting | Purpose |
| ------- | ------- |
| `release` environment | Required reviewer, no administrator bypass, deployments limited to `v*.*.*` tags. |
| Release GitHub App (`run-tox-release`) | Owned by the organization and installed on this repository only, with the single permission "Contents: Read and write". It is used only to push the floating `vX` tag. |
| `RELEASE_APP_CLIENT_ID` variable and `RELEASE_APP_PRIVATE_KEY` secret of the `release` environment | The App's client ID and private key. The key is readable only by a job running in the environment, so only after approval. The job exchanges it for a one-hour token limited to this repository. |
| Tag ruleset for `vX.Y.Z` | Blocks updating and deleting version tags. |
| Tag ruleset for creating `vX.Y.Z` | Restricts creating version tags to repository administrators. A tag starts the release workflow and is what Dependabot offers to users of the action, so no other credential with write access (the release App, a workflow's `GITHUB_TOKEN`) may add one. It is a separate ruleset so that its bypass does not extend to updating or deleting. |
| Tag ruleset for all other tags | Restricts creating any tag outside `v*` to repository administrators. Dependabot reads a bare version tag such as `1.9.9` as a release in the same series as `v1.0.0` and offers its commit to users that pin the action by SHA, so the credentials that cannot create a `v` tag must not be able to create one of these either. |
| Tag ruleset for the floating major tags | Restricts creating, updating and deleting `vX` tags to its bypass list, which should hold the release App only so that the `release` job is the one way to move them. The `GITHUB_TOKEN` is not on it. |

To set up the release App (an organization owner does this once):

1. Register a GitHub App owned by `lsst-sqre` named `run-tox-release`. Set the homepage URL to this repository, turn the webhook off, grant the repository permission "Contents: Read and write" and nothing else, and choose "Only on this account".
2. Install the App on `lsst-sqre` with only this repository selected.
3. Generate a private key for the App, then store the App's client ID and the key in the `release` environment:

   ```sh
   gh variable set RELEASE_APP_CLIENT_ID --repo lsst-sqre/run-tox --env release --body '<client ID>'
   gh secret set RELEASE_APP_PRIVATE_KEY --repo lsst-sqre/run-tox --env release < private-key.pem
   rm private-key.pem
   ```

4. Add the App to the bypass list of the "Major version tags" ruleset, and to no other ruleset.

To rotate the key, generate a new one in the App's settings, set the secret again and delete the old key there.
Do not use this App in another workflow or store its key anywhere else: whatever holds the key can move the major tag.
