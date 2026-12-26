"""P10a normalized package, synthetic data only. No network or provider access."""
from datetime import datetime, UTC, timedelta
import json

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from data.bt_daily_sync.config import as_of_for
from data.bt_daily_sync.manifest import build_entry, build_manifest, sha256_file
from mining.intake import main, scan

DAY = "2025-07-11"
AT = datetime(2025, 7, 11, 20, tzinfo=UTC)
OPEN = datetime(2025, 7, 14, 13, 30, tzinfo=UTC)
STAGES = ("upstream", "warehouse", "received")


def ref(root, path):
    return {"file": path.relative_to(root).as_posix(), "sha256": sha256_file(path)}


def write_json(root, path, obj):
    path.write_text(json.dumps(obj, sort_keys=True))
    return ref(root, path)


def parquet(root, name, rows):
    path = root / name
    pq.write_table(pa.Table.from_pylist(rows), path)
    return ref(root, path)


def week(root, at=AT, mutate=None):
    # Real adapters must construct membership independently of outcome coverage.
    members = [dict(sid=f"ID{i}", decision_at=at, universe_id="pool", release="r1")
               for i in range(100)]
    rows = [dict(**key, prices=True, actions=True, listed=True, filings=i < 95,
                 market_available_at=at, channel_at=at, known_at=at, permitted_at=at,
                 first_seen_at=at, ingested_at=at, resolved_at=at, checked_at=at, processed_at=at,
                 prefix_hash="a"*64, full_hash="a"*64, tradable=True, exclusion=None,
                 order_at=OPEN+(at-AT), terms_known_at=at, vwap_source="vwap", volume=100,
                 adv_usd=20_000_000, sigma_daily=.02, spread_full=.0008,
                 new_short=30 if i == 0 else 0, fee=.10, fee_source="broker",
                 locate_id="broker-confirmation", available=30, recall=False,
                 expires_at=OPEN+(at-AT)+timedelta(hours=1))
            for i, key in enumerate(members)]
    if mutate:
        mutate(rows)
    return dict(decision_at=at.isoformat(),
                members=parquet(root, f"{at.date()}-members.parquet", members),
                evidence=parquet(root, f"{at.date()}-evidence.parquet", rows))


def package(root, mutate=None):
    for stage in STAGES:
        (root/stage).mkdir()
    file = root/"received"/"ingest.parquet"
    pq.write_table(pa.table({"input": [11, 22]}), file)
    product = build_entry("managers", "A", "source", file, 2)
    product["source_version"] = "old-version"
    m = build_manifest(DAY, as_of_for(DAY), [product], data_release="r1")
    manifests = {s: write_json(root, root/s/"manifest.json", m) for s in STAGES}
    return dict(scope="p10a-evidence-v1", release="r1", registry="registry-1",
                calendar="XNYS-v1", evaluator="engine-1", universe_id="pool",
                mapping="entity-1", book="book-1", permissions="permissions-1",
                diagnostics="fixed", calibration="calibration-1", reviewer="test-only",
                clock_mode="history",
                sources={"managers": dict(version="old-version", basis="raw",
                          schema_version="m1", permitted=True, licence_scope="research",
                          approval_id="synthetic")},
                transfers=[manifests], weeks=[week(root, mutate=mutate)])


def inspect(root, plan, expected=None):
    pin = write_json(root, root/"intake.json", plan)["sha256"]
    return scan(bundle=root, pin=pin, expected=expected)


def test_cli_without_evidence_is_blocked(capsys):
    assert main([]) == 2
    assert json.loads(capsys.readouterr().out)["blockers"] == ["MISSING_D43_BUNDLE"]


def test_transport_only_uses_native_exporter_and_cannot_attest_pit(tmp_path):
    package(tmp_path)
    result = scan(transport=tmp_path/"received")
    assert result["blockers"] == ["TRANSPORT_ONLY_NO_D43"]
    assert result["status"] == "BLOCKED" and result["received"][0]["rows"] == 2
    assert result["authorizes_mining"] is False


def test_two_weeks_independent_pin_and_no_mutations(tmp_path, capsys):
    p = package(tmp_path)
    p["weeks"].append(week(tmp_path, AT+timedelta(days=7)))
    pin = write_json(tmp_path, tmp_path/"intake.json", p)["sha256"]
    def snapshot():
        return {f: (f.stat().st_mtime_ns, sha256_file(f)) for f in tmp_path.rglob("*") if f.is_file()}
    before = snapshot()
    assert main(["--bundle", str(tmp_path), "--pin", pin, "--expect", "managers=old-version"]) == 0
    assert snapshot() == before
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "EVIDENCE_CHECKED" and not result["authorizes_mining"]
    assert len(result["weeks"]) == 2 and result["weeks"][1]["filings"] == 95
    assert result["weeks"][0]["verified_new_shorts"] == 1
    assert (result["min_foundation"], result["min_filing_status"]) == (1., .95)
    for invalid in (None, "0"*64):
        assert scan(bundle=tmp_path, pin=invalid)["blockers"] == ["INDEPENDENT_PIN"]


def test_d43_cannot_silently_replace_source_revision(tmp_path):
    p = package(tmp_path)
    for key in ("managers", "unexpected"):
        got = inspect(tmp_path, p, {key:"new-version"})
        assert got["blockers"] == ["SOURCE_PIN_MISMATCH"]
    p["sources"]["managers"]["version"] = "new-version"
    assert inspect(tmp_path,p)["blockers"] == ["SOURCE_PIN_MISMATCH"]


def test_dc19_counts_do_not_conceal_same_size_replacement(tmp_path):
    p = package(tmp_path)
    path = tmp_path/"warehouse"/"manifest.json"
    m = json.loads(path.read_text())
    m["entries"][0]["sha256"] = "1"*64
    p["transfers"][0]["warehouse"] = write_json(tmp_path, path, m)
    r = inspect(tmp_path,p)
    assert r["status"] == "BLOCKED"
    diff = r["differences"][DAY]["warehouse"]
    assert len(diff["missing"]) == len(diff["extra"]) == 1
    assert diff["extra"][0]["sha256"] == "1"*64
    assert diff["missing"][0]["sha256"] == sha256_file(tmp_path/"received"/"ingest.parquet")


def test_receiver_bytes_and_footer_row_count(tmp_path):
    p = package(tmp_path)
    for s in STAGES:
        path = tmp_path/s/"manifest.json"
        m = json.loads(path.read_text())
        m["entries"][0]["rows"] = m["totals"]["rows"] = 3
        p["transfers"][0][s] = write_json(tmp_path,path,m)
    assert inspect(tmp_path,p)["blockers"] == ["PARQUET_ROW_COUNT"]
    path = tmp_path/"received"/"ingest.parquet"
    path.write_bytes(b"X"*path.stat().st_size)
    assert inspect(tmp_path,p)["blockers"] == ["RECEIVED_BYTES_OR_DIGEST"]


@pytest.mark.parametrize("change,code", [
    ({"listed":False}, "COVERAGE"), ({"prices":False}, "COVERAGE"),
    ({"filings":False}, "COVERAGE"), ({"actions":False}, "COVERAGE"),
    ({"prefix_hash":"2"*64}, "PREFIX_MISMATCH"),
    ({"known_at":AT+timedelta(seconds=1)}, "FUTURE_FEATURE"),
    ({"vwap_source":"close_volume_proxy"}, "EXECUTION_BASIS"),
    ({"volume":0}, "EXECUTION_BASIS"), ({"adv_usd":0}, "COST_INPUTS"),
    ({"terms_known_at":OPEN+timedelta(seconds=1)}, "FUTURE_TERMS"),
    ({"order_at":OPEN+timedelta(seconds=1)}, "LATE_ORDER"),
    ({"fee":.10001}, "BORROW"), ({"available":29}, "BORROW"),
    ({"fee_source":"proxy"}, "BORROW"), ({"recall":True}, "BORROW"),
    ({"expires_at":OPEN}, "BORROW"), ({"locate_id":None}, "BORROW"),
])
def test_week_has_one_defective_member(tmp_path, change, code):
    r = inspect(tmp_path,package(tmp_path,lambda rows: rows[0].update(change)))
    assert r["status"] == "BLOCKED"
    assert r["weeks"][0]["total"] == 100
    assert r["weeks"][0]["issues"][code] == 1


def test_forward_missing_processing_does_not_backfill_from_history(tmp_path):
    p = package(tmp_path, lambda rows:rows[0].update(processed_at=AT+timedelta(seconds=1)))
    assert inspect(tmp_path,p)["status"] == "EVIDENCE_CHECKED"
    p["clock_mode"] = "forward"
    assert inspect(tmp_path,p)["weeks"][0]["issues"]["FUTURE_FEATURE"] == 1


