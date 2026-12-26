# Customizing

Everything is changed in plain text files. Make a copy of a file before you edit it.

## Agents

The easiest thing to change: a note works as soon as it is saved.

1. Copy [`vera/agents/_template.txt`](../vera/agents/_template.txt) under a new name without the leading `_`, for example `cook.txt`.
2. Fill in the fields:

   | Field | Meaning |
   |---|---|
   | `Имя` | the name you call the agent by |
   | `Умеет` | its abilities, separated by commas; the template lists all of them. Without this line the agent only talks |
   | `Итог: в заметку` | optional: save what was found to a note |
   | `Инструкция` | how to work, up to 1200 characters |

3. Say the name and the request: «Повар, что приготовить на ужин?»

Your own agents are ignored by Git. To share one, add it to `.gitignore` as an exception.

## Character and rules

The part of [`vera/Modelfile`](../vera/Modelfile) between `SYSTEM """` and `"""`. After a change, build the model again in the project folder:

```powershell
ollama create vera -f vera\Modelfile
```

If the brain runs in Docker, copy it to the container:

```powershell
docker exec vera-brain sh -c "cp -ru /windows-models/. /root/.ollama/models/"
```

Then restart Tortilla. Write one rule per line, say what to do rather than what to avoid, and change one thing at a time. The `MESSAGE` pairs at the end of the file are examples whose tone the model copies.

The confirmations and the ban on payments are part of the program, so the prompt cannot switch them off.

| Parameter | Meaning | Now |
|---|---|---|
| `temperature` | 0 is strict, 1 is free | 0.3 |
| `num_predict` | the longest answer | 1024 |
| `repeat_penalty` | protection from repetition | 1.05 |

The program sets the context length itself: `VERA_CONTEXT` in `vera/app.py` for Docker, in `vera/skills.py` and `vera/vera.py` otherwise.

## Voice

She repeats the voice of a sample in [`vera/voice`](../vera/voice): `reference.wav`, 10-15 seconds of clean speech, and `reference.txt`, its exact text. Replace both and restart. Use only your own voice or the voice of someone who has agreed.

## The turtle

At the top of [`vera/turtle_pet.py`](../vera/turtle_pet.py):

| Line | Meaning |
|---|---|
| `PAUSE = (1.5, 5)` | rest between two games, seconds |
| `STORY = 0.4` | how often she acts out a story: 0 never, 1 always |
| `NAP = 180` | seconds of silence before she falls asleep |

You can add your own story to [`vera/turtle_stories.py`](../vera/turtle_stories.py); the commands are explained at the top of the file.

## Time to correct the heard phrase

`REVIEW = 3.0` at the top of [`vera/app.py`](../vera/app.py), in seconds.
