"""Savollar bazasini yig'adi: axvhub.uz dagi 36 ta dars testi (10 tadan) va
12 ta haftalik test (20 tadan), hamda yakuniy imtihon namunasi (25 ta).
Natija: data/questions.json

Ishga tushirish:  python tools/build_questions.py
"""
import html, json, pathlib, re, urllib.request
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / "tools" / ".cache"
URL = "https://axvhub.uz/slaydlar/8-sinf-cs/hafta-{w:02d}/{f}.html"

LESSONS = [
    "Zamonaviy kompyuterlar va arxitekturasi", "Operatsion tizimlar va Windows",
    "Axborot o‘lchov birliklari, fayllar, tezkor tugmalar", "Asosiy va qo‘shimcha qurilmalar",
    "Internet, brauzer va elektron pochta", "Kompyuter xavfsizligi va antivirus",
    "Klaviaturada tez yozish", "Raqamli savodxonlik va madaniyat", "Raqamli transformatsiya",
    "Internet qanday ishlaydi (IP, DNS, HTTP)", "Bulutli xizmatlar (1/3)", "Bulutli xizmatlar (2/3)",
    "Bulutli xizmatlar (3/3)", "Git va GitHub (1/4)", "Git va GitHub (2/4)", "Git va GitHub (3/4)",
    "Git va GitHub (4/4)", "Zamonaviy IT yo‘nalishlari", "Kiberxavfsizlik va shaxsiy ma’lumotlar",
    "Algoritm va algoritmik fikrlash", "Flowgorithm interfeysi", "Dasturlash tushunchalari",
    "O‘zgaruvchilar va ma’lumot turlari", "Chiziqli algoritmlar", "Tarmoqlanuvchi algoritmlar (1/2)",
    "Tarmoqlanuvchi algoritmlar (2/2)", "Takrorlanuvchi algoritmlar (1/2)",
    "Takrorlanuvchi algoritmlar (2/2)", "Kalkulyator loyihasi (1/2)", "Kalkulyator loyihasi (2/2)",
    "Talaba baholash tizimi (1/2)", "Talaba baholash tizimi (2/2)", "Mini bankomat (1/2)",
    "Mini bankomat (2/2)", "Login va parol tizimi", "Yakuniy takrorlash",
]

# Darajalar: savollar o'qib chiqilib qo'lda belgilangan (axvhub tartibidagi noyob savol raqamlari).
# easy — ta'rif yoki bitta faktni eslash; medium_plus — hisob, kodni kuzatish, murakkab vaziyat;
# qolgani — medium.
EASY = {1, 5, 8, 11, 13, 21, 22, 23, 24, 25, 31, 32, 33, 34, 43, 51, 52, 58, 61, 63, 81, 101, 111,
        113, 115, 121, 125, 134, 153, 155, 161, 165, 166, 172, 173, 179, 185, 186, 193, 194, 195, 196,
        197, 198, 199, 242, 249, 250, 251, 252, 254, 255, 259, 260, 269, 270, 271, 278, 282, 283, 289,
        290, 304, 314, 316, 317, 318, 320, 325, 328, 338, 341, 342, 343, 344, 351, 352, 353, 354, 355,
        371, 373, 382, 383, 384, 385, 394, 395, 396, 504, 527, 528, 531, 535}
PLUS = {3, 10, 20, 30, 44, 48, 49, 67, 68, 80, 91, 98, 100, 120, 130, 141, 148, 149, 157, 158, 167,
        177, 183, 187, 210, 211, 212, 227, 228, 233, 262, 312, 313, 326, 327, 329, 347, 358, 359, 364,
        365, 366, 367, 370, 375, 378, 391, 403, 404, 406, 407, 408, 409, 412, 413, 415, 418, 421, 423,
        428, 433, 434, 441, 442, 443, 455, 461, 462, 463, 466, 475, 483, 488, 491, 495, 496, 497, 498,
        500, 508, 509, 510, 515, 517, 520, 522, 523, 526, 529, 530, 533, 534, 536, 539, 540}

