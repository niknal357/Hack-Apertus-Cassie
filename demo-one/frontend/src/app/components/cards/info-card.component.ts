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
        background: rgba(13, 28, 49, 0.94);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 20px;
        padding: 16px 18px;
      }

      .card-title {
        margin: 0 0 8px;
        font-size: 0.95rem;
        font-weight: 600;
        color: #f8fafc;
      }

      .card-body {
        margin: 0;
        font-size: 0.9rem;
        line-height: 1.48;
        color: #cbd5e1;
        white-space: pre-line;
      }
    `,
  ],
})
export class InfoCardComponent {
  readonly card = input.required<InfoCard>();
}
