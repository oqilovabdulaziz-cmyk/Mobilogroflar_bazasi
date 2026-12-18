import os, json, html
from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M
from telegram.ext import (Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ConversationHandler, filters)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN = int(os.environ["ADMIN_ID"])
URL = os.environ["RENDER_EXTERNAL_URL"]
PORT = int(os.environ.get("PORT", 10000))
DB = "data.json"
ASK = 0

FIELDS = [
    ("name", "Ismingiz?"),
    ("city", "Qaysi shaharda ishlaysiz?"),
    ("exp", "Necha yillik tajribangiz bor?"),
    ("serv", "Qanday xizmatlar qilasiz? (Reels, Stories, montaj...)"),
    ("price", "Narxlaringiz? (masalan: Reels - 200 000 so'm)"),
    ("insta", "Portfolio uchun Instagram havolangiz?"),
    ("contact", "Aloqa uchun telefon yoki @username?"),
]

def load():
    try:
        with open(DB, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save(d):
    with open(DB, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)

def card(f):
    return (f"👤 {f['name']}\n📍 {f['city']}\n⏱ Tajriba: {f['exp']}\n"
            f"🎬 Xizmatlar: {f['serv']}\n💰 Narx: {f['price']}\n"
            f"📸 {f['insta']}\n📞 {f['contact']}")

def menu():
    return M([[B("🎥 Mobilograf topish", callback_data="find")],
              [B("📝 Mobilograf bo'lib qo'shilish", callback_data="join")]])

async def start(u, c):
    await u.message.reply_text(
        "Assalomu alaykum! Mobilograf Bazasiga xush kelibsiz 👋",
        reply_markup=menu())
    return ConversationHandler.END

async def join(u, c):
    q = u.callback_query
    await q.answer()
    c.user_data["i"] = 0
    c.user_data["form"] = {}
    await q.message.reply_text(FIELDS[0][1])
    return ASK

async def ask(u, c):
    i = c.user_data["i"]
    c.user_data["form"][FIELDS[i][0]] = u.message.text
    i += 1
    if i < len(FIELDS):
        c.user_data["i"] = i
        await u.message.reply_text(FIELDS[i][1])
        return ASK
    user = u.effective_user
    f = c.user_data["form"]
    f["status"] = "pending"
    f["username"] = user.username or ""
    d = load()
    d[str(user.id)] = f
    save(d)
    await u.message.reply_text(
        "✅ Arizangiz yuborildi. Tasdiqlangach ro'yxatga chiqasiz.")
    await c.bot.send_message(
        ADMIN, "Yangi ariza:\n\n" + card(f),
        reply_markup=M([[B("✅ Tasdiqlash", callback_data=f"ok:{user.id}"),
                         B("❌ Rad etish", callback_data=f"no:{user.id}")]]))
    return ConversationHandler.END

async def review(u, c):
    q = u.callback_query
    await q.answer()
    if q.from_user.id != ADMIN:
        return
    act, uid = q.data.split(":")
    d = load()
    if uid not in d:
        return
    d[uid]["status"] = "ok" if act == "ok" else "no"
    save(d)
    mark = "\n\n✅ Tasdiqlandi" if act == "ok" else "\n\n❌ Rad etildi"
    await q.edit_message_text(q.message.text + mark)
    text = ("🎉 Profilingiz tasdiqlandi!" if act == "ok"
            else "Afsuski, arizangiz rad etildi.")
    await c.bot.send_message(int(uid), text)

async def find(u, c):
    q = u.callback_query
    await q.answer()
    rows = [[B(f"{f['name']} - {f['city']}", callback_data=f"p:{k}")]
            for k, f in load().items() if f.get("status") == "ok"]
    if not rows:
        await q.message.reply_text("Hozircha mobilograflar yo'q.")
        return
    await q.message.reply_text("Mobilografni tanlang:", reply_markup=M(rows))

async def profile(u, c):
    q = u.callback_query
    await q.answer()
    uid = q.data.split(":")[1]
    f = load().get(uid)
    if not f:
        return
    await q.message.reply_text(
        card(f),
        reply_markup=M([[B("📩 Buyurtma berish", callback_data=f"o:{uid}")]]))

async def order(u, c):
    q = u.callback_query
    await q.answer("Yuborildi ✅")
    uid = q.data.split(":")[1]
    cl = q.from_user
    if cl.username:
        who = "@" + cl.username
    else:
        who = f'<a href="tg://user?id={cl.id}">{html.escape(cl.full_name)}</a>'
    await c.bot.send_message(
        int(uid), f"📩 Yangi buyurtma so'rovi!\nMijoz: {who}",
        parse_mode="HTML")
    await q.message.reply_text(
        "So'rovingiz mobilografga yuborildi. U siz bilan bog'lanadi.")

def main():
    app = Application.builder().token(TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(join, pattern="^join$")],
        states={ASK: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask)]},
        fallbacks=[CommandHandler("start", start)])
    app.add_handler(conv)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(find, pattern="^find$"))
    app.add_handler(CallbackQueryHandler(profile, pattern="^p:"))
    app.add_handler(CallbackQueryHandler(order, pattern="^o:"))
    app.add_handler(CallbackQueryHandler(review, pattern="^(ok|no):"))
    app.run_webhook(listen="0.0.0.0", port=PORT, url_path=TOKEN,
                    webhook_url=f"{URL}/{TOKEN}")

main()
