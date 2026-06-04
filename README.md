# More Practice: Pick Your Own Industry, Be the Analyst

> Last lesson, we walked through one business scenario together. This lesson, you pick the next one—and you're on your own.

---

## What's Different This Time

In the previous lesson, I held your hand through small business lending. I told you which industry to look at, which problems to study, when to invoke which command. That was on purpose—you were learning the **method**.

This lesson is different. **You're going to do the whole loop again, but as the analyst.**

- You pick the industry.
- You decide what's interesting in the data.
- You write your own business questions.
- You write your own SQL.

No more training wheels.

The reason: a real analyst at a real company doesn't get handed a problem set. They walk into an unfamiliar business, get pointed at a database, and have to figure out what's worth asking. **That's the skill we're building.**

---

## The Datasets

We have a small library of business datasets sitting in `docs/business-dataset/`. Each subdirectory is a complete, self-contained world: business documentation, a data generator, a pre-built SQLite database, and a set of reference SQL queries.

The full menu is in [`docs/business-dataset/INDEX.md`](docs/business-dataset/INDEX.md). As of now, you have:

- **b2b_saas_demand_generation_high** — Stratosend, a fictional B2B SaaS API observability platform. Leads, accounts, opportunities, campaigns, multi-touch attribution. Good if you're into SaaS sales/marketing analytics.
- **ecommerce_subscription_growth_marketing_high** — VerdantBox, a DTC organic food subscription business. Acquisition funnels, membership conversion, churn and reactivation. Good if you want growth-marketing analytics.
- **fintech_smb_lending_pipeline_medium** — Pacific Bridge Lending. You already saw this in the last lesson; skip it unless you want a deeper second pass.
- **health_insurance_prior_authorization_high** — Meridian Health Plan, the prior-authorization workflow at a regional payer. Approvals, denials, appeals, SLA tracking. Good if healthcare interests you.
- **medical_devices_orthopedic_implant_tracking_high** — MidAtlantic Orthopedic, a hospital network's implant registry. Recall response, cost-per-case, adverse events. Good for ops/compliance analytics.

**Pick the one that genuinely grabs you.** Don't pick what looks "easy" or "interview-relevant"—pick what you'd actually want to dig into for an afternoon. Curiosity is the engine for this lesson.

---

## How to Set Up

1. **Clear out the lab.** The `lab/` directory still has the previous lesson's lending files. Either delete the `*lending*` files or move them aside.
2. **Copy your chosen dataset into `lab/`.** Grab everything from `docs/business-dataset/<your-pick>/` and drop it into `lab/`. That brings over the generator, the docs, the reference queries, and the pre-built `.sqlite`.
3. **(Optional) Regenerate the data.** If you want a fresh roll of the dice, run `.venv/bin/python lab/*_data_generator.py`. Otherwise the bundled `.sqlite` is ready to query.
4. **Sanity-check.** Open `lab/query.sql`, write `SELECT name FROM sqlite_master WHERE type='table';`, run it, look at `lab/result.md` to confirm the tables are there.

That's it. Same `query.sql` → `run_sql.py` → `result.md` workflow you already know.

---

## What I Want You to Actually Do

Here's where this lesson gets pointed.

### Phase 1: Speed-Read the Business (15–30 min)

Open the `*_er_document.md` for your dataset. Skim it fast. Don't try to memorize. You're asking:

- What kind of business is this?
- Who are the actors? (Customers, employees, products, transactions…)
- What's the main flow of activity?
- Which tables look central, which look auxiliary?

If you want a guided pass, `/sql-learn-industry` and `/sql-explore-schema` still work here—the skills are dataset-agnostic. But try going *without* them first. **Reading a strange business cold is the actual skill.**

### Phase 2: Generate Your Own Questions (this is the point)

Now stop reading and start asking.

What would *you*, as a brand-new analyst at this company, want to know?

Some good starter prompts:

- "If I were the CEO, what's the one number I'd ask about first?"
- "Where do customers seem to leak out of the funnel?"
- "Which segment is the most profitable? The most fragile?"
- "What looks weird in this data?"

**Write down at least five of your own questions before you write any SQL.** Don't open the reference `_sql_queries.md` yet. That file is a safety net—you can peek at it later, but only after you've taken your own swing.

### Phase 3: Answer Them

Now write the SQL. You're allowed to:

