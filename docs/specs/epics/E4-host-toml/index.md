# E4 — Host configuration in TOML

|  |  |
| -- | -- |
| **State** | Active |
| **Start Date** | 2026-12-06 |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F4.1 — Config model](F4.1-config-model.md) | Closed | release-4 | 2 Closed |
| [F4.2 — Runtimes from TOML with host opt-in](F4.2-runtimes.md) | Closed | release-4 | 2 Closed |
| [F4.3 — Profile from TOML](F4.3-profile.md) | Closed | release-4 | 1 Closed |
| [F4.4 — Brew packages from TOML](F4.4-brew.md) | Closed | release-4 | 2 Closed |
| [F4.5 — Migration and cutover](F4.5-migration-cutover.md) | Active | release-4 | 1 New · 2 Closed |
| [F4.6 — Align with pykit](F4.6-align-pykit.md) | Closed | release-4 | 5 Closed |
| [F4.7 — Command context from rn-forge-cli](F4.7-cli-context.md) | New | deferred | 2 New |
| [F4.8 — Shared presets a host includes](F4.8-presets.md) | Closed | release-4 | 2 Closed |
| [F4.9 — One table per tool, extending shared presets](F4.9-tool-tables.md) | Closed | release-4 | 3 Closed |
| [F4.10 — Config model on pydantic](F4.10-pydantic-model.md) | New | release-4 | 2 New |
| [F4.11 — doctor is the one check verb](F4.11-doctor-surface.md) | New | release-4 | 4 New |
| [F4.12 — One rn-forge home for the whole command](F4.12-one-rnf-home.md) | New | deferred | 1 New |
| [F4.13 — The standard --version flag](F4.13-version-flag.md) | New | — | 1 New |

<!-- END derived features -->

Host configuration moves from line-oriented files (`*-versions`, per-host
Brewfiles, hand-written `export` lines) to one validated TOML file per level in
`macsetup-config`: `shared/macsetup.toml` and `hosts/<host>/macsetup.toml`, the
host merged over shared. A host can opt in to each runtime, so an old Intel Mac
carries no python, node or java. The design is in [design.md](design.md) and the
format decision in [ADR-0001](../../../adr/ADR-0001.md). The change is
incompatible, so it ships as `6.0.0` in
[Release 4](../../../releases/release-4/index.md).
