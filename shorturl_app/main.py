import os
import secrets
import sqlite3
from contextlib import closing

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

DB_PATH = os.path.join("data", "links.db")

app = FastAPI(title="Short URL Service")


class URLRequest(BaseModel):
    url: str


def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(get_db()) as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_id TEXT NOT NULL UNIQUE,
                url TEXT NOT NULL,
                clicks INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        db.commit()


def generate_short_id():
    with closing(get_db()) as db:
        while True:
            sid = secrets.token_urlsafe(6)
            exists = db.execute(
                "SELECT 1 FROM links WHERE short_id = ?", (sid,)
            ).fetchone()
            if exists is None:
                return sid


init_db()


@app.post("/shorten", status_code=201)
def shorten_url(body: URLRequest, request: Request):
    url = body.url.strip()
    if not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="URL должен начинаться с http:// или https://")

    short_id = generate_short_id()
    with closing(get_db()) as db:
        db.execute("INSERT INTO links (short_id, url) VALUES (?, ?)", (short_id, url))
        db.commit()

    short_url = str(request.base_url).rstrip("/") + "/" + short_id
    return {"short_id": short_id, "short_url": short_url, "url": url}


@app.get("/stats/{short_id}")
def get_stats(short_id: str):
    with closing(get_db()) as db:
        row = db.execute(
            "SELECT short_id, url, clicks, created_at FROM links WHERE short_id = ?",
            (short_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Ссылка не найдена")
    return dict(row)


@app.get("/{short_id}")
def redirect_to_url(short_id: str):
    with closing(get_db()) as db:
        row = db.execute("SELECT url FROM links WHERE short_id = ?", (short_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Ссылка не найдена")
        db.execute("UPDATE links SET clicks = clicks + 1 WHERE short_id = ?", (short_id,))
        db.commit()
    return RedirectResponse(row["url"], status_code=302)
