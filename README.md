# Taskrail

Agile work item and project tracking for [Frappe](https://frappeframework.com).

Taskrail is an issue tracker built for teams who want Jira's semantics without
Jira's weight — and who would rather self-host than rent. It runs standalone, and
when ERPNext is present it links to it so execution stays here and costing stays
there.

> **Status: early development.** The data model is taking shape; there is no UI
> yet. Not ready for production use.

## Why

Frappe has no first-party project management product, and ERPNext's Projects
module is a professional-services billing tool — its centre of gravity is
Timesheet → costing → billing → margin. A survey of the ecosystem in December
2026 found no app combining agile semantics with a modern frontend: the
well-engineered ones have no sprints, epics or boards, and the ones with a real
agile model deliver it through classic Desk form scripts.

Taskrail aims at that gap, and then at four things the Frappe community asks for
repeatedly that nothing currently provides: cross-project capacity with
over-allocation detection, portfolio rollup, a planning-grade Gantt, and
workload-by-person. Those need employees, cost rates, leave and timesheets
underneath — which is exactly what a Frappe bench already has.

## Design decisions

These are deliberate and load-bearing. Changing them later is expensive.

**States carry a fixed semantic group.** A `Taskrail State` has a user-chosen
name and one of six immutable groups: `Backlog`, `Unstarted`, `Started`,
`Completed`, `Cancelled`, `Triage`. Every board, chart and filter keys off the
*group*, never the name. This buys per-project configurability without Jira's
workflow-scheme sprawl.

**Own DocTypes, not an extension of ERPNext `Task`.** ERPNext's `Task.status` is
a hardcoded Select with status strings baked into its server logic. Every Frappe
PM app that extended it ended up bolting on a parallel status field. Taskrail
owns its model and bridges to ERPNext through optional link fields.

**ERPNext is optional.** Nothing in the core requires it. The bridge fields are
added by `after_install` only when ERPNext is installed.

**Field history is on from day one.** `track_changes` is enabled on every
substantive DocType, because cycle time, lead time and aging WIP cannot be
reconstructed after the fact. ERPNext's `Task` leaves it off, which is why none
of those metrics are computable there.

**Priority is five fixed values.** `Urgent / High / Medium / Low / None`, not
configurable. Both Linear and Plane refuse to make this configurable; the
flexibility costs more than it returns.

**Float sort order with wide gaps.** New items land 10,000 past the current
maximum, so dragging an item between two neighbours never triggers a reindex.

**Every record can carry its origin.** `external_source` and `external_id` on
work items make imports idempotent and re-runnable — which is what makes a
trustworthy Jira importer possible.

**Per-project feature toggles.** Cycles, modules, estimates, time tracking and
intake are off unless a project turns them on. A new project should be simple.

## Data model

| DocType | Purpose |
|---|---|
| `Taskrail Project` | Container. Project key for item IDs, feature toggles, item counter. |
| `Taskrail State` | Per-project state with one of six fixed groups. |
| `Taskrail Work Item` | The core record. Named `KEY-123` per project. |
| `Taskrail Item Type` | Epic / Story / Task / Bug. Epic is a flag, not a table. |
| `Taskrail Cycle` | Sprint. Burndown is materialised into `progress_snapshot`. |
| `Taskrail Label` | Per-project labels. |
| `Taskrail Relation` | Typed links: Blocks / Blocked By / Relates To / Duplicates. |

## Installation

Requires Frappe v16 or later.

```bash
bench get-app https://github.com/KDanish-21/TaskRail.git
bench --site <your-site> install-app taskrail
```

## Development

```bash
bench get-app /path/to/TaskRail
bench --site <your-site> install-app taskrail
bench --site <your-site> set-config developer_mode 1
```

Pre-commit hooks handle formatting and linting:

```bash
cd apps/taskrail
pre-commit install
```

## Roadmap

**Now** — data model, permissions, REST surface.

**Next** — Vue 3 + [frappe-ui](https://ui.frappe.io) SPA: board, list, backlog,
cycle lifecycle, command palette.

**Then** — burndown and the four analytics charts, signed webhooks, GitHub
branch/PR integration, Jira and CSV import.

**After** — the differentiators: cross-project capacity with over-allocation
detection, portfolio rollup, planning-grade Gantt, workload-by-person.

Explicitly not planned: Jira's scheme layer cake, components, dozens of
dashboard gadget types, native mobile apps, GraphQL alongside REST, or a
from-scratch time tracker when ERPNext `Timesheet` already exists.

## License

[AGPL-3.0](license.txt)
