# Release 2 — shkit on every host

|  |  |
| -- | -- |
| **Status** | planned |

macsetup installs and checks shkit as a machine component, and the shared
profile loads it without breaking a shell that lacks it.

## Entry criteria

- Release 1 has shipped: every host runs the Python `rnfmac` 3.0.0.

## Scope

<!-- BEGIN derived scope -->

| Feature | Epic | State |
| -- | -- | -- |
| [F2.1 — Install and check shkit as a system component](../../specs/epics/E2-shkit/F2.1-install-shkit.md) | E2 | New |

<!-- END derived scope -->

## Decisions

- None yet.

## Breaking changes

- None.

## Progress

F2.1 is briefed: S2.1.1 is ready to build. S2.1.2 is a `macsetup-config` edit
made by hand.

## Commits

```bash
git log --oneline -E --grep='S2\.|F2\.|E2'
```

## Exit criteria

- Every feature on this release is closed.
- No Dependabot pull request is open against the default branch, or each open
  one is listed here as deferred, with its reason.

## Shipped

| Deliverable | Version | Tag | Commit | Verification |
| -- | -- | -- | -- | -- |
