#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Render the ReplicantFM1 2.1 promo video (1080p, 30 fps): "Blood Rave Acid", Blade-style acid techno.

    python3 tools/gen_blade_v21_track.py
    sh host/build_host.sh && build/host/x0x_host build/promo21/blade21.x0x build/promo21
    ffmpeg -i build/promo21/promo_blade21.wav -af "highshelf=f=7000:g=2,volume=8.5dB,alimiter=limit=0.79:attack=5:release=60:level=disabled" build/promo21/promo21_final.wav
    python3 tools/render_promo_v21.py

The device screen in the middle is the firmware's own, shot every beat by the simulator (scr_BBBB.png).
The bar timeline matches tools/gen_blade_v21_track.py (135 BPM).
"""
import os
import subprocess
import time
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
BPM = 135
BAR = 240.0 / BPM
DIR = "build/promo21"
AUDIO = f"{DIR}/promo21_final.wav"
OUT = "build/replicant_fm1_v21_blood_rave_acid.mp4"

C_BG = (4, 8, 6)
C_GRID = (12, 30, 18)
C_CARD = (8, 20, 12)
C_BORDER = (24, 72, 36)
C_GREEN = (104, 210, 114)
C_LIME = (214, 255, 64)
C_WHITE = (242, 255, 245)
C_DIM = (60, 90, 66)
C_BLOOD = (210, 10, 24)
C_BLOOD_D = (90, 0, 8)
C_CYAN = (64, 220, 255)
C_AMBER = (255, 170, 40)
C_PINK = (255, 90, 110)

FONT = "assets/fonts/BarlowSemiCondensed-%s.ttf"


def font(w, s):
    return ImageFont.truetype(FONT % w, s)


F_HUGE, F_TITLE, F_SUB = font("Bold", 84), font("Bold", 54), font("Bold", 36)
F_CARD, F_BODY, F_MONO, F_PILL = font("Bold", 34), font("Medium", 28), font("SemiBold", 24), font("Bold", 21)

# (bar from, bar to, tag, title, subtitle, bullets, accent)
SCENES = [
    (0, 4, "BLOOD RAVE ACID", "REPLICANT FM-1 v2.1", "ACID TECHNO GROOVEBOX FIRMWARE FOR THE M-VAVE FM-1",
     [("303 alone in the dark", "Diode ladder, resonance at 110, filter opening live"),
      ("Played by the firmware", "Every sound in this video comes from the FM-1's own engines"),
      ("135 BPM // D minor", "Rolling 16ths, octave jumps, slides and accents")], C_LIME),
    (4, 8, "ENGINE 01", "TR-909 HARD KICK", "FOUR ON THE FLOOR • CLAP ON 2 & 4 • OFFBEAT OPEN HATS",
     [("Punch kick", "Tuned click, deep sub decay, pump keyed to the kick"),
      ("Sizzling hats", "16th closed hats, open hats on the offbeat"),
      ("Master pump", "The whole mix breathes with the 909")], C_AMBER),
    (8, 12, "NEW IN 2.1", "303 DRIVE REBUILT", "WATCH THE DRIVE KNOB: 40 TO 118 ON THE RAT, LIVE",
     [("RAT with a usable taper", "Volume after the drive, matched makeup gain"),
      ("No zipper, no clicks", "DRIVE and VOLUME glide over 10 ms as you turn them"),
      ("Your projects still sound the same", "Saved sets are migrated automatically")], C_LIME),
    (12, 16, "NEW IN 2.1", "LONG NOTES", "303 B HOLDS ITS NOTES ACROSS STEPS: LEN 2, 3, 4…",
     [("Hold a step, press a later one", "Or turn GATE through LEN 2, 3… and SLIDE"),
      ("Live recording, held keys", "A note lasts as long as you hold the key"),
      ("Legato slides", "Play over a held key and it slides — on the 303s and the SH-101")], C_CYAN),
    (16, 20, "NEW IN 2.1", "ROCK-SOLID TIMING", "THE ECHOES BUILD... THE SNARE ROLLS IN...",
     [("Steady delay on external clock", "USB MIDI jitter no longer bends the echoes"),
      ("Pattern switches on the tick", "Every part changes with the 909, never a tick late"),
      ("Taps that always land", "A quick tap on a step turns it off, even mid-save")], C_PINK),
    (20, 28, "THE DROP", "BLOOD RAVE", "909 • SH-101 • DUAL 303 • RAT DRIVE • PING-PONG DELAY • PUMP",
     [], C_BLOOD),
    (28, 99, "FREE // GPL-3.0", "REPLICANT FM-1 v2.1", "INSTALL FROM YOUR BROWSER IN ONE CLICK", [], C_LIME),
]

# the 303 A drive knob, as the track script turns it (for the gauge)
DRIVE = [(0, 40), (8, 40), (12, 118), (16, 118), (18, 70), (20, 120), (28, 120)]


def interp(tab, b):
    for (b0, v0), (b1, v1) in zip(tab, tab[1:]):
        if b0 <= b <= b1:
            return v0 + (v1 - v0) * (b - b0) / (b1 - b0) if b1 > b0 else v1
    return tab[-1][1]


def load(path, size=None, nearest=False):
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert("RGB")
    if size:
        im = im.resize(size, Image.Resampling.NEAREST if nearest else Image.Resampling.LANCZOS)
    return im


def main():
    with wave.open(AUDIO, "rb") as w:
        rate, n = w.getframerate(), w.getnframes()
        audio = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    dur = n / rate
    frames = int(dur * FPS)
    print(f"{AUDIO}: {dur:.1f} s -> {frames} frames")

    # the kick: energy under 120 Hz per frame, as an envelope
    hop = rate // FPS
    kick = np.zeros(frames)
    for f in range(frames):
        c = audio[f * hop: f * hop + 1024, 0]
        if len(c) == 1024:
            sp = np.abs(np.fft.rfft(c * np.hanning(1024)))
            kick[f] = sp[1:4].sum()
    kick /= max(1e-9, np.percentile(kick, 98))
    kick = np.clip(kick, 0, 1)

    SCR = 600
    screens = {}

    def screen(beat):
        beat = max(0, min(beat, 119))
        if beat not in screens:
            screens[beat] = load(f"{DIR}/scr_{beat:04d}.png", (SCR, SCR), nearest=True)
        return screens[beat]

    splash = load(f"{DIR}/shot_00_splash.png", (SCR, SCR), nearest=True)
    panel = load("build/panel.png", (900, 648))

    bg = Image.new("RGB", (W, H), C_BG)
    d = ImageDraw.Draw(bg)
    for x in range(0, W, 48):
        d.line([(x, 0), (x, H)], fill=C_GRID)
    for y in range(0, H, 48):
        d.line([(0, y), (W, y)], fill=C_GRID)
    scan = Image.new("L", (W, H), 0)
    ds = ImageDraw.Draw(scan)
    for y in range(0, H, 4):
        ds.line([(0, y), (W, y)], fill=38)
    black = Image.new("RGB", (W, H), (0, 0, 0))
    blood = Image.new("RGB", (W, H), C_BLOOD)

    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", AUDIO,
                             "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", OUT],
                            stdin=subprocess.PIPE)
    t0 = time.time()
    for f in range(frames):
        t = f / FPS
        b = t / BAR
        beat = int(t / (BAR / 4))
        k = kick[f]
        sc = next(s for s in SCENES if s[0] <= b < s[1])
        b0, b1, tag, title, sub, bullets, acc = sc
        drop = 20 <= b < 28
        breakdown = 16 <= b < 20

        fr = bg.copy()
        if drop and k > 0.55:                                    # blood strobe on the kick
            fr = Image.blend(fr, blood, min(0.4, (k - 0.55) * 1.1))
        elif breakdown:
            fr = Image.blend(fr, Image.new("RGB", (W, H), C_BLOOD_D), 0.25 + 0.2 * ((b - 16) / 4))
        dr = ImageDraw.Draw(fr)

        # header
        dr.rectangle([0, 0, W, 86], fill=(6, 14, 9))
        dr.line([(0, 86), (W, 86)], fill=C_BLOOD if drop else C_BORDER, width=2)
        on = (f // 15) % 2 == 0
        dr.ellipse([40, 34, 56, 50], fill=C_BLOOD if on else (70, 10, 12))
        dr.text((68, 42), "LIVE FROM THE FIRMWARE", font=F_MONO, fill=C_WHITE, anchor="lm")
        for x, txt, col in ((350, "135 BPM", C_LIME), (500, "BLOOD RAVE ACID", C_PINK)):
            wpx = dr.textlength(txt, font=F_PILL) + 30
            dr.rectangle([x, 24, x + wpx, 60], fill=C_CARD, outline=C_BORDER)
            dr.text((x + wpx / 2, 42), txt, font=F_PILL, fill=col, anchor="mm")
        dr.text((W // 2, 30), "REPLICANT FM-1  v2.1", font=F_SUB, fill=C_LIME, anchor="mm")
        dr.text((W // 2, 66), "SYNCED WITH FM1-X0X 1.3.1 • TESTED ON HARDWARE", font=F_PILL, fill=C_GREEN, anchor="mm")
        parts = [("909", C_AMBER, 4 <= b < 16 or 20 <= b < 28.6), ("101", C_PINK, 8 <= b < 16 or 20 <= b < 28),
                 ("303A", C_LIME, b < 28), ("303B", C_CYAN, 12 <= b < 28)]
        px = 1500
        for name, col, act in parts:
            dr.rectangle([px, 26, px + 80, 58], fill=(20, 40, 25) if act else (10, 18, 12),
                         outline=col if act else (30, 50, 35))
            dr.text((px + 40, 42), name, font=F_PILL, fill=col if act else (60, 80, 65), anchor="mm")
            px += 92

        if b < 28:
            # left: the live device screen
            sx, sy = 120, 170
            img = splash if b < 0.75 else screen(beat)
            glow = C_BLOOD if drop else acc
            dr.rectangle([sx - 14, sy - 14, sx + SCR + 14, sy + SCR + 14], fill=(0, 0, 0), outline=glow,
                         width=4 + int(6 * k) if drop else 4)
            if img:
                fr.paste(img, (sx, sy))
            dr.text((sx + SCR // 2, sy + SCR + 40), "THE FM-1'S OWN SCREEN, BEAT BY BEAT", font=F_PILL,
                    fill=C_DIM, anchor="mm")

            # right: the scene card
            cx, cy, cw = 830, 150, 970
            tag_w = dr.textlength(tag, font=F_PILL) + 34
            dr.rectangle([cx, cy, cx + tag_w, cy + 38], fill=acc)
            dr.text((cx + tag_w / 2, cy + 19), tag, font=F_PILL, fill=(0, 0, 0), anchor="mm")
            shake = int(6 * k) if drop else 0
            dr.text((cx + shake, cy + 60), title, font=F_HUGE, fill=C_WHITE if not drop or k < 0.7 else C_BLOOD)
            dr.text((cx, cy + 160), sub, font=F_MONO, fill=acc if acc != C_BLOOD else C_PINK)
            y = cy + 230
            # reveal one bullet per bar of the scene
            for i, (bt, bd) in enumerate(bullets):
                if b - b0 < i * 0.9:
                    break
                dr.rectangle([cx, y, cx + cw, y + 104], fill=C_CARD, outline=C_BORDER, width=2)
                dr.rectangle([cx, y, cx + 8, y + 104], fill=acc)
                dr.text((cx + 30, y + 20), bt, font=F_CARD, fill=C_LIME)
                dr.text((cx + 30, y + 62), bd, font=F_BODY, fill=C_GREEN)
                y += 124

            if 8 <= b < 12 or 16 <= b < 20:                     # the drive gauge
                v = interp(DRIVE, b)
                gx, gy, gw = cx, 760, cw
                dr.text((gx, gy - 8), f"303 A  DRIVE (RAT)  {int(round(v)):3d}", font=F_CARD, fill=C_WHITE)
                dr.rectangle([gx, gy + 40, gx + gw, gy + 70], fill=(10, 22, 14), outline=C_BORDER)
                dr.rectangle([gx, gy + 40, gx + int(gw * v / 127), gy + 70], fill=C_LIME if v < 100 else C_PINK)
            if drop:
                lines = ["ALL ENGINES FIRING", "100% STANDALONE ON A $40 M-VAVE FM-1"]
                dr.text((cx, 470), lines[0], font=F_TITLE, fill=C_LIME)
                dr.text((cx, 540), lines[1], font=F_SUB, fill=C_WHITE)
                for i, (txt, col) in enumerate((("TR-909", C_AMBER), ("SH-101", C_PINK), ("303 A + RAT", C_LIME),
                                                ("303 B", C_CYAN), ("PING-PONG", C_GREEN), ("PUMP", C_BLOOD))):
                    x0 = cx + (i % 3) * 320
                    y0 = 620 + (i // 3) * 70
                    lit = (beat + i) % 6 == 0 and k > 0.4
                    dr.rectangle([x0, y0, x0 + 300, y0 + 56], fill=col if lit else C_CARD, outline=col, width=2)
                    dr.text((x0 + 150, y0 + 28), txt, font=F_CARD, fill=(0, 0, 0) if lit else col, anchor="mm")
        else:
            # outro
            dr.text((W // 2, 150), "REPLICANT FM-1  v2.1", font=F_HUGE, fill=C_LIME, anchor="mm")
            dr.text((W // 2, 220), "FREE & OPEN SOURCE // GPL-3.0 // BUILT ON FELUCCA + FM1-X0X", font=F_SUB,
                    fill=C_WHITE, anchor="mm")
            if panel:
                fr.paste(panel.crop((0, 60, 900, 460)), (W // 2 - 450, 270))
                dr.rectangle([W // 2 - 452, 268, W // 2 + 452, 672], outline=C_LIME, width=3)
            ux, uy = W // 2 - 520, 700
            dr.rectangle([ux, uy, ux + 1040, uy + 96], fill=(14, 38, 20), outline=C_LIME, width=3)
            dr.text((W // 2, uy + 48), "danimanx.github.io/ReplicantFM1", font=F_TITLE, fill=C_LIME, anchor="mm")
            pills = ["303 DRIVE REBUILT", "LONG NOTES", "HELD-KEY REC", "STEADY EXT CLOCK", "NEW FM-1 SCREENS",
                     "RESCUE TOOL"]
            x = W // 2 - (len(pills) * 250 - 20) // 2
            for p in pills:
                dr.rectangle([x, 820, x + 230, 862], fill=C_CARD, outline=C_BORDER)
                dr.text((x + 115, 841), p, font=F_PILL, fill=C_GREEN, anchor="mm")
                x += 250

        # bottom dock: scope, VU, spectrum
        dr.rectangle([40, 890, W - 40, 1056], fill=(6, 14, 9), outline=C_BLOOD if drop else C_BORDER, width=2)
        si = int(t * rate)
        seg = audio[si: si + 1024]
        if len(seg) < 1024:
            seg = np.zeros((1024, 2), dtype=np.float32)
        ox, oy, ow, oh = 60, 905, 600, 136
        dr.rectangle([ox, oy, ox + ow, oy + oh], fill=(3, 8, 5), outline=C_BORDER)
        pts = [(ox + i, oy + oh // 2 - int(seg[i * 512 // ow, 0] * (oh // 2 - 4))) for i in range(ow)]
        dr.line(pts, fill=C_BLOOD if drop and k > 0.6 else C_LIME, width=2)
        dr.text((ox + 10, oy + 8), "OSCILLOSCOPE", font=F_PILL, fill=C_GREEN)
        vx, vy = 690, 905
        dr.rectangle([vx, vy, vx + 260, vy + oh], fill=(3, 8, 5), outline=C_BORDER)
        dr.text((vx + 10, vy + 8), "STEREO VU", font=F_PILL, fill=C_GREEN)
        for j, yb in enumerate((vy + 50, vy + 90)):
            pk = float(np.abs(seg[:, j]).max())
            pk = max(0.0, 1.0 + 20.0 * np.log10(pk + 1e-6) / 30.0)   # -30..0 dBFS
            dr.rectangle([vx + 30, yb, vx + 240, yb + 22], fill=(12, 28, 16), outline=C_BORDER)
            dr.rectangle([vx + 30, yb, vx + 30 + int(210 * min(1.0, pk)), yb + 22],
                         fill=C_LIME if pk < 0.95 else C_BLOOD)
            dr.text((vx + 20, yb + 11), "LR"[j], font=F_PILL, fill=C_WHITE, anchor="rm")
        spx, spy, spw = 980, 905, 900
        dr.rectangle([spx, spy, spx + spw, spy + oh], fill=(3, 8, 5), outline=C_BORDER)
        dr.text((spx + 10, spy + 8), "SPECTRUM", font=F_PILL, fill=C_GREEN)
        mag = np.abs(np.fft.rfft(seg[:, 0] * np.hanning(1024)))
        for i in range(32):
            lo = int(2 * 1.16 ** i)
            hi = max(lo + 1, int(2 * 1.16 ** (i + 1)))
            v = min(1.0, float(np.mean(mag[lo:hi])) / 30.0) if lo < len(mag) else 0.0
            x0 = spx + 20 + i * 27
            hgt = int(v * 90)
            col = C_BLOOD if drop and i < 5 and v > 0.7 else (C_LIME if v > 0.6 else C_GREEN)
            dr.rectangle([x0, spy + oh - 10 - hgt, x0 + 20, spy + oh - 10], fill=col)

        fr = Image.composite(black, fr, scan)                   # CRT scanlines
        if t < 0.6:                                             # fade in / out
            fr = Image.blend(black, fr, t / 0.6)
        elif t > dur - 1.0:
            fr = Image.blend(black, fr, max(0.0, (dur - t) / 1.0))
        proc.stdin.write(fr.tobytes())
        if f % 150 == 0:
            print(f"frame {f}/{frames} ({t:.1f}s) {f / max(1e-6, time.time() - t0):.1f} fps", flush=True)
    proc.stdin.close()
    proc.wait()
    print(f"{OUT} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
