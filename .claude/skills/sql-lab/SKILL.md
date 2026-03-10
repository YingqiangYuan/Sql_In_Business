---
name: sql-lab
description: Understand the SQL lab directory structure and workflow. Use this skill when working with SQL exercises, exploring the lab data, running queries, or helping users practice SQL. This is a foundational skill for SQL-related tasks.
user-invocable: false
---

# SQL Lab Directory Structure

The `lab/` directory contains a complete SQL practice environment for a specific business scenario. Each branch has ONE lab with a specific use case.

## Directory Layout

```
lab/
├── *_data_generator.py      # Python script to generate dummy data
├── *_er_document.md         # Business background & ER diagram documentation
├── *_sql_queries.md         # SQL queries with business context explanations
├── *.sqlite                 # SQLite database (auto-generated, not in git)
├── data/                    # TSV files with table data (auto-generated, not in git)
│   ├── 01_*.tsv
│   ├── 02_*.tsv
│   └── ...
├── query.sql                # User's working SQL file (for practice)
├── run_sql.py               # Script to execute query.sql and output results
├── result.md                # Query results in Markdown table format
└── result.txt               # Query results in PSQL ASCII format
```

## File Discovery

Use glob patterns to find key files:
- Data generator: `lab/*_data_generator.py`
- ER document: `lab/*_er_document.md`
- SQL queries: `lab/*_sql_queries.md`
- Database: `lab/*.sqlite`

## Workflow Guide

### 1. Check if Database Exists

Before running queries, check if the SQLite database exists and has data:

```bash
# Check if .sqlite file exists
ls lab/*.sqlite 2>/dev/null

# Check if database has tables (if file exists)
.venv/bin/python -c "
from sqlalchemy import create_engine, inspect
from pathlib import Path
db = list(Path('lab').glob('*.sqlite'))[0]
engine = create_engine(f'sqlite:///{db}')
tables = inspect(engine).get_table_names()
print('Tables:', tables if tables else 'EMPTY - need to run generator')
"
```

### 2. Generate Data (if needed)

If database is empty or doesn't exist, run the data generator:

```bash
.venv/bin/python lab/*_data_generator.py
```

This will:
- Create TSV files in `lab/data/`
- Create/populate the SQLite database

### 3. Understand Business Context

Read these files to understand the scenario:
- `lab/*_er_document.md` - Business background, entity relationships, table descriptions
- `lab/*_sql_queries.md` - Example queries with business rationale

### 4. Preview Data

To see sample data from any table, read the first few lines of TSV files:

```bash
head -5 lab/data/*.tsv
```

Or query directly:

```sql
SELECT * FROM table_name LIMIT 5;
```

### 5. Run SQL Queries

The user edits `lab/query.sql` with their SQL. Execute it using:

```bash
# Run query and output all results
.venv/bin/python lab/run_sql.py

# Limit output to first K rows
.venv/bin/python lab/run_sql.py --limit 10
.venv/bin/python lab/run_sql.py -k 10
```

Results are written to:
- `lab/result.md` - Markdown table (includes SQL code block)
- `lab/result.txt` - PSQL-style ASCII table

### 6. Review Results

Read the result files to see query output:
- `lab/result.md` for rendered markdown view
- `lab/result.txt` for terminal-style view

## When to Use What

| Situation | Action |
|-----------|--------|
| User asks about business context | Read `*_er_document.md` |
| User wants example queries | Read `*_sql_queries.md` |
| Database is empty/missing | Run `*_data_generator.py` |
| User wrote a query in `query.sql` | Run `run_sql.py` |
| Need to see query results | Read `result.md` or `result.txt` |
| Need to see table schema | Read `*_er_document.md` or query `sqlite_master` |
| Need sample data | Read TSV files in `data/` or query with LIMIT |

## Important Notes

- ALWAYS use `.venv/bin/python` to run Python scripts
- The `data/` directory and `*.sqlite` files are gitignored (regeneratable)
- Each git branch has a different lab scenario
- `query.sql` is the user's workspace - they edit it, you help them
