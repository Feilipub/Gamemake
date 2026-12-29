/* emerald_core.c — our WebAssembly bridge over libmgba (mGBA, MPL-2.0).
 *
 * Milestone 0: run a GBA ROM in the browser through our OWN core and expose
 * the pieces the online app needs:
 *   - video framebuffer + input         (render + controls)
 *   - RAM peek (busRead8/16/32)          (M1: read overworld player position)
 *   - RAM poke placeholder               (later: inject remote avatars)
 * Written against libmgba's public mCore API (see include/mgba/core/core.h).
 * mGBA is MPL-2.0; this bridge is our own code.
 */
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba/core/interface.h>
#include <mgba-util/vfs.h>
#include <emscripten.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define EC_W 240
#define EC_H 160

static struct mCore* core = NULL;
static void* romData = NULL;
static uint32_t* videoBuf = NULL;

EMSCRIPTEN_KEEPALIVE
int ec_init(void) {
    core = GBACoreCreate();
    if (!core) return 0;
    mCoreInitConfig(core, NULL);
    core->init(core);
    videoBuf = (uint32_t*) malloc(EC_W * EC_H * sizeof(uint32_t));
    memset(videoBuf, 0xFF, EC_W * EC_H * sizeof(uint32_t));
    core->setVideoBuffer(core, (mColor*) videoBuf, EC_W);
    return 1;
}

EMSCRIPTEN_KEEPALIVE
int ec_load_rom(void* data, int size) {
    if (!core) return 0;
    romData = malloc(size);
    memcpy(romData, data, size);
    struct VFile* vf = VFileFromMemory(romData, size);
    if (!vf) return 0;
    if (!core->loadROM(core, vf)) return 0;
    core->reset(core);
    return 1;
}

EMSCRIPTEN_KEEPALIVE void ec_run_frame(void) { if (core) core->runFrame(core); }
EMSCRIPTEN_KEEPALIVE void* ec_video_ptr(void) { return videoBuf; }
EMSCRIPTEN_KEEPALIVE int ec_width(void)  { return EC_W; }
EMSCRIPTEN_KEEPALIVE int ec_height(void) { return EC_H; }
EMSCRIPTEN_KEEPALIVE void ec_set_keys(int keys) { if (core) core->setKeys(core, (uint32_t) keys); }

/* RAM access — the foundation for overworld sync (M1). */
EMSCRIPTEN_KEEPALIVE int ec_read8 (unsigned a) { return core ? (int) core->busRead8 (core, a) : 0; }
EMSCRIPTEN_KEEPALIVE int ec_read16(unsigned a) { return core ? (int) core->busRead16(core, a) : 0; }
EMSCRIPTEN_KEEPALIVE int ec_read32(unsigned a) { return core ? (int) core->busRead32(core, a) : 0; }
