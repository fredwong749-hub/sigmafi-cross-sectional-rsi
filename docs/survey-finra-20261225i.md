# FINRA short interest — next period recheck 20261225i

Check time: 2026-12-26T02:34:07Z–02:34:08Z (2026-12-25 20:34 CST, America/Mexico_City)
Method: `curl -sI` (HEAD). URL pattern: ONLY the original biweekly path:
`https://cdn.finra.org/equity/otcmarket/biweekly/shrt<YYYYMMDD>.csv`

## Probe results

| settlement | URL | HEAD | Notes |
|---|---|---|---|
| 2026-12-15 (target) | https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261215.csv | 403 Forbidden | Content-Type: application/xml |
| 2026-11-30 (control) | https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261130.csv | 200 OK | unchanged vs prior rounds |

## Conclusion
- Settlement 2026-12-15 file is STILL unpublished (403) as of 2026-12-26T02:34Z on the correct `otcmarket/biweekly` path — same result as rounds 20261225c–h.
- Control 20261130 = 200, confirming probe validity; the 403 is specific to the 20261215 object.
- Action: No download attempted. Re-probe next round.
