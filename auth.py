import hashlib, hmac, json, time
from urllib.parse import parse_qsl
from fastapi import Header, HTTPException
from app.config import BOT_TOKEN, AUTH_MAX_AGE

def verify_init_data(init_data: str) -> dict:
    if not BOT_TOKEN:
        raise HTTPException(503, "BOT_TOKEN is not configured")
    if not init_data:
        raise HTTPException(401, "Telegram authorization required")
    data = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = data.pop("hash", None)
    if not received_hash:
        raise HTTPException(401, "Invalid Telegram authorization")
    check_string = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        raise HTTPException(401, "Telegram authorization signature mismatch")
    auth_date = int(data.get("auth_date", "0"))
    if auth_date <= 0 or time.time() - auth_date > AUTH_MAX_AGE:
        raise HTTPException(401, "Telegram authorization expired")
    try:
        user = json.loads(data["user"])
    except (KeyError, json.JSONDecodeError):
        raise HTTPException(401, "Telegram user data missing")
    if not user.get("id"):
        raise HTTPException(401, "Telegram user ID missing")
    return user

def current_user(x_telegram_init_data: str = Header(default="")):
    return verify_init_data(x_telegram_init_data)
