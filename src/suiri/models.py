from datetime import date

from pydantic import BaseModel


class AnimeTitle(BaseModel):
    romaji: str
    english: str | None = None

    @property
    def display(self) -> str:
        return self.english or self.romaji


class TagEntry(BaseModel):
    name: str
    rank: int


class AnimeEntry(BaseModel):
    id: int
    title: AnimeTitle
    genres: list[str] = []
    tags: list[TagEntry] = []
    average_score: int | None = None
    popularity: int | None = None
    studios: list[str] = []
    format: str | None = None
    episodes: int | None = None
    season: str | None = None
    season_year: int | None = None
    status: str | None = None
    cover_image_url: str | None = None
    description: str | None = None
    site_url: str | None = None


class WatchlistEntry(BaseModel):
    anime: AnimeEntry
    user_status: str
    score: float | None = None
    completed_at: date | None = None


class ScoreStats(BaseModel):
    mean_score: float
    median_score: float
    score_std_dev: float
    high_score_threshold: float


class TasteProfile(BaseModel):
    top_genres: list[tuple[str, float]]
    top_tags: list[tuple[str, float]]
    disliked_tags: list[tuple[str, float]] = []
    score_stats: ScoreStats | None = None
    format_preferences: dict[str, int] = {}
    total_completed: int = 0
    total_watching: int = 0
    favorite_anime: list[AnimeTitle] = []


class Candidate(BaseModel):
    anime: AnimeEntry
    source: str
    match_score: float = 0.0


class Recommendation(BaseModel):
    anime: AnimeEntry
    rank: int
    explanation: str
    confidence: str


class ReferenceAnime(BaseModel):
    title: str
    anime_id: int | None = None
    synopsis: str | None = None
    genres: list[str] = []
    tags: list[str] = []


class MoodInput(BaseModel):
    genres: list[str] = []
    references: list[ReferenceAnime] = []


class UsageStats(BaseModel):
    input_tokens: int
    output_tokens: int
    model_id: str

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens
