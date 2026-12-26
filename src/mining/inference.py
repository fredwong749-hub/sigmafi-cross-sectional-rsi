"""P06a arithmetic receipts for T2 §§3, 5.2–5.5.

Only comparable, prealigned weekly *net excess* returns belong in the DSR
and CSCV matrix. IR uses a separate frozen active benchmark. No function
in this module promotes a candidate, authorizes a query or grants a waiver.
"""
from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from math import e, fsum, isfinite, log, sqrt
from numbers import Real

import numpy as np
from scipy.stats import norm, rankdata

from . import calibration as cal
from .journal import digest
from .scoring import weekly as weekly_ic

FORMULA = "T2-P06a-v1"


def _number(x):
    return isinstance(x, Real) and not isinstance(x, bool) and isfinite(x)


def _values(series, *, gaps=False):
    out = []
    for x in series:
        if gaps and x is None:
            out.append(None)
        elif _number(x):
            out.append(float(x))
        else:
            raise cal.IncompleteEvidence("INVALID_SAMPLE")
    return out


def _ids(names):
    if (isinstance(names, str) or not names or any(not isinstance(i, str) or not i.strip()
                                                  for i in names)
            or len(names) != len(set(names))):
        raise cal.IncompleteEvidence("INVALID_IDS")


def _hac(u, lags):
    """Bartlett using the original calendar and a common observed denominator."""
    if type(lags) is not int or lags < 0:
        raise ValueError("INVALID_LAGS")
    n = sum(x is not None for x in u)
    pairs, gamma, weights = [], [], []
    for j in range(lags + 1):
        products = [v * u[i-j] for i, v in enumerate(u)
                    if i >= j and v is not None and u[i-j] is not None]
        pairs.append(len(products))
        gamma.append(fsum(products) / n if n else None)
        weights.append(1 - j / (lags + 1))
    reason = variance = se = None
    if n <= lags + 1:
        reason = "TOO_FEW_WEEKS"
    elif not all(pairs):
        reason = "NO_LAG_PAIRS"
    elif not gamma[0]:
        reason = "ZERO_VARIANCE"
    else:
        variance = gamma[0] + 2 * fsum(weights[j] * gamma[j] for j in range(1, lags+1))
        if not isfinite(variance) or variance <= 0:
            reason = "HAC_VARIANCE"
            variance = None
        else:
            se = sqrt(variance / n)
    return dict(n=n, lags=lags, calendar_weeks=len(u), influence=u, pairs=pairs, gamma=gamma,
                weights=weights, long_variance=variance, se=se, reason=reason)


def nw_receipt(values, lags=4):
    """Weekly IC, explicitly retaining None slots for absent calendar weeks."""
    sample = _values(values, gaps=True)
    if any(x is not None and abs(x) > 1 for x in sample):
        raise ValueError("IC_OUT_OF_RANGE")
    result = weekly_ic(sample, lags)
    centered = [v-result["mean"] if v is not None else None for v in sample]
    return dict(formula=FORMULA, values=sample, **(result | _hac(centered, lags)))


def ir_receipt(active, *, lags=4, k=None):
    """Arithmetic on aligned weekly *active* returns; k=None has no ranking."""
    x = _values(active, gaps=True)
    obs = [v for v in x if v is not None]
    n = len(obs)
    result = dict(formula=FORMULA, active=x, n=n, lags=lags, ir=None, annual_ir=None, se=None,
                  k=k, lcb=None, reason=None)
    if type(lags) is not int or lags < 0:
        raise ValueError("INVALID_LAGS")
    if k is not None and (not _number(k) or k < 0):
        raise ValueError("INVALID_K")
    if k is not None:
        result["k"] = k = float(k)
    if n < 2:
        return dict(result, reason="TOO_FEW_WEEKS")
    mu = fsum(obs)/n
    q = fsum(t*t for t in obs)/n
    # Center first to avoid catastrophic cancellation near a constant series.
    v = fsum((t-mu)**2 for t in obs)/n
    if min(obs) == max(obs) or not isfinite(v) or v <= 0:
        return dict(result, reason="ZERO_VARIANCE")
    cn = sqrt((n-1)/n)
    g = [cn*q/v**1.5, -.5*cn*mu/v**1.5]
    w = [None if t is None else g[0]*(t-mu) + g[1]*(t*t-q) for t in x]
    result.update(mu=mu, q=q, v=v, cn=cn, gradient=g, ir=cn*mu/sqrt(v), **_hac(w, lags))
    result["annual_ir"] = result["ir"]*sqrt(52)
    if result["reason"] is None:
        if k is None:
            result["reason"] = "K_NOT_FIXED"
        else:
            result["lcb"] = cal.lcb(result["ir"], result["se"], k)
    return result


def benchmark_ir(weeks, net, benchmark, *, benchmark_id, expected_digest, lags=4, k=None):
    """Bind the prior pin to the series itself, not merely to its display name.

    weeks contains ordered, contiguous ISO calendar dates. Both mappings must
    explicitly cover every date. Pin with digest([benchmark_id, weeks, values])
    using float values in calendar order.
    """
    from datetime import date, timedelta

    _ids(weeks)
    calendar = [date.fromisoformat(day) for day in weeks]
    if (not isinstance(benchmark_id, str) or not benchmark_id.strip()
            or set(weeks) != set(net) or set(weeks) != set(benchmark)
            or any(b-a != timedelta(days=7) for a, b in zip(calendar, calendar[1:]))):
        raise cal.IncompleteEvidence("MISALIGNED_BENCHMARK")
    b = _values(benchmark[d] for d in weeks)
    if digest([benchmark_id, weeks, b]) != expected_digest:
        raise cal.IncompleteEvidence("BENCHMARK_CHANGED")
    r = _values(net[d] for d in weeks)
    result = ir_receipt([x-y for x, y in zip(r, b)], lags=lags, k=k)
    return dict(result, weeks=list(weeks), net=r, benchmark=b, benchmark_id=benchmark_id,
                benchmark_digest=expected_digest)


def bh_receipt(planned, p_values, *, q=.10, approved=False):
    """A missing p never ranks or reduces m. A missing key fails the protocol."""
    _ids(planned)
    if not _number(q) or not 0 < q < 1:
        raise ValueError("INVALID_Q")
    if not isinstance(p_values, Mapping) or set(p_values)-set(planned):
        raise cal.IncompleteEvidence("FAMILY_MISMATCH")
    if any(p is not None and (not _number(p) or not 0 <= p <= 1) for p in p_values.values()):
        raise cal.IncompleteEvidence("INVALID_P")
    m = len(planned)
    missing = [i for i in planned if p_values.get(i) is None]
    order = sorted((i for i in planned if p_values.get(i) is not None),
                   key=lambda i: (p_values[i], i))
    rows = [dict(id=i, rank=j, p=float(p_values[i]), threshold=j*q/m,
                 meets=Decimal(str(p_values[i])) * m <= j * Decimal(str(q)))
            for j, i in enumerate(order, 1)]
    k = max((r["rank"] for r in rows if r["meets"]), default=0)
    reason = ("FAMILY_MISMATCH" if set(p_values) != set(planned)
              else "EXPLORATORY" if approved is not True else None)
    return dict(formula=FORMULA, planned=list(planned), q=float(q), m=m, k=k, rows=rows,
                missing=missing, selected=order[:k], eligible=[] if reason else order[:k],
                reason=reason)


def _coefficient(n):
    return float((1 - np.euler_gamma) * norm.isf(1/n)
                 + np.euler_gamma * norm.isf(1/(e*n)))


