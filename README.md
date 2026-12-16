# ACC Reality Check

**DS2002 · Fall 2026 · Capstone · Evie McMahan, Honor Dold, Julia McPhillips**

Which ACC men's basketball teams are as good as their records, and which ones have built their records on easy opponents?

## Responsibilities

| Area | Owner | What they are responsible for |
|------|-------|-------------------------------|
| Ratings CSV and name crosswalk | Evie | Torvik pulls and regular snapshots, ESPN to Torvik name matching, crosswalk assertions |
| ESPN pulls and box scores | Honor | Scoreboard and summary pulls, saved raw JSON, UTC to Eastern dates, `team_games` and `player_games`, possessions |
| SQLite schema and queries | Julia | `acc.db` tables and primary keys, safe rerun load, SQL for Q1 to Q6, charts 1 to 3, decision log |
| API and PythonAnywhere | Evie | `api/main.py`, deployment, five required routes plus `/predictions`, `?` placeholders and 404/400 handling |
| Chart 4 | Julia | Must be someone who did not write the API; calls the live API with `requests` |
| Presentation | Honor | Build the presentation file |

## Summary

We built a data pipeline that combines Bart Torvik's daily team ratings with game results and box scores from ESPN's public API, stores everything in a SQLite database (`acc.db`), answers six questions with SQL, and publishes the results as a FastAPI app on PythonAnywhere. Our data covers every ACC game from November 1st through December 14th, 2026 (205 games) and 9 Torvik snapshots taken between November 23rd and December 15th. We found that a few ACC teams, most clearly Pittsburgh, Syracuse, and Boston College, have records that look much better than the way they have played, while teams including Louisville and Duke have played better than their records suggest.

## Links

| What | Link |
|------|------|
| Live API | https://eviemcmahan.pythonanywhere.com |
| API docs (all routes) | https://eviemcmahan.pythonanywhere.com/docs |
| Presentation video (8 min or less) | https://drive.google.com/file/d/1di7DHa3WYMF-OTQz1DkLvCQdIBrHWDDA/view?usp=sharing |
| Slides | https://github.com/eviemcmahan/ds2002-capstone/blob/main/slides.pdf |

## Data

| Source | Address | Pulled |
|--------|---------|--------|
| Bart Torvik team ratings (CSV, one snapshot per pull) | `https://barttorvik.com/2027_team_results.csv` | Nov 23, Nov 30, Dec 2, Dec 6, Dec 9, Dec 11, Dec 12, Dec 14, and Dec 15, 2026 (9 snapshots) |
| ESPN scoreboard (JSON, `groups=2`, one request per date) | `https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard` | Nov 1 through Dec 14, 2026 (44 dates) |
| ESPN game summary / box scores (JSON, one per finished game) | `https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary` | One per finished game from Nov 1 through Dec 14, 2026 (205 games) |

External API used: **ESPN public site API**, base URL: `https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball`

## Repository layout

```
.
├── README.md             Reflection is included in this file
├── notebook.ipynb        Final team notebook (pipeline, SQL, charts, decision log)
├── acc.db                SQLite database that the answers and the API refer to
├── slides.pdf            Final slide presentation
├── api/
│   ├── main.py           FastAPI app deployed on PythonAnywhere
│   └── requirements.txt  Packages for the API
├── data/raw/             Saved raw responses (Torvik CSV snapshots, ESPN JSON)
```

## How to run

1. Clone the repo and install the packages: `pip install pandas requests matplotlib` for the notebook, and `pip install -r api/requirements.txt` for the API.
2. Open `notebook.ipynb` in Jupyter, Kaggle or Colab.
3. Run all cells top to bottom (Restart kernel, then Run All). The notebook reads saved copies in `data/raw/` when they exist.
4. To run the API locally, copy `acc.db` next to `api/main.py`, then run `uvicorn main:app --reload` from the `api/` folder and open http://127.0.0.1:8000/docs.

## Database (`acc.db`)

| Table | One row per | Purpose |
|-------|-------------|---------|
| `teams` | team | Every team in the games, with ESPN id, ESPN name, Torvik name, ACC flag |
| `team_crosswalk` | source name | Maps each ESPN or Torvik spelling to a team |
| `ratings` | team per snapshot date | Torvik values on the day each snapshot was downloaded |
| `games` | game | Eastern date, UTC start time, home and away teams, scores, neutral-site flag |
| `team_games` | team per game | Points for and against, margin, box score totals, estimated possessions |
| `player_games` | player per game | Minutes, points, rebounds, assists, steals, blocks, turnovers |

## API routes

Base URL: `https://eviemcmahan.pythonanywhere.com`

| Route | Returns |
|-------|---------|
| `/teams` | All 18 ACC teams with record, efficiency margin, average opponent Barthag, and a short label |
| `/teams/{team}` | One team's summary and last five games (404 for an unknown team) |
| `/games?date=YYYY-MM-DD` | Every game on that Eastern date |
| `/matchup?a=...&b=...` | Both teams' current ratings, the favorite, and the efficiency margin gap |
| `/leaders?stat=...` | ACC players ranked by points, rebounds, assists, steals, or blocks per game (400 for any other stat) |
| `/predictions` | Every game after our first snapshot, with its pre-game favorite and winner (an extra route we added for Chart 4) |

## Key findings

