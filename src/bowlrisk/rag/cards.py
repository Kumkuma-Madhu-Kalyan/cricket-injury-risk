"""Knowledge-base cards: short notes, in your own words, each tied to one source you opened.

A card is a Markdown file with a small header between two '---' lines:

    ---
    id: farhart2023-force
    title: Landing force and lumbar injury
    source: farhart2023          # an id in evidence/sources.csv
    kind: review                 # review | case | guidance
    injury_types: ["lumbar bone stress injury (stress reaction or stress fracture)"]
    regions: [lower_back]
    limits: "Group-level finding, not a prediction for one bowler."
    ---
    The note itself, 20 to 300 words, in your own words.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REQUIRED = ["id", "title", "source", "kind", "injury_types", "regions", "limits"]
KINDS = {"review", "case", "guidance"}
MIN_WORDS, MAX_WORDS = 20, 300


@dataclass
class Card:
    id: str
    title: str
    source: str
    kind: str
    injury_types: list[str]
    regions: list[str]
    limits: str
    body: str
    path: str = ""
    problems: list[str] = field(default_factory=list)


def parse_card(text: str, path: str = "") -> Card:
    m = re.match(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", text, re.S)
    if not m:
        raise ValueError(f"{path}: the card must start with a header between two '---' lines")
    head = yaml.safe_load(m.group(1)) or {}
    missing = [k for k in REQUIRED if k not in head]
    if missing:
        raise ValueError(f"{path}: header is missing {', '.join(missing)}")
    return Card(id=str(head["id"]), title=str(head["title"]), source=str(head["source"]), kind=str(head["kind"]),
                injury_types=[str(x) for x in (head["injury_types"] or [])], regions=[str(x) for x in (head["regions"] or [])],
                limits=str(head["limits"] or ""), body=m.group(2).strip(), path=path)


def check_card(c: Card, source_ids: set[str] | None = None, region_ids: set[str] | None = None) -> list[str]:
    out = []
    if c.kind not in KINDS:
        out.append(f"kind '{c.kind}' is not one of {sorted(KINDS)}")
    n = len(c.body.split())
    if not MIN_WORDS <= n <= MAX_WORDS:
        out.append(f"body has {n} words; keep it between {MIN_WORDS} and {MAX_WORDS}")
    if not c.limits.strip():
        out.append("limits is empty: say what this source does NOT show")
    if source_ids is not None and c.source not in source_ids:
        out.append(f"source '{c.source}' is not in sources.csv")
    if region_ids is not None:
        out += [f"region '{r}' is not in regions.yaml" for r in c.regions if r not in region_ids]
    if not c.injury_types and not c.regions:
        out.append("needs at least one injury type or region, or it can never be retrieved")
    if Path(c.path).stem and Path(c.path).stem != c.id:
        out.append(f"file name should be {c.id}.md")
    return out


def load_cards(directory, source_ids: set[str] | None = None, region_ids: set[str] | None = None):
    """Return (cards, problems). Cards with problems are left out, so a bad card never reaches the coach."""
    cards, problems, seen = [], [], set()
    for p in sorted(Path(directory).glob("*.md")):
        try:
            c = parse_card(p.read_text(encoding="utf-8"), str(p))
        except ValueError as e:
            problems.append(str(e))
            continue
        issues = check_card(c, source_ids, region_ids)
        if c.id in seen:
            issues.append("duplicate id")
        seen.add(c.id)
        if issues:
            problems += [f"{p.name}: {i}" for i in issues]
        else:
            cards.append(c)
    return cards, problems
