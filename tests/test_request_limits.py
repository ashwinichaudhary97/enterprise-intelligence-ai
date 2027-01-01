from enterprise_intelligence_ai.request_limits import RequestLimits


def test_quota_is_enforced(tmp_path, monkeypatch):

    monkeypatch.setattr(
        "enterprise_intelligence_ai.request_limits.time.time",
        lambda: 120,
    )

    limits = RequestLimits(tmp_path / "auth.db")

    rule = [("login", "viewer", 60, 2)]

    assert limits.consume(rule) == 0
    assert limits.consume(rule) == 0
    assert limits.consume(rule) == 60


def test_quota_persists_after_restart(tmp_path, monkeypatch):

    monkeypatch.setattr(
        "enterprise_intelligence_ai.request_limits.time.time",
        lambda: 120,
    )

    path = tmp_path / "auth.db"

    rule = [("ask", "viewer", 86400, 1)]

    assert RequestLimits(path).consume(rule) == 0

    assert RequestLimits(path).consume(rule) > 0


def test_quota_resets_after_window(tmp_path, monkeypatch):

    now = [120]

    monkeypatch.setattr(
        "enterprise_intelligence_ai.request_limits.time.time",
        lambda: now[0],
    )

    limits = RequestLimits(tmp_path / "auth.db")

    rule = [("login", "viewer", 60, 1)]

    assert limits.consume(rule) == 0
    assert limits.consume(rule) > 0

    now[0] = 180

    assert limits.consume(rule) == 0


def test_global_quota_cannot_be_bypassed_by_other_users(tmp_path, monkeypatch):

    monkeypatch.setattr(
        "enterprise_intelligence_ai.request_limits.time.time",
        lambda: 120,
    )

    limits = RequestLimits(tmp_path / "auth.db")

    global_rule = ("global", "all", 86400, 1)

    assert (
        limits.consume(
            [
                ("account", "alice", 86400, 5),
                global_rule,
            ]
        )
        == 0
    )

    assert (
        limits.consume(
            [
                ("account", "bob", 86400, 5),
                global_rule,
            ]
        )
        > 0
    )


def test_rejected_reservation_does_not_consume_other_quota(tmp_path, monkeypatch):

    monkeypatch.setattr(
        "enterprise_intelligence_ai.request_limits.time.time",
        lambda: 120,
    )

    limits = RequestLimits(tmp_path / "auth.db")

    account = ("account", "alice", 60, 1)
    global_rule = ("global", "all", 86400, 2)

    assert limits.consume([account, global_rule]) == 0

    assert limits.consume([account, global_rule]) > 0

    assert (
        limits.consume(
            [
                ("account", "bob", 60, 1),
                global_rule,
            ]
        )
        == 0
    )
