# Configuration model

Changing machine configuration lives in the separate `rn-forge/macsetup-config`
repository. It is cloned persistently to `~/.rn-forge/macsetup/config`
(`CONFIG_HOME`), outside every versioned macsetup installation so an install or
upgrade cannot overwrite it.

Configuration is split between a `shared/` directory and directories named after
each machine's lowercased short hostname (`hostname | cut -d. -f1`). Each layer
holds an optional `macsetup.toml`, and the raw shell files stay beside it:

```text
macsetup-config/
├── shared/
│   ├── macsetup.toml
│   ├── profile.zsh
│   └── aliases.zsh
└── hosts/
    ├── rohitmacbook/
    │   ├── macsetup.toml
    │   └── profile.zsh
    └── rohitmacmini/
```

## The TOML config

`shared/macsetup.toml` and `hosts/<host>/macsetup.toml` are both optional.
Shared holds only named presets, `[presets.<name>]`; a preset has the host
tables below without `include`. A host names the presets it takes in `include`
and holds only what no included preset supplies. A host is known when
`hosts/<host>/` exists. The tables:

- `[runtimes.<name>]` for `python`, `node` and `java` — `versions` lists the
  versions. A runtime is enabled when its merged versions list is not empty.
- `[env]` — environment variables exported by the rendered profile.
- `[profile]` — `omz_plugins`, the oh-my-zsh plugins.
- `[brew]` — `taps`, `formulae` and `casks`.

The layers are each included preset in `include` order, then the host's own
tables. Lists are the union in that order, with duplicates removed and order
preserved, and the last layer wins scalars such as an `[env]` value. The first
version across the merged list is the default and all are installed side by
side. An unknown key, a wrong type, or an `include` naming a preset that does
not exist is an error naming the file and key. `runtimes.enabled` and
`brew.exclude` are gone: a host that wants less includes fewer presets. An empty
host file is empty and takes no preset.

`system sync` installs only the enabled runtimes; one that is not enabled is
skipped at info level and is not a failure. `system init` installs nvm only for
node and SDKMAN only for java, and `system doctor` checks them only for enabled
runtimes. macsetup has no fallback version pins.

## Profiles and Brewfile

`macsetup profile sync` renders `[env]` exports and the `plugins=(...)` line
first, then the raw `shared/profile.zsh`, `shared/aliases.zsh` and the optional
`hosts/<host>/profile.zsh` into `~/.rn-forge/macsetup/profile.zsh`; host
settings therefore win when both assign the same value. It patches both
`.zprofile` and `.zshrc` to source the rendered file, backing up existing files
first.

The Brewfile is not hand-kept: `profile sync`, `brew sync` and `brew diff`
generate `~/.rn-forge/macsetup/Brewfile` from the merged `[brew]` tables.

To add a machine, create `hosts/<hostname>/` with a `macsetup.toml` that sets
`include` and any host-only entries, publish the change, and run `macsetup sync`
on that machine.

## Updating the checkout

`macsetup config pull` clones the repository when it is absent. Otherwise it
fast-forwards from `origin/main`; it never merges, rebases, or overwrites
published history. Uncommitted tracked and untracked changes are carried across
on a stash and restored afterward. A diverged checkout or stash conflict fails
loudly for manual resolution.

`macsetup sync` pulls configuration first so new package and runtime
declarations apply to the remaining steps. When the checkout did not exist, it
bootstraps the checkout and stops without applying it, giving you a chance to
inspect the repository before rerunning sync.

Use `macsetup brew diff --write` to make the current host's `[brew]` lists match
the installed packages, review the resulting diff, then publish it explicitly:

```sh
macsetup config status
macsetup config push --message "Update host config"
```

`macsetup config reset --force` is the only command that discards local
configuration changes. Without `--force`, it reports what would be lost and
exits.
