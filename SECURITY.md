# Security review

Review date: 2026-12-30. Scope: the Wyoming server in this repository, its
container build, and the Home Assistant app configuration.

## Finding fixed

**Unauthenticated connection exhaustion (medium).**
`src/server.rs` created one OS thread per accepted TCP connection, but did not
limit the number of connections. A client on the same network could open many
idle connections and consume thread stacks and memory until the service or host
became unavailable. Wyoming has no authentication, so network reachability was
the only prerequisite.

The server now uses an atomic connection counter and a hard limit of eight
concurrent connections. The permit is held by an RAII guard, so it is released
on normal disconnects, errors, and thread panics. Excess sockets are closed
immediately. A unit test covers the limit and permit release.

## Existing controls

- TinyASR source and models are fetched from a fixed full Git commit, not a
  branch. Git checks fetched objects against that revision.
- Runtime model downloads use HTTPS from that same revision and are checked
  with both compressed and unpacked SHA-256 digests from `models.json`.
- Wyoming headers are limited to 64 KiB, extra data to 1 MiB, and payloads to
  4 MiB. Audio duration is limited to 120 seconds.
- Sockets have read and write timeouts. Audio must be 16 kHz, 16-bit, mono.
- The Home Assistant app has no Home Assistant API, Supervisor API, host
  filesystem, device, or privileged access. Its host port is disabled by
  default and discovery uses the private app network.
- The app's option schema rejects unexpected values. The startup script also
  validates values before passing them as literal process arguments; it does
  not evaluate options as shell code.
- Container builds use Cargo's lock file with `--locked`.

## Residual risks and operating guidance

- **Wyoming is not authenticated or encrypted.** Any client that can reach the
  port can request transcription and inspect service information. Keep the
  service on a trusted LAN or the Home Assistant app network. Do not expose it
  to the internet. If a host port is needed, restrict it with a firewall.
- **A valid client can still consume CPU.** The connection cap bounds memory
  and threads, not the total request rate. A reachable client can submit
  repeated maximum-length audio and load the host. Network isolation remains
  necessary.
- **Debug logs can contain private speech text.** Enable debug logging only
  while diagnosing a problem and redact logs before sharing them.
- **Downloaded models are data files, not signed releases.** Pinning and
  SHA-256 verification detect changes from the reviewed revision, but are not a
  substitute for reviewing new model content when updating the pinned
  revision. Changing `TINYASR_REV` therefore requires regenerating all
  digests and reviewing the source diff.
- **The SSE/AVX kernels use upstream unsafe SIMD code.** This review did not
  formally verify those kernels or TinyASR's model parser. The existing frame
  and audio limits reduce exposure to malformed network input.
- **The container runs as root.** This is common for Home Assistant apps that
  write to their private `/data` mount and is constrained by the app sandbox,
  Docker's default capability set, and lack of host mappings. A future hardening
  step is a dedicated unprivileged user with ownership of only the model data
  path.

## Review method

Manual inspection covered Rust argument handling, Wyoming framing, connection
lifecycle, buffer bounds, command execution, file access, Docker build inputs,
model-download integrity, and Home Assistant permissions. `cargo test --locked`
checks the Rust unit tests; the container build and an isolated options-file
startup test are used to check packaging.