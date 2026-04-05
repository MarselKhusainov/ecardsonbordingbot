
import asyncio
import sqlite3
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart, Command

TOKEN = "8343298552:AAGH_7UHaKVtQnxo_mD1qsfjL7mNFmz_-sY"
ADMIN_ID = 6403994376

bot = Bot(token=TOKEN)
dp = Dispatcher()

conn = sqlite3.connect("bot.db")
cursor = conn.cursor()

# --- ТАБЛИЦЫ ---
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    first_name TEXT,
    ref TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS faq (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT,
    question TEXT,
    answer TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    event TEXT,
    value TEXT
)
""")

conn.commit()

# --- ПОЛНЫЙ FAQ ---
cursor.execute("SELECT COUNT(*) FROM faq")
if cursor.fetchone()[0] == 0:
    data = [

        # 💳 Пополнение
        ("💳 Пополнение баланса", "Какие способы пополнения доступны?",
         "USDT (TRC20, ERC20), SWIFT/SEPA. Выбирай удобный способ в кабинете"),

        ("💳 Пополнение баланса", "Взимается ли комиссия?",
         "Комиссия не при пополнении, а при переводе на карту. От 3%"),

        ("💳 Пополнение баланса", "Сколько времени занимает пополнение?",
         "USDT — мгновенно\nSEPA/Wire — 1–2 рабочих дня"),

        ("💳 Пополнение баланса", "Можно ли пополнить EUR?",
         "Да, доступны USD и EUR"),

        # 💳 Карты
        ("💳 Виртуальные карты", "Как выпустить карту?",
         "Раздел 'Карты' → выбрать тип → указать сумму → Выпустить"),

        ("💳 Виртуальные карты", "Какие карты доступны?",
         "VISA, MasterCard, UnionPay"),

        ("💳 Виртуальные карты", "Сколько стоит выпуск?",
         "0$"),

        ("💳 Виртуальные карты", "Есть ли 3DS?",
         "Да, у большинства карт"),

        ("💳 Виртуальные карты", "Можно ли много карт?",
         "Да, без ограничений"),

        # 👥 Команда
        ("👥 Работа с командой", "Как пригласить сотрудника?",
         "Раздел 'Команды' → Пригласить → логин/email"),

        ("👥 Работа с командой", "Какие роли есть?",
         "Owner / Тимлид / Фармер / Байер"),

        ("👥 Работа с командой", "Как делегировать счёт?",
         "Указывается при создании счёта"),

        ("👥 Работа с командой", "Как удалить сотрудника?",
         "Раздел 'Сотрудники'"),

        # 📊 Отчёты
        ("📊 Отчётность", "Где смотреть траты?",
         "Раздел 'Статистика и отчёты'"),

        ("📊 Отчётность", "Можно ли выгрузить отчёты?",
         "Да, CSV и XLSX"),

        ("📊 Отчётность", "Можно ли задать фильтр?",
         "Да, по дате и пользователям"),

        # 🔒 Безопасность
        ("🔒 Безопасность", "Есть ли 2FA?",
         "Да, в разделе профиль"),

        ("🔒 Безопасность", "Можно ли установить лимиты?",
         "Да, при выпуске карты"),

        ("🔒 Безопасность", "Можно ли ограничить доступ?",
         "Да, через роли"),

        # 🆘 Поддержка
        ("🆘 Поддержка", "Как связаться?",
         "@ecards_support (08:00–22:00 UTC+3)"),

        ("🆘 Поддержка", "Где новости?",
         "В Telegram-канале"),

        ("🆘 Поддержка", "Будут ли ивенты?",
         "Да, следите за анонсами"),
    ]

    cursor.executemany(
        "INSERT INTO faq (category, question, answer) VALUES (?, ?, ?)", data
    )
    conn.commit()

# --- ФУНКЦИИ ---
def save_user(user, ref):
    cursor.execute("""
    INSERT OR REPLACE INTO users (user_id, username, first_name, ref)
    VALUES (?, ?, ?, ?)
    """, (user.id, user.username, user.first_name, ref))
    conn.commit()

def log_event(user_id, event, value=""):
    cursor.execute(
        "INSERT INTO events (user_id, event, value) VALUES (?, ?, ?)",
        (user_id, event, value)
    )
    conn.commit()

def get_categories():
    cursor.execute("SELECT DISTINCT category FROM faq")
    return [row[0] for row in cursor.fetchall()]

def get_questions(category):
    cursor.execute("SELECT id, question FROM faq WHERE category=?", (category,))
    return cursor.fetchall()

def get_answer(qid):
    cursor.execute("SELECT question, answer FROM faq WHERE id=?", (qid,))
    return cursor.fetchone()

# --- МЕНЮ ---
def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📚 FAQ", callback_data="faq")],
        [InlineKeyboardButton(text="🆘 Саппорт", url="https://t.me/ecards_support")],
        [InlineKeyboardButton(text="📢 Анонсы", callback_data="ann")]
    ])

def faq_menu():
    kb = []
    for i, cat in enumerate(get_categories()):
        kb.append([InlineKeyboardButton(text=cat, callback_data=f"cat:{i}")])
    kb.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def questions_menu(category):
    kb = []
    for qid, q in get_questions(category):
        kb.append([InlineKeyboardButton(text=q, callback_data=f"q:{qid}")])
    kb.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="faq")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

# --- СТАРТ ---
@dp.message(CommandStart())
async def start(message: types.Message, command):
    ref = command.args if command.args else "unknown"
    save_user(message.from_user, ref)
    log_event(message.from_user.id, "start", ref)

    await message.answer(
        "👋 Добро пожаловать в eCards!",
        reply_markup=main_menu()
    )

# --- CALLBACK ---
@dp.callback_query()
async def callbacks(call: types.CallbackQuery):

    uid = call.from_user.id

    if call.data == "faq":
        log_event(uid, "faq_open")
        await call.message.edit_text("📚 Выбери категорию:", reply_markup=faq_menu())

    elif call.data.startswith("cat:"):
        category = get_categories()[int(call.data.split(":")[1])]
        log_event(uid, "category", category)
        await call.message.edit_text(category, reply_markup=questions_menu(category))

    elif call.data.startswith("q:"):
        qid = call.data.split(":")[1]
        question, answer = get_answer(qid)

        log_event(uid, "question", question)

        await call.message.edit_text(
            f"❓ {question}\n\n{answer}",
            reply_markup=faq_menu()
        )

    elif call.data == "ann":
        await call.message.edit_text(
            "📢 Новости:\nhttps://t.me/your_channel",
            reply_markup=main_menu()
        )

    elif call.data == "back":
        await call.message.edit_text("Главное меню:", reply_markup=main_menu())

# --- АДМИН ---
@dp.message(Command("admin"))
async def admin(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return

    cursor.execute("SELECT COUNT(*) FROM users")
    users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM events WHERE event='faq_open'")
    faq = cursor.fetchone()[0]

    cursor.execute("""
    SELECT value, COUNT(*) FROM events 
    WHERE event='question' 
    GROUP BY value 
    ORDER BY COUNT(*) DESC LIMIT 5
    """)
    top = cursor.fetchall()

    text = f"👥 Users: {users}\n📚 FAQ opens: {faq}\n\n🔥 ТОП:\n"
    for t in top:
        text += f"{t[0]} — {t[1]}\n"

    await message.answer(text)

async def main():
    await dp.start_polling(bot)

asyncio.run(main())
