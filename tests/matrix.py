"""Run against disposable official PostgreSQL images. No host DB or ports."""
import json
import pathlib
import subprocess
import sys
import time

REPORT = pathlib.Path(__file__).resolve().parents[1] / "index-advisor.psql"


def run(*args, check=True):
    return subprocess.run(args, text=True, capture_output=True, check=check)


def test(major):
    if major not in {"13", "14", "15", "16", "17", "18"}:
        raise ValueError("Select a major from 13 through 18")
    cid = run("docker", "run", "-d", "--rm", "--network=none", "-e",
              "POSTGRES_HOST_AUTH_METHOD=trust", "postgres:" + major).stdout.strip()
    psql = ["docker", "exec", cid, "psql", "-X", "-qAt", "-d", "postgres",
            "-v", "ON_ERROR_STOP=1"]

    def sql(command, check=True):
        return run(*psql, "-U", "postgres", "-c", command, check=check)

    def report(role="observer", *variables):
        args = [s for item in variables for s in ("-v", item)]
        raw = run(*psql, "-U", role, "-v", "json=on", *args,
                  "-f", "/tmp/index-advisor.psql").stdout
        return json.loads(raw)["rows"]

    try:
        run("docker", "cp", str(REPORT), cid + ":/tmp/index-advisor.psql")
        for _ in range(90):
            if run("docker", "exec", cid, "pg_isready", "-h", "127.0.0.1",
                   "-U", "postgres", check=False).returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError("Database did not become ready")
        version = sql("SHOW server_version").stdout.strip()
        sql("CREATE ROLE limited LOGIN; CREATE ROLE observer LOGIN; GRANT pg_monitor TO observer")
        table = run(*psql, "-U", "observer", "-f", "/tmp/index-advisor.psql")
        assert table.returncode == 0
        bad = run(*psql, "-U", "observer", "-v", "json=invalid", "-f",
                  "/tmp/index-advisor.psql", check=False)
        assert bad.returncode == 3 and not bad.stdout
        assert report() == []
        sql("CREATE TABLE sample (k int PRIMARY KEY, v int, w int); "
            "CREATE INDEX a ON sample(v); CREATE INDEX b ON sample(v); "
            "CREATE INDEX c ON sample(v DESC); CREATE INDEX d ON sample(v) INCLUDE(w); "
            "CREATE INDEX e ON sample(v) WHERE v>0; CREATE UNIQUE INDEX f ON sample(w); "
            "INSERT INTO sample SELECT i,i,i FROM generate_series(1,1000) i")
        rows = report("limited")
        indexes = {r["index_name"]:r for r in rows}
        assert set(indexes) == {"a","b","c","d","e"}, rows
        assert indexes["a"]["same_layout_as"] == ["b"]
        assert indexes["b"]["same_layout_as"] == ["a"]
        assert all(indexes[i]["same_layout_as"] == [] for i in "cde")
        assert indexes["a"]["bytes"] > 0 and indexes["a"]["scans"] == 0
        sql("ALTER ROLE observer SET track_counts=off")
        assert all(r["usage"] == "unknown" for r in report())
        print("PASS", version, flush=True)
    finally:
        run("docker", "stop", "-t", "2", cid)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Python assertions must be enabled")
    for version in sys.argv[1:] or ["13", "14", "15", "16", "17", "18"]:
        try:
            test(version)
        except subprocess.CalledProcessError as error:
            print(error.stderr, file=sys.stderr)
            raise
