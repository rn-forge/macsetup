"""Ports of tests/commands/brew/diff_spec.sh, and the awk dedupe as a plain function."""

import json
import shutil

from rn_forge.commons import CommandResult
from support import FakeRunner, brew_script

from rn_forge.macsetup.domain.brewfile import (
    host_lists,
    installed_packages,
    render_brewfile,
)
from rn_forge.macsetup.domain.host_config import Brew


def dump_script(target_text: str = 'brew "git"\nbrew "shellcheck"\nbrew "libdep"\n'):
    def dump(args):
        target = next(a for a in args if a.startswith("--file=")).removeprefix(
            "--file="
        )
        with open(target, "w") as handle:
            handle.write(target_text)
        return CommandResult(0)

    return {
        ("brew", "bundle", "dump"): dump,
        ("brew", "list", "--formula", "--installed-on-request"): CommandResult(
            0, "git\nshellcheck\n"
        ),
    }


def test_help_prints_usage_and_exits_0(macsetup):
    result = macsetup("brew", "diff", "--help")
    assert result.code == 0
    assert "brew diff" in result.out
    assert "--write" in result.out


def test_an_unrecognized_flag_is_a_usage_error(macsetup):
    # the shell exited 1 with its own usage line; the CLI framework reports usage errors as 2
    result = macsetup("brew", "diff", "--bogus")
    assert result.code == 2
    assert "No such option: --bogus" in result.err


def test_write_fails_when_the_checkout_is_missing(sandbox, use_runner, macsetup):
    use_runner(FakeRunner(tools=("brew",), scripts=dump_script()))
    shutil.rmtree(sandbox.config)
    result = macsetup("brew", "diff", "--write")
    assert result.code == 1
    assert "macsetup config checkout is missing" in result.flat


HOST_TOML = (
    "# my laptop\n"
    "[brew]\n"
    'extends = ["base"]\n'
    "formulae = [\n"
    '    "gone",\n'
    '    "shellcheck",  # linter\n'
    "]\n"
)


def host_file(sandbox):
    return sandbox.config / "hosts" / "testhost" / "macsetup.toml"


def test_write_edits_the_host_lists_in_place_keeping_comments(
    sandbox, use_runner, macsetup
):
    use_runner(FakeRunner(tools=("brew",), scripts=dump_script()))
    (sandbox.config / "shared" / "macsetup.toml").write_text(
        '[presets.brew.base]\nformulae = ["git"]\n'
        '[presets.brew.other]\nformulae = ["shellcheck"]\n'
    )
    host_file(sandbox).write_text(HOST_TOML)
    result = macsetup("brew", "diff", "--write")
    assert result.code == 0
    assert "updated" in result.flat
    text = host_file(sandbox).read_text()
    assert text.startswith("# my laptop\n")
    assert '"shellcheck",  # linter' in text
    assert "gone" not in text
    assert "git" not in text
    assert "libdep" not in text
    assert 'extends = ["base"]' in text
    assert not (sandbox.config / "hosts" / "testhost" / "Brewfile.new").exists()


def test_write_copies_what_only_a_non_extended_preset_lists(
    sandbox, use_runner, macsetup
):
    use_runner(FakeRunner(tools=("brew",), scripts=dump_script()))
    (sandbox.config / "shared" / "macsetup.toml").write_text(
        '[presets.brew.base]\nformulae = ["git"]\n'
        '[presets.brew.other]\nformulae = ["shellcheck"]\n'
    )
    host_file(sandbox).write_text('[brew]\nextends = ["base"]\n')
    assert macsetup("brew", "diff", "--write").code == 0
    text = host_file(sandbox).read_text()
    assert '"shellcheck"' in text
    assert '"git"' not in text


def test_write_creates_the_host_file_when_absent(sandbox, use_runner, macsetup):
    use_runner(FakeRunner(tools=("brew",), scripts=dump_script()))
    assert not host_file(sandbox).exists()
    assert macsetup("brew", "diff", "--write").code == 0
    text = host_file(sandbox).read_text()
    assert "[brew]" in text
    assert '"git"' in text and '"shellcheck"' in text
    assert "libdep" not in text


