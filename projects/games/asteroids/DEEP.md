# Asteroids — Deep Dive

## 1. Overview
`asteroids_rob_array.xml` is a screen-only arcade demo. It uses two of the firmware's pre-allocated 16-element static arrays as parallel `x[16]`, `y[16]` coordinate buffers for a field of "asteroid" particles, scrolls them sideways every tick, and renders them via a `display` procedure. The file ships an enabled rendering program plus two disabled blocks (`check collision` procedure, second `main_repeat`) that hint at a fuller game (collisions, ship Y from analog input, score HUD). Only the enabled program runs.

## 2. Architecture (state machine, globals, timers)

Globals declared:

- `A1_x`, `A1_y` — unused in active code, present for the disabled "single asteroid + ship" variant.
- `speed`, `level`, `counter` — initialisation helpers.
- `ship_y` — used only by the disabled second `main_repeat`.
- `game` — boolean alive flag, set TRUE by the disabled init and flipped FALSE in `check collision`.
- `x` — the active scroll cursor / array index. Initialised to `1`, advanced by `repeat_counter`.

Arrays:

- Array **7** (= `X` in the dropdown 0..9 → A..G, X, Y, Z) — stores the x-coordinate stream of asteroids; per-frame it is incremented in place.
- Array **8** (= `Y`) — stores the y-coordinate of each asteroid; seeded once with `random(0..64)`.

No timers, no NeoPixels, no buttons in the active path. There are no `delayms` calls — frame pacing comes entirely from `main_repeat`'s implicit 50 ms tick.

There are two top-level `main_repeat` blocks in the XML:

1. **Active**, at `x=1062 y=-954` — the array scroller (described below).
2. **Disabled** (`disabled="true"`), at `x=162 y=90` — a more conventional asteroid-vs-ship game that uses `read_input` (IN1), `math_mapinput`, `print_screen` with `text_join_str_num` for a score, and calls `check collision` and `display`.

The `check collision` procedure (also disabled) compares the asteroid's `A1_y +/- 5` band against `ship_y +/- 3` and sets `game = FALSE` on overlap.

## 3. Block-by-block walkthrough (setup / state / render)

### Setup (top-level, runs once before `main_repeat`)

1. `x = 1`, `counter = 0`.
2. `controls_repeat_ext` 16 times: `array[Y][counter] = random(0..64); counter += 1` — seeds each asteroid's y.
3. `controls_repeat_ext` 16 times: `array[X][counter] = 0; counter += 1` — initialises x-positions. (Note: this *continues incrementing* `counter` which is now beyond 16. The block uses `counter` as the index but it never resets — this is a quirk of the XML; effectively the second loop indexes 16..31 which `arraySet` masks via `(U8)(index-1)` cast. The active loop below ignores this and re-walks the X array using a fresh local index.)

### Main loop

```
main_repeat:
  controls_repeat_ext (TIMES=128):       # scroll 128 ticks
    controls_repeat_ext (TIMES=16):      # per-asteroid advance
      x += 1                              # x is the array index, NOT a coordinate
      array[X][x] = array[X][x] + 1       # advance this asteroid's screen X by +1
    call display
  x = 1                                  # reset index, loop forever via main_repeat
```

