from pathlib import Path

from scripts.local_demo_sync import changed_files


def test_changed_files_returns_a_list_for_the_repository():
    result = changed_files("HEAD")
    assert isinstance(result, list)
