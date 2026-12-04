import {
  AfterViewInit,
  Component,
  computed,
  ElementRef,
  input,
  OnDestroy,
  signal,
  viewChild,
} from '@angular/core';
import { formatSwissMetric, formatSwissNumber } from '../../utils/format';

/** Shape of a `line_chart` card as the backend sends it. All numbers are computed there. */
export interface LineChartSeries {
  label: string;
  values: number[];
}

export interface LineChartMarker {
  x: number;
  label?: string;
}

export interface LineChartCardData {
  type: 'line_chart';
  title?: string;
  x_label?: string;
  y_label?: string;
  unit?: string;
  /** Ascending, not evenly spaced: the x scale is linear in the value, not in the index. */
  x: number[];
  series: LineChartSeries[];
  markers?: LineChartMarker[];
  note?: string;
  [key: string]: unknown;
}

interface PlotSeries {
  label: string;
  colorClass: string;
  values: number[];
  points: string;
  endX: number;
  endY: number;
}

interface Tick {
  pos: number;
  label: string;
}

interface PlotMarker {
  px: number;
  label: string;
  anchor: 'start' | 'middle' | 'end';
}

interface Plot {
  width: number;
  height: number;
  left: number;
  right: number;
  top: number;
  bottom: number;
  xs: number[];
  px: number[];
  series: PlotSeries[];
  yTicks: Tick[];
  xTicks: Tick[];
  markers: PlotMarker[];
  yOf: (v: number) => number;
}

const MAX_SERIES = 4;
const HEIGHT = 176;

/** A step of 1, 2, 2.5 or 5 times a power of ten that gives about `count` intervals. */
function niceStep(span: number, count: number): number {
  if (!(span > 0)) {
    return 1;
  }
  const raw = span / count;
  const pow = Math.pow(10, Math.floor(Math.log10(raw)));
  const unit = raw / pow;
  const nice = unit <= 1 ? 1 : unit <= 2 ? 2 : unit <= 2.5 ? 2.5 : unit <= 5 ? 5 : 10;
  return nice * pow;
}

