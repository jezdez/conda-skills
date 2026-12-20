# Prior art

Conda-skills was inspired by Pavel Zwerschke's [pixi-skills](https://github.com/pavelzw/pixi-skills) and [skill-forge](https://github.com/pavelzw/skill-forge), which distribute agent instructions and supporting files through existing package managers. His post, [Managing Agent Skills with Your Package Manager](https://pavel.pink/blog/pixi-skills), describes the approach.

## The Agent Skills format

The underlying [Agent Skills specification](https://agentskills.io/specification) was originally developed by Anthropic and released as an open standard. It defines the skill directory, required metadata, instructions, and supporting resources. Its development is hosted in [agentskills/agentskills](https://github.com/agentskills/agentskills).

The format and the distribution method are separate: Agent Skills describes the content, while Pavel's work applies package managers to distributing it. Conda-skills adopts that distribution approach using conda's Python APIs. See {doc}`../reference/skill-format` for the distinction between specification requirements, package layout, and the checks performed here.

## Bringing the approach to conda

Conda-skills is an independent implementation built on conda's plugin API, environment lookup, and installed package records. It does not bundle pixi-skills source code.

Pixi-skills and conda-skills both find skills under `share/agent-skills/`, the layout used by skill-forge. Their discovery and validation rules differ. See {doc}`agent-discovery` for compatibility details.

The {doc}`../proposals/skill-packages` draft proposes documenting a shared packaging convention. It credits this work as its starting point and leaves unresolved differences for discussion with the maintainers. It is not an official conda specification.

## Skills bundled with libraries

[Library Skills](https://library-skills.io/create/) lets authors ship instructions with each library release. [FastAPI](https://github.com/fastapi/fastapi/pull/14982) and [Streamlit](https://github.com/streamlit/streamlit/pull/14745) include skill directories inside their Python packages.

The Library Skills CLI reads Python distribution metadata and also supports Node.js packages. Conda-skills recognizes the Python layout when a conda package records the header. It can list these skills alongside standalone ones without installing the Library Skills CLI. See {doc}`../reference/skill-format` for both paths and {doc}`skill-safety` before using both tools in one project.

See {doc}`../how-to/create-a-skill` to start writing a skill, and {doc}`skill-safety` for the separate question of whether to trust its instructions.
