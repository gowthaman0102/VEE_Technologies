"""Create a disposable loopback PostgreSQL cluster, migrate, back up and restore fixture data."""
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parent
BACKEND = OUT.parents[1] / "backend"
BIN = Path(os.environ.get("PG_BINDIR", r"C:\Program Files\PostgreSQL\18\bin"))
env = os.environ.copy()
env.update(APP_ENV="test", PGUSER="release_audit", PGHOST="127.0.0.1", PGPASSWORD=secrets.token_urlsafe(32))
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = str(sock.getsockname()[1])
env["PGPORT"] = port
env["DATABASE_URL"] = "postgresql+asyncpg://release_audit:" + env["PGPASSWORD"] + "@127.0.0.1:" + port + "/fixture"

def run(args):
    with tempfile.TemporaryFile() as log:
        result = subprocess.run(list(map(str,args)), cwd=BACKEND, env=env, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT, timeout=180)
        log.seek(0)
        output = log.read().decode("utf8", errors="replace")
    if result.returncode:
        raise RuntimeError(output.replace(env["PGPASSWORD"], "[redacted]")[-1600:])
    return output.strip()

def sql(db, query):
    return run([BIN/"psql","-XAt","-v","ON_ERROR_STOP=1","-d",db,"-c",query])

with tempfile.TemporaryDirectory(prefix="nova-pg-final-") as directory:
    folder = Path(directory)
    password = folder/"bootstrap"
    password.write_text(env["PGPASSWORD"],encoding="ascii")
    cluster = folder/"cluster"
    run([BIN/"initdb","-D",cluster,"-U",env["PGUSER"],"--auth=scram-sha-256","--encoding=UTF8","--locale=C","--pwfile",password])
    password.unlink()
    run([BIN/"pg_ctl","-D",cluster,"-l",folder/"postgres.log","-o",f"-h 127.0.0.1 -p {port}","-w","start"])
    try:
        for db in ["fixture","restored"]:
            run([BIN/"createdb",db])
            sql(db,"CREATE EXTENSION IF NOT EXISTS vector")
        migrate = [sys.executable,"-m","alembic"]
        run([*migrate,"upgrade","head"])
        head = sql("fixture","select version_num from alembic_version")
        sql("fixture","insert into clients(name) values ('Audit A'),('Audit B'); insert into companies(name,client_id) values ('Company A',1),('Company B',2);")
        run([sys.executable, OUT/"check_report_grants.py"])
        run([sys.executable, OUT/"check_schedules.py"])
        query = "select company_id, file_format, octet_length(content),md5(content) from generated_reports order by company_id,file_format"
        before = sql("fixture",query)
        run([BIN/"pg_dump","-Fc","-f",folder/"fixture.dump","fixture"])
        run([BIN/"pg_restore","--exit-on-error","--no-owner","-d","restored",folder/"fixture.dump"])
        assert sql("restored",query) == before
        assert sql("restored","select count(*) from companies") == "2"
        env["DATABASE_URL"] = env["DATABASE_URL"].removesuffix("/fixture") + "/restored"
        run([*migrate,"downgrade","-1"])
        previous = sql("restored","select version_num from alembic_version")
        run([*migrate,"upgrade","head"])
        assert previous != head and sql("restored","select version_num from alembic_version") == head
        assert sql("restored",query) == before
        (OUT/"postgres-rehearsal.json").write_text(json.dumps({"head":head,"previous":previous,"restoredCompanies":2,"verifiedBlobFormats":["pdf","xlsx","csv"],"reportAuthorization":"PASS","restore":"PASS","oneRevisionRollback":"PASS"},indent=2))
    finally:
        run([BIN/"pg_ctl","-D",cluster,"-m","fast","-w","stop"])
