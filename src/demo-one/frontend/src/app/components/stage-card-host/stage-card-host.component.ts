import { Component, input } from '@angular/core';
import {
  CostSplitCard,
  FlowCard,
  KeyFactsCard,
  ProgressCard,
  SourcesCard,
  StageCard,
} from '../../models/protocol';
import { CostSplitCardComponent } from '../cards/cost-split-card.component';
import { FlowCardComponent } from '../cards/flow-card.component';
import { KeyFactsCardComponent } from '../cards/key-facts-card.component';
import {
  LineChartCardComponent,
  LineChartCardData,
} from '../cards/line-chart-card.component';
import { ProgressCardComponent } from '../cards/progress-card.component';
import { SourcesCardComponent } from '../cards/sources-card.component';

@Component({
  selector: 'app-stage-card-host',
  standalone: true,
  imports: [
    CostSplitCardComponent,
    ProgressCardComponent,
    KeyFactsCardComponent,
    FlowCardComponent,
    SourcesCardComponent,
    LineChartCardComponent,
  ],
  template: `
    @switch (card().type) {
      @case ('cost_split') {
        <app-cost-split-card [card]="asCostSplit(card())" />
      }
      @case ('progress') {
        <app-progress-card [card]="asProgress(card())" />
      }
      @case ('key_facts') {
        <app-key-facts-card [card]="asKeyFacts(card())" />
      }
      @case ('flow') {
        <app-flow-card [card]="asFlow(card())" />
      }
      @case ('sources') {
        <app-sources-card [card]="asSources(card())" />
      }
      @case ('line_chart') {
        <app-line-chart-card [card]="asLineChart(card())" />
      }
    }
  `,
})
export class StageCardHostComponent {
  readonly card = input.required<StageCard>();

  asCostSplit(c: StageCard): CostSplitCard {
    return c as CostSplitCard;
  }
  asProgress(c: StageCard): ProgressCard {
    return c as ProgressCard;
  }
  asKeyFacts(c: StageCard): KeyFactsCard {
    return c as KeyFactsCard;
  }
  asFlow(c: StageCard): FlowCard {
    return c as FlowCard;
  }
  asSources(c: StageCard): SourcesCard {
    return c as SourcesCard;
  }
  asLineChart(c: StageCard): LineChartCardData {
    return c as unknown as LineChartCardData;
  }
}
