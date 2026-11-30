"""Forward-only source generator for visually approved Game Engine chrome.

Apply after the UI07 stylesheet boundary correction and before sealing
a new manifest. The native controls, runtime and starter assets are unchanged.
"""
from pathlib import Path

STYLE_ID = "swrlzGameChromeUI26"
CSS = Path(__file__).resolve().parents[1] / "runtime" / "game_chrome_forward_ui26.css"


def apply(html: str) -> str:
    css = CSS.read_text(encoding="utf-8")
    if "</style" in css.lower():
        raise ValueError("Unexpected closing style in game chrome CSS")
    tag = '<style id="' + STYLE_ID + '">' + css + '</style>'
    marker = 'id="' + STYLE_ID + '"'
    if html.count("</head>") != 1:
        raise ValueError("Unexpected generated HTML head boundary")
    if '<style id="se513WeightStudioStyle">' not in html:
        raise ValueError("Apply UI07 stylesheet boundary correction first")
    if html.count(marker):
        if html.count(marker) == 1 and tag + "</head>" in html:
            return html
        raise ValueError("Unknown existing game chrome style")
    return html.replace("</head>", tag + "</head>", 1)
