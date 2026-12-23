#!/usr/bin/env python3
"""Build the WebGL example with Blood 0.0.19 and an activated Emscripten SDK."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def compile_blood(work, clang):
    # Blood's native linker does not know how to link an Emscripten application.
    # Use its public LLVM output, leaving the C entry point to Emscripten.
    ir = work / "ir"
    subprocess.run(["blood", "build", "web.frame", "--target", "wasm32-unknown-unknown",
                    "--emit", "ir", "--release", "-o", ir], cwd=work, check=True,
                   env=dict(os.environ, BLOOD_CPU="-msimd128"))
    runtime, = ir.glob("*-rt.ll")
    text = runtime.read_text()
    if "Freestanding wasm32-unknown-unknown runtime" not in text or "@__blood_wasm_alloc(" not in text:
        raise SystemExit("Unrecognized Blood WebAssembly runtime. Use Blood 0.0.19.")

    # Both toolchains supply libc. Keep Blood's allocator as the single heap.
    # Make the freestanding libc stubs private so raylib gets Emscripten's real
    # clock, string formatting and threading routines. Only change the temp IR.
    exports = r"(?:__)?blood_|(?:malloc|free|realloc|calloc|posix_memalign)\("
    runtime.write_text(re.sub(r"^define hidden (?=[^@\n]+@(?!" + exports + r"))",
                              "define internal ", text, flags=re.M))
    shards = [p for p in sorted(ir.glob("*.ll")) if not p.name.endswith("-entry.ll")]
    subprocess.run([clang, "--target=wasm32-unknown-unknown", "-O2", "-msimd128",
                    "-mnontrapping-fptoint", "-c", *shards], cwd=work, check=True)
    return sorted(work.glob("*.o"))


def build(source, work, output):
    if "EMSDK" not in os.environ or not shutil.which("emcc"):
        raise SystemExit("Activate Emscripten with 'source /path/to/emsdk/emsdk_env.sh' first.")
    if not (source / "raylib.h").is_file():
        raise SystemExit("Missing raylib sources. Set RAYLIB or run make fetch.")
    clang = Path(os.environ["EMSDK"]) / "upstream/bin/clang"
    bindings = work / "raylib"
    subprocess.run([sys.executable, "tools/generate.py", source, "--web", bindings], check=True)
    shutil.copy("src/resources.blood", bindings / "src")
    shutil.copytree("examples/web", work / "web")
    (work / "workspace.blood").write_text('Workspace { members: ["raylib", "web"] }\n')
    objects = compile_blood(work, clang)
    modules = [source / f"{m}.c" for m in ("rcore", "rshapes", "rtextures", "rtext", "rmodels", "raudio")]
    subprocess.run([
        "emcc", "-O2", "-msimd128", "-mnontrapping-fptoint", "-DPLATFORM_WEB",
        "-DGRAPHICS_API_OPENGL_ES2", "-I", source, "-sUSE_GLFW=3", "-sMALLOC=none",
        "-sINITIAL_MEMORY=67108864", "-sSTACK_SIZE=1048576", "-sSINGLE_FILE=1",
        "-sGL_ENABLE_GET_PROC_ADDRESS=1", "--shell-file", "examples/web/shell.html",
        "examples/web/main.c", "native/varargs.c", "native/materials.c", *objects, *modules,
        "-o", output,
    ], check=True)
    print(f"Open {output} in a browser with WebGL and WebAssembly SIMD.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    out = Path("build/web")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as directory:
        build(args.source.resolve(), Path(directory).resolve(), out / "index.html")