def test_write_leaves_the_file_alone_when_nothing_changes(
    sandbox, use_runner, macsetup
):
    use_runner(FakeRunner(tools=("brew",), scripts=dump_script()))
    host_file(sandbox).write_text(
        '# keep\n[brew]\nformulae = [\n    "git",\n    "shellcheck",\n]\n'
    )
    before = host_file(sandbox).read_bytes()
    result = macsetup("brew", "diff", "--write")
    assert result.code == 0
    assert "already matches" in result.flat
    assert host_file(sandbox).read_bytes() == before


def test_diff_with_drift_shows_the_proposed_edit_and_writes_nothing(
    sandbox, use_runner, macsetup
):
    host_file(sandbox).write_text("[brew]\n")
    scripts = {**dump_script(), **brew_script(missing=True)}
    use_runner(FakeRunner(tools=("brew",), scripts=scripts))
    result = macsetup("brew", "diff")
    assert result.code == 2
    assert "proposed change" in result.flat
    assert '+    "git",' in result.out
    assert host_file(sandbox).read_text() == "[brew]\n"


def test_json_diff_shows_no_proposed_edit(sandbox, use_runner, macsetup):
    host_file(sandbox).write_text("[brew]\n")
    scripts = {**dump_script(), **brew_script(missing=True)}
    use_runner(FakeRunner(tools=("brew",), scripts=scripts))
    result = macsetup("brew", "diff", "--json")
    assert result.code == 2
    assert "proposed change" not in result.out
    assert '+    "git"' not in result.out


def test_write_refuses_a_host_outside_hosts(sandbox, use_runner, macsetup):
    scripts = {**dump_script(), ("hostname",): CommandResult(0, "..\n")}
    use_runner(FakeRunner(tools=("brew",), scripts=scripts))
    result = macsetup("brew", "diff", "--write")
    assert result.code == 1
    assert "invalid host name" in result.flat


def test_installed_packages_sorts_kinds_and_drops_dependencies():
    dump = (
        '# c\ntap "a/b"\nbrew "git", args: ["HEAD"]\nbrew "libdep"\n'
        'brew "azure/kubelogin/kubelogin", trusted: true\ncask "app"\nvscode "x"\n'
    )
    assert installed_packages(dump, {"git", "kubelogin"}) == {
        "taps": ["a/b"],
        "formulae": ["git", "azure/kubelogin/kubelogin"],
        "casks": ["app"],
    }


def test_host_lists_keeps_removes_appends_and_skips_presets():
    installed = {"formulae": ["keep", "new", "shared"], "casks": [], "taps": []}
    presets = {"formulae": ["shared", "shared-gone"]}
    host = {"formulae": ["gone", "keep"]}
    assert host_lists(installed, presets, host) == {
        "taps": [],
        "formulae": ["keep", "new"],
        "casks": [],
    }


def test_write_fails_when_brew_dump_fails(sandbox, use_runner, macsetup):
    use_runner(
        FakeRunner(
            tools=("brew",),
            scripts={("brew", "bundle", "dump"): CommandResult(1, "", "boom")},
        )
    )
    result = macsetup("brew", "diff", "--write")
    assert result.code == 1
    assert "brew bundle dump failed: boom" in result.flat


def test_write_fails_when_brew_list_fails(sandbox, use_runner, macsetup):
    scripts = {
        **dump_script(),
        ("brew", "list", "--formula", "--installed-on-request"): CommandResult(
            1, "", "nope"
        ),
    }
    use_runner(FakeRunner(tools=("brew",), scripts=scripts))
    result = macsetup("brew", "diff", "--write")
    assert result.code == 1
    assert "brew list failed: nope" in result.flat


def test_hides_a_healthy_result_by_default(sandbox, use_runner, macsetup):
    host_file(sandbox).write_text("[brew]\n")
    use_runner(FakeRunner(tools=("brew",), scripts=brew_script()))
    result = macsetup("brew", "diff")
    assert result.code == 0
    assert "no drift" not in result.out
    assert "1 ok, 0 warning, 0 drift, 0 error" in result.out


