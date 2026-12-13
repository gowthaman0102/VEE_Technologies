"""Snapshot a loopback installation and restore into a separate private cluster."""

import os, sys, subprocess, tempfile, secrets, socket
from pathlib import Path
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import settings

url = make_url(settings.database_url)
assert url.host in ("localhost", "127.0.0.1")
BIN = Path(os.getenv("PG_BINDIR", r"C:\Program Files\PostgreSQL\18\bin"))
env = dict(
    os.environ,
    PGHOST=url.host,
    PGPORT=str(url.port or 5432),
    PGUSER=url.username,
    PGPASSWORD=url.password or "",
)


def run(command, *args):
    with tempfile.TemporaryFile() as log:
        p = subprocess.run(
            [str(BIN / command), *map(str, args)],
            env=env,
            stdout=log,
            stderr=log,
            stdin=subprocess.DEVNULL,
            timeout=120,
        )
        log.seek(0)
        p.stdout = p.stderr = log.read()
    if p.returncode:
        raise RuntimeError(
            command
            + " failed "
            + p.stderr.decode(errors="replace")[:350].replace(
                env["PGPASSWORD"] or "NO_SECRET", "[hidden]"
            )
        )
    return p.stdout.decode().strip()


folder = Path(tempfile.mkdtemp(prefix="nova-review-"))
print(folder, flush=True)
dump = folder / "copy.dump"
run("pg_dump", "-Fc", "-f", dump, url.database)
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
env.update(PGHOST="127.0.0.1", PGPORT=str(port), PGUSER="review", PGPASSWORD=secrets.token_hex(24))
pw = folder / "pw"
pw.write_text(env["PGPASSWORD"])
run(
    "initdb",
    "-D",
    folder / "pg",
    "-U",
    "review",
    "--auth=scram-sha-256",
    "--locale=C",
    "--encoding=UTF8",
    "--pwfile",
    pw,
)
pw.unlink()
run(
    "pg_ctl",
    "-D",
    folder / "pg",
    "-l",
    folder / "server.log",
    "-o",
    f"-h 127.0.0.1 -p {port}",
    "-w",
    "start",
)
try:
    run("createdb", "review")
    run("pg_restore", "-x", "-O", "--exit-on-error", "-d", "review", dump)
    print(run("psql", "-XAt", "-d", "review", "-c", "select count(*),count(embedding) from articles"))
    env.update(
        DATABASE_URL=f"postgresql+asyncpg://review:{env['PGPASSWORD']}@127.0.0.1:{port}/review",
        APP_ENV="test",
        OIDC_ISSUER="",
        REPORT_EMAIL_SMTP_HOST="",
        HF_HUB_OFFLINE="1",
    )
    for action in sys.argv[1:]:
        args = (
            ["-m", "alembic", *action.split()]
            if not action.endswith(".py")
            else [str(Path(__file__).with_name(action))]
        )
        subprocess.run([sys.executable, *args], cwd=ROOT / "backend", env=env, check=True)
finally:
    run("pg_ctl", "-D", folder / "pg", "-m", "fast", "-w", "stop")
    import shutil

    shutil.rmtree(folder / "pg")
    if not os.getenv("NOVA_KEEP_BACKUP"):
        dump.unlink()
