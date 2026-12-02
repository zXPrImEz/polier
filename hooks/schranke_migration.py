"""Polier-Schranke "Migration": hält Befehle an, die Datenbanken leeren oder löschen."""

import re

from befehl import basis, lies, ohne_runner, ohne_zeichenketten

NAME = "Migration"
URTEIL = "deny"
AUSWEG = (
    "Eine neue Migration schreiben statt Daten zu löschen; Zurücksetzen nur nach Freigabe durch den Nutzer "
    "und nur auf einer lokalen Testdatenbank."
)

# Unterbefehle von Laravel, Rails, Sequelize, TypeORM, Doctrine, Ecto, Redis und Liquibase
GEFAHR = {
    "migrate:fresh",
    "migrate:reset",
    "migrate:refresh",
    "db:wipe",
    "db:drop",
    "db:reset",
    "db:schema:load",
    "db:purge",
    "db:truncate_all",
    "db:migrate:reset",
    "db:migrate:undo:all",
    "db:seed:undo:all",
    "db:seed:replant",
    "schema:drop",
    "doctrine:schema:drop",
    "doctrine:database:drop",
    "ecto.drop",
    "ecto.reset",
    "dropall",
    "flushall",
    "flushdb",
}
TEXT = {"echo", "printf", "grep", "rg", "ag", "cat", "less", "more", "head", "tail", "sed", "awk", "git", "find", "ls"}
TEXT |= {"man", "which", "type", "code", "vim", "nano", "write-host", "write-output", "select-string", "get-content"}
DB_CLIENTS = {"psql", "pgcli", "mysql", "mycli", "mariadb", "sqlite3", "sqlite", "litecli", "sqlcmd", "duckdb"}
DB_CLIENTS |= {"clickhouse", "clickhouse-client", "mongosh", "mongo", "cockroach", "cqlsh", "snowsql", "bq", "usql"}
CODE_LOESCHT = "Code löscht die Datenbank"
AUSFUEHRUNG = re.compile(r"\.(?:execute\w*|query|exec|run|raw|prepare)\s*\(|\b(?:mysqli?_query|pg_query)\s*\(", re.I)
DATENBANK = re.compile(
    r"sqlite|psycopg|pymysql|mysql|mariadb|sqlalchemy|asyncpg|duckdb|postgres|knex|prisma|sequelize|mongo|redis"
    r"|createConnection|new (?:Pool|Client|Database|DatabaseSync)\(|\bconnect\s*\(|\bcursor\b",
    re.I,
)
SQL = [
    (
        re.compile(r"\bdrop\s+(?:table|database|schema|collection|keyspace)\b", re.I),
        "DROP löscht Tabellen oder Datenbanken",
    ),
    (re.compile(r"\btruncate\s+(?:table\s+)?[\w\"`\[]", re.I), "TRUNCATE leert eine Tabelle"),
    (
        re.compile(r"\bdelete\s+from\s+[\w\"`.\[\]]+\s*(?:;|$|[\"')])", re.I | re.M),
        "DELETE ohne WHERE leert eine Tabelle",
    ),
    (
        re.compile(r"\.dropDatabase\s*\(|\bdrop_all\s*\(|\.dropCollection\s*\(|\bdb\.\w+\.drop\s*\(", re.I),
        CODE_LOESCHT,
    ),
]
DATEI_OPTIONEN = {"-f", "--file", "-i", "--input-file", "<"}


def _sql(text):
    for muster, grund in SQL:
        if muster.search(text):
            return grund
    return None


def _ist_client(w):
    p, al = basis(w[0]), [a.lower() for a in w[1:]]
    return (
        any(basis(a) in DB_CLIENTS for a in w)  # auch docker exec db psql ...
        or (p == "prisma" and al[:2] == ["db", "execute"])
        or (p == "wrangler" and al[:2] == ["d1", "execute"])
        or (p == "turso" and al[:2] == ["db", "shell"])
        or (p in ("rails", "rake") and "dbconsole" in al)
    )


def pruefe_teil(teil):
    w = ohne_runner(teil.woerter or [])
    if not w:
        return None
    p, al = basis(w[0]), [a.lower() for a in w[1:]]
    if p in TEXT:
        return None
    gefahr = GEFAHR & set(al)
    if gefahr:
        return f"{sorted(gefahr)[0]} löscht Daten in der Datenbank"
    if p == "prisma" and (("migrate" in al and "reset" in al) or ({"--force-reset", "--accept-data-loss"} & set(al))):
        return "prisma setzt die Datenbank zurück oder nimmt Datenverlust in Kauf"
    if p == "supabase" and "db" in al and "reset" in al:
        return "supabase db reset löscht die Datenbank"
    if p in ("diesel", "sqlx") and "database" in al and {"reset", "drop"} & set(al):
        return f"{p} löscht die Datenbank"
    if p == "dotnet" and {"ef", "database", "drop"} <= set(al):
        return "dotnet ef database drop löscht die Datenbank"
    if p == "drizzle-kit" and (al[:1] == ["drop"] or ("push" in al and "--force" in al)):
        return "drizzle-kit löscht Tabellen ohne Rückfrage"
    if p in ("alembic", "flask") and "downgrade" in al and "base" in al:
        return "downgrade base entfernt alle Tabellen"
    if p == "knex" and "migrate:rollback" in al and "--all" in al:
        return "knex migrate:rollback --all entfernt alle Tabellen"
    if (p == "django-admin" or "manage.py" in [basis(a) for a in al]) and {"flush", "reset_db"} & set(al):
        return "Django flush leert die Datenbank"
    if p == "flyway" and "clean" in al or p == "atlas" and {"schema", "clean"} <= set(al):
        return f"{p} clean löscht alle Objekte der Datenbank"
    if "doctrine:fixtures:load" in al and "--append" not in al:
        return "doctrine:fixtures:load leert vorher die Datenbank"
    if p == "dropdb":
        return "dropdb löscht eine Datenbank"
    return None


def pruefe_code(code):
    """SQL in eingebettetem Code zählt nur, wenn der Code es an eine Datenbank schickt. Ein Mensch entscheidet.

    Skripte, die Dateien bearbeiten, enthalten SQL oft nur als Text. Deshalb muss der Aufruf außerhalb von
    Zeichenketten stehen.
    """
    grund = _sql(code.text)
    kern = ohne_zeichenketten(code.text)
    if grund == CODE_LOESCHT:
        grund = _sql(kern)
    elif grund and not (AUSFUEHRUNG.search(kern) and DATENBANK.search(code.text)):
        grund = None
    return ("ask", f"{grund} ({code.herkunft})") if grund else None


def pruefe_alle(teile, kontext):
    """SQL an Datenbank-Clients: in der Befehlszeile, in Heredocs und in eingelesenen .sql-Dateien."""
    clients = [t for t in teile if t.woerter and _ist_client(ohne_runner(t.woerter) or ["-"])]
    if not clients:
        return None
    texte = [t.roh for t in teile] + [t.heredoc for t in teile]
    for t in teile:  # cat drop.sql | psql
        if t.prog in ("cat", "type", "get-content") and t.woerter:
            texte += [lies({"cwd": t.cwd}, a) or "" for a in t.woerter[1:] if not a.startswith("-")]
    for t in clients:
        w = t.woerter
        for i, a in enumerate(w[:-1]):
            if a.lower() in DATEI_OPTIONEN:
                texte.append(lies({"cwd": t.cwd}, w[i + 1]) or "")
    return _sql("\n".join(texte))
