"""Self-check of the local speech-to-text: language choice, WAV decoding, silence -> "". Run: ./.venv/bin/python test_stt.py
(Windows: ./.venv/Scripts/python). Loads the model set by STT_BACKEND / LOCAL_STT_MODEL; skips that part if it cannot."""
import asyncio
import io
import wave

import numpy as np

import main


def wav(x, rate=16000, channels=1, width=2) -> bytes:
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(channels), w.setsampwidth(width), w.setframerate(rate)
        w.writeframes((x * 32767).astype(np.int16).tobytes() if width == 2 else bytes(len(x)))
    return b.getvalue()


# Swiss German often scores low as de and higher as nl, lb or eu: stay German unless fr/it/en is clear
assert main.pick_lang([("nl", 0.4), ("de", 0.13), ("fr", 0.01)]) == "de"
assert main.pick_lang([("eu", 0.16), ("fr", 0.2), ("de", 0.1)]) == "de"
assert main.pick_lang([("fr", 0.97), ("de", 0.0)]) == "fr"
assert main.pick_lang([("en", 0.8)]) == "en"
assert main.pick_lang([]) == "de"

for words, digits in [("dreihundert Franken", "300 Franken"), ("Eintausend", "1000"), ("zweitausendfünfhundert", "2500"),
                      ("dreihundertfünfzig", "350"), ("einundzwanzig", "21"), ("siebzehn", "17"), ("fünfzehnhundert", "1500"),
                      ("tausend", "1000"), ("hundertundfünf", "105"), ("zehn Prozent", "10 Prozent"), ("dreißig", "30"),
                      ("eine Rechnung und ein Hund", "eine Rechnung und ein Hund"), ("Hunderte, Einzehn", "Hunderte, Einzehn"),
                      ("1'000 Franken", "1'000 Franken"), ("zweitausend fünfhundert", "2500"), ("Drei hundert Franken", "300 Franken"),
                      ("zwei tausend fünf hundert", "2500"), ("eintausendundfünfzig", "1050"), ("2tausend", "2tausend"),
                      ("zwei drei", "2 3"), ("dreihundert zehn Prozent", "300 10 Prozent"), ("eine hundert", "eine 100")]:
    assert main.digits_de(words) == digits, (words, main.digits_de(words))
assert main.spoken_numbers(main.digits_de("Franchise dreihundert, Rechnung eintausend")) == {300.0, 1000.0}

tone = 0.5 * np.sin(np.arange(16000) / 16000 * 2 * np.pi * 440)
assert len(main.decode_wav(wav(tone))) == 16000
assert abs(main.decode_wav(wav(tone))[:100] - tone[:100]).max() < 1e-3
assert len(main.decode_wav(wav(np.repeat(tone, 2), channels=2))) == 16000  # stereo averaged
assert len(main.decode_wav(wav(np.zeros(48000), rate=48000))) == 16000  # resampled
assert len(main.decode_wav(wav(np.zeros(0)))) == 0
for bad in (b"", b"garbage" * 100, b"RIFF0000WAVEfmt ", wav(np.zeros(100), width=1), wav(np.zeros(61 * 16000))):
    try:
        main.decode_wav(bad)
        raise AssertionError(f"accepted bad input {bad[:16]!r}")
    except (ValueError, EOFError, wave.Error):
        pass
# level gate and Whisper's no-speech rule (they replace the VAD filter)
assert main.stt_local.is_silence(np.zeros(16000)) and main.stt_local.is_silence(np.zeros(0))
assert main.stt_local.is_silence(np.full(16000, 0.001)) and not main.stt_local.is_silence(tone)
assert main.stt_local.no_speech(0.9, -1.5, "Untertitel") and main.stt_local.no_speech(0.0, -0.2, " ")
assert not main.stt_local.no_speech(0.9, -0.3, "Ja.") and not main.stt_local.no_speech(0.2, -1.5, "Franchise")
rng0 = np.random.default_rng(1)
assert not main.stt_local.has_speech(rng0.normal(0, 0.05, 32000).astype(np.float32))  # white noise
assert not main.stt_local.has_speech((0.2 * np.sin(np.arange(32000) / 16000 * 2 * np.pi * 50)).astype(np.float32))  # hum
print("language choice, WAV decoding, silence rules: ok")

try:
    main.whisper = main.STT_POOL.submit(main.load_whisper).result()  # on the STT thread, as at server start
except Exception as e:
    print("SKIPPED model check, could not load the model:", repr(e)[:200])
else:
    rng = np.random.default_rng(0)
    for name, x in [("silence 0.3 s", np.zeros(4800)), ("silence 2 s", np.zeros(32000)),
                    ("white noise", rng.normal(0, 0.05, 32000)), ("hum", 0.2 * np.sin(np.arange(32000) / 16000 * 2 * np.pi * 50))]:
        text, _ = asyncio.run(main.stt(wav(x), "audio/wav"))
        assert text == "", (name, text)
    print(f"silence and noise -> empty text on {main.whisper.name} ({main.whisper.device}): ok")
