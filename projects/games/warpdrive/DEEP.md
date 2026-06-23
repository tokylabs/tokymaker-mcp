# Warpdrive — Deep Dive

## 1. Overview
`warpdrive_wip_v1.xml` is a "warp tunnel" visual prototype: per frame, the program advances a phase variable, evaluates two sinusoidal waves across all 124 screen columns, and paints one pixel per column. The result is two scrolling waveforms whose `Hertz` (frequency) and `Amplitude` are tunable from the onboard buttons, with IN1 mapped to a horizontal "target line" position (drawn as a circle when armed via TP3). Author Community codes flagged it work-in-progress; there is no ship, score, or game-over logic — it's a parametric-display engine.

## 2. Architecture (state machine, globals, timers)

Globals (declared, all numeric except the booleans):

- `x` — phase, 0..360. Wraps at 360.
- `y`, `x2`, `x3` — per-column scratch.
- `Hertz`, `HertzMax` — wave frequency tunable 1..10.
- `Amplitude` — vertical wave height (default 14).
- `MiddlePX` — declared but unused in the visible code path.
- `RotVar` — target line Y, mapped from IN1 (0..100 → 1..64).
- `TrueSpeed`, `SpeedAdd`, `SpeedMin`, `SpeedMax` — phase-step tuning.
- `DrawLineBool`, `DrawCircleBool` — visibility flags for the two HUD overlays.

Timer: one `timer_every` (`period=10`, `unit=1` → milliseconds). This is the third timer slot used in any program (IDs 0 and 1 are reserved by firmware for Ottoky), so the generated `g_timerId` is `2`. Inside `main_repeat`, the entire frame body is gated on this timer's boolean return — so the renderer runs only when the timer fires.

No procedures. The whole engine lives inside one `main_repeat` body.

## 3. Block-by-block walkthrough

### Setup (top-level)

```
x            = 0
DrawLineBool = FALSE
DrawCircleBool = TRUE
Hertz        = 5
HertzMax     = 10
SpeedMin     = 1
SpeedMax     = 5
SpeedAdd     = 0
Amplitude    = 14
```

### Main loop

```
main_repeat:
  if timer_every(period=10ms):                    # gate
    clear_screen
    x += TrueSpeed
    if x > 360: x = 0
    RotVar = math_map(read_input(IN1), 0..100 -> 1..64)
    x2 = 0
    controls_repeat_ext (TIMES=124):              # one screen column
      x2 += 1
      x3 = x + x2
      y  = 15 + Amplitude * SIN(x3 * Hertz)
      screen_setcursor(x2, y); screen_drawPixel
      y  = 50 + Amplitude * SIN(x3 * Hertz)
      screen_setcursor(x2, y); screen_drawPixel
    if isTouchClicked(TP3): DrawCircleBool = TRUE
    if DrawCircleBool == TRUE:
      screen_setcursor(64, RotVar); screen_drawcircle(radius=3)
    ...button A / button B adjust SpeedAdd / Hertz / Amplitude...
    console_print("Hertz=" + Hertz)
    update_screen
```

The two SIN calls at y=15 and y=50 paint two parallel waveforms that share the same phase — looks like a tunnel from above.

## 4. Hardware wiring

- **IN1 (pin 34)** — analog 0..100 → mapped to `RotVar` (1..64). Source: `read_input` → `math_map`.
- **TP3 (pin 13)** — touch click toggles `DrawCircleBool`.
- **Buttons A (pin 0), B (pin 1)** — `isbuttonclicked` adjusts `SpeedAdd`, `Hertz`, `Amplitude`.
- **OLED I2C 0x3D** — `screen_drawPixel`, `screen_drawcircle`, `screen_setcursor`, `clear_screen`, `update_screen`. Auto-initialised by any `screen_*` block.

No sonar, no Pixy, no NeoPixel, no motor shield, no Ottoky → no mutex concerns.

## 5. Patterns demonstrated

- **`timer_every` as a frame-rate clamp** — the body still runs every `main_repeat` tick (every 50 ms by default) but is wrapped in an `if timer_every(10ms)`, so the renderer only fires when the timer is due. This is the Tokymaker idiom for "approximate fixed framerate".
- **Parametric drawing per column** — no offscreen buffer; the engine walks 1..124 columns and paints one pixel each using `math_single SIN`.
- **Two waveforms, one phase** — the same `x3*Hertz` expression is reused, just with different `y0` constants. Tidy way to layer effects.
- **Boolean flag toggled by touch / button** to enable/disable HUD overlays.
- **`console_print` HUD** — emits `Hertz=<n>` to the console for live debug instead of stealing screen space.

## 6. Gotchas / version notes

