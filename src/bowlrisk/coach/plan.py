"""A short training plan written by a local language model, checked by plain code before anyone sees it.

The model only chooses from facts and exercises that we hand it. It cannot add exercises, doses, numbers or
sources of its own: anything it adds is caught by validate_plan, it is asked to try again, and after
max_tries the plan is built from the library without the model.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

from .library import Exercise

DISCLAIMER = ("Indicative technique pattern from video, not a diagnosis and not a prediction of injury. "
              "Talk to a qualified coach or physiotherapist before changing training, and stop if anything hurts.")


@dataclass
class PlanConfig:
    weeks: int = 2
    sessions_per_week: int = 3
    min_exercises: int = 4
    max_exercises: int = 6


def plan_schema(cfg: PlanConfig) -> dict:
    """JSON schema handed to Ollama so the reply has this shape. (Shape only: the checks below do the real work.)"""
    return {"type": "object", "required": ["summary", "findings", "weeks", "cautions"], "properties": {
        "summary": {"type": "string"},
        "findings": {"type": "array", "items": {"type": "object", "required": ["region", "what_we_saw", "cites"], "properties": {
            "region": {"type": "string"}, "what_we_saw": {"type": "string"},
            "cites": {"type": "array", "items": {"type": "string"}}}}},
        "weeks": {"type": "array", "items": {"type": "object", "required": ["week", "sessions"], "properties": {
            "week": {"type": "integer"},
            "sessions": {"type": "array", "items": {"type": "object", "required": ["exercises"], "properties": {
                "exercises": {"type": "array", "items": {"type": "object", "required": ["id", "why"], "properties": {
                    "id": {"type": "string"}, "why": {"type": "string"}}}}}}}}}},
        "cautions": {"type": "array", "items": {"type": "string"}}}}


def facts(assessment: dict) -> dict:
    """The only facts the model may talk about."""
    regs = {}
    for rid, r in assessment["regions"].items():
        if r["level"] in ("moderate", "high"):
            regs[rid] = {"label": r["label"], "level": r["level"],
                         "metrics": [{"name": n, "value": None if assessment["metrics"][n]["value"] is None else round(assessment["metrics"][n]["value"], 1),
                                      "level": assessment["metrics"][n]["level"],
                                      "level_basis": ("relative to this project's own videos, not a sourced limit"
                                                      if assessment["metrics"][n].get("basis") == "percentile" else "sourced band"),
                                      "evidence_grade": assessment["metrics"][n]["evidence"],
                                      "borderline": assessment["metrics"][n]["borderline"]} for n in r["metrics"]],
                         "possible_injury_types": r["injury_types"]}
    return {"indicative_score_0_to_100": assessment["score"], "overall_level": assessment["overall"],
            "confidence": assessment["confidence"], "flagged_regions": regs, "notes": assessment["notes"]}


SYSTEM = """You write a short, careful coaching note for a cricket fast bowler from video analysis results.
Rules you must follow:
- Use ONLY the facts given. Do not add numbers, injuries, studies or advice that are not given.
- This is an indicative technique pattern, not a diagnosis. Never say the bowler has or will get an injury.
- In 'findings', write one entry per flagged region. 'cites' may contain ONLY ids from the evidence list; use [] if none fits.
- In 'weeks', build exactly {weeks} weeks of {sessions} sessions. EVERY session MUST list {lo} to {hi} exercises (aim for {mid}); a session with fewer
  than {lo} is rejected. Choose each exercise ONLY by its id from the exercise list. Prefer exercises whose regions match a flagged region. 'why' is one plain sentence.
- A metric whose level_basis says "relative" must be described as relative to other videos in this project, never as a limit.
- Never say an exercise prevents injury, protects against injury or reduces the risk of injury. Describe exercises only as general
  exercises that a coach or physiotherapist may supervise.
