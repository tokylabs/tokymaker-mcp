# Morse
**Topic:** audio-music · **Secondary:** educational-basics · **Complexity:** basic (emitter) / intermediate (receiver) · **Author(s):** root · **Files:** 2

## Objective
A two-program pair that demonstrates manual Morse-code communication on Tokymaker. The **emitter** turns a touch pad into a Morse key driving a buzzer; the **receiver** samples an analog audio/light sensor and decodes dot/dash timing on screen.

## Hardware required
- Buzzer/speaker on OUT pin **23** (both programs use `playtone` / `muteout` on 23).
- Emitter: touch input on IN pin **12** (`istouchpressing`).
- Receiver: analog input on IN pin **12** (`read_input`) plus OLED screen for character display. Optionally feed the emitter's buzzer signal into a microphone/photoresistor connected to the receiver pin.

## Key blocks used
`main_repeat`, `istouchpressing`, `playtone`, `muteout`, `read_input`, `logic_compare`, `variables_set`/`get`, `math_change`, `controls_if`, `clear_screen`, `screen_settextsize`, `screen_println`, `print_screen`, `update_screen`, `text_join_str_num`.

## Files in this family
| File | Role | Blocks | Complexity |
| --- | --- | --- | --- |
| `xml/morse-emitter.xml` | Touch-keyed buzzer that plays 1000 Hz tone while pad is pressed (20 ms loop tick). | 8 | basic |
| `xml/morse_receiver.xml` | Analog sampler that classifies pulses into dot/dash via two counters (`count` for on-time, `countdash` for current run; thresholds in `dot`/`dash`) and prints a running letter buffer with `screen_println`. | 81 | intermediate |

## MCP relevance
Smallest possible audio I/O example (8 blocks). Showcases the `playtone` + `muteout` idiom and the **firmware bug**: `muteout` emits `outTone(pin, 0)` rather than truly muting — pin briefly drives a zero-frequency PWM. The receiver demonstrates a simple state-machine over a single analog sample using only counters and `logic_compare` (no timers).

### Emitter snippet (full program, abbreviated)
```text
main_repeat:
  if istouchpressing(12):
      playtone(out=23, Hz=1000)
      delayms(20)
  else:
      muteout(23)            # NOTE: emits outTone(23, 0) — firmware bug
```

### Receiver snippet (decode core)
```text
main_repeat:
  v = read_input(12)
  if v > threshold:           # tone present
      count += 1              # accumulate on-time
  else:
      if count > dash: Letter = "_" ; new_letter = true
      elif count > dot: Letter = "." ; new_letter = true
      count = 0
  if new_letter:
      screen_println(Letter)
      update_screen()
      new_letter = false
```
