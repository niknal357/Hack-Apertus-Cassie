import { Component, input } from '@angular/core';
import { ComparisonCard } from '../../models/protocol';

@Component({
  selector: 'app-comparison-card',
  standalone: true,
  template: `
    <section class="stage-card comparison-card">
      @if (card().title) {
        <h3 class="card-title">{{ card().title }}</h3>
      }
      <div class="table-wrap">
        <table>
          @if (card().columns?.length) {
            <thead>
              <tr>
                @for (col of card().columns; track $index) {
                  <th>{{ col }}</th>
                }
              </tr>
            </thead>
          }
          <tbody>
            @for (row of card().rows || []; track $index) {
              <tr>
                @for (cell of row; track $index) {
                  <td>{{ cell }}</td>
                }
              </tr>
            }
          </tbody>
        </table>
      </div>
    </section>
  `,
  styles: [
    `
      .comparison-card {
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

      .table-wrap {
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
      }

      table {
        width: 100%;
        border-collapse: collapse;
      }

      th {
        text-align: left;
        vertical-align: bottom;
        padding: 0 8px 8px;
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink-secondary);
        border-bottom: 1px solid var(--css-border-card);
        overflow-wrap: anywhere;
      }

      td {
        vertical-align: top;
        padding: 8px;
        font-size: 16px;
        line-height: 25.6px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink);
        border-bottom: 1px solid var(--css-border-card);
        font-variant-numeric: tabular-nums;
        overflow-wrap: anywhere;
      }

      th:first-child,
      td:first-child {
        padding-left: 0;
      }

      th:last-child,
      td:last-child {
        padding-right: 0;
      }

      tbody tr:last-child td {
        border-bottom: none;
        padding-bottom: 0;
      }
    `,
  ],
})
export class ComparisonCardComponent {
  readonly card = input.required<ComparisonCard>();
}
