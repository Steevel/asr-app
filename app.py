
import sys
import os

# PyInstaller --windowed compatibility.
# Some third-party libraries expect stdout/stderr to exist.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")

if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

if sys.stdin is None:
    sys.stdin = open(os.devnull, "r")

from ui.app import TranscriberApp


if __name__ == "__main__":
    app = TranscriberApp()
    app.mainloop()
