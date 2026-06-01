#!/usr/bin/env python3
"""
L4 relevance filter.

Given a new build detected by feed-probe.py, determine whether any binary
in our surface-of-interest actually changed. Only then wake L3.

Pipeline (per new build):
  1. Load surface.json — list of binaries we care about.
  2. Load manifest.json — last-known SHA256 per binary.
  3. For each binary in surface, extract from the new IPSW *without
     downloading the full image* using blacktop/ipsw range-fetch.
  4. SHA256 the extracted artifact.
  5. Diff against manifest. Classify: unchanged / primary-changed /
     secondary-changed. Emit a verdict the orchestrator consumes.

This script is the gate that keeps L3's LLM bill in the single digits.

Status: SCAFFOLD. The `ipsw` extraction step is stubbed until we vendor
the tool and decide on dyld_shared_cache vs. trusted_cache extraction.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
from dataclasses import dataclass, asdict
from typing import Optional


SURFACE_PATH = pathlib.Path("orchestrator/config/surface.json")
MANIFEST_PATH = pathlib.Path("knowledge/manifest.json")  # gitignored at L0
IPSW_TOOL = shutil.which("ipsw")  # https://github.com/blacktop/ipsw
# Install: `go install github.com/blacktop/ipsw/cmd/ipsw@latest` (works on any OS
# with a Go toolchain) or download a release binary from the GitHub releases page.
# Distro packages exist (AUR, Homebrew tap) but are not required.


@dataclass
class BinaryEntry:
    id: str
    path: str
    rationale: str
    trigger: str  # "wake_l3" | "notify_human"


@dataclass
class Verdict:
    buildid: str
    decision: str  # "no_action" | "wake_l3" | "notify_human"
    changed_primary: list[str]
    changed_secondary: list[str]
    errors: list[str]


def load_surface() -> tuple[list[BinaryEntry], list[BinaryEntry]]:
    cfg = json.loads(SURFACE_PATH.read_text())
    primary = [BinaryEntry(**e) for e in cfg["primary"]]
    secondary = [BinaryEntry(**e) for e in cfg["secondary"]]
    return primary, secondary


def load_manifest() -> dict:
    if not MANIFEST_PATH.exists():
        return {}
    return json.loads(MANIFEST_PATH.read_text())


def save_manifest(manifest: dict) -> None:
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, sort_keys=True))


def sha256_file(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_binary(ipsw_url: str, binary_path: str, out_dir: pathlib.Path) -> Optional[pathlib.Path]:
    """
    Extract a single binary from a remote IPSW using `ipsw extract`.

    The blacktop/ipsw tool supports remote range-fetch for IPSWs, pulling
    just the dyld_shared_cache and the binaries we name. This avoids the
    full ~10GB download. Returns the local path to the extracted file
    or None on failure.

    SCAFFOLD: real implementation pending. For now we assume the tool is
    installed and shell out; this function returns None and the caller
    treats it as "unable to verify" rather than "changed".
    """
    if not IPSW_TOOL:
        return None  # tool not installed — caller will log and skip
    out_dir.mkdir(parents=True, exist_ok=True)
    # The actual incantation will be something like:
    #   ipsw extract --dyld --dyld-image <name> --remote <url> -o <dir>
    # Stubbed for now — needs real testing against a current IPSW.
    try:
        subprocess.run(
            [IPSW_TOOL, "extract", "--remote", ipsw_url, "--pattern", binary_path, "-o", str(out_dir)],
            check=True,
            capture_output=True,
            timeout=900,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None
    # Find the extracted file under out_dir.
    name = pathlib.PurePosixPath(binary_path).name
    candidates = list(out_dir.rglob(name))
    return candidates[0] if candidates else None


def evaluate(buildid: str, ipsw_url: str, work_dir: pathlib.Path) -> Verdict:
    primary, secondary = load_surface()
    manifest = load_manifest()
    build_manifest = manifest.setdefault(buildid, {})

    changed_primary: list[str] = []
    changed_secondary: list[str] = []
    errors: list[str] = []

    def check(entries: list[BinaryEntry], bucket: list[str]) -> None:
        for entry in entries:
            extracted = extract_binary(ipsw_url, entry.path, work_dir / entry.id)
            if extracted is None:
                errors.append(f"could not extract {entry.id}")
                continue
            digest = sha256_file(extracted)
            previous = None
            for prior_build, prior_map in manifest.items():
                if prior_build == buildid:
                    continue
                if entry.id in prior_map:
                    previous = prior_map[entry.id]
            build_manifest[entry.id] = digest
            if previous is not None and previous != digest:
                bucket.append(entry.id)

    check(primary, changed_primary)
    check(secondary, changed_secondary)

    if changed_primary:
        decision = "wake_l3"
    elif changed_secondary:
        decision = "notify_human"
    else:
        decision = "no_action"

    # Persist whatever we managed to hash.
    save_manifest(manifest)

    return Verdict(
        buildid=buildid,
        decision=decision,
        changed_primary=changed_primary,
        changed_secondary=changed_secondary,
        errors=errors,
    )


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--buildid", required=True, help="Apple build identifier, e.g. 25F71")
    p.add_argument("--ipsw-url", required=True, help="Direct IPSW URL from ipsw.me / feed-probe.py")
    p.add_argument("--work-dir", default="/tmp/tardigrade-extract", type=pathlib.Path)
    args = p.parse_args()

    verdict = evaluate(args.buildid, args.ipsw_url, args.work_dir)
    print(json.dumps(asdict(verdict), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
