import { Component, signal } from '@angular/core';
import { bootstrapApplication } from '@angular/platform-browser';
import { AnalyticsModalComponent } from './app/components/analytics-modal/analytics-modal.component';
import { AnalyticsResponse } from './app/components/models';

function team(wins: number, losses: number, margin: number, ties = 0) {
  const record = { wins, losses, ties };
  return {
    season_record: record, recent_record: record,
    venue_record: { wins: Math.floor(wins / 2), losses: Math.floor(losses / 2) },
    head_to_head_record: { wins: 0, losses: 0 },
    season_margin: margin, recent_margin: margin, latest_result: '2026-11-01', incomplete: false,
  };
}

function sample(league: 'NFL' | 'NHL' | 'NBA', away: string, home: string): AnalyticsResponse {
  return {
    league, id: league, away_team: away, home_team: home, prediction_method: 'market_implied',
    predicted_winner: home, win_probability: .58, home_win_probability: .58, away_win_probability: .42,
    team_comparison: {
      before: '2026-11-08', away: team(3, 5, -1), home: team(5, 2, 1, league === 'NFL' ? 1 : 0),
    },
  };
}

@Component({
  selector: 'app-root',
  imports: [AnalyticsModalComponent],
  template: `
    <main class="max-w-2xl mx-auto p-6 space-y-4">
      <h1 class="text-2xl font-bold">BetBot matchup preview</h1>
      <p>Illustrative games and prices. No live data or sign-in required.</p>
      @for (game of games; track game.id) {
        <button class="btn btn-block" (click)="selected.set(game); dialog.showModal()">
          {{game.id}} · {{game.away_team}} at {{game.home_team}}
        </button>
      }
    </main>
    <dialog #dialog class="modal">
      @if (selected(); as game) {
        <app-analytics-modal [analytics]="game" (close)="dialog.close()" />
      }
    </dialog>`,
})
class Preview {
  selected = signal<AnalyticsResponse | null>(null);
  games = [
    sample('NFL', 'Miami Dolphins', 'Buffalo Bills'),
    sample('NHL', 'Florida Panthers', 'Buffalo Sabres'),
    sample('NBA', 'Boston Celtics', 'Miami Heat'),
    { ...sample('NBA', 'New York Yankees', 'Boston Red Sox'), league: 'MLB' as const, id: 'MLB without team data', team_comparison: null },
    { ...sample('NFL', 'Chicago Bears', 'Detroit Lions'), id: 'NFL without ESPN', team_comparison: null },
  ];
}

bootstrapApplication(Preview);
