from agy_builder.commands import hooks
from agy_builder.gatekeeper import main


def test_ship_all_green_runs_three_stages_in_order(monkeypatch):
    called = []

    def fake_run(sub_argv, cwd):
        called.append(list(sub_argv))
        return 0

    monkeypatch.setattr(hooks, "_run_ship_stage", fake_run)
    rc = main(["ship"])
    assert rc == 0
    assert called == [
        ["audit-code", "--path", "agy_builder"],
        ["verify", "--mode", "quick", "--fast"],
        ["hook-release"],
    ]


def test_ship_fail_fast_stops_on_audit_code_failure(monkeypatch):
    called = []

    def fake_run(sub_argv, cwd):
        called.append(list(sub_argv))
        return 2 if sub_argv[0] == "audit-code" else 0

    monkeypatch.setattr(hooks, "_run_ship_stage", fake_run)
    rc = main(["ship"])
    assert rc == 2
    assert called == [["audit-code", "--path", "agy_builder"]]


def test_ship_dry_run_skips_hook_release(monkeypatch):
    called = []

    def fake_run(sub_argv, cwd):
        called.append(list(sub_argv))
        return 0

    monkeypatch.setattr(hooks, "_run_ship_stage", fake_run)
    rc = main(["ship", "--dry-run"])
    assert rc == 0
    assert called == [
        ["audit-code", "--path", "agy_builder"],
        ["verify", "--mode", "quick", "--fast"],
    ]
