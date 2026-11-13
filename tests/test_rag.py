from types import SimpleNamespace

import numpy as np
import pytest

from bowlrisk.rag import cards, embed, index

BODY = ("Fast bowlers who lean sideways at front foot contact and rotate the shoulders against the hips show more lumbar "
        "bone stress in some studies. This is placeholder text written for a test and says nothing real about any study.")


def card_text(id="c1", source="s1", kind="review", body=BODY, injury='["lumbar bone stress injury"]', regions="[lower_back]",
              limits='"Group level only."'):
    return (f"---\nid: {id}\ntitle: Title {id}\nsource: {source}\nkind: {kind}\ninjury_types: {injury}\nregions: {regions}\n"
            f"limits: {limits}\n---\n{body}\n")


def write(tmp_path, **kw):
    id_ = kw.get("id", "c1")
    p = tmp_path / f"{id_}.md"
    p.write_text(card_text(**kw), encoding="utf-8")
    return p


def test_parse_a_good_card():
    c = cards.parse_card(card_text())
    assert c.id == "c1" and c.regions == ["lower_back"] and c.injury_types == ["lumbar bone stress injury"]
    assert c.body.startswith("Fast bowlers")


@pytest.mark.parametrize("text,msg", [("no header here", "two '---' lines"),
                                      ("---\nid: x\n---\nbody", "missing title")])
def test_parse_refuses_bad_headers(text, msg):
    with pytest.raises(ValueError, match=msg):
        cards.parse_card(text)


@pytest.mark.parametrize("kw,msg", [
    ({"body": "too short"}, "words"),
    ({"body": "word " * 301}, "words"),
    ({"kind": "blog"}, "kind"),
    ({"limits": '""'}, "limits is empty"),
    ({"source": "nope"}, "not in sources.csv"),
    ({"regions": "[knee]"}, "not in regions.yaml"),
    ({"injury": "[]", "regions": "[]"}, "can never be retrieved"),
])
def test_check_card_catches_each_problem(tmp_path, kw, msg):
    p = write(tmp_path, **kw)
    c = cards.parse_card(p.read_text(), str(p))
    assert any(msg in i for i in cards.check_card(c, {"s1"}, {"lower_back"}))


def test_file_name_must_match_the_id(tmp_path):
    p = tmp_path / "other.md"
    p.write_text(card_text(id="c1"))
    c = cards.parse_card(p.read_text(), str(p))
    assert any("file name" in i for i in cards.check_card(c))


def test_load_cards_leaves_out_bad_cards_and_reports_why(tmp_path):
    write(tmp_path, id="good")
    write(tmp_path, id="badsource", source="zzz")
    (tmp_path / "broken.md").write_text("nothing")
    ok, problems = cards.load_cards(tmp_path, {"s1"}, {"lower_back"})
    assert [c.id for c in ok] == ["good"]
    assert len(problems) == 2 and any("zzz" in p for p in problems)


def test_hash_embedder_is_deterministic_unit_length_and_word_sensitive():
    e = embed.HashEmbedder()
    a, a2, b, c = e.embed(["lumbar stress fracture bowler", "lumbar stress fracture bowler", "lumbar bowler stress", "tennis serve shoulder"])
    assert a == a2 and np.linalg.norm(a) == pytest.approx(1.0)
    assert np.dot(a, b) > np.dot(a, c)


def test_ollama_embedder_accepts_both_response_shapes():
    class Dict:
        def embed(self, model, input):
            return {"embeddings": [[3.0, 4.0]] * len(input)}

    class Obj:
        def embed(self, model, input):
            return SimpleNamespace(embeddings=[[3.0, 4.0]] * len(input))
    for client in (Dict(), Obj()):
        v = embed.OllamaEmbedder(client=client).embed(["a", "b"])
        assert len(v) == 2 and v[0] == pytest.approx([0.6, 0.8])


def make_index(tmp_path, specs):
    for kw in specs:
        write(tmp_path, **kw)
    cs, problems = cards.load_cards(tmp_path)
    assert not problems
    ix = index.KnowledgeIndex(tmp_path / "chroma", embed.HashEmbedder())
    ix.build(cs)
    return ix, cs


