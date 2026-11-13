import subprocess

from bowlrisk.ingest import intake, manifest, video


def make_clip(path, size="1280x720", rate=60, seconds=2):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                           "-i", f"testsrc=duration={seconds}:size={size}:rate={rate}",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)])


def manual(**kw):
    base = dict(source="own", view="back", deliveries_n="3", camera_static="yes",
                real_speed="yes", bowler_id="b01")
    base.update(kw)
    return base


def test_good_clip_is_accepted_and_normalised(tmp_path):
    make_clip(tmp_path / "raw" / "c1.mp4")
    rows = intake.process([manual(clip_id="c1")], tmp_path / "raw", tmp_path / "out")
    assert rows[0]["accepted"] == "yes"
    assert (tmp_path / "out" / "c1.mp4").exists()
    assert rows[0]["height"] == 720


def test_low_resolution_is_rejected_with_reason(tmp_path):
    make_clip(tmp_path / "raw" / "c2.mp4", size="640x360", rate=25)
    rows = intake.process([manual(clip_id="c2")], tmp_path / "raw", tmp_path / "out")
    assert rows[0]["accepted"] == "no"
    assert "resolution too low" in rows[0]["reject_reason"]
    assert not (tmp_path / "out" / "c2.mp4").exists()


def test_manual_flags_reject_and_missing_manual_stays_undecided(tmp_path):
    make_clip(tmp_path / "raw" / "c3.mp4")
    make_clip(tmp_path / "raw" / "c4.mp4")
    rows = intake.process([manual(clip_id="c3", real_speed="no"),
                           manual(clip_id="c4", view="other")], tmp_path / "raw", tmp_path / "out")
    assert rows[0]["accepted"] == "no" and "not real speed" in rows[0]["reject_reason"]
    assert rows[1]["accepted"] == ""


def test_missing_file_is_rejected(tmp_path):
    rows = intake.process([manual(clip_id="ghost")], tmp_path, tmp_path / "out")
    assert rows[0]["reject_reason"] == "file not found"


def test_rotated_phone_clip_comes_out_upright(tmp_path):
    make_clip(tmp_path / "plain.mp4", size="1280x720")
    rot = tmp_path / "raw" / "c5.mp4"
    rot.parent.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-display_rotation", "90",
                           "-i", str(tmp_path / "plain.mp4"), "-c", "copy", str(rot)])
    info = video.probe(rot)
    assert (info.width, info.height) == (720, 1280)          # probe applies the rotation
    rows = intake.process([manual(clip_id="c5")], tmp_path / "raw", tmp_path / "out")
    out = video.probe(tmp_path / "out" / "c5.mp4")
    assert (out.width, out.height) == (720, 1280) and out.rotation == 0
    assert rows[0]["accepted"] == "yes"


def test_variable_frame_rate_becomes_constant(tmp_path):
    vfr = tmp_path / "raw" / "c6.mp4"
    vfr.parent.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                           "-i", "testsrc=duration=4:size=1280x720:rate=60",
                           "-vf", "select='gt(mod(n,3)*mod(n,7),0)'", "-fps_mode", "vfr",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", str(vfr)])
    assert video.probe(vfr).is_vfr
    intake.process([manual(clip_id="c6")], tmp_path / "raw", tmp_path / "out")
    assert not video.probe(tmp_path / "out" / "c6.mp4").is_vfr


def test_summarise_counts():
    rows = [manual(clip_id="a", accepted="yes"), manual(clip_id="b", accepted="no", view="side"),
            manual(clip_id="c", accepted="")]
    s = intake.summarise(rows)
    assert (s["total"], s["accepted"], s["rejected"], s["undecided"]) == (3, 1, 1, 1)
    assert s["accepted_by_view"] == {"back": 1} and s["accepted_bowlers"] == 1
