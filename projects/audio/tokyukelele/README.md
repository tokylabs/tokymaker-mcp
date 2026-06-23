# Tokyukelele
**Topic:** audio-music · **Secondary:** display-oled · **Complexity:** complex · **Author(s):** Community codes · **Files:** 1

## Objective
A "guitar-hero"-style ukulele: animated string buttons are drawn on the OLED screen, a player taps touch inputs in time with falling notes, and the program scores hits using static arrays for note timing and on/off bookkeeping.

## Hardware required
- OLED screen for note rendering (`screen_drawline`, `screen_setcursor`).
- Touch inputs (`istouchpressing`) — one per ukulele string (variables like `ButtonA_Pressed_bool`, `ButtonAPrime_*`).
- `output` block — likely a buzzer or motor on an OUT pin for haptic/audio feedback on hit (only 2 `output` calls in the program).
- No NeoPixel; no `playnote`/`playtone`. Audio feedback is via raw `output` toggling.

## Key blocks used
`main_repeat`, `clear_screen`, `screen_drawline`, `screen_setcursor`, `screen_settextsize`, `print_screen`, `update_screen`, `istouchpressing`, `output`, `static_array_get`, `static_array_set`, `repeat_counter`, `controls_repeat_ext`, `controls_if`, `logic_boolean`, `logic_compare`, `logic_operation`, `math_arithmetic`, `math_change`, `variables_get`/`set`.

## Files in this family
| File | Role | Blocks | Complexity |
| --- | --- | --- | --- |
| `xml/tokyukelele_basecode.xml` | Single program implementing button geometry (`Button_XStart`, `Button_XEnd`, `Button_Thickness_px`), press/release latches (`*_Pressed_bool`, `*_Released_bool`, `*_Resetbool`), scrolling-note animation index (`ButtonAPrime_AniIndex`), and a per-note score (`Player_Score_PerNote`, `Player_TotalScore`). | 406 | complex |

## MCP relevance
A worked example of using **static arrays for time-indexed event lists** (the falling notes) combined with manual edge detection on touch inputs (separate `Pressed`/`Released`/`Resetbool` latches because there is no built-in `istouchclicked` event in this version). The on-screen "fretboard" is rendered every frame with `screen_drawline` rather than a pre-built sprite — useful when generating new instrument visuals in MCP-authored projects.

## Snippet (event/draw loop sketch)
```text
main_repeat:
  clear_screen()
  for i in 0..N:
      y = static_array_get(Notes, i) + ButtonAPrime_AniIndex
      screen_drawline(Button_XStart, y, Button_XEnd, y)

  if istouchpressing(stringA):
      if not ButtonA_Pressed_Resetbool:
          ButtonA_Pressed_bool = true
          ButtonA_Pressed_Resetbool = true
          Player_TotalScore += Player_Score_PerNote
  else:
      ButtonA_Pressed_Resetbool = false

  ButtonAPrime_AniIndex += 1   # scroll
  update_screen()
```
