# TokyJukebox
**Topic:** audio-music · **Secondary:** display-oled · **Complexity:** complex · **Author(s):** Ben · **Files:** 1 (v5, ~1505 blocks)

## Objective
A full song-player ("Christmas Song" v5) with a tempo-driven beat clock, an octave/note table walked by an index variable, length/pause bookkeeping per note, and an OLED title display. Effectively a tiny tracker engine implemented in Blockly.

## Hardware required
- Buzzer on OUT pin **23** (`playnote` and a few `playtone` blocks).
- OLED screen for title / status text (`print_screen`, `screen_setcursor`, `screen_settextsize`).
- No inputs required for default playback — the song is hard-coded in `static_array_set` initialisers (~80 of them).

## Key blocks used
`main_repeat`, `procedures_defnoreturn` (e.g. `def_ReadFromArray`, `Sound_GetFreq`, `Sound_InterpretValues`), `static_array_set`, `static_array_get`, `playnote`, `playtone`, `controls_if`, `math_arithmetic`, `math_change`, `variables_set`/`get`, `logic_compare`, `logic_operation`, `console_print` (used as inline comments), `print_screen`, `screen_*`, `update_screen`, `text`, `text_join_str_num`.

## Files in this family
| File | Role | Blocks | Complexity |
| --- | --- | --- | --- |
| `xml/tokyjukebox_v5_christmassong_20191221.xml` | Single Ben "v5" file containing the playback engine plus the Christmas-song note table. ~1500 blocks. | 1505 | complex |

## MCP relevance
This is the hero example of **table-driven music playback** on Tokymaker. Worth detailed study — see `DEEP.md` for the architecture, beat-clock model, static-array layout, and how to swap in a new song.

## Snippet (playback core, abbreviated)
```text
main_repeat:
  # advance beat counter
  Time_Counter_int += 1
  if Time_Counter_int >= Time_Counter_Max:
      Music1_Beat_bool = true
      Time_Counter_int = 0

  if Music1_Beat_bool:
      tempVal = static_array_get(SongNotes, Music1_CurrentCounter_int)
      Music1_Current_Octave = tempVal / 12
      Music1_Current_Note   = tempVal % 12
      Music1_Length_Note_int  = static_array_get(SongLens,   Music1_CurrentCounter_int)
      Music1_Length_Pause_int = static_array_get(SongPauses, Music1_CurrentCounter_int)
      playnote(23, Music1_Current_Octave, Music1_Current_Note)
      Music1_CurrentCounter_int += 1
      Music1_Beat_bool = false
```
