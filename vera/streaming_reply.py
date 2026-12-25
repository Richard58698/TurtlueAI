"""Animated chat bubbles: the reply opens from a small "Думаю" pill and streams in word by word.

A Tkinter rebuild of "Streaming Reply" (designbookmark.com/motion/streaming-reply), same springs.
Preview: python streaming_reply.py
"""
import ctypes
import math
import time
import tkinter as tk
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageTk

from design import CANVAS as BG, CARD, DARK, ERROR, INK, MUTED, ON_DARK, ROUND_LG, SANS, font

# (stiffness, damping) as in the original
ENTER, THREAD, SIZE, THINK, WORD = (300, 22), (260, 30), (260, 26), (300, 30), (340, 26)
WORD_GAP = 0.07  # seconds between words
SHINE = 1.4  # seconds per sweep of light over "Думаю"
PAD_X, PAD_Y, LINE, GAP, RADIUS, PILL = 16, 9, 25, 12, ROUND_LG, 43
COLUMN = 640


def motion_reduced():
    on = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)  # Windows "Animation effects"
    return not on.value


class Spring:
    def __init__(self, x, tension, target=None):
        self.x, self.v, self.t = x, 0.0, x if target is None else target
        self.k, self.c = tension
        if motion_reduced():
            self.c = 2 * math.sqrt(self.k)

    def step(self, dt):
        self.v += (-self.k * (self.x - self.t) - self.c * self.v) * dt
        self.x += self.v * dt

    @property
    def moving(self):
        return abs(self.x - self.t) > 0.002 or abs(self.v) > 0.01


def clamp(v):
    return max(0.0, min(1.0, v))


def mix(a, b, t):
    """Color between a and b: Tk has no transparency, so fades blend into what is behind."""
    t = clamp(t)
    return "#" + "".join(f"{round(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02x}" for i in (1, 3, 5))