- `SIN` accepts the Blockly default (degrees). The combined phase argument `x3 * Hertz` is in degrees, so the wave period is `360/Hertz` columns — at the default `Hertz=5` that's ~72 columns per cycle, which fits comfortably in the 124-column screen.
- `MiddlePX` is declared but never read — leftover from an earlier draft.
- The `if isTouchClicked(TP3)` only ever **sets** `DrawCircleBool=TRUE` — there's no else branch to clear it, so the marker stays on after first touch (likely a WIP bug).
- The timer consumes slot `2`. If you add more `timer_every` blocks they will allocate `3`, `4`, … up to the firmware cap of 12 timer IDs total (0/1 reserved for Ottoky). With Ottoky absent, you effectively get IDs 2..11.

## 7. MCP authoring guidance — what to swap, what's safe to vary, what breaks

**Safe to vary:**

- `Amplitude` (1..28 keeps the wave on-screen at y0=15 and y0=50).
- `Hertz` (1..10 gives a recognisable wave; higher values alias under the 1-pixel column step).
- Timer period (5–50 ms). Below 5 ms the OLED I2C can't keep up at 0x3D.
- Add a second pair of waves at a different `y0` and phase offset.
- Replace `read_input(IN1)` with `math_mapinput SONAR` — but **only if** you have no Pixy block elsewhere in the program (sonar/Pixy mutex on head port).

**What breaks:**

- Removing the `timer_every` gate makes every frame run every 50 ms — visually identical at most settings, but it also disables the implicit frame rate ceiling so faster boards differ.
- Calling `update_screen` outside the `if timer_every(...)` body produces a flickering empty screen between paints.
- Using `screen_drawline` inside the column loop instead of `screen_drawPixel` is fine but ~10× slower.
- Mixing in `pixy_*` would trigger `setHeadPort(1)` and you'd no longer be able to use SONAR. (The active program doesn't read SONAR, but `math_mapinput SONAR` would silently break.)

**Author choices to keep:**

- One column loop, two SIN evaluations — keep the second `screen_drawPixel` inside the same loop, not a second pass; halves I2C overhead.
- Console-based HUD via `console_print` + `text_join_str_num` is cheap; prefer it over `print_screen` when screen real estate is full of dynamic graphics.

## 8. Variants table (per file)

| File | Highlights | Inputs | Outputs |
|---|---|---|---|
| `xml/warpdrive_wip_v1.xml` | Two sinusoidal trails, IN1 line marker, button-driven Hertz/Amp tuning, TP3 toggles circle marker | IN1, A, B, TP3 | OLED, console |

## 9. Representative XML snippet (abridged column loop)

```xml
<block type="main_repeat">
  <statement name="repeat_code">
    <block type="controls_if">
      <value name="IF0">
        <block type="timer_every">
          <field name="period">10</field>
          <field name="unit">1</field>          <!-- 1 = milliseconds -->
        </block>
      </value>
      <statement name="DO0">
        <block type="clear_screen"><next>
        <block type="math_change">
          <field name="VAR">x</field>
          <value name="DELTA">
            <shadow type="math_number"><field name="NUM">1</field></shadow>
            <block type="variables_get"><field name="VAR">TrueSpeed</field></block>
          </value>
          <next>
            <!-- wrap x at 360 -->
            <block type="controls_if"> ... if x > 360 then x = 0 ... <next>
            <!-- RotVar = map(IN1, 0..100 -> 1..64) -->
            <block type="variables_set"><field name="VAR">RotVar</field>
              <value name="VALUE">
                <block type="math_map">
                  <field name="f_min">0</field><field name="f_max">100</field>
                  <field name="t_min">1</field><field name="t_max">64</field>
                  <value name="value"><block type="read_input"><field name="input_number">34</field></block></value>
                </block>
              </value>
              <next>
                <block type="variables_set"><field name="VAR">x2</field>
                  <value name="VALUE"><block type="math_number"><field name="NUM">0</field></block></value>
                  <next>
                    <block type="controls_repeat_ext">
                      <value name="TIMES"><block type="math_number"><field name="NUM">124</field></block></value>
                      <statement name="DO">
                        <!-- x2 += 1; x3 = x + x2;
                             y = 15 + Amplitude * SIN(x3 * Hertz); screen_setcursor; screen_drawPixel;
                             y = 50 + Amplitude * SIN(x3 * Hertz); screen_setcursor; screen_drawPixel -->
                      </statement>
                    </block>
                  </next>
                </block>
              </next>
            </block>
          </next>
        </block>
        </next></block>
      </statement>
    </block>
  </statement>
</block>
```

Caption: the `timer_every`-gated column scanner. Each tick: clear, advance phase, recompute target line from IN1, then sweep 124 columns drawing two pixels per column.
