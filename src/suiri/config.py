from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    anilist_api_url: str = "https://graphql.anilist.co"
    default_model_id: str
    default_aws_region: str
    max_candidates: int = 75
    num_recommendations: int = 10
    cache_dir: str = ".suiri/cache"

    model_config = {"env_prefix": "SUIRI_"}


settings = Settings()
