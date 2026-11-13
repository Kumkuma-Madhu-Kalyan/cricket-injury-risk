import copy
import json
from types import SimpleNamespace

import pytest
import yaml

from bowlrisk.coach import library as lib
from bowlrisk.coach import llm, plan
from bowlrisk.coach.library import Exercise
from bowlrisk.rag.index import Hit

CFG = plan.PlanConfig()


def ex(id, regions, reviewed=False):
    return Exercise(id, id.title(), regions, "how", 3, "10", None, reviewed, "")


LIB = [ex("plank", ["lower_back"], True), ex("bridge", ["lower_back", "front_leg"]), ex("squat", ["front_leg"]),
       ex("bug", ["lower_back", "general"]), ex("calf", ["front_leg", "general"]), ex("hinge", ["lower_back", "general"])]
HITS = [Hit("c1", "T1", "s1", "review", "text", "limits", ["lumbar"], ["lower_back"], 0.1),
        Hit("c2", "T2", "s2", "review", "text", "limits", [], ["front_leg"], 0.2)]


def assessment(back="high", leg="moderate"):
    metrics = {"lat_flex_ffc_deg": {"value": 33.46, "level": "high", "evidence": "B", "borderline": False},
               "front_knee_ffc_deg": {"value": 152.0, "level": "moderate", "evidence": "C", "borderline": True}}
    return {"score": 85, "overall": back, "confidence": "medium", "notes": [], "metrics": metrics,
            "regions": {"lower_back": {"label": "Lower back", "level": back, "metrics": ["lat_flex_ffc_deg"], "injury_types": ["lumbar bone stress injury"]},
                        "front_leg": {"label": "Front leg", "level": leg, "metrics": ["front_knee_ffc_deg"], "injury_types": []}}}


def good_plan():
    sessions = [{"exercises": [{"id": i, "why": "Targets the flagged area."} for i in ["plank", "squat", "bridge", "bug"]]} for _ in range(3)]
    return {"summary": "Lean at front-foot contact was high at 33.5 degrees.",
            "findings": [{"region": "lower_back", "what_we_saw": "Lateral lean came out high.", "cites": ["c1"]},
                         {"region": "front_leg", "what_we_saw": "Front knee came out moderate.", "cites": ["c2"]}],
            "weeks": [{"week": 1, "sessions": copy.deepcopy(sessions)}, {"week": 2, "sessions": copy.deepcopy(sessions)}],
            "cautions": ["Stop if anything hurts."]}


def check(p, a=None):
    return plan.validate_plan(p, a or assessment(), HITS, LIB, CFG)


def test_a_good_plan_passes():
    assert check(good_plan()) == []


def test_facts_include_only_flagged_regions_and_round_values():
    f = plan.facts(assessment(leg="low"))
    assert list(f["flagged_regions"]) == ["lower_back"]
    assert f["flagged_regions"]["lower_back"]["metrics"][0]["value"] == 33.5


def mutate(fn):
    p = good_plan()
    fn(p)
    return p


@pytest.mark.parametrize("fn,msg", [
    (lambda p: p["weeks"][0]["sessions"][0]["exercises"][0].update(id="made_up"), "not in the library"),
    (lambda p: p["findings"][0].update(cites=["c1", "zzz"]), "not in the evidence list"),
    (lambda p: p["findings"].pop(), "no finding for flagged region 'front_leg'"),
    (lambda p: p["findings"][0].update(region="knee"), "not flagged"),
    (lambda p: p["weeks"].pop(), "expected 2 weeks"),
    (lambda p: p["weeks"][0]["sessions"].pop(), "expected 3 sessions"),
    (lambda p: p["weeks"][0]["sessions"][0]["exercises"].pop(), "3 exercises, expected 4 to 6"),
    (lambda p: p["weeks"][0]["sessions"][0]["exercises"].append({"id": "plank", "why": "x"}), "repeated"),
    (lambda p: p.update(summary="A 72 percent chance of injury is shown by 72 degrees."), "number '72'"),
    (lambda p: p.update(summary="You will get injured."), "forbidden wording"),
    (lambda p: p.update(summary="Risk is 40%."), "forbidden wording"),
    (lambda p: p.update(cautions=["This is guaranteed to work."]), "forbidden wording"),
])
def test_validator_catches_each_kind_of_problem(fn, msg):
    assert any(msg in b for b in check(mutate(fn)))


def test_every_session_must_cover_each_flagged_region_the_library_can_cover():
    cfg = plan.PlanConfig(min_exercises=3)
    p = good_plan()
    only_back = [{"id": i, "why": "x"} for i in ["plank", "bug", "hinge"]]            # none of these targets the front leg
    p["weeks"][0]["sessions"][0]["exercises"] = only_back
    assert any("nothing for flagged region 'front_leg'" in m for m in plan.validate_plan(p, assessment(), HITS, LIB, cfg))
    p["weeks"][0]["sessions"][0]["exercises"] = [{"id": i, "why": "x"} for i in ["plank", "bug", "calf"]]   # calf covers the front leg
    for w in p["weeks"]:
        for s in w["sessions"]:
            s["exercises"] = s["exercises"][:3]
    assert plan.validate_plan(p, assessment(), HITS, LIB, cfg) == []


