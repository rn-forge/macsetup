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

S3.1.1 is closed: the package installs `macsetup`. Next is S3.1.2, moving each
host once the release is published.

## Commits

```bash
git log --oneline -E --grep='S3\.|F3\.|E3'
```

```text
```

## Exit criteria

- Every feature on this release is closed.
- No Dependabot pull request is open against the default branch, or each open
  one is listed here as deferred, with its reason.

## Shipped

| Deliverable | Version | Tag | Commit | Verification |
| -- | -- | -- | -- | -- |
