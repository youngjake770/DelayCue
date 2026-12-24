"""Refusal and binding checks for the security maintenance rerun."""
from pathlib import Path
import stat

import pytest


@pytest.mark.suite("environment-boundary")
def test_private_socket_root(tmp_path):
    from delaycue import db
    base = Path(db.RUNNER_ROOT)
    assert base.is_mount() and base.resolve(strict=True)==base
    assert db.SOCKET==db.TEST_SOCKET==str(base/"source")
    assert db.RECOVERY_SOCKET==str(base/"restore")
    for path in (base,Path(db.SOCKET)):
        assert stat.S_IMODE(path.stat().st_mode)==0o700
        db.private_directory(path)
    with pytest.raises(PermissionError):
        db.connect("dc_runtime","/tmp/dc-test")
    with pytest.raises(PermissionError):
        db.connect("dc_runtime","/tmp/dc-recovery")
    with pytest.raises(PermissionError):
        db.connect("dc_runtime","/run/delaycue-test/other")
    shared = tmp_path/"shared"
    shared.mkdir()
    shared.chmod(0o755)
    with pytest.raises(PermissionError):
        db.private_directory(shared)
    link = tmp_path/"alias"
    link.symlink_to(db.TEST_SOCKET, target_is_directory=True)
    with pytest.raises(PermissionError):
        db.private_directory(link)
