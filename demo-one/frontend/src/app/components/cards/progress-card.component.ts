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

      .meters {
        display: flex;
        flex-direction: column;
        gap: 14px;
      }

      .meter-head {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 10px;
        margin-bottom: 7px;
      }

      .meter-label {
        font-size: 0.92rem;
        color: #e2e8f0;
        font-weight: 500;
      }

      .meter-nums {
        font-size: 0.86rem;
        color: #f8fafc;
        font-variant-numeric: tabular-nums;
      }

      .meter-max {
        color: #94a3b8;
        font-weight: 400;
      }

      .track {
        width: 100%;
        height: 10px;
        border-radius: 999px;
        background: rgba(148, 163, 184, 0.16);
        overflow: hidden;
      }

      .fill {
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #f59e0b, #fb923c);
        transition: width 650ms cubic-bezier(0.22, 1, 0.36, 1);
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
