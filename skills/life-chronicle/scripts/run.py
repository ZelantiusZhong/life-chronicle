"""Forward one JSON operation to the installed CLI without a shell."""

import shutil
import subprocess
import sys

if len(sys.argv) != 2 or sys.argv[1] in {"doctor", "init", "confirm", "confirm-link"}:
    sys.exit("Supply one agent operation")
cli = shutil.which("chronicle")
if not cli:
    sys.exit("Life Chronicle CLI is missing from PATH")
sys.exit(subprocess.call([cli, sys.argv[1]]))
