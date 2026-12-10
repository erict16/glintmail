#!/usr/bin/env python3
"""Ragdoll Mail's command, now glintmail. Kept so that a copy made before the new name (0.15.0 and older, a git
clone with a `ragdoll` launcher) still runs and updates itself: its update reads the version here and runs this
file as its self-test. New copies use glintmail.py."""
import os
import sys

__version__ = "0.17.0"      # the same as glintmail.py (tests/test_glintmail.py checks)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # -I leaves this folder off the path
from glintmail import main  # noqa: E402

if __name__ == "__main__":
    main()
