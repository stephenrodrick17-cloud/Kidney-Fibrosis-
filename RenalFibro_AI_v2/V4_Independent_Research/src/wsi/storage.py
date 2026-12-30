"""
RenalFibro-AI V4 - Out-of-Core Memory-Mapped Storage Manager
Stage 2.2B Independent Research Implementation
"""

import os
import shutil
import tempfile
from typing import Tuple, Optional
import numpy as np


class MemmapCanvasManager:
    """
    Manages out-of-core memory-mapped arrays on disk for large slide canvases
    that exceed available host RAM.
    """

    def __init__(
        self,
        shape: Tuple[int, ...],
        dtype: np.dtype = np.float32,
        storage_dir: Optional[str] = None,
        prefix: str = "wsi_canvas"
    ):
        self.shape = shape
        self.dtype = dtype
        self.storage_dir = storage_dir or tempfile.gettempdir()
        os.makedirs(self.storage_dir, exist_ok=True)

        self.file_path = os.path.join(self.storage_dir, f"{prefix}_{os.getpid()}_{id(self)}.dat")
        self.mmap: Optional[np.memmap] = None
        self._init_memmap()

    def _init_memmap(self):
        """Create zero-filled memory mapped file."""
        self.mmap = np.memmap(
            self.file_path,
            dtype=self.dtype,
            mode="w+",
            shape=self.shape
        )
        # Initialize with zeros
        self.mmap[:] = 0
        self.mmap.flush()

    def get_view(self) -> np.memmap:
        """Return memory mapped view."""
        if self.mmap is None:
            raise RuntimeError("Memory map has been closed or cleaned up.")
        return self.mmap

    def flush(self):
        """Flush changes to physical disk storage."""
        if self.mmap is not None:
            self.mmap.flush()

    def close(self):
        """Flush and release memmap handle, explicitly closing OS handle on Windows."""
        if self.mmap is not None:
            try:
                self.mmap.flush()
            except Exception:
                pass
            try:
                if hasattr(self.mmap, "_mmap") and self.mmap._mmap is not None:
                    self.mmap._mmap.close()
            except Exception:
                pass
            self.mmap = None
            import gc
            gc.collect()

    def cleanup(self):
        """Close and remove backing file from disk."""
        self.close()
        if os.path.exists(self.file_path):
            try:
                os.remove(self.file_path)
            except OSError:
                pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
