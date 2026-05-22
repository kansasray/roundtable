"""Shared pytest fixtures and path setup for the roundtable test suite."""

import os
import sys

# Make the project root importable so `import config`, `import app`, etc. work
# regardless of the directory pytest is invoked from.
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)
