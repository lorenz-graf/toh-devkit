// TOH DevKit firmware v0.6: RP2040-Zero as I2C target for the Jolla Phone 2026's TOH connector.
// Board: Waveshare RP2040-Zero, Arduino core "Raspberry Pi Pico/RP2040" by Earle Philhower (rp2040:rp2040).
// Build/flash: see ../README.md.
//
// Wiring (breakout header -> Zero): 5V -> 5V, GND -> GND, SDA -> GP26, SCL -> GP15 (both on the RP2040's I2C1 block).
// The phone has the pull-ups and switches them on only while a program has borrowed the bus.
// CHIP mode (10 kOhm ID): also pin 28 -> 26 and pin 29 -> 15 (the RP2040's other I2C block, I2C0, answers 0x50).
// v0.6: memory-chip image with the assigned vendor ID 0x0002 (was 0x0000, the shared development ID).
//
// WHY NO Wire LIBRARY: the TOH bus is an I3C bus, and its controller does NOT support clock stretching (verified with
// a logic analyzer: it keeps clocking while the target holds SCL low). The RP2040's I2C block holds SCL low after a
// read address until the firmware puts the first byte into its TX FIFO. With the Wire library's interrupt handler
// that took ~9 us, so the phone read shifted/garbage bytes. Here core 1 does nothing but poll the I2C block from RAM
// and answers a read request within a fraction of a microsecond, shorter than the controller's own SCL low phase.
//
// Register protocol (address 0x42): write [reg, data...] to write from reg on; write [reg] then read N bytes to
// read from reg on. The register pointer auto-increments.
//   0x00-0x03  R   magic "TOHD"
//   0x04-0x05  R   firmware version major, minor
//   0x06-0x09  R   uptime in ms, uint32 little endian (snapshot taken when the pointer is set to 0x00-0x09)
//   0x10-0x12  RW  RGB LED red, green, blue (the Zero's WS2812 on GP16)
//   0x14       RW  LED on GP14 (through a 330 Ohm resistor to GND), brightness 0-255 (PWM)
//   0x80       W   bench sink (port: the pointer stays): counts every byte and checks it against the pattern
//                  0, 1, 2, ... 255, 0, ... that restarts at 0 whenever the pointer is set to 0x80
//   0x81       R   bench source (port): returns 0, 1, 2, ... 255, 0, ... restarting at 0 whenever the pointer is set
//   0x84-0x87  R   bench: bytes received at 0x80, uint32 LE (since the last reset)
//   0x88-0x8B  R   bench: pattern errors at 0x80, uint32 LE (resyncs to the received byte after an error)
//   0x8C       W   write 0x5A = reset the bench counters
//   0xF0       W   write 0xB0 = reboot into the USB bootloader (BOOTSEL), for flashing without the button
//
// I2C 0x50: read-only TOH memory-chip image (toh_image.h, from ../../scripts/make_toh_image.py), 8-bit data address
// like an AT24C16 block: write [addr] then read. Lets the DevKit use the 10 kOhm ID (CHIP mode): symbiosis reads it
// 100 ms after power-on, and the phone then knows the cover by the image's vendor/product ID and name. In DEV mode
// (6.2 kOhm) nobody reads it, so it does no harm. Each pin belongs to one I2C block only, so 0x50 needs its own pin
// pair (28/29) wired to the same bus lines.
#include <hardware/i2c.h>
#include <hardware/gpio.h>
#include <Adafruit_NeoPixel.h>
#include "toh_image.h"
// Diagnostics: build with DEBUG_SERIAL=1 to print counters over USB serial once a second
// (arduino-cli ... --build-property "compiler.cpp.extra_flags=-DDEBUG_SERIAL=1").
#ifndef DEBUG_SERIAL
#define DEBUG_SERIAL 0
#endif

const uint8_t ADDR = 0x42, PIN_SDA = 26, PIN_SCL = 15, PIN_LED = 16, PIN_GP14 = 14;
#define I2C_HW i2c1   // the block that owns PIN_SDA/PIN_SCL: i2c0 for e.g. GP0/1 or GP28/29, i2c1 for GP26/GP15
const uint8_t CHIP_ADDR = 0x50, PIN_CHIP_SDA = 28, PIN_CHIP_SCL = 29;
#define I2C_CHIP i2c0  // the block that owns GP28/GP29
const uint8_t VER_MAJOR = 0, VER_MINOR = 6;
const uint8_t REG_UPTIME = 0x06, REG_LED = 0x10, REG_GP14 = 0x14, REG_BOOT = 0xF0, BOOT_MAGIC = 0xB0;
const uint8_t REG_SINK = 0x80, REG_SOURCE = 0x81, REG_BCOUNT = 0x84, REG_BERR = 0x88, REG_BRESET = 0x8C,
              BRESET_MAGIC = 0x5A;

