"""Agents: the same Tortilla with a note that says how to do one kind of work. One text file in the folder agents = one agent.

An agent only narrows what the model may choose by itself. Every check of the program (the user's "да", no payments) stays in force.
"""
import re
import time
from pathlib import Path

FOLDER = Path(__file__).parent / "agents"
LIMIT = 1200  # characters of instructions: more does not fit into the memory of the talk
REST = 30 * 60  # seconds of silence after which Tortilla herself answers again
ABILITIES = {  # beginning of the words in the note: tools
    "чита": ("find_files", "read_file"), "интернет": ("web_search",), "погод": ("weather",), "письм": ("write_letter",),
    "заметк": ("create_note",), "экран": ("look_at_screen",), "счита": ("calculate",), "напомина": ("timer",),
    "программ": ("open_app",), "сайт": ("open_site",), "музык": ("play", "media", "volume"), "фильм": ("play", "media", "volume"),
    "файл": ("find_files", "open_file", "manage_file"), "окна": ("computer",), "мыш": ("mouse",), "печат": ("type_text",),
}
FIELDS = {"имя": "name", "умеет": "can", "итог": "result", "инструкция": "note"}
HOME = re.compile(r"^(?:тортил+а|вера)\b[,.!: ]*", re.I)
ORDER = re.compile(r"(?:по)?(?:провер|объясн|помог|расска|напиш|найд|исправ|прочит|прочт|сдела|состав|придум|посовет|подготов|переск|переведи|узна|"
                   r"ответ|спрос|скаж|посмотр|сравн|разбер|подбер|запиш|посчита|сократ)", re.I)


class Agent:
    def __init__(self, name, note, tools, result, unknown):
        self.name, self.note, self.tools, self.result, self.unknown = name, note, tools, result, unknown

    def brief(self):
        return f"Сейчас ты работаешь как «{self.name}». Пользователь просит работать так:\n{self.note}"


def parse(text, name):
    """A note is "Поле: значение"; everything after "Инструкция:" is the instruction."""
    found, field = {}, None
    for line in text.splitlines():
        head = re.match(r"\s*([А-Яа-яЁё]+)\s*:\s*(.*)", line)
        if field != "note" and line.lstrip().startswith("#"):
            continue
        if field != "note" and head and head[1].lower() in FIELDS:
            field = FIELDS[head[1].lower()]
            found[field] = head[2]
        elif field:
            found[field] += "\n" + line
    note = found.get("note", "").strip()
    if not note:
        return None
    tools, unknown = set(), []
    for wish in filter(None, (w.strip(" .-") for w in re.split(r"[,;\n]", found.get("can", "").lower()))):
        if wish == "всё" or wish == "все":
            tools = None
            break
        fits = [t for start, t in ABILITIES.items() if start in wish]
        if "чита" in wish:  # "читать файлы" is not about moving them
            fits = [ABILITIES["чита"]]
        tools.update(*fits)
        if not fits:
            unknown.append(wish)
    return Agent(" ".join(found.get("name", "").split()) or name, note[:LIMIT], tools, "заметк" in found.get("result", "").lower(), unknown)


def load(folder=FOLDER):
    """Read every time: a corrected note works at once."""
    out = []
    for path in sorted(Path(folder).glob("*.txt")):
        if path.name.startswith("_"):
            continue
        try:
            raw = path.read_bytes()
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("cp1251")
            if agent := parse(text, path.stem):
                out.append(agent)
        except (OSError, UnicodeDecodeError) as e:
            print(f"agent {path.name}: {e!r}", flush=True)
    return out


def called(said, agents):
    """"Учитель, проверь текст" -> (agent, "проверь текст"). Talking about a teacher does not call the agent."""
    said = said.strip()
    for agent in agents:
        name = r"\s+".join(map(re.escape, agent.name.split()))
        stem = name[:-1] if name[-1:].lower() in "аяьй" else name
        if re.fullmatch(rf"(?:(?:позови|включи|вызови|мне нужен|мне нужна)\s+)?{stem}\w{{0,2}}[.!?]*", said, re.I):
            return agent, ""
        if m := re.match(rf"(?:(?:позови|пусть)\s+)?{stem}\w{{0,2}}\s*([,:.!]?)\s*(.+)", said, re.I | re.S):
            if m[1] or ORDER.match(m[2]):
                return agent, m[2][:1].upper() + m[2][1:]
    return None, said


class Crew:
    """Who is answering now."""

    def __init__(self, folder=FOLDER):
        self.folder, self.agent, self.at = folder, None, 0.0

    def now(self):
        if self.agent and time.time() - self.at > REST:
            self.agent = None
        return self.agent

    def hear(self, said):
        """Returns (a ready answer or None, the request without the name)."""
        agents, low = load(self.folder), said.lower().strip(" .!?")
        if re.fullmatch(r"(какие|кто|покажи|перечисли)( у (меня|тебя|нас))?( есть| мои| твои| все)* (агент\w*|помощник\w*)( есть)?", low):
            if not agents:
                return "Агентов пока нет. Положите записку в папку agents.", said
            odd = [f"У агента {a.name} не понимаю умение «{a.unknown[0]}»." for a in agents if a.unknown]
            return " ".join([f"Есть {', '.join(a.name for a in agents)}. Позовите по имени, например: «{agents[0].name}, помоги».", *odd]), said
        if self.now():
            self.agent = next((a for a in agents if a.name == self.agent.name), None)  # the note may have been corrected
        if self.agent and re.fullmatch(rf"(спасибо|хватит|достаточно|вернись),? ?({re.escape(self.agent.name.lower())}|тортил+а)?", low):
            self.agent = None
            return "Пожалуйста. Дальше отвечает Тортилла.", said
        if self.agent and (m := HOME.match(said)):
            self.agent = None
            return (None, said[m.end():]) if said[m.end():].strip() else ("Да, я здесь.", said)
        agent, rest = called(said, agents)
        if agent:
            self.agent = agent
        if self.agent:
            self.at = time.time()
        return (f"{agent.name} на связи. Что сделать?" if agent and not rest else None), rest or said
