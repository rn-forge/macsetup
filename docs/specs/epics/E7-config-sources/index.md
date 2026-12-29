# E7 — Config from any source

|  |  |
| -- | -- |
| **State** | New |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F7.1 — The config source contract and settings](F7.1-contract-and-settings.md) | New | — | 2 New |
| [F7.2 — dir and git sources](F7.2-dir-and-git.md) | New | — | 3 New |
| [F7.3 — Hosts are optional](F7.3-layout.md) | New | — | 1 New |
| [F7.4 — A new user starts with no config](F7.4-getting-started.md) | New | — | 2 New |

<!-- END derived features -->

Anyone can use macsetup, and keep their config wherever they choose: a folder on
disk, a folder a sync service keeps in step, or a git repository at any URL. The
location is given at install and recorded in macsetup's own settings. A single
machine needs only one `macsetup.toml`.

Written here and built in `rn-tools/macsetup` ([E6](../E6-rn-tools/index.md)).
The [design](design.md) states the decisions to settle in an ADR there.