// The Zero's LED takes red, green, blue in this order (NEO_GRB showed green as red)
Adafruit_NeoPixel led(1, PIN_LED, NEO_RGB + NEO_KHZ800);
volatile uint8_t regs[256];
volatile bool ledDirty = true, gp14Dirty = true, bootReq = false;
volatile uint32_t nWrites = 0, nReads = 0, nAborts = 0, nLoops = 0;
static uint32_t benchCount = 0, benchErr = 0;   // core 1 only
static uint8_t sinkNext = 0, srcNext = 0;

static void __not_in_flash_func(publishBench)() {
  for (int i = 0; i < 4; i++) {
    regs[REG_BCOUNT + i] = (benchCount >> (8 * i)) & 0xFF;
    regs[REG_BERR + i] = (benchErr >> (8 * i)) & 0xFF;
  }
}

static void __not_in_flash_func(snapshotUptime)() {
  uint32_t t = millis();
  for (int i = 0; i < 4; i++) regs[REG_UPTIME + i] = (t >> (8 * i)) & 0xFF;
}

// 0x50: the memory-chip image (block 0 only; the data address wraps at 256 like a real chip)
static uint8_t chipImage[256];   // RAM copy (.bss): the poll loop must not wait on flash
static void __not_in_flash_func(chipPoll)(i2c_hw_t *c, uint8_t &cptr) {
  uint32_t raw = c->raw_intr_stat;
  if (raw & I2C_IC_RAW_INTR_STAT_TX_ABRT_BITS) (void)c->clr_tx_abrt;   // first, as for 0x42
  if (raw & I2C_IC_RAW_INTR_STAT_RD_REQ_BITS) {
    c->data_cmd = chipImage[cptr++];
    (void)c->clr_rd_req;
  }
  while (c->status & I2C_IC_STATUS_RFNE_BITS) {
    uint32_t dc = c->data_cmd;
    if (dc & I2C_IC_DATA_CMD_FIRST_DATA_BYTE_BITS) cptr = dc & 0xFF;   // data address; further bytes ignored
  }
  if (raw & I2C_IC_RAW_INTR_STAT_STOP_DET_BITS) (void)c->clr_stop_det;
  if (raw & I2C_IC_RAW_INTR_STAT_START_DET_BITS) (void)c->clr_start_det;
  if (raw & I2C_IC_RAW_INTR_STAT_RESTART_DET_BITS) (void)c->clr_restart_det;
}

