import { Component, input } from '@angular/core';
import { KeyFactsCard } from '../../models/protocol';

@Component({
  selector: 'app-key-facts-card',
  standalone: true,
  template: `
    <section class="stage-card key-facts-card">
      @if (card().title) {
        <h3 class="card-title">{{ card().title }}</h3>
      }
      <div class="tiles">
        @for (fact of card().facts || []; track $index) {
          <div class="tile">
            <div class="tile-value">{{ fact.value }}</div>
            <div class="tile-label">{{ fact.label }}</div>
          </div>
        }
      </div>
    </section>
  `,
  styles: [
    `
      .key-facts-card {
        background: rgba(13, 28, 49, 0.94);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 20px;
        padding: 16px 18px;
      }

      .card-title {
        margin: 0 0 12px;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
      }

      .tiles {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 10px;
      }

      .tile {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(148, 163, 184, 0.12);
        border-radius: 14px;
        padding: 12px 13px;
        display: flex;
        flex-direction: column;
        gap: 4px;
      }

      .tile-value {
        font-size: 1.2rem;
        font-weight: 700;
        color: #f8fafc;
        line-height: 1.2;
        font-variant-numeric: tabular-nums;
        word-break: break-word;
      }

      .tile-label {
        font-size: 0.78rem;
        color: #94a3b8;
        line-height: 1.3;
      }
    `,
  ],
})
export class KeyFactsCardComponent {
  readonly card = input.required<KeyFactsCard>();
}
