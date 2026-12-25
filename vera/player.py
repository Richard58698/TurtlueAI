"""Music, videos and films: finds the exact page, opens it and presses Play."""
import html
import re
from urllib.parse import parse_qs, quote, urlparse

import requests

BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept-Language": "ru,en;q=0.7"}
# beginnings of the spoken names -> address
SITES = {"ютуб": "youtube.com", "ютюб": "youtube.com", "youtube": "youtube.com", "нетфликс": "netflix.com", "netflix": "netflix.com",
         "кинопоиск": "kinopoisk.ru", "иви": "ivi.ru", "ivi": "ivi.ru", "окко": "okko.tv", "okko": "okko.tv", "рутуб": "rutube.ru",
         "rutube": "rutube.ru", "спотиф": "open.spotify.com", "spotify": "open.spotify.com", "саундклауд": "soundcloud.com",
         "soundcloud": "soundcloud.com", "прайм": "primevideo.com", "prime": "primevideo.com", "дисней": "disneyplus.com",
         "disney": "disneyplus.com", "hbo": "hbomax.com", "чешск": "ceskatelevize.cz", "česk": "ceskatelevize.cz",
         "ceska tel": "ceskatelevize.cz", "ivysilani": "ceskatelevize.cz"}
SEARCH = {"youtube.com": "https://www.youtube.com/results?search_query=", "netflix.com": "https://www.netflix.com/search?q=",
          "kinopoisk.ru": "https://www.kinopoisk.ru/index.php?kp_query=", "ivi.ru": "https://www.ivi.ru/search/?q=",
          "rutube.ru": "https://rutube.ru/search/?query=", "open.spotify.com": "https://open.spotify.com/search/",
          "soundcloud.com": "https://soundcloud.com/search?q=", "primevideo.com": "https://www.primevideo.com/search?phrase=",
          "ceskatelevize.cz": "https://www.ceskatelevize.cz/hledani/?q="}
VERB = r"(?:включи|поставь|запусти|вруби|врубай|покажи|хочу посмотреть|хочу послушать|давай посмотрим|давай послушаем)"
MUSIC = r"музык\w*|песн\w*|трек\w*|альбом\w*|плейлист\w*|радио|микс"
FILM = r"фильм\w*|кино|сериал\w*|мультик\w*|мультфильм\w*|аниме"
VIDEO = r"видео|ролик\w*|клип\w*|трейлер\w*"
NOT_MEDIA = re.compile(r"\b(звук|свет|таймер|будильник|компьютер|ноутбук|режим\w*|wi-?fi|вай-?фай|блютуз|bluetooth|vpn|камер\w*|микрофон|"
                       r"экран|запись|паузу|субтитр\w*|напоминани\w*|громк\w*|погод\w*|программу)\b", re.I)
PLAY = re.compile(r"^[▶►\s]*(смотреть( онлайн| фильм| бесплатно| сейчас| с начала)?|воспроизвести|продолжить просмотр|play( video)?|"
                  r"watch( now)?|resume|přehrát( video| pořad)?|spustit( video)?|слушать)(\s*\(\w\))?$", re.I)
FULL = re.compile(r"^(full ?screen|во весь экран|на весь экран|полноэкранный режим|celá obrazovka|(na )?celou obrazovku)", re.I)


def site_of(text):
    """Address of a site the user named, or None. "резка точка ag" and plain addresses work too."""
    text = re.sub(r"^(на|в)\s+", "", text.strip().lower().rstrip(".!? "))
    text = re.sub(r"^(сайт\w*|сервис\w*)\s+", "", text)
    text = re.sub(r"\s+точка\s+", ".", text)
    text = re.sub(r"^https?://(www\.)?|^www\.", "", text).split("/")[0]
    if re.fullmatch(r"[\w-]+(\.[\w-]+)*\.[a-zа-я]{2,}", text):
        return text
    return next((site for name, site in SITES.items() if text.startswith(name) and len(text) < len(name) + 14), None)


