"""Чиби-развлечения: Новый год, угощения, перетаскивание, весь клуб, стихи."""
import math, random, datetime, tkinter as tk
from PIL import Image, ImageTk, ImageDraw

G = {}   # globals из monika.py
NAMES = {"monika": "Моника", "yuri": "Юри", "sayori": "Сайори", "natsuki": "Нацуки"}
TREATS = {"Кексик": ("🧁", "natsuki"), "Чай": ("🍵", "yuri"), "Печенье": ("🍪", "sayori"), "Кофе": ("☕", "monika")}
LOVE = {"monika": "Кофе! Ты меня знаешь 💚", "yuri": "Чай... как раз к книге. Спасибо.",
        "sayori": "ПЕЧЕНЬКА! Самый лучший день!", "natsuki": "Кексик?! ...Ладно, ты прощён за всё."}
OK = {"monika": "Мило, спасибо!", "yuri": "Благодарю... очень любезно.",
      "sayori": "Ням! Вкусняшка!", "natsuki": "Не кексик, конечно. Но сойдёт."}
NY = {"monika": "С Новым годом! Я рада встретить его с тобой.", "yuri": "С Новым годом... пусть он будет тихим и уютным.",
      "sayori": "С НОВЫМ ГОДОМ! Ура-а-а!", "natsuki": "С Новым годом! Желание загадал? Не говори, не сбудется!"}
TALKS = [
    [("natsuki", "Манга — тоже литература."), ("yuri", "Я и не спорила... почти."), ("sayori", "А можно литературу с печеньем?"), ("monika", "Принято единогласно!")],
    [("monika", "Кто написал стих на сегодня?"), ("sayori", "Я! Он про печенье."), ("natsuki", "Опять?!"), ("yuri", "В этом есть своя глубина.")],
    [("yuri", "Кто взял мою закладку?"), ("natsuki", "Не смотри на меня!"), ("sayori", "Ой. Она была в кексе."), ("monika", "Объявляю перерыв.")],
]
WORDS = {
    "sayori": ["солнце", "облачко", "смех", "друзья", "радуга", "печенье", "каникулы"],
    "natsuki": ["кексик", "бантик", "манга", "котёнок", "клубника", "прыжок", "розовый"],
    "yuri": ["туман", "свеча", "бездна", "аромат", "лабиринт", "шёпот", "сумерки"],
    "monika": ["пианино", "реальность", "мечта", "клуб", "выбор", "мелодия", "навсегда"],
}


def newyear():
    t = datetime.date.today()
    auto = (t.month == 12 and t.day >= 20) or (t.month == 1 and t.day <= 14)
    return bool(G["SETTINGS"].get("newyear", auto))


