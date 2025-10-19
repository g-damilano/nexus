# DNS Resolution Failure Analysis

## Observed Failure Pattern
- Runtime logs show `ClientConnectorDNSError: Cannot connect to host www.google.it:80 ssl:default [Timeout while contacting DNS servers]`, indicating that aiohttp's DNS resolution failed before establishing the outbound HTTP connection.
- The traceback reveals the resolver is `aiohttp.resolver.AsyncResolver`, confirming that asynchronous DNS lookups are in use and are timing out rather than failing due to socket errors or TLS negotiation.

## Existing Resolution/Resiliency Patterns
- `ConnectionExecutor.perform_connection` retries failed attempts through `BaseExecutor.attempt_with_retry`, so transient resolver errors are retried with exponential backoff before surfacing.【F:src/nexus/executors/base_executor.py†L143-L193】
- When a VPN tunnel exposes DNS servers through OpenVPN logs, `_record_dns_servers` persists them on the `_VPNConnection` object. Subsequent HTTP requests preferentially inject those DNS servers into `aiohttp.AsyncResolver`, providing per-endpoint resolver affinity.【F:src/nexus/executors/connection_executor.py†L267-L287】【F:src/nexus/executors/connection_executor.py†L612-L666】
- Operators can preconfigure resolver fallbacks via `ConnectionExecutor.set_fallback_dns_servers`; these are normalised and reused when a connection does not expose DNS data, preventing duplication and enabling fleet-wide overrides.【F:src/nexus/executors/connection_executor.py†L62-L140】【F:src/nexus/executors/connection_executor.py†L270-L281】

## Potential Sources of Mis-structuring
- Resolver selection depends on asynchronous parsing of OpenVPN stdout/stderr. If the tunnel initialisation finishes without emitting `dhcp-option DNS` lines (common with bare-metal configs), `dns_candidates` remains empty and Nexus falls back to system DNS, even when the VPN requires custom resolvers.【F:src/nexus/executors/connection_executor.py†L267-L287】【F:src/nexus/executors/connection_executor.py†L612-L666】
- `_record_dns_servers` updates connection state but never persists across process restarts. Every cold start reverts to system DNS until fresh log lines are parsed, making the service fragile when the upstream resolver is intermittently unreachable.
- The fallback path ties the lifetime of a custom `aiohttp.TCPConnector` to each request. If resolver construction fails, the code logs a warning but silently reverts to the default connector, losing visibility into repeated configuration errors and reintroducing the failing system resolvers.【F:src/nexus/executors/connection_executor.py†L282-L303】

## Unhandled Cases and Fallback Opportunities
- When the system resolver times out (`ClientConnectorDNSError`), Nexus re-raises the exception without attempting a secondary resolution strategy (e.g., retrying with configured fallback resolvers if none were in use, or downgrading to cached IPs). This leaves DNS outages unrecoverable even when alternative resolvers are available.【F:src/nexus/executors/connection_executor.py†L357-L370】
- There is no safeguard for mixed IPv4/IPv6 environments. `_normalise_dns_servers` accepts IPv6 addresses, yet OpenVPN configs that advertise IPv6-only resolvers will still be supplied to clients that perform IPv4-only lookups, causing avoidable timeouts.
- The executor never revalidates stale DNS caches. `aiohttp.TCPConnector` caches DNS for up to 300 seconds, so a transient outage may poison the cache for repeated attempts until expiry; a manual cache invalidation or forced re-resolution path is absent.
- Fallback DNS servers are global. Endpoints with region-specific resolvers cannot override the fleet-wide defaults, so a single misconfigured region either misuses the fallback or fails entirely.

## Suggested Fallback Enhancements
- After a `ClientConnectorDNSError`, automatically retry the request with the configured fallback DNS set (if it was not already used) before propagating the error.
- Cache successfully resolved IPs per upstream host so subsequent requests can bypass DNS temporarily during resolver outages.
- Promote persistent storage (or configuration injection) for VPN-provided DNS servers so they survive process restarts.
- Surface metrics for resolver selection/failures (e.g., count of requests served via fallback vs. VPN-provided DNS) to highlight misconfigurations early.

## Diagnostics Blueprint Refinement

### Warm-up Diagnostic Pipeline
- **DNS validation** now executes immediately after a tunnel is established. The executor enumerates DHCP-provided resolvers, probes them individually, and composes a human-readable summary describing which addresses responded and whether fallbacks were required.
- **Leak detection** reports whether essential tunnel artefacts (interface name, resolver catalogue) are missing. Logs explicitly differentiate successful runs ("passed without leak indicators") from degradations while capturing the contributing indicators.
- **Latency sampling** launches a bounded `ping` probe scoped to the tunnel interface, capturing round-trip statistics, command failures, and a digestible final line from the probe output when errors occur.

### Failure Handling Matrix
- All diagnostics wrap their internal probes in defensive `try`/`except` blocks so unexpected exceptions no longer abort warm-up. Instead, the runtime records structured failure payloads and continues evaluating remaining checks.
- The runtime aggregates DNS/Leak/Latency outcomes into a single summary string (`dns=…; leak=…; latency=…`) so operational logs immediately convey the health of each stage.
- When DNS validation encounters unreachable resolvers, the executor logs per-address errors and, if fallbacks succeed, rebinds the tunnel to the verified set while persisting that decision in the warm-up log entry.
- Latency tests promote actionable context by tracking return codes, durations, and probe output excerpts, allowing operators to distinguish binary absence (`ping` missing) from network-level failures (`timeout`, `host unreachable`).

## Iteration Status
- **Status:** Iteration 4 complete – diagnostics telemetry enriched and guarded with graceful fallbacks.
- **Overall completion:** ~62% of the diagnostic observability roadmap implemented.
