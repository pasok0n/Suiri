from suiri.models import AnimeEntry, AnimeTitle, TagEntry, WatchlistEntry
from suiri.taste.analyzer import analyze_watchlist


def _entry(
    id=1, romaji="Test", score=8.0, status="COMPLETED",
    genres=None, tags=None, studios=None, format="TV",
):
    return WatchlistEntry(
        anime=AnimeEntry(
            id=id,
            title=AnimeTitle(romaji=romaji),
            genres=genres or ["Action"],
            tags=[TagEntry(name=n, rank=r) for n, r in (tags or [("Shounen", 80)])],
            studios=studios or ["Studio A"],
            format=format,
        ),
        user_status=status,
        score=score,
    )


def test_empty_watchlist():
    profile = analyze_watchlist([])
    assert profile.top_genres == []
    assert profile.top_tags == []
    assert profile.total_completed == 0


def test_single_completed_entry():
    entries = [
        _entry(
            id=1, romaji="Attack on Titan", score=9.0,
            genres=["Action", "Drama"],
            tags=[("Shounen", 80), ("Dark", 70)],
            studios=["Wit Studio"],
        )
    ]
    profile = analyze_watchlist(entries)

    assert profile.total_completed == 1
    assert len(profile.top_genres) == 2
    genre_names = [g for g, _ in profile.top_genres]
    assert "Action" in genre_names
    assert "Drama" in genre_names
    assert profile.favorite_anime[0].romaji == "Attack on Titan"


def test_planning_entries_excluded_from_taste():
    entries = [
        _entry(id=1, score=9.0, status="COMPLETED", genres=["Action"]),
        _entry(id=2, score=8.0, status="PLANNING", genres=["Romance"]),
    ]
    profile = analyze_watchlist(entries)

    genre_names = [g for g, _ in profile.top_genres]
    assert "Action" in genre_names
    assert "Romance" not in genre_names


def test_score_stats_computed():
    entries = [
        _entry(id=1, score=9.0),
        _entry(id=2, score=7.0),
        _entry(id=3, score=8.0),
    ]
    profile = analyze_watchlist(entries)

    assert profile.score_stats is not None
    assert profile.score_stats.mean_score == 8.0
    assert profile.score_stats.high_score_threshold > profile.score_stats.mean_score


def test_unscored_entries_get_neutral_weight():
    entries = [
        _entry(id=1, score=None, genres=["Fantasy"]),
        _entry(id=2, score=10.0, genres=["Action"]),
    ]
    profile = analyze_watchlist(entries)

    genre_map = dict(profile.top_genres)
    assert genre_map["Action"] > genre_map["Fantasy"]


def test_multiple_genres_weighted_by_score():
    entries = [
        _entry(id=1, score=10.0, genres=["Action", "Sci-Fi"]),
        _entry(id=2, score=5.0, genres=["Romance"]),
    ]
    profile = analyze_watchlist(entries)

    genre_map = dict(profile.top_genres)
    assert genre_map["Action"] > genre_map["Romance"]
    assert genre_map["Sci-Fi"] > genre_map["Romance"]


def test_format_preferences_counted():
    entries = [_entry(id=1, score=8.0), _entry(id=2, score=7.0)]
    profile = analyze_watchlist(entries)
    assert profile.format_preferences.get("TV", 0) == 2
