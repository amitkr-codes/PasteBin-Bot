import asyncio
import logging
import sys

from telethon import Button, TelegramClient, events

from config import ConfigError, load_config
from helpers import MAX_FILE_BYTES, decode_text, parse_paste_args
from pastebin import PastebinError, create_paste

SOURCE_URL = "https://github.com/amitkr-codes/PasteBin-Bot"
log = logging.getLogger("pastebin-bot")

START_TEXT = (
    "**Welcome to PasteBin-Bot.**\n\n"
    "**How to use?**\n"
    "Send me readable file or some message and reply `/paste` to it and I will paste it on PasteBin.com\n\n"
    "**Extras:-**\n"
    "** • For custom name:** `/paste name`.\n"
    "** • For custom name and highlights:** `/paste name format`.\n"
    "** • For highlights:** `/paste None format`."
)


def register(client, cfg):
    """Attach the command handlers to a Telegram client."""

    @client.on(
        events.NewMessage(
            pattern="/start$",
            func=lambda e: e.is_private and not e.fwd_from and not e.via_bot_id,
        ),
    )
    async def starter(event):
        await event.reply(
            START_TEXT,
            buttons=[
                [
                    Button.url("Creator", url="t.me/buddhhu"),
                    Button.url("Source", url=SOURCE_URL),
                ],
                [Button.url("Formats", url="https://telegra.ph/Highlights-08-04")],
            ],
            link_preview=False,
        )

    @client.on(
        events.NewMessage(
            pattern="^/paste ?(.*)",
            func=lambda e: e.is_private,
        ),
    )
    async def dustbin(event):
        paste_name, paste_format = parse_paste_args(event.pattern_match.group(1))
        replied_msg = await event.get_reply_message()
        if not replied_msg:
            return await event.reply("Reply to some message/readable file.")
        msg = await replied_msg.reply("**Pasting on PasteBin...**")

        if replied_msg.document:
            if replied_msg.file.size > MAX_FILE_BYTES:
                return await msg.edit("Maximum file size should be **500KB**")
            raw = await replied_msg.download_media(file=bytes)  # in memory, no temp files
            paste_code = decode_text(raw) if raw else None
            if paste_code is None:
                return await msg.edit("I'm not able to read that file :(")
        else:
            paste_code = replied_msg.text
        if not paste_code or not paste_code.strip():
            return await msg.edit("There is no text to paste.")

        try:
            url = await asyncio.to_thread(
                create_paste,
                cfg.pastebin_api_key,
                paste_code,
                paste_name,
                paste_format,
                cfg.private_paste,
                cfg.paste_expiry,
            )
        except PastebinError as exc:
            log.warning("Pastebin error: %s", exc)
            return await msg.edit("Something went wrong :(")
        await msg.edit(url, link_preview=False)


def main():
    logging.basicConfig(level=logging.INFO)
    try:
        cfg = load_config()
    except ConfigError as exc:
        sys.exit(f"Configuration error: {exc}")
    client = TelegramClient(None, api_id=cfg.api_id, api_hash=cfg.api_hash).start(
        bot_token=cfg.bot_token
    )
    register(client, cfg)
    print("~" * 15 + " Bot Started " + "~" * 15)
    client.run_until_disconnected()


if __name__ == "__main__":
    main()
