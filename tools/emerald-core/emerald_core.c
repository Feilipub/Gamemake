/* emerald_core.c — our WebAssembly bridge over libmgba (mGBA, MPL-2.0).
 * M0: run a GBA ROM through our own core + expose video, input, and RAM peek
 * (busRead) which M1 uses to read the overworld player position.
 */
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba/core/interface.h>
#include <mgba/core/log.h>
#include <mgba/internal/gba/gba.h>
#include <mgba/internal/gba/savedata.h>
#include <mgba-util/vfs.h>
#include <emscripten.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

/* mGBA's HLE BIOS logs during boot (Emerald fires CpuFastSet / decompression
   SWIs immediately on reset). mLog() dereferences the default logger; if none
   is set it reads a null/invalid pointer -> "memory access out of bounds" on
   the first frame. A no-op logger with a zeroed filter satisfies it. */
static struct mLogger ec_logger;
static void ec_log(struct mLogger* l, int cat, enum mLogLevel level,
                   const char* fmt, va_list args) {
    (void) l; (void) cat; (void) level; (void) fmt; (void) args;
}

#define EC_W 240
#define EC_H 160

static struct mCore* core = NULL;
static void* romData = NULL;
static uint32_t* videoBuf = NULL;

EMSCRIPTEN_KEEPALIVE
int ec_init(void) {
    memset(&ec_logger, 0, sizeof(ec_logger));
    ec_logger.log = ec_log;
    mLogSetDefaultLogger(&ec_logger);
    core = GBACoreCreate();
    if (!core) return 0;
    mCoreInitConfig(core, NULL);
    if (!core->init(core)) return 0;
    /* Over-allocate: mGBA master's mColor can be wider than 4 bytes depending
       on the color-format build flags, and the software renderer writes
       width*height mColors. Exact-fit (w*h*4) risks an out-of-bounds write on
       the first runFrame -> hard renderer crash. 8 bytes/pixel is a safe cap;
       the extra bytes are harmless if mColor is 4. */
    videoBuf = (uint32_t*) malloc(EC_W * EC_H * 8);
    memset(videoBuf, 0xFF, EC_W * EC_H * 8);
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

/* Load a .sav (SRAM/flash backing) so a real saved game can be continued.
   Call AFTER ec_load_rom; this maps the save and resets so the title's
   "Continue" sees it. The core keeps writing into this buffer during play. */
static void* saveData = NULL;
static int saveSize = 0;
EMSCRIPTEN_KEEPALIVE
int ec_load_save(void* data, int size) {
    if (!core) return 0;
    saveData = malloc(size);
    memcpy(saveData, data, size);
    saveSize = size;
    struct VFile* vf = VFileFromMemory(saveData, size);
    if (!vf) return 0;
    if (!core->loadSave(core, vf)) return 0;
    core->reset(core);
    return 1;
}

/* Expose the GBA's LIVE savedata buffer (the one the game writes to during an
   in-game SAVE), not our load-time VFile copy — mGBA keeps flash in its own
   internal buffer, so reading that is what reflects a fresh save. */
EMSCRIPTEN_KEEPALIVE void* ec_save_ptr(void) {
    if (!core || !core->board) return NULL;
    return ((struct GBA*) core->board)->memory.savedata.data;
}
EMSCRIPTEN_KEEPALIVE int ec_save_size(void) {
    if (!core || !core->board) return 0;
    return (int) GBASavedataSize(&((struct GBA*) core->board)->memory.savedata);
}

EMSCRIPTEN_KEEPALIVE void ec_run_frame(void) { if (core) core->runFrame(core); }
EMSCRIPTEN_KEEPALIVE void* ec_video_ptr(void) { return videoBuf; }
EMSCRIPTEN_KEEPALIVE int ec_width(void)  { return EC_W; }
EMSCRIPTEN_KEEPALIVE int ec_height(void) { return EC_H; }
EMSCRIPTEN_KEEPALIVE void ec_set_keys(int keys) { if (core) core->setKeys(core, (uint32_t) keys); }
EMSCRIPTEN_KEEPALIVE int ec_read8 (unsigned a) { return core ? (int) core->busRead8 (core, a) : 0; }
EMSCRIPTEN_KEEPALIVE int ec_read16(unsigned a) { return core ? (int) core->busRead16(core, a) : 0; }
EMSCRIPTEN_KEEPALIVE int ec_read32(unsigned a) { return core ? (int) core->busRead32(core, a) : 0; }
