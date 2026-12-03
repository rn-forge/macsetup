# macsetup

**macsetup** is a macOS system-configuration toolkit and the CLI of the same
name: one-time machine bootstrap, idempotent day-to-day synchronization, and a
Homebrew Remote Relay for networks that block package downloads.

It manages Homebrew packages, oh-my-zsh, Python with uv, Node.js with nvm, Java
with SDKMAN, shell profiles, and macOS keybindings. Machine-specific state lives
in a separate configuration repository, outside versioned releases.

## Install

On a fresh machine:

```sh
. <(curl -fsSL https://raw.githubusercontent.com/rn-forge/macsetup/main/bootstrap.sh)
```

On a blocked network, copy `bootstrap.sh` and a release archive across, then:

```sh
. ./bootstrap.sh --archive ~/Downloads/macsetup.tar.gz --version 3.1.0
```

## Development

Everything goes through `task`: `task setup`, `task validate`, `task lint`,
`task format`, `task typecheck`, `task test`, `task test:coverage`,
`task build`, `task clean` and `task version`. macsetup is a Python tool built
on [kiln](https://github.com/rn-forge/kiln); see
[Development](docs/guides/development.md).

## Quick start

```sh
macsetup system init  # one-time bootstrap; run as a local administrator
macsetup sync         # pull and apply machine configuration
macsetup doctor       # report toolchain, profile, and package health
```

The first sync after a missing configuration checkout only clones it and stops.
Review the checkout, then run `macsetup sync` again to apply it.

## Documentation

- [Commands](docs/guides/commands.md): the bootstrap, sync behavior,
  health-report exit codes, configuration, and the `macsetup self` lifecycle.
- [Configuration model](docs/architecture/config-model.md): shared and
  host-specific profiles, Brewfiles, runtime versions, and the persistent
  `macsetup-config` checkout.
- [Runtime layout](docs/architecture/runtime-layout.md): versioned
  installations, stable symlinks, and the bootstrap.
- [Homebrew Remote Relay](docs/architecture/remote-relay.md): restricted-network
  downloads, configuration variables, and patch maintenance.
- [Development](docs/guides/development.md): repository tasks, tests, and
  documentation.
- [Documentation system](docs/architecture/docs-system.md): handwritten versus
  generated content, validation, and publishing.
