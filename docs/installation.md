# Installation, removal and build

Use a separate XiaoZhi checkout at the exact commit for your profile. Keep your
working firmware source and backups available. The installer verifies the Git
HEAD, the selected target, and the bytes of each file it patches. It accepts the
reviewed source variants below and leaves unrelated files alone.

| XiaoZhi | Target | Without Animated Faces | With Animated Faces |
|---|---|---|---|
| 2.6.0, `4de00aed740595a8713b01f8332b9b2cf30685bc` | `esp32s3` | `bread-compact-wifi-128x64` | Same stock board |
| 2.6.0, `4de00aed740595a8713b01f8332b9b2cf30685bc` | `esp32c3` | `pocket-sounds-c3-4mb` | `oled-faces-c3-4mb` |
| 2.5.3, `addb1ed59bd71e09a6a5e0c52ad2f1c474aa8ca1` | `esp32c3` | `pocket-sounds-c3-4mb` | `oled-faces-c3-4mb` |

Run these examples from the Local Sounds repository. Set `XIAOZHI` to the
absolute path of the pinned firmware checkout and `TARGET` to the chip in the
table. Use separate checkouts for different targets. On 2.5.3, omitting
`--target` still selects `esp32c3`.

For a C3 example board or an Animated Faces integration, follow the preparation
steps below before running the sound installer.

```sh
python3 tools/install_xiaozhi.py "$XIAOZHI" --target "$TARGET"
```

The default installs shared playback and the optional generator together.
`--part shared-playback` installs the common output, cancellation and resume
contract without the generator implementation or MCP sound tools. Add
`--part sounds` afterwards if desired. The [playback contract](architecture.md)
describes the producer interface.

On a fresh XiaoZhi 2.6.0 S3 checkout, the shared layer includes the optional
compressed-source hooks. The shared-only command is:

```sh
python3 tools/install_xiaozhi.py "$XIAOZHI" --target esp32s3 --part shared-playback
```

This works on the stock S3 base and after the pinned Animated Faces installer.
The C3 targets use the original PCM contract. A reviewed earlier S3 PCM
installation from `e7cca7467af305059e715fd01df845749a5c1925` can still accept
the optional sounds layer and be removed with this installer. To switch it
to the compressed contract, remove its consumers and shared layer before
installing again.

The `.local-sounds-*.json` files preserve originals and verify file ownership
during removal. Keep them in the firmware checkout. Re-running the installer
refuses an existing layer. Use `--remove` before replacing an installation.

## C3 board choice

For Local Sounds without Faces, install the Pocket example before Local Sounds:

```sh
python3 tools/install_example_board.py "$XIAOZHI" --target esp32c3 --legacy-example
python3 tools/install_xiaozhi.py "$XIAOZHI" --target esp32c3
```

The Pocket example retains the established 4 MiB flash layout, 24 kHz duplex
I2S and SSD1306 128×64 display. It allows a `NoDisplay` fallback. Its existing
board policy keeps the custom firmware from being automatically replaced by a
stock upgrade while retaining cloud discovery and activation.

With Faces on C3, use its `oled-faces-c3` example instead. Both examples use the
same known hardware wiring and flash layout. Install one board example per
checkout.

| Connection | Pocket / Faces C3 | XH-S3E-AI_V1.0 stock S3 |
|---|---|---|
| OLED SDA / SCL | GPIO20 / GPIO10 | GPIO41 / GPIO42 |
| Microphone WS / SCK / data | GPIO1 / GPIO2 / GPIO8 | GPIO4 / GPIO5 / GPIO6 |
| Speaker WS / BCLK / data | GPIO1 / GPIO2 / GPIO3 | GPIO16 / GPIO15 / GPIO7 |
| BOOT / action | GPIO9 | GPIO0 |

On S3, the stock `bread-compact-wifi-128x64` profile uses 16 MiB flash,
octal PSRAM with 8 MiB fitted, an SSD1306 128×64 display and simplex I2S.
No board patch is needed for Local Sounds on this profile.

## Install with Animated Faces

