// SPDX-License-Identifier: MIT
#pragma once
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <string_view>

namespace local_audio {
// Optional backend observation seam. Calls are bounded leaf operations: no
// application, audio, transport or network calls from an implementation.
struct ReplyFacts {
    uint64_t capture = 0;
    uint32_t age_ms = 0;
    uint32_t ordinary_wait_ms = 400;
    size_t packets = 0, payload_bytes = 0, internal_free = 0;
    size_t incoming_allocation = 0;
    bool forwarded = false;
};
// Shared revocation record outlives the registration and every source callback.
// Observer commits under its leaf guard; expected-generation source cancellation
// may revoke atomically. Sources never retain an observer pointer.
struct ReplyLifetime {
    std::atomic<uint64_t> current{0};
    std::atomic<uint64_t> committed{0};
};
struct ReplyReservation {
    std::shared_ptr<ReplyLifetime> lifetime;
    uint64_t generation = 0, capture = 0;
    // Assigned by registration after evaluation; leases defer owner destruction.
    std::shared_ptr<void> registration;
    bool valid() const {
        return lifetime && generation && lifetime->current.load() == generation;
    }
    void revoke() const {
        if (!lifetime) return;
        auto expected = generation;
        lifetime->current.compare_exchange_strong(expected, 0);
    }
    bool committed() const {
        return valid() && lifetime->committed.load() == generation;
    }
};
struct HoldRequest { bool hold = false; };
// Registration dispatch uses shared_ptr leases. Detach and Cancel under the
// transport mutex, then retire leases/source work outside all control locks.
// Queued events retain a token, not an unguarded implementation pointer.
class ReplyObserver {
public:
    virtual ~ReplyObserver() = default;
    virtual HoldRequest Hint(std::string_view text, const ReplyFacts& facts) = 0;
    virtual HoldRequest Withdraw(const ReplyFacts& facts) = 0;
    virtual HoldRequest Poll(const ReplyFacts& facts) = 0;
    virtual ReplyReservation Final(std::string_view text, const ReplyFacts& facts) = 0;
    virtual bool Commit(const ReplyReservation&, uint32_t source_epoch, const ReplyFacts&) = 0;
    virtual void Cancel() = 0;
};
} // namespace local_audio
