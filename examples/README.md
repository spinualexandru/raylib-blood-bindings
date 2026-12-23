# Blood × raylib bindings

After [setting up raylib](../README.md#run-the-examples), run `make gallery` from the repository root. Click a preview, press a number from 1 to 6, or use the arrow keys and Enter. Escape takes you back to the gallery. If you start a single example, Escape closes its window.

The [gallery](studies/src/gallery.blood) and all six demos use the `raylib.C` bindings. Each screenshot links to a nine-second recording captured from the bindings build. You can also open [the video gallery](media/index.html) locally after cloning the repo.

For a browser example, [build Comet with Emscripten](../README.md#build-for-the-web). Its [Blood source](web/src/main.blood) uses the original raylib function names through `raylib.RL`. Hold and drag to move the orbiting dots.

| 01 · Liquid Ruby | 02 · Plasma |
| --- | --- |
| [![A reflective crimson ring and orbiting droplets](media/shader.png)](media/shader.mp4) | [![Plasma running next to its Intel 8080 registers](media/8080.png)](media/8080.mp4) |
| `make shader` · [Blood](studies/src/shader.blood) · [GLSL](assets/shaders/liquid.fs) · [PNG](media/shader.png) · [MP4](media/shader.mp4) | `make 8080` · [CPU](studies/src/i8080.blood) · [Arcade board](studies/src/arcade.blood) · [PNG](media/8080.png) · [MP4](media/8080.mp4) |
| **03 · Pulse** | **04 · Night Flight** |
| [![Four rows of illustrated drum pads and an oscilloscope](media/ui.png)](media/ui.mp4) | [![A mechanical moth in flight with a wing angle plot and timeline](media/animation.png)](media/animation.mp4) |
| `make ui` · [Interface](studies/src/ui.blood) · [Synthesizer](studies/src/sequencer.blood) · [PNG](media/ui.png) · [MP4](media/ui.mp4) | `make animation` · [Motion](studies/src/animation.blood) · [Wing art](studies/src/animation_wings.blood) · [PNG](media/animation.png) · [MP4](media/animation.mp4) |
| **05 · Solar Rush** | **06 · Mandelbrot** |
| [![Two ships racing for sparks around a ringed planet](media/multiplayer.png)](media/multiplayer.mp4) | [![Mandelbrot set with glowing red contours and a locator map](media/mandelbrot.png)](media/mandelbrot.mp4) |
| `make multiplayer` · [Game](studies/src/multiplayer.blood) · [UDP](studies/src/multiplayer_udp.blood) · [PNG](media/multiplayer.png) · [MP4](media/multiplayer.mp4) | `make mandelbrot` · [Viewer](studies/src/mandelbrot.blood) · [GLSL](assets/shaders/mandelbrot.fs) · [PNG](media/mandelbrot.png) · [MP4](media/mandelbrot.mp4) |

## Standalone demos

- **[Wave Field](studies/src/window.blood)** runs with `make wave`. Use Left and Right to turn the camera, Space to pause, and Escape to quit.
- **[Orbits](src/main.blood)** runs with `make demo && ./build/demo`. Drag to move the center, hold Space to pause, and press Escape to quit.

## What to try

- **Liquid Ruby.** Drag the shape to rotate it, press Left or Right to switch between ruby, silver and rose, and press Space to freeze the deformation. The fragment shader traces a signed distance field and computes the highlights without an environment texture.
- **Plasma.** Move with Up and Down, hold Space to fire and press R to restart. Each cell that slips through costs one of three shields. P pauses the processor. N pauses and steps through one instruction or interrupt acknowledgement. The monitor samples the registers during play and shows the exact program counter when paused.
- **Pulse.** Click a pad to edit a step or a track name to mute it. Click a preset, clear the grid or change tempo with the on-screen buttons or Up and Down. Space toggles playback. The four voices use synthesized PCM at 48 kHz. The sequencer still advances if audio is unavailable.
- **Night Flight.** Press Space to pause, drag the timeline to scrub, and use Up and Down to change speed. Watch the wing-angle trace as the articulated wings transition from flapping to gliding.
- **Solar Rush.** Collect 16 sparks before the other pilot. A, S and D steer the red ship into the inner, middle and outer orbits. J, K and L do the same for the white ship. Press R to restart. The default game uses one keyboard.
- **Mandelbrot.** Scroll to zoom around the pointer or hold + or − to zoom around the center. Drag to pan, P to change palette and R to reset. Space starts or pauses a guided flight into Seahorse Valley. The overview tracks the visible region.

### The Plasma cartridge

The [assembly](rom/plasma.asm) and [512-byte ROM](rom/plasma.rom) are original to this example. The ROM controls spawning, movement, collisions, weapon cooldown, shields and scoring. The Blood board budgets a 2 MHz CPU at 60 Hz and raises RST 1 at each vertical blank. It connects the controls to input port 1, reads the shield count from output port 2, and [renders sprites](studies/src/arcade_video.blood) from emulated RAM onto a 208 × 130 render texture. A vertically flipped source rectangle displays that texture at four times its native resolution. The CPU implements the documented 8080 instructions. The board and I/O map are specific to Plasma.

The binary is ready to run. To rebuild it, use asm80 1.11.14 from `examples/rom`.

```sh
asm80 -n -m I8080 -t bin -o plasma.rom plasma.asm
```

### Two machines or two processes

Run `make examples` on both machines. The host plays red and runs the simulation. The guest plays white and sends lane selections. Only the host can restart. The protocol is unauthenticated and intended for a trusted LAN. The host listens on UDP port 24772 on all IPv4 interfaces. The first valid guest occupies the slot until two seconds of silence.

```sh
# First terminal
./build/raylib-examples --multiplayer --host

# Second terminal. Replace the loopback address with the host's LAN IPv4 address for another machine.
./build/raylib-examples --multiplayer --join 127.0.0.1
```

## Recording

The gallery uses frames rendered by the examples themselves. The [capture script](../tools/capture_examples.py) needs Python 3, FFmpeg with libx264 and about 1 GiB of temporary space. The regular builds and playback of the included videos do not require FFmpeg. Set `FFMPEG` if the executable is outside your PATH. Run the following commands at the repository root.

```sh
make capture
make capture CAPTURE="ui 8080"
xvfb-run -a -s '-screen 0 1280x720x24' make capture
```

These are alternative ways to refresh all media, refresh just two examples or record headlessly. Each video has 270 frames at 1280 × 720 and 30 fps. A fixed simulation step keeps the capture independent of rendering speed. The games use automatic pilots, the UI replays pointer actions, and the fractal viewer follows its guided tour. The games and sequencer render a synchronized soundtrack through the [same mixer](studies/src/soundtrack.blood) used for live playback. Each captured frame contributes 1,600 mono samples to a 48 kHz float stream. The other three recordings are silent.

For a single still, build with `make examples` and specify a zero-based frame number. Pass `--auto` to watch the scripted inputs in a live window.

```sh
./build/raylib-examples --mandelbrot --shot build/spiral.png --at 235
./build/raylib-examples --8080 --auto
```

## Design and assets

The black backgrounds, crimson accents, halftone shading and type choices take inspiration from the [Blood language website](https://blood-lang.org/). The examples generate their own artwork and sound. [Anton](assets/anton/OFL.txt) and [Space Mono](assets/spacemono/OFL.txt) are included under the SIL Open Font License. Font sources are [Google Fonts Anton](https://github.com/google/fonts/tree/main/ofl/anton) and [Google Fonts Space Mono](https://github.com/google/fonts/tree/main/ofl/spacemono).
