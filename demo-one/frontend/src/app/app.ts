import { Component, computed, effect, ElementRef, inject, signal, viewChild } from '@angular/core';
import { IonApp, IonIcon, IonSpinner } from '@ionic/angular';
import { addIcons } from 'ionicons';
import { micOffOutline, micOutline, optionsOutline, radioButtonOnOutline } from 'ionicons/icons';
import { DevSheetComponent } from './components/dev-sheet/dev-sheet.component';
import { StageCardHostComponent } from './components/stage-card-host/stage-card-host.component';
import { VoiceOrbComponent } from './components/voice-orb/voice-orb.component';
import { VoiceSessionService } from './services/voice-session.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    IonApp,
    IonIcon,
    IonSpinner,
    VoiceOrbComponent,
    StageCardHostComponent,
    DevSheetComponent,
  ],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  readonly session = inject(VoiceSessionService);
  readonly devOpen = signal(false);

  private readonly captionsListRef = viewChild<ElementRef<HTMLDivElement>>('captionsList');

  readonly modeLabel = computed(() => (this.session.mode() === 'apertus' ? 'Apertus' : 'Claude'));

  readonly stateHint = computed(() => {
    if (this.session.muted()) {
      return 'Mikrofon stumm';
    }
    switch (this.session.orbState()) {
      case 'listening':
        return 'Ich höre zu…';
      case 'thinking':
        return 'Einen Moment…';
      case 'speaking':
        return 'Spricht…';
      default:
        return 'Bereit — einfach sprechen';
    }
  });

  readonly levelProvider = (): number => this.session.getAudioLevel();

  constructor() {
    addIcons({ micOutline, micOffOutline, optionsOutline, radioButtonOnOutline });

    effect(() => {
      const list = this.session.captions();
      const el = this.captionsListRef()?.nativeElement;
      if (el && list.length >= 0) {
        requestAnimationFrame(() => {
          el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
        });
      }
    });
  }

  onTapStart(): void {
    void this.session.startSession();
  }

  onToggleMute(): void {
    void this.session.toggleMute();
  }

  openDev(): void {
    this.devOpen.set(true);
  }

  closeDev(): void {
    this.devOpen.set(false);
  }
}
