"""Bowling technique check. Run:  streamlit run app/streamlit_app.py

Everything runs on this computer. The result is an INDICATIVE technique pattern, not a diagnosis."""
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from bowlrisk import analyse, synth
from bowlrisk.app import db, figure
from bowlrisk.coach import library as exlib
from bowlrisk.coach import llm, plan
from bowlrisk.config import load_config
from bowlrisk.rag import cards as kbcards
from bowlrisk.rag import embed, index
from bowlrisk.risk import score

st.set_page_config(page_title="Bowling technique check", layout="wide")
cfg = load_config()
DEMO_FILES = {"thresholds": "evidence/demo_thresholds.yaml", "regions": "evidence/demo_regions.yaml", "kb": "evidence/demo_kb"}


@st.cache_resource(show_spinner=False)
def load_evidence(thresholds, regions, kb_dir, sources, library, chroma_dir, embed_model):
    """Load rules, cards and exercises; build the card index. Returns everything the page needs."""
    specs, region_cfg = score.load_specs(thresholds), score.load_regions(regions)
    source_ids = set(pd.read_csv(sources)["source_id"]) if Path(sources).exists() and "source_id" in pd.read_csv(sources).columns else None
    cards, card_problems = kbcards.load_cards(kb_dir, source_ids if kb_dir != DEMO_FILES["kb"] else None, set(region_cfg))
    lib_path = library if Path(library).exists() else "evidence/exercise_library.template.yaml"
    exercises, lib_problems = exlib.load_library(lib_path, source_ids, set(region_cfg))
    note = ""
    try:
        embedder, eid = embed.OllamaEmbedder(embed_model), f"ollama:{embed_model}"
        embedder.embed(["test"])
    except Exception:
        embedder, eid = embed.HashEmbedder(), "hash"
        note = f"The embedding model '{embed_model}' is not available, so card search uses plain word matching. Run: ollama pull {embed_model}"
    ix = index.ensure_index(cards, chroma_dir, embedder, eid)
    return {"specs": specs, "regions": region_cfg, "cards": cards, "card_problems": card_problems, "exercises": exercises,
            "lib_problems": lib_problems, "lib_path": lib_path, "index": ix, "embed_note": note}


real = Path(cfg.thresholds).exists() and Path(cfg.regions).exists()
demo_mode = not real
ev = load_evidence(cfg.thresholds if real else DEMO_FILES["thresholds"], cfg.regions if real else DEMO_FILES["regions"],
                   cfg.kb_dir if (real and Path(cfg.kb_dir).exists() and list(Path(cfg.kb_dir).glob("*.md"))) else DEMO_FILES["kb"],
                   cfg.sources, cfg.exercise_library, cfg.chroma_dir, cfg.embed_model)


@st.cache_resource
def get_db(path):
    return db.connect(path, check_same_thread=False)


con = get_db(cfg.db_path)

st.title("Bowling technique check")
st.caption("Indicative technique pattern from video. Not a diagnosis and not a prediction of injury.")
if demo_mode:
    st.warning("DEMO MODE: evidence/thresholds.yaml or evidence/regions.yaml was not found, so the app is using made-up bands and "
               "placeholder cards. Nothing shown here comes from a source. Build the evidence pack (M2) to switch this off.")
if not Path("evidence/thresholds_reviewed.txt").exists():
    st.info("The thresholds and exercises have NOT yet been reviewed by a coach or physiotherapist (review pending). "
            "Levels are indicative and some are relative to the project's own 183 clips, not sourced cut-offs.")
for note in (ev["embed_note"], *ev["card_problems"], *ev["lib_problems"]):
    if note:
        st.info(note)

page = st.sidebar.radio("Page", ["Analyse", "History"])


def level_badge(level):
    return {"low": "🟢 low", "moderate": "🟡 moderate", "high": "🔴 high", None: "⚪ not assessed"}[level]


