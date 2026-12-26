"""Read-only ZipLime inventory comparison. Never extract or attest to file bytes."""
import argparse
import json
import re
from pathlib import Path

DATASETS = ("company-fundamentals", "insider-trading",
            "institutional-portfolio-13f", "security-master")


def unique(items):
    if not isinstance(items, list) or not items or any(
            not isinstance(x, str) or not x or "\\" in x or
            any(p in ("", ".", "..") for p in x.split("/")) for x in items):
        raise ValueError("invalid paths")
    if len(set(items)) != len(items):
        raise ValueError("duplicate paths")
    return set(items)


def audit(files, packs):
    """Compare *each* manifest separately. No auto-selection by size or date."""
    report = dict(status="BLOCKED", authorizes_mining=False, checks=[], missing=[])
    for dataset in DATASETS:
        root = [x for x in files if x["dataset"] == "ZipLime/" + dataset]
        manifests = [x for x in packs if x["dataset"] == dataset]
        if not root or not manifests:
            report["missing"].append(dataset)
            continue
        baseline = unique([x["path"] for x in root])
        revisions = {x["revision"] for x in root}
        unique([m["name"] for m in manifests])
        for m in manifests:
            rev = m["revision"]
            if not re.fullmatch("[0-9a-f]{8,40}", rev):
                raise ValueError("revision")
            paths = unique(m["file_list"])
            if len(paths) != m["files"]:
                raise ValueError("file count")
            issues = []
            if len(revisions) != 1 or not all(re.fullmatch("[0-9a-f]{40}", r)
                                              and r.startswith(rev) for r in revisions):
                issues.append("REVISION")
            if len(manifests) > 1:
                issues.append("COMPETING_MANIFESTS")
            if baseline != paths:
                issues.append("PATH_DELTA")
            observed = unique(m["observed"]) if m["observed"] else set()
            stem = dataset + "-" + rev + ".tar"
            parts = m.get("parts")
            if not parts:
                issues.append("NO_PART_LIST")
                parts = []
            else:
                unique(parts)
                width = len(parts[0].removeprefix(stem + ".part"))
                if parts != [stem] and (len(parts) < 2 or width not in (2, 3) or
                        parts != [stem + ".part" + str(i).zfill(width) for i in range(len(parts))]):
                    issues.append("PART_ORDER")
            missing = sorted(set(parts) - observed)
            extra = sorted(x for x in observed - set(parts) if x.startswith(stem))
            if missing:
                issues.append("MISSING_PARTS")
            if extra:
                issues.append("UNLISTED_PARTS")
            report["checks"].append(dict(name=m["name"], root=len(baseline), packed=len(paths),
                added=len(paths - baseline), removed=len(baseline - paths), issues=issues,
                missing_parts=missing, unlisted_parts=extra))
    if not report["missing"] and not any(x["issues"] for x in report["checks"]):
        report["status"] = "INVENTORY_ONLY"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    args = parser.parse_args()
    try:
        report = audit(**json.loads(args.inventory.read_text(encoding="utf8")))
    except (OSError, KeyError, ValueError, TypeError, AttributeError):
        report = dict(status="BLOCKED", authorizes_mining=False, error="INVALID_INVENTORY")
    print(json.dumps(report, indent=2))
    return 2 if report["status"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
