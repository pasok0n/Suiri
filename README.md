# Suiri

Anime recommendations based on your AniList watchlist.

Suiri pulls your AniList profile, analyzes your taste from what you've watched and scored, fetches real candidate anime from AniList, and uses an LLM (Claude via AWS Bedrock) to rank and explain recommendations. Every recommendation comes from AniList's catalog — no hallucinated titles.

## How it works

```
Your AniList watchlist
  → Taste profile (genres, tags, studios, score patterns)
  → Mood input interpreted by LLM (genres or "similar to" an anime)
  → Candidate anime from AniList (trending, top-rated, seasonal, genre/tag matches)
  → LLM ranks candidates against your taste
  → Ranked recommendations with explanations
```

The LLM never invents titles. It receives a curated list of real anime from AniList and can only pick from that pool.

## Setup

**Requirements:** Python 3.11+, [uv](https://docs.astral.sh/uv/)

```sh
git clone https://github.com/pasok0n/Suiri.git
cd Suiri
uv sync
```

### AWS Bedrock

You need an AWS account with Bedrock model access enabled for Claude.

1. In the [AWS Console](https://console.aws.amazon.com), go to **Amazon Bedrock** → **Model catalog** and enable Claude Haiku 4.5
2. Create an IAM user with an inline policy for Bedrock access:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": [
        "arn:aws:bedrock:*::foundation-model/anthropic.*",
        "arn:aws:bedrock:*:*:inference-profile/us.anthropic.*"
      ]
    }
  ]
}
```

3. Generate access keys for the IAM user and copy the template:

```sh
cp .env.example .env
```

```
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_DEFAULT_REGION=us-east-1
SUIRI_DEFAULT_MODEL_ID=us.anthropic.claude-haiku-4-5-20251001-v1:0
```

If using temporary credentials, add `AWS_SESSION_TOKEN` as well.

## Usage

```sh
uv run suiri <anilist-username>
```

Suiri will fetch your watchlist (cached locally after the first run), show your taste profile, ask what you're in the mood for, and return ranked recommendations with cost breakdown.

### Mood input

The mood prompt is interpreted by an LLM and supports two modes:

- **Genre/vibe** — "dark psychological", "fantasy with harem", "I want to cry"
  - Extracts valid AniList genres and fetches matching candidates
- **Similar to an anime** — "something like Steins;Gate", "anime similar to Frieren"
  - Searches AniList for the anime, extracts its genres/tags/synopsis, and finds similar candidates

### Options

```
uv run suiri <username> [OPTIONS]

  -n, --count          Number of recommendations (default: 10)
  -m, --model          Bedrock model ID (default from .env)
  --region             AWS region (default: us-east-1)
  --no-interactive     Skip the mood prompt
  --refresh            Force fresh watchlist fetch from AniList (ignores cache)
```

### Examples

```sh
# Get 10 recommendations (default)
uv run suiri MyUsername

# Get 5 recommendations, skip mood prompt
uv run suiri MyUsername -n 5 --no-interactive

# Force refresh watchlist from AniList
uv run suiri MyUsername --refresh
```

## Development

```sh
# Install with dev dependencies
uv sync --all-extras

# Run tests
uv run pytest

# Lint
uv run ruff check src/ tests/
```

## Project structure

```
src/suiri/
  cli.py              CLI entry point
  models.py           Shared data models
  config.py           Settings (env-overridable)
  cache.py            Local watchlist cache (.suiri/cache/)
  anilist/
    client.py          AniList GraphQL client
    queries.py         GraphQL queries
    auth.py            Auth strategies (public / OAuth stub)
  taste/
    analyzer.py        Derive taste profile from watchlist
  candidates/
    fetcher.py         Source candidates from AniList
    dedup.py           Deduplicate and filter candidates
  recommender/
    bedrock.py         AWS Bedrock integration
    prompt.py          Prompt construction and response parsing
    mood.py            LLM-powered mood interpretation (Haiku)
  display/
    rich_output.py     Rich terminal output
```

## Notes

- Your AniList profile must be **public** for username-based lookups to work
- AniList's API is free and requires no API key
- The mood interpreter always uses Claude Haiku (cheapest model) regardless of the `--model` flag
- AWS Bedrock usage is billed per token — cost is shown after each run
- Watchlist is cached locally in `.suiri/cache/` — use `--refresh` to update
