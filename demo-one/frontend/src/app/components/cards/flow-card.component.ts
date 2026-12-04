import { Component, computed, input } from '@angular/core';
import { FlowCard, FlowNode } from '../../models/protocol';

interface NormalizedFlowNode {
  label: string;
  value: string;
  kindClass: string;
}

@Component({
  selector: 'app-flow-card',
  standalone: true,
  template: `
    <section class="stage-card flow-card">
      @if (card().title) {
        <h3 class="card-title">{{ card().title }}</h3>
      }
      <div class="flow-pipeline">
        @for (node of nodes(); track $index; let last = $last) {
          <div class="flow-node" [class]="node.kindClass">
            <span class="node-accent"></span>
            <div class="node-content">
              <div class="node-label" [class.label-only]="!node.value">{{ node.label }}</div>
              @if (node.value) {
                <div class="node-value">{{ node.value }}</div>
              }
            </div>
          </div>
          @if (!last) {
            <div class="flow-arrow" aria-hidden="true">
              <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
                <path
                  d="M9 2.5V14.5M9 14.5L4.5 10M9 14.5L13.5 10"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
            </div>
          }
        }
      </div>
    </section>
  `,
  styles: [
    `
      .flow-card {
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

      .flow-pipeline {
        display: flex;
        flex-direction: column;
        align-items: stretch;
        gap: 4px;
      }

      /* One row per step: accent, label on the left, amount on the right */
      .flow-node {
        display: flex;
        align-items: stretch;
        gap: 12px;
        padding: 12px 16px 12px 12px;
        background: var(--css-navy-5);
        border-radius: var(--css-radius-control);
      }

      .node-accent {
        width: 4px;
        border-radius: var(--css-radius-control);
        flex-shrink: 0;
        background: var(--css-data-other);
      }

      .node-content {
        flex: 1;
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 16px;
        min-width: 0;
      }

      .node-value {
        flex-shrink: 0;
        font-size: 18px;
        line-height: 25.6px;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink);
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }

      .node-label {
        font-size: 16px;
        line-height: 25.6px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink);
        overflow-wrap: anywhere;
      }

      .node-label.label-only {
        font-weight: var(--css-weight-medium);
      }

      .flow-node.kind-franchise .node-accent {
        background: var(--css-data-franchise);
      }

      .flow-node.kind-copay .node-accent {
        background: var(--css-data-copay);
      }

      .flow-node.kind-insurer .node-accent {
        background: var(--css-data-insurer);
      }

      .flow-node.kind-other .node-accent {
        background: var(--css-data-other);
      }

      .flow-arrow {
        display: flex;
        justify-content: center;
        align-items: center;
        height: 24px;
        color: var(--css-ink-muted);
      }
    `,
  ],
})
export class FlowCardComponent {
  readonly card = input.required<FlowCard>();

  readonly nodes = computed<NormalizedFlowNode[]>(() => {
    const raw: FlowNode[] = Array.isArray(this.card().nodes) ? this.card().nodes : [];
    return raw.map((n) => ({
      label: n.label || '',
      value: n.value || '',
      kindClass: this.mapKindClass((n.kind || 'other').toLowerCase()),
    }));
  });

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
