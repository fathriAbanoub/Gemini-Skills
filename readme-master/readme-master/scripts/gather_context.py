#!/usr/bin/env python3
"""
README Master — Context Gatherer
Scans the project and writes a structured context file for Gemini to read.
Run from the project root: python3 .gemini/skills/readme-master/scripts/gather_context.py
"""

import os
import json
import sys

# ── Configuration ────────────────────────────────────────────────────────────

OUTPUT_FILE = os.path.join(
    os.path.dirname(__file__), "..", ".context_cache.txt"
)

IGNORE_DIRS = {
    ".git", "__pycache__", "node_modules", "venv", ".venv", "env",
    "dist", "build", ".next", ".nuxt", "coverage", ".pytest_cache",
    ".mypy_cache", ".tox", "eggs", "*.egg-info",
}

IGNORE_FILES = {
    "package-lock.json", "yarn.lock", "poetry.lock", "pnpm-lock.yaml",
    "Pipfile.lock", "Cargo.lock", ".DS_Store", "Thumbs.db",
    ".context_cache.txt",
}

# Extensions to read as source code / config
SOURCE_EXTS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs",
    ".go", ".rs", ".java", ".kt", ".rb", ".php", ".cs", ".cpp", ".c",
    ".swift", ".dart", ".r", ".jl", ".lua", ".ex", ".exs", ".clj",
}

CONFIG_EXTS = {
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
    ".env", ".env.example", ".env.sample",
}

DOC_EXTS = {".md", ".txt", ".rst"}

# How many characters to read per file before truncating
MAX_CHARS_SOURCE = 3000
MAX_CHARS_CONFIG = 2000
MAX_CHARS_DOC    = 1500

# ── Helpers ───────────────────────────────────────────────────────────────────

def should_ignore_dir(name: str) -> bool:
    return name in IGNORE_DIRS or name.startswith(".")

def read_file(path: str, max_chars: int) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read(max_chars + 1)
        if len(content) > max_chars:
            return content[:max_chars] + "\n... [TRUNCATED — file continues]"
        return content
    except Exception as e:
        return f"[UNREADABLE: {e}]"

def rel(path: str) -> str:
    return os.path.relpath(path, ".")

# ── Priority files (always read fully first) ──────────────────────────────────

PRIORITY_FILES = [
    "package.json", "pyproject.toml", "requirements.txt", "setup.py",
    "setup.cfg", "Cargo.toml", "go.mod", "Gemfile", "composer.json",
    "pom.xml", "build.gradle", "CMakeLists.txt",
    ".env.example", ".env.sample",
    "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
    "Makefile", "justfile",
    "README.md", "README.rst", "README.txt",
    "LICENSE", "LICENSE.txt", "LICENSE.md",
]

def collect_priority(sections: list):
    sections.append("═" * 60)
    sections.append("SECTION: PRIORITY METADATA FILES")
    sections.append("═" * 60)
    found_any = False
    for fname in PRIORITY_FILES:
        if os.path.isfile(fname):
            ext = os.path.splitext(fname)[1]
            limit = MAX_CHARS_CONFIG if ext in CONFIG_EXTS else MAX_CHARS_DOC
            content = read_file(fname, limit)
            sections.append(f"\nFILE: {fname}\n{'-'*40}\n{content}\n")
            found_any = True
    if not found_any:
        sections.append("(none found)\n")

# ── Entry point detection ─────────────────────────────────────────────────────

ENTRY_CANDIDATES = [
    "main.py", "app.py", "cli.py", "run.py", "server.py", "index.py",
    "main.js", "index.js", "app.js", "server.js", "cli.js",
    "main.ts", "index.ts", "app.ts", "server.ts", "cli.ts",
    "main.go", "main.rs", "main.java", "Main.java",
    "src/main.py", "src/app.py", "src/index.js", "src/main.js",
    "src/main.ts", "src/index.ts", "src/main.go", "src/main.rs",
    "lib/index.js", "lib/index.ts",
]

def collect_entry_points(sections: list):
    sections.append("═" * 60)
    sections.append("SECTION: ENTRY POINTS")
    sections.append("═" * 60)
    found_any = False
    for candidate in ENTRY_CANDIDATES:
        if os.path.isfile(candidate):
            content = read_file(candidate, MAX_CHARS_SOURCE)
            sections.append(f"\nFILE: {candidate}\n{'-'*40}\n{content}\n")
            found_any = True
    if not found_any:
        sections.append("(no standard entry points detected)\n")

# ── Source file scan ──────────────────────────────────────────────────────────

