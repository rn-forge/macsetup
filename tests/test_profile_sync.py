"""Ports of tests/commands/profile/sync_spec.sh."""

import itertools
import os
import shutil

import pytest
from support import write_host_config

from rn_forge.macsetup import assets
from rn_forge.macsetup.domain.brewfile import render_brewfile
from rn_forge.macsetup.domain.host_config import Brew
from rn_forge.macsetup.domain.layout import Layout
from rn_forge.macsetup.services import profile_sync
from rn_forge.macsetup.services.profile_check import render_profile

THEME = "rohitnarayanan.zsh-theme"


@pytest.fixture(autouse=True)
def ticking_clock(monkeypatch):
    """A backup timestamp that is unique per call, so same-second runs cannot collide."""
    counter = itertools.count()
    monkeypatch.setattr(
        profile_sync, "_timestamp", lambda: f"20260101{next(counter):06d}"
    )


def layout_of(sandbox) -> Layout:
    return Layout(sandbox.home, sandbox.rnf_home)


def theme_path(sandbox):
    return sandbox.home / ".oh-my-zsh" / "custom" / "themes" / THEME


def snapshot(sandbox) -> dict:
    return {str(p): p.read_bytes() for p in sandbox.root.rglob("*") if p.is_file()}


def backups(sandbox, name: str) -> list:
    folder = sandbox.rnf_home / "backup" / "macsetup"
    return sorted(folder.glob(f"{name}_*")) if folder.is_dir() else []


def test_renders_shared_and_host_profile_and_generates_the_brewfile(sandbox, macsetup):
    result = macsetup("profile", "sync")
    assert result.code == 0
    assert "Profile synced successfully !" in result.flat
    layout = layout_of(sandbox)
    assert layout.rendered_profile.read_bytes() == render_profile(layout, "testhost")
    assert (layout.product_home / "Brewfile").read_text() == render_brewfile(Brew())


def test_patches_zprofile_and_zshrc(sandbox, macsetup):
    assert macsetup("profile", "sync").code == 0
    layout = layout_of(sandbox)
    for name in (".zprofile", ".zshrc"):
        text = (sandbox.home / name).read_text()
        assert layout.marker in text
        assert layout.source_line in text
    assert (sandbox.home / ".zprofile").read_text() == (
        f"{layout.marker}\n{layout.source_line}\n"
    )
    assert (sandbox.home / ".zshrc").read_text() == (
        f"{layout.marker}\n{layout.source_line}\n\nsource $ZSH/oh-my-zsh.sh\n"
    )


def test_second_run_changes_nothing(sandbox, macsetup):
    assert macsetup("profile", "sync").code == 0
    layout = layout_of(sandbox)
    written = [
        layout.rendered_profile,
        layout.product_home / "Brewfile",
        sandbox.home / ".zprofile",
        sandbox.home / ".zshrc",
        theme_path(sandbox),
        sandbox.home / "Library" / "KeyBindings" / "DefaultKeyBinding.dict",
    ]
    before = {p: p.read_bytes() for p in written}
    assert macsetup("profile", "sync").code == 0
    assert {p: p.read_bytes() for p in written} == before
    for name in (".zprofile", ".zshrc"):
        assert (sandbox.home / name).read_text().count(layout.marker) == 1


def test_completes_an_old_zprofile_block_missing_the_source_line(sandbox, macsetup):
    layout = layout_of(sandbox)
    stale = "export SOME_OLD_MACSETUP_VAR=1"
    (sandbox.home / ".zprofile").write_text(f"{layout.marker}\n{stale}\n")
    assert macsetup("profile", "sync").code == 0
    text = (sandbox.home / ".zprofile").read_text()
    assert text.count(layout.marker) == 1
    assert text.count(stale) == 1
    assert text.endswith(f"{layout.source_line}\n")


def test_a_missing_host_directory_is_an_error(sandbox, macsetup):
    shutil.rmtree(sandbox.config / "hosts" / "testhost")
    result = macsetup("profile", "sync")
    assert result.code == 1
    assert "no config for host 'testhost'" in result.flat
    layout = layout_of(sandbox)
    assert not layout.rendered_profile.exists()
    assert not (layout.product_home / "Brewfile").exists()
    assert not (sandbox.home / ".zprofile").exists()


