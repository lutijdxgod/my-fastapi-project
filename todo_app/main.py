import os
import sqlite3
from contextlib import closing

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = os.path.join("data", "todo.db")

app = FastAPI(title="ToDo Service")


class ItemCreate(BaseModel):
    title: str
    description: str | None = None
    completed: bool = False


class ItemUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    completed: bool | None = None


def get_db() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(get_db()) as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        db.commit()


def row_to_item(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "completed": bool(row["completed"]),
        "created_at": row["created_at"],
    }


init_db()


@app.get("/")
def root():
    return {"service": "todo"}


@app.post("/items", status_code=201)
def create_item(item: ItemCreate):
    with closing(get_db()) as db:
        cur = db.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (item.title, item.description, int(item.completed)),
        )
        db.commit()
        row = db.execute("SELECT * FROM items WHERE id = ?", (cur.lastrowid,)).fetchone()
    return row_to_item(row)


@app.get("/items")
def list_items():
    with closing(get_db()) as db:
        rows = db.execute("SELECT * FROM items ORDER BY id").fetchall()
    return [row_to_item(r) for r in rows]


@app.get("/items/{item_id}")
def get_item(item_id: int):
    with closing(get_db()) as db:
        row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return row_to_item(row)


@app.put("/items/{item_id}")
def update_item(item_id: int, data: ItemUpdate):
    with closing(get_db()) as db:
        row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Задача не найдена")

        title = data.title if data.title is not None else row["title"]
        description = data.description if data.description is not None else row["description"]
        completed = data.completed if data.completed is not None else bool(row["completed"])

        db.execute(
            "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
            (title, description, int(completed), item_id),
        )
        db.commit()
        row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return row_to_item(row)


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    with closing(get_db()) as db:
        cur = db.execute("DELETE FROM items WHERE id = ?", (item_id,))
        db.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Задача не найдена")
