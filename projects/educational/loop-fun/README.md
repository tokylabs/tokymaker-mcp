# loop-fun
**Topic:** educational-basics · **Secondary:** — · **Complexity:** basic · **Author(s):** root · **Files:** 1

## Concept taught
Touch-triggered random "slot-machine" — demonstrates `controls_repeat_ext` and `random` blocks driving a counter that prints to the OLED.

## Hardware required
- Touch pad TP1
- OLED 128×64

## Key blocks used
`istouchclicked`, `controls_repeat_ext`, `random`, `math_change`, `print_screen`, `text_join_str_num`, `update_screen`, `variables_set`

## Files in this family
| File | Author | Complexity | Notes |
|---|---|---|---|
| `xml/loop-for-fun.xml` | root | basic | 16 blocks |

## What an LLM should learn from this
- **Edge-triggered action pattern**: `if istouchclicked(TP1) then <do once>` — `istouchclicked` is a one-shot edge detector (vs. `istouchpressing` which is level).
- **Bounded random loop**: `controls_repeat_ext` with a `random` count produces a variable-length burst — a generic "do something a random number of times" idiom.
- **Concat-with-label-then-print**: `text_join_str_num("Score", value)` → `print_screen` → `update_screen` is the standard pattern for live numeric readouts on the OLED.

## Snippet
```
main_repeat:
  if istouchclicked(TP1):
    repeat random(0..6) times:
      Value += random(0..6)
      print_screen("Score" + Value)
  update_screen
  Value = 0
```
