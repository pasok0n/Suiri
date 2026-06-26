import json
import logging

from suiri.models import Candidate, MoodInput, Recommendation, TasteProfile
from suiri.recommender.utils import strip_code_fences

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an anime recommendation expert. You will be given a user's taste profile and a list of candidate anime. Your job is to select and rank the best recommendations from ONLY the provided candidates.

RULES:
- You MUST ONLY recommend anime from the candidate list provided.
- For anime_id, use the AniList ID shown in brackets (e.g. [ID: 154587] means anime_id is 154587). Do NOT use the list number.
- Do NOT invent, hallucinate, or suggest any anime not in the candidate list.
- Provide exactly {count} recommendations, ranked from best to worst fit.

Respond with ONLY valid JSON in this exact format, no other text:
{{
  "recommendations": [
    {{
      "anime_id": <the AniList ID from the [ID: ...] bracket, e.g. 154587>,
      "rank": <integer starting at 1>,
      "explanation": "<2-3 sentences explaining why this fits the user's taste>",
      "confidence": "<high|medium|low>"
    }}
  ]
}}"""


def build_ranking_prompt(
    profile: TasteProfile,
    candidates: list[Candidate],
    mood: str | None = None,
    mood_input: MoodInput | None = None,
    num_recommendations: int = 10,
) -> tuple[str, str]:
    system = SYSTEM_PROMPT.format(count=num_recommendations)

    parts = ["## User Taste Profile\n"]

    if profile.top_genres:
        genre_str = ", ".join(f"{g} ({w:.2f})" for g, w in profile.top_genres[:8])
        parts.append(f"**Top Genres:** {genre_str}")

    if profile.top_tags:
        tag_str = ", ".join(f"{t} ({w:.2f})" for t, w in profile.top_tags[:10])
        parts.append(f"**Top Tags:** {tag_str}")

    if profile.disliked_tags:
        dt_str = ", ".join(f"{t} ({w:.2f})" for t, w in profile.disliked_tags[:8])
        parts.append(f"**Disliked Tags:** {dt_str}")

    if profile.score_stats:
        stats = profile.score_stats
        parts.append(
            f"**Scoring Tendency:** Mean score {stats.mean_score}/10, "
            f"likes anime above {stats.high_score_threshold}/10"
        )

    if profile.format_preferences:
        total = sum(profile.format_preferences.values())
        fmt_str = ", ".join(
            f"{k} ({v / total * 100:.0f}%)"
            for k, v in sorted(
                profile.format_preferences.items(), key=lambda x: x[1], reverse=True
            )
        )
        parts.append(f"**Format Preference:** {fmt_str}")

    if profile.favorite_anime:
        fav_str = ", ".join(t.display for t in profile.favorite_anime[:8])
        parts.append(f"**Favorite Anime:** {fav_str}")

    if mood:
        parts.append(f"\n**Current Mood:** The user is in the mood for: {mood}")

    if mood_input and mood_input.references:
        parts.append(f"\n## Reference Anime")
        titles = ", ".join(f'"{r.title}"' for r in mood_input.references)
        parts.append(f"The user wants something with the vibe of: {titles}")
        for ref in mood_input.references:
            parts.append(f"\n### {ref.title}")
            if ref.synopsis:
                parts.append(f"Synopsis: {ref.synopsis}")
            if ref.genres:
                parts.append(f"Genres: {', '.join(ref.genres)}")
            if ref.tags:
                parts.append(f"Tags: {', '.join(ref.tags)}")
        parts.append(
            "\nPrioritize candidates that share similar themes, tone, "
            "and setting with these reference anime."
        )

    parts.append("\n## Candidate Anime (select ONLY from this list)\n")

    for i, c in enumerate(candidates, 1):
        anime = c.anime
        tags_str = ", ".join(f"{t.name} ({t.rank})" for t in anime.tags[:5])
        synopsis = ""
        if anime.description:
            truncated = anime.description[:200].rsplit(" ", 1)[0] + "…"
            synopsis = f" Synopsis: {truncated}"
        line = (
            f'{i}. [ID: {anime.id}] "{anime.title.display}" - '
            f"Genres: {', '.join(anime.genres)}. "
            f"Tags: {tags_str}. "
            f"Score: {anime.average_score or 'N/A'}. "
            f"Studios: {', '.join(anime.studios) or 'N/A'}. "
            f"Format: {anime.format or 'N/A'}. "
            f"Episodes: {anime.episodes or 'N/A'}."
            f"{synopsis}"
        )
        parts.append(line)

    parts.append(
        f"\n## Task\nFrom the candidates above, select the {num_recommendations} "
        "best matches for this user's taste profile. Rank them and explain each "
        "choice. Consider genre alignment, tag overlap, score quality, and current "
        "mood (if specified). Avoid or heavily penalize anime that feature the "
        "user's disliked tags."
    )

    return system, "\n".join(parts)


def parse_ranking_response(
    response_text: str,
    candidate_map: dict[int, Candidate],
) -> list[Recommendation]:
    text = strip_code_fences(response_text)

    try:
        data = json.loads(text)
    except (json.JSONDecodeError, ValueError):
        logger.warning("Failed to parse LLM ranking response: %.200s", text)
        return []
    recs = data.get("recommendations", [])

    results: list[Recommendation] = []
    for rec in recs:
        anime_id = rec["anime_id"]
        candidate = candidate_map.get(anime_id)
        if candidate is None:
            logger.warning("LLM returned unknown anime_id %d — skipping", anime_id)
            continue
        results.append(
            Recommendation(
                anime=candidate.anime,
                rank=rec["rank"],
                explanation=rec["explanation"],
                confidence=rec.get("confidence", "medium"),
            )
        )

    results.sort(key=lambda r: r.rank)
    return results
