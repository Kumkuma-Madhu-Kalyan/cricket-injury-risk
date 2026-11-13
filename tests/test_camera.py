"""M7 additions: background shift from a panning video, and foot speed measured against the ground."""
import cv2
import numpy as np

from bowlrisk.events import detect
from bowlrisk.ingest import camera
from bowlrisk.pose.types import PoseSeq


def _panning_video(path, dx=6, n=12, size=(320, 240)):
    rng = np.random.default_rng(0)
    big = (rng.random((size[1], size[0] + dx * n + 20)) * 255).astype(np.uint8)
    big = cv2.GaussianBlur(big, (0, 0), 1.5)
    vw = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30, size)
    for k in range(n):
        frame = big[:, k * dx:k * dx + size[0]]
        vw.write(cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR))
    vw.release()


def test_background_shift_recovers_a_pan(tmp_path):
    p = tmp_path / "pan.mp4"
    _panning_video(p, dx=6)
    shift = camera.background_shift(p, scale=1.0)
    assert shift.shape == (12, 2)
    assert np.allclose(shift[0], 0)
    # the picture content moves left by 6 px per frame, so the background displacement is about -6 in x
    assert abs(np.median(shift[1:, 0]) + 6) < 1.0
    assert abs(np.median(shift[1:, 1])) < 1.0


def test_bowler_box_is_padded_and_skips_empty_rows():
    names = ["a", "b", "c", "d"]
    xy = np.full((3, 4, 2), np.nan)
    xy[1] = [[10, 10], [30, 10], [10, 50], [30, 50]]
    seq = PoseSeq("m", names, 30.0, 100, 100, xy, np.ones((3, 4)))
    boxes = camera.bowler_boxes_from_pose(seq, margin=0.25)
    assert np.isnan(boxes[0]).all() and np.isnan(boxes[2]).all()
    assert np.allclose(boxes[1], [5, 0, 35, 60])


def test_foot_planted_on_a_panning_picture_reads_as_stopped():
    t = np.arange(20)
    cam = np.stack([np.full(20, -10.0), np.zeros(20)], axis=1)          # the background slides 10 px per frame
    foot = np.cumsum(cam, axis=0)                                      # a planted foot slides with it
    assert detect.speed(foot, 30.0, 100.0)[5] > 1.0                     # looks fast in the picture
    assert detect.speed(foot, 30.0, 100.0, cam)[5] < 1e-9               # stopped against the ground
    assert len(t) == 20
