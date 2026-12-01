#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: job_alerts/core/pg.py
# Purpose: a Postgres connection that behaves like the sqlite3 one the engine was written for, so the
#          engine's SQL keeps working unchanged:
#            - "?" placeholders are turned into Postgres' "%s" (and a literal "%" into "%%")
#            - rows read by column name (row["id"]) or by position (row[0]), and dict(row) works
#            - conn.execute / executemany / executescript / commit / rollback / close
#            - True / False are stored as 1 / 0 (the tables use whole numbers for yes/no)
#          The schema (jobs, content, app) is picked with search_path when connecting.
#--------------------------------------------------------------#

# Imports libraries
import psycopg
#--------------------------------------------------------------#

class Row:
    """Like sqlite3.Row: row["col"], row[0], dict(row), keys(), iterating gives the values."""
    __slots__ = ("_names", "_values")

    def __init__(self, names: tuple, values: tuple):
        self._names, self._values = names, values

    def __getitem__(self, key):
        if isinstance(key, (int, slice)):
            return self._values[key]
        try:
            return self._values[self._names.index(key)]
        except ValueError:
            raise IndexError(f"No item with that key: {key}") from None

    def keys(self) -> list[str]:
        return list(self._names)

    def __iter__(self):
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

    def __eq__(self, other):
        return isinstance(other, Row) and self._names == other._names and self._values == other._values

    def __repr__(self) -> str:
        return f"Row({dict(zip(self._names, self._values))})"

def _row_factory(cursor):
    names = tuple(c.name for c in cursor.description or [])
    return lambda values: Row(names, tuple(values))
#--------------------------------------------------------------#

def convert(sql: str) -> str:
    """SQLite style -> psycopg style: ? -> %s and % -> %% (string literals keep their ?)."""
    out, quote = [], None
    for ch in sql:
        if quote:
            out.append("%%" if ch == "%" else ch)
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
            out.append(ch)
        elif ch == "?":
            out.append("%s")
        elif ch == "%":
            out.append("%%")
        else:
            out.append(ch)
    return "".join(out)

def _params(params) -> tuple:
    if params is None:
        return ()
    return tuple(int(p) if isinstance(p, bool) else p for p in params)
#--------------------------------------------------------------#

class Cursor:
    def __init__(self, cur):
        self._cur = cur

    def execute(self, sql: str, params=None):
        self._cur.execute(convert(sql), _params(params))
        return self

    def fetchone(self):
        return self._cur.fetchone() if self._cur.description else None

    def fetchall(self):
        return self._cur.fetchall() if self._cur.description else []

    def __iter__(self):
        return iter(self.fetchall())

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount

    @property
    def lastrowid(self):
        raise NotImplementedError("Postgres has no lastrowid: add 'RETURNING id' to the INSERT and fetchone()")

class Connection:
    def __init__(self, url: str, schema: str):
        self.raw = psycopg.connect(url, row_factory=_row_factory, options=f"-c search_path={schema},app")

    def execute(self, sql: str, params=None) -> Cursor:
        return Cursor(self.raw.cursor()).execute(sql, params)

    def executemany(self, sql: str, seq) -> Cursor:
        cur = self.raw.cursor()
        cur.executemany(convert(sql), [_params(p) for p in seq])
        return Cursor(cur)

    def executescript(self, script: str) -> None:
        self.raw.execute(script)                       # no parameters: Postgres runs every statement

    def cursor(self) -> Cursor:
        return Cursor(self.raw.cursor())

    def commit(self) -> None:
        self.raw.commit()

    def rollback(self) -> None:
        self.raw.rollback()

    def close(self) -> None:
        self.raw.close()

    def __enter__(self):
        return self

    def __exit__(self, kind, *_):
        (self.rollback if kind else self.commit)()
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
