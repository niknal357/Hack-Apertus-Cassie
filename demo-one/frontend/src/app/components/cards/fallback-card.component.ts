import { Component, input } from '@angular/core';
import { GenericCard } from '../../models/protocol';

@Component({
  selector: 'app-fallback-card',
  standalone: true,
  template: `
    @if (card().title || card().body) {
      <section class="stage-card fallback-card">
        @if (card().title) {
          <h3 class="card-title">{{ card().title }}</h3>
        }
        @if (card().body) {
          <p class="card-body">{{ card().body }}</p>
        }
      </section>
    }
  `,
  styles: [
    `
      .fallback-card {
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
        line-height: 1.45;
        color: #cbd5e1;
        white-space: pre-line;
      }
    `,
  ],
})
export class FallbackCardComponent {
  readonly card = input.required<GenericCard>();
}