# Yakuniy imtihon namunasi (8-sinf_Computer_Science_Foundation_NAMUNA.pdf): savol, variantlar,
# to'g'ri javob, daraja, dars raqami.
NAMUNA = [
 ("DNS qanday vazifani bajaradi?", ["Internet ulanish tezligini sezilarli darajada oshirib beradigan tizim", "Domen nomini IP manzilga aylantiradi", "Internet tezligini oshiradi", "Faylni shifrlaydi"], 1, "easy", 10),
 ("IP manzil nima uchun kerak?", ["Musiqa tinglash uchun", "Fayllarni shifrlab, ruxsatsiz kirishdan himoya qilish uchun kerak", "Tarmoqdagi qurilmani aniqlash uchun", "Faylni o‘chirish uchun"], 2, "easy", 10),
 ("Operatsion tizim nima qiladi?", ["Faqat o‘yin o‘ynaydi", "Qurilma resurslari va dasturlarni boshqaradi", "Faqat internetga ulanish va brauzerni ishga tushirish uchun xizmat qiladi", "Faqat internetga ulaydi"], 1, "easy", 2),
 ("Klaviatura qanday turdagi qurilma?", ["Ma'lumotni doimiy saqlab turadigan ichki xotira qurilmasi", "Chiqarish qurilmasi", "Kiritish (input) qurilmasi", "Tarmoq qurilmasi"], 2, "medium", 4),
 ("Monitor qanday turdagi qurilma?", ["Kiritish qurilmasi", "Chiqarish (output) qurilmasi", "Xotira qurilmasi", "Foydalanuvchidan ma'lumot qabul qiluvchi kiritish qurilmasi"], 1, "medium", 4),
 ("1 kilobayt (KB) necha baytga teng?", ["1000 bit", "1024 bayt", "100 bayt", "1024 KB"], 1, "medium", 3),
 ("Algoritm nima?", ["Masalani yechishning aniq, tartibli qadamlari", "Dasturning qanday nomlanishini bildiruvchi maxsus texnik atama", "Tasodifiy harakatlar to‘plami", "Dasturning nomi"], 0, "medium", 20),
 ("Algoritm qanday xususiyatga ega bo‘lishi kerak?", ["Aniq, tushunarli va natijali", "Cheksiz davom etadigan", "Noaniq va chalkash", "Faqat bir odamga ma’lum"], 0, "medium", 20),
 ("x = 8 bo‘lsa, (x > 5) AND (x < 10) ifodasining qiymati qanday?", ["Rost (true)", "Noma’lum", "Yolg‘on (false)", "Xato"], 0, "medium_plus", 26),
 ("x = 3 bo‘lsa, (x > 5) OR (x == 3) ifodasining qiymati qanday?", ["Yolg‘on (false)", "Noma’lum", "Rost (true)", "Xato"], 2, "medium_plus", 26),
 ("Flowchartda to‘rtburchak (process) belgisi nimani bildiradi?", ["Shart (qaror) bosqichini", "Boshlanish yoki tugashni", "Amal yoki hisob-kitob bosqichini", "Dastur boshlanishi yoki tugashini bildiruvchi maxsus belgi"], 2, "medium", 21),
 ("Flowchartda romb (diamond) belgisi nimani bildiradi?", ["Dastur boshlanishini", "Natija chiqarishni", "Oddiy amalni", "Shart (qaror) bosqichini"], 3, "medium", 25),
 ("Sikl (loop) nima uchun ishlatiladi?", ["Amalni bir necha marta takrorlash uchun", "Dasturni butunlay to'xtatib qo'yish uchun ishlatiladigan amal", "Dasturni to‘xtatish uchun", "Faylni ochish uchun"], 0, "medium", 27),
 ("1 dan 5 gacha bo‘lgan sonlar yig‘indisi nechaga teng?", ["20", "10", "12", "15"], 3, "medium", 27),
 ("Shart operatori (if) nima qiladi?", ["Har qanday holatda ham doimo bir xil amalni bajaraveradi", "Faylni o‘chiradi", "Shartga qarab turli yo‘lni tanlaydi", "Doim bir xil ishni bajaradi"], 2, "medium", 25),
 ("O‘zgaruvchi (variable) nima?", ["O‘zgarmas doimiy son", "Dasturning nomi", "Qiymat saqlanadigan nomlangan joy", "Qiymati hech qachon o'zgarmaydigan doimiy son yoki konstanta"], 2, "medium", 23),
 ("Kuchli parol qanday bo‘lishi kerak?", ["Uzun, harf, raqam va belgilardan iborat", "Imkon qadar qisqa va tez eslab qolishga oson bo'lishi kerak", "Faqat ismdan iborat", "Tug‘ilgan sana"], 0, "easy", 19),
 ("Nega har bir sayt uchun alohida parol kerak?", ["Internet tezlashishi uchun", "Parollarni tezroq eslab qolish va kiritishni osonlashtirish uchun", "Parol tez yodlanishi uchun", "Bir parol sizsa, boshqa hisoblar himoyalanadi"], 3, "medium", 19),
 ("Fishing (phishing) nima?", ["Aldab, maxfiy ma’lumot olishga urinish", "Dasturni yangilash", "Fayllarning zaxira nusxasini xavfsiz joyda saqlash jarayoni", "Internetni tezlashtirish"], 0, "medium", 19),
 ("Raqamli iz (digital footprint) nima?", ["Internet tezligi", "Qurilmaning texnik modeli va ichki xotira hajmi haqidagi ma'lumot", "Faylning hajmi", "Internetda qoldirgan ma’lumotlaringiz izi"], 3, "medium", 8),
 ("Shubhali havola kelsa nima qilish to‘g‘ri?", ["Ochmaslik va manbani tekshirish", "Do‘stga yuborish", "Darhol ochib, parolingizni kiritib, havolani tekshirib ko'rish", "Parol kiritib ko‘rish"], 0, "medium", 19),
 ("RAM (operativ xotira) nima qiladi?", ["Fayllarni doimiy ravishda diskda saqlab turadigan asosiy qism", "Ishlayotgan dastur ma’lumotini vaqtincha saqlaydi", "Fayllarni doimiy saqlaydi", "Ekranga tasvir chiqaradi"], 1, "medium", 1),
 ("Fayl kengaytmasi (.jpg, .txt) nimani bildiradi?", ["Faylning hajmini", "Faylning rangini", "Yaratilgan sanani", "Faylning turini"], 3, "medium", 3),
 ("Brauzer nima uchun ishlatiladi?", ["Faylni o‘chirish uchun", "Internet saytlarini ochish uchun", "Hisob-kitob qilish uchun", "Hujjatlarda hisob-kitob va jadval tuzish uchun ishlatiladi"], 1, "easy", 5),
 ("Hujjatni boshqalarga ulashganda xavfsizlik uchun nima yaxshi?", ["Hammaga tahrir ruxsatini berish", "Havolani hamma odamga ochiq tarqatib, to'liq tahrir ruxsatini berish", "Parolni ham birga yuborish", "Faqat kerakli odamlarga, minimal ruxsat berish"], 3, "medium_plus", 12),
]

