"""A 3D body with the at-risk regions coloured. It is a generic figure, not the bowler's own pose."""
from __future__ import annotations

import plotly.graph_objects as go

COLOURS = {"low": "#2e7d32", "moderate": "#f9a825", "high": "#c62828", None: "#9e9e9e"}
WORDS = {"low": "low", "moderate": "moderate", "high": "high", None: "not assessed"}


def body_joints(hand: str = "right") -> dict[str, tuple[float, float, float]]:
    """Joint positions (x sideways, y up, z toward the camera) of a standing figure. The front leg is the one
    opposite the bowling arm, so it swaps sides for a left-hander."""
    s = 1.0 if hand == "right" else -1.0           # right-hander: front leg is the left leg, drawn on +x
    j = {"head": (0, 1.72, 0), "neck": (0, 1.52, 0), "mid_shoulder": (0, 1.45, 0), "mid_hip": (0, 0.95, 0)}
    for name, side in (("front", s), ("back", -s)):
        j[f"{name}_shoulder"] = (0.20 * side, 1.45, 0)
        j[f"{name}_elbow"] = (0.26 * side, 1.15, 0)
        j[f"{name}_wrist"] = (0.28 * side, 0.88, 0)
        j[f"{name}_hip"] = (0.10 * side, 0.95, 0)
        j[f"{name}_knee"] = (0.11 * side, 0.50, 0.04)
        j[f"{name}_ankle"] = (0.11 * side, 0.08, 0)
    return j


SEGMENTS = [("head", "neck"), ("neck", "mid_shoulder"), ("mid_shoulder", "mid_hip"),
            ("front_shoulder", "mid_shoulder"), ("back_shoulder", "mid_shoulder"),
            ("front_shoulder", "front_elbow"), ("front_elbow", "front_wrist"),
            ("back_shoulder", "back_elbow"), ("back_elbow", "back_wrist"),
            ("front_hip", "mid_hip"), ("back_hip", "mid_hip"),
            ("front_hip", "front_knee"), ("front_knee", "front_ankle"),
            ("back_hip", "back_knee"), ("back_knee", "back_ankle")]


def heat_figure(regions: dict, region_cfg: dict, hand: str = "right") -> go.Figure:
    """regions: the 'regions' part of an assessment. region_cfg: regions.yaml (each region lists its 'joints')."""
    j = body_joints(hand)
    level_of_joint_pair = {}
    for rid, cfg in region_cfg.items():
        joints = set(cfg.get("joints") or [])
        lvl = (regions.get(rid) or {}).get("level")
        for a, b in SEGMENTS:
            if a in joints and b in joints:
                level_of_joint_pair[(a, b)] = (rid, lvl)
    fig = go.Figure()
    for a, b in SEGMENTS:
        rid, lvl = level_of_joint_pair.get((a, b), (None, None))
        in_region = rid is not None
        fig.add_trace(go.Scatter3d(
            x=[j[a][0], j[b][0]], y=[j[a][2], j[b][2]], z=[j[a][1], j[b][1]], mode="lines",
            line=dict(width=14 if in_region else 5, color=COLOURS[lvl] if in_region else "#607d8b"),
            hoverinfo="skip", showlegend=False))
    for rid, cfg in region_cfg.items():
        pts = [j[n] for n in cfg.get("joints") or [] if n in j]
        if not pts:
            continue
        lvl = (regions.get(rid) or {}).get("level")
        cx, cy, cz = (sum(p[i] for p in pts) / len(pts) for i in range(3))
        label = f"{cfg.get('label', rid)}: {WORDS[lvl]}"
        fig.add_trace(go.Scatter3d(x=[cx], y=[cz], z=[cy], mode="markers+text", text=[label], textposition="middle right",
                                   marker=dict(size=16, color=COLOURS[lvl], opacity=0.55, line=dict(width=1, color="#263238")),
                                   name=label, hovertext=[label], hoverinfo="text"))
    fig.add_trace(go.Scatter3d(x=[v[0] for v in j.values()], y=[v[2] for v in j.values()], z=[v[1] for v in j.values()],
                               mode="markers", marker=dict(size=3, color="#37474f"), hoverinfo="skip", showlegend=False))
    fig.update_layout(scene=dict(xaxis=dict(visible=False, range=[-0.8, 0.8]), yaxis=dict(visible=False, range=[-0.5, 0.5]),
                                 zaxis=dict(visible=False, range=[0, 1.9]), aspectmode="manual", aspectratio=dict(x=0.8, y=0.5, z=1.6),
                                 camera=dict(eye=dict(x=1.0, y=-1.5, z=0.45), center=dict(x=0, y=0, z=-0.05))),
                      margin=dict(l=0, r=0, t=0, b=0), height=520, legend=dict(orientation="h", y=-0.02))
    return fig
