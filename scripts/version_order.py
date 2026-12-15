# /// script
# requires-python = ">=3.11"
# dependencies = ["packaging"]
# ///
"""Print how PEP 440 version A compares with B: ``older``, ``same`` or ``newer``.

uv run scripts/version_order.py 3.2.0 3.1.0   # newer

An invalid version exits nonzero, so callers stop instead of guessing.
"""

import sys

from packaging.version import Version

a, b = Version(sys.argv[1]), Version(sys.argv[2])
print("older" if a < b else "newer" if a > b else "same")
