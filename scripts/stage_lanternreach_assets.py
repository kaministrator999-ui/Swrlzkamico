#!/usr/bin/env python3
"""Stage private Lanternreach assets; requires a Drive-authorized access token.
Run with --cache pointing to the intended private server asset directory.
No credentials are stored in the repository or browser.
"""
import argparse, hashlib, json, os, pathlib, shutil, tempfile, urllib.request, zipfile

FILE_ID = "13oshYBaGPNeMAq1SGtEmdPA6nTwx9WXY"
SHA256 = "bc0018a5689c99bf43da9ed3933cee34e1d973f3d315ae233122ccf2df96e4e3"
SIZE = 35987568
FILES = {"Act-I-Lanternreach-B08.json": 1193, "Nyxen-R04-Waist-Flow-Main.json": 1}

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", required=True, type=pathlib.Path)
    p.add_argument("--archive", type=pathlib.Path, help="Optional already downloaded original ZIP")
    args = p.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    dest = args.cache / SHA256
    if dest.is_dir() and (dest / "manifest.json").is_file():
        manifest = json.loads((dest / "manifest.json").read_text())
        if manifest.get("archiveSha256") == SHA256 and all((dest / n).is_file() and digest(dest / n) == manifest.get("files", {}).get(n) for n in FILES):
            print(dest)
            return
        raise SystemExit("Existing cache failed verification; inspect before replacing.")
    with tempfile.TemporaryDirectory(dir=args.cache) as tmp:
        root = pathlib.Path(tmp)
        archive = root / "assets.zip"
        if args.archive:
            shutil.copyfile(args.archive, archive)
        else:
            token = os.environ.get("SWYRLZ_DRIVE_ACCESS_TOKEN")
            if not token:
                raise SystemExit("Set a Drive-authorized SWYRLZ_DRIVE_ACCESS_TOKEN or supply --archive.")
            req = urllib.request.Request("https://www.googleapis.com/drive/v3/files/" + FILE_ID + "?alt=media", headers={"Authorization": "Bearer " + token})
            with urllib.request.urlopen(req, timeout=120) as response, archive.open("wb") as out:
                remaining = SIZE
                while chunk := response.read(1024 * 1024):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise ValueError("Archive exceeds pinned size")
                    out.write(chunk)
        if archive.stat().st_size != SIZE or digest(archive) != SHA256:
            raise ValueError("Archive integrity mismatch")
        stage = root / "stage"
        stage.mkdir()
        hashes = {}
        with zipfile.ZipFile(archive) as z:
            if sorted(z.namelist()) != sorted(FILES):
                raise ValueError("Unexpected archive members")
            if sum(i.file_size for i in z.infolist()) > 130_000_000:
                raise ValueError("Unexpected expanded size")
            for name, count in FILES.items():
                target = stage / name
                with z.open(name) as src, target.open("wb") as out:
                    shutil.copyfileobj(src, out)
                with target.open() as f:
                    model = json.load(f)
                if model.get("schema") != "swyrl-model-atelier-v1" or len(model.get("parts", [])) != count:
                    raise ValueError("Invalid native model: " + name)
                if count == 1 and not model.get("rigging"):
                    raise ValueError("Missing Nyxen rig")
                hashes[name] = digest(target)
                del model
        (stage / "manifest.json").write_text(json.dumps({"archiveSha256": SHA256, "files": hashes, "spawn": [0, None, 150]}, indent=2))
        stage.rename(dest)
        print(dest)

if __name__ == "__main__":
    main()
