# FINRA short interest — next period recheck 20261226m

Check time: 2026-12-26T10:34Z (2026-12-26 04:34 CST, America/Mexico_City)
Method: HEAD via `curl -s -o /dev/null -w "%{http_code}" -I`. URL pattern: ONLY the original biweekly path:
`https://cdn.finra.org/equity/otcmarket/biweekly/shrt<YYYYMMDD>.csv`
(Note: a first probe this round printed the proxy's "200 Connection Established" CONNECT line; the status codes below are the real origin responses re-probed with -w %{http_code}.)

## Probe results

| settlement | URL | HEAD | Notes |
|---|---|---|---|
| 2026-12-15 (target) | https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261215.csv | 403 Forbidden | unchanged |
| 2026-11-30 (control) | https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261130.csv | 200 OK | unchanged vs prior rounds |

## Conclusion
- Settlement 2026-12-15 file is STILL unpublished (403) as of 2026-12-26T10:34Z on the correct `otcmarket/biweekly` path — same result as rounds 20261225c–l (Christmas-week publication delay remains plausible).
- Control 20261130 = 200, confirming probe validity; the 403 is specific to the 20261215 object.
- Action: No download attempted. Re-probe next round.