@Component({
  selector: 'app-line-chart-card',
  standalone: true,
  template: `
    <section class="stage-card line-chart-card">
      @if (card().title) {
        <h3 class="card-title">{{ card().title }}</h3>
      }

      @if (plot(); as p) {
        @if (yCaption()) {
          <p class="axis-caption">{{ yCaption() }}</p>
        }

        <div #plotBox class="plot-box">
          <svg
            class="plot"
            role="img"
            [attr.aria-label]="ariaLabel()"
            [attr.width]="p.width"
            [attr.height]="p.height"
            [attr.viewBox]="'0 0 ' + p.width + ' ' + p.height"
            (pointerdown)="onPointer($event)"
            (pointermove)="onPointer($event)"
            (click)="$event.stopPropagation()"
          >
            <!-- gridlines and y ticks -->
            @for (t of p.yTicks; track t.pos; let first = $first) {
              <line
                class="grid"
                [class.baseline]="first"
                [attr.x1]="p.left"
                [attr.x2]="p.right"
                [attr.y1]="t.pos"
                [attr.y2]="t.pos"
              />
              <text class="tick" text-anchor="end" [attr.x]="p.left - 8" [attr.y]="t.pos + 4">
                {{ t.label }}
              </text>
            }

            <!-- x ticks -->
            @for (t of p.xTicks; track t.pos; let first = $first; let last = $last) {
              <text
                class="tick"
                [attr.text-anchor]="first ? 'start' : last ? 'end' : 'middle'"
                [attr.x]="t.pos"
                [attr.y]="p.bottom + 18"
              >
                {{ t.label }}
              </text>
            }

            <!-- markers, e.g. the break-even point -->
            @for (m of p.markers; track $index) {
              <line class="marker" [attr.x1]="m.px" [attr.x2]="m.px" [attr.y1]="p.top" [attr.y2]="p.bottom" />
              @if (m.label) {
                <text class="marker-label" [attr.text-anchor]="m.anchor" [attr.x]="m.px" [attr.y]="p.top - 8">
                  {{ m.label }}
                </text>
              }
            }

            <!-- the lines: straight segments, the kinks are the message. pathLength 1 lets the
                 stylesheet draw each line from left to right when the card arrives. -->
            @for (s of p.series; track $index) {
              <polyline
                class="series-line"
                [class]="s.colorClass"
                [style.--series-i]="$index"
                [attr.points]="s.points"
                pathLength="1"
              />
            }
            @if (activeIndex() === null) {
              @for (s of p.series; track $index) {
                <circle
                  class="series-dot end-dot"
                  [class]="s.colorClass"
                  [style.--series-i]="$index"
                  [attr.cx]="s.endX"
                  [attr.cy]="s.endY"
                  r="4"
                />
              }
            }

            <!-- the point the customer touched -->
            @if (activeIndex() !== null) {
              <line
                class="crosshair"
                [attr.x1]="p.px[activeIndex()!]"
                [attr.x2]="p.px[activeIndex()!]"
                [attr.y1]="p.top"
                [attr.y2]="p.bottom"
              />
              @for (s of p.series; track $index) {
                <circle
                  class="series-dot"
                  [class]="s.colorClass"
                  [attr.cx]="p.px[activeIndex()!]"
                  [attr.cy]="p.yOf(s.values[activeIndex()!])"
                  r="4.5"
                />
              }
            }
          </svg>
        </div>

        @if (xCaption()) {
          <p class="axis-caption axis-caption-x">{{ xCaption() }}</p>
        }

        <!-- Legend. After a touch on the chart it also shows each line's value at that point. -->
        <ul class="legend" [class.is-inline]="activeIndex() === null">
          @if (activeIndex() !== null) {
            <li class="legend-head">Bei {{ formatValue(p.xs[activeIndex()!]) }}</li>
          }
          @for (s of p.series; track $index) {
            <li class="legend-item">
              <span class="legend-left">
                <span class="swatch" [class]="s.colorClass"></span>
                <span class="legend-label">{{ s.label }}</span>
              </span>
              @if (activeIndex() !== null) {
                <span class="legend-value">{{ formatValue(s.values[activeIndex()!]) }}</span>
              }
            </li>
          }
        </ul>

        <!-- The same numbers as a table for screen readers -->
        <table class="sr-only">
          <caption>
            {{ card().title || 'Diagramm' }}
          </caption>
          <thead>
            <tr>
              <th scope="col">{{ card().x_label || 'x' }}</th>
              @for (s of p.series; track $index) {
                <th scope="col">{{ s.label }}</th>
              }
            </tr>
          </thead>
          <tbody>
            @for (x of p.xs; track $index; let i = $index) {
              <tr>
                <th scope="row">{{ formatValue(x) }}</th>
                @for (s of p.series; track $index) {
                  <td>{{ formatValue(s.values[i]) }}</td>
                }
              </tr>
            }
          </tbody>
        </table>
      } @else {
        <p class="empty">Für dieses Diagramm fehlen die Zahlen.</p>
      }

      @if (card().note) {
        <p class="card-note">{{ card().note }}</p>
      }
    </section>
  `,
  styles: [
    `
      :host {
        display: block;
      }

      .line-chart-card {
        background: var(--css-paper);
        border: 1px solid var(--css-border-card);
        border-radius: var(--css-radius-card);
        box-shadow: var(--css-shadow-card);
        padding: 20px;
        color: var(--css-ink);
      }

      .card-title {
        margin: 0 0 12px;
        font-size: 18px;
        line-height: 25.2px;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink);
        overflow-wrap: anywhere;
      }

      .axis-caption {
        margin: 0 0 4px;
        font-size: 12px;
        line-height: 16.8px;
        color: var(--css-ink-secondary);
      }

      .axis-caption-x {
        margin: 4px 0 0;
        text-align: right;
      }

      .plot-box {
        width: 100%;
        min-width: 0;
      }

      .plot {
        display: block;
        max-width: 100%;
        overflow: visible;
        /* A sideways drag reads values; an up or down drag still scrolls the cards */
        touch-action: pan-y;
        -webkit-tap-highlight-color: transparent;
        user-select: none;
      }

      .grid {
        stroke: var(--css-border-card);
        stroke-width: 1;
        shape-rendering: crispEdges;
      }

      .grid.baseline {
        stroke: var(--css-navy-30);
      }

      .tick {
        fill: var(--css-ink-secondary);
        font-family: inherit;
        font-size: 12px;
        font-weight: var(--css-weight-light);
        font-variant-numeric: tabular-nums;
      }

      .marker {
        stroke: var(--css-ink-secondary);
        stroke-width: 1;
        stroke-dasharray: 3 3;
      }

      /*
       * Arrival, timed from the card's own start (--card-start: styles.scss): the lines draw
       * themselves from left to right one after the other, each end point lands when its line
       * is complete, the markers follow last.
       */
      .series-line {
        --line-start: calc(var(--card-start, 0ms) + 260ms + var(--series-i, 0) * 150ms);
        stroke-dasharray: 1;
        animation: lineDraw 900ms var(--css-ease-in-out) var(--line-start) both;
      }

      .end-dot {
        transform-box: fill-box;
        transform-origin: center;
        animation: dotLand 420ms var(--css-ease-out) both;
        animation-delay: calc(var(--card-start, 0ms) + 1080ms + var(--series-i, 0) * 150ms);
      }

      .marker,
      .marker-label {
        animation: markerIn 600ms var(--css-ease-out) both;
        animation-delay: calc(var(--card-start, 0ms) + 1350ms);
      }

      @keyframes lineDraw {
        from {
          stroke-dashoffset: 1;
        }
        to {
          stroke-dashoffset: 0;
        }
      }

      @keyframes dotLand {
        from {
          opacity: 0;
          transform: scale(0.2);
        }
      }

      @keyframes markerIn {
        from {
          opacity: 0;
        }
      }

      .marker-label {
        fill: var(--css-ink);
        font-family: inherit;
        font-size: 12px;
        font-weight: var(--css-weight-medium);
        font-variant-numeric: tabular-nums;
      }

      .crosshair {
        stroke: var(--css-ink);
        stroke-width: 1;
      }

      .series-line {
        fill: none;
        stroke-width: 2;
        stroke-linejoin: round;
        stroke-linecap: round;
      }

      /* Dots carry a 2 px ring in the card colour so they stay readable where lines cross */
      .series-dot {
        stroke: var(--css-paper);
        stroke-width: 2;
      }

      .series-1 {
        stroke: var(--css-series-1);
      }
      .series-2 {
        stroke: var(--css-series-2);
      }
      .series-3 {
        stroke: var(--css-series-3);
      }
      .series-4 {
        stroke: var(--css-series-4);
      }

      circle.series-1,
      .swatch.series-1 {
        fill: var(--css-series-1);
        background: var(--css-series-1);
      }
      circle.series-2,
      .swatch.series-2 {
        fill: var(--css-series-2);
        background: var(--css-series-2);
      }
      circle.series-3,
      .swatch.series-3 {
        fill: var(--css-series-3);
        background: var(--css-series-3);
      }
      circle.series-4,
      .swatch.series-4 {
        fill: var(--css-series-4);
        background: var(--css-series-4);
      }

      .legend {
        list-style: none;
        margin: 8px 0 0;
        padding: 0;
        display: flex;
        flex-direction: column;
      }

      /* Untouched, the legend is one compact wrapping row */
      .legend.is-inline {
        flex-direction: row;
        flex-wrap: wrap;
        gap: 0 12px;
      }

      .legend.is-inline .swatch {
        width: 12px;
      }

      .legend.is-inline .legend-item {
        font-size: 14px;
        line-height: 22.4px;
        padding: 2px 0;
      }

      .legend-head {
        padding-bottom: 4px;
        font-size: 14px;
        line-height: 22.4px;
        color: var(--css-ink-secondary);
        font-variant-numeric: tabular-nums;
      }

      .legend-item {
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 16px;
        padding: 2px 0;
        font-size: 14px;
        line-height: 22.4px;
      }

      .legend-left {
        display: flex;
        align-items: baseline;
        gap: 6px;
        min-width: 0;
      }

      /* A short piece of the line itself */
      .swatch {
        flex-shrink: 0;
        width: 16px;
        height: 3px;
        border-radius: 2px;
        transform: translateY(-4px);
      }

      .legend-label {
        font-weight: var(--css-weight-light);
        color: var(--css-ink);
        overflow-wrap: anywhere;
      }

      .legend-value {
        flex-shrink: 0;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink);
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }

      /* No divider here: the card has to fit a phone screen without scrolling */
      .card-note,
      .empty {
        margin: 8px 0 0;
        font-size: 14px;
        line-height: 22.4px;
        color: var(--css-ink-secondary);
        overflow-wrap: anywhere;
      }

      .empty {
        margin-top: 0;
      }

      .sr-only {
        position: absolute;
        width: 1px;
        height: 1px;
        margin: -1px;
        padding: 0;
        overflow: hidden;
        clip: rect(0, 0, 0, 0);
        white-space: nowrap;
        border: 0;
      }
    `,
  ],
})
export class LineChartCardComponent implements AfterViewInit, OnDestroy {
  readonly card = input.required<LineChartCardData>();

