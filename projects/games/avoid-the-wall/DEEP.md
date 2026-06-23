# Avoid the Wall — Deep Dive

## 1. Overview
A side-scrolling avoid game. The player drives a ship's Y coordinate from analog input; three obstacle balls scroll right-to-left, re-seeded with `random` Y whenever they pass off-screen. Score increments per frame. Any obstacle close enough to the ship in X and Y flips `gameover` true, halting the loop and showing a game-over screen. The on-head NeoPixel is lit red while alive and cleared on death — a hardware status cue. The XML has one large `main_repeat` with a top-level `if not gameover ... else ...` split.

## 2. Architecture (state machine, globals, timers)

Globals (in declaration order in XML):

- `red`, `step`, `score`, `speed`, `flag`, `soundflag`, `gameover`, `led`, `numero` — game-wide state.
- `ship`, `ship2` — player coords.
- `ball1`, `ball2`, `ball3` — obstacle X.
- `x`, `x2`, `x3` — scratch / paired obstacle Y (the code uses `x*` as the obstacle Y store in a couple of places).

Boolean flags drive every state transition: `gameover`, `flag`, `soundflag`. No timers; no procedures (manifest confirms `PROCS: []`). The 50 ms `main_repeat` tick is the only clock.

State machine:

```
[ ALIVE ] ── collision ──▶ [ GAMEOVER ]
    ▲                            │
    └────── isTouchClicked(TPx) ─┘
              (reset by re-init via re-flash or implicit; in the WIP one of the touch checks gates retry)
```

## 3. Block-by-block walkthrough

### Setup (top-level)

```
red=…; ship_y / ship_x init; ball1=ball2=ball3=128; score=0
gameover=FALSE; step=…
print_screen("AVOID"); update_screen
```

The XML's top-level chain shows three top-level blocks in addition to `main_repeat`: `variables_set`, `screen_drawline`, and a stray `variables_get` (probably an orphan from editing — does not generate code unless wired into a setup chain).

### Main loop

```
main_repeat:
  if !gameover:
    clear_screen
    # input: ship_y from analog
    ship_y = math_mapinput(IN1, 0..56)
    screen_setcursor(8, ship_y); screen_fillcircle(radius=3)         # ship

    # scroll & respawn each obstacle
    ball1 = ball1 - step
    if ball1 < 0: ball1 = 128; ball1_y = random(0..56); score += 1
    ball2 = ball2 - step
    if ball2 < 0: ball2 = 128; ball2_y = random(0..56)
    ball3 = ball3 - step
    if ball3 < 0: ball3 = 128; ball3_y = random(0..56)

    # render obstacles
    screen_setcursor(ball1, ball1_y); screen_fillcircle(radius=3)
    screen_setcursor(ball2, ball2_y); screen_fillcircle(radius=3)
    screen_setcursor(ball3, ball3_y); screen_drawcircle(radius=3)    # one is outlined

    # collision (per ball): |ballN - 8| < 4  AND  |ballN_y - ship_y| < 4 → gameover
    if ((logic_compare ball1 close in X) AND (logic_compare ball1_y close in Y)):
      gameover = TRUE
      clrSerialRgb(pin=18)
      soundflag = TRUE
    ...same for ball2, ball3...

    serialRgbSet(pin=18, index=1, r=red, g=0, b=0)                   # alive LED
    screen_setcursor(0, 0); print_screen("Score " + score)           # HUD
    update_screen
  else:
    clear_screen
    screen_settextsize(2); screen_println("GAME OVER")
    print_screen("Score " + score)
    update_screen
```

Block-count cross-check against the manifest fingerprint: 46 math numbers, 28 `variables_get`, 22 `variables_set`, 10 `logic_compare`, 9 `logic_boolean`, 8 `controls_if`, 8 `screen_setcursor`, 8 `print_screen` — consistent with the structure above (3 balls × 2 conditions + ship + gameover + score gives ≈ 8–10 `controls_if`/`logic_compare`).

## 4. Hardware wiring

- **IN1 (pin 34)** — `math_mapinput` to ship Y. Confirmed: two `math_mapinput` blocks in the XML.
- **TP1 / TP2 / TP3 (pins 12/14/13)** — three `istouchclicked` blocks. Used for start, retry, and one in-game trigger.
- **On-head NeoPixel (pin 18, single LED)** — `setserialrgb`, `clrserialrgb`. The program never calls `updateserialrgb`, so auto-flush stays on. Clearing on death is purely cosmetic (status LED).
- **OLED 128x64** at I2C 0x3D.

No SONAR, no Pixy, no motor shield → no mutex concerns. OUT5 is free.

## 5. Patterns demonstrated

