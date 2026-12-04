import {
  afterNextRender,
  Component,
  computed,
  DestroyRef,
  effect,
  ElementRef,
  inject,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { IonApp, IonIcon, IonSpinner } from '@ionic/angular';
import { addIcons } from 'ionicons';
import { micOffOutline, micOutline, optionsOutline, radioButtonOnOutline } from 'ionicons/icons';
import { CaptionStripComponent } from './components/caption-strip/caption-strip.component';
import { DevSheetComponent } from './components/dev-sheet/dev-sheet.component';
import { StageCardHostComponent } from './components/stage-card-host/stage-card-host.component';
import { VoiceOrbComponent } from './components/voice-orb/voice-orb.component';
import { VoiceSessionService } from './services/voice-session.service';

/** The one line under the large orb. `key` decides when it is swapped with a cross-fade. */
interface BelowLine {
  key: string;
  kind: 'greeting' | 'hint';
  text: string;
}

const GREETING_QUESTION = 'Wie kann ich Ihnen helfen?';
/** What the intro voice says before and after the notice (backend: INTRO_SPOKEN). */
const INTRO_SPOKEN_BEFORE = 'Grüezi. ';
const INTRO_SPOKEN_AFTER = ' ' + GREETING_QUESTION;
/**
 * The notice starts to leave this long before the estimated start of the question. Measured on
 * the real intro audio (12.2 s): the voice ends the notice at 9.9 s, pauses, and says the
 * question from 10.8 s; the estimate is 10.0 s. Leaving at 9.9 s puts the question on screen
 * (it fades in between 0.4 s and 1.1 s later) just as it is spoken.
 */
const QUESTION_LEAD_MS = 100;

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
  private readonly destroyRef = inject(DestroyRef);
  readonly devOpen = signal(false);

  readonly modeLabel = computed(() => (this.session.mode() === 'apertus' ? 'Apertus' : 'Claude'));

  /** The session runs but the link to the server is down. */
  readonly isOffline = computed(() => this.session.started() && !this.session.connected());

  /** Something is wrong (microphone or link): the orb loses its colour and makes no promise. */
  readonly hasProblem = computed(() => !!this.session.lastError() || this.isOffline());

  readonly orbMuted = computed(() => this.session.muted() || this.hasProblem());

  /**
   * True from the moment the intro voice reaches its closing question. The notice then leaves the
   * place under the orb and the question appears there, in time with the voice.
   */
  readonly introQuestion = signal(false);

  /** Where the AI notice sits: under the orb while it is spoken, at the bottom afterwards. */
  readonly noticePlace = computed<'centered' | 'docked' | null>(() => {
    const phase = this.session.introPhase();
    if (phase === 'idle') {
      return null;
    }
    return phase === 'centered' && !this.introQuestion() ? 'centered' : 'docked';
  });

  /** The line under the large orb, as a list of none or one so the template can cross-fade it. */
  readonly belowLines = computed<BelowLine[]>(() => {
    const hint = (text: string): BelowLine[] => [{ key: text, kind: 'hint', text }];
    if (this.session.lastError()) {
      // The banner at the top already says what is wrong and how to retry.
      return [];
    }
    if (this.isOffline()) {
      return hint('Verbindung wird wiederhergestellt…');
    }
    if (this.session.muted()) {
      return hint('Mikrofon ist stumm');
    }
    const phase = this.session.introPhase();
    if (phase === 'centered') {
      // The notice has this place until the voice reaches the question.
      return this.introQuestion()
        ? [{ key: 'greeting', kind: 'greeting', text: GREETING_QUESTION }]
        : [];
    }
    switch (this.session.orbState()) {
      case 'listening':
        return hint('Ich höre zu…');
      case 'thinking':
        return hint('Einen Moment…');
      case 'speaking':
        return hint('Zum Unterbrechen sprechen oder tippen');
      default:
        // Before the intro there is nothing to say yet: the orb alone waits for the voice.
        return phase === 'idle'
          ? []
          : [{ key: 'greeting', kind: 'greeting', text: GREETING_QUESTION }];
    }
  });

  /** Distance from the right screen edge to the left edge of the controls in the top bar. */
  readonly orbDockRight = signal(196);

  private readonly topRight = viewChild<ElementRef<HTMLElement>>('topRight');
  private introQuestionTimer: ReturnType<typeof setTimeout> | null = null;

  readonly levelProvider = (): number => this.session.getAudioLevel();

  /** Which speech-to-text the server runs, for the start screen: the WebSocket only opens after the tap. */
  readonly sttAtStart = signal<string | undefined>(undefined);

  constructor() {
    addIcons({ micOutline, micOffOutline, optionsOutline, radioButtonOnOutline });
    fetch('/api/health').then((r) => r.json()).then((h) => this.sttAtStart.set(h.stt)).catch(() => undefined);

    // Show the closing question of the intro when the voice says it, not when the audio ends.
    effect(() => {
      const phase = this.session.introPhase();
      const audioMs = this.session.introAudioMs();
      if (phase !== 'centered') {
        this.clearIntroQuestionTimer();
        if (phase === 'idle') {
          untracked(() => this.introQuestion.set(false));
        }
        return;
      }
      if (audioMs === null || this.introQuestionTimer !== null || untracked(this.introQuestion)) {
        return;
      }
      // The audio has just started. The question begins after the greeting and the notice;
      // its share of the audio is estimated from the share of the characters.
      const before = INTRO_SPOKEN_BEFORE.length + untracked(this.session.introText).length;
      const share = before / (before + INTRO_SPOKEN_AFTER.length);
      const delay = Math.max(400, audioMs * share - QUESTION_LEAD_MS);
      this.introQuestionTimer = setTimeout(() => {
        this.introQuestionTimer = null;
        this.introQuestion.set(true);
      }, delay);
    });

    // The small orb docks left of the controls in the top bar; their width depends on the label.
    afterNextRender(() => {
      const controls = this.topRight()?.nativeElement;
      const shell = controls?.closest('.phone-shell');
      if (!controls || !shell || typeof ResizeObserver !== 'function') {
        return;
      }
      const measure = () => {
        const dock = shell.getBoundingClientRect().right - controls.getBoundingClientRect().left;
        if (dock > 0 && Math.abs(dock - this.orbDockRight()) > 0.5) {
          this.orbDockRight.set(dock);
        }
      };
      const observer = new ResizeObserver(measure);
      observer.observe(controls);
      observer.observe(shell);
      measure();
      this.destroyRef.onDestroy(() => observer.disconnect());
    });

    this.destroyRef.onDestroy(() => this.clearIntroQuestionTimer());
  }

  private clearIntroQuestionTimer(): void {
    if (this.introQuestionTimer !== null) {
      clearTimeout(this.introQuestionTimer);
      this.introQuestionTimer = null;
    }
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
