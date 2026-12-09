# Commands

## Install

Install on a fresh machine:

```sh
. <(curl -fsSL https://raw.githubusercontent.com/rn-forge/macsetup/main/bootstrap.sh)
```

`bootstrap.sh` installs Homebrew and uv when missing, then runs
`macsetup self install`. Pass `--force` to reinstall:

```sh
. ./bootstrap.sh --force
```

On a blocked network, copy `bootstrap.sh` and a release archive across, then
install from the archive, naming its version:

```sh
. ./bootstrap.sh --archive ~/Downloads/macsetup.tar.gz --version 4.1.0
```

Installation creates the
[versioned runtime layout](../architecture/runtime-layout.md) and exposes
`macsetup` in the current shell. It does not apply machine configuration.

## Bootstrap and synchronize

Run the bootstrap once as a local administrator:

```sh
macsetup system init
macsetup system init --force  # reinstall or reconfigure every component
```

It installs Homebrew, the Homebrew Remote Relay, shkit, oh-my-zsh and plugins,
uv, nvm, and SDKMAN in that order, skipping components already present unless
`--force` is set. uv is always installed; nvm only when the host enables node
and SDKMAN only when it enables java. On a blocked network, set
`RNF_SHKIT_INSTALL_BUNDLE` to a shkit release tarball.

Then synchronize whenever configuration changes:

```sh
macsetup sync
```

Sync runs these steps in order:

1. `macsetup config pull` fast-forwards configuration. If it had to clone the
   checkout, sync stops so you can inspect it before applying anything.
1. `macsetup profile sync` renders the tool tables (env, theme, path, plugins,
   sources), and the shared and host profiles, patches `.zprofile` and
   `.zshrc`, and installs the bundled theme and keybindings.
1. `macsetup brew sync` installs and removes packages to match the Brewfile
   generated from the merged `[brew]` table; a host without `[brew]` is not
   managed and the step is skipped.
1. `macsetup system sync` installs the configured Python, Node.js, and Java
   versions for the runtimes the host enables, those whose table (`uv`, `nvm`,
   `sdkman`) is on, with the default first; a runtime that is not enabled is
   skipped without failing. Unresolved or failed versions are skipped while
   the remaining versions continue; the command exits nonzero after all
   attempts if any were skipped.

See the [configuration model](../architecture/config-model.md) for merge and
update behavior.

## Health and drift

```sh
macsetup doctor
macsetup doctor --all
macsetup doctor --json
macsetup system doctor
macsetup profile check
macsetup brew diff
macsetup brew diff --write
```

`macsetup doctor` combines toolchain, runtime-layout, profile, and package
checks into one category-grouped report. Healthy records are hidden by default;
`--all` includes them and `--json` emits every record as JSONL. The same
reporting flags are available on `system doctor`, `profile check`, and
`brew diff`.

Doctor-style checks use these exit codes:

| Code | Meaning |
| -- | -- |
| `0` | Healthy or advisory warnings only. |
| `2` | Installed state has drifted from configured state. |
| `1` | macsetup itself is structurally broken. |

`brew diff --write` is a mutation rather than a report: it edits the current
host's `[brew]` lists in `macsetup.toml` in place, keeping comments, adding
installed packages that are missing. It never copies an entry from a preset the
table extends, never adds an excluded one, never edits `extends` or `exclude`,
and creates `[brew]` only when the host file has none and packages are left to
add. A host without `[brew]`, or with `enabled = false`, is reported as not
managed. Without `--write`, drift shows the proposed edit as a diff.

## Configuration

```sh
macsetup config status
macsetup config pull
macsetup config push --message "Update host config"
macsetup config reset --force
```

- `status` shows the branch, revision, upstream state, and local changes.
- `pull` clones when absent or fast-forwards `origin/main`, carrying uncommitted
  changes across on a stash.
- `push` commits local changes with the required message and publishes them.
- `reset --force` discards local changes and resets to `origin/main`; it refuses
  to discard anything without `--force`.

## The macsetup self lifecycle

```sh
macsetup self install
macsetup self upgrade
macsetup self uninstall
macsetup self cleanup
macsetup self status
macsetup self doctor
```

These verbs come from `rn-forge-tooling`: `install` and `upgrade` manage the
versioned installation, `cleanup` removes every installed version except the
target of `current`, `uninstall` removes the product directory, and `status` and
`doctor` report on the installation. An upgrade never applies configuration; run
`macsetup sync` after reviewing it.

## Homebrew Remote Relay

```sh
macsetup brew relay
macsetup brew relay --force
macsetup brew relay --reset
macsetup brew relay --regen
```

See [Homebrew Remote Relay](../architecture/remote-relay.md) for its design,
environment variables, and patch-authoring workflow.

Run `macsetup --help` to list the commands and groups.