  /** Index into `x` of the point the customer touched, or null. */
  readonly activeIndex = signal<number | null>(null);

  private readonly plotBox = viewChild<ElementRef<HTMLDivElement>>('plotBox');
  private readonly boxWidth = signal(300);
  private observer: ResizeObserver | null = null;

  readonly yCaption = computed(() => this.caption(this.card().y_label));
  readonly xCaption = computed(() => this.caption(this.card().x_label));

  readonly plot = computed<Plot | null>(() => {
    const c = this.card();
    const xs = (Array.isArray(c.x) ? c.x : []).map(Number);
    if (xs.length < 2 || xs.some((v) => !Number.isFinite(v))) {
      return null;
    }
    const rawSeries = (Array.isArray(c.series) ? c.series : [])
      .filter(
        (s) =>
          s &&
          Array.isArray(s.values) &&
          s.values.length === xs.length &&
          s.values.every((v) => Number.isFinite(Number(v))),
      )
      .slice(0, MAX_SERIES);
    if (rawSeries.length === 0) {
      return null;
    }

    const width = Math.max(220, Math.round(this.boxWidth()));
    const height = HEIGHT;
    const all = rawSeries.flatMap((s) => s.values.map(Number));
    const dataMin = Math.min(...all);
    const dataMax = Math.max(...all);

    // y axis: from zero unless every value sits far above it; three to five gridlines.
    const startAtZero = dataMin >= 0 && dataMin < dataMax * 0.6;
    const step = niceStep(dataMax - (startAtZero ? 0 : dataMin), 4);
    const yMin = startAtZero ? 0 : Math.floor(dataMin / step) * step;
    const yMax = Math.max(yMin + step, Math.ceil(dataMax / step) * step);
    const yValues: number[] = [];
    for (let v = yMin; v <= yMax + step * 1e-6; v += step) {
      yValues.push(v);
    }
    const yLabels = yValues.map((v) => formatSwissNumber(v, Number.isInteger(step) ? 0 : 2));

    // Room on the left for the widest tick label (about 6.6 px per character at 12 px).
    const left = Math.round(Math.max(...yLabels.map((l) => l.length)) * 6.6 + 12);
    const right = width - 6;
    const top = 24;
    const bottom = height - 26;

    const xMin = xs[0];
    const xMax = xs[xs.length - 1];
    const xSpan = xMax - xMin || 1;
    const xOf = (v: number) => left + ((v - xMin) / xSpan) * (right - left);
    const yOf = (v: number) => bottom - ((v - yMin) / (yMax - yMin)) * (bottom - top);
    const px = xs.map(xOf);

    const xStep = niceStep(xSpan, width < 300 ? 3 : 4);
    const xTicks: Tick[] = [];
    for (let v = Math.ceil(xMin / xStep) * xStep; v <= xMax + xStep * 1e-6; v += xStep) {
      xTicks.push({ pos: xOf(v), label: formatSwissNumber(v, Number.isInteger(xStep) ? 0 : 2) });
    }

    const series: PlotSeries[] = rawSeries.map((s, i) => {
      const values = s.values.map(Number);
      return {
        label: s.label || `Linie ${i + 1}`,
        colorClass: `series-${i + 1}`,
        values,
        points: values.map((v, j) => `${px[j].toFixed(1)},${yOf(v).toFixed(1)}`).join(' '),
        endX: px[px.length - 1],
        endY: yOf(values[values.length - 1]),
      };
    });

    const markers: PlotMarker[] = (Array.isArray(c.markers) ? c.markers : [])
      .filter((m) => m && Number.isFinite(Number(m.x)) && Number(m.x) >= xMin && Number(m.x) <= xMax)
      .slice(0, 3)
      .map((m) => {
        const mx = xOf(Number(m.x));
        const anchor: PlotMarker['anchor'] =
          mx - left < 36 ? 'start' : right - mx < 36 ? 'end' : 'middle';
        return { px: mx, label: m.label || '', anchor };
      });

    return {
      width,
      height,
      left,
      right,
      top,
      bottom,
      xs,
      px,
      series,
      yTicks: yValues.map((v, i) => ({ pos: yOf(v), label: yLabels[i] })),
      xTicks,
      markers,
      yOf,
    };
  });

