from pathlib import Path

import pytest

from own_model.select_phase6_checkpoint import _create_output_directory


def test_checkpoint_selector_creates_a_new_output_directory(tmp_path):
    artifact_root = tmp_path / "artifacts"
    artifact_root.mkdir()
    output = _create_output_directory(tmp_path / "selected", artifact_root)
    assert output.is_dir()
    assert output == (tmp_path / "selected").resolve()


def test_checkpoint_selector_refuses_existing_output_without_deleting_files(tmp_path):
    artifact_root = tmp_path / "artifacts"
    artifact_root.mkdir()
    output = tmp_path / "selected"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("preserve this file", encoding="utf-8")

    with pytest.raises(FileExistsError):
        _create_output_directory(output, artifact_root)

    assert marker.read_text(encoding="utf-8") == "preserve this file"


def test_checkpoint_selector_rejects_output_inside_artifact_tree(tmp_path):
    artifact_root = tmp_path / "artifacts"
    artifact_root.mkdir()

    with pytest.raises(ValueError, match="outside the source artifact tree"):
        _create_output_directory(artifact_root / "selected", artifact_root)


def test_checkpoint_selector_rejects_symlink_output(tmp_path):
    artifact_root = tmp_path / "artifacts"
    artifact_root.mkdir()
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "selected-link"
    link.symlink_to(target, target_is_directory=True)

    with pytest.raises(ValueError, match="cannot be a symlink"):
        _create_output_directory(link, artifact_root)
