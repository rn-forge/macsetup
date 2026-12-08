"""Ports of tests/commands/profile/check_spec.sh."""

import json
import shutil

from support import write_host_config

from rn_forge.macsetup.domain.layout import Layout


def render(sandbox) -> bytes:
    """The rendered profile as `profile sync` writes it, spelled out independently of the code under test."""
    config = sandbox.config
    return (
        "#################### macsetup profile — rendered by profile/sync.sh, DO NOT EDIT\n".encode()
        + (config / "shared" / "profile.zsh").read_bytes()
        + b"\n#################### aliases\n"
        + (config / "shared" / "aliases.zsh").read_bytes()
        + b"\n#################### host overrides: testhost\n"
        + (config / "hosts" / "testhost" / "profile.zsh").read_bytes()
    )


def synced(sandbox) -> None:
    """Leave the sandbox as `macsetup profile sync` would."""
    layout = Layout(sandbox.home, sandbox.rnf_home)
    layout.rendered_profile.write_bytes(render(sandbox))
    block = f"\n{layout.marker}\n{layout.source_line}\n"
    for name in (".zprofile", ".zshrc"):
        with (sandbox.home / name).open("a") as handle:
            handle.write(block)


def test_hides_healthy_records_by_default(sandbox, macsetup):
    synced(sandbox)
    result = macsetup("profile", "check")
    assert result.code == 0
    for text in (
        "rendered profile.zsh is up to date",
        ".zprofile is patched",
        ".zshrc is patched",
    ):
        assert text not in result.out
    assert "3 ok, 0 warning, 0 drift, 0 error" in result.out


def test_all_includes_healthy_records(sandbox, macsetup):
    synced(sandbox)
    result = macsetup("profile", "check", "--all")
    assert result.code == 0
    for text in (
        "rendered profile.zsh is up to date",
        ".zprofile is patched",
        ".zshrc is patched",
    ):
        assert text in result.out


def test_warns_but_succeeds_without_a_directory_for_the_host(sandbox, macsetup):
    shutil.rmtree(sandbox.config / "hosts" / "testhost")
    result = macsetup("profile", "check")
    assert result.code == 0
    assert "no config for host 'testhost'" in result.flat
    assert "0 ok, 1 warning, 0 drift, 0 error" in result.out


def test_a_host_without_a_profile_is_checked_normally(sandbox, macsetup):
    (sandbox.config / "hosts" / "testhost" / "profile.zsh").unlink()
    result = macsetup("profile", "check")
    assert result.code == 2
    assert "no rendered profile at" in result.flat


def test_flags_a_stale_rendered_profile(sandbox, macsetup):
    synced(sandbox)
    with (sandbox.config / "shared" / "profile.zsh").open("a") as handle:
        handle.write("\n# drift\n")
    result = macsetup("profile", "check")
    assert result.code == 2
    assert "rendered profile.zsh is stale" in result.flat


def test_flags_a_missing_rendered_profile(sandbox, macsetup):
    result = macsetup("profile", "check")
    assert result.code == 2
    assert "no rendered profile at" in result.flat


def test_flags_missing_rc_file_patches(sandbox, macsetup):
    synced(sandbox)
    (sandbox.home / ".zprofile").write_text("")
    (sandbox.home / ".zshrc").write_text("")
    result = macsetup("profile", "check")
    assert result.code == 2
    assert ".zprofile is missing the macsetup marker" in result.flat
    assert ".zshrc is missing the macsetup marker" in result.flat


def test_emits_clean_json_with_the_profile_group(sandbox, macsetup):
    synced(sandbox)
    result = macsetup("profile", "check", "--json")
    assert result.code == 0
    payload = json.loads(result.out)
    assert {f["details"]["group"] for f in payload["findings"]} == {"profile"}
    assert {f["details"]["status"] for f in payload["findings"]} == {"ok"}
    assert "[info]" not in result.out


def test_help_describes_the_command(macsetup):
    result = macsetup("profile", "check", "--help")
    assert result.code == 0
    assert "profile check" in result.out
    assert "--all" in result.out


def test_a_missing_shared_source_is_an_error(sandbox, macsetup):
    synced(sandbox)
    (sandbox.config / "shared" / "aliases.zsh").unlink()
    result = macsetup("profile", "check")
    assert result.code == 1
    assert "cannot render the profile" in result.flat


def test_a_source_line_alone_does_not_count_as_patched(sandbox, macsetup):
    synced(sandbox)
    layout = Layout(sandbox.home, sandbox.rnf_home)
    (sandbox.home / ".zshrc").write_text(layout.source_line + "\n")
    result = macsetup("profile", "check")
    assert result.code == 2
    assert ".zshrc is missing" in result.flat


def test_an_invalid_config_is_an_error_naming_the_file(sandbox, macsetup):
    synced(sandbox)
    write_host_config(sandbox, "bogus = 1\n")
    result = macsetup("profile", "check")
    assert result.code == 1
    assert "macsetup.toml" in result.flat
