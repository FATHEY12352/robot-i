import pytest
from pathlib import Path
from app_v5 import StudioV5App


def test_app_v5_initialization():
    root_dir = Path(__file__).resolve().parents[1]
    app = StudioV5App(root_dir=root_dir)

    # Verify title and main tabs
    assert "SO-101 Robotics Studio V5" in app.title()
    assert app.tab_hw is not None
    assert app.tab_diag is not None
    assert app.tab_teleop is not None
    assert app.tab_record is not None
    assert app.tab_train is not None
    assert app.tab_rollout is not None

    # Destroy window cleanly to free resources
    app.destroy()
