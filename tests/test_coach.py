import copy
import json
import re
from types import SimpleNamespace

import pytest
import yaml

from bowlrisk.coach import library as lib
from bowlrisk.coach import llm, plan
from bowlrisk.coach.library import Exercise
from bowlrisk.rag.index import Hit

CFG = plan.PlanConfig()


def ex(id, regions, reviewed=False, min_week=1, default_plan=True):
    return Exercise(id, id.title(), regions, "how", 3, "10", None, reviewed, "", min_week, default_plan)


LIB = [ex("dynamic_warmup", ["general"]), ex("plank", ["lower_back"], True), ex("bridge", ["lower_back", "front_leg"]),
       ex("squat", ["front_leg"]), ex("bug", ["lower_back", "general"]), ex("calf", ["front_leg", "general"]),
       ex("hinge", ["lower_back", "general"]), ex("bird", ["lower_back"])]
HITS = [Hit("c1", "T1", "s1", "review", "Lateral trunk flexion note", "limits", ["lumbar"], ["lower_back"], 0.1),
        Hit("c2", "T2", "s2", "review", "text", "limits", [], ["front_leg"], 0.2),
        Hit("c3", "T3", "s3", "review", "Hamstring note only", "limits", [], ["lower_back"], 0.3)]


def assessment(back="high", leg="moderate"):
    metrics = {"lat_flex_ffc_deg": {"value": 33.46, "level": "high", "evidence": "B", "borderline": False, "basis": "percentile"},
               "front_knee_ffc_deg": {"value": 152.0, "level": "moderate", "evidence": "C", "borderline": True, "basis": "bands"}}
    return {"score": 85, "overall": back, "confidence": "medium", "notes": [], "metrics": metrics,
            "regions": {"lower_back": {"label": "Lower back", "level": back, "metrics": ["lat_flex_ffc_deg"],
                                       "injury_types": ["lumbar bone stress injury"]},
                        "front_leg": {"label": "Front leg", "level": leg, "metrics": ["front_knee_ffc_deg"], "injury_types": []}}}


def good_plan(a=None):
    return {"summary": "The overall pattern is high with medium confidence.",
            "findings": [{"region": "lower_back",
                          "what_we_saw": "Lateral lean came out high, relative to the other deliveries in this project.", "cites": ["c1"]},
                         {"region": "front_leg", "what_we_saw": "Front knee came out moderate.", "cites": ["c2"]}],
            "weeks": plan.build_schedule(a or assessment(), LIB, CFG), "cautions": ["Stop if anything hurts."]}


def check(p, a=None):
    return plan.validate_plan(p, a or assessment(), HITS, LIB, CFG)


def text_only(p):
    return json.dumps({k: p[k] for k in ("summary", "findings", "cautions")})


def test_a_good_plan_passes():
    assert check(good_plan()) == []


def test_facts_have_levels_and_basis_but_no_values_or_score():
    f = plan.facts(assessment(leg="low"))
    assert list(f["flagged_regions"]) == ["lower_back"]
    m = f["flagged_regions"]["lower_back"]["metrics"][0]
    assert "value" not in m and "relative" in m["level_basis"] and "indicative_score_0_to_100" not in f
    assert "33" not in json.dumps(f) and "85" not in json.dumps(f)


def test_the_facts_contain_no_digits_so_the_model_cannot_copy_them():
    a = assessment()
    a["notes"] = ["frame rate below 50: event timing is coarse", "only 1 deliveries: a pattern needs at least 5", "something 12 else"]
    f = plan.facts(a)
    assert not re.search(r"\d", json.dumps(f))


def test_citations_must_match_region_and_metric():
    a = assessment()
    assert [h.id for h in plan.relevant_hits(a, HITS, "lower_back")] == ["c1"]      # c3 has the region but no lateral/trunk word
    assert [h.id for h in plan.relevant_hits(a, HITS, "front_leg")] == ["c2"]
    p = good_plan()
    p["findings"][0]["cites"] = ["c3"]
    assert any("is not an allowed card" in b for b in check(p))
    p["findings"][0]["cites"] = ["c2"]
    assert any("is not an allowed card" in b for b in check(p))


def mutate(fn):
    p = good_plan()
    fn(p)
    return p


