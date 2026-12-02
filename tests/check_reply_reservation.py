#!/usr/bin/env python3
"""Exercise installed AudioService reservation methods at the queue-control seam."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('source', type=Path)
a = p.parse_args()
text = (a.source / 'main/audio/audio_service.cc').read_text()
names = ('ReserveLocalAudio', 'CommitReservedLocalAudio', 'RollbackReservedLocalAudio', 'CaptureReservedLocalAudio')
methods = []
for name in names:
    match = re.search(r'^(?:bool|void) AudioService::' + name + r'\(.*?^}', text, re.M | re.S)
    if not match:
        raise ValueError('missing installed method ' + name)
    methods.append(match.group())
fixture = r'''
#include <atomic>
#include <cassert>
#include <condition_variable>
#include <deque>
#include <functional>
#include <memory>
#include <mutex>
struct AudioStreamPacket { int sequence; };
namespace local_audio {
struct Source {
    bool stopped = false;
    std::unique_ptr<AudioStreamPacket> retained;
    void Stop() { stopped = true; }
    bool Capture(std::unique_ptr<AudioStreamPacket>& packet) { retained = std::move(packet); return true; }
};
}
class AudioService {
public:
    bool ReserveLocalAudio(local_audio::Source&, const std::function<bool()>&);
    bool CommitReservedLocalAudio(local_audio::Source&, const std::function<bool()>&);
    void RollbackReservedLocalAudio(local_audio::Source&, const std::function<bool()>&);
    bool CaptureReservedLocalAudio(local_audio::Source&, const std::function<bool()>&, std::unique_ptr<AudioStreamPacket>&);
    std::mutex audio_queue_mutex_;
    std::condition_variable audio_queue_cv_;
    std::atomic<bool> service_stopped_{false};
    bool decode_in_flight_ = false, output_in_flight_ = false, local_source_provisional_ = false;
    std::deque<int> audio_decode_queue_, audio_playback_queue_;
    local_audio::Source* local_source_ = nullptr;
    unsigned local_source_epoch_ = 0, playback_generation_ = 0;
};
METHODS
int main() {
    AudioService service;
    local_audio::Source first, newer;
    bool called = false;
    service.audio_decode_queue_ = {11,12}; service.audio_playback_queue_ = {21};
    assert(!service.ReserveLocalAudio(first, [&]{ called=true; return true; }));
    assert(!called && service.audio_decode_queue_ == std::deque<int>({11,12}) && service.audio_playback_queue_ == std::deque<int>({21}));
    service.audio_decode_queue_.clear(); service.audio_playback_queue_.clear();
    assert(!service.ReserveLocalAudio(first, []{return false;}));
    assert(!service.local_source_);
    assert(service.ReserveLocalAudio(first, []{return true;}));
    auto packet=std::make_unique<AudioStreamPacket>(AudioStreamPacket{7});
    assert(!service.CaptureReservedLocalAudio(first, []{return true;}, packet));
    assert(packet && !first.retained);
    assert(!service.CommitReservedLocalAudio(first, []{return false;}));
    service.RollbackReservedLocalAudio(first, []{return true;});
    assert(!service.local_source_ && first.stopped && packet);
    assert(service.ReserveLocalAudio(newer, []{return true;}));
    service.RollbackReservedLocalAudio(first, []{return true;});
    assert(service.local_source_ == &newer && !newer.stopped);
    service.RollbackReservedLocalAudio(newer, []{return false;});
    assert(service.local_source_ == &newer);
    assert(service.CommitReservedLocalAudio(newer, []{return true;}));
    assert(!service.CaptureReservedLocalAudio(newer, []{return false;}, packet));
    assert(packet && !newer.retained);
    assert(service.CaptureReservedLocalAudio(newer, []{return true;}, packet));
    assert(!packet && newer.retained->sequence == 7);
    service.RollbackReservedLocalAudio(newer, []{return true;});
    assert(!newer.stopped); // stale provisional rollback cannot stop a committed owner
}
'''.replace('METHODS', '\n'.join(methods))
with tempfile.TemporaryDirectory(prefix='reply-reservation-') as d:
    root = Path(d)
    (root/'test.cc').write_text(fixture)
    subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-pthread',root/'test.cc','-o',root/'test'],check=True)
    subprocess.run([root/'test'],check=True,timeout=10)
