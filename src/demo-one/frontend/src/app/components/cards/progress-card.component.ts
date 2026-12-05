import { Component, computed, input, OnInit, signal } from '@angular/core';
import { ProgressCard } from '../../models/protocol';
import { formatSwissMetric } from '../../utils/format';

interface NormalizedProgress {
  label: string;
  percent: number;
  valueLabel: string;
  maxLabel: string;
}

@Component({
  selector: 'app-progress-card',
  standalone: true,
  template: `
    <section class="stage-card progress-card">
      @if (card().title) {
        <h3 class="card-title">{{ card().title }}</h3>
      }
      <div class="meters">
        @for (item of items(); track $index) {
          <div class="meter">
            <div class="meter-head">
              <span class="meter-label">{{ item.label }}</span>
              <span class="meter-nums">
                <strong>{{ item.valueLabel }}</strong>
                <span class="meter-max"> / {{ item.maxLabel }}</span>
              </span>
            </div>
            <div class="track">
              <div class="fill" [style.width.%]="animated() ? item.percent : 0"></div>
            </div>
          </div>
        }
      </div>
    </section>
  `,
  styles: [
    `
      .progress-card {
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

      .meters {
        display: flex;
        flex-direction: column;
        gap: 24px;
      }

      .meter-head {
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        gap: 16px;
        margin-bottom: 8px;
      }

      .meter-label {
        min-width: 0;
        font-size: 16px;
        line-height: 25.6px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink);
        overflow-wrap: anywhere;
      }

      .meter-nums {
        flex-shrink: 0;
        white-space: nowrap;
        font-variant-numeric: tabular-nums;
      }

      .meter-nums strong {
        font-size: 16px;
        line-height: 25.6px;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink);
      }

      .meter-max {
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink-secondary);
      }

      .track {
        width: 100%;
        height: 8px;
        border-radius: var(--css-radius-control);
        background: var(--css-data-track);
        overflow: hidden;
      }

      .fill {
        height: 100%;
        border-radius: var(--css-radius-control);
        background: var(--css-interactive);
        /* The meter fills once the card itself has arrived (--card-start: styles.scss) */
        transition: width 700ms var(--css-ease-out) calc(var(--card-start, 0ms) + 200ms);
      }
    `,
  ],
})
export class ProgressCardComponent implements OnInit {
  readonly card = input.required<ProgressCard>();
  readonly animated = signal(false);

  readonly items = computed<NormalizedProgress[]>(() => {
    const raw = Array.isArray(this.card().items) ? this.card().items : [];
    return raw.map((it) => {
      const val = Math.max(0, Number(it.value) || 0);
      const max = Math.max(1, Number(it.max) || 1);
      const pct = Math.max(0, Math.min(100, (val / max) * 100));
      return {
        label: it.label || '',
        percent: pct,
        valueLabel: formatSwissMetric(val, it.unit),
        maxLabel: formatSwissMetric(max, it.unit),
      };
    });
  });

  ngOnInit(): void {
    requestAnimationFrame(() => {
      requestAnimationFrame(() => this.animated.set(true));
    });
  }
}
