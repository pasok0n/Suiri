import asyncio
from typing import Annotated

import typer
from rich.console import Console
from rich.prompt import Prompt

from suiri.anilist.client import AniListClient
from suiri.cache import load_watchlist, save_watchlist
from suiri.candidates.fetcher import CandidateFetcher
from suiri.config import settings
from suiri.display.rich_output import display_recommendations, display_taste_profile, display_usage
from suiri.models import MoodInput
from suiri.recommender.bedrock import BedrockRecommender
from suiri.recommender.mood import MoodInterpreter
from suiri.taste.analyzer import analyze_watchlist

app = typer.Typer(
    name="suiri",
    help="Anime recommendations based on your AniList watchlist.",
    no_args_is_help=True,
)
console = Console()


async def _run(
    username: str,
    count: int,
    model: str,
    region: str,
    interactive: bool,
    refresh: bool,
) -> None:
    async with AniListClient() as client:
        fetcher = CandidateFetcher(client)
        recommender = BedrockRecommender(model_id=model, region=region)

        console.print(f"\n[bold]Suiri[/bold] - Anime Recommender\n")

        cached = None if refresh else load_watchlist(username)

        if cached is not None:
            watchlist = cached
            source = "[dim][cached][/dim]"
        else:
            with console.status("Fetching watchlist from AniList..."):
                watchlist = await client.get_user_watchlist(username)
            save_watchlist(username, watchlist)
            source = "[dim][from AniList][/dim]"

        completed = sum(1 for e in watchlist if e.user_status == "COMPLETED")
        watching = sum(1 for e in watchlist if e.user_status == "CURRENT")
        planned = sum(1 for e in watchlist if e.user_status == "PLANNING")
        console.print(
            f"Found [bold]{len(watchlist)}[/bold] anime "
            f"({completed} completed, {watching} watching, {planned} planned) {source}"
        )

        with console.status("Analyzing your taste..."):
            profile = analyze_watchlist(watchlist)

        display_taste_profile(profile)

        mood_text: str | None = None
        mood_input: MoodInput | None = None

        if interactive:
            mood_text = Prompt.ask(
                "[bold cyan]What are you in the mood for?[/bold cyan] "
                "(genre, vibe, anime title, or press Enter to skip)",
                default="",
            )
            mood_text = mood_text.strip() or None

        if mood_text:
            interpreter = MoodInterpreter(region=region)
            with console.status("Interpreting your mood..."):
                mood_input = await interpreter.interpret(mood_text)

            if mood_input.references:
                found = []
                for ref in mood_input.references:
                    with console.status(f'Looking up "{ref.title}" on AniList...'):
                        results = await client.search_anime(ref.title)
                    if results:
                        anime = results[0]
                        ref.title = anime.title.display
                        ref.anime_id = anime.id
                        ref.synopsis = anime.description
                        ref.genres = anime.genres
                        ref.tags = [t.name for t in anime.tags[:10]]
                        found.append(ref)
                        console.print(
                            f"Found: [bold]{ref.title}[/bold] "
                            f"({', '.join(ref.genres)})"
                        )
                    else:
                        console.print(
                            f'[yellow]Couldn\'t find "{ref.title}" on AniList, '
                            f"using genres instead[/yellow]"
                        )
                mood_input.references = found
                if not mood_input.genres and found:
                    mood_input.genres = list(
                        dict.fromkeys(g for r in found for g in r.genres)
                    )[:4]
            else:
                console.print(
                    f"Mood genres: [bold]{', '.join(mood_input.genres)}[/bold]"
                )

        watched_ids = {e.anime.id for e in watchlist}

        with console.status("Sourcing candidates from AniList..."):
            candidates = await fetcher.fetch_candidates(
                profile, watched_ids, mood_input
            )

        console.print(f"Found [bold]{len(candidates)}[/bold] candidates after dedup")

        with console.status("Ranking with Claude..."):
            recommendations, usage = await recommender.rank_candidates(
                profile, candidates, mood=mood_text,
                mood_input=mood_input, num_recommendations=count,
            )

        if not recommendations:
            console.print(
                "\n[bold yellow]Warning:[/bold yellow] No recommendations could be produced. "
                "The LLM response may not have matched any candidates. "
                "Try again or adjust your mood input."
            )
            display_usage(usage)
            return

        display_recommendations(recommendations)
        display_usage(usage)


@app.command()
def recommend(
    username: Annotated[str, typer.Argument(help="Your AniList username")],
    count: Annotated[
        int, typer.Option("--count", "-n", help="Number of recommendations")
    ] = 10,
    model: Annotated[
        str, typer.Option("--model", "-m", help="Bedrock model ID")
    ] = settings.default_model_id,
    region: Annotated[
        str, typer.Option("--region", help="AWS region")
    ] = settings.default_aws_region,
    no_interactive: Annotated[
        bool, typer.Option("--no-interactive", help="Skip mood prompt")
    ] = False,
    refresh: Annotated[
        bool, typer.Option("--refresh", help="Force fresh watchlist fetch from AniList")
    ] = False,
) -> None:
    """Get anime recommendations based on your AniList watchlist."""
    asyncio.run(
        _run(username, count, model, region, interactive=not no_interactive, refresh=refresh)
    )
