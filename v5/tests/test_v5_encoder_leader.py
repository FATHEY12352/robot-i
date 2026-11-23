import pytest
from core.encoder_leader import OneEuroFilter, ContinuousAngleTracker, EncoderLeaderStreamer


def test_one_euro_filter():
    filt = OneEuroFilter(min_cutoff=1.0, beta=0.0)
    val0 = filt.filter(100.0, t=0.0)
    assert val0 == 100.0

    # Smooth subsequent step
    val1 = filt.filter(200.0, t=0.01)
    assert 100.0 < val1 < 200.0


def test_continuous_angle_tracker():
    tracker = ContinuousAngleTracker(n_joints=3)
    # Initial read
    accum0 = tracker.update([2048, 100, 4000])
    assert accum0 == [2048.0, 100.0, 4000.0]

    # Rollover forward across 4095 -> 10 (diff = 4096 + 10 - 4000 = +106)
    accum1 = tracker.update([2048, 100, 10])
    assert accum1[2] == 4000.0 + 106.0


def test_encoder_streamer_simulation():
    streamer = EncoderLeaderStreamer(simulate=True)
    assert streamer.start() is True
    import time
    time.sleep(0.05)
    pos_data = streamer.get_positions()
    assert len(pos_data["follower_targets"]) == 6
    assert pos_data["packet_count"] > 0
    streamer.stop()
