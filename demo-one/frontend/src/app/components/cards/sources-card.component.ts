import { Component, input } from '@angular/core';
import { SourcesCard } from '../../models/protocol';

@Component({
  selector: 'app-sources-card',
  standalone: true,
  template: `
    <div class="stage-card sources-row">
      <span class="sources-label">{{ card().title || 'Quellen' }}</span>
      @for (item of card().items || []; track $index) {
        <span class="source-pill">{{ item.title }}</span>
      }
    </div>
  `,
  styles: [
    `
      .sources-row {
        background: var(--css-paper);
        border: 1px solid var(--css-border-card);
        border-radius: var(--css-radius-card);
        box-shadow: var(--css-shadow-card);
        padding: 20px;
        color: var(--css-ink);
      }


      .sources-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }

      .sources-label {
        flex-basis: 100%;
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink-secondary);
      }

      .source-pill {
        display: inline-flex;
        align-items: center;
        max-width: 100%;
        padding: 4px 8px;
        border-radius: var(--css-radius-control);
        background: var(--css-action-subtle);
        color: var(--css-ink);
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-light);
        overflow-wrap: anywhere;
      }
    `,
  ],
})
export class SourcesCardComponent {
  readonly card = input.required<SourcesCard>();
}
