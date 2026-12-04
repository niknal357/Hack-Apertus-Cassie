import { Component, computed, inject, signal } from '@angular/core';
import { IonApp, IonIcon, IonSpinner } from '@ionic/angular';
import { addIcons } from 'ionicons';
import { micOffOutline, micOutline, optionsOutline, radioButtonOnOutline } from 'ionicons/icons';
import { CaptionStripComponent } from './components/caption-strip/caption-strip.component';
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
    CaptionStripComponent,
    DevSheetComponent,
  ],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  readonly session = inject(VoiceSessionService);
  readonly devOpen = signal(false);

  readonly modeLabel = computed(() => (this.session.mode() === 'apertus' ? 'Apertus' : 'Claude'));

  /** The session runs but the link to the server is down. */
  readonly isOffline = computed(() => this.session.started() && !this.session.connected());

  /** Something is wrong (microphone or link): the orb loses its colour and makes no promise. */
  readonly hasProblem = computed(() => !!this.session.lastError() || this.isOffline());

  readonly orbMuted = computed(() => this.session.muted() || this.hasProblem());

  /** Idle, unmuted and healthy: the two-line greeting stands in for the one-line hint. */
  readonly showGreeting = computed(
    () => !this.session.muted() && !this.hasProblem() && this.session.orbState() === 'idle',
  );

  readonly stateHint = computed(() => {
    if (this.session.lastError()) {
      // The banner at the top already says what is wrong and how to retry.
      return '';
    }
    if (this.isOffline()) {
      return 'Verbindung wird wiederhergestellt…';
    }
    if (this.session.muted()) {
      return 'Mikrofon ist stumm';
    }
    switch (this.session.orbState()) {
      case 'listening':
        return 'Ich höre zu…';
      case 'thinking':
        return 'Einen Moment…';
      case 'speaking':
        return 'Zum Unterbrechen sprechen oder tippen';
      default:
        return 'Wie kann ich Ihnen helfen?';
    }
  });

  readonly levelProvider = (): number => this.session.getAudioLevel();

  constructor() {
    addIcons({ micOutline, micOffOutline, optionsOutline, radioButtonOnOutline });
  }

  onTapStart(): void {
    void this.session.startSession();
  }

  onStageTap(): void {
    this.session.interruptByTap();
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