- 'cautions': one to three short sentences. Plain language."""


def build_messages(assessment: dict, hits: list, library: list[Exercise], cfg: PlanConfig, problems: list[str] | None = None) -> list[dict]:
    ev = [{"id": h.id, "title": h.title, "text": h.text, "limits": h.limits} for h in hits]
    ex = [{"id": e.id, "name": e.name, "regions": e.regions} for e in library]
    user = (f"FACTS:\n{json.dumps(facts(assessment), indent=1)}\n\nEVIDENCE (cite by id):\n{json.dumps(ev, indent=1)}\n\n"
            f"EXERCISES (choose by id):\n{json.dumps(ex, indent=1)}\n\nReturn the JSON now.")
    if problems:
        user += "\n\nYour previous answer was rejected for these reasons. Fix them:\n- " + "\n- ".join(problems)
    system = SYSTEM.format(weeks=cfg.weeks, sessions=cfg.sessions_per_week, lo=cfg.min_exercises, hi=cfg.max_exercises, mid=(cfg.min_exercises + cfg.max_exercises) // 2)
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


_NUM = re.compile(r"\d+(?:\.\d+)?")
_FORBIDDEN = [r"\byou (have|had|will get|are going to get|will suffer)\b", r"\bwill (get|become|be) injured\b",
              r"\bguarantee", r"\bdefinitely\b", r"\bcertainly\b", r"\bdiagnos(e|ed|is) (of|with|you)\b", r"\d+\s*%",
              # M15 (added after reading plans): the exercises are "not proven to prevent injury", so no preventive claims
              r"\bprevent(s|ing|ion)?\b", r"\breduc(e|es|ing) (the |your |overall )?(risk|chance|likelihood|injur)",
              r"\bprotect(s|ing)? (you |the bowler )?against\b"]


def _allowed_numbers(f: dict) -> set[str]:
    out = {str(i) for i in range(0, 13)}
    for x in _NUM.findall(json.dumps(f)):
        out.add(x)
        out.add(str(float(x)).rstrip("0").rstrip(".") if "." in x else x)
        out.add(str(int(round(float(x)))))
    return out


def _texts(plan: dict):
    yield plan.get("summary", "")
    for f in plan.get("findings", []):
        yield f.get("what_we_saw", "")
    for w in plan.get("weeks", []):
        for s in w.get("sessions", []):
            for e in s.get("exercises", []):
                yield e.get("why", "")
    yield from plan.get("cautions", [])


def validate_plan(plan: dict, assessment: dict, hits: list, library: list[Exercise], cfg: PlanConfig) -> list[str]:
    """Every reason this plan must not be shown. An empty list means it passed."""
    bad = []
    flagged = {rid for rid, r in assessment["regions"].items() if r["level"] in ("moderate", "high")}
    ids, ex = {h.id for h in hits}, {e.id: e for e in library}
    seen = set()
    for f in plan.get("findings", []):
        seen.add(f.get("region"))
        if f.get("region") not in flagged:
            bad.append(f"finding for region '{f.get('region')}' which was not flagged")
        bad += [f"cites '{c}' which is not in the evidence list" for c in f.get("cites", []) if c not in ids]
    bad += [f"no finding for flagged region '{r}'" for r in sorted(flagged - seen)]
    weeks = plan.get("weeks", [])
    if len(weeks) != cfg.weeks:
        bad.append(f"expected {cfg.weeks} weeks, got {len(weeks)}")
    for w in weeks:
        sessions = w.get("sessions", [])
        if len(sessions) != cfg.sessions_per_week:
            bad.append(f"week {w.get('week')}: expected {cfg.sessions_per_week} sessions, got {len(sessions)}")
        for k, s in enumerate(sessions, 1):
            es = s.get("exercises", [])
            if not cfg.min_exercises <= len(es) <= cfg.max_exercises:
                bad.append(f"week {w.get('week')} session {k}: {len(es)} exercises, expected {cfg.min_exercises} to {cfg.max_exercises}")
            if len({e.get("id") for e in es}) != len(es):
                bad.append(f"week {w.get('week')} session {k}: an exercise is repeated")
            bad += [f"exercise id '{e.get('id')}' is not in the library" for e in es if e.get("id") not in ex]
            for r in flagged:
                if any(r in e.regions for e in library) and not any(r in ex[e["id"]].regions for e in es if e.get("id") in ex):
                    bad.append(f"week {w.get('week')} session {k}: nothing for flagged region '{r}'")
    allowed = _allowed_numbers(facts(assessment))
    for t in _texts(plan):
        bad += [f"number '{n}' in the text is not in the facts" for n in _NUM.findall(t) if n not in allowed]
        bad += [f"forbidden wording: '{m.group(0)}'" for pat in _FORBIDDEN for m in [re.search(pat, t, re.I)] if m]
    return list(dict.fromkeys(bad))                                   # unique, in order


def fallback_plan(assessment: dict, hits: list, library: list[Exercise], cfg: PlanConfig) -> dict:
    """The same shape, built without the model: for each session, one exercise per flagged region, then the rest."""
    flagged = [rid for rid, r in assessment["regions"].items() if r["level"] in ("moderate", "high")]
    names = {rid: assessment["regions"][rid]["label"] for rid in flagged}
    pools = {rid: [e for e in library if rid in e.regions] for rid in flagged}
    general = [e for e in library if "general" in e.regions]
    rest = [e for e in library]
    weeks, n = [], 0
    for w in range(1, cfg.weeks + 1):
        sessions = []
        for _ in range(cfg.sessions_per_week):
            chosen: list[Exercise] = []
            for rid in flagged:
                if pools[rid]:
                    e = pools[rid][n % len(pools[rid])]
                    if e not in chosen:
                        chosen.append(e)
            for e in general + rest:
                if len(chosen) >= cfg.min_exercises:
                    break
                if e not in chosen:
                    chosen.append(e)
            n += 1
            sessions.append({"exercises": [{"id": e.id, "why": f"Targets: {', '.join(e.regions)}."} for e in chosen[:cfg.max_exercises]]})
        weeks.append({"week": w, "sessions": sessions})
    return {"summary": "Plan assembled from the exercise library without the language model.",
            "findings": [{"region": rid, "what_we_saw": f"{names[rid]} came out {assessment['regions'][rid]['level']} on this video.",
                          "cites": [h.id for h in hits if rid in h.regions][:2]} for rid in flagged],
            "weeks": weeks, "cautions": ["This is an indicative technique pattern, not a diagnosis. Check the plan with a coach or physiotherapist."]}


def make_plan(assessment: dict, hits: list, library: list[Exercise], chat, cfg: PlanConfig | None = None, max_tries: int = 3) -> dict:
    """Ask the model, check the answer, retry with the reasons, fall back to the library plan.

    chat(messages, schema) -> str is any function that returns the model's JSON text (see coach.llm.OllamaChat)."""
    cfg = cfg or PlanConfig()
    problems: list[str] = []
    history: list[list[str]] = []
    if chat is not None:
        for attempt in range(1, max_tries + 1):
            try:
                plan = json.loads(chat(build_messages(assessment, hits, library, cfg, problems or None), plan_schema(cfg)))
                problems = validate_plan(plan, assessment, hits, library, cfg)
            except (json.JSONDecodeError, TypeError, AttributeError) as e:
                plan, problems = None, [f"the reply was not valid JSON of the expected shape ({type(e).__name__})"]
            except Exception as e:                                   # server down, model missing, timeout
                return _finish(fallback_plan(assessment, hits, library, cfg), library, "fallback", [f"model unavailable: {e}"], attempt, history)
            history.append(problems)
            if not problems:
                return _finish(plan, library, "llm", [], attempt, history)
    plan = fallback_plan(assessment, hits, library, cfg)
    return _finish(plan, library, "fallback", problems, len(history), history)


def _finish(plan: dict, library: list[Exercise], source: str, problems: list[str], tries: int, history) -> dict:
    by_id = {e.id: e for e in library}
    used = [e["id"] for w in plan["weeks"] for s in w["sessions"] for e in s["exercises"] if e["id"] in by_id]
    for w in plan["weeks"]:                                           # doses always come from the library, never the model
        for s in w["sessions"]:
            for e in s["exercises"]:
                lib = by_id.get(e["id"])
                if lib:
                    e.update(name=lib.name, how=lib.how, sets=lib.sets, reps=lib.reps, cautions=lib.cautions, reviewed=lib.reviewed)
    return {"plan": plan, "source": source, "problems": problems, "tries": tries, "history": history,
            "unreviewed": sorted({i for i in used if not by_id[i].reviewed}), "disclaimer": DISCLAIMER}
