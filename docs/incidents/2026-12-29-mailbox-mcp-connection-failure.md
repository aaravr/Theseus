# Operational incident: the theseus-worker MCP connection fails at session start

**Date:** 2026-12-29.

**Status:** open, with a workaround in place. Recorded on Z0's instruction (`docs/reviews/009e-approval-z0.md`, § security remediation, item 4).

## What happened

- **The connection failed.** In the operator's Claude Code sessions, the configured `theseus-worker` MCP server, an HTTP endpoint at `127.0.0.1:8766/mcp`, did not connect at session start. The client reported `ECONNREFUSED`, so the session had no `theseus-worker` tools.
  - This was observed in this session, including after its context was resumed.
  - It is consistent with the earlier sessions that adopted the fallback client.
- **The fallback client worked.** Mailbox posts went through `~/theseus-session-tools/mcp_worker.py publish_progress <json-file>`, which calls the same endpoint directly. Every post this session succeeded (mailbox events 82–88 and later).
- **The endpoint is reachable now.** When this record was written, a listener was present on `127.0.0.1:8766`, and fallback posts to it succeed.
  - The failure therefore seems to happen when the session's MCP client connects at startup, not to be a permanent loss of the endpoint.
  - One possible cause is that the worker was not yet listening when the session started. This is **not established**.

## Impact

- No mailbox message is known to have been lost: each post through the fallback client returned an event id.
- The session cannot use the MCP tools' own typed interface, so posts are sent as JSON files that are written out and kept for audit.
- No governance, review or evidence step depended on the MCP tools.

## Response, and what was deliberately not done

- The authorised fallback client continues to be used.
- Per Z0, the following were **not** done:
  - restarting the worker;
  - changing the MCP client or server configuration;
  - reactivating legacy automation.
- Only read-only diagnosis was performed:
  - the configured URL and transport type were read, with header values redacted and never printed;
  - the listening sockets were listed.

## Open questions, for a separately authorised investigation

- Is the worker started before Claude Code sessions, and is there a readiness dependency between them?
- Does the session-start failure recur when the worker is known to be listening?
- Would a session-time reconnect, without any configuration change, be enough?
