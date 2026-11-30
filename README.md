# paper2env

`paper2env` turns a research paper PDF into a working Docker image of the paper's software.

Trying a tool from a paper usually begins with the tedious part: finding the repository,
working out its dependencies, and getting it to build. `paper2env` does this part for you. It
reads the PDF, finds the repository the paper announces, and then has an LLM write a Dockerfile
and a short smoke test. After that, it builds the image and runs the test inside it. Whenever
the build or the test fails, it sends the error back to the LLM and tries again, so the result
is an image in which the software has actually run.

## How it works

| Step | What happens | LLM |
|---|---|---|
| 1. Extract | Collect the `github.com` and `gitlab.com` URLs in the PDF and rank them. A link to a whole repository in the paper body ranks highest, especially after words such as "open source" or "available at". In contrast, links to a single file or issue, and links found only in the reference list, rank low. | no |
| 2. Pick | Choose the repository released by the paper's authors, not one cited as related work. | yes |
| 3. Clone | Clone the repository and collect its build files, such as the README and the Makefile. | no |
| 4. Plan | Write a Dockerfile and one smoke-test command that runs the tool's main function on a small input. | yes |
| 5. Build | Run `docker build`. | no |
| 6. Test | Run the smoke-test command in the image, without network access. | no |
| 7. Judge | Decide from the output whether the test passed. | yes |
| 8. Repair | If the build or the test failed, send the error back, get a corrected Dockerfile and test, and return to step 5. There are at most five builds. | yes |

Each run ends with one of four results, which tell you how far it got:

| Result | Meaning |
|---|---|
| `NO REPO` | No repository of the paper's own was found in the PDF, or the clone failed. |
| `BUILD FAILED` | The repository was cloned, but the image did not build, even after the repairs. |
| `TEST FAILED` | The image built, but the smoke test still failed after the repairs. |
| `PASSED` | The image built and the smoke test passed. |

## Install

You need Python 3.10 or newer and `git`. In addition, `paper2env run` needs Docker and access
to Claude, whereas `paper2env extract` needs neither. Access to Claude means one of two things:
an Anthropic API key, or [Claude Code](https://claude.com/claude-code) installed and logged in.

```sh
sh install.sh
. .venv/bin/activate
```

The script creates a virtual environment in `.venv` and installs `paper2env` into it, together
with its two Python dependencies, `pypdf` and `anthropic`. It does not install Docker, so you
have to set that up yourself.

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
export ANTHROPIC_API_KEY=sk-ant-...    # leave this out to use Claude Code instead
paper2env run papers/e9patch.pdf --out runs/e9patch
```

If `ANTHROPIC_API_KEY` is set, `paper2env` calls Claude through the Anthropic API. Otherwise it
calls the `claude` command of Claude Code, so a Claude subscription is enough and no key is needed.

```
PASSED  repo=https://github.com/GJDuck/e9patch  builds=1  100.2s
report: runs/e9patch/report.json
```

The run leaves an image tagged `paper2env/<repository name in lower case>:latest`, so you can start using
the tool right away:

```sh
docker run --rm -it paper2env/e9patch:latest bash
```

The output directory, in turn, shows what happened during the run. It holds the cloned
repository (`repo/`), the final `Dockerfile`, the log of each build attempt (`build_1.log`,
`build_2.log`, ...), and `report.json`. The report records the result, the smoke test with its
output, and, if the run failed, the reason.

Use a separate `--out` directory for each paper, because an existing `repo/` inside it is
reused as it is.

| Option | Default | Meaning |
|---|---|---|
| `--out DIR` | `workdir` | Where the clone, the Dockerfile, the logs and the report are written. |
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
paper, the repository's build files, and the build and test output are sent to Claude, that is, to Anthropic.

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
export ANTHROPIC_API_KEY=sk-ant-...    # leave this out to use Claude Code instead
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

Since every paper needs at least one Docker build, a full run takes a while. To run only
some papers instead, pass one or more PDFs as arguments:

```sh
sh run_samples.sh papers/e9patch.pdf papers/redfat.pdf
```

## Limitations

- Only `github.com` and `gitlab.com` URLs are recognised, and they must be readable in the PDF
  text. As a result, a paper that links only a project website ends with `NO REPO`.
- The repository is cloned at its current head, not at the commit the paper evaluated.
- The LLM writes the smoke test and also judges its output. A test can therefore be too easy,
  and `PASSED` is not independent proof that the tool works.
- Each build file is cut at 6,000 characters before the LLM sees it. A long Makefile is
  therefore only partly visible.
- `PASSED` means that the software built and one short test ran. It does not mean that the
  paper's results reproduce.

## Built with

[pypdf](https://github.com/py-pdf/pypdf) for PDF text extraction, the
[Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) or Claude Code to
reach Claude for the LLM steps, and Docker for building and running.
