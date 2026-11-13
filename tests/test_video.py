import subprocess

import pytest

from bowlrisk.ingest import video


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("clips") / "test60.mp4"
    subprocess.check_call([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
        "-i", "testsrc=duration=3:size=1280x720:rate=60",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)])
    return path


def test_probe_reads_fps_and_size(clip):
    info = video.probe(clip)
    assert (info.width, info.height) == (1280, 720)
    assert info.fps == pytest.approx(60.0)
    assert info.duration_s == pytest.approx(3.0, abs=0.05)
    assert not info.is_vfr


def test_check_accepts_good_clip(clip):
    report = video.check(video.probe(clip))
    assert report.ok
    assert any("1080p" in w for w in report.warnings)


def test_check_rejects_low_res_and_low_fps():
    info = video.VideoInfo("x.mp4", 640, 360, 25.0, 25.0, 5.0, "h264", 0, False)
    report = video.check(info)
    assert not report.ok
    assert len(report.errors) == 2


def test_check_flags_low_reliability_fps():
    info = video.VideoInfo("x.mp4", 1920, 1080, 30.0, 30.0, 5.0, "h264", 0, False)
    report = video.check(info)
    assert report.ok
    assert any("low reliability" in w for w in report.warnings)


def test_portrait_uses_short_side():
    info = video.VideoInfo("x.mp4", 1080, 1920, 60.0, 60.0, 5.0, "h264", 0, False)
    assert video.check(info).ok


def test_normalise_gives_constant_rate(clip, tmp_path):
    out = video.normalise(clip, tmp_path / "norm.mp4")
    assert not out.is_vfr
    assert out.fps == pytest.approx(60.0)


def test_frames_count_and_time(clip):
    got = list(video.frames(clip, step=1))
    assert len(got) == 180
    index, t, rgb = got[60]
    assert index == 60 and t == pytest.approx(1.0)
    assert rgb.shape == (720, 1280, 3)


def test_snap_fps():
    assert video.snap_fps(59.94) == 60.0
    assert video.snap_fps(29.97) == 30.0
    assert video.snap_fps(47.0) == 47.0


def test_image_quality_runs(clip):
    q = video.image_quality(clip, samples=5)
    assert q["brightness"] > 0 and q["sharpness"] > 0


def test_frames_start_stop_step_keep_file_numbers(clip):
    got = list(video.frames(clip, step=6, start=12, stop=60))
    assert [g[0] for g in got] == [12, 18, 24, 30, 36, 42, 48, 54]
    assert got[1][1] == pytest.approx(18 / 60)