def test_a_region_the_library_cannot_cover_is_not_demanded():
    only_back = [e for e in LIB if "front_leg" not in e.regions]
    p = good_plan()
    for w in p["weeks"]:
        for s in w["sessions"]:
            s["exercises"] = [{"id": i, "why": "x"} for i in ["plank", "bug", "hinge"]]
    cfg = plan.PlanConfig(min_exercises=3)
    assert plan.validate_plan(p, assessment(), HITS, only_back, cfg) == []


def test_numbers_that_are_in_the_facts_are_allowed():
    p = good_plan()
    p["summary"] = "Score 85. Lean 33.5 degrees, knee 152 degrees."
    assert check(p) == []


def test_shape_errors_do_not_crash_the_validator_caller():
    chat_calls = []

    def chat(messages, schema):
        chat_calls.append(messages)
        return json.dumps({"weeks": "nope"})
    out = plan.make_plan(assessment(), HITS, LIB, chat, CFG, max_tries=2)
    assert out["source"] == "fallback" and len(chat_calls) == 2


def test_make_plan_accepts_a_good_first_answer_and_takes_doses_from_the_library():
    p = good_plan()
    p["weeks"][0]["sessions"][0]["exercises"][0].update(sets=99, reps="1000", how="invented")
    out = plan.make_plan(assessment(), HITS, LIB, lambda m, s: json.dumps(p), CFG)
    e = out["plan"]["weeks"][0]["sessions"][0]["exercises"][0]
    assert out["source"] == "llm" and out["tries"] == 1
    assert (e["sets"], e["reps"], e["how"]) == (3, "10", "how")
    assert "bridge" in out["unreviewed"] and "plank" not in out["unreviewed"]
    assert "not a diagnosis" in out["disclaimer"]


def test_make_plan_retries_with_the_reasons_then_succeeds():
    bad = good_plan()
    bad["weeks"][0]["sessions"][0]["exercises"][0]["id"] = "made_up"
    replies, seen = [json.dumps(bad), "not json at all", json.dumps(good_plan())], []

    def chat(messages, schema):
        seen.append(messages[-1]["content"])
        return replies.pop(0)
    out = plan.make_plan(assessment(), HITS, LIB, chat, CFG)
    assert out["source"] == "llm" and out["tries"] == 3
    assert "made_up" in seen[1] and "rejected" in seen[1]
    assert "not valid JSON" in seen[2]


def test_make_plan_falls_back_after_max_tries_and_the_fallback_is_itself_valid():
    bad = json.dumps({"summary": "You will get injured.", "findings": [], "weeks": [], "cautions": []})
    out = plan.make_plan(assessment(), HITS, LIB, lambda m, s: bad, CFG, max_tries=3)
    assert out["source"] == "fallback" and out["tries"] == 3 and out["problems"]
    assert plan.validate_plan(out["plan"], assessment(), HITS, LIB, CFG) == []


def test_make_plan_without_a_model_or_with_a_dead_server_uses_the_library():
    assert plan.make_plan(assessment(), HITS, LIB, None, CFG)["source"] == "fallback"

    def down(messages, schema):
        raise ConnectionError("refused")
    out = plan.make_plan(assessment(), HITS, LIB, down, CFG)
    assert out["source"] == "fallback" and "model unavailable" in out["problems"][0]


def test_fallback_with_a_tiny_library_still_returns_the_right_shape():
    out = plan.make_plan(assessment(), [], [LIB[0]], None, CFG)
    assert len(out["plan"]["weeks"]) == 2 and len(out["plan"]["weeks"][0]["sessions"]) == 3
    assert out["plan"]["findings"][0]["cites"] == []


def test_prompt_contains_the_facts_the_evidence_and_the_exercise_ids_but_no_unflagged_region():
    msgs = plan.build_messages(assessment(leg="low"), HITS, LIB, CFG)
    text = msgs[1]["content"]
    assert "33.5" in text and "c1" in text and "plank" in text and "front_leg" in text.split("EXERCISES")[1] and '"Front leg"' not in text.split("EVIDENCE")[0]
    assert "exactly 2 weeks of 3 sessions" in msgs[0]["content"]


def test_schema_asks_for_the_fields_the_validator_reads():
    s = plan.plan_schema(CFG)
    assert set(s["required"]) == {"summary", "findings", "weeks", "cautions"}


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


def test_preventive_claims_are_rejected():
    """M15: exercises are 'not proven to prevent injury', so the checker rejects wording that says they do."""
    from bowlrisk.coach import plan
    for text in ("This will reduce the risk of injury.", "Strengthening helps prevent lumbar problems.",
                 "It protects against disc problems.", "to reduce injury risk"):
        assert any(__import__("re").search(p, text, __import__("re").I) for p in plan._FORBIDDEN), text
    assert not any(__import__("re").search(p, "A general core exercise that a coach may supervise.", __import__("re").I)
                   for p in plan._FORBIDDEN)
