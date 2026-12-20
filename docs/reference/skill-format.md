# Skill package format

This page describes what conda-skills accepts. It does not define every agent's instruction format or establish that a skill is safe to use.

For a proposed shared convention across tools, see {doc}`../proposals/skill-packages`. That draft is not an adopted standard and does not replace this implementation reference.

## Relationship to Agent Skills

The [Agent Skills specification](https://agentskills.io/specification) defines the underlying format: a directory containing `SKILL.md`, YAML frontmatter with `name` and `description`, and Markdown instructions. It also defines optional fields such as `license`, `compatibility`, and `metadata`, and recommends `scripts/`, `references/`, and `assets/` directories for supporting files.

Conda-skills checks required metadata and filesystem containment, but it is not a complete specification validator. It does not validate optional fields or interpret their meaning. In particular, a skill's `allowed-tools` field does not grant permissions through this plugin. The checks below also restrict names to ASCII and reject Windows device names for portability.

## Installed layout and ownership

Conda-skills checks the selected environment's conda package records for two layouts.

| Layout | Recorded header |
|---|---|
| Shared with pixi-skills and skill-forge | `share/agent-skills/<name>/SKILL.md` |
| [Library Skills](https://library-skills.io/create/) bundled with Python packages | `<site-packages>/<package>/.agents/skills/<name>/SKILL.md` |

Each placeholder except `<site-packages>` represents one directory. The environment's `python` record supplies the path to `site-packages`. If the record omits the path, conda-skills uses conda's default for that Python version and platform. Environments without Python can still supply skills under `share/agent-skills/`.

For example, the conda package `fastapi-core` records `fastapi/.agents/skills/fastapi/SKILL.md` under `site-packages`. The library's copy lives inside the environment. Only an explicit link makes it available in a project's `.agents/skills/` or `.claude/skills/` directory.

Untracked files and pip-only installations are ignored. One package can supply several skills. If the same skill name occurs twice, even across layouts, discovery stops and reports both packages and paths.

The skill root and header must resolve inside the source environment. Companion files must remain inside the resolved skill root, including when they are symlinks. The entire directory is linked into the agent's skill directory so relative references to companion files keep working.

## Name

- At most 64 characters, matching `[a-z0-9]+(?:-[a-z0-9]+)*`.
- Lowercase ASCII letters and digits, with single hyphens between nonempty segments.
- No Windows device names: `con`, `prn`, `aux`, `nul`, `com1` through `com9`, or `lpt1` through `lpt9`. This restriction applies on every platform.
- The header's `name` must exactly match its directory name.

## Header

`SKILL.md` is a regular UTF-8 text file no larger than 1 MiB. This read limit is an implementation safeguard, not an Agent Skills specification requirement. YAML frontmatter starts on the first line and is enclosed by lines containing exactly `---`. LF and CRLF line endings are accepted. The parsed YAML must be a mapping containing:

| Field | Requirement |
|---|---|
| `name` | The directory name, with the rules above. |
| `description` | A string containing non-whitespace text, at most 1024 characters. |

Other metadata and the instruction body are not interpreted by this plugin. Agents may impose additional requirements. See {doc}`../how-to/package-a-skill` for authoring and build steps, and {doc}`../explanation/skill-safety` for the limits of validation.
