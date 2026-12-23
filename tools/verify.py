#!/usr/bin/env python3
"""Check the published service from a Blood consumer and compare it with C."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


HEADERS = ("raylib", "rlgl", "rcamera", "raymath", "rgestures")
INCLUDES = "".join(f'#include "{name}.h"\n' for name in HEADERS)


def check_headers(compiler, api, records):
    """Audit the generator against declarations Clang sees in the five headers."""
    ast = json.loads(subprocess.check_output(
        compiler + ["-Xclang", "-ast-dump=json", "-fsyntax-only", "-x", "c", "-"],
        text=True, input=INCLUDES))
    # Ignore transitive system includes (math.h, stdint.h, etc.).
    direct = [node for node in ast["inner"]
              if node.get("loc", {}).get("includedFrom", {}).get("file") == "<stdin>"]
    functions = {d["name"] for d in direct if d["kind"] == "FunctionDecl"}
    # GestureEvent, unlike the other records, is an anonymous struct typedef.
    aliases = {t["ownedTagDecl"]["id"]: d["name"] for d in direct if d["kind"] == "TypedefDecl"
               for t in d.get("inner", []) if "ownedTagDecl" in t}
    structs = {d.get("name") or aliases[d["id"]] for d in direct
               if d["kind"] == "RecordDecl" and d.get("completeDefinition")}
    enumerators = {v["name"] for d in direct if d["kind"] == "EnumDecl"
                   for v in d["inner"] if v["kind"] == "EnumConstantDecl"}
    constants = dict(re.findall(r"^pub const (\w+): [iu]32 = (-?\d+)$",
                                Path("src/constants.blood").read_text(), re.M))
    for kind, expected, actual in [("functions", functions, {e["c_name"] for e in api}),
                                   ("records", structs, records)]:
        if expected != actual:
            raise ValueError(f"{kind}: missing {sorted(expected - actual)}, extra {sorted(actual - expected)}")
    missing = enumerators - constants.keys()
    if missing:
        raise ValueError(f"missing enumerators: {sorted(missing)}")
    print(f"Headers: {len(functions)} functions, {len(structs)} records, {len(enumerators)} enumerators")
    return [f'_Static_assert({key} == {constants[key]}, "{key} differs from C");'
            for key in sorted(enumerators)]


def layout_checks(work, compiler, api):
    """Compile against the actual C definitions without shipping test code in the library."""
    names = re.findall(r"^pub struct (\w+) ", Path("src/types.blood").read_text(), re.M)
    code = ['#include <stdio.h>', INCLUDES, "int main(void) {"]
    records = set()
    for name in names:
        c = name.replace("Rl", "rl", 1) if name.startswith("Rl") else name
        if name in {"Float3", "Float16"}:
            c = name.lower()
        records.add(c)
        code.append(f'printf("{name} %zu %zu\\n", sizeof({c}), _Alignof({c}));')
    code.append("}")
    code.extend(check_headers(compiler, api, records))
    subprocess.run(compiler + ["-include", "raylib.h", "-fsyntax-only",
                               "native/varargs.c", "native/materials.c"], check=True)
    subprocess.run(compiler + ["-x", "c", "-", "-o", work / "layout"],
                   input="\n".join(code), text=True, check=True)
    layouts = subprocess.check_output([work / "layout"], text=True).splitlines()
    checks = []
    for line in layouts:
        name, size, align = line.split()
        checks.append(f"    assert std.mem.size_of<raylib.{name}>() == {size}")
        checks.append(f"    assert std.mem.align_of<raylib.{name}>() == {align}")
    return checks


def probe(service, name, fields):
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
        f"priv fn probe_{service}_{name}(move input: Option<{tuple_or_single(types, 'bool')}>) needs {{ raylib.{service} }} {{",
        f"    let .Some({tuple_or_single(bindings, '_')}) = move input else {{ return }}",
        *setup,
        f"    let _ = raylib.{service}.{name}({', '.join(args)})",
        "}",
    ]


def verify(headers, work, opengl):
    with open("api.tsv") as f:
        api = list(csv.DictReader(f, delimiter="\t"))
    compiler = ["clang", "-std=c11", f"-DGRAPHICS_API_OPENGL_{opengl}", "-I", headers]
    checks = layout_checks(work, compiler, api)
    code = [Path("tools/integration.blood.in").read_text()]
    calls = []
    expected = {entry["c_name"] for entry in api}
    for service, path, column in [("C", "src/api.blood", "blood_name"), ("RL", "src/rl.blood", "c_name")]:
        functions = re.findall(r'^    fn (\w+)\((.*)\)(?: -> [^=]+)? = "(\w+)"$', Path(path).read_text(), re.M)
        if [name for name, _, _ in functions] != [entry[column] for entry in api]:
            raise ValueError(f"{path} and api.tsv disagree")
        for name, fields, symbol in functions:
            code.extend(probe(service, name, fields))
            calls.append(f"        probe_{service}_{name}(.None)")
            expected.add(symbol)
    if opengl == "43":
        code.append(Path("tools/compute.blood.in").read_text())
    code.extend(["pub fn main() {", *checks,
                 "    provide { raylib.C, raylib.RL, raylib.Resources, std.sys.Host, Hooks } {",
                 f"        assert raylib.RL.rlGetVersion() == raylib.RL_OPENGL_{opengl}",
                 "        check_callbacks()", "        check_allocations()", "        check_audio()"])
    if opengl == "43":
        code.append("        provide { GL } { check_compute() }")
    code.extend(calls)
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
        'ffi: Ffi { symbols: ["rbb_test_log", "rbb_test_save", "glMemoryBarrier"] }, '
        'deps: [Dep { name: "raylib", allow_ffi: true }] }\n')
    (consumer / "main.blood").write_text("\n".join(code) + "\n")
    binary = work / "probe"
    subprocess.run(["blood", "build", "surface.main", "--dev", "--opt", "0", "--lto", "off",
                    "--symbols", "-o", binary], cwd=work, check=True)
    defined = subprocess.check_output(["nm", "-g", "--defined-only", binary], text=True)
    linked = {line.split()[-1] for line in defined.splitlines() if line}
    if expected - linked:
        raise ValueError(f"unlinked C functions: {sorted(expected - linked)}")
    env = dict(os.environ, ALSA_CONFIG_PATH=str(Path("tools/asound.conf").resolve()))
    shutil.copy("examples/assets/anton/Anton-Regular.ttf", work / "font.ttf")
    (work / "test.mtl").write_text("newmtl red\nKd 1 0 0\nnewmtl blue\nKd 0 0 1\n")
    command = [binary]
    if opengl == "43":
        env["LIBGL_ALWAYS_SOFTWARE"] = "1"
        command = ["xvfb-run", "-a", binary]
    subprocess.run(command, cwd=work, env=env, check=True, timeout=30)
    print(f"Verified {len(api)} linked functions through both services and {len(checks) // 2} record layouts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("headers", type=Path)
    parser.add_argument("--opengl", choices=["33", "43"], default="33")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir="build") as directory:
        verify(args.headers, Path(directory).resolve(), args.opengl)
