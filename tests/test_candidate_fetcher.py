from datetime import datetime
from unittest.mock import AsyncMock, patch

from suiri.candidates.dedup import deduplicate_and_filter
from suiri.candidates.fetcher import CandidateFetcher, _current_season
from suiri.models import AnimeEntry, AnimeTitle, Candidate, TagEntry, TasteProfile


def _anime(id=1, romaji="Test"):
    return AnimeEntry(
        id=id,
        title=AnimeTitle(romaji=romaji),
        genres=["Action"],
        tags=[TagEntry(name="Shounen", rank=80)],
        studios=["Studio A"],
    )


def test_dedup_removes_watched():
    candidates = [
        Candidate(anime=_anime(id=1), source="trending", match_score=0.8),
        Candidate(anime=_anime(id=2), source="trending", match_score=0.7),
    ]
    result = deduplicate_and_filter(candidates, watched_ids={1})
    assert len(result) == 1
    assert result[0].anime.id == 2


def test_dedup_keeps_highest_score():
    candidates = [
        Candidate(anime=_anime(id=1), source="trending", match_score=0.5),
        Candidate(anime=_anime(id=1), source="genre_match", match_score=0.9),
    ]
    result = deduplicate_and_filter(candidates, watched_ids=set())
    assert len(result) == 1
    assert result[0].match_score == 0.9
    assert result[0].source == "genre_match"


def test_dedup_respects_max_candidates():
    candidates = [
        Candidate(anime=_anime(id=i), source="trending", match_score=i / 100.0)
        for i in range(100)
    ]
    result = deduplicate_and_filter(candidates, watched_ids=set(), max_candidates=10)
    assert len(result) == 10
    assert result[0].match_score > result[-1].match_score


def test_dedup_sorted_by_match_score():
    candidates = [
        Candidate(anime=_anime(id=1), source="trending", match_score=0.3),
        Candidate(anime=_anime(id=2), source="trending", match_score=0.9),
        Candidate(anime=_anime(id=3), source="trending", match_score=0.6),
    ]
    result = deduplicate_and_filter(candidates, watched_ids=set())
    scores = [c.match_score for c in result]
    assert scores == sorted(scores, reverse=True)


def test_dedup_empty_input():
    result = deduplicate_and_filter([], watched_ids=set())
    assert result == []


def _mock_datetime(month, year):
    mock_dt = datetime(year, month, 15)
    patcher = patch("suiri.candidates.fetcher.datetime")
    mock = patcher.start()
    mock.now.return_value = mock_dt
    return patcher


def test_current_season_december():
    with patch("suiri.candidates.fetcher.datetime") as mock_dt:
        mock_dt.now.return_value = datetime(2025, 12, 15)
        assert _current_season() == ("FALL", 2025)


def test_current_season_january():
    with patch("suiri.candidates.fetcher.datetime") as mock_dt:
        mock_dt.now.return_value = datetime(2026, 1, 15)
        assert _current_season() == ("WINTER", 2026)


def test_current_season_march():
    with patch("suiri.candidates.fetcher.datetime") as mock_dt:
        mock_dt.now.return_value = datetime(2026, 3, 15)
        assert _current_season() == ("WINTER", 2026)


def test_current_season_june():
    with patch("suiri.candidates.fetcher.datetime") as mock_dt:
        mock_dt.now.return_value = datetime(2026, 6, 15)
        assert _current_season() == ("SPRING", 2026)


def test_current_season_september():
    with patch("suiri.candidates.fetcher.datetime") as mock_dt:
        mock_dt.now.return_value = datetime(2026, 9, 15)
        assert _current_season() == ("SUMMER", 2026)


def _mock_client():
    client = AsyncMock()
    client.get_trending.return_value = [_anime(id=i) for i in range(10, 13)]
    client.get_top_rated.return_value = [_anime(id=i) for i in range(20, 23)]
    client.get_seasonal.return_value = [_anime(id=i) for i in range(30, 33)]
    client.get_by_genres.return_value = [_anime(id=i) for i in range(40, 43)]
    client.get_by_tags.return_value = [_anime(id=i) for i in range(50, 53)]
    return client


def _basic_profile():
    return TasteProfile(
        top_genres=[("Action", 0.9), ("Drama", 0.7), ("Sci-Fi", 0.5)],
        top_tags=[("Shounen", 0.8), ("Dark", 0.7)],
        preferred_studios=[("MAPPA", 0.9)],
    )


async def test_fetch_candidates_partial_failure():
    client = _mock_client()
    client.get_trending.side_effect = RuntimeError("API error")
    fetcher = CandidateFetcher(client)

    candidates = await fetcher.fetch_candidates(_basic_profile(), watched_ids=set())
    assert len(candidates) > 0
    sources = {c.source for c in candidates}
    assert "trending" not in sources
    assert "top_rated" in sources


async def test_fetch_candidates_all_fail():
    client = AsyncMock()
    client.get_trending.side_effect = RuntimeError("fail")
    client.get_top_rated.side_effect = RuntimeError("fail")
    client.get_seasonal.side_effect = RuntimeError("fail")
    client.get_by_genres.side_effect = RuntimeError("fail")
    client.get_by_tags.side_effect = RuntimeError("fail")
    fetcher = CandidateFetcher(client)

    candidates = await fetcher.fetch_candidates(_basic_profile(), watched_ids=set())
    assert candidates == []