def test_week_denominator_duplicate_missing_and_calendar_gap(tmp_path):
    p = package(tmp_path,lambda rows:rows.append(rows[0]))
    assert inspect(tmp_path,p)["blockers"] == ["DUPLICATE_DECISION_SID"]
    p["weeks"] = [week(tmp_path,mutate=lambda rows:rows.pop())]
    assert inspect(tmp_path,p)["blockers"] == ["MEMBERSHIP_MISMATCH"]
    p["weeks"] = [week(tmp_path), week(tmp_path, AT+timedelta(days=14))]
    assert inspect(tmp_path,p)["blockers"] == ["WEEKLY_SCHEDULE_GAP"]


def test_no_approval_no_alias_or_unsafe_files(tmp_path):
    p = package(tmp_path)
    p["sources"]["managers"]["permitted"] = False
    assert inspect(tmp_path,p)["blockers"] == ["PERMISSION"]
    p["sources"]["managers"]["permitted"] = True
    t = p["transfers"][0]
    old = t["warehouse"]
    t["warehouse"] = t["received"]
    assert inspect(tmp_path,p)["blockers"] == ["SHARED_MANIFEST"]
    t["warehouse"] = old
    m = p["weeks"][0]["members"]
    p["weeks"][0]["members"] = p["weeks"][0]["evidence"]
    assert inspect(tmp_path,p)["blockers"] == ["SHARED_MEMBERSHIP"]
    p["weeks"][0]["members"] = m
    p["weeks"][0]["evidence"]["file"] = "../unsafe"
    assert inspect(tmp_path,p)["blockers"] == ["UNSAFE_PATH"]
    p["weeks"][0]["evidence"]["file"] = "unsafe"
    (tmp_path/"unsafe").symlink_to(tmp_path/"warehouse"/"manifest.json")
    assert inspect(tmp_path,p)["blockers"] == ["UNSAFE_PATH"]


@pytest.mark.parametrize("dataset,allowed", [("managers", False), ("holdings", True), ("filings", True)])
def test_catalog_27_quarantine_even_with_matching_manifests(tmp_path, dataset, allowed):
    p = package(tmp_path)
    bad = "b384881e1f8d6fe9870f11468f9293fd71d0cb1c"
    src = p["sources"].pop("managers")
    p["sources"][dataset] = dict(src, version=bad)
    product = build_entry(dataset, "A", "source", tmp_path/"received"/"ingest.parquet", 2)
    product["source_version"] = bad
    m = build_manifest(DAY, as_of_for(DAY), [product], data_release="r1")
    p["transfers"] = [{s: write_json(tmp_path, tmp_path/s/"manifest.json", m) for s in STAGES}]
    result = inspect(tmp_path, p, {dataset: bad})
    assert (result["status"] == "EVIDENCE_CHECKED") is allowed
    assert result["blockers"] == ([] if allowed else ["INCONSISTENT_13F_MANAGERS"])


@pytest.mark.parametrize("hop", STAGES)
@pytest.mark.parametrize("header,entry", [
    ({"as_of_overrides": {"features.read": "2025-07-15T13:00:00+00:00"}}, {}),
    ({"membership_at": as_of_for(DAY)}, {}),
    ({}, {"note": "legacy [as_of override: 2025-07-15T13:00:00+00:00]"}),
    ({}, {"read_as_of": "2025-07-15T13:00:00+00:00"}),
])
def test_repinning_a_late_vintage_does_not_make_it_daily(tmp_path, hop, header, entry):
    p = package(tmp_path)
    file = tmp_path / hop / "manifest.json"
    doc = json.loads(file.read_text())
    doc.update(header)
    doc["entries"][0].update(entry)
    p["transfers"][0][hop] = write_json(tmp_path, file, doc)
    assert inspect(tmp_path, p)["blockers"] == ["TRANSPORT_CLOCK"]


def test_roster_read_clock_is_separate_from_day_after_transport(tmp_path):
    package(tmp_path)
    root = tmp_path / "received"
    file = root / "manifest.json"
    doc = json.loads(file.read_text())
    entry = doc["entries"][0]
    entry.update(dataset="reference.universe:stocks", read_as_of=AT.isoformat())
    doc.update(membership_at=AT.isoformat(), as_of_overrides={})
    write_json(tmp_path, file, doc)
    assert scan(transport=root)["blockers"] == ["TRANSPORT_ONLY_NO_D43"]
    entry["read_as_of"] = doc["as_of"]
    write_json(tmp_path, file, doc)
    assert scan(transport=root)["blockers"] == ["TRANSPORT_CLOCK"]
    doc["membership_at"] = doc["as_of"]
    write_json(tmp_path, file, doc)
    assert scan(transport=root)["blockers"] == ["TRANSPORT_CLOCK"]
