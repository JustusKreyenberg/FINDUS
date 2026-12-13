"""App-Update für Android: der Server bietet die neueste signierte App aus dem App-Ordner an.

Der Ordner enthält, was GitHub Actions als Artifact „findus-app“ liefert (findus-app.zip mit
findus.apk + version.json), oder dieselben zwei Dateien lose.
"""
import hashlib
import json
import zipfile

import pytest

from test_server import Client, server, srv  # noqa: F401  (Fixture srv)


def paket(ordner, name, code, inhalt=b"APK", signiert=True, sha=None):
    info = {"versionCode": code, "versionName": f"0.3.{code}", "signiert": signiert,
            "sha256": sha or hashlib.sha256(inhalt).hexdigest()}
    with zipfile.ZipFile(ordner / name, "w") as z:
        z.writestr("findus.apk", inhalt)
        z.writestr("version.json", json.dumps(info))
    return info


@pytest.fixture
def app(srv, tmp_path, monkeypatch):  # noqa: F811
    ordner = tmp_path / "app"
    ordner.mkdir()
    monkeypatch.setattr(server.H, "app_ordner", str(ordner))
    return ordner, Client(srv[1])


def test_ohne_app_404(app):
    _, c = app
    assert c.get("/app/version.json")[0] == 404
    assert c.get("/app/findus.apk")[0] == 404


def test_neueste_version_ohne_anmeldung(app):
    ordner, c = app
    paket(ordner, "findus-app.zip", 105, b"alt")
    paket(ordner, "findus-app (1).zip", 112, b"neu")
    code, info = c.get("/app/version.json")
    assert code == 200
    assert info["versionCode"] == 112 and info["versionName"] == "0.3.112" and info["groesse"] == 3
    code, apk = c.get("/app/findus.apk")
    assert code == 200 and apk == b"neu"


def test_unsigniert_oder_falsche_pruefsumme_wird_nicht_angeboten(app):
    ordner, c = app
    paket(ordner, "a.zip", 120, b"x", signiert=False)
    paket(ordner, "b.zip", 130, b"y", sha="0" * 64)
    paket(ordner, "c.zip", 101, b"gut")
    (ordner / "kaputt.zip").write_bytes(b"kein zip")
    code, info = c.get("/app/version.json")
    assert code == 200 and info["versionCode"] == 101


def test_lose_dateien(app):
    ordner, c = app
    (ordner / "findus.apk").write_bytes(b"lose")
    (ordner / "version.json").write_text(json.dumps(
        {"versionCode": 140, "versionName": "0.3.140", "signiert": True, "sha256": hashlib.sha256(b"lose").hexdigest()}))
    assert c.get("/app/version.json")[1]["versionCode"] == 140
    assert c.get("/app/findus.apk")[1] == b"lose"
