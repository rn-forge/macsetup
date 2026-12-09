# E4 — Design

Covers the whole epic: the config model F4.1 builds and the three consumers
(F4.2 runtimes, F4.3 profile, F4.4 brew) that read it. Format and merge rules
are decided in [ADR-0001](../../../adr/ADR-0001.md); this page says how they are
used. Nothing here is decided beyond that ADR until the features land.

F4.8 and ADR-0002, and then F4.9 and ADR-0003, replaced this page's shared
merge, `exclude` and `enabled`.

## Files

- `shared/macsetup.toml` and `hosts/<host>/macsetup.toml`, both optional, in the
  `config/` checkout. The loader merges host over shared into one typed
  `Config`.
- Raw `shared/profile.zsh`, `shared/aliases.zsh` and `hosts/<host>/profile.zsh`
  stay for shell that is not data: sourcing gcloud, nvm and SDKMAN init,
  aliases, functions. They render after the TOML-derived part.

## Shape

| Table | Keys | Merge |
| -- | -- | -- |
| `runtimes` | `enabled` (host), `python`, `node`, `java` each with `versions` | `enabled` host only; `versions` unions, shared first |
| `env` | name = value | key by key, host wins |
| `profile` | `omz_plugins` | unions, shared first |
| `brew` | `taps`, `formulae`, `casks`, `exclude` (host only) | lists union; `exclude` removes shared entries |

Shared usually carries the runtime pins; a host turns a runtime on with
`runtimes.enabled`. The first version across the merged list is the default, as
the first line of the `*-versions` files is today.

## Consumers

- `system sync` runs only enabled runtimes and logs the others at info level, so
  a skipped runtime is not a failure. Failed or unmatched versions still skip
  and exit 1 at the end.
- `system init` installs nvm only when node is enabled and SDKMAN only when java
  is. uv stays mandatory: bootstrap installs it and macsetup runs on it; only
  uv-managed python versions are opt-in.
- `system doctor` checks nvm and SDKMAN only for enabled runtimes, and reports
  invalid config.
- `profile sync` renders `[env]` as `export NAME="value"` lines, values verbatim
  in double quotes so `$HOME` expands, and `profile.omz_plugins` as the
  `plugins=(...)` line, then the raw files.
- `brew sync` and `brew diff` read a Brewfile generated from the merged `[brew]`
  tables into the product home. `brew diff --write` edits the host's `[brew]`
  lists in place through `DocumentUtils` in `rn-forge-commons`, keeping
  comments, adding entry names only with no description comments.

## Building blocks

All from `rn-forge-commons`, already a dependency: `DocumentUtils.read` for
TOML, `DictUtils.merge_layers` for the layered merge (appended lists are
de-duplicated by macsetup, shared first; the provenance is an option for
`doctor`), `StrictDataclassMixin.from_dict` for strict typed validation, and
`DocumentUtils.read_document`, `write_document` and `multiline_arrays` for the
in-place edit. Its `Config` class is not used: it reads JSON and YAML only.

## Errors

Unknown keys, wrong types and malformed TOML are errors. A command that needs
config stops with a message naming the file and key; `doctor` reports it instead
of stopping.

## Migration

A one-off script, not a command, converts the four hosts and the shared files;
[F4.5](F4.5-migration-cutover.md) owns it and the cutover order.
