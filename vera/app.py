"""Vera as a desktop window: click the sphere to talk, or type. Runs entirely on this computer."""
import ctypes
import io
import math
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import tkinter as tk
import tkinter.font
import traceback
from pathlib import Path

HERE = Path(__file__).parent
if sys.stdout is None or sys.stderr is None:  # started without a console
    sys.stdout = sys.stderr = open(HERE / "app.log", "w", encoding="utf-8", buffering=1)
sys.path.insert(0, str(HERE))
DOCKER = "--docker" in sys.argv  # the brain runs in the container vera-brain (docker/compose.yaml)
if DOCKER:
    os.environ["VERA_BRAIN"] = "http://127.0.0.1:11435"
    os.environ["VERA_CONTEXT"] = "6144"  # fits: the container keeps the context in half the memory

import design  # noqa: E402
from letter_window import LetterWindow  # noqa: E402
from orb import Orb  # noqa: E402
from streaming_reply import ChatView  # noqa: E402
import tray  # noqa: E402
from turtle_pet import Turtle  # noqa: E402

PORT = 47653  # held by the open copy; a second start only asks it to show itself
REVIEW = 3.0  # seconds to correct what she heard before it is sent
STATUS = {
    "loading": ("Загружаюсь", "Это займёт одну-две минуты" if DOCKER else "Это займёт до минуты"),
    "idle": ("Чем помочь?", "Нажмите на сферу и говорите"),
    "listening": ("Слушаю", "Нажмите, когда закончите"),
    "thinking": ("Думаю", "Нажмите, чтобы остановить"),
    "review": ("Верно?", "Отправлю сама. Чтобы поправить, печатайте"),
    "speaking": ("Говорю", "Нажмите, чтобы прервать"),
    "error": ("Не запустилась", "Причина написана ниже"),
}


