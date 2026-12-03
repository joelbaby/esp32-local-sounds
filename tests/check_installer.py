#!/usr/bin/env python3
"""Exercise the public CLI against pristine sources and optional Animated Faces."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LEGACY_PIN = "addb1ed59bd71e09a6a5e0c52ad2f1c474aa8ca1"
CURRENT_PIN = "4de00aed740595a8713b01f8332b9b2cf30685bc"

# Run the same CLI in a subprocess and fail one write at the filesystem boundary.
FAIL_WRITE = """
import os
from pathlib import Path
import runpy
import sys

destination, shared_receipt, sound_receipt, *cli_args = sys.argv[1:]
sys.argv = cli_args
replace = os.replace
failed = False

def replace_once(source, target):
    global failed
    if not failed and Path(target) == Path(destination):
        # Confirm partial publication before triggering rollback.
        assert Path(shared_receipt).is_file() and not Path(sound_receipt).exists()
        failed = True
        raise OSError("injected write failure")
    return replace(source, target)

os.replace = replace_once
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def run(*command, refusal=None):
    result = subprocess.run([str(arg) for arg in command], capture_output=True, text=True)
    output = result.stdout + result.stderr
    if refusal is None and result.returncode:
        raise RuntimeError(output)
    if refusal is not None:
        assert result.returncode != 0 and refusal in output, (command, output)
    return result.stdout.strip()


