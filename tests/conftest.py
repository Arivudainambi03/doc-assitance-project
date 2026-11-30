import os
import sys

# The source modules import each other as top-level modules (e.g. `from schemas import ...`).
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
