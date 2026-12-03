# E2 — shkit on every host

|  |  |
| -- | -- |
| **State** | New |

<!-- BEGIN derived features -->

| Feature | State | Iteration | Stories |
| -- | -- | -- | -- |
| [F2.1 — Install and check shkit as a system component](F2.1-install-shkit.md) | New | release-2 | 2 New |

<!-- END derived features -->

shkit stays a separate product: a shell utility library for shell-based
projects, and handy terminal helpers that the shared profile loads into every
interactive shell. E1 removed `rnfmac`'s runtime dependency on shkit; this epic
makes shkit a machine component that macsetup installs and checks, like
oh-my-zsh, nvm and SDKMAN, so a fresh Mac has it after `rnfmac system init`.
macsetup still never sources or imports shkit itself.