// Core 1: poll both I2C blocks forever. Runs from RAM so a flash cache miss can't delay an answer.
static void __not_in_flash_func(i2cTargetLoop)() {
  i2c_hw_t *h = I2C_HW->hw, *c = I2C_CHIP->hw;
  uint8_t ptr = 0, cptr = 0;
  for (;;) {
    chipPoll(c, cptr);
#if DEBUG_SERIAL
    nLoops++;
#endif
    uint32_t raw = h->raw_intr_stat;
    // v0.4 lock-up fix: clear a pending TX abort BEFORE answering a read. While the abort flag is set, the TX FIFO
    // discards writes, so the answer got lost and the RP2040 held SCL low until a reset.
    if (raw & I2C_IC_RAW_INTR_STAT_TX_ABRT_BITS) { (void)h->clr_tx_abrt; nAborts++; }  // e.g. leftover byte flushed
    if (raw & I2C_IC_RAW_INTR_STAT_RD_REQ_BITS) {            // controller wants a byte: answer at once
      h->data_cmd = (ptr == REG_SOURCE) ? srcNext++ : regs[ptr++];
      (void)h->clr_rd_req;
      nReads++;
    }
    while (h->status & I2C_IC_STATUS_RFNE_BITS) {            // received bytes
      uint32_t dc = h->data_cmd;
      uint8_t v = dc & 0xFF;
      if (dc & I2C_IC_DATA_CMD_FIRST_DATA_BYTE_BITS) {       // first byte after the address = register pointer
        ptr = v;
        if (ptr <= REG_UPTIME + 3) snapshotUptime();
        else if (ptr == REG_SINK) sinkNext = 0;
        else if (ptr == REG_SOURCE) srcNext = 0;
        else if (ptr >= REG_BCOUNT && ptr < REG_BERR + 4) publishBench();
        nWrites++;
      } else if (ptr == REG_SINK) {                           // port: the pointer stays
        benchCount++;
        if (v != sinkNext) benchErr++;
        sinkNext = v + 1;
      } else {
        if (ptr >= REG_LED && ptr <= REG_LED + 2) { regs[ptr] = v; ledDirty = true; }
        else if (ptr == REG_GP14) { regs[ptr] = v; gp14Dirty = true; }
        else if (ptr == REG_BOOT && v == BOOT_MAGIC) bootReq = true;
        else if (ptr == REG_BRESET && v == BRESET_MAGIC) { benchCount = benchErr = 0; publishBench(); }
        ptr++;                                                 // writes to read-only registers are ignored
      }
    }
    if (raw & I2C_IC_RAW_INTR_STAT_STOP_DET_BITS) (void)h->clr_stop_det;
    if (raw & I2C_IC_RAW_INTR_STAT_START_DET_BITS) (void)h->clr_start_det;
    if (raw & I2C_IC_RAW_INTR_STAT_RESTART_DET_BITS) (void)h->clr_restart_det;
  }
}

void setup() {
#if DEBUG_SERIAL
  Serial.begin(115200);
#endif
  regs[0] = 'T'; regs[1] = 'O'; regs[2] = 'H'; regs[3] = 'D';
  regs[4] = VER_MAJOR; regs[5] = VER_MINOR;
  regs[REG_LED] = 0; regs[REG_LED + 1] = 0; regs[REG_LED + 2] = 8;  // dim blue = "running, nothing received yet"
  regs[REG_GP14] = 0;
  pinMode(PIN_GP14, OUTPUT);
  led.begin();
}

void setup1() {
  // 1 MHz settings: short spike filter and SDA hold time, so the answer goes out early
  i2c_init(I2C_HW, 1000000);
  i2c_set_slave_mode(I2C_HW, true, ADDR);
  gpio_set_function(PIN_SDA, GPIO_FUNC_I2C);
  gpio_set_function(PIN_SCL, GPIO_FUNC_I2C);
  gpio_pull_up(PIN_SDA);  // weak (~50 kOhm) internal pull-ups only keep the lines defined while the phone's are off
  gpio_pull_up(PIN_SCL);
  memcpy(chipImage, TOH_IMAGE, sizeof chipImage);
  i2c_init(I2C_CHIP, 1000000);
  i2c_set_slave_mode(I2C_CHIP, true, CHIP_ADDR);
  gpio_set_function(PIN_CHIP_SDA, GPIO_FUNC_I2C);
  gpio_set_function(PIN_CHIP_SCL, GPIO_FUNC_I2C);
  i2cTargetLoop();        // never returns
}

void loop1() {}

void loop() {
  if (ledDirty) {
    ledDirty = false;
    led.setPixelColor(0, led.Color(regs[REG_LED], regs[REG_LED + 1], regs[REG_LED + 2]));
    led.show();
  }
  if (gp14Dirty) {
    gp14Dirty = false;
    analogWrite(PIN_GP14, regs[REG_GP14]);  // default range 0-255
  }
#if DEBUG_SERIAL
  static uint32_t next = 0;
  if (millis() >= next) {
    next = millis() + 1000;
    i2c_hw_t *h = I2C_HW->hw;
    Serial.printf("t=%lu loops=%lu writes=%lu reads=%lu aborts=%lu | status=%02lx raw=%04lx abrt_src=%05lx txflr=%lu rxflr=%lu en=%lu | sda=%d scl=%d\n",
                  millis(), nLoops, nWrites, nReads, nAborts, h->status, h->raw_intr_stat, h->tx_abrt_source, h->txflr,
                  h->rxflr, h->enable_status, gpio_get(PIN_SDA), gpio_get(PIN_SCL));
  }
#endif
  if (bootReq) { delay(20); rp2040.rebootToBootloader(); }
}
