# Release 3 — The command is macsetup

|  |  |
| -- | -- |
| **Status** | in progress |
| **Start Date** | 2026-12-03 |

The command `rnfmac` becomes `macsetup`, and every host moves to it.

## Entry criteria

- Release 2 has shipped: every host runs `rnfmac` 3.1.0.

## Scope

<!-- BEGIN derived scope -->

| Feature | Epic | State |
| -- | -- | -- |
| [F3.1 — Rename the command to macsetup](../../specs/epics/E3-command-rename/F3.1-rename-command.md) | E3 | Active |

<!-- END derived scope -->

## Decisions

- None.

## Breaking changes

- The command is `macsetup`; `rnfmac` is gone, with no alias. Its completion is
  `_macsetup`. The `RNFMAC_*` environment variables keep their names.
- `rnfmac self upgrade` from 3.1.0 cannot install this release. Re-run the
  bootstrap line on each host instead; it removes the old `rnfmac` links.
  Since the command is an interface, the release is a major version, `4.0.0`.

## Progress

S3.1.1 is closed: the package installs `macsetup`, published as `4.0.0` when
`feature/release-3` merges. S3.1.2 follows the publish: each host re-runs the
bootstrap line, and `macsetup-config`'s README moves to the new name. F3.1, E3
and this release close when it does.

## Commits

```bash
git log --oneline -E --grep='S3\.|F3\.|E3'
```

```text
fa16c88 E3, F3.1, S3.1.1: the command is macsetup; Release 3 started
```

## Exit criteria

- Every feature on this release is closed.
- No Dependabot pull request is open against the default branch, or each open
  one is listed here as deferred, with its reason.

## Shipped

No Dependabot pull request is open.

| Deliverable | Version | Tag | Commit | Verification |
| -- | -- | -- | -- | -- |
| `rn-forge-macsetup` | 4.0.0 | `v4.0.0` | merge of `feature/release-3` | `task validate` (145 tests) |
