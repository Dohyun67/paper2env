# paper2env

`paper2env` turns a research paper PDF into a working Docker image of the paper's software.

```
PDF --> find repo --> write Dockerfile + test --> build --> test --> image + report
                              ^                              |
                              +----- fix and try again ------+
```

Trying a tool from a paper usually begins with the tedious part: finding the repository,
working out its dependencies, and getting it to build. `paper2env` does this part for you. It
finds the repository in the PDF, and then an LLM writes a Dockerfile and a short test. If the
build or the test fails, the error goes back to the LLM, which corrects its answer. The result
is therefore an image in which the software has actually run.

## Features

- **Starts from the PDF.** It finds the repository that the paper itself releases, among all
  the URLs that the paper cites.
- **Uses the project's own build files.** The LLM writes the Dockerfile and the test from the
  README, the Makefile and the other build files of the repository.
- **Repairs its own failures.** A failed build or test goes back to the LLM together with the
  error, for up to five builds.
- **Tests in a sandbox.** The smoke test runs without network access and with memory, CPU and
  process limits.
- **Keeps everything.** A run leaves a ready image, the Dockerfile, every build log, and a
  report.
- **Works with an API key or a subscription.** It reaches Claude through an Anthropic API
  key, or through Claude Code if no key is set.

## How it works

| Step | What happens | LLM |
|---|---|---|
| 1. Extract | Collect the `github.com` and `gitlab.com` URLs in the PDF and rank them by simple rules. | no |
| 2. Pick | Choose the repository released by the paper's authors, not one cited as related work. | yes |
| 3. Clone | Clone the repository and collect its build files, such as the README and the Makefile. | no |
| 4. Plan | Write a Dockerfile and one smoke-test command that runs the tool's main function on a small input. | yes |
| 5. Build | Run `docker build`. | no |
| 6. Test | Run the smoke-test command in the image, without network access. | no |
| 7. Judge | Decide from the exit code and the output whether the test passed. | yes |
| 8. Repair | If the build or the test failed, send the error back, get a corrected Dockerfile and test, and return to step 5. There are at most five builds. | yes |

Each run ends with one of four results, which tell you how far it got:

| Result | Meaning |
|---|---|
| `NO REPO` | No repository of the paper's own was found in the PDF, or the clone failed. |
| `BUILD FAILED` | The repository was cloned, but the image did not build, even after the repairs. |
| `TEST FAILED` | The image built, but the smoke test still failed after the repairs. |
| `PASSED` | The image built and the smoke test passed. |

## Install

You need three things:

