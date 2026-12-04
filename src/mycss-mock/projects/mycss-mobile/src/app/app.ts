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
  protected readonly noticeOpen = signal(false);

  private readonly helpButton = viewChild.required<ElementRef<HTMLButtonElement>>('helpButton');

  constructor() {
    document.documentElement.lang = this.locale();
    afterNextRender(() => hideSplash());
  }

  protected openAssistant(): void {
    this.helpOpen.set(false);
    this.assistantOpen.set(true);
  }

  /** Closes the assistant and returns keyboard focus to the control that led to it. */
  protected closeAssistant(): void {
    this.assistantOpen.set(false);
    // Ionic finishes its own focus handling after this event, so wait one frame.
    requestAnimationFrame(() => this.helpButton().nativeElement.focus());
  }
}
