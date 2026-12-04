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
        background: rgba(13, 28, 49, 0.94);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 20px;
        padding: 16px 18px;
      }

      .card-title {
        margin: 0 0 13px;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
      }

      .steps-list {
        list-style: none;
        margin: 0;
        padding: 0;
        display: flex;
        flex-direction: column;
        gap: 12px;
      }

      .step-item {
        display: flex;
        align-items: flex-start;
        gap: 12px;
      }

      .step-num {
        width: 24px;
        height: 24px;
        border-radius: 50%;
        background: rgba(245, 158, 11, 0.18);
        border: 1px solid rgba(245, 158, 11, 0.45);
        color: #fbbf24;
        font-size: 0.78rem;
        font-weight: 700;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        margin-top: 1px;
      }

      .step-content {
        min-width: 0;
        flex: 1;
      }

      .step-title {
        font-size: 0.94rem;
        font-weight: 600;
        color: #f1f5f9;
        line-height: 1.3;
      }

      .step-text {
        margin: 3px 0 0;
        font-size: 0.84rem;
        color: #94a3b8;
        line-height: 1.4;
      }
    `,
  ],
})
export class StepsCardComponent {
  readonly card = input.required<StepsCard>();
}
