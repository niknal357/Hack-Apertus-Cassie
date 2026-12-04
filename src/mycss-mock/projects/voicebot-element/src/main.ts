import { createApplication } from '@angular/platform-browser';
import { createCustomElement } from '@angular/elements';
import { provideBrowserGlobalErrorListeners } from '@angular/core';
import { unlockAudioOnGesture } from './app/speech/voice-player';
import { Voicebot } from './app/voicebot';

const TAG = 'css-voicebot';

// The assistant speaks as soon as it appears. Browsers allow sound only after a press or a
// key, so listen for the first one from the moment this file is loaded.
unlockAudioOnGesture();

createApplication({ providers: [provideBrowserGlobalErrorListeners()] })
  .then((app) => {
    if (!customElements.get(TAG)) {
      customElements.define(TAG, createCustomElement(Voicebot, { injector: app.injector }));
    }
  })
  .catch((err) => console.error(err));
