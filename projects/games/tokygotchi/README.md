# Tokygotchi
**Topic:** games · **Complexity:** complex · **Author(s):** tokymaker-mcp · **Files:** 1

## Objective
A complete Tamagotchi-style virtual pet — a little **Claude robot** that
hatches from a cracking egg, grows up, wanders the 128×64 OLED, needs care, and
can **die** from total neglect. The largest validated MCP-authored program to
date (**583 blocks → ~7.2 KB patch**), and the canonical reference for fitting a
feature-rich game **under the backend's hard ~7.8 KB GET-URL compile limit**.

## Hardware required
- OLED 128×64 I²C @ 0x3D, the two built-in buttons (A/B), and 3 touch pads.
  No other peripherals.

## Controls
| Input | Action |
|---|---|
| Button A (top-left) | **Feed** — raises the FOOD (hunger) bar |
| Button B (top-right) | **Play** the math mini-game — raises hidden `fun` |
| Touch 1 (left-centre, GPIO12) | **Clean** the poop |
| Touch 2 (right-bottom, GPIO14) | **Medicine** — cures sickness |

## How it works
- **Aging & hatching (staged):** an `age` counter ticks each frame. The egg is
  a **hollow circle for ~4 s**, then a **horizontal jagged crack** appears for
  ~3 s, then it **hatches** (~7 s total). After hatching the robot's head radius
  (`siz = 5 + age/150`, capped at 9) **grows** from baby to adult.
- **Wandering:** the pet walks left/right and bounces off the screen edges while
  alive and healthy.
- **Mood = the face:** `mood` (smile / neutral / frown) follows the derived
  `happy` value. The eyes go to flat lines and the pet stops moving when sick.
- **Derived happiness:** `happy = (hunger + fun) / 2`, minus 30 if sick and 20
  if dirty. So feeding, playing, cleaning and curing all lift one overall
  meter — shown both as the **HAPPY bar** and the **face**.
- **Mini-game:** best-of-3 "is the left sum bigger?" — **A = YES, B = NO**
  (`a+b > c+d` shown). Each round draws once, then a **bounded** input window
  (`while timer < 130`) that can never hang; on a press the timer jumps past the
  limit to exit. Per-answer `OK`/`NO` feedback.
- **Events:** poop appears on a timer; sickness rolls randomly (1-in-7 per
  decay tick) and drains fun faster until cured.
- **Death (lean):** if **FOOD = 0 AND HAPPY = 0**, the pet stops and shows `XX`
  over its eyes where it stands (no full-screen GAME OVER). Power-cycle for a
  fresh egg.
- **Init matters:** all state flags (`dead`, `sick`, …) are explicitly zeroed in
  setup — BLE flashing is a hot patch, so statics aren't zero-initialized (see
  `DEEP.md` / `LEARNINGS.md`).

## Files in this family
| File | Blocks | Author | Complexity |
|------|--------|--------|------------|
| `xml/tokygotchi.xml` | 583 | tokymaker-mcp | complex |

See `prompt.txt` for the natural-language brief that reproduces this pet, and
`DEEP.md` for the architecture and the hard-won authoring lessons (the
generator quirks and the byte-budget tricks that made it fit).

## MCP relevance
This is the reference for **large, economical programs**. Two things make it
notable: (1) it proves a genuinely rich game fits the platform, and (2) the
build surfaced most of the generator + backend gotchas now recorded in the
MCP's `LEARNINGS.md` (see §"Tokygotchi" there). Clone it when a user wants a
virtual pet, or study it when a program bumps the ~7.8 KB compile ceiling.