- Python 3.10 or newer, and `git`.
- Docker, installed and running. If you do not have it yet, see [Install Docker](#install-docker)
  below.
- Access to Claude, in one of two ways:
  - an Anthropic API key, set with `export ANTHROPIC_API_KEY=sk-ant-...`, or
  - [Claude Code](https://claude.com/claude-code), installed and logged in. `paper2env` uses
    it whenever no key is set, so a Claude subscription is enough.

Then install `paper2env`:

```sh
sh install.sh
. .venv/bin/activate
```

The script creates a virtual environment in `.venv` and installs `paper2env` into it, together
with its two Python dependencies, `pypdf` and `anthropic`.

### Install Docker

`install.sh` does not install Docker, because this needs administrator rights and differs
from system to system.

On Ubuntu or Debian, install it with `apt`:

```sh
sudo apt-get update
sudo apt-get install -y docker.io
sudo usermod -aG docker $USER
```

The last command lets you run `docker` without `sudo`. Log out and in again for it to take
effect. On another Linux distribution, follow the
[Docker Engine guide](https://docs.docker.com/engine/install/).

On macOS and Windows, install [Docker Desktop](https://docs.docker.com/get-started/get-docker/)
and start it.

Then check that Docker works:

```sh
docker run --rm hello-world
```

## Usage

### Find the repository

```sh
paper2env extract papers/e9patch.pdf
```

```
https://github.com/GJDuck/e9patch
```

This prints the repository that the paper most likely announces. Because the command uses
neither the LLM nor Docker, it is a quick way to check a paper before building anything.

### Build the software

```sh
paper2env run papers/e9patch.pdf --out runs/e9patch
```

```
PASSED  repo=https://github.com/GJDuck/e9patch  builds=1  100.2s
report: runs/e9patch/report.json
```

The run leaves an image named `paper2env/<repository name in lower case>:latest`, so you can
start using the tool right away:

```sh
docker run --rm -it paper2env/e9patch:latest bash
```

The output directory, in turn, shows what happened during the run:

| File | Content |
|---|---|
| `report.json` | The result, the smoke test with its output, and, if the run failed, the reason. |
| `Dockerfile` | The final Dockerfile. |
| `build_1.log`, `build_2.log`, ... | The log of each build attempt. |
| `repo/` | The cloned repository. |

Use a separate `--out` directory for each paper, because an existing `repo/` inside it is
reused as it is.

| Option | Default | Meaning |
|---|---|---|
| `--out DIR` | `workdir` | The output directory. |
| `--max-iters N` | `5` | Maximum number of build attempts. |
| `--platform P` | host platform | For example, `linux/amd64`. |
| `--model M` | `claude-sonnet-5-5` | The Claude model to use. |

The command exits with `0` for `PASSED` and with `1` otherwise. If Docker is missing, or
if there is neither an API key nor Claude Code, it exits with `2` before doing anything.

## Safety

`paper2env` builds code that nobody has reviewed, so two things are worth knowing. First,
`docker build` runs the repository's build scripts with network access, because builds have
to download their dependencies. The smoke test, in contrast, runs with no network, with
memory, CPU and process limits, and with no host directories mounted. Second, parts of the
paper, the repository's build files, and the build and test output are sent to Claude, that
is, to Anthropic.

Built images stay on your machine until you remove them with `docker rmi paper2env/<name>:latest`.

## Run the sample papers

`papers/` holds ten papers whose repositories are small enough to build quickly.

| File | Paper | Repository |
|---|---|---|
| `e9patch.pdf` | E9Patch (PLDI 2020) | `GJDuck/e9patch` |
| `redfat.pdf` | RedFat (EuroSys 2022) | `GJDuck/RedFat` |
| `retrowrite.pdf` | RetroWrite (S&P 2020) | `HexHive/retrowrite` |
| `pycg.pdf` | PyCG (ICSE 2021) | `vitsalis/pycg` |
| `slither.pdf` | Slither (WETSEB 2019) | `crytic/slither` |
| `agentless.pdf` | Agentless (2024) | `OpenAutoCoder/Agentless` |
| `repo2run.pdf` | Repo2Run (2025) | `bytedance/Repo2Run` |
| `simdjson.pdf` | simdjson (VLDB Journal 2019) | `lemire/simdjson` |
| `fastfloat.pdf` | fast_float (Software: Practice and Experience 2021) | `fastfloat/fast_float` |
| `croaring.pdf` | CRoaring (Software: Practice and Experience 2018) | `RoaringBitmap/CRoaring` |

For all ten, step 1 already ranks the right repository first.

To run all ten, start one script:

```sh
sh run_samples.sh
```

The script first installs `paper2env` if that has not been done yet. It then runs the papers
one after another, writes each result to `runs/<paper>/`, and finally prints a summary such
as this:

```
== summary
e9patch        PASSED  repo=https://github.com/GJDuck/e9patch  builds=1  100.2s
...
```

A full run takes about 20 minutes on an x86-64 server, since every paper needs at least one
Docker build. To run only some papers instead, pass one or more PDFs as arguments:

```sh
sh run_samples.sh papers/e9patch.pdf papers/redfat.pdf
```

The results of one full run, with the report and the Dockerfile of every paper, are in
[`results/`](results/).

## Limitations

- `PASSED` means that the software built and one short test ran. It does not mean that the
  paper's results reproduce.
- The LLM writes the smoke test and also judges its output. A test can therefore be too easy,
  and `PASSED` is not independent proof that the tool works.
- The LLM's answers vary, so two runs on the same paper can need a different number of builds.
- Only `github.com` and `gitlab.com` URLs are recognised, and they must be readable in the PDF
  text. As a result, a paper that links only a project website ends with `NO REPO`.
- The repository is cloned at its current head, not at the commit the paper evaluated.
- Each build file is cut at 6,000 characters before the LLM sees it. A long Makefile is
  therefore only partly visible.
- Some tools run only on x86-64; among the samples these are E9Patch and RedFat.
  On an ARM machine, such as an Apple-silicon Mac, their images need emulation, which is slow
  and has not been tested.

## Built with

[pypdf](https://github.com/py-pdf/pypdf) for PDF text extraction, the
[Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) or Claude Code to
reach Claude for the LLM steps, and Docker for building and running.
