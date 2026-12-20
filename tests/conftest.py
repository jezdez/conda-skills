from __future__ import annotations

import json
import os
from pathlib import Path

import pytest


def write_record(
    prefix: Path, name: str, version: str, files: list[str], **metadata: str
) -> None:
    """Record the files installed by one conda package in a test environment."""
    dist = f"{name}-{version}-0"
    (prefix / f"conda-meta/{dist}.json").write_text(
        json.dumps(
            {
                "name": name,
                "version": version,
                "build": "0",
                "build_number": 0,
                "channel": "https://example.invalid/skills",
                "subdir": "noarch",
                "fn": f"{dist}.conda",
                "files": files,
                **metadata,
            }
        ),
        encoding="utf-8",
    )


@pytest.fixture
def prefix(tmp_path: Path) -> Path:
    prefix = tmp_path / "env"
    (prefix / "conda-meta").mkdir(parents=True)
    (prefix / "conda-meta/history").touch()
    skill = prefix / "share/agent-skills/example"
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        '---\nname: example\ndescription: "Example: useful guidance"\n---\n'
        "# Example\nSee [reference](references/example.md).\n",
        encoding="utf-8",
    )
    (skill / "references/example.md").write_text("# Reference\n", encoding="utf-8")
    write_record(
        prefix,
        "agent-skill-example",
        "1.0",
        [
            "share/agent-skills/example/SKILL.md",
            "share/agent-skills/example/references/example.md",
        ],
    )
    return prefix


@pytest.fixture
def bundled_skill(prefix: Path, request: pytest.FixtureRequest) -> Path:
    """Install a library and its skill beside the standalone example."""
    site = getattr(request, "param", None)
    metadata = {"python_site_packages_path": site} if site else {}
    write_record(prefix, "python", "3.13.1", [], **metadata)
    site = site or (
        "Lib/site-packages" if os.name == "nt" else "lib/python3.13/site-packages"
    )
    root = f"{site}/fastapi/.agents/skills/fastapi"
    skill = prefix / root
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\nname: fastapi\ndescription: Build an API.\n---\n", encoding="utf-8"
    )
    (skill / "references/guide.md").write_text("API guide\n", encoding="utf-8")
    write_record(
        prefix,
        "fastapi-core",
        "1.0",
        [f"{root}/SKILL.md", f"{root}/references/guide.md"],
    )
    return skill
