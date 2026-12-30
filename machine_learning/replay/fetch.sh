#!/usr/bin/env bash
# Run in an empty directory outside the checkout. No provider credentials needed.
set -euo pipefail
sbr=1a820e50c6fbd0276cde073c22bfffae78930868
portal=39aa75b05efd1fdaf60406da305944d43056f5c1
for sport in nba nhl nfl; do
  curl --retry 3 -fsSL "https://raw.githubusercontent.com/flancast90/sportsbookreview-scraper/$sbr/data/${sport}_archive_10Y.json" -o "$sport.json"
done
for year in {2008..2015}; do
  curl --retry 3 -fsSL "https://www.retrosheet.org/gamelogs/gl$year.zip" -o "$year.zip"
  curl --retry 3 -fsSL "https://raw.githubusercontent.com/JamesQuintero/Sports-Odds-Algorithms/$portal/mlb/oddsportal_odds/odds_$year.csv" -o "$year.csv"
done
curl --retry 3 -fsSL https://raw.githubusercontent.com/nflverse/nfldata/2972f49610f3f9bbde28a02861da9895651932ab/data/games.csv -o games.csv
