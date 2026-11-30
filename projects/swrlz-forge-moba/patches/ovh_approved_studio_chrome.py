"""Canonical forward entry-page inheritance for UI34.

Use this before sealing a new runtime candidate. Source HTML must be the
exact reviewed UI28, UI30 or UI34 page; no historical release is rewritten.
"""
import hashlib
import importlib.util
from pathlib import Path

BASE = "f8e2f488aa8c2911cdc0cbad8cb35af80b5a9b78e537117023535bca924993c6"
PARTICLE = "25999143f2fb6144a71a11f84f0166db3fff81cd3dbf74c80e8f97ca608460e7"
APPROVED = "83eae0b74bf5fe8aa3d38e339366ce1b1c53db146bff00a31529c9e3a1875d9c"


def digest(html: str) -> str:
    return hashlib.sha256(html.encode("utf-8")).hexdigest()


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def apply(html: str) -> str:
    if digest(html) not in (BASE, PARTICLE, APPROVED):
        raise ValueError("Unknown entry-page lineage; inspect before release")
    html = load("ovh_ui30_particle_chrome").apply(html)
    html = load("ovh_ui33_material_chrome").apply(html)
    if digest(html) != APPROVED:
        raise ValueError("Generated HTML does not match reviewed UI34")
    return html
