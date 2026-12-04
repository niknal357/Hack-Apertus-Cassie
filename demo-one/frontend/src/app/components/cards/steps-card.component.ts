import { Component, input } from '@angular/core';
import { StepsCard } from '../../models/protocol';

@Component({
  selector: 'app-steps-card',
  standalone: true,
  template: `
    <section class="stage-card steps-card">
      @if (card().title) {
        <h3 class="card-title">{{ card().title }}</h3>
      }
      <ol class="steps-list">
        @for (step of card().steps || []; track $index) {
          <li class="step-item">
            <span class="step-num">{{ $index + 1 }}</span>
            <div class="step-content">
              <div class="step-title">{{ step.title }}</div>
              @if (step.text) {
                <p class="step-text">{{ step.text }}</p>
              }
            </div>
          </li>
        }
      </ol>
    </section>
  `,
  styles: [
    `
      .steps-card {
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

      .steps-list {
        list-style: none;
        margin: 0;
        padding: 0;
        display: flex;
        flex-direction: column;
      }

      .step-item {
        display: flex;
        align-items: flex-start;
        gap: 16px;
        padding: 16px 0;
        border-top: 1px solid var(--css-border-card);
      }

      .step-item:first-child {
        border-top: none;
        padding-top: 0;
      }

      .step-item:last-child {
        padding-bottom: 0;
      }

      .step-num {
        width: 24px;
        height: 24px;
        margin-top: 1px;
        border-radius: 50%;
        background: var(--css-ink);
        color: var(--css-paper);
        font-size: 14px;
        line-height: 1;
        font-weight: var(--css-weight-medium);
        font-variant-numeric: tabular-nums;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
      }

      .step-content {
        min-width: 0;
        flex: 1;
      }

      .step-title {
        font-size: 16px;
        line-height: 25.6px;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink);
        overflow-wrap: anywhere;
      }

      .step-text {
        margin: 4px 0 0;
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink-secondary);
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class StepsCardComponent {
  readonly card = input.required<StepsCard>();
}
