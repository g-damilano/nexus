# Versioned connection data libraries

This directory is the canonical packaged provider-data tree. Its historical
`nexus/providers` mirror must remain byte-equal. The shared reader and curator
operate on standard OpenVPN files; provider IDs group data, not custom engines.

Current catalogue candidate: `2026.12.06.1`; no distributable collections yet.

- `index.json` binds each provider manifest by SHA256.
- `<provider>/manifest.json` records source, version and every profile hash.
- `<provider>/openvpn/<location>/<endpoint>.ovpn` retains original public bytes.

PIA source: https://github.com/Lars-/PIA-servers,
commit `324467198952a6e9662d5118f789610bfb28e675`.
The private candidate has2803 public profiles across209 locations. It is NOT
included here or approved for distribution. Original headers/attribution are
retained privately. The upstream snapshot contains no license
file; no redistribution clearance or relicensing under Nexus's proprietary
application license is asserted. Resolve release/distribution terms explicitly.

Never add account passwords, auth files, client private keys, installation keys
or machine-specific state. Public CA certificates and public revocation lists
are data, not client credentials. Hash validity is not safety/compatibility or a
working VPN: this initial collection requires compatibility qualification.

Curation creates a fresh collection and never updates an installation. A new
data-library version must identify additions, removals and changed bytes and pass
validation before any separately authorised release. Installers must retain the
last good library; runtime updates must preserve credentials and explicit endpoint
selections and must not interrupt tunnels. Settings-driven multi-provider setup,
one-sample login qualification and download/update orchestration are follow-up
application capabilities, not delivered merely by this data tree.
