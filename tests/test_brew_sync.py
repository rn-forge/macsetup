"""Port of tests/commands/brew/sync_spec.sh."""

import pytest
from rn_forge.commons import CommandResult
from support import FakeRunner, write_host_config

from rn_forge.macsetup.domain.brewfile import render_brewfile
from rn_forge.macsetup.domain.host_config import Brew


def test_installs_cleans_up_and_lists_against_the_generated_brewfile(
    sandbox, use_runner, macsetup
):
    runner = FakeRunner(scripts={("brew",): CommandResult(0)})
    use_runner(runner)
    write_host_config(sandbox, "[brew]\n")
    result = macsetup("brew", "sync")
    assert result.code == 0
    brewfile = sandbox.rnf_home / "macsetup" / "Brewfile"
    file = f"--file={brewfile}"
    brew = [c for c in runner.calls if c[0] == "brew"]
    assert brew == [
        ("brew", "bundle", "install", file, "--verbose", "--force"),
        ("brew", "bundle", "cleanup", file, "--verbose", "--force"),
        ("brew", "list"),
    ]
    assert "Brew sync complete !" in result.flat
    assert brewfile.read_text() == render_brewfile(Brew())


def test_an_invalid_host_config_stops_the_sync(sandbox, use_runner, macsetup):
    runner = FakeRunner(scripts={("brew",): CommandResult(0)})
    use_runner(runner)
    (sandbox.config / "hosts" / "testhost" / "macsetup.toml").write_text("[brew\n")
    result = macsetup("brew", "sync")
    assert result.code == 1
    assert not any(c[0] == "brew" for c in runner.calls)


def test_a_failing_install_stops_with_its_exit_code(sandbox, use_runner, macsetup):
    write_host_config(sandbox, "[brew]\n")
    runner = FakeRunner(
        scripts={
            ("brew",): CommandResult(0),
            ("brew", "bundle", "install"): CommandResult(1),
        }
    )
    use_runner(runner)
    result = macsetup("brew", "sync")
    assert result.code == 1
    assert not any(c[:3] == ("brew", "bundle", "cleanup") for c in runner.calls)


@pytest.mark.parametrize("config", ["", "[brew]\nenabled = false\n"])
def test_a_host_without_a_managed_brew_runs_no_brew(
    sandbox, use_runner, macsetup, config
):
    runner = FakeRunner(scripts={("brew",): CommandResult(0)})
    use_runner(runner)
    write_host_config(sandbox, config)
    result = macsetup("brew", "sync")
    assert result.code == 0
    assert "brew is not managed on this host — skipping" in result.flat
    assert not any(c[0] == "brew" for c in runner.calls)
