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
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
        padding: 2px 4px;
      }

      .sources-label {
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.03em;
        color: #64748b;
        margin-right: 2px;
      }

      .source-pill {
        display: inline-flex;
        align-items: center;
        padding: 2px 9px;
        border-radius: 999px;
        background: rgba(148, 163, 184, 0.1);
        border: 1px solid rgba(148, 163, 184, 0.22);
        color: #94a3b8;
        font-size: 0.72rem;
        font-weight: 600;
        line-height: 1.35;
      }
    `,
  ],
})
export class SourcesCardComponent {
  readonly card = input.required<SourcesCard>();
}
