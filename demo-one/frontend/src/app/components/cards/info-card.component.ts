import { Component, input } from '@angular/core';
import { InfoCard } from '../../models/protocol';

@Component({
  selector: 'app-info-card',
  standalone: true,
  template: `
    <section class="stage-card info-card">
      @if (card().title) {
        <h3 class="card-title">{{ card().title }}</h3>
      }
      @if (card().body) {
        <p class="card-body">{{ card().body }}</p>
      }
    </section>
  `,
  styles: [
    `
      .info-card {
        background: var(--css-paper);
        border: 1px solid var(--css-border-card);
        border-radius: var(--css-radius-card);
        box-shadow: var(--css-shadow-card);
        padding: 20px;
        color: var(--css-ink);
      }

      .card-title {
        margin: 0 0 16px;
        font-size: 18px;
        line-height: 25.2px;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink);
        overflow-wrap: anywhere;
      }

      .info-card .card-title {
        margin-bottom: 8px;
      }

      .card-body {
        margin: 0;
        font-size: 16px;
        line-height: 25.6px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink);
        white-space: pre-line;
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class InfoCardComponent {
  readonly card = input.required<InfoCard>();
}