- **Fixed-pool obstacles** (three `ball*` variables) — easier to read than an array for small N. The trade-off is no flexibility on count; switch to a `static_array` if N ≥ 5.
- **Off-screen recycling**: `if ballN < 0: ballN = 128; ballN_y = random(...)`. Same shape as `gamepad-ballgame`'s falling-balls variant.
- **NeoPixel-as-status**: pin 18 single LED literally indicates "alive" — `setserialrgb` while running, `clrserialrgb` on death.
- **Two-branch `main_repeat`** with `controls_if !gameover ... else gameover_screen` — the standard Tokymaker "game state in a boolean" pattern.
- **HUD via `text_join_str_num`**: `consolePrint`/`print_screen` of `String("Score ") + String(score)` (cf. block dictionary's `text_join_str_num` description).

## 6. Gotchas / version notes

- Multiple top-level blocks exist (a stray `screen_drawline` and `variables_get` outside any setup chain). Blockly will treat unconnected blocks as orphans and skip them in code-gen, but they're visible in the editor — keep this in mind when diffing.
- `gameover = TRUE` doesn't break out of the current frame — `controls_if` chains keep evaluating, so the post-collision code (NeoPixel set, HUD print) still runs once before the `else` branch takes over next tick. Usually harmless; if you change the order of `setserialrgb` and the collision test, you may light the LED *after* clearing it.
- One of the three balls is drawn with `screen_drawcircle` (outline) instead of `screen_fillcircle` — likely a typo or intentional visual cue. Block fingerprints show 1 `screen_drawcircle` vs 1 `screen_fillcircle` in this file's manifest key list.

## 7. MCP authoring guidance

**Safe to vary:**

- Number of obstacles: easy to bump to 4–5 by cloning the per-ball trio of `math_change`, `controls_if`, render, collision.
- Scroll `step`: changes difficulty linearly.
- NeoPixel colour: currently red-only, but tying `g` to `(56 - ship_y)` would visualise altitude.
- Ship radius / ball radius: tweak the `4`-pixel tolerance in collision accordingly.

**What breaks:**

- Removing `clrserialrgb(18)` on death leaves the LED red until reboot.
- Adding `updateserialrgb` *anywhere* turns off auto-flush program-wide — every `setserialrgb`/`clrserialrgb` would then need a matching `updateserialrgb` (`serialRgbSetUpdateMode(0)` is sticky).
- Switching the analog source from `math_mapinput(IN1)` to `math_mapinput(SONAR)` injects `setHeadPort(0)` — fine unless a future Pixy add-on is wanted.
- Letting `ball*` go through 0 without the wraparound `if ballN < 0` lets the integer wrap below zero and Y-position glitches.

**Author choices to keep:**

- Keeping `score = score + 1` in the same `controls_if` that respawns ball1 — score increments only when ball1 passes, giving a consistent "balls dodged" metric.
- Status LED pattern (set-while-alive, clear-on-death) generalises to other games.

## 8. Variants table (per file)

| File | Engine | Obstacles | Status LED | Block count |
|---|---|---|---|---|
| `xml/avoidthewall.xml` | single `main_repeat` with `!gameover/else` split | 3, fixed | on-head NeoPixel pin 18, red | 196 |

Only one file in the family.

## 9. Representative XML snippet (per-ball scroll + respawn + collision)

```xml
<!-- ball1 = ball1 - step -->
<block type="variables_set">
  <field name="VAR">ball1</field>
  <value name="VALUE">
    <block type="math_arithmetic"><field name="OP">MINUS</field>
      <value name="A"><block type="variables_get"><field name="VAR">ball1</field></block></value>
      <value name="B"><block type="variables_get"><field name="VAR">step</field></block></value>
    </block>
  </value>
  <next>
    <!-- if ball1 < 0: ball1 = 128; ball1_y = random(0..56); score += 1 -->
    <block type="controls_if">
      <value name="IF0">
        <block type="logic_compare"><field name="OP">LT</field>
          <value name="A"><block type="variables_get"><field name="VAR">ball1</field></block></value>
          <value name="B"><block type="math_number"><field name="NUM">0</field></block></value>
        </block>
      </value>
      <statement name="DO0">
        <!-- ball1 = 128 -->
        <block type="variables_set"><field name="VAR">ball1</field>
          <value name="VALUE"><block type="math_number"><field name="NUM">128</field></block></value>
          <next>
            <!-- score += 1 -->
            <block type="math_change">
              <field name="VAR">score</field>
              <value name="DELTA"><shadow type="math_number"><field name="NUM">1</field></shadow></value>
              <next>
                <block type="variables_set"><field name="VAR">ball1_y</field>
                  <value name="VALUE">
                    <block type="random"><field name="low">0</field>
                      <value name="high"><block type="math_number"><field name="NUM">56</field></block></value>
                    </block>
                  </value>
                </block>
              </next>
            </block>
          </next>
        </block>
      </statement>
      <next>
        <!-- render ball1 at (ball1, ball1_y) and check collision -->
        <block type="screen_setcursor"> ... </block>
      </next>
    </block>
  </next>
</block>
```

Caption: one obstacle's scroll → wrap → respawn → score → render → collide chain. The same pattern is duplicated for ball2 and ball3.
