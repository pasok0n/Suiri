import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from pydantic import ValidationError

from suiri.config import settings
from suiri.models import WatchlistEntry

logger = logging.getLogger(__name__)


def _cache_path(username: str) -> Path:
    return Path(settings.cache_dir) / f"{username.lower()}.json"


def load_watchlist(username: str) -> list[WatchlistEntry] | None:
    path = _cache_path(username)
    if not path.exists():
        return None

    try:
        data = json.loads(path.read_text())
        return [WatchlistEntry.model_validate(e) for e in data["entries"]]
    except (json.JSONDecodeError, KeyError, ValidationError):
        logger.warning("Corrupt cache file %s, removing", path)
        path.unlink(missing_ok=True)
        return None


def save_watchlist(username: str, entries: list[WatchlistEntry]) -> None:
    path = _cache_path(username)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "entries": [e.model_dump(mode="json") for e in entries],
    }
    path.write_text(json.dumps(data, indent=2))


def clear_cache(username: str | None = None) -> None:
    cache_dir = Path(settings.cache_dir)
    if username:
        path = _cache_path(username)
        if path.exists():
            path.unlink()
    elif cache_dir.exists():
        for f in cache_dir.glob("*.json"):
            f.unlink()
