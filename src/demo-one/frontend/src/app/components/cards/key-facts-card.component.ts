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

      .tiles {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 8px;
      }

      .tile {
        background: var(--css-navy-5);
        border-radius: var(--css-radius-control);
        padding: 16px;
        display: flex;
        flex-direction: column;
        gap: 4px;
        min-width: 0;
      }

      .tile-value {
        font-size: 24px;
        line-height: 33.6px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink);
        font-variant-numeric: tabular-nums;
        overflow-wrap: anywhere;
      }

      .tile-label {
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink-secondary);
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class KeyFactsCardComponent {
  readonly card = input.required<KeyFactsCard>();
}