- **Finding 1 (Q1, record vs. rating):** Three ACC teams have records that rank at least 7 spots higher than their efficiency margin. Pittsburgh is 10-1 but only 11th in efficiency margin (13.9), Syracuse is 8-2 but 13th (13.6), and Boston College is 9-3 but 15th (10.1). Louisville is the opposite, at 7-4 but 4th in efficiency margin (23.5). These statistics are based on each teams' 10 to 13 games played.
- **Finding 2 (Q2, strength of schedule):** Louisville has played by far the toughest schedule, with an average opponent Barthag of 0.725 over 11 games, while Syracuse has played the weakest at 0.422 over 10 games. Our ranking lines up closely with Torvik's strength of schedule, with 15 of the 18 teams within one spot of their Torvik rank.
- **Finding 3 (Q6, does the rating predict the winner?):** Using the newest snapshot dated before each game, the team with the higher Barthag won 70 of the 95 games we tested (73.7%). The ratings mostly got more accurate as the season went on, since the favorite won only 21 of 35 games (60%) with our first snapshot.

## Recommendation

Virginia (11-1, 2nd in efficiency margin at 27.3) and Duke (8-2, 1st at 28.2, against the 3rd toughest schedule) have records that match how well they have actually played, and Louisville is better than its 7-4 record, since it has the 4th best efficiency margin (23.5) against the toughest schedule in the ACC. Pittsburgh, Syracuse, and Boston College have records that look better than their play. Pittsburgh's margin over its last five games is only +3.4, Syracuse has played the weakest schedule in the ACC (0.422) and looks 8.3 points per 100 possessions better on raw numbers than adjusted, and Boston College ranks 15th in efficiency margin with the 3rd weakest schedule (0.452).

## Reflection

### 1. The crosswalk
*Which names failed to match, how did you fix them, and what would have happened to your answers if one ACC school had gone unmatched?*

Our automatic first pass matched 156 of the 167 teams in our ESPN games to Torvik, and the 11 that failed were mostly nicknames or abbreviations, such as UConn for Connecticut and Ole Miss for Mississippi. We fixed 10 of them by hand with a manual_fixes dictionary, and only Adams State is still unmatched because it is a Division II school with no Torvik rating. Miami was the only ACC school that failed, because Torvik writes it as Miami FL. We added assertions that all 18 ACC schools are matched and that no two ESPN teams point to the same Torvik row. If Miami had gone unmatched without those checks, the JOIN in Q1, Q2, and Q4 would have quietly dropped it and our tables would have shown only 17 ACC teams. Since Miami has the 3rd best efficiency margin in the ACC (26.8), every team below it would have moved up a spot, and Boston College would have fallen below our 7-spot cutoff in Finding 1.

### 2. A pipeline decision
*Choose one decision, such as how you handled unrated opponents, how you estimated possessions, or how you assigned game dates. What else could you have done, and how might your results have changed?*

We converted every ESPN start time from UTC to Eastern before taking the date, which changed the game date for 130 of our 205 games. The simplest alternative would have been to use the UTC date directly. In Q6 we use the newest snapshot dated strictly before the game, so with UTC dates a night game could be paired with a snapshot from that same day. Since we only stored the date of each download and not the time, that rating could already include the result. This would most likely have made the favorite look more accurate than our 73.7%. Another option would have been to save the exact time of each Torvik download and compare it with each game's start time.

### 3. Trust
*If your pipeline ran automatically every morning for the rest of the season, what would break first, and how would you find out?*

We think the crosswalk would break first, and we probably wouldn't notice right away. Our assertions only check the 18 ACC schools, so a new non-conference or postseason opponent with an unmatched name would be left without a rating, just like Adams State. Its games would get both_rated = 0 and quietly drop out of Q2 and Q6. We would only find out by noticing that the count of unmatched teams in our decision log had gone up from 1. The Torvik pull is the next weak point, since pull_torvik saves whatever the site returns, so an error page would stop the notebook at our 365-team check and we would have to delete the bad file by hand. The API could also fall behind our notebook without any error, because it only changes when we upload a new acc.db to PythonAnywhere.

### 4. Your numbers and Torvik's
*Describe a place where your own calculation and Torvik's rating told different stories. Which did you believe, and why?*

Louisville is where our numbers and Torvik's disagree the most. Our raw efficiency margin for Louisville is only 10.9 points per 100 possessions, while Torvik's adjusted margin is 23.5, the 4th best in the ACC, giving a gap of -12.6 that is by far the largest in our Q4 table. We believed Torvik's number, because our raw margin treats every opponent the same and Louisville has played the toughest schedule in the ACC (0.725 average opponent Barthag). Across all 18 teams, the correlation between schedule strength and the raw-minus-adjusted gap was -0.83, so Louisville fits the same pattern as Syracuse in the other direction. Torvik's ratings also held up in Q6, where the favorite won 70 of 95 games. Our raw number is still useful, since it shows that Louisville has not beaten teams by as much as its rating suggests.

### 5. Teamwork
*How did your team divide the work, and what would you change with another week?*

We split the work by stage of the pipeline. Evie pulled the Torvik CSVs, built the crosswalk, and wrote and deployed the API, including the /predictions route. Honor pulled the ESPN data, built team_games and player_games, estimated possessions, and built the presentation. Julia designed the acc.db schema, wrote the SQL for Q1 to Q6, made the charts, and kept the decision log, making chart 4 through the live API since the chart 4 maker couldn't be the API author. With another week, we would start saving Torvik snapshots earlier, since our first was November 23rd and the 110 games before then could not be tested in Q6. We would also save the time of each download and add a crosswalk assertion so that a new unmatched opponent stops the notebook.
