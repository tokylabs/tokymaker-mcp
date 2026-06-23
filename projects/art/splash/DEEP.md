# Splash — Deep Dive

## 1. Overview
A single, 194-block splash-screen animation by tracy, drawn entirely on the OLED 128x64. The program is structured as a sequence of subroutines (`procedures_defnoreturn`) that each render one phase of the intro: logo emerge, logo expand, title appear, optional flourish, then settle. The result is a polished boot animation usable as a prelude to any main program.

## 2. Visual model
- OLED 128x64 monochrome buffer.
- Phases are temporally separated by `delayms`.
- Each phase composes shape primitives (lines and pixels) and text (`screen_println` with sized cursor) into the buffer.
- Between phases, `clear_screen` may be called to wipe — or, more interestingly, the phase may *additively* draw on the previous frame for a build-up effect.

## 3. Architecture
```
# Top-level
draw_phase_1()
delayms(t1)
draw_phase_2()
delayms(t2)
...
draw_phase_N()

# Each phase
procedure draw_phase_k:
  clear_screen        # if a wipe is wanted
  # for each shape / text in this phase:
  screen_drawline(...) | screen_drawPixel(...) | screen_println(...)
  print_screen
  update_screen
```

A common pattern: a phase that has its own inner loop (`controls_repeat_ext`) to animate within the phase (e.g. a logo that expands frame-by-frame from a single pixel to full size). The inner loop calls `print_screen` + `update_screen` each iteration.

## 4. Block-by-block walkthrough
- **`procedures_defnoreturn`** declares each phase as a callable subroutine. The block count (194) is high because each phase contains many literal drawing calls.
- **Phase 1 (logo emerge)**: typically `clear_screen` → a few `screen_drawline` calls forming the logo outline → `print_screen` + `update_screen`.
- **Phase 2 (expand)**: a `controls_repeat_ext` from 1 to N where each iteration clears and redraws the logo at scale `i/N`, then flushes.
- **Phase 3 (title)**: cursor positioned, `screen_settextsize(2)` for big text, `screen_println("Tokymaker")` or similar, flush, hold (`delayms`).
- **Phase 4 (flourish)**: small accent lines or pixels added on top.
- **Phase 5 (settle)**: final hold, then return to main.

`repeat_counter` is used inside the expand-phase loops to obtain the current iteration index.

## 5. Hardware wiring
- OLED is internal I2C; no wiring needed.
- No NeoPixel, no matrix, no buttons.

## 6. Patterns demonstrated
- **Procedural decomposition of animation phases** — each phase = one `procedures_defnoreturn`. Makes the workspace navigable.
- **Phase timing via `delayms`** — the simplest way to time hold-on-screen durations between phases.
- **Inner-phase frame loop** — phases that need to animate use their own `controls_repeat_ext` with `print_screen`+`update_screen` per iteration.
- **Multi-size text via `screen_settextsize`** — boot title typically at size 2 or 3; smaller status text at size 1.
- **Compositional drawing** — combining `drawline`, `drawPixel`, `println` to build a graphic from primitives.
- **Double-buffer everywhere** — every visual change goes through the OLED buffer; `print_screen` + `update_screen` flush.

## 7. Gotchas
- **Forgetting `update_screen`**: writes hit only the buffer; nothing visible. The most common splash bug.
- **`delayms` blocks**: while a phase is held, the board does nothing else. If the splash precedes a real-time main loop (e.g. button polling, IoT publish), put the splash strictly before everything else.
- **`screen_settextsize` is sticky**: it persists across `screen_println` calls until changed again. Reset to size 1 before drawing status text after a size-2 title.
- **Cursor wraps**: `screen_setcursor` sets a starting point; text wraps onto the next line if it overflows width × text_size. Pre-measure or shorten strings.
- **`clear_screen` mid-phase** can ruin an additive build-up. If you mean to add to the previous frame, don't clear; if you want a fresh canvas, do clear.
- **194-block size** is high for a splash — most of the bulk is literal coordinate calls. To reduce, store coordinates in `static_array` and loop over them.

## 8. MCP authoring guidance — new splash
1. **Sketch the phases on paper**: phase 1 = logo, phase 2 = title, phase 3 = subtitle, phase 4 = hold.
2. **For each phase**: one `procedures_defnoreturn`. Inside: `clear_screen` (if needed) → draw primitives → `print_screen` + `update_screen`.
3. **Top-level**: call them in order with `delayms` between.
4. **For animated phases**: inner `controls_repeat_ext` with scaling/translation, flushing every iteration.
5. **Branding parameters**: store the title string, accent colour (well, the OLED is 1-bit), and timings as variables at the top for easy tweaking.

To convert the splash into a *reusable subroutine* called from your main program, wrap the entire top-level call sequence in one more `procedures_defnoreturn splash` and call it once at boot before entering `main_repeat`.

## 9. Variants table
| Variant | File | Notes |
|---------|------|-------|
| Splash 1 | `splash1.xml` | Procedurally-decomposed multi-phase intro |

## 10. Representative XML snippet
```xml
<block type="procedures_defnoreturn">
  <field name="NAME">draw_phase_2</field>
  <statement name="STACK">
    <block type="clear_screen">
      <next><block type="controls_repeat_ext">
        <value name="TIMES"><block type="math_number"><field name="NUM">20</field></block></value>
        <statement name="DO">
          <block type="screen_drawline">…<next>
          <block type="print_screen"><next>
          <block type="update_screen"/>
          </next></block></next></block>
        </statement>
      </block></next>
    </block>
  </statement>
</block>
```
