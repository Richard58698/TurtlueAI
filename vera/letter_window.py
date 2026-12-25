"""The window where a letter is read and corrected before it is sent."""
import tkinter as tk

import design
import letters


class LetterWindow(tk.Toplevel):
    def __init__(self, parent, k, send, drop):
        super().__init__(parent, bg=design.CANVAS)
        self.k, self.on_send, self.on_drop = k, send, drop
        self.title("Письмо")
        self.geometry(f"{int(620 * k)}x{int(640 * k)}")
        self.minsize(int(420 * k), int(460 * k))
        edge = round(24 * k)
        head = tk.Label(self, text="Проверьте письмо", bg=design.CANVAS, fg=design.INK, font=design.font(design.SERIF, 28, k), anchor="w")
        head.pack(fill="x", padx=edge, pady=(round(16 * k), round(8 * k)))
        self.to, self.subject = (self.line(name) for name in ("Кому", "Тема"))
        # packed from the bottom, so that the text takes what is left
        bar = tk.Frame(self, bg=design.CANVAS)
        bar.pack(side="bottom", fill="x", padx=edge, pady=(round(12 * k), round(16 * k)))
        self.button = design.Button(bar, "Отправить", self.send, k)
        self.button.pack(side="right")
        cancel = tk.Label(bar, text="Не отправлять", bg=design.CANVAS, fg=design.INK, font=design.font(design.SANS_MEDIUM, 14, k), cursor="hand2")
        cancel.pack(side="right", padx=round(20 * k))
        cancel.bind("<Button-1>", lambda _: self.drop())
        self.hint = tk.Label(self, bg=design.CANVAS, fg=design.MUTED, font=design.font(design.SANS, 14, k), anchor="w", justify="left")
        self.hint.pack(side="bottom", fill="x", padx=edge, pady=(round(8 * k), 0))
        self.hint.bind("<Configure>", lambda e: self.hint.config(wraplength=e.width))
        frame = tk.Frame(self, bg=design.HAIRLINE)
        frame.pack(fill="both", expand=True, padx=edge, pady=(round(12 * k), 0))
        self.body = tk.Text(frame, bg=design.CANVAS, fg=design.INK, insertbackground=design.INK, relief="flat", bd=0, wrap="word", undo=True,
                            highlightthickness=0, font=design.font(design.SANS, 16, k), padx=round(14 * k), pady=round(10 * k),
                            selectbackground=design.PRIMARY, selectforeground=design.ON_PRIMARY, spacing3=round(3 * k))
        self.body.pack(fill="both", expand=True, padx=1, pady=1)
        self.body.tag_config("gap", background="#f3e6de", foreground=design.PRIMARY_ACTIVE)
        for widget in (self.body, self.to, self.subject):
            widget.bind("<KeyRelease>", lambda _: self.check(), add="+")
        self.known, self.busy = "", False
        self.protocol("WM_DELETE_WINDOW", self.drop)

    def line(self, name):
        row = tk.Frame(self, bg=design.CANVAS)
        row.pack(fill="x", padx=round(24 * self.k), pady=round(4 * self.k))
        tk.Label(row, text=name, width=6, anchor="w", bg=design.CANVAS, fg=design.MUTED, font=design.font(design.SANS, 14, self.k)).pack(side="left")
        field = design.Field(row, self.k)
        field.pack(side="left", fill="x", expand=True)
        return field.entry

    def show(self, letter):
        """letter: to, subject, body, known (everything the user said, to notice invented numbers)"""
        for entry, key in ((self.to, "to"), (self.subject, "subject")):
            entry.delete(0, "end")
            entry.insert(0, letter[key])
        self.body.delete("1.0", "end")
        self.body.insert("1.0", letter["body"])
        self.known, self.busy = letter.get("known", ""), False
        self.check()
        self.deiconify()
        self.lift()

    def fields(self):
        return {"to": self.to.get().strip(), "subject": self.subject.get().strip(), "body": self.body.get("1.0", "end").strip()}

    def check(self):
        now = self.fields()
        found = letters.doubts(now, self.known)
        gaps = any(f.startswith("Заполните") for f in found)
        if not letters.addresses(now["to"]):
            found.insert(0, "Впишите адрес почты")
        ready = not gaps and bool(letters.addresses(now["to"])) and bool(now["body"])
        self.hint.config(text=". ".join(found) + "." if found else "Можно поправить здесь или сказать мне: «сделай короче», «добавь, что…».",
                         fg=design.PRIMARY_ACTIVE if found else design.MUTED)
        self.button.enable(ready and not self.busy)
        self.body.tag_remove("gap", "1.0", "end")
        at = "1.0"
        while at := self.body.search(r"\[[^]\n]{1,40}\]", at, "end", regexp=True):
            end = self.body.search("]", at, "end") + "+1c"
            self.body.tag_add("gap", at, end)
            at = end
        return ready

    def send(self):
        if self.check():
            self.busy = True
            self.button.enable(False)
            self.on_send()

    def drop(self):
        self.on_drop()
