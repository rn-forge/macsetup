"""`macsetup brew diff`: drift between installed Homebrew packages and the generated Brewfile."""

from __future__ import annotations

import tempfile
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, cast

from rn_forge.commons import CommandResult, CommandRunner
from rn_forge.commons.exceptions import AppException
from rn_forge.commons.fs.documents import ConfigFormat, DocumentUtils
from rn_forge.commons.fs.paths import PathUtils

from rn_forge.macsetup.domain.brewfile import (
    host_lists,
    installed_packages,
    render_brewfile,
)
from rn_forge.macsetup.domain.host_config import (
    Brew,
    HostConfigError,
    build_host_config,
)
from rn_forge.macsetup.domain.layout import Layout
from rn_forge.macsetup.domain.report import Report, Status
from rn_forge.macsetup.services.host_config import host_config_paths, load_host_config

__all__ = [
    "UNMANAGED",
    "BrewEdit",
    "brew_diff",
    "brew_disabled",
    "generate_brewfile",
    "plan_host_brew",
    "write_host_brew",
]

PACKAGES = "packages"
_KEYS = ("taps", "formulae", "casks")
_CLEANUP_TAIL = "Would `brew cleanup`:"
UNMANAGED = "brew is not managed on this host (no [brew] table)"


def generate_brewfile(layout: Layout, host: str) -> Path:
    """Write the Brewfile generated from the merged `[brew]` tables into the product home.

    Returns:
        The path of the generated Brewfile.

    Raises:
        HostConfigError: A `macsetup.toml` is invalid.
    """
    config = load_host_config(layout, host)
    layout.product_home.mkdir(parents=True, exist_ok=True)
    PathUtils.atomic_write(
        render_brewfile(config.brew or Brew()), layout.brewfile, mode=0o644
    )
    return layout.brewfile


def _extras(cleanup: CommandResult) -> str:
    """The `brew bundle cleanup` listing, up to the line that starts the `brew cleanup` preview."""
    kept: list[str] = []
    for line in cleanup.stdout.splitlines():
        if line == _CLEANUP_TAIL:
            break
        kept.append(line)
    return "\n".join(kept).strip("\n")


def brew_diff(
    layout: Layout,
    host: str,
    runner: CommandRunner,
    *,
    show_output: Callable[[CommandResult], None] | None = None,
) -> Report:
    """Report drift between installed packages and the Brewfile generated from config.

    An invalid `macsetup.toml` is one error finding, and `brew` is not run. A host
    without a `[brew]` table (or with `enabled = false`) is one OK finding,
    `brew-unmanaged`, and `brew` is not run either.

    Args:
        layout: Where the config checkout is.
        host: The host name, which selects the `macsetup.toml` files.
        runner: Runs `brew`.
        show_output: Called with the result of `brew bundle check`, so a human
            report can show brew's own detail. Left out for JSON and for the
            combined doctor report.
    """
    report = Report("brew")
    try:
        brewfile = str(generate_brewfile(layout, host))
        managed = load_host_config(layout, host).brew is not None
    except HostConfigError as error:
        report.add(Status.ERROR, PACKAGES, "host-config", error.message)
        return report
    if not managed:
        report.add(Status.OK, PACKAGES, "brew-unmanaged", UNMANAGED)
        return report
    check = runner.run(["brew", "bundle", "check", f"--file={brewfile}", "--verbose"])
    if show_output is not None:
        show_output(check)
    missing = not check.ok

    extras = _extras(runner.run(["brew", "bundle", "cleanup", f"--file={brewfile}"]))
    if extras:
        report.add(
            Status.DRIFT,
            PACKAGES,
            "brewfile-extra",
            f"installed but not in Brewfile:\n{extras}",
        )
    if not missing and not extras:
        report.add(
            Status.OK,
            PACKAGES,
            "brewfile",
            "no drift — installed packages match the Brewfile",
        )
    elif missing:
        report.add(
            Status.DRIFT,
            PACKAGES,
            "brewfile-missing",
            "packages from the Brewfile are missing — run 'macsetup brew sync'",
        )
    return report


@dataclass(frozen=True)
class BrewEdit:
    """A planned change to the host's `macsetup.toml`: its path and its text before and after."""

    path: Path
    before: str
    after: str


def _host_path(layout: Layout, host: str) -> Path:
    hosts = (layout.config_home / "hosts").resolve()
    path = (hosts / host / "macsetup.toml").resolve()
    if not path.is_relative_to(hosts) or path.parent == hosts:
        raise AppException("invalid host name {!r}", host)
    return path


