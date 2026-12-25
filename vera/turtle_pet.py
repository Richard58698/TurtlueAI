"""Pixel turtle living on the edge of the input field. At rest she plays or acts out little stories (turtle_stories.py);
while Tortilla works she shows what with.

Preview: python turtle_pet.py
Everything is measured in turtle pixels; x grows to the right, height is counted from the floor up.
"""
import math
import random
import time
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageTk

import turtle_stories
from design import CANVAS as BG, MUTED
from turtle_stories import STORIES

POSES = ("stand", "happy", "talk", "blink", "peek", "sleep")
W, H = 46, 41  # her width and the height of the strip
NAP = 180  # seconds without anything to do before she falls asleep
PAUSE = (1.5, 5)  # rest between two games, seconds
STORY = 0.4  # how often she acts out a story instead of a short game: 0 never, 1 always
STAGE = 100  # a story needs that much room to walk
TICK = 50  # milliseconds

COLORS = {"d": "#1f1a38", "g": "#5fd19a", "G": "#2f8f6d", "p": "#a585f0", "P": "#5b3ea6", "o": "#e8a55a", "c": "#cc785c", "r": "#ff9bb0",
          "R": "#d94f70", "w": "#ffffff", "k": "#8e8b82", "y": "#f2c84b", "b": "#5db8a6", **turtle_stories.COLORS}
THINGS = {
    "leaf3": ("....GG.", "..GggG.", ".GggGg.", "GggGgG.", "GgGgG..", ".GGG...", "G......"),
    "leaf2": (".......", "..Gg...", ".GggG..", "GggGg..", "GgGgG..", ".GGG...", "G......"),
    "leaf1": (".......", ".......", ".......", "Gg.....", "GgG....", ".GG....", "G......"),
    "fly1": ("cc.....cc", "cooc.cooc", "coyodoyoc", ".coodooc.", "..ccdcc..", ".co.d.oc.", ".c.....c."),
    "fly2": ("..c...c..", "..cc.cc..", "..codoc..", "..codoc..", "...cdc...", "..cc.cc..", "........."),
    "note": ("..PPPP", "..P..P", "..P..P", "PPP.PP", "PP..P."),
    "heart": (".RR.RR.", "RrRRRRR", "RRRRRRR", ".RRRRR.", "..RRR..", "...R..."),
    "star": ("...y...", "...y...", "yyyyyyy", ".yyyyy.", "..yyy..", ".yy.yy."),
    "lens": (".ddd...", "dwwwd..", "dwwwd..", "dwwwd..", ".dddd..", ".....d.", "......d"),
    "paper": ("ddddd.", "dwwwdd", "dkkwwd", "dwwwwd", "dkkkwd", "dwwwwd", "dddddd"),
    "mail": ("ddddddddd", "ddwwwwwdd", "dwdwwwdwd", "dwwdddwwd", "dwwwwwwwd", "ddddddddd"),
    "dots1": ("kk.......",), "dots2": ("kk..kk...",), "dots3": ("kk..kk..kk",),
    "wow": ("cc", "cc", "cc", "..", "cc"),
    **turtle_stories.THINGS,
}
TASKS = (("Ищу", "lens"), ("Узнаю", "lens"), ("Читаю", "paper"), ("Смотрю", "lens"), ("Пишу", "mail"), ("Исправляю", "mail"),
         ("Отправляю", "mail"), ("Шаг", "paper"), ("Составляю", "paper"), ("Расставляю", "paper"))


