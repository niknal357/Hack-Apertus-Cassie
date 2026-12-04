import {
  CUSTOM_ELEMENTS_SCHEMA,
  Component,
  ElementRef,
  afterNextRender,
  computed,
  signal,
  viewChild,
} from '@angular/core';
import { IonApp, IonContent, IonModal, IonToast } from '@ionic/angular';
import {
  clearBubbleDisc,
  expandBubble,
  prefersReducedMotion,
  resetBubble,
} from '../../../shared/bubble';
import { Locale, PHONE_MEDICAL, PHONE_SERVICE, TEXTS, initialLocale } from '../../../shared/i18n';
import { hideSplash } from '../../../shared/splash';

/**
 * Mockup of the myCSS app start screen (Ionic + Angular) with one addition: a third
 * entry in the "We're here for you" sheet that opens the <css-voicebot> custom element.
 *
 * Nothing in this app accepts or sends data.
 */
@Component({
  selector: 'app-root',
  templateUrl: './app.html',
  styleUrl: './app.css',
  imports: [IonApp, IonContent, IonModal, IonToast],
  schemas: [CUSTOM_ELEMENTS_SCHEMA],
})
export class App {
  protected readonly phoneService = PHONE_SERVICE;
  protected readonly phoneMedical = PHONE_MEDICAL;

  protected readonly locale = signal<Locale>(initialLocale('en'));
  protected readonly t = computed(() => TEXTS[this.locale()]);

  protected readonly helpOpen = signal(false);
  protected readonly assistantOpen = signal(false);
  protected readonly assistantAnimated = signal(true);
  protected readonly noticeOpen = signal(false);

  private readonly helpButton = viewChild.required<ElementRef<HTMLButtonElement>>('helpButton');
  private readonly bubble = viewChild.required<ElementRef<HTMLElement>>('bubble');
  private opening = false;
  private attempts = 0;

  constructor() {
    document.documentElement.lang = this.locale();
    afterNextRender(() => hideSplash());
  }

  /**
   * Opens the assistant: white spreads over the screen and lights up its edges, then the
   * assistant is simply there behind it, with no sheet sliding in.
   */
  protected async openAssistant(event: MouseEvent): Promise<void> {
    if (this.opening) {
      return; // already on the way
    }
    if (!prefersReducedMotion()) {
      const layer = this.bubble().nativeElement;
      const attempt = ++this.attempts;
      this.opening = true;
      const bubble = expandBubble(layer, event);
      // The lights at the edges may still be fading when the assistant is already there.
      void bubble.done.then(() => attempt === this.attempts && resetBubble(layer));
      await bubble.covered;
      this.opening = false;
      // Closing the help sheet on the way calls the opening off.
      if (attempt !== this.attempts) {
        return;
      }
    }
    // The assistant appears at once: after the white, or because motion is reduced.
    this.assistantAnimated.set(false);
    this.helpOpen.set(false);
    this.assistantOpen.set(true);
  }

  /** The help sheet was closed: an opening that is on its way is called off. */
  protected helpDismissed(): void {
    this.helpOpen.set(false);
    if (this.opening) {
      this.attempts++;
      this.opening = false;
      resetBubble(this.bubble().nativeElement);
    }
  }

  /** The assistant covers the screen now: the white has done its job. */
  protected assistantShown(): void {
    clearBubbleDisc(this.bubble().nativeElement);
    // Closing slides the assistant away as usual, unless motion is reduced.
    this.assistantAnimated.set(!prefersReducedMotion());
  }

  /** Keeps Tab inside the assistant: after its last control comes its first, and back. */
  protected loopFocus(event: Event): void {
    const back = (event as KeyboardEvent).shiftKey;
    const root = (event.currentTarget as HTMLElement).querySelector('css-voicebot')?.shadowRoot;
    const stops = [...(root?.querySelectorAll<HTMLElement>('button, a[href]') ?? [])];
    const current = root?.activeElement;
    // Focus starts on the modal itself, before the first control.
    const atEdge = back ? !current || current === stops[0] : current === stops.at(-1);
    if (atEdge && stops.length) {
      event.preventDefault();
      (back ? stops.at(-1) : stops[0])?.focus();
    }
  }

  /** Closes the assistant and returns keyboard focus to the control that led to it. */
  protected closeAssistant(): void {
    this.assistantOpen.set(false);
    // Ionic finishes its own focus handling after this event, so wait one frame.
    requestAnimationFrame(() => this.helpButton().nativeElement.focus());
  }
}
