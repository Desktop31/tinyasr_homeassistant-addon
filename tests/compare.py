"""Speed and text of two running servers side by side, on the same short commands.

usage: compare.py HOST PORT_A PORT_B TESTDATA_DIR
"""
import asyncio, sys, time, wave
from pathlib import Path
from wyoming.asr import Transcribe, Transcript
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncTcpClient

HOST, PORTS, DATA = sys.argv[1], [int(p) for p in sys.argv[2:4]], Path(sys.argv[4])


async def ask(port, pcm):
    """(text, seconds from the end of the audio to the answer)"""
    async with AsyncTcpClient(HOST, port) as c:
        await c.write_event(Transcribe(language="pl").event())
        await c.write_event(AudioStart(rate=16000, width=2, channels=1).event())
        await c.write_event(AudioChunk(rate=16000, width=2, channels=1, audio=pcm).event())
        await c.write_event(AudioStop().event())
        t = time.monotonic()
        ev = await asyncio.wait_for(c.read_event(), 30)
        assert ev and Transcript.is_type(ev.type), ev
        return Transcript.from_event(ev).text, time.monotonic() - t


async def main():
    total, audio, same, files = [0.0, 0.0], 0.0, 0, sorted((DATA / "commands").glob("*.wav"))
    assert files, "no recordings: see Development in README.md"
    for f in files:
        with wave.open(str(f)) as w:
            pcm = w.readframes(w.getnframes())
        audio += len(pcm) / 32000
        (a, ta), (b, tb) = [await ask(p, pcm) for p in PORTS]
        total[0], total[1], same = total[0] + ta, total[1] + tb, same + (a == b)
        print(f"{1000 * ta:6.0f} ms {1000 * tb:6.0f} ms  {a}" + ("" if a == b else f"\n{'':20} {b}"))
    for p, t in zip(PORTS, total):
        print(f"port {p}: {1000 * t / len(files):.0f} ms per command, {1000 * t / audio:.0f} ms per second of audio")
    print(f"port {PORTS[1]} is {total[0] / total[1]:.1f} times as fast as port {PORTS[0]}; same text in {same} of {len(files)}")

asyncio.run(main())
