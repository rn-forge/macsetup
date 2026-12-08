# Release 4 — Host configuration in TOML

|  |  |
| -- | -- |
| **Status** | planned |

Host configuration moves to one TOML file per level in `macsetup-config`, with
runtimes opt-in per host. The E4 features on this release ship together as
`5.0.0`, because the config format changes incompatibly.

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

<!-- END derived scope -->

## Decisions

- [ADR-0001](../../adr/ADR-0001.md): host configuration is one TOML file per
  level, read and merged with `rn-forge-commons` (`DocumentUtils`,
  `DictUtils.merge_layers`, `StrictDataclassMixin`); no dependency is added.

## Breaking changes

- `macsetup-config` is read from `shared/macsetup.toml` and
  `hosts/<host>/macsetup.toml`. The `*-versions` files and per-host Brewfiles
  are no longer read and are deleted once every host runs `5.0.0`.
- A runtime is installed only when the host enables it.
- Invalid config makes the commands that read it fail.

## Progress

F4.1–F4.4 and F4.6 closed; F4.5 waits on S4.5.3, the cutover.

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
