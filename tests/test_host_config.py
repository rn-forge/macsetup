"""The host configuration model, its pure merge and the file loader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from rn_forge.macsetup.domain.host_config import (
    RUNTIMES,
    HostConfig,
    HostConfigError,
    Runtime,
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


def presets(**tools: dict[str, Any]) -> dict[str, Any]:
    return {"presets": tools}


def test_no_tables_leave_every_tool_off() -> None:
    config = build({}, {})
    assert config == HostConfig()
    for name in ("profile", "omz", "brew", "uv", "nvm", "sdkman"):
        assert getattr(config, name) is None
    assert config.enabled == []


def test_a_tool_left_out_takes_nothing_even_with_a_default_preset() -> None:
    shared = presets(
        brew={"default": {"formulae": ["a"]}}, uv={"default": {"default": "3.15"}}
    )
    config = build(shared, {"omz": {}})
    assert config.brew is None
    assert config.uv is None
    assert config.omz is not None


def test_extends_a_string_takes_that_preset_alone() -> None:
    shared = presets(brew={"default": {"formulae": ["d"]}, "dev": {"formulae": ["x"]}})
    config = build(shared, {"brew": {"extends": "dev", "formulae": ["h"]}})
    assert config.brew is not None
    assert config.brew.formulae == ["x", "h"]


def test_extends_a_list_merges_in_order_then_the_host() -> None:
    shared = presets(
        omz={
            "a": {"theme": "ta", "plugins": ["git", "x"]},
            "b": {"theme": "tb", "plugins": ["z", "x"]},
        },
        brew={
            "a": {"casks": ["a", "x"], "env": {"K": "a", "ONLY_A": "a"}},
            "b": {"casks": ["b", "x"], "env": {"K": "b", "H": "b"}},
            "unused": {"casks": ["nope"]},
        },
    )
    host = {
        "omz": {"extends": ["a", "b"], "plugins": ["h", "git"]},
        "brew": {"extends": ["a", "b"], "casks": ["h", "a"], "env": {"H": "h"}},
    }
    config = build(shared, host)
    assert config.omz is not None
    assert config.omz.plugins == ["git", "x", "z", "h"]
    assert config.omz.theme == "tb"
    assert config.brew is not None
    assert config.brew.casks == ["a", "x", "b", "h"]
    assert config.brew.env == {"K": "b", "ONLY_A": "a", "H": "h"}


def test_the_host_scalar_wins_over_every_preset() -> None:
    shared = presets(omz={"default": {"theme": "shared"}})
    config = build(shared, {"omz": {"theme": "host"}})
    assert config.omz is not None
    assert config.omz.theme == "host"


def test_extends_left_out_applies_the_default_preset() -> None:
    shared = presets(brew={"default": {"formulae": ["d"]}, "dev": {"formulae": ["x"]}})
    config = build(shared, {"brew": {"formulae": ["h"]}})
    assert config.brew is not None
    assert config.brew.formulae == ["d", "h"]


def test_extends_left_out_without_a_default_preset_takes_nothing() -> None:
    shared = presets(brew={"dev": {"formulae": ["x"]}})
    config = build(shared, {"brew": {"formulae": ["h"]}})
    assert config.brew is not None
    assert config.brew.formulae == ["h"]


def test_extends_empty_takes_nothing_even_with_a_default_preset() -> None:
    shared = presets(brew={"default": {"formulae": ["d"]}})
    config = build(shared, {"brew": {"extends": [], "formulae": ["h"]}})
    assert config.brew is not None
    assert config.brew.formulae == ["h"]


def test_exclude_removes_an_entry_from_every_list_of_the_tool() -> None:
    shared = presets(
        brew={"default": {"formulae": ["a", "dup"], "casks": ["dup", "c"]}},
        omz={"default": {"plugins": ["git", "dup"]}},
    )
    host = {
        "brew": {"exclude": ["dup"], "taps": ["dup", "t"]},
        "omz": {"exclude": ["git"]},
    }
    config = build(shared, host)
    assert config.brew is not None
    assert config.brew.formulae == ["a"]
    assert config.brew.casks == ["c"]
    assert config.brew.taps == ["t"]
    assert config.omz is not None
    assert config.omz.plugins == ["dup"]


def test_enabled_false_turns_the_tool_off_even_with_presets() -> None:
    shared = presets(brew={"default": {"formulae": ["d"]}})
    config = build(shared, {"brew": {"enabled": False}, "omz": {"enabled": True}})
    assert config.brew is None
    assert config.omz is not None


@pytest.mark.parametrize(
    ("default", "versions", "installed"),
    [
        ("3.15", ["3.14", "3.13"], ["3.15", "3.14", "3.13"]),
        ("3.14", ["3.13", "3.14"], ["3.14", "3.13"]),
        (None, ["3.14", "3.13"], ["3.14", "3.13"]),
        ("3.15", [], ["3.15"]),
    ],
)
def test_runtime_installed_puts_the_default_first(
    default: str | None, versions: list[str], installed: list[str]
) -> None:
    assert Runtime(versions=versions, default=default).installed == installed


def test_a_bare_runtime_table_takes_the_default_preset() -> None:
    config = build(presets(uv={"default": {"default": "3.15"}}), {"uv": {}})
    assert config.uv is not None
    assert config.uv.installed == ["3.15"]
    assert config.enabled == ["python"]


def test_a_runtime_with_neither_default_nor_versions_is_an_error() -> None:
    with pytest.raises(HostConfigError) as raised:
        build({}, {"nvm": {}})
    assert HOST in raised.value.message
    assert "nvm" in raised.value.message


def test_runtimes_map_and_enabled_follow_that_order() -> None:
    assert RUNTIMES == {"python": "uv", "node": "nvm", "java": "sdkman"}
    host = {"sdkman": {"versions": ["21"]}, "uv": {"default": "3.15"}}
    config = build({}, host)
    assert config.enabled == ["python", "java"]
    assert config.runtime("java") == config.sdkman
    assert config.runtime("node") is None


@pytest.mark.parametrize(
    ("shared", "host", "source", "needle"),
    [
        ({"brew": {}}, {}, SHARED, "brew"),
        ({"presets": []}, {}, SHARED, "presets"),
        ({"presets": {"brew": []}}, {}, SHARED, "brew"),
        ({"presets": {"brew": {"a": []}}}, {}, SHARED, "a"),
        ({"presets": {"bogus": {"a": {}}}}, {}, SHARED, "bogus"),
        ({"presets": {"brew": {"a": {"enabled": True}}}}, {}, SHARED, "enabled"),
        ({"presets": {"brew": {"a": {"extends": "b"}}}}, {}, SHARED, "extends"),
        ({"presets": {"brew": {"a": {"exclude": ["x"]}}}}, {}, SHARED, "exclude"),
        ({"presets": {"brew": {"a": {"formula": []}}}}, {}, SHARED, "formula"),
        ({"presets": {"brew": {"a": {"formulae": "git"}}}}, {}, SHARED, "formulae"),
        ({}, {"presets": {"brew": {"a": {}}}}, HOST, "presets"),
        ({}, {"bogus": {}}, HOST, "bogus"),
        ({}, {"brew": {"formula": []}}, HOST, "formula"),
        ({}, {"brew": {"formulae": "git"}}, HOST, "formulae"),
        ({}, {"brew": []}, HOST, "brew"),
        ({}, {"brew": {"extends": "missing"}}, HOST, "missing"),
        ({}, {"brew": {"extends": ["missing"]}}, HOST, "missing"),
        ({}, {"brew": {"extends": 3}}, HOST, "extends"),
        ({}, {"brew": {"exclude": "git"}}, HOST, "exclude"),
        ({}, {"brew": {"enabled": "no"}}, HOST, "enabled"),
    ],
)
def test_errors_name_the_file_and_key(
    shared: dict[str, Any], host: dict[str, Any], source: str, needle: str
) -> None:
    with pytest.raises(HostConfigError) as raised:
        build(shared, host)
    assert source in raised.value.message
    assert needle in raised.value.message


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
        '[presets.brew.default]\nformulae = ["a"]\ncasks = ["c"]\n'
        '[presets.brew.default.env]\nA = "s"\n',
    )
    write(host, '[brew]\nformulae = ["b"]\n[brew.env]\nA = "h"\n')
    config = load_host_config(layout, "box")
    assert config.brew is not None
    assert config.brew.env == {"A": "h"}
    assert config.brew.formulae == ["a", "b"]
    assert config.brew.casks == ["c"]


def test_load_only_host(layout: Layout) -> None:
    _, host = host_config_paths(layout, "box")
    write(host, '[sdkman]\nversions = ["21"]\n')
    assert load_host_config(layout, "box").enabled == ["java"]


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
    assert "formula" in raised.value.message
