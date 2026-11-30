"""Kept so older instructions keep working: same as `python scripts/yearbook_download.py economy`."""
import sys

from yearbook_download import main

if __name__ == "__main__":
    sys.exit(main("economy"))