def dsr_point(*, n, sharpe, g3, g4, cross_sd, effective, columns):
    """Formula check. This alone does not attest to a complete matrix."""
    if (type(n) is not int or n < 4 or type(columns) is not int or columns < 2
            or not all(map(_number, (sharpe, g3, g4, cross_sd, effective)))
            or not 1 < effective <= columns or cross_sd <= 0 or g4 < 1):
        raise cal.IncompleteEvidence("INVALID_DSR_INPUT")
    sharpe, g3, g4, cross_sd, effective = map(float, (sharpe, g3, g4, cross_sd, effective))
    a = _coefficient(effective)
    s0 = cross_sd * a
    variance = 1 - g3*sharpe + (g4-1)*sharpe**2/4
    if a <= 0 or variance <= 0 or not all(map(isfinite, (a, s0, variance))):
        raise cal.IncompleteEvidence("INVALID_DSR_VARIANCE")
    z = (sharpe-s0)*sqrt((n-1)/variance)
    if not isfinite(z):
        raise cal.IncompleteEvidence("INVALID_DSR_Z")
    return dict(formula=FORMULA, n=n, columns=columns, sharpe=sharpe, g3=g3, g4=g4,
                cross_sd=cross_sd, effective=effective, a=a, s0=s0, variance=variance,
                z=z, dsr=float(norm.cdf(z)))


def _aligned(ids, weekly, n):
    if (not isinstance(weekly, Mapping) or set(weekly) != set(ids) or len(ids) < 2
            or type(n) is not int or n < 4):
        raise cal.IncompleteEvidence("INCOMPLETE_MATRIX")
    cols = [_values(weekly[i]) for i in ids]
    if any(len(x) != n for x in cols):
        raise cal.IncompleteEvidence("MISSING_WEEKS")
    return np.column_stack(cols)


def _sharpes(x):
    if len(x) < 2 or np.any(np.ptp(x, axis=0) == 0):
        raise cal.IncompleteEvidence("CONSTANT_OR_SHORT_COLUMN")
    values = x.mean(axis=0)/x.std(axis=0, ddof=1)
    if not np.isfinite(values).all():
        raise cal.IncompleteEvidence("INVALID_SHARPE")
    return values


def effective_receipt(ids, replays, *, n_weeks):
    """Match mean standardized maxima from independent calibration worlds.

    A replay is a complete id-to-weekly-series mapping. The caller is
    responsible for verifying policy identity and replay independence.
    """
    _ids(ids)
    m = len(ids)
    maxima, versions = [], []
    for replay in replays:
        x = _aligned(ids, replay, n_weeks)
        s = _sharpes(x)
        sd = float(s.std(ddof=1))
        if not isfinite(sd) or not sd:
            raise cal.IncompleteEvidence("ZERO_CROSS_SD")
        maxima.append(float((s.max()-s.mean())/sd))
        versions.append(digest([list(ids), x.tolist()]))
    if not maxima:
        raise cal.IncompleteEvidence("NO_REPLAYS")
    b = fsum(maxima)/len(maxima)
    lo, hi = 2., float(m)
    if lo == hi or not _coefficient(lo) <= b <= _coefficient(hi):
        raise cal.IncompleteEvidence("EFFECTIVE_NOT_BRACKETED")
    while hi-lo >= 1e-8:
        mid = (lo+hi)/2
        if _coefficient(mid) < b:
            lo = mid
        else:
            hi = mid
    return dict(formula=FORMULA, ids=list(ids), columns=m, n_weeks=n_weeks,
                maxima=maxima, matrix_digests=versions, b=b, bracket=[lo, hi],
                effective=(lo+hi)/2)


def overlap_mask(intervals, *, embargo):
    """Construct directional protection using half-open integer time spans.

    All endpoints and the symmetric extra embargo share a pre-agreed unit.
    Pass rows in the same weekly order as the matrix.
    """
    if (type(embargo) is not int or embargo < 0 or not intervals
            or any(type(a) is not int or type(b) is not int or a >= b for a, b in intervals)
            or any(a[0] >= b[0] for a, b in zip(intervals, intervals[1:]))):
        raise ValueError("INVALID_INTERVALS")
    return [[a < d+embargo and c-embargo < b for c, d in intervals] for a, b in intervals]


