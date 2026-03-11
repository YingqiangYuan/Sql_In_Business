# Hands-On Practice: Small Business Lending Scenario

## Objective

Apply the Five-Step Practice Method to a real business scenario. Work through a complete FinTech small business lending case using AI-assisted learning tools and hands-on SQL exploration.

Read the tutorial: [02-Small-Business-Lending](https://github.com/easyscale-academy/learn_sql_via_business-project/tree/02-Small-Business-Lending/)

## Prerequisites

- Completed Lesson 01 (Methodology)
- Basic SQL knowledge (can write `SELECT * FROM table`)
- Environment set up: `mise install && mise run venv-create && mise run inst`

## Actionable Items

### Setup (5 min)

1. Generate practice data: `.venv/bin/python lab/*_data_generator.py`
2. Verify setup by running a test query in `lab/query.sql`

### Exercise 1: Complete the Five Steps (45-60 min)

Walk through the entire Five-Step Method using AI skill commands:

1. **Industry Background** — Run `/sql-learn-industry`, learn about small business lending
2. **Schema Exploration** — Run `/sql-explore-schema`, understand tables and relationships
3. **Business Problems** — Run `/sql-query-walkthrough`, study at least 2 problems
4. **Hands-On Practice** — Write/modify at least 3 SQL queries in `query.sql`
5. **Reflection** — Ask AI at least 1 reflection question about techniques used

### Exercise 2: Independent Exploration (20-30 min)

Practice without AI guidance:

1. Open `lab/*_sql_queries.md` and pick an unstudied problem
2. Attempt writing the SQL yourself before checking the answer
3. Compare your solution with the reference, note differences
4. Ask AI to explain anything unclear

**Total estimated time:** 70-90 minutes

## Checklist

- [ ] **Environment ready** — Data generated, test query runs successfully
- [ ] **Industry notes created** — `lab/business-context.md` exists after `/sql-learn-industry`
- [ ] **Schema notes created** — `lab/schema-notes.md` exists after `/sql-explore-schema`
- [ ] **Business problem notes** — `lab/business-problems.md` exists with at least 2 problems
- [ ] **Hands-on SQL practice** — `lab/query.sql` contains at least 3 queries you wrote/modified
- [ ] **Reflection completed** — Asked AI at least one "what technique did this use?" question
- [ ] **Independent exploration** — Attempted one problem without AI guidance first

## Submission & Verification

When you're done, run `/teach-check` to verify your work against the checklist. Say "ship it" when complete to generate RESULT.md, then share the RESULT.md file GitHub link with your instructor.

## Grading Rubric

> **For instructors and /teach-check assistant** — Students may skip this section.

### File Artifacts (40%)
- `lab/business-context.md` exists and contains meaningful content
- `lab/schema-notes.md` exists and covers key tables
- `lab/business-problems.md` covers at least 2 business problems
- `lab/query.sql` shows evidence of experimentation (not just copied reference SQL)

### Comprehension (30%)
- Student can explain what small business lending is and why data analysis matters
- Student can describe at least 3 tables and their relationships
- Student can explain the business value of at least one analysis problem

### Process Adherence (20%)
- Student followed the 70% exploration / 30% AI guidance principle
- Student attempted Exercise 2 independently before checking answers
- Student asked meaningful reflection questions

### Engagement Quality (10%)
- Evidence of curiosity (asked follow-up questions, tried variations)
- Notes show personalized understanding, not just AI-generated summaries
