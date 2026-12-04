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
              @if (node.value) {
                <div class="node-value">{{ node.value }}</div>
              }
              <div class="node-label" [class.label-only]="!node.value">{{ node.label }}</div>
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
        background: linear-gradient(160deg, rgba(16, 35, 62, 0.96), rgba(10, 22, 41, 0.98));
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 22px;
        padding: 16px 18px 18px;
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.3);
      }

      .card-title {
        margin: 0 0 12px;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
      }

      .flow-pipeline {
        display: flex;
        flex-direction: column;
        align-items: stretch;
        gap: 4px;
      }

      .flow-node {
        display: flex;
        align-items: center;
        gap: 12px;
        border-radius: 15px;
        padding: 12px 14px;
        border: 1px solid rgba(56, 189, 248, 0.35);
        background: rgba(56, 189, 248, 0.1);
      }

      .node-accent {
        width: 5px;
        align-self: stretch;
        border-radius: 999px;
        flex-shrink: 0;
        background: #38bdf8;
      }

      .node-content {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
      }

      .node-value {
        font-size: 1.32rem;
        font-weight: 700;
        line-height: 1.18;
        letter-spacing: -0.015em;
        color: #f8fafc;
        font-variant-numeric: tabular-nums;
      }

      .node-label {
        font-size: 0.78rem;
        font-weight: 500;
        color: #cbd5e1;
        line-height: 1.25;
      }

      .node-label.label-only {
        font-size: 1.05rem;
        font-weight: 600;
        color: #f8fafc;
      }

      .flow-node.kind-franchise {
        background: rgba(245, 158, 11, 0.13);
        border-color: rgba(245, 158, 11, 0.42);
      }

      .flow-node.kind-franchise .node-accent {
        background: #f59e0b;
      }

      .flow-node.kind-copay {
        background: rgba(251, 113, 133, 0.13);
        border-color: rgba(251, 113, 133, 0.42);
      }

      .flow-node.kind-copay .node-accent {
        background: #fb7185;
      }

      .flow-node.kind-insurer {
        background: rgba(16, 185, 129, 0.13);
        border-color: rgba(16, 185, 129, 0.42);
      }

      .flow-node.kind-insurer .node-accent {
        background: #10b981;
      }

      .flow-node.kind-other {
        background: rgba(56, 189, 248, 0.12);
        border-color: rgba(56, 189, 248, 0.38);
      }

      .flow-node.kind-other .node-accent {
        background: #38bdf8;
      }

      .flow-arrow {
        display: flex;
        justify-content: center;
        align-items: center;
        height: 20px;
        color: #64748b;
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