def test_a_host_without_a_profile_renders_no_host_section(sandbox, macsetup):
    (sandbox.config / "hosts" / "testhost" / "profile.zsh").unlink()
    result = macsetup("profile", "sync")
    assert result.code == 0
    text = layout_of(sandbox).rendered_profile.read_text()
    assert "host overrides" not in text


def write_toml(sandbox, tool: str, shared: str, host: str) -> None:
    """Write *shared* as the preset `base` of *tool* and a host table of *tool* that extends it."""
    (sandbox.config / "shared" / "macsetup.toml").write_text(
        f"[presets.{tool}.base]\n{shared}"
    )
    (sandbox.config / "hosts" / "testhost" / "macsetup.toml").write_text(
        f'[{tool}]\nextends = ["base"]\n{host}'
    )


def test_env_renders_shared_then_host_with_host_winning(sandbox, macsetup):
    write_toml(
        sandbox,
        "profile",
        'env = {A = "1", B = "shared"}\n',
        'env = {B = "host", HOME_DIR = "$HOME/x"}\n',
    )
    assert macsetup("profile", "sync").code == 0
    text = layout_of(sandbox).rendered_profile.read_text()
    assert 'export A="1"\n' in text
    assert 'export B="host"\n' in text
    assert 'export B="shared"' not in text
    assert 'export HOME_DIR="$HOME/x"\n' in text


def test_omz_plugins_render_one_line_shared_first(sandbox, macsetup):
    write_toml(
        sandbox,
        "omz",
        'plugins = ["git", "z"]\n',
        'plugins = ["docker"]\n',
    )
    assert macsetup("profile", "sync").code == 0
    text = layout_of(sandbox).rendered_profile.read_text()
    assert text.count("plugins=(") == 1
    assert "plugins=(git z docker)\n" in text


def test_toml_part_sits_between_header_and_shared_profile(sandbox, macsetup):
    write_host_config(sandbox, '[profile]\nenv = {A = "1"}\n[omz]\nplugins = ["git"]\n')
    assert macsetup("profile", "sync").code == 0
    text = layout_of(sandbox).rendered_profile.read_bytes()
    shared = (sandbox.config / "shared" / "profile.zsh").read_bytes()
    expected_mid = b'#################### macsetup.toml\nexport A="1"\nplugins=(git)\n'
    header_end = text.index(b"\n") + 1
    assert text[header_end:].startswith(expected_mid + shared)


def test_rendered_files_keep_mode_0644_over_a_0600_file(sandbox, macsetup):
    layout = layout_of(sandbox)
    layout.product_home.mkdir(parents=True, exist_ok=True)
    brewfile = layout.product_home / "Brewfile"
    for path in (layout.rendered_profile, brewfile):
        path.write_text("old")
        path.chmod(0o600)
    assert macsetup("profile", "sync").code == 0
    for path in (layout.rendered_profile, brewfile):
        assert os.stat(path).st_mode & 0o777 == 0o644


def test_the_brewfile_is_generated_from_the_merged_brew_tables(sandbox, macsetup):
    (sandbox.config / "hosts" / "testhost" / "Brewfile").unlink()
    write_toml(
        sandbox,
        "brew",
        'formulae = ["git"]\n',
        'taps = ["a/b"]\nformulae = ["jq"]\ncasks = ["iterm2"]\n',
    )
    assert macsetup("profile", "sync").code == 0
    expected = render_brewfile(
        Brew(taps=["a/b"], formulae=["git", "jq"], casks=["iterm2"])
    )
    assert (layout_of(sandbox).product_home / "Brewfile").read_text() == expected


def test_a_host_without_a_brew_table_gets_the_header_line_alone(sandbox, macsetup):
    assert macsetup("profile", "sync").code == 0
    text = (layout_of(sandbox).product_home / "Brewfile").read_text()
    assert text == render_brewfile(Brew())
    assert text.count("\n") == 1


