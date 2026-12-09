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

`shared/macsetup.toml` and `hosts/<host>/macsetup.toml` are both optional. A
host is known when `hosts/<host>/` exists. Shared holds only named presets,
`[presets.<tool>.<name>]`; a host holds one table per tool it manages, and a
table turns its tool on. A tool the host leaves out is not managed: nothing from
it (packages, versions, plugins, env) reaches the config. The tools:

- `[profile]` — `env` (a table), `path` and `source` (lists).
- `[omz]` — `theme` and `plugins`.
- `[brew]` — `taps`, `formulae` and `casks` (lists) and `env` (a table).
- `[uv]`, `[nvm]` and `[sdkman]` — the python, node and java runtimes, each with
  `versions` (a list) and `default`.

A host table also takes `enabled` (default `true`; `false` turns the tool off
and keeps the table), `extends` and `exclude`. A preset may not hold them.

For each tool the layers are the presets in `extends`, in order, then the host's
table. `extends` is a name or a list; left out it is `["default"]` when
`presets.<tool>.default` exists and `[]` otherwise, and a name that does not
exist is an error. Tables merge key by key, lists are the union in layer order
with duplicates removed, and the last layer wins a scalar such as `omz.theme`.
Then `exclude` removes its entries from every list of the tool. An unknown tool,
key or preset name, or a wrong type, is an error naming the file and the key.

A runtime installs `default` first, then `versions` without it; with no
`default` the first version is the default. A runtime table with neither is an
error. `system sync` installs only the runtimes whose table is on; one that is
not is skipped at info level and is not a failure. `system init` installs nvm
only for node and SDKMAN only for java, and `system doctor` checks them only for
those runtimes. macsetup has no fallback version pins.

## Profiles and Brewfile

`macsetup profile sync` renders the tool tables first, then the raw
`shared/profile.zsh`, `shared/aliases.zsh` and the optional
`hosts/<host>/profile.zsh` into `~/.rn-forge/macsetup/profile.zsh`; host
settings therefore win when both assign the same value. The rendered part is, in
order: `export` lines for `brew.env` and `profile.env` (the profile's winning a
shared name), `export ZSH_THEME` from `omz.theme`, `typeset -U path` with
`path=(<entries> $path)` for `profile.path`, the `plugins=(...)` line from
`omz.plugins`, and a `source` line for each `profile.source` entry, a path
relative to the config checkout. A host with no tool tables renders only the raw
files. `profile sync` patches both `.zprofile` and `.zshrc` to source the
rendered file, backing up existing files first.

The Brewfile is not hand-kept: `profile sync`, `brew sync` and `brew diff`
generate `~/.rn-forge/macsetup/Brewfile` from the merged `[brew]` table. A host
without `[brew]` gets an empty Brewfile, and `brew sync` and `brew diff` report
brew as not managed.

To add a machine, create `hosts/<hostname>/` with a `macsetup.toml` that has a
table for each tool the machine uses, `extends` for the presets it takes and
only the entries no preset supplies, publish the change, and run `macsetup sync`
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
