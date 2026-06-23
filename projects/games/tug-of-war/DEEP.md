# Tug of War — Deep Dive

## 1. Overview
Tug-of-War is a two-player button-mash game with two distinct input layers in two XML files. The shared engine maintains a single "rope position" variable (`PositionCircleInPrecent0to100`, 0..100) that maps to a circle drawn on a horizontal rope line at the centre of the OLED. Player 1 pulls it left (decrements), Player 2 pulls it right (increments). Each input event plays a short `playnote` pulse, gated by a `delayms` and silenced with `muteout`. The on-head NeoPixel mirrors the score as a colour meter. `tugofwarhacked.xml` is identical in render code but swaps button input for thresholded analog reads (`IN1`, `IN2`) so external prop buttons can drive the game.

## 2. Architecture (state machine, globals, timers)

Globals (both files):

- `PositionCircleInPrecent0to100` — primary game state, 0..100. Initialised to 50.
- `PositionX` — derived pixel coordinate, recomputed each frame via `math_map`.
- `v`, `voff`, `von` — volume / sound parameters.
- `Volume_filtered` — declared, set in init, but the render code in both files references it minimally.
- `x` — generic scratch.
- `RedLed` — NeoPixel red channel level.

`tugofwarhacked.xml` adds:

- `IN1C`, `IN2C` — calibration deltas / press thresholds for the two analog channels.

No timers. No procedures. Both files run from one big `main_repeat`. Frame pacing comes from `main_repeat`'s 50 ms tick plus a handful of explicit `delayms` calls around tone generation.

## 3. Block-by-block walkthrough

### Setup (top-level, runs once before the loop)

```
v = 10; voff = 20; von = 80
Volume_filtered = 0
PositionCircleInPrecent0to100 = 50
PositionX = 64
RedLed = 0
print_screen("READY") / screen_println; update_screen
```

### Main loop (variant A — `tugofwar.xml`)

```
main_repeat:
  clear_screen
  screen_drawline(0, 32) -> (128, 32)              # the rope
  PositionX = map(PositionCircleInPrecent0to100, 0..100, 0..128)
  screen_setcursor(PositionX, 32); screen_fillcircle(radius=4)

  if isButtonPressing(A):       # Player 1 pulls left
    PositionCircleInPrecent0to100 -= 2
    playnote(OUT, oct=4, C);  delay(50);  muteout(OUT)
  if isButtonPressing(B):       # Player 2 pulls right
    PositionCircleInPrecent0to100 += 2
    playnote(OUT, oct=4, G);  delay(50);  muteout(OUT)
  if isTouchClicked(TP1):
    PositionCircleInPrecent0to100 = 50            # centre reset
  if isButtonClicked(A or B): ...win/lose check via logic_compare...

  serialRgbSet(pin=18, index=1, r=RedLed, g=0, b=0)
  screen_setcursor(0, 0); print "P1"
  screen_setcursor(110, 0); print "P2"
  update_screen
```

### Main loop (variant B — `tugofwarhacked.xml`)

```
main_repeat:
  clear_screen
  screen_drawline(...)
  PositionX = map(...)
  screen_setcursor(PositionX, 32); screen_fillcircle(radius=4)

  if read_input(IN1) > IN1C:   # Player 1 button (external)
    PositionCircleInPrecent0to100 -= 2
    playnote(OUT, oct=4, C); delay(50); muteout(OUT)
  if read_input(IN2) > IN2C:   # Player 2 button (external)
    PositionCircleInPrecent0to100 += 2
    playnote(OUT, oct=4, G); delay(50); muteout(OUT)
  ... rest identical ...
```

The two variants share four `screen_drawline` calls, three `print_screen`/`text` pairs, five `screen_setcursor` calls, five `playnote` calls, and five `muteout` calls — the asymmetry between counts is mostly in the input layer.

## 4. Hardware wiring

- **Buttons A=0, B=1** (variant A) — `isbuttonpressing` for hold-to-pull, `isbuttonclicked` for the win-check.
- **IN1=34, IN2=33** (variant B) — `read_input` thresholded against `IN1C`/`IN2C`.
- **TP1=12** — `istouchclicked` for centre reset.
- **OUT pin** with `playnote(pin, octave, note)` + `muteout(pin)`. The block dictionary notes `muteout` emits `outTone(pin, 0)` to work around the firmware's sticky-tone bug — keep these `muteout` calls paired with every `playnote`.
- **On-head NeoPixel** at pin 18, single LED. `setserialrgb(pin=18, index=1, r=RedLed, g=0, b=0)`. The program never calls `updateserialrgb`, so auto-flush stays on — every `setserialrgb` is pushed to the LED immediately.
- **OLED 128x64** at I2C 0x3D.

