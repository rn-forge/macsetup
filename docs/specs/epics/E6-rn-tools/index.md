# E6 — macsetup moves to rn-tools

|  |  |
| -- | -- |
| **State** | Active |
| **Start Date** | 2026-12-09 |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F6.1 — Scaffold](F6.1-scaffold.md) | Closed | — | 1 Closed |
| [F6.2 — Decisions, design and specs](F6.2-foundation-docs.md) | Closed | — | 4 Closed |
| [F6.3 — Design review](F6.3-design-review.md) | New | — | 1 New |
| [F6.4 — Build-out](F6.4-build-out.md) | New | — | 1 New |
| [F6.5 — Publish](F6.5-publish.md) | New | — | 2 New |
| [F6.6 — Host cutover](F6.6-host-cutover.md) | New | — | 1 New |
| [F6.7 — Archive](F6.7-archive.md) | New | — | — |

<!-- END derived features -->

macsetup is rebuilt as a new repository, `rn-tools/macsetup`, starting at
v0.1.0. Its decisions and specs are written first and reviewed by the owner,
then the tool is built out epic by epic, reusing this repository's code. It is
pushed to GitHub only when all identified scope is complete.

## Context

`rn-forge` holds the platform that other repositories build on: kiln, pykit,
shkit. `rn-tools` holds the tools the owner runs: agentkit, resume-builder.
macsetup is a tool, and is meant to be usable by others
([E7](../E7-config-sources/index.md)). agentkit made the same move:
`rn-forge/agentkit` is archived and `rn-tools/agentkit` restarted at 0.1.0.

This repository carries the port from the shell product (E1), shkit's install
(E2), the `rnfmac` → `macsetup` rename (E3) and the TOML host config (E4), and
its documents describe much of it as change from what came before. The new
repository states the same behaviour and decisions as they are.

## Flow

| Step | Feature | Ends with |
| -- | -- | -- |
| 1 | [F6.1 — Scaffold](F6.1-scaffold.md) | an empty kiln repository, local only |
| 2 | [F6.2 — Decisions, design and specs](F6.2-foundation-docs.md) | every ADR, design page and epic written |
| 3 | [F6.3 — Design review](F6.3-design-review.md) | the owner has accepted the foundation ADRs |
| 4 | [F6.4 — Build-out](F6.4-build-out.md) | every build epic closed, each validated as it lands |
| 5 | [F6.5 — Publish](F6.5-publish.md) | both repositories on GitHub, v0.1.0 released |
| 6 | [F6.6 — Host cutover](F6.6-host-cutover.md) | every host runs v0.1.0 |
| 7 | [F6.7 — Archive](F6.7-archive.md) | `rn-forge` repositories archived (to be discussed) |

## Decisions

Agreed with the owner on 2026-12-09:

- **Repository:** `rn-tools/macsetup`; the owner's config moves to
  `rn-tools/macsetup-config` (private).
- **Baseline:** branch `port-baseline` of this repository is the source the new
  repository reuses: code, tests, assets and the open specs (rest of E4, E5,
  E7).
- **Version:** the first release is v0.1.0.
- **Module:** the package imports as `macsetup`, under `src/macsetup/`, as
  agentkit's F4.6 decided: nothing imports a command-line tool, so a parent
  namespace says nothing about ownership. `rn_forge.commons`, `rn_forge.cli`
  and `rn_forge.tooling` imports stay.
- **Reuse, don't rewrite.** Each build epic brings over the modules it needs
  from `port-baseline` with their tests, shaped to the design as they arrive
  (behind the adapter contracts, renamed), so nothing is imported and then
  reworked.
- **No history.** The shell product, the port, the rename, release pages and
  `rnfmac` do not appear in the new repository.
- **Local until done.** The new repository has no remote until F6.5. Until then,
  `task validate` and each build epic's scenario are the evidence; CI and
  Sonar start at F6.5.
- **Unchanged:** `$RNF_HOME`, the product directory `$RNF_HOME/macsetup/`, and
  shkit, which `system init` keeps installing from `rn-forge/shkit`.

## Build sequence

Each epic adds one layer that can be run and checked on its own, in a scratch
`HOME` and `RNF_HOME`, before the next builds on it. The contracts come first,
so later epics fill them in rather than change them.

| # | Build epic | Brings over | Specs it absorbs | Owner validates by |
| -- | -- | -- | -- | -- |
| 1 | **Foundation** — CLI skeleton, `self` lifecycle, `Layout`, settings, the config model with the standard tables, the registry and all three contracts (`ConfigSource`, `PackageManager`, `RuntimeManager`) with fakes | `main.py`, `product.py`, `domain/` | F4.10, F5.1, F5.4 S5.4.1, F7.1, F7.3 | `self install` into a scratch home; the model's reference page and its validation of the sample configs |
| 2 | **Config sources** — `dir` and `git`, `config init/use/show/pull/push/reset/doctor` | `services/config_*` | E7 F7.2, F7.4 S7.4.1, F4.11 S4.11.2 | creating a config with `config init`, pointing at a git one with `config use`, `config doctor` on both |
| 3 | **Profile** — `profile apply` and `profile doctor`, assets, shell contributions from the registry | `services/profile_*`, `assets/profiles` | F4.11 S4.11.3, F5.7 S5.7.2 | a scratch `.zshrc` and `.zprofile` patched; `profile doctor` showing the change before it is made |
| 4 | **Runtimes** — uv, nvm and SDKMAN adapters, `system init`, `system apply`, `system doctor` | `services/system_*`, `domain/runtimes.py` | F5.2, F4.11 S4.11.4, F5.5 S5.5.2 (runtimes part) | adapter tests on a fake runner; `system doctor` on the owner's real machine, read only |
| 5 | **Packages** — Homebrew and MacPorts adapters, `packages apply/doctor/capture`, `brew relay` | `services/brew_*`, `domain/brewfile.py`, `assets/homebrew` | F5.3, F5.6 S5.6.1, F5.5 S5.5.2 | `packages doctor` and `packages capture` on the real machine, read only |
| 6 | **Orchestration and bootstrap** — root `sync`, `apply`, `doctor`, the sync order, `bootstrap.sh` without Homebrew, `self install --config` | `commands/`, `bootstrap.sh` | F5.5 S5.5.1, F5.7 S5.7.1, F5.8, F4.11 S4.11.1, F7.4 S7.4.2 | a full bootstrap in a fresh macOS user account, from nothing to a synced profile |

F4.7 stays deferred and becomes an idea there. F4.5 S4.5.3 (cutover) becomes
[F6.6](F6.6-host-cutover.md); S5.6.2 (a host on MacPorts) follows it.
