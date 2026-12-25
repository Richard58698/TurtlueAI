"""Colors, fonts and rounded shapes, shared by every part of Tortilla's window."""
import ctypes
import tkinter as tk
import tkinter.font

from PIL import Image, ImageDraw, ImageTk

PRIMARY, PRIMARY_ACTIVE, PRIMARY_DISABLED, ON_PRIMARY = "#cc785c", "#a9583e", "#e6dfd8", "#ffffff"
INK, MUTED, HAIRLINE = "#141413", "#6c6a64", "#e6dfd8"
CANVAS, CARD = "#faf9f5", "#efe9de"
DARK, ON_DARK, ON_DARK_SOFT = "#181715", "#faf9f5", "#a09d96"
TEAL, AMBER, ERROR = "#5db8a6", "#e8a55a", "#c64545"
FOCUS_RING = "#f3e6de"  # primary at 15% over the canvas
ROUND_MD, ROUND_LG = 8, 12
SERIF, SANS, SANS_MEDIUM = "Georgia", "Segoe UI", "Segoe UI Semibold"  # Copernicus and StyreneB are licensed


def rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def font(family, px, k):
    return family, -round(px * k)  # negative: Tk takes it as pixels


def panel(w, h, r, fill, behind, rings=()):
    """Smooth rounded rectangle. rings: (width, color) from the outer edge inwards."""
    r = min(r, w // 2, h // 2)
    s, z = 2 * r + 2, 8
    big = Image.new("RGB", (s * z, s * z), behind)
    draw, edge = ImageDraw.Draw(big), 0
    for width, color in (*rings, (0, fill)):
        draw.rounded_rectangle((edge * z, edge * z, (s - edge) * z - 1, (s - edge) * z - 1), max(0, r - edge) * z, color)
        edge += width
    small, out, c = big.resize((s, s), Image.LANCZOS), Image.new("RGB", (w, h), fill), r + 1
    # corners as they are, straight edges stretched
    out.paste(small.crop((r, 0, r + 1, c)).resize((w, c)), (0, 0))
    out.paste(small.crop((r, s - c, r + 1, s)).resize((w, c)), (0, h - c))
    if h > 2 * c:
        out.paste(small.crop((0, r, c, r + 1)).resize((c, h - 2 * c)), (0, c))
        out.paste(small.crop((s - c, r, s, r + 1)).resize((c, h - 2 * c)), (w - c, c))
    for x, y, sx, sy in ((0, 0, 0, 0), (w - c, 0, s - c, 0), (0, h - c, 0, s - c), (w - c, h - c, s - c, s - c)):
        out.paste(small.crop((sx, sy, sx + c, sy + c)), (x, y))
    return ImageTk.PhotoImage(out)


class Button(tk.Canvas):
    """button-primary: coral, darker while pressed, cream when it cannot be used."""

    def __init__(self, parent, text, command, k):
        self.label_font = tk.font.Font(font=font(SANS_MEDIUM, 14, k))
        w, h = self.label_font.measure(text) + round(40 * k), round(40 * k)
        super().__init__(parent, width=w, height=h, bg=CANVAS, highlightthickness=0, cursor="hand2")
        self.looks = {name: (panel(w, h, round(ROUND_MD * k), fill, CANVAS), ink) for name, fill, ink in (
            ("normal", PRIMARY, ON_PRIMARY), ("pressed", PRIMARY_ACTIVE, ON_PRIMARY), ("disabled", PRIMARY_DISABLED, MUTED))}
        self.shape = self.create_image(0, 0, anchor="nw")
        self.label = self.create_text(w // 2, h // 2, text=text, font=self.label_font)
        self.command, self.enabled = command, True
        self.look("normal")
        self.bind("<Button-1>", lambda _: self.enabled and self.look("pressed"))
        self.bind("<ButtonRelease-1>", self.release)

    def look(self, name):
        image, ink = self.looks[name]
        self.itemconfig(self.shape, image=image)
        self.itemconfig(self.label, fill=ink)

    def release(self, event):
        if self.enabled:
            self.look("normal")
            if 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height():
                self.command()

    def enable(self, on):
        if on != self.enabled:
            self.enabled = on
            self.look("normal" if on else "disabled")
            self.config(cursor="hand2" if on else "arrow")


class Field(tk.Canvas):
    """text-input: hairline border, coral with a soft ring when focused. The text itself is in .entry"""

    def __init__(self, parent, k):
        super().__init__(parent, height=round(40 * k), width=50, bg=CANVAS, highlightthickness=0)
        self.k = k
        self.entry = tk.Entry(self, bg=CANVAS, fg=INK, insertbackground=INK, relief="flat", bd=0, highlightthickness=0,
                              selectbackground=PRIMARY, selectforeground=ON_PRIMARY, font=font(SANS, 16, k))
        self.shape = self.create_image(0, 0, anchor="nw")
        self.inner = self.create_window(round(14 * k), round(20 * k), window=self.entry, anchor="w")
        for event in ("<FocusIn>", "<FocusOut>"):
            self.entry.bind(event, lambda e: self.draw(e.type == tk.EventType.FocusIn))
        self.bind("<Button-1>", lambda _: self.entry.focus_set())
        self.bind("<Configure>", lambda _: self.draw())
        self.focused = False

    def draw(self, focused=None):
        if focused is not None:
            self.focused = focused
        w, h, one = self.winfo_width(), self.winfo_height(), max(1, round(self.k))
        rings = ((one, PRIMARY), (3 * one, FOCUS_RING)) if self.focused else ((one, HAIRLINE),)
        self.image = panel(w, h, round(ROUND_MD * self.k), CANVAS, CANVAS, rings)
        self.itemconfig(self.shape, image=self.image)
        self.itemconfig(self.inner, width=max(1, w - round(28 * self.k)))


class Stage(tk.Canvas):
    """Dark card for the sphere, with a serif headline and a quiet hint under it."""

    def __init__(self, parent, size, k):
        self.pad = round(16 * k)
        self.size, self.k = size, k
        super().__init__(parent, height=size + round(94 * k), width=50, bg=CANVAS, highlightthickness=0)
        self.shape = self.create_image(0, 0, anchor="nw")
        self.title = self.create_text(0, 0, anchor="n", fill=ON_DARK, font=font(SERIF, 28, k))
        self.hint = self.create_text(0, 0, anchor="n", fill=ON_DARK_SOFT, font=font(SANS, 14, k))
        self.bind("<Configure>", lambda _: self.draw())

    def hold(self, widget):
        self.widget = self.create_window(0, self.pad // 2, window=widget, anchor="n")

    def draw(self):
        w, h, k = self.winfo_width(), self.winfo_height(), self.k
        self.image = panel(w, h, round(ROUND_LG * k), DARK, CANVAS)
        self.itemconfig(self.shape, image=self.image)
        self.coords(self.widget, w // 2, self.pad // 2)
        self.coords(self.title, w // 2, self.size + round(10 * k))
        self.coords(self.hint, w // 2, self.size + round(54 * k))

    def say(self, title, hint):
        self.itemconfig(self.title, text=title)
        self.itemconfig(self.hint, text=hint)


def title_bar(root):
    """Paint the Windows 11 title bar like the page."""
    root.update_idletasks()
    window = ctypes.windll.user32.GetParent(root.winfo_id())
    for what, color in ((35, CANVAS), (36, INK)):
        r, g, b = rgb(color)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(window, what, ctypes.byref(ctypes.c_int(r | g << 8 | b << 16)), 4)
