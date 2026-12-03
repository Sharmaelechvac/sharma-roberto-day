#!/usr/bin/env python3
"""Publish Roberto's Day WITHOUT a code on the day itself (Sanjay, 2026-12-03).

Outputs:
  docs/day.json        the full day bundle in PLAIN JSON — the app opens
                       directly, no code entry. trackCfg is STRIPPED from
                       every day in the bundle before writing.
  docs/track.enc.json  {"trackCfg": {...}} sealed with the office code
                       (sharma-enc-v1, same scheme as encrypt.py). The app
                       asks the code once per session only when the location
                       tracker is used, so the GitHub credential that writes
                       location pings is never published in the open.

The code comes from SHARMA_PASSCODE (see encrypt.py). Plain sources stay in
private/ (gitignored). Run: SHARMA_PASSCODE=... python3 tools/publish.py
"""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import encrypt as enc  # noqa: E402
from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: E402


def main():
    plain = os.path.join(ROOT, "private")
    b = enc.bundle(plain)
    cfg = ((b.get("live") or {}).get("data") or {}).get("trackCfg")
    if not cfg:
        enc.die("no trackCfg in private/data.json — refusing to publish (tracker would break)")

    pub = copy.deepcopy(b)
    (pub["live"]["data"]).pop("trackCfg", None)
    for day in (pub.get("days") or {}).values():
        (day.get("data") or {}).pop("trackCfg", None)
    if "trackCfg" in json.dumps(pub):
        enc.die("trackCfg still present in the plain bundle — refusing to publish")
    enc.dump(pub, os.path.join(ROOT, "docs", "day.json"))

    code = enc.get_code(True)
    payload = {"trackCfg": cfg}
    salt, iv = os.urandom(16), os.urandom(12)
    key = enc.derive(code, salt, enc.ITERATIONS)
    pt = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    env = {"format": enc.FORMAT, "kdf": "PBKDF2-SHA256", "hash": "SHA-256",
           "iterations": enc.ITERATIONS, "cipher": "AES-GCM-256",
           "salt": enc.b64(salt), "iv": enc.b64(iv),
           "ciphertext": enc.b64(AESGCM(key).encrypt(iv, pt, None))}
    if enc.decrypt_env(env, code) != payload:
        enc.die("round-trip check failed; track.enc.json not written")
    enc.dump(env, os.path.join(ROOT, "docs", "track.enc.json"))
    print("Wrote docs/day.json (plain, trackCfg stripped) + docs/track.enc.json (sealed).")


if __name__ == "__main__":
    main()