@pytest.mark.parametrize("fn,msg", [
    (lambda p: p["weeks"][0]["sessions"][0]["exercises"][0].update(id="made_up"), "not in the library"),
    (lambda p: p["findings"].pop(), "no finding for flagged region 'front_leg'"),
    (lambda p: p["findings"].append(dict(p["findings"][0])), "two findings for region 'lower_back'"),
    (lambda p: p["findings"][0].update(region="knee"), "not flagged"),
    (lambda p: p["weeks"].pop(), "expected 2 weeks"),
    (lambda p: p["weeks"][0]["sessions"].pop(), "expected 3 sessions"),
    (lambda p: [p["weeks"][0]["sessions"][0]["exercises"].pop() for _ in range(2)], "exercises, expected 4 to 6"),
    (lambda p: p["weeks"][0]["sessions"][0]["exercises"].append(dict(p["weeks"][0]["sessions"][0]["exercises"][0])), "repeated"),
    (lambda p: p.update(summary="A 72 percent chance of injury is shown by 72 degrees."), "number '72'"),
    (lambda p: p.update(summary="Lean was 33.5 degrees."), "number '33.5'"),
    (lambda p: p.update(summary="You will get injured."), "forbidden wording"),
    (lambda p: p.update(summary="Risk is 40%."), "forbidden wording"),
    (lambda p: p.update(cautions=["This is guaranteed to work."]), "forbidden wording"),
])
def test_validator_catches_each_kind_of_problem(fn, msg):
    assert any(msg in b for b in check(mutate(fn)))


def test_preventive_claims_are_rejected():
    for text in ("This will reduce the risk of injury.", "Strengthening helps prevent lumbar problems.",
                 "It protects against disc problems.", "to reduce injury risk"):
        assert any(re.search(p, text, re.I) for p in plan._FORBIDDEN), text
    assert not any(re.search(p, "A general core exercise that a coach may supervise.", re.I) for p in plan._FORBIDDEN)


def test_schedule_is_fixed_rules_valid_and_varied():
    a = assessment(leg="low")
    weeks = plan.build_schedule(a, LIB, CFG)
    assert len(weeks) == 2 and all(len(w["sessions"]) == 3 for w in weeks)
    sessions = [tuple(e["id"] for e in s["exercises"]) for w in weeks for s in w["sessions"]]
    assert all(4 <= len(s) <= 5 and len(set(s)) == len(s) for s in sessions)
    assert all(s[0] == "dynamic_warmup" for s in sessions)                           # warm-up first
    assert len(set(sessions)) > 1                                                    # sessions differ
    assert plan.build_schedule(a, LIB, CFG) == weeks                                 # deterministic: no model, no randomness
    by_id = {e.id: e for e in LIB}
    assert all(any("lower_back" in by_id[i].regions for i in s) for s in sessions)   # flagged region covered


def test_schedule_respects_progression_and_clinician_only_exercises():
    library = LIB + [ex("late", ["lower_back"], min_week=2), ex("hold", ["lower_back"], default_plan=False)]
    weeks = plan.build_schedule(assessment(leg="low"), library, plan.PlanConfig(min_exercises=4, max_exercises=8, target_exercises=8))
    w1 = {e["id"] for s in weeks[0]["sessions"] for e in s["exercises"]}
    w2 = {e["id"] for s in weeks[1]["sessions"] for e in s["exercises"]}
    assert "late" not in w1 and "late" in w2 and "hold" not in w1 | w2


def test_schedule_with_nothing_flagged_is_a_general_routine():
    weeks = plan.build_schedule(assessment(back="low", leg="low"), LIB, CFG)
    assert all(len(s["exercises"]) >= 4 for w in weeks for s in w["sessions"])


def test_shape_errors_do_not_crash_the_validator_caller():
    chat_calls = []

    def chat(messages, schema):
        chat_calls.append(messages)
        return json.dumps({"weeks": "nope"})
    out = plan.make_plan(assessment(), HITS, LIB, chat, CFG, max_tries=2)
    assert out["source"] == "fallback" and len(chat_calls) == 2


def test_the_model_cannot_change_the_exercises_or_doses():
    p = good_plan()
    p["weeks"] = [{"week": 1, "sessions": [{"exercises": [{"id": "made_up", "why": "x", "sets": 99}]}]}]
    out = plan.make_plan(assessment(), HITS, LIB, lambda m, s: json.dumps(p), CFG)
    e = out["plan"]["weeks"][0]["sessions"][0]["exercises"][0]
    assert out["source"] == "llm" and out["tries"] == 1 and e["id"] != "made_up"
    assert (e["sets"], e["reps"], e["how"]) == (3, "10", "how")
    assert "bridge" in out["unreviewed"] and "plank" not in out["unreviewed"]
    assert "not a diagnosis" in out["disclaimer"] and "not been shown to prevent injury" in out["note"]
    assert any("starter routine" in c for c in out["plan"]["cautions"])


def test_make_plan_retries_with_the_reasons_then_succeeds():
    bad = good_plan()
    bad["summary"] = "Lean was 33.5 degrees."
    replies, seen = [text_only(bad), "not json at all", text_only(good_plan())], []

    def chat(messages, schema):
        seen.append(messages[-1]["content"])
        return replies.pop(0)
    out = plan.make_plan(assessment(), HITS, LIB, chat, CFG)
    assert out["source"] == "llm" and out["tries"] == 3
    assert "33.5" in seen[1] and "rejected" in seen[1]
    assert "not valid JSON" in seen[2]


