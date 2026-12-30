# TinyASR

Offline speech-to-text for Home Assistant, powered by TinyASR and the Wyoming
protocol. Audio stays on your Home Assistant host.

The **Configuration** tab provides a model and language selector, CPU and beam
settings, context phrases, and a debug switch. The Polish/Czech/Slovak model is
bundled; other models are downloaded once and verified with SHA-256.

After starting the app, add the discovered Wyoming service under **Settings →
Devices & services** and select TinyASR in your Assist pipeline. No host port or
internet access is needed for the bundled model.