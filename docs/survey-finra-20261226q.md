# FINRA short interest — next period recheck 20261226q

Check time: 2026-12-26T22:34Z (2026-12-26 16:33 CST, America/Mexico_City)
Method: HEAD via `curl -s -o /dev/null -w "%{http_code}" -I`. URL pattern: ONLY the original biweekly path:
`https://cdn.finra.org/equity/otcmarket/biweekly/shrt<YYYYMMDD>.csv`

## Probe results

| settlement | URL | HEAD | Notes |
|---|---|---|---|
| 2026-12-15 (target) | https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261215.csv | 403 Forbidden | unchanged |
| 2026-11-30 (control) | https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261130.csv | 200 OK | unchanged |

## Conclusion
- Settlement 2026-12-15 file is STILL unpublished (403) as of 2026-12-26T22:34Z on the correct `otcmarket/biweekly` path.
- Control 20261130 = 200, confirming probe validity.
- Action: No download attempted. Re-probe next round.
