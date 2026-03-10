# -*- coding: utf-8 -*-
"""
SQL Query Runner for Labs

Reads query.sql, executes against the .sqlite database,
and writes results to result.md (markdown) and result.txt (PSQL style).

Usage:
    .venv/bin/python labs/run_sql.py
    .venv/bin/python labs/run_sql.py --limit 10
"""

from pathlib import Path

from sqlalchemy import create_engine, text
from tabulate import tabulate


def find_sqlite_file(labs_dir: Path) -> Path:
    """Dynamically find the .sqlite file in labs directory."""
    sqlite_files = list(labs_dir.glob("*.sqlite"))
    if not sqlite_files:
        raise FileNotFoundError(f"No .sqlite file found in {labs_dir}")
    if len(sqlite_files) > 1:
        print(f"Warning: Multiple .sqlite files found, using: {sqlite_files[0].name}")
    return sqlite_files[0]


def run_query(limit: int = 999999) -> None:
    """
    Execute SQL query and write results to result.md and result.txt.

    Args:
        limit: Maximum number of rows to write (default: 999999 = all)
    """
    labs_dir = Path(__file__).parent
    query_file = labs_dir / "query.sql"
    result_md = labs_dir / "result.md"
    result_txt = labs_dir / "result.txt"

    # Read SQL query
    if not query_file.exists():
        raise FileNotFoundError(f"query.sql not found in {labs_dir}")
    sql = query_file.read_text(encoding="utf-8").strip()

    # Find and connect to SQLite database
    sqlite_file = find_sqlite_file(labs_dir)
    engine = create_engine(f"sqlite:///{sqlite_file}")

    # Execute query
    with engine.connect() as conn:
        result = conn.execute(text(sql))
        columns = list(result.keys())
        rows = result.fetchall()

    # Apply row limit
    total_rows = len(rows)
    rows = rows[:limit]
    displayed_rows = len(rows)

    # Convert to list of lists for tabulate
    data = [list(row) for row in rows]

    # Write result.md (markdown table)
    md_table = tabulate(data, headers=columns, tablefmt="github")
    md_content = f"```sql\n{sql}\n```\n\n{md_table}\n"
    if displayed_rows < total_rows:
        md_content += f"\n\n*Showing {displayed_rows} of {total_rows} rows*\n"
    else:
        md_content += f"\n\n*({total_rows} rows)*\n"
    result_md.write_text(md_content, encoding="utf-8")

    # Write result.txt (PSQL style)
    psql_table = tabulate(data, headers=columns, tablefmt="psql")
    txt_content = f"{psql_table}\n"
    if displayed_rows < total_rows:
        txt_content += f"({displayed_rows} of {total_rows} rows)\n"
    else:
        txt_content += f"({total_rows} rows)\n"
    result_txt.write_text(txt_content, encoding="utf-8")

    print(f"Query executed successfully.")
    print(f"Database: {sqlite_file.name}")
    print(
        f"Results: {displayed_rows} rows"
        + (f" (limited from {total_rows})" if displayed_rows < total_rows else "")
    )
    print(f"Written to: {result_md.name}, {result_txt.name}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run SQL query and output results")
    parser.add_argument(
        "--limit",
        "-k",
        type=int,
        default=999999,
        help="Maximum number of rows to output (default: 999999)",
    )
    args = parser.parse_args()

    run_query(limit=args.limit)
