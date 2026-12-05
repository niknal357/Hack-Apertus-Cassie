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
  revealTimes,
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
  /** When the white lets the assistant's parts be seen (see bubble.ts); none: at once. */
  protected readonly reveal = signal<{ orb: number; edges: number } | null>(null);
  protected readonly noticeOpen = signal(false);

  private readonly helpButton = viewChild.required<ElementRef<HTMLButtonElement>>('helpButton');
  private readonly bubble = viewChild.required<ElementRef<HTMLElement>>('bubble');
  private readonly lights = viewChild.required<ElementRef<HTMLElement>>('lights');
  private readonly assistant = viewChild.required('assistant', { read: ElementRef });
  private opening = false;
  /** The assistant's modal is on the screen. */
  private presented = false;
  private attempts = 0;

  constructor() {
    document.documentElement.lang = this.locale();
    afterNextRender(() => hideSplash());
  }

  /**
   * Opens the assistant: white spreads over the screen and lights up its edges. The
   * assistant is there from the first moment and is seen through the white as it spreads,
   * with no sheet sliding in: its orb forms as soon as the white has reached its place.
   */
  protected async openAssistant(event: MouseEvent): Promise<void> {
    if (this.opening || this.assistantOpen()) {
      return; // already on the way, or there
    }
    // No sheet slides in: the assistant appears with the white, or at once where motion is reduced.
    this.assistantAnimated.set(false);
    if (prefersReducedMotion()) {
      this.reveal.set(null);
      this.helpOpen.set(false);
      this.assistantOpen.set(true);
      return;
    }
    const layer = this.bubble().nativeElement;
    const attempt = ++this.attempts;
    this.opening = true;
    const bubble = expandBubble(layer, event, {
      lights: this.lights().nativeElement,
      reveal: this.assistant().nativeElement,
    });
    this.reveal.set(revealTimes(bubble));
    this.assistantOpen.set(true);
    // The lights at the edges may still be fading when the white has covered the screen.
    void bubble.done.then(() => attempt === this.attempts && resetBubble(layer));
    await bubble.covered;
    // Closing the help sheet on the way called the opening off.
    if (attempt !== this.attempts) {
      return;
    }
    this.opening = false;
    this.helpOpen.set(false);
    if (this.presented) {
      clearBubbleDisc(layer);
      // From now on, closing slides the assistant away as usual.
      this.assistantAnimated.set(true);
    }
    // Nothing in the assistant took the focus while the white spread: its close button does now.
    requestAnimationFrame(() => {
      if (attempt !== this.attempts || !this.assistantOpen()) return; // closed meanwhile
      this.assistant()
        .nativeElement.querySelector('css-voicebot')
        ?.shadowRoot?.querySelector('button.close')
        ?.focus();
    });
  }

  /** The help sheet was closed: an opening that is on its way is called off. */
  protected helpDismissed(): void {
    this.helpOpen.set(false);
    if (this.opening) {
      this.attempts++;
      this.opening = false;
      this.assistantOpen.set(false);
      resetBubble(this.bubble().nativeElement);
    }
  }

  /** The assistant's modal is on the screen. Once it covers the screen, the white has done its job. */
  protected assistantShown(): void {
    this.presented = true;
    // While the white still spreads the assistant is cut to it: called off now, it has to be
    // gone at once, not slide away in full view. Only once it is whole does closing slide it
    // away as usual, unless motion is reduced.
    if (!this.opening) {
      clearBubbleDisc(this.bubble().nativeElement);
      this.assistantAnimated.set(!prefersReducedMotion());
    }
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
    this.presented = false;
    this.assistantOpen.set(false);
    if (this.opening) {
      // Closed while the white was still spreading (Escape): the opening is called off.
      this.attempts++;
      this.opening = false;
      resetBubble(this.bubble().nativeElement);
    }
    // The help sheet is still open after an opening that was called off: the focus stays in it.
    if (this.helpOpen()) return;
    // Ionic finishes its own focus handling after this event, so wait one frame.
    requestAnimationFrame(() => this.helpButton().nativeElement.focus());
  }
}