class Bubble:
    def __init__(self, view, kind):
        self.view, self.kind = view, kind
        self.fill, self.ink = {"me": (DARK, ON_DARK), "vera": (CARD, INK), "note": (BG, ERROR)}[kind]
        self.enter = Spring(0, ENTER, 1)
        self.words, self.items = [], []  # word: [text, spring, item, x, y, width]
        self.queue, self.wait = [], 0.0
        self.thinking, self.letters = kind == "vera", []
        self.think = Spring(1, THINK)
        self.shape = [view.create_rectangle(0, 0, 0, 0, width=0, fill=BG) for _ in range(2)]
        self.corners = [view.create_image(0, 0, anchor="nw") for _ in range(4)]
        self.items += self.shape + self.corners
        if self.thinking:
            for ch in "Думаю":
                self.letters.append(view.create_text(0, 0, text=ch, anchor="nw", font=view.font))
            self.items += self.letters
        self.w = Spring(view.font.measure("Думаю") + 2 * PAD_X * view.k, SIZE)
        self.h = Spring(PILL * view.k, SIZE)

    def add(self, text, at_once=False):
        for word in text.split():
            item = self.view.create_text(0, 0, text=word, anchor="nw", font=self.view.font, fill=self.fill, state="hidden")
            self.items.append(item)
            entry = [word, Spring(1 if at_once else 0, WORD), item, 0, 0, self.view.font.measure(word)]
            self.words.append(entry)
            if not at_once:
                self.queue.append(entry)
        self.wrap()
        if at_once:
            self.w.x = self.w.t = self.widest + 2 * PAD_X * self.view.k
            self.h.x = self.h.t = self.words[-1][4] + (LINE + PAD_Y) * self.view.k if self.words else self.h.t

    def wrap(self):
        k, space = self.view.k, self.view.font.measure(" ")
        limit = self.view.full(self.kind) - 2 * PAD_X * k
        x, y, self.widest = 0, PAD_Y * k, 0
        for w in self.words:
            if x and x + w[5] > limit:
                x, y = 0, y + LINE * k
            w[3], w[4] = x, y
            x += w[5] + space
            self.widest = max(self.widest, x - space)

    def resize(self):
        self.wrap()
        shown = [w for w in self.words if w not in self.queue]
        if shown:
            self.w.t = self.view.full(self.kind) if self.kind == "vera" else self.widest + 2 * PAD_X * self.view.k
            self.h.t = shown[-1][4] + (LINE + PAD_Y) * self.view.k

    def tick(self, dt):
        if self.queue:
            self.think.t = 0
            self.w.t = self.view.full(self.kind)
            self.wait -= dt
            while self.queue and self.wait <= 0:
                word = self.queue.pop(0)
                word[1].t = 1
                self.h.t = word[4] + (LINE + PAD_Y) * self.view.k
                self.wait += WORD_GAP
        else:
            self.wait = max(0.0, self.wait - dt)
        for s in self.springs():
            for _ in range(4):
                s.step(dt / 4)

    def springs(self):
        return [self.enter, self.w, self.h, self.think] + [w[1] for w in self.words]

    @property
    def moving(self):
        return bool(self.queue) or (self.thinking and self.think.x > 0.01) or any(s.moving for s in self.springs())

    def draw(self, top, alpha):
        v, k = self.view, self.view.k
        shown = clamp(self.enter.x) * alpha
        width, height = self.w.x, self.h.x
        left = v.winfo_width() - v.margin - width if self.kind == "me" else v.margin
        top += (1 - self.enter.x) * 14 * k
        scale = 0.92 + 0.08 * self.enter.x if self.kind == "me" else 1
        cx, cy = left + width / 2, top + height / 2
        x0, x1 = cx - width / 2 * scale, cx + width / 2 * scale
        y0, y1 = cy - height / 2 * scale, cy + height / 2 * scale
        x0, y0, x1, y1 = round(x0), round(y0), round(x1), round(y1)
        r = int(min(RADIUS * k, (x1 - x0) / 2, (y1 - y0) / 2))
        fill = mix(BG, self.fill, round(shown * 24) / 24)  # few steps, so corner images can be reused
        for item, box in zip(self.shape, ((x0 + r, y0, x1 - r, y1), (x0, y0 + r, x1, y1 - r))):
            v.coords(item, *box)
            v.itemconfig(item, fill=fill)
        spots = ((x0, y0), (x1 - r, y0), (x0, y1 - r), (x1 - r, y1 - r))
        for item, spot, image in zip(self.corners, spots, v.corner_images(r, fill)):
            v.coords(item, *spot)
            v.itemconfig(item, image=image)

        if self.thinking:
            x, total = left + PAD_X * k, v.font.measure("Думаю")
            sweep = (time.monotonic() / SHINE % 1) * 2 - 0.5  # light travels across the word
            for item, ch in zip(self.letters, "Думаю"):
                pos = (x - left - PAD_X * k) / total
                shade = mix(MUTED, INK, 1 - abs(pos - sweep) / 0.35)
                v.coords(item, x, top + PAD_Y * k)
                v.itemconfig(item, fill=mix(fill, shade, self.think.x * shown), state="normal" if self.think.x > 0.01 else "hidden")
                x += v.font.measure(ch)
        for _, s, item, wx, wy, ww in self.words:
            # the bubble clips words it has not grown around yet
            room = clamp((height - wy) / (LINE * k)) * clamp((width - PAD_X * k - wx) / max(ww, 1))
            a = clamp(s.x) * room * shown
            v.coords(item, left + PAD_X * k + wx, top + wy + (1 - s.x) * 6 * k)
            v.itemconfig(item, fill=mix(fill, self.ink, a), state="normal" if a > 0.01 else "hidden")


