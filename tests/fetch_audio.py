"""Downloads test audio: real Polish recordings (FLEURS, CC BY 4.0) and a Piper voice for synthetic commands."""
import json, sys, urllib.request, concurrent.futures as cf
from pathlib import Path
out = Path(sys.argv[1])
API = "https://datasets-server.huggingface.co/first-rows?dataset=google%2Ffleurs&config=pl_pl&split=validation"
rows = json.load(urllib.request.urlopen(API, timeout=60))["rows"][:40]
VOICE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/pl/pl_PL/gosia/medium/pl_PL-gosia-medium.onnx"
jobs, refs = [], {}
(out / "fleurs").mkdir(parents=True, exist_ok=True)
(out / "voice").mkdir(parents=True, exist_ok=True)
for i, r in enumerate(rows):
    r = r["row"]
    refs[f"{i:02}.wav"] = r["raw_transcription"]
    jobs.append((r["audio"][0]["src"], out / "fleurs" / f"{i:02}.wav"))
jobs += [(VOICE + s, out / "voice" / ("gosia.onnx" + s)) for s in ("", ".json")]
def get(j):
    j[1].write_bytes(urllib.request.urlopen(j[0], timeout=100).read())
with cf.ThreadPoolExecutor(8) as ex:
    list(ex.map(get, jobs))
(out / "fleurs" / "refs.json").write_text(json.dumps(refs, ensure_ascii=False, indent=1))
print(len(refs), "recordings")
