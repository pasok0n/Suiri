import json
from pathlib import Path
from unittest.mock import patch

from suiri.cache import clear_cache, load_watchlist, save_watchlist
from suiri.models import AnimeEntry, AnimeTitle, TagEntry, WatchlistEntry


def _entry(id=1, romaji="Test Anime"):
    return WatchlistEntry(
        anime=AnimeEntry(
            id=id,
            title=AnimeTitle(romaji=romaji),
            genres=["Action"],
            tags=[TagEntry(name="Shounen", rank=80)],
            studios=["Studio A"],
            format="TV",
        ),
        user_status="COMPLETED",
        score=8.0,
    )


def test_save_and_load_roundtrip(tmp_path):
    with patch("suiri.cache.settings") as mock_settings:
        mock_settings.cache_dir = str(tmp_path)

        entries = [_entry(1, "Anime A"), _entry(2, "Anime B")]
        save_watchlist("TestUser", entries)

        loaded = load_watchlist("TestUser")
        assert loaded is not None
        assert len(loaded) == 2
        assert loaded[0].anime.id == 1
        assert loaded[0].anime.title.romaji == "Anime A"
        assert loaded[1].anime.id == 2
        assert loaded[1].score == 8.0


def test_load_returns_none_when_no_cache(tmp_path):
    with patch("suiri.cache.settings") as mock_settings:
        mock_settings.cache_dir = str(tmp_path)

        result = load_watchlist("NonExistent")
        assert result is None


def test_clear_cache_removes_file(tmp_path):
    with patch("suiri.cache.settings") as mock_settings:
        mock_settings.cache_dir = str(tmp_path)

        save_watchlist("TestUser", [_entry()])
        assert (tmp_path / "testuser.json").exists()

        clear_cache("TestUser")
        assert not (tmp_path / "testuser.json").exists()


def test_clear_cache_all(tmp_path):
    with patch("suiri.cache.settings") as mock_settings:
        mock_settings.cache_dir = str(tmp_path)

        save_watchlist("UserA", [_entry(1)])
        save_watchlist("UserB", [_entry(2)])

        clear_cache()
        assert list(tmp_path.glob("*.json")) == []


def test_cache_file_is_valid_json(tmp_path):
    with patch("suiri.cache.settings") as mock_settings:
        mock_settings.cache_dir = str(tmp_path)

        save_watchlist("TestUser", [_entry()])
        data = json.loads((tmp_path / "testuser.json").read_text())
        assert "fetched_at" in data
        assert "entries" in data
        assert len(data["entries"]) == 1


def test_username_is_case_insensitive(tmp_path):
    with patch("suiri.cache.settings") as mock_settings:
        mock_settings.cache_dir = str(tmp_path)

        save_watchlist("TestUser", [_entry()])
        loaded = load_watchlist("testuser")
        assert loaded is not None
        assert len(loaded) == 1


def test_load_corrupt_json_returns_none(tmp_path):
    with patch("suiri.cache.settings") as mock_settings:
        mock_settings.cache_dir = str(tmp_path)

        (tmp_path / "testuser.json").write_text("not valid json{{{")
        result = load_watchlist("TestUser")
        assert result is None
        assert not (tmp_path / "testuser.json").exists()


def test_load_missing_entries_key_returns_none(tmp_path):
    with patch("suiri.cache.settings") as mock_settings:
        mock_settings.cache_dir = str(tmp_path)

        (tmp_path / "testuser.json").write_text('{"fetched_at": "2024-01-01"}')
        result = load_watchlist("TestUser")
        assert result is None
        assert not (tmp_path / "testuser.json").exists()


def test_load_truncated_file_returns_none(tmp_path):
    with patch("suiri.cache.settings") as mock_settings:
        mock_settings.cache_dir = str(tmp_path)

        (tmp_path / "testuser.json").write_text('{"entries": [{"anime":')
        result = load_watchlist("TestUser")
        assert result is None
        assert not (tmp_path / "testuser.json").exists()
