# Hands-On Practice: Learning a Real Business Scenario with the Five-Step Method

> Last lesson covered methodology. This lesson, we roll up our sleeves and do it.

---

## Welcome Back

Congratulations on completing the previous lesson!

If you haven't read it yet, I recommend going back first. That's where we explained why traditional problem-grinding is inefficient, why business context matters, and what the Five-Step Method is all about.

This lesson, we're done with theory.

**This lesson, you'll actually work through an entire business scenario using the Five-Step Method.**

The case we've chosen is **Small Business Lending**—a classic scenario in the finance industry. Banks or fintech companies lend money to small businesses, then need to analyze which companies are likely to default, which customers are worth nurturing, how profitable the loan portfolio is...

But remember: **This case is just an example.** The goal isn't to make you a small business lending expert. It's to help you master the learning method. Once you've got the method down, you can switch to any industry—e-commerce, healthcare, education, supply chain—and apply the same approach.

Alright, let's dive in.

---

## First Things First: Know the Project Structure

Before you start learning, you need to understand what's in this project and what each file does.

All practice materials live in the `lab/` directory. Let me walk you through it.

### What's in the lab Directory?

Open `lab/` and you'll see these files:

**Core Data Files:**

First, you'll notice files named after the scenario. For this small business lending case, you'll see names like `small_business_lending_xxx`:

- `*_data_generator.py` — A Python script that generates sample data. Run it to create a SQLite database and a bunch of TSV files. All your practice is based on this generated data.

- `*_er_document.md` — The business background document. It explains what this industry does, the core concepts, what tables are in the database, and what each field means. This is your gateway to understanding the business.

- `*_sql_queries.md` — Business problems and reference SQL. It lists typical analysis questions for this scenario, each with a corresponding SQL solution. You can try solving them yourself first, or study the solutions directly.

**Your Workbench:**

- `query.sql` — Your SQL scratch pad. Write your SQL here, then run a script to execute it.
- `run_sql.py` — Run this script to execute whatever's in `query.sql` and write results to the files below.
- `result.md` — Query results displayed as a Markdown table for easy reading.
- `result.txt` — Query results in command-line format.

**Generated Data (appears after running the generator):**

- `*.sqlite` — The SQLite database file. All your data lives here.
- `data/` — A directory containing TSV exports of each table. You can open these to see what the data looks like.

**AI-Generated Notes (appear after using skill commands):**

- `business-context.md` — Industry background notes
- `schema-notes.md` — Table structure notes
- `business-problems.md` — Business problem notes

These files are auto-generated when you use AI skill commands during learning. More on that later.

---

## A Quick Aside: Why This Workflow Instead of a Database GUI?

Before we set up the environment, let me explain why we built things this way—because if you've worked with databases before, our setup might look a little odd at first.

### The Traditional Way: Use a Database GUI

Most people who write SQL day-to-day use a desktop database tool. Open the app, connect to a database, get a tree view of tables on the side, type SQL in one pane, hit run, see results in another pane.

