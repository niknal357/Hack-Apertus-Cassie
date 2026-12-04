import { type FaqTopic, localized } from './types';
import { deductible } from './deductible';
import { costshare } from './costshare';
import { premiums } from './premiums';
import { switching } from './switching';
import { models } from './models';
import { coverage } from './coverage';
import { supplementary } from './supplementary';
import { bills } from './bills';
import { life } from './life';
import { travel } from './travel';

export const FAQ_TOPICS: FaqTopic[] = [
  {
    id: 'deductible',
    title: localized('Franchise', 'Franchise', 'Franchigia', 'Deductible'),
    entries: deductible,
  },
  {
    id: 'costshare',
    title: localized(
      'Kostenbeteiligung',
      'Participation aux coûts',
      'Partecipazione ai costi',
      'Cost sharing',
    ),
    entries: costshare,
  },
  { id: 'premiums', title: localized('Prämien', 'Primes', 'Premi', 'Premiums'), entries: premiums },
  {
    id: 'switching',
    title: localized('Kassenwechsel', 'Changer de caisse', 'Cambiare cassa', 'Switching insurer'),
    entries: switching,
  },
  {
    id: 'models',
    title: localized(
      'Versicherungsmodelle',
      'Modèles d’assurance',
      'Modelli assicurativi',
      'Insurance models',
    ),
    entries: models,
  },
  {
    id: 'coverage',
    title: localized(
      'Grundversicherung',
      'Assurance de base',
      'Assicurazione di base',
      'Basic cover',
    ),
    entries: coverage,
  },
  {
    id: 'supplementary',
    title: localized(
      'Zusatzversicherung',
      'Assurance complémentaire',
      'Assicurazione complementare',
      'Supplementary cover',
    ),
    entries: supplementary,
  },
  {
    id: 'bills',
    title: localized(
      'Rechnungen und Service',
      'Factures et service',
      'Fatture e servizi',
      'Bills and service',
    ),
    entries: bills,
  },
  {
    id: 'life',
    title: localized('Lebensereignisse', 'Étapes de la vie', 'Eventi della vita', 'Life events'),
    entries: life,
  },
  {
    id: 'travel',
    title: localized(
      'Notfälle und Reisen',
      'Urgences et voyages',
      'Emergenze e viaggi',
      'Emergencies and travel',
    ),
    entries: travel,
  },
];

const entries = new Map(
  FAQ_TOPICS.flatMap((topic) => topic.entries.map((entry) => [entry.id, entry] as const)),
);
export const FAQ_IDS = [...entries.keys()];
export function findFaq(id: string) {
  return entries.get(id);
}
