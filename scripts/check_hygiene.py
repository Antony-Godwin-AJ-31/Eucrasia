"""
Hygiene Checker for Eucrasia:
Scans frontend/src, frontend/messages, and backend/app for:
1. Unicode emojis / pictographs / variation selectors
2. Em dashes (U+2014) and En dashes (U+2013)
3. Unsubstantiated compliance / hype claims (HIPAA, GDPR, Military-Grade, blockchain, 0ms, Zero Data Retention, End-to-End Encrypted)
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCAN_DIRS = [
    ROOT / "frontend" / "src",
    ROOT / "frontend" / "messages",
    ROOT / "backend" / "app",
]

EXTS = {".ts", ".tsx", ".js", ".jsx", ".json", ".py", ".css"}

EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001F5FF"  # Misc Symbols and Pictographs
    "\U0001F600-\U0001F64F"  # Emoticons
    "\U0001F680-\U0001F6FF"  # Transport & Map Symbols
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"  # Supplemental Symbols & Pictographs
    "\U0001FA00-\U0001FAFF"  # Chess / Extended-A
    "\u2600-\u26FF"          # Misc Symbols
    "\u2700-\u27BF"          # Dingbats
    "\uFE0F"                 # Variation Selector-16
    "]"
)

DASH_PATTERN = re.compile("[\u2013\u2014]")

BANNED_CLAIMS = re.compile(
    r"(HIPAA|GDPR|Military[- ]Grade|blockchain|\b0\s*ms\b|Zero\s*Data\s*Retention|End[- ]to[- ]End\s*Encrypted|End\s*to\s*End\s*Encryption)",
    re.IGNORECASE,
)


def main() -> int:
    violations: list[tuple[str, int, str, str]] = []

    for base in SCAN_DIRS:
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in EXTS:
                continue
            rel = str(path.relative_to(ROOT))
            try:
                text = path.read_text(encoding="utf-8")
            except Exception as exc:
                violations.append((rel, 0, "READ_ERROR", str(exc)))
                continue

            for idx, line in enumerate(text.splitlines(), 1):
                if EMOJI_PATTERN.search(line):
                    matches = EMOJI_PATTERN.findall(line)
                    violations.append((rel, idx, "EMOJI", f"Found {matches!r} in: {line.strip()[:100]}"))
                if DASH_PATTERN.search(line):
                    matches = DASH_PATTERN.findall(line)
                    violations.append((rel, idx, "EM_EN_DASH", f"Found {matches!r} in: {line.strip()[:100]}"))
                if BANNED_CLAIMS.search(line):
                    m = BANNED_CLAIMS.search(line)
                    violations.append((rel, idx, "BANNED_CLAIM", f"Matched '{m.group(0)}' in: {line.strip()[:100]}"))

    print(f"Total hygiene violations found: {len(violations)}")
    by_file: dict[str, list[tuple[int, str, str]]] = {}
    for rel, ln, kind, msg in violations:
        by_file.setdefault(rel, []).append((ln, kind, msg))

    for rel, items in sorted(by_file.items()):
        print(f"\nFILE: {rel} ({len(items)})")
        for ln, kind, msg in items[:15]:
            print(f"  L{ln} [{kind}] {msg.encode('ascii', 'replace').decode('ascii')}")
        if len(items) > 15:
            print(f"  ... and {len(items) - 15} more")

    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
