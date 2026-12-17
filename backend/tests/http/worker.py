"""Test-only Uvicorn entry point. One release is the only write in fault mode."""

import os
import socket
import sys

import uvicorn

from app.database.session import engine
from app.main import app

fd, fault = sys.argv[1:]
if fault in {"before", "after"}:
    commit = engine.dialect.do_commit

    def crash_at_commit(connection):
        # Ensure this is the outer release commit, after outcome finalization.
        with connection.cursor() as cursor:
            cursor.execute("""select count(*) from idempotency_records
                where operation_scope='dispensings/release' and operation_status='SUCCEEDED'
                and xmin = pg_current_xact_id()::xid""")
            if cursor.fetchone()[0] != 1:
                os._exit(90)
        if fault == "before":
            os._exit(91)
        commit(connection)
        os._exit(92)

    engine.dialect.do_commit = crash_at_commit

server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
server.run(sockets=[socket.socket(fileno=int(fd))])
