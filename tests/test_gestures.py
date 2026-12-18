from gestures import DwellClicker, HoldTrigger


def run_dwell(clicker, positions, dt=0.1):
    results = []
    for i, pos in enumerate(positions):
        results.append(clicker.update(i * dt, pos))
    return results


def test_dwell_clicks_after_delay_plus_dwell_time():
    clicker = DwellClicker(dwell_time=1.0, radius=50, start_delay=0.3)
    results = run_dwell(clicker, [(100, 100)] * 20)
    clicks = [i for i, (_, clicked) in enumerate(results) if clicked]
    assert clicks == [13]  # 0,3 s + 1,0 s = 1,3 s
    assert results[2][0] is None  # ainda no atraso inicial: sem anel
    assert 0 < results[8][0] < 1


def test_dwell_only_clicks_once_while_still():
    clicker = DwellClicker(dwell_time=0.5, radius=50, start_delay=0)
    results = run_dwell(clicker, [(100, 100)] * 50)
    assert sum(clicked for _, clicked in results) == 1


def test_small_jitter_is_tolerated():
    clicker = DwellClicker(dwell_time=0.5, radius=50, start_delay=0)
    positions = [(100 + (i % 3) * 10, 100 - (i % 2) * 10) for i in range(10)]
    assert any(clicked for _, clicked in run_dwell(clicker, positions))


def test_moving_away_cancels_and_rearms():
    clicker = DwellClicker(dwell_time=0.5, radius=50, start_delay=0)
    positions = [(100, 100)] * 8 + [(400, 400)] * 8
    results = run_dwell(clicker, positions)
    assert sum(clicked for _, clicked in results) == 2


def test_moving_before_click_cancels():
    clicker = DwellClicker(dwell_time=1.0, radius=50, start_delay=0)
    positions = [(100, 100)] * 5 + [(300, 300)] * 5
    results = run_dwell(clicker, positions)
    assert not any(clicked for _, clicked in results)


def test_hold_trigger_fires_once_per_hold():
    trig = HoldTrigger(0.4)
    fired = [trig.update(i * 0.1, True)[1] for i in range(20)]
    assert fired.count(True) == 1
    assert fired.index(True) == 4


def test_hold_trigger_needs_continuous_hold():
    trig = HoldTrigger(0.4)
    pattern = [True, True, False, True, True, False, True, True]
    fired = [trig.update(i * 0.1, a)[1] for i, a in enumerate(pattern)]
    assert not any(fired)


def test_hold_trigger_fires_again_after_release():
    trig = HoldTrigger(0.2)
    pattern = [True] * 5 + [False] + [True] * 5
    fired = [trig.update(i * 0.1, a)[1] for i, a in enumerate(pattern)]
    assert fired.count(True) == 2
