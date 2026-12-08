"""Ports of tests/commands/doctor_spec.sh: the meta sweep across system, profile and brew."""

import json

from rn_forge.commons import CommandResult
from support import FakeRunner, brew_script, write_host_config


def sweep(sandbox, use_runner, **brew):
    write_host_config(
        sandbox,
        '[runtimes.node]\nversions = ["22"]\n[runtimes.java]\nversions = ["21"]\n',
    )
    sandbox.install_layout()
    use_runner(
        FakeRunner(
            tools=("brew",),
            scripts=brew_script(prefix=str(sandbox.root / "homebrew-test"), **brew),
        )
    )


def test_renders_one_combined_report_and_exits_2_when_any_group_has_drift(
    sandbox, use_runner, macsetup
):
    sweep(sandbox, use_runner)
    result = macsetup("doctor")
    assert result.code == 2
    assert "nvm not found" in result.flat
    assert result.out.count(" ok, ") == 1
    for heading in ("toolchain", "runtime", "profile", "packages"):
        assert result.out.splitlines().count(heading) == 1


def test_json_emits_only_aggregated_records(sandbox, use_runner, macsetup):
    sweep(sandbox, use_runner)
    result = macsetup("doctor", "--json")
    assert result.code == 2
    payload = json.loads(result.out)
    assert {f["details"]["group"] for f in payload["findings"]} == {
        "config",
        "system",
        "profile",
        "brew",
    }
    assert all("status" in f["details"] for f in payload["findings"])
    assert "[info]" not in result.out


def test_help_describes_the_command(macsetup):
    result = macsetup("doctor", "--help")
    assert result.code == 0
    assert "doctor" in result.out
    assert "--all" in result.out
    assert "--json" in result.out


def test_brew_detail_is_not_shown_in_the_combined_report(sandbox, use_runner, macsetup):
    # the shell ran brew diff in raw mode, which hid brew's stdout but let its stderr through
    sweep(sandbox, use_runner, missing=True)
    result = macsetup("doctor")
    assert "missing package from Brewfile" not in result.out
    assert "packages from the Brewfile are missing" in result.flat


def test_a_broken_layout_makes_the_sweep_exit_1(sandbox, use_runner, macsetup):
    use_runner(
        FakeRunner(
            tools=("brew",),
            scripts={
                **brew_script(),
                ("hostname",): CommandResult(0, "Testhost.local\n"),
            },
        )
    )
    result = macsetup("doctor")
    assert result.code == 1
    assert "no rendered profile at" in result.flat


def test_an_invalid_config_renders_a_report_and_exits_1(sandbox, use_runner, macsetup):
    sweep(sandbox, use_runner)
    write_host_config(sandbox, "bogus = 1\n")
    result = macsetup("doctor")
    assert result.code == 1
    assert "macsetup.toml" in result.flat
    assert "bogus" in result.flat
    assert " ok, " in result.out