def test_make_plan_falls_back_after_max_tries_and_the_fallback_is_itself_valid():
    bad = json.dumps({"summary": "You will get injured.", "findings": [], "cautions": []})
    out = plan.make_plan(assessment(), HITS, LIB, lambda m, s: bad, CFG, max_tries=3)
    assert out["source"] == "fallback" and out["tries"] == 3 and out["problems"]
    fb = dict(out["plan"])
    fb["cautions"] = []
    assert plan.validate_plan(fb, assessment(), HITS, LIB, CFG) == []


def test_make_plan_without_a_model_or_with_a_dead_server_uses_the_library():
    assert plan.make_plan(assessment(), HITS, LIB, None, CFG)["source"] == "fallback"

    def down(messages, schema):
        raise ConnectionError("refused")
    out = plan.make_plan(assessment(), HITS, LIB, down, CFG)
    assert out["source"] == "fallback" and "model unavailable" in out["problems"][0]


def test_fallback_with_a_tiny_library_still_returns_the_right_shape():
    out = plan.make_plan(assessment(), [], [LIB[1]], None, CFG)
    assert len(out["plan"]["weeks"]) == 2 and len(out["plan"]["weeks"][0]["sessions"]) == 3
    assert out["plan"]["findings"][0]["cites"] == []


def test_prompt_has_levels_and_only_matching_evidence_and_no_unflagged_region_or_numbers():
    msgs = plan.build_messages(assessment(leg="low"), HITS, LIB, CFG)
    text = msgs[1]["content"]
    assert "c1" in text and "c3" not in text and '"Front leg"' not in text and "33.5" not in text and "plank" not in text
    assert "Write no digits" in msgs[0]["content"]


def test_schema_asks_for_text_fields_only():
    s = plan.plan_schema(CFG)
    assert set(s["required"]) == {"summary", "findings", "cautions"}


def test_library_loader(tmp_path):
    p = tmp_path / "lib.yaml"
    p.write_text(yaml.safe_dump([
        {"id": "a", "name": "A", "regions": ["lower_back"], "how": "h", "sets": 3, "reps": "10"},
        {"id": "a", "name": "dup", "regions": ["lower_back"], "how": "h", "sets": 3, "reps": "10"},
        {"id": "b", "name": "B", "regions": ["knee"], "how": "h", "sets": 3, "reps": "10"},
        {"id": "c", "name": "C", "regions": ["general"], "how": "h", "sets": 3, "reps": "10", "source": "nope"},
        {"id": "d", "name": "D", "regions": ["general"], "how": "h", "sets": 0, "reps": "10"},
        {"id": "e", "name": "E"}]))
    ok, problems = lib.load_library(p, {"s1"}, {"lower_back"})
    assert [e.id for e in ok] == ["a"] and ok[0].reviewed is False
    text = " ".join(problems)
    for needle in ("duplicate", "'knee'", "'nope'", "sets must", "missing or invalid"):
        assert needle in text


class FakeClient:
    def __init__(self, shape="dict", models=("llama3.1:8b",), fail=False):
        self.shape, self.models, self.fail, self.calls = shape, models, fail, []

    def chat(self, **kw):
        self.calls.append(kw)
        return {"message": {"content": "{}"}} if self.shape == "dict" else SimpleNamespace(message=SimpleNamespace(content="{}"))

    def list(self):
        if self.fail:
            raise ConnectionError("no server")
        ms = [{"model": m} for m in self.models] if self.shape == "dict" else [SimpleNamespace(model=m) for m in self.models]
        return {"models": ms} if self.shape == "dict" else SimpleNamespace(models=ms)


@pytest.mark.parametrize("shape", ["dict", "obj"])
def test_ollama_chat_sends_schema_and_low_temperature(shape):
    c = FakeClient(shape)
    chat = llm.OllamaChat(client=c)
    assert chat([{"role": "user", "content": "hi"}], {"type": "object"}) == "{}"
    assert c.calls[0]["format"] == {"type": "object"} and c.calls[0]["options"]["temperature"] == 0.2


def test_ollama_check_reports_server_down_and_missing_model():
    assert llm.OllamaChat(client=FakeClient()).check()[0] is True
    ok, msg = llm.OllamaChat(client=FakeClient(models=("other:7b",))).check()
    assert not ok and "ollama pull llama3.1:8b" in msg
    ok, msg = llm.OllamaChat(client=FakeClient(fail=True)).check()
    assert not ok and "not reachable" in msg
