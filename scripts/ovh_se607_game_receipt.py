"""Read the real game result from the QA-only lossless screenshot strip.

The server's fixed Playwright harness saves its UV receipt before gameplay.
Do not synthesize game metrics from that earlier receipt.
"""
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image

WIDTH, HEIGHT = 192, 16


def read_game_result(folder):
    folder = Path(folder)
    r = json.loads((folder / "receipt.json").read_text())
    shot = folder / "native-numbered-model.png"
    assert hashlib.sha256(shot.read_bytes()).hexdigest() == r["screenshots"][shot.name]
    assert r["ok"] and r["sandbox"] and not r["errors"] and not r["missing"]
    with Image.open(shot) as im:
        assert im.width >= WIDTH and im.height >= HEIGHT
        raw = im.convert("RGB").crop((0, im.height - HEIGHT, WIDTH, im.height)).tobytes()
    assert raw[:8] == b"S607QA1!", "Missing completed-game screenshot receipt"
    length = int.from_bytes(raw[8:12], "big")
    assert 0 < length <= len(raw) - 12
    q = json.loads(raw[12:12+length])
    assert q["ok"] and q["vertices"] == 8880 and q["bones"] == 44
    assert 0 <= q["maxHandError"] < .001 and 0 <= q["maxRestError"] <= 1e-5
    for key in ("starterCard", "nativeScene", "walk", "run", "syntheticGrip",
                "cameraOffset", "cancel", "autoComplete", "deathHold", "respawn",
                "sourceUnchanged", "projectRoundTrip", "oldAvatarDisposed"):
        assert q[key] is True, key
    assert q["headsetTested"] is False and q["draws"] > 0 and q["triangles"] > 0
    assert q["actualAvatarDraws"] >= 3
    return q


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    result = read_game_result(folder)
    (folder / "game-qa.json").write_text(json.dumps(result, indent=2) + "\n")
    print("SE607_NATIVE_GAME_PASS", json.dumps(result))
