# tokymaker-v2-demo — Deep Dive

## 1. Overview & teaching goal
A polished animated splash screen that spells out "TOKYMAKER" letter-by-letter on the OLED, with shadow, slide and arc effects, and a slowly-drawn screen border. Built by tracy as a hardware showcase for the Tokymaker v2. At 1585 blocks it's the largest pure-OLED demo in the corpus and shows how far one can push the platform without external hardware beyond the built-in screen and buttons.

## 2. Pattern documented — glyph table in global arrays + per-letter procedure decomposition
There is no custom-font block in Tokymaker. To draw arbitrary letterforms, the demo:

1. In an `init` procedure, executes ~300 `static_array_set` calls to pre-load pixel-coordinate tables into the 10 global static arrays (A..G, X, Y, Z, 16 elements each).
2. Defines one `procedures_defnoreturn` per letter (`T`, `O`, `K`, `Y`, `M`, `A`, `E`, `R`) that walks the tables with `repeat_counter` inside `controls_repeat_ext`, calling `static_array_get` plus the screen primitives `screen_drawPixel` / `screen_drawline` to render that glyph.
3. Composes the animation with shared helpers (`draw`, `draw_core`, `draw_arc`, `offset`, `bump`, `drawLowerShadowO`, `drawUpperShadowO`) and orchestrators (`splashControls`, `splashSlowBorder`, `checkButtons`).

Block-type histogram (top of file): 417× `math_number`, 375× `variables_get`, **301× `static_array_set`** (the glyph tables), 118× `procedures_callnoreturn`, 47× `variables_set`, 39× `math_change`, 34× `static_array_get`. Note: only 34 reads vs 301 writes — most reads happen inside loops indexed by `repeat_counter`, so a single block in the XML serves many runtime fetches.

## 3. Block-by-block walkthrough (high level)

### Procedures
| Name | Role |
|---|---|
| `documentation` | Notes-only block (likely commented strings via `console_print`). |
| `init` | Loads glyph coordinate tables into arrays A..Z; sets initial flags like `showSplashScreen`, `enableShadow`, `enableSlide`. |
| `bump` | Y-offset pulse animation. |
| `draw_arc` | Generic arc primitive (uses `screen_drawcircle` + clipping). |
| `checkButtons` | Polls `isbuttonclicked(A)` / `isbuttonclicked(B)` to advance / restart. |
| `draw` | Top-level "render one frame" entry. |
| `offset` | Computes per-frame X offset for slide effect. |
| `draw_core` | Inner draw routine called by `draw`. |
| `splashControls` | Sequences which letters are visible per frame. |
| `splashSlowBorder` | Animates a rectangular border around the OLED, one segment per tick. |
| `T`, `O`, `K`, `Y`, `M`, `A`, `E`, `R` | One per letter — each walks its glyph table and draws. (No `S` because TOKYMAKER has no S; second `K` reuses `K`.) |
| `drawLowerShadowO`, `drawUpperShadowO` | Per-letter shadow variant for the round letters. |

### Shared state variables
`showSplashScreen`, `counter`, `x`, `y`, `enableShadow`, `length`, `x_offset`, `shadowOffset`, `enableSlide`, `letterCount`, `offsetAmount`, `letterWidth`, `messageWidth`, `arcEnd`, `tempX`.

### Main loop (`main_repeat`, single occurrence)
Calls `init` once on first tick (gated by `showSplashScreen` or counter==0), then each frame: `clear_screen` → compute offsets → `splashControls` → per-letter procedures → `splashSlowBorder` → `update_screen` → `checkButtons`.

## 4. Hardware wiring
- OLED 128×64 over I2C 0x3D — the entire output medium.
- Onboard buttons A (pin 0) and B (pin 1) — interaction.
- No external pins used.

## 5. Why this matters for the MCP
- **Custom-glyph idiom**: any project needing logos, custom icons, or pixel art on the OLED will use this exact "array-table + draw loop" recipe — it's the workaround for the lack of `screen_drawImage` block.
- **Decomposition strategy**: when a single program needs to balloon past 500 blocks, splitting into `procedures_defnoreturn` with a per-feature naming convention is the only sane scaling strategy in Blockly.
- **Animation loop pattern**: `clear_screen → many draw_*() calls → update_screen` once per frame is the universal Tokymaker animation tick. `repeat_counter` inside `main_repeat` lets you key time-based effects off `_cnt_`.

## 6. Gotchas
- The arrays are a **global resource** — only 10 of them, 16 cells each. Using arrays this aggressively for glyph data means the same program cannot easily use arrays for game state. A different file that needs arrays must reload them on entry.
- 301 `static_array_set` calls in `init` is expensive (~5 ms on real hardware) — they all run in a single tick. Acceptable for splash but not for per-frame state reset.
- Button polling via `isbuttonclicked` is edge-triggered — holding the button does nothing past the first frame.
- The 50 ms `main_repeat` floor caps frame rate at 20 fps. Combined with the heavy per-frame work, expected frame rate is lower.

## 7. Variants table
| File | Notes |
|---|---|
| `xml/tokymaker_v2_2.xml` | Sole file; manifest tags as "v2". 1585 blocks. |

## 8. Representative XML snippet (the per-letter procedure shape — generic)
```xml
<block type="procedures_defnoreturn">
  <field name="NAME">T</field>
  <statement name="STACK">
    <block type="controls_repeat_ext">
      <value name="TIMES"><block type="math_number"><field name="NUM">N</field></block></value>
      <statement name="DO">
        <block type="screen_setcursor">
          <value name="x"><block type="math_arithmetic"><field name="OP">ADD</field>
            <value name="A"><block type="static_array_get"><field name="name">0</field>
              <value name="index"><block type="repeat_counter"/></value></block></value>
            <value name="B"><block type="variables_get"><field name="VAR">x_offset</field></block></value>
          </block></value>
          <value name="y"><block type="static_array_get"><field name="name">1</field>
            <value name="index"><block type="repeat_counter"/></value></block></value>
          <next><block type="screen_drawPixel"/></next>
        </block>
      </statement>
    </block>
  </statement>
</block>
```
(Reads X coords from array A and Y coords from array B for that letter, offsetting X by the slide amount.)
