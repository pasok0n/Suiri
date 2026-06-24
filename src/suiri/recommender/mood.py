import asyncio
import json
import logging

import boto3

from suiri.models import MoodInput
from suiri.recommender.utils import strip_code_fences

logger = logging.getLogger(__name__)

ANILIST_GENRES = [
    "Action", "Adventure", "Comedy", "Drama", "Ecchi", "Fantasy",
    "Horror", "Mahou Shoujo", "Mecha", "Music", "Mystery", "Psychological",
    "Romance", "Sci-Fi", "Slice of Life", "Sports", "Supernatural", "Thriller",
]

MOOD_SYSTEM_PROMPT = """You classify anime mood inputs. You will be given a user's input about what anime they want to watch and a list of valid AniList genres.

Valid genres: {genres}

Classify the intent and respond with ONLY valid JSON:
{{
  "type": "genre" or "reference",
  "genres": ["Genre1", "Genre2"],
  "reference_title": "Anime Title"
}}

Rules:
- If the user mentions a specific anime title (e.g. "something like Steins;Gate", "similar to Attack on Titan"), set type to "reference" and put the title in reference_title. Also set genres to what you think fits the vibe.
- If the user describes a mood or genre (e.g. "dark psychological", "fantasy with harem", "I want to cry"), set type to "genre" and pick the most relevant genres from the valid list.
- genres must ONLY contain values from the valid genres list.
- Pick 1-4 genres that best match the mood."""

HAIKU_MODEL_ID = "us.anthropic.claude-haiku-4-5-20251001-v1:0"


class MoodInterpreter:
    def __init__(self, region: str):
        self._client = boto3.client("bedrock-runtime", region_name=region)

    async def interpret(self, mood: str) -> MoodInput:
        result = await asyncio.to_thread(self._invoke, mood)
        return result

    def _invoke(self, mood: str) -> MoodInput:
        system = MOOD_SYSTEM_PROMPT.format(genres=", ".join(ANILIST_GENRES))

        try:
            response = self._client.converse(
                modelId=HAIKU_MODEL_ID,
                system=[{"text": system}],
                messages=[
                    {"role": "user", "content": [{"text": mood}]},
                ],
                inferenceConfig={"maxTokens": 256, "temperature": 0.1},
            )

            text = response["output"]["message"]["content"][0]["text"]
            text = strip_code_fences(text)

            data = json.loads(text)

            genres = [g for g in data.get("genres", []) if g in ANILIST_GENRES]

            if data.get("type") == "reference" and data.get("reference_title"):
                return MoodInput(
                    genres=genres,
                    reference_title=data["reference_title"],
                )

            return MoodInput(genres=genres if genres else ["Action", "Drama"])

        except Exception:
            logger.warning("Mood interpretation failed, falling back to defaults")
            return MoodInput(genres=["Action", "Drama"])
