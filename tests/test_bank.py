import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.bank import EXAM_SLOTS, GENERATORS, Bank  # noqa: E402

B = Bank.load(os.path.join(os.path.dirname(__file__), "..", "data", "questions.json"))


def check(q):
    assert len(q.options) == 4 and len(set(q.options)) == 4, q
    assert 0 <= q.correct < 4 and len(q.q) <= 250 and all(len(o) <= 100 for o in q.options), q
    assert len(q.explanation) <= 200


def test_bank_size():
    assert len(B.questions) == 567
    c = Counter(q.level for q in B.questions)
    assert c["easy"] > 80 and c["medium_plus"] > 80
    for q in B.questions:
        check(q)


def test_exam_like_sample():
    for seed in range(200):
        r = random.Random(seed)
        qs = B.exam(r)
        assert len(qs) == 25
        assert [q.level for q in qs] == [lv for _, lv, _ in EXAM_SLOTS]
        assert len({q.grp for q in qs if not q.id.startswith("gen")}) == sum(not q.id.startswith("gen") for q in qs)
        for q in qs:
            check(q)


def test_levels_and_weeks():
    for seed in range(100):
        r = random.Random(seed)
        for lv in ("easy", "medium", "medium_plus"):
            qs = B.by_level(lv, rnd=r)
            assert len(qs) == 10 and all(q.level == lv for q in qs)
        for w in range(1, 13):
            qs = B.by_week(w, rnd=r)
            assert len(qs) == 20 and all(q.week == w for q in qs), (w, [q.week for q in qs])
            assert len({q.id for q in qs}) == 20


def test_generators_correct():
    r = random.Random(7)
    for _ in range(3000):
        for name, g in GENERATORS.items():
            q = g(r)
            check(q)
            ans = q.options[q.correct]
            if name == "units":
                v, big, _, small = q.q.split()[0], q.q.split()[1], 0, q.q.split()[3]
                k = int(q.q.split("= ")[1].split()[0])
                assert float(ans.split()[0]) == float(v) * k
            if name == "logic":
                x = int(q.q.split()[2])
                expr = q.q.split("bo‘lsa, ")[1].split(" ifodasining")[0].replace("AND", "and").replace("OR", "or")
                assert (ans == "Rost (true)") == eval(expr, {"x": x})
            if name == "arith":
                assert int(ans) == eval(q.q.split(" ifoda")[0])
