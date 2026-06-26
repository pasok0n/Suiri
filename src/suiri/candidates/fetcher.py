import asyncio
import logging
from datetime import datetime

from suiri.anilist.client import AniListClient
from suiri.candidates.dedup import deduplicate_and_filter
from suiri.config import settings
from suiri.models import AnimeEntry, Candidate, MoodInput, TasteProfile

logger = logging.getLogger(__name__)

SEASONS = {
    1: "WINTER",
    2: "WINTER",
    3: "WINTER",
    4: "SPRING",
    5: "SPRING",
    6: "SPRING",
    7: "SUMMER",
    8: "SUMMER",
    9: "SUMMER",
    10: "FALL",
    11: "FALL",
    12: "FALL",
}


def _current_season() -> tuple[str, int]:
    now = datetime.now()
    return SEASONS[now.month], now.year


def _score_candidate(anime: AnimeEntry, profile: TasteProfile, source: str) -> float:
    score = 0.0

    profile_genres = {g: w for g, w in profile.top_genres}
    for genre in anime.genres:
        if genre in profile_genres:
            score += profile_genres[genre] * 0.3

    profile_tags = {t: w for t, w in profile.top_tags[:50]}
    for tag in anime.tags:
        if tag.name in profile_tags:
            score += profile_tags[tag.name] * (tag.rank / 100.0) * 0.2

    disliked_tags = {t: w for t, w in profile.disliked_tags}
    for tag in anime.tags:
        if tag.name in disliked_tags:
            score -= disliked_tags[tag.name] * (tag.rank / 100.0) * 0.15

    if anime.average_score and anime.average_score >= 75:
        score += (anime.average_score / 100.0) * 0.1

    source_bonus = {
        "trending":    0.005,
        "top_rated":   0.008,
        "seasonal":    0.003,
        "genre_match": 0.010,
        "tag_match":   0.010,
        "mood":        0.012,
    }
    score += source_bonus.get(source, 0)

    return max(score, 0.0)


class CandidateFetcher:
    def __init__(self, client: AniListClient):
        self._client = client

    async def fetch_candidates(
        self,
        profile: TasteProfile,
        watched_ids: set[int],
        mood: MoodInput | None = None,
    ) -> list[Candidate]:
        season, year = _current_season()
        top_genres = [g for g, _ in profile.top_genres[:3]]
        top_tags = [t for t, _ in profile.top_tags[:5]]

        sources: list[str] = []
        coros: list = []

        sources.append("trending")
        coros.append(self._client.get_trending())

        sources.append("top_rated")
        coros.append(self._client.get_top_rated())

        sources.append("seasonal")
        coros.append(self._client.get_seasonal(season, year))

        if top_genres:
            sources.append("genre_match")
            coros.append(self._client.get_by_genres(top_genres))

        if top_tags:
            sources.append("tag_match")
            coros.append(self._client.get_by_tags(top_tags))

        if mood:
            if mood.references:
                for ref in mood.references:
                    if ref.genres:
                        sources.append("mood")
                        coros.append(self._client.get_by_genres(ref.genres[:3]))
                    if ref.tags:
                        sources.append("mood")
                        coros.append(self._client.get_by_tags(ref.tags[:3]))
            elif mood.genres:
                for genre in mood.genres:
                    sources.append("mood")
                    coros.append(self._client.get_by_genres([genre], per_page=30))

        results = await asyncio.gather(*coros, return_exceptions=True)

        candidates: list[Candidate] = []
        for source, result in zip(sources, results, strict=True):
            if isinstance(result, BaseException):
                logger.warning("Candidate source '%s' failed: %s", source, result)
                continue
            for anime in result:
                candidates.append(
                    Candidate(
                        anime=anime,
                        source=source,
                        match_score=_score_candidate(anime, profile, source),
                    )
                )

        return deduplicate_and_filter(candidates, watched_ids, settings.max_candidates)