def test_sets_zsh_theme_from_the_rendered_profile(sandbox, macsetup):
    with (sandbox.config / "hosts" / "testhost" / "profile.zsh").open("a") as handle:
        handle.write('export ZSH_THEME="x"\n')
    (sandbox.home / ".zshrc").write_text(
        'ZSH_THEME="robbyrussell"\nsource $ZSH/oh-my-zsh.sh\n'
    )
    assert macsetup("profile", "sync").code == 0
    lines = (sandbox.home / ".zshrc").read_text().splitlines()
    assert 'ZSH_THEME="x"' in lines
    assert 'ZSH_THEME="robbyrussell"' not in lines


def test_installs_theme_and_keybindings_from_assets(sandbox, macsetup):
    assert macsetup("profile", "sync").code == 0
    assert theme_path(sandbox).read_bytes() == assets.read_asset(
        "profiles", "shared", THEME
    )
    keys = sandbox.home / "Library" / "KeyBindings" / "DefaultKeyBinding.dict"
    assert keys.read_bytes() == assets.read_asset(
        "profiles", "shared", "DefaultKeyBinding.dict"
    )


def test_replaces_a_theme_symlink_without_writing_through_it(sandbox, macsetup):
    other = sandbox.root / "shell-install-theme"
    other.write_text("original")
    theme_path(sandbox).symlink_to(other)
    assert macsetup("profile", "sync").code == 0
    assert other.read_text() == "original"
    assert not theme_path(sandbox).is_symlink()
    assert theme_path(sandbox).is_file()


def test_backs_up_changed_files_once(sandbox, macsetup):
    assert macsetup("profile", "sync").code == 0
    assert macsetup("profile", "sync").code == 0
    first = snapshot(sandbox)
    assert backups(sandbox, ".zshrc")
    count = len(backups(sandbox, ".zshrc"))
    assert macsetup("profile", "sync").code == 0
    assert snapshot(sandbox) == first
    with (sandbox.home / ".zshrc").open("a") as handle:
        handle.write("# changed\n")
    assert macsetup("profile", "sync").code == 0
    assert len(backups(sandbox, ".zshrc")) == count + 1


TOML_HEAD = "#################### macsetup.toml\n"


def toml_part(sandbox) -> str:
    text = render_profile(layout_of(sandbox), "testhost").decode()
    header_end = text.index("\n") + 1
    shared = (sandbox.config / "shared" / "profile.zsh").read_text()
    return text[header_end : text.index(shared)]


def test_every_key_renders_in_order(sandbox):
    write_host_config(
        sandbox,
        '[brew]\nenv = {A = "b", S = "brew"}\n'
        '[profile]\nenv = {S = "profile"}\npath = ["$HOME/.local/bin", "/opt/x"]\n'
        'source = ["shared/extra.zsh"]\n'
        '[omz]\ntheme = "robby"\nplugins = ["git", "z"]\n',
    )
    assert toml_part(sandbox) == (
        TOML_HEAD
        + 'export A="b"\nexport S="profile"\n'
        + 'export ZSH_THEME="robby"\n'
        + "typeset -U path\npath=($HOME/.local/bin /opt/x $path)\n"
        + "plugins=(git z)\n"
        + f'source "{sandbox.config}/shared/extra.zsh"\n'
    )


def test_a_theme_alone_renders_one_export(sandbox):
    write_host_config(sandbox, '[omz]\ntheme = "robby"\n')
    assert toml_part(sandbox) == TOML_HEAD + 'export ZSH_THEME="robby"\n'


def test_a_path_alone_renders_the_typeset_and_path_lines(sandbox):
    write_host_config(sandbox, '[profile]\npath = ["$HOME/bin"]\n')
    assert toml_part(sandbox) == (
        TOML_HEAD + "typeset -U path\npath=($HOME/bin $path)\n"
    )


def test_a_host_without_tool_tables_renders_only_the_raw_files(sandbox):
    write_host_config(sandbox, "")
    assert (
        "macsetup.toml" not in render_profile(layout_of(sandbox), "testhost").decode()
    )
    assert toml_part(sandbox) == ""
