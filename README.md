# raylib-blood-bindings

Call the official [raylib 6.5-dev C library](https://github.com/raysan5/raylib/tree/19358c40d7bd5bccc1e89676cd445aa78e94795b) from Blood. Use [`raylib.RL`](src/rl.blood) to follow raylib's C examples with the original function names, or [`raylib.C`](src/api.blood) for snake_case. Both services call the same library. The [Blood port](https://github.com/spinualexandru/raylib-blood) is a separate project.

The bindings cover **943 functions, 41 records, and 576 constants** across all five headers in [raylib's binding guide](https://github.com/raysan5/raylib/blob/master/BINDINGS.md#recommendations-for-binding-authors). Browse the [API index](api.tsv), [records](src/types.blood), and [constants](src/constants.blood).

| Header | Functions | Original name | Blood name |
| --- | ---: | --- | --- |
| `raylib.h` | 620 | `RL.InitWindow` | `C.init_window` |
| `raymath.h` | 146 | `RL.Vector2Rotate` | `C.vector2_rotate` |
| `rlgl.h` | 164 | `RL.rlGetVersion` | `C.rl_get_version` |
| `rcamera.h` | 12 | `RL.CameraMoveUp` | `C.camera_move_up` |
| `rgestures.h` | 1 additional | `RL.UpdateGestures` | `C.update_gestures` |

The other eight gesture functions are already declared in `raylib.h`.

## Run the examples

[![The launcher for Liquid Ruby, Plasma, Pulse, Night Flight, Solar Rush and Mandelbrot](examples/media/gallery.png)](examples/README.md)

Run `make gallery` to browse the six interactive demos. They call `raylib.C` directly. The [example guide](examples/README.md) includes source links, controls, screenshots, nine-second recordings, and instructions for LAN play.

The tested desktop setup is Blood 0.0.19 on Linux x86-64 with GLFW, X11, and OpenGL 3.3 or 4.3. Install [Blood](https://github.com/anomalyco/blood/releases), Git, Make, a C compiler, Clang, and the X11 and OpenGL development libraries. On Ubuntu 24.04 or newer the following packages also cover the headless tests.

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

OpenGL 3.3 is the desktop default. For compute shaders and shader storage buffers, use `make -j4 OPENGL=43 lib` on a machine with OpenGL 4.3 support. Pass `OPENGL=43` on subsequent Make commands too. Changing the setting rebuilds the C archive.

## Build for the web

The experimental [Comet example](examples/web/src/main.blood) uses the C-style API and WebGL 1. Hold and drag to move its center. Install Blood 0.0.19, Python 3.10+, Clang, and the [Emscripten SDK](https://emscripten.org/docs/getting_started/downloads.html). With the raylib sources fetched, run these commands from the bindings checkout.

```sh
/path/to/emsdk/emsdk install 7.0.5
/path/to/emsdk/emsdk activate 7.0.5
source /path/to/emsdk/emsdk_env.sh
make web
```

Open `build/web/index.html` directly in a browser with WebGL and WebAssembly SIMD. The file includes the WebAssembly module and can be uploaded as a single page. To customize the example, edit `frame` in [main.blood](examples/web/src/main.blood) and rebuild. The [Emscripten loop](examples/web/main.c) calls it once per frame.

The [web builder](tools/web.py) generates 32-bit pointer fields and OpenGL ES 2.0 constants in a temporary workspace. It uses Blood's LLVM output and makes the runtime's freestanding C stubs private so raylib can use Emscripten's libc with a single allocator. This integration is specific to the tested toolchain. Comet exercises drawing, timing, input, and font access in Chromium. The desktop gallery, LAN sockets, and OpenGL 4.3 features are outside this web example.

## Use it in your project

Build the unmodified C library once with `make -j4 lib` in the bindings checkout. It writes `build/libraylib.a`. The package links `-lraylib`, so a matching installed library also works if you build with Blood directly and leave the local archive absent. **Match the pinned headers and library.** Raylib 6.2 takes `double` arguments for projection functions such as `MatrixPerspective` and `rlFrustum`. This revision takes `float`, which changes the calling convention.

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
    provide { raylib.RL } {
        raylib.RL.InitWindow(800, 450, c"Hello from Blood")
        defer raylib.RL.CloseWindow()
        raylib.RL.SetTargetFPS(60)
        while !raylib.RL.WindowShouldClose() {
            raylib.RL.BeginDrawing()
            raylib.RL.ClearBackground(move raylib.BLACK)
            raylib.RL.DrawCircle(400, 200, 60.0, move raylib.RED)
            raylib.RL.DrawText(c"Hello from Blood", 300, 300, 24, move raylib.RAYWHITE)
            raylib.RL.EndDrawing()
        }
    }
}
```

## Calling conventions and ownership

The Blood sources use no `std.Unsafe`. These are low-level bindings. **C ownership, buffer bounds, and lifetimes are the caller's responsibility.**

- Use `move` for by-value records and `mut` for in-place operations. Records are copyable. Copying an image, texture, or sound copies its handle. Release the underlying resource exactly once with its matching unload operation.
- Pass C string literals as `c"…"`. For dynamic text use `std.ffi.CStr.from_str` inside `provide { std.mem.Arena }`. Copy borrowed strings with `.to_str()` before the backing storage expires or raylib reuses it.
- Pass slices for `@ptr` arguments. Supply the correct element or byte count separately, as specified by raylib. Keep storage alive for retained pointers, including music decoded from memory. Set or clear callback registrations while the corresponding operations are idle.
- Pointer fields use an opaque [Address](src/address.blood) because Blood 0.0.19 cannot pass a record containing a typed FFI pointer by mutable reference. The adapter checks the target pointer width at compile time. Function parameters and results use typed pointers where applicable.
- Provide [`raylib.Resources`](src/resources.blood) for two allocations that need typed cleanup. Free the rectangles from `GenImageFontAtlas` with `free_atlas_rectangles` and unload the image separately. For `LoadMaterials`, pass the original pointer and count to `material_at` and `unload_materials`. The latter releases every material and frees the array. Never unload a borrowed element separately.
- C typedefs share one Blood record. Use `Texture` for `Texture2D` and `TextureCubemap`, `RenderTexture` for `RenderTexture2D`, `Camera3D` for `Camera`, and `Vector4` for `Quaternion`.
- The C macros `MatrixToFloat(m)` and `Vector3ToFloat(v)` correspond to `raylib.RL.MatrixToFloatV(move m).v` and `raylib.RL.Vector3ToFloatV(move v).v`.

**940 operations bind directly.** The [C adapter](native/varargs.c) forwards `TraceLog` and `TextFormat` with a literal `"%s"` format. Use Blood string interpolation for dynamic messages. `SetTraceLogCallback` delivers a formatted byte slice valid during the callback.

## Verify or regenerate

```sh
make test          # CPU tests, no window or audio device needed
make verify-api    # Link every function from a separate workspace and check layouts
make smoke         # Render the gallery and every demo under Xvfb, including texture readback
make verify        # Run all checks, including Blood check, lint, and regeneration checks
make OPENGL=43 verify  # Also dispatch a compute shader and check its buffer contents
make generate      # Update the checked-in declarations from the selected headers
```

Desktop verification uses Python 3.10+, Clang, `nm`, Xvfb, Mesa software rendering, and an ALSA null device. An independent Clang check compares the generated API with the five headers, including the names and values of all 426 enumerators. A separate Blood consumer links every function under both names, checks every record's size and alignment against C, and exercises callbacks, audio streaming, font atlases, and materials. The link check never invokes untested operations with fabricated handles.

When updating raylib, pin the revision in [Makefile](Makefile), point `RAYLIB` at that checkout, and review the header changes and expected counts in [the generator](tools/generate.py). Run `make generate`, inspect the API diff, and verify both desktop configurations and the web example.

The generated declarations are adapted from raylib by Ramon Santamaria and contributors. See the [zlib license](LICENSE).
