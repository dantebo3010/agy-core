import hashlib
from pathlib import Path
import pytest
from agy_builder import embedded_manager as em


def _norm(text: str) -> str:
    return text.replace("\r\n", "\n")


@pytest.mark.parametrize(
    "rel_path,loader",
    em.STRICT_BLANK_TEMPLATE_FILES,
    ids=[p for p, _ in em.STRICT_BLANK_TEMPLATE_FILES],
)
def test_blank_template_strict_files_do_not_drift(rel_path: str, loader):
    tpl_root = em.locate_blank_template()
    if tpl_root is None:
        pytest.skip("Blank template workspace unavailable (CI-safe skip)")
    target = tpl_root / rel_path
    assert target.is_file(), f"Missing derived file in blank template: {rel_path}"
    expected = _norm(loader())
    actual = _norm(target.read_text(encoding="utf-8"))
    if actual != expected:
        h_exp = hashlib.sha256(expected.encode("utf-8")).hexdigest()[:8]
        h_act = hashlib.sha256(actual.encode("utf-8")).hexdigest()[:8]
        pytest.fail(f"Template drift in {rel_path}: source={h_exp} != blank={h_act}")


def test_sync_blank_template_dry_run_and_apply(tmp_path: Path):
    manifest = tmp_path / ".agents" / "template_manifest.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text('{"template_version": "1.0.0"}', encoding="utf-8")

    # 预先写入 1 个故意漂移的文件，其余缺失
    drifted = tmp_path / ".agents" / "skills" / "project-lifecycle" / "SKILL.md"
    drifted.parent.mkdir(parents=True, exist_ok=True)
    drifted.write_text("stale content", encoding="utf-8")

    preview = em.sync_blank_template(template_dir=tmp_path, dry_run=True)
    assert preview["success"] is True
    assert len(preview["updated"]) == len(em.STRICT_BLANK_TEMPLATE_FILES)
    assert drifted.read_text(encoding="utf-8") == "stale content"

    applied = em.sync_blank_template(template_dir=tmp_path, dry_run=False)
    assert applied["success"] is True
    assert len(applied["updated"]) == len(em.STRICT_BLANK_TEMPLATE_FILES)

    second = em.sync_blank_template(template_dir=tmp_path, dry_run=False)
    assert second["success"] is True
    assert second["updated"] == []
    assert len(second["unchanged"]) == len(em.STRICT_BLANK_TEMPLATE_FILES)


def test_thin_manage_stub_and_drift_audit(tmp_path: Path):
    hashes = em.compute_template_hashes()
    assert len(hashes) == len(em.STRICT_BLANK_TEMPLATE_FILES)
    assert "manage.py" in hashes

    # 1. 薄壳模式应零漂移，且快速探针静默
    thin_stub = em.get_thin_manage_py_content()
    assert em.THIN_MANAGE_MARKER in thin_stub
    assert len(thin_stub.splitlines()) <= 35
    (tmp_path / "manage.py").write_text(thin_stub, encoding="utf-8")
    res_thin = em.audit_project_drift(tmp_path)
    assert res_thin["manage_mode"] == "thin"
    assert "manage.py" in res_thin["synced"]
    assert em.check_manage_py_drift_fast(tmp_path) is None

    # 2. 旧版漂移 manage.py 应被审计与快速探针检出
    (tmp_path / "manage.py").write_text("# legacy drifted manage.py\n", encoding="utf-8")
    res_drift = em.audit_project_drift(tmp_path)
    assert res_drift["manage_mode"] == "drifted"
    assert "manage.py" in res_drift["drifted"]
    notice = em.check_manage_py_drift_fast(tmp_path)
    assert notice is not None and "模板漂移提醒" in notice

    # 3. 标准厚壳 manage.py 应判定为 synced_standalone 且探针静默
    (tmp_path / "manage.py").write_text(em.get_manage_py_content(), encoding="utf-8")
    res_std = em.audit_project_drift(tmp_path)
    assert res_std["manage_mode"] == "synced_standalone"
    assert em.check_manage_py_drift_fast(tmp_path) is None


def test_runtime_manage_delegate_help(tmp_path: Path, capsys):
    from agy_builder.runtime_manage import run_project_manager

    rc = run_project_manager(tmp_path, ["--help"])
    assert rc == 0
    captured = capsys.readouterr()
    assert "usage" in captured.out.lower() or "manage.py" in captured.out.lower()