def test_search_filters_by_injury_type_and_region(tmp_path):
    ix, _ = make_index(tmp_path, [
        {"id": "lum", "injury": '["lumbar bone stress injury"]', "regions": "[lower_back]"},
        {"id": "knee", "injury": '["knee overload"]', "regions": "[front_leg]", "body": BODY.replace("lumbar bone stress", "knee overload")},
        {"id": "gen", "injury": "[]", "regions": "[front_leg]"}])
    assert [h.id for h in ix.search("lean lumbar", injury_types=["lumbar bone stress injury"])] == ["lum"]
    assert [h.id for h in ix.search("anything", injury_types=["knee overload"])] == ["knee"]
    assert {h.id for h in ix.search("anything", regions=["front_leg"])} == {"knee", "gen"}
    assert ix.search("anything", injury_types=["no such injury"]) == []
    assert len(ix.search("anything", k=2)) == 2


def test_rebuild_replaces_and_index_persists(tmp_path):
    ix, cs = make_index(tmp_path, [{"id": "a"}, {"id": "b"}])
    assert ix.count() == 2
    ix.build(cs[:1])
    assert index.KnowledgeIndex(tmp_path / "chroma", embed.HashEmbedder()).count() == 1
    ix.build([])
    assert ix.count() == 0 and ix.search("x") == []


def assessment(back="moderate", leg="low", back_types=("lumbar bone stress injury",), leg_types=()):
    return {"regions": {"lower_back": {"label": "Lower back", "level": back, "metrics": ["lat_flex_ffc_deg"], "injury_types": list(back_types)},
                        "front_leg": {"label": "Front leg", "level": leg, "metrics": ["front_knee_ffc_deg"], "injury_types": list(leg_types)}}}


def test_retrieve_for_uses_injury_type_for_flagged_regions_only(tmp_path):
    ix, _ = make_index(tmp_path, [
        {"id": "lum"}, {"id": "knee", "injury": '["knee overload"]', "regions": "[front_leg]"}])
    assert [h.id for h in index.retrieve_for(assessment(), ix)] == ["lum"]
    assert index.retrieve_for(assessment(back="low"), ix) == []
    assert index.retrieve_for(assessment(back=None, leg=None), ix) == []


def test_retrieve_for_falls_back_to_region_when_no_injury_type_is_claimed(tmp_path):
    ix, _ = make_index(tmp_path, [{"id": "leg", "injury": "[]", "regions": "[front_leg]"}, {"id": "lum"}])
    assert [h.id for h in index.retrieve_for(assessment(back="low", leg="high"), ix)] == ["leg"]


def test_retrieve_for_dedupes_and_caps(tmp_path):
    ix, _ = make_index(tmp_path, [{"id": f"c{i}"} for i in range(5)])
    got = index.retrieve_for(assessment(back="high", leg="high", leg_types=("lumbar bone stress injury",)), ix, max_total=3)
    assert len(got) == 3 and len({h.id for h in got}) == 3


def test_search_checks_report_hits_misses_and_rank(tmp_path):
    from bowlrisk.rag import evaluate
    ix, _ = make_index(tmp_path, [{"id": "lum"}, {"id": "knee", "injury": '["knee overload"]', "regions": "[front_leg]",
                                                  "body": BODY.replace("lumbar bone stress", "knee overload")}])
    res = evaluate.run_checks(ix, [{"query": "lumbar bone stress sideways lean", "expect": ["lum"]},
                                   {"query": "anything", "injury_types": ["knee overload"], "expect": ["lum"]}], k=3)
    assert res["n"] == 2 and res["hits"] == 1 and res["hit_rate"] == 0.5
    assert res["rows"][0]["rank"] == 1 and res["rows"][1]["rank"] is None and res["rows"][1]["top"] == ["knee"]


def test_check_file_must_have_query_and_expect(tmp_path):
    from bowlrisk.rag import evaluate
    p = tmp_path / "c.yaml"
    p.write_text("- query: x\n  expect: []\n")
    with pytest.raises(ValueError, match="non-empty 'expect'"):
        evaluate.load_checks(p)
    p.write_text("- query: x\n  expect: [a]\n")
    assert evaluate.load_checks(p)[0]["expect"] == ["a"]
