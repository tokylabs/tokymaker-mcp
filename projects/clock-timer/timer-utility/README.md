# Timer Utility
**Topic:** clock-timer · **Secondary:** — · **Complexity:** basic → intermediate · **Author(s):** root · **Files:** 2

## Objective
Two small standalone utilities that demonstrate `timer_every` and edge detection on a raw analog signal — handy as building blocks for larger clock/timer projects.

## Hardware required
- `timer.xml`: OLED screen only (toggles the on-screen text "on"/"off" using two `timer_every` blocks).
- `dutycheck.xml`: analog input on an IN pin via `read_input`, OUT pin via `output`, OLED screen. Measures pulse-width / duty cycle by counting `isRiseEdge` events between samples.

## Key blocks used
`main_repeat`, `timer_every`, `controls_if`, `logic_compare`, `logic_hl`, `logic_boolean`, `variables_set`/`get`, `math_change`, `math_arithmetic`, `read_input`, `output`, `clear_screen`, `print_screen`, `screen_println`, `update_screen`, `repeat_until`, `procedures_callnoreturn`, `text`, `text_join_str_num`.

## Files in this family
| File | Role | Blocks | Complexity |
| --- | --- | --- | --- |
| `xml/timer.xml` | Two-state demo: when `time==0`, `timer_every(10, seconds)` flips the state to 1; when `time==1`, `timer_every(2, seconds)` flips it back. Prints "on"/"off" each frame. | 28 | basic |
| `xml/dutycheck.xml` | Edge-detection / duty-cycle counter using `logic_hl` to detect rising edges on a signal; tracks `positivePulseCnt` vs `negtivePulseCnt`. | 77 | intermediate |

## Timer cadences observed
- `timer_every(10, seconds)` (timer.xml — "off" phase length)
- `timer_every(2, seconds)` (timer.xml — "on" phase length)
- `dutycheck.xml` has no `timer_every` — relies on `main_repeat` polling rate and a `repeat_until` for edge sampling.

## MCP relevance
The cleanest example of how `timer_every` returns a Boolean that pulses true once per period — perfect skeleton for any countdown / scheduling logic. Also illustrates that successive `timer_every` blocks each consume one of the 12 timer slots (IDs 0 and 1 reserved for Ottoky).

## Snippet (timer.xml — entire program)
```text
time = 0
print_screen("off")
main_repeat:
  if time == 0:
      clear_screen()
      if timer_every(10, seconds):
          time = 1
      print_screen("off")
  if time == 1:
      clear_screen()
      if timer_every(2, seconds):
          time = 0
      print_screen("on")
  update_screen()
```
