import { afterRenderEffect, Component, ElementRef, input, viewChild } from '@angular/core';
import { CaptionStripState } from '../../models/protocol';

@Component({
  selector: 'app-caption-strip',
  standalone: true,
  template: `
    <div class="caption-viewport" aria-live="polite" aria-atomic="false">
      <div #captionInner class="caption-inner">
        @if (state().role === 'user') {
          <span class="caption-user">{{ state().userText }}</span>
        } @else if (state().role === 'assistant') {
          @for (w of state().words; track w.id; let last = $last) {<span
              class="caption-word"
              [class.is-active]="w.id === state().activeWordId"
              [class.layer-fast]="w.layer === 'fast'"
            >{{ w.text }}</span>@if (!last) {{{ ' ' }}}}
        }
      </div>
    </div>
  `,
  styles: [
    `
      :host {
        display: block;
        width: 100%;
      }

      .caption-viewport {
        box-sizing: content-box;
        height: calc(1.06rem * 1.44 * 2);
        padding: 0 20px;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        -webkit-mask-image: linear-gradient(
          to bottom,
          rgba(0, 0, 0, 0.24) 0%,
          rgba(0, 0, 0, 0.56) 42%,
          rgba(0, 0, 0, 1) 58%,
          rgba(0, 0, 0, 1) 100%
        );
        mask-image: linear-gradient(
          to bottom,
          rgba(0, 0, 0, 0.24) 0%,
          rgba(0, 0, 0, 0.56) 42%,
          rgba(0, 0, 0, 1) 58%,
          rgba(0, 0, 0, 1) 100%
        );
      }

      .caption-inner {
        font-size: 1.06rem;
        line-height: 1.44;
        letter-spacing: -0.005em;
        word-break: break-word;
        will-change: transform;
      }

      .caption-user {
        color: rgba(186, 230, 253, 0.72);
        font-weight: 400;
      }

      .caption-word {
        color: rgba(226, 232, 240, 0.56);
        font-weight: 400;
        transition: color 110ms ease;
        animation: wordFadeIn 100ms ease-out;
      }

      .caption-word.layer-fast {
        color: rgba(253, 230, 138, 0.54);
      }

      .caption-word.is-active {
        color: #fbbf24;
        font-weight: 600;
      }

      .caption-word.layer-fast.is-active {
        color: #fde047;
        font-weight: 600;
      }

      @keyframes wordFadeIn {
        from {
          opacity: 0;
        }
        to {
          opacity: 1;
        }
      }
    `,
  ],
})
export class CaptionStripComponent {
  readonly state = input.required<CaptionStripState>();

  private readonly innerRef = viewChild<ElementRef<HTMLDivElement>>('captionInner');
  private prevResetKey = -1;
  private prevHeight = 0;

  constructor() {
    afterRenderEffect(() => {
      const st = this.state();
      // Track reactive updates so FLIP runs after every word / text update
      void st.words.length;
      void st.userText;

      const inner = this.innerRef()?.nativeElement;
      if (!inner) {
        return;
      }

      if (st.resetKey !== this.prevResetKey) {
        this.prevResetKey = st.resetKey;
        inner.style.transition = 'none';
        inner.style.transform = 'translateY(0)';
        this.prevHeight = inner.offsetHeight;
        return;
      }

      const newHeight = inner.offsetHeight;
      const delta = newHeight - this.prevHeight;
      this.prevHeight = newHeight;

      if (delta > 1) {
        inner.style.transition = 'none';
        inner.style.transform = `translateY(${delta}px)`;
        void inner.offsetHeight;
        inner.style.transition = 'transform 280ms cubic-bezier(0.22, 1, 0.36, 1)';
        inner.style.transform = 'translateY(0)';
      }
    });
  }
}
