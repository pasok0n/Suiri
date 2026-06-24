from suiri.models import Candidate


def deduplicate_and_filter(
    candidates: list[Candidate],
    watched_ids: set[int],
    max_candidates: int = 50,
) -> list[Candidate]:
    seen: dict[int, Candidate] = {}

    for c in candidates:
        if c.anime.id in watched_ids:
            continue
        existing = seen.get(c.anime.id)
        if existing is None or c.match_score > existing.match_score:
            seen[c.anime.id] = c

    result = sorted(seen.values(), key=lambda c: c.match_score, reverse=True)
    return result[:max_candidates]
