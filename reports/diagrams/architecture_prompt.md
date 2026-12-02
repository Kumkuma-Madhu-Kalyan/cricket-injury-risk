# Prompt for drawing the architecture diagram

Paste everything inside the block into the AI tool.

```text
Create a clean, professional software architecture diagram.

TITLE: Cricket Fast-Bowling Injury-Risk Platform: System Architecture
SUBTITLE: Runs fully on one laptop. No cloud.

STYLE
- Landscape 16:9, white background, flat modern design, like a software reference architecture.
- Rounded boxes grouped inside lightly coloured containers, one simple icon per box.
- Dark text, large sans-serif font, thin arrows, plenty of white space.
- No crossing arrows, no 3D effects, no cartoon people, no cloud-provider logos.
- Spell every label exactly as written. Do not add, rename or remove components.

LAYOUT: three columns, with one data strip across the bottom.

LEFT container "User (web browser)"
- Upload video, consent, pain question
- Results: score, levels, heat map
- Video beside moving 3D body (Three.js)

MIDDLE container, top "Web app (Streamlit)"
- Streamlit app

MIDDLE container, bottom "Coaching (on request)"
- Evidence search (ChromaDB, nomic-embed-text)
- Exercise plan chosen by fixed rules
- Short summary written by Llama 3.1 8B (Ollama)
- Code checks on the AI text

RIGHT container "Analysis engine (Python library: bowlrisk)", six steps in a vertical chain
1. Video preparation (ffmpeg, OpenCV)
2. Pose estimation, 33 body points (MediaPipe)
3. Cleaning and smoothing (SciPy)
4. Delivery and key-moment detection
5. Technique measurements
6. Rule-based scoring: low, moderate, high

BOTTOM strip "Local data on the laptop" (document and database icons)
- Scoring rules (YAML)
- Reference measurements, 183 clips (CSV)
- 54 evidence cards
- 18 exercises (YAML)
- Saved sessions (SQLite)

ARROWS (solid)
- User to Streamlit app, label "video"
- Streamlit app to step 1
- Step 1 down to step 6 in order
- Step 6 back to Streamlit app, label "levels and score"
- Streamlit app to User, label "results"
- Streamlit app to Coaching and back, label "plan"

ARROWS (dashed, from data)
- Scoring rules and Reference measurements to step 6
- 54 evidence cards to Evidence search
- 18 exercises to Exercise plan
- Saved sessions to and from Streamlit app
```

If the picture comes out with misspelt or missing labels (common with image generators), send the same prompt to a chat assistant and
add: "Give me this as draw.io XML (or Mermaid code), not as a picture." That keeps the text exact and lets you move boxes yourself.
