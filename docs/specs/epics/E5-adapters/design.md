# E5 — Design

This page covers the whole epic: the two adapter contracts, the standard config
they read, the commands that drive them, and how bootstrap gets by without
Homebrew. F5.1 settles the format and contracts into ADR-0004. Nothing here is
decided until then.

## Where the coupling is today

| Concern | Hard-coded in |
| -- | -- |
| Runtimes | `RUNTIMES` and one `HostConfig` field per manager in `domain/host_config.py`; `_sync_python`, `_sync_node` and `_sync_java` in `services/system_sync.py`; `_nvm` and `_sdkman` in `services/system_init.py`; per-manager checks in `services/system_doctor.py` |
| Packages | the `Brew` model (`taps`, `formulae`, `casks`); `brew bundle` in `brew_sync.py` and `brew_diff.py`; the Brewfile in `domain/brewfile.py` and `Layout.brewfile`; `profile sync` generating the Brewfile |
| Bootstrap | `bootstrap.sh` installs Homebrew, then `brew install uv`; `system init` runs `brew install bash` and passes the Homebrew bash to the nvm and SDKMAN installers |
| Shell | `brew shellenv` in macsetup-config's `shared/profile.zsh` |

## Contracts

Both protocols live in `domain/`. Their implementations live in a new
`adapters/` package, and they reach the machine only through `CommandRunner`, so
each one can be tested against a fake runner.

```python
class PackageManager(Protocol):
    name: str                                   # "brew", "macports"
    supports: frozenset[str]                    # standard keys it can honour
    def present(self) -> bool: ...
    def install_self(self) -> None: ...         # system init
    def shell(self) -> ShellContribution: ...   # PATH, env, shellenv for profile.zsh
    def sync(self, packages: Packages) -> None: ...
    def diff(self, packages: Packages) -> Report: ...
    def installed(self) -> Packages: ...        # for `packages diff --write`
    def check(self, report: Report) -> None: ...  # doctor, presence only

class RuntimeManager(Protocol):
    name: str                                   # "uv", "nvm", "sdkman"
    runtime: str                                # "python", "node", "java"
    def present(self) -> bool: ...
    def install_self(self) -> None: ...
    def install(self, spec: str) -> str | None: ...  # resolved version, None = skipped
    def set_default(self, version: str) -> None: ...
    def check(self, report: Report) -> None: ...
```

A registry maps each manager name to its adapter. `HostConfig`, `system sync`,
`system init` and `doctor` iterate over the registry instead of naming tools.
The shared loop (install each spec, skip and log a failure, set the first
installed one as default, exit 1 if anything was skipped) is written once and
keeps the `system sync` invariant.

## Standard config

Tables are named for the concern, and `manager` picks the adapter:

```toml
[packages]
manager  = "brew"            # default "brew"; "macports"
extends  = ["default"]
sources  = ["hashicorp/tap"] # brew taps; MacPorts has none
packages = ["git", "bash"]   # brew formulae / MacPorts ports
apps     = ["iterm2"]        # brew casks; MacPorts has none
env      = { HOMEBREW_NO_ASK = "1" }

[python]
manager = "uv"               # default per runtime: uv, nvm, sdkman
default = "3.13"
versions = ["3.12"]

[node]
default = "lts"              # "lts" is a standard alias each adapter resolves

[java]
default = "21"
```

- **The shape is standard; the names are not.** A package is called whatever its
  manager calls it. Mapping names across managers is out of scope (see
  *Considered and rejected*), so a MacPorts host extends MacPorts presets.

- **An unsupported key is a validation error.** A non-empty `apps` or `sources`
  under `manager = "macports"` fails at load and names the key, because
  ignoring it silently would drop software.

- **`manager` guards presets.** A preset may set `manager`. A host that extends
  a preset whose `manager` differs from its own fails validation, so Homebrew
  names cannot reach a MacPorts host.

