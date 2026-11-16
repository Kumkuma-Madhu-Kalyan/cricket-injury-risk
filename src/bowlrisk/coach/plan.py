"""A short starter routine, with the exercises chosen by fixed rules in code and the explanation written by a local model.

Design (changed 2026-11-17 after the owner's decision D5):
- The exercises, the weeks, the sessions and every dose (sets, repetitions, how) come from the library by fixed rules
  (build_schedule). The language model never chooses an exercise and never writes a dose.
- The model only writes the explanation: a one-sentence summary, one finding per flagged region, and cautions. It is given
  levels, not measured values, and only the evidence cards that match the flagged region and metric.
- Plain code checks the model's text (validate_plan) and rejects it if any check fails; the model is asked again with the
  reasons, up to max_tries, then a fixed-text plan is used. The checks include: no number other than 0 to 12, no
  preventive or diagnostic wording, citations only from cards that match the region and metric, one finding per region.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

from .library import Exercise

DISCLAIMER = ("Indicative technique pattern from video, not a diagnosis and not a prediction of injury. "
              "Talk to a qualified coach or physiotherapist before changing training, and stop if anything hurts.")
PLAN_NOTE = ("General strength and control work that coaches and physios commonly use. It is not treatment and has not been shown "
             "to prevent injury. Stop if anything hurts and speak to a physiotherapist or doctor.")
FIXED_CAUTIONS = [
    "This is a starter routine, not a training programme. Do not change your bowling load because of it.",
    "The exercises have not been reviewed by a coach or physiotherapist. Check the plan with one before you start.",
]


@dataclass
class PlanConfig:
    weeks: int = 2
    sessions_per_week: int = 3
    min_exercises: int = 4
    max_exercises: int = 6
    target_exercises: int = 5


# words that make an evidence card relevant to a flagged metric (used together with the card's regions)
METRIC_WORDS = {
    "shoulder_rot_2d_deg": ("rotation", "counter-rotation", "mixed action", "shoulder alignment"),
    "shoulder_rot_3d_deg": ("rotation", "counter-rotation", "mixed action", "shoulder alignment"),
    "lat_flex_ffc_deg": ("lateral", "side flexion", "side-flexion", "side bend", "side of the body", "opposite the bowling arm", "trunk"),
    "lat_flex_release_deg": ("lateral", "side flexion", "side-flexion", "side bend", "side of the body", "opposite the bowling arm", "trunk"),
}


def relevant_hits(assessment: dict, hits: list, region: str) -> list:
    """Cards that may be cited for a region: the card lists the region AND mentions a word tied to one of the flagged metrics.
    A flagged metric with no word list falls back to the region alone."""
    reg = assessment["regions"].get(region)
    if not reg:
        return []
    words: list[str] = []
    for m in reg["metrics"]:
        if m in METRIC_WORDS:
            words += METRIC_WORDS[m]
        else:
            return [h for h in hits if region in h.regions]
    return [h for h in hits if region in h.regions and any(w in f"{h.title} {h.text}".lower() for w in words)]


def plan_schema(cfg: PlanConfig) -> dict:
    """JSON shape handed to Ollama. The model writes text only; weeks and exercises are built by code."""
    return {"type": "object", "required": ["summary", "findings", "cautions"], "properties": {
        "summary": {"type": "string"},
        "findings": {"type": "array", "items": {"type": "object", "required": ["region", "what_we_saw", "cites"], "properties": {
            "region": {"type": "string"}, "what_we_saw": {"type": "string"},
            "cites": {"type": "array", "items": {"type": "string"}}}}},
        "cautions": {"type": "array", "items": {"type": "string"}}}}


def _basis(m: dict) -> str:
    return ("relative to the other deliveries in this project, not a sourced limit" if m.get("basis") == "percentile"
            else "against a laboratory reference band (from laboratory studies, not directly comparable)")


def _plain_note(note: str) -> str:
    """The analysis notes contain numbers ('frame rate below 50', 'at least 5'); the model must see none, so it cannot copy them."""
    if "frame rate" in note:
        return "the frame rate is low, so event timing is coarse"
    if "deliveries" in note:
        return "only a few deliveries were analysed, so this is not a pattern"
    return re.sub(r"\s*\d+(?:\.\d+)?\s*", " ", note).strip()


def facts(assessment: dict) -> dict:
    """The only facts the model may talk about: levels and their basis. No measured values and no score."""
    regs = {}
    for rid, r in assessment["regions"].items():
        if r["level"] in ("moderate", "high"):
            regs[rid] = {"label": r["label"], "level": r["level"],
                         "metrics": [{"name": n, "level": assessment["metrics"][n]["level"],
                                      "level_basis": _basis(assessment["metrics"][n]),
                                      "evidence_grade": assessment["metrics"][n]["evidence"],
                                      "borderline": assessment["metrics"][n]["borderline"]} for n in r["metrics"]]}
    return {"overall_level": assessment["overall"], "confidence": assessment["confidence"], "flagged_regions": regs,
            "notes": [_plain_note(n) for n in assessment["notes"]]}


SYSTEM = """You write a short, careful note for a cricket fast bowler from video analysis results. The exercises are chosen by other software; you only explain.
Rules you must follow:
- Use ONLY the facts given. Do not add numbers, angles, injuries, studies or advice that are not given. Write no digits at all.
- This is an indicative technique pattern, not a diagnosis. Never say the bowler has or will get an injury.
- Do not name any injury or injury type (the app shows those separately). Never say an exercise prevents injury, protects against injury or reduces the risk of injury.
- 'summary': one plain sentence about the overall pattern, and that confidence is as given.
- 'findings': exactly one entry for each flagged region, never two for the same region, even if several metrics are flagged in that
  region: combine them into that one entry. One plain sentence. If a level_basis says
  "relative", say the level is relative to the other deliveries in this project, not a limit. 'cites' may contain ONLY ids from that
  region's evidence list; use [] if the list is empty.
