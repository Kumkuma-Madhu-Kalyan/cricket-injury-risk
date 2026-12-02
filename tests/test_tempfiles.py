"""The working folder that holds an upload during analysis must not stay behind."""
import tempfile

import pytest

from bowlrisk.app.tempfiles import PREFIX, private_folder


def test_folder_and_its_files_are_gone_afterwards(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    with private_folder() as folder:
        assert folder.parent == tmp_path and folder.name.startswith(PREFIX)
        (folder / "normalised").mkdir()
        (folder / "normalised" / "upload.mp4").write_bytes(b"video")
        (folder / "clip.mp4").write_bytes(b"video")
    assert not folder.exists() and list(tmp_path.iterdir()) == []


def test_folder_is_deleted_even_when_the_analysis_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    with pytest.raises(OSError, match="blocked"):
        with private_folder() as folder:
            (folder / "clip.mp4").write_bytes(b"video")
            raise OSError("blocked")
    assert not folder.exists()


def test_a_file_that_is_still_open_leaves_the_folder_visible_to_the_caller(tmp_path, monkeypatch):
    """On Windows an open file cannot be deleted; elsewhere it can. Either way nothing is raised."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    with private_folder() as folder:
        handle = open(folder / "clip.mp4", "wb")
    left = folder.exists()
    handle.close()
    assert left == (folder / "clip.mp4").exists()
