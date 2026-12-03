# Native canonical C3 composition

Use exact source revisions from the development consumer lock, pinned XiaoZhi
4de00aed740595a8713b01f8332b9b2cf30685bc and SDK
9a97f6c54ec638111ce55cd36581b3c192f15207. Public Sounds has no private dependency.
Install canonical board support, then Faces if selected, then this owner's
`python3 tools/install_xiaozhi.py XIAOZHI --target esp32c3 --part all`.
For independent installation, use `--part shared-playback` followed by
`--part sounds`. Never install a second board from an old example. The example
entry point requires `--board-support BOARD_OWNER` and delegates to that owner.

An optional private producer installs afterwards through its own reviewed adapter;
its policy is not in this repository. Select the generic update-policy integration
last if the firmware profile requires it, then apply the profile's SDK defaults.
Remove layers in reverse installation order. Receipts, known overlaps and copied
file hashes are verified; preserve them and stop on refusal rather than editing
an installed tree. Source epochs and expected-owner stops keep producers separate.

The canonical GPIOs, partition, wake selection and Wi-Fi bounds never change with
Sounds. Two waiting PCM frames without the compressed producer are retained.
Whole-Sounds release archives and binaries remain held; a maintenance source draft
is not permission to distribute musical fixtures or firmware.
