# TinyASR

TinyASR provides offline speech-to-text for Home Assistant through the Wyoming protocol.
The default speech model is bundled in the app image. Audio is processed on the
Home Assistant host; no audio is sent to a cloud service.

## Configuration

The app's **Configuration** tab provides all runtime options.

- **Speech model:** the default `pl-cs-sk` model is bundled. Selecting another
  model downloads it once to the app's private data directory. Downloads use
  HTTPS from the pinned upstream revision in `models.json` and are checked
  against SHA-256 digests before use. Internet access is required for the first
  start with a new model. Removing the model from the app data makes the app
  download it again.
- **Recognition language:** select a language code contained in the model name.
  For example, `en-es-it-pt` accepts `en`, `es`, `it`, and `pt`. A model rejects
  languages it does not contain.
- **CPU threads:** increase for faster recognition on a host with spare CPU
  capacity. The default is 4.
- **Beam size:** 1 is fastest; 4 is the default and more accurate on difficult
  audio. Higher values use more CPU.
- **Context phrases:** add device, room, or scene names that TinyASR mishears.
  Keep this list short and specific.
- **Debug logging:** logs connection diagnostics and recognized requests.
  Disable it during normal use.

## Home Assistant setup

1. Start the app.
2. Open **Settings → Devices & services**. Home Assistant should offer a
   discovered **Wyoming** service for TinyASR. If it does not, add the Wyoming
   integration manually and use the app's internal hostname on port `10300`.
3. Select the TinyASR speech-to-text service in your Assist pipeline.
4. Speak to a configured Assist satellite or test the pipeline in Home
   Assistant.

## Networking and security

Wyoming does not provide authentication or encryption. The app leaves its host
port disabled by default; Home Assistant connects over the private app network.
Only set a host port under **Network** if an external Wyoming client needs it,
and never forward port `10300` to the internet. When exposing a host port, bind
or firewall it to the trusted client network.

The app has no Home Assistant API, Supervisor API, host filesystem, or hardware
access. It accepts at most eight simultaneous connections and limits request
sizes and audio duration. Transcription debug logs can contain private speech
text, so avoid sharing them publicly.

## Offline operation

After a selected non-default model has been downloaded and verified, recognition
works without internet access. App installation and the first download of a
non-default model require access to GitHub.