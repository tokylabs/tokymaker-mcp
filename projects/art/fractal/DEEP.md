# Fractal — Deep Dive

## 1. Overview
A 654-block fractal renderer by tracy, drawing a self-similar tree/snowflake on the OLED 128x64. Notable because it implements recursion-by-stack in Tokymaker Blockly, which has no native recursive call support. The exact fractal varies with parameters: shallow depth + 60° branch angle = Pythagoras tree; deeper depth + 4 children = H-tree or Koch. The program also uses the 8x8 matrix as a "rendering progress" indicator.

## 2. Visual model
- The OLED is the canvas. The fractal is a tree of line segments, each defined by (x1, y1, x2, y2). Drawing one segment is one `screen_drawline` call.
- Recursion depth is bounded (typically 5-7 levels) — beyond that, segment length falls below 1 px and adds no visible detail while consuming program-memory stack slots.
- A separate "progress" indicator on the 8x8 matrix lights one cell per drawn segment, giving the operator a sense of how far along the render is.

## 3. Architecture — iterative recursion
Tokymaker Blockly does not allow a function to call itself. tracy works around this with **explicit stack-based traversal**:

```
# Initialize: push root segment to stack
sp = 0
static_array_set(stack_x1, sp, root_x1)
static_array_set(stack_y1, sp, root_y1)
... (similarly x2, y2, depth)
sp = sp + 1

# Drain the stack
while sp > 0:
  sp = sp - 1
  x1 = static_array_get(stack_x1, sp); y1 = ...; x2 = ...; y2 = ...; depth = ...

  if depth > 0:
    # Draw this segment
    screen_drawline(x1, y1, x2, y2, 1)

    # Compute two children: rotate ±angle, shrink by factor
    (nx1, ny1, nx2, ny2) = left_child(x1, y1, x2, y2, angle, scale)
    push children onto stack with depth-1
    (similarly right child)

print_screen; update_screen
```

Several parallel `static_array`s act as stack columns (x1, y1, x2, y2, depth). `sp` is the stack pointer. Push = write at `sp`, increment; pop = decrement, read.

## 4. Block-by-block walkthrough
- **Parameter setup**: `max_depth`, `branch_angle`, `scale_factor`, `start_x`, `start_y`, `start_length`.
- **Stack init**: five `static_array`s (`stk_x1`, `stk_y1`, `stk_x2`, `stk_y2`, `stk_depth`), each of capacity ~64. `sp = 0`. Push root.
- **Main loop**: `controls_repeat_ext` over a fixed budget (say 256 iterations), with `controls_if sp > 0` inside.
- **Pop**: `sp -= 1`; read all five arrays at index `sp` into locals.
- **Draw**: `screen_drawline(x1, y1, x2, y2, 1)`.
- **Children**: compute child endpoints via trigonometry: rotate the segment vector by ±branch_angle, scale by scale_factor, attach at (x2, y2).
- **Push children**: write each child's tuple at `sp`, `sp += 1`. (Iteratively: push right, push left → left will be popped first → depth-first leftward traversal.)
- **Progress matrix**: every K segments, light another cell with `matrix_set_one`.

## 5. Hardware wiring
- OLED is internal. No wiring.
- 8x8 matrix is optional progress indicator. The firmware routes `matrix_set_one` either to physical hardware or to a corner of the OLED via `draw_matrix8`.

## 6. Patterns demonstrated
- **Iterative recursion via stack** — the canonical Tokymaker pattern for any tree traversal (fractal, BFS/DFS in games, expression evaluator). Memorise this idiom.
- **Parallel `static_array` as struct of arrays** — five arrays addressed by the same index together represent a single record. This is the Tokymaker equivalent of an array of structs.
- **Bounded loop instead of `while`** — Tokymaker Blockly's `controls_repeat_ext` has a fixed iteration count. To simulate "while stack not empty", run for a safe upper bound and gate the body with `if sp > 0`. Excess iterations are no-ops.
- **Trigonometric child computation** — rotate (dx, dy) by ±θ via `dx' = dx*cos(θ) - dy*sin(θ)`, `dy' = dx*sin(θ) + dy*cos(θ)`. Uses `math_single SIN`/`COS`.
- **Render-then-flush** — accumulate all line segments in the OLED buffer, then `print_screen` + `update_screen` once at the end.

## 7. Gotchas
- **Stack capacity**: the `static_array` size must exceed the worst-case stack depth. For a binary tree of depth D, the maximum simultaneous live frames is D (just the spine) — so 16 is plenty. For a 4-ary tree (Koch / H-tree), depth D → 3D-ish max. Size the stack arrays accordingly.
- **No native recursion**: do not try to wrap the body in a function and self-call. It silently doesn't recurse (function calls do not stack). Always use the explicit-stack pattern.
- **`controls_repeat_ext` iteration cap**: choose the cap to comfortably exceed your worst-case segment count (`sum of 2^d for d in 0..max_depth` for a binary tree). Overshoot is free.
- **`math_single SIN`/`COS` input units**: confirm whether Tokymaker uses degrees or radians (in `block-dictionary.md`). Off-by-radians bugs produce twisted fractals.
- **`screen_drawline` is anti-aliased? No** — it's 1-bit on the OLED. Diagonal lines at fractional depths can disappear when both endpoints round to the same pixel.
- **Forgetting `update_screen`** at the end means you computed the fractal but never sent it to the panel.

## 8. MCP authoring guidance — adapt to a new fractal
- **Pythagoras tree**: 2 children, angle ±45°, scale ~0.7.
- **Koch curve**: 4 children, on a single line each step (replace segment by 4 sub-segments).
- **H-tree**: 4 children, perpendicular, scale 1/√2.
- **Dragon curve**: 2 children, angle ±90°, scale 1/√2, with a sign that alternates each level.

In all cases keep the iterative-stack scaffold; change only the child-generation maths.

To make it animate (grow over time), don't drain the whole stack in one frame — pop K segments per frame, `print_screen`+`update_screen` each frame. The fractal grows visibly.

## 9. Variants table
| Variant | File | Notes |
|---------|------|-------|
| Fractal v4 | `fractal4.xml` | Iterative recursion via static_array stacks, OLED render, matrix progress indicator |

## 10. Representative XML snippet
```xml
<block type="controls_repeat_ext">
  <value name="TIMES"><block type="math_number"><field name="NUM">256</field></block></value>
  <statement name="DO">
    <block type="controls_if">
      <value name="IF0"><block type="logic_compare"><field name="OP">GT</field>
        <value name="A"><block type="variables_get"><field name="VAR">sp</field></block></value>
        <value name="B"><block type="math_number"><field name="NUM">0</field></block></value>
      </block></value>
      <statement name="DO0">
        <!-- pop, draw, push children -->
      </statement>
    </block>
  </statement>
</block>
```
