# Evidence index — current native candidate + installed replay (2026-12-13)

Sanitized transcription of the private receipt workspace
(`C:\Users\giaco\AppData\Local\Temp\opencode\nexus-a97-native-20261213`,
preserved unchanged). Host-specific paths are redacted to
`<private-workspace>`; no raw logs, keys or credential material are copied
here. See `../../current-native-installed-replay-20261213.md` for the full
record and limitations.

| File | Contents |
|---|---|
| `replay-output.json` | Verbatim replay outcome metrics (PASS_NATIVE_DEB_PAYLOAD_AND_INSTALLED_CURRENT_MANAGEMENT) |
| `wheel-verification.json` | Wheel verification summary: 108/108 byte-exact members, RECORD clean, metadata, console scripts, proof SHA (paths redacted) |
| `candidate-verification.json` | Candidate `.deb` structural verification: 37 checks, all PASS (paths redacted) |
| `container-security.json` | Sanitized `docker inspect` security/isolation summary of the replay container |

Reminder: the replay script is committed at source commit
`a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb`; the receipt and these files are
**not committed**. The proof is self-reported custody, not attestation. The
replay is a Docker Debian 12 bookworm payload install only — no systemd host
install, no upgrade qualification, no deployment; live target 192.168.1.16
unchanged and not probed.