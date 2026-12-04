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

      /* Two lines of 18 / 27 px: 54 px high. The upper line is quieter than the lower one. */
      .caption-viewport {
        box-sizing: content-box;
        height: 54px;
        padding: 0 var(--css-screen-inset);
        overflow: hidden;
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        /* Navy at 70 % is exactly the secondary text blue (5:1 on white), so the quieter
           upper line still passes contrast and the lower line is full navy. */
        -webkit-mask-image: linear-gradient(
          to bottom,
          rgba(0, 0, 0, 0.7) 0%,
          rgba(0, 0, 0, 0.7) 46%,
          rgba(0, 0, 0, 1) 54%,
          rgba(0, 0, 0, 1) 100%
        );
        mask-image: linear-gradient(
          to bottom,
          rgba(0, 0, 0, 0.7) 0%,
          rgba(0, 0, 0, 0.7) 46%,
          rgba(0, 0, 0, 1) 54%,
          rgba(0, 0, 0, 1) 100%
        );
      }

      .caption-inner {
        font-size: 18px;
        line-height: 27px;
        font-weight: var(--css-weight-light);
        text-align: center;
        overflow-wrap: anywhere;
        will-change: transform;
      }

      .caption-user,
      .caption-word {
        color: var(--css-ink);
      }

      /* What the customer said arrives as one soft fade */
      .caption-user {
        animation: wordFadeIn var(--css-duration) var(--css-ease-out);
      }

      .caption-word {
        text-decoration: underline 2px transparent;
        text-underline-offset: 5px;
        transition: text-decoration-color 160ms var(--css-ease);
        animation: wordFadeIn 180ms var(--css-ease-out);
      }

      /* The word being spoken: a little heavier with a cyan underline. A text stroke instead of
         a heavier font weight keeps the word's width, so the line does not shift while it is read. */
      .caption-word.is-active {
        -webkit-text-stroke: 0.4px currentColor;
        text-decoration-color: var(--css-logo);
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