No sonar / Pixy / motor shield / Ottoky → no mutex concerns. OUT5 / dotdrv are untouched, leaving every PWM/audio pin available.

## 5. Patterns demonstrated

- **Pixel-position-from-percent**: `PositionX = math_map(score, 0..100, 0..128)` — clean way to keep gameplay logic in a 0..100 domain and translate to screen space at render time.
- **Note-then-mute idiom**: every `playnote` is followed by `delayms(50)` + `muteout`. This is the canonical Tokymaker pattern to avoid the tone-0 bug and produce a clearly-bounded click instead of a continuous tone.
- **Input-layer swap**: identical engine, two input adapters (digital buttons vs analog thresholds). The "hacked" variant uses two extra calibration variables (`IN1C`, `IN2C`) that let the user dial the threshold — useful template for any project that has to accept "either onboard buttons or external switches".
- **NeoPixel mirror of game state**: the same number that drives the OLED circle drives `RedLed` → pin 18 LED, so the game is readable even without looking at the screen.

## 6. Gotchas / version notes

- The `playnote` field in this XML uses octave 4 (the dropdown's "5" if 1-based — the firmware emits `octave-1` internally). When porting, keep the field text as-is rather than recalculating.
- `muteout` is *required*. The block dictionary warns: `playtone(pin, 0)` would silence the tone but the firmware has a bug — `muteout` is the supported escape.
- The win condition uses `isbuttonclicked` (edge), not `isbuttonpressing` (level) — so a player who holds the button keeps pulling but cannot trigger the win check until they release.
- Variant B's thresholds (`IN1C`, `IN2C`) must be set during init to sensible values (e.g. 50). The XML initialises them but a user remixing this should expose them to a calibration screen.

## 7. MCP authoring guidance — what to swap, what's safe to vary, what breaks

**Safe to vary:**

- Step size (`-= 2` / `+= 2`) → game speed.
- Tones (`playnote(oct, note)`) → cosmetic.
- Map range (0..128) and circle radius — screen geometry.
- NeoPixel colour mapping (currently red-only; you can drive red+blue from the same value to get a left-right colour cue).

**What breaks:**

- Removing `muteout` after `playnote` leaves the tone on forever (firmware bug).
- Swapping `setserialrgb(pin=18)` for a different pin without also issuing the NeoPixel setup (the block injects `addSerialRgb(pin, ledNum)` automatically per pin; on-head pin 18 forces ledNum=1).
- Adding `updateserialrgb` switches the strip into manual-flush mode permanently — once present, every `setserialrgb` would need its own `updateserialrgb` (sticky `serialRgbSetUpdateMode(0)` flag, per the block dictionary).
- Replacing `read_input(INx)` with `math_mapinput SONAR` would inject `setHeadPort(0)` — fine here (no Pixy), but breaks any future Pixy add-on.

**Author choices to keep:**

- Keeping `PositionCircleInPrecent0to100` in a 0..100 domain. Don't shift gameplay logic to pixel space; it makes the game ratio-dependent and harder to remix.

## 8. Variants table (per file)

| File | Inputs | Audio | Calibration vars | Block count |
|---|---|---|---|---|
| `xml/tugofwar.xml` | Button A, Button B, TP1 | playnote+muteout | none | 106 |
| `xml/tugofwarhacked.xml` | IN1, IN2 (analog threshold), TP1 | playnote+muteout | `IN1C`, `IN2C` | 135 |

Both share render code, score variable, NeoPixel meter, and `delayms(50)` audio gating.

## 9. Representative XML snippet (input + audio idiom)

```xml
<block type="controls_if">
  <value name="IF0">
    <block type="isbuttonpressing">
      <field name="pin">0</field>                  <!-- Button A -->
    </block>
  </value>
  <statement name="DO0">
    <block type="math_change">
      <field name="VAR">PositionCircleInPrecent0to100</field>
      <value name="DELTA"><shadow type="math_number"><field name="NUM">-2</field></shadow></value>
      <next>
        <block type="playnote">
          <field name="output_number">23</field>   <!-- OUT1 -->
          <field name="octave">4</field>
          <field name="note">0</field>             <!-- C -->
          <next>
            <block type="delayms">
              <value name="DELAY"><block type="math_number"><field name="NUM">50</field></block></value>
              <next>
                <block type="muteout">
                  <field name="output_number">23</field>
                </block>
              </next>
            </block>
          </next>
        </block>
      </next>
    </block>
  </statement>
</block>
```

Caption: the "press, decrement, chirp, mute" idiom. In the hacked variant the outer block is `logic_compare(read_input(IN1) > IN1C)` wrapping the same body — every other block in the chain is unchanged.
