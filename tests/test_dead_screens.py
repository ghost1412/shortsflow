import numpy as np

from engine import dead_screens as ds


def test_kept_takes_out_dead_spans_and_scraps():
    assert ds.kept(100, [(10, 20), (20.5, 30), (32, 40)]) == [(0.0, 10), (40, 100)]
    assert ds.kept(50, []) == [(0.0, 50)]


def test_parse_numbers():
    assert ds.parse_numbers("2, 3, 40", 36) == [2, 3]
    assert ds.parse_numbers("NONE", 36) == []


def test_menu_panel_gives_exact_edges():
    rng = np.random.default_rng(1)
    frames = rng.uniform(60, 200, (200, 54, 96)).astype(np.float32)
    panel = rng.uniform(0, 255, (54, ds.PANEL)).astype(np.float32)
    frames[50:101, :, :ds.PANEL] = panel            # 25 s to 50 s
    assert ds.spans_from_frames(frames, [60, 70, 80]) == [(24.5, 51.0)]