def thing_image(name):
    rows = THINGS[name]
    image = Image.new("RGBA", (max(map(len, rows)), len(rows)))
    for y, row in enumerate(rows):
        for x, letter in enumerate(row):
            if letter != ".":
                image.putpixel((x, y), tuple(int(COLORS[letter][i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    return image


class Life:
    """What she does, without any drawing. step(now) -> (pose, side, x, lift, [(thing, x, height), ...])"""

    def __init__(self, seed=None):
        self.dice = random.Random(seed)
        self.x, self.side, self.far = 4.0, 1, 200.0  # far: the last x where she still fits
        self.state, self.level, self.task = "idle", 0.0, ""
        self.since = self.busy_until = 0.0
        self.act, self.last, self.next_at, self.blink = None, "", None, 0.0
        self.bag, self.telling = [], False  # stories still to come; is one going on
        self.visitor = None  # x of the mouse or of the typed text, if it is near

    # ---------- small helpers ----------
    @property
    def nose(self):
        return self.x + (W if self.side == 1 else 0)

    def head(self, width=7):
        return self.x + (34 if self.side == 1 else 12) - width / 2

    def toward(self, goal, speed):
        """One step. True when there."""
        goal = max(0, min(self.far, goal))
        if abs(goal - self.x) <= speed:
            self.x = goal
            return True
        self.side = 1 if goal > self.x else -1
        self.x += self.side * speed
        return False

    def legs(self, n, every=4):
        return "talk" if n // every % 2 else "stand"

    # ---------- games: each yields (pose, lift, things) 20 times a second ----------
    def walk(self, speed=0.9, goal=None):
        goal = self.dice.uniform(0, self.far) if goal is None else goal
        n = 0
        while not self.toward(goal, speed):
            n += 1
            yield self.legs(n, 4 if speed < 1.5 else 2), 0, []

    def run(self):
        for goal in (self.far if self.x < self.far / 2 else 0, self.dice.uniform(0, self.far)):
            yield from self.walk(2.6, goal)
        yield from self.cheer(12)

    def hop(self):
        self.side = 1 if self.x < self.far / 2 else -1
        for _ in range(self.dice.randint(3, 5)):
            for n in range(12):
                self.x = max(0, min(self.far, self.x + self.side * 1.2))
                yield "happy", round(8 * math.sin(math.pi * n / 11)), []
            for _ in range(2):
                yield "stand", 0, []

    def cheer(self, ticks=24, thing="star"):
        for n in range(ticks):
            yield "happy", 2 if n // 3 % 2 else 0, [(thing, self.head() - 10 + 20 * (n // 6 % 2), 32 + n % 6)] if thing else []

    def eat(self):
        front = self.nose + self.side * 14
        if not 0 <= front <= self.far + W:
            self.side = -self.side
            front = self.nose + self.side * 14
        place = front - (0 if self.side == 1 else 7)
        for n in range(16):  # the leaf falls from above
            yield "stand", 0, [("leaf3", place + 2 * math.sin(n / 2), max(0, 30 - 2 * n))]
        goal = self.x + self.side * 11
        n = 0
        while not self.toward(goal, 0.9):
            n += 1
            yield self.legs(n), 0, [("leaf3", place, 0)]
        for size in ("leaf3", "leaf2", "leaf1"):
            for n in range(12):
                yield "talk" if n // 3 % 2 else "blink", 0, [(size, place, 0)]
        yield from self.cheer(18, "heart")

    def butterfly(self):
        fly = 0.0 if self.x > self.far / 2 else self.far + W
        t = self.dice.uniform(0, 6)
        for n in range(170):
            aim = (self.far + W) * (0.5 + 0.45 * math.sin(t + n / 34))
            fly += (aim - fly) * 0.06
            height = 31 + 3 * math.sin(n / 5)
            shown = [("fly1" if n // 3 % 2 else "fly2", fly - 4, height)]
            near = abs(self.x + W / 2 - fly) < 16
            if near and n % 40 < 12:
                yield "happy", round(6 * math.sin(math.pi * (n % 40) / 11)), shown
            else:
                still = self.toward(fly - W / 2, 1.7)
                yield "stand" if still else self.legs(n, 2), 0, shown
        for n in range(24):  # it flies away
            fly += 3
            yield "stand", 0, [("fly1" if n // 3 % 2 else "fly2", fly - 4, 31 + n)]

    def slide(self):
        """Hides in the shell and slides from edge to edge like on ice."""
        for _ in range(10):
            yield "peek", 0, []
        speed, way = 4.2, 1 if self.x < self.far / 2 else -1
        n = 0
        while speed > 0.3:
            self.x += way * speed
            if not 0 <= self.x <= self.far:
                self.x, way = max(0, min(self.far, self.x)), -way
            n += 1
            self.side = 1 if n // 3 % 2 else -1
            speed *= 0.975
            yield "peek", 0, []
        for _ in range(10):
            yield "peek", 0, []
        yield from self.cheer(14, None)

    def dance(self):
        for n in range(80):
            self.side = 1 if n // 10 % 2 else -1
            things = [("note", self.x + 4 + 26 * k + 3 * math.sin(n / 4 + k), 28 + (n + 6 * k) % 12) for k in (0, 1)]
            yield "happy" if n // 5 % 2 else "talk", 2 if n // 5 % 2 else 0, things

    def look_round(self):
        for side in (-1, 1, -1, 1):
            self.side = side
            for _ in range(self.dice.randint(7, 14)):
                yield "stand", 0, []

    def startle(self):
        for n in range(8):
            yield "stand", 3 if n < 4 else 0, [("wow", self.head(2), 33)]
        for _ in range(16):
            yield "peek", 0, []

    def petted(self):
        for n in range(36):
            yield "happy", 0, [("heart", self.head() - 8 + 5 * math.sin(n / 4), 27 + n // 3), ("heart", self.head() + 6, 25 + (n + 8) % 14)]

    def follow(self):
        """Goes to the mouse or to the place where the user is typing."""
        n = 0
        while self.visitor is not None and n < 400:
            n += 1
            there = self.toward(self.visitor - W / 2, 1.8)
            yield ("happy" if n // 12 % 3 == 0 else "stand") if there else self.legs(n, 2), 0, []

    def story(self, name):
        """Acts out a story, half of the time mirrored. The stage has its own x, always told from left to right."""
        far, mirrored = self.far, self.dice.random() < 0.5
        scene = turtle_stories.Scene(far - self.x if mirrored else self.x, far, self.dice)
        for pose, lift in STORIES[name][1](scene):
            if self.far != far:  # the window has changed its size
                return
            things = list(scene.things.values())
            if mirrored:
                things = [(thing + "<", far + W - x - max(map(len, THINGS[thing])), h) for thing, x, h in things]
            self.x, self.side = (far - scene.x, -scene.side) if mirrored else (scene.x, scene.side)
            yield pose, round(lift), things

    def next_story(self):
        """Each story once, in a mixed order, then again."""
        today = time.localtime()
        self.bag = [name for name in self.bag if STORIES[name][2](today)]
        if not self.bag:
            self.bag = [name for name in STORIES if STORIES[name][2](today)]
            self.dice.shuffle(self.bag)
        return self.bag.pop()

    def show_story(self, name):
        self.last, self.telling, self.act = name, True, self.story(name)

    GAMES = (("walk", 4), ("butterfly", 3), ("eat", 2), ("run", 2), ("hop", 2), ("slide", 2), ("dance", 1), ("look_round", 1))

    # ---------- the course of life ----------
    def touch(self, now):
        """The user has done something with her or with the program."""
        self.since = now

    def set(self, state, now):
        if state != self.state:
            self.telling = False
            asleep = self.state == "idle" and now - self.since > NAP
            was, self.state, self.since = self.state, state, now
            self.act = self.cheer() if was == "speaking" and state == "idle" else self.startle() if asleep and state != "idle" else None

    def step(self, now):
        self.x = max(0, min(self.far, self.x))
        if self.next_at is None:
            self.next_at, self.blink = now + 1, now + 2
        if self.act is not None:
            try:
                pose, lift, things = next(self.act)
                return pose, self.side, self.x, lift, things
            except StopIteration:
                self.act, self.telling, self.next_at = None, False, now + self.dice.uniform(*PAUSE)
        pose, lift, things = getattr(self, "is_" + self.state, self.is_idle)(now, int((now - self.since) * 1000 / TICK))
        return pose, self.side, self.x, lift, things

    def is_loading(self, now, n):
        return "peek", 0, [(f"dots{n // 8 % 3 + 1}", self.head(9), 27)]

    def is_error(self, now, n):
        return "peek", 0, [("wow", self.head(2), 27)] if n // 10 % 2 else []

    def is_listening(self, now, n):
        return "stand", 2 if self.level > 0.45 else 1 if self.level > 0.2 else 0, []

    def is_speaking(self, now, n):
        return ("talk" if self.level > 0.25 and n // 3 % 2 else "stand"), 0, []

    def is_thinking(self, now, n):
        thing = next((t for word, t in TASKS if self.task.startswith(word)), None)
        if thing:  # hurries to and fro with what she is working on
            if self.toward(self.far if self.side == 1 else 0, 1.5):
                self.side = -self.side
            return self.legs(n, 2), 0, [(thing, self.head(7), 31 + (n // 4 % 2))]
        return "blink", n // 8 % 2, [(f"dots{n // 6 % 3 + 1}", self.head(9), 33)]

    def is_idle(self, now, n):
        if now - self.since > NAP:
            return "sleep", 0, []
        if self.visitor is not None and abs(self.visitor - self.x - W / 2) > 12:
            self.act = self.follow()
        elif now > self.next_at and self.far >= STAGE and self.dice.random() < STORY:
            self.show_story(self.next_story())
        elif now > self.next_at and self.far >= 20:
            names = [(g, w) for g, w in self.GAMES if g != self.last]
            self.last = self.dice.choices([g for g, _ in names], [w for _, w in names])[0]
            self.act = getattr(self, self.last)()
        if now > self.blink + 0.15:
            self.blink = now + self.dice.uniform(2, 5)
        return ("blink" if now > self.blink else "stand"), 0, []


class Turtle(tk.Canvas):
    """A strip as wide as its parent; the turtle lives on its lower edge."""

    def __init__(self, parent, scale=2, bg=BG):
        super().__init__(parent, width=W * scale, height=H * scale, bg=bg, highlightthickness=0)
        self.scale_px, self.life, self.level, self.task = scale, Life(), 0.0, ""  # whole-number scale: the pixels stay square
        folder = Path(__file__).parent / "turtle"
        self.images = {}
        for pose in POSES:
            im = Image.open(folder / f"{pose}.png")
            im = im.crop((0, 0, W, im.getbbox()[3]))  # feet on the lower edge
            self.images[pose, 1] = self.ready(im)
            self.images[pose, -1] = self.ready(im.transpose(Image.FLIP_LEFT_RIGHT))
        for name in THINGS:
            im = thing_image(name)
            self.images[name], self.images[name + "<"] = self.ready(im), self.ready(im.transpose(Image.FLIP_LEFT_RIGHT))
        self.body = self.create_image(0, 0, anchor="sw")
        self.props = [self.create_image(0, 0, anchor="sw", state="hidden") for _ in range(16)]
        self.typed_at, self.typed_x, self.mouse, self.shown = 0.0, 0.0, None, None
        self.life.touch(time.time())
        self.bind("<Button-1>", self.pet)
        self.bind("<Button-3>", self.choose)
        self.menu = tk.Menu(self, tearoff=0)
        for name, (title, _, _) in STORIES.items():
            self.menu.add_command(label=title, command=lambda name=name: self.show(name))
        self.tick()

    def ready(self, im):
        return ImageTk.PhotoImage(im.resize((im.width * self.scale_px, im.height * self.scale_px), Image.NEAREST))

    def pet(self, event):
        if 0 <= event.x / self.scale_px - self.life.x <= W and self.life.state == "idle":
            asleep = time.time() - self.life.since > NAP
            self.life.touch(time.time())
            self.life.telling = False
            self.life.act = self.life.startle() if asleep else self.life.petted()

    def choose(self, event):
        """Right click: which story to show."""
        if self.life.state == "idle" and self.life.far >= STAGE:
            self.menu.tk_popup(event.x_root, event.y_root)

    def show(self, name):
        if self.life.state == "idle":
            self.life.touch(time.time())
            self.life.show_story(name)

    def typing(self, x):
        """The user types; x is where, in screen pixels from the left edge of the strip."""
        self.typed_at, self.typed_x = time.time(), x / self.scale_px
        self.life.touch(self.typed_at)
        if self.life.telling:  # the user comes first, the story can wait
            self.life.act, self.life.telling = None, False

    def set(self, state):
        self.life.set(state, time.time())

    def notice(self, now):
        """Is there somebody to run to: fresh typing, or a mouse that moves close above the field?"""
        if now - self.typed_at < 2:
            return self.typed_x
        x, y = self.winfo_pointerx() - self.winfo_rootx(), self.winfo_pointery() - self.winfo_rooty()
        moved, self.mouse = (x, y) != self.mouse, (x, y)
        if 0 <= x <= self.winfo_width() and -40 * self.scale_px <= y <= self.winfo_height():
            if moved:
                self.life.touch(now)
                self.mouse_at = now
            if now - getattr(self, "mouse_at", 0) < 3:
                return x / self.scale_px
        return None

    def tick(self):
        if self.winfo_viewable():  # nothing to draw while the window is hidden
            now, life = time.time(), self.life
            life.far = max(0, self.winfo_width() / self.scale_px - W)
            life.level, life.task, life.visitor = self.level, self.task, self.notice(now)
            pose, side, x, lift, things = life.step(now)
            scene = (pose, side, round(x), lift, tuple((t, round(a), round(b)) for t, a, b in things))
            if scene != self.shown:
                self.shown, k, floor = scene, self.scale_px, H * self.scale_px
                self.itemconfig(self.body, image=self.images[pose, side])
                self.coords(self.body, scene[2] * k, floor - lift * k)
                for n, item in enumerate(self.props):
                    if n < len(scene[4]):
                        thing, a, b = scene[4][n]
                        self.itemconfig(item, image=self.images[thing], state="normal")
                        self.coords(item, a * k, floor - b * k)
                    else:
                        self.itemconfig(item, state="hidden")
        self.after(TICK, self.tick)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Тортилла: черепашка")
    root.configure(bg=BG)
    pet = Turtle(root, 3)
    pet.config(width=700)
    pet.pack(padx=40, pady=(20, 0))
    label = tk.Label(root, bg=BG, fg=MUTED, font=("Segoe UI", 12))
    label.pack(pady=20)
    names = {"walk": "Гуляет", "butterfly": "Ловит бабочку", "eat": "Ест листик", "run": "Бегает", "hop": "Прыгает", "slide": "Катается в панцире",
             "dance": "Танцует", "look_round": "Осматривается", **{name: story[0] for name, story in STORIES.items()}}

    def tell():
        label.config(text=names.get(pet.life.last, "") if pet.life.act else "Отдыхает. Правая кнопка мыши: выбрать историю")
        root.after(200, tell)

    tell()
    root.mainloop()