# Haftalik testdagi savollarning darsi (avtomatik biriktirish adashgan joylar, qo'lda)
LESSON_FIX = {
    "Start menyusining vazifasi": 2, "Oyna burchagidagi": 2, "Barcha ochiq oynalarni bir zumda": 2,
    "Dasturni to'g'ri o'chirish yo'li": 2, "Oxirgi bajarilgan amalni bekor": 3, "Papkadagi barcha fayllarni": 3,
    "1 daqiqalik MP3": 3, "Gmail kabi xizmatlarda": 5, "Windows 10 va 11 ga integratsiyalangan": 6,
    "Faqat fleshkaning o'zini": 6, "Elektron xatga biriktirilgan .vbs": 6, "«Bir xabarda bitta fikr»": 8,
    "Raqamli transformatsiyadagi kiberxavfsizlik": 9, "Qaysi biri raqamli transformatsiyaning": 9,
    "DX dagi «kiberxavfsizlik": 9, "GitHub 2018-yildan": 14, "Public repository'ni": 14,
    "GitHub akkaunti uchun": 14, "Ochiq README'ga": 14, "Windows'da Git bilan": 14, "working tree clean": 14,
    "Quyidagi o'zgaruvchi nomlaridan": 23, "Son 10 dan katta va 100 dan": 26, "Kodni xatosiz va tushunarli": 36,
    "Login va parolni tekshirish tizimida qaysi mantiqiy amal": 36, "Parol tekshirishda urinishlar sonini": 36,
    "Bankomat dasturida balansdan ortiq": 36,
}

