# Release 4 — Host configuration in TOML

|  |  |
| -- | -- |
| **Status** | planned |

Host configuration moves to one TOML file per level in `macsetup-config`, with
each tool's table on a host extending shared presets for that tool. The E4
features on this release ship together as `6.0.0`, because the config format
changes incompatibly. `5.0.0` was tagged but never deployed; presets
([F4.8](../../specs/epics/E4-host-toml/F4.8-presets.md)), then tool tables
([F4.9](../../specs/epics/E4-host-toml/F4.9-tool-tables.md)), superseded its
format before the cutover.

## Entry criteria

- Release 3 has shipped: every host runs `macsetup` 4.1.0.

## Scope

<!-- BEGIN derived scope -->

| Feature | Epic | State |
| -- | -- | -- |
| [F4.1 — Config model](../../specs/epics/E4-host-toml/F4.1-config-model.md) | E4 | Closed |
| [F4.2 — Runtimes from TOML with host opt-in](../../specs/epics/E4-host-toml/F4.2-runtimes.md) | E4 | Closed |
| [F4.3 — Profile from TOML](../../specs/epics/E4-host-toml/F4.3-profile.md) | E4 | Closed |
| [F4.4 — Brew packages from TOML](../../specs/epics/E4-host-toml/F4.4-brew.md) | E4 | Closed |
| [F4.5 — Migration and cutover](../../specs/epics/E4-host-toml/F4.5-migration-cutover.md) | E4 | Active |
| [F4.6 — Align with pykit](../../specs/epics/E4-host-toml/F4.6-align-pykit.md) | E4 | Closed |
| [F4.8 — Shared presets a host includes](../../specs/epics/E4-host-toml/F4.8-presets.md) | E4 | Closed |
| [F4.9 — One table per tool, extending shared presets](../../specs/epics/E4-host-toml/F4.9-tool-tables.md) | E4 | Closed |
| [F4.10 — Config model on pydantic](../../specs/epics/E4-host-toml/F4.10-pydantic-model.md) | E4 | New |
| [F4.11 — doctor is the one check verb](../../specs/epics/E4-host-toml/F4.11-doctor-surface.md) | E4 | New |

<!-- END derived scope -->

## Decisions

- [ADR-0001](../../adr/ADR-0001.md): host configuration is one TOML file per
  level, read and merged with `rn-forge-commons` (`DocumentUtils`,
  `DictUtils.merge_layers`) and validated with its pydantic `StrictModel`,
  every failure reported at once.
- [ADR-0002](../../adr/ADR-0002.md): shared holds presets a host includes;
  supersedes ADR-0001's merge of shared into every host, `brew.exclude` and
  `runtimes.enabled`.
- [ADR-0003](../../adr/ADR-0003.md): one table per tool, each extending shared
  presets with `extends` and `exclude`; supersedes ADR-0002.

## Breaking changes

- `macsetup-config` is read from `shared/macsetup.toml` and
  `hosts/<host>/macsetup.toml`. The `*-versions` files and per-host Brewfiles
  are no longer read and are deleted once every host runs `6.0.0`.
- A tool is managed on a host only when the host has its table; shared applies
  only through the presets that table extends.
- A runtime is installed only when the host has its `uv`, `nvm` or `sdkman`
  table.
- Invalid config makes the commands that read it fail.

## Progress

F4.1–F4.4, F4.6 and F4.8 closed. F4.9 is new. F4.5 waits on S4.5.3, the cutover,
which ships `6.0.0`.

## Commits

```bash
git log --oneline -E --grep='S4\.|F4\.|E4'
```

## Exit criteria

- Every feature on this release is closed.
- No Dependabot pull request is open against the default branch, or each open
  one is listed here as deferred, with its reason.

## Shipped

| Deliverable | Version | Tag | Commit | Verification |
| -- | -- | -- | -- | -- |
