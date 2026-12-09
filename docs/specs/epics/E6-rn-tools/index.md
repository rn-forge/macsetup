# E6 — macsetup moves to rn-tools

|  |  |
| -- | -- |
| **State** | New |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F6.1 — rn-tools/macsetup at v0.1.0](F6.1-new-repository.md) | New | — | 3 New |
| [F6.2 — Decisions and open work, written as they stand](F6.2-docs-carried-forward.md) | New | — | 3 New |
| [F6.3 — rn-tools/macsetup-config](F6.3-config-repository.md) | New | — | 1 New |
| [F6.4 — Every host runs macsetup from rn-tools](F6.4-host-cutover.md) | New | — | 1 New |
| [F6.5 — rn-forge repositories archived at the shell era](F6.5-archive.md) | New | — | 1 New |

<!-- END derived features -->

macsetup and its config continue as new repositories under the `rn-tools`
organisation, starting at v0.1.0. The code is carried over and the history of
the shell product and its port to Python is left behind. Both `rn-forge`
repositories are rolled back to their last shell-based commit and archived
there.

## Context

`rn-forge` holds the platform that other repositories build on: kiln, pykit,
shkit. `rn-tools` holds the tools the owner runs: agentkit, resume-builder.
macsetup is a tool. agentkit made the same move: `rn-forge/agentkit` is archived
and `rn-tools/agentkit` restarted at 0.1.0.

Since 2026-11-21 this repository has carried the port from the shell product
(E1), shkit's install (E2), the `rnfmac` → `macsetup` rename (E3) and the TOML
host config (E4). Its specs, release pages, ADRs and AGENTS.md describe much of
that as changes from what came before. A new repository states the same
behaviour and decisions as they are now, so an agent reading it does not reason
through the migration.

## Decisions

Agreed with the owner on 2026-12-09:

- **Repository:** `rn-tools/macsetup`, with config in `rn-tools/macsetup-config`
  (private).
- **Version:** the first release is v0.1.0. The release notes say it continues
  `rn-forge/macsetup` v5.0.0.
- **Module:** the package imports as `macsetup`, under `src/macsetup/`, as
  agentkit decided in its F4.6: nothing imports a command-line tool, so a
  parent namespace says nothing about who owns it. The `rn_forge.commons`,
  `rn_forge.cli` and `rn_forge.tooling` imports stay as they are.
- **Code is carried over, not rewritten.** `src/` and `tests/` come over from
  the tip of `port-baseline` with only the module rename and the org changes.
  Code that only exists for the port or the rename is dropped.
- **History stays behind.** E1–E3, the release pages,
  `docs/specs/python-tool-port.md`, `docs/specs/agentkit-alignment.md` and
  every `rnfmac` mention stay out of the new repository. Open work (rest of
  E4, all of E5) is rewritten there as that repository's own epics.
- **Archive at the shell era.** `main` of `rn-forge/macsetup` is reset to v2.4.1
  (`525d83f`, 2026-09-16), the last commit before the port plan. `main` of
  `rn-forge/macsetup-config` is reset to `a62b94c` (2026-10-21), the last
  commit before F1.1. Both repositories are then archived. The Python history
  is kept locally.
- **Unchanged:** `$RNF_HOME`, the product directory `$RNF_HOME/macsetup/`, the
  config checkout at `$RNF_HOME/macsetup/config`, and shkit, which
  `system init` keeps installing from `rn-forge/shkit` (platform, it stays
  there).

## Order

F6.1 → F6.2 → F6.3 → F6.4 → F6.5. The archive comes last: until every host has
moved, its `self upgrade` and `config pull` still talk to `rn-forge`.

## Open questions

- **Tags and releases on the archived `rn-forge/macsetup`.** Recommended: keep
  tags v3.0.0–v5.0.0 and their GitHub releases, so `main` shows the shell era
  while the Python history stays reachable in the archive instead of only on
  one disk. If they are deleted instead, F6.5 writes a `git bundle` of both
  repositories to a durable location first.
- **Remote branches** after v2.4.1 (`feature/*`) on both repositories: deleted
  with the rollback, or kept with the tags.
