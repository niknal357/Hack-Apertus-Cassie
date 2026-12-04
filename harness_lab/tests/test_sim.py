import asyncio

from css_contract import Say
from harness_lab.downstream import Player
from harness_lab.stt_sim import SttProfile, load_replay, simulate

TEXT = "Meine Franchise beträgt 300 Franken und die Rechnung 1000 Franken. Wie viel zahle ich?"


def test_stt_stream_shape():
    u = simulate(TEXT, turn_id=1, profile=SttProfile("clean"), rate_wps=2.5)
    evs = [t.event for t in u.events]
    assert evs[-1].kind == "final" and evs[-1].text == TEXT and evs[-1].endpoint_ms > 400
    assert all(e.kind != "final" for e in evs[:-1])
    assert [e.seq for e in evs] == sorted({e.seq for e in evs})
    times = [t.at_ms for t in u.events]
    assert times == sorted(times)
    # speaking rate roughly as requested (words / s)
    assert 1.8 < len(TEXT.split()) / (u.speech_ms / 1000) < 3.4
    # stable prefixes only grow and every partial extends the last stable text
    last_stable = ""
    for e in evs:
        if e.kind == "stable":
            assert e.text.startswith(last_stable)
            last_stable = e.text
        elif e.kind == "partial":
            assert e.text.startswith(last_stable)


def test_stt_revisions_happen_and_are_fixed():
    revised = 0
    for seed in range(20):
        u = simulate(TEXT, turn_id=1, profile=SttProfile("clean", tail_revision_p=0.9), seed=seed)
        partials = [t.event.text for t in u.events if t.event.kind == "partial"]
        revised += any(not partials[i + 1].startswith(partials[i]) for i in range(len(partials) - 1))
        assert u.events[-1].event.text == TEXT
    assert revised > 5


def test_scripted_and_critical_errors():
    u = simulate(TEXT, turn_id=1, profile=SttProfile("whisper_ch", errors=[{"from": "300 Franken", "to": "3,5 Franken"}]))
    assert "3,5 Franken" in u.recognised
    no_crit = [simulate("Ich habe die Franchise erreicht", turn_id=1, seed=s).recognised for s in range(30)]
    assert all("erreicht" in r for r in no_crit)  # critical flips are off unless asked for
    crit = [simulate("Ich habe die Franchise erreicht", turn_id=1, seed=s,
                     profile=SttProfile("whisper_ch", critical=True)).recognised for s in range(30)]
    assert any("recht" in r and "erreicht" not in r for r in crit)


def test_number_words_and_replay():
    u = simulate(TEXT, turn_id=1, profile=SttProfile("clean", numbers="words"))
    assert "dreihundert" in u.recognised and "tausend" in u.recognised
    text, audio_s = load_replay("whisper-turbo:02")
    assert "3,5 Franken" in text and audio_s > 10
    u = simulate("(clip)", turn_id=1, profile=SttProfile(replay="whisper-turbo:02"))
    assert u.recognised == text and abs(u.speech_ms / 1000 - audio_s) < audio_s * 0.4


def _player(speed=200.0):
    fed, log = [], []

    async def feed(ev):
        fed.append(ev)
    t0 = [0]

    def now():
        import time
        return int(time.monotonic() * 1000) - t0[0]
    p = Player(feed=feed, log=lambda *a, **k: log.append((a, k)), now_ms=now, speed=speed)
    return p, fed, log


def test_player_plays_and_reports_heard_text():
    async def go():
        p, fed, log = _player()
        task = asyncio.create_task(p.run())
        p.enqueue(Say(1, 1, "Sie bezahlen 370 Franken.", numbers=("370",)))
        p.enqueue(Say(1, 2, "Die Versicherung übernimmt 630 Franken.", numbers=("630",), last=True))
        await asyncio.wait_for(p.wait_idle(), 5)
        await asyncio.sleep(0.05)
        await asyncio.wait_for(p.wait_idle(), 5)
        p.close()
        task.cancel()
        kinds = [(e.say_seq, e.kind) for e in fed]
        assert (1, "started") in kinds and (1, "finished") in kinds and (2, "finished") in kinds
        assert [e for e in fed if e.kind == "finished"][0].heard_text == "Sie bezahlen 370 Franken."
    asyncio.run(go())


def test_player_barge_in_holds_queue_and_flags_stale():
    async def go():
        p, fed, log = _player(speed=20)
        task = asyncio.create_task(p.run())
        p.enqueue(Say(1, 1, "Von der Rechnung über 1000 Franken bezahlen Sie zuerst 300 Franken Franchise."))
        p.enqueue(Say(1, 2, "Dazu kommen 70 Franken Selbstbehalt."))
        await asyncio.sleep(0.08)
        assert p.interrupt() == 1
        await asyncio.sleep(0.05)
        cut = [e for e in fed if e.kind == "interrupted"]
        assert cut and cut[0].say_seq == 1 and cut[0].heard_text and len(cut[0].heard_text) < 70
        assert not any(e.say_seq == 2 and e.kind == "started" for e in fed)  # held while the caller speaks
        p.resume()  # harness did not cancel -> stale sentence plays
        await asyncio.wait_for(p.wait_idle(), 5)
        assert any(k.get("stale") for a, k in log if a[1] == "started")
        p.close()
        task.cancel()
    asyncio.run(go())


def test_player_cancel_drops_queued():
    async def go():
        p, fed, log = _player(speed=20)
        task = asyncio.create_task(p.run())
        for i in range(1, 4):
            p.enqueue(Say(1, i, f"Satz Nummer {i} mit einigen Wörtern."))
        await asyncio.sleep(0.03)
        p.cancel(1, 2)
        await asyncio.wait_for(p.wait_idle(), 5)
        started = [e.say_seq for e in fed if e.kind == "started"]
        assert started == [1]
        p.close()
        task.cancel()
    asyncio.run(go())