def show_plan(res):
    p = res["plan"]
    st.caption(f"Written by: {'the local language model' if res['source'] == 'llm' else 'the exercise library (no model)'}"
               + (f", after {res['tries']} attempt(s)" if res["source"] == "llm" else ""))
    if res["source"] == "fallback" and res["problems"]:
        st.caption("Why not the model: " + "; ".join(res["problems"][:3]))
    if res["unreviewed"]:
        st.warning("These exercises have not been reviewed by a coach or physiotherapist: " + ", ".join(res["unreviewed"]))
    st.write(p["summary"])
    for f in p["findings"]:
        st.markdown(f"**{ev['regions'].get(f['region'], {}).get('label', f['region'])}**: {f['what_we_saw']}"
                    + (f"  _(evidence: {', '.join(f['cites'])})_" if f["cites"] else ""))
    for w in p["weeks"]:
        st.subheader(f"Week {w['week']}")
        for k, s in enumerate(w["sessions"], 1):
            with st.expander(f"Session {k}"):
                for e in s["exercises"]:
                    st.markdown(f"**{e['name']}** — {e['sets']} × {e['reps']}  \n{e['how']}  \n_{e['why']}_"
                                + (f"  \nCaution: {e['cautions']}" if e.get("cautions") else ""))
    for c in p["cautions"]:
        st.caption(c)
    st.caption(res["disclaimer"])


def show_result(r):
    a = r["assessment"]
    left, right = st.columns([3, 2])
    with left:
        st.plotly_chart(figure.heat_figure(a["regions"], ev["regions"], r["hand"]))
        st.caption("A generic body, not the bowler's own pose. Colour shows the level for each region; the label says it in words.")
    with right:
        st.metric("Indicative score (0 to 100)", "—" if a["score"] is None else a["score"])
        st.progress(0 if a["score"] is None else a["score"] / 100)
        st.write(f"Overall: **{level_badge(a['overall'])}**  ·  confidence: **{a['confidence']}**  ·  {r['n_deliveries']} deliveries")
        for rid, reg in a["regions"].items():
            line = f"**{reg['label']}**: {level_badge(reg['level'])}"
            if reg["level"] in ("moderate", "high"):
                line += ("  \nPattern some studies link with: " + "; ".join(reg["injury_types"])) if reg["injury_types"] \
                    else "  \nNo injury type is claimed for this region."
            elif reg["level"] is None and r["view"] == "back":
                line += "  \nNot assessed: the metrics for this region need a side view, and this is a back view."
            st.markdown(line)
        for n in a["notes"]:
            st.caption("• " + n)
        st.caption(a["disclaimer"])
    with st.expander("Metrics (median over the clip)"):
        rows = [{"metric": k, "value": None if m["value"] is None else round(m["value"], 1), "level": m["level"] or "—",
                 "basis": m["basis"], "near a band edge": m["borderline"], "evidence grade": m["evidence"], "region": m["region"]}
                for k, m in a["metrics"].items()]
        st.dataframe(pd.DataFrame(rows), hide_index=True)
    with st.expander("Each delivery"):
        st.dataframe(r["per_delivery"].drop(columns=["detail"]), hide_index=True)
    ok = r["drift"][r["drift"]["note"] == ""] if len(r["drift"]) else r["drift"]
    with st.expander("Change across the clip (first versus last deliveries)"):
        if len(ok):
            st.dataframe(ok[["metric", "early", "late", "effect", "noise", "z", "drifts", "toward_riskier"]].round(2), hide_index=True)
            st.caption("Shows that technique changed, not that the bowler is tired.")
        else:
            st.write("Needs at least 12 deliveries with a metric to compare the first 6 with the last 6 (a clip of a few overs). "
                     "Nothing is shown for a single delivery.")
    with st.expander("A metric across the deliveries"):
        shown = [k for k in ev["specs"] if k in r["deliveries"] and r["deliveries"][k].notna().any()]
        if shown:
            m = st.selectbox("Metric", shown)
            st.line_chart(r["deliveries"].set_index("delivery")[m])
    if r["flags"]:
        with st.expander("Warnings from the analysis"):
            for f in r["flags"]:
                st.write("• " + f)


