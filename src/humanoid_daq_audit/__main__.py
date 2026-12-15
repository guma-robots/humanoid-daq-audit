"""Module entry point for `python -m humanoid_daq_audit`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
