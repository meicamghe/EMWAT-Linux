# EMWAT Linux bridge service diagnostics

The `emwat-linux-bridge-check` command is a read-only local transport probe. It distinguishes a stopped/unreachable bridge from a bridge whose HTTP transport responds but whose Almas integration is not yet complete.

## Usage

After installing the Python package in the target Linux environment:

```sh
emwat-linux-bridge-check
emwat-linux-bridge-check --host 127.0.0.1 --port 1984 --timeout 3
```

The command checks two captured transport behaviors:

- `GET /healthz` must return HTTP 200 and exactly `{"status":"ok"}`.
- `GET /?heartbeat` must return HTTP 200 and exactly `TickTack`, matching the observed Windows Agent heartbeat response.

Exit status is zero only when both checks pass. JSON output explicitly labels this as `transport_only` and lists unverified integration layers.

## Interpretation

| Result | Meaning |
| --- | --- |
| Both checks pass | Local HTTP transport is reachable and answers both probes |
| Only heartbeat passes | Agent heartbeat route is alive; health route is inconsistent |
| Only health passes | Generic server health works; captured Agent heartbeat is not ready |
| Neither passes | Service is stopped, unreachable, bound elsewhere, or not speaking this protocol |

A successful result does **not** prove that the Almas `init` Referer/origin handshake works, that an XML method is registered, that LibreOffice UNO can open the supplied document, or that the close-time response is accepted and persisted by Almas.

## Security and scope

The command only permits loopback host names and makes GET requests. It does not send document data, credentials, or user content. It does not start, restart, or modify the service. The bridge must still be configured with the actual Almas parent origin and browser XHR origin; do not weaken origin checks to make a probe pass.

## Remaining service integration work

A production launcher still needs a verified configuration source for the Almas origins and a verified `EditWordDocument` cancellation/error response policy. The application composition root intentionally requires these inputs; this diagnostic command does not invent them or fabricate success responses.