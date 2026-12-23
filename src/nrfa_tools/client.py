"""Polite, logged access to the NRFA API."""
import hashlib
import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://nrfaapps.ceh.ac.uk/nrfa/ws/"
ACKNOWLEDGEMENT = "Data from the UK National River Flow Archive"
LICENCE_LIMIT_HOURS = 30 * 24


class NRFAError(Exception):
    """The API refused the request or could not be reached."""


def _fetch(url):
    try:
        with urllib.request.urlopen(url, timeout=120) as r:
            return r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        text = re.sub(r"<[^>]+>", " ", e.read().decode("utf-8", "replace"))
        raise NRFAError(f"NRFA API said {e.code}: {' '.join(text.split())[-200:]} ({url})") from None
    except OSError as e:
        raise NRFAError(f"Could not reach the NRFA API: {e} ({url})") from None


class Client:
    """Fetches JSON, waits between requests, and keeps copies for a day.

    The NRFA licence allows only temporary storage, 30 days at most, so expired
    copies are deleted whenever a client starts.
    """

    def __init__(self, cache_dir=None, max_age_hours=24, min_interval=0.5):
        if max_age_hours > LICENCE_LIMIT_HOURS:
            raise ValueError("The NRFA licence limits stored data to 30 days")
        default = os.environ.get("NRFA_CACHE_DIR") or Path(tempfile.gettempdir()) / "nrfa-cache"
        self.cache_dir = Path(cache_dir or default)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.max_age = max_age_hours * 3600
        self.min_interval = min_interval
        self.log = []
        self._last = 0.0
        for f in self.cache_dir.glob("nrfa-*.json"):
            if not self._fresh(f):
                f.unlink(missing_ok=True)

    def _fresh(self, f):
        return f.exists() and time.time() - f.stat().st_mtime < self.max_age

    def get(self, service, **params):
        url = f"{BASE_URL}{service}?{urllib.parse.urlencode(params, safe=',*/')}"
        f = self.cache_dir / f"nrfa-{hashlib.sha256(url.encode()).hexdigest()[:24]}.json"
        cached = self._fresh(f)
        if cached:
            text = f.read_text()
        else:
            time.sleep(max(0, self._last + self.min_interval - time.monotonic()))
            text = _fetch(url)
            self._last = time.monotonic()
            f.write_text(text)
        self.log.append({"url": url, "cached": cached})
        return json.loads(text)
