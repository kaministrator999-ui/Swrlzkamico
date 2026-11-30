"""Forward-only Materials Studio chrome layered after approved UI30."""
from pathlib import Path
STYLE_ID = "swrlzMaterialChromeUI33"
CSS = Path(__file__).resolve().parents[1] / "runtime" / "material_chrome_forward_ui33.css"


def apply(html: str) -> str:
    css = CSS.read_text(encoding="utf-8")
    if "</style" in css.lower():
        raise ValueError("Unexpected closing style in material chrome")
    for marker in ('id="swrlzGameChromeUI26"', 'id="swrlzParticleChromeUI30"'):
        if html.count(marker) != 1:
            raise ValueError("Apply the approved earlier studio styles first")
    if html.count("</head>") != 1:
        raise ValueError("Unexpected generated head boundary")
    tag = '<style id="' + STYLE_ID + '">' + css + '</style>'
    marker = 'id="' + STYLE_ID + '"'
    if html.count(marker):
        if html.count(marker) == 1 and tag in html:
            return html
        raise ValueError("Unknown existing Material Studio stylesheet")
    return html.replace("</head>", tag + "</head>", 1)
