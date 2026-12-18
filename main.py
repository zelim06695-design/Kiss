from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import random
from app.db import init_db, connect
from app.auth import current_user

app = FastAPI(title="Kiss Party API", version="0.1.0")

@app.on_event("startup")
def startup():
    init_db()

class RoomCreate(BaseModel):
    title: str = Field(min_length=2, max_length=40)
    max_players: int = Field(default=8, ge=2, le=20)

def save_user(user):
    with connect() as con:
        con.execute(
            "INSERT INTO users(telegram_id,username,first_name,photo_url) VALUES(?,?,?,?) "
            "ON CONFLICT(telegram_id) DO UPDATE SET username=excluded.username, "
            "first_name=excluded.first_name, photo_url=excluded.photo_url",
            (user["id"], user.get("username"), user.get("first_name", ""), user.get("photo_url"))
        )

@app.get("/api/me")
def me(user=Depends(current_user)):
    save_user(user)
    return {"id": user["id"], "first_name": user.get("first_name", ""),
            "username": user.get("username")}

@app.get("/api/rooms")
def rooms(user=Depends(current_user)):
    save_user(user)
    with connect() as con:
        rows = con.execute(
            "SELECT r.id,r.title,r.max_players,u.first_name AS owner,"
            "COUNT(rp.telegram_id) AS players FROM rooms r "
            "JOIN users u ON u.telegram_id=r.owner_id "
            "LEFT JOIN room_players rp ON rp.room_id=r.id "
            "GROUP BY r.id ORDER BY r.id DESC LIMIT 50"
        ).fetchall()
    return [dict(row) for row in rows]

@app.post("/api/rooms")
def create_room(payload: RoomCreate, user=Depends(current_user)):
    save_user(user)
    with connect() as con:
        cur = con.execute("INSERT INTO rooms(title,owner_id,max_players) VALUES(?,?,?)",
                          (payload.title.strip(), user["id"], payload.max_players))
        room_id = cur.lastrowid
        con.execute("INSERT INTO room_players(room_id,telegram_id) VALUES(?,?)",
                    (room_id, user["id"]))
    return {"id": room_id}

def room_state(room_id, user):
    with connect() as con:
        room = con.execute("SELECT * FROM rooms WHERE id=?", (room_id,)).fetchone()
        if not room:
            raise HTTPException(404, "Комната не найдена")
        players = con.execute(
            "SELECT u.telegram_id AS id,u.first_name,u.username FROM room_players rp "
            "JOIN users u ON u.telegram_id=rp.telegram_id WHERE rp.room_id=? ORDER BY rp.joined_at",
            (room_id,)
        ).fetchall()
    return {"id": room["id"], "title": room["title"], "players": [dict(p) for p in players],
            "max_players": room["max_players"], "is_owner": room["owner_id"] == user["id"]}

@app.post("/api/rooms/{room_id}/join")
def join_room(room_id: int, user=Depends(current_user)):
    save_user(user)
    with connect() as con:
        room = con.execute("SELECT * FROM rooms WHERE id=?", (room_id,)).fetchone()
        if not room:
            raise HTTPException(404, "Комната не найдена")
        count = con.execute("SELECT COUNT(*) FROM room_players WHERE room_id=?",
                            (room_id,)).fetchone()[0]
        already = con.execute("SELECT 1 FROM room_players WHERE room_id=? AND telegram_id=?",
                              (room_id, user["id"])).fetchone()
        if not already and count >= room["max_players"]:
            raise HTTPException(409, "В комнате нет свободных мест")
        con.execute("INSERT OR IGNORE INTO room_players(room_id,telegram_id) VALUES(?,?)",
                    (room_id, user["id"]))
    return room_state(room_id, user)

@app.get("/api/rooms/{room_id}")
def get_room(room_id: int, user=Depends(current_user)):
    return room_state(room_id, user)

@app.post("/api/rooms/{room_id}/spin")
def spin(room_id: int, user=Depends(current_user)):
    state = room_state(room_id, user)
    players = state["players"]
    if user["id"] not in [p["id"] for p in players]:
        raise HTTPException(403, "Сначала присоединитесь к комнате")
    eligible = [p for p in players if p["id"] != user["id"]]
    if not eligible:
        raise HTTPException(409, "Нужно хотя бы два участника")
    return {"from_user_id": user["id"], "to_user": random.choice(eligible)}

@app.get("/")
def index():
    return FileResponse("app/static/index.html")

app.mount("/static", StaticFiles(directory="app/static"), name="static")
