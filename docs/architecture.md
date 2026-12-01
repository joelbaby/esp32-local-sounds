# Playback integration contract

## Portable algorithms

`Generator` renders bounded PCM into caller-owned storage without locks, device,
cloud, RTOS or duration-sized allocations. It keeps deterministic PRNG/filter/
oscillator state and uses 5 ms start/end/stop envelopes. `Playback` adds one pending
request, replacement and commit-after-write state. There is no background thread
in the library. The table generator uses mathematical finite Fourier sums; ocean
uses synthetic pink noise and a filtered swell envelope.

The exposed `saw` mode is new in this extraction. Earlier integrated firmware
exposed saw oscillators only inside brass synthesis. The package reuses those
original tables as a single oscillator, selects a harmonic count below 45% of the
sample rate, and tests pitch, harmonics, levels and sample-rate ceilings.

## Shared host glue, installed once

`shared-playback.patch`, `local_audio_source.h`, `local_audio_session.h` and
`local_audio_adapter.cc` have **no dependency on sound algorithms, private assets,
semantic recognition or an optional display implementation**. They can be installed
alone with `--part shared-playback`. The separate sound patch adds only the public
producer, its CMake entries, thin application adapter and MCP sound/conversation tools.

`local_audio::Source` defines render/commit/stop/fail/activity/status. Sources must
have stable storage until ownership and any in-flight write are released. Render
must honor capacity, make progress while active and never block. All producer
state changes are serialized by the existing audio queue mutex.

The application-facing API is:

```cpp
std::string Application::RequestLocalPlayback(
    local_audio::Source& source,
    std::function<bool(uint32_t request_id, uint32_t output_rate)> configure);
std::string Application::StopLocalPlayback(local_audio::Source* expected = nullptr);
std::string Application::LocalPlaybackStatus(const local_audio::Source& source);
```

The configure callback executes under the audio queue mutex and must only update
the source, without calling application/protocol methods. It returns false when
admission fails. The same source can replace its pending request. A different
source is rejected while another is pending or owns the session; stop and release that session
before retrying. A future producer can call this API without including the sound
header or linking the synthesis implementation.

The low-level `AudioService::ControlLocalAudio` contract handles output ownership,
queue generation, stale decoded work and the sole output writer. Independent
features should use `RequestLocalPlayback`, so they share the application's pause,
callback suppression, cancellation and conversation-resume policy. Do not create a
second I2S writer or bypass this session with direct low-level calls.

The existing output task renders 240-sample blocks. It commits only after a full
successful write; failure discards pending work. Ownership persists through the
final write and application completion, keeping cloud decode/drain callbacks out
of that gap. Source epochs reject completion from a source reset/reacquired while
an old driver call returns. Expected-owner checks stop one producer from releasing
or stopping another. The public sound tool passes its own source; physical,
network and reset cancellation explicitly use the global null-owner form. No additional unbounded queue or RTOS task is added.

The shared application layer owns main-loop admission, request IDs, input/uplink
pause, epoch-guarded STT/TTS callbacks, physical stop, reset/network cancellation
and deferred listening resume. Error callbacks can run synchronously during a
protocol send: they disable resume and post an event, avoiding recursive locking.
Display status uses the existing generic Display interface and works with
`NoDisplay`. The 2.6.0 adapter assigns local playback a separate main-loop bit
from the upstream protocol-pending event. Network error/disconnect and
physical stop-listening handling can cancel before local completion is serviced.
The original 2.5.3 event routing remains intact.

## Optional compressed sources on XiaoZhi 2.6.0 S3

The installer extends the firmware's copy of `local_audio::Source` with
defaulted compressed-source methods. The standalone portable header and
generator builds continue to use standard C++ headers. In firmware, packets
use XiaoZhi's `AudioStreamPacket` type.

A compressed producer opts in with `Compressed()`, advertises work through
`CanDecode()`, and transfers one packet with `TakePacket()`. The existing
decoder and sole output task report `Decoded()` and `Written()` after their
respective operations. `ResetBeforeDecode()` can mark a new Opus history and
`PlaybackEpoch()` reports the playback generation at admission. Every
successful compressed admission gets a new source epoch, including replacement
using the same source object. Completions from a previous admission skip the
source callbacks and leave the current PCM queue intact. A rejected update
keeps the current source epoch. `Poll()` reports whether the PCM queue, decoder
and writer have all drained. Sources
own their status, failure and packet state. Hooks run under the audio queue
mutex and must return promptly. Return a stable string from `DisplayStatus()`
if the application should show a producer-specific display status.

