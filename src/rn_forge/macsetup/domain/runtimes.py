"""Pure logic for `macsetup system sync`: enabled runtime versions and Temurin builds."""

from __future__ import annotations

import re

from rn_forge.macsetup.domain.host_config import RUNTIMES, HostConfig

__all__ = ["enabled_versions", "resolve_temurin"]


def enabled_versions(config: HostConfig) -> dict[str, list[str]]:
    """Map each runtime the host enables (one with versions) to its versions.

    Args:
        config: The merged host configuration.

    Returns:
        Enabled runtimes in `RUNTIMES` order; a runtime without versions is not enabled and is absent, so every value
        is a non-empty list.
    """
    return {
        name: list(getattr(config.runtimes, name).versions)
        for name in RUNTIMES
        if getattr(config.runtimes, name).versions
    }


def resolve_temurin(spec: str, listing: str) -> str | None:
    """Resolve a java version spec to a Temurin identifier from `sdk list java` output.

    A spec ending `-tem` is an exact identifier and is returned as is. Otherwise
    it is matched as a major-version prefix against the identifier column (the
    last `|`-delimited field), which must end `-tem`.

    Args:
        spec: A major version (`21`) or an exact identifier.
        listing: The output of `sdk list java`.

    Returns:
        The first matching identifier, or None.
    """
    if spec.endswith("-tem"):
        return spec
    pattern = re.compile(f"^{re.escape(spec)}([.+]|-tem$)")
    for line in listing.splitlines():
        identifier = line.rsplit("|", 1)[-1].strip()
        if identifier.endswith("-tem") and pattern.match(identifier):
            return identifier
    return None
