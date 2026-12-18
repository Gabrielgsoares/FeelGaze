import random
import statistics

from filters import OneEuroFilter, PointFilter


def test_first_value_passes_through():
    f = OneEuroFilter()
    assert f(0.0, 42.0) == 42.0


def test_reduces_jitter_when_still():
    rng = random.Random(1)
    f = OneEuroFilter(min_cutoff=0.7, beta=0.002)
    raw, smooth = [], []
    for i in range(600):
        x = 500 + rng.gauss(0, 15)
        raw.append(x)
        smooth.append(f(i / 30, x))
    assert statistics.pstdev(smooth[100:]) < statistics.pstdev(raw[100:]) / 2


def test_follows_a_big_jump():
    f = OneEuroFilter(min_cutoff=0.7, beta=0.002)
    t = 0.0
    for _ in range(30):
        t += 1 / 30
        f(t, 100.0)
    for _ in range(6):  # 0,2 s depois de pular para 900
        t += 1 / 30
        value = f(t, 900.0)
    assert value > 850


def test_same_timestamp_does_not_crash():
    f = OneEuroFilter()
    f(1.0, 10.0)
    assert f(1.0, 20.0) == 10.0


def test_point_filter_and_reset():
    p = PointFilter()
    assert p(0.0, (1.0, 2.0)) == (1.0, 2.0)
    p.reset()
    assert p(5.0, (7.0, 8.0)) == (7.0, 8.0)