- ADR-0003's per-table rules (a table turns its concern on, `enabled`,
  `extends`, `exclude`, `[presets.<table>.<name>]`) carry over unchanged. Only
  the table names change: `brew` becomes `packages`, `uv` becomes `python`,
  `nvm` becomes `node`, `sdkman` becomes `java`.

- **One package manager per host.** `manager` is a single name, and a host has
  one `[packages]` table. A config that declares a second manager fails
  validation (owner, 2026-12-08).

- **`install_self` automates, with a printed fallback.** When an installer
  cannot run unattended (MacPorts' per-release `.pkg` with `sudo`, say), the
  adapter fails and prints the full commands for the user to run (owner,
  2026-12-08).

## Commands

| Today | After |
| -- | -- |
| `brew sync`, `brew diff [--write]` | `packages sync`, `packages diff [--write]`, delegating to the host's adapter |
| `brew relay` | stays `brew relay`: it is a Homebrew patch, not a package operation, and refuses on a host whose manager is not `brew` |
| `system init` installs shkit, oh-my-zsh, `brew install bash`, nvm, SDKMAN | installs shkit, oh-my-zsh and the host's package manager (`install_self`) |
| `system sync` installs runtime versions | first installs each enabled runtime manager that is absent (`install_self`), then its versions |
| `sync`: config, profile, brew, system | config, profile, packages, system |

Installing the runtime managers moves from `init` to `system sync` because of
ordering. `packages sync` runs first, so whatever the host's packages provide,
`bash` included, is on `PATH` before nvm or SDKMAN installs.

`profile sync` renders the package manager's `shell()` contribution (its
shellenv, `PATH` and env) before the host's raw `profile.zsh`. That replaces the
hand-written `brew shellenv` block in macsetup-config.

The Brewfile becomes the Homebrew adapter's private file. `Layout.brewfile`
becomes a per-adapter state path under the product home, and `profile sync`
stops generating it.

## bash

The nvm and SDKMAN adapters run their installers with the `bash` found on
`PATH`. Which bash that is belongs to the host's config: a host that needs bash
4 or later lists `bash` in its packages. Because `packages sync` runs before
`system sync`, it is already installed. macsetup no longer runs
`brew install bash`.

## Bootstrap without Homebrew

What macsetup needs to run is uv (which also provides its Python), `git` for the
config checkout, and `curl`. None of them needs a package manager:

1. **Command Line Tools.** If `xcode-select -p` fails, bootstrap runs
   `xcode-select --install` and stops with a message to re-run it. CLT
   provides `git`, and both Homebrew and MacPorts need it anyway.
1. **uv** from Astral's standalone installer into `~/.local/bin`, without
   editing shell profiles (`UV_NO_MODIFY_PATH=1`). It stays current through
   `uv self update`, and `uv` leaves every host's package list.
1. `uvx ... macsetup self install`, as today.
1. `macsetup config pull`, then `macsetup system init`, which installs the
   package manager the host's config names. Bootstrap no longer knows which
   one that is.

The uv adapter's `install_self` is that same standalone installer, so
`system init` repairs a missing uv the same way.

## Testing

Every adapter is tested against a fake `CommandRunner`, asserting the argv it
runs and how it handles a failing exit code. That removes the reason for the
"`system init` and `system sync` have no tests" invariant. F5.2 replaces it in
AGENTS.md: the adapters are tested, and only the installers they call are not.

## Considered and rejected

- **Translate package names across managers** (`gnupg` in Homebrew is `gnupg2`
  in MacPorts). It needs a curated map that would be wrong as often as right,
  and hosts change manager rarely. Presets per manager are explicit.
- **Keep one config table per tool (ADR-0003 as is) and add a `[macports]`
  table.** The commands would still branch on which table is on, and every new
  manager would be a format change rather than an adapter.
- **Keep Homebrew in bootstrap and let MacPorts hosts carry both.** Homebrew
  would then be a dependency on every host, which defeats the swap.
