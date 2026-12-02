#!/usr/bin/env python3
"""Install or remove pinned XiaoZhi source patches without building or flashing."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "integrations/xiaozhi"
LEGACY = "addb1ed59bd71e09a6a5e0c52ad2f1c474aa8ca1"
CURRENT = "4de00aed740595a8713b01f8332b9b2cf30685bc"
PARTS = {
    "shared-playback": {
        "include/reply_observer.h": "main/audio/reply_observer.h",
        "include/local_audio_source.h": "main/audio/local_audio_source.h",
        "include/local_audio_session.h": "main/audio/local_audio_session.h",
        "integrations/xiaozhi/local_audio_adapter.cc": "main/audio/local_audio_adapter.cc",
    },
    "sounds": {
        "include/axel_f_command.h": "main/audio/axel_f_command.h",
        "include/tone_noise_generator.h": "main/audio/tone_noise_generator.h",
        "src/tone_noise_generator.cc": "main/audio/tone_noise_generator.cc",
        "src/brass_wavetables.h": "main/audio/brass_wavetables.h",
        "src/axel_f_phrase.h": "main/audio/axel_f_phrase.h",
        "integrations/xiaozhi/generated_audio_adapter.cc": "main/audio/generated_audio_adapter.cc",
        "integrations/xiaozhi/generated_audio_tools.cc": "main/audio/generated_audio_tools.cc",
    },
}


def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def git(checkout, *args):
    return subprocess.check_output(["git", "-C", str(checkout), *args], text=True).strip()


def safe_path(checkout, name):
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Invalid integration path: " + name)
    for parent in reversed(relative.parents):
        directory = checkout / parent
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ValueError(f"Unsafe parent path: {parent}")
    path = checkout / relative
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("Unsafe file path: " + name)
    return path


def read(path):
    return path.read_bytes() if path.exists() else None


def marker_name(part):
    return f".local-sounds-{part}.json"


def profile(checkout, target, data):
    if Path(git(checkout, "rev-parse", "--show-toplevel")).resolve() != checkout:
        raise ValueError("Supply the root of the XiaoZhi checkout")
    pin = git(checkout, "rev-parse", "HEAD")
    if pin == LEGACY:
        if target not in (None, "esp32c3"):
            raise ValueError("XiaoZhi 2.5.3 supports only --target esp32c3")
        return data, "esp32c3"
    if pin == CURRENT:
        if target is None:
            raise ValueError("XiaoZhi 2.6.0 requires --target esp32c3 or --target esp32s3")
        return data / "v2.6.0", target
    raise ValueError(f"Wrong XiaoZhi commit; expected {LEGACY} or {CURRENT}")


def check_target(checkout, target):
    for name, pattern in (
        ("sdkconfig", rb'^CONFIG_IDF_TARGET="([^"]+)"'),
        ("dependencies.lock", rb"^target:[ \t]*([^\r\n]+)"),
    ):
        data = read(safe_path(checkout, name))
        match = re.search(pattern, data or b"", re.MULTILINE)
        if match and match[1].strip(b" '\"").decode() != target:
            raise ValueError(f"Target mismatch: {name} does not select {target}")
    for part in (*PARTS, "board"):
        data = read(safe_path(checkout, marker_name(part)))
        default_target = None if target == "esp32s3" else target
        if data is not None and json.loads(data).get("target", default_target) != target:
            raise ValueError(f"Target mismatch: {part} is installed for another target")


def stage_install(stage, part, directory, records, copies, target, get,
                  expected_copies=None, extension=None):
    marker = marker_name(part)
    if get(marker) is not None:
        raise ValueError(f"{part} already installed; do not overwrite installation records")
    originals = {name: get(name) for name in records}
    for name, original in originals.items():
        if digest(original) not in records[name]:
            raise ValueError("Incompatible/modified source: " + name)
    for name in copies.values():
        if get(name) is not None:
            raise ValueError("Refusing existing destination: " + name)

    # A private staging tree allows Git to apply the patch without touching user files.
    stage.mkdir()
    git(stage, "init", "--quiet", "--template=")
    for name, original in originals.items():
        file = stage / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(original)
    git(stage, "apply", "--whitespace=nowarn", str(directory / f"{part}.patch"))
    added = {destination: (ROOT / source).read_bytes() for source, destination in copies.items()}
    if extension is not None:
        for name, data in added.items():
            file = stage / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        git(stage, "apply", "--whitespace=nowarn", str(extension))
        added = {name: (stage / name).read_bytes() for name in added}
    copied = {name: digest(data) for name, data in added.items()}
    if expected_copies is not None and copied != expected_copies:
        raise ValueError("Installed copy inventory mismatch: " + part)
    patched = {name: (stage / name).read_bytes() for name in records}
    for name, data in patched.items():
        if digest(data) != records[name][digest(originals[name])]:
            raise ValueError("Installed patch hash mismatch: " + name)
    record = {
        "format": 1,
        "part": part,
        "target": target,
        "originals": {name: data.decode() for name, data in originals.items()},
        "after": {name: digest(data) for name, data in patched.items()},
        "copied": copied,
    }
    return patched | added | {marker: (json.dumps(record, indent=2) + "\n").encode()}


def stage_remove(part, records, copies, get, expected_copies=None):
    marker = marker_name(part)
    record_bytes = get(marker)
    if record_bytes is None:
        raise ValueError("No installation record for " + part)
    try:
        record = json.loads(record_bytes)
        originals = {name: data.encode() for name, data in record["originals"].items()}
        if (record["format"] != 1 or record["part"] != part
                or originals.keys() != records.keys() or record["after"].keys() != records.keys()
                or record["copied"].keys() != set(copies.values())):
            raise ValueError("Invalid installation file inventory")
        if expected_copies is not None and record["copied"] != expected_copies:
            raise ValueError("Invalid copied digests: " + part)
        for name, data in originals.items():
            if records[name].get(digest(data)) != record["after"][name]:
                raise ValueError("Invalid original or patched digest: " + name)
    except (AttributeError, KeyError, TypeError) as error:
        raise ValueError("Invalid installation record; refusing removal") from error
    for name, expected in (record["after"] | record["copied"]).items():
        if expected is None or digest(get(name)) != expected:
            raise ValueError(f"Modified since installation: {name}; refusing to overwrite your changes")
    return originals | dict.fromkeys(record["copied"]) | {marker: None}


def publish(checkout, stage, changes, originals):
    """Apply prepared changes after final conflict checks, with rollback on write failure."""
    destinations = {name: safe_path(checkout, name) for name in originals}
    for name, previous in originals.items():
        if read(destinations[name]) != previous:
            raise ValueError("File changed during transaction: " + name)

    operations = []
    for index, (name, data) in enumerate(changes.items()):
        path = destinations[name]
        backup = stage / f"before-{index}"
        replacement = stage / f"after-{index}"
        if originals[name] is not None:
            backup.write_bytes(originals[name])
            shutil.copymode(path, backup)
        if data is not None:
            replacement.write_bytes(data)
            if backup.exists():
                shutil.copymode(backup, replacement)
        operations.append((path, backup, replacement))

    done, directories = [], []
    try:
        for path, backup, replacement in operations:
            if replacement.exists():
                for parent in reversed(path.relative_to(checkout).parents):
                    directory = checkout / parent
                    if not directory.exists():
                        directory.mkdir()
                        directories.append(directory)
                os.replace(replacement, path)
            else:
                path.unlink()
            done.append((path, backup))
    except OSError:
        for path, backup in reversed(done):
            if backup.exists():
                os.replace(backup, path)
            else:
                path.unlink()
        for directory in reversed(directories):
            directory.rmdir()
        raise


def select_s3_contract(directory, get):
    release = directory / "s3"
    inventories = json.loads((release / "copied-files.json").read_text())
    receipt = get(marker_name("shared-playback"))
    if receipt is None:
        return release, inventories["compressed"], inventories["sounds"]
    copied = json.loads(receipt).get("copied")
    if copied == inventories["pcm"]:
        return directory, inventories["pcm"], inventories["sounds"]
    if copied == inventories["compressed"]:
        return release, inventories["compressed"], inventories["sounds"]
    raise ValueError("Invalid shared-playback copied digests")


def transact(checkout, directory, target, parts, copies, remove):
    check_target(checkout, target)
    originals, changes = {}, {}

    def get(name):
        if name not in originals:
            originals[name] = read(safe_path(checkout, name))
        return changes.get(name, originals[name])

    contract = directory
    expected = {}
    extension = None
    if target == "esp32s3":
        contract, expected["shared-playback"], expected["sounds"] = select_s3_contract(directory, get)
        if contract != directory:
            extension = contract / "compressed-playback.patch"
    records = json.loads((contract / "patch-files.json").read_text())

    if parts == ["sounds"] and not remove:
        if get(marker_name("shared-playback")) is None:
            raise ValueError("Install shared-playback first")
        # A standalone sounds install also checks the existing playback layer.
        stage_remove("shared-playback", records["shared-playback"], copies["shared-playback"], get,
                     expected.get("shared-playback"))
    if parts == ["shared-playback"] and remove and get(marker_name("sounds")) is not None:
        raise ValueError("Remove sounds first; shared host glue is still in use")

    with tempfile.TemporaryDirectory(prefix=".local-sounds-", dir=checkout) as temporary:
        stage = Path(temporary)
        for part in parts:
            if remove:
                update = stage_remove(part, records[part], copies[part], get, expected.get(part))
            else:
                update = stage_install(stage / part, part, directory, records[part], copies[part], target, get,
                                       expected.get(part), extension if part == "shared-playback" else None)
            changes.update(update)
        publish(checkout, stage, changes, originals)


def main(data=DATA, copies=PARTS, description=__doc__):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--target", choices=("esp32c3", "esp32s3"))
    parser.add_argument("--remove", action="store_true")
    parser.add_argument("--part", choices=["all", *copies], default="all")
    args = parser.parse_args()
    checkout = args.checkout.resolve()
    parts = list(copies) if args.part == "all" else [args.part]
    if args.remove:
        parts.reverse()
    try:
        directory, target = profile(checkout, args.target, data)
        if "board" in copies and target != "esp32c3":
            raise ValueError("The Pocket C3 example requires --target esp32c3")
        guard = Path(git(checkout, "rev-parse", "--absolute-git-dir")) / "local-sounds-install.lock"
        guard.mkdir()
        try:
            transact(checkout, directory, target, parts, copies, args.remove)
        finally:
            guard.rmdir()
    except (AttributeError, ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Refusing: {error}\n")
    action = "Removed" if args.remove else "Installed"
    print(f"{action} {', '.join(parts)} for {target}. No build/flash performed.")


if __name__ == "__main__":
    main()
