# Тортилла

Личная помощница для Windows с женским голосом. Работает бесплатно и прямо на компьютере: мозг, слух и голос не отправляют разговоры в облако. В интернет она ходит, только когда просят что-то найти, узнать погоду или курс, включить видео.

![Черепашка Тортиллы](docs/turtle.gif)

## Что умеет

- разговаривать голосом и текстом по-русски
- открывать программы и сайты, искать и читать файлы, смотреть на экран
- искать в интернете, узнавать погоду и курс валют
- нажимать кнопки, печатать, управлять окнами и питанием
- перемещать, переименовывать и удалять файлы, раскладывать значки на рабочем столе
- включать музыку и фильмы
- писать письма: вы проверяете, потом она отправляет
- помнить сказанное и напоминать
- выполнять просьбы из нескольких шагов

Перед опасными действиями она спрашивает «да». Платежи, покупки и пароли остаются за вами.

> Тортилла получает доступ к вашим файлам, мыши и клавиатуре. Это домашний проект, пользуйтесь им на свой риск.

## Что нужно

- Windows 11
- видеокарта NVIDIA, проверено на 12 ГБ видеопамяти
- Python 3.12
- [Ollama](https://ollama.com)
- Docker Desktop, если мозг будет жить в контейнере (не обязательно)

## Установка

```powershell
git clone https://github.com/Richard58698/TurtlueAI.git
cd TurtlueAI
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\python -m pip install -r requirements.txt
```

Мозг:

```powershell
ollama pull qwen3-vl:8b-instruct
ollama create vera -f vera\Modelfile
```

Голос и слух:

```powershell
.venv\Scripts\python -c "from huggingface_hub import snapshot_download as d; d('Qwen/Qwen3-TTS-12Hz-0.6B-Base'); d('mobiuslabsgmbh/faster-whisper-large-v3-turbo')"
```

## Запуск

```powershell
.venv\Scripts\pythonw vera\app.py
```

С мозгом в Docker (сначала откройте Docker Desktop):

```powershell
.venv\Scripts\pythonw vera\app.py --docker
```

Говорить можно, нажав на сферу или `Ctrl+Shift+Пробел`.

## Что где лежит

| Файл | Зачем |
|---|---|
| `vera/Modelfile` | характер, правила и настройки мозга |
| `vera/app.py` | окно |
| `vera/skills.py` | все умения |
| `vera/desk.py`, `player.py`, `letters.py` | окна и клавиши, музыка и фильмы, письма |
| `vera/vera.py`, `fast_voice.py` | голос и слух |
| `vera/turtle_pet.py` | черепашка: игры и поведение |
| `vera/turtle_stories.py` | истории черепашки, сюда можно дописать свою |
| `vera/docker/compose.yaml` | мозг в контейнере |

После правки `Modelfile` модель нужно собрать заново: `ollama create vera -f vera\Modelfile`.

Память, напоминания и адреса хранятся в файлах `vera/*.json` только на вашем компьютере и в репозиторий не попадают.
