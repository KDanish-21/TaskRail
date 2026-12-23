# Taskrail

Agile work item and project tracking for [Frappe](https://frappeframework.com).

Taskrail is an issue tracker built for teams who want Jira's semantics without
Jira's weight — and who would rather self-host than rent. It runs standalone, and
when ERPNext is present it links to it so execution stays here and costing stays
there.

> **Status: early development.** Working end to end: a Desk workspace with
> charts and Frappe's native onboarding, a Kanban board, projects, work items,
> membership, assignment, filtering and time logging. Not yet ready for
> production use, and pre-1.0 means breaking changes without migrations.

![The Taskrail board](docs/board.png)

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

**States are one fixed set, for now.** `TR Item.state` is a Select over
`Backlog`, `Todo`, `In Progress`, `Done`, `Cancelled`, declared once in
`taskrail/constants.py`. Per-project workflows were designed and then
deliberately dropped from v1: they cost a DocType, per-project seeding and a
semantic-group indirection, for a feature no one had asked for yet. The path
back is written down in that module's docstring — one patch to create the
records, one to rewrite the values, then flip the field to a Link.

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

**Assignment runs through Frappe's own ToDo.** The `assignees` table is
mirrored into ToDo on save, so `_assign` filtering, notification logs and the
Desk sidebar's assignee grouping all work without being reimplemented. One
known gap: changing assignment *from* the Desk sidebar does not write back into
`assignees`.

**Access is project membership, not a maintenance table.** Scoping is a
`permission_query_conditions` + `has_permission` pair, so there are no
`User Permission` rows to keep in step. Both hooks are required: a query
condition alone is cosmetic, because `frappe.get_all` and every `frappe.db`
read bypass it.

**No speculative fields.** The schema carried six `enable_*` toggles, import
keys and a burndown snapshot that nothing read — six checkboxes on the project
form that did nothing when clicked. They are gone. Fields come back when
something reads them.

**Setup is Frappe's onboarding, not ours.** An earlier version shipped a
bespoke full-screen wizard inside the board. It was replaced by a
`Module Onboarding` on the Desk workspace, because the native widget is the
mechanism ERPNext itself uses and it derives most of its own progress. The
other candidate, the site Setup Wizard (`setup_wizard_stages`), is not
available to us at all: `InstalledApplications.update_versions()` forces
`has_setup_wizard = 0` for any app that is not `frappe` or `erpnext`, on every
install and every migrate. On an existing ERPNext site — the case Taskrail is
built for — those slides would never appear.

## Data model

| DocType | Purpose |
|---|---|
| `TR Project` | Container. Keyed on the project key, which numbers the items. |
| `TR Project Member` | Who may see and work on a project. Access is decided here. |
| `TR Item` | The core record. Named `KEY-123` per project. |
| `TR Item Assignee` | Who is on an item. Mirrored into Frappe's ToDo. |
| `TR Item Label` | Joins items to labels. |
| `TR Item Type` | Epic / Story / Task / Bug. Epic is a flag, not a table. |
| `TR Label` | Per-project labels. |
| `TR Sprint` | A sprint, with dates. |
| `TR Work Log` | Hours against an item, rolled up onto it. |

DocType names carry a `TR` prefix because `Project`, `Item` and `Task` all
belong to Frappe or ERPNext, and DocType names are unique per site.

## Installation

Requires Frappe v15 or v16. Python 3.10+ is required for v15 (Python 3.12+ is supported for v16).

> **Pre-1.0:** DocTypes were renamed to the `TR` prefix in December 2026 and
> two were removed. There is no migration — if you installed before that,
> uninstall and reinstall the app.

```bash
bench get-app https://github.com/KDanish-21/TaskRail.git
bench --site <your-site> install-app taskrail
```

That is the whole install. The board is a Vue app and its build output is not
committed, but `bench get-app` runs `yarn install` in any app that carries a
root `package.json`, and ours builds the frontend from a `postinstall` script.
So the board is built for you, on the machine that will serve it.

After pulling a change under `frontend/`, rebuild it:

```bash
cd apps/taskrail && yarn build
```

Then open **`/app/taskrail`** and grant people the roles below. That workspace
is the app's front door; the board lives at `/taskrail`.

## Roles

| Role | Can |
|---|---|
| `Taskrail Manager` | Create and delete projects, manage members, see every project. |
| `Taskrail User` | See and work on only the projects they are a member of. |

Both are created on install. Without one of them a user sees nothing, by design.

## The workspace

Taskrail has a Desk workspace at **`/app/taskrail`**, and it is the app's front
door: the Frappe apps screen points there. It carries the onboarding checklist,
four number cards, five charts, a shortcut to the board and links to every
DocType. The board links back from its header.

| Chart | Reads |
|---|---|
| Items by State | `TR Item.state`, grouped |
| Items by Priority | `TR Item.priority`, grouped |
| Items Created | new items per week |
| Items Completed | `completed_at` per week — read it against the one above |
| Hours Logged | `TR Work Log.hours` per week |

**Overdue Items** means an item that has a due date, in the past, and is not
finished. The "has a due date" part is explicit on purpose: Frappe compares with
`IFNULL(target_date, '0001-01-01')`, so without it every item with no due date
would read as overdue and the card would just duplicate Open Items.

Charts and cards aggregate through `frappe.get_list`, so the record scoping
applies to them: everyone's numbers cover their own projects and nothing else.
A manager, who can see every project, sees every project's totals.

The board shortcut opens in a new tab. That is Frappe's behaviour for any
`type: "URL"` shortcut, not a choice we made here.

## First run

Setup is Frappe's own onboarding widget, at the top of the workspace — the same
mechanism ERPNext uses for Stock or Accounts, shipped as a `Module Onboarding`
and five `Onboarding Step` records.

| Step | Finishes when |
|---|---|
| Create your first project | a `TR Project` exists |
| Add people to the project | a project has somebody besides its lead |
| Create your first work item | a `TR Item` exists |
| Assign the work | an item has an assignee |
| Log some time *(optional)* | a `TR Work Log` exists |

Frappe derives three of those itself, by querying the DocType the step names —
so a project created by anyone, at any time, finishes its step without a soul
opening the widget. The other two ask for a **child table row**, a project member
and an item assignee, and a row is not a document, so there is nothing for Frappe
to query. Left alone those two would tick the moment you clicked them. Instead
the controller that does the work reports it (`taskrail/onboarding.py`), which is
the only part of the onboarding written by hand.

Progress is site-wide, as it is for every Frappe app: these are fields on shared
records, not per-user state. One person finishing setup finishes it for the site.
Reset it from the **Module Onboarding** form.

The board carries the same checklist in its bottom-left corner, reading the same
records through the same completion rule, so the two can never disagree. It is
hidden from anyone who cannot act on it: creating a project needs
`Taskrail Manager`, so a plain `Taskrail User` gets "you are not in any project
yet" instead — projects are private to their members, and there is nothing for
them to do but wait to be added.

**Adding members** is on the board's **Members** button. Membership is the only
thing that grants access, and removing somebody also drops their assignments —
otherwise they would keep appearing as the assignee of work in a project they can
no longer open.

## What ships

| | |
|---|---|
| DocTypes | 9 — see the table above |
| Desk | 1 workspace, 1 sidebar entry, 5 dashboard charts, 4 number cards |
| Onboarding | 1 `Module Onboarding`, 5 `Onboarding Step` records |
| Board | 13 Vue components, built from `frontend/` |
| API | 19 whitelisted methods |
| Roles | 2, created on install |
| Tests | integration scenarios under `bench run-tests`, plus v15/v16 compatibility checks |

Everything Desk-side ships as JSON under `taskrail/taskrail/` and is imported by
`bench migrate` — there is no `fixtures` entry in `hooks.py`. Workspaces and
onboarding come in through `frappe.model.sync`; charts and number cards through
`frappe.utils.dashboard.sync_dashboards`, which is a separate pipeline that
looks for `dashboard_chart/` and `number_card/` folders inside the module.

### API

One call per screen, scoping enforced at every entry point. All under
`/api/method/`:

**`taskrail.api.board`** — `get_projects`, `get_board_meta`, `get_board`,
`get_my_items`, `get_item`, `get_work_logs`, `create_project`, `create_item`,
`update_item`, `move_item`, `set_assignees`, `log_hours`

**`taskrail.api.members`** — `get_members`, `add_member`, `remove_member`,
`search_users`

**`taskrail.api.setup`** — `get_setup_status`, `dismiss_setup`, `reset_setup`

`get_board` returns one payload per board — columns, items, and each item's
child rows fetched in one query per table rather than per item. Reads go through
`frappe.get_list` so the permission hooks apply; a non-member gets a
`PermissionError`, not an empty list, so a bug cannot look like an empty board.

## Testing

```bash
bench --site <your-site> set-config allow_tests true   # once, dev sites only
bench --site <your-site> run-tests --app taskrail
```

65 integration scenarios, typically a few seconds. Redis has to be running — creating a user touches
global search, which queues — so run them under `bench start`, not a bare
`frappe serve`.

| File | Guards |
|---|---|
| `test_constants.py` | the Select options and `constants.py` agreeing |
| `test_item.py` | per-project numbering, ordering gaps, `completed_at`, the ToDo mirror |
| `test_permissions.py` | record scoping, from the outside, as three different users |
| `test_api_board.py` | the board endpoints, their refusals, and the hour rollup |
| `test_members.py` | adding and removing people, and what removal takes with it |
| `test_onboarding.py` | the two steps frappe cannot derive, and the migrate guard |
| `test_desk.py` | workspace content blocks, charts, cards, overdue semantics |

They are written against the public surface rather than internals: set the
user, call what the UI calls, look at what comes back. The permission tests are
the ones to keep honest — they are the security boundary of the whole app, and
one of them asserts that `frappe.get_all` *does* bypass scoping, so that the
hazard is written down somewhere executable.

Two tests exist because those exact bugs shipped: a number card carried a
Python expression in a field the browser evaluates as JavaScript, and the
overdue filter counted every item that had no due date at all. Neither failed
loudly. The second returned a plausible number for days.

## Development

```bash
bench get-app /path/to/TaskRail
bench --site <your-site> install-app taskrail
bench --site <your-site> set-config developer_mode 1
```

The frontend has a dev server with hot reload, proxied to your bench:

```bash
cd apps/taskrail/frontend
npm install
npm run dev
```

Pre-commit hooks handle formatting and linting:

```bash
cd apps/taskrail
pre-commit install
```

## Roadmap

**Done** — data model, record-level permissions, a 19-method REST surface, the
[frappe-ui](https://ui.frappe.io) board, project membership, the Desk workspace
with five charts and four number cards, and native onboarding.

**Next** — teams and a team tree, so projects can be allocated to groups rather
than named individuals; a Dock entry so the app has a left-rail icon and not
only an apps-screen tile; then list and backlog views, sprint lifecycle and a
command palette.

**Then** — burndown, signed webhooks, GitHub branch/PR integration, Jira and
CSV import. An importer wants idempotency keys on work items; the fields for it
were removed as speculative and come back with the importer that reads them.

**After** — the differentiators: cross-project capacity with over-allocation
detection, portfolio rollup, planning-grade Gantt, workload-by-person.

Explicitly not planned: Jira's scheme layer cake, components, dozens of
dashboard gadget types, native mobile apps, or GraphQL alongside REST.

`TR Work Log` is deliberately *not* a time tracker competing with ERPNext
`Timesheet`: it is one number against one ticket, so the app stands alone on a
bench without ERPNext. Where ERPNext is present, a bridge that books those hours
onto a `Timesheet` belongs in a later release.

## License

[AGPL-3.0](license.txt)
