# Model weights outside git

The fine-tuned dialect translator is too large for the repository (8B base 8.6 GB, LoRA 0.3 GB). The repository
holds only [`manifest.json`](manifest.json): for each translator model, its files, where they are hosted, their
size and sha256, the prompt format the adapter was trained with, and the `llama-server` settings. Every computer
fetches the files once into `CSS_MODELS_DIR` (default `~/.cache/css-voicebot/models`) and checks them.

```
manifest.json (git) ──▶ models fetch ──▶ ~/.cache/css-voicebot/models/*.gguf ──▶ llama-server ──▶ TRANSLATOR_URL ──▶ bridge.py
```

The tool is [`dialect_voice/models.py`](../runtime/dialect_voice/models.py); run it in `translation/runtime/`.

The manifest's `dialect_id` section names the optional dialect classifier's head (2.8 MB, Apache-2.0), which is in the repository itself (`repo:` paths, read in place and sha256 checked) ([`dialect_id/`](../../dialect_id/README.md)).

## Run the translator (any computer with an NVIDIA GPU, about 9 GB VRAM)

1. Install llama.cpp with CUDA, so that `llama-server` is on the `PATH`, or set `LLAMA_SERVER` to its path. The
   build's CUDA must match the NVIDIA driver: a CUDA 13 build (`cudart64_13.dll`) needs driver 580 or newer
   (`nvidia-smi` shows it); with an older driver it quietly runs on the CPU at about 9 tokens/s instead of about 80
   (RTX 5080), 2 to 3 s per sentence instead of 0.2 s. Use the CUDA 12 build then, or update the driver. The serve
   output must say `offloaded 33/33 layers to GPU`.
2. Start the voicebot with it:

   ```bash
   TRANSLATOR_SERVE=1 ./start.sh     # fetches the weights (once), starts llama-server on 127.0.0.1:8091, then the rest
   ```

   Or run the server yourself and point the voicebot at it, on this computer or a teammate's:

   ```bash
   cd src/translation/runtime
   python -m dialect_voice.models serve                    # fetches, then runs llama-server -m base --lora adapter -ngl 99 ...
   TRANSLATOR_URL=http://127.0.0.1:8091 ./start.sh         # in another terminal
   ```

3. `python -m dialect_voice.models status` (with `TRANSLATOR_URL` set) shows what is fetched, whether the server
   answers, and which LoRA it has loaded. A server without its LoRA translates with the bare base model.

The voicebot asks the server first. While it loads or does not answer, the 70B over the gateway translates, and the
server is asked again after 5 s. Prepared sentences never wait for either. The number and negation guard checks
every translation, and a sentence the server leaves half in Standard German (6+ words copied, at least half the
sentence) goes to the next translator.

## Over a Cloudflare quick tunnel

For a teammate's GPU on another network: the server stays on `127.0.0.1` and
[`cloudflared`](https://github.com/cloudflare/cloudflared/releases) gives it a public https address. That address is
open to anyone, so lock it with a key, the same one on both ends:

```bash
# on the GPU computer (the weights from a USB stick: CSS_MODELS_MIRROR=E:/models python -m dialect_voice.models fetch)
TRANSLATOR_API_KEY=<shared secret> python -m dialect_voice.models serve        # passes --api-key to llama-server
cloudflared tunnel --url http://127.0.0.1:8091                                  # prints https://<name>.trycloudflare.com
# on the voicebot's computer (demo-one/.env)
TRANSLATOR_URL=https://<name>.trycloudflare.com
TRANSLATOR_API_KEY=<shared secret>
```

`python -m dialect_voice.models status` with both set shows `ok  lora=v2-lora-f16.gguf`; a wrong or missing key
shows `key: WRONG OR MISSING`. `/health` answers without the key, everything else needs it. The address changes every
time `cloudflared` restarts. Measured through a quick tunnel (RTX 5080 behind it): 0.2 to 0.35 s per sentence.

## Publish weights (once per new adapter, on the computer that has them)

Pick a host. The sha256 in the manifest is what makes any host safe to use: a changed or broken file is refused.

- **Hugging Face model repo** (recommended; private until the team decides otherwise). Needs `pip install
  huggingface_hub` and `hf auth login` (or `HF_TOKEN`). Uploads both files and writes their `hf://` urls, sizes and
  sha256s into the manifest:

  ```bash
  python -m dialect_voice.models upload apertus-8b-gsw-v2 --repo OWNER/apertus-8b-gsw \
      --base /path/apertus-v1.5-8b-text-q8_0.gguf --lora /path/v2-lora-f16.gguf
  ```

  Teammates then need read access and `HF_TOKEN` (or `hf auth login`) to fetch from a private repo.

- **A bucket or any HTTPS link** (the Google Cloud bucket the weights are in already): upload them there yourself,
  then write sizes, sha256s and urls:

  ```bash
  python -m dialect_voice.models pin apertus-8b-gsw-v2 --base F.gguf --lora L.gguf \
      --url-prefix https://storage.googleapis.com/BUCKET/DIR
  ```

  A private bucket needs a signed link per file. Never commit those: put them in
  `translation/models/sources.local.json` (ignored by git), `{"v2-lora-f16.gguf": "https://...signed..."}`, on each
  computer that fetches, and pin without `--url-prefix`. Fetch tries that file before the manifest's url and prints
  urls without their query (signatures) or user info.

Commit the changed `manifest.json`. A new adapter with another training prompt also needs its prompt format in
`PROMPTS` ([`server_translator.py`](../runtime/dialect_voice/server_translator.py)) and a new manifest entry; the
voicebot picks an entry with `TRANSLATOR_MODEL` (default: `default_translator`).

## Without a host (same network)

The computer that has the weights serves its cache folder, the others fetch from it first:

```bash
python -m http.server 8099 --directory ~/.cache/css-voicebot/models      # on the computer with the weights
CSS_MODELS_MIRROR=http://THAT-PC:8099 python -m dialect_voice.models fetch   # on the others (or copy the files by hand)
```

The sha256s still have to be in the manifest (`models pin`, no `--url-prefix` needed), so the copies are checked.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `CSS_MODELS_DIR` | `~/.cache/css-voicebot/models` | where the weights are kept |
| `CSS_MODELS_MIRROR` | — | base URL or folder tried before the manifest's urls |
| `CSS_MODELS_MANIFEST` | this folder's `manifest.json` | another manifest (tests) |
| `CSS_MODELS_SOURCES` | this folder's `sources.local.json` | untracked file name -> url map (signed links), tried before the manifest |
| `HF_TOKEN` | `~/.cache/huggingface/token` | for private Hugging Face repos; never sent to the storage host the Hub redirects to |
| `LLAMA_SERVER` | `llama-server` on the `PATH` | the llama.cpp server binary |
| `TRANSLATOR_HOST`, `TRANSLATOR_PORT` | `127.0.0.1`, manifest (8091) | where `models serve` listens |
| `TRANSLATOR_URL` | — | the voicebot's translator server (http or https); unset: no server translator |
| `TRANSLATOR_API_KEY` | — | shared key: `serve` passes it to llama-server as `--api-key`, the voicebot sends it as a bearer token; unset: no key |
| `TRANSLATOR_MODEL` | manifest `default_translator` | which manifest entry (prompt format) the voicebot uses |
