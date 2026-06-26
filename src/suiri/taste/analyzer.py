import math
import statistics
from collections import defaultdict
from datetime import date

from suiri.models import ScoreStats, TasteProfile, WatchlistEntry

_HALF_LIFE_YEARS = 2.0


def _recency_decay(completed_at: date | None) -> float:
    if completed_at is None:
        return 1.0
    age_years = (date.today() - completed_at).days / 365.25
    return math.exp(-math.log(2) * age_years / _HALF_LIFE_YEARS)


def analyze_watchlist(watchlist: list[WatchlistEntry]) -> TasteProfile:
    active = [
        e for e in watchlist if e.user_status in ("COMPLETED", "CURRENT", "REPEATING")
    ]

    if not active:
        return TasteProfile(
            top_genres=[],
            top_tags=[],
        )

    scores = [e.score for e in active if e.score and e.score > 0]
    score_stats = _compute_score_stats(scores) if scores else None
    default_weight = 0.5

    genre_weights: dict[str, float] = defaultdict(float)
    tag_weights: dict[str, float] = defaultdict(float)
    tag_scores: dict[str, list[float]] = defaultdict(list)
    format_counts: dict[str, int] = defaultdict(int)

    for entry in active:
        raw_weight = (entry.score / 10.0) if (entry.score and entry.score > 0) else default_weight
        weight = raw_weight * _recency_decay(entry.completed_at)

        for genre in entry.anime.genres:
            genre_weights[genre] += weight

        for tag in entry.anime.tags:
            tag_weights[tag.name] += weight * (tag.rank / 100.0)
            if entry.score and entry.score > 0:
                tag_scores[tag.name].append(entry.score)

        if entry.anime.format:
            format_counts[entry.anime.format] += 1

    top_genres = _normalize_and_sort(genre_weights)
    top_tags = _normalize_and_sort(tag_weights)
    disliked_tags = _compute_disliked_tags(tag_scores, score_stats)

    completed = [e for e in watchlist if e.user_status == "COMPLETED"]
    watching = [e for e in watchlist if e.user_status == "CURRENT"]

    favorites = sorted(
        [e for e in active if e.score and e.score > 0],
        key=lambda e: e.score or 0,
        reverse=True,
    )[:10]

    return TasteProfile(
        top_genres=top_genres[:15],
        top_tags=top_tags[:100],
        disliked_tags=disliked_tags,
        score_stats=score_stats,
        format_preferences=dict(format_counts),
        total_completed=len(completed),
        total_watching=len(watching),
        favorite_anime=[e.anime.title for e in favorites],
    )


def _compute_disliked_tags(
    tag_scores: dict[str, list[float]],
    score_stats: ScoreStats | None,
) -> list[tuple[str, float]]:
    if not score_stats or score_stats.score_std_dev == 0:
        return []
    threshold = score_stats.mean_score - 0.5 * score_stats.score_std_dev
    disliked: list[tuple[str, float]] = []
    for tag, scores in tag_scores.items():
        if len(scores) >= 3:
            avg = statistics.mean(scores)
            if avg < threshold:
                strength = round((threshold - avg) / score_stats.mean_score, 3)
                disliked.append((tag, strength))
    disliked.sort(key=lambda x: x[1], reverse=True)
    return disliked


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
