"""
Packaging Data & Digital Readiness Platform
Root Application Launcher
Delegates to frontend/app.py while ensuring all paths and modules are properly mapped.
"""

import sys
from pathlib import Path
import runpy

ROOT_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT_DIR / "frontend"
BACKEND_DIR = ROOT_DIR / "backend"

for path_to_add in [str(ROOT_DIR), str(FRONTEND_DIR), str(BACKEND_DIR)]:
    if path_to_add not in sys.path:
        sys.path.insert(0, path_to_add)

if __name__ == "__main__" or "streamlit" in sys.modules:
    frontend_entry = FRONTEND_DIR / "app.py"
    runpy.run_path(str(frontend_entry), run_name="__main__")
