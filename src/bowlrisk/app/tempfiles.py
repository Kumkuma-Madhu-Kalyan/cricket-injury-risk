"""A working folder for one analysis that is deleted afterwards, so uploaded videos do not stay on the computer."""
from __future__ import annotations

import gc
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

PREFIX = "bowlrisk_"        # names our folders in the system temporary folder, so a left-over one can be recognised


@contextmanager
def private_folder():
    """Yield a new empty folder and delete it with everything in it on the way out, also after an error.

    Windows refuses to delete a file that is still open, so check `folder.exists()` afterwards and tell the user."""
    folder = Path(tempfile.mkdtemp(prefix=PREFIX))
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if folder.exists():
            gc.collect()                                  # close video readers that are only waiting to be cleaned up
            shutil.rmtree(folder, ignore_errors=True)
