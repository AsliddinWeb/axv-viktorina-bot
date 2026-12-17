# AXV test bot — 8-sinf Computer Science Foundation

O‘quvchilar yakuniy imtihonga mustaqil tayyorlanishi uchun Telegram bot.

- **567 ta savol**: axvhub.uz dagi 36 ta dars testi (10 tadan) va 12 ta haftalik test (20 tadan),
  takrorlar olib tashlangan + yakuniy imtihon namunasidagi 25 ta savol.
- Har bir savol 3 darajaga ajratilgan: 🟢 **easy** (Oson), 🟡 **medium** (O‘rta), 🔴 **medium_plus** (O‘rta+).
- Hisobli savollar (birliklar, AND/OR, qoldiq `%`, sikllar, amallar tartibi) har safar **yangi sonlar bilan generatsiya** qilinadi.
- Savollar Telegram **quiz** ko‘rinishida: variant tanlanganda to‘g‘ri/xato darhol animatsiya bilan ko‘rinadi, keyin izoh 💡 chiqadi.

## Bot qanday ishlaydi

1. `/start` → **guruh** (tugmalar) → **ism familiya** → **kontakt** (tugma orqali, faqat o‘z raqami).
2. Menyu: **📝 Test ishlash** (ustida, keng), pastida **👤 Profil | 📊 Natijalarim**.
3. **📝 Test ishlash** bosilganda menyusiz, darhol yakuniy imtihon namunasidek **aralash test** boshlanadi:
   25 savol, turli mavzu va darajalar namuna PDF dagi tartibda (har biri 3 ball, jami 75).
   Savollar har safar yangidan tanlanadi. Tugallanmagan test bo‘lsa: “Davom ettirish” yoki “Yangi test”.
4. Har savol tepasida: `3/25 · 🟡 O‘rta (medium)` va mavzu nomi. Javobdan keyin “✅ To‘g‘ri!” yoki
   “❌ Xato. To‘g‘ri javob: …”, oxirida ball, baho (86/71/56 chegaralari), darajalar bo‘yicha natija va
   **takrorlash kerak bo‘lgan mavzular**, Telegram xabar effekti bilan.
5. **🏆 Reyting** (pastki tugma) — eng ko‘p test ishlaganlar: ism familiya, guruh, testlar soni, o‘rtacha va eng yaxshi natija, o‘quvchining o‘z o‘rni.
6. **Natijalarim** — o‘rtacha va eng yaxshi natija, darajalar bo‘yicha aniqlik, eng ko‘p xato qilingan mavzular, oxirgi 10 ta test.
7. O‘qituvchi (`ADMIN_IDS`): `/stat` — guruhlar statistikasi, `/export` — barcha natijalar CSV (Excel’da ochiladi).

## Serverga o‘rnatish

Talab: Docker va Docker Compose; `axvbot.neonsoft.uz` va `www.axvbot.neonsoft.uz` uchun DNS **A yozuvi** server IP manziliga qaragan; 80 va 443 portlar ochiq.

```bash
git clone … axv-test-bot && cd axv-test-bot     # yoki papkani serverga ko‘chiring
cp .env.example .env
nano .env        # BOT_TOKEN, WEBHOOK_SECRET (openssl rand -hex 32), ADMIN_IDS, GROUPS
docker compose up -d --build
docker compose logs -f bot                       # "Webhook: https://axvbot.neonsoft.uz/webhook" chiqishi kerak
```

Caddy ikkala domen uchun HTTPS sertifikatini o‘zi oladi. Bot ishga tushganda webhook’ni o‘zi o‘rnatadi
(`https://axvbot.neonsoft.uz/webhook`, maxfiy token bilan). Tekshirish: `https://axvbot.neonsoft.uz/` → `{"ok":true,...}`.

**Serverda allaqachon nginx bo‘lsa** (80/443 band): Caddy ishlatilmaydi.

```bash
docker compose -f docker-compose.nginx.yml up -d --build      # bot 127.0.0.1:8197 da
cp deploy/nginx.conf /etc/nginx/sites-available/axvbot.neonsoft.uz
ln -s /etc/nginx/sites-available/axvbot.neonsoft.uz /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx
certbot --nginx -d axvbot.neonsoft.uz -d www.axvbot.neonsoft.uz
docker compose -f docker-compose.nginx.yml restart bot        # webhook HTTPS bilan qayta o'rnatiladi
```

**Kompyuterda sinash** (domensiz): `.env` da `MODE=polling` qiling va `docker compose up bot` ni ishga tushiring.

Telegram ID ni bilish: botga `/start` bosib, so‘ng @userinfobot dan ID ni oling.

## Savollar bazasini yangilash

```bash
python tools/build_questions.py     # axvhub.uz dan qayta yig‘adi → data/questions.json
docker compose up -d --build
```

Darajalar `tools/build_questions.py` dagi `EASY` va `PLUS` ro‘yxatlarida (qolgani medium).
Namunaviy imtihon tartibi `app/bank.py` dagi `EXAM_SLOTS` da.

## Tuzilishi

```
app/main.py      FastAPI: webhook (maxfiy token tekshiriladi), ishga tushganda set_webhook
app/handlers.py  ro‘yxatdan o‘tish, menyu, quiz, natijalar, admin
app/bank.py      savollar, generatorlar, test tuzish
app/db.py        SQLite (/data/bot.db)
data/questions.json
tests/           pytest: to‘liq oqim (soxta Telegram bilan) va savollar banki
```