A source that keeps the current server turn may opt in with
`KeepServerTurn()` and receive incoming packets and TTS boundaries via
`Capture()` and `Tts()`. Channel closure cancels that turn. Only return
success from `Capture()` for packets handled by the source. Stop invalidates
queued decode work and keeps the source epoch so outstanding operations can
retire resources and report drain. Release checks ownership and drain under the
queue mutex. It keeps an inactive compressed owner while PCM is queued or the
decoder or writer is still in flight. Public synthesis continues to render at
most 240 samples per write through its existing PCM path.

## Output contract and preserved settings

`AudioCodec::OutputGeneratedData` defaults to a safe unsupported result. A codec
must explicitly implement bounded checked output; ordinary speech `OutputData`
is unchanged. The tested `NoAudioCodec` implementation converts the **whole**
generated frame to a newly allocated int32 buffer, checks allocation, waits at
most 100 ms for its timed mutex, activates a disabled channel with checked errors under that same lock, then
uses the remaining deadline for **one** I2S write. Generated playback never calls
the ordinary unbounded/fatal `EnableOutput` path. In the pinned driver,
`i2s_channel_enable` has an internal mutex without a timeout; all runtime TX-handle
operations are serialized by the codec's outer timed mutex, so no other TX operation
can own that internal mutex after it is acquired. Channel-enable failure and a
deadline overrun return failure rather than aborting. Short/error/over-deadline results fail playback. On the S3 compressed path
the same checked conversion accepts a decoder-sized PCM frame. Normal speech retains its original
full-buffer vector conversion and error policy; its mutex type is shared with the
bounded generated path.

Both the S3 stock simplex codec and C3 example duplex codec inherit the checked
`NoAudioCodec` output. Other codecs fail generated output safely until a bounded
implementation is supplied and tested.

Two waiting PCM frames and the upstream 20 compressed decode packets remain
unchanged. The installer touches no sdkconfig defaults, Wi-Fi settings, microphone
processor/gain or display source/settings. No group-2 platform fixes or tuning are
required by this build and none are bundled. Existing upstream MCP tool-list memory
behavior remains; device-level listing/admission on memory-constrained targets
still needs hardware validation.

## Optional features

The pinned Animated Faces package touches display code, Kconfig and a different
CMake section. Install it first and remove Local Sounds first. The sound
installer checks the exact reviewed CMake bytes for that composition.
See [installation](installation.md#install-with-animated-faces) and
[validation](validation.md) for the supported builds and limits.

A future private playback feature must reuse the shared source/session contract,
install its private producer/assets separately and coordinate shared-glue ownership.
It must own any feature-gated one-frame queue or chunked conversion changes and
restore the public two-frame/full-buffer configuration when disabled. The public
installer deliberately refuses unknown modifications to shared files. A future
feature needs a versioned integration update and combination tests; private
compatibility is an architecture review, not a tested installation claim. Public
sounds and a future recording producer must each remain usable without the other.

For older/future XiaoZhi, review event bits, state transitions, protocol callback
threads, listening/AEC behavior, codec timeout semantics, queue generations and
CMake registration against these seams. Re-run both transports and relevant board
builds after a port. No compatibility is claimed from matching file names alone.

## Fresh repeated user commands

After resume, equal STT text can be new speech. Existing AFE VAD onset marks the
current local playback epoch as fresh. On Lite/C3, a fixed-state observer reads
the existing 16 kHz engine output: 1920 quiet samples (mean absolute amplitude
<=128) followed by 960 active samples (mean >=512). Only the duplicate-text guard
uses this signal. No PCM is modified or retained, no input gain/processing setting
is changed, and no per-frame allocation is added. Epoch checks prevent an old
activity indication from unlocking a later local session. Silence/noise alone
never unlocks the guard. Thresholds and noise behavior need hardware validation;
continuous noise or a missing quiet interval may require manual fresh listening.

## Native S3 composition review — 1 December 2026

Independent Standards and Specification reviews passed the corrected source tree
`c6746f2d778def4f171e5999c798da235a65b6a0`. Review found two gaps in the newly
exported compressed-source contract: release could precede decoder/queue drain,
and an older completion could affect a replacement on the same source object.
The correction gives each successful compressed admission a fresh epoch and
checks drain at release, while preserving completion after Stop.

Eight targeted lifecycle scenarios, the complete public and private consumer host
suites, four native installer combinations, public payload audit and historical
C3/S3 installer paths passed. The private consumer's policy, resource choices and
asset remain unchanged. Final firmware and remote profile acceptance are separate
delivery checks; host checks do not establish hardware acceptance.
