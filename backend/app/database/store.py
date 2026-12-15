"""SQL adapter. Identifiers and query fragments come only from service code."""

from uuid import uuid4

from sqlalchemy import text

from app.core.exceptions import require


class Store:
    def __init__(self, session, actor=None):
        self.session = session
        self.actor = actor

    def execute(self, sql, **values):
        return self.session.execute(text(sql), values)

    def rows(self, sql, **values):
        return [dict(row) for row in self.execute(sql, **values).mappings()]

    def one(self, sql, **values):
        result = self.execute(sql, **values).mappings().one_or_none()
        require(result is not None, "not_found", 404)
        return dict(result)

    def get(self, table, id, lock=False):
        suffix = " for update" if lock else ""
        return self.one(f"select * from {table} where id=:id" + suffix, id=id)

    def insert(self, table, **values):
        values["id"] = uuid4()
        names = ", ".join(values)
        params = ", ".join(":" + k for k in values)
        self.execute(f"insert into {table} ({names}) values ({params})", **values)
        return values["id"]

    def update(self, table, id, **values):
        setters = ", ".join(f"{k}=:{k}" for k in values)
        result = self.execute(
            f"update {table} set {setters} where id=:id", id=id, **values
        )
        require(result.rowcount == 1, "not_found", 404)

    def now(self):
        return self.execute("select clock_timestamp()").scalar_one()