Use the [Animated Faces integration at
`b32f91021d41bece84ef8179a9a2c558c6837623`](https://github.com/joelbaby/esp32-oled-animated-faces/tree/b32f91021d41bece84ef8179a9a2c558c6837623).
Set `FACES` to its checkout path. Install Faces first on the pristine pinned
XiaoZhi base, then Local Sounds:

```sh
python3 "$FACES/tools/apply_xiaozhi.py" "$XIAOZHI" --target "$TARGET"
python3 tools/install_xiaozhi.py "$XIAOZHI" --target "$TARGET"
```

If sounds are already present, remove them and shared playback first. Remove
the Pocket board too if you installed it on C3. The Faces installer checks the
pristine input files and refuses an out-of-order install. Its own lock stays
in place. Local Sounds recognizes the reviewed Faces CMake bytes for each
pin and refuses an edited one.

## Build

Use ESP-IDF 6.1 development snapshot
`9a97f6c54ec638111ce55cd36581b3c192f15207` and the corresponding toolchain for
your chip. Reuse your existing SDK, tools and cache. With no Faces installation,
use the matching dependency lock in a fresh checkout if none is already present:

| Profile | Standalone lock relative to Local Sounds |
|---|---|
| 2.5.3 C3 | `integrations/xiaozhi/dependencies.lock` |
| 2.6.0 C3 | `integrations/xiaozhi/v2.6.0/dependencies.esp32c3.lock` |
| 2.6.0 S3 | `integrations/xiaozhi/v2.6.0/dependencies.esp32s3.lock` |

The installer leaves existing dependency locks and SDK configuration alone.
With Faces, use the lock its installer selected. Check both the target and
contents before building. A C3 lock cannot be used for S3.

```sh
export IDF_TOOLS_PATH=/path/to/existing/espressif-v6.1
source /path/to/existing/esp-idf-v6.1/export.sh
idf.py --version
cd "$XIAOZHI"
```

Run the command for your board with the SDK active.

| Board | Command |
|---|---|
| S3 stock, with or without Faces | `python3 scripts/build.py bread-compact-wifi --name bread-compact-wifi-128x64 --language en-US --wake-word hiesp` |
| Pocket C3 | `python3 scripts/build.py pocket-sounds-c3 --name pocket-sounds-c3-4mb --language en-US --wake-word hiesp` |
| Faces C3 | `python3 scripts/build.py oled-faces-c3 --name oled-faces-c3-4mb --language en-US --wake-word hiesp` |

Expect English and the **Hi ESP** model `wn9_hiesp` on S3 or `wn9s_hiesp` on C3.
The upstream build produces images in the receiving checkout. Before any
separate hardware installation, verify the image size, partition layout and
wiring and follow the receiving firmware's backup and recovery instructions.

## Remove

Stop playback and preserve source edits. From the Local Sounds repository:

```sh
python3 tools/install_xiaozhi.py "$XIAOZHI" --target "$TARGET" --remove
# A separately installed standalone Pocket example can now be removed:
python3 tools/install_example_board.py "$XIAOZHI" --target esp32c3 --legacy-example --remove
```

Removal restores the original bytes only when every affected file matches the
installation records and reviewed hashes. It refuses later edits before writing
anything. If a consumer changed a shared file, preserve your work and review a
manual reverse patch. To retain shared playback for another consumer, remove
only `--part sounds`. Remove shared playback only after all its consumers are
gone.

With Faces present, remove Local Sounds first. This restores the exact Faces
source, leaving its dependency lock and component in place. Rebuild for a
Faces-only image. To remove Faces too, follow its uninstall instructions and
rebuild a fresh pinned checkout. No in-place Faces removal is supplied by that
package. To keep sounds only, install them in that fresh checkout.

Older or future XiaoZhi revisions, other boards, and edited integration files
require a reviewed port. The installer checks are intentionally exact.


## Canonical C3 hardware (development integration)

New integrations consume joelbaby/esp32-board-support at a reviewed exact revision.
The existing example files and the --legacy-example path above are frozen historical
replay inputs, not the wiring authority for new profiles.

    python3 tools/install_example_board.py "$XIAOZHI" --target esp32c3 --board-support "$BOARD_SUPPORT"

This delegates only hardware installation to the board owner. The board is installed
once regardless of selected add-ons. Follow that owner's direct guide for profile-owned
Wi-Fi/update settings, supported pin overrides, independent provisioning recovery and
reverse removal. Public Sounds/Shared Playback installation remains a separate action;
this consumer change does not qualify C3 Sounds/Willow firmware or change older locks.

## Exact draft integration inputs

Board owner: https://github.com/joelbaby/esp32-board-support.git at
ef48675905cecd0264e68b89d767b406b897b073.
Sounds adapter source: 6ed18077b19112f02b1de6a996d30d33a3d4e68b.
These are exact source candidates; remote availability is verified at draft delivery.
The compatibility record is documentation metadata and does not change installed firmware.