def collect_source_files(sections: list):
    sections.append("═" * 60)
    sections.append("SECTION: SOURCE FILES")
    sections.append("═" * 60)

    entry_set = {c for c in ENTRY_CANDIDATES if os.path.isfile(c)}
    priority_set = set(PRIORITY_FILES)
    count = 0

    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if not should_ignore_dir(d)]
        for fname in sorted(files):
            if fname in IGNORE_FILES:
                continue
            path = os.path.join(root, fname)
            rpath = rel(path)
            if rpath in entry_set or fname in priority_set:
                continue  # already covered
            ext = os.path.splitext(fname)[1].lower()
            if ext in SOURCE_EXTS:
                content = read_file(path, MAX_CHARS_SOURCE)
                sections.append(f"\nFILE: {rpath}\n{'-'*40}\n{content}\n")
                count += 1

    if count == 0:
        sections.append("(no additional source files found)\n")

# ── Config / env file scan ────────────────────────────────────────────────────

def collect_config_files(sections: list):
    sections.append("═" * 60)
    sections.append("SECTION: CONFIG & ENV FILES")
    sections.append("═" * 60)

    priority_set = set(PRIORITY_FILES)
    count = 0

    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if not should_ignore_dir(d)]
        for fname in sorted(files):
            if fname in IGNORE_FILES:
                continue
            path = os.path.join(root, fname)
            rpath = rel(path)
            if fname in priority_set:
                continue
            ext = os.path.splitext(fname)[1].lower()
            # Also catch dotfiles like .eslintrc, .babelrc
            if ext in CONFIG_EXTS or (fname.startswith(".") and ext == ""):
                try:
                    content = read_file(path, MAX_CHARS_CONFIG)
                    sections.append(f"\nFILE: {rpath}\n{'-'*40}\n{content}\n")
                    count += 1
                except Exception:
                    pass

    if count == 0:
        sections.append("(no additional config files found)\n")

# ── Directory tree ────────────────────────────────────────────────────────────

def build_tree(root=".", prefix="", depth=0, max_depth=3) -> list:
    lines = []
    if depth > max_depth:
        return lines
    try:
        entries = sorted(os.scandir(root), key=lambda e: (e.is_file(), e.name))
    except PermissionError:
        return lines
    entries = [e for e in entries if not should_ignore_dir(e.name)
               and e.name not in IGNORE_FILES]
    for i, entry in enumerate(entries):
        connector = "└── " if i == len(entries) - 1 else "├── "
        lines.append(f"{prefix}{connector}{entry.name}")
        if entry.is_dir():
            extension = "    " if i == len(entries) - 1 else "│   "
            lines.extend(build_tree(entry.path, prefix + extension, depth + 1, max_depth))
    return lines

def collect_tree(sections: list):
    sections.append("═" * 60)
    sections.append("SECTION: PROJECT DIRECTORY TREE")
    sections.append("═" * 60)
    tree_lines = build_tree()
    sections.append(".\n" + "\n".join(tree_lines) + "\n")

# ── Git info ──────────────────────────────────────────────────────────────────

def collect_git_info(sections: list):
    sections.append("═" * 60)
    sections.append("SECTION: GIT METADATA")
    sections.append("═" * 60)

    # Remote URL (repo name / owner)
    try:
        import subprocess
        remote = subprocess.check_output(
            ["git", "remote", "get-url", "origin"],
            stderr=subprocess.DEVNULL, text=True
        ).strip()
        sections.append(f"Remote URL: {remote}")
    except Exception:
        sections.append("Remote URL: (not a git repo or no remote)")

    # Latest tag (version)
    try:
        import subprocess
        tag = subprocess.check_output(
            ["git", "describe", "--tags", "--abbrev=0"],
            stderr=subprocess.DEVNULL, text=True
        ).strip()
        sections.append(f"Latest Tag: {tag}")
    except Exception:
        sections.append("Latest Tag: (none)")

    sections.append("")

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("🔍 README Master — scanning project...")

    sections = []
    sections.append("README MASTER CONTEXT CACHE")
    sections.append(f"Generated from: {os.path.abspath('.')}\n")

    collect_git_info(sections)
    collect_priority(sections)
    collect_entry_points(sections)
    collect_config_files(sections)
    collect_source_files(sections)
    collect_tree(sections)

    output = "\n".join(sections)
    out_path = os.path.normpath(OUTPUT_FILE)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(output)

    size_kb = os.path.getsize(out_path) / 1024
    print(f"✅ Context written to: {out_path} ({size_kb:.1f} KB)")
    print("👉 Gemini will now read this file and generate your README.")

if __name__ == "__main__":
    main()
