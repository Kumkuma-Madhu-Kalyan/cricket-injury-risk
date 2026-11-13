import json

from bowlrisk.ingest import manifest


def test_validate_catches_problems():
    rows = [
        {"clip_id": "a", "source": "yt", "view": "back", "url": "", "licence": ""},
        {"clip_id": "a", "source": "tv", "view": "top"},
        {"clip_id": "", "source": "own", "view": "side", "accepted": "no"},
    ]
    problems = manifest.validate(rows)
    assert any("needs url and licence" in p for p in problems)
    assert any("duplicate clip_id" in p for p in problems)
    assert any("source must be" in p for p in problems)
    assert any("view must be" in p for p in problems)
    assert any("clip_id is empty" in p for p in problems)
    assert any("reject_reason" in p for p in problems)


def test_validate_clean_row():
    rows = [{"clip_id": "own_001", "source": "own", "view": "back", "accepted": "yes"}]
    assert manifest.validate(rows) == []


def test_roundtrip_keeps_column_order(tmp_path):
    out = tmp_path / "m.csv"
    manifest.write(out, [{"clip_id": "x", "source": "own", "view": "side", "junk": 1}])
    back = manifest.read(out)
    assert list(back[0].keys()) == manifest.COLUMNS
    assert back[0]["clip_id"] == "x"


def test_rows_from_ytdlp_skips_known_and_reads_licence(tmp_path):
    for vid, lic in [("abc123", "Creative Commons Attribution license (reuse allowed)"), ("old999", None)]:
        (tmp_path / f"{vid}.info.json").write_text(json.dumps(
            {"id": vid, "webpage_url": f"https://www.youtube.com/watch?v={vid}",
             "uploader": "Some Club", "license": lic}), encoding="utf-8")
    new = manifest.rows_from_ytdlp(tmp_path, {"old999"}, "2026-10-14")
    assert [r["clip_id"] for r in new] == ["abc123"]
    assert "Creative Commons" in new[0]["licence"]
    assert new[0]["retrieved_on"] == "2026-10-14"
    assert manifest.validate([{**new[0], "view": "back"}]) == []
