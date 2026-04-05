from fastapi import FastAPI, Form, UploadFile, File, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
import sqlite3, csv, io
from aiogram import Bot
from aiogram.types import BufferedInputFile

TOKEN = "8343298552:AAGH_7UHaKVtQnxo_mD1qsfjL7mNFmz_-sY"
bot = Bot(token=TOKEN)

app = FastAPI()

conn = sqlite3.connect("bot.db", check_same_thread=False)
cursor = conn.cursor()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):

    tab = request.query_params.get("tab", "users")
    search = request.query_params.get("search", "")
    ref_filter = request.query_params.get("ref", "")
    page = int(request.query_params.get("page", 1))

    limit = 20
    offset = (page - 1) * limit

    # USERS
    query = "SELECT * FROM users WHERE 1=1"
    params = []

    if search:
        query += " AND (username LIKE ? OR user_id LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    if ref_filter:
        query += " AND ref=?"
        params.append(ref_filter)

    query += " LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    users = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT DISTINCT ref FROM users")
    refs = cursor.fetchall()

    # FAQ
    cursor.execute("SELECT * FROM faq")
    faq = cursor.fetchall()

    # ANALYTICS
    cursor.execute("SELECT COUNT(*) FROM events")
    events = cursor.fetchone()[0]

    cursor.execute("""
    SELECT value, COUNT(*) FROM events
    WHERE event='question'
    GROUP BY value
    ORDER BY COUNT(*) DESC LIMIT 5
    """)
    top = cursor.fetchall()

    html = f"""
    <html>
    <head>
    <style>
    body {{
        margin:0;
        font-family:Arial;
        background:#0f172a;
        color:white;
    }}

    .sidebar {{
        width:220px;
        height:100vh;
        background:#020617;
        position:fixed;
        padding:20px;
    }}

    .sidebar a {{
        display:block;
        margin-bottom:10px;
        color:white;
        text-decoration:none;
        padding:8px;
        border-radius:6px;
    }}

    .sidebar a:hover {{
        background:#1e293b;
    }}

    .main {{
        margin-left:240px;
        padding:20px;
    }}

    .card {{
        background:#1e293b;
        padding:15px;
        border-radius:10px;
        margin-bottom:15px;
    }}

    input, textarea, select {{
        padding:8px;
        margin-bottom:8px;
        width:100%;
    }}

    button {{
        padding:8px;
        background:#3b82f6;
        border:none;
        color:white;
        border-radius:6px;
        cursor:pointer;
    }}

    .danger {{
        background:red;
    }}

    table {{
        width:100%;
    }}

    td, th {{
        padding:10px;
        border-bottom:1px solid #1e293b;
    }}
    </style>
    </head>

    <body>

    <div class="sidebar">
        <h2>🚀 eCards Panel</h2>
        <a href="/">👥 Users</a>
        <a href="/?tab=faq">📚 FAQ</a>
        <a href="/?tab=analytics">📊 Analytics</a>
        <a href="/?tab=broadcast">📤 Рассылка</a>
    </div>

    <div class="main">
    """

    # USERS
    if tab == "users":
        html += f"""
        <h1>👥 Пользователи ({total_users})</h1>

        <form>
            <input name="search" placeholder="Поиск..." value="{search}">
            <select name="ref">
                <option value="">Все источники</option>
        """

        for r in refs:
            selected = "selected" if r[0] == ref_filter else ""
            html += f"<option {selected}>{r[0]}</option>"

        html += """
            </select>
            <button>Фильтр</button>
        </form>

        <a href="/export?search={search}&ref={ref_filter}">
            <button>📥 CSV</button>
        </a>

        <table>
        <tr><th>ID</th><th>Username</th><th>Name</th><th>Ref</th></tr>
        """

        for u in users:
            html += f"<tr><td>{u[0]}</td><td>@{u[1]}</td><td>{u[2]}</td><td>{u[3]}</td></tr>"

        html += "</table>"

    # FAQ
    elif tab == "faq":
        html += "<h1>📚 FAQ</h1>"

        html += """
        <div class="card">
        <form action="/add_faq" method="post">
            <input name="category" placeholder="Категория">
            <input name="question" placeholder="Вопрос">
            <textarea name="answer" placeholder="Ответ"></textarea>
            <button>Добавить</button>
        </form>
        </div>
        """

        for f in faq:
            html += f"""
            <div class="card">
                <b>{f[1]}</b><br>{f[2]}<br>
                <form action="/delete_faq" method="post">
                    <input type="hidden" name="id" value="{f[0]}">
                    <button class="danger">Удалить</button>
                </form>
            </div>
            """

    # ANALYTICS
    elif tab == "analytics":
        html += f"<h1>📊 Analytics</h1><p>Events: {events}</p>"

        for t in top:
            html += f"<div class='card'>{t[0]} — {t[1]}</div>"

    # BROADCAST
    elif tab == "broadcast":
        html += """
        <h1>📤 Рассылка</h1>

        <form action="/send" method="post" enctype="multipart/form-data">
            <textarea name="text" placeholder="Текст"></textarea>
            <input type="file" name="photo">
            <select name="ref">
                <option value="">Всем</option>
        """

        for r in refs:
            html += f"<option>{r[0]}</option>"

        html += """
            </select>
            <button>Отправить</button>
        </form>
        """

    html += "</div></body></html>"

    return html


@app.post("/add_faq")
async def add_faq(category: str = Form(...), question: str = Form(...), answer: str = Form(...)):
    cursor.execute("INSERT INTO faq (category, question, answer) VALUES (?, ?, ?)",
                   (category, question, answer))
    conn.commit()
    return RedirectResponse("/?tab=faq", status_code=303)


@app.post("/delete_faq")
async def delete_faq(id: int = Form(...)):
    cursor.execute("DELETE FROM faq WHERE id=?", (id,))
    conn.commit()
    return RedirectResponse("/?tab=faq", status_code=303)


@app.get("/export")
async def export(request: Request):

    search = request.query_params.get("search", "")
    ref = request.query_params.get("ref", "")

    query = "SELECT user_id, username, first_name, ref FROM users WHERE 1=1"
    params = []

    if search:
        query += " AND username LIKE ?"
        params.append(f"%{search}%")

    if ref:
        query += " AND ref=?"
        params.append(ref)

    cursor.execute(query, params)
    rows = cursor.fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["user_id", "username", "first_name", "ref"])

    for r in rows:
        writer.writerow(r)

    output.seek(0)

    return StreamingResponse(output, media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=users.csv"})


@app.post("/send")
async def send(text: str = Form(""), photo: UploadFile = File(None), ref: str = Form("")):

    if ref:
        cursor.execute("SELECT user_id FROM users WHERE ref=?", (ref,))
    else:
        cursor.execute("SELECT user_id FROM users")

    users = cursor.fetchall()

    photo_bytes = await photo.read() if photo else None

    for u in users:
        try:
            if photo_bytes:
                file = BufferedInputFile(photo_bytes, filename="img.jpg")
                await bot.send_photo(u[0], file, caption=text)
            else:
                await bot.send_message(u[0], text)
        except:
            pass

    return RedirectResponse("/", status_code=303)
