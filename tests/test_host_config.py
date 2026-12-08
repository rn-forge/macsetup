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


def presets(**named: dict[str, Any]) -> dict[str, Any]:
    return {"presets": named}


def test_host_takes_nothing_from_shared_without_include() -> None:
    shared = presets(base={"brew": {"formulae": ["a"]}, "env": {"A": "1"}})
    assert build(shared, {}) == HostConfig()


def test_included_presets_merge_in_order_then_host() -> None:
    shared = presets(
        a={
            "runtimes": {"python": {"versions": ["3.12", "3.13"]}},
            "brew": {"formulae": ["a", "x"]},
            "env": {"K": "a", "ONLY_A": "a"},
        },
        b={
            "runtimes": {"python": {"versions": ["3.13", "3.14"]}},
            "brew": {"formulae": ["b", "x"]},
            "env": {"K": "b", "H": "b"},
        },
        unused={"brew": {"formulae": ["nope"]}},
    )
    host = {
        "include": ["a", "b"],
        "brew": {"formulae": ["h", "a"]},
        "env": {"H": "h"},
    }
    config = build(shared, host)
    assert config.brew.formulae == ["a", "x", "b", "h"]
    assert config.env == {"K": "b", "ONLY_A": "a", "H": "h"}
    assert config.runtimes.python.versions == ["3.12", "3.13", "3.14"]
    assert config.runtimes.python.versions[0] == "3.12"


def test_host_alone_loads() -> None:
    assert build({}, {"env": {"B": "2"}}).env == {"B": "2"}


def test_unknown_preset_is_named() -> None:
    with pytest.raises(HostConfigError) as raised:
        build(presets(a={}), {"include": ["a", "missing"]})
    assert HOST in raised.value.message
    assert "missing" in raised.value.message


def test_shared_outside_presets_is_an_error() -> None:
    with pytest.raises(HostConfigError) as raised:
        build({"brew": {"formulae": ["a"]}}, {})
    assert SHARED in raised.value.message
    assert "brew" in raised.value.message


def test_presets_in_host_and_include_in_preset_are_errors() -> None:
    with pytest.raises(HostConfigError) as raised:
        build({}, {"presets": {"a": {}}})
    assert HOST in raised.value.message
    assert "presets" in raised.value.message
    with pytest.raises(HostConfigError) as raised:
        build(presets(a={"include": ["b"]}), {})
    assert SHARED in raised.value.message
    assert "a" in raised.value.message
    assert "include" in raised.value.message


def test_include_must_be_a_list_of_strings() -> None:
    with pytest.raises(HostConfigError, match="include"):
        build({}, {"include": "a"})


def test_runtimes_enabled_and_brew_exclude_are_unknown_keys() -> None:
    with pytest.raises(HostConfigError, match="runtimes.enabled"):
        build({}, {"runtimes": {"enabled": ["python"]}})
    with pytest.raises(HostConfigError, match="brew.exclude"):
        build(presets(a={"brew": {"exclude": ["x"]}}), {"include": ["a"]})


def test_enabled_is_the_runtimes_with_versions() -> None:
    assert build({}, {}).runtimes.enabled == []
    shared = presets(j={"runtimes": {"java": {"versions": ["21"]}}})
    config = build(
        shared, {"include": ["j"], "runtimes": {"python": {"versions": ["3.13"]}}}
    )
    assert config.runtimes.enabled == ["python", "java"]
    assert build(shared, {}).runtimes.enabled == []


@pytest.mark.parametrize(
    ("shared", "host", "source", "key"),
    [
        (presets(a={"brew": {"formula": []}}), {}, SHARED, "brew.formula"),
        ({}, {"brew": {"formula": []}}, HOST, "brew.formula"),
        ({}, {"brew": {"formulae": "git"}}, HOST, "formulae"),
        (presets(a={"profile": {"omz_plugins": "git"}}), {}, SHARED, "omz_plugins"),
    ],
)
def test_errors_name_the_file_and_key(
    shared: dict[str, Any], host: dict[str, Any], source: str, key: str
) -> None:
    with pytest.raises(HostConfigError) as raised:
        build(shared, host)
    assert source in raised.value.message
    assert key in raised.value.message


def test_paths(layout: Layout) -> None:
    shared, host = host_config_paths(layout, "box")
    assert shared == layout.config_home / "shared" / "macsetup.toml"
    assert host == layout.config_home / "hosts" / "box" / "macsetup.toml"


def test_load_with_both_files_absent(layout: Layout) -> None:
    assert load_host_config(layout, "box") == HostConfig()


def test_load_merges_files(layout: Layout) -> None:
    shared, host = host_config_paths(layout, "box")
    write(
        shared,
        '[presets.p.env]\nA = "s"\n[presets.p.brew]\nformulae = ["a"]\ncasks = ["c"]\n',
    )
    write(host, 'include = ["p"]\n[env]\nA = "h"\n[brew]\nformulae = ["b"]\n')
    config = load_host_config(layout, "box")
    assert config.env == {"A": "h"}
    assert config.brew.formulae == ["a", "b"]
    assert config.brew.casks == ["c"]


def test_load_only_host(layout: Layout) -> None:
    _, host = host_config_paths(layout, "box")
    write(host, '[runtimes.java]\nversions = ["21"]\n')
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
