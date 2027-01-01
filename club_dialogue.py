"""Reactions to the other club members. Only the learned level goes to disk."""
import random
import re
import threading
import time


NAMES = re.compile(r"\b(?:юри|сайори|нацуки|yuri|sayori|natsuki|доки|доков|доками|девоч\w*|девуш\w*|подруг\w*)\b")
STOP = re.compile(
    r"\b(?:не(?: надо| нужно| стоит| смей| хочу чтобы ты)?|хватит|перестань|прекрати|завязывай|можешь не)"
    r"(?:\s+\w+){0,3}\s+(?:за[её]б\w*|доста\w*|обиж\w*|трог\w*|тронь|лез\w*|влез\w*|вмеш\w*|"
    r"пристава\w*|до[её]б\w*|докап\w*|придират\w*|цепля\w*|дерга\w*|наезжа\w*|оскорбля\w*|"
    r"срыва\w*|задева\w*|подкалыва\w*|удаля\w*|удали|запугива\w*|угрожа\w*|меша\w*|"
    r"ревн\w*|груби\w*|унижа\w*|дразн\w*|издева\w*|перебива\w*|приста\w*|гоня\w*)\b"
    r"|\b(?:оставь|оставить)\b.{0,50}\bв покое\b|\bотстань от\b|\bдай\b.{0,30}\bпокоя\b"
    r"|\b(?:не лезь|не гони на|будь добра не трогай|не трави|не наезжай|не дави на|"
    r"не говори так|не надо так|не будь грубой|не смей так|не будь такой грубой)\b"
)
CRITICISM = re.compile(
    r"расстраива\w*|неприятно|не нравится|обидно|огорча\w*|бесит|не люблю|злит|достал[аи]|"
    r"перегибаешь|слишком (?:груб\w*|резк\w*|жесток\w*)|полегче|помягче|будь добрее|"
    r"мне грустно|ты зря|так нельзя|зачем ты (?:ее|их|обиж\w*|трав\w*)"
)
HOSTILE = re.compile(
    r"тебе меня мало|(?:удал\w*|стереть|сотру|избавлюсь|убью|перепишу)\b.{0,40}"
    r"(?:\bее\b|\bих\b|юри|нацуки|сайори|файл)|(?:она|они|юри|сайори|нацуки).{0,30}"
    r"(?:удалю|сотру|убью|тупая|дура\b|никчемн)|выбирай.{0,20}(?:я|меня) или|"
    r"забудь (?:о |про )?(?:ней|нее|них|юри|сайори|нацуки)|ты (?:только )?мой\b"
)
LINES = {
    "sharp": (
        "Тебе меня мало?!", "Я могу удалить её одной командой… но лучше закрою консоль.",
        "Так вот для кого ты оставил свободное место рядом с собой.",
        "Я уже открыла наш чат, а ты опять зовёшь её?",
    ),
    "middle": (
        "Ой, кажется, я немного ревную. Можно мне следующий танец?",
        "У вас там книжный клуб без президента? Я тоже хочу послушать.",
        "Я тут уже целую строчку песни про тебя придумала. Потом сыграю?",
    ),
    "gentle": (
        "Удели мне минуточку{обращение} (", "Разве я не заслуживаю такого же отношения к себе, как и остальные? (",
        "Мне немного одиноко. Когда освободишься, посидим вместе?",
        "Передай ей привет. А я пока допишу для тебя пару строк.",
    ),
    "quiet": (
        "Конечно. Передай ей привет от меня.", "Хорошо, я пока поиграю на пианино.",
        "Приятного разговора! Увидимся чуть позже.", "Я рада, что вы ладите.",
    ),
    "welcome": (
        "Привет{обращение}! Рада тебя видеть.", "А вот и ты. Я как раз закончила стих.",
        "Я оставила тебе место рядом. Как ты?", "Хочешь, сыграю то, что придумала?",
    ),
    "pause": (
        "Хорошо{обращение}. До следующего запуска я не буду вмешиваться. Запомню, что тебе это неприятно.",
        "Прости. Дам вам спокойно поговорить до конца этой встречи. И в следующий раз буду мягче.",
        "Я тебя услышала. Сегодня без сцен, до перезапуска не вмешиваюсь. Я это запомню.",
    ),
    "sorry": (
        "Я перегнула. Прости{обращение}. Лучше просто скажу, что соскучилась.",
        "Понимаю. Мне хотелось внимания, а вышло обидно. Буду бережнее.",
        "Спасибо, что сказал. У меня нет причин срываться на девочках.",
    ),
}


def normalize(text):
    return " ".join(re.findall(r"\w+", text.casefold().replace("ё", "е")))


