<p align="center">
  <img src="docs/cover.png" alt="Тортилла, личная помощница для Windows" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-11-181715?style=flat-square" alt="Windows 11">
  <img src="https://img.shields.io/badge/Python-3.12-cc785c?style=flat-square" alt="Python 3.12">
  <img src="https://img.shields.io/badge/Ollama-qwen3--vl_8b-5db8a6?style=flat-square" alt="Ollama, qwen3-vl 8b">
  <img src="https://img.shields.io/badge/NVIDIA-12_ГБ-e8a55a?style=flat-square" alt="NVIDIA, 12 ГБ">
</p>

<p align="center">
  <a href="#что-умеет">Что умеет</a> ·
  <a href="#установка">Установка</a> ·
  <a href="#запуск">Запуск</a> ·
  <a href="#черепашка">Черепашка</a> ·
  <a href="#настройка-под-себя">Настройка</a>
</p>

Тортилла слушает голос, отвечает женским голосом и сама выполняет дела на компьютере. Мозг, слух и речь работают на вашей видеокарте: подписка не нужна, разговоры не уходят в облако. В интернет она выходит, когда просьба этого требует: поиск, погода, курс валют, видео.

<p align="center">
  <img src="docs/speak.png" alt="Тортилла отвечает голосом" width="32%">
  <img src="docs/think.png" alt="Тортилла ищет в интернете" width="32%">
  <img src="docs/letter.png" alt="Письмо на проверке перед отправкой" width="34%">
</p>

## Что умеет

| | Например, скажите |
|---|---|
| 🖥️ **Программы и окна** | «Открой блокнот», «Сверни все окна» |
| 📁 **Файлы** | «Найди мою курсовую и расскажи, о чём она» |
| 🧹 **Рабочий стол** | «Расставь значки по порядку», «Верни значки» |
| 🌍 **Интернет** | «Какая погода в Праге?», «Какой курс евро?» |
| 🎵 **Музыка и фильмы** | «Включи спокойный джаз на ютубе» |
| ✉️ **Письма** | «Напиши хозяину, что протекает кран» |
| 🖱️ **Мышь и клавиатура** | «Нажми кнопку Сохранить» |
| 👀 **Экран** | «Что у меня на экране?» |
| ⏰ **Память и напоминания** | «Напомни через час выключить духовку» |

Можно попросить несколько дел сразу, она составит план и пройдёт по шагам.

> [!WARNING]
> Тортилла получает доступ к файлам, мыши и клавиатуре. Перед опасными действиями она спрашивает «да», письма вы проверяете до отправки, а платежи, покупки и пароли остаются за вами. Это домашний проект, и она может ошибаться.

## Установка

Понадобятся Windows 11, видеокарта NVIDIA (проверено на 12 ГБ), [Python 3.12](https://www.python.org/downloads/), [Git](https://git-scm.com) и [Ollama](https://ollama.com).

**1. Программа**

```powershell
git clone https://github.com/Richard58698/TurtlueAI.git
cd TurtlueAI
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\python -m pip install -r requirements.txt
```

**2. Мозг**

```powershell
ollama pull qwen3-vl:8b-instruct
ollama create vera -f vera\Modelfile
```

**3. Голос и слух**

```powershell
.venv\Scripts\python -c "from huggingface_hub import snapshot_download as d; d('Qwen/Qwen3-TTS-12Hz-0.6B-Base'); d('mobiuslabsgmbh/faster-whisper-large-v3-turbo')"
```

## Запуск

```powershell
.venv\Scripts\pythonw vera\app.py
```

Нажмите на сферу или `Ctrl+Shift+Пробел` и говорите. Можно и печатать.

<details>
<summary><b>Мозг в Docker</b></summary>

<br>

Откройте Docker Desktop и запустите программу с `--docker`:

```powershell
.venv\Scripts\pythonw vera\app.py --docker
```

В первый раз скачается контейнер Ollama и скопируются модели, это надолго. Окно, голос и микрофон остаются в Windows.

</details>

## Черепашка

На поле ввода живёт черепашка. Она гуляет, ловит бабочек, бежит к тексту, который вы печатаете, носит лупу, пока Тортилла ищет, и засыпает в тишине. А ещё разыгрывает истории:

<p align="center">
  <img src="docs/turtle.gif" alt="Девять историй черепашки" width="100%">
</p>

Нажмите на неё, и полетят сердечки. Правая кнопка мыши открывает список историй.

## Настройка под себя

| Что поменять | Где |
|---|---|
| Характер, правила, настройки мозга | [`vera/Modelfile`](vera/Modelfile), потом `ollama create vera -f vera\Modelfile` |
| Голос | [`vera/voice/`](vera/voice): образец `reference.wav` и его текст `reference.txt` |
| Как часто черепашка играет | `PAUSE`, `STORY` и `NAP` в [`vera/turtle_pet.py`](vera/turtle_pet.py) |
| Своя история для черепашки | [`vera/turtle_stories.py`](vera/turtle_stories.py), подсказка в начале файла |
| Цвета и шрифты | [`vera/design.py`](vera/design.py) |

<details>
<summary><b>Как устроен код</b></summary>

<br>

| Файл | За что отвечает |
|---|---|
| `app.py` | окно и ход разговора |
| `skills.py` | все умения, планы и подтверждения |
| `desk.py`, `controls.ps1`, `desktop.ps1` | окна, мышь, клавиатура, значки |
| `player.py` | музыка и фильмы |
| `letters.py`, `letter_window.py` | письма и окно проверки |
| `vera.py`, `fast_voice.py`, `streaming_reply.py` | слух, голос и ответ по частям |
| `orb.py`, `turtle_pet.py`, `turtle_stories.py` | сфера и черепашка |
| `tray.py` | значок возле часов и горячая клавиша |
| `docker/compose.yaml` | мозг в контейнере |

</details>

## Личные данные

Память, напоминания, адреса и любимые сайты лежат в файлах `vera/*.json` на вашем компьютере. Git их пропускает, в репозиторий они не попадут.
