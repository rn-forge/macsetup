"""Version-list merging and Temurin identifier resolution."""

from __future__ import annotations

from rn_forge.macsetup.domain.host_config import HostConfig
from rn_forge.macsetup.domain.runtimes import enabled_versions, resolve_temurin

LISTING = """\
 Vendor        | Use | Version      | Dist    | Status     | Identifier
--------------------------------------------------------------------------
 Temurin       |     | 211.0.1      | tem     |            | 211.0.1-tem
               |     | 21.0.5       | tem     |            | 21.0.5-tem
               |     | 17.0.13      | tem     |            | 17.0.13-tem
 Zulu          |     | 21.0.5       | zulu    |            | 21.0.5-zulu
 Zulu          |     | 11.0.25      | zulu    |            | 11.0.25-zulu
"""


def test_nothing_enabled_is_empty() -> None:
    assert enabled_versions(HostConfig()) == {}


def test_enabled_runtimes_come_in_runtimes_order() -> None:
    config = HostConfig.from_dict(
        {
            "runtimes": {
                "java": {"versions": ["21"]},
                "python": {"versions": ["3.13"]},
                "node": {"versions": []},
            }
        }
    )
    result = enabled_versions(config)
    assert list(result) == ["python", "java"]
    assert result == {"python": ["3.13"], "java": ["21"]}


def test_resolve_takes_an_exact_tem_identifier_as_is() -> None:
    assert resolve_temurin("21.0.5-tem", "") == "21.0.5-tem"


def test_resolve_matches_the_major_version_on_the_identifier_column() -> None:
    assert resolve_temurin("21", LISTING) == "21.0.5-tem"
    assert resolve_temurin("17", LISTING) == "17.0.13-tem"


def test_resolve_returns_none_without_a_match() -> None:
    assert resolve_temurin("11", LISTING) is None
    assert resolve_temurin("8", LISTING) is None
