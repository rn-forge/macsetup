# Release 1 — Python rnfmac

|  |  |
| -- | -- |
| **Status** | shipped |
| **Start Date** | 2026-11-21 |
| **Finish Date** | 2026-12-02 |

The first release in which `rnfmac` is the kiln `python-tool` rather than the
shell product: every command ported, the bootstrap in place of `install.sh`, and
the shell payload retired.

## Entry criteria

- `rn-forge-tooling` 0.4.0 or later is available, so installs write `env.sh` and
  link the Typer completion.

## Scope

<!-- BEGIN derived scope -->

| Feature | Epic | State |
| -- | -- | -- |
| [F1.1 — Phase 0: source the rn-forge home's env.sh](../../specs/epics/E1-python-tool-port/F1.1-home-env-sh.md) | E1 | Closed |
| [F1.2 — Phase 1: kiln scaffold beside the shell product](../../specs/epics/E1-python-tool-port/F1.2-kiln-scaffold.md) | E1 | Closed |
| [F1.3 — Phase 2: port the read-only commands](../../specs/epics/E1-python-tool-port/F1.3-read-only-commands.md) | E1 | Closed |
| [F1.4 — Phase 3: port the commands that change the machine](../../specs/epics/E1-python-tool-port/F1.4-machine-changing-commands.md) | E1 | Closed |
| [F1.5 — Phase 4: cutover](../../specs/epics/E1-python-tool-port/F1.5-cutover.md) | E1 | Closed |

<!-- END derived scope -->

## Decisions

- None yet. The port's decisions are recorded in
  [the port plan](../../specs/python-tool-port.md#decisions-taken).

## Breaking changes

- `rnfmac upgrade`, `cleanup` and `version` are replaced by the `self` group in
  Phase 4. Each host is migrated once (F1.5).

## Progress

Every feature of E1 is closed. Migrating the hosts found four defects, fixed
before the cut: the Homebrew Relay patches were regenerated empty from a clean
Homebrew (rebuilt for Homebrew `b8443ca595`, and `brew relay --regen` now
refuses an empty diff); `brew diff --write` dropped formulae from third-party
taps; `system init` skipped missing oh-my-zsh plugins when oh-my-zsh existed;
and `uv tool install` could build the install on a Homebrew Python that
`brew bundle cleanup` later removes. The last is worked around with
`UV_PYTHON_PREFERENCE=only-managed`; its fix belongs in `rn-forge-tooling`.

## Commits

```bash
git log --oneline -E --grep='S1\.|F1\.|E1|Phase [0-4]'
```

```text
d536690 F1.4 close
142a5e0 Merge pull request #3 from rn-forge/feature/python-tool-port
18ca05f S1.5.2: retire the shell product and shkit
af4db9e E1: brief for S1.5.2
885fd38 S1.5.1: bootstrap.sh
efea44d E1: brief for S1.5.1
7c39a57 S1.4.6: rnfmac sync
a9dd346 E1: brief for S1.4.6
2ddf2aa S1.4.4: rnfmac brew relay
9f16803 S1.4.5: rnfmac system sync and system init
113b7ea S1.4.1: rnfmac config pull, push and reset
b984010 E1: briefs for S1.4.4 and S1.4.5
7db1454 S1.4.2: rnfmac profile sync
70db30d S1.4.3: rnfmac brew sync and Runner.stream
d70582f E1: specs for the python-tool port; briefs for S1.4.1-S1.4.3
143b1a6 Phase 2: port the read-only commands to Python
6998ce1 Phase 1: kiln python-tool scaffold beside the shell product
d3ae472 Phase 0: install.sh honours RNF_HOME; document the home's env.sh
```

## Exit criteria

- Every feature of E1 is closed.
- No Dependabot pull request is open against the default branch, or each open
  one is listed here as deferred, with its reason.

## Shipped

Dependabot #4 (rn-forge-commons 0.10.2, rn-forge-cli 0.2.2, zizmor) ships in
this release as `317b033`; no other Dependabot pull request is open.

| Deliverable | Version | Tag | Commit | Verification |
| -- | -- | -- | -- | -- |
| `rn-forge-macsetup` | 3.0.1 | `v3.0.1` | merge of `release-1-ship` | `task validate` (142 tests); `self install --ref release-1-ship`, `sync` and `doctor` on 02hw067696 and rpu-rnaray-3m2c |