class FunMixin:
    def fun_newyear(self):
        return newyear()

    def fun_toggle_newyear(self):
        G["SETTINGS"]["newyear"] = not self.fun_newyear()
        G["save_encrypted_settings"](G["SETTINGS_PATH"], G["SETTINGS"])
        self.sprites.clear()
        self.last_sprite = None
        club = bool(self._club)
        self.fun_close_club()
        self.set_emotion("happy", allow_glitch=False)
        if club:
            self.fun_toggle_club()

    def fun_photo(self, who, emo="neutral", angle=0):
        d = G["SPRITES"] / "chibi" / who
        if newyear() and any((d / "ny").glob("*.webp")):
            d = d / "ny"
        files = sorted(d.glob(emo + "_*.webp")) or sorted(d.glob("*.webp"))
        if not files:
            return None
        img = Image.open(files[0]).convert("RGBA")
        h = G["CHIBI_HEIGHT"] + (25 if newyear() else 0)
        img = img.resize((int(img.width * h / img.height), h), Image.LANCZOS)
        img = img.rotate(angle, expand=True, resample=Image.BICUBIC)
        a = img.split()[3].point(lambda p: 255 if p > 128 else 0)
        return ImageTk.PhotoImage(Image.composite(img, Image.new("RGBA", img.size, G["TRANS_KEY"]), a))

    def fun_mood(self, delta):
        self.mood = max(0, min(100, int(self.mood + delta)))
        G["MEMORY"][G["mood_key"]()] = self.mood

    def fun_menu(self):
        win = tk.Toplevel(self.root)
        win.title("Развлечения")
        win.attributes("-topmost", True)
        win.config(bg="#fff0f8", padx=14, pady=10)
        rows = [(f"Дать: {t}", lambda t=t: self.fun_treat(t)) for t in TREATS]
        rows += [("Весь клуб / распустить", self.fun_toggle_club), ("Стихи", self.fun_poem),
                 ("Новогодний режим вкл/выкл", self.fun_toggle_newyear), ("Потанцуй", self.chibi_dance)]
        for text, cmd in rows:
            tk.Button(win, text=text, width=26, bg="#ffd6ec", command=cmd).pack(pady=2)

    # ── угощения ──
    def fun_treat(self, name):
        if self._treat_wait:
            self.show_bubble("Ещё жую!", auto_hide_sec=3)
            return
        self._treat_wait = True
        self.root.after(30000, setattr, self, "_treat_wait", False)
        icon, fav = TREATS[name]
        who = G["MEMORY"].get("character", "monika")
        self.fun_mood(8 if who == fav else 3)
        self.set_emotion("happy", allow_glitch=False)
        self.show_bubble(f"{icon} " + (LOVE if who == fav else OK)[who], auto_hide_sec=7)
        if G["is_chibi"]():
            self.chibi_hop(2)
            self.chibi_sparkle(icon + "💗", 6)

    # ── перетаскивание ──
    def fun_dangle(self, i=0):
        if i == 0:
            if self._dangling:
                return
            self._dangling = True
            self.show_bubble(random.choice(["Эй, поставь!", "Уии, я лечу!", "Только не урони!"]), auto_hide_sec=3)
            who = G["MEMORY"].get("character", "monika")
            self._swing = [self.fun_photo(who, "surprised", a) for a in (12, -12)]
        if not self._dangling or not self._swing[0]:
            return
        self.sprite_label.config(image=self._swing[i % 2])
        self.root.after(160, self.fun_dangle, i + 1)

    def fun_drop(self):
        self._dangling = False
        self.last_sprite = None
        self.set_emotion("surprised", allow_glitch=False)
        x, y = self.root.winfo_x(), self.root.winfo_y()
        room = self.root.winfo_screenheight() - y - self.root.winfo_height() - 40
        fall = max(0, min(60, room))

        def step(i):
            if self._pressed:
                return
            self.root.geometry(f"+{x}+{y + fall * i * i // 64}")
            if i < 8:
                self.root.after(25, step, i + 1)
            else:
                self.show_bubble("Плюх!", auto_hide_sec=3)
                self.chibi_hop(1)

        step(0)

    # ── весь клуб ──
    def fun_toggle_club(self):
        if self._club:
            self.fun_close_club()
            return
        if not G["is_chibi"]():
            self.toggle_chibi()
        if not G["is_chibi"]():
            return
        self.root.update_idletasks()
        me = G["MEMORY"].get("character", "monika")
        x, w = self.root.winfo_x(), self.root.winfo_width()
        y = self.root.winfo_y() + self.root.winfo_height() - 270
        step = -180 if x > 560 else 180
        start = x - 180 if step < 0 else x + w + 10
        for n, who in enumerate(c for c in NAMES if c != me):
            photo = self.fun_photo(who)
            if not photo:
                continue
            win = tk.Toplevel(self.root)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            try:
                win.attributes("-transparentcolor", G["TRANS_KEY"])
            except tk.TclError:
                pass
            win.config(bg=G["TRANS_KEY"])
            win.geometry(f"170x270+{start + step * n}+{y}")
            pic = tk.Label(win, image=photo, bg=G["TRANS_KEY"], bd=0, cursor="hand2")
            pic.place(relx=0.5, rely=1.0, anchor="s")
            say = tk.Label(win, bg="#fff0f8", fg="#2b1122", wraplength=150, font=("Segoe UI", 9), padx=6, pady=4)
            self._club[who] = {"win": win, "pic": pic, "say": say, "photo": photo}
            pic.bind("<ButtonPress-1>", lambda e, c=who: self._club[c].update(at=(e.x_root, e.y_root), moved=False))
            pic.bind("<B1-Motion>", lambda e, c=who: self.fun_club_drag(c, e))
            pic.bind("<ButtonRelease-1>", lambda e, c=who: self._club[c]["moved"] or self.fun_say(c, LOVE[c] if random.random() < .2 else "Привет-привет! 👋"))

    def fun_club_drag(self, who, e):
        d = self._club[who]
        dx, dy = e.x_root - d["at"][0], e.y_root - d["at"][1]
        d["at"], d["moved"] = (e.x_root, e.y_root), True
        d["win"].geometry(f"+{d['win'].winfo_x() + dx}+{d['win'].winfo_y() + dy}")

    def fun_close_club(self):
        for d in self._club.values():
            d["win"].destroy()
        self._club.clear()

    def fun_say(self, who, text):
        if who == G["MEMORY"].get("character", "monika"):
            self.show_bubble(text, auto_hide_sec=4)
            self.chibi_hop(1)
        elif who in self._club:
            d = self._club[who]
            d["say"].config(text=text)
            d["say"].place(relx=0.5, y=0, anchor="n")
            self.root.after(3800, lambda: d["say"].winfo_exists() and d["say"].cget("text") == text and d["say"].place_forget())

    def fun_talk(self, lines):
        if lines and self._club:
            self.fun_say(*lines[0])
            self.root.after(4000, self.fun_talk, lines[1:])

    # ── стихи ──
    def fun_poem(self):
        if self._poem and self._poem.winfo_exists():
            self._poem.lift()
            return
        win = self._poem = tk.Toplevel(self.root)
        win.title("Напиши стих")
        win.attributes("-topmost", True)
        win.config(bg="#fff0f8", padx=20, pady=16)
        pools = {c: random.sample(w, len(w)) for c, w in WORDS.items()}
        score, poem = dict.fromkeys(WORDS, 0), []
        head = tk.Label(win, bg="#fff0f8", fg="#2b1122", font=("Segoe UI", 12, "bold"))
        info = tk.Label(win, bg="#fff0f8", fg="#a0306a", font=("Segoe UI", 10), wraplength=260, height=3)
        box = tk.Frame(win, bg="#fff0f8")
        for part in (head, box, info):
            part.pack(pady=4)

        def pick(word, who):
            score[who] += 1
            poem.append(word)
            info.config(text=f"{NAMES[who]} понравилось! ♥")
            self.fun_say(who, "♥")
            show()

        def show():
            for b in box.winfo_children():
                b.destroy()
            if len(poem) == 7:
                best = random.choice([c for c in score if score[c] == max(score.values())])
                head.config(text=f"Больше всех стих понравился: {NAMES[best]}!")
                info.config(text=", ".join(poem) + ".")
                if best == G["MEMORY"].get("character", "monika"):
                    self.fun_mood(10)
                self.fun_say(best, "Мне очень понравился твой стих!")
                tk.Button(box, text="Закрыть", command=win.destroy).pack()
                return
            head.config(text=f"Выбери слово {len(poem) + 1} из 7")
            options = [(pools[c][len(poem)], c) for c in pools]
            random.shuffle(options)
            for n, (word, who) in enumerate(options):
                tk.Button(box, text=word, width=12, bg="#ffd6ec", command=lambda w=word, c=who: pick(w, c)).grid(row=n // 2, column=n % 2, padx=4, pady=4)

        show()

    # ── общий таймер: снег, полночь, разговоры клуба ──
    def fun_tick(self, i=0):
        try:
            chibi, shown = G["is_chibi"](), self.root.winfo_viewable()
            me = G["MEMORY"].get("character", "monika")
            if self._club and (not chibi or me in self._club):
                self.fun_close_club()
                if chibi:
                    self.fun_toggle_club()
            for d in self._club.values():
                d["win"].deiconify() if shown else d["win"].withdraw()
            for layer in self._snow_layers.values():
                layer["win"].lift()
            now = datetime.datetime.now()
            if (now.month, now.day, now.hour) == (1, 1, 0) and self._greeted != now.year:
                self._greeted = now.year
                self.show_bubble("🎆 " + NY[me], auto_hide_sec=30)
                for c in self._club:
                    self.fun_say(c, NY[c])
            if self._club and i % 90 == 45:
                self.fun_talk(random.choice(TALKS))
        finally:
            self.root.after(500, self.fun_tick, i + 1)

    def fun_snow(self):
        """Снег точками: прозрачное окно над каждой чиби, точки только двигаются."""
        try:
            on = G["is_chibi"]() and self.root.winfo_viewable() and newyear()
            hosts = [self.root] + [d["win"] for d in self._club.values()] if on else []
            for host in [h for h in self._snow_layers if h not in hosts]:
                self._snow_layers.pop(host)["win"].destroy()
            for host in hosts:
                layer = self._snow_layers.get(host) or self._snow_new(host)
                w, h = host.winfo_width(), host.winfo_height()
                geo = f"{w}x{h}+{host.winfo_x()}+{host.winfo_y()}"
                if geo != layer["geo"]:
                    layer["geo"] = geo
                    layer["win"].geometry(geo)
                for dot in layer["dots"]:
                    item, x, y, r, speed, phase = dot
                    y = (y + speed) % 1.0
                    dot[2] = y
                    px = x * w + math.sin(y * 9 + phase) * 6
                    layer["canvas"].coords(item, px - r, y * h - r, px + r, y * h + r)
        finally:
            self.root.after(33, self.fun_snow)

    def _snow_new(self, host):
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        try:
            win.attributes("-transparentcolor", G["TRANS_KEY"])
        except tk.TclError:
            pass
        canvas = tk.Canvas(win, bg=G["TRANS_KEY"], highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True)
        dots = []
        for _ in range(22):
            r = random.choice((1.5, 2, 2, 2.5))
            item = canvas.create_oval(0, 0, 0, 0, fill="#ffffff", outline="#b8d8f5")
            dots.append([item, random.random(), random.random(), r, r * 0.0022, random.random() * 6])
        layer = self._snow_layers[host] = {"win": win, "canvas": canvas, "dots": dots, "geo": ""}
        return layer
