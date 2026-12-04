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
import { AssistantMode } from '../../models/protocol';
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
            <ion-button fill="clear" size="small" class="close-btn" (click)="closed.emit()">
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
                placeholder="z. B. Meine Rechnung ist 1240 Franken..."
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
              fill="outline"
              color="warning"
              class="reset-btn"
              (click)="onReset()"
            >
              <ion-icon name="refresh-outline" slot="start"></ion-icon>
              Reset conversation
            </ion-button>

            <div class="dev-disclosure">
              Voice &amp; transcription: ElevenLabs (closed cloud API, development only)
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
        padding: 18px 18px calc(24px + env(safe-area-inset-bottom));
        background: #0b182b;
        color: #f1f5f9;
        overflow-y: auto;
        display: flex;
        flex-direction: column;
        gap: 18px;
      }

      .sheet-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
      }

      .sheet-title-group {
        display: flex;
        align-items: center;
        gap: 10px;
      }

      .sheet-header h2 {
        margin: 0;
        font-size: 1.05rem;
        font-weight: 700;
        letter-spacing: 0.01em;
      }

      .conn-pill {
        font-size: 0.72rem;
        font-weight: 600;
        padding: 3px 9px;
        border-radius: 999px;
        background: rgba(251, 113, 133, 0.16);
        color: #fda4af;
        border: 1px solid rgba(251, 113, 133, 0.3);
      }

      .conn-pill.online {
        background: rgba(16, 185, 129, 0.16);
        color: #6ee7b7;
        border-color: rgba(16, 185, 129, 0.32);
      }

      .close-btn {
        --color: #94a3b8;
        margin: 0;
      }

      .section {
        display: flex;
        flex-direction: column;
        gap: 8px;
      }

      .section-label {
        font-size: 0.74rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
      }

      .mode-segment {
        --background: rgba(255, 255, 255, 0.06);
        border-radius: 12px;
        padding: 3px;
      }

      ion-segment-button {
        --color: #94a3b8;
        --color-checked: #07111f;
        --indicator-color: #f59e0b;
        --border-radius: 9px;
        font-size: 0.8rem;
        font-weight: 600;
        min-height: 36px;
      }

      .text-form {
        display: flex;
        gap: 8px;
        align-items: center;
      }

      .text-input {
        flex: 1;
        min-width: 0;
        height: 44px;
        padding: 0 14px;
        border-radius: 12px;
        border: 1px solid rgba(148, 163, 184, 0.24);
        background: rgba(7, 17, 31, 0.85);
        color: #f8fafc;
        font-size: 0.92rem;
        outline: none;
      }

      .text-input:focus {
        border-color: #f59e0b;
      }

      .send-btn {
        --background: #f59e0b;
        --color: #07111f;
        --border-radius: 12px;
        height: 44px;
        width: 48px;
        margin: 0;
      }

      .models-grid {
        background: rgba(7, 17, 31, 0.72);
        border: 1px solid rgba(148, 163, 184, 0.14);
        border-radius: 14px;
        padding: 10px 12px;
        display: flex;
        flex-direction: column;
        gap: 7px;
      }

      .model-row {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 12px;
        font-size: 0.8rem;
      }

      .model-k {
        color: #94a3b8;
        flex-shrink: 0;
      }

      .model-v {
        color: #e2e8f0;
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 0.76rem;
        text-align: right;
        word-break: break-all;
      }

      .muted-note {
        margin: 0;
        font-size: 0.84rem;
        color: #64748b;
      }

      .error-label {
        color: #fda4af;
      }

      .error-box {
        background: rgba(244, 63, 94, 0.14);
        border: 1px solid rgba(244, 63, 94, 0.35);
        border-radius: 12px;
        padding: 10px 12px;
        font-size: 0.82rem;
        line-height: 1.4;
        color: #fecdd3;
        word-break: break-word;
      }

      .actions {
        margin-top: auto;
        padding-top: 4px;
      }

      .reset-btn {
        --border-radius: 14px;
        font-weight: 600;
      }

      .dev-disclosure {
        margin-top: 12px;
        text-align: center;
        font-size: 0.68rem;
        line-height: 1.35;
        color: #64748b;
        letter-spacing: 0.01em;
      }
    `,
  ],
})
export class DevSheetComponent {
  readonly session = inject(VoiceSessionService);

  readonly isOpen = input(false);
  readonly closed = output<void>();

  readonly draftText = signal('');

  constructor() {
    addIcons({ closeOutline, sendOutline, refreshOutline });
  }

  onModeChange(event: CustomEvent): void {
    const val = event.detail?.value;
    if (val === 'claude' || val === 'apertus') {
      this.session.setMode(val as AssistantMode);
    }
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
