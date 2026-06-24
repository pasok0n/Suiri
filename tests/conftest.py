import os

os.environ.setdefault("SUIRI_DEFAULT_MODEL_ID", "test-model")
os.environ.setdefault("SUIRI_DEFAULT_AWS_REGION", "us-east-1")

import pytest

from suiri.models import AnimeEntry, AnimeTitle, TagEntry, WatchlistEntry


def _make_anime(
    id: int = 1,
    romaji: str = "Test Anime",
    english: str | None = None,
    genres: list[str] | None = None,
    tags: list[tuple[str, int]] | None = None,
    average_score: int | None = 80,
    popularity: int | None = 10000,
    studios: list[str] | None = None,
    format: str = "TV",
    episodes: int = 12,
) -> AnimeEntry:
    return AnimeEntry(
        id=id,
        title=AnimeTitle(romaji=romaji, english=english),
        genres=genres or ["Action"],
        tags=[TagEntry(name=n, rank=r) for n, r in (tags or [("Shounen", 80)])],
        average_score=average_score,
        popularity=popularity,
        studios=studios or ["Studio A"],
        format=format,
        episodes=episodes,
    )


def _make_watchlist_entry(
    id: int = 1,
    romaji: str = "Test Anime",
    score: float | None = 8.0,
    status: str = "COMPLETED",
    genres: list[str] | None = None,
    tags: list[tuple[str, int]] | None = None,
    studios: list[str] | None = None,
) -> WatchlistEntry:
    return WatchlistEntry(
        anime=_make_anime(
            id=id, romaji=romaji, genres=genres, tags=tags, studios=studios
        ),
        user_status=status,
        score=score,
    )


@pytest.fixture
def make_anime():
    return _make_anime


@pytest.fixture
def make_watchlist_entry():
    return _make_watchlist_entry
