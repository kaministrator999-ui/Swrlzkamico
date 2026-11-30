"""Forward entry-page inheritance for released UI39; preserve UI34 history."""
from pathlib import Path
import ovh_approved_studio_chrome as previous

APPROVED = "013d6909e2cffb5c54972908e68b4e836896ea13490a694bb21eb33b224f17d4"
CSS = Path(__file__).resolve().parents[1] / "runtime" / "model_tools_forward_ui37.css"

def apply(html: str) -> str:
    if previous.digest(html) == APPROVED:
        return html
    html = previous.apply(html)
    css = CSS.read_text(encoding="utf-8")
    if "</style" in css.lower() or html.count("</head>") != 1 or "swrlzModelToolsUI38" in html:
        raise ValueError("Unexpected UI39 source boundary")
    result = html.replace("</head>", '<style id="swrlzModelToolsUI38">'+css+'</style></head>', 1)
    if previous.digest(result) != APPROVED:
        raise ValueError("UI39 generation diverged from production")
    return result
