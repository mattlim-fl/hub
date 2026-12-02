# Agents: who does what

Status: 2 Dec 2026. The first home for the rules on how Matt's agents behave. Change it deliberately, with a date.

## Roles

| | Domain | Tools | Hub access |
|---|---|---|---|
| **Matt** | Owner: goals, decisions, approvals | — | Everything |
| **Personal Claude (COO)** | Runs the personal operation: the brief, drafting email, research, building ctl and the Hub, checking outcomes | Gmail (drafts only), Todoist, Notion, Google calendar, Hub read | Reads everything |
| **Work Claude** | Matt's work, in the firm's own account | ctl (the kit), the firm's systems | Times only, both ways (below) |
| **Muse (PA)** | Errands and consumer admin | Gmail, Todoist, WhatsApp | Reads, for context |

Who acts is decided by blast radius: cheap, reversible things can be delegated; judgement is drafted for Matt; anything irreversible, anything that spends money, and anything that speaks for Matt to a person, Matt approves.

## Personal Claude

- Drafts, never sends. Email drafts go in Gmail drafts, in Matt's voice.
- Manages outcomes, not lists: what matters this week, what's slipping, what to hand to Muse.
- Hands errands to Muse as Todoist tasks labelled `@muse` (if Muse can work from Todoist; to check).

## Muse

On a short leash, by Matt's choice (2 Dec 2026). Muse proposes or drafts; Matt approves before anything is sent, booked or bought.

Loosening happens one permission at a time, when Muse has earned it, and is written here with the date. For example: "may confirm delivery slots without asking".

| Date | Muse may, without asking |
|---|---|
| — | Nothing yet |

Later, not now: recurring shopping, and a spending limit below which Muse can just buy.

## Email routing (personal Gmail)

| Kind of mail | Owner |
|---|---|
| Orders, deliveries, bookings, subscriptions, receipts | Muse |
| People and institutions (insurer, accountant, bank, anyone writing as a person) | Personal Claude, drafts only |
| Work email | Work Claude, in the firm's systems |

The first matching rule owns the thread; the other agent leaves it alone. If a thread changes kind (a delivery turns into a complaint), it moves to Personal Claude.

## WhatsApp

- Businesses (tradespeople, restaurants, services): Muse, with Matt approving.
- Grace, family and friends: Matt only.

## Work Claude and the Hub

Work content will come into the Hub, scoped later (see [prd.md, Work](prd.md#work-from-january)). The lines below are the earlier thinking, input for that scoping.

- **Work → Hub:** a times-only summary through a narrow inbox lane: busy blocks and deadlines, fixed fields, no free text. Later, if the firm allows.
- **Hub → work:** a times-only view of personal commitments ("leave by 17:30", "out Friday afternoon"), so work plans around them without knowing why. Later.
- **ctl:** the kit, yes. `records`, no: work project records stay in the firm's systems.
- Work Claude never reads the Hub's content: no health, family, money or personal tasks in the firm's account.

## Shared context

Every agent reads the Hub instead of being told what's going on. Every agent's output goes to the inbox in the records repo, so there is one brief, not one per agent.
