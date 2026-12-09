# Specs

What this repo is made of and what is left to build. **Start here:** the board
says what is next; the epic says how; its ADRs say why. The Releases and Backlog
sections below are derived from the epic, feature and release pages by
`task docs:generate`; never edit inside their fence.

<!-- BEGIN derived board -->

## Releases

| Release | Status | Features |
| -- | -- | -- |
| [Release 4 — Host configuration in TOML](../releases/release-4/index.md) | planned | 1 Active · 2 New · 7 Closed |
| [Release 3 — The command is macsetup](../releases/release-3/index.md) | shipped (2026-12-03) | 1 Closed |
| [Release 2 — shkit on every host](../releases/release-2/index.md) | shipped (2026-12-03) | 1 Closed |
| [Release 1 — Python rnfmac](../releases/release-1/index.md) | shipped (2026-12-02) | 5 Closed |

## Backlog

Features with no Iteration, by State and epic.

### New

| Epic | Features |
| -- | -- |
| [E5 — Package and runtime managers behind adapters](epics/E5-adapters/index.md) | [F5.1](epics/E5-adapters/F5.1-contracts.md), [F5.2](epics/E5-adapters/F5.2-runtime-managers.md), [F5.3](epics/E5-adapters/F5.3-package-manager.md), [F5.4](epics/E5-adapters/F5.4-standard-config.md), [F5.5](epics/E5-adapters/F5.5-bootstrap.md) |

### Deferred

| Epic | Features | Entry criteria |
| -- | -- | -- |
| [E4 — Host configuration in TOML](epics/E4-host-toml/index.md) | [F4.7](epics/E4-host-toml/F4.7-cli-context.md) | Per feature; see the epic. |
| [E5 — Package and runtime managers behind adapters](epics/E5-adapters/index.md) | [F5.6](epics/E5-adapters/F5.6-macports.md) | Per feature; see the epic. |

<!-- END derived board -->

Ideas not yet agreed as work are parked in the [ideas list](ideas/index.md).

Every epic, by number, is on [the epic list](epics/index.md).

## Conventions

- **Taxonomy.** Epic `E<n>` → feature `F<n>.<m>` → story `S<n>.<m>.<k>`. The
  prefix chain locates a bare ID without a lookup. IDs are permanent once a
  commit names them or work starts; a `New` item no commit names takes its new
  parent's next ID when it moves. Gaps are fine.
- **Every piece of work is an epic**, closed work included. There is no build
  log.
- **State lives on the work.** Epics and features carry `State` in a metadata
  table, stories on a `**State:**` line: `New`, `Active`, `Closed` or
  `Removed`. The board above is derived from them, never a second copy.
- **A feature's `Iteration` is its release.** A release page's Scope table is
  derived from it, so moving a feature edits only the feature.
- **A story is closed when its acceptance holds.** Each story carries an
  `**Acceptance:**` list of observable results, and the tests that prove it
  belong in that list.
- **A feature states its predecessors and its acceptance**: a `Predecessors`
  row, and, when it has several stories, a `## Acceptance` block that
  exercises every story and fails loudly.
- **Ideas are a parking lot.** An idea not yet agreed as work is a row in
  `ideas/index.md`, with no ID and no state, and a page beside it when the row
  is not enough. Agreed work that is not ready is tagged `deferred`, with
  entry criteria.
- **Design lives with the work** — a `## Design` section on the feature, or the
  epic's `design.md`. Current behaviour belongs in
  [architecture](../architecture/index.md).
- **Decisions are ADRs**, one file per topic, revised in place with a dated line
  under `## Background` when they change — see [the log](../adr/index.md).
- **Open questions live on the feature or epic they block.** Answered, a
  question becomes an ADR or a rejected option recorded on the feature, and
  leaves the page.
