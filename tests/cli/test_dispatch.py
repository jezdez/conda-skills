from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("command", ["skill", "skills"])
@pytest.mark.parametrize("old_command", ["install", "remove"])
def test_installed_cli_rejects_old_command_spellings(
    prefix: Path, run_cli, command: str, old_command: str
) -> None:
    result = run_cli(old_command, "example", "-p", str(prefix), command=command)
    assert result.returncode == 2
    assert f"invalid choice: '{old_command}'" in result.stderr


def test_plural_alias_uses_same_commands(prefix: Path, run_cli) -> None:
    result = run_cli("list", "-p", str(prefix), "--json", command="skills")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)[0]["name"] == "example"


@pytest.mark.parametrize("command", ["skill", "skills"])
def test_installed_cli_roundtrip(prefix: Path, run_cli, command: str) -> None:
    active = {"CONDA_PREFIX": str(prefix), "CONDA_DEFAULT_ENV": str(prefix)}
    listed = run_cli("list", "--json", command=command, env=active)
    assert listed.returncode == 0, listed.stderr
    assert json.loads(listed.stdout)[0]["name"] == "example"
    linked = run_cli("link", "example", "--json", command=command, env=active)
    assert linked.returncode == 0, linked.stderr
    payload = json.loads(linked.stdout)
    target = Path(payload["path"])
    assert payload == {"name": "example", "path": str(target)}
    assert target.is_symlink()
    state = run_cli("status", "--json", command=command)
    assert state.returncode == 0, state.stderr
    assert json.loads(state.stdout)[0]["state"] == "linked"
    removed = run_cli("unlink", "example", "--json", command=command)
    assert removed.returncode == 0, removed.stderr
    assert json.loads(removed.stdout) == {"name": "example", "removed": True}
    assert not target.is_symlink()
    assert (prefix / "share/agent-skills/example/SKILL.md").is_file()


def test_installed_cli_uses_configured_json(prefix: Path, run_cli) -> None:
    result = run_cli("list", "-p", str(prefix), env={"CONDA_JSON": "true"})
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)[0]["name"] == "example"


def test_installed_bundled_skill(
    prefix: Path, bundled_skill: Path, tmp_path: Path, run_cli
) -> None:
    env = {
        "CONDA_ENVS_PATH": str(prefix.parent),
        "CONDA_PREFIX": str(tmp_path / "other"),
    }
    source = ("-n", prefix.name, "--json")
    listed = run_cli("list", *source, env=env)
    assert listed.returncode == 0, listed.stderr
    standalone, bundled = json.loads(listed.stdout)
    assert standalone["name"] == "example"
    assert bundled == {
        "name": "fastapi",
        "description": "Build an API.",
        "package": "fastapi-core",
        "version": "1.0",
        "path": str(bundled_skill),
    }
    preview = run_cli(
        "inspect", "fastapi", "--file", "references/guide.md", *source, env=env
    )
    assert preview.returncode == 0, preview.stderr
    assert json.loads(preview.stdout) == {
        **bundled,
        "file": "references/guide.md",
        "kind": "text",
        "content": "API guide\n",
    }
    linked = run_cli("link", "fastapi", *source, env=env)
    assert linked.returncode == 0, linked.stderr
    target = tmp_path / ".agents/skills/fastapi"
    assert target.resolve() == bundled_skill
    assert (target / "references/guide.md").read_text() == "API guide\n"
    removed = run_cli(
        "unlink", "fastapi", "--json", env={"CONDA_PREFIX": str(tmp_path / "another")}
    )
    assert removed.returncode == 0, removed.stderr
    assert json.loads(removed.stdout) == {"name": "fastapi", "removed": True}
    assert not target.is_symlink()
    assert (bundled_skill / "SKILL.md").is_file()


@pytest.mark.parametrize("backend", ["agents", "claude"])
@pytest.mark.parametrize("json_from_env", [False, True])
def test_cli_roundtrip(
    prefix: Path, render_cli, monkeypatch, backend: str, json_from_env: bool
) -> None:
    json_args = () if json_from_env else ("--json",)
    if json_from_env:
        monkeypatch.setenv("CONDA_JSON", "true")
    listed = render_cli("list", "-p", str(prefix), *json_args)
    assert json.loads(listed)[0]["name"] == "example"
    for _ in range(2):
        linked = render_cli(
            "link",
            "example",
            "-p",
            str(prefix),
            "--backend",
            backend,
            *json_args,
        )
        assert Path(json.loads(linked)["path"]).is_symlink()
    state = render_cli("status", "--backend", backend, *json_args)
    assert json.loads(state)[0]["state"] == "linked"
    removed = render_cli(
        "unlink",
        "example",
        "--backend",
        backend,
        *json_args,
    )
    assert json.loads(removed)["removed"] is True
    assert (prefix / "share/agent-skills/example/SKILL.md").is_file()


@pytest.mark.parametrize("json_from_env", [False, True])
def test_malformed_yaml_is_a_normal_cli_error(
    prefix: Path, run_cli, json_from_env: bool
) -> None:
    (prefix / "share/agent-skills/example/SKILL.md").write_text(
        "---\nname: example\ndescription: [broken\n---\n", encoding="utf-8"
    )
    json_args = () if json_from_env else ("--json",)
    env = {"CONDA_JSON": "true"} if json_from_env else None
    result = run_cli("list", "-p", str(prefix), *json_args, env=env)
    assert result.returncode != 0
    payload = json.loads(result.stdout)
    assert payload["exception_name"] == "CondaError"
    assert "traceback" not in payload


def test_unknown_environment_lookup_does_not_create_directories(
    tmp_path: Path, run_cli
) -> None:
    envs = tmp_path / "not-created"
    result = run_cli(
        "list",
        "-n",
        "absent-skill-test",
        "--json",
        env={"CONDA_ENVS_PATH": str(envs)},
    )
    assert result.returncode != 0
    assert "EnvironmentNameNotFound" in json.loads(result.stdout)["exception_name"]
    assert not envs.exists()


def test_cli_ignores_inherited_xdg_config(tmp_path: Path, monkeypatch, request) -> None:
    config = tmp_path / "external-config/conda"
    config.mkdir(parents=True)
    (config / "condarc").write_text("channels: [\n", encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config.parent))
    run_cli = request.getfixturevalue("run_cli")
    result = run_cli("status", "--json")
    assert result.returncode == 0, result.stderr + result.stdout
    assert json.loads(result.stdout) == []


@pytest.mark.skipif(sys.platform == "win32", reason="Windows forbids controls in paths")
def test_error_paths_are_safe_in_human_output(tmp_path: Path, run_cli) -> None:
    project = tmp_path / "project\x1b[31m"
    project.mkdir()
    (project / ".agents").symlink_to(tmp_path, target_is_directory=True)
    result = run_cli("status", cwd=project)
    assert result.returncode != 0
    assert "\x1b" not in result.stderr
    assert r"project\x1b[31m" in result.stderr
    structured = run_cli("status", "--json", cwd=project)
    assert structured.returncode != 0
    assert "project\x1b[31m" in json.loads(structured.stdout)["error"]
