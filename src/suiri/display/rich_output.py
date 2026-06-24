from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from suiri.models import Recommendation, TasteProfile, UsageStats

PRICING = {
    "claude-haiku-4-5": {"input": 1.00, "output": 5.00},
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "claude-opus-4-8": {"input": 5.00, "output": 25.00},
}
DEFAULT_PRICING = {"input": 1.00, "output": 5.00}

console = Console()


def display_taste_profile(profile: TasteProfile) -> None:
    table = Table(title="Your Taste Profile", show_header=False, box=None, padding=(0, 2))
    table.add_column("Category", style="bold cyan")
    table.add_column("Details")

    if profile.top_genres:
        genres = ", ".join(f"{g} ({w:.2f})" for g, w in profile.top_genres[:8])
        table.add_row("Top Genres", genres)

    if profile.top_tags:
        tags = ", ".join(f"{t} ({w:.2f})" for t, w in profile.top_tags[:8])
        table.add_row("Top Tags", tags)

    if profile.preferred_studios:
        studios = ", ".join(f"{s} ({w:.2f})" for s, w in profile.preferred_studios[:5])
        table.add_row("Studios", studios)

    if profile.score_stats:
        stats = profile.score_stats
        table.add_row(
            "Avg Score",
            f"{stats.mean_score}/10 (likes above {stats.high_score_threshold}/10)",
        )

    if profile.format_preferences:
        total = sum(profile.format_preferences.values())
        fmt = ", ".join(
            f"{k} ({v / total * 100:.0f}%)"
            for k, v in sorted(
                profile.format_preferences.items(), key=lambda x: x[1], reverse=True
            )
        )
        table.add_row("Formats", fmt)

    table.add_row("Completed", str(profile.total_completed))
    table.add_row("Watching", str(profile.total_watching))

    if profile.favorite_anime:
        favs = ", ".join(t.display for t in profile.favorite_anime[:5])
        table.add_row("Favorites", favs)

    console.print()
    console.print(table)
    console.print()


def display_recommendations(recommendations: list[Recommendation]) -> None:
    console.print()
    console.print(
        Text("Top Recommendations", style="bold magenta"),
        justify="center",
    )
    console.print()

    for rec in recommendations:
        anime = rec.anime
        title = anime.title.display
        genres = ", ".join(anime.genres) if anime.genres else "N/A"
        studios = ", ".join(anime.studios) if anime.studios else "N/A"
        eps = f"{anime.episodes} episodes" if anime.episodes else "Unknown episodes"
        score = f"Score: {anime.average_score}/100" if anime.average_score else ""

        subtitle = f"{genres} | {studios} | {eps}"
        if score:
            subtitle += f" | {score}"

        confidence_colors = {"high": "green", "medium": "yellow", "low": "red"}
        conf_color = confidence_colors.get(rec.confidence, "white")

        content = Text()
        content.append(subtitle + "\n", style="dim")
        content.append(f"Confidence: ", style="dim")
        content.append(f"{rec.confidence}\n\n", style=conf_color)
        content.append(rec.explanation)

        if anime.site_url:
            content.append(f"\n\n{anime.site_url}", style="dim underline")

        panel = Panel(
            content,
            title=f"[bold]#{rec.rank} {title}[/bold]",
            title_align="left",
            border_style="blue",
            padding=(1, 2),
        )
        console.print(panel)


def display_usage(usage: UsageStats) -> None:
    pricing = DEFAULT_PRICING
    for key, rates in PRICING.items():
        if key in usage.model_id:
            pricing = rates
            break

    input_cost = (usage.input_tokens / 1_000_000) * pricing["input"]
    output_cost = (usage.output_tokens / 1_000_000) * pricing["output"]
    total_cost = input_cost + output_cost

    console.print()
    console.print(
        f"[dim]Bedrock usage: {usage.input_tokens:,} input + {usage.output_tokens:,} output "
        f"= {usage.total_tokens:,} tokens (${total_cost:.4f})[/dim]"
    )
