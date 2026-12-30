FROM rust:1.94-slim-bookworm AS build

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src

# TinyASR's source and one bundled model, from a fixed commit.
# Git verifies all fetched objects against this revision.
ARG TINYASR_REV=39021c5372df3d311c9968583c60331e03ab097b
ARG BUNDLED_MODEL=pl-cs-sk
RUN git init -q vendor/tinyasr \
    && cd vendor/tinyasr \
    && git remote add origin https://github.com/dkaraush/tinyasr.git \
    && git sparse-checkout set --no-cone /Cargo.toml /README.md /LICENSE /src/ "/models/$BUNDLED_MODEL.tzf.gz" /models/silero_vad.onnx.gz \
    && git fetch -q --depth 1 --filter=blob:none origin "$TINYASR_REV" \
    && git checkout -q FETCH_HEAD \
    && mkdir /models \
    && gunzip -c "models/$BUNDLED_MODEL.tzf.gz" > "/models/$BUNDLED_MODEL.tzf" \
    && gunzip -c models/silero_vad.onnx.gz > /models/silero_vad.onnx

# The build stops here if a patch no longer fits a newer TINYASR_REV.
COPY patches ./patches
RUN cd vendor/tinyasr && git apply --verbose ../../patches/*.patch

COPY Cargo.toml Cargo.lock ./
COPY src ./src
RUN cargo build --release --locked

FROM ghcr.io/home-assistant/base-debian:trixie

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl gzip jq \
    && rm -rf /var/lib/apt/lists/*

COPY --from=build /src/target/release/wyoming-tinyasr /usr/bin/wyoming-tinyasr
COPY --from=build /models /models
COPY models.json /usr/share/tinyasr/models.json
COPY --chmod=0755 run.sh /usr/local/bin/tinyasr-run

# Less memory retained after several requests at once.
ENV MALLOC_ARENA_MAX=2

EXPOSE 10300
ENTRYPOINT ["/usr/local/bin/tinyasr-run"]