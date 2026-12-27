<p align="center">
  <img src="docs/cover.png" alt="Tortilla, a personal voice assistant for Windows" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-11-181715?style=flat-square" alt="Windows 11">
  <img src="https://img.shields.io/badge/Python-3.12-cc785c?style=flat-square" alt="Python 3.12">
  <img src="https://img.shields.io/badge/Ollama-qwen3--vl_8b-5db8a6?style=flat-square" alt="Ollama, qwen3-vl 8b">
  <img src="https://img.shields.io/badge/NVIDIA-12_GB-e8a55a?style=flat-square" alt="NVIDIA, 12 GB">
</p>

<p align="center">
  <a href="#what-she-can-do">What she can do</a> ·
  <a href="#agents">Agents</a> ·
  <a href="#installation">Installation</a> ·
  <a href="docs/guide.md">User guide</a> ·
  <a href="docs/customizing.md">Customizing</a>
</p>

Tortilla listens, answers with a female voice and does things on the computer herself. The language model, speech recognition and speech synthesis all run on your own graphics card: no subscription, and conversations are not sent to a cloud service. She goes online only when a request needs it, for example to search, check the weather or play a video.

**She speaks Russian.** The interface, the voice and the prompts are in Russian; she can write e-mails in Czech, English, German and a few other languages.

<p align="center">
  <img src="docs/speak.png" alt="Tortilla answering aloud" width="32%">
  <img src="docs/think.png" alt="Tortilla searching the web" width="32%">
  <img src="docs/letter.png" alt="An e-mail waiting for the user's check" width="34%">
</p>

## What she can do

| | For example |
|---|---|
| 🖥️ **Programs and windows** | open Notepad, switch to Word, minimize a window |
| 📁 **Files** | find a document, read it and answer questions about it, move or rename it |
| 🧹 **Desktop** | sort the icons, put them back the way they were |
| 🌍 **Web** | search, weather, exchange rates of the Czech National Bank |
| 🎵 **Music and films** | play a song on YouTube, pause, full screen |
| ✉️ **E-mail** | write a draft, change it by voice, send it after your check |
| 🖱️ **Mouse and keyboard** | press a named button, fill in a field, scroll |
| 👀 **Screen** | tell what is on the screen and what an error means |
| ⏰ **Memory and reminders** | remember a fact, remind you in an hour |

She can take several tasks in one request: she makes a plan and goes through it step by step.

> [!WARNING]
> Tortilla has access to your files, mouse and keyboard. She asks for a "yes" before risky actions, you check every e-mail before it is sent, and she never presses payment buttons. This is a hobby project and she can be wrong.

## Agents

An agent is Tortilla with a short note about one kind of work. A note is a plain text file, no programming needed:

```text
Имя: Повар
Умеет: искать в интернете
Инструкция:
- Предлагай одно блюдо, на которое уходит не больше получаса.
- Сначала назови, что нужно купить, потом шаги по порядку.
```

This one is a cook: `Имя` is the name, `Умеет` the abilities (here: search the web) and `Инструкция` the instructions (suggest one dish under half an hour, name the shopping first, then the steps). Save it to `vera/agents` and call it: "Повар, что приготовить на ужин?"

Three agents are included:

| Agent | What it does |
|---|---|
| **Учитель** (Teacher) | explains a topic simply, corrects texts, asks a question to check |
| **Секретарь** (Secretary) | turns a message into a short e-mail |
| **Искатель** (Researcher) | always searches the web first, saves the result to a note |

An agent can choose only the abilities listed in its note. The confirmations and the ban on payments apply to every agent.

## Installation

You need Windows 11, an NVIDIA graphics card (tested with 12 GB), [Python 3.12](https://www.python.org/downloads/), [Git](https://git-scm.com) and [Ollama](https://ollama.com).

**1. The program**

```powershell
git clone https://github.com/Richard58698/TurtlueAI.git
cd TurtlueAI
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\python -m pip install -r requirements.txt
```

**2. The brain**

```powershell
ollama pull qwen3-vl:8b-instruct
ollama create vera -f vera\Modelfile
```

Optional, for e-mails in Czech (3.3 GB, runs on the processor). Without it she writes them herself, with more mistakes:

```powershell
ollama pull translategemma:4b
```

**3. Voice and hearing**

```powershell
.venv\Scripts\python -c "from huggingface_hub import snapshot_download as d; d('Qwen/Qwen3-TTS-12Hz-0.6B-Base'); d('mobiuslabsgmbh/faster-whisper-large-v3-turbo')"
```

**4. Start**

```powershell
.venv\Scripts\pythonw vera\app.py
```

Click the sphere or press `Ctrl+Shift+Space` and speak. Typing works too.

<details>
<summary><b>The brain in Docker</b></summary>

<br>

Open Docker Desktop and start the program with `--docker`:

```powershell
.venv\Scripts\pythonw vera\app.py --docker
```

The first start downloads the Ollama container and copies the models, which takes a while. The window, the voice and the microphone stay in Windows.

The translator for Czech e-mails goes into the container too:

```powershell
docker exec vera-brain ollama pull translategemma:4b
```

</details>

## The turtle

A turtle lives on the input field. She walks, chases butterflies, runs to the text you are typing, carries a magnifier while Tortilla searches and falls asleep when it is quiet. She also acts out little stories:

<p align="center">
  <img src="docs/turtle.gif" alt="Nine stories of the turtle" width="100%">
</p>

Click her for hearts, right-click to choose a story.

## How it works

```mermaid
flowchart LR
    M[Microphone] --> W[Whisper<br>speech to text]
    W --> B[Qwen3-VL in Ollama<br>chooses what to do]
    A[Agent note] -.-> B
    B --> T[Tools<br>files, windows, web, mail]
    T --> B
    B --> V[Qwen3-TTS<br>text to speech]
    V --> S[Speakers]
```

Text from web pages, documents and the screen is read by a separate request that has no tools, so it is treated as data and not as commands.

| File in `vera/` | Responsible for |
|---|---|
| `app.py` | the window and the course of the conversation |
| `skills.py` | all tools, plans and confirmations |
| `agents.py`, `agents/` | agents and their notes |
| `desk.py`, `controls.ps1`, `desktop.ps1` | windows, mouse, keyboard, desktop icons |
| `player.py` | music and films |
| `letters.py`, `letter_window.py` | e-mails, their translation into Czech and the window for checking them |
| `vera.py`, `fast_voice.py`, `streaming_reply.py` | hearing, voice and answering in parts |
| `orb.py`, `turtle_pet.py`, `turtle_stories.py` | the sphere and the turtle |
| `tray.py` | tray icon and hotkey |
| `Modelfile` | character, rules and model parameters |

## Privacy

Memory, reminders, addresses and favourite sites are stored in `vera/*.json` on your computer. Git ignores them, and also the agents you write yourself.
