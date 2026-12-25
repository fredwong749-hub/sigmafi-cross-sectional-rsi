# FINRA short interest — next period recheck 20261225d

Check time: 2026-12-25T14:02:06Z (2026-12-25 08:02 CST, America/Mexico_City)
Method: `curl -I` (HEAD) plus GET with `Range: bytes=0-99` for both files.
URL pattern: ONLY the original biweekly path from `data/finra/manifest.jsonl` / `data/finra/README.md`:
`https://cdn.finra.org/equity/otcmarket/biweekly/shrt<YYYYMMDD>.csv`
(The `equity/regsho/monthly/` path was NOT used.)

## Probe results

| settlement | URL | HEAD | GET range 0-99 | Notes |
|---|---|---|---|---|
| 2026-12-15 (target) | https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261215.csv | 403 Forbidden | 403, 111 bytes, XML `AccessDenied` body | Content-Type: application/xml, Server: cloudflare, x-cache: Error from cloudfront |
| 2026-11-30 (control) | https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261130.csv | 200 OK | 206 Partial Content, 100 bytes, pipe-delimited header row returned | last-modified: Mon, 14 Dec 2026 11:00:12 GMT (unchanged vs prior round); etag `d5204553fd9a4bff15af06aaee888662`; x-amz-meta date 11-30-2026, frequency biweekly |

## Conclusion

- Settlement 2026-12-15 file is STILL unpublished (403) as of 2026-12-25T14:02Z on the correct `otcmarket/biweekly` path — same result as round 20261225c (10:34Z).
- Control 20261130 = 200/206 with unchanged last-modified and header content, confirming the probe method and path are valid; the 403 is specific to the 20261215 object, not a path or access problem.
- Action: No download attempted for 20261215 (403). No file added to `data/finra/` or `warehouse/raw/finra/`, no manifest entry created.
- Expected publish: ~7th business day after the 2026-12-15 settlement (README cadence: mid-month settlement publishes roughly the 24th–26th, holiday-dependent — Christmas may push this later). Re-probe next round.
