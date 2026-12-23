# raylib-blood-bindings

Use [raylib 6.5-dev](https://github.com/raysan5/raylib/tree/19358c40d7bd5bccc1e89676cd445aa78e94795b) from Blood through the `raylib.C` service. The official C library runs the graphics, audio, input, and math code. This repository contains the declarations, a small adapter for variadic calls, interactive examples, and tests. The [Blood port](https://github.com/spinualexandru/raylib-blood) is a separate project.

The bindings cover **943 functions, 41 records, and 572 constants** from `raylib.h`, `raymath.h`, `rlgl.h`, `rcamera.h`, and `rgestures.h`. Look up a C name in the [API index](api.tsv) or browse the [Blood signatures](src/api.blood), [records](src/types.blood), and [constants](src/constants.blood).

## Run the examples

[![The launcher for Liquid Ruby, Plasma, Pulse, Night Flight, Solar Rush and Mandelbrot](examples/media/gallery.png)](examples/README.md)

Run `make gallery` to browse the six interactive demos. They call `raylib.C` directly. The [example guide](examples/README.md) includes source links, controls, screenshots, nine-second recordings, and instructions for LAN play.

The tested setup is Blood 0.0.19 on Linux x86-64 with GLFW, X11, and OpenGL 3.3. Install [Blood](https://github.com/anomalyco/blood/releases), Git, Make, a C compiler, Clang, and the X11 and OpenGL development libraries. On Ubuntu 24.04 or newer the following packages also cover the headless tests.

```sh
sudo apt-get install build-essential clang python3 git libx11-dev libxrandr-dev \
    libxinerama-dev libxcursor-dev libxi-dev libgl-dev libgl1-mesa-dri \
    libasound2t64 xvfb xauth
```

```sh
git clone https://github.com/spinualexandru/raylib-blood-bindings.git
cd raylib-blood-bindings
make fetch
make -j4 gallery
```

Click a preview, press 1 through 6, or use the arrow keys and Enter. Escape returns to the gallery. You can also launch a single demo with `make shader`, `make 8080`, `make ui`, `make animation`, `make multiplayer`, or `make mandelbrot`.

Two standalone demos are available too. Run `make wave` for [Wave Field](examples/studies/src/window.blood), a 3D grid of animated cubes. For the original [Orbits](examples/src/main.blood), run `make demo` followed by `./build/demo`. Drag to move the center and hold Space to pause.

`make fetch` downloads just the upstream source tree at revision `19358c40d7bd5bccc1e89676cd445aa78e94795b` into `.deps/raylib`. If you already have that revision in `../raylib`, skip the fetch. To select a different directory, pass `RAYLIB=/path/to/raylib` to Make.

## Use it in your project

Build the unmodified C library once with `make -j4 lib` in the bindings checkout. It writes `build/libraylib.a`. The package links `-lraylib`, so a matching installed library also works if you build with Blood directly and leave the local archive absent.

Add the bindings checkout and your app as members of your workspace. For example, put this in `workspace.blood` one directory above both packages.

```blood
Workspace { members: ["raylib-blood-bindings", "app"] }
```

Grant the FFI dependency in `app/package.blood`.

```blood
Package {
    name: "app"
    entry: "app.main"
    deps: [Dep { name: "raylib", allow_ffi: true }]
}
```

Save the following as `app/src/main.blood` and run `blood build app.main -o hello` from the workspace root.

```blood
namespace app

pub fn main() {
    provide { raylib.C } {
        raylib.C.init_window(800, 450, c"Hello from Blood")
        defer raylib.C.close_window()
        raylib.C.set_target_fps(60)
        while !raylib.C.window_should_close() {
            raylib.C.begin_drawing()
            raylib.C.clear_background(move raylib.BLACK)
            raylib.C.draw_circle(400, 200, 60.0, move raylib.RED)
            raylib.C.draw_text(c"Hello from Blood", 300, 300, 24, move raylib.RAYWHITE)
            raylib.C.end_drawing()
        }
    }
}
```

## Calling conventions and ownership

The Blood sources use no `std.Unsafe`. These are low-level bindings. **C ownership, buffer bounds, and lifetimes are the caller's responsibility.**

- Use `move` for by-value records and `mut` for in-place operations. Records are copyable. Copying an image, texture, or sound copies its handle. Release the underlying resource exactly once with its matching unload operation.
- Pass C string literals as `c"…"`. For dynamic text use `std.ffi.CStr.from_str` inside `provide { std.mem.Arena }`. Copy borrowed strings with `.to_str()` before the backing storage expires or raylib reuses it.
- Pass slices for `@ptr` arguments. Supply the correct element or byte count separately, as specified by raylib. Keep storage alive for retained pointers, including music decoded from memory. Set or clear callback registrations while the corresponding operations are idle.
- Pointer fields use an opaque [Address](src/address.blood) because Blood 0.0.19 cannot pass a record containing a typed FFI pointer by mutable reference. The adapter checks for 64-bit pointers at compile time. Function parameters and results use typed pointers where applicable.
- C typedefs share one Blood record. Use `Texture` for `Texture2D` and `TextureCubemap`, `RenderTexture` for `RenderTexture2D`, `Camera3D` for `Camera`, and `Vector4` for `Quaternion`.

**940 operations bind directly.** The [C adapter](native/varargs.c) forwards `TraceLog` and `TextFormat` with a literal `"%s"` format. Use Blood string interpolation for dynamic messages. `SetTraceLogCallback` delivers a formatted byte slice valid during the callback.

## Verify or regenerate

```sh
make test          # CPU tests, no window or audio device needed
make verify-api    # Link every function from a separate workspace and check layouts
make smoke         # Render the gallery and every demo under Xvfb, including texture readback
make verify        # Run all checks, including Blood check, lint, and regeneration checks
make generate      # Update the checked-in declarations from the selected headers
```

Verification uses Python 3.10+, Clang, `nm`, Xvfb, Mesa software rendering, and an ALSA null device. It checks every record's size and alignment against C and exercises callbacks and audio streaming. The link check never invokes untested operations with fabricated handles.

The generated declarations are adapted from raylib by Ramon Santamaria and contributors. See the [zlib license](LICENSE).
