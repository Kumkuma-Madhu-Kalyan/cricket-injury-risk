"""Add one manifest row per newly downloaded YouTube clip.  Run from the repository root."""
import datetime as dt
import sys

from bowlrisk.ingest import manifest

MANIFEST = "data/manifest.csv"
INFO_DIR = "data/raw/yt"

rows = manifest.read(MANIFEST)
known = {r["clip_id"] for r in rows}
new = manifest.rows_from_ytdlp(INFO_DIR, known, dt.date.today().isoformat())
manifest.write(MANIFEST, rows + new)
print(f"added {len(new)} rows; manifest now has {len(rows) + len(new)}")
problems = manifest.validate(manifest.read(MANIFEST))
print("\n".join(problems) if problems else "manifest valid")
sys.exit(1 if problems else 0)
