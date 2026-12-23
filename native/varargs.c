// Fixed signatures for the three raylib APIs involving variadic arguments.
// Keep the declarations here so consumers only need the compiled library.
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>

#ifdef __wasm32__
_Static_assert(sizeof(void *) == 4, "Web raylib.Address requires 32-bit pointers");
#else
_Static_assert(sizeof(void *) == 8, "Desktop raylib.Address requires 64-bit pointers");
#endif

extern void TraceLog(int level, const char *format, ...);
extern const char *TextFormat(const char *format, ...);
extern void SetTraceLogCallback(void (*callback)(int, const char *, va_list));

void rbb_trace_log(int level, const char *message) {
    TraceLog(level, "%s", message);
}

const char *rbb_text_format(const char *text) {
    return TextFormat("%s", text);
}

typedef void (*Logger)(int, const unsigned char *, size_t);
static Logger logger;

static void dispatch(int level, const char *format, va_list args) {
    char local[1024];
    va_list copy;
    va_copy(copy, args);
    int length = vsnprintf(local, sizeof(local), format, copy);
    va_end(copy);
    if (length < 0 || !logger) return;

    if ((size_t)length < sizeof(local)) {
        logger(level, (const unsigned char *)local, (size_t)length);
        return;
    }
    char *text = malloc((size_t)length + 1);
    if (!text) return;
    if (vsnprintf(text, (size_t)length + 1, format, args) == length) {
        logger(level, (const unsigned char *)text, (size_t)length);
    }
    free(text);
}

void rbb_set_trace_log_callback(Logger callback) {
    logger = callback;
    SetTraceLogCallback(callback ? dispatch : NULL);
}
