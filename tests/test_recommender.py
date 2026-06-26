import json

from suiri.models import (
    AnimeEntry,
    AnimeTitle,
    Candidate,
    ScoreStats,
    TagEntry,
    TasteProfile,
)
from suiri.recommender.prompt import build_ranking_prompt, parse_ranking_response


def _profile():
    return TasteProfile(
        top_genres=[("Action", 0.9), ("Thriller", 0.7), ("Sci-Fi", 0.6)],
        top_tags=[("Male Protagonist", 0.85), ("Plot Twist", 0.7)],
        score_stats=ScoreStats(
            mean_score=7.5,
            median_score=8.0,
            score_std_dev=1.2,
            high_score_threshold=8.1,
        ),
        format_preferences={"TV": 20, "MOVIE": 3},
        total_completed=50,
        total_watching=5,
        favorite_anime=[AnimeTitle(romaji="Steins;Gate", english="Steins;Gate")],
    )


def _candidate(id=100, romaji="Anime A"):
    return Candidate(
        anime=AnimeEntry(
            id=id,
            title=AnimeTitle(romaji=romaji),
            genres=["Action"],
            tags=[TagEntry(name="Shounen", rank=80)],
            studios=["Studio A"],
        ),
        source="trending",
        match_score=0.8,
    )


def _candidates():
    return [
        _candidate(100, "Anime A"),
        _candidate(200, "Anime B"),
        _candidate(300, "Anime C"),
    ]


def test_prompt_contains_all_candidates():
    system, user = build_ranking_prompt(
        _profile(), _candidates(), num_recommendations=2
    )
    assert "ONLY" in system
    assert "[ID: 100]" in user
    assert "[ID: 200]" in user
    assert "[ID: 300]" in user


def test_prompt_includes_mood():
    _, user = build_ranking_prompt(_profile(), _candidates(), mood="something dark")
    assert "something dark" in user


def test_prompt_includes_taste_profile():
    _, user = build_ranking_prompt(_profile(), _candidates())
    assert "Action" in user
    assert "Male Protagonist" in user
    assert "Steins;Gate" in user


def test_parse_valid_response():
    candidate_map = {c.anime.id: c for c in _candidates()}
    response = json.dumps(
        {
            "recommendations": [
                {
                    "anime_id": 200,
                    "rank": 1,
                    "explanation": "Great match",
                    "confidence": "high",
                },
                {
                    "anime_id": 100,
                    "rank": 2,
                    "explanation": "Good fit",
                    "confidence": "medium",
                },
            ]
        }
    )
    recs = parse_ranking_response(response, candidate_map)
    assert len(recs) == 2
    assert recs[0].rank == 1
    assert recs[0].anime.id == 200
    assert recs[1].rank == 2


def test_parse_skips_unknown_ids():
    candidate_map = {c.anime.id: c for c in _candidates()}
    response = json.dumps(
        {
            "recommendations": [
                {
                    "anime_id": 200,
                    "rank": 1,
                    "explanation": "Great",
                    "confidence": "high",
                },
                {
                    "anime_id": 99999,
                    "rank": 2,
                    "explanation": "Hallucinated",
                    "confidence": "high",
                },
            ]
        }
    )
    recs = parse_ranking_response(response, candidate_map)
    assert len(recs) == 1
    assert recs[0].anime.id == 200


def test_parse_handles_code_block_wrapper():
    candidate_map = {c.anime.id: c for c in _candidates()}
    raw = json.dumps(
        {
            "recommendations": [
                {
                    "anime_id": 100,
                    "rank": 1,
                    "explanation": "Good",
                    "confidence": "high",
                },
            ]
        }
    )
    response = f"```json\n{raw}\n```"
    recs = parse_ranking_response(response, candidate_map)
    assert len(recs) == 1


def test_parse_invalid_json_returns_empty():
    candidate_map = {c.anime.id: c for c in _candidates()}
    recs = parse_ranking_response("not valid json at all", candidate_map)
    assert recs == []


def test_parse_missing_recommendations_key_returns_empty():
    candidate_map = {c.anime.id: c for c in _candidates()}
    response = json.dumps({"other": []})
    recs = parse_ranking_response(response, candidate_map)
    assert recs == []
