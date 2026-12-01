# Local Sounds and Shared Playback releases

Shared Playback and Local Sounds have separate module identities and currently
share a Git source. The public firmware builder's locked S3 inputs remain
`fff28916b04327599652d5f50e37ba2187359b7d` for both selections. Installing
Shared Playback alone uses `--part shared-playback` and excludes the generators.
See [direct installation](installation.md) for board, base and toolchain pins,
install order, supported dependencies and guarded removal.

| Module | Version | Distribution |
| --- | --- | --- |
| Shared Playback | `0.1.0`, tag `shared-playback-v0.1.0` | Source-only snapshot of the audited S3 integration |
| Local Sounds | `0.2.0` development package | Existing Git source pin. Full source tag and Sounds-bearing release uploads are withheld because the musical fixture has no recorded redistribution permission |

The [existing notice](../THIRD_PARTY_NOTICES.md) records the fixture provenance
and the [separate fixture notice](../LICENSES/Musical-Fixture-Review.txt)
records the rights boundary. That boundary also applies to the fixture embedded
in firmware outputs. The Shared Playback release tag belongs on a standalone
snapshot commit with no parent, so GitHub's generated archives include only
the audited source. Use the source commit recorded in `RELEASE.json` to trace
the exported implementation and peeled tag commit to identify the snapshot.

## Prepare and inspect the source snapshot

Run from a reviewed maintainer checkout. The source inventory is fixed by
[the allowlist](shared-playback-release-files.txt). The three added release
records are the standalone README, provenance record and checksums. The
installer's generic command-line choices and receipt manifests still name
other layers, but the files needed to install those layers are absent.

```bash
set -euo pipefail
source_revision=fff28916b04327599652d5f50e37ba2187359b7d
stage=$(mktemp -d)
mapfile -t files < docs/shared-playback-release-files.txt
git archive "$source_revision" -- "${files[@]}" | tar -x -C "$stage"
cp docs/shared-playback-source.md "$stage/README.md"
python3 - "$stage" "$source_revision" <<'PY'
import json
from pathlib import Path
import sys

stage = Path(sys.argv[1])
record = {
    "module": "shared-playback",
    "version": "0.1.0",
    "tag": "shared-playback-v0.1.0",
    "source_revision": sys.argv[2],
    "distribution": "public-source-only",
}
(stage / "RELEASE.json").write_text(json.dumps(record, indent=2) + "\n")
PY
(cd "$stage" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) > "$stage.checksums"
mv "$stage.checksums" "$stage/SHA256SUMS"
(cd "$stage" && sha256sum --check SHA256SUMS)
```

Review the final tree against the allowlist and the three release records.
Require regular files, the original license notices and checksums for each
tracked payload. Use the snapshot's README to verify installation on the pinned
S3 source and run the output drain, cancellation and failure recovery host
checks. Compare the installed bytes and receipt to the complete owner's
shared-only install and verify removal restores the original checkout. Check
that neither the source selection nor the installed image contains the optional
generator or musical fixture. Keep the snapshot Git commit, peeled tag and
source revision in the release record.

For an owner change, publish a reviewed new revision and adjust the builder
catalog and regenerate affected locks explicitly. Check all dependent profiles,
including those that select Shared Playback transitively. Require the full
advertised matrix for firmware release. Existing locked profiles keep their
exact source, component and SDK revisions. A new Shared Playback tag does not
change a Local Sounds lock or confer any music distribution rights.
