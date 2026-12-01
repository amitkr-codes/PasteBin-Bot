"""Minimal Pastebin API client (replaces the unpinned PastebinAPI GitHub zip dependency)."""
import requests

API_URL = "https://pastebin.com/api/api_post.php"
TIMEOUT_SECONDS = 20


class PastebinError(Exception):
    pass


def create_paste(api_key, code, name=None, fmt=None, unlisted=False, expiry="1D"):
    """Create a paste and return its URL.

    `unlisted` maps to Pastebin's "unlisted" visibility (hidden from lists, open to anyone with the
    link). Private pastes need a logged-in Pastebin user key; this bot does not use one by design.
    """
    data = {
        "api_dev_key": api_key,
        "api_option": "paste",
        "api_paste_code": code,
        "api_paste_private": "1" if unlisted else "0",
        "api_paste_expire_date": expiry,
    }
    if name:
        data["api_paste_name"] = name
    if fmt:
        data["api_paste_format"] = fmt
    try:
        response = requests.post(API_URL, data=data, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise PastebinError("Could not reach Pastebin.") from exc
    text = response.text.strip()
    if response.status_code != 200 or not text.startswith("http"):
        # Pastebin returns plain-text errors such as "Bad API request, invalid api_dev_key"
        raise PastebinError(text[:200] or f"Pastebin returned HTTP {response.status_code}.")
    return text
