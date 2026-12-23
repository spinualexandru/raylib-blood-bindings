RAYLIB_REV := 19358c40d7bd5bccc1e89676cd445aa78e94795b
RAYLIB ?= $(if $(wildcard .deps/raylib/src/raylib.h),.deps/raylib,../raylib)
SRC := $(RAYLIB)/src
CFLAGS ?= -O2
OPENGL ?= 33
ifneq ($(OPENGL),33)
ifneq ($(OPENGL),43)
$(error OPENGL must be 33 or 43)
endif
endif
export BLOOD_CPU ?= generic
CPPFLAGS += -I$(SRC) -I$(SRC)/external/glfw/include -DPLATFORM_DESKTOP_GLFW \
            -DGRAPHICS_API_OPENGL_$(OPENGL) -D_GLFW_X11
MODULES := rcore rshapes rtextures rtext rmodels raudio rglfw
OBJECTS := $(addprefix build/,$(addsuffix .o,$(MODULES)))
EXAMPLES := build/raylib-examples
STUDIES := shader 8080 ui animation multiplayer mandelbrot

.PHONY: all lib fetch clean generate check-generated test check demo smoke verify-api verify FORCE
.PHONY: examples gallery wave $(STUDIES) capture web
.NOTPARALLEL: verify
all: test

fetch:
	@test ! -e .deps/raylib || { echo ".deps/raylib already exists"; exit 1; }
	git init -q --initial-branch=main .deps/raylib
	git -C .deps/raylib remote add origin https://github.com/raysan5/raylib.git
	git -C .deps/raylib sparse-checkout set src
	git -C .deps/raylib fetch --depth 1 --filter=blob:none origin $(RAYLIB_REV)
	git -C .deps/raylib checkout --detach FETCH_HEAD

lib: build/libraylib.a
build/libraylib.a: $(OBJECTS)
	$(AR) rcs $@ $^

build/config: FORCE
	@test -f "$(SRC)/raylib.h" || { echo "Missing raylib sources. Set RAYLIB or run make fetch."; exit 1; }
	@mkdir -p build
	@echo "$(CC) $(CPPFLAGS) $(CFLAGS) $(MODULES)" > $@.tmp
	@cmp -s $@.tmp $@ || cp $@.tmp $@
	@rm -f $@.tmp

build/%.o: build/config $(SRC)/%.c
	$(CC) $(CPPFLAGS) $(CFLAGS) -std=gnu99 -fPIC -ffunction-sections -fdata-sections -MMD -MP -c $(SRC)/$*.c -o $@

-include $(OBJECTS:.o=.d)

generate:
	python3 tools/generate.py $(SRC)

check-generated:
	python3 tools/generate.py $(SRC) --check

test: lib
	blood test

check: lib
	blood check
	blood lint

demo: lib
	blood build examples.main --release -o build/demo

examples: lib
	blood build studies.main --release -o $(EXAMPLES)

gallery $(STUDIES): examples
	./$(EXAMPLES) --$@ $(ARGS)

wave: examples
	./$(EXAMPLES) $(ARGS)

capture: examples
	python3 tools/capture_examples.py $(CAPTURE)

web:
	python3 tools/web.py $(SRC)

smoke: demo examples
	LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a ./build/demo --smoke
	LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a -s '-screen 0 1280x720x24' sh -ec '\
		./$(EXAMPLES) --one-frame; \
		for name in gallery $(STUDIES); do ./$(EXAMPLES) --$$name --one-frame; done'

verify-api: lib
	python3 tools/verify.py $(SRC) --opengl $(OPENGL)

verify: check-generated check test verify-api smoke

clean:
	rm -rf build