class App:
    def __init__(self):
        self.state = "loading"
        self.events = queue.Queue()  # worker threads -> window
        self.jobs = queue.Queue()  # window -> worker
        self.clips = queue.Queue()  # worker -> player
        self.turn = 0  # raised to cancel the answer in progress
        self.history = []
        self.paper = None  # the window with the letter being checked
        self.mic = None
        self.chunks = []
        self.mic_level = 0.0
        self.voice_level = 0.0
        self.loudest = 0.0  # of this recording
        self.reminders = queue.Queue()  # timers that went off
        self.doing = ""  # what she is busy with while thinking
        self.deadline = None  # when the heard phrase is sent by itself
        self.build()
        threading.Thread(target=self.work, daemon=True).start()
        threading.Thread(target=self.play, daemon=True).start()
        self.poll()
        self.animate()

    # ---------- window ----------
    def build(self):
        self.root = r = tk.Tk()
        k = r.winfo_fpixels("1i") / 96
        self.k = k
        r.title("Тортилла")
        r.iconbitmap(str(HERE / "turtle.ico"))
        r.configure(bg=design.CANVAS)
        r.geometry(f"{int(460 * k)}x{int(720 * k)}")
        r.minsize(int(360 * k), int(560 * k))
        edge = round(16 * k)
        self.stage = design.Stage(r, round(210 * k), k)
        self.orb = Orb(self.stage, round(210 * k))
        self.orb.config(cursor="hand2")
        self.stage.hold(self.orb)
        self.stage.pack(fill="x", padx=edge, pady=(round(8 * k), round(8 * k)))
        self.orb.bind("<Button-1>", lambda _: self.press())

        bar = tk.Frame(r, bg=design.CANVAS)
        bar.pack(side="bottom", fill="x", padx=edge, pady=(0, edge))
        bar.columnconfigure(0, weight=1)
        self.pet = Turtle(bar, max(1, round(k)))  # walks along the upper edge of the field
        self.pet.grid(row=0, column=0, sticky="ew")
        field = design.Field(bar, k)
        field.grid(row=1, column=0, sticky="ew")
        self.entry = field.entry
        self.entry.bind("<Return>", lambda _: self.send())
        for event in ("<Key>", "<Button-1>"):
            self.entry.bind(event, lambda _: self.hold(), add="+")
        self.entry.bind("<KeyRelease>", lambda _: self.pet.typing(self.typing_place()), add="+")
        self.button = design.Button(bar, "Отправить", self.send, k)
        self.button.grid(row=1, column=1, padx=(round(8 * k), 0))

        self.log = ChatView(r, k)
        self.log.pack(fill="both", expand=True)
        r.bind("<F2>", lambda _: self.press())
        r.protocol("WM_DELETE_WINDOW", self.close)
        self.entry.focus_set()
        design.title_bar(r)
        self.window = ctypes.windll.user32.GetParent(r.winfo_id())
        try:
            command = f'"{sys.executable}" "{tray.short_path(HERE / "app.py")}"{" --docker" if DOCKER else ""}'
            tray.name_window(self.window, "Тортилла", HERE / "turtle.ico", command)
        except OSError as e:  # only the look of the taskbar button depends on it
            print("taskbar name:", e)
        self.tray = tray.Tray(HERE / "turtle.ico", "Тортилла", lambda what: self.events.put(("tray", what)))
        r.bind("<Unmap>", lambda e: e.widget is r and r.state() == "iconic" and r.withdraw())  # minimized: only the icon stays

    def animate(self):
        self.orb.state = "idle" if self.state == "review" else self.state
        if self.deadline is not None and time.time() > self.deadline:
            self.send()
        if self.state == "listening":
            self.orb.level = self.mic_level
        elif self.state == "speaking":
            self.orb.level = self.voice_level
        else:
            self.orb.level = 0.0
        self.pet.set("idle" if self.state == "review" else self.state)
        self.pet.level, self.pet.task = self.orb.level, self.doing
        text = STATUS[self.state]
        if self.state in ("thinking", "loading") and self.doing:
            text = (text[0], self.doing)
        if self.state == "idle" and not self.reminders.empty():
            self.state = "thinking"
            self.jobs.put((self.turn, ("remind", self.reminders.get())))
            self.show()
            self.root.bell()
        if self.state == "idle" and (hands := getattr(self, "hands", None)) and (agent := hands.crew.now()):
            text = (agent.name, "Вернуть Тортиллу: скажите «Тортилла»")
        if self.state == "review" and self.deadline is None:
            text = ("Поправьте", "И нажмите Enter")
        if self.state == "listening" and time.time() - self.since > 2 and self.loudest < self.vera.QUIET:
            text = ("Почти не слышно", "Говорите громче или ближе")
        self.stage.say(*text)
        self.button.enable(self.state not in ("loading", "listening", "error"))
        self.root.after(100 if self.state in ("idle", "loading", "error") else 40, self.animate)

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if kind == "state":
                state, turn = value
                if turn == self.turn:
                    self.state = state
            elif kind == "heard":
                turn, text = value
                if turn == self.turn:
                    self.entry.delete(0, "end")
                    self.entry.insert(0, text)
                    self.entry.focus_set()
                    self.state, self.deadline = "review", time.time() + REVIEW
            elif kind == "you":
                self.log.me(value)
            elif kind == "vera":
                self.log.think()
            elif kind == "text":
                self.log.say(value)
            elif kind == "end":
                self.log.end()
            elif kind == "note":
                self.log.note(value)
            elif kind == "letter":
                self.show_letter(value)
            elif kind == "tray":
                if value == tray.QUIT:
                    self.close()
                self.show()
                if value == tray.TALK and self.state == "idle" or value == tray.KEYS and self.state != "thinking":
                    self.press()
        self.root.after(40, self.poll)

    def show_letter(self, letter):
        if letter is None:
            if self.paper:
                self.paper.destroy()
                self.paper = None
            return
        if self.paper is None:
            self.paper = LetterWindow(self.root, self.k, lambda: self.order("Отправь письмо"), lambda: self.order("Отмени письмо"))
            self.paper.geometry(f"+{self.root.winfo_x() + self.root.winfo_width() + 10}+{self.root.winfo_y()}"
                                if self.root.winfo_x() + self.root.winfo_width() + 640 * self.k < self.root.winfo_screenwidth() else "+60+60")
            self.paper.iconbitmap(str(HERE / "turtle.ico"))
        self.paper.show(letter)

    def order(self, text):
        """A button in the letter window says the same as the user would."""
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self.send()

    def typing_place(self):
        """Where the text cursor is, in pixels from the left edge of the field."""
        before = self.entry.get()[: self.entry.index("insert")]
        width = tk.font.Font(font=self.entry["font"]).measure(before)
        return self.entry.winfo_x() + min(width, self.entry.winfo_width())

    def show(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.entry.focus_set()

    def welcome(self, lock):
        """Another start of Vera knocks here: show the window that is already open."""
        while True:
            guest, _ = lock.accept()
            guest.close()
            self.events.put(("tray", tray.OPEN))

    # ---------- actions ----------
    def press(self):
        if self.state in ("idle", "review"):
            self.deadline = None
            self.listen()
        elif self.state == "listening":
            self.stop_listening()
        elif self.state in ("speaking", "thinking"):
            self.interrupt()

    def hold(self):
        """The user is correcting the phrase: wait for Enter."""
        self.deadline = None

    def send(self):
        self.deadline = None
        q = self.entry.get().strip()
        if not q or self.state in ("loading", "listening", "error"):
            return
        self.entry.delete(0, "end")
        if self.paper and self.hands.letter:  # what was corrected by hand
            self.hands.letter.update(self.paper.fields())
        self.interrupt()
        self.state = "thinking"
        self.jobs.put((self.turn, q))

    def interrupt(self):
        self.turn += 1  # the player notices within 50 ms
        self.state = "idle"

    def heard(self, data, *_):
        self.chunks.append(data.copy())
        rms = float((data ** 2).mean()) ** 0.5
        self.loudest = max(self.loudest, rms)
        self.mic_level = max(0.0, min(1.0, (20 * math.log10(rms + 1e-9) + 55) / 35))

    def listen(self):
        self.chunks, self.mic_level, self.loudest, self.since = [], 0.0, 0.0, time.time()
        self.entry.delete(0, "end")
        try:
            self.mic = self.sd.InputStream(samplerate=self.vera.MIC_RATE, channels=1, dtype="float32",
                                           callback=self.heard)
            self.mic.start()
        except self.sd.PortAudioError as e:
            self.mic = None
            self.log.note(f"Микрофон недоступен: {e}")
            return
        self.state = "listening"

    def stop_listening(self):
        self.mic.close()
        self.mic = None
        np = self.vera.np
        audio = np.concatenate(self.chunks)[:, 0] if self.chunks else np.zeros(0, "float32")
        self.chunks = []
        self.state = "thinking"
        self.jobs.put((self.turn, audio))

    def close(self):
        self.turn += 1
        self.tray.remove()
        self.root.destroy()
        if hasattr(self, "vera"):
            try:  # free video memory
                self.vera.requests.post(self.vera.BRAIN + "/api/generate",
                                        json={"model": self.vera.MODEL, "keep_alive": 0}, timeout=3)
            except self.vera.requests.RequestException:
                pass
        os._exit(0)

    # ---------- background ----------
    def wait_for_model(self):
        """The container may be new, with its copy of the model still on the way."""
        for _ in range(100):
            tags = self.vera.requests.get(self.vera.BRAIN + "/api/tags", timeout=10).json().get("models") or []
            if any(m["name"].split(":")[0] == self.vera.MODEL for m in tags):
                self.doing = ""
                return
            self.doing = "Копирую модель, около минуты"
            time.sleep(3)
        raise RuntimeError("Модель Тортиллы не появилась в Docker. Закройте меня и откройте ещё раз.")

    def start_container(self):
        docker = shutil.which("docker") or str(Path(os.environ["ProgramFiles"]) / "Docker/Docker/resources/bin/docker.exe")

        def run(*args, wait=90):
            return subprocess.run([docker, *args], capture_output=True, creationflags=0x08000000, timeout=wait).returncode == 0

        try:
            if not run("version"):
                raise RuntimeError("Docker не запущен. Откройте Docker Desktop, подождите полминуты и запустите Тортиллу снова.")
            if not run("start", "vera-brain"):  # Docker was cleaned: build the brain again, 3.5 GB
                self.doing = "Восстанавливаю мозг, скачиваю 3,5 ГБ. Не закрывайте"
                if run("compose", "-f", str(HERE / "docker/compose.yaml"), "up", "-d", wait=5400):
                    self.doing = "Копирую модель"
                    run("exec", "vera-brain", "sh", "-c", "cp -ru /windows-models/. /root/.ollama/models/", wait=900)
                    self.doing = ""
                    return
                self.doing = ""
                raise RuntimeError("Контейнер vera-brain не запустился. Откройте Docker Desktop и посмотрите, что с ним.")
            run("exec", "vera-brain", "sh", "-c", "cp -ru /windows-models/. /root/.ollama/models/")  # the latest Modelfile
        except (OSError, subprocess.TimeoutExpired):
            raise RuntimeError("Docker не отвечает или не установлен. Откройте Docker Desktop и запустите Тортиллу снова.")

    def start_ollama(self):
        def alive():
            try:
                return self.vera.requests.get(self.vera.BRAIN + "/api/version", timeout=2).ok
            except self.vera.requests.RequestException:
                return False

        if alive():
            return
        if DOCKER:
            self.start_container()
            for _ in range(30):
                if alive():
                    self.wait_for_model()
                    return
                time.sleep(1)
            raise RuntimeError("Контейнер с мозгом Тортиллы не отвечает. Перезапустите Docker Desktop и откройте Тортиллу снова.")
        exe = Path(os.environ["LOCALAPPDATA"]) / "Programs/Ollama/ollama app.exe"
        if exe.exists():
            subprocess.Popen([str(exe)])
        for _ in range(30):
            if alive():
                return
            time.sleep(1)
        raise RuntimeError("Ollama не запускается. Откройте её из меню «Пуск» и запустите Тортиллу снова.")

    def work(self):
        try:
            import skills
            import vera
            self.vera, self.sd = vera, vera.sd
            self.start_ollama()
            voice, ears = vera.Voice(), vera.Ears()
            self.hands = skills.Hands(self.reminders.put, lambda text: setattr(self, "doing", text), self.window,
                                      show_letter=lambda letter: self.events.put(("letter", letter)))
            list(self.hands.answer([{"role": "user", "content": "Привет"}]))  # load the chat model
        except Exception as e:
            traceback.print_exc()
            self.events.put(("state", ("error", self.turn)))
            self.events.put(("note", str(e)))
            return
        self.events.put(("state", ("idle", self.turn)))
        while True:
            turn, q = self.jobs.get()
            if turn != self.turn:
                continue
            try:
                if isinstance(q, tuple):
                    self.remind(turn, q[1], voice)
                    continue
                if not isinstance(q, str):
                    quiet = vera.loudness(q) < vera.QUIET
                    q = ears.text(q)
                    if q:
                        self.events.put(("heard", (turn, q)))
                    else:
                        self.events.put(("note", "Слишком тихо. Говорите громче или ближе к ноутбуку." if quiet
                                         else "Ничего не расслышала, попробуйте ещё раз."))
                        self.finish(turn)
                    continue
                self.events.put(("you", q))
                self.answer(turn, q, voice)
            except Exception as e:
                traceback.print_exc()
                self.events.put(("note", f"Ошибка: {e}"))
                self.finish(turn)

    def remind(self, turn, text, voice):
        for event in (("vera", None), ("text", text), ("end", None)):
            self.events.put(event)
        self.history.append({"role": "assistant", "content": text})
        self.clips.put((turn, voice.wav(text)[0]))
        self.clips.put((turn, None))

    def answer(self, turn, q, voice):
        self.history.append({"role": "user", "content": q})
        self.events.put(("vera", None))
        parts = []
        try:
            for s in self.vera.sentences(self.hands.answer(self.history, lambda: turn == self.turn)):
                if turn != self.turn:
                    break
                parts.append(s)
                self.events.put(("text", s + " "))
                spoken = re.sub(r"[*#_`]", "", s)
                if re.search(r"\w", spoken):
                    self.clips.put((turn, voice.wav(spoken)[0]))
        finally:
            self.doing = ""
            self.events.put(("end", None))
            if parts:
                self.history.append({"role": "assistant", "content": " ".join(parts)})
            else:
                self.history.pop()
            self.history = self.history[-self.vera.KEEP_MESSAGES:]
        self.clips.put((turn, None))  # end of answer

    def finish(self, turn):
        if turn == self.turn:
            self.events.put(("state", ("idle", turn)))

    def play(self):
        while True:
            turn, wav = self.clips.get()
            if turn != self.turn:
                continue
            if wav is None:
                self.finish(turn)
                continue
            try:
                data, rate = self.vera.sf.read(io.BytesIO(wav), dtype="float32")
                step = rate // 20
                # Only this thread touches the stream: stopping it from another one crashes PortAudio.
                with self.sd.OutputStream(samplerate=rate, channels=1, dtype="float32") as out:
                    self.events.put(("state", ("speaking", turn)))
                    for n in range(0, len(data), step):
                        if turn != self.turn:
                            out.abort()
                            break
                        block = data[n:n + step]
                        self.voice_level = min(1.0, float((block ** 2).mean()) ** 0.5 * 7)
                        out.write(block[:, None])
            except Exception as e:
                traceback.print_exc()
                self.events.put(("note", f"Нет звука: {e}"))


def main():
    lock = socket.socket()  # one copy only: two would not fit in video memory
    try:
        lock.bind(("127.0.0.1", PORT))
        lock.listen()
    except OSError:
        try:
            ctypes.windll.user32.AllowSetForegroundWindow(-1)
            socket.create_connection(("127.0.0.1", PORT), 2).close()
        except OSError:
            ctypes.windll.user32.MessageBoxW(0, "Тортилла уже запущена.", "Тортилла", 0x40)
        return
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Tortilla.Assistant")
    app = App()
    threading.Thread(target=app.welcome, args=(lock,), daemon=True).start()
    app.root.mainloop()


if __name__ == "__main__":
    main()
