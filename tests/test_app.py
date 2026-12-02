import os
import shutil
import tempfile
from pathlib import Path

import pytest
import yaml

from bowlrisk import config
from bowlrisk.app import db, figure
from bowlrisk.rag import cards, embed, index
from bowlrisk.risk import score

ROOT = Path(__file__).resolve().parent.parent


def test_config_defaults_overrides_and_unknown_keys(tmp_path):
    assert config.load_config(tmp_path / "none.yaml").llm_model == "llama3.1:8b"
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump({"llm_model": "qwen2.5:7b"}))
    assert config.load_config(p).llm_model == "qwen2.5:7b"
    p.write_text(yaml.safe_dump({"llm_modle": "typo"}))
    with pytest.raises(ValueError, match="llm_modle"):
        config.load_config(p)


def test_sessions_round_trip_and_delete():
    con = db.connect(":memory:")
    a = {"overall": "high", "score": 85, "confidence": "medium", "regions": {}}
    sid = db.save_session(con, label="b1", clip_name="c.mp4", view="back", hand="right", assessment=a, plan={"x": 1}, demo=True)
    assert db.list_sessions(con)[0]["score"] == 85
    got = db.get_session(con, sid)
    assert got["assessment"] == a and got["plan"] == {"x": 1} and got["demo"] == 1
    assert db.get_session(con, 999) is None
    db.delete_session(con, sid)
    assert db.list_sessions(con) == []


def test_sessions_file_is_created_with_its_folder(tmp_path):
    con = db.connect(tmp_path / "deep" / "app.sqlite")
    db.save_session(con, label="x", clip_name="y", view="side", hand="left", assessment={"overall": None, "score": None, "confidence": "low"})
    assert (tmp_path / "deep" / "app.sqlite").exists()
    con.close()


REGIONS = score.load_regions(ROOT / "evidence" / "demo_regions.yaml")


def test_figure_colours_follow_the_levels_and_say_it_in_words():
    fig = figure.heat_figure({"lower_back": {"level": "high"}, "front_leg": {"level": None}}, REGIONS)
    names = [t.name for t in fig.data if t.name]
    assert names == ["Lower back: high", "Front leg (landing): not assessed"]
    thick = [t for t in fig.data if t.mode == "lines" and t.line.width > 10]
    assert {t.line.color for t in thick} == {figure.COLOURS["high"], figure.COLOURS[None]}


def test_figure_front_leg_is_on_the_other_side_for_a_left_hander():
    r, l = figure.body_joints("right"), figure.body_joints("left")
    assert r["front_knee"][0] > 0 > l["front_knee"][0]
    assert r["front_knee"][0] == -r["back_knee"][0]


def test_figure_handles_unknown_regions_and_missing_joints():
    fig = figure.heat_figure({}, {"x": {"label": "X"}, "y": {"label": "Y", "joints": ["nope"]}})
    assert not [t for t in fig.data if t.name]


def test_ensure_index_rebuilds_only_when_cards_or_embedder_change(tmp_path):
    body = "word " * 30
    c1 = cards.Card("a", "A", "s", "review", ["x"], ["r"], "lim", body)
    c2 = cards.Card("b", "B", "s", "review", ["x"], ["r"], "lim", body + "more")
    emb = embed.HashEmbedder()
    ix = index.ensure_index([c1], tmp_path, emb, "hash")
    assert ix.count() == 1
    (tmp_path / "marker_probe").write_text("x")
    ix = index.ensure_index([c1], tmp_path, emb, "hash")
    stamp = (tmp_path / "stamp.txt").read_text()
    assert ix.count() == 1 and (tmp_path / "stamp.txt").read_text() == stamp
    assert index.ensure_index([c1, c2], tmp_path, emb, "hash").count() == 2
    assert (tmp_path / "stamp.txt").read_text() != stamp
    before = (tmp_path / "stamp.txt").read_text()
    index.ensure_index([c1, c2], tmp_path, emb, "ollama:other")
    assert (tmp_path / "stamp.txt").read_text() != before


@pytest.fixture
def app_dir(tmp_path, monkeypatch):
    shutil.copytree(ROOT / "evidence", tmp_path / "evidence")
    (tmp_path / "config.yaml").write_text(yaml.safe_dump({"db_path": str(tmp_path / "app.sqlite"), "chroma_dir": str(tmp_path / "chroma"),
                                                          "embed_model": "no-such-model"}))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_app_runs_in_demo_mode_and_goes_through_analyse_plan_save_history(app_dir):
    from streamlit.testing.v1 import AppTest
    for f in ("thresholds.yaml", "regions.yaml"):          # the real evidence exists now, so take it away to get demo mode
        (app_dir / "evidence" / f).unlink()
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=180).run()
    assert not at.exception
    assert any("DEMO MODE" in w.value for w in at.warning)
    next(b for b in at.button if "simulated" in b.label).click()
    at.run()
    assert not at.exception and at.metric[0].value not in ("—", None)
    assert any("not a real assessment" in w.value for w in at.warning)
    next(b for b in at.button if "plan" in b.label).click()
    at.run()
    assert not at.exception
    assert any("exercise library" in c.value for c in at.caption)          # no Ollama here, so the library plan is used
    next(b for b in at.button if "Save" in b.label).click()
    at.run()
    assert not at.exception and any("Saved as session 1" in s.value for s in at.success)
    at.sidebar.radio[0].set_value("History").run()
    assert not at.exception and len(at.dataframe) == 1
    check = db.connect(app_dir / "app.sqlite")
    assert db.list_sessions(check)[0]["demo"] == 1
    check.close()


def test_app_leaves_no_working_folder_behind(app_dir, monkeypatch):
    from streamlit.testing.v1 import AppTest
    temp = app_dir / "temp"
    temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=180).run()
    next(b for b in at.button if "simulated" in b.label).click()
    at.run()
    assert not at.exception and at.metric
    assert not list(temp.glob("bowlrisk_*"))


def test_app_refuses_to_analyse_without_a_video_and_consent(app_dir):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=180).run()
    next(b for b in at.button if b.label == "Analyse video").click()
    at.run()
    assert any("Choose a video" in e.value for e in at.error)


def test_demo_metrics_cover_three_bowlers_three_views_and_say_they_are_simulated():
    from bowlrisk import demo
    df = demo.demo_metrics(per_clip=3)
    assert df["bowler_id"].nunique() == 3 and set(df["view"]) == {"back", "side", "front"} and len(df) == 27
    assert df["flags"].str.contains("DEMO DATA").all()
    b = df[df.view == "back"].groupby("bowler_id")["lat_flex_ffc_deg"].median()
    assert b["demo_A"] < b["demo_B"] < b["demo_C"]
