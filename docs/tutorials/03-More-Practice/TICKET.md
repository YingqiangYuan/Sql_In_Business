# More Practice: Pick Your Own Industry, Be the Analyst

## Objective

Practice the rare, high-leverage skill of walking into an unfamiliar business, understanding it fast, and writing SQL that answers **your own** questions—not someone else's problem set.

Read the tutorial: [03-More-Practice](https://github.com/easyscale-academy/learn_sql_via_business-project/tree/03-More-Practice/)

## Prerequisites

- Completed Lesson 02 (small business lending walkthrough)
- Environment already set up (`mise`, virtual env, dependencies installed)

## Actionable Items

### Setup (5 min)

1. Skim [`docs/business-dataset/INDEX.md`](docs/business-dataset/INDEX.md) and pick a dataset that genuinely interests you (skip the lending one—you already did it)
2. Clear the previous lesson's files out of `lab/`
3. Copy your chosen dataset over: `cp -r docs/business-dataset/<dataset-name>/* lab/`
4. Generate data: `.venv/bin/python lab/*_data_generator.py`
5. Sanity check: write `SELECT name FROM sqlite_master WHERE type='table';` in `lab/query.sql`, run it, confirm tables show up in `lab/result.md`

### Exercise 1: One Dataset, Deep (2–3 hours)

1. Speed-read `lab/*_er_document.md`—just enough to grasp the business and major tables
2. **Before touching SQL,** write down 5 business questions you'd ask as a new analyst on this team
3. Pick 3 of those questions and write SQL to answer them
4. For each answered query, write one sentence stating the **business finding** (not what the SQL does)

### Exercise 2 (Optional): A Second Industry

Repeat Exercise 1 with a completely different dataset. The point isn't volume—it's noticing that your *method* transfers when the domain doesn't.

## Checklist

- [ ] Picked a dataset and got it loaded in `lab/`
- [ ] 5 self-authored business questions written down (plain English, no SQL)
- [ ] 3 of those questions answered with working SQL via `run_sql.py`
- [ ] 3 one-sentence business findings written
- [ ] At least one query was wrong on the first try and got fixed (the lesson is in the fix)

That's the whole ticket. Don't over-structure this—the point is to **actually do it.**
