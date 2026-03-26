#!/usr/bin/env python3
"""
Gitignore Generator — Context Gatherer
Detects project tech stack and directory structure.
"""

import os

# Always write output next to the script, not into the project
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "..", ".context_cache.txt")

# Signatures to look for
SIGNATURES = {
    "Node.js": ["package.json", "yarn.lock", "pnpm-lock.yaml"],
    "Python": ["requirements.txt", "pyproject.toml", "setup.py", "Pipfile", "venv", ".venv"],
    "Go": ["go.mod", "go.sum"],
    "Rust": ["Cargo.toml", "Cargo.lock"],
    "Java": ["pom.xml", "build.gradle", "gradlew"],
    "Ruby": ["Gemfile", "Rakefile"],
    "PHP": ["composer.json", "artisan"],
    "DotNet": ["*.csproj", "*.sln", "nuget.config"],
    "Swift": ["Package.swift", "*.xcodeproj"],
}

# Common directories that should be ignored if they exist
COMMON_IGNORE_DIRS = [
    "node_modules", "venv", "__pycache__", "dist", "build", "target", 
    ".next", "out", "bin", "obj", "vendor"
]

def detect_tech_stack(root_dir):
    detected = set()
    
    # 1. Scan top level
    top_entries = os.listdir(root_dir)
    all_files = list(top_entries)
    
    # 2. Scan one level deep to detect nested project files (e.g. *.csproj in src/)
    for entry in top_entries:
        sub_path = os.path.join(root_dir, entry)
        # Skip noise directories to save cycles
        if os.path.isdir(sub_path) and not entry.startswith('.') and entry not in ['node_modules', 'venv', 'build', 'dist', 'target']:
            try:
                sub_files = os.listdir(sub_path)
                # Store relative paths for matching
                all_files += [os.path.join(entry, f) for f in sub_files]
            except PermissionError:
                continue

    # 3. Match signatures
    for f in all_files:
        basename = os.path.basename(f)
        for tech, signatures in SIGNATURES.items():
            for sig in signatures:
                if sig.startswith("*"):
                    # Explicit wildcard handling
                    if basename.endswith(sig[1:]):
                        detected.add(tech)
                else:
                    # Exact match
                    if basename == sig:
                        detected.add(tech)

    return detected, top_entries

def scan_directory_structure(root_dir, max_depth=2):
    structure = []
    for root, dirs, files in os.walk(root_dir):
        depth = root[len(root_dir):].count(os.sep)
        if depth > max_depth:
            continue
            
        # Filter out hidden directories and common noise for the report
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', 'venv', '.git']]
        
        relpath = os.path.relpath(root, root_dir)
        if relpath == ".":
            continue
        structure.append(relpath)
    
    return structure

def check_existing_gitignore(root_dir):
    path = os.path.join(root_dir, ".gitignore")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read(2000) # Truncate to prevent token bloat
        except Exception:
            return None
    return None

def main():
    root_dir = os.getcwd()
    
    sections = []
    
    # 1. Tech Stack Detection
    tech_stack, top_files = detect_tech_stack(root_dir)
    sections.append("═══════════════════════════\nSECTION: DETECTED TECHNOLOGIES\n═══════════════════════════")
    sections.append("\n".join(f"- {t}" for t in tech_stack) if tech_stack else "None detected")
    
    # 2. Root Files
    sections.append("\n═══════════════════════════\nSECTION: ROOT FILES\n═══════════════════════════")
    sections.append("\n".join(top_files))

    # 3. Directory Structure (to identify build artifacts)
    sections.append("\n═══════════════════════════\nSECTION: DIRECTORY STRUCTURE (Max Depth 2)\n═══════════════════════════")
    dirs = scan_directory_structure(root_dir)
    sections.append("\n".join(dirs) if dirs else "Empty project")

    # 4. Existing ignorable directories present in project
    sections.append("\n═══════════════════════════\nSECTION: IGNORABLE DIRS FOUND\n═══════════════════════════")
    present_ignorables = [d for d in COMMON_IGNORE_DIRS if os.path.isdir(os.path.join(root_dir, d))]
    sections.append("\n".join(present_ignorables) if present_ignorables else "None found")

    # 5. Existing .gitignore content
    existing_content = check_existing_gitignore(root_dir)
    sections.append("\n═══════════════════════════\nSECTION: EXISTING .GITIGNORE\n═══════════════════════════")
    sections.append(existing_content if existing_content else "No existing .gitignore found.")

    output = "\n".join(sections)
    
    out_path = os.path.normpath(OUTPUT_FILE)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(output)
    
    print(f"✅ Context written to: {out_path}")

if __name__ == "__main__":
    main()
