# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```sh
uv sync --all-extras        # Install all dependencies (including dev)
uv run pytest                # Run all tests
uv run pytest tests/test_cache.py::test_save_and_load  # Run a single test
uv run ruff check src/ tests/        # Lint
uv run ruff check --fix src/ tests/  # Lint with autofix
uv run suiri <anilist-username>      # Run the CLI
```

## Architecture

Suiri is an anime recommendation CLI that follows a linear pipeline:

1. **Fetch watchlist** — `anilist/client.py` queries AniList's GraphQL API for the user's anime list, cached to `.suiri/cache/` as JSON
2. **Analyze taste** — `taste/analyzer.py` builds a `TasteProfile` (weighted genres, tags, studios, score stats) from completed/watching entries
3. **Interpret mood** (optional) — `recommender/mood.py` sends the user's free-text mood to Bedrock (always Haiku, hardcoded) and gets back structured `MoodInput` (genre list or reference anime title)
4. **Source candidates** — `candidates/fetcher.py` fires parallel AniList queries (trending, top-rated, seasonal, genre/tag matches, mood-based) via `asyncio.TaskGroup`, then `dedup.py` removes watched anime and keeps the top N by match score
5. **Rank with LLM** — `recommender/bedrock.py` sends the taste profile + candidates to Bedrock via the `converse` API; `prompt.py` builds the prompt and parses the JSON response
6. **Display** — `display/rich_output.py` renders results with Rich, including per-request cost estimate

All async code runs under `asyncio.run()` called from the Typer CLI entry point (`cli.py`). The `AniListClient` uses a semaphore (limit 3) for rate limiting and checks `X-RateLimit-Remaining` headers.

## Key conventions

- **Models**: All data types are Pydantic `BaseModel`s in `models.py`. `AnimeTitle.display` returns English title if available, else Romaji.
- **Config**: `config.py` uses `pydantic-settings` with `env_prefix="SUIRI_"`. Settings are overridable via env vars (e.g., `SUIRI_MAX_CANDIDATES`).
- **LLM responses**: Both LLM calls (mood + ranking) expect JSON-only output and strip markdown code fences before parsing. The mood interpreter falls back to `["Action", "Drama"]` on any failure.
- **Bedrock integration**: Uses `boto3` `bedrock-runtime` `converse` API (not `invoke_model`). Blocking calls are wrapped in `asyncio.to_thread`.
- **Tests**: Use `pytest-asyncio` with `asyncio_mode = "auto"`. Shared fixtures (`make_anime`, `make_watchlist_entry`) are in `conftest.py`. No AWS/network calls in tests — prompt building and response parsing are tested directly.