class ChatView(tk.Canvas):
    """me(text), think(), say(text) as sentences arrive, note(text), clear(). Right click copies a message."""

    def __init__(self, parent, k=1.0):
        super().__init__(parent, bg=BG, highlightthickness=0, yscrollincrement=1)
        self.k, self.margin = k, 16 * k
        self.font = tkfont.Font(font=font(SANS, 16, k))
        self.bubbles, self.reply, self.running = [], None, False
        self.corner_cache = {}
        self.thread = Spring(1, THREAD)
        self.bind("<Configure>", lambda _: self.resized())
        self.bind("<MouseWheel>", lambda e: self.yview_scroll(int(-e.delta / 2), "units"))
        self.bind("<Button-3>", self.copy)

    def corner_images(self, r, fill):
        """Four smooth quarter circles: Tk itself draws round shapes with jagged edges."""
        if (r, fill) not in self.corner_cache:
            big = Image.new("RGB", (r * 16, r * 16), BG)
            ImageDraw.Draw(big).ellipse((0, 0, r * 16 - 1, r * 16 - 1), fill=fill)
            disc = big.resize((r * 2, r * 2), Image.LANCZOS)
            boxes = ((0, 0, r, r), (r, 0, 2 * r, r), (0, r, r, 2 * r), (r, r, 2 * r, 2 * r))
            self.corner_cache[r, fill] = [ImageTk.PhotoImage(disc.crop(b)) for b in boxes]
        return self.corner_cache[r, fill]

    def full(self, kind):
        return max(80, (self.winfo_width() - 2 * self.margin) * (0.85 if kind == "me" else 0.9))

    def push(self, kind, text=""):
        if self.thread.t == 0:
            self.wipe()
        b = Bubble(self, kind)
        self.bubbles.append(b)
        if text:
            b.add(text, at_once=True)
        self.kick()
        return b

    def me(self, text):
        self.reply = None
        self.push("me", text)

    def note(self, text):
        self.reply = None
        self.push("note", text)

    def think(self):
        self.reply = self.push("vera")

    def say(self, text):
        if self.reply is None:
            self.think()
        self.reply.add(text)
        self.kick()

    def end(self):
        """The answer is over; drop the "Думаю" pill if nothing was said."""
        if self.reply is not None and not self.reply.words:
            for item in self.reply.items:
                self.delete(item)
            self.bubbles.remove(self.reply)
            self.kick()
        self.reply = None

    def clear(self):
        self.thread.t = 0
        self.kick()

    def wipe(self):
        self.delete("all")
        self.bubbles, self.reply, self.thread = [], None, Spring(1, THREAD)

    def copy(self, event):
        y = self.canvasy(event.y)
        for b in self.bubbles:
            if b.top <= y <= b.top + b.h.x:
                self.clipboard_clear()
                self.clipboard_append(" ".join(w[0] for w in b.words))

    def resized(self):
        # keep a readable column in the middle of a wide window
        self.margin = max(16 * self.k, (self.winfo_width() - COLUMN * self.k) / 2)
        for b in self.bubbles:
            b.resize()
        self.kick()

    def kick(self):
        if not self.running:
            self.running, self.last = True, time.perf_counter()
            self.frame()

    def frame(self):
        now = time.perf_counter()
        dt, self.last = min(now - self.last, 1 / 30), now
        self.thread.step(dt)
        if self.thread.t == 0 and self.thread.x < 0.01:
            self.wipe()
        y = 8 * self.k
        for b in self.bubbles:
            if b.moving:
                b.tick(dt)
            b.top = y
            b.draw(y, clamp(self.thread.x))
            y += b.h.x + GAP * self.k
        follow = self.yview()[1] > 0.97 or any(b.moving for b in self.bubbles[-2:])
        self.config(scrollregion=(0, 0, self.winfo_width(), max(y, self.winfo_height())))
        if follow:
            self.yview_moveto(1)
        self.running = self.thread.moving or any(b.moving for b in self.bubbles)
        if self.running:
            self.after(12, self.frame)


DEMO = [
    ("К какой категории отнести чек с заправки?",
     "Это «Топливо». Если в чеке есть и другие покупки, пришлите его, и я разделю позиции."),
    ("Оплати счёт поставщика",
     "Платежи я не отправляю, это остаётся за вами. Могу подготовить реквизиты и сумму. Подготовить?"),
]


def preview():
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    root = tk.Tk()
    k = root.winfo_fpixels("1i") / 96
    root.title("Тортилла: просмотр анимации ответа")
    root.configure(bg=BG)
    root.geometry(f"{int(460 * k)}x{int(420 * k)}")
    view = ChatView(root, k)
    view.pack(fill="both", expand=True, pady=int(12 * k))

    def turn(n=0):
        q, a = DEMO[n % len(DEMO)]
        root.after(150, lambda: view.me(q))
        root.after(750, view.think)
        root.after(2100, lambda: view.say(a))
        done = 2100 + int(len(a.split()) * WORD_GAP * 1000) + 2800
        root.after(done, view.clear)
        root.after(done + 600, lambda: turn(n + 1))

    turn()
    return root, view


if __name__ == "__main__":
    preview()[0].mainloop()
