MEDIA_FIELDS = """
    id
    title { romaji english }
    genres
    tags { name rank }
    averageScore
    popularity
    studios(isMain: true) { nodes { name } }
    format
    episodes
    season
    seasonYear
    status
    description(asHtml: false)
    siteUrl
"""

WATCHLIST_QUERY = """
query ($userName: String!) {
  MediaListCollection(userName: $userName, type: ANIME) {
    lists {
      status
      entries {
        score(format: POINT_10_DECIMAL)
        status
        completedAt { year month day }
        media {
          %s
        }
      }
    }
  }
}
""" % MEDIA_FIELDS

PAGE_QUERY_TEMPLATE = """
query ($page: Int, $perPage: Int%s) {
  Page(page: $page, perPage: $perPage) {
    pageInfo { hasNextPage currentPage }
    media(type: ANIME%s) {
      %s
    }
  }
}
"""

TRENDING_QUERY = PAGE_QUERY_TEMPLATE % ("", ", sort: [TRENDING_DESC]", MEDIA_FIELDS)

TOP_RATED_QUERY = PAGE_QUERY_TEMPLATE % (
    "",
    ", sort: [SCORE_DESC], popularity_greater: 5000",
    MEDIA_FIELDS,
)

SEASONAL_QUERY = PAGE_QUERY_TEMPLATE % (
    ", $season: MediaSeason, $seasonYear: Int",
    ", season: $season, seasonYear: $seasonYear, sort: [POPULARITY_DESC]",
    MEDIA_FIELDS,
)

GENRE_QUERY = PAGE_QUERY_TEMPLATE % (
    ", $genres: [String]",
    ", genre_in: $genres, sort: [SCORE_DESC, POPULARITY_DESC]",
    MEDIA_FIELDS,
)

TAG_QUERY = PAGE_QUERY_TEMPLATE % (
    ", $tags: [String]",
    ", tag_in: $tags, minimumTagRank: 60, sort: [SCORE_DESC]",
    MEDIA_FIELDS,
)

SEARCH_QUERY = PAGE_QUERY_TEMPLATE % (
    ", $search: String",
    ", search: $search, sort: [SEARCH_MATCH]",
    MEDIA_FIELDS,
)
