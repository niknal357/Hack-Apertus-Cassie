"""Self-check of the css-tts voice (the default) with stand-ins for css-tts and Apertus (no GPU, no network). Run: ./.venv/Scripts/python test_tts.py"""
import asyncio
import json
import os

os.environ["TTS"] = ""  # before main: unset or empty means css-tts, and its start then checks every dialect file
import httpx  # noqa: E402

import main  # noqa: E402

sent: list[httpx.Request] = []
service_lang = "en"  # the header a css-tts with the `lang` field answers an English text with
reply = ""  # what the stand-in for Apertus answers; empty = a rate limit


async def llm_text(mode, tier, system, messages, max_tokens=400):
    if not reply:
        raise RuntimeError("429")
    return reply


voices = {"css-be"}  # the voices the stand-in css-tts has; it answers 404 for others, as server.py does


async def answer(req: httpx.Request) -> httpx.Response:
    sent.append(req)
    voice = json.loads(req.content).get("voice")
    return httpx.Response(404 if voice and voice not in voices else 200, content=b"RIFFwav",
                          headers={"content-language": service_lang})


async def check() -> None:
    global reply, service_lang
    main.http = httpx.AsyncClient(transport=httpx.MockTransport(answer))
    main.llm_text = llm_text
    body = lambda: json.loads(sent[-1].content)
    de = "Das zahlt die CSS nicht für Kinder, Sie zahlen 370 Franken."

    # Bern: its word for "not", its number words, and the voice-only spelling of "Chind"
    reply = "Das zahlt d CSS nid für Ching, Dir zahlet 370 Franke."
    assert await main.to_dialect(de, "be") == "Das zahlt d CSS nid für Ching, Dir zahlet drühundertsibezg Franke."
    assert await main.tts(de, "de", "be")
    assert str(sent[-1].url) == f"{main.TTS_URL}/speak"
    said = {"text": "Das zahlt d CSS nid für chind, Dir zahlet drühundertsibezg Franke.", "dialect": True, "stream": False,
            "numbers": main.dialect.voice_numbers("be")}  # css-tts spells dates, Rappen and % with them
    assert body() == {**said, "voice": "css-be"}, body()  # Bern has its own Bernese voice

    # a css-tts without that voice: asked again without one, so its default voice speaks, as before
    voices.clear(); n = len(sent)
    assert await main.tts(de, "de", "be")
    assert [json.loads(r.content) for r in sent[n:]] == [{**said, "voice": "css-be"}, said]
    voices.add("css-be")

    # other dialects send no voice; Zurich no number table either (css-tts's own words are Zurich's)
    reply = "Das zahlt d CSS nöd für Chind, Sie zahled 370 Franke."
    assert await main.tts(de, "de", "zh") and "voice" not in body() and "numbers" not in body(), body()
    # Basel: its number words, in the voice spelling as the words spell_numbers writes ("sächzäh" -> "sähхzäh")
    reply = "Das zahlt d CSS nid für Chind, Si zahle 370 Franke."
    assert await main.tts(de, "de", "bs") and "voice" not in body(), body()
    assert body()["numbers"]["tens"][:2] == ["zwanzig", "drissig"] and body()["numbers"]["ones"][16] == "sähхzäh", body()

    # a changed number, a lost "not", a rate limit: Standard German instead
    for reply in ("Das zahlt d CSS nid für Chind, Dir zahlet 730 Franke.", "Das zahlt d CSS für Chind, Dir zahlet 370 Franke.", ""):
        assert await main.tts(de, "de", "be")
        assert body() == {"text": de, "dialect": False, "stream": False, "voice": "css-be"}, reply

    # the legal notice needs no model
    assert (await main.to_dialect(main.INTRO_SPOKEN, "be")).startswith("Hey, i bi Cassie, dr KI-Assistänt")
    assert await main.speak(main.INTRO_SPOKEN, "de", "be") and body()["text"].startswith("Hey, i bi Cassie, der KI-Assistänt")  # for_voice: dr -> der

    # English as written: no translation, css-tts writes the numbers out; an old service would say them in German
    assert await main.tts("You pay 370 francs.", "en", "be")
    assert body() == {"text": "You pay 370 francs.", "lang": "en", "stream": False}, body()
    service_lang = ""
    assert await main.tts("You pay 370 francs.", "en", "be") is None

    # Italian as written too: css-tts writes the numbers out in Italian and speaks in its Italian voice
    service_lang = "it"
    assert await main.tts("Lei paga 370 franchi.", "it", "be")
    assert body() == {"text": "Lei paga 370 franchi.", "lang": "it", "stream": False}, body()
    service_lang = ""
    assert await main.tts("Lei paga 370 franchi.", "it", "be") is None

    # French as written too, in the default voice (css-tts drops the Swiss German reference sentence for it)
    service_lang = "fr"
    assert await main.tts("Vous payez 370 francs.", "fr", "be")
    assert body() == {"text": "Vous payez 370 francs.", "lang": "fr", "stream": False}, body()
    service_lang = ""
    assert await main.tts("Vous payez 370 francs.", "fr", "be") is None

    # captions only in a language css-tts does not speak
    sent.clear()
    assert await main.tts("Vus pajais 370 francs.", "rm", "be") is None and not sent

    # the legacy engine learns its dialect from make_engine, sends WAV, and the page names the voice
    assert main.make_engine("legacy", None, "apertus", "vs").dialect == "vs" and main.MIME == "audio/wav"
    c = main.Connection(None)
    c.engine_name, c.dialect = "legacy", "be"
    assert c.ready()["tts"] == "css-tts Qwen3-TTS 1.7B (local, Berndeutsch)", c.ready()["tts"]

    # with another TTS nothing goes to css-tts
    main.TTS = "elevenlabs"
    assert await main.speak("Hallo.", "de", "be") and sent[-1].url.host == "api.elevenlabs.io"
    assert not any(str(r.url).startswith(main.TTS_URL) for r in sent)


asyncio.run(check())
print("css-tts voice path: ok")
