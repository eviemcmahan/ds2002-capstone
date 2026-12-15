"""
DS2002 — ACC Reality Check API (team HEJ).

GET /                        hello, with the list of routes
GET /teams                   all 18 ACC teams: record, efficiency margin, opponent Barthag, and our label
GET /teams/{team}            one team's summary and its last five games (404 for an unknown team)
GET /games?date=YYYY-MM-DD   every game on that Eastern date
GET /matchup?a=...&b=...     both teams' current ratings, the favorite, and the efficiency margin gap
GET /leaders?stat=...        ACC players ranked by points, rebounds, assists, steals, or blocks per game

Reads only acc.db, which sits next to this file. It never calls ESPN or Torvik.
Run locally: uvicorn main:app --reload  then open http://127.0.0.1:8000/docs
"""
from __future__ import annotations

import os
import sqlite3

from fastapi import FastAPI, HTTPException

DB_PATH = os.path.join(os.path.dirname(__file__), "acc.db")
LEADER_STATS = {"points": "pts", "rebounds": "reb", "assists": "ast", "steals": "stl", "blocks": "blk"}
LABEL_GAP = 7  # Rank spots between record and efficiency margin, the same cutoff as Q1
LEADERS_SHOWN = 10

app = FastAPI(
    title="ACC Reality Check",
    description="Which ACC men's basketball teams are as good as their records? Built by team HEJ for DS2002, Fall 2026.",
    version="1.0.0",
)

TEAMS_SQL = f"""
WITH record AS (
    SELECT tg.team_id, COUNT(*) AS games, SUM(tg.win) AS wins, COUNT(*) - SUM(tg.win) AS losses,
           AVG(opp.barthag) AS avg_opp_barthag
    FROM team_games tg
    LEFT JOIN ratings opp ON opp.espn_id = tg.opp_id
                         AND opp.snapshot_date = (SELECT MAX(snapshot_date) FROM ratings)
    GROUP BY tg.team_id
),
ranked AS (
    SELECT t.espn_name AS team, rec.games, rec.wins, rec.losses,
           ROUND(1.0 * rec.wins / rec.games, 3) AS win_pct,
           ROUND(r.adj_em, 1) AS efficiency_margin,
           ROUND(rec.avg_opp_barthag, 3) AS avg_opp_barthag,
           RANK() OVER (ORDER BY 1.0 * rec.wins / rec.games DESC) AS win_rank,
           RANK() OVER (ORDER BY r.adj_em DESC) AS em_rank
    FROM teams t
    JOIN record rec ON rec.team_id = t.espn_id
    JOIN ratings r ON r.espn_id = t.espn_id AND r.snapshot_date = (SELECT MAX(snapshot_date) FROM ratings)
    WHERE t.acc = 1
)
SELECT team, games, wins, losses, win_pct, efficiency_margin, avg_opp_barthag,
       CASE WHEN em_rank - win_rank >= {LABEL_GAP} THEN 'record better than its play'
            WHEN win_rank - em_rank >= {LABEL_GAP} THEN 'better than its record'
            ELSE 'record matches its play' END
       || CASE WHEN avg_opp_barthag < 0.5 THEN ', weak schedule' ELSE ', tough schedule' END AS label
FROM ranked
"""


def _query(sql: str, params: tuple = ()) -> list[dict]:
    """Run one query against acc.db and return each row as a dictionary."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def _find_team(name: str) -> dict:
    """Match an ACC team by its ESPN or Torvik spelling, such as Miami or Miami FL. Unknown names return 404."""
    rows = _query(
        """
        SELECT t.espn_id, t.espn_name
        FROM team_crosswalk c
        JOIN teams t ON t.espn_id = c.espn_id
        WHERE lower(c.source_name) = lower(?) AND t.acc = 1
        """,
        (name,),
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"No ACC team named {name}. Try /teams for the list.")
    return rows[0]


def _team_rating(espn_id: int, espn_name: str) -> dict:
    """One team's ratings from the newest Torvik snapshot."""
    return _query(
        """
        SELECT ? AS team, record, ROUND(adjoe, 1) AS adjoe, ROUND(adjde, 1) AS adjde,
               ROUND(adj_em, 1) AS efficiency_margin, ROUND(barthag, 3) AS barthag, barthag_rank
        FROM ratings
        WHERE espn_id = ? AND snapshot_date = (SELECT MAX(snapshot_date) FROM ratings)
        """,
        (espn_name, espn_id),
    )[0]