  readonly ariaLabel = computed(() => {
    const c = this.card();
    const names = (c.series || []).map((s) => s.label).join(', ');
    return `${c.title || 'Liniendiagramm'}: ${names}`;
  });

  ngAfterViewInit(): void {
    const box = this.plotBox()?.nativeElement;
    if (!box) {
      return;
    }
    this.boxWidth.set(box.clientWidth || 300);
    if (typeof ResizeObserver === 'function') {
      this.observer = new ResizeObserver((entries) => {
        const w = entries[0]?.contentRect.width;
        if (w && Math.abs(w - this.boxWidth()) > 1) {
          this.boxWidth.set(w);
        }
      });
      this.observer.observe(box);
    }
  }

  ngOnDestroy(): void {
    this.observer?.disconnect();
    this.observer = null;
  }

  formatValue(value: number): string {
    return formatSwissMetric(Number(value), this.card().unit || '');
  }

  /** Selects the data point nearest to the finger or the mouse. */
  onPointer(event: PointerEvent): void {
    const p = this.plot();
    if (!p) {
      return;
    }
    const svg = event.currentTarget as SVGSVGElement;
    const rect = svg.getBoundingClientRect();
    const x = ((event.clientX - rect.left) / (rect.width || 1)) * p.width;
    let best = 0;
    for (let i = 1; i < p.px.length; i++) {
      if (Math.abs(p.px[i] - x) < Math.abs(p.px[best] - x)) {
        best = i;
      }
    }
    if (this.activeIndex() !== best) {
      this.activeIndex.set(best);
    }
  }

  private caption(label: string | undefined): string {
    const text = (label || '').trim();
    if (!text) {
      return '';
    }
    const unit = (this.card().unit || '').trim();
    return unit ? `${text} (${unit})` : text;
  }
}
