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
        background: rgba(13, 28, 49, 0.94);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 20px;
        padding: 16px 16px 14px;
      }

      .card-title {
        margin: 0 0 11px;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
      }

      .table-wrap {
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
      }

      table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.84rem;
      }

      th {
        text-align: left;
        padding: 7px 8px;
        color: #94a3b8;
        font-weight: 600;
        border-bottom: 1px solid rgba(148, 163, 184, 0.2);
        white-space: nowrap;
      }

      td {
        padding: 8px;
        color: #e2e8f0;
        border-bottom: 1px solid rgba(148, 163, 184, 0.08);
        font-variant-numeric: tabular-nums;
      }

      tr:last-child td {
        border-bottom: none;
      }

      tbody tr:nth-child(even) {
        background: rgba(255, 255, 255, 0.025);
      }
    `,
  ],
})
export class ComparisonCardComponent {
  readonly card = input.required<ComparisonCard>();
}