@app.get("/")
def root():
    return {
        "message": "ACC Reality Check API",
        "routes": ["/teams", "/teams/{team}", "/games?date=YYYY-MM-DD", "/matchup?a=...&b=...", "/leaders?stat=...", "/docs"],
    }


@app.get("/teams")
def teams():
    """All 18 ACC teams with record, efficiency margin, average opponent Barthag, and our label."""
    return _query(TEAMS_SQL + " ORDER BY efficiency_margin DESC")


@app.get("/teams/{team}")
def team(team: str):
    """One team's summary and its last five games, with opponent and margin. An unknown team returns 404."""
    found = _find_team(team)
    summary = _query(TEAMS_SQL + " WHERE team = ?", (found["espn_name"],))[0]
    last_five = _query(
        """
        SELECT game_date, opponent, site, pts_for, pts_against, margin
        FROM team_games
        WHERE team_id = ?
        ORDER BY game_date DESC
        LIMIT 5
        """,
        (found["espn_id"],),
    )
    return {"team": summary, "last_five_games": last_five}


@app.get("/games")
def games(date: str):
    """Every game in our database on one Eastern date, written YYYY-MM-DD, with both teams and both scores."""
    return _query(
        """
        SELECT game_id, game_date, home_team, home_pts, away_team, away_pts, neutral_site
        FROM games
        WHERE game_date = ?
        ORDER BY start_utc
        """,
        (date,),
    )


@app.get("/matchup")
def matchup(a: str, b: str):
    """Both teams' current ratings, which one is the favorite (higher Barthag), and the gap between their efficiency margins."""
    first, second = _find_team(a), _find_team(b)
    if first["espn_id"] == second["espn_id"]:
        raise HTTPException(status_code=400, detail="Pick two different teams.")
    sides = [_team_rating(first["espn_id"], first["espn_name"]), _team_rating(second["espn_id"], second["espn_name"])]
    favorite = max(sides, key=lambda side: side["barthag"])
    return {
        "teams": sides,
        "favorite": favorite["team"],
        "efficiency_margin_gap": round(abs(sides[0]["efficiency_margin"] - sides[1]["efficiency_margin"]), 1),
    }


@app.get("/leaders")
def leaders(stat: str):
    """ACC players ranked by points, rebounds, assists, steals, or blocks per game. Any other stat returns 400."""
    if stat not in LEADER_STATS:
        raise HTTPException(status_code=400, detail=f"stat must be one of: {', '.join(LEADER_STATS)}")
    column = LEADER_STATS[stat]  # Safe: the column name comes from our own list, never from the request
    return _query(
        f"""
        SELECT pg.player, t.espn_name AS team, COUNT(*) AS games,
               ROUND(1.0 * SUM(pg.{column}) / COUNT(*), 1) AS per_game
        FROM player_games pg
        JOIN teams t ON t.espn_id = pg.team_id
        WHERE t.acc = 1
        GROUP BY pg.player_id
        ORDER BY per_game DESC
        LIMIT ?
        """,
        (LEADERS_SHOWN,),
    )

@app.get("/predictions")
def predictions():
    """Every game after our first ratings snapshot, with the favorite from the newest snapshot dated before the game and the winner."""
    return _query(
        """
        WITH g AS (
            SELECT games.*,
                   (SELECT MAX(snapshot_date) FROM ratings
                    WHERE snapshot_date < games.game_date) AS snapshot_used -- Newest snapshot dated strictly before the game
            FROM games
            WHERE game_date > (SELECT MIN(snapshot_date) FROM ratings) -- Only games after our first snapshot
              AND both_rated = 1 -- Both teams need a rating to pick a favorite
        )
        SELECT g.game_id, g.game_date, g.snapshot_used, g.home_team, g.away_team, g.home_pts, g.away_pts,
               ROUND(rh.barthag, 3) AS home_barthag, ROUND(ra.barthag, 3) AS away_barthag,
               CASE WHEN rh.barthag > ra.barthag THEN g.home_team ELSE g.away_team END AS favorite,
               CASE WHEN g.home_pts > g.away_pts THEN g.home_team ELSE g.away_team END AS winner,
               (rh.barthag > ra.barthag) = (g.home_pts > g.away_pts) AS favorite_won -- 1 if the higher Barthag won
        FROM g
        JOIN ratings rh ON rh.espn_id = g.home_id AND rh.snapshot_date = g.snapshot_used
        JOIN ratings ra ON ra.espn_id = g.away_id AND ra.snapshot_date = g.snapshot_used
        ORDER BY g.game_date, g.game_id
        """
    )
