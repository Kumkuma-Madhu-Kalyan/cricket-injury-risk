"""The exercise library. The coach may only pick from this list; it may not invent exercises or doses.

evidence/exercise_library.yaml:

    - id: side_plank
      name: Side plank
      regions: [lower_back]          # regions from regions.yaml, or 'general'
      how: "Plain-words instructions."
      sets: 3
      reps: "20 to 30 seconds each side"
      source: null                   # an id in sources.csv if a source you opened supports it
      reviewed: false                # true only after a coach or physiotherapist has looked at it
      cautions: "Stop if it causes pain."
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass
class Exercise:
    id: str
    name: str
    regions: list[str]
    how: str
    sets: int
    reps: str
    source: str | None = None
    reviewed: bool = False
    cautions: str = ""
    min_week: int = 1            # earliest plan week the fixed rules may use it (progression)
    default_plan: bool = True    # False: never put it in an automatic plan (needs a clinician's clearance)


def load_library(path, source_ids: set[str] | None = None, region_ids: set[str] | None = None):
    """Return (exercises, problems). An entry with a problem is left out."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []
    out, problems, seen = [], [], set()
    for i, d in enumerate(raw):
        where = f"entry {i + 1} ({d.get('id', '?') if isinstance(d, dict) else '?'})"
        try:
            e = Exercise(id=str(d["id"]), name=str(d["name"]), regions=[str(r) for r in d["regions"]], how=str(d["how"]),
                         sets=int(d["sets"]), reps=str(d["reps"]), source=d.get("source"), reviewed=bool(d.get("reviewed", False)),
                         cautions=str(d.get("cautions") or ""), min_week=int(d.get("min_week", 1)),
                         default_plan=bool(d.get("default_plan", True)))
        except (KeyError, TypeError, ValueError) as err:
            problems.append(f"{where}: missing or invalid field ({err})")
            continue
        issues = []
        if e.id in seen:
            issues.append("duplicate id")
        if e.sets < 1:
            issues.append("sets must be 1 or more")
        if e.source and source_ids is not None and e.source not in source_ids:
            issues.append(f"source '{e.source}' is not in sources.csv")
        if region_ids is not None:
            issues += [f"region '{r}' is not in regions.yaml" for r in e.regions if r != "general" and r not in region_ids]
        seen.add(e.id)
        if issues:
            problems += [f"{where}: {x}" for x in issues]
        else:
            out.append(e)
    return out, problems
