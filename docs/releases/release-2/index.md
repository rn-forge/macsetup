# Release 2 — shkit on every host

|  |  |
| -- | -- |
| **Status** | shipped |
| **Start Date** | 2026-12-03 |
| **Finish Date** | 2026-12-03 |

macsetup installs and checks shkit as a machine component, and the shared
profile loads it without breaking a shell that lacks it.

## Entry criteria

- Release 1 has shipped: every host runs the Python `rnfmac` 3.0.0.

## Scope

<!-- BEGIN derived scope -->

| Feature | Epic | State |
| -- | -- | -- |
| [F2.1 — Install and check shkit as a system component](../../specs/epics/E2-shkit/F2.1-install-shkit.md) | E2 | Closed |

<!-- END derived scope -->

## Decisions

- None yet.

## Breaking changes

- None.

## Progress

Every feature of E2 is closed. `system init` installs shkit and `system doctor`
checks it; the shared profile in `macsetup-config` sources shkit only when it is
present.

## Commits

```bash
git log --oneline -E --grep='S2\.|F2\.|E2'
```

```text
0911404 S2.1.1: system init installs shkit; system doctor checks it
bc165dc E2, F2.1: plan shkit as a system component; brief S2.1.1; Release 2 planned
```

## Exit criteria

- Every feature on this release is closed.
- No Dependabot pull request is open against the default branch, or each open
  one is listed here as deferred, with its reason.

## Shipped

No Dependabot pull request is open.

| Deliverable | Version | Tag | Commit | Verification |
| -- | -- | -- | -- | -- |
| `rn-forge-macsetup` | 3.1.0 | `v3.1.0` | merge of `feature/release-2` | `task validate` (143 tests); `sync`, then a new zsh with shkit present and moved aside, on rohitmacmini |
