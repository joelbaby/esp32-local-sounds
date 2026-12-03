#!/usr/bin/env python3
"""Consume canonical Pocket C3 support; retain explicit historical replay."""
import sys
import argparse
from pathlib import Path
import subprocess

sys.dont_write_bytecode = True
from install_xiaozhi import ROOT, main

BOARD = {
    "board": {
        "examples/pocket-c3/config.h": "main/boards/pocket-sounds-c3/config.h",
        "examples/pocket-c3/config.json": "main/boards/pocket-sounds-c3/config.json",
        "examples/pocket-c3/pocket_sounds_c3.cc": "main/boards/pocket-sounds-c3/pocket_sounds_c3.cc",
    },
}


if __name__ == "__main__":
    if "--legacy-example" in sys.argv:
        sys.argv.remove("--legacy-example")
        main(ROOT / "examples/pocket-c3", BOARD, __doc__)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("checkout", type=Path)
        parser.add_argument("--target", choices=["esp32c3"], required=True)
        parser.add_argument("--board-support", type=Path, required=True,
                            help="Exact reviewed esp32-board-support checkout")
        parser.add_argument("--pins", default="{}")
        parser.add_argument("--remove", action="store_true")
        args = parser.parse_args()
        installer = args.board_support.resolve() / "tools/install_xiaozhi.py"
        if not installer.is_file() or installer.is_symlink():
            parser.error("Supply the canonical board owner's source checkout")
        command = [sys.executable, installer, args.checkout, "--target", args.target,
                   "--part", "board", "--pins", args.pins]
        if args.remove:
            command.append("--remove")
        raise SystemExit(subprocess.call(command))
