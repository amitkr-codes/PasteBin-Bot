"""Offline tests: Telegram and Pastebin are replaced with fakes. No real credentials are used."""
import asyncio
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
import helpers  # noqa: E402
import pastebin  # noqa: E402

spec = importlib.util.spec_from_file_location("paste_it", ROOT / "paste-it.py")
paste_it = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paste_it)

FAKE = {"API_ID": "12345", "API_HASH": "fake-hash", "BOT_TOKEN": "fake-token", "PASTEBIN_API_KEY": "fake-key"}


@pytest.fixture
def env(monkeypatch):
    for name in ("API_ID", "API_HASH", "BOT_TOKEN", "PASTEBIN_API_KEY", "PRIVATE_PASTE", "PASTE_EXPIRY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(ROOT / "tests")  # so a developer's real .env is never read
    return monkeypatch


def set_env(monkeypatch, **extra):
    for k, v in {**FAKE, **extra}.items():
        monkeypatch.setenv(k, v)


# --- config ------------------------------------------------------------------
def test_no_default_credentials_in_source():
    for path in list(ROOT.glob("*.py")) + [ROOT / "app.json"]:
        text = path.read_text(encoding="utf-8")
        assert "eb06d4ab" not in text, path.name


def test_missing_required_variables_are_named_without_values(env):
    env.setenv("API_ID", "12345")
    with pytest.raises(config.ConfigError) as err:
        config.load_config()
    msg = str(err.value)
    assert "API_HASH" in msg and "BOT_TOKEN" in msg and "PASTEBIN_API_KEY" in msg
    assert "12345" not in msg


def test_valid_config_with_defaults(env):
    set_env(env)
    cfg = config.load_config()
    assert cfg.api_id == 12345 and cfg.private_paste is False and cfg.paste_expiry == "1D"


@pytest.mark.parametrize("value", ["", "  "])
def test_empty_optional_settings_use_defaults_instead_of_crashing(env, value):
    """Regression: app.json used to set empty strings, which left paste_private unassigned."""
    set_env(env, PRIVATE_PASTE=value, PASTE_EXPIRY=value)
    cfg = config.load_config()
    assert cfg.private_paste is False and cfg.paste_expiry == "1D"


def test_valid_optional_settings(env):
    set_env(env, PRIVATE_PASTE="yes", PASTE_EXPIRY="10m")
    cfg = config.load_config()
    assert cfg.private_paste is True and cfg.paste_expiry == "10M"


@pytest.mark.parametrize("extra", [{"PRIVATE_PASTE": "maybe"}, {"PASTE_EXPIRY": "2W"}, {"API_ID": "abc"}])
def test_invalid_settings_raise(env, extra):
    set_env(env, **extra)
    with pytest.raises(config.ConfigError):
        config.load_config()


# --- helpers -----------------------------------------------------------------
@pytest.mark.parametrize("text,expected", [
    ("", (None, None)), (None, (None, None)), ("mypaste", ("mypaste", None)),
    ("mypaste python", ("mypaste", "python")), ("None python", (None, "python")),
])
def test_parse_paste_args(text, expected):
    assert helpers.parse_paste_args(text) == expected


def test_decode_text():
    assert helpers.decode_text("héllo".encode()) == "héllo"
    assert helpers.decode_text(b"\xff\xfe\x00bad") is None
    assert helpers.decode_text(b"a\x00b") is None


# --- pastebin client ---------------------------------------------------------
def fake_post(monkeypatch, status=200, text="https://pastebin.com/abc123", exc=None):
    post = MagicMock(return_value=SimpleNamespace(status_code=status, text=text), side_effect=exc)
    monkeypatch.setattr(pastebin.requests, "post", post)
    return post


def test_create_paste_sends_expected_fields_with_timeout(monkeypatch):
    post = fake_post(monkeypatch)
    url = pastebin.create_paste("k", "code", name="n", fmt="python", unlisted=True, expiry="10M")
    assert url == "https://pastebin.com/abc123"
    data = post.call_args.kwargs["data"]
    assert data["api_dev_key"] == "k" and data["api_paste_private"] == "1"
    assert data["api_paste_name"] == "n" and data["api_paste_format"] == "python"
    assert data["api_paste_expire_date"] == "10M"
    assert post.call_args.kwargs["timeout"] == pastebin.TIMEOUT_SECONDS


def test_create_paste_defaults_to_public_and_omits_empty_options(monkeypatch):
    post = fake_post(monkeypatch)
    pastebin.create_paste("k", "code")
    data = post.call_args.kwargs["data"]
    assert data["api_paste_private"] == "0" and "api_paste_name" not in data and "api_paste_format" not in data


def test_pastebin_error_text_raises(monkeypatch):
    fake_post(monkeypatch, text="Bad API request, invalid api_dev_key")
    with pytest.raises(pastebin.PastebinError):
        pastebin.create_paste("k", "code")


def test_pastebin_http_and_network_errors_raise(monkeypatch):
    fake_post(monkeypatch, status=500, text="oops")
    with pytest.raises(pastebin.PastebinError):
        pastebin.create_paste("k", "code")
    fake_post(monkeypatch, exc=requests.Timeout())
    with pytest.raises(pastebin.PastebinError):
        pastebin.create_paste("k", "code")


# --- command handlers (fake Telegram objects) ---------------------------------
class FakeClient:
    def __init__(self):
        self.handlers = {}

    def on(self, event):
        def deco(fn):
            self.handlers[fn.__name__] = fn
            return fn
        return deco


class FakeMsg:
    def __init__(self, text=None, document=False, size=0, data=b""):
        self.text, self.document = text, document
        self.file = SimpleNamespace(size=size)
        self._data = data
        self.replies = []
        self.edits = []

    async def reply(self, text, **kw):
        self.replies.append(text)
        return self

    async def edit(self, text, **kw):
        self.edits.append(text)

    async def download_media(self, file=None):
        assert file is bytes, "must download in memory (no temp files)"
        return self._data


def make_event(args, replied):
    event = SimpleNamespace(pattern_match=SimpleNamespace(group=lambda i: args))
    event.reply_log = []

    async def get_reply_message():
        return replied

    async def reply(text, **kw):
        event.reply_log.append(text)

    event.get_reply_message, event.reply = get_reply_message, reply
    return event


@pytest.fixture
def handlers(monkeypatch):
    client = FakeClient()
    cfg = config.Config(1, "h", "t", "pastekey", False, "1D")
    paste_it.register(client, cfg)
    return client.handlers, cfg


def run(handler, event):
    asyncio.run(handler(event))


def test_paste_text_message_returns_link(handlers, monkeypatch):
    h, cfg = handlers
    create = MagicMock(return_value="https://pastebin.com/xyz")
    monkeypatch.setattr(paste_it, "create_paste", create)
    replied = FakeMsg(text="print('hi')")
    run(h["dustbin"], make_event("snippet python", replied))
    assert replied.edits[-1] == "https://pastebin.com/xyz"
    assert create.call_args.args == ("pastekey", "print('hi')", "snippet", "python", False, "1D")


def test_paste_without_reply_asks_for_reply(handlers):
    h, _ = handlers
    event = make_event("", None)
    run(h["dustbin"], event)
    assert "Reply to some message" in event.reply_log[0]


def test_large_file_rejected_before_download(handlers, monkeypatch):
    h, _ = handlers
    monkeypatch.setattr(paste_it, "create_paste", MagicMock())
    replied = FakeMsg(document=True, size=helpers.MAX_FILE_BYTES + 1)
    replied.download_media = MagicMock()
    run(h["dustbin"], make_event("", replied))
    assert "500KB" in replied.edits[-1]
    replied.download_media.assert_not_called()


def test_text_file_is_pasted(handlers, monkeypatch):
    h, _ = handlers
    create = MagicMock(return_value="https://pastebin.com/f1")
    monkeypatch.setattr(paste_it, "create_paste", create)
    replied = FakeMsg(document=True, size=10, data=b"file body")
    run(h["dustbin"], make_event("", replied))
    assert replied.edits[-1] == "https://pastebin.com/f1" and create.call_args.args[1] == "file body"


def test_binary_file_gives_friendly_error(handlers, monkeypatch):
    h, _ = handlers
    create = MagicMock()
    monkeypatch.setattr(paste_it, "create_paste", create)
    replied = FakeMsg(document=True, size=10, data=b"\x89PNG\x00\xff")
    run(h["dustbin"], make_event("", replied))
    assert "not able to read" in replied.edits[-1]
    create.assert_not_called()


@pytest.mark.parametrize("text", [None, "", "   \n"])
def test_empty_message_is_not_sent_to_pastebin(handlers, monkeypatch, text):
    h, _ = handlers
    create = MagicMock()
    monkeypatch.setattr(paste_it, "create_paste", create)
    replied = FakeMsg(text=text)
    run(h["dustbin"], make_event("", replied))
    assert "no text" in replied.edits[-1]
    create.assert_not_called()


def test_pastebin_failure_is_reported_without_details(handlers, monkeypatch):
    h, _ = handlers
    monkeypatch.setattr(paste_it, "create_paste", MagicMock(side_effect=pastebin.PastebinError("secret detail")))
    replied = FakeMsg(text="x")
    run(h["dustbin"], make_event("", replied))
    assert replied.edits[-1] == "Something went wrong :("


def test_source_button_points_to_this_repo():
    assert paste_it.SOURCE_URL == "https://github.com/amitkr-codes/PasteBin-Bot"
    assert "Botsrealm" not in (ROOT / "paste-it.py").read_text(encoding="utf-8")


def test_env_example_has_no_values_for_required_settings():
    lines = [l for l in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines() if "=" in l and not l.startswith("#")]
    values = dict(l.split("=", 1) for l in lines)
    for name in ("API_ID", "API_HASH", "BOT_TOKEN", "PASTEBIN_API_KEY"):
        assert values[name] == ""


def test_docs_say_unlisted_not_private_and_no_user_key_is_used():
    for name in ("README.md", ".env.example", "app.json"):
        text = (ROOT / name).read_text(encoding="utf-8").lower()
        assert "unlisted" in text, name
        assert "cannot create private pastes" in text, name
    code = "".join((ROOT / f).read_text(encoding="utf-8") for f in ("pastebin.py", "config.py", "paste-it.py"))
    assert "api_user_key" not in code and "api_user_name" not in code
    assert '"api_paste_private": "1" if unlisted else "0"' in code  # never 2 (private)
