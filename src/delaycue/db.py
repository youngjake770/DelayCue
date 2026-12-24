from sqlalchemy import create_engine, text, URL
from alembic.runtime.migration import MigrationContext
from hashlib import sha256
from . import ROOT, require_synthetic
import os
from pathlib import Path
import stat

require_synthetic("fixture")
RUNNER_ROOT = "/run/delaycue-test"
TEST_SOCKET = RUNNER_ROOT + "/source"
RECOVERY_SOCKET = RUNNER_ROOT + "/restore"
NATIVE_SOCKET = str(ROOT/"build/local")
SOCKET = os.getenv("DELAYCUE_SOCKET", NATIVE_SOCKET)
if SOCKET not in ("/var/run/postgresql", NATIVE_SOCKET, TEST_SOCKET):
    raise PermissionError("Private local database required")


def private_directory(path: Path):
    details = path.lstat()
    if (not stat.S_ISDIR(details.st_mode) or path.resolve(strict=True) != path
            or details.st_uid != os.getuid() or stat.S_IMODE(details.st_mode) != 0o700):
        raise PermissionError("Expected private runner directory")


def connect(role, socket=SOCKET):
    if socket != SOCKET and not (SOCKET == TEST_SOCKET and socket == RECOVERY_SOCKET):
        raise PermissionError("Socket is outside the current profile")
    if SOCKET == TEST_SOCKET:
        base = Path(RUNNER_ROOT)
        if not base.is_mount():
            raise PermissionError("Missing isolated database filesystem")
        private_directory(base)
        private_directory(Path(socket))
    return create_engine(URL.create("postgresql+psycopg",username=role,database="postgres",query={"host":socket}),pool_pre_ping=True,pool_size=4,max_overflow=6)
engine=connect('dc_runtime')
worker=connect('dc_worker')

def sql(c,statement,**params):
    return c.execute(text(statement),params)

def bootstrap(socket=SOCKET):
    require_synthetic("fixture")
    admin=connect('postgres',socket)
    with admin.begin() as c:
        sql(c,"select pg_advisory_xact_lock(412001)")
        c.exec_driver_sql("create table if not exists revisions(name text primary key, digest text not null)")
        mc=MigrationContext.configure(c,opts={"version_table":"alembic_version"})
        mc._ensure_version_table()
        for path in sorted((ROOT/"migrations").glob("*.sql")):
            digest=sha256(path.read_bytes()).hexdigest()
            seen=sql(c,"select digest from revisions where name=:n",n=path.name).scalar()
            if seen and seen!=digest: raise RuntimeError("Migration drift")
            if not seen:
                c.connection.driver_connection.execute(path.read_text(),prepare=False)
                sql(c,"insert into revisions values (:n,:h)",n=path.name,h=digest)
                sql(c,"delete from alembic_version")
                sql(c,"insert into alembic_version values (:v)",v=path.stem)
        if (ROOT/"migrations"/"003.sql").exists():
            from .domain import seed
            seed(c)
    admin.dispose()
