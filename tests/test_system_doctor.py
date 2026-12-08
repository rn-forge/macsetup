"""Ports of tests/commands/system/doctor_spec.sh, plus the branches that spec left to the shell."""

import json
import shutil

from rn_forge.commons import CommandResult
from support import FakeRunner, brew_script, write_host_config

SHARED = (
    '[presets.node.runtimes.node]\nversions = ["22"]\n'
    '[presets.java.runtimes.java]\nversions = ["21"]\n'
)
BOTH = 'include = ["node", "java"]\n'


def healthy(sandbox, use_runner, config: str = BOTH) -> FakeRunner:
    (sandbox.config / "shared" / "macsetup.toml").write_text(SHARED)
    write_host_config(sandbox, config)
    sandbox.install_layout()
    sandbox.install_toolchain()
    prefix = sandbox.root / "homebrew-test"
    prefix.mkdir()
    sandbox.git(sandbox.root, "init", "-q", "-b", "main", str(prefix))
    sandbox.git(prefix, "commit", "-q", "--allow-empty", "-m", "initial")
    scripts = {
        **brew_script(prefix=str(prefix)),
        ("uv", "--version"): CommandResult(0, "uv 0.4.0\n"),
    }
    return use_runner(FakeRunner(tools=("brew", "uv"), scripts=scripts))


def test_hides_healthy_records_by_default(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner)
    result = macsetup("system", "doctor")
    assert result.code == 0
    assert "Homebrew 4.1.0" not in result.out
    assert "nvm present" not in result.out
    assert "macsetup current ->" not in result.out
    assert "14 ok, 0 warning, 0 drift, 0 error" in result.out


def test_reports_shkit_present_with_all(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner)
    result = macsetup("system", "doctor", "--all")
    assert result.code == 0
    assert "shkit present" in result.out


def test_a_missing_shkit_is_drift(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner)
    shutil.rmtree(sandbox.rnf_home / "shkit")
    result = macsetup("system", "doctor")
    assert result.code == 2
    assert "shkit not found — run 'macsetup system init'" in result.err


def test_all_includes_healthy_records(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner)
    result = macsetup("system", "doctor", "--all")
    assert result.code == 0
    for text in (
        "Homebrew 4.1.0",
        "oh-my-zsh plugin 'zsh-completions' present",
        "shkit present",
        "oh-my-zsh present",
        "uv 0.4.0",
        "nvm present",
        "sdkman present",
        "macsetup current ->",
        "bin/macsetup linked",
        "completions/_macsetup linked",
        "Homebrew is on a clean base",
    ):
        assert text in result.out


def test_exits_2_when_configured_state_has_drifted(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner)
    shutil.rmtree(sandbox.home / ".nvm")
    result = macsetup("system", "doctor")
    assert result.code == 2
    assert "nvm not found" in result.err
    assert "13 ok, 0 warning, 1 drift, 0 error" in result.out


def test_exits_1_when_the_runtime_layout_is_broken(sandbox, use_runner, macsetup):
    # removing current, bin/macsetup and the completion link: two errors and one drift
    healthy(sandbox, use_runner)
    (sandbox.rnf_home / "bin" / "macsetup").unlink()
    (sandbox.rnf_home / "macsetup" / "current").unlink()
    (sandbox.rnf_home / "completions" / "_macsetup").unlink()
    result = macsetup("system", "doctor")
    assert result.code == 1
    assert "11 ok, 0 warning, 1 drift, 2 error" in result.out


def test_reports_a_relay_patched_homebrew_with_all(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner)
    prefix = sandbox.root / "homebrew-test"
    sandbox.git(
        prefix,
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "rn-forge: apply Homebrew remote relay",
    )
    result = macsetup("system", "doctor", "--all")
    assert result.code == 0
    assert "Homebrew is patched with the remote relay" in result.out


def test_help_describes_the_command(macsetup):
    result = macsetup("system", "doctor", "--help")
    assert result.code == 0
    assert "system doctor" in result.out
    assert "--all" in result.out
    assert "--json" in result.out


