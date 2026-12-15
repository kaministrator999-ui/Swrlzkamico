"""Candidate: insert Drive models into existing My Projects closure. Not sealed."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ANCHOR = "/* SE529_MY_PROJECTS_BROWSER_UI_END */"

def apply(html):
    assert html.count(ANCHOR) == 1, "My Projects integration anchor changed"
    runtime = (ROOT / "runtime/project_google_drive_candidate.js").read_text("utf-8")
    assert "</script" not in runtime.lower()
    return html.replace(ANCHOR, ANCHOR + "\n" + runtime, 1)