def understand(said):
    """"включи фильм Интерстеллар на кинопоиске" -> {kind, title, site}. site: address, "" (not named), "saved" or "unknown"."""
    said = re.sub(r"^((вера|тортил+а),? )?(пожалуйста,? )?", "", said.strip().rstrip(".!? "), flags=re.I)
    m = re.match(rf"({VERB})\s+(?:мне\s+)?(?:(?:какой|какую|какое)-нибудь\s+|что-нибудь\s+|любой\s+|любую\s+)?(.+)", said, re.I)
    if not m:
        return None
    verb, what, site = m[1].lower(), m[2], ""
    tail = re.search(r"\s+(?:на|в)\s+((?:(?:том|этом|мо[её]м|нашем)\s+)?(?:сайте|сервисе)(?:\s+.+)?|[^\s]+(?:\s+точка\s+\w+|\s+\w+)?)$", " " + what, re.I)
    if tail:
        place = tail[1].strip()
        saved = re.fullmatch(r"((том|этом|мо[её]м|нашем) )?(же )?(сайте|сервисе)", place, re.I)
        found = "saved" if saved else site_of(re.sub(r"^(том|этом|мо[её]м) ", "", place, flags=re.I))
        if not found and re.match(r"сайте|сервисе", place, re.I):
            found = "unknown"
        if found:
            site, what = found, (" " + what)[: tail.start()].strip()
    if NOT_MEDIA.search(what):
        return None
    k = re.match(rf"((?:[\w-]+\s+){{0,2}}?)\b({MUSIC}|{FILM}|{VIDEO})\b\s*(.*)", what, re.I)
    if k:
        kind = "music" if re.fullmatch(MUSIC, k[2], re.I) else "film" if re.fullmatch(FILM, k[2], re.I) else "video"
        title = k[3].strip(" «»\"")
        if k[1] and not title:  # "спокойную музыку"
            title = f"{k[1]}{k[2]}".strip()
        elif kind == "video" and title and not re.fullmatch("видео|ролик", k[2], re.I) or kind == "music" and re.match("радио|альбом|плейлист", k[2], re.I):
            title = f"{k[2]} {title}".strip()
        title = re.sub(r"^(про|под названием|которая называется|который называется)\s+", "", title)
    elif site or "посмотр" in verb or "послуш" in verb or verb in ("включи", "вруби", "врубай"):
        if len(what.split()) > 7:
            return None
        title = what.strip(" «»\"")
        kind = "film" if "посмотр" in verb or site and site not in ("youtube.com", "open.spotify.com", "soundcloud.com", "saved") else "music"
    else:
        return None
    return {"kind": kind, "title": title, "site": site}


def youtube(query):
    """Address of the first real video for the query, or None."""
    try:
        page = requests.get(SEARCH["youtube.com"] + quote(query), headers=BROWSER, timeout=12).text
    except requests.RequestException:
        return None
    m = re.search(r'"videoRenderer":\{"videoId":"([\w-]{11})".{0,900}?"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"', page)
    return (f"https://www.youtube.com/watch?v={m[1]}", re.sub(r"\\(.)", r"\1", m[2])) if m else None


def page_on(site, title, stems):
    """The page of a film on the given site, found by a search engine; None if there is no sure match."""
    try:
        answer = requests.get("https://html.duckduckgo.com/html/", params={"q": f"site:{site} {title}"}, headers=BROWSER, timeout=12)
    except requests.RequestException:
        return None
    for block in answer.text.split('class="result__a"')[1:6]:
        m = re.search(r'href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not m:
            continue
        address = parse_qs(urlparse(html.unescape(m[1])).query).get("uddg", [""])[0]
        host, name = urlparse(address).netloc.lower(), html.unescape(re.sub(r"<[^>]+>", "", m[2])).lower().replace("ё", "е")
        if address.startswith("https://") and (host == site or host.endswith("." + site)) and all(s in name for s in stems(title)):
            return address
    return None
