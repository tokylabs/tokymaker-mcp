# Fractal
**Topic:** art-decoration · **Complexity:** complex · **Author(s):** tracy · **Files:** 1

## Objective
A recursive fractal renderer drawn on the OLED 128x64. The 654-block program (tracy's `Fractal4`) iteratively (or via simulated recursion using stacks in `static_array`) generates a self-similar pattern — likely a Pythagoras tree, Koch snowflake, or H-tree — and draws it line-by-line.

## Hardware required
- OLED 128x64 I2C @ 0x3D.
- Optionally the 8x8 matrix (in `key_blocks`: `matrix_get`, `matrix_set_one`) — likely used for a secondary status / "rendering progress" indicator.

## Key blocks used
- `screen_drawline(x1, y1, x2, y2, color)` — the primary primitive; each line of the fractal is a line segment.
- `screen_drawPixel` / `screen_drawcircle` — endpoint markers.
- `screen_setcursor` + `screen_settextsize` — labels.
- `clear_screen` + `update_screen` — buffer management.
- `static_array_get`/`static_array_set` — explicit stacks/queues (Tokymaker Blockly has no native recursion; iterative simulation uses arrays).
- `matrix_get` / `matrix_set_one` — secondary indicator.

## Files in this family
| File | Blocks | Author | Complexity |
|------|--------|--------|------------|
| `xml/fractal4.xml` | 654 | tracy | complex |

## MCP relevance
This is the rare Tokymaker example of **iterative recursion via static_array stacks**. Tokymaker Blockly doesn't natively support recursive function calls, so tracy's solution is to push (level, x1, y1, x2, y2, angle) tuples onto parallel `static_array` stacks, then `controls_repeat_ext` until the stack is empty, popping one node per iteration and pushing its children. This is the canonical pattern for any tree / graph traversal on the device.

## Snippet (concept — iterative tree traversal)
```
push(stack, root_segment)
while stack not empty:
  seg = pop(stack)
  if seg.depth < max_depth:
    screen_drawline(seg.x1, seg.y1, seg.x2, seg.y2)
    push(stack, child_left(seg))
    push(stack, child_right(seg))
print_screen; update_screen
```

See `DEEP.md` for the explicit stack encoding in `static_array`, the line-segment / angle / depth tuple, and the rendering schedule.