Net effect: every outer iteration takes 16 inner iterations to advance each asteroid by 1px, then calls `display`. Because `x` increases monotonically, it indirectly steps through the array as a circular index (modulo array length 16, courtesy of the firmware's `(U8)(index-1)` cast).

### `display` procedure

```
clear_screen
controls_repeat_ext (TIMES=16):
  screen_setcursor(array[X][repeat_counter], array[Y][repeat_counter])
  screen_fillcircle(radius=1)
update_screen
```

Pure read pass — no allocation, no random, just paint.

## 4. Hardware wiring

- OLED **only**. No NeoPixel, no buzzer, no inputs.
- The disabled variant would consume IN1 (pin 34) for the ship Y axis via `math_mapinput`.

No mutex concerns (sonar / Pixy / OUT5 / motor shield are unused).

## 5. Patterns demonstrated

- **Particle pool in firmware arrays** — two parallel 16-element arrays act as struct-of-arrays storage.
- **`repeat_counter` as an array index** — the standard 1-based "for i in 1..N" idiom.
- **Two-loop scroll** (outer time, inner per-particle) so all particles advance together within one screen update.
- **Disabled-block hygiene** — author kept "next version" code in the same XML; an MCP author must respect `disabled="true"`.

## 6. Gotchas / version notes

- The setup phase increments `counter` past 16. This relies on `arraySet`'s `(U8)(index-1)` cast for wraparound; do not rely on this pattern when porting to firmware that bounds-checks differently.
- Array IDs in the dropdown are 0..9 (A..G, X, Y, Z). `name=7` is **X**, `name=8` is **Y**. There is no dedicated "asteroid" array — these are general-purpose globals.
- The active loop never re-randomises asteroid X when it leaves the screen, so over time the field becomes a uniform stripe. The disabled variant fixes this with explicit re-seed logic — confirms this was a WIP.
- No `delayms` — frame rate is the implicit 50 ms `main_repeat` tick.

## 7. MCP authoring guidance — what to swap, what's safe to vary, what breaks

**Safe to vary:**

- Array IDs (any two distinct 0..9 IDs work for X/Y stores).
- Particle count (change both `controls_repeat_ext` TIMES values and the seed loop count consistently — must stay ≤ 16 because each firmware array is 16 cells).
- Asteroid radius in `screen_fillcircle` (1..3 work well at this density).
- Scroll speed: change the inner `math_change` DELTA to advance faster; or shorten the outer scroll count below 128.

**What breaks:**

- Increasing particle count above 16 silently aliases via `(U8)(index-1)` — wraps inside the array. Use a second array to extend.
- Removing the `display` procedure call leaves the screen blank — `screen_*` blocks are double-buffered, you must `update_screen`.
- Using `name=0..9` outside that range is a parser error; the dropdown is fixed.

**Author choices to keep:**

- The `procedures_defnoreturn` for `display` — keeps the inner loop body small. Inlining works but balloons the block count.

## 8. Variants table (per file)

| File | Active code | Disabled code | Notes |
|---|---|---|---|
| `xml/asteroids_rob_array.xml` | array-scroller + `display` proc | `check collision` proc, second `main_repeat` with ship/score | Disabled blocks document the intended full game |

## 9. Representative XML snippet (the active main loop, abridged)

```xml
<block type="main_repeat" x="1062" y="-954">
  <statement name="repeat_code">
    <block type="controls_repeat_ext">
      <value name="TIMES"><block type="math_number"><field name="NUM">128</field></block></value>
      <statement name="DO">
        <block type="controls_repeat_ext">
          <value name="TIMES"><block type="math_number"><field name="NUM">16</field></block></value>
          <statement name="DO">
            <block type="math_change">
              <field name="VAR">x</field>
              <value name="DELTA"><shadow type="math_number"><field name="NUM">1</field></shadow></value>
              <next>
                <block type="static_array_set">
                  <field name="name">7</field>                      <!-- X array -->
                  <value name="index"><block type="variables_get"><field name="VAR">x</field></block></value>
                  <value name="data">
                    <block type="math_arithmetic"><field name="OP">ADD</field>
                      <value name="A"><block type="static_array_get">
                        <field name="name">7</field>
                        <value name="index"><block type="variables_get"><field name="VAR">x</field></block></value>
                      </block></value>
                      <value name="B"><block type="math_number"><field name="NUM">1</field></block></value>
                    </block>
                  </value>
                </block>
              </next>
            </block>
          </statement>
          <next>
            <block type="procedures_callnoreturn"><mutation name="display"/></block>
          </next>
        </block>
      </statement>
      <next>
        <block type="variables_set"><field name="VAR">x</field>
          <value name="VALUE"><block type="math_number"><field name="NUM">1</field></block></value>
        </block>
      </next>
    </block>
  </statement>
</block>
```

Caption: outer `controls_repeat_ext` (128) is the time axis; inner (16) walks the 16-asteroid pool, advancing each one by 1 pixel and then calling the `display` procedure to paint and `update_screen`.
