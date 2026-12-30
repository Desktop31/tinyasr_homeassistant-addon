# TinyASR for Home Assistant

![TinyASR for Home Assistant: offline speech-to-text on CPU](docs/banner.png)

Offline speech-to-text for Home Assistant: [TinyASR](https://github.com/dkaraush/tinyasr)
served over the [Wyoming](https://github.com/OHF-Voice/wyoming) protocol. It runs
on CPU, including on Home Assistant OS installations.

## Home Assistant OS app

This repository is a Home Assistant app repository. The app exposes its settings
in Home Assistant's native **Configuration** UI: model, language, CPU threads,
beam size, context phrases, and debug logging.

1. In Home Assistant, open **Settings → Apps → App store** (on older versions,
   **Settings → Add-ons → Add-on store**).
2. Open the three-dot menu and choose **Repositories**.
3. Add `https://github.com/jarekmor/TinyASR_HomeAssistant`.
4. Install **TinyASR**, review its **Configuration** tab, and start it.
5. Open **Settings → Devices & services** and add the discovered **Wyoming**
   service. Then select TinyASR as the speech-to-text engine of your Assist
   pipeline.

The default `pl-cs-sk` model is bundled and works offline. If another model is
selected, the app downloads it once from the pinned TinyASR revision and checks
its SHA-256 digest before using it. The app's host port is disabled by default;
Home Assistant connects through its private app network. See the
[app documentation](tinyasr/DOCS.md) for model/language pairing and security
notes.

## Docker Compose

For Home Assistant installations that use a separate Docker host:

    git clone https://github.com/jarekmor/TinyASR_HomeAssistant.git
    cd TinyASR_HomeAssistant
    docker compose up -d --build
    docker compose logs -f

The build downloads TinyASR and the Polish/Czech/Slovak model from a fixed
commit. Recognition works offline afterwards. Add the Wyoming Protocol
integration at the Docker host's IP address and port `10300`.

Wyoming has no password or encryption. The Compose example exposes its port on
the host for a separate Home Assistant machine; only do this on a trusted
network. If Home Assistant uses host networking on the same machine, bind the
published port to `127.0.0.1` in `compose.yaml`.

## Languages and models

The default model supports Polish, Czech, and Slovak. The Home Assistant app
can select any model from the pinned TinyASR model set. For Docker Compose,
set both the build argument and the binary's model path. For English:

```yaml
services:
  tinyasr:
    build:
      context: ./tinyasr
      args:
        BUNDLED_MODEL: en-es-it-pt
    entrypoint:
      - /usr/bin/wyoming-tinyasr
      - --model
      - /models/en-es-it-pt.tzf
      - --vad
      - /models/silero_vad.onnx
    # ...
    command: ["--language", "en", "--phrases", "/phrases.txt"]
```

Replace the Polish entries in `tinyasr/phrases.txt` with suitable names, or
remove them, then run `docker compose up -d --build`.

| Model | Languages |
|---|---|
| `pl-cs-sk` (default) | Polish, Czech, Slovak |
| `en-es-it-pt` | English, Spanish, Italian, Portuguese |
| `fr-de` | French, German |
| `en-ru-uk` | English, Russian, Ukrainian |
| `en-fa` | English, Persian |

The app's model dropdown contains all models from the pinned TinyASR revision.

## Hardware

One image supports 64-bit Intel and AMD CPUs. TinyASR checks the CPU at startup
and uses AVX-512, AVX2, AVX, or SSSE3 code as available. Very old CPUs without
SSSE3 work through a portable implementation, but more slowly. ARM64 systems,
including Raspberry Pi 4/5 and Home Assistant Green, use the same source with
the ARM kernels.

The SSSE3 code is this project's addition in `tinyasr/patches/sse.patch`.

## Settings

For Docker Compose, set options in `command:` in `compose.yaml` and apply them
with `docker compose up -d`. The Home Assistant app exposes equivalent settings
in its Configuration UI.

| option | default | description |
|---|---|---|
| `--language` | the model's first | used when the client names none |
| `--threads` | 4 | CPU threads |
| `--beam` | 4 | 1 is fastest, 4 most accurate |
| `--phrases` | | file with names to favour, one per line |
| `--phrase` | | one context phrase; repeatable |
| `--debug` | off | log what was said |

## Security notes

The service has no Wyoming authentication. Keep it on a trusted private
network and do not forward port `10300` from the internet. The app requests no
Home Assistant API, Supervisor API, host devices, or host filesystem access.

The implementation limits protocol headers, data blocks, payloads, audio
duration, and connection idle time. It also limits simultaneous connections to
eight so a client cannot exhaust memory and threads by opening unlimited
connections. Runtime model downloads are pinned to a Git commit and verified
with SHA-256. See [SECURITY.md](SECURITY.md) for the review findings.

## Development

    cd tinyasr

    # TinyASR at the commit the Dockerfile uses, with our patch
    git clone --filter=blob:none --no-checkout https://github.com/dkaraush/tinyasr.git vendor/tinyasr
    git -C vendor/tinyasr sparse-checkout set src include
    git -C vendor/tinyasr checkout "$(sed -n 's/^ARG TINYASR_REV=//p' Dockerfile)"
    git -C vendor/tinyasr apply ../patches/sse.patch
    cargo test --release

    # end to end, against a running server
    cd ..
    python3 tests/fetch_audio.py testdata
    uv run --no-project --with piper-tts --with numpy tests/make_commands.py testdata/voice/gosia.onnx testdata/commands
    uv run --no-project --with wyoming --with numpy tests/test_server.py 127.0.0.1 10300 testdata --show

    # two versions side by side, on ports 10300 and 10301
    uv run --no-project --with wyoming tests/compare.py 127.0.0.1 10300 10301 testdata

For a new TinyASR revision, review the upstream diff, update `TINYASR_REV` in
`tinyasr/Dockerfile`, and regenerate the pinned model manifest:

    python3 tests/update_models.py

This downloads every model and records its SHA-256 digest. Also update the
`model` list in `tinyasr/config.yaml` if the new revision adds or removes
models. The build stops at `git apply` if the SSSE3 patch no longer applies.

## Licence

GPL-3.0-or-later, as TinyASR and its models. Voice activity detection: Silero
VAD (MIT).