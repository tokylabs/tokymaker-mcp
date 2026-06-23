# Tokygotchi — Deep Dive

The largest validated MCP-authored Tokymaker program (583 blocks → ~7.2 KB
patch). It was hand-built block-by-block through many flash cycles, and that
process surfaced most of the generator + backend gotchas now in the MCP's
`LEARNINGS.md`. This file records the architecture and the authoring lessons.

## Architecture (one main_repeat loop, ~80 ms/frame)

```
init  (ONCE, before loop): text size; hunger/fun/rx/dir; explicitly zero the
       state flags dead & sick  (see "Hot-patch zero-init" below — critical)
clear
age++ ; dcount++
decay        (every ~30 ticks: hunger-=5, fun-=4; sickness roll; clamps)
feed         (A -> hunger += 20)
medicine     (Touch2 -> sick = 0)
play         (B -> 3-round YES/NO math game; wins -> fun += 15)
wander       (only if sick==0 AND dead==0: rx += dir, bounce at edges)
poop_logic   (timer -> poop=1 ; Touch1 -> poop=0)
happy_logic  (happy = (hunger+fun)/2 - 30*sick - 20*poop, clamp >=0)
mood_logic   (mood from happy: >60 smile, <30 frown, else neutral)
grow_logic   (siz = 5 + age/150, capped 9)
death_logic  (if hunger<1 AND happy<1 -> dead=1, latches)
render: FOOD bar, HAPPY bar, egg(age<55: hollow circle; +crack age>=30)
        OR robot(siz), poop, syringe, then dead-overlay (XX over eyes if dead)
update ; delay
```

The pet is drawn from primitives at a wandering `(rx, RY)`; offsets via a
helper `X(off) = rx±off` (with `X(0)` returning bare `rx`, never `rx+0`).
The egg hatches in stages: hollow circle (~4 s), then a horizontal jagged
crack (~3 s), then the robot at age ≥ 55.

## Authoring lessons (the expensive ones)

### ⚠ Hot-patch zero-init (the single most expensive bug)
BLE flashing applies a **patch, not a cold boot**, so newly-added `static`
globals are **NOT zero-initialized** — they hold garbage until a power-cycle.
Adding a `dead` flag to the wander gate `if (sick==0 && dead==0)` made the pet
"grow but never walk": garbage `dead` ≠ 0 froze the wander, and ≠ 1 so the `XX`
dead-eyes never drew either — it looked alive but stuck, for hours of debugging.
**Explicitly initialize every variable read before it is written** (state flags,
counters, anything in a gate) in the setup block; don't trust static zero-init.
Each `v = 0;` costs ~17 URL bytes. Recomputed-each-frame values (happy, mood,
siz) are exempt. (The reference always worked because it inits all ~15 vars.)

### Generator quirks
- **`controls_if` with `else` is broken** in the headless generator
  (`d.hasChildNodes`); without the mutation the `else` is silently dropped.
  Use **two separate `if`s with negated conditions**. Same failure hits
  **procedures-with-arguments** and **`text_charAt`** — avoid both.
- **Build XML programmatically, and link statements with a depth-matched
  close.** A naive `rfind('</block>')` (or passing a pre-chained string as a
  list element) mis-nests and silently **scrambles statement order** — e.g. the
  game's number-drawing got pushed *after* the answer, so the input ran on a
  blank screen. Rule: sub-sequences are **lists** (flattened once), never
  pre-`chain()`-ed strings.

### Field-value traps (compile locally, 400 at the backend)
- **Button/touch pins are NUMERIC:** A=`0`, B=`1`; touch TP1/TP2/TP3 =
  `12`/`14`/`13`. The dropdown *labels* "A/B" generate `isButtonClicked(A)`
  with `A` undefined → `/getHex` 400.
- **Text size is NUMERIC:** small=`1`, normal=`2`, big=`3`. Emitting `small`
  generates `screenSetTextSize(small)` → undefined → 400.

### Printing numbers
- `print_screen` requires a **String** input; a bare number is rejected
  ("expected String, found Number"). Wrap numbers in **`text_join_str_num`**,
  whose inputs are **`label`** (String, slot 1) and **`data`** (Number, slot 2)
  — *not* A/B. Generated as `String(label) + String(data)`.
- **Float vars print as "N.0"** and there is **no integer cast** (`math_map`
  is `mapFloat`, still float). A char-lookup (10 `if`s/digit) gives clean
  integers but is too big for the URL budget — this pet accepts the `.0`.

### The byte budget (the real ceiling)
The compile backend is **GET-only, ~7.8 KB URL, no POST**. That — not the
16 KB patch limit — is what bounds program size. The validator's
`program_too_large` estimate over-predicts ~4.5×; trust the **real** patch
size and the **URL length**. Optimizations that made this fit, highest-value
first:
1. **Short variable names** (the generator emits `v`+name): `vhunger`→`vh`.
2. **Set text size ONCE** in setup (persists across frames/clear); drop it from
   every label.
3. **Avoid `(vx + 0)`**, fold `"+"` into a number's label slot, single-line
   (1px) bars, gate the big sprite behind one `if age >= EGG_AGE`.
4. Trim screen polish (short `OK`/`NO`, one-line `DONE!`).

## Design decisions
- **Session pet, no persistence** (no Blockly save block exists; leaned into).
- **Lean death** — if FOOD and HAPPY both hit 0 the pet stops and shows `XX`
  over its eyes *in place* (no full-screen GAME OVER takeover). The full
  centered-GAME-OVER screen cost ~400 URL B; the in-place `XX` overlay costs
  ~225 B and reads just as clearly. `dead` latches; power-cycle resets the egg.
- **Happiness is derived, not stored** — so all four care actions lift one
  meter and the bar+face stay in sync. (Storing a separate decaying "happy"
  made the pet permanently sad; deriving it fixed that.)
- **Walking is gated on `sick==0 AND dead==0`** — a sick or dead pet freezes;
  cure with Touch 2 to resume.

## Related
- `display/hello-screen` — the minimal OLED draw loop this scales up from.
- `art/dvd-bouncer` — the moving-sprite/edge-bounce pattern the wander uses.
- The MCP's `LEARNINGS.md` — the canonical, code-cross-referenced version of
  the gotchas above.
