## Development Setup

**Package Manager:** uv (via mise)

**Core Configuration Files:**
- `mise.toml` - Project tasks and tool versions (Python 3.12, uv)
- `pyproject.toml` - Dependencies and project metadata
- `.venv/` - Virtual environment directory

**Available Tasks:**
- `mise run venv-create` - Create Python virtual environment
- `mise run venv-remove` - Remove virtual environment
- `mise run inst` - Install Python dependencies

## SQL Learning Skills (Five-Step Method)

Interactive AI tutors for learning SQL through business scenarios:

| Skill | Step | Purpose | Output |
|-------|------|---------|--------|
| `sql-lab` | Foundation | Understand lab directory structure and workflow | (internal use) |
| `sql-learn-industry` | Step 1 | Learn industry background through interactive Q&A | `lab/business-context.md` |
| `sql-explore-schema` | Step 2 | Explore database schema with AI-run queries | `lab/schema-notes.md` |
| `sql-query-walkthrough` | Step 3 | Walkthrough business problems & SQL queries with annotations | `lab/business-problems.md` |

**Usage:** Type `end` during any session to generate the output document.
