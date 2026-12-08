"""The host configuration model, its pure merge and the file loader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from rn_forge.macsetup.domain.host_config import (
    HostConfig,
    HostConfigError,
    build_host_config,
)
from rn_forge.macsetup.domain.layout import Layout
from rn_forge.macsetup.services.host_config import host_config_paths, load_host_config

SHARED = "shared.toml"
HOST = "host.toml"


def build(shared: dict[str, Any], host: dict[str, Any]) -> HostConfig:
    return build_host_config(shared, host, shared_source=SHARED, host_source=HOST)


@pytest.fixture
def layout(tmp_path: Path) -> Layout:
    return Layout(tmp_path / "home", tmp_path / "rnf")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_empty_layers_build_an_empty_config() -> None:
    config = build({}, {})
    assert config == HostConfig()
    assert config.env == {}
    assert config.brew.formulae == []
    assert config.runtimes.enabled == []


def test_only_shared_and_only_host_load_alone() -> None:
    assert build({"env": {"A": "1"}}, {}).env == {"A": "1"}
    assert build({}, {"env": {"B": "2"}}).env == {"B": "2"}


def test_host_wins_env_scalar_and_both_keys_survive() -> None:
    config = build({"env": {"A": "s", "B": "s"}}, {"env": {"A": "h", "C": "h"}})
    assert config.env == {"A": "h", "B": "s", "C": "h"}


def test_lists_union_shared_first_without_duplicates() -> None:
    config = build(
        {
            "runtimes": {"python": {"versions": ["3.12", "3.13"]}},
            "profile": {"omz_plugins": ["git", "z"]},
            "brew": {"formulae": ["a", "b"]},
        },
        {
            "runtimes": {"python": {"versions": ["3.13", "3.14"]}},
            "profile": {"omz_plugins": ["z", "fzf"]},
            "brew": {"formulae": ["b", "c"]},
        },
    )
    assert config.runtimes.python.versions == ["3.12", "3.13", "3.14"]
    assert config.profile.omz_plugins == ["git", "z", "fzf"]
    assert config.brew.formulae == ["a", "b", "c"]


def test_brew_exclude_removes_shared_taps_formulae_and_casks() -> None:
    config = build(
        {
            "brew": {
                "taps": ["t1", "t2"],
                "formulae": ["f1", "f2"],
                "casks": ["c1", "c2"],
            }
        },
        {"brew": {"exclude": ["t1", "f2", "c1"], "formulae": ["f3"]}},
    )
    assert config.brew.taps == ["t2"]
    assert config.brew.formulae == ["f1", "f3"]
    assert config.brew.casks == ["c2"]
    assert config.brew.exclude == ["t1", "f2", "c1"]


def test_runtimes_enabled_from_host_is_kept() -> None:
    assert build(
        {}, {"runtimes": {"enabled": ["python", "node"]}}
    ).runtimes.enabled == [
        "python",
        "node",
    ]
    assert build({}, {}).runtimes.enabled == []


@pytest.mark.parametrize(
    ("shared", "host", "source", "key"),
    [
        ({"brew": {"formula": []}}, {}, SHARED, "brew.formula"),
        ({}, {"brew": {"formula": []}}, HOST, "brew.formula"),
        ({}, {"brew": {"formulae": "git"}}, HOST, "formulae"),
        ({"profile": {"omz_plugins": "git"}}, {}, SHARED, "omz_plugins"),
        ({"runtimes": {"enabled": ["python"]}}, {}, SHARED, "runtimes.enabled"),
        ({"brew": {"exclude": ["x"]}}, {}, SHARED, "brew.exclude"),
        ({}, {"runtimes": {"enabled": ["ruby"]}}, HOST, "runtimes.enabled"),
    ],
)
def test_errors_name_the_file_and_key(
    shared: dict[str, Any], host: dict[str, Any], source: str, key: str
) -> None:
    with pytest.raises(HostConfigError) as raised:
        build(shared, host)
    assert source in raised.value.message
    assert key in raised.value.message


def test_unknown_runtime_name_is_named() -> None:
    with pytest.raises(HostConfigError, match="ruby"):
        build({}, {"runtimes": {"enabled": ["ruby"]}})


def test_paths(layout: Layout) -> None:
    shared, host = host_config_paths(layout, "box")
    assert shared == layout.config_home / "shared" / "macsetup.toml"
    assert host == layout.config_home / "hosts" / "box" / "macsetup.toml"


def test_load_with_both_files_absent(layout: Layout) -> None:
    assert load_host_config(layout, "box") == HostConfig()


def test_load_merges_files(layout: Layout) -> None:
    shared, host = host_config_paths(layout, "box")
    write(shared, '[env]\nA = "s"\n[brew]\nformulae = ["a"]\ncasks = ["c"]\n')
    write(host, '[env]\nA = "h"\n[brew]\nformulae = ["b"]\nexclude = ["c"]\n')
    config = load_host_config(layout, "box")
    assert config.env == {"A": "h"}
    assert config.brew.formulae == ["a", "b"]
    assert config.brew.casks == []


def test_load_only_host(layout: Layout) -> None:
    _, host = host_config_paths(layout, "box")
    write(host, '[runtimes]\nenabled = ["java"]\n')
    assert load_host_config(layout, "box").runtimes.enabled == ["java"]


def test_load_malformed_toml_names_the_path(layout: Layout) -> None:
    shared, _ = host_config_paths(layout, "box")
    write(shared, "[brew\n")
    with pytest.raises(HostConfigError) as raised:
        load_host_config(layout, "box")
    assert str(shared) in raised.value.message


def test_load_unknown_key_in_host_names_the_path(layout: Layout) -> None:
    _, host = host_config_paths(layout, "box")
    write(host, "[brew]\nformula = []\n")
    with pytest.raises(HostConfigError) as raised:
        load_host_config(layout, "box")
    assert str(host) in raised.value.message
    assert "brew.formula" in raised.value.message
