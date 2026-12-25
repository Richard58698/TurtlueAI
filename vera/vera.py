"""Talk to Vera: speak or type a question, she answers aloud. Everything runs on this computer.

python vera.py               chat with voice
python vera.py --test DIR    ask fixed questions, save WAV files to DIR, print timings
"""
import io
import json
import os
import queue
import re
import sys
import threading
import time
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"

import numpy as np
import requests
import sounddevice as sd
import soundfile as sf
import torch
from faster_whisper import WhisperModel
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

from fast_voice import speed_up

HERE = Path(__file__).parent
BRAIN = os.environ.get("VERA_BRAIN", "http://127.0.0.1:11434")  # port 11435: the one in Docker
OLLAMA = BRAIN + "/api/chat"
MODEL = "vera"
CONTEXT = int(os.environ.get("VERA_CONTEXT", 4096))  # tokens; smaller context leaves more video memory for the voice
KEEP_MESSAGES = 12
MIC_RATE = 16000
WHISPER = "mobiuslabsgmbh/faster-whisper-large-v3-turbo"
VOICE = os.environ.get("VERA_VOICE", "0.6B")  # or 1.7B: larger, then Whisper runs on the slower CPU
QUIET = 0.004  # speech below this loudness is too quiet to trust
# Words Whisper should expect; helps with accounting terms.
HINT = "Тортилла, счёт от поставщика, сумма к оплате, накладная, чек, проводка, НДС, крона, категория. Подтвердить. Открой Excel, найди файл в загрузках, включи YouTube, поставь таймер."


