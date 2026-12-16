"""Savollar banki va test tuzuvchi.

Uch daraja: easy (Oson), medium (O'rta), medium_plus (O'rta+).
Bazadagi savollardan tashqari hisob-kitobli savollar har safar yangi sonlar bilan
generatsiya qilinadi (birliklar, AND/OR, qoldiq, sikl, amallar tartibi).
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path

LEVELS = {
    "easy": ("🟢", "Oson", "easy"),
    "medium": ("🟡", "O‘rta", "medium"),
    "medium_plus": ("🔴", "O‘rta+", "medium_plus"),
}
ORDER = ["easy", "medium", "medium_plus"]


def level_label(level: str) -> str:
    icon, name, code = LEVELS[level]
    return f"{icon} {name} ({code})"


@dataclass
class Question:
    id: str
    q: str
    options: list[str]
    correct: int
    level: str
    lesson: int = 0
    week: int = 0
    topic: str = ""
    explanation: str = ""
    grp: str = ""
    src: str = ""

    def shuffled(self, rnd: random.Random) -> "Question":
        idx = list(range(len(self.options)))
        rnd.shuffle(idx)
        return Question(self.id, self.q, [self.options[i] for i in idx], idx.index(self.correct), self.level,
                        self.lesson, self.week, self.topic, self.explanation, self.grp, self.src)


# --------------------------------------------------------------------------- generatorlar
def _fmt(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else str(x)


def _mk(rnd, kind, level, lesson, q, correct, wrong, expl) -> Question:
    opts = [str(correct)]
    for w in wrong:
        w = str(w)
        if w not in opts:
            opts.append(w)
    filler = ["Xato", "Noma’lum", "0", "Javob yo‘q"]
    while len(opts) < 4:
        f = filler.pop(0)
        if f not in opts:
            opts.append(f)
    opts = opts[:4]
    return Question(f"gen:{kind}:{rnd.randrange(10**9)}", q, opts, 0, level, lesson, (lesson - 1) // 3 + 1,
                    "", expl, f"gen:{kind}", "gen")


UNITS = [("GB", "MB", 1024), ("MB", "KB", 1024), ("KB", "bayt", 1024), ("TB", "GB", 1024), ("bayt", "bit", 8)]


def gen_units(rnd):
    big, small, k = rnd.choice(UNITS)
    v = rnd.choice([2, 3, 4, 8, 0.5, 1.5, 2.5]) if k == 1024 else rnd.choice([2, 4, 5, 16, 32])
    r = v * k
    wrong = [_fmt(v * 1000) + " " + small, _fmt(r * 2) + " " + small, _fmt(v * (100 if k == 1024 else 10)) + " " + small]
    q = f"{_fmt(v)} {big} necha {small} ga teng? (1 {big} = {k} {small})"
    return _mk(rnd, "units", "medium", 3, q, f"{_fmt(r)} {small}", wrong, f"{_fmt(v)} × {k} = {_fmt(r)} {small}.")


TRUE, FALSE = "Rost (true)", "Yolg‘on (false)"


def gen_logic(rnd):
    x = rnd.randint(1, 20)
    a = rnd.randint(1, 15)
    b = a + rnd.randint(2, 8)
    c = rnd.randint(1, 20)
    parts = [(f"x > {a}", x > a), (f"x < {b}", x < b), (f"x == {c}", x == c), (f"x >= {a}", x >= a),
             (f"x <= {b}", x <= b), (f"x != {c}", x != c)]
    (s1, v1), (s2, v2) = rnd.sample(parts, 2)
    op = rnd.choice(["AND", "OR"])
    val = (v1 and v2) if op == "AND" else (v1 or v2)
    yn = lambda v: "rost" if v else "yolg‘on"
    q = f"x = {x} bo‘lsa, ({s1}) {op} ({s2}) ifodasining qiymati qanday?"
    expl = f"{s1} → {yn(v1)}, {s2} → {yn(v2)}. {op} natijasi: {yn(val)}."
    return _mk(rnd, "logic", "medium_plus", 26, q, TRUE if val else FALSE,
               [FALSE if val else TRUE, "Noma’lum", "Xato"], expl)


def gen_mod(rnd):
    m = rnd.choice([2, 3, 4, 5, 10])
    n = rnd.randint(m + 2, 60)
    r = n % m
    if m == 2 and rnd.random() < .5:
        q = f"son = {n} bo‘lsa, son % 2 == 0 sharti nimani qaytaradi?"
        return _mk(rnd, "mod", "medium_plus", 25, q, "True (son juft)" if r == 0 else "False (son toq)",
                   ["False (son toq)" if r == 0 else "True (son juft)", f"{n // 2}", "Xato"],
                   f"{n} % 2 = {r}. Qoldiq 0 bo‘lsa — juft, aks holda — toq.")
    return _mk(rnd, "mod", "medium_plus", 25, f"{n} % {m} amalining natijasi nechaga teng?", r,
               [n // m, (r + 1) % m if (r + 1) % m != r else r + 2, m, round(n / m, 2)],
               f"{n} ni {m} ga bo‘lsak, butun qismi {n // m}, qoldiq {r}. % qoldiqni beradi.")


def gen_loop(rnd):
    kind = rnd.choice(["sum", "count", "while"])
    if kind == "sum":
        n = rnd.randint(4, 10)
        s = n * (n + 1) // 2
        q = f"sum = 0\nFor i = 1 … {n} (qadam 1)\n    sum = sum + i\nOutput sum\nEkranga nima chiqadi?"
        return _mk(rnd, "loop", "medium", 27, q, s, [s - n, s + n + 1, n], f"1 + 2 + … + {n} = {s}.")
    if kind == "count":
        a = rnd.randint(0, 3)
        st = rnd.choice([2, 3, 5])
        b = a + st * rnd.randint(3, 6)
        cnt = (b - a) // st + 1
        q = f"For i = {a} … {b} (qadam {st}) sikli necha marta takrorlanadi?"
        vals = ", ".join(str(v) for v in range(a, b + 1, st))
        return _mk(rnd, "loop", "medium_plus", 27, q, f"{cnt} marta",
                   [f"{cnt - 1} marta", f"{b - a} marta", f"{b} marta"], f"i qiymatlari: {vals} — jami {cnt} ta.")
    n = rnd.randint(3, 8)
    k = rnd.choice([1, 2])
    cnt = len(range(1, n + 1, k))
    q = f"i = 1\nWhile i <= {n}\n    Output i\n    i = i + {k}\nSikl necha marta aylanadi?"
    return _mk(rnd, "loop", "medium_plus", 28, q, f"{cnt} marta",
               [f"{cnt + 1} marta", f"{max(1, cnt - 1)} marta", "Cheksiz"],
               f"i: {', '.join(str(v) for v in range(1, n + 1, k))}. Keyingi qiymatda shart yolg‘on bo‘ladi.")


def gen_arith(rnd):
    a, b, c = rnd.randint(2, 9), rnd.randint(2, 9), rnd.randint(2, 6)
    form = rnd.choice(["a + b * c", "(a + b) * c", "a * b - c", "a + b * c - a"])
    expr = form.replace("a", str(a)).replace("b", str(b)).replace("c", str(c))
    val = eval(expr)
    ltr = {"a + b * c": (a + b) * c, "(a + b) * c": a + b * c, "a * b - c": a * (b - c),
           "a + b * c - a": (a + b) * c - a}[form]
    return _mk(rnd, "arith", "medium", 24, f"{expr} ifodaning natijasi nechaga teng?", val,
               [ltr, val + c, val - 1], "Avval qavs, keyin * va /, oxirida + va − bajariladi.")


GENERATORS = {"units": gen_units, "logic": gen_logic, "mod": gen_mod, "loop": gen_loop, "arith": gen_arith}
GEN_BY_LESSON = {3: "units", 24: "arith", 25: "mod", 26: "logic", 27: "loop", 28: "loop"}

# Namunaviy imtihon (PDF namunasi) tartibi: har bir o'rin — qaysi darslardan va qaysi darajada.
# (darslar, daraja, generator yoki None)
EXAM_SLOTS = [
    ({10}, "easy", None), ({10, 5}, "easy", None), ({2}, "easy", None),
    ({4, 1}, "medium", None), ({4}, "medium", None), ({3}, "medium", "units"),
    ({20}, "medium", None), ({20, 22}, "medium", None),
    ({26, 25}, "medium_plus", "logic"), ({26}, "medium_plus", "logic"),
    ({21, 22}, "medium", None), ({25, 26}, "medium", None), ({27, 28}, "medium", None),
    ({27, 28, 29, 30}, "medium", "loop"), ({25, 26, 31, 32}, "medium", None), ({23, 24}, "medium", "arith"),
    ({19, 6}, "easy", None), ({19, 6, 35}, "medium", None), ({19, 6}, "medium", None),
    ({8, 9}, "medium", None), ({19, 6, 5}, "medium", None), ({1}, "medium", None),
    ({3}, "medium", None), ({5, 10}, "easy", None), ({11, 12, 13}, "medium_plus", None),
]


@dataclass
class Bank:
    questions: list[Question] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> "Bank":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls([Question(d["id"], d["q"], d["o"], d["a"], d["level"], d["lesson"], d["week"], d["topic"],
                             d.get("e", ""), d.get("grp", d["id"]), d.get("src", "")) for d in data])

    def count(self, **flt) -> int:
        return len(self._pool(**flt))

    def _pool(self, lessons=None, level=None, week=None):
        return [q for q in self.questions
                if (lessons is None or q.lesson in lessons) and (level is None or q.level == level)
                and (week is None or q.week == week)]

    def _pick(self, rnd, pool, used_grp):
        pool = [q for q in pool if q.grp not in used_grp]
        return rnd.choice(pool) if pool else None

    # -- testlar -------------------------------------------------------------
    def exam(self, rnd: random.Random | None = None) -> list[Question]:
        """Namuna kabi: 25 savol, o'sha tartib va darajalar."""
        rnd = rnd or random.Random()
        out, used = [], set()
        for lessons, level, gen in EXAM_SLOTS:
            q = None
            if gen and rnd.random() < .5:
                q = GENERATORS[gen](rnd)
                q.level = level
            for flt in ({"lessons": lessons, "level": level}, {"lessons": lessons},
                        {"level": level}, {}):
                if q:
                    break
                q = self._pick(rnd, self._pool(**flt), used)
            used.add(q.grp)
            out.append(q)
        return self._finish(rnd, out)

    def by_level(self, level: str, n: int = 10, rnd: random.Random | None = None) -> list[Question]:
        rnd = rnd or random.Random()
        pool = self._pool(level=level)
        out, used = [], set()
        n_gen = {"easy": 0, "medium": 2, "medium_plus": 3}[level]
        while len(out) < n - n_gen:
            q = self._pick(rnd, pool, used)
            if not q:
                break
            used.add(q.grp); out.append(q)
        for _ in range(200):  # mos darajadagi generatsiya savolini topguncha
            if len(out) >= n:
                break
            g = GENERATORS[rnd.choice(list(GENERATORS))](rnd)
            if g.level == level:
                out.append(g)
        out.sort(key=lambda q: (q.lesson, rnd.random()))
        return self._finish(rnd, out)

    def by_week(self, week: int, n: int = 20, rnd: random.Random | None = None) -> list[Question]:
        rnd = rnd or random.Random()
        out, used = [], set()
        per = {"easy": 5, "medium": 10, "medium_plus": 5}
        for lv in ORDER:
            for _ in range(per[lv]):
                q = self._pick(rnd, self._pool(week=week, level=lv), used)
                if q:
                    used.add(q.grp); out.append(q)
        gen_lessons = [L for L in GEN_BY_LESSON if (L - 1) // 3 + 1 == week]
        while len(out) < n:
            q = self._pick(rnd, self._pool(week=week), used)
            if not q and gen_lessons:
                q = GENERATORS[GEN_BY_LESSON[rnd.choice(gen_lessons)]](rnd)
            if not q:
                break
            used.add(q.grp); out.append(q)
        out.sort(key=lambda q: (ORDER.index(q.level), q.lesson))
        return self._finish(rnd, out[:n])

    def _finish(self, rnd, qs):
        res = []
        for q in qs:
            s = q.shuffled(rnd)
            if not s.topic:
                s.topic = next((x.topic for x in self.questions if x.lesson == s.lesson), "")
            res.append(s)
        return res
