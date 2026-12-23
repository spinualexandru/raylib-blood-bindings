#!/usr/bin/env python3
"""Check the published service from a Blood consumer and compare it with C."""
import argparse
import csv
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def layout_checks(work, headers):
    """Compile against the actual C definitions without shipping test code in the library."""
    names = re.findall(r"^pub struct (\w+) ", Path("src/types.blood").read_text(), re.M)
    code = ['#include <stdio.h>']
    for header in ("raylib", "rlgl", "rcamera", "raymath", "rgestures"):
        code.append(f'#include "{header}.h"')
    code.append("int main(void) {")
    for name in names:
        c = name.replace("Rl", "rl", 1) if name.startswith("Rl") else name
        if name in {"Float3", "Float16"}:
            c = name.lower()
        code.append(f'printf("{name} %zu %zu\\n", sizeof({c}), _Alignof({c}));')
    code.append("}")
    compiler = ["clang", "-std=c11", "-DGRAPHICS_API_OPENGL_33", "-I", headers]
    subprocess.run(compiler + ["-include", "raylib.h", "-fsyntax-only", "native/varargs.c"], check=True)
    subprocess.run(compiler + ["-x", "c", "-", "-o", work / "layout"],
                   input="\n".join(code), text=True, check=True)
    layouts = subprocess.check_output([work / "layout"], text=True).splitlines()
    checks = []
    for line in layouts:
        name, size, align = line.split()
        checks.append(f"    assert std.mem.size_of<raylib.{name}>() == {size}")
        checks.append(f"    assert std.mem.align_of<raylib.{name}>() == {align}")
    return checks


def probe(name, fields):
    """Force type checking and linking, but never call raylib with invented handles."""
    types, bindings, args, setup = [], [], [], []
    params = re.split(r", (?=(?:@ptr )?(?:mut |move )?(?:r#)?\w+: )", fields) if fields else []
    for i, decl in enumerate(params):
        param, t = decl.split(": ", 1)
        mode = param.removeprefix("@ptr ").rpartition(" ")[0]
        var = f"a{i}"
        if t.startswith("Option<"):
            args.append(".None")
            continue
        if t == "std.ffi.CStr":
            args.append('c""')
            continue
        t = re.sub(r"(?<![.\w])[A-Z]\w*", r"raylib.\g<0>", t)
        if t.startswith("["):
            setup.append(f"    let {var}: Vec<{t[1:-1]}> = []")
        else:
            types.append(t)
            bindings.append(var)
        args.append(f"{mode} {var}" if mode else var)

    def tuple_or_single(items, empty):
        if not items:
            return empty
        return items[0] if len(items) == 1 else f"({', '.join(items)})"

    return [
        f"priv fn probe_{name}(move input: Option<{tuple_or_single(types, 'bool')}>) needs {{ raylib.C }} {{",
        f"    let .Some({tuple_or_single(bindings, '_')}) = move input else {{ return }}",
        *setup,
        f"    let _ = raylib.C.{name}({', '.join(args)})",
        "}",
    ]


def verify(headers, work):
    with open("api.tsv") as f:
        api = list(csv.DictReader(f, delimiter="\t"))
    service = Path("src/api.blood").read_text()
    functions = re.findall(r'^    fn (\w+)\((.*)\)(?: -> [^=]+)? = "(\w+)"$', service, re.M)
    if [name for name, _, _ in functions] != [entry["blood_name"] for entry in api]:
        raise ValueError("service and api.tsv disagree")
    code = [Path("tools/integration.blood.in").read_text()]
    for name, fields, _ in functions:
        code.extend(probe(name, fields))
    checks = layout_checks(work, headers)
    code.extend(["pub fn main() {", *checks, "    provide { raylib.C, Hooks } {",
                 "        check_callbacks()", "        check_audio()"])
    code.extend(f"        probe_{name}(.None)" for name, _, _ in functions)
    code.extend(["    }", "}"])

    # Build the package as it would appear to an application in a clean workspace.
    bindings = work / "raylib-blood-bindings"
    shutil.copytree("src", bindings / "src", ignore=shutil.ignore_patterns("*_tests.blood"))
    shutil.copytree("native", bindings / "native")
    shutil.copy("package.blood", bindings)
    (bindings / "build").mkdir()
    shutil.copy("build/libraylib.a", bindings / "build")
    (work / "workspace.blood").write_text('Workspace { members: ["raylib-blood-bindings", "surface"] }\n')
    consumer = work / "surface"
    consumer.mkdir()
    (consumer / "package.blood").write_text(
        'Package { name: "surface", entry: "surface.main", '
        'ffi: Ffi { symbols: ["rbb_test_log", "rbb_test_save"] }, '
        'deps: [Dep { name: "raylib", allow_ffi: true }] }\n')
    (consumer / "main.blood").write_text("\n".join(code) + "\n")
    binary = work / "probe"
    subprocess.run(["blood", "build", "surface.main", "--dev", "--opt", "0", "--lto", "off",
                    "--symbols", "-o", binary], cwd=work, check=True)
    defined = subprocess.check_output(["nm", "-g", "--defined-only", binary], text=True)
    linked = {line.split()[-1] for line in defined.splitlines() if line}
    expected = {entry["c_name"] for entry in api} | {symbol for _, _, symbol in functions}
    if expected - linked:
        raise ValueError(f"unlinked C functions: {sorted(expected - linked)}")
    env = dict(os.environ, ALSA_CONFIG_PATH=str(Path("tools/asound.conf").resolve()))
    subprocess.run([binary], cwd=work, env=env, check=True, timeout=30)
    print(f"Verified {len(api)} linked functions and {len(checks) // 2} record layouts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("headers", type=Path)
    with tempfile.TemporaryDirectory(dir="build") as directory:
        verify(parser.parse_args().headers, Path(directory).resolve())
