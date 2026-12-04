import { Component, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import {
  IonButton,
  IonIcon,
  IonLabel,
  IonModal,
  IonSegment,
  IonSegmentButton,
} from '@ionic/angular';
import { addIcons } from 'ionicons';
import { closeOutline, refreshOutline, sendOutline } from 'ionicons/icons';
import { AssistantMode, Dialect, DIALECTS } from '../../models/protocol';
import { VoiceSessionService } from '../../services/voice-session.service';

@Component({
  selector: 'app-dev-sheet',
  standalone: true,
  imports: [
    FormsModule,
    IonModal,
    IonSegment,
    IonSegmentButton,
    IonLabel,
    IonButton,
    IonIcon,
  ],
  template: `
    <ion-modal
      class="dev-modal"
      [isOpen]="isOpen()"
      [initialBreakpoint]="0.82"
      [breakpoints]="[0, 0.82, 0.95]"
      (didDismiss)="closed.emit()"
    >
      <ng-template>
        <div class="sheet-body">
          <div class="sheet-header">
            <div class="sheet-title-group">
              <h2>DEV Panel</h2>
              <span class="conn-pill" [class.online]="session.connected()">
                {{ session.connected() ? 'WS verbunden' : 'Offline (reconnecting)' }}
              </span>
            </div>
            <ion-button
              fill="clear"
              class="close-btn"
              aria-label="Close"
              (click)="closed.emit()"
            >
              <ion-icon name="close-outline" slot="icon-only"></ion-icon>
            </ion-button>
          </div>

          <div class="section">
            <label class="section-label">Engine Mode</label>
            <ion-segment
              class="mode-segment"
              [value]="session.mode()"
              (ionChange)="onModeChange($event)"
            >
              <ion-segment-button value="claude">
                <ion-label>Claude + ElevenLabs</ion-label>
              </ion-segment-button>
              <ion-segment-button value="apertus">
                <ion-label>Apertus + ElevenLabs</ion-label>
              </ion-segment-button>
            </ion-segment>
          </div>

          <div class="section">
            <label class="section-label">Antwort-Engine</label>
            <ion-segment
              class="mode-segment"
              [value]="session.engine()"
              (ionChange)="onEngineChange($event)"
            >
              <ion-segment-button value="legacy">
                <ion-label>Legacy (Hochdeutsch)</ion-label>
              </ion-segment-button>
              <ion-segment-button value="harness">
                <ion-label>Harness (Dialekt)</ion-label>
              </ion-segment-button>
            </ion-segment>
            @if (session.readyInfo()?.engine; as active) {
              @if (active !== session.engine()) {
                <p class="engine-note">Server nutzt: {{ active }}</p>
              }
            }
          </div>

          <div class="section">
            <label class="section-label">Dialekt des Anrufers</label>
            <div class="dialect-row">
              @for (d of dialects; track d) {
                <button
                  type="button"
                  class="dialect-chip"
                  [class.active]="session.dialect() === d"
                  (click)="onDialect(d)"
                >
                  {{ d.toUpperCase() }}
                </button>
              }
            </div>
          </div>

          <div class="section">
            <label class="section-label">Audio (lädt die Seite neu)</label>
            <ion-segment
              class="mode-segment"
              [value]="session.audioMode()"
              (ionChange)="onAudioModeChange($event)"
            >
              <ion-segment-button value="speaker">
                <ion-label>Lautsprecher normal</ion-label>
              </ion-segment-button>
              <ion-segment-button value="call">
                <ion-label>Anrufmodus (Echo-Filter)</ion-label>
              </ion-segment-button>
            </ion-segment>
          </div>

          <div class="section">
            <label class="section-label">Test ohne Mikrofon (Text senden)</label>
            <form class="text-form" (ngSubmit)="submitText()">
              <input
                type="text"
                class="text-input"
                name="devText"
                [ngModel]="draftText()"
                (ngModelChange)="draftText.set($event)"
                placeholder="Frage eintippen"
                autocomplete="off"
              />
              <ion-button
                type="submit"
                class="send-btn"
                [disabled]="!draftText().trim()"
              >
                <ion-icon name="send-outline" slot="icon-only"></ion-icon>
              </ion-button>
            </form>
          </div>

          <div class="section">
            <label class="section-label">Aktive Modelle (vom Server)</label>
            @if (session.readyInfo(); as ready) {
              <div class="models-grid">
                <div class="model-row">
                  <span class="model-k">Claude fast</span>
                  <span class="model-v">{{ ready.modes?.claude?.fast || '—' }}</span>
                </div>
                <div class="model-row">
                  <span class="model-k">Claude deep</span>
                  <span class="model-v">{{ ready.modes?.claude?.deep || '—' }}</span>
                </div>
                <div class="model-row">
                  <span class="model-k">Apertus fast</span>
                  <span class="model-v">{{ ready.modes?.apertus?.fast || '—' }}</span>
                </div>
                <div class="model-row">
                  <span class="model-k">Apertus deep</span>
                  <span class="model-v">{{ ready.modes?.apertus?.deep || '—' }}</span>
                </div>
                <div class="model-row">
                  <span class="model-k">STT</span>
                  <span class="model-v">{{ ready.stt || '—' }}</span>
                </div>
                <div class="model-row">
                  <span class="model-k">TTS</span>
                  <span class="model-v">{{ ready.tts || '—' }}</span>
                </div>
              </div>
            } @else {
              <p class="muted-note">Warte auf ready-Nachricht vom Server…</p>
            }
          </div>

          @if (session.lastError(); as err) {
            <div class="section">
              <label class="section-label error-label">Letzter Fehler</label>
              <div class="error-box">{{ err }}</div>
            </div>
          }

          <div class="actions">
            <ion-button
              expand="block"
              class="reset-btn"
              (click)="onReset()"
            >
              <ion-icon name="refresh-outline" slot="start"></ion-icon>
              Reset conversation
            </ion-button>

            <div class="dev-disclosure">
              <!-- ready.stt names ElevenLabs only when the server runs with STT=elevenlabs -->
              @let stt = session.readyInfo()?.stt;
              @if (stt?.startsWith('ElevenLabs')) {
                Voice &amp; transcription: ElevenLabs (closed cloud API, development only)
              } @else if (stt) {
                Voice: ElevenLabs (closed cloud API, development only). Transcription: open-weights Whisper model, run locally
              } @else {
                Voice: ElevenLabs (closed cloud API, development only)
              }
            </div>
          </div>
        </div>
      </ng-template>
    </ion-modal>
  `,
  styles: [
    `
      .sheet-body {
        height: 100%;
        padding: 12px var(--css-screen-inset)
          calc(var(--css-screen-inset) + env(safe-area-inset-bottom));
        background: var(--css-paper);
        color: var(--css-ink);
        font-family: var(--css-font);
        font-weight: var(--css-weight-light);
        overflow-y: auto;
        display: flex;
        flex-direction: column;
        gap: 16px;
        box-sizing: border-box;
      }

      .sheet-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
      }

      .sheet-title-group {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
        min-width: 0;
      }

      .sheet-header h2 {
        margin: 0;
        font-size: 18px;
        line-height: 25.2px;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink);
        letter-spacing: 0;
      }

      .conn-pill {
        display: inline-flex;
        align-items: center;
        font-size: 12px;
        line-height: 16px;
        font-weight: var(--css-weight-medium);
        padding: 3px 10px;
        border-radius: 10px;
        border: none;
        background: var(--css-error-soft);
        color: var(--css-error-text);
        letter-spacing: 0;
        white-space: nowrap;
      }

      .conn-pill.online {
        background: var(--css-success-soft);
        color: var(--css-success);
      }

      .close-btn {
        --color: var(--css-ink);
        --color-hover: var(--css-interactive);
        --color-activated: var(--css-ink);
        --color-focused: var(--css-ink);
        --background-hover: var(--css-action-subtle);
        --background-hover-opacity: 1;
        --background-activated: var(--css-action-subtle-hover);
        --background-activated-opacity: 1;
        --background-focused: var(--css-action-subtle);
        --background-focused-opacity: 1;
        --border-radius: var(--css-radius-control);
        --padding-top: 0;
        --padding-bottom: 0;
        --padding-start: 0;
        --padding-end: 0;
        --transition: background-color var(--css-duration-fast) var(--css-ease),
          color var(--css-duration-fast) var(--css-ease);
        width: 44px;
        height: 44px;
        min-width: 44px;
        min-height: 44px;
        margin: 0;
        flex-shrink: 0;
      }

      .close-btn ion-icon {
        font-size: 24px;
      }

      .section {
        display: flex;
        flex-direction: column;
        gap: 8px;
      }

      .section-label {
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-medium);
        color: var(--css-ink-secondary);
        text-transform: none;
        letter-spacing: 0;
      }

      .engine-note {
        margin: 6px 0 0;
        font-size: 12px;
        opacity: 0.7;
      }

      .dialect-row {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
      }

      .dialect-chip {
        min-width: 44px;
        min-height: 36px;
        padding: 0 10px;
        border-radius: 18px;
        border: 1px solid currentColor;
        background: transparent;
        color: inherit;
        font: inherit;
        font-size: 13px;
        opacity: 0.65;
        cursor: pointer;
      }

      .dialect-chip.active {
        opacity: 1;
        font-weight: 600;
      }

      .mode-segment {
        --background: var(--css-action-subtle);
        background: var(--css-action-subtle);
        border-radius: var(--css-radius-control);
        height: auto;
        min-height: var(--css-height-action);
        padding: 4px;
        box-sizing: border-box;
        grid-auto-columns: 1fr;
      }

      ion-segment-button {
        --color: var(--css-ink-secondary);
        --color-hover: var(--css-ink);
        --color-checked: var(--css-ink);
        --color-focused: var(--css-ink);
        --background: transparent;
        --background-checked: transparent;
        --background-hover: transparent;
        --background-hover-opacity: 0;
        --background-focused: transparent;
        --background-focused-opacity: 0;
        --indicator-color: var(--css-paper);
        --indicator-height: 100%;
        --indicator-box-shadow: var(--css-shadow-card);
        --indicator-transition: transform var(--css-duration-fast) var(--css-ease);
        --border-radius: var(--css-radius-control);
        --border-width: 0;
        --border-color: transparent;
        --padding-top: 0;
        --padding-bottom: 0;
        --padding-start: 8px;
        --padding-end: 8px;
        --transition: color var(--css-duration-fast) var(--css-ease);
        margin: 0;
        min-width: 0;
        min-height: 0;
        height: 100%;
        font-family: inherit;
        font-size: 14px;
        line-height: 1.25;
        font-weight: var(--css-weight-light);
        text-transform: none;
        letter-spacing: 0;
      }

      ion-segment-button.segment-button-checked {
        font-weight: var(--css-weight-medium);
      }

      ion-segment-button::part(native) {
        text-transform: none;
        letter-spacing: 0;
      }

      ion-segment-button:hover::part(native) {
        opacity: 1;
      }

      ion-segment-button::part(indicator) {
        top: 0;
        bottom: 0;
        left: 0;
        right: 0;
        padding: 0;
      }

      ion-segment-button::part(indicator-background) {
        border-radius: var(--css-radius-control);
        background: var(--css-paper);
        border: 1px solid var(--css-border-input);
        box-shadow: var(--css-shadow-card);
        box-sizing: border-box;
      }

      ion-segment-button ion-label {
        margin: 0;
        font-size: 14px;
        line-height: 1.25;
        white-space: normal;
        text-transform: none;
        letter-spacing: 0;
      }

      .text-form {
        display: flex;
        gap: 8px;
        align-items: center;
      }

      .text-input {
        flex: 1;
        min-width: 0;
        height: var(--css-height-action);
        padding: 0 16px;
        box-sizing: border-box;
        border-radius: var(--css-radius-control);
        border: 1px solid var(--css-border-input);
        background: var(--css-paper);
        color: var(--css-ink);
        font-family: inherit;
        font-size: 16px;
        line-height: 24px;
        font-weight: var(--css-weight-light);
        outline: none;
        transition:
          border-color var(--css-duration-fast) var(--css-ease),
          box-shadow var(--css-duration-fast) var(--css-ease);
      }

      .text-input::placeholder {
        color: var(--css-ink-secondary);
        opacity: 1;
      }

      .text-input:focus,
      .text-input:focus-visible {
        border-color: var(--css-ink);
        box-shadow: inset 0 0 0 1px var(--css-ink);
        outline: none;
      }

      .send-btn {
        --background: var(--css-gradient-login);
        --background-hover: var(--css-ink);
        --background-hover-opacity: 1;
        --background-activated: var(--css-ink);
        --background-activated-opacity: 1;
        --background-focused: var(--css-ink);
        --background-focused-opacity: 0.2;
        --color: var(--css-paper);
        --color-hover: var(--css-paper);
        --color-activated: var(--css-paper);
        --color-focused: var(--css-paper);
        --border-radius: var(--css-radius-control);
        --box-shadow: none;
        --padding-top: 0;
        --padding-bottom: 0;
        --padding-start: 0;
        --padding-end: 0;
        --transition: opacity var(--css-duration-fast) var(--css-ease);
        width: var(--css-height-action);
        height: var(--css-height-action);
        min-width: var(--css-height-action);
        min-height: var(--css-height-action);
        margin: 0;
        flex-shrink: 0;
      }

      .send-btn::part(native) {
        background: var(--css-gradient-login);
        box-shadow: none;
      }

      .send-btn ion-icon {
        font-size: 20px;
      }

      .send-btn[disabled],
      .send-btn.button-disabled {
        opacity: 0.65;
      }

      .models-grid {
        display: flex;
        flex-direction: column;
      }

      .model-row {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: var(--css-gap);
        padding: 6px 0;
        border-bottom: 1px solid var(--css-border-card);
        font-size: 14px;
        line-height: 22.4px;
      }

      .model-row:last-child {
        border-bottom: none;
      }

      .model-k {
        color: var(--css-ink-secondary);
        font-weight: var(--css-weight-light);
        flex-shrink: 0;
      }

      .model-v {
        color: var(--css-ink);
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-light);
        text-align: right;
        overflow-wrap: anywhere;
      }

      .muted-note {
        margin: 0;
        font-size: 14px;
        line-height: 22.4px;
        color: var(--css-ink-secondary);
      }

      .error-label {
        color: var(--css-error);
      }

      .error-box {
        background: var(--css-error-soft);
        border: none;
        border-radius: var(--css-radius-card);
        padding: 12px 16px;
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink);
        word-break: break-word;
      }

      .actions {
        margin-top: auto;
        display: flex;
        flex-direction: column;
        gap: var(--css-gap);
      }

      .reset-btn {
        --background: var(--css-action-subtle);
        --background-hover: var(--css-action-subtle-hover);
        --background-hover-opacity: 1;
        --background-activated: var(--css-action-subtle-hover);
        --background-activated-opacity: 1;
        --background-focused: var(--css-action-subtle-hover);
        --background-focused-opacity: 1;
        --color: var(--css-ink);
        --color-hover: var(--css-ink);
        --color-activated: var(--css-ink);
        --color-focused: var(--css-ink);
        --border-radius: var(--css-radius-control);
        --border-width: 0;
        --box-shadow: none;
        --padding-top: 0;
        --padding-bottom: 0;
        --padding-start: var(--css-screen-inset);
        --padding-end: var(--css-screen-inset);
        --transition: background-color var(--css-duration-fast) var(--css-ease),
          opacity var(--css-duration-fast) var(--css-ease);
        height: var(--css-height-action);
        min-height: var(--css-height-action);
        margin: 0;
        font-size: 14px;
        line-height: 22.4px;
        font-weight: var(--css-weight-medium);
        text-transform: none;
        letter-spacing: 0;
      }

      .reset-btn::part(native) {
        line-height: 22.4px;
        text-transform: none;
        letter-spacing: 0;
        box-shadow: none;
      }

      .dev-disclosure {
        text-align: center;
        font-size: 12px;
        line-height: 18px;
        font-weight: var(--css-weight-light);
        color: var(--css-ink-secondary);
        letter-spacing: 0;
      }

      @media (prefers-reduced-motion: reduce) {
        .text-input,
        .close-btn,
        .send-btn,
        .reset-btn,
        ion-segment-button {
          transition: none;
          --transition: none;
          --indicator-transition: none;
        }
      }
    `,
  ],
})
export class DevSheetComponent {
  readonly session = inject(VoiceSessionService);

  readonly isOpen = input(false);
  readonly closed = output<void>();

  readonly draftText = signal('');
  readonly dialects = DIALECTS;

  constructor() {
    addIcons({ closeOutline, sendOutline, refreshOutline });
  }

  onModeChange(event: CustomEvent): void {
    const val = event.detail?.value;
    if (val === 'claude' || val === 'apertus') {
      this.session.setMode(val as AssistantMode);
    }
  }

  onEngineChange(event: CustomEvent): void {
    const val = event.detail?.value;
    if (val === 'legacy' || val === 'harness') {
      this.session.setEngine(val);
    }
  }

  onDialect(d: Dialect): void {
    this.session.setDialect(d);
  }

  onAudioModeChange(event: CustomEvent): void {
    const val = event.detail?.value;
    if (val === 'speaker' || val === 'call') {
      this.session.setAudioMode(val);
    }
  }

  submitText(): void {
    const text = this.draftText().trim();
    if (!text) {
      return;
    }
    this.session.sendTypedMessage(text);
    this.draftText.set('');
    this.closed.emit();
  }

  onReset(): void {
    this.session.resetConversation();
    this.closed.emit();
  }
}
