# FINRA short interest — next period recheck 20261225h

Check time: 2026-12-26T00:34:02Z–00:34:05Z (2026-12-25 18:34 CST, America/Mexico_City)
Method: `curl -sI` (HEAD), copied exactly from survey-finra-20261225g.md.
URL pattern: ONLY the original biweekly path:
`https://cdn.finra.org/equity/otcmarket/biweekly/shrt<YYYYMMDD>.csv`

## Probe results

| settlement | URL | HEAD | Notes |
|---|---|---|---|
| 2026-12-15 (target) | https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261215.csv | 403 Forbidden | Content-Type: application/xml, Server: cloudflare, x-cache: Error from cloudfront |
| 2026-11-30 (control) | https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261130.csv | 200 OK | last-modified: Mon, 14 Dec 2026 11:00:12 GMT (unchanged); etag `d5204553fd9a4bff15af06aaee888662`; Content-Length: 2744549; x-amz-meta date 11-30-2026, frequency biweekly |

## Conclusion

- Settlement 2026-12-15 file is STILL unpublished (403) as of 2026-12-26T00:34Z on the correct `otcmarket/biweekly` path — same result as rounds 20261225c–g.
- Control 20261130 = 200 with unchanged last-modified, etag and Content-Length, confirming the probe method and path are valid; the 403 is specific to the 20261215 object.
- Action: No download attempted for 20261215 (403). No file added to warehouse, no manifest entry created. Re-probe next round.
