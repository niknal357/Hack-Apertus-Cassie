import { Component, input } from '@angular/core';
import { SourcesCard } from '../../models/protocol';

@Component({
  selector: 'app-sources-card',
  standalone: true,
  template: `
    <section class="stage-card sources-card">
      @if (card().title) {
        <h3 class="card-title">{{ card().title }}</h3>
      }
      <ul class="sources-list">
        @for (item of card().items || []; track $index) {
          <li class="source-item">
            <div class="source-title">{{ item.title }}</div>
            @if (item.snippet) {
              <p class="source-snippet">{{ item.snippet }}</p>
            }
          </li>
        }
      </ul>
    </section>
  `,
  styles: [
    `
      .sources-card {
        background: rgba(9, 20, 36, 0.78);
        border: 1px solid rgba(148, 163, 184, 0.12);
        border-radius: 16px;
        padding: 12px 15px;
      }

      .card-title {
        margin: 0 0 8px;
        font-size: 0.74rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #64748b;
      }

      .sources-list {
        list-style: none;
        margin: 0;
        padding: 0;
        display: flex;
        flex-direction: column;
        gap: 8px;
      }

      .source-item {
        padding-left: 9px;
        border-left: 2px solid rgba(148, 163, 184, 0.25);
      }

      .source-title {
        font-size: 0.8rem;
        font-weight: 600;
        color: #94a3b8;
      }

      .source-snippet {
        margin: 2px 0 0;
        font-size: 0.76rem;
        line-height: 1.35;
        color: #64748b;
      }
    `,
  ],
})
export class SourcesCardComponent {
  readonly card = input.required<SourcesCard>();
}
