import {
  CUSTOM_ELEMENTS_SCHEMA,
  Component,
  ElementRef,
  afterNextRender,
  computed,
  signal,
  viewChild,
} from '@angular/core';
import {
  LOCALES,
  Locale,
  PHONE_MEDICAL,
  PHONE_SERVICE,
  TEXTS,
  initialLocale,
} from '../../../shared/i18n';
import {
  clearBubbleDisc,
  expandBubble,
  prefersReducedMotion,
  resetBubble,
  revealTimes,
} from '../../../shared/bubble';
import { hideSplash } from '../../../shared/splash';

/** Marks the address while the voice agent is open, so the browser's "back" closes it. */
const AGENT_HASH = '#voice-agent';

/**
 * Mockup of the public myCSS web login page with one addition: a third entry in the
 * "Get help" panel that leads to the voice agent.
 *
 * The voice agent is a page of its own at voice-agent/, and that is where the entry
 * links to. A plain click opens the same <css-voicebot> element right here instead,
 * full screen: the assistant greets aloud, and browsers such as Safari and Firefox
 * only let a page make sound if the visitor pressed something on that very page.
 *
 * Nothing on this page accepts or sends data. The e-mail and password boxes are
 * drawn, not real inputs.
 */
@Component({
  selector: 'app-root',
  templateUrl: './app.html',
  styleUrl: './app.css',
  schemas: [CUSTOM_ELEMENTS_SCHEMA],
})
export class App {
  protected readonly locales = LOCALES;
  protected readonly phoneService = PHONE_SERVICE;
  protected readonly phoneMedical = PHONE_MEDICAL;

  protected readonly locale = signal<Locale>(initialLocale('de'));
  protected readonly t = computed(() => TEXTS[this.locale()]);
  protected readonly noticeVisible = signal(false);
  /** The voice agent is there: from the press on, while the white still spreads over it. */
  protected readonly agentOpen = signal(false);
  /** The voice agent covers the whole screen: the panel that led to it is out of the way. */
  protected readonly agentCovers = signal(false);
  /** When the white lets the agent's parts be seen (see bubble.ts); none: at once. */
  protected readonly reveal = signal<{ orb: number; edges: number } | null>(null);

  private readonly helpDialog = viewChild.required<ElementRef<HTMLDialogElement>>('helpDialog');
  private readonly bubble = viewChild.required<ElementRef<HTMLElement>>('bubble');
  private readonly lights = viewChild.required<ElementRef<HTMLElement>>('lights');
  private readonly agentBox = viewChild.required<ElementRef<HTMLElement>>('agentBox');
  private noticeTimer: ReturnType<typeof setTimeout> | undefined;
  private opening = false;
  private attempts = 0;

  constructor() {
    document.documentElement.lang = this.locale();
    afterNextRender(() => hideSplash());
    // Coming back with the browser's "back" button can show this page as it was left:
    // covered by the bubble. Put it back to a clean login page.
    addEventListener('pageshow', (event) => {
      if (event.persisted) {
        this.helpDialog().nativeElement.close();
        this.cancelOpening();
      }
    });
    addEventListener('popstate', () => {
      if (location.hash !== AGENT_HASH) {
        // "Back" while the voice agent is open closes it.
        if (this.agentOpen()) {
          this.helpDialog().nativeElement.close();
        }
      } else if (!this.agentOpen()) {
        // "Forward" to where the agent was open: it stays closed, so the mark goes.
        this.dropMark();
      }
    });
    // A reload with the mark still in the address shows the plain login page.
    if (location.hash === AGENT_HASH) {
      this.dropMark();
    }
  }

  protected setLocale(value: string): void {
    if ((LOCALES as readonly string[]).includes(value)) {
      this.locale.set(value as Locale);
      document.documentElement.lang = value;
    }
  }

  protected openHelp(): void {
    this.helpDialog().nativeElement.showModal();
  }

  /**
   * Opens the voice agent: white spreads over the screen and lights up its edges. The agent
   * is there from the first moment and is seen through the white as it spreads: its orb
   * forms as soon as the white has reached its place. Clicks that open a new tab are left to the browser,
   * which then follows the link to the voice agent's own page.
   */
  protected async openAgent(event: MouseEvent): Promise<void> {
    const plainClick =
      event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey;
    // Without the element (its file did not load) the link's own page is the better try.
    if (!plainClick || !customElements.get('css-voicebot')) {
      return;
    }
    event.preventDefault();
    if (this.opening || this.agentOpen()) {
      return; // already on the way, or there
    }
    if (!prefersReducedMotion()) {
      const layer = this.bubble().nativeElement;
      const attempt = ++this.attempts;
      this.opening = true;
      const bubble = expandBubble(layer, event, {
        lights: this.lights().nativeElement,
        reveal: this.agentBox().nativeElement,
      });
      this.reveal.set(revealTimes(bubble));
      this.agentOpen.set(true);
      this.markAddress();
      // The lights at the edges may still be fading when the white has covered the screen.
      void bubble.done.then(() => attempt === this.attempts && resetBubble(layer));
      await bubble.covered;
      // Closing the panel on the way called the opening off.
      if (attempt !== this.attempts || !this.helpDialog().nativeElement.open) {
        return;
      }
      this.opening = false;
      // The agent covers the screen and the white has done its job.
      clearBubbleDisc(layer);
    } else {
      this.reveal.set(null);
      this.agentOpen.set(true);
      this.markAddress();
    }
    this.agentCovers.set(true);
    // The entry that had the focus is hidden now: hand the focus to the agent's close button.
    requestAnimationFrame(() =>
      requestAnimationFrame(() => {
        if (!this.agentCovers()) return; // closed meanwhile
        this.helpDialog()
          .nativeElement.querySelector('css-voicebot')
          ?.shadowRoot?.querySelector<HTMLElement>('button.close')
          ?.focus();
      }),
    );
  }

  /**
   * Marks the address from the moment the agent is there, also while the white still
   * spreads, so that "back" closes the agent and never leaves the page.
   */
  private markAddress(): void {
    // The whole address, not just the mark: a bare "#…" would be read against the page's
    // <base> and lose the language in the query.
    history.pushState({ voiceAgent: true }, '', location.pathname + location.search + AGENT_HASH);
  }

  /** The help panel was closed, and the voice agent with it if it was open. */
  protected helpClosed(): void {
    this.cancelOpening();
    if (this.agentOpen()) {
      this.agentOpen.set(false);
      this.agentCovers.set(false);
      // Take the mark out of the address again, unless "back" already did.
      if (location.hash === AGENT_HASH) {
        history.back();
      }
    }
  }

  /** Takes the voice agent's mark out of the address without adding a step to the history. */
  private dropMark(): void {
    history.replaceState(null, '', location.pathname + location.search);
  }

  /** The voice agent's own close button. */
  protected closeAgent(): void {
    this.helpDialog().nativeElement.close();
  }

  /** Calls off an opening that is on its way and takes the white away. */
  protected cancelOpening(): void {
    this.attempts++;
    this.opening = false;
    resetBubble(this.bubble().nativeElement);
  }

  /** Closes a dialog when the click landed on its backdrop, not on its content. */
  protected closeOnBackdrop(event: MouseEvent): void {
    const dialog = event.currentTarget as HTMLDialogElement;
    if (event.target === dialog) {
      dialog.close();
    }
  }

  protected showMockNotice(): void {
    this.noticeVisible.set(true);
    clearTimeout(this.noticeTimer);
    this.noticeTimer = setTimeout(() => this.noticeVisible.set(false), 3200);
  }
}
