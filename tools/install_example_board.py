#!/usr/bin/env python3
"""Install or remove the optional Pocket C3 board example."""
import sys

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
    main(ROOT / "examples/pocket-c3", BOARD, __doc__)
