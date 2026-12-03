# Release 3 — The command is macsetup

|  |  |
| -- | -- |
| **Status** | shipped |
| **Start Date** | 2026-12-03 |
| **Finish Date** | 2026-12-03 |

The command `rnfmac` becomes `macsetup`, and every host moves to it.

## Entry criteria

- Release 2 has shipped: every host runs `rnfmac` 3.1.0.

## Scope

<!-- BEGIN derived scope -->

| Feature | Epic | State |
| -- | -- | -- |
| [F3.1 — Rename the command to macsetup](../../specs/epics/E3-command-rename/F3.1-rename-command.md) | E3 | Closed |

<!-- END derived scope -->

## Decisions

- None.

## Breaking changes

- The command is `macsetup`; `rnfmac` is gone, with no alias. Its completion is
  `_macsetup`.
- In 4.1.0 the `RNFMAC_*` environment variables become `MACSETUP_*`, with no
  fallback. The shared profile in `macsetup-config` already uses
  `MACSETUP_PROFILE_LOADED`.
- `rnfmac self upgrade` from 3.1.0 cannot install this release. Re-run the
  bootstrap line on each host instead; it removes the old `rnfmac` links.
  Since the command is an interface, the release is a major version, `4.0.0`.

## Progress

Every feature of E3 is closed. `4.0.0` installs `macsetup` and removed the old
`rnfmac` links as each host re-ran the bootstrap line. `4.1.0` renames the
environment variables to `MACSETUP_*` and drops that one-time cleanup.
`macsetup-config`'s README and profile name `macsetup`.

## Commits

```bash
git log --oneline -E --grep='S3\.|F3\.|E3'
```

```text
fa16c88 E3, F3.1, S3.1.1: the command is macsetup; Release 3 started
3a19876 Release 3: bump to 4.0.0 for the macsetup rename
36b6761 S3.1.3: the environment variables are MACSETUP_*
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
| `rn-forge-macsetup` | 4.1.0 | `v4.1.0` | merge of `feature/release-3-env-vars` | `task validate` (143 tests) |
