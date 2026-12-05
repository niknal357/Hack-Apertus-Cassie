/**
 * CSS's own contact options, shown when Cassie hands over. Cassie never says a phone number:
 * she says where to look, and this sheet offers the same two entries as the myCSS help panel
 * (projects/shared/i18n.ts, the app's labels): the Customer Service Centre and the 24/7
 * medical advice line, each a link that calls. The element is built on its own, so the few
 * words it needs are copied here; keep them the same as there.
 */
export interface ContactOption {
  name: string;
  hours?: string;
  label: string;
  href: string;
}

export interface ContactTexts {
  title: string;
  close: string;
  options: ContactOption[];
}

const SERVICE = { label: '0844 277 277', href: 'tel:0844277277' };
const MEDICAL = { label: '+41 58 277 77 77', href: 'tel:+41582777777' };

export const CONTACT: Record<'en' | 'de' | 'fr' | 'it', ContactTexts> = {
  en: {
    title: 'We’re here for you',
    close: 'Close',
    options: [
      { name: 'Customer Service Centre', hours: '(Mon-Fri, 8am to 6pm)', ...SERVICE },
      { name: '24/7 medical advice', ...MEDICAL },
    ],
  },
  de: {
    title: 'Wir sind für Sie da',
    close: 'Schliessen',
    options: [
      { name: 'Kundenservice-Center', hours: '(Mo-Fr, 8 bis 18 Uhr)', ...SERVICE },
      { name: 'Medizinische Beratung 24/7', ...MEDICAL },
    ],
  },
  fr: {
    title: 'Nous sommes là pour vous',
    close: 'Fermer',
    options: [
      { name: 'Centre de service à la clientèle', hours: '(lu-ve, de 8h à 18h)', ...SERVICE },
      { name: 'Conseil médical 24h/24, 7j/7', ...MEDICAL },
    ],
  },
  it: {
    title: 'Siamo qui per lei',
    close: 'Chiudere',
    options: [
      { name: 'Centro servizio clienti', hours: '(lu-ve, dalle 8 alle 18)', ...SERVICE },
      { name: 'Consulenza medica 24/7', ...MEDICAL },
    ],
  },
};
