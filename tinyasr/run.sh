#!/usr/bin/env bash
set -euo pipefail

readonly OPTIONS_FILE=/data/options.json
readonly MODEL_DIR=/data/models
readonly MANIFEST=/usr/share/tinyasr/models.json
readonly VAD=/models/silero_vad.onnx

model=pl-cs-sk
language=pl
threads=4
beam=4
debug_logging=false
phrases=()

if [[ -r "$OPTIONS_FILE" ]]; then
    jq -e 'type == "object"' "$OPTIONS_FILE" >/dev/null
    model="$(jq -er '.model // "pl-cs-sk"' "$OPTIONS_FILE")"
    language="$(jq -er '.language // "pl"' "$OPTIONS_FILE")"
    threads="$(jq -er '.threads // 4' "$OPTIONS_FILE")"
    beam="$(jq -er '.beam // 4' "$OPTIONS_FILE")"
    debug_logging="$(jq -r '.debug_logging // false' "$OPTIONS_FILE")"
    mapfile -d '' -t phrases < <(jq -j '.phrases // [] | .[] | select(type == "string") | . + "\u0000"' "$OPTIONS_FILE")
fi

if [[ ! "$model" =~ ^[a-z0-9-]+$ ]]; then
    echo "Invalid model name" >&2
    exit 1
fi
if [[ ! "$language" =~ ^[a-z]{2,3}$ ]]; then
    echo "Invalid language code" >&2
    exit 1
fi
if [[ ! "$threads" =~ ^[0-9]+$ ]] || ((threads < 1 || threads > 32)); then
    echo "Threads must be between 1 and 32" >&2
    exit 1
fi
if [[ ! "$beam" =~ ^[0-9]+$ ]] || ((beam < 1 || beam > 16)); then
    echo "Beam must be between 1 and 16" >&2
    exit 1
fi
case "$debug_logging" in
    true | false) ;;
    *) echo "debug_logging must be true or false" >&2; exit 1 ;;
esac

model_path="/models/$model.tzf"
if [[ ! -f "$model_path" ]]; then
    revision="$(jq -er '.revision' "$MANIFEST")"
    expected_archive="$(jq -er --arg model "$model" '.models[$model].archive_sha256 // empty' "$MANIFEST")"
    expected_model="$(jq -er --arg model "$model" '.models[$model].sha256 // empty' "$MANIFEST")"
    if [[ ! "$revision" =~ ^[0-9a-f]{40}$ ]] \
        || [[ ! "$expected_archive" =~ ^[0-9a-f]{64}$ ]] \
        || [[ ! "$expected_model" =~ ^[0-9a-f]{64}$ ]]; then
        echo "Model '$model' is not in the verified model manifest" >&2
        exit 1
    fi

    mkdir -p "$MODEL_DIR"
    model_path="$MODEL_DIR/$model.tzf"
    if [[ -f "$model_path" ]]; then
        actual_model="$(sha256sum "$model_path" | cut -d' ' -f1)"
        if [[ "$actual_model" != "$expected_model" ]]; then
            echo "Cached model failed its integrity check; downloading it again" >&2
            rm -f "$model_path"
        fi
    fi

    if [[ ! -f "$model_path" ]]; then
        archive_tmp="$MODEL_DIR/.$model.tzf.gz.tmp"
        model_tmp="$MODEL_DIR/.$model.tzf.tmp"
        trap 'rm -f "${archive_tmp:-}" "${model_tmp:-}"' EXIT

        echo "Downloading TinyASR model '$model' (this happens once)"
        curl --fail --location --silent --show-error \
            --retry 3 --connect-timeout 15 --max-time 300 --max-filesize 67108864 \
            --proto '=https' --tlsv1.2 \
            "https://raw.githubusercontent.com/dkaraush/tinyasr/$revision/models/$model.tzf.gz" \
            --output "$archive_tmp"
        if ! printf '%s  %s\n' "$expected_archive" "$archive_tmp" | sha256sum --check --status; then
            echo "Downloaded model archive failed its integrity check" >&2
            exit 1
        fi

        gzip -dc < "$archive_tmp" > "$model_tmp"
        if ! printf '%s  %s\n' "$expected_model" "$model_tmp" | sha256sum --check --status; then
            echo "Unpacked model failed its integrity check" >&2
            exit 1
        fi
        mv -f "$model_tmp" "$model_path"
        rm -f "$archive_tmp"
        trap - EXIT
    fi
fi

args=(
    /usr/bin/wyoming-tinyasr
    --model "$model_path"
    --vad "$VAD"
    --listen 0.0.0.0:10300
    --threads "$threads"
    --beam "$beam"
    --language "$language"
)
for phrase in "${phrases[@]}"; do
    args+=(--phrase "$phrase")
done
if [[ "$debug_logging" == true ]]; then
    args+=(--debug)
fi

exec "${args[@]}"