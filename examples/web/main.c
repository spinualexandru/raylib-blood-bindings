#include <emscripten/emscripten.h>

extern void render_frame(void);

int main(void) {
    emscripten_set_main_loop(render_frame, 0, 0);
    return 0;
}
