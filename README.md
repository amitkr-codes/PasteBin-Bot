# PasteBin-Bot

A Telegram bot that uploads text or small text files to [Pastebin](https://pastebin.com) and replies with the link.

## Usage
Send the bot a message or a readable text file, then **reply to it** with:

| Command | Result |
|---|---|
| `/paste` | Paste with Pastebin's default title and no highlighting |
| `/paste name` | Custom paste name |
| `/paste name format` | Custom name and syntax highlighting (for example `/paste script python`) |
| `/paste None format` | Highlighting only, no custom name |

Highlight formats: <https://telegra.ph/Highlights-08-04>. Files must be UTF-8 text up to 500 KB.

## Setup
Python 3.10+ (tested on 3.14).

```sh
git clone https://github.com/amitkr-codes/PasteBin-Bot.git
cd PasteBin-Bot
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # macOS/Linux: cp .env.example .env
```

Fill in `.env` with **your own** values (never commit it, never reuse another app's credentials):

| Variable | Required | Where to get it |
|---|---|---|
| `API_ID` | yes | <https://my.telegram.org> (a number) |
| `API_HASH` | yes | <https://my.telegram.org> |
| `BOT_TOKEN` | yes | [@BotFather](https://t.me/botfather) |
| `PASTEBIN_API_KEY` | yes | <https://pastebin.com/doc_api#1> |
| `PASTE_EXPIRY` | no (default `1D`) | `N` never, `10M`, `1H`, `1D`, `1M` |
| `PRIVATE_PASTE` | no (default `NO`) | `NO` public; `YES` **unlisted, not private** (anyone with the link can open it) |

The bot refuses to start, with a clear message, if a required variable is missing.

> **`PRIVATE_PASTE=YES` means unlisted, not private.** An unlisted paste is hidden from Pastebin's public lists and search, but anyone who has the link can read it. This bot cannot create private pastes: Pastebin only allows those for logged-in users, and the bot deliberately does not ask for a Pastebin user key or password. The variable keeps its old name so existing configurations keep working. Do not paste secrets or sensitive data with this bot.

Run it:
```sh
python paste-it.py
```

## Tests
```sh
pip install -r requirements-dev.txt
pytest
```
Tests run offline with fake Telegram and Pastebin objects; they need no credentials. The bot has not been run against the real Telegram or Pastebin services in this repair; do a manual check with a dedicated test bot before relying on it.

## Deployment
`Procfile` defines a `worker` process (`python paste-it.py`), so it runs on any host that can start a long-running Python process. `app.json` is kept for Heroku's deploy button, but Heroku no longer has a free tier. You must set all required variables as config vars.

## License and credits
Licensed under AGPL-3.0, see `LICENSE`.

- [@amitkr-codes](https://github.com/amitkr-codes) (this repository's author; the GitHub username was previously `buddhhu`, which no longer resolves)
- [@Neon7580](https://github.com/Neon7580)

If you find it useful, a star is appreciated.
