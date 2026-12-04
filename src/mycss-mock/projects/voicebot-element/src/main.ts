import { createApplication } from '@angular/platform-browser';
import { createCustomElement } from '@angular/elements';
import { provideBrowserGlobalErrorListeners } from '@angular/core';
import { Voicebot } from './app/voicebot';

const TAG = 'css-voicebot';

createApplication({ providers: [provideBrowserGlobalErrorListeners()] })
  .then((app) => {
    if (!customElements.get(TAG)) {
      customElements.define(TAG, createCustomElement(Voicebot, { injector: app.injector }));
    }
  })
  .catch((err) => console.error(err));
