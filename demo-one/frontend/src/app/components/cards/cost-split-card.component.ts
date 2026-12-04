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
        <div class="total-row">
          <span class="total-amount">{{ formattedTotal() }}</span>
        </div>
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
        background: linear-gradient(160deg, rgba(16, 35, 62, 0.96), rgba(10, 22, 41, 0.98));
        border: 1px solid rgba(251, 191, 36, 0.22);
        border-radius: 22px;
        padding: 18px 18px 16px;
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.32);
      }

      .card-header {
        margin-bottom: 14px;
      }

      .card-title {
        margin: 0 0 6px;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
      }

      .total-amount {
        font-size: 1.85rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #f8fafc;
        font-variant-numeric: tabular-nums;
      }

      .bar-track {
        display: flex;
        width: 100%;
        height: 16px;
        border-radius: 999px;
        overflow: hidden;
        background: rgba(148, 163, 184, 0.14);
        gap: 2px;
        margin-bottom: 16px;
      }

      .bar-segment {
        height: 100%;
        transition: width 700ms cubic-bezier(0.22, 1, 0.36, 1);
        min-width: 0;
      }

      .bar-segment:first-child {
        border-top-left-radius: 999px;
        border-bottom-left-radius: 999px;
      }

      .bar-segment:last-child {
        border-top-right-radius: 999px;
        border-bottom-right-radius: 999px;
      }

      .kind-franchise {
        background: #f59e0b;
      }

      .kind-copay {
        background: #fb7185;
      }

      .kind-insurer {
        background: #10b981;
      }

      .kind-other {
        background: #38bdf8;
      }

      .legend {
        list-style: none;
        margin: 0;
        padding: 0;
        display: flex;
        flex-direction: column;
        gap: 9px;
      }

      .legend-item {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        font-size: 0.95rem;
      }

      .legend-left {
        display: flex;
        align-items: center;
        gap: 9px;
        min-width: 0;
      }

      .dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        flex-shrink: 0;
      }

      .legend-label {
        color: #cbd5e1;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .legend-amount {
        color: #f8fafc;
        font-weight: 600;
        font-variant-numeric: tabular-nums;
        flex-shrink: 0;
      }

      .card-note {
        margin: 13px 0 0;
        padding-top: 10px;
        border-top: 1px solid rgba(148, 163, 184, 0.14);
        font-size: 0.82rem;
        line-height: 1.4;
        color: #94a3b8;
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
