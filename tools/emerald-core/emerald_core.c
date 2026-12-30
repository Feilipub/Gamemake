/* emerald_core.c — our WebAssembly bridge over libmgba (mGBA, MPL-2.0).
 * M0: run a GBA ROM through our own core + expose video, input, and RAM peek
 * (busRead) which M1 uses to read the overworld player position.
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
    if (!core->init(core)) return 0;
    videoBuf = (uint32_t*) malloc(EC_W * EC_H * sizeof(uint32_t));
    memset(videoBuf, 0xFF, EC_W * EC_H * sizeof(uint32_t));
    core->setVideoBuffer(core, (mColor*) videoBuf, EC_W);
    /* Audio must be sized before runFrame, or the core writes into a
       zero-capacity buffer. 2048 samples is plenty for a 60fps frame. */
    core->setAudioBufferSize(core, 2048);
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
EMSCRIPTEN_KEEPALIVE int ec_read8 (unsigned a) { return core ? (int) core->busRead8 (core, a) : 0; }
EMSCRIPTEN_KEEPALIVE int ec_read16(unsigned a) { return core ? (int) core->busRead16(core, a) : 0; }
EMSCRIPTEN_KEEPALIVE int ec_read32(unsigned a) { return core ? (int) core->busRead32(core, a) : 0; }
