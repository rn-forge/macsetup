import os

from rn_forge.commons.findings import Severity
from rn_forge.tooling.install import Link, ToolHome

from rn_forge.macsetup.product import PRODUCT, remove_legacy_links


def test_the_product_names_both_its_command_and_its_home():
    assert PRODUCT.name == "macsetup"
    assert ToolHome(PRODUCT.name, "/rnf").product_dir.name == "macsetup"


def test_the_artifacts_are_the_command_and_its_completion():
    assert PRODUCT.artifacts() == (
        Link("bin/macsetup", "bin/macsetup"),
        Link("completions/_macsetup", "completions/_macsetup"),
    )


def test_the_one_check_reports_the_home(tmp_path):
    (check,) = PRODUCT.checks()
    (finding,) = check(ToolHome("macsetup", tmp_path))
    assert finding.code == "macsetup.home"
    assert finding.severity is Severity.INFO


def _link(path, target):
    path.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(target, path)


def test_an_upgrade_removes_the_links_the_rnfmac_command_left(tmp_path, monkeypatch):
    monkeypatch.setenv("RNF_HOME", str(tmp_path))
    _link(tmp_path / "bin/rnfmac", "../macsetup/current/bin/rnfmac")
    _link(tmp_path / "completions/_rnfmac", "../macsetup/current/completions/_rnfmac")

    PRODUCT.migrate("3.1.0", "3.2.0")

    assert not (tmp_path / "bin/rnfmac").is_symlink()
    assert not (tmp_path / "completions/_rnfmac").is_symlink()


def test_a_rnfmac_path_that_is_not_ours_is_left(tmp_path):
    _link(tmp_path / "bin/rnfmac", "/usr/local/bin/rnfmac")
    (tmp_path / "completions").mkdir()
    (tmp_path / "completions/_rnfmac").write_text("#compdef rnfmac\n")

    remove_legacy_links(ToolHome("macsetup", tmp_path))

    assert os.readlink(tmp_path / "bin/rnfmac") == "/usr/local/bin/rnfmac"
    assert (tmp_path / "completions/_rnfmac").is_file()