def test_checks_against_the_generated_brewfile(sandbox, use_runner, macsetup):
    runner = use_runner(FakeRunner(tools=("brew",), scripts=brew_script()))
    (sandbox.config / "hosts" / "testhost" / "macsetup.toml").write_text(
        '[brew]\nformulae = ["git"]\n'
    )
    assert macsetup("brew", "diff").code == 0
    brewfile = sandbox.rnf_home / "macsetup" / "Brewfile"
    assert brewfile.read_text() == render_brewfile(Brew(formulae=["git"]))
    checks = [c for c in runner.calls if c[:3] == ("brew", "bundle", "check")]
    assert checks and f"--file={brewfile}" in checks[0]


def test_an_invalid_host_config_is_an_error_and_runs_no_brew(
    sandbox, use_runner, macsetup
):
    runner = use_runner(FakeRunner(tools=("brew",), scripts=brew_script()))
    (sandbox.config / "hosts" / "testhost" / "macsetup.toml").write_text("[brew\n")
    result = macsetup("brew", "diff")
    assert result.code == 1
    assert "macsetup.toml" in result.flat
    assert not any(c[0] == "brew" for c in runner.calls)


def test_all_includes_the_healthy_result(sandbox, use_runner, macsetup):
    host_file(sandbox).write_text("[brew]\n")
    use_runner(FakeRunner(tools=("brew",), scripts=brew_script()))
    result = macsetup("brew", "diff", "--all")
    assert result.code == 0
    assert "no drift — installed packages match the Brewfile" in result.out


def test_exits_2_and_preserves_brew_detail_in_human_output(
    sandbox, use_runner, macsetup
):
    host_file(sandbox).write_text("[brew]\n")
    use_runner(FakeRunner(tools=("brew",), scripts=brew_script(missing=True)))
    result = macsetup("brew", "diff")
    assert result.code == 2
    assert "missing package from Brewfile" in result.out
    assert "0 ok, 0 warning, 1 drift, 0 error" in result.out


def test_brew_stderr_with_markup_prints_literally(sandbox, use_runner, macsetup):
    host_file(sandbox).write_text("[brew]\n")
    scripts = brew_script()
    scripts[("brew", "bundle", "check")] = CommandResult(1, "", "[red]boom[/red]")
    use_runner(FakeRunner(tools=("brew",), scripts=scripts))
    result = macsetup("brew", "diff")
    assert "[red]boom[/red]" in result.flat


def test_json_suppresses_brew_output(sandbox, use_runner, macsetup):
    host_file(sandbox).write_text("[brew]\n")
    use_runner(
        FakeRunner(
            tools=("brew",),
            scripts=brew_script(missing=True, extras='brew "unlisted"\n'),
        )
    )
    result = macsetup("brew", "diff", "--json")
    assert result.code == 2
    payload = json.loads(result.out)
    codes = {f["code"] for f in payload["findings"]}
    assert codes == {"brew.brewfile-missing", "brew.brewfile-extra"}
    assert {f["details"]["group"] for f in payload["findings"]} == {"brew"}
    assert "missing package from Brewfile" not in result.out
    extra = next(f for f in payload["findings"] if f["code"] == "brew.brewfile-extra")
    assert extra["message"] == 'installed but not in Brewfile:\nbrew "unlisted"'


def test_extras_stop_at_the_brew_cleanup_preview(sandbox, use_runner, macsetup):
    host_file(sandbox).write_text("[brew]\n")
    extras = 'brew "unlisted"\nWould `brew cleanup`:\nold-version\n'
    use_runner(FakeRunner(tools=("brew",), scripts=brew_script(extras=extras)))
    result = macsetup("brew", "diff", "--json")
    assert result.code == 2
    message = json.loads(result.out)["findings"][0]["message"]
    assert "unlisted" in message
    assert "old-version" not in message


def test_a_missing_brew_is_drift(sandbox, macsetup):
    host_file(sandbox).write_text("[brew]\n")
    # the default runner cannot start brew: check fails, cleanup lists nothing
    result = macsetup("brew", "diff")
    assert result.code == 2
    assert "packages from the Brewfile are missing" in result.flat


