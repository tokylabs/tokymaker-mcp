# Sound Frequencies Module
**Topic:** educational-basics · **Secondary:** audio-music · **Complexity:** complex · **Author(s):** Ben · **Files:** 1

## Objective
Ben's teaching module that exposes Tokymaker's note → frequency mapping. It defines a single procedure `Sound_GetSoundFrequencies` that, given an octave (1..8) and a note (1..12), returns the corresponding frequency in Hz and plays it once via `playnote`. Used as a copy-paste library inside other Ben projects (e.g. TokyJukebox).

## Hardware required
- Buzzer on OUT pin **23** (single `playnote` call inside the demo).
- No sensors required — the module is a pure look-up engine.

## Key blocks used
`procedures_defnoreturn` (`Sound_GetSoundFrequencies`), `variables_set`/`get` (`Function_Var1` = octave, `Function_Var2` = note, `Function_Out1` = Hz), `controls_if`, `logic_compare`, `logic_operation`, `math_number`, `playnote`, `console_print` + `text` (used extensively as inline documentation: "// Var1 Octave can be 1~8", "// Var2 Note be 1~12", "// Get Freq to play based on Var 1 and 2", ...).

## Files in this family
| File | Role | Blocks | Complexity |
| --- | --- | --- | --- |
| `xml/tokymodules_getsoundfrequencies_4.2.xml` | Library-style module. ~100 paired (`logic_compare` + `variables_set`) blocks form a flat lookup table — one branch per (octave, note) combination — that writes the Hz value into `Function_Out1`. ~102 `console_print` blocks carry the comments. | 739 | complex |

## MCP relevance
Despite the name `TokyModules_GetSoundFrequencies`, this is **not** an FFT or microphone analyser — it is a pure note→Hz **lookup module** (a software equivalent of the firmware's internal `outNote` table). The naming `Sound_GetFreq` / `Sound_InterpretValues` appears verbatim in TokyJukebox as procedure stubs, so this module functions as TokyJukebox's audio backend. Useful for MCP-authored projects that need explicit Hz values to feed into `playtone` rather than `playnote`.

## Snippet (procedure body, abbreviated)
```text
procedure Sound_GetSoundFrequencies():
  # Var1 Octave can be 1~8
  # Var2 Note be 1~12
  # Get Freq to play based on Var 1 and 2
  if Function_Var1 == 1 and Function_Var2 == 1:  Function_Out1 = 33   # C1
  if Function_Var1 == 1 and Function_Var2 == 2:  Function_Out1 = 35   # C#1
  if Function_Var1 == 1 and Function_Var2 == 3:  Function_Out1 = 37   # D1
  ...
  if Function_Var1 == 4 and Function_Var2 == 10: Function_Out1 = 440  # A4
  ...
  if Function_Var1 == 8 and Function_Var2 == 12: Function_Out1 = 7902 # B8

# demo: play one note through the buzzer
Function_Var1 = 4 ; Function_Var2 = 10
Sound_GetSoundFrequencies()
playnote(23, 4, 9)   # A4
```