def _lists(table: Any) -> dict[str, list[str]]:
    """The `taps`, `formulae` and `casks` lists of a `[brew]` table, as plain lists."""
    if not isinstance(table, Mapping):
        return {}
    brew = cast("Mapping[str, Any]", table)
    return {
        key: [str(name) for name in brew[key]]
        for key in _KEYS
        if isinstance(brew.get(key), list)
    }


def _edit_document(doc: Any, wanted: Mapping[str, list[str]]) -> None:
    """Change the `[brew]` lists of a round-trip *doc* in place to *wanted*."""
    for key in _KEYS:
        names = wanted[key]
        table = doc.get("brew")
        array = table.get(key) if table is not None else None
        if array is None:
            if not names:
                continue
            if table is None:
                doc["brew"] = {}
                table = doc["brew"]
            table[key] = []
            array = table[key]
        for index in range(len(array) - 1, -1, -1):
            if array[index] not in names:
                del array[index]
        present = set(array)
        array.extend(name for name in names if name not in present)


def plan_host_brew(layout: Layout, host: str, runner: CommandRunner) -> BrewEdit:
    """Plan the edit of the host's `macsetup.toml` `[brew]` lists to match the installed packages.

    Comments and key order on kept entries survive. Entries in the presets the
    host's `[brew]` extends, and the names in its `exclude`, are never added to
    the host. `[brew]` is created only when some package is left to add. Nothing
    is written.

    Raises:
        AppException: The checkout is missing, the host name is invalid, or a
            `brew` command failed.
        HostConfigError: A `macsetup.toml` is invalid.
    """
    config = layout.config_home
    if not runner.run(
        ["git", "-C", str(config), "rev-parse", "--is-inside-work-tree"]
    ).ok:
        raise AppException("macsetup config checkout is missing at {}", config)
    path = _host_path(layout, host)
    load_host_config(layout, host)
    with tempfile.TemporaryDirectory() as scratch:
        target = Path(scratch) / "Brewfile"
        dump = runner.run(
            [
                "brew",
                "bundle",
                "dump",
                f"--file={target}",
                "--force",
                "--no-vscode",
                "--no-uv",
                "--no-npm",
            ]
        )
        if not dump.ok:
            raise AppException("brew bundle dump failed: {}", dump.stderr.strip())
        listed = runner.run(["brew", "list", "--formula", "--installed-on-request"])
        if not listed.ok:
            raise AppException("brew list failed: {}", listed.stderr.strip())
        text = target.read_text(encoding="utf-8") if target.is_file() else ""
    installed = installed_packages(text, set(listed.stdout.splitlines()))
    shared_path, _ = host_config_paths(layout, host)
    shared = DocumentUtils.read(shared_path, missing_ok=True)

    def presets_of(table: Any) -> tuple[dict[str, list[str]], list[str]]:
        picked: dict[str, Any] = {}
        if isinstance(table, Mapping):
            brew = cast("Mapping[str, Any]", table)
            for key in ("extends", "exclude"):
                if key in brew:
                    value = brew[key]
                    picked[key] = value if isinstance(value, str) else list(value)
        config = build_host_config(
            shared,
            {"brew": picked},
            shared_source=str(shared_path),
            host_source=str(path),
        )
        lists = _lists(asdict(config.brew)) if config.brew else {}
        return lists, list(picked.get("exclude", []))

    if path.is_file():
        before = path.read_text(encoding="utf-8")
        doc: Any = DocumentUtils.read_document(path)
        presets, excluded = presets_of(doc.get("brew"))
        wanted = host_lists(installed, presets, _lists(doc.get("brew")), excluded)
        _edit_document(doc, wanted)
        DocumentUtils.multiline_arrays(doc, "brew.taps", "brew.formulae", "brew.casks")
        return BrewEdit(path, before, DocumentUtils.serialize_document(path, doc))
    wanted = host_lists(installed, presets_of(None)[0], {})
    lists = {key: names for key, names in wanted.items() if names}
    if not lists:
        return BrewEdit(path, "", "")
    after = DocumentUtils.dumps(
        {"brew": lists}, ConfigFormat.TOML, multiline_arrays=True
    )
    return BrewEdit(path, "", after)


def brew_disabled(layout: Layout, host: str) -> bool:
    """Whether the host's `macsetup.toml` has `[brew]` with `enabled = false`."""
    path = _host_path(layout, host)
    if not path.is_file():
        return False
    table: Any = DocumentUtils.read(path).get("brew")
    return isinstance(table, Mapping) and table.get("enabled") is False  # pyright: ignore[reportUnknownMemberType]


def write_host_brew(edit: BrewEdit) -> None:
    """Write the planned *edit*; nothing is written when it changes nothing."""
    if edit.before != edit.after:
        PathUtils.atomic_write(edit.after, edit.path)
