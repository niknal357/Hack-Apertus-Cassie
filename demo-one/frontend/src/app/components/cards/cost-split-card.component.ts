import { Component, computed, input, OnInit, signal } from '@angular/core';
import { CostSplitCard, CostSplitPart } from '../../models/protocol';
import { formatSwissCurrency } from '../../utils/format';

interface NormalizedPart {
  label: string;
  amount: number;
  kind: string;
  percent: number;
  formattedAmount: string;
  colorClass: string;
}

@Component({
  selector: 'app-cost-split-card',
  standalone: true,
  template: `
    <section class="stage-card cost-split-card">
      <div class="card-header">
        @if (card().title) {
          <h3 class="card-title">{{ card().title }}</h3>
        }
        @if (customerShare(); as share) {
          <!-- The answer to "what do I pay?" is the large figure; the bill is the context -->
          <div class="total-row">
            <span class="total-kicker">Sie zahlen</span>
            <span class="total-amount">{{ share }}</span>
            <span class="total-context">von {{ formattedTotal() }}</span>
          </div>
        } @else {
          <div class="total-row">
            <span class="total-amount">{{ formattedTotal() }}</span>
          </div>
        }
      </div>

      <div class="bar-track" role="img" [attr.aria-label]="card().title || 'Kostenaufteilung'">
        @for (part of parts(); track $index) {
          <div
            class="bar-segment"
            [class]="part.colorClass"
            [style.width.%]="animated() ? part.percent : 0"
            [title]="part.label + ': ' + part.formattedAmount"
          ></div>
        }
      </div>

      <ul class="legend">
        @for (part of parts(); track $index) {
          <li class="legend-item">
            <span class="legend-left">
              <span class="dot" [class]="part.colorClass"></span>
              <span class="legend-label">{{ part.label }}</span>
            </span>
            <span class="legend-amount">{{ part.formattedAmount }}</span>
          </li>
        }
      </ul>

      @if (card().note) {
        <p class="card-note">{{ card().note }}</p>
      }
    </section>
  `,
  styles: [
    `
      .cost-split-card {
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

      .card-header {
        margin-bottom: 16px;
      }

      .card-header .card-title {
        margin-bottom: 4px;
      }

      .total-row {
        display: flex;
        flex-direction: column;
      }

      .total-kicker,
      .total-context {
        font-size: 14px;
        line-height: 22.4px;
        color: var(--css-ink-secondary);
        font-variant-numeric: tabular-nums;
      }

      .total-amount {
        font-size: 32px;
        line-height: 38.4px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink);
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }

      .bar-track {
        display: flex;
        width: 100%;
        height: 16px;
        border-radius: var(--css-radius-control);
        overflow: hidden;
        background: var(--css-data-track);
        gap: 2px;
        margin-bottom: 24px;
      }

      .bar-segment {
        height: 100%;
        min-width: 0;
        transition: width var(--css-duration-slow) var(--css-ease);
      }

      .kind-franchise {
        background: var(--css-data-franchise);
      }

      .kind-copay {
        background: var(--css-data-copay);
      }

      .kind-insurer {
        background: var(--css-data-insurer);
      }

      .kind-other {
        background: var(--css-data-other);
      }

      .legend {
        list-style: none;
        margin: 0;
        padding: 0;
        display: flex;
        flex-direction: column;
      }

      .legend-item {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 16px;
        padding: 8px 0;
        border-top: 1px solid var(--css-border-card);
        font-size: 16px;
        line-height: 25.6px;
      }

      .legend-item:first-child {
        border-top: none;
        padding-top: 0;
      }

      .legend-left {
        display: flex;
        align-items: flex-start;
        gap: 8px;
        flex: 1;
        min-width: 0;
      }

      .dot {
        width: 12px;
        height: 12px;
        margin-top: calc((25.6px - 12px) / 2);
        border-radius: 50%;
        flex-shrink: 0;
      }

      .legend-label {
        min-width: 0;
        font-weight: var(--css-weight-light);
        color: var(--css-ink);
        overflow-wrap: anywhere;
      }

      .legend-amount {
        flex-shrink: 0;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink);
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }

      .card-note {
        margin: 16px 0 0;
        padding-top: 16px;
        border-top: 1px solid var(--css-border-card);
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink-secondary);
      }

      @media (prefers-reduced-motion: reduce) {
        .bar-segment {
          transition: none;
        }
      }
    `,
  ],
})
export class CostSplitCardComponent implements OnInit {
  readonly card = input.required<CostSplitCard>();
  readonly animated = signal(false);

  readonly formattedTotal = computed(() => {
    const c = this.card();
    return formatSwissCurrency(Number(c.total) || 0, c.currency || 'CHF');
  });

  /** What the customer pays (franchise and copay parts), or null if the card has no such parts. */
  readonly customerShare = computed<string | null>(() => {
    const mine = this.parts().filter(
      (p) => p.colorClass === 'kind-franchise' || p.colorClass === 'kind-copay',
    );
    if (mine.length === 0 || mine.length === this.parts().length) {
      return null;
    }
    const sum = mine.reduce((acc, p) => acc + p.amount, 0);
    return formatSwissCurrency(sum, this.card().currency || 'CHF');
  });

  readonly parts = computed<NormalizedPart[]>(() => {
    const c = this.card();
    const list: CostSplitPart[] = Array.isArray(c.parts) ? c.parts : [];
    const sum = list.reduce((acc, p) => acc + Math.max(0, Number(p.amount) || 0), 0);
    const denom = sum > 0 ? sum : Math.max(1, Number(c.total) || 1);
    const currency = c.currency || 'CHF';

    return list.map((p) => {
      const amount = Math.max(0, Number(p.amount) || 0);
      const kind = (p.kind || 'other').toLowerCase();
      return {
        label: p.label || '',
        amount,
        kind,
        percent: (amount / denom) * 100,
        formattedAmount: formatSwissCurrency(amount, currency),
        colorClass: this.mapKindClass(kind),
      };
    });
  });

  ngOnInit(): void {
    requestAnimationFrame(() => {
      requestAnimationFrame(() => this.animated.set(true));
    });
  }

  private mapKindClass(kind: string): string {
    switch (kind) {
      case 'franchise':
        return 'kind-franchise';
      case 'copay':
      case 'selbstbehalt':
        return 'kind-copay';
      case 'insurer':
      case 'css':
        return 'kind-insurer';
      default:
        return 'kind-other';
    }
  }
}
