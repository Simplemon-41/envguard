"""Run envguard as a module: python -m envguard file.env ..."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
