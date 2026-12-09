from fastapi import FastAPI, HTTPException
import httpx

app = FastAPI(
    title="Football Stats Aggregator API",
    description="REST API для агрегации статистики футбольных матчей с ESPN",
    version="1.0.0"
)

# Базовый URL ESPN API (бесплатно, без ключа)
ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
ESPN_STANDINGS = "https://site.api.espn.com/apis/v2/sports/soccer"

# Маппинг лиг
LEAGUES = {
    "epl": "eng.1",
    "laliga": "esp.1",
    "bundesliga": "ger.1",
    "seriea": "ita.1",
    "ucl": "uefa.champions"
}


@app.get("/")
def root():
    """Проверка работоспособности сервиса"""
    return {
        "message": "Football Stats Aggregator API",
        "status": "working",
        "source": "ESPN",
        "available_leagues": list(LEAGUES.keys())
    }


@app.get("/standings/{league_key}")
async def get_standings(league_key: str):
    """Получить турнирную таблицу лиги (топ-10)"""
    league_code = LEAGUES.get(league_key.lower())
    if not league_code:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown league. Available: {list(LEAGUES.keys())}"
        )

    async with httpx.AsyncClient() as client:
        try:
            url = f"{ESPN_STANDINGS}/{league_code}/standings"
            resp = await client.get(url, timeout=10.0)
            resp.raise_for_status()
            data = resp.json()

            standings = []
            entries = data.get("children", [{}])[0].get("standings", {}).get("entries", [])

            for entry in entries[:10]:
                team = entry.get("team", {})
                stats = {s["name"]: s["value"] for s in entry.get("stats", [])}
                standings.append({
                    "rank": stats.get("rank"),
                    "team": team.get("displayName"),
                    "points": stats.get("points"),
                    "played": stats.get("gamesPlayed"),
                    "wins": stats.get("wins"),
                    "draws": stats.get("ties"),
                    "losses": stats.get("losses")
                })

            return {
                "league": league_key,
                "source": "ESPN",
                "top_10": standings
            }

        except httpx.HTTPStatusError as e:
            raise HTTPException(502, f"ESPN API error: {e.response.status_code}")
        except Exception as e:
            raise HTTPException(500, str(e))


@app.get("/scoreboard/{league_key}")
async def get_scoreboard(league_key: str):
    """Получить матчи лиги на текущую дату"""
    league_code = LEAGUES.get(league_key.lower())
    if not league_code:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown league. Available: {list(LEAGUES.keys())}"
        )

    async with httpx.AsyncClient() as client:
        try:
            url = f"{ESPN_BASE}/{league_code}/scoreboard"
            resp = await client.get(url, timeout=10.0)
            resp.raise_for_status()
            data = resp.json()

            matches = []
            for event in data.get("events", [])[:10]:
                competitions = event.get("competitions", [{}])[0]
                competitors = competitions.get("competitors", [])

                home = next((c for c in competitors if c.get("homeAway") == "home"), {})
                away = next((c for c in competitors if c.get("homeAway") == "away"), {})

                matches.append({
                    "match": f"{home.get('team', {}).get('displayName')} vs {away.get('team', {}).get('displayName')}",
                    "home_score": home.get("score"),
                    "away_score": away.get("score"),
                    "status": event.get("status", {}).get("type", {}).get("description"),
                    "date": event.get("date")
                })

            return {
                "league": league_key,
                "source": "ESPN",
                "fixtures": matches
            }

        except Exception as e:
            raise HTTPException(500, str(e))


@app.get("/teams/{league_key}")
async def get_teams(league_key: str):
    """Получить список команд лиги"""
    league_code = LEAGUES.get(league_key.lower())
    if not league_code:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown league. Available: {list(LEAGUES.keys())}"
        )

    async with httpx.AsyncClient() as client:
        try:
            url = f"{ESPN_BASE}/{league_code}/teams"
            resp = await client.get(url, timeout=10.0)
            resp.raise_for_status()
            data = resp.json()

            teams = []
            for team_data in data.get("sports", [{}])[0].get("leagues", [{}])[0].get("teams", []):
                team = team_data.get("team", {})
                teams.append({
                    "id": team.get("id"),
                    "name": team.get("displayName"),
                    "abbreviation": team.get("abbreviation"),
                    "logo": team.get("logos", [{}])[0].get("href") if team.get("logos") else None
                })

            return {
                "league": league_key,
                "source": "ESPN",
                "teams": teams
            }

        except Exception as e:
            raise HTTPException(500, str(e))