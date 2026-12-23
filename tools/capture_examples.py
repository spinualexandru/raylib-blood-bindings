#!/usr/bin/env python3
"""Capture actual raylib framebuffers and encode matching PNG stills and MP4s."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
# Zero-based poster frames within each nine-second, 30 fps performance.
POSTERS = {"shader": 20, "8080": 81, "ui": 180, "animation": 145, "multiplayer": 101, "mandelbrot": 6}
WIDTH, HEIGHT, FPS, COUNT = 1280, 720, 30, 270


def capture(exe, ffmpeg, name, output):
    print(f"Recording {name}", flush=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as directory:
        folder = Path(directory)
        subprocess.run([exe, f"--{name}", "--frames", folder], check=True, cwd=ROOT)
        for i in range(COUNT):
            path = folder / f"{i}.raw"
            if not path.exists() or path.stat().st_size != WIDTH * HEIGHT * 4:
                raise RuntimeError(f"Incomplete RGBA frame {i} for {name}")

        encoder = [ffmpeg, "-nostdin", "-loglevel", "error", "-y"]
        source = ["-pixel_format", "rgba", "-video_size", f"{WIDTH}x{HEIGHT}", "-framerate", str(FPS)]
        image = folder / f"{name}.png"
        movie = folder / f"{name}.mp4"
        subprocess.run(encoder + ["-f", "rawvideo", *source, "-i", folder / f"{POSTERS[name]}.raw",
                                  "-frames:v", "1", "-update", "1", image], check=True)
        mix = folder / "mix.f32le"
        audio = []
        if name in {"8080", "ui", "multiplayer"}:
            if not mix.exists() or mix.stat().st_size != 4 * 48000 * COUNT // FPS:
                raise RuntimeError(f"Missing or incomplete 48 kHz mono soundtrack for {name}")
            audio = ["-f", "f32le", "-ar", "48000", "-ac", "1", "-i", mix, "-c:a", "aac", "-b:a", "160k"]
        subprocess.run(encoder + ["-f", "image2", "-vcodec", "rawvideo", *source, "-start_number", "0",
                                   "-i", folder / "%d.raw", *audio, "-c:v", "libx264", "-crf", "16",
                                   "-preset", "medium", "-vf", "scale=out_color_matrix=bt709,format=yuv420p",
                                   "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
                                   "-movflags", "+faststart", movie], check=True)
        # Decode the finished file before replacing either published asset.
        check = subprocess.check_output(encoder + ["-xerror", "-i", movie, "-map", "0:v", "-f", "framemd5", "-"])
        frames = [line for line in check.splitlines() if not line.startswith(b"#")]
        if len(frames) != COUNT or len({line.split(b",")[-1] for line in frames}) < COUNT // 2:
            raise RuntimeError(f"Bad frame count or static recording for {name}")
        if audio:
            pcm = subprocess.check_output(encoder + ["-xerror", "-i", movie, "-map", "0:a", "-f", "s16le", "-"])
            if len(pcm) < 48000 * COUNT // FPS * 2 or not any(pcm):
                raise RuntimeError(f"Short or silent soundtrack for {name}")
        for path in (image, movie):
            shutil.move(path, output / path.name)
        print(f"Verified {name} ({len(frames)} frames)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=ROOT / "build/raylib-examples")
    parser.add_argument("--output", type=Path, default=ROOT / "examples/media")
    parser.add_argument("names", metavar="example", nargs="*", help=", ".join(POSTERS))
    args = parser.parse_args()
    ffmpeg = shutil.which(os.environ.get("FFMPEG", "ffmpeg"))
    if not ffmpeg:
        parser.error("Install FFmpeg with libx264 or set FFMPEG to its executable path")
    if any(n not in POSTERS for n in args.names):
        parser.error("Choose from " + ", ".join(POSTERS))
    args.output.mkdir(parents=True, exist_ok=True)
    for name in args.names or POSTERS:
        capture(args.binary.resolve(), ffmpeg, name, args.output.resolve())
    if args.output.resolve() == ROOT / "examples/media" and all(
            (args.output / f"{slug}.png").exists() for slug in POSTERS):
        subprocess.run([args.binary.resolve(), "--gallery", "--shot", args.output.resolve() / "gallery.png"],
                       check=True, cwd=ROOT)


if __name__ == "__main__":
    main()