def test_render_brewfile_writes_each_kind_in_order_under_its_header():
    brew = Brew(taps=["a/b"], formulae=["git", "jq"], casks=["iterm2"])
    assert render_brewfile(brew) == (
        "# Generated by macsetup from macsetup.toml \u2014 do not edit\n"
        '## taps\ntap "a/b"\n\n'
        '## formulae\nbrew "git"\nbrew "jq"\n\n'
        '## casks\ncask "iterm2"\n'
    )


def test_render_brewfile_omits_an_empty_section():
    assert render_brewfile(Brew(casks=["iterm2"])) == (
        "# Generated by macsetup from macsetup.toml \u2014 do not edit\n"
        '## casks\ncask "iterm2"\n'
    )


def test_render_brewfile_of_an_empty_config_is_the_header_line_alone():
    assert render_brewfile(Brew()) == (
        "# Generated by macsetup from macsetup.toml \u2014 do not edit\n"
    )


UNMANAGED = "brew is not managed on this host (no [brew] table)"


def test_a_host_without_a_brew_table_is_not_managed(sandbox, use_runner, macsetup):
    runner = use_runner(FakeRunner(tools=("brew",), scripts=brew_script()))
    result = macsetup("brew", "diff")
    assert result.code == 0
    assert UNMANAGED in result.flat
    assert not any(c[0] == "brew" for c in runner.calls)


def test_the_unmanaged_record_is_in_the_json_report(sandbox, use_runner, macsetup):
    use_runner(FakeRunner(tools=("brew",), scripts=brew_script()))
    result = macsetup("brew", "diff", "--json")
    assert result.code == 0
    assert "brew-unmanaged" in result.out


def test_write_with_brew_disabled_writes_nothing(sandbox, use_runner, macsetup):
    runner = use_runner(FakeRunner(tools=("brew",), scripts=dump_script()))
    host_file(sandbox).write_text("[brew]\nenabled = false\n")
    result = macsetup("brew", "diff", "--write")
    assert result.code == 0
    assert "brew is not managed on this host" in result.flat
    assert host_file(sandbox).read_text() == "[brew]\nenabled = false\n"
    assert not any(c[0] == "brew" for c in runner.calls)


def test_write_never_adds_an_excluded_installed_entry(sandbox, use_runner, macsetup):
    use_runner(FakeRunner(tools=("brew",), scripts=dump_script()))
    host_file(sandbox).write_text('[brew]\nexclude = ["shellcheck"]\n')
    assert macsetup("brew", "diff", "--write").code == 0
    text = host_file(sandbox).read_text()
    assert '"git"' in text
    assert "libdep" not in text
    assert 'exclude = ["shellcheck"]' in text
    assert text.count("shellcheck") == 1


def test_write_creates_brew_only_when_packages_remain(sandbox, use_runner, macsetup):
    scripts = {
        **dump_script(""),
        ("brew", "list", "--formula", "--installed-on-request"): CommandResult(0, ""),
    }
    use_runner(FakeRunner(tools=("brew",), scripts=scripts))
    assert macsetup("brew", "diff", "--write").code == 0
    assert not host_file(sandbox).exists()


def test_write_leaves_a_file_without_brew_alone_when_presets_cover_everything(
    sandbox, use_runner, macsetup
):
    use_runner(FakeRunner(tools=("brew",), scripts=dump_script()))
    (sandbox.config / "shared" / "macsetup.toml").write_text(
        '[presets.brew.default]\nformulae = ["git", "shellcheck"]\n'
    )
    host_file(sandbox).write_text("[omz]\n")
    result = macsetup("brew", "diff", "--write")
    assert result.code == 0
    assert "already matches" in result.flat
    assert host_file(sandbox).read_text() == "[omz]\n"


def test_host_lists_never_adds_an_excluded_name():
    installed = {"formulae": ["keep", "new", "out"], "casks": [], "taps": []}
    assert host_lists(installed, {}, {"formulae": ["keep"]}, ["out"]) == {
        "taps": [],
        "formulae": ["keep", "new"],
        "casks": [],
    }
