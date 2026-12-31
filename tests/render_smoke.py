#!/usr/bin/env python3
"""Exercise FFmpeg encode, probe, and decode paths with and without audio."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

DURATION = 2.0
DURATION_TOLERANCE = 0.25
AV_START_TOLERANCE = 0.10


def run(*args: str) -> str:
    result = subprocess.run(args, check=True, capture_output=True, text=True)
    return result.stdout


def probe(path: Path) -> dict:
    return json.loads(run(
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(path),
    ))


def make_clip(path: Path, with_audio: bool) -> None:
    args = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", f"testsrc2=size=320x180:rate=24:duration={DURATION}",
    ]
    if with_audio:
        args += ["-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={DURATION}"]
    args += ["-map", "0:v:0"]
    if with_audio:
        args += ["-map", "1:a:0"]
    args += ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
    if with_audio:
        args += ["-c:a", "aac", "-shortest"]
    args += ["-movflags", "+faststart", str(path)]
    run(*args)


def validate_clip(path: Path, expect_audio: bool) -> None:
    metadata = probe(path)
    streams = metadata.get("streams", [])
    video = [s for s in streams if s.get("codec_type") == "video"]
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    if len(video) != 1:
        raise AssertionError(f"{path.name}: expected one video stream, found {len(video)}")
    if bool(audio) != expect_audio:
        raise AssertionError(f"{path.name}: audio presence did not match expectation")

    duration = float(metadata["format"]["duration"])
    if abs(duration - DURATION) > DURATION_TOLERANCE:
        raise AssertionError(
            f"{path.name}: duration {duration:.3f}s outside "
            f"{DURATION:.2f}s ± {DURATION_TOLERANCE:.2f}s"
        )

    run("ffmpeg", "-v", "error", "-xerror", "-i", str(path),
        "-map", "0:v:0", "-f", "null", "-")
    if expect_audio:
        run("ffmpeg", "-v", "error", "-xerror", "-i", str(path),
            "-map", "0:a:0", "-f", "null", "-")
        v_start = float(video[0].get("start_time", 0.0))
        a_start = float(audio[0].get("start_time", 0.0))
        if abs(v_start - a_start) > AV_START_TOLERANCE:
            raise AssertionError(
                f"{path.name}: stream start offset {abs(v_start - a_start):.3f}s "
                f"exceeds {AV_START_TOLERANCE:.2f}s"
            )


def main() -> int:
    missing = [name for name in ("ffmpeg", "ffprobe") if shutil.which(name) is None]
    if missing:
        raise SystemExit("Missing required executable(s): " + ", ".join(missing))

    with tempfile.TemporaryDirectory(prefix="make-the-film-smoke-") as tmp:
        root = Path(tmp)
        for with_audio in (False, True):
            path = root / ("with-audio.mp4" if with_audio else "silent.mp4")
            make_clip(path, with_audio)
            validate_clip(path, with_audio)
            print(f"PASS: {'audio' if with_audio else 'silent'} clip encoded, probed, and decoded")

    print("PASS: CPU media render smoke test succeeded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
