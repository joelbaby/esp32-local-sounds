# Validation for the XiaoZhi 2.6.0 integration

The table records firmware builds at XiaoZhi 2.6.0
(`4de00aed740595a8713b01f8332b9b2cf30685bc`) or 2.5.3
(`addb1ed59bd71e09a6a5e0c52ad2f1c474aa8ca1`) and ESP-IDF
`9a97f6c54ec638111ce55cd36581b3c192f15207`. All three combined builds used
Animated Faces `b32f91021d41bece84ef8179a9a2c558c6837623`.

| Firmware profile | Integration | Application / partition bytes | Assets / partition bytes |
|---|---|---:|---:|
| 2.6.0 S3 `bread-compact-wifi-128x64` | Sounds + Faces | 2,721,840 / 4,128,768 | 561,101 / 8,388,608 |
| 2.6.0 C3 `oled-faces-c3-4mb` | Sounds + Faces | 2,275,056 / 3,080,192 | 395,902 / 1,048,576 |
| 2.5.3 C3 `oled-faces-c3-4mb` | Sounds + Faces | 2,204,528 / 3,080,192 | 395,902 / 1,048,576 |
| 2.6.0 S3 `bread-compact-wifi-128x64` | Sounds only | 2,528,416 / 4,128,768 | 561,101 / 8,388,608 |
| 2.6.0 C3 `pocket-sounds-c3-4mb` | Sounds only | 2,080,160 / 3,080,192 | 395,902 / 1,048,576 |

Each profile used a separate pinned checkout, the existing SDK, GCC 15.2.0
Xtensa or RISC-V compiler, CMake 4.0.3, Ninja 1.12.1 and Python 3.12.3.
Existing managed components matched the selected lock. The combined builds
retained the installed Faces locks and produced byte-identical SDK configurations
to the corresponding Faces-only builds. The standalone 2.6.0 locks record the
same registry component versions and package hashes as the combined builds for
each target. They use the manifest hash for the standalone upstream source.

Offline checks verified chip, flash size, image checksum and validation hash,
application and asset partition fit, en-US and Hi ESP (`wn9_hiesp` on S3,
`wn9s_hiesp` on C3), board pin macros, checked generated I2S output and linked
sound tools. The S3 uses the stock board source, 16 MiB flash, 80 MHz octal PSRAM
configuration and 128×64 SSD1306. The C3 profile retains 4 MiB flash and the
known 24 kHz duplex wiring, with no PSRAM requirement. No Local Sounds layer
changes the board, network or microphone configuration. Each build retains
240-sample generated PCM, two waiting decoded PCM frames and the upstream
20 compressed decode packets.

## Host regression checks

The eight native suites passed with `-Wall -Wextra -Werror`, UBSan and
float-cast checks. They cover the generator, synthesis, volume, ocean, saw
harmonics, application adapter, MCP tools and resume, including replacement,
stop ramps, final-write commit and output-failure recovery.

The installed-source fixtures ran on all three firmware profiles:

- Shared output/ownership methods compile without the local sound generator.
  Tests cover exclusive ownership, queue invalidation, expected-owner guards,
  stale completions, stop and failed or non-progressing render.
- The driver fixture verifies one 960-byte write per full 240-sample block,
  checked channel activation, short/error writes, allocation failure, lock
  contention and deadline overruns.
- The actual application event branches dispatch playback and simulated BOOT
  stop and return to listening. The 2.6.0 regression verifies that pending
  protocol work and local playback events dispatch independently. Stale TTS,
  fresh STT/TTS, late duplicate recognition, equal repeated requests after
  fresh input and synchronous network error are covered.
- Installer round trips cover explicit target and revision checks, independent
  playback, the Pocket C3 example, conflicts in either part, symlinks, edits
  before removal, Faces-first round trips and safe refusal of sound-first Faces
  installation. Simulated write failures during installation and removal verify
  rollback of source, permissions and receipts after partial publication. Tests
  compare file bytes and modes before and after refused operations.
  The current installer also removed an installation made with the previously
  published 2.5.3 tools and restored pristine source.

Physical playback, wall-clock latency and cloud transports are outside the
host fixtures. They use fake RTOS, protocol and I2S boundaries.

## Earlier 2.5.3 standalone validation

The original `pocket-sounds-c3-4mb` build at the same XiaoZhi and ESP-IDF pins
produced a 2,010,496-byte app in the 3,080,192-byte partition. This earlier
build used an existing shared SDK checkout with a disabled optional lwIP
diagnostics patch. Those diagnostics were absent from the linked image. The
current builds used a clean checkout of the requested SDK revision.

Independent digital measurements from the earlier validation included a
pink-noise slope of −10.29 dB/decade at 100–4000 Hz, complete ocean swells of
8–15 seconds with brighter crests, and brass fundamentals around 439.1 Hz
and 440.9 Hz. The synthesis code and 2.5.3 source patches are unchanged.

## Reproduce

Use the [installation commands](installation.md) and build your profile with
the pinned SDK and matching lock. Run the tests from Local Sounds with an
existing CMake, native compiler and Python on PATH:

```sh
python3 tools/test.py --build-dir /path/to/validation/host --checkout "$XIAOZHI" \
  --target "$TARGET" --otto "$FACES"
python3 tools/audit_candidate.py
```

The optional `--otto` argument uses the pinned Faces package to check installer
order. For the native tests alone, omit `--checkout`. Local build products and
private device data are excluded from this repository.

## Physical acceptance

Local Sounds firmware still needs hardware acceptance on both chips. The
existing 2.6.0 S3 **Faces-only** installation separately passed animation,
Hi ESP and conversation on the XH-S3E-AI_V1.0. No board was flashed or exercised
for this Local Sounds update.

Follow the [hardware checklist](hardware-test.md) for sound quality, MCP
tool enumeration, BOOT stop, interruption, wake and listening resume, and
normal conversation after a stop or a network error. Other codecs, firmware
revisions, boards and private playback features remain outside this validation.

## Minimal voice-tool follow-up

The tool description now maps XLF and X L F to Axel F. A new conversation tool
forwards to the existing `StopListening()` action without changing its behavior.
The native tool test checks registration and forwarding. The firmware build
results above predate this tool-only follow-up; no new firmware build or hardware
test is claimed for it.
