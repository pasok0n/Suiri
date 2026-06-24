import statistics
from collections import defaultdict

from suiri.models import ScoreStats, TasteProfile, WatchlistEntry


def analyze_watchlist(watchlist: list[WatchlistEntry]) -> TasteProfile:
    active = [
        e for e in watchlist if e.user_status in ("COMPLETED", "CURRENT", "REPEATING")
    ]

    if not active:
        return TasteProfile(
            top_genres=[],
            top_tags=[],
            preferred_studios=[],
        )

    scores = [e.score for e in active if e.score and e.score > 0]
    score_stats = _compute_score_stats(scores) if scores else None
    default_weight = 0.5

    genre_weights: dict[str, float] = defaultdict(float)
    tag_weights: dict[str, float] = defaultdict(float)
    studio_weights: dict[str, float] = defaultdict(float)
    format_counts: dict[str, int] = defaultdict(int)

    for entry in active:
        weight = (entry.score / 10.0) if (entry.score and entry.score > 0) else default_weight

        for genre in entry.anime.genres:
            genre_weights[genre] += weight

        for tag in entry.anime.tags:
            tag_weight = weight * (tag.rank / 100.0)
            tag_weights[tag.name] += tag_weight

        for studio in entry.anime.studios:
            studio_weights[studio] += weight

        if entry.anime.format:
            format_counts[entry.anime.format] += 1

    top_genres = _normalize_and_sort(genre_weights)
    top_tags = _normalize_and_sort(tag_weights)
    preferred_studios = _normalize_and_sort(studio_weights)

    completed = [e for e in watchlist if e.user_status == "COMPLETED"]
    watching = [e for e in watchlist if e.user_status == "CURRENT"]

    favorites = sorted(
        [e for e in active if e.score and e.score > 0],
        key=lambda e: e.score or 0,
        reverse=True,
    )[:10]

    return TasteProfile(
        top_genres=top_genres[:15],
        top_tags=top_tags[:20],
        preferred_studios=preferred_studios[:10],
        score_stats=score_stats,
        format_preferences=dict(format_counts),
        total_completed=len(completed),
        total_watching=len(watching),
        favorite_anime=[e.anime.title for e in favorites],
    )


def _compute_score_stats(scores: list[float]) -> ScoreStats:
    mean = statistics.mean(scores)
    median = statistics.median(scores)
    std_dev = statistics.stdev(scores) if len(scores) > 1 else 0.0
    return ScoreStats(
        mean_score=round(mean, 2),
        median_score=round(median, 2),
        score_std_dev=round(std_dev, 2),
        high_score_threshold=round(mean + 0.5 * std_dev, 2),
    )


def _normalize_and_sort(weights: dict[str, float]) -> list[tuple[str, float]]:
    if not weights:
        return []
    max_val = max(weights.values())
    if max_val == 0:
        return []
    normalized = {k: round(v / max_val, 3) for k, v in weights.items()}
    return sorted(normalized.items(), key=lambda x: x[1], reverse=True)
