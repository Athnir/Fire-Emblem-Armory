"""Helpers for reading Fates' program (data-raw/fates/romfs/code.bin, from the Birthright cartridge, loaded at 0x100000):
Awakening's (scripts/fe13_code.py) pointed at Fates' code. Used to check mechanics in the code."""
import os

import fe13_code as C

C.CODE = open(os.path.join(os.path.dirname(__file__), '..', 'data-raw', 'fates', 'romfs', 'code.bin'), 'rb').read()
from fe13_code import *  # noqa: E402,F401,F403
