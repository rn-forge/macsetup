# E5 — Package and runtime managers behind adapters

|  |  |
| -- | -- |
| **State** | New |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F5.1 — Adapter contracts and the standard config](F5.1-contracts.md) | New | release-4 | 2 New |
| [F5.2 — Runtime managers behind adapters](F5.2-runtime-managers.md) | New | release-4 | 3 New |
| [F5.3 — Packages behind a package-manager adapter](F5.3-package-manager.md) | New | release-4 | 3 New |
| [F5.4 — Standard packages and runtime tables](F5.4-standard-config.md) | New | release-4 | 2 New |
| [F5.5 — Bootstrap without Homebrew](F5.5-bootstrap.md) | New | release-4 | 2 New |
| [F5.6 — MacPorts adapter](F5.6-macports.md) | New | release-4 | 2 New |
| [F5.7 — The order sync runs in is written down and visible](F5.7-sync-order.md) | New | release-4 | 2 New |
| [F5.8 — apply is the group verb; sync pulls, then applies](F5.8-apply-verb.md) | New | release-4 | 1 New |

<!-- END derived features -->

macsetup stops naming Homebrew, uv, nvm and SDKMAN in its commands and config. A
host's `macsetup.toml` describes packages and runtimes in one standard shape,
names the manager for each, and a `PackageManager` or `RuntimeManager` adapter
translates that shape into the tool's own commands and files. Homebrew becomes
one package manager among others, so a host such as rohitmacbook can move to
MacPorts by changing its config. macsetup itself no longer needs Homebrew to be
installed: bootstrap installs uv on its own, and `system init` installs the
package manager the host names. The design is in [design.md](design.md); the
format and contracts are decided in F5.1. E5 builds on Release 4 as it ships:
F4.9's tool tables, F4.10's pydantic model and F4.11's doctors and command
names. The command and format changes are incompatible, so the epic ships in
[Release 4](../../../releases/release-4/index.md)'s `6.0.0`, with E4.

## Considered and rejected

- **Two package managers on one host** (MacPorts for ports, Homebrew only for
  casks). Rejected by the owner on 2026-12-08: a host has one `[packages]`
  table with one `manager`, and anything else fails config validation.
