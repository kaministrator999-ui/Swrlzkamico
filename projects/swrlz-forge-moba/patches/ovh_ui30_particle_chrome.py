"""Forward-only approved Particle Studio chrome. Apply after UI26."""
from pathlib import Path
STYLE_ID = "swrlzParticleChromeUI30"
CSS = Path(__file__).resolve().parents[1] / "runtime" / "particle_chrome_forward_ui30.css"


def apply(html: str) -> str:
    css = CSS.read_text(encoding="utf-8")
    if "</style" in css.lower():
        raise ValueError("Unexpected closing style in particle chrome")
    if html.count("</head>") != 1 or html.count('id="swrlzGameChromeUI26"') != 1:
        raise ValueError("Apply the approved UI26 game chrome first")
    tag = '<style id="' + STYLE_ID + '">' + css + '</style>'
    marker = 'id="' + STYLE_ID + '"'
    if html.count(marker):
        if html.count(marker) == 1 and tag in html:
            return html
        raise ValueError("Unexpected existing Particle Studio stylesheet")
    return html.replace("</head>", tag + "</head>", 1)
