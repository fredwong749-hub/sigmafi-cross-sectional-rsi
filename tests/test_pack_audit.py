import pytest

from data.pack_audit import DATASETS, audit


@pytest.fixture
def sample():
    files, packs = [], []
    for ds in DATASETS:
        files.append(dict(dataset="ZipLime/"+ds, revision="a"*40, path="data/a"))
        parts = [ds+"-aaaaaaaa.tar.part"+str(i).zfill(2) for i in range(2)]
        packs.append(dict(name=ds+".json", dataset=ds, revision="aaaaaaaa", files=1,
                          file_list=["data/a"], parts=parts, observed=parts.copy()))
    return files, packs


def test_metadata_never_authorizes(sample):
    out = audit(*sample)
    assert out["status"] == "INVENTORY_ONLY" and not out["authorizes_mining"]


def test_competing_same_revision(sample):
    files, packs = sample
    m = packs[0]
    m["observed"].append(m["parts"][0]+"0")
    packs.append(dict(m, name="other.json", parts=None))
    m.update(files=2, file_list=["data/a", "data/b"])
    out = audit(files, packs)
    assert out["status"] == "BLOCKED"
    x, y = out["checks"][:2]
    assert (x["added"], x["removed"]) == (1, 0)
    assert set(x["issues"]) == {"COMPETING_MANIFESTS", "UNLISTED_PARTS", "PATH_DELTA"}
    assert "NO_PART_LIST" in y["issues"]


def test_same_length_substitution(sample):
    sample[1][0]["file_list"] = ["data/b"]
    x = audit(*sample)["checks"][0]
    assert x["added"] == x["removed"] == 1 and x["issues"] == ["PATH_DELTA"]


def test_revision_and_missing_segment(sample):
    sample[0][0]["revision"] = "b"*40
    p = sample[1][0]
    p["observed"].pop()
    p["parts"].reverse()
    assert set(audit(*sample)["checks"][0]["issues"]) == {"REVISION", "MISSING_PARTS", "PART_ORDER"}


@pytest.mark.parametrize("paths", [["a", "a"], ["../x"], ["a"], ["/a", "b"]])
def test_invalid_member_list(sample, paths):
    sample[1][0].update(files=2, file_list=paths)
    with pytest.raises(ValueError):
        audit(*sample)


def test_missing_pack(sample):
    sample[1].pop()
    assert audit(*sample)["missing"] == [DATASETS[-1]]
