import asyncio
import json

import boto3

from suiri.models import Candidate, MoodInput, Recommendation, TasteProfile, UsageStats
from suiri.recommender.prompt import build_ranking_prompt, parse_ranking_response


class BedrockRecommender:
    def __init__(
        self,
        model_id: str,
        region: str,
    ):
        self._model_id = model_id
        self._client = boto3.client("bedrock-runtime", region_name=region)

    async def rank_candidates(
        self,
        profile: TasteProfile,
        candidates: list[Candidate],
        mood: str | None = None,
        mood_input: MoodInput | None = None,
        num_recommendations: int = 10,
    ) -> tuple[list[Recommendation], UsageStats]:
        actual_count = min(num_recommendations, len(candidates))
        system_prompt, user_message = build_ranking_prompt(
            profile, candidates, mood, mood_input, actual_count
        )

        candidate_map = {c.anime.id: c for c in candidates}

        response_text, usage = await asyncio.to_thread(
            self._invoke, system_prompt, user_message
        )

        recommendations = parse_ranking_response(response_text, candidate_map)
        return recommendations, usage

    def _invoke(self, system_prompt: str, user_message: str) -> tuple[str, UsageStats]:
        response = self._client.converse(
            modelId=self._model_id,
            system=[{"text": system_prompt}],
            messages=[
                {
                    "role": "user",
                    "content": [{"text": user_message}],
                }
            ],
            inferenceConfig={
                "maxTokens": 4096,
                "temperature": 0.3,
            },
        )

        output = response["output"]["message"]["content"]
        usage_raw = response["usage"]
        usage = UsageStats(
            input_tokens=usage_raw["inputTokens"],
            output_tokens=usage_raw["outputTokens"],
            model_id=self._model_id,
        )
        return output[0]["text"], usage
