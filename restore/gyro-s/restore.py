#!/usr/bin/env python3
"""Acquire pinned Gyro S files and rebuild MTP without modifying a DSH profile."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request


HERE = Path(__file__).resolve().parent


def identity(path):
    """Check content, including existing files; names alone are insufficient."""
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            sha.update(block)
            md5.update(block)
    return path.stat().st_size, sha.hexdigest(), md5.hexdigest()


def verify(path, entry):
    if identity(path) != (entry["size"], entry["sha256"], entry["md5"]):
        raise ValueError(f"Content mismatch: {path}. Existing files were preserved.")


def acquire(root, entry):
    path = root / entry["relative"]
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        verify(path, entry)
        return
    # Only a verified complete download replaces the destination. A failed
    # partial download is retained for diagnosis and never imported by DSH.
    partial = path.with_name(path.name + ".download")
    with urllib.request.urlopen(entry["url"], timeout=120) as source, partial.open("wb") as target:
        while block := source.read(8 * 1024 * 1024):
            target.write(block)
    verify(partial, entry)
    partial.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True, help="Destination folder for the recovered model assets")
    parser.add_argument("--control", type=Path, help="Installed Strata 0.1.55 Control directory")
    parser.add_argument("--python", default=sys.executable, help="Strata's installed Python executable")
    parser.add_argument("--plan", action="store_true", help="Show required downloads without writing files or accessing the network")
    parser.add_argument("--verify-only", action="store_true", help="Verify an existing asset folder without downloading or rebuilding")
    args = parser.parse_args()
    manifest = json.loads((HERE / "sources.json").read_text())
    root = args.models.expanduser().resolve()
    if args.plan:
        print(json.dumps({"destination": str(root), "downloads": manifest["assets"], "mtp": manifest["mtp"]}, indent=2))
        return
    if args.verify_only:
        for entry in manifest["assets"]:
            verify(root / entry["relative"], entry)
        for entry in manifest["mtp"]["outputs"]:
            verify(root / "mtp-runtime" / entry["name"], entry)
        print("All six assets match the pinned content identities.")
        return
    if not args.control:
        parser.error("--control is required; first install the pinned Strata plugin runtime")
    control = args.control.expanduser().resolve()
    if not (control / "setup.py").is_file():
        parser.error("--control must contain Strata setup.py")
    for name, expected in manifest["mtp"]["producerSha256"].items():
        if hashlib.sha256((control / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected MTP producer {name}; use the pinned Control runtime")
    for entry in manifest["assets"]:
        print("Checking/downloading", entry["relative"], flush=True)
        acquire(root, entry)
    # Use the same pinned upstream producer as the plugin, with its verified
    # source tensor downloads. Do not substitute an arbitrary MTP model.
    mtp = root / "mtp-runtime"
    required = manifest["mtp"]["outputs"]
    if not all((mtp / entry["name"]).is_file() for entry in required):
        if mtp.exists():
            raise ValueError("Incomplete MTP directory exists; preserve it and choose a fresh destination")
        source = root / "mtp-source"
        env = {**os.environ, "STRATA_MTP_REVISION": manifest["mtp"]["revision"], "STRATA_ALLOW_UNPINNED": "0", "STRATA_SOURCE": "huggingface"}
        subprocess.run([args.python, str(control / "tools/mtp_fetch.py"), "fetch", "--out", str(source)], check=True, env=env)
        packed = source / "mtp-q2_0.gguf"
        subprocess.run([args.python, str(control / "tools/mtp_pack.py"), "--src", str(source), "--experts", "q2_0", "--out", str(packed)], check=True)
        subprocess.run([args.python, str(control / "tools/mtp_rt.py"), "--gguf", str(packed), "--out", str(mtp)], check=True)
        subprocess.run([args.python, "-c", "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import setup; setup.refresh_draft_vocab(Path(sys.argv[2]), 'cjk')", str(control), str(mtp)], check=True)
    for entry in required:
        verify(mtp / entry["name"], entry)
    config = json.loads((HERE / "import.json").read_text())
    output = root / "Gyro-S-256K.dsh-model.json"
    output.write_text(json.dumps(config, indent=2) + "\n")
    print(f"Verified files ready. In DSH Strata, import {output} and scan {root}.")
    print("No live profile or server was changed. Vision remains off, as in the saved profile.")


if __name__ == "__main__":
    main()
