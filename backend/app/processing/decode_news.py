"""Isolated entry point for the Google News decoder."""
import json
import sys
from urllib.parse import urlsplit

import requests
from googlenewsdecoder import new_decoderv1


class GoogleSession(requests.Session):
    def request(self, method, url, **kwargs):
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != "news.google.com":
            raise ValueError("Unexpected decoder destination")
        kwargs.update(timeout=3, allow_redirects=False)
        return super().request(method, url, **kwargs)


if __name__ == "__main__":
    with GoogleSession() as session:
        session.trust_env = False
        requests.get = session.get
        requests.post = session.post
        print(json.dumps(new_decoderv1(sys.stdin.read(4096))))