- Ask AI for help (`/sql-query-walkthrough` is fine, but plain chat is also fine)
- Glance at the reference queries for inspiration on table joins or unfamiliar columns
- Get something wrong, then fix it

What you're *not* allowed to do: skip Phase 2 and just work through the reference questions. Those are someone else's mental model. We want yours.

---

## Why We're Doing This

Let me be blunt about what we're training here, because it's easy to miss.

**The SQL skill that actually pays off in industry isn't fancy SQL.** It isn't perfect window functions. It isn't elegant self-joins. It isn't memorized `RANK()` / `DENSE_RANK()` patterns. Those are nice. They're learnable in a weekend.

**The skill that pays off is: walking into a strange business, understanding it fast, and writing SQL that solves their real problem.**

Think about it from the company's side. They don't need a SQL technician—Stack Overflow is free. They need someone who can read their schema, talk to a PM for ten minutes, and come back with a query that answers what was actually being asked.

That's the hard part. And it's the part that interview grinding—LeetCode SQL, hard-mode problems with seven nested CTEs—doesn't teach you. Interview problems are puzzles. **Real analysis is comprehension.**

I'm not saying technique doesn't matter. It does. There's a future module called **`learn_sql_interview`** that will drill it—you'll need it for whiteboard rounds. But technique is the cheaper, more abundant skill. Plenty of people grind LeetCode. Far fewer can sit down in front of a strange schema and produce a useful query in an hour.

That second skill—business + data comprehension—is rare, expensive, and high-leverage. The catch is: **you usually only learn it by being inside a company.** No bootcamp drills it. No SQL textbook drills it. You either work as an analyst for a few years, or you don't get the reps.

That's the wall this lesson tries to break. We can't give you a job, but we can give you the kind of artifact an analyst sees on their first day: an unfamiliar business, an unfamiliar schema, and the freedom to ask whatever you want. **Get your reps here.**

---

## Mentor's Note

If you only finish one exercise from this whole course, make it this one. Done well, this lesson is probably worth more than the rest of the course combined.

Most students will read this section and still default to the reference queries. They'll feel safer copying a known-good solution than writing their own bad one. I get it. But that instinct is the exact thing standing between you and an analyst job.

So here's my ask: **write at least one bad query.** One that turns out not to answer your question. One that returns 0 rows when you expected 200. One you have to revise three times. The mistake is the lesson. The fix is the learning.

Also: don't rush. Pick one dataset. Spend three hours on it. Get curious. Notice something weird in the data. Chase it. Ask AI dumb questions. Pretend you're presenting findings to a manager tomorrow.

The volume of datasets here is a temptation—you'll want to "sample" all five. Resist. **Going deep on one is worth more than sampling all five.** When you do feel done with one, then yes, pick another. By your third dataset, you'll have a different relationship with strange databases.

---

## Exercises

### Exercise 1: One Dataset, Deep

**Your task:** Pick a dataset, set it up, and produce your own analysis.

1. Pick one dataset from `docs/business-dataset/INDEX.md` (not the lending one you already did).
2. Copy it into `lab/`. Regenerate data if you want.
3. Skim the `*_er_document.md`. Take notes if it helps.
4. **Write down 5 of your own business questions.** In plain English, no SQL yet.
5. Pick 3 of them and write SQL to answer them. Each query should run cleanly via `run_sql.py`.
6. For each query, write one sentence explaining what the result *tells the business*. Not what the SQL does—what the **finding** is.

When done, you should have: 5 questions, 3 queries, 3 findings.

### Exercise 2 (Bonus): A Second Industry

Do Exercise 1 again with a completely different industry. The point isn't volume—it's noticing that your *method* transfers even when the domain doesn't.

---

## Quick Reference

**Set up a new dataset:**

```bash
# 1. Clear old files from lab/ (or just move them aside)
# 2. Copy your chosen dataset
cp -r docs/business-dataset/<dataset-name>/* lab/

# 3. (Optional) Regenerate data
.venv/bin/python lab/*_data_generator.py
```

**Run SQL (same as before):**

```bash
.venv/bin/python lab/run_sql.py
.venv/bin/python lab/run_sql.py -k 10
```

**AI Skills (use when helpful, skip when not):**

```
/sql-learn-industry     # If you want a guided industry overview
/sql-explore-schema     # If you want a guided schema tour
/sql-query-walkthrough  # If you want to explore the reference queries
```

But remember: **the goal this time is asking your own questions, not running through theirs.**
