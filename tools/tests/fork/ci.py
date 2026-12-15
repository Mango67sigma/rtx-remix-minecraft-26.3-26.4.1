# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""CI as the fork's tests run it without a runner: .github/scripts/validate-project-state.ps1 on the checkout's catalog
or on a scratch checkout that holds another, and a workflow step's script with the environment the workflow gives it.

The tools suite has no YAML library, so the workflow readers here are line scans that know how the two workflows are
laid out: jobs two spaces in, their steps six, and a step's keys eight."""

import json
import os
import re
import shutil
import subprocess
import textwrap
from pathlib import Path
from typing import Any

from rtx_tools.benchmark import util

GITHUB = util.PROJECT_DIR / ".github"
WORKFLOWS = GITHUB / "workflows"
VALIDATOR = GITHUB / "scripts" / "validate-project-state.ps1"
POWERSHELL = ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass"]


def written_values(path: Path) -> dict[str, str]:
    """The KEY=VALUE lines a script appended to a GITHUB_OUTPUT or GITHUB_ENV file."""
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line)


def validate(
    validator: Path, tmp_path: Path, *arguments: str
) -> tuple[subprocess.CompletedProcess[str], dict[str, str]]:
    """Run a validator as a workflow does and return the process with what it wrote to GITHUB_OUTPUT."""
    output = tmp_path / "github-output.txt"
    output.unlink(missing_ok=True)
    result = subprocess.run(
        [*POWERSHELL, "-File", str(validator), "-GitHubOutput", str(output), *arguments],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return result, written_values(output)


def scratch_checkout(root: Path, state: dict[str, Any]) -> Path:
    """A checkout at `root` holding the validator, `state` as its project-state.json, and the directories the state
    names. Returns its validator."""
    scripts = root / ".github" / "scripts"
    scripts.mkdir(parents=True)
    shutil.copy2(VALIDATOR, scripts / VALIDATOR.name)
    (root / "project-state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    for version in state["versions"].values():
        (root / version["minecraft"]["module"]).mkdir(parents=True, exist_ok=True)
        (root / version.get("rendererCore", "renderer-core")).mkdir(parents=True, exist_ok=True)
        for loader in version["loaders"].values():
            module = root / loader["module"]
            module.mkdir(parents=True, exist_ok=True)
            (module / "build.gradle").write_text("", encoding="utf-8")
    return scripts / VALIDATOR.name


def job(workflow: Path, name: str) -> list[str]:
    """One job's lines, from its `  <name>:` line to the next job."""
    lines = workflow.read_text(encoding="utf-8").splitlines()
    start = lines.index(f"  {name}:", lines.index("jobs:"))
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^ {0,2}\S", lines[i])), len(lines))
    return lines[start:end]


def steps(workflow: Path, job_name: str) -> list[list[str]]:
    """The steps of a job, each as its lines."""
    found: list[list[str]] = []
    for line in job(workflow, job_name):
        if line.startswith("      - "):
            found.append([line])
        elif found and not re.match(r"^ {0,6}\S", line):
            found[-1].append(line)
    return found


def step(workflow: Path, job_name: str, name: str) -> list[str]:
    """The lines of the step called `name` in a job."""
    matches = [lines for lines in steps(workflow, job_name) if f"      - name: {name}" == lines[0]]
    assert len(matches) == 1, f"{workflow.name} job {job_name} has {len(matches)} steps named {name!r}"
    return matches[0]


def step_environment(lines: list[str], context: dict[str, str]) -> dict[str, str]:
    """A step's `env:` mapping with each `${{ expression }}` replaced by its value in `context`."""
    environment: dict[str, str] = {}
    start = next((i for i, line in enumerate(lines) if line == "        env:"), None)
    if start is None:
        return environment
    for line in lines[start + 1 :]:
        entry = re.fullmatch(r" {10}(\w+): (.*)", line)
        if entry is None:
            break
        expression = re.fullmatch(r"\$\{\{ (.+) \}\}", entry[2])
        environment[entry[1]] = context[expression[1]] if expression else entry[2]
    return environment


def step_script(lines: list[str]) -> str:
    """A step's `run:` script: a literal block as its lines, a folded one as one line, or a quoted scalar."""
    index = next(i for i, line in enumerate(lines) if line.startswith("        run: "))
    value = lines[index].removeprefix("        run: ")
    if value in ("|", ">"):
        block = []
        for line in lines[index + 1 :]:
            if line.strip() and not line.startswith(" " * 10):
                break
            block.append(line)
        text = textwrap.dedent("\n".join(block)).strip("\n")
        return text if value == "|" else " ".join(part.strip() for part in text.splitlines() if part.strip())
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value


def run_step(lines: list[str], workspace: Path, environment: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """Run a step's script from a file in `workspace`, as Actions runs it, with `environment` over this process's."""
    script = workspace / "step.ps1"
    script.write_text(step_script(lines), encoding="utf-8")
    return subprocess.run(
        [*POWERSHELL, "-File", str(script)],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        cwd=workspace,
        env={**os.environ, **environment, "GITHUB_WORKSPACE": str(workspace)},
    )


GRADLE_ARGUMENTS = "gradle-arguments.txt"


def stub_gradle(workspace: Path) -> Path:
    """A gradlew.bat in `workspace` that records the arguments of each call, one call a line, and succeeds."""
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "gradlew.bat").write_text(f'@echo off\r\n>>"%~dp0{GRADLE_ARGUMENTS}" echo %*\r\n', encoding="ascii")
    return workspace


def gradle_calls(workspace: Path) -> list[list[str]]:
    recorded = workspace / GRADLE_ARGUMENTS
    if not recorded.exists():
        return []
    return [line.split() for line in recorded.read_text(encoding="utf-8", errors="replace").splitlines()]