def _pbo_details(ids, matrix, x, blocks, overlaps):
    n, m = x.shape
    mask = np.asarray(overlaps)
    if (mask.shape != (n, n) or mask.dtype != np.bool_ or not np.diag(mask).all()):
        raise cal.IncompleteEvidence("INVALID_PROTECTION")
    value, splits = cal.pbo(ids, matrix, n_weeks=n, blocks=blocks, overlaps=mask)
    active = set(range(n % blocks, n))
    rows = []
    for s in splits:
        a = _sharpes(x[list(s.train)])
        b = _sharpes(x[list(s.test)])
        r = rankdata(b, method="average")
        rows.append(dict(train=list(s.train), test=list(s.test),
                         purged=sorted(active.difference(s.test, s.train)), winner=s.winner,
                         train_scores=dict(zip(ids, a.tolist())), test_scores=dict(zip(ids, b.tolist())),
                         ranks=dict(zip(ids, r.tolist())), relative_rank=s.relative_rank,
                         logit=log(s.relative_rank/(1-s.relative_rank))))
    return dict(pbo=value, splits=rows, trim=list(range(n % blocks)), blocks=blocks,
                overlaps=mask.tolist(), uniform_baseline=((m+1)//2)/m)


def _dsr_details(ids, x, effective):
    n, m = x.shape
    s = _sharpes(x)
    scale = float(s.std(ddof=1))
    centered = x - x.mean(axis=0)
    m2, m3, m4 = [(centered**p).mean(axis=0) for p in (2, 3, 4)]
    if not all(np.isfinite(z).all() for z in (m2, m3, m4)) or np.any(m2 <= 0):
        raise cal.IncompleteEvidence("INVALID_DSR_MOMENTS")
    # Cauchy gives fourth standardized moment >= 1. Symmetric two-point
    # fixtures can round one ULP below one when scaling dollars to returns.
    results = {}
    for j, key in enumerate(ids):
        point = dsr_point(n=n, columns=m, sharpe=float(s[j]), cross_sd=scale,
                          g3=float(m3[j]/m2[j]**1.5), g4=max(1., float(m4[j]/m2[j]**2)),
                          effective=effective)
        point.update(mean=float(x[:, j].mean()), m2=float(m2[j]),
                     m3=float(m3[j]), m4=float(m4[j]))
        results[key] = point
    return results


def batch_receipt(ids, weekly, *, n_weeks, blocks, overlaps,
                  effective=None, null_replays=None, approved=False):
    """DSR and static CSCV on the same frozen weekly net excess return matrix.

    Each key identifies one pre-registered strategy, not a ledger event.
    The caller attests that calendar alignment, endpoints and dependency
    calibration were independently frozen when setting approved=True.
    Supply either a predeclared effective count or calibration worlds,
    never both. Failed estimation never substitutes the M-column reference.
    """
    report = dict(formula=FORMULA, dsr=None, pbo=None, effective=None, reasons=[],
                  eligible=False, endpoint="fixed_matrix", n=n_weeks, ids=list(ids))
    try:
        _ids(ids)
        x = _aligned(ids, weekly, n_weeks)
    except (TypeError, ValueError, OverflowError) as exc:
        report["reasons"].append("MATRIX:" + str(exc))
        return report
    matrix = {name: x[:, j].tolist() for j, name in enumerate(ids)}
    report["weekly"] = matrix
    report["matrix_digest"] = digest(matrix)
    try:
        report.update(_pbo_details(ids, matrix, x, blocks, overlaps))
    except (TypeError, ValueError, OverflowError) as exc:
        report["reasons"].append("PBO:" + str(exc))
    try:
        report["reference_m"] = _dsr_details(ids, x, len(ids))
        if null_replays is not None:
            if effective is not None:
                raise cal.IncompleteEvidence("TWO_EFFECTIVE_METHODS")
            report["calibration"] = effective_receipt(ids, null_replays, n_weeks=n_weeks)
            effective = report["calibration"]["effective"]
        if not _number(effective):
            raise cal.IncompleteEvidence("MISSING_EFFECTIVE")
        detail = _dsr_details(ids, x, float(effective))
        report.update(dsr_inputs=detail, effective=float(effective),
                      dsr={i: p["dsr"] for i, p in detail.items()})
    except (TypeError, ValueError, OverflowError) as exc:
        report["reasons"].append("DSR:" + str(exc))
    if approved is not True:
        report["reasons"].append("UNAPPROVED_PROTOCOL")
    report["eligible"] = not report["reasons"]
    return report
