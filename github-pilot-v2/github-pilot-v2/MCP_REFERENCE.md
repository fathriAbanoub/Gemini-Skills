# GitHub Pilot — MCP Tools Reference

This file is loaded when the skill activates. It provides Gemini with a
precise reference for which MCP tools to use in each situation.

---

## Tools Available (GitHub MCP Server)

### Identity & Context
| Tool | Purpose | Key params |
|------|---------|-----------|
| `get_me` | Get authenticated user info | none |

### Repository Operations
| Tool | Purpose | Key params |
|------|---------|-----------|
| `search_repositories` | Find repos by name/owner | `query` |
| `create_repository` | Create new repo | `name`, `private`, `description`, `autoInit` |
| `get_file_contents` | Read file or list dir | `owner`, `repo`, `path` |
| `get_repository_tree` | Full tree of a repo | `owner`, `repo`, `recursive` |
| `push_files` | Push files via API | `owner`, `repo`, `branch`, `files[]`, `message` |
| `list_branches` | List repo branches | `owner`, `repo` |

### Commit Operations
| Tool | Purpose | Key params |
|------|---------|-----------|
| `list_commits` | Get commit history | `owner`, `repo`, `perPage`, `page` |
| `get_commit` | Full commit with diff | `owner`, `repo`, `sha`, `include_diff` |

---

## Conventional Commits Reference

```
feat:     New feature
fix:      Bug fix
refactor: Code change without feature/fix
docs:     Documentation only
style:    Formatting, whitespace (no logic change)
test:     Adding or fixing tests
chore:    Build process, dependencies, tooling
perf:     Performance improvement
ci:       CI/CD changes
```

### Good vs Bad commit messages

❌ Bad:
```
update files
fix stuff
WIP
changes
```

✅ Good:
```
feat(auth): add JWT refresh token rotation

The previous implementation used single-use tokens with no rotation,
leaving sessions vulnerable after token theft. This adds automatic
rotation on each use with a 7-day sliding window. Affects
auth/token.py and middleware/auth_middleware.py.
```

---

## Checking Remote State — Decision Logic

```
git remote -v → has origin?
    NO  → FLOW B (create/find repo)
    YES → extract owner/repo from URL
          ↓
list_commits(owner, repo, perPage=1)
    ERROR (404) → repo doesn't exist → FLOW B
    EMPTY       → safe to push
    HAS COMMITS →
          ↓
        git log --oneline origin/main..HEAD
          AHEAD    → safe to push
          BEHIND   → FLOW E (pull first)
          DIVERGED → warn user, ask
```

---

## Commit History Export — File Format

Save to: `~/Documents/commits/<repo>_<date>.json`

```json
{
  "repo": "owner/repo-name",
  "exported_at": "2025-03-25T14:30:00Z",
  "branch": "main",
  "total_commits": 47,
  "date_range": {
    "from": "2024-01-15T...",
    "to": "2025-03-25T..."
  },
  "commits": [
    {
      "sha": "a1b2c3d4e5f6...",
      "short_sha": "a1b2c3d",
      "message": "feat(api): add rate limiting",
      "author": {
        "name": "Your Name",
        "email": "you@example.com",
        "date": "2025-03-20T10:15:00Z"
      },
      "stats": {
        "total": 45,
        "additions": 38,
        "deletions": 7
      },
      "files": [
        {
          "filename": "src/middleware/rate_limit.py",
          "status": "added",
          "additions": 38,
          "deletions": 0
        }
      ]
    }
  ]
}
```

---

## Security Checklist (Run Before Every Commit)

Scan `git diff HEAD` for these patterns. If found, warn user and exclude:

- `.env` files (unless `.env.example`)
- Any string matching: `sk-`, `ghp_`, `gho_`, `github_pat_`, `Bearer `
- Files named: `secrets.json`, `credentials.json`, `*.pem`, `*.key`, `id_rsa`
- `os.getenv` calls with hardcoded fallback values containing tokens
- `process.env` references with actual token values

**If secrets detected:**
> "⚠️ Potential secret detected in [filename]. I've excluded it from the
> commit. Please move it to .env and add .env to your .gitignore."
