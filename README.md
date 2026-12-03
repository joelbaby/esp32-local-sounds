# Shared Playback development integration for XiaoZhi 2.6.0 S3 and C3

This source-only snapshot contains the shared speaker producer interface,
compressed playback integration, guarded installer, component lock and host
lifecycle test. The original 0.1.0 integration came from owner source
`fff28916b04327599652d5f50e37ba2187359b7d`. This working revision adds the
optional reply observation and reservation interface described below. A consuming
lock must identify the reviewed owner revision; existing issued locks retain their
original meaning. This standalone snapshot
releases Shared Playback independently from the optional Local Sounds module.
The snapshot supports the installer’s `--part shared-playback` mode on the
stock ESP32-S3 `bread-compact-wifi-128x64` build and the canonical C3
integration described below.

The MIT implementation terms and original XiaoZhi notice accompany the source
in [LICENSE](LICENSE) and [LICENSES/XiaoZhi-MIT.txt](LICENSES/XiaoZhi-MIT.txt).
The snapshot omits the generator source and musical fixture. Registry components
and the SDK are acquired separately and retain their own licenses. Firmware
distribution requires a separate review of the complete assembled output.

## Install, test and build

Use Linux with Git, Python 3, sha256sum and a C++ compiler for host validation.
Run from the root of the unpacked snapshot. Configure a clean ESP-IDF
`9a97f6c54ec638111ce55cd36581b3c192f15207` checkout with its installed
component manager 3.1.2 and Xtensa ESP32-S3 GCC 15.2.0 toolchain from
`esp-15.2.0_20251204` for firmware compilation.

```sh
set -eu
sha256sum --check SHA256SUMS
shared=$(pwd)
work=$(mktemp -d)
base=4de00aed740595a8713b01f8332b9b2cf30685bc
git init "$work/xiaozhi"
git -C "$work/xiaozhi" fetch --depth=1 https://github.com/78/xiaozhi-esp32.git "$base"
git -C "$work/xiaozhi" checkout --detach FETCH_HEAD
test "$(git -C "$work/xiaozhi" rev-parse HEAD)" = "$base"
python3 tools/install_xiaozhi.py "$work/xiaozhi" --target esp32s3 --part shared-playback
python3 tests/check_shared_playback.py "$work/xiaozhi" --output "$work/host-tests"
```

For compilation, activate the pinned SDK and use the public
[firmware builder's exact component preparation guide](https://github.com/joelbaby/esp32-firmware-builder/blob/v0.1.0/docs/clean-prerequisites.md)
with the S3 lock from this snapshot. The preparation helper only supplies
registry prerequisites here. If you already have an official registry mirror and a fully verified managed-component directory for this exact lock, you can use them directly. Set `IDF_COMPONENT_LOCAL_STORAGE_URL` to the mirror URI and copy that verified directory to `$work/xiaozhi/managed_components` in place of the prerequisite preparation and seed-copy steps below. The original XiaoZhi script then builds the installed owner source with the SDK; this route requires no builder checkout.

```sh
# Set IDF_PATH, IDF_TOOLS_PATH and BUILDER to your installed SDK and builder checkout.
. "$IDF_PATH/export.sh"
lock="$shared/integrations/xiaozhi/v2.6.0/dependencies.esp32s3.lock"
python "$BUILDER/tools/prepare_components.py" --output "$work/prerequisites" "$lock"
export IDF_COMPONENT_LOCAL_STORAGE_URL="$(python -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve().as_uri())' "$work/prerequisites/registry-replay")"
export IDF_COMPONENT_STRICT_CHECKSUM=1 IDF_COMPONENT_OVERWRITE_MANAGED_COMPONENTS=0
export IDF_COMPONENT_CHECK_NEW_VERSION=0
cp "$lock" "$work/xiaozhi/dependencies.lock"
cp -a "$work/prerequisites/managed_components/$(basename "$lock")" "$work/xiaozhi/managed_components"
cd "$work/xiaozhi"
python3 scripts/build.py bread-compact-wifi --name bread-compact-wifi-128x64 --language en-US --wake-word hiesp
cmp "$lock" dependencies.lock
sha256sum build/xiaozhi.bin build/merged-binary.bin build/generated_assets.bin
```

Check the receiving checkout revision and install receipts if a guard refuses
installation. To remove Shared Playback from this example, run the installer
with `--part shared-playback --remove`. It checks the original receipt and
refuses modified files. Back up any user edits before recovery. The installer
and build commands perform no device operations. Device acceptance is pending.

## Optional reply reservations

`reply_observer.h` supplies generic facts, an observer interface and revocable
reservation leases. It contains no recognition rules, deadlines or retention
budgets. Backends without Shared Playback do not include or register it.
An observer must be a bounded leaf: it may guard its own state, but must not
call application, audio, transport or network operations. The transport owns
registration and serializes detach/cancellation; shared leases keep retired
registrations alive until outstanding events and source work retire.

The S3 service's `ReserveLocalAudio` refuses occupied owners, in-flight work or
queued ordinary audio without modifying them. Its provisional arm cannot consume
packets. The adapter then commits at the transport outside audio/application locks,
validates the reservation and source epoch, and activates with
`CommitReservedLocalAudio`. Failure calls expected-owner/epoch rollback. Individual
packets enter through `CaptureReservedLocalAudio`, outside the transport lock and
under the audio queue guard. The exact token accompanies decoded PCM; revocation
prevents later output publication. Already entered driver work uses normal drain.
No additional queue or task is introduced.

## Canonical C3 development integration

The current owner also supports the canonical Pocket C3 on pinned XiaoZhi
`4de00aed740595a8713b01f8332b9b2cf30685bc`. Select the board source and exact
Shared Playback commit recorded by the consuming development lock. Install the
board first, optional Faces second, then run this snapshot's
`python3 tools/install_xiaozhi.py XIAOZHI --target esp32c3 --part shared-playback`.
This path does not require or install generators, Faces, private policy or assets.
The exact canonical registration transitions are explicitly inventoried. A
modified or unknown input remains an error; do not edit hashes to fit a checkout.

The native C3 path retains its PCM producer adapter and optional generic reply
observation/reservation declarations. A separately selected compressed producer
owns its own native integration. There is one speaker output writer. Expected-owner
stop and source generations prevent one producer from cancelling another.

C3 uses installed RISC-V GCC 15.2.0 (`esp-15.2.0_20251204`) with the same pinned SDK
above. Its canonical profile is 4 MiB/no PSRAM and uses the 4m partition table,
Wi-Fi RX 4/8/4, plain 24 kHz duplex audio and independent five-second provisioning.
The native playback profile has 20 compressed packets and two waiting PCM frames;
a selected compatible compressed producer may explicitly choose one frame and
720-byte conversion scratch. This is a new composable profile, not an upgrade of
the protected original C3. Firmware compilation does not establish physical audio.

## Snapshot provenance

This parentless draft exports exact owner `fac71610e965fe61f18902cbf5c5100c355a79b6`. `RELEASE.json` records its explicit allowlist. Existing issued source snapshots remain unchanged. No maintained/runtime promotion or full-Sounds distribution is implied.