A popular free option is **[DBeaver](https://dbeaver.io/download/)**—it works with just about every database out there. If you've never used one, download it and poke around for ten minutes; it's worth knowing what the "normal" workflow looks like.

(And if you're wondering what database we actually use here: it's [SQLite](https://www.sqlite.org/index.html)—a tiny, file-based database that's perfect for learning. I won't go deep on it here; spend two minutes on the link if you're curious.)

With DBeaver and SQLite, the workflow is simple:

1. Open DBeaver → New Connection → SQLite, point it at `lab/*.sqlite`
2. Browse the schema on the left
3. Write SQL in the editor, hit run, results show up below

This works. For solo exploration, it's perfectly fine.

### The Problem: Your AI Has No Idea What You're Doing

Here's the catch. We're in the AI era now. The most powerful thing on your desk isn't the database tool—it's the AI sitting next to you.

When you write SQL inside DBeaver, your AI assistant is completely disconnected from your work:

- It can't see the SQL you're writing
- It can't run your SQL
- It can't see the results
- It can't even tell what's in the database

So when you get stuck, the best you can do is copy SQL into a chat window, paste the error or result back, then carry the fix over manually. That's friction. And friction adds up fast when you're learning.

### Our Approach: A Tiny Scaffold That AI Can See

So we built a small scaffold that mimics the GUI workflow, but in a way AI can fully participate in:

- `lab/query.sql` is your editor pane—where you write SQL
- `lab/run_sql.py` is your "Run" button—execute it from the terminal
- `lab/result.md` and `lab/result.txt` are your results pane—formatted output

Same workflow as DBeaver: edit → run → see results. Except now everything is plain text files inside the project. Which means:

- AI can read `query.sql` to see what you're trying
- AI can run `run_sql.py` itself to test changes
- AI can read `result.md` to see what came back
- AI can directly edit your SQL when you say "fix this for me"

The payoff: AI goes from a chat partner to an actual collaborator—one that can see your work, try things itself, and hand you back working code.

### "But Some Database Tools Have Built-In AI…"

True—some database GUIs now advertise AI features. Two problems with that:

**One:** Database vendors aren't AI companies. The AI baked into a database tool is usually a generic, second-tier model wrapped around a chat box. The frontier models you use in Claude Code (or similar tools) are in a different league entirely.

**Two:** Their AI is locked inside the database. It only sees your tables. It can't search the web, can't read external documentation, can't reference notes you've taken, can't pull in industry context. Real analysis often needs more than just the schema—and a sandboxed AI can't go get it for you.

The philosophy here is: **keep everything in your own hands.** A plain `.sql` file, a small Python script, a markdown results file. Slightly more setup than clicking buttons in a GUI, sure—but dramatically more flexible, and a much better fit for how you'll actually work with AI going forward.

Alright, that's the *why*. Now let's get the environment running.

---

## Second: Get Your Environment Running

Before you start exploring data, you need to set up your environment.

### Install Dependencies

This project uses Python, so you'll need to create a virtual environment and install dependencies. We use `mise` to manage these things.

Open your terminal in the project root directory and run:

```bash
mise install
mise run venv-create
mise run inst
```

These three commands will:
1. Install the correct version of Python and tools
2. Create a Python virtual environment (in the `.venv/` directory)
3. Install the required Python packages

If you're not familiar with mise, just think of it as a tool that manages your dev environment, ensuring everyone uses the same tool versions.

### Generate Data

Once your environment is ready, generate the data. Navigate to the `lab/` directory and run the data generator:

```bash
.venv/bin/python lab/*_data_generator.py
```

After running, you'll see:
- A new `.sqlite` file in `lab/`—that's your database
- A bunch of `.tsv` files in `lab/data/`—these are exports of each table

Your practice environment is now ready.

---

## Third: Explore on Your Own

Before I teach you how to use AI, I want you to explore by yourself first. This is important—**70% of your learning time should be self-exploration. AI is there to help when you get stuck.**

### Read the Business Background

Open `lab/*_er_document.md` and spend a few minutes reading it.

This document tells you:
- How small business lending works
- What tables are in the database
- What each field means
- How tables relate to each other

You don't need to memorize every detail, but you should get a feel for the big picture: What does this business do? How is the data organized?

### Scan the Business Problems

Open `lab/*_sql_queries.md` and skim through the problems.

Each problem explains:
- Who's asking (Risk team? Operations? Management?)
- Why this question matters (the business value)
- How the reference SQL is written

You don't need to understand every SQL statement right now, but get a sense of what kinds of analysis this scenario typically requires.

### Run a SQL Query

Now, let's get hands-on with a SQL query.

Open `lab/query.sql` and write a simple query. For example, count how many loan records exist:

```sql
SELECT COUNT(*) FROM loan;
```

Save the file, then run in your terminal:

```bash
.venv/bin/python lab/run_sql.py
```

After running, open `lab/result.md` to see your results.

Try a few more queries:

```sql
-- See what columns are in the table
SELECT * FROM loan LIMIT 5;

-- See what loan statuses exist
SELECT DISTINCT current_status_id FROM loan;

-- Count records by status
SELECT current_status_id, COUNT(*) FROM loan GROUP BY current_status_id;
```

Each time you modify `query.sql`, run `run_sql.py`, then check `result.md`.

This is your main learning workflow: **edit query.sql → run script → view results → think → modify SQL again**.

---

## Fourth: Use AI to Accelerate Learning

Alright, you've explored on your own and have a basic feel for the project.

Now let me teach you how to use AI to accelerate your learning.

We provide three AI skill commands, corresponding to the first four steps of the Five-Step Method. Think of them as three specialized AI tutors, each focused on a different learning phase.

### `/sql-learn-industry` — Understand Industry Background

Use this command when you're completely unfamiliar with an industry.

After running it, AI will:
- Read the business documentation for the current scenario
- Ask you questions to gauge your familiarity with this industry
- Based on your background, explain industry concepts using analogies, stories, and real examples
- Search the web for current information when needed

You can interrupt anytime to ask questions. When you feel ready, type `end`, and it will compile your conversation into notes saved to `lab/business-context.md`.

**When to use:** When you're completely unfamiliar with the industry, or want to deeply understand specific business concepts.

### `/sql-explore-schema` — Get Familiar with Table Structure

Use this command when you want to understand what tables exist and what they're for.

After running it, AI will:
- Actually run SQL queries to show you real data samples
- Explain what each table represents in business terms
- Explain what each field means
- Show how tables relate to each other

It doesn't just read documentation at you—it actually queries the database and uses real data to explain.

When you feel ready, type `end`, and notes are saved to `lab/schema-notes.md`.

**When to use:** When you want to understand what the data looks like and how tables connect.

### `/sql-query-walkthrough` — Learn Business Problems and SQL

Use this command when you want to dive deep into a specific business problem.

After running it, AI will:
- List all available business problems
- Let you choose one you're interested in
- Explain in plain language who's asking and why it matters
- Break down the SQL line by line, with comments explaining what each part does
- Actually run the query and show you results
- Explain what the results mean

You can ask for more explanation, more examples, or switch to a different problem—whatever you want.

When you feel ready, type `end`, and notes are saved to `lab/business-problems.md`.

**When to use:** When you want to deeply understand the business logic behind a SQL query.

### Reflection (Step Five)

Reflection doesn't need a special skill command.

After finishing a problem, you can directly ask AI:
- "What techniques did this SQL use?"
- "When are window functions typically useful?"
- "How would I modify this to aggregate by month?"

Or you can modify `query.sql` yourself, try different approaches, and see how results change.

**Real learning happens when you experiment hands-on.**

---

## A Complete Learning Flow Example

> **Heads up before you read this:** what follows is **one** possible flow, not **the** flow. Read it for the rhythm, not as a checklist. There's an important note on flexibility right after the example—make sure to read it.

Let me walk you through a complete learning session with a concrete example.

Imagine you just switched to this branch and are encountering small business lending for the first time.

**Step 1: Understand the Industry**

You're not very familiar with finance, so you start by having AI introduce the basics.

In Claude Code, type:

```
/sql-learn-industry
```

AI will ask how familiar you are with finance, then tailor explanations to your level. It might explain: What is small business lending? Why do banks lend to small businesses? How do they manage risk?

After ten minutes of conversation, you feel you've got it. Type `end`. AI compiles your notes.

**Step 2: Get Familiar with the Data**

Now you want to see what's in the database. Type:

```
/sql-explore-schema
```

AI walks you through each table: This is the customer table, recording businesses that apply for loans; this is the loan table, recording each loan; this is the payment table, recording each payment...

It runs actual queries to show you what the data looks like. You can ask "what does this field mean" or "show me more data."

After fifteen minutes, type `end`, notes saved.

**Step 3 & 4: Learn Business Problems**

You want to learn a specific SQL query. Type:

```
/sql-query-walkthrough
```

AI lists all available business problems. You pick "Analyze loan default rates."

AI explains: This question comes from the risk team. They want to know which types of businesses are more likely to default so they can adjust approval policies. Then it breaks down the SQL line by line, explaining what each part does and why.

It also runs the SQL, shows results, and explains what they mean.

You ask questions, request more explanation, try variations.

After twenty minutes, type `end`.

**Step 5: Hands-On Reflection**

Now, close the skill and try it yourself.

Open `lab/query.sql`, copy the default rate analysis SQL you just learned. Then try modifying it:

- What if I want to group by industry?
- What if I only want to see large loans?
- What if I want to add a time dimension?

Each time you modify, run `run_sql.py`, check results.

When you hit something you don't understand, ask AI directly (no need for a skill command, just type your question).

Thirty minutes of tinkering like this will give you deeper understanding than just reading documentation.

### Important: Don't Follow This Script Rigidly

The walkthrough above is just an illustration. It is **not** a curriculum you have to complete in order.

Here's what I'm afraid will happen: a student reads that example, then assumes the "right" way to learn is to type `/sql-learn-industry`, sit through one long session, type `end`, then type `/sql-explore-schema`, sit through another long session, type `end`… like they're working through a checklist. Then the next student copies the same rhythm. Pretty soon everyone thinks SQL learning means "running commands in order."

That is **not** how to use these commands.

**Think of each command as summoning a tutor with a specific focus, not as starting a course.**

- `/sql-learn-industry` summons an AI focused on industry context
- `/sql-explore-schema` summons one focused on the schema and data
- `/sql-query-walkthrough` summons one focused on SQL queries and analysis
- (Under the hood, there's a foundational skill called `sql-lab` that simply tells AI "this project has a `lab/` directory with `query.sql`, `run_sql.py`, etc., and you're allowed to run them." That's really all these commands do at their core—load the right context so AI can act intelligently in this space.)

Once a tutor has been "summoned," do whatever you want with it:

- **Wander.** Ask wildly off-topic questions. AI will follow you.
- **Quit early.** You don't owe it an `end` or a polished note. If you've got what you came for after three messages, just close the session.
- **Re-summon later.** Open a fresh session and run the command again any time you want to come back to a topic with a clean slate.
- **Run sessions in parallel.** Different terminals, different angles on the same problem.
- **Mix with your own exploration.** Poke around the database directly (in DBeaver, or just by skimming the TSVs in `lab/data/`), then jump back into chat with what you noticed.

**You can also redefine "the problem" yourself.** `/sql-query-walkthrough` lists the built-in business problems, but nothing forces you to pick one. You can just say:

> "I don't want to do one of the listed problems. I was poking at the data and I'm curious which industries have the highest average loan amount. Help me think through a query for that."

The command isn't a rail—it's a context loader. Once AI knows it's in "SQL query mode" for this lab, you can take it anywhere.

In fact, often the lightest path is **no command at all**: open `lab/*.sqlite` in DBeaver (or skim a few TSVs in `lab/data/`), find something that grabs your interest, then just ask AI about it in plain text. Skip the ceremony. Follow your curiosity.

The commands exist for the moments you want a structured nudge. The rest of the time? **Just talk to AI like a coworker who happens to know this lab really well.**

---

## A Few Notes on Learning Style

### 30% Commands, 70% Exploration

An important point: **Most of your time should be self-exploration, not following AI.**

- 30% of time: Invoking skill commands, running scripts
- 70% of time: Editing `query.sql`, viewing results, thinking, asking questions

AI is your assistant, not your replacement. Real understanding comes from trying things yourself, making mistakes, and correcting them.

### Language Choice

Each AI skill supports language switching. If you want to communicate in Espanol:

```
/sql-learn-industry Please teach in Espanol
```

Or say "Please use Espanol" mid-conversation, and AI will switch.

### Flexible Navigation

You don't have to follow the order. If you're already familiar with this industry, skip step one. If you just want to learn a specific problem, jump straight there:

```
/sql-query-walkthrough problem 3
```

Or use keywords:

```
/sql-query-walkthrough default analysis
```

---

## This Is Just the Beginning

Finally, I want to emphasize: **This small business lending case is just an example.**

We designed this case for teaching purposes, giving you a concrete scenario to practice the Five-Step Method. But the method is the point, not this specific case.

After completing this branch, you can switch to other branches—each branch is a different industry scenario: e-commerce, healthcare, education, supply chain...

You'll find that regardless of industry, the learning method is the same:

1. Understand industry background
2. Get familiar with table structure and business concepts
3. Understand the business problem
4. Solve with SQL
5. Reflect on techniques learned

**With the right method, the rest is just practice.**

If you need to learn a specific industry (say, the company you're interviewing at is in healthcare) but it's not in the current branches, contact your instructor—we'll try to add it.

---

## Mentor's Note

This lesson doesn't really introduce new concepts—it's about getting you hands-on.

But getting hands-on is itself important. Too many people watch tutorials but never actually run code. They think they understand, but they only "watched and understood"—the moment they try to actually do something, they're stuck.

I hope you take time to actually walk through this process. Not reading my words, but running `run_sql.py` yourself, modifying `query.sql` yourself, asking AI questions yourself.

In learning tech, what your eyes see accounts for at most 30%. What your hands practice is what's real.

Also, about using AI—I've seen two extremes.

Some people refuse to use AI at all, thinking they need to "figure it out themselves." They get stuck on basic issues and waste tons of time.

Others rely completely on AI, having it write all their code without thinking. They learn nothing and can't work without AI.

The right approach is in the middle: **Try yourself first. When stuck, ask AI. When AI gives an answer, understand it—don't just copy mindlessly.**

Skills learned this way are truly yours.

Alright, time to get hands-on. Below are the exercises.

---

## Exercises

### Exercise 1: Complete the Five Steps

**Your task:** Use the Five-Step Method to fully learn this small business lending scenario.

Specifically:

1. Run `/sql-learn-industry`, understand industry background (type `end` to generate notes)
2. Run `/sql-explore-schema`, get familiar with table structure (type `end` to generate notes)
3. Run `/sql-query-walkthrough`, learn at least two business problems (type `end` to generate notes)
4. Write or modify at least three SQL queries in `query.sql`, run and view results
5. Ask AI at least one reflection question (e.g., "What techniques did this SQL use?")

When done, your `lab/` directory should contain:
- `business-context.md`
- `schema-notes.md`
- `business-problems.md`
- Your own `query.sql`

### Exercise 2: Independent Exploration

**Your task:** Without using skills, explore a business problem on your own.

1. Open `lab/*_sql_queries.md`, pick a problem you haven't studied
2. Read the problem description, understand the requirements
3. **Try writing the SQL yourself first** (don't look at the answer yet)
4. Run `run_sql.py` and check results
5. Then look at the reference answer, compare your approach
6. Ask AI about anything you don't understand

This exercise is about experiencing "learning without AI guidance"—closer to real work scenarios.

---

## Quick Reference

**Environment Setup:**

```bash
mise install                              # Install tools
mise run venv-create                      # Create virtual environment
mise run inst                             # Install dependencies
.venv/bin/python lab/*_data_generator.py  # Generate data
```

**Running SQL:**

```bash
.venv/bin/python lab/run_sql.py           # Run query.sql
.venv/bin/python lab/run_sql.py -k 10     # Show only first 10 rows
```

**AI Skill Commands:**

```
/sql-learn-industry     # Understand industry background
/sql-explore-schema     # Get familiar with table structure
/sql-query-walkthrough  # Learn business problems and SQL
```

**Key Files:**

- `lab/query.sql` — Your SQL workbench
- `lab/result.md` — Query results
- `lab/*_er_document.md` — Business background document
- `lab/*_sql_queries.md` — Business problems and reference SQL
