# What improves a forecast?

The only live change here is for MLB when one or both team rows are missing.
The previous response picked the home team at 50%. When both prices are
available, show the normalized two-way market instead and name its source.
Equal prices mean no favorite. With a missing price the old fallback stays.
Nothing changes the trained MLB model or the rule path with two team rows.

## Evidence

Brier score is the average squared error of home win probabilities. Lower
is better. Always predicting 50% scores 0.250000. We compare predictions
on the same games. See [every season and log loss](results.txt).

| League | Test seasons | Games | Market | Market + context | Form only |
|---|---|---:|---:|---:|---:|
| NBA | 2015–18, 2021 | 6,566 | .204286 | .204306 | .219047 |
| NHL | 2015–18, 2021 | 6,747 | .237133 | .237097 | .243691 |
| NFL | 2015–21 | 1,875 | .213090 | .213308 | .232709 |
| MLB | 2012–15 | 8,324 | .242778 | .242726 | .248083 |

- **MLB missing-team simulation.** Treat each test matchup as missing a team
  row. Prices beat 50% in all four seasons, with a mean difference of −.007222
  (approximate 95% interval −.009010 to −.005462). We do not know which real
  requests lack data. The archive does not reproduce FanDuel quote times or
  provide the deployed model binary and historical inputs. This comparison
  cannot establish an improvement over the full MLB system.
- **Form alone** beats 50% in all 21 league-seasons, but loses to the two-way
  market across all four leagues. Games without prices could differ.
- **Adding context to prices** produced small mixed changes. All four
  difference intervals include zero. Keep these models offline. No claim
  about betting returns follows from probability scores.
- **Additional NFL test.** Train on nflverse games from 2010 onward, starting
  evaluation in 2022. The last starter's frequency in the team's last four
  starts and prior high wind (15+ mph and its interaction with prior margin)
  yielded .210140 versus .209953 for the market in 1,136 games through 2025.
  The extended model won two of four seasons. These are previous-game signals.
  Missing wind is treated as no high-wind signal. Current starters, observed
  game weather and postgame injury reports could leak future information.

## How to rerun

From the repository root with Python, NumPy and SciPy installed (both come
with the project's scikit-learn installation), Bash, curl and sha256sum:

```bash
data=$(mktemp -d)
replay="$PWD/machine_learning/replay"
(cd "$data" && bash "$replay/fetch.sh" && sha256sum -c "$replay/checksums.sha256")
export OPENBLAS_NUM_THREADS=1
python -m machine_learning.replay.evaluate "$data"
python -m machine_learning.replay.football "$data"
python -m pytest machine_learning/tests/test_replay.py
```

Check any changed input before comparing results. The network step downloads
public files only. No credentials, database or model artifacts are required.

## Method and limitations

Each league trains separately on all earlier seasons, starting with four.
Prior results update after each calendar day, including unpriced games.
Histories reset each season. Exclude ties from scoring. Normalize opposing
American prices by dividing each implied probability by their sum. Reject
archive pairs outside 1.00–1.15 total implied probability or with invalid
prices. The calibration model adjusts market log odds with a slope and
intercept. The context model adds home minus away differences in rest (off
days capped at ten), season, last ten and venue win-loss balance, and recent
margin. Four neutral games smooth small samples. A bounded transformation
limits blowouts. We use a fixed L2 penalty toward the baseline. The form
model zeros market log odds in both training and testing. All choices are
exploratory. The intervals resample calendar weeks in pairs 2,000 times with
seed 42, holding fitted models fixed. Longer dependencies and data errors
are outside those intervals.

- [Sportsbook Review archive](https://github.com/flancast90/sportsbookreview-scraper)
  supplies NBA, NHL and NFL closing prices and scores, including postseason
  games. Exclude NBA/NHL 2019 and 2020 due to misdated pandemic games.
  Archive aliases and omissions may split histories. Listed home sides may
  play at neutral venues. The live ESPN panel uses regular-season games only.
- We rejected that archive's MLB data after finding self-matchups.
  [OddsPortal export](https://github.com/JamesQuintero/Sports-Odds-Algorithms/tree/master/mlb/oddsportal_odds)
  lacks dates. Use a quote only for a unique team pair and exact score in
  both sources within a season. Skip suspended games and any ambiguous
  matches to them. This join selects on outcomes, can mismatch exhibitions
  and omits St. Louis prices. The score never enters pregame features.
  **The information used here was obtained free of charge from and is
  copyrighted by Retrosheet. Interested parties may contact Retrosheet at
  [www.retrosheet.org](https://www.retrosheet.org).**
- [nflverse](https://github.com/nflverse/nfldata) supplies a second NFL test
  with stable team codes. Only prior starts and conditions enter history.

A credible next test needs timestamped pregame prices and saved production
forecasts at the same cutoff, plus injury reports and weather forecasts with
publication times. Join by stable game ID. Evaluate on a new season without
changing the recipe after looking at results.
