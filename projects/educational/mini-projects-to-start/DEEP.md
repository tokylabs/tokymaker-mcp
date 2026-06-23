# Mini Projects to Start — Deep Dive

## 1. Overview & teaching goal
`mini-projects-to-start-5.xml` is the Tokymaker community's beginner sampler. It is **not** a runnable program — it is a **catalogue of nine independent single-concept exercises** dropped side-by-side onto one Blockly canvas, every one of them marked `disabled="true"`. The student opens the file, picks one snippet, clicks "enable", flashes it, learns the idiom, then disables it again and picks the next.

This is the single most important file in the corpus for an LLM that wants to clone-and-adapt a working Tokymaker program from a one-sentence user request, because each snippet is the **canonical minimal form** of one concept (one buzzer tone, one servo, one OLED frame, one NeoPixel head-LED, one touchpad-to-colour mapping). Forty-four of the 126 blocks are `math_number` constants — the actual logic is intentionally tiny.

Despite living under `projects/iot/tokyiot-demo/` originally, the file contains **zero IoT blocks**. Promoted here under topic `educational-basics`.

## 2. Architecture
There is no architecture — each `main_repeat` is independent. The file lays them out on a roughly 3×3 grid (x positions ~90/660/630, y positions ~-450/-270/-54/162/486). The shared variables are only `Red`, `Green`, `Blue` (used by sub-project #9 — the touchpad colour mixer).

Counting: `grep -o '<block type="main_repeat"' = 9` matches `grep -o 'disabled="true"' = 9`. Every top-level snippet is disabled. This is a deliberate authoring pattern: Blockly compiles only the enabled top-level stacks, so the file ships as a no-op "tour".

## 3. Catalogue of sub-projects

| # | title (from author comment) | block-count (approx) | enabled? | what it teaches | hardware |
|---|---|---|---|---|---|
| 1 | Plays speaker at desired frequency | 5 | disabled | `playtone` + `delayms` minimal blocking tone | buzzer on OUT1 |
| 2 | Plays speaker at frequency determined by IN1 | 5 | disabled | `math_mapinput` to convert analog input → frequency Hz | rotation sensor IN1 + buzzer |
| 3 | LED-line: position of green dot follows IN1 | 7 | disabled | `setserialrgb` strip-pixel by index, then `clrserialrgb` per frame to avoid the auto-flush footgun | NeoPixel strip on OUT1 + IN1 |
| 4 | On-head LED solid colour | 2 | disabled | `setserialrgb pin=18 index=1` — the on-head NeoPixel as a status LED | none (on-head pixel) |
| 5 | Servo angle follows IN1 | 3 | disabled | `outservo` + `math_mapinput(0..180)` mapped from analog | servo on OUT1 + IN1 |
| 6 | "TokyMaker is amazing" OLED frame | 7 | disabled | canonical OLED frame: `print_screen` → `screen_println` → `print_screen` → `update_screen` → `delayms` → `clear_screen` | OLED |
| 7 | Show live sensor value on OLED | 5 | disabled | `text_join_str_num` to format `"Label "+read_input(IN)`, then update + delay + clear | OLED + IN1 |
| 8 | Touchpads pick R/G/B for on-head LED | 16 | disabled | three `istouchclicked` arms inside one `controls_if`, each setting a fresh head colour | TP1/TP2/TP3 + on-head pixel |
| 9 | Touchpad fade-up colour mixer (clamped 0..100) | ≈75 | disabled | press-and-hold `istouchclicked` ramps R/G/B via `math_change`, clamped at 95/5 with `logic_compare`, written every tick to the head pixel | TP1/TP2/TP3 + on-head pixel + 3 vars |

Sub-projects 1–7 are tutorial-grade (5–7 blocks). Sub-projects 8 and 9 are the "capstones" of the sampler — they show how `controls_if` chains compose multiple touchpads into one behaviour.

## 4. Per-sub-project walkthrough

### 4.1 Sub-project #1 — buzzer at fixed frequency
**Comment in workspace.** "Plays speaker at desired frequency. OUT: Speaker"

**Blocks.** `main_repeat` → `playtone(pin=23, Frequency=500)` → `delayms(15)`.

**Take-away.** `playtone` writes a square wave at the requested Hz onto OUT1 (GPIO 23). It is **non-blocking** — execution returns immediately, the tone continues until another `playtone` or `muteout` is issued. The 15 ms `delayms` is just to throttle the loop, not to gate the tone duration. Use `delayms(N)` + `muteout` if you want a definite duration. See `patterns.md` §5.3.

### 4.2 Sub-project #2 — buzzer pitch from rotation
**Comment.** "Plays speaker at frequency determined by the sensor in IN1. IN1: Rotator. OUT1: Speaker."

**Blocks.** `main_repeat` → `playtone(pin=23, Frequency=math_mapinput(input=34, min=0, max=3000))` → `delayms(1000)`.

**Take-away.** `math_mapinput` is the canonical "scale a 0..100 analog into the units you actually want". It reads `read_input(pin)` internally and outputs a linearly mapped value in `[min, max]`. Cross-ref `patterns.md` §6.7 (Map-input-then-combine) and §6.3 (Analog inputs IN1..IN5).

### 4.3 Sub-project #3 — moving green dot on NeoPixel strip
**Comment.** "Sets one of the LEDs from the line of LEDs at desired colour (here green) determined by the sensor in IN1. IN1: Rotator (as we move it, colour green changes position). OUT1: LED Line."

**Blocks.** `main_repeat` → `setserialrgb(pin=23, r=0, g=100, b=0, index=math_mapinput(IN1, 0, 8))` → `delayms(15)` → `clrserialrgb(pin=23)`.

**Take-away.** Two-step pattern for an animated strip: write the new pixel, sleep one frame, then clear the strip. Without the `clrserialrgb` the previous pixel stays lit (the strip is in auto-flush mode — see `patterns.md` §4.1, the "#1 NeoPixel trap"). Note `setserialrgb` channels are 0..100 (firmware `output()` is linearly mapped 0..100, no deadband — audit-corrected fact).

### 4.4 Sub-project #4 — on-head LED solid colour
**Comment.** "Sets LED on head at desired colour (here Red). No Inputs or Outputs."

**Blocks.** `main_repeat` → `setserialrgb(pin=18, r=100, g=0, b=0, index=1)`.

**Take-away.** **Audit-corrected fact:** the on-head "built-in LEDs" labelled left/right are plain GPIO (left=GPIO 4, right=GPIO 15) — NOT NeoPixels. The NeoPixel this snippet drives on pin 18 is a separate, addressable pixel. Index 1 is the only one. Cross-ref `patterns.md` §4.2 (NeoPixel-as-status-LED on pin 18). This is the simplest possible "show state visually" idiom.

### 4.5 Sub-project #5 — servo follows rotation knob
**Comment.** "We are able to move 180 degrees the helix at the end of the servo motor thanks to the rotation of the sensor in IN1. IN1: Rotator. OUT1: Servo with helix attached."

**Blocks.** `main_repeat` → `outservo(pin=23, angle=math_mapinput(IN1, 0, 180))`.

**Take-away.** `outservo` accepts an angle 0..180 directly (no PWM ticks). The nested comment in the XML reinforces the lesson: "MANDATORY to set IN1 from 0 to 180 in order to adjust it to the movement of the servo!" — i.e. don't forget the map. Cross-ref `patterns.md` §7.2.

### 4.6 Sub-project #6 — canonical OLED text frame
**Comment.** "Displays 'TokyMaker is amazing' on the screen. No inputs or outputs."

**Blocks.** `main_repeat` → `print_screen("TokyMaker ")` → `screen_println` (newline) → `print_screen("is amazing")` → `update_screen` → `delayms(1000)` → `clear_screen`.

**Take-away.** This is the **single most important OLED pattern in the corpus** — `patterns.md` §3.1 ("OLED canonical frame: clear → draw → flush") points back here. Two inline author comments reinforce the contract:
- After the first text, a `screen_println` "Recommended if we want the message to appear well written".
- Before delay, `update_screen` "Mandatory so message shows".
- After delay, `clear_screen` "Mandatory so message doesn't repeat forever on the screen".

The order matters: `print_screen` only stages text in the OLED's RAM buffer; nothing is visible until `update_screen` flushes it. Forgetting `update_screen` is gotcha §13.12 in `patterns.md`.

### 4.7 Sub-project #7 — show live sensor value on OLED
**Comment.** "Shows on screen the value of the sensor in IN1. IN1: Rotator (recommended)."

**Blocks.** `main_repeat` → `print_screen(text_join_str_num(label="Value ", data=read_input(34)))` → `update_screen` → `delayms(1000)` → `clear_screen`.

**Take-away.** `text_join_str_num` is the canonical "label + value" formatter — concatenates a string with a numeric variable in one block. Pair with the canonical frame (§4.6) for any "live readout". For a non-flickering display, use a `timer_every` instead of a fixed `delayms` (cross-ref `patterns.md` §1.2).

### 4.8 Sub-project #8 — touchpads pick R/G/B on the head LED
**Comment.** "If Touchpad 1 is clicked, the LED onHead turns red. If Touchpad 2 is clicked, the LED onHead turns green. If Touchpad 3 is clicked, the LED onHead turns blue. No Inputs or Outputs."

**Blocks.** Three sequential `controls_if(istouchclicked(pin=12|14|13))` blocks, each setting `setserialrgb(pin=18, …, index=1)` to the corresponding primary.

**Take-away.** **Edge-trigger semantics**: `istouchclicked` returns true exactly once per press (rising edge), unlike `istouchpressing` which is level-triggered. Cross-ref `patterns.md` §1.4 and §6.2. The touchpad GPIOs are 12 (TP1), 14 (TP2), 13 (TP3) — confirm against `hardware-map.md`. The three branches are written as separate `controls_if` instead of one `if/elseif/else` because the branches are independent (only one can fire per tick anyway, but the structure matches how a beginner thinks).

### 4.9 Sub-project #9 — touchpad fade-up colour mixer
**Comment.** "As Touch Pad 1 gets clicked, the colour red becomes more intense in the LED onHEAD. (Similar for TouchPad 2 and green or 3 and blue). No Inputs or Outputs."

**Blocks.** ~75 blocks; the largest snippet in the file. Structure:
- Three outer `controls_if(istouchclicked(pin=12|14|13))` arms.
- Inside each arm, three nested `controls_if(logic_compare(var, GTE/LTE, 5 or 95))` clamps guarding `math_change(var, ±5)`.
- After the three arms, a single trailing `setserialrgb(pin=18, r=Red, g=Green, b=Blue, index=1)` writes the current mix.

**Per-press behaviour.**
- TP1 press → Red += 5 (clamped ≤ 95) and the *other two* channels back off by 5 (clamped ≥ 5).
- TP2 press → Green += 5, others -= 5.
- TP3 press → Blue += 5, others -= 5.

**Take-away.** Demonstrates four idioms at once:
1. **Stateful variables** (`Red`, `Green`, `Blue`) modified by `math_change(VAR, DELTA)`.
2. **Bound-clamped accumulation**: every `math_change` is guarded by a `logic_compare` against either 5 (floor) or 95 (ceiling). Two inline comments call this out — *"Mandatory so the maximum value possible is a 100"* and *"Mandatory so that the minimum value possible is 0."*
3. **Multi-button mixing**: pressing one channel boosts it and decays the others, producing smooth crossfades between primaries.
4. **Click-as-rate-not-level**: because `istouchclicked` is edge-triggered, repeated taps integrate; a single hold does not ramp. This is exactly the inverse of the typical "hold-to-ramp" UX — note for the MCP: substitute `istouchpressing` if the user wants hold-to-ramp.

This is the only snippet in the sampler that touches the variable system — it is the bridge from the "blink one LED" tutorials to programs with persistent state.

## 5. Hardware wiring summary
| Pin / port | Used in | Block | Role |
|---|---|---|---|
| OUT1 / GPIO 23 | #1, #2 | `playtone` | buzzer Hz |
| IN1 / GPIO 34 | #2, #3, #5, #7 | `read_input` / `math_mapinput` | rotation pot |
| OUT1 / GPIO 23 | #3 | `setserialrgb` strip (8 px) | NeoPixel line |
| Pin 18 | #4, #8, #9 | `setserialrgb` (index 1) | on-head NeoPixel |
| OUT1 / GPIO 23 | #5 | `outservo` | servo |
| I2C 0x3D | #6, #7 | `print_screen`, `update_screen`, `clear_screen` | OLED |
| TP1 / GPIO 12 | #8, #9 | `istouchclicked` | touchpad 1 |
| TP2 / GPIO 14 | #8, #9 | `istouchclicked` | touchpad 2 |
| TP3 / GPIO 13 | #8, #9 | `istouchclicked` | touchpad 3 |

Note OUT1 (pin 23) is multiplexed in this sampler across buzzer, NeoPixel strip, and servo — you cannot run sub-projects #1/#2/#3/#5 simultaneously without changing pins. Cross-ref `patterns.md` §13.8 (multiplexed pin 23).

## 6. Patterns introduced (and where they live in `patterns.md`)
- §1.1 — `main_repeat` frame clock (every sub-project).
- §1.4 — Edge vs level trigger (`istouchclicked` in #8/#9).
- §3.1 — OLED canonical frame (#6, #7).
- §4.1 — `setserialrgb` auto-flush footgun (#3 uses the `clrserialrgb` antidote).
- §4.2 — NeoPixel-as-status-LED on pin 18 (#4, #8, #9).
- §5.3 — `playtone` + `delayms` (#1, #2).
- §6.2 — Touchpads TP1/TP2/TP3 (#8, #9).
- §6.3 — Analog inputs IN1..IN5 (#2, #3, #5, #7).
- §6.7 — Map-input-then-combine (#2, #3, #5).
- §7.2 — `outservo` for standard servos (#5).

## 7. Gotchas
- **All nine snippets are disabled by default.** A student who simply uploads the file gets a no-op. The teacher's role is to walk through enabling them one at a time.
- **OUT1 (pin 23) collisions.** Several sub-projects target pin 23 for different peripherals. Mention this in any MCP-generated derivative that combines two of them.
- **#3's `clrserialrgb`** clears the entire strip every tick — if you scale up to a longer strip and want trails, drop the `clrserialrgb` and accept the cost of explicit per-pixel decay.
- **#9's clamps are asymmetric** (Red has 95 ceiling but 5 floor; Green/Blue use 95/5 too). Always re-derive clamps from the colour-channel range you actually want — copying the constants blindly can produce a non-zero "off" state.
- **#9 uses click-not-hold semantics** — switching to `istouchpressing` changes the UX from "tap-to-step" to "hold-to-ramp". Both are valid; the MCP should ask before substituting.
- **Pin labels in `setserialrgb`.** The "pin" field is a Blockly dropdown id, not a raw GPIO number — but for the values 18 and 23 it aligns numerically with the GPIO. Cross-ref `block-dictionary.md` `setserialrgb`.

## 8. MCP authoring guidance
- **Default-clone for single-concept asks.** When a user request maps to one of the nine concepts (buzz, strip, head LED, servo, OLED, touchpad-to-LED), clone the matching snippet, enable it, and edit only the constants.
- **Always pair with the canonical OLED frame** if any "show value on screen" intent appears — copy §4.6 wholesale; don't reinvent the order.
- **For touchpad behaviours, decide click vs hold first.** Default to `istouchclicked` (matches the sampler); offer `istouchpressing` only when the user explicitly says "hold".
- **The `math_mapinput` block always uses pin 34/33/32/39/35 as `input_number`, not "IN1..IN5".** When the user says "IN1", emit `<field name="input_number">34</field>` (cross-ref `hardware-map.md`).
- **Disabled-by-default is a teaching pattern.** When generating a teaching deliverable that bundles multiple alternatives, follow this file's lead — wrap each top-level stack in `disabled="true"` and let the student enable one.
- **Do NOT add IoT blocks here.** This family is `topic: educational-basics`; if the user wants Wi-Fi, route them to `mini-iot-projects-to-start` instead.

## 9. Variants table
| File | Blocks | Disabled stacks | Role |
|---|---|---|---|
| `xml/mini-projects-to-start-5.xml` | 126 | 9 of 9 | nine-exercise teaching sampler |

## 10. Representative XML snippet — sub-project #6 (canonical OLED frame)
```xml
<block type="main_repeat" disabled="true">
  <statement name="repeat_code">
    <block type="print_screen">
      <value name="content"><block type="text"><field name="TEXT">TokyMaker </field></block></value>
      <next><block type="screen_println">
        <next><block type="print_screen">
          <value name="content"><block type="text"><field name="TEXT">is amazing</field></block></value>
          <next><block type="update_screen">
            <next><block type="delayms">
              <value name="delay_time"><block type="math_number"><field name="NUM">1000</field></block></value>
              <next><block type="clear_screen"/></next>
            </block></next>
          </block></next>
        </block></next>
      </block></next>
    </block>
  </statement>
</block>
```

## 11. Block-ID quick index (intersection with `block-dictionary.md`)
`main_repeat` · `playtone` · `delayms` · `math_mapinput` · `read_input` · `setserialrgb` · `clrserialrgb` · `outservo` · `print_screen` · `screen_println` · `update_screen` · `clear_screen` · `text_join_str_num` · `text` · `istouchclicked` · `controls_if` · `logic_compare` · `math_change` · `math_number` · `variables_get` · (variables only): `Red`, `Green`, `Blue`.

## 12. Notes from the audit (applied to this DEEP)
- On-head built-in LEDs are plain GPIO (left=4, right=15); pin 18 is a separate addressable NeoPixel. Reflected in §4.4, §5.
- `output(value)` is firmware-linear 0..100 with no deadband — relevant if the MCP generates a derivative using `output` instead of `setserialrgb`.
- This file contains no IoT blocks; therefore claims in earlier docs that this family is "IoT" are incorrect — corrected by relocating to `projects/educational/`.
- `setHeadPort(1)` is a no-op in firmware (the head-port mutex is purely cooperative). Not used by this sampler, but worth knowing if an MCP derivative tries to "reserve" a port.

## 13. MCP intent → sub-project clone matrix
The most common user requests that map directly onto a single snippet in this sampler. Copy the matched sub-project verbatim, then edit constants only.

| User says… | Clone sub-project | Edits needed |
|---|---|---|
| "make the speaker beep at 500 Hz" | §4.1 | Change the `math_number` 500 |
| "play a tone whose pitch follows IN1 / IN3 / a knob" | §4.2 | Adjust `input_number`, `min`, `max` |
| "light up one pixel on the NeoPixel strip" | §4.3 | Remove the `math_mapinput` if you want a fixed index; remove `clrserialrgb` if you want a trail |
| "set the head LED to red / a fixed colour" | §4.4 | Change r/g/b constants |
| "make the head LED green when X happens" | §4.4 wrapped in a `controls_if` | Add the predicate |
| "servo follows a knob 0..180" | §4.5 | Adjust `input_number`; keep map range 0..180 |
| "print 'Hello' on the OLED for a second" | §4.6 | Replace the two `text` strings; adjust `delayms` |
| "show the value of IN1 on the OLED, updating live" | §4.7 | Change `input_number`; replace label text |
| "tap TP1 to turn it red, TP2 green, TP3 blue" | §4.8 | None — direct clone |
| "fade-mix R/G/B by tapping touchpads" | §4.9 | Constants only; consider switching to `istouchpressing` for hold-to-ramp |

For requests that combine more than one of the above (e.g., "rotate a servo when TP1 is pressed and show the angle on the OLED"), the canonical composition order is:
```
main_repeat:
  read_input → variable          (cache once)
  istouchclicked / istouchpressing branches
  outservo / setserialrgb / playtone …
  OLED frame: clear_screen → print_screen → update_screen
```
Never interleave `print_screen` with intermediate logic between `clear_screen` and `update_screen` — accumulate state in variables first, then render in one pass. This is `patterns.md` §3.1 distilled.

## 14. Sub-project complexity ladder (recommended teaching order)
A teacher walking a student through the file should enable them in this order, not the canvas layout order:

1. **#4 (2 blocks)** — single `setserialrgb`. "How do I light an LED?"
2. **#1 (5 blocks)** — `playtone` + `delayms`. "How do I make a sound?"
3. **#5 (3 blocks)** — `outservo` + `math_mapinput`. "How do I move a motor?"
4. **#6 (7 blocks)** — canonical OLED frame. "How do I write text?"
5. **#2 (5 blocks)** — `math_mapinput` driving `playtone`. "How do I combine sensor input with an output?"
6. **#3 (7 blocks)** — strip animation with `clrserialrgb`. "How do I animate?"
7. **#7 (5 blocks)** — OLED frame + `text_join_str_num`. "How do I show a live value?"
8. **#8 (16 blocks)** — three `controls_if(istouchclicked)`. "How do I react to multiple buttons?"
9. **#9 (75 blocks)** — stateful colour mixer with clamps. "How do I accumulate state?"

This ladder mirrors the corpus-wide "pattern complexity" gradient and is the recommended sequence for an LLM tutoring an absolute beginner.

## 15. Anti-patterns to avoid when adapting this sampler
- **Do not delete the `delayms`** in sub-project #1/#2 hoping for a faster loop — without throttling, `playtone` updates spam the speaker driver and produce audible artifacts.
- **Do not delete the `clrserialrgb`** in #3 unless you understand the NeoPixel auto-flush model (`patterns.md` §4.1). Removing it converts the dot into a paint-trail and may flood the strip.
- **Do not move `update_screen`** in #6/#7 inside the `delayms` body — it must run **after** the last `print_screen` of the frame and **before** the delay. Otherwise the OLED shows a partial frame or nothing.
- **Do not assume `istouchclicked` and `istouchpressing` are interchangeable** in #8/#9 — swapping them changes the UX from edge-triggered (tap-step) to level-triggered (hold-ramp). The variable-accumulator in #9 was designed around edge semantics; with `istouchpressing` it would ramp to max in ~one second of holding.
- **Do not split sub-project #9's clamp constants** — the asymmetric 5/95 floor/ceiling is by design (it keeps the "off" state at floor=5, not 0, so the on-head LED never goes fully dark, providing a visual cue that the program is running). If you want true 0..100, change *all six* compares consistently.

## 16. File metadata
- **md5**: `3b7644680db27def0a20555f31307862`
- **Total blocks**: 126
- **Top-level stacks**: 9 (all `disabled="true"`)
- **Variables defined**: 3 (`Red`, `Green`, `Blue`)
- **Comments**: 9 author-pinned workspace comments + 7 inline contract comments
- **No procedures defined.**
