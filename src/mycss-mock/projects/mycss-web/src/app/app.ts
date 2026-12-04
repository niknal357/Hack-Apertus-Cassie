import { Component, ElementRef, afterNextRender, computed, signal, viewChild } from '@angular/core';
import {
  LOCALES,
  Locale,
  PHONE_MEDICAL,
  PHONE_SERVICE,
  TEXTS,
  initialLocale,
} from '../../../shared/i18n';
import { expandBubble, prefersReducedMotion, resetBubble } from '../../../shared/bubble';
import { hideSplash } from '../../../shared/splash';

/**
 * Mockup of the public myCSS web login page with one addition: a third entry in the
 * "Get help" panel that leads to the voice agent, a page of its own at voice-agent/.
 *
 * Nothing on this page accepts or sends data. The e-mail and password boxes are
 * drawn, not real inputs.
 */
@Component({
  selector: 'app-root',
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  protected readonly locales = LOCALES;
  protected readonly phoneService = PHONE_SERVICE;
  protected readonly phoneMedical = PHONE_MEDICAL;

  protected readonly locale = signal<Locale>(initialLocale('de'));
  protected readonly t = computed(() => TEXTS[this.locale()]);
  protected readonly noticeVisible = signal(false);

  private readonly helpDialog = viewChild.required<ElementRef<HTMLDialogElement>>('helpDialog');
  private readonly bubble = viewChild.required<ElementRef<HTMLElement>>('bubble');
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
   * Leads to the voice agent page: white spreads over the screen and lights up its edges
   * first, then the browser follows the link. Clicks that open a new tab are left to the
   * browser.
   */
  protected async openAgent(event: MouseEvent): Promise<void> {
    const link = event.currentTarget as HTMLAnchorElement;
    const plainClick =
      event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey;
    if (!plainClick || prefersReducedMotion()) {
      return;
    }
    event.preventDefault();
    if (this.opening) {
      return; // already on the way
    }
    const attempt = ++this.attempts;
    this.opening = true;
    await expandBubble(this.bubble().nativeElement, event).done;
    // Closing the panel or leaving and returning to the page calls the opening off.
    if (attempt === this.attempts && this.helpDialog().nativeElement.open) {
      location.assign(link.href);
      // If the visitor stops the page load, the login page must not stay white.
      setTimeout(() => attempt === this.attempts && this.cancelOpening(), 5000);
    }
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
