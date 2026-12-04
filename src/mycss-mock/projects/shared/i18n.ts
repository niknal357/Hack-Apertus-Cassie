export type Locale = 'de' | 'fr' | 'it' | 'en';

export const LOCALES: readonly Locale[] = ['de', 'fr', 'it', 'en'];

export interface Texts {
  // Web login page
  loginTitle: string;
  email: string;
  password: string;
  login: string;
  notRegistered: string;
  forgotPassword: string;
  dataProtection: string;
  cookiePolicy: string;
  needAssistance: string;
  webHelpTitle: string;
  webContactCentre: string;
  webContactHours: string;
  webMedicalAdvice: string;
  // Mobile app
  welcomeBack: string;
  appHelpTitle: string;
  appServiceCentre: string;
  appServiceHours: string;
  appMedicalAdvice: string;
  register: string;
  help: string;
  // Added by this prototype
  assistantTitle: string;
  assistantHint: string;
  /** Marks the assistant's entry as the new one among the ways to get help. */
  assistantNew: string;
  close: string;
  mockNotice: string;
  mockAction: string;
}

export const TEXTS: Record<Locale, Texts> = {
  en: {
    loginTitle: 'Login myCSS',
    email: 'Email',
    password: 'Password',
    login: 'Login',
    notRegistered: 'Not registered yet?',
    forgotPassword: 'Forgot your password?',
    dataProtection: 'Data protection',
    cookiePolicy: 'Cookie policy',
    needAssistance: 'Do you need assistance?',
    webHelpTitle: 'Get help',
    webContactCentre: 'Contact Centre',
    webContactHours: '(Mon-Fri, 8am-6pm)',
    webMedicalAdvice: '24-hr medical advice',
    welcomeBack: 'Welcome back',
    appHelpTitle: 'We’re here for you',
    appServiceCentre: 'Customer Service Centre',
    appServiceHours: '(Mon-Fri, 8am to 6pm)',
    appMedicalAdvice: '24/7 medical advice',
    register: 'Register',
    help: 'Help',
    assistantTitle: 'Cassie, your AI assistant',
    assistantHint: 'Ask your insurance questions, 24/7',
    assistantNew: 'New',
    close: 'Close',
    mockNotice: 'Hackathon design mockup. Not an official CSS service.',
    mockAction: 'This is a design mockup. Login is not part of the prototype.',
  },
  de: {
    loginTitle: 'Login myCSS',
    email: 'E-Mail',
    password: 'Passwort',
    login: 'Login',
    notRegistered: 'Noch nicht registriert?',
    forgotPassword: 'Passwort vergessen?',
    dataProtection: 'Datenschutz',
    cookiePolicy: 'Cookie Policy',
    needAssistance: 'Benötigen Sie Hilfe?',
    webHelpTitle: 'Hilfe erhalten',
    webContactCentre: 'Contact Center',
    webContactHours: '(Mo-Fr, 8 bis 18 Uhr)',
    webMedicalAdvice: '24h medizinische Beratung',
    welcomeBack: 'Willkommen zurück',
    appHelpTitle: 'Wir sind für Sie da',
    appServiceCentre: 'Kundenservice-Center',
    appServiceHours: '(Mo-Fr, 8 bis 18 Uhr)',
    appMedicalAdvice: 'Medizinische Beratung 24/7',
    register: 'Registrieren',
    help: 'Hilfe',
    assistantTitle: 'Cassie, Ihre KI-Assistentin',
    assistantHint: 'Fragen zur Versicherung, 24/7',
    assistantNew: 'Neu',
    close: 'Schliessen',
    mockNotice: 'Hackathon-Designmockup. Kein offizieller Service der CSS.',
    mockAction: 'Dies ist ein Designmockup. Das Login gehört nicht zum Prototyp.',
  },
  fr: {
    loginTitle: 'Login myCSS',
    email: 'E-mail',
    password: 'Mot de passe',
    login: 'Login',
    notRegistered: 'Pas encore enregistré\u202f?',
    forgotPassword: 'Mot de passe oublié\u202f?',
    dataProtection: 'Protection des données',
    cookiePolicy: 'Cookie Policy',
    needAssistance: 'Avez-vous besoin d’aide\u202f?',
    webHelpTitle: 'Obtenir de l’aide',
    webContactCentre: 'Contact Center',
    webContactHours: '(lu-ve, 8h-18h)',
    webMedicalAdvice: 'Conseil médical 24h/24',
    welcomeBack: 'Bienvenue',
    appHelpTitle: 'Nous sommes là pour vous',
    appServiceCentre: 'Centre de service à la clientèle',
    appServiceHours: '(lu-ve, de 8h à 18h)',
    appMedicalAdvice: 'Conseil médical 24h/24, 7j/7',
    register: 'S’enregistrer',
    help: 'Aide',
    assistantTitle: 'Cassie, votre assistante IA',
    assistantHint: 'Vos questions d’assurance, 24h/24',
    assistantNew: 'Nouveau',
    close: 'Fermer',
    mockNotice: 'Maquette de hackathon. Ce n’est pas un service officiel de la CSS.',
    mockAction: 'Ceci est une maquette. Le login ne fait pas partie du prototype.',
  },
  it: {
    loginTitle: 'Login myCSS',
    email: 'E-mail',
    password: 'Password',
    login: 'Login',
    notRegistered: 'Non è ancora registrato/a?',
    forgotPassword: 'Password dimenticata?',
    dataProtection: 'Protezione dei dati',
    cookiePolicy: 'Cookie Policy',
    needAssistance: 'Ha bisogno di aiuto?',
    webHelpTitle: 'Ottenere aiuto',
    webContactCentre: 'Contact Center',
    webContactHours: '(lu-ve, 8-18)',
    webMedicalAdvice: 'Consulenza medica 24 ore su 24',
    welcomeBack: 'Bentornati',
    appHelpTitle: 'Siamo qui per lei',
    appServiceCentre: 'Centro servizio clienti',
    appServiceHours: '(lu-ve, dalle 8 alle 18)',
    appMedicalAdvice: 'Consulenza medica 24/7',
    register: 'Registrarsi',
    help: 'Aiuto',
    assistantTitle: 'Cassie, la sua assistente IA',
    assistantHint: 'Domande assicurative, 24 ore su 24',
    assistantNew: 'Novità',
    close: 'Chiudi',
    mockNotice: 'Mockup per hackathon. Non è un servizio ufficiale della CSS.',
    mockAction: 'Questo è un mockup. Il login non fa parte del prototipo.',
  },
};

export const PHONE_SERVICE = { label: '0844 277 277', href: 'tel:0844277277' };
export const PHONE_MEDICAL = { label: '+41 58 277 77 77', href: 'tel:+41582777777' };

/** Picks the start language: `?lang=` wins, then the browser language, then the fallback. */
export function initialLocale(fallback: Locale): Locale {
  const fromUrl = new URLSearchParams(globalThis.location?.search ?? '').get('lang');
  const candidates = [fromUrl, globalThis.navigator?.language];
  for (const candidate of candidates) {
    const short = candidate?.slice(0, 2).toLowerCase() as Locale | undefined;
    if (short && LOCALES.includes(short)) {
      return short;
    }
  }
  return fallback;
}
