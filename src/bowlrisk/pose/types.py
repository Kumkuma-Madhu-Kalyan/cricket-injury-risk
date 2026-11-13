"""One container for pose results, whichever model produced them."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class PoseSeq:
    model: str
    names: list[str]
    fps: float
    width: int
    height: int
    xy: np.ndarray                      # (T, K, 2) pixels, NaN where nothing was found
    conf: np.ndarray                    # (T, K) confidence 0..1
    world: np.ndarray | None = None     # (T, K, 3) metres, MediaPipe only
    meta: dict = field(default_factory=dict)
    frame_idx: np.ndarray | None = None  # (T,) frame numbers in the video file; None = 0..T-1

    @property
    def frame_numbers(self) -> np.ndarray:
        return np.arange(self.n_frames) if self.frame_idx is None else self.frame_idx

    @property
    def times(self) -> np.ndarray:
        """Time of each row in seconds."""
        return self.frame_numbers / self.fps

    @property
    def eff_fps(self) -> float:
        """Rows per second. Lower than fps when only every n-th frame was analysed."""
        fn = self.frame_numbers
        return self.fps / float(np.median(np.diff(fn))) if len(fn) > 1 else self.fps

    @property
    def n_frames(self) -> int:
        return self.xy.shape[0]

    @property
    def detected(self) -> np.ndarray:
        """(T,) True where at least one keypoint was found."""
        return ~np.isnan(self.xy).all(axis=(1, 2))

    @property
    def has_feet(self) -> bool:
        return "left_heel" in self.names and "left_foot_index" in self.names

    def index(self, name: str) -> int:
        return self.names.index(name)

    def save(self, path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        header = {"model": self.model, "names": self.names, "fps": self.fps,
                  "width": self.width, "height": self.height, "meta": self.meta}
        np.savez_compressed(
            path, xy=self.xy, conf=self.conf,
            world=self.world if self.world is not None else np.zeros((0,)),
            frame_idx=self.frame_idx if self.frame_idx is not None else np.zeros((0,), dtype=int),
            header=np.array(json.dumps(header)))

    @classmethod
    def load(cls, path) -> "PoseSeq":
        with np.load(path, allow_pickle=False) as z:
            header = json.loads(str(z["header"]))
            world = z["world"] if z["world"].size else None
            idx = z["frame_idx"] if z["frame_idx"].size else None
            return cls(header["model"], header["names"], header["fps"], header["width"],
                       header["height"], z["xy"], z["conf"], world, header["meta"], idx)
