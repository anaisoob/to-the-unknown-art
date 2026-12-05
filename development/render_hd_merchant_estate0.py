# SPDX-License-Identifier: GPL-2.0-or-later
"""Render the approved as_estate0 Merchants residence."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_hd_merchant_houses import main

if __name__ == "__main__":
    main(0)
