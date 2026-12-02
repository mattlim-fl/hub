# The model: how everything fits

Status: agreed with Matt, 2 Dec 2026. The other docs fill in the detail: [prd.md](prd.md) (the Hub), [agents.md](agents.md) (who may do what), [spec.md](spec.md) (how it's built).

## Two spaces

**Personal** (Matt's account, Matt's data) and **Work** (the firm's account, sealed). Each has the same four layers. Work content will come into the Hub; what crosses, and how, is scoped later (see [prd.md, Work](prd.md#work-from-january)).

ctl sits above both: the toolkit for build projects, in either space.

## Four layers, in each space

| Layer | What it is | Personal |
|---|---|---|
| **Agents** | Capacity that does tasks. They differ by what they may touch, not by job title. | Claude (COO), Muse |
| **Projects** | The unit everything is organised around. | Life admin, ctl, the Hub, Christmas 2026, Australia property, … |
| **Tools** | What agents, and scheduled code, can call. | Todoist, Gmail, Google calendar, Strava, WhatsApp, GitHub |
| **Knowledge** | What everything reads and writes: data, docs, rules and memory. | The Hub and the records repo |

## Projects

One concept for everything: building the Hub and Christmas 2026 are both projects. What differs is what agents do, which tools they reach for, and what actions they take. The model chooses tools by itself; it doesn't need telling.

**Every project is set up by an agent, and confirmed by Matt.** Setup writes the project's record with three things a capable model still won't do unprompted:

- **Done when:** what finished looks like, so the project can close.
- **Check back on:** a date, so something wakes up weeks later (the impact check, the chase, "what do we repeat next year").
- **Who may act:** what agents may do on their own and what needs Matt, within [agents.md](agents.md).

Plus the basics: space, goal, status, next step, waiting on, sources.

**Build projects** also run ctl: its templates, guards, explain-backs and impact check. **Life projects don't use ctl at all.** ctl acts only on projects it set up; life projects sit alongside them in `records` with their own small format (see [roadmap.md](roadmap.md)). ctl stays a build kit, not a life-admin tool.

**Check back on** is a field in the project record. The Hub copies it, and the brief acts on whatever is due. The database never acts by itself.

**Where projects live:** one folder per project in the records repo (`records`, renamed from `ctl-records` on 2 Dec). Plain files, version history, agents edit them. The Hub copies them into Supabase so Matt reads them in a Hub view; to change one, he tells an agent. Work projects live in the firm's systems.

## Knowledge

One layer, four kinds of thing:

| Kind | Home | Who writes | Changes |
|---|---|---|---|
| How things work: code, docs, rules, canonical memory | the Hub repo | agents propose, Matt approves | slowly |
| What's happening: project records, ctl Changes, pull notes, agent outputs (`inbox/`) | the records repo | agents, as they work | daily |
| A copy of everything, shaped for reading | the Hub's database | only the ingest code | every run |
| What Matt writes by hand | Notion | Matt | when he writes |

The rule for anything new: a person writes it → Notion; how things work → the Hub repo; what's happening → records. The database holds nothing that isn't somewhere else first, so it can always be rebuilt.

**Careful with canonical memory.** It sits in a private GitHub repo. Health or money facts go there only if an agent needs them to do its job.

**Notion** keeps what Matt writes and reads by hand: long-term goals, his own weekly review, the journal, letters to Mae, reference. The weekly review's prep is agent output, so it goes to the inbox, not into Notion. Agents may read it, and the Hub copies goals as a source. Project tracking and agent context move out.

## Shared memory

Each agent has its own memory, and left alone they drift apart. Three rules:

1. **One canonical memory** in the knowledge layer, read by every agent at the start of a task. An agent's own memory is a cache; where they disagree, the canonical one wins.
2. **Agents propose; one writer applies,** with a date and a source ("Matt said, 2 Dec"). Never silently.
3. **Reconcile regularly.** The monthly harness check compares each agent's memory with the canonical one and flags drift.

Work Claude never gets the personal memory.