def exercise(upstream, target, chip, faces):
    pin = run("git", "-C", upstream, "rev-parse", "HEAD")
    assert pin in (LEGACY_PIN, CURRENT_PIN)
    run("git", "clone", "--shared", "--no-checkout", "--quiet", upstream, target)
    run("git", "-C", target, "checkout", "--quiet", "--detach", pin)
    profile = ("--target", chip) if pin == CURRENT_PIN else ()
    cli = ROOT / "tools/install_xiaozhi.py"
    shared_receipt = target / ".local-sounds-shared-playback.json"
    sound_receipt = target / ".local-sounds-sounds.json"

    def sounds(*args, refusal=None, select=True):
        return run(sys.executable, cli, target,
                   *(profile if select else ()), *args, refusal=refusal)

    def fail_write(path, *args):
        run(sys.executable, "-c", FAIL_WRITE, path, shared_receipt, sound_receipt,
            cli, target, *profile, *args, refusal="injected write failure")
        assert not (target / ".git/local-sounds-install.lock").exists()
        assert set(target.glob(".local-sounds-*")) <= {shared_receipt, sound_receipt}

    def board(*args, refusal=None):
        return run(sys.executable, ROOT / "tools/install_example_board.py", target, "--legacy-example",
                   *profile, *args, refusal=refusal)

    def install_faces(refusal=None):
        return run(sys.executable, faces / "tools/apply_xiaozhi.py", target,
                   *profile, refusal=refusal)

    def snapshot():
        return {
            file.relative_to(target): (
                hashlib.sha256(file.read_bytes()).digest(), stat.S_IMODE(file.stat().st_mode)
            )
            for file in target.rglob("*")
            if ".git" not in file.relative_to(target).parts and file.is_file()
        }

    unrelated = target / "unrelated.txt"
    unrelated.write_text("Keep my independent source work.\n")
    app = target / "main/application.cc"
    app.chmod(0o640)
    base = snapshot()
    if pin == CURRENT_PIN:
        sounds(select=False, refusal="requires --target")
        sdkconfig = target / "sdkconfig"
        other = "esp32s3" if chip == "esp32c3" else "esp32c3"
        sdkconfig.write_text(f'CONFIG_IDF_TARGET="{other}"\n')
        conflict = snapshot()
        sounds(refusal="Target mismatch")
        assert snapshot() == conflict
        sdkconfig.unlink()
        lock = target / "dependencies.lock"
        assert not lock.exists()
        lock.write_text(f"target: {other}\n")
        conflict = snapshot()
        sounds(refusal="Target mismatch")
        assert snapshot() == conflict
        lock.unlink()
    else:
        sounds("--target", "esp32s3", select=False, refusal="only --target esp32c3")
    assert snapshot() == base

    sounds("--part", "sounds", refusal="Install shared-playback first")
    assert snapshot() == base
    sounds("--part", "shared-playback")
    shared = snapshot()
    if pin == CURRENT_PIN:
        sounds("--target", other, "--part", "sounds", select=False, refusal="Target mismatch")
        assert snapshot() == shared
    assert not (target / "main/audio/tone_noise_generator.h").exists()
    assert b"tone_noise" not in (target / "main/application.h").read_bytes()
    sounds("--part", "sounds")
    installed = snapshot()
    sounds(refusal="already installed")
    sounds("--remove", "--part", "shared-playback", refusal="Remove sounds first")
    assert snapshot() == installed
    sounds("--remove", "--part", "sounds")
    assert snapshot() == shared
    sounds("--remove", "--part", "shared-playback")
    assert snapshot() == base

    original = app.read_bytes()
    app.write_bytes(original + b"\n// custom edit\n")
    conflict = snapshot()
    sounds(refusal="modified source")
    assert snapshot() == conflict
    app.write_bytes(original)

    # A conflict in the second part must leave no files from the first part.
    generator = target / "main/audio/tone_noise_generator.h"
    generator.write_text("Keep my independent generator.\n")
    conflict = snapshot()
    sounds(refusal="existing destination")
    assert snapshot() == conflict
    generator.unlink()
    generator.symlink_to(unrelated)
    conflict = snapshot()
    sounds(refusal="Unsafe file path")
    assert generator.is_symlink() and snapshot() == conflict
    generator.unlink()

    fail_write(sound_receipt)
    assert snapshot() == base
    sounds()
    installed = snapshot()
    fail_write(target / "main/audio/audio_service.h", "--remove")
    assert snapshot() == installed

    with_sounds = app.read_bytes()
    app.write_bytes(with_sounds + b"\n// consumer edit\n")
    conflict = snapshot()
    sounds("--remove", refusal="Modified since installation")
    assert snapshot() == conflict
    app.write_bytes(with_sounds)
    if pin == LEGACY_PIN:
        # Published format-1 receipts predate the explicit target field.
        for path in (shared_receipt, sound_receipt):
            record = json.loads(path.read_text())
            del record["target"]
            path.write_text(json.dumps(record))
    sounds("--remove")
    assert snapshot() == base

    if chip == "esp32c3":
        board()
        with_board = snapshot()
        sounds()
        board("--remove", refusal="Modified since installation")
        sounds("--remove")
        assert snapshot() == with_board
        board("--remove")
        assert snapshot() == base
    else:
        board(refusal="Pocket C3 example requires --target esp32c3")
        assert snapshot() == base

    if faces:
        sounds()
        installed = snapshot()
        install_faces(refusal="Refusing to overwrite modified/existing file")
        assert snapshot() == installed
        sounds("--remove")
        install_faces()
        with_faces = snapshot()
        cmake = target / "main/CMakeLists.txt"
        faces_cmake = cmake.read_bytes()
        cmake.write_bytes(faces_cmake + b"\n# consumer edit\n")
        conflict = snapshot()
        sounds(refusal="modified source")
        assert snapshot() == conflict
        cmake.write_bytes(faces_cmake)
        sounds()
        sounds("--remove")
        assert snapshot() == with_faces

    run("git", "-C", target, "-c", "user.name=Installer Test",
        "-c", "user.email=test@example.invalid", "commit", "--quiet", "--allow-empty",
        "-m", "Unknown revision")
    unknown = snapshot()
    sounds(refusal="Wrong XiaoZhi commit")
    assert snapshot() == unknown
    print(f"Installer {pin[:8]}/{chip}: guarded roundtrips, write rollback, "
          "independent playback, edit preservation"
          + (", and Animated Faces ordering passed." if faces else " passed."))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--target", choices=("esp32c3", "esp32s3"), default="esp32c3")
    parser.add_argument("--otto", type=Path, help="Existing pinned Animated Faces source checkout")
    options = parser.parse_args()
    options.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="installer-", dir=options.output) as temp:
        exercise(options.upstream.resolve(), Path(temp) / "checkout",
                 options.target, options.otto.resolve() if options.otto else None)


if __name__ == "__main__":
    main()
