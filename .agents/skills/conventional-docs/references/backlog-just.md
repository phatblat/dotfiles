# Backlog just module

The skill ships `backlog.just` and `backlog.py` beside `SKILL.md`: a `just` module that lists the slug of every open item (`just backlog` or `just backlog list`) and files a new one (`just backlog new "<title>"`). The listing carries no priority or status, because the convention forbids both; order is the Roadmap's.

`new` folds accents to ASCII but rejects a title containing any other non-ASCII letter ("Bjørn", "Straße") instead of dropping it, so a slug is never silently corrupted; `doc backlog new` must follow the same rule. It also refuses to run when `docs/backlog/` does not exist: a repository either has no Backlog or has the directory, so adopting one means creating the directory by hand.

`new` does not touch the Roadmap. The convention makes the Roadmap an index of Backlog items, so add the new item's line there by hand. The generated skeleton also omits the optional trailing `## Notes` section on purpose; add it when the item needs it.

The module needs Python 3.8 or newer on `PATH` as `python3`, a dependency the rest of the skill, which is pure Markdown, does not have. `backlog.py` has no third-party imports.

The module overlaps the planned `doc backlog new` command (see `docs/backlog/add-the-doc-backlog-commands.md`). It exists for repositories that adopt the convention without the `doc` binary; once `doc backlog` ships, prefer it, and keep the slug and skeleton rules here in step with it.

To adopt it in a repository whose justfile you control:

1. Copy `backlog.py` to `scripts/backlog.py` and `backlog.just` to `.config/just/backlog.just`. The module's `set working-directory := '../..'` and its use of `justfile_directory()` to find `scripts/backlog.py` assume that location (repo root two levels up); adjust both if you place the files elsewhere. The recipes pass the repo root to the script explicitly with `--root`, so the script never depends on the working directory.
2. Import it from the project's `justfile` as a module, not with `import`, so its recipes live under the `backlog` namespace:

   ```just
   # Lists open backlog items and files new ones
   [group('backlog')]
   mod backlog '.config/just/backlog.just'

   alias bl := backlog
   ```

The `bl` alias belongs in the importing justfile: an alias inside the module can only target the module's own recipes and cannot see the module's name.
