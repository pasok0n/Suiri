import asyncio
from datetime import date

import httpx

from suiri.anilist.auth import PublicAuth
from suiri.anilist.queries import (
    GENRE_QUERY,
    SEARCH_QUERY,
    SEASONAL_QUERY,
    TAG_QUERY,
    TOP_RATED_QUERY,
    TRENDING_QUERY,
    WATCHLIST_QUERY,
)
from suiri.config import settings
from suiri.models import AnimeEntry, TagEntry, WatchlistEntry


def _parse_media(raw: dict) -> AnimeEntry:
    studios_raw = raw.get("studios", {}).get("nodes", [])
    return AnimeEntry(
        id=raw["id"],
        title=raw["title"],
        genres=raw.get("genres", []),
        tags=[TagEntry(name=t["name"], rank=t["rank"]) for t in raw.get("tags", [])],
        average_score=raw.get("averageScore"),
        popularity=raw.get("popularity"),
        studios=[s["name"] for s in studios_raw],
        format=raw.get("format"),
        episodes=raw.get("episodes"),
        season=raw.get("season"),
        season_year=raw.get("seasonYear"),
        status=raw.get("status"),
        description=raw.get("description"),
        site_url=raw.get("siteUrl"),
    )


class AniListClient:
    def __init__(self, auth: PublicAuth | None = None):
        self._auth = auth or PublicAuth()
        self._url = settings.anilist_api_url
        self._semaphore = asyncio.Semaphore(3)
        self._http: httpx.AsyncClient | None = None

    async def __aenter__(self):
        self._http = httpx.AsyncClient()
        return self

    async def __aexit__(self, *exc):
        if self._http:
            await self._http.aclose()
            self._http = None

    async def _request(self, query: str, variables: dict | None = None) -> dict:
        if self._http is None:
            self._http = httpx.AsyncClient()

        async with self._semaphore:
            resp = await self._http.post(
                self._url,
                json={"query": query, "variables": variables or {}},
                headers=self._auth.get_headers(),
                timeout=30.0,
            )

        resp.raise_for_status()

        remaining = resp.headers.get("X-RateLimit-Remaining")
        if remaining and int(remaining) < 10:
            await asyncio.sleep(2.0)

        data = resp.json()

        if "errors" in data:
            raise RuntimeError(
                f"AniList API error: {data['errors'][0]['message']}"
            )

        return data["data"]

    async def get_user_watchlist(self, username: str) -> list[WatchlistEntry]:
        data = await self._request(WATCHLIST_QUERY, {"userName": username})
        collection = data["MediaListCollection"]
        entries: list[WatchlistEntry] = []

        for media_list in collection["lists"]:
            for entry in media_list["entries"]:
                anime = _parse_media(entry["media"])
                ca = entry.get("completedAt") or {}
                completed_at = None
                if ca.get("year") and ca.get("month") and ca.get("day"):
                    completed_at = date(ca["year"], ca["month"], ca["day"])
                entries.append(
                    WatchlistEntry(
                        anime=anime,
                        user_status=entry["status"],
                        score=entry["score"] if entry["score"] else None,
                        completed_at=completed_at,
                    )
                )

        return entries

    async def _fetch_page(
        self, query: str, variables: dict | None = None, per_page: int = 50
    ) -> list[AnimeEntry]:
        variables = {**(variables or {}), "page": 1, "perPage": per_page}
        data = await self._request(query, variables)
        page = data["Page"]
        return [_parse_media(m) for m in page["media"]]

    async def get_trending(self, per_page: int = 50) -> list[AnimeEntry]:
        return await self._fetch_page(TRENDING_QUERY, per_page=per_page)

    async def get_top_rated(self, per_page: int = 50) -> list[AnimeEntry]:
        return await self._fetch_page(TOP_RATED_QUERY, per_page=per_page)

    async def get_seasonal(
        self, season: str, year: int, per_page: int = 50
    ) -> list[AnimeEntry]:
        return await self._fetch_page(
            SEASONAL_QUERY,
            {"season": season, "seasonYear": year},
            per_page=per_page,
        )

    async def get_by_genres(
        self, genres: list[str], per_page: int = 50
    ) -> list[AnimeEntry]:
        return await self._fetch_page(
            GENRE_QUERY, {"genres": genres}, per_page=per_page
        )

    async def get_by_tags(
        self, tags: list[str], per_page: int = 50
    ) -> list[AnimeEntry]:
        return await self._fetch_page(TAG_QUERY, {"tags": tags}, per_page=per_page)

    async def search_anime(
        self, query: str, per_page: int = 5
    ) -> list[AnimeEntry]:
        return await self._fetch_page(
            SEARCH_QUERY, {"search": query}, per_page=per_page
        )
