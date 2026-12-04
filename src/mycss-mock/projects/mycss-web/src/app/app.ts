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
import { hideSplash } from '../../../shared/splash';

/**
 * Mockup of the public myCSS web login page with one addition: a third entry in the
 * "Get help" panel that opens the <css-voicebot> custom element.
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

  private readonly helpDialog = viewChild.required<ElementRef<HTMLDialogElement>>('helpDialog');
  private readonly assistantDialog =
    viewChild.required<ElementRef<HTMLDialogElement>>('assistantDialog');
  private noticeTimer: ReturnType<typeof setTimeout> | undefined;

  constructor() {
    document.documentElement.lang = this.locale();
    afterNextRender(() => hideSplash());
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

  protected openAssistant(): void {
    this.helpDialog().nativeElement.close();
    this.assistantDialog().nativeElement.showModal();
  }

  protected closeAssistant(): void {
    this.assistantDialog().nativeElement.close();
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
