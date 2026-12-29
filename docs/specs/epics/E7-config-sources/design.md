# E7 — Design

Nothing here is decided until the ADR in `rn-tools/macsetup` records it, at the
design review in [F6.3](../E6-rn-tools/F6.3-design-review.md).

## Where the coupling is today

| Concern | Hard-coded in |
| -- | -- |
| Where config comes from | `config_repo_url` in `services/config_sync.py`: `https://github.com/${RNF_GITHUB_ORG:-rn-forge}/macsetup-config.git` |
| How it is kept | git only: `config pull`, `push`, `reset`, and `sync` bootstrapping the checkout |
| Where it is read | `Layout.config_home`, always `$RNF_HOME/macsetup/config` |
| Its shape | `shared/` plus `hosts/<host>/`, both required; a host with no folder is an error |
| Which host | `host_name()`, the machine's short hostname |

## Two kinds of source, behind one contract

A config source is an adapter, the same pattern as E5's package and runtime
managers. The protocol lives in `domain/`, the implementations in `adapters/`,
and they reach the machine only through `CommandRunner`.

```python
class ConfigSource(Protocol):
    kind: str                                  # "dir", "git"
    def root(self) -> Path: ...                # where the config is read
    def present(self) -> bool: ...             # root exists and is readable
    def fetch(self) -> FetchResult: ...        # bring it up to date before an apply
    def publish(self, message: str) -> None: ...  # send local edits back
    def reset(self) -> None: ...               # drop local edits
    def check(self, report: Report) -> None: ...  # records for `config doctor`
```

|  | `dir` | `git` |
| -- | -- | -- |
| Holds | `path` | `url`, optional `ref` |
| `root()` | the path itself, read in place | `$RNF_HOME/macsetup/config`, a clone |
| `fetch()` | nothing to do; reports `unchanged` | today's `config pull`: clone if absent, else pull, carrying uncommitted edits on a stash |
| `publish()` | refuses with a usage message: the folder is the config | today's `config push` |
| `reset()` | refuses, as `publish()` | today's `config reset` |
| `check()` | path exists; every file under it readable (a cloud-only iCloud file is `error`, named) | clone present, origin matches `url`, ahead/behind/dirty |

A synced folder (iCloud Drive, Dropbox, OneDrive, Syncthing) is a `dir` source.
macsetup does not know or care which service syncs it.

`config pull`, `push` and `reset` keep their names and delegate to the source.
`sync` calls `fetch()` first, which keeps today's invariant: a freshly fetched
config applies before the rest. The "bootstrap the checkout and stop" case
belongs to `git` only.

## Settings, separate from config

macsetup's own settings live in `$RNF_HOME/macsetup/settings.toml`, not in the
config they point at:

```toml
[config]
source = "git"                                    # or "dir"
url    = "https://github.com/rn-tools/macsetup-config.git"
# path = "~/Library/Mobile Documents/com~apple~CloudDocs/macsetup"

[host]
name = "work-laptop"   # optional; defaults to the short hostname
```

The source is resolved, first match wins:

1. `--config <url|path>` on the command.
1. `MACSETUP_CONFIG=<url|path>` in the environment.
1. `settings.toml`.

A value names a `git` source when it is a URL (`https://`, `ssh://`,
`git@host:`) or ends in `.git`, and a `dir` source when it is a path. There is
**no default**: with nothing resolved, commands that need config stop with a
usage error naming `config init` and `config use`, and `doctor` reports the same
as an `error`. Only `--version`, `self`, `config init` and `config use` work
without one. `RNF_GITHUB_ORG` goes (owner, 2026-12-09).

`[host] name` decouples the config from the hostname, which corporate Macs
change. It is per machine, so it lives in settings, not config.

## Layout: hosts are optional

| Files present | What applies |
| -- | -- |
| `macsetup.toml` at the root | that file |
| `shared/` and `hosts/<host>/` | the host over shared, as today |
| root `macsetup.toml` and `hosts/<host>/` | the host over the root |
| `hosts/` but no folder for this host, and no root file | usage error naming the host and the folders found |

`shared/` holds presets only (ADR-0002, ADR-0003); a root `macsetup.toml` is a
host file like any other, and may extend those presets. Raw `profile.zsh` and
`aliases.zsh` follow the same rule: root, then the host folder.

## Getting started

| Command | Does |
| -- | -- |
| `macsetup config init [path]` | writes a starter `macsetup.toml` (from `assets/config/`) into `path` (default `~/.config/macsetup`), records it as a `dir` source, and with `--git` runs `git init` there so the user can add a remote later |
| `macsetup config use <url\|path>` | records an existing source in settings; for `git`, clones it |
| `macsetup config show` | prints the resolved source, the files that apply and the host name |
| `macsetup self install --config <url\|path>` | installs, then `config use` |

`bootstrap.sh` passes `MACSETUP_CONFIG` through to `self install --config`.
Without it, bootstrap installs macsetup and uv and stops after printing the
`config init` and `config use` choices, instead of running `system init` on no
config.

## Secrets

Config may sit in a synced folder or a public repository. The docs say plainly
that it is not a place for secrets, and macsetup reads no secret from it.

## What this changes in E5 and F4.11

These are amendments to carry when those epics are rewritten in
`rn-tools/macsetup`, not edits to their pages here.

- **F5.5 bootstrap, step 4** becomes: resolve the source; if there is one,
  `config pull` then `system init`; if not, stop with the choices above.
- **F4.11 `config doctor`** checks the source through `ConfigSource.check()`
  instead of a git checkout, plus the config's validity as specified.
- **The registry** that E5 adds for package and runtime managers also maps
  source kinds to their adapters: one registry, one pattern.
- **F5.4's S5.4.2** (macsetup-config and docs use the standard tables) applies
  to the starter template under `assets/config/` too.

## Considered and rejected

- **Object storage (S3, GCS, R2).** Credentials and an SDK per provider, for a
  need a synced folder or a git host already meets.
- **An HTTPS archive or single-file URL, read only.** Useful for a team's fixed
  baseline, but no one needs it yet. The contract allows it as a third adapter
  later; it is an idea, not scope.
- **Delegating to a dotfile manager (chezmoi, yadm).** They manage dotfiles,
  which `profile sync` overlaps. A user who keeps config inside one points
  macsetup at that folder as a `dir` source.
- **Copying a `dir` source into `$RNF_HOME`.** A copy goes stale and makes edits
  ambiguous. Reading in place means the folder is the one truth.
- **A default source.** Any default would be one person's repository; a missing
  source is a clear first-run message instead.
