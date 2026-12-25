"""Vera's living sphere of dots. It breathes at rest and ripples when she listens, thinks or speaks.

Preview: python orb.py   (cycles through all states)
"""
import math
import time
import tkinter as tk

import numpy as np
from PIL import Image, ImageTk

import design

BG = design.rgb(design.DARK)
WHITE, GREY = design.rgb(design.ON_DARK), design.rgb(design.ON_DARK_SOFT)
TEAL, AMBER, RED = design.rgb(design.TEAL), design.rgb(design.AMBER), design.rgb(design.ERROR)
# state: (depth of the waves, speed of the waves, turns per second, color)
STATES = {
    "loading": (0.05, 0.5, 0.05, GREY),
    "idle": (0.10, 0.6, 0.03, WHITE),
    "listening": (0.13, 1.5, 0.05, TEAL),
    "thinking": (0.09, 1.2, 0.22, WHITE),
    "speaking": (0.17, 1.9, 0.06, AMBER),
    "error": (0.02, 0.2, 0.0, RED),
}
DOTS = 1300


class Orb(tk.Canvas):
    def __init__(self, parent, size=230, fps=30):
        super().__init__(parent, width=size, height=size, bg="#%02x%02x%02x" % BG, highlightthickness=0)
        self.size, self.delay = size, int(1000 / fps)
        self.state, self.level = "idle", 0.0  # level 0..1: loudness, makes the waves deeper
        n = np.arange(DOTS) + 0.5
        phi, theta = np.arccos(1 - 2 * n / DOTS), math.pi * (1 + 5 ** 0.5) * n
        self.points = np.stack([np.cos(theta) * np.sin(phi), np.cos(phi), np.sin(theta) * np.sin(phi)], 1)
        self.now = np.array([*STATES["idle"][:3], *STATES["idle"][3]], float)
        self.phase, self.angle, self.loud, self.last = 0.0, 0.0, 0.0, time.perf_counter()
        oy, ox = np.mgrid[-3:4, -3:4]
        self.ox, self.oy = ox.ravel(), oy.ravel()
        self.photo = ImageTk.PhotoImage("RGB", (size, size))
        self.create_image(0, 0, image=self.photo, anchor="nw")
        self.tick()

    def tick(self):
        t = time.perf_counter()
        dt, self.last = min(t - self.last, 0.1), t
        wave, speed, turn, color = STATES[self.state]
        self.now += (np.array([wave, speed, turn, *color]) - self.now) * (1 - math.exp(-dt * 5))
        self.loud += (self.level - self.loud) * (1 - math.exp(-dt * 12))
        self.phase += self.now[1] * dt
        self.angle += self.now[2] * dt * 2 * math.pi
        if self.winfo_viewable():  # nothing to draw while minimized
            self.photo.paste(Image.fromarray(self.render()))
        calm = self.state in ("idle", "loading", "error")  # slow waves look the same at half the pictures and warm the laptop less
        self.after(self.delay * 2 if calm else self.delay, self.tick)

    def render(self):
        p, f, size = self.points, self.phase, self.size
        # slow overlapping waves push the surface in and out
        bump = (np.sin(2.1 * p[:, 0] + 1.3 * f) + np.sin(2.6 * p[:, 1] - 1.1 * f + 1.7 * p[:, 2])
                + 0.6 * np.sin(4.2 * p[:, 2] + 1.9 * f + 2 * p[:, 0])) / 2.6
        q = p * (1 + (self.now[0] + 0.16 * self.loud) * bump)[:, None]
        ca, sa, cb, sb = math.cos(self.angle), math.sin(self.angle), math.cos(0.45), math.sin(0.45)
        x, z = q[:, 0] * ca + q[:, 2] * sa, q[:, 2] * ca - q[:, 0] * sa
        y, z = q[:, 1] * cb - z * sb, q[:, 1] * sb + z * cb
        near = np.clip((z + 1) / 2, 0, 1)
        zoom = size * 0.37 * (1 + 0.10 * z)
        px, py = size / 2 + x * zoom, size / 2 + y * zoom
        # near dots are small and crisp, far ones are dim and soft
        blur = (0.62 + 0.75 * (1 - near)) * size / 230
        bright = (0.10 + 0.90 * near ** 2.2)
        ix, iy = np.floor(px).astype(int), np.floor(py).astype(int)
        gx, gy = ix[:, None] + self.ox, iy[:, None] + self.oy
        d2 = (gx + 0.5 - px[:, None]) ** 2 + (gy + 0.5 - py[:, None]) ** 2
        glow = bright[:, None] * np.exp(-d2 / (2 * blur[:, None] ** 2))
        ok = (gx >= 0) & (gx < size) & (gy >= 0) & (gy < size)
        light = np.bincount((gy[ok] * size + gx[ok]), glow[ok], size * size).reshape(size, size, 1)
        light = np.clip(light, 0, 1)
        return (np.array(BG) * (1 - light) + self.now[3:] * light).astype(np.uint8)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Тортилла: сфера")
    root.configure(bg=design.DARK)
    orb = Orb(root, 360)
    orb.pack(padx=40, pady=(30, 0))
    name = tk.Label(root, bg=design.DARK, fg=design.ON_DARK_SOFT, font=("Segoe UI", 12))
    name.pack(pady=20)
    names = {"idle": "Ждёт", "listening": "Слушает", "thinking": "Думает", "speaking": "Говорит"}

    def cycle(n=0):
        orb.state = list(names)[n % 4]
        name.config(text=names[orb.state])
        root.after(4000, lambda: cycle(n + 1))

    def loud():  # pretend loudness for the preview
        busy = orb.state in ("listening", "speaking")
        orb.level = abs(math.sin(time.time() * 7) * math.sin(time.time() * 2.3)) if busy else 0
        root.after(50, loud)

    cycle()
    loud()
    root.mainloop()