if page == "Analyse":
    with st.form("input"):
        c1, c2, c3 = st.columns(3)
        view = c1.selectbox("Camera view", ["back", "side", "front"])
        hand = c2.selectbox("Bowling arm", ["right", "left"])
        label = c3.text_input("Bowler label (no real names needed)", "bowler1")
        up = st.file_uploader("Video (up to 10 minutes)", type=["mp4", "mov", "m4v"])
        consent = st.checkbox("I have the right to use this video, and the person in it (or a parent or guardian) agreed.")
        go = st.form_submit_button("Analyse video")
    if go:
        if up is None or not consent:
            st.error("Choose a video and tick the box first.")
        else:
            tmp = Path(tempfile.mkdtemp())
            src = tmp / up.name
            src.write_bytes(up.getbuffer())
            ds = pd.read_csv(cfg.dataset_metrics) if Path(cfg.dataset_metrics).exists() else None
            try:
                with st.status("Finding the deliveries and measuring technique. This can take several minutes.") as s:
                    r = analyse.analyse_video(src, view, hand, pose_model=cfg.pose_model, model_name=cfg.pose_model_name,
                                              specs=ev["specs"], regions=ev["regions"], out_dir=tmp, clip_id="upload",
                                              bowler_id=label, dataset=ds, max_minutes=cfg.max_upload_minutes)
                    s.update(label="Done", state="complete")
                st.session_state.update(result=r, clip_name=up.name, label=label, plan=None, demo=demo_mode)
            except Exception as e:
                st.error(f"Could not analyse this video: {e}")
    if st.button("Try a simulated bowler (no video needed)"):
        spec = synth.Spec(view=view, lat_ffc_deg=30, lat_rel_deg=44, knee_ffc_deg=152)
        gap, parts = synth.idle(spec, 8.0), []
        for k in range(8):
            parts += [synth.delivery(synth.Spec(view=spec.view, lat_ffc_deg=26 + 1.5 * k, lat_rel_deg=40 + 1.5 * k, knee_ffc_deg=152, seed=k))[0], gap]
        full = synth.concat([gap] + parts)
        r = analyse.analyse_clip(synth.as_runner(full), full.n_frames, 60.0, spec.view, "right", specs=ev["specs"], regions=ev["regions"],
                                 out_dir=tempfile.mkdtemp(), clip_id="simulated", bowler_id="simulated")
        st.session_state.update(result=r, clip_name="simulated bowler", label="simulated", plan=None, demo=True)
    r = st.session_state.get("result")
    if r is not None:
        if not r["ok"]:
            st.error(r["reason"])
        else:
            if st.session_state.get("demo"):
                st.warning("This result uses demo bands or simulated data. It is not a real assessment.")
            show_result(r)
            st.header("Training plan")
            if st.button("Write a 2-week plan"):
                chat = llm.OllamaChat(cfg.llm_model)
                ok, msg = chat.check()
                if not ok:
                    st.info(msg + " A plan will be built from the exercise library instead.")
                hits = index.retrieve_for(r["assessment"], ev["index"])
                with st.spinner("Writing and checking the plan"):
                    st.session_state["plan"] = plan.make_plan(r["assessment"], hits, ev["exercises"], chat if ok else None)
                st.session_state["hits"] = hits
            if st.session_state.get("plan"):
                show_plan(st.session_state["plan"])
                with st.expander("Evidence cards the plan may cite"):
                    for h in st.session_state.get("hits", []):
                        st.markdown(f"**{h.id}**: {h.title}  \n{h.text}  \n_Limits: {h.limits}_")
            if st.button("Save this session"):
                sid = db.save_session(con, label=st.session_state["label"], clip_name=st.session_state["clip_name"], view=r["view"],
                                      hand=r["hand"], assessment=r["assessment"],
                                      plan=st.session_state.get("plan"), demo=bool(st.session_state.get("demo")))
                st.success(f"Saved as session {sid}.")
else:
    rows = db.list_sessions(con)
    if not rows:
        st.write("No saved sessions yet.")
    else:
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        sid = st.number_input("Open session", min_value=1, value=rows[0]["id"], step=1)
        s = db.get_session(con, int(sid))
        if s:
            if s["demo"]:
                st.warning("Saved from demo mode or simulated data.")
            a = s["assessment"]
            st.write(f"{s['label']} · {s['clip_name']} · overall {a['overall']} · score {a['score']} · confidence {a['confidence']}")
            st.plotly_chart(figure.heat_figure(a["regions"], ev["regions"], s["hand"] or "right"))
            if s["plan"]:
                show_plan(s["plan"])
            if st.button("Delete this session"):
                db.delete_session(con, int(sid))
                st.rerun()