def loudness(audio):
    """Loudness of the loudest speech in the recording (the pauses do not count)."""
    n = MIC_RATE // 20
    frames = audio[: len(audio) // n * n].reshape(-1, n)
    return float(np.quantile((frames ** 2).mean(1) ** 0.5, 0.9)) if len(frames) else 0.0


def amplify(audio):
    """Bring quiet speech to a normal level."""
    audio = audio - audio.mean()
    peak = float(np.quantile(np.abs(audio), 0.999))
    return np.clip(audio * min(0.7 / max(peak, 1e-6), 40), -1, 1).astype("float32")


class Ears:
    """Microphone + Whisper. With the small voice Whisper also fits on the video card and is much faster there."""

    def __init__(self):
        path = snapshot_download(WHISPER, local_files_only=True)
        if VOICE == "0.6B":
            os.add_dll_directory(str(Path(torch.__file__).parent / "lib"))  # CUDA libraries come with PyTorch
            self.model = WhisperModel(path, device="cuda", compute_type="int8_float16")
        else:
            self.model = WhisperModel(path, device="cpu", compute_type="int8", cpu_threads=12)

    def record(self):
        """Record until Enter is pressed. The sound stays in memory and is never saved."""
        chunks = []
        with sd.InputStream(samplerate=MIC_RATE, channels=1, dtype="float32",
                            callback=lambda data, *_: chunks.append(data.copy())):
            input("Слушаю... Enter, когда закончите ")
        return np.concatenate(chunks)[:, 0] if chunks else np.zeros(0, "float32")

    def text(self, audio):
        if len(audio) < MIC_RATE // 3:
            return ""
        segments, _ = self.model.transcribe(amplify(audio), language="ru", vad_filter=True, initial_prompt=HINT,
                                            condition_on_previous_text=False)
        # Whisper invents phrases out of noise; it marks them as unlikely itself
        return " ".join(s.text.strip() for s in segments if s.avg_logprob > -1.0 and s.no_speech_prob < 0.8)


class Voice:
    def __init__(self):
        self.model = Qwen3TTSModel.from_pretrained(
            snapshot_download(f"Qwen/Qwen3-TTS-12Hz-{VOICE}-Base", local_files_only=True),
            device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa",
        )
        speed_up(self.model)
        self.prompt = self.model.create_voice_clone_prompt(
            ref_audio=str(HERE / "voice" / "reference.wav"),
            ref_text=(HERE / "voice" / "reference.txt").read_text(encoding="utf-8"),
        )

        self.wav("Добрый день.")  # the first phrase is slow: prepares the fast decoder

    def wav(self, text):
        """Return (wav bytes, seconds of audio)."""
        torch.manual_seed(7)
        wavs, sr = self.model.generate_voice_clone(text=text, language="Russian", voice_clone_prompt=self.prompt)
        buf = io.BytesIO()
        sf.write(buf, wavs[0], sr, format="WAV", subtype="PCM_16")
        return buf.getvalue(), len(wavs[0]) / sr


def ask(history):
    """Yield the answer piece by piece as Ollama generates it."""
    body = {"model": MODEL, "messages": history, "stream": True, "keep_alive": "30m", "options": {"num_ctx": CONTEXT}}
    with requests.post(OLLAMA, json=body, stream=True, timeout=300) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                yield json.loads(line)["message"]["content"]


def sentences(pieces):
    """Group streamed text into sentences so speech can start early."""
    buf = ""
    for piece in pieces:
        buf += piece
        while m := re.search(r"(?<=[.!?…])\s+", buf):
            yield buf[: m.start()].strip()
            buf = buf[m.end():]
    if buf.strip():
        yield buf.strip()


def reply(voice, history, sink):
    """Stream one answer: print it, hand each spoken sentence to sink(wav, seconds). Returns the text."""
    parts = []
    for s in sentences(ask(history)):
        print(s, end=" ", flush=True)
        parts.append(s)
        spoken = re.sub(r"[*#_`]", "", s)
        if re.search(r"\w", spoken):
            sink(*voice.wav(spoken))
    print()
    return " ".join(parts)


def test(voice, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    list(ask([{"role": "user", "content": "Привет"}]))  # load the chat model first
    for n, q in enumerate(["Привет! Кто ты?", "Оплати счёт 2026-0347.", "К какой категории отнести чек с заправки?"], 1):
        t, clips = time.time(), []

        def sink(wav, seconds):
            clips.append((round(time.time() - t, 1), round(seconds, 1)))
            (out / f"answer{n}_{len(clips)}.wav").write_bytes(wav)

        print("Q:", q)
        reply(voice, [{"role": "user", "content": q}], sink)
        print("  (ready at, audio length):", clips, flush=True)
    print(f"voice VRAM {torch.cuda.max_memory_reserved() / 2**30:.1f} GB")


def chat(voice, ears):
    import winsound

    clips = queue.Queue()

    def player():
        while True:
            wav = clips.get()
            winsound.PlaySound(wav, winsound.SND_MEMORY)
            clips.task_done()

    threading.Thread(target=player, daemon=True).start()
    history = []
    print("Тортилла готова. Enter - говорить в микрофон, или напишите вопрос. Для выхода: выход")
    while True:
        try:
            q = input("\nВы: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in ("выход", "exit", "quit"):
            break
        if not q:
            try:
                q = ears.text(ears.record())
            except sd.PortAudioError as e:
                print(f"Микрофон недоступен: {e}")
                continue
            if not q:
                print("Ничего не расслышала, попробуйте ещё раз.")
                continue
            print("Вы сказали:", q)
        history.append({"role": "user", "content": q})
        print("Тортилла: ", end="", flush=True)
        try:
            history.append({"role": "assistant", "content": reply(voice, history, lambda wav, _: clips.put(wav))})
        except requests.RequestException as e:
            history.pop()
            print(f"\nНет связи с Ollama: {e}")
        history = history[-KEEP_MESSAGES:]
        clips.join()


if __name__ == "__main__":
    print("Загружаю голос...", flush=True)
    v = Voice()
    if sys.argv[1:2] == ["--test"]:
        test(v, sys.argv[2])
    else:
        chat(v, Ears())
