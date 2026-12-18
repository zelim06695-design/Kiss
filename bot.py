import asyncio
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from app.config import BOT_TOKEN, WEBAPP_URL

async def main():
    if not BOT_TOKEN or not WEBAPP_URL:
        raise RuntimeError("Set BOT_TOKEN and WEBAPP_URL in .env")
    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def start(message: Message):
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="💋 Играть", web_app=WebAppInfo(url=WEBAPP_URL))
        ]])
        await message.answer(
            "Добро пожаловать в Kiss Party! 💋\nЗнакомься, собирай друзей и крути бутылочку.",
            reply_markup=keyboard
        )
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
