"""Port of tests/commands/sync_spec.sh and the sync case of config_spec.sh."""

import shutil

from rn_forge.commons import CommandResult
from support import FakeRunner

PROFILE = "PATH=/x\0MACSETUP_PROFILE_LOADED=1\0"


def scripted(zsh: CommandResult | None = None) -> FakeRunner:
    zsh = zsh or CommandResult(0, PROFILE, "loading macsetup profile\n")
    return FakeRunner(
        scripts={("zsh",): zsh, ("brew",): CommandResult(0), ("uv",): CommandResult(0)}
    )


def seed_versions(sandbox) -> None:
    """Write the host's macsetup.toml into the checkout directly (a local change)."""
    (sandbox.config / "hosts" / "testhost" / "macsetup.toml").write_text(
        '[runtimes]\nenabled = ["python", "node", "java"]\n'
        '[runtimes.python]\nversions = ["3.13"]\n'
        '[runtimes.node]\nversions = ["22"]\n'
        '[runtimes.java]\nversions = ["21.0.5-tem"]\n'
    )


def test_runs_every_step_in_order(sandbox, use_runner, macsetup, applied_environment):
    seed_versions(sandbox)
    runner = use_runner(scripted())
    result = macsetup("sync")
    assert result.code == 0
    calls = runner.calls
    fetch = next(i for i, c in enumerate(calls) if c[0] == "git" and "fetch" in c)
    zsh = next(i for i, c in enumerate(calls) if c[0] == "zsh")
    brew = next(
        i for i, c in enumerate(calls) if c[:3] == ("brew", "bundle", "install")
    )
    uv = next(i for i, c in enumerate(calls) if c[:3] == ("uv", "python", "install"))
    assert fetch < zsh < brew < uv
    assert "Profile synced successfully" in result.flat
    assert "System sync complete" in result.flat
    assert "loading macsetup profile" in result.flat
    assert applied_environment[0]["MACSETUP_PROFILE_LOADED"] == "1"


def test_profiles_only_skips_brew_and_system_sync(
    sandbox, use_runner, macsetup, applied_environment, monkeypatch
):
    monkeypatch.setenv("MACSETUP_SYNC_PROFILES_ONLY", "1")
    runner = use_runner(scripted())
    result = macsetup("sync")
    assert result.code == 0
    assert "loading macsetup profile" in result.flat
    assert "skipping brew and system sync" in result.flat
    assert not any(c[0] in ("brew", "uv") for c in runner.calls)


def test_an_absent_checkout_is_cloned_but_not_applied(
    sandbox, use_runner, macsetup, applied_environment, monkeypatch
):
    shutil.rmtree(sandbox.config)
    monkeypatch.setenv("MACSETUP_CONFIG_REPO_URL", str(sandbox.origin))
    runner = use_runner(scripted())
    result = macsetup("sync")
    assert result.code == 0
    assert "configuration checkout created but not applied" in result.flat
    assert (sandbox.config / ".git").exists()
    assert not (sandbox.rnf_home / "macsetup" / "profile.zsh").exists()
    assert not any(c[0] in ("brew", "zsh") for c in runner.calls)


def test_keeps_uncommitted_config_changes(
    sandbox, use_runner, macsetup, applied_environment
):
    seed_versions(sandbox)
    brewfile = sandbox.config / "hosts" / "testhost" / "Brewfile"
    with brewfile.open("a") as handle:
        handle.write("# local update\n")
    use_runner(scripted())
    result = macsetup("sync")
    assert result.code == 0
    assert "macsetup config is current" in result.flat
    assert "# local update" in brewfile.read_text()


def test_a_failing_profile_source_stops_the_sync(
    sandbox, use_runner, macsetup, applied_environment
):
    runner = use_runner(scripted(CommandResult(1, "", "boom")))
    result = macsetup("sync")
    assert result.code == 1
    assert "boom" in result.flat
    assert not any(c[0] == "brew" for c in runner.calls)