- 'cautions': one or two short plain sentences."""


def build_messages(assessment: dict, hits: list, library: list[Exercise], cfg: PlanConfig,
                   problems: list[str] | None = None) -> list[dict]:
    f = facts(assessment)
    ev = {rid: [{"id": h.id, "title": h.title, "text": h.text} for h in relevant_hits(assessment, hits, rid)]
          for rid in f["flagged_regions"]}
    user = (f"FACTS:\n{json.dumps(f, indent=1)}\n\nEVIDENCE you may cite, by region (cite by id):\n{json.dumps(ev, indent=1)}\n\n"
            "Return the JSON now.")
    if problems:
        user += "\n\nYour previous answer was rejected for these reasons. Fix them:\n- " + "\n- ".join(problems)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


_NUM = re.compile(r"\d+(?:\.\d+)?")
_FORBIDDEN = [r"\byou (have|had|will get|are going to get|will suffer)\b", r"\bwill (get|become|be) injured\b",
              r"\bguarantee", r"\bdefinitely\b", r"\bcertainly\b", r"\bdiagnos(e|ed|is) (of|with|you)\b", r"\d+\s*%",
              # added after reading plans: the exercises are "not proven to prevent injury", so no preventive claims
              r"\bprevent(s|ing|ion)?\b", r"\breduc(e|es|ing) (the |your |overall )?(risk|chance|likelihood|injur)",
              r"\bprotect(s|ing)? (you |the bowler )?against\b"]


def _allowed_numbers(_facts: dict | None = None) -> set[str]:
    """Only the small whole numbers 0 to 12 (weeks, sessions, counts). Angles, scores and percentages may not appear in plan text."""
    return {str(i) for i in range(0, 13)}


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
    ex = {e.id: e for e in library}
    seen: list[str] = []
    for f in plan.get("findings", []):
        r = f.get("region")
        seen.append(r)
        if r not in flagged:
            bad.append(f"finding for region '{r}' which was not flagged")
            continue
        ok_ids = {h.id for h in relevant_hits(assessment, hits, r)}
        bad += [f"cites '{c}' which is not an allowed card for '{r}'; allowed ids: {sorted(ok_ids) or 'none, so use []'}"
                for c in f.get("cites", []) if c not in ok_ids]
    bad += [f"two findings for region '{r}'" for r in dict.fromkeys(seen) if seen.count(r) > 1]
    bad += [f"no finding for flagged region '{r}'" for r in sorted(flagged - set(seen))]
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
    allowed = _allowed_numbers()
    for t in _texts(plan):
        bad += [f"number '{n}' in the text is not allowed (no angles, scores or percentages)" for n in _NUM.findall(t) if n not in allowed]
        bad += [f"forbidden wording: '{m.group(0)}'" for pat in _FORBIDDEN for m in [re.search(pat, t, re.I)] if m]
    return list(dict.fromkeys(bad))                                   # unique, in order


def build_schedule(assessment: dict, library: list[Exercise], cfg: PlanConfig) -> list[dict]:
    """The weeks and sessions, chosen by fixed rules (no model):
    1. Only exercises with default_plan true, and only from their min_week on (progression).
    2. Each session starts with the general warm-up if the library has one.
    3. Then one exercise for each flagged region, taking turns through that region's exercises from session to session.
    4. Then more exercises, taking turns through those of the flagged regions (or, with nothing flagged, of every region)
       until target_exercises is reached (never fewer than min_exercises if the library allows, never more than max_exercises).
    No exercise repeats within a session, and the starting point moves every session so that sessions differ."""
    flagged = [rid for rid, r in assessment["regions"].items() if r["level"] in ("moderate", "high")]
    regions_for_rest = flagged or list(assessment["regions"])
    weeks, n = [], 0
    for w in range(1, cfg.weeks + 1):
        usable = [e for e in library if e.default_plan and e.min_week <= w]
        warm = [e for e in usable if e.id == "dynamic_warmup"]
        sessions = []
        for _ in range(cfg.sessions_per_week):
            chosen: list[Exercise] = list(warm)

            def take(pool: list[Exercise], start: int) -> None:
                for i in range(len(pool)):
                    e = pool[(start + i) % len(pool)]
                    if e not in chosen and len(chosen) < cfg.max_exercises:
                        chosen.append(e)
                        return

            for rid in flagged:
                take([e for e in usable if rid in e.regions and e not in warm], n)
            rest = [e for e in usable if e not in warm and any(r in e.regions for r in regions_for_rest)]
            k = 0
            while len(chosen) < cfg.target_exercises and k <= len(rest):
                take(rest, n + k)
                k += 1
            for e in usable:                                           # a tiny library: still reach the minimum if possible
                if len(chosen) >= cfg.min_exercises:
                    break
                if e not in chosen:
                    chosen.append(e)
            n += 1
            sessions.append({"exercises": [{"id": e.id, "why": f"General {', '.join(e.regions)} strength and control work."}
                                           for e in chosen[:cfg.max_exercises]]})
        weeks.append({"week": w, "sessions": sessions})
    return weeks


def fallback_text(assessment: dict, hits: list) -> dict:
    """The text parts, written without the model."""
    flagged = [rid for rid, r in assessment["regions"].items() if r["level"] in ("moderate", "high")]
    findings = []
    for rid in flagged:
        reg = assessment["regions"][rid]
        rel = any(assessment["metrics"][m].get("basis") == "percentile" for m in reg["metrics"])
        findings.append({"region": rid,
                         "what_we_saw": (f"{reg['label']} came out {reg['level']}"
                                         + (", relative to the other deliveries in this project." if rel else ".")),
                         "cites": [h.id for h in relevant_hits(assessment, hits, rid)][:2]})
    return {"summary": "Plan assembled from the exercise library without the language model.", "findings": findings, "cautions": []}


def fallback_plan(assessment: dict, hits: list, library: list[Exercise], cfg: PlanConfig) -> dict:
    p = fallback_text(assessment, hits)
    p["weeks"] = build_schedule(assessment, library, cfg)
    return p


def make_plan(assessment: dict, hits: list, library: list[Exercise], chat, cfg: PlanConfig | None = None, max_tries: int = 3) -> dict:
    """Ask the model for the text, check it, retry with the reasons, fall back to fixed text. The schedule is always built by code.

    chat(messages, schema) -> str is any function that returns the model's JSON text (see coach.llm.OllamaChat)."""
    cfg = cfg or PlanConfig()
    schedule = build_schedule(assessment, library, cfg)
    problems: list[str] = []
    history: list[list[str]] = []
    if chat is not None:
        for attempt in range(1, max_tries + 1):
            try:
                text = json.loads(chat(build_messages(assessment, hits, library, cfg, problems or None), plan_schema(cfg)))
                plan = {"summary": text["summary"], "findings": text["findings"], "cautions": text["cautions"], "weeks": schedule}
                problems = validate_plan(plan, assessment, hits, library, cfg)
            except (json.JSONDecodeError, TypeError, AttributeError, KeyError) as e:
                plan, problems = None, [f"the reply was not valid JSON of the expected shape ({type(e).__name__})"]
            except Exception as e:                                   # server down, model missing, timeout
                p = fallback_plan(assessment, hits, library, cfg)
                return _finish(p, library, "fallback", [f"model unavailable: {e}"], attempt, history)
            history.append(problems)
            if not problems:
                return _finish(plan, library, "llm", [], attempt, history)
    return _finish(fallback_plan(assessment, hits, library, cfg), library, "fallback", problems, len(history), history)


def _finish(plan: dict, library: list[Exercise], source: str, problems: list[str], tries: int, history) -> dict:
    by_id = {e.id: e for e in library}
    used = [e["id"] for w in plan["weeks"] for s in w["sessions"] for e in s["exercises"] if e["id"] in by_id]
    for w in plan["weeks"]:                                           # doses always come from the library, never the model
        for s in w["sessions"]:
            for e in s["exercises"]:
                lib = by_id.get(e["id"])
                if lib:
                    e.update(name=lib.name, how=lib.how, sets=lib.sets, reps=lib.reps, cautions=lib.cautions, reviewed=lib.reviewed)
    plan["cautions"] = list(plan.get("cautions", [])) + FIXED_CAUTIONS
    plan["sessions_per_week"] = len(plan["weeks"][0]["sessions"]) if plan["weeks"] else 0
    return {"plan": plan, "source": source, "problems": problems, "tries": tries, "history": history,
            "unreviewed": sorted({i for i in used if not by_id[i].reviewed}), "disclaimer": DISCLAIMER, "note": PLAN_NOTE}