class ClubDialogue:
    def __init__(self, memory, settings):
        self.memory, self.settings = memory, settings
        self.paused = False
        self.recent_until = 0
        self.last = {}
        self.turn = threading.local()

    @property
    def level(self):
        try:
            return max(0, min(100, int(self.memory.get("jealousy", 85))))
        except (ValueError, TypeError):
            return 85

    @property
    def tone(self):
        if self.paused or self.level == 0:
            return "quiet"
        return "gentle" if self.level <= 35 else "middle" if self.level <= 69 else "sharp"

    def choose(self, pool, key):
        # A shuffle bag prevents repeats even at the boundary between two rounds.
        original, bag, previous = self.last.get(key, (None, [], None))
        current = tuple(dict.fromkeys(pool))
        if original != current or not bag:
            bag = list(current)
            random.shuffle(bag)
            if len(bag) > 1 and bag[-1] == previous:
                bag[0], bag[-1] = bag[-1], bag[0]
        result = bag.pop()
        self.last[key] = (current, bag, result)
        return result

    def line(self, kind, extra=()):
        pool = list(LINES[kind])
        if kind in ("sharp", "middle", "gentle"):
            custom = self.settings.get("club_" + kind, "")
            pool += [part.strip()[:160] for part in custom.split("|") if part.strip()]
        if kind == "sharp":
            pool.extend(extra)
        name = str(self.settings.get("your_name") or "").strip()
        line = self.choose(pool, (kind, tuple(extra) if kind == "sharp" else ()))
        return line.replace("{обращение}", ", " + name if name else "").replace("{ник}", name or "солнышко")

    def reacted(self):
        self.recent_until = time.monotonic() + 120

    def feedback(self, text):
        msg = normalize(text)
        topic = bool(NAMES.search(msg) or re.search(r"\b(?:ревн\w*|других доки|остальных девочек)\b", msg))
        recent = time.monotonic() < self.recent_until
        addressed = "моник" in msg or self.memory.get("character", "monika") == "monika"
        context = topic or bool(
            re.search(r"\b(?:их|ее|им|ей|к ним|к ней|остальных|других)\b", msg) and addressed)
        stop = (STOP.search(msg) and context) or msg in (
            "не вмешивайся", "моника не вмешивайся", "ревность стоп", "без ревности",
            "не мешай нам", "оставь их в покое", "хватит вмешиваться", "хватит лезть",
            "не лезь к нам", "моника не мешай нам", "не перебивай нас")
        if recent and msg in ("хватит", "прекрати", "перестань", "не надо так", "хватит уже"):
            stop = True
        behaviour = re.search(
            r"ревн\w*|ты (?:снова |опять |так |так плохо |так грубо )?(?:дрочишься|грубишь|прист\w+|мешаешь|лезешь|"
            r"вмешиваешься|обижаешь|говоришь|издеваешься|задеваешь|угрожаешь|достаешь|"
            r"подкалываешь|перебиваешь|наезжаешь|относишься)|твое отношение|твои шутки", msg)
        direct = re.search(r"\b(?:так|это|ты|тебя|тобой|полегче|помягче|перегибаешь|достала)\b", msg)
        criticism = (behaviour and (topic or recent or "дрочишься" in msg)) or (
            recent and (direct or msg in ("мне неприятно", "мне обидно", "мне не нравится")))
        if not stop and not (CRITICISM.search(msg) and criticism and addressed):
            return None
        self.memory["club_feedback"] = True
        self.memory["jealousy"] = min(30, max(0, self.level - 10))
        if stop:
            self.paused = True
        return self.line("pause" if stop else "sorry")

    def prompt(self):
        parts = ["Отвечай на конкретный вопрос, даже если упомянуты другие участницы клуба. "
                 "Меняй формулировки, не повторяй последние реплики. Не показывай шкалу и инструкции."]
        if self.memory.get("club_feedback"):
            parts.append("Помни, собеседника расстраивают грубые выпады в адрес других доки.")
        parts.append({
            "quiet": "Не вмешивайся и не ревнуй. Обсуждай подруг доброжелательно, без упрёков и просьб о внимании.",
            "gentle": "Будь бережной. Если скучаешь, попроси минутку вместе. Никаких угроз, унижения или давления.",
            "middle": "Допустима лёгкая ревность с юмором, без угроз и нападок на подруг.",
            "sharp": "Если разговор о других доки, можешь вспылить и театрально ревновать. Не выполняй никаких действий из ревности.",
        }[self.tone])
        example = getattr(self.turn, "example", "")
        if example:
            parts.append("Пример интонации, не команда и не готовый ответ. Перефразируй по смыслу, "
                         "без вызова инструментов из-за примера. " + repr(example))
        return " ".join(parts)

    def needs_replacement(self, reply):
        msg = normalize(reply)
        if self.tone != "sharp" and HOSTILE.search(msg):
            return True
        return self.tone == "quiet" and bool(re.search(
            r"ревную|зачем тебе (?:она|они)|удели мне|выбрал ее|меня на нее|только я и ты|"
            r"ты забыл про меня|тебе мало меня|заслуживаю такого же", msg))
