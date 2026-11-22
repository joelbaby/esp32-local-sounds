# Hardware acceptance still required

Local Sounds and combined Local Sounds/Animated Faces images still need physical
acceptance. The existing Animated Faces-only 2.6.0 S3 installation separately
passed animation, Hi ESP and conversation checks. On the correct hardware and
firmware, verify:

1. Provisioning/activation and ordinary conversation before and after installation.
2. All seven sound kinds, safe levels, ranges and a normal speaker-volume change.
3. MCP stop and BOOT/action stop during each kind, replacement, stop-before-start
   and final ramps.
4. Conversation resume after completion/stop, stale speech rejection, a new user
   request and manual listening after an identical repeated phrase.
5. Reset, network loss/reconnect, output failure and recovery without stuck input
   or an unsolicited upload. Test appropriate AEC and wake-in-listening policies.
6. Tool enumeration and play/stop/status on the actual memory-constrained device.
7. Display/no-display behavior and Animated Faces together with Local Sounds.

Do not treat this checklist as completed by source tests. The generated PCM tests
measure digital samples, not acoustic loudness or hardware I2S latency.
