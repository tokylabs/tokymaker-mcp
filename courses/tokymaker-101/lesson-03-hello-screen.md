# Lesson 3 — Draw on the Screen

> **Course:** Tokymaker 101 · **Module 1: First Lights & Sounds** · **~12 min**
> **Distilled from KB family `hello-screen`.**
> **Builds on Lessons 1–2:** the *repeat forever* loop returns — now it draws.

---

## 🎯 What you'll learn
How to draw on the Tokymaker's little screen (the OLED) and make a shape **move**
— your first animation.

## 🧰 What you need
- Your Tokymaker. The screen is **built in** — nothing to plug in.

## 💡 The big idea
A screen animation is a flip-book: draw a picture, show it, wipe it, draw a
*slightly different* picture, show it again — fast, over and over. Each loop is
one page of the flip-book.

There's one rule that trips everyone up: the screen has a **hidden scratch pad.**
When you "draw," you're drawing on the scratch pad, and **nothing appears until
you say `show`** (flush it to the real screen). So every frame is:

> **wipe** the scratch pad → **draw** the new picture → **show** it

Forget *wipe* and your drawings pile up into a blob. Forget *show* and the
screen stays blank.

## 🧩 The program
A circle that grows from the middle, then snaps back to small — a pulse:
```
start: size = 1
repeat forever:
    wipe screen
    move to the center (64, 32)
    draw a circle of  →  size
    show screen
    size = size + 2          ← grow it a little each frame
    if size > 30: size = 1   ← when it's big, reset to small
    wait 80 ms
```

The new idea here is a **variable** — `size` — a little box that *remembers* a
number between frames and changes a bit each loop. That's what makes the circle
*grow* instead of staying still.

## ▶️ Try it
Say: **"Flash the hello-screen program to my board."** Watch a circle pulse
outward from the center, over and over.

✅ **Check:** Pulsing circle? If you see a *solid blob*, the "wipe" step is
missing. If the screen is *blank*, the "show" step is missing.

## 🙌 Your turn (challenge)
1. **Pulse slower** — raise the wait from 80 to 200.
2. **Grow bigger** — change `size > 30` to `size > 50`. *(What happens at the
   screen's edge?)*
3. **Filled circle** — ask for a *solid* circle instead of an outline.

Ask your assistant: *"Make hello-screen a slow, big, filled circle."*

## 🔁 What just happened
- The screen has a **scratch pad**: **wipe → draw → show** every frame.
- A **variable** remembers a number between loops, so things can grow, move, or
  count.
- Same **repeat forever** loop as Lessons 1 & 2 — you keep reusing it.

You now have the exact recipe behind every game screen, score counter, and
moving graphic on the Tokymaker.

## ➡️ Next
**Lesson 4 — React to Touch** (`hello-touch`): so far the board has done its own
thing. Now *you* get to control it — by touching it.
