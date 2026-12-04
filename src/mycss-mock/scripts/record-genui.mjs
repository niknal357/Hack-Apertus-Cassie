// Records what the language model answers to the questions of the showcase, so that the
// showcase also plays where no model can be reached (a static site, a train).
//
// Asks a running assistant backend (the gen-ui demo server, see README) for the spoken
// answer and the panel of every question, and writes them to site/showcase/recorded.json.
// The showcase's conversation is asked in order and with its history, as the page does;
// the sample questions each on their own.
//
//   node gen-ui/demo/server.mjs                 # on the branch gen-ui-demo, port 8790
//   node scripts/record-genui.mjs [http://127.0.0.1:8790]
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { build } from 'esbuild';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const base = (process.argv[2] ?? process.env.GENUI_URL ?? 'http://127.0.0.1:8790').replace(
  /\/$/,
  '',
);
const showcase = join(root, 'site', 'showcase');

// The element's own logic decides what is a reply and what goes to the model.
const bundle = join(root, 'dist', 'test', 'genui-record.mjs');
mkdirSync(dirname(bundle), { recursive: true });
await build({
  entryPoints: [join(root, 'projects/voicebot-element/src/app/genui/index.ts')],
  bundle: true,
  format: 'esm',
  outfile: bundle,
  logLevel: 'warning',
});
const { GenUi, httpAssistant } = await import(pathToFileURL(bundle).href);
const assistant = httpAssistant(base);
const config = await (await fetch(`${base}/api/config`)).json();

const TRIES = 6;
const never = new AbortController().signal;

/** What the model answers to one question: its spoken answer and its panel. */
async function askModel(request) {
  const [answer, panel] = await Promise.all([
    assistant.answer(request, never),
    assistant.panel(request, never),
  ]);
  return { answer: answer.trim(), panel: panel.trimEnd() };
}

/**
 * The model does not answer the same way twice. A recording is kept only if it leads to
 * the figure the question is there to show (`wanted`: names of steps that must appear;
 * `unwanted`: names that must not),
 * so the showcase shows the logic at work and not one unlucky answer. Asked again a few
 * times at most; the README says that the answers were picked this way.
 */
async function record(conversation, text, wanted, unwanted = []) {
  const request = conversation.request(text);
  for (let attempt = 1; attempt <= TRIES; attempt++) {
    const reply = await askModel(request);
    // Tried on a copy, so that a discarded answer leaves no trace in the conversation.
    const trial = conversation.copy();
    const steps = (trial.fromModel(request, reply.answer, reply.panel).scene ?? []).map(
      (step) => step.name,
    );
    const missing = wanted.filter((name) => !steps.includes(name));
    const extra = unwanted.filter((name) => steps.includes(name));
    const kept = !missing.length && !extra.length;
    console.log(
      `\n> ${text}\n${reply.answer}\n${reply.panel}\n=> [${steps}]${kept ? '' : '  (not kept)'}`,
    );
    if (kept) {
      conversation.fromModel(request, reply.answer, reply.panel);
      return reply;
    }
  }
  throw new Error(`No answer to "${text}" led to [${wanted}] in ${TRIES} tries.`);
}

const replies = {};
const conversation = new GenUi('de');
for (const turn of JSON.parse(readFileSync(join(showcase, 'reel.json'), 'utf8'))) {
  // A short reply to the assistant's question is read without the model.
  if (!turn.customer || conversation.fromReply(turn.customer)) continue;
  // The recorded voice names the steps of the figures: the model's panel has to lead to them.
  replies[turn.customer] = await record(
    conversation,
    turn.customer,
    turn.line.marks.map((mark) => mark.figure),
  );
}
for (const sample of JSON.parse(readFileSync(join(showcase, 'samples.json'), 'utf8'))) {
  replies[sample.text] ??= await record(
    new GenUi('de'),
    sample.text,
    [sample.shows],
    sample.not ? [sample.not] : [],
  );
}

writeFileSync(
  join(showcase, 'recorded.json'),
  JSON.stringify(
    { model: config.model, recorded: new Date().toISOString().slice(0, 10), replies },
    null,
    2,
  ) + '\n',
);
console.log(`\n${Object.keys(replies).length} answers of ${config.model} written.`);
