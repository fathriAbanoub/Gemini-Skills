# README Master — Template Reference

This file is a reference for the skill. Gemini does not use this as a
fill-in-the-blanks template — it uses it as a structural guide while
writing from the actual project context gathered by `gather_context.py`.

---

## Badge Patterns

```markdown
![License](https://img.shields.io/badge/license-MIT-blue)
![Version](https://img.shields.io/badge/version-1.0.0-brightgreen)
![Python](https://img.shields.io/badge/python-3.9+-blue?logo=python)
![Node](https://img.shields.io/badge/node-18+-green?logo=node.js)
![Docker](https://img.shields.io/badge/docker-ready-2496ED?logo=docker)
![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen)
```

## Section Order (canonical)

1. Title + badges + one-liner
2. Table of Contents
3. Features
4. Demo / Screenshot
5. Prerequisites
6. Installation
7. Usage (Basic → Advanced)
8. Configuration (env vars table)
9. Project Structure
10. API Reference *(REST APIs only)*
11. Testing
12. Deployment *(if applicable)*
13. Roadmap
14. Contributing
15. License

## Env Var Table Pattern

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `DATABASE_URL` | PostgreSQL connection string | ✅ Yes | — |
| `PORT` | HTTP server port | No | `3000` |
| `LOG_LEVEL` | Logging verbosity | No | `info` |

## Project Structure Pattern

```
my-project/
├── src/
│   ├── index.ts          # Application entry point
│   ├── routes/           # Express route handlers
│   ├── models/           # Database models
│   └── utils/            # Shared utilities
├── tests/                # Jest test suite
├── .env.example          # Environment variable template
├── Dockerfile            # Container definition
└── package.json          # Dependencies & scripts
```

## CLI Usage Pattern

```
my-tool [command] [options]

Commands:
  init        Initialize a new project
  build       Compile the project
  serve       Start the development server

Options:
  -h, --help      Show help
  -v, --version   Show version
  --port <n>      Port to listen on (default: 3000)
  --config <path> Path to config file
```

## Contributing Section Pattern

```markdown
## 🤝 Contributing

Contributions are welcome! Here's how to get started:

```bash
# 1. Fork the repo and clone your fork
git clone https://github.com/YOUR_USERNAME/REPO.git

# 2. Create a feature branch
git checkout -b feature/amazing-feature

# 3. Install dev dependencies
npm install   # or: pip install -r requirements-dev.txt

# 4. Make your changes and run tests
npm test      # or: pytest

# 5. Commit with a descriptive message
git commit -m "feat: add amazing feature"

# 6. Push and open a Pull Request
git push origin feature/amazing-feature
```

Please read [CONTRIBUTING.md](./CONTRIBUTING.md) if it exists.
```