def test_a_missing_homebrew_is_an_error_and_skips_the_plugin_checks(
    sandbox, use_runner, macsetup
):
    sandbox.install_layout()
    use_runner(FakeRunner())
    result = macsetup("system", "doctor")
    assert result.code == 1
    assert "homebrew not found" in result.flat
    assert "omz-plugin" not in result.out
    assert "uv not found" in result.err


def test_a_missing_plugin_is_drift(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner)
    shutil.rmtree(
        sandbox.home / ".oh-my-zsh" / "custom" / "plugins" / "zsh-autosuggestions"
    )
    result = macsetup("system", "doctor")
    assert result.code == 2
    assert "oh-my-zsh plugin 'zsh-autosuggestions' missing" in result.flat


def test_zsh_custom_relocates_the_plugin_directory(
    sandbox, use_runner, macsetup, monkeypatch
):
    healthy(sandbox, use_runner)
    shutil.rmtree(sandbox.home / ".oh-my-zsh" / "custom")
    custom = sandbox.root / "custom"
    for plugin in ("zsh-completions", "zsh-autosuggestions", "zsh-syntax-highlighting"):
        (custom / "plugins" / plugin).mkdir(parents=True)
    monkeypatch.setenv("ZSH_CUSTOM", str(custom))
    assert macsetup("system", "doctor").code == 0


def test_relay_state_is_skipped_when_the_prefix_is_not_a_git_repo(
    sandbox, use_runner, macsetup
):
    sandbox.install_layout()
    sandbox.install_toolchain()
    use_runner(
        FakeRunner(
            tools=("brew", "uv"),
            scripts={
                **brew_script(prefix=str(sandbox.root / "nowhere")),
                ("uv", "--version"): CommandResult(0, "uv 0.4.0\n"),
            },
        )
    )
    result = macsetup("system", "doctor", "--all")
    assert result.code == 0
    assert "relay" not in result.out
    assert "11 ok" in result.out


def test_json_reports_findings_with_their_macsetup_status(
    sandbox, use_runner, macsetup
):
    healthy(sandbox, use_runner)
    shutil.rmtree(sandbox.home / ".nvm")
    result = macsetup("system", "doctor", "--json")
    assert result.code == 2
    payload = json.loads(result.out)
    nvm = next(f for f in payload["findings"] if f["code"] == "system.nvm")
    assert nvm["details"] == {
        "status": "drift",
        "group": "system",
        "category": "toolchain",
    }
    assert payload["summary"] == {"error": 0, "drift": 1, "warning": 0, "ok": 13}


def test_json_rows_carry_null_path_and_line_and_a_plain_severity(
    sandbox, use_runner, macsetup
):
    healthy(sandbox, use_runner)
    result = macsetup("system", "doctor", "--json")
    payload = json.loads(result.out)
    assert payload["findings"]
    for row in payload["findings"]:
        assert row["path"] is None
        assert row["line"] is None
        assert type(row["severity"]) is str


def test_nothing_enabled_checks_only_uv(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner, config="")
    result = macsetup("system", "doctor", "--all")
    assert result.code == 0
    assert "uv 0.4.0" in result.out
    assert "nvm" not in result.out
    assert "sdkman" not in result.out


def test_only_node_enabled_checks_nvm_and_not_sdkman(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner, config='include = ["node"]\n')
    shutil.rmtree(sandbox.home / ".sdkman")
    result = macsetup("system", "doctor", "--all")
    assert result.code == 0
    assert "nvm present" in result.out
    assert "sdkman" not in result.out


def test_an_invalid_config_is_an_error_naming_the_file_and_key(
    sandbox, use_runner, macsetup
):
    healthy(sandbox, use_runner, config="bogus = 1\n")
    result = macsetup("system", "doctor")
    assert result.code == 1
    assert "macsetup.toml" in result.flat
    assert "bogus" in result.flat


def test_an_invalid_config_is_a_json_finding(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner, config="bogus = 1\n")
    result = macsetup("system", "doctor", "--json")
    assert result.code == 1
    payload = json.loads(result.out)
    assert any(f["code"] == "config.host-config" for f in payload["findings"])


def test_markup_in_a_report_message_prints_literally(sandbox, use_runner, macsetup):
    healthy(sandbox, use_runner, config='"[bold]x[/bold] [" = 1\n')
    result = macsetup("system", "doctor", "--all")
    assert "[bold]x[/bold] [" in result.flat
