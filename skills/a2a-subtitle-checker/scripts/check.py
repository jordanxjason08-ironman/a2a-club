#!/usr/bin/env python3
"""Offline SRT timing audit. Accepts numbered, comma-millisecond SRT cues."""
import argparse
import json
import re
from pathlib import Path

STAMP = r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})"


def ms(fields):
    h, m, s, f = map(int, fields)
    return ((h * 60 + m) * 60 + s) * 1000 + f


def audit(text, duration=None):
    if duration is not None and duration < 0:
        raise ValueError("Duration must be nonnegative.")
    cues, issues, seen = [], [], set()
    for n, block in enumerate(re.split(r"\n[ \t]*\n+", text.replace("\r\n", "\n").strip()), 1):
        lines = block.splitlines()
        match = re.fullmatch(STAMP + r"\s*-->\s*" + STAMP, lines[1].strip()) if len(lines) > 1 else None
        if not match or not re.fullmatch("[0-9]+", lines[0].strip()):
            raise ValueError(f"Block {n} needs a number and HH:MM:SS,mmm --> HH:MM:SS,mmm.")
        idx = int(lines[0])
        if idx in seen:
            raise ValueError(f"Duplicate cue number {idx}.")
        seen.add(idx)
        start, end = ms(match.groups()[:4]), ms(match.groups()[4:])
        if not "".join(lines[2:]).strip():
            issues.append(["empty", idx])
        if duration is not None and end > duration:
            issues.append(["overrun_ms", idx, end - duration])
        if end <= start:
            issues.append(["nonpositive_ms", idx, end - start])
        else:
            cues.append((start, end, idx))
    active = []
    for start, end, idx in sorted(cues):
        active = [(t, j) for t, j in active if t > start]
        if len(issues) + len(active) > 50000:
            raise ValueError("Too many issues. Audit a smaller segment.")
        for t, other in active:
            issues.append(["overlap_ms", other, idx, min(end, t) - start])
        active.append((end, idx))
    return {"cues": len(seen), "duration_checked": duration is not None, "issues": issues}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("srt", type=Path)
    parser.add_argument("--duration-ms", type=int)
    opts = parser.parse_args()
    try:
        if not opts.srt.is_file() or opts.srt.stat().st_size > 8 * 1024 * 1024:
            raise ValueError("Use a local UTF-8 SRT file of at most 8 MiB.")
        print(json.dumps(audit(opts.srt.read_text(encoding="utf-8-sig"), opts.duration_ms)))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
