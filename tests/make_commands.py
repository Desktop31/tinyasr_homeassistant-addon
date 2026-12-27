"""Speaks Polish smart-home commands with Piper: 16 kHz mono WAV, 0.3 s of silence before and 0.8 s after."""
import json, sys, wave
from pathlib import Path
import numpy as np
from piper import PiperVoice
COMMANDS = ["Włącz światło w salonie.", "Wyłącz światło w kuchni.", "Zgaś wszystkie światła.", "Otwórz rolety w sypialni.",
    "Zamknij bramę garażową.", "Ustaw temperaturę na dwadzieścia dwa stopnie.", "Ustaw jasność w salonie na pięćdziesiąt procent.",
    "Jaka jest temperatura w łazience?", "Która jest godzina?", "Ustaw minutnik na dziesięć minut.", "Dodaj mleko do listy zakupów.",
    "Włącz odkurzacz.", "Jaka będzie jutro pogoda?", "Stop.", "Tak.", "Włącz telewizor."]
voice, out = PiperVoice.load(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
refs = {}
for i, text in enumerate(COMMANDS):
    chunks = list(voice.synthesize(text))
    x = np.concatenate([c.audio_float_array for c in chunks])
    sr = chunks[0].sample_rate
    n = int(len(x) * 16000 / sr)
    x = np.interp(np.arange(n) * sr / 16000, np.arange(len(x)), np.convolve(x, np.ones(2) / 2, "same"))
    x = np.concatenate([np.zeros(4800), x * 0.8, np.zeros(12800)])
    with wave.open(str(out / f"{i:02}.wav"), "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", ""))
        w.writeframes((x.clip(-1, 1) * 32767).astype("<i2").tobytes())
    refs[f"{i:02}.wav"] = text
(out / "refs.json").write_text(json.dumps(refs, ensure_ascii=False, indent=1))
print(len(refs), "commands")