clean = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
words = lambda s: set(re.findall(r"[a-zA-Z0-9]{4,}", s.lower()))


def fetch(w, f):
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f"h{w:02d}-{f}.html"
    if not p.exists():
        req = urllib.request.Request(URL.format(w=w, f=f), headers={"User-Agent": "Mozilla/5.0"})
        p.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    t = p.read_text(encoding="utf-8")
    return json.loads(re.search(r'<script type="application/json" id="qdata">(.*?)</script>', t, re.S).group(1))


def main():
    raw = []
    for w in range(1, 13):
        for d in (1, 2, 3):
            raw += [dict(q, week=w, lesson=(w - 1) * 3 + d, src=f"hafta-{w:02d}/dars-{d}") for q in fetch(w, f"dars-{d}-test")]
        raw += [dict(q, week=w, lesson=None, src=f"hafta-{w:02d}/hafta-test") for q in fetch(w, "hafta-test")]
    assert len(raw) == 600, len(raw)
    seen, out = set(), []
    for r in raw:
        key = clean(r["q"]).lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(dict(q=clean(r["q"]), o=[clean(x) for x in r["o"]], a=r["a"], e=clean(r.get("e", "")),
                        week=r["week"], lesson=r["lesson"], src=r["src"]))
    for n, q in enumerate(out, 1):
        q["id"] = f"ax{n:03d}"
        q["level"] = "easy" if n in EASY else "medium_plus" if n in PLUS else "medium"
    # Haftalik testdagi yangi savollarni shu haftaning eng o'xshash darsiga biriktiramiz
    # (umumiy so'zlarning og'irligi kam: idf)
    import math
    txt = lambda x: " ".join([x["q"], *x["o"], x["e"]])
    df = Counter(w for x in out for w in words(txt(x)))
    idf = lambda w: math.log(len(out) / df[w])
    for q in out:
        if q["lesson"] is None:
            qw = words(q["q"] + " " + q["o"][q["a"]] + " " + q["e"])
            best = []
            for L in range((q["week"] - 1) * 3 + 1, q["week"] * 3 + 1):
                lw = Counter(w for x in out if x["lesson"] == L for w in words(txt(x)))
                best.append((sum(idf(w) * min(lw[w], 3) for w in qw), L))
            q["lesson"] = max(best)[1]
            fix = [L for k, L in LESSON_FIX.items() if q["q"].startswith(k)]
            if fix:
                q["lesson"] = fix[0]
    assert sum(any(q["q"].startswith(k) for k in LESSON_FIX) for q in out) == len(LESSON_FIX)
    for n, (t, o, a, lv, L) in enumerate(NAMUNA, 1):
        out.append(dict(id=f"nm{n:02d}", q=t, o=o, a=a, e="", week=(L - 1) // 3 + 1, lesson=L, src="namuna", level=lv))
    # Deyarli bir xil savollarni bitta guruhga yig'amiz (bitta testda ikkalasi tushmasin)
    grp = {}
    for i, q in enumerate(out):
        q["grp"] = q["id"]
        ka, wq = clean(q["o"][q["a"]]).lower(), words(q["q"])
        for p in out[:i]:
            wp = words(p["q"])
            same_ans = clean(p["o"][p["a"]]).lower() == ka
            sim = len(wq & wp) / max(1, len(wq | wp))
            if len(wq | wp) >= 3 and ((same_ans and sim >= .34) or sim >= .75):
                q["grp"] = p["grp"]; break
    for q in out:
        q["topic"] = LESSONS[q["lesson"] - 1]
        assert len(q["o"]) == 4 and 0 <= q["a"] < 4 and len(set(q["o"])) == 4, q
        assert len(q["q"]) <= 250 and all(len(x) <= 100 for x in q["o"]) and len(q["e"]) <= 200, q["id"]
    (ROOT / "data" / "questions.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "savol;", Counter(q["level"] for q in out), "; guruhlar:", len({q["grp"] for q in out}))


if __name__ == "__main__":
    main()
