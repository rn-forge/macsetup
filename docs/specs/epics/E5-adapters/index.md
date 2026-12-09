# E5 — Package and runtime managers behind adapters

|  |  |
| -- | -- |
| **State** | New |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F5.1 — Adapter contracts and the standard config](F5.1-contracts.md) | New | — | 2 New |
| [F5.2 — Runtime managers behind adapters](F5.2-runtime-managers.md) | New | — | 3 New |
| [F5.3 — Packages behind a package-manager adapter](F5.3-package-manager.md) | New | — | 3 New |
| [F5.4 — Standard packages and runtime tables](F5.4-standard-config.md) | New | — | 2 New |
| [F5.5 — Bootstrap without Homebrew](F5.5-bootstrap.md) | New | — | 2 New |
| [F5.6 — MacPorts adapter](F5.6-macports.md) | New | deferred | 2 New |

<!-- END derived features -->

macsetup stops naming Homebrew, uv, nvm and SDKMAN in its commands and config. A
host's `macsetup.toml` describes packages and runtimes in one standard shape,
names the manager for each, and a `PackageManager` or `RuntimeManager` adapter
translates that shape into the tool's own commands and files. Homebrew becomes
one package manager among others, so a host such as rohitmacbook can move to
MacPorts by changing its config. macsetup itself no longer needs Homebrew to be
installed: bootstrap installs uv on its own, and `system init` installs the
package manager the host names. The design is in [design.md](design.md); the
format and contracts are decided in F5.1. The command and format changes are
incompatible, so the epic ships as a major release.

## Considered and rejected

- **Two package managers on one host** (MacPorts for ports, Homebrew only for
  casks). Rejected by the owner on 2026-12-08: a host has one `[packages]`
  table with one `manager`, and anything else fails config validation.
