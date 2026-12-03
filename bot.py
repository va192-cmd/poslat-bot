import asyncio
import json
import os
import re

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

PHRASE_SENT = "@{u} привет ты хорошо выглядишь сегодня"
PHRASE_BLOCK = "этому пользователю нельзя сделать комплимент🤷"
EXC_FILE = "/app/data/exceptions.json"

USERNAME = r"[a-zA-Z0-9_]{5,32}"
TRIGGER_RE = re.compile(rf"(?iu)сделать комплимент\s+@?({USERNAME})")

def load_exceptions() -> set:
    try:
        with open(EXC_FILE, encoding="utf-8") as f:
            return {u.lower() for u in json.load(f)}
    except (FileNotFoundError, json.JSONDecodeError):
        return set()

def save_exceptions() -> None:
    with open(EXC_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(exceptions), f, ensure_ascii=False)

exceptions = load_exceptions()
dp = Dispatcher()

def is_admin(message: Message) -> bool:
    return message.from_user is not None and message.from_user.id == ADMIN_ID

@dp.message(Command("add_exc"))
async def add_exc(message: Message) -> None:
    if not is_admin(message):
        return  # чужие команды молча игнорируем
    parts = (message.text or "").split()
    if len(parts) != 2:
        await message.reply("формат: /add_exc @юзернейм")
        return
    username = parts[1].lstrip("@").lower()
    exceptions.add(username)
    save_exceptions()
    await message.reply(f"@{username} теперь в списке исключений")

@dp.message(Command("del_exc"))
async def del_exc(message: Message) -> None:
    if not is_admin(message):
        return
    parts = (message.text or "").split()
    if len(parts) != 2:
        await message.reply("формат: /del_exc @юзернейм")
        return
    username = parts[1].lstrip("@").lower()
    if username in exceptions:
        exceptions.remove(username)
        save_exceptions()
        await message.reply(f"@{username} больше не в списке исключений")
    else:
        await message.reply(f"@{username} и так не было в исключениях")

@dp.message(Command("exc_list"))
async def exc_list(message: Message) -> None:
    if not is_admin(message):
        return
    if not exceptions:
        await message.reply("список исключений пуст")
        return
    await message.reply("исключения: " + ", ".join("@" + u for u in sorted(exceptions)))

@dp.message(F.text)
async def poslat(message: Message) -> None:
    m = TRIGGER_RE.search(message.text)
    if not m:
        return
    username = m.group(1)
    if username.lower() in exceptions:
        await message.reply(PHRASE_BLOCK)
    else:
        await message.reply(PHRASE_SENT.format(u=username))

async def main() -> None:
    bot = Bot(TOKEN)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
