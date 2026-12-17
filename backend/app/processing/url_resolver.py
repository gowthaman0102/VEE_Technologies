from urllib.parse import urlsplit

import json
import subprocess
import sys
from pathlib import Path


def new_decoderv1(url: str) -> dict:
    # The decoder uses synchronous requests without deadlines. Bound the entire
    # operation, including DNS, and isolate its transport from the host process.
    result = subprocess.run(
        [sys.executable, "-I", str(Path(__file__).with_name("decode_news.py"))],
        input=url, capture_output=True, text=True, encoding="utf-8", timeout=10, check=True,
    )
    return json.loads(result.stdout)


def is_google_news_url(
    url: str,
) -> bool:
    try:
        host = (
            urlsplit(url)
            .hostname
            or ""
        ).lower()
    except ValueError:
        return False

    return host == "news.google.com"


def resolve_article_url(
    url: str,
) -> str:
    if not is_google_news_url(url):
        return url

    try:
        result = new_decoderv1(url)
    except Exception:
        return url

    if not isinstance(result, dict):
        return url

    if not result.get("status"):
        return url

    decoded_url = result.get(
        "decoded_url"
    )

    if not isinstance(
        decoded_url,
        str,
    ):
        return url

    decoded_url = decoded_url.strip()

    if not decoded_url:
        return url

    return decoded_url
