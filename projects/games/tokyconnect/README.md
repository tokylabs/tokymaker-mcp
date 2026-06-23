# TokyConnect

**Topic:** games · **Secondary:** display-matrix-led · **Complexity:** complex · **Author(s):** Ben, Community codes · **Files:** 2

## Objective
Connect-Four / Connect-Five turn-based board games on the Tokymaker. The board state lives in `static_array`s; the OLED renders the board with `screen_drawcircle` per cell; an analog input (IN1=34) chooses the column and an `output` (e.g. servo on OUT1=23) provides haptic feedback. Each file is a different rule variant — Connect-4 from Community codes (`tokyconnect4_jan27`), Connect-5 from Ben (`tokyconnect5_v5_2019june9d_finalBuild`).

## Hardware required
- OLED via `print_screen`, `screen_setcursor`, `screen_settextsize`, `screen_drawcircle`, `screen_drawline`, `screen_fillcircle`, `clear_screen`, `update_screen`
- Analog input IN1=34 — column selector via `read_input`
- Capacitive touch — TP1=12 used in Connect4 (`istouchclicked` ×2)
- NeoPixel via `setserialrgb` / `clrserialrgb` on OUT1=23 + on-head pin 18 — status / winner colour
- `output` on OUT1=23 — column-drop haptic / motor twitch in Connect4 (3× `output`)
- `timer_every` — turn timer / animation tick (1 in Connect5, 2 in Connect4 — period=1 ms)

## Key blocks used
- `main_repeat` — single top loop
- `static_array_set` / `static_array_get` — board state (6×7 Connect-4, 8×8 Connect-5; rows packed across multiple arrays)
- `screen_drawcircle` / `screen_fillcircle` — each cell rendered as a circle
- `read_input` IN1 — column selector
- `controls_if` cascades + `logic_operation` — win-condition checks (horizontal, vertical, two diagonals)
- `procedures_defnoreturn` (8 in Connect5) — `checkHorizontal`, `checkVertical`, `checkDiagonal`, `drawBoard`, `dropDisc`, etc.
- `console_print` (267 in Connect5, 33 in Connect4) — diagnostic logging of board state and decisions
- `text` (295 in Connect5) — labels for console/screen output

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/tokyconnect5_v5_2019june9d_finalbuild_4.2.xml` | 3541 | Ben Connect-5 final. 8 procedures, 267 `console_print` debug, minimal NeoPixel (1 `setserialrgb`), 2 `timer_every`. |
| `xml/tokyconnect4_jan27-(1).xml` | 3151 | Community Connect-4. No procedures, 33 `console_print`, 15 `setserialrgb`, 2 `istouchclicked`, 3 `output`. |

The two files are different games (4-in-a-row vs 5-in-a-row), with different control surfaces — Connect-4 uses touch + analog + actuator, Connect-5 is heavier on diagnostics and procedure abstraction.

## MCP relevance
- Demonstrates **board-game state in `static_array`** with row-packed addressing — both rule variants.
- Shows **win-condition checking as a procedure** (Connect-5: 4 directional check procedures called from a master `checkWin`).
- Reference for **OLED as game board** — `screen_drawcircle` per cell is a clean pattern for any grid game.
- Connect-4 demonstrates **player-feedback actuator** — `output` PWM on OUT1=23 fires a small twitch when a disc is "dropped".
- Connect-5 shows **heavy procedural decomposition + console logging** — useful template for a deeply-checked algorithmic game.

## Snippet (most representative)
Pseudo-summary of the turn loop:
```text
main_repeat:
  col = math_map(read_input IN1, 0, 100, 1, BOARD_W)
  drawBoard()                            # screen_drawcircle per cell
  highlight_column(col)                  # screen_fillcircle on preview row
  if istouchclicked(TP1) (Connect4) or button (Connect5):
    row = lowest_empty_row(col)
    static_array_set(board, row*W+col, player)
    output(OUT1, 60); delay; output(OUT1, 0)   # haptic
    if checkWin(player): show_winner_animation; reset
    player = other_player
  update_screen()
```
