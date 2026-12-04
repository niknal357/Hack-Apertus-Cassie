import { Component, input } from '@angular/core';
import {
  ComparisonCard,
  CostSplitCard,
  GenericCard,
  InfoCard,
  KeyFactsCard,
  ProgressCard,
  SourcesCard,
  StageCard,
  StepsCard,
} from '../../models/protocol';
import { ComparisonCardComponent } from '../cards/comparison-card.component';
import { CostSplitCardComponent } from '../cards/cost-split-card.component';
import { FallbackCardComponent } from '../cards/fallback-card.component';
import { InfoCardComponent } from '../cards/info-card.component';
import { KeyFactsCardComponent } from '../cards/key-facts-card.component';
import { ProgressCardComponent } from '../cards/progress-card.component';
import { SourcesCardComponent } from '../cards/sources-card.component';
import { StepsCardComponent } from '../cards/steps-card.component';

@Component({
  selector: 'app-stage-card-host',
  standalone: true,
  imports: [
    CostSplitCardComponent,
    ProgressCardComponent,
    KeyFactsCardComponent,
    StepsCardComponent,
    ComparisonCardComponent,
    InfoCardComponent,
    SourcesCardComponent,
    FallbackCardComponent,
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
      @case ('steps') {
        <app-steps-card [card]="asSteps(card())" />
      }
      @case ('comparison') {
        <app-comparison-card [card]="asComparison(card())" />
      }
      @case ('info') {
        <app-info-card [card]="asInfo(card())" />
      }
      @case ('sources') {
        <app-sources-card [card]="asSources(card())" />
      }
      @default {
        <app-fallback-card [card]="asGeneric(card())" />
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
  asSteps(c: StageCard): StepsCard {
    return c as StepsCard;
  }
  asComparison(c: StageCard): ComparisonCard {
    return c as ComparisonCard;
  }
  asInfo(c: StageCard): InfoCard {
    return c as InfoCard;
  }
  asSources(c: StageCard): SourcesCard {
    return c as SourcesCard;
  }
  asGeneric(c: StageCard): GenericCard {
    return c as GenericCard;
  }
}
