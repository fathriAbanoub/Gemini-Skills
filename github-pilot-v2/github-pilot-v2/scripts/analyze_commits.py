#!/usr/bin/env python3
"""
GitHub Pilot — Commit Analyzer
================================
Reads all JSON files from the commits directory (saved by FLOW F),
analyzes coding patterns, quality trends, project breakdown, and impact,
then produces a markdown report + JSON data file.

Usage:
    python3 analyze_commits.py \
        --commits-dir ~/Documents/commits \
        --output-dir  ~/Documents/commits \
        --username    yourusername
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional


# ── CLI Args ──────────────────────────────────────────────────────────────────

def parse_args():
    p = argparse.ArgumentParser(description="Analyze GitHub commit history")
    p.add_argument("--commits-dir", required=True,
                   help="Directory containing per-repo JSON files")
    p.add_argument("--output-dir", required=True,
                   help="Directory to write analysis output files")
    p.add_argument("--username", required=True,
                   help="GitHub username being analyzed")
    return p.parse_args()


# ── Load all commit JSON files ────────────────────────────────────────────────

def load_all_commits(commits_dir: Path, username: str) -> list[dict]:
    """
    Load every *_YYYY-MM-DD.json file in the commits dir.
    Skip analysis output files (analysis_*.json).
    Returns a flat list of enriched commit dicts with repo name attached.
    """
    all_commits = []
    repo__files = sorted(commits_dir.glob("*_20*.json"))

    for fpath in repo_files:
        if fpath.name.startswith("analysis_"):
            continue
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"  ⚠ Skipping {fpath.name}: {e}", file=sys.stderr)
            continue

        repo_name = data.get("repo", fpath.stem)
        for commit in data.get("commits", []):
            commit["_repo"] = repo_name
            commit["_repo_short"] = repo_name.split("/")[-1] if "/" in repo_name else repo_name
            all_commits.append(commit)

    return all_commits


# ── Parse commit date ─────────────────────────────────────────────────────────

def parse_date(date_str: str) -> Optional[datetime]:
    if not date_str:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(date_str, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    return None


# ── Coding Patterns ───────────────────────────────────────────────────────────

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

def analyze_patterns(commits: list[dict]) -> dict:
    day_counts: Counter = Counter()
    hour_counts: Counter = Counter()
    dates_with_commits: set[str] = set()
    monthly_counts: Counter = Counter()

    for c in commits:
        raw_date = c.get("date") or c.get("author", {}).get("date", "") if isinstance(c.get("author"), dict) else c.get("date", "")
        dt = parse_date(raw_date)
        if not dt:
            continue
        day_counts[DAYS[dt.weekday()]] += 1
        hour_counts[dt.hour] += 1
        dates_with_commits.add(dt.strftime("%Y-%m-%d"))
        monthly_counts[dt.strftime("%Y-%m")] += 1

    # Streak calculation
    sorted_dates = sorted(datetime.strptime(d, "%Y-%m-%d") for d in dates_with_commits)
    current_streak = 0
    longest_streak = 0
    streak = 1

    if sorted_dates:
        for i in range(1, len(sorted_dates)):
            if (sorted_dates[i] - sorted_dates[i - 1]).days == 1:
                streak += 1
                longest_streak = max(longest_streak, streak)
            else:
                streak = 1

        # Current streak: how many consecutive days ending today or yesterday
        today = datetime.now(timezone.utc).replace(tzinfo=None)
        current_streak = 0
        check_date = today
        for _ in range(365):
            ds = check_date.strftime("%Y-%m-%d")
            if ds in dates_with_commits:
                current_streak += 1
                check_date -= timedelta(days=1)
            else:
                break

        longest_streak = max(longest_streak, streak)

    # Average commits per week
    if len(sorted_dates) >= 2:
        total_days = (sorted_dates[-1] - sorted_dates[0]).days or 1
        weeks = max(total_days / 7, 1)
        avg_per_week = round(len(commits) / weeks, 1)
    else:
        avg_per_week = len(commits)

    most_active_day = day_counts.most_common(1)[0] if day_counts else ("N/A", 0)
    most_active_hour = hour_counts.most_common(1)[0] if hour_counts else (0, 0)

    def hour_label(h: int) -> str:
        if h == 0: return "12am"
        if h < 12: return f"{h}am"
        if h == 12: return "12pm"
        return f"{h - 12}pm"

    return {
        "most_active_day": most_active_day[0],
        "most_active_day_count": most_active_day[1],
        "most_active_hour": hour_label(most_active_hour[0]),
        "most_active_hour_count": most_active_hour[1],
        "current_streak_days": current_streak,
        "longest_streak_days": longest_streak,
        "avg_commits_per_week": avg_per_week,
        "total_active_days": len(dates_with_commits),
        "day_distribution": dict(day_counts.most_common()),
        "hour_distribution": {str(k): v for k, v in hour_counts.most_common()},
        "monthly_counts": dict(sorted(monthly_counts.items())),
    }


# ── Project Breakdown ─────────────────────────────────────────────────────────

def analyze_projects(commits: list[dict]) -> dict:
    repo_commits: Counter = Counter()
    repo_last_commit: dict[str, datetime] = {}
    repo_first_commit: dict[str, datetime] = {}
    repo_additions: Counter = Counter()
    repo_deletions: Counter = Counter()

    for c in commits:
        repo = c["_repo_short"]
        repo_commits[repo] += 1

        raw_date = c.get("date") or (c.get("author", {}).get("date", "") if isinstance(c.get("author"), dict) else "")
        dt = parse_date(raw_date)
        if dt:
            if repo not in repo_last_commit or dt > repo_last_commit[repo]:
                repo_last_commit[repo] = dt
            if repo not in repo_first_commit or dt < repo_first_commit[repo]:
                repo_first_commit[repo] = dt

        stats = c.get("stats", {})
        repo_additions[repo] += stats.get("additions", 0)
        repo_deletions[repo] += stats.get("deletions", 0)

    now = datetime.now(timezone.utc)
    dormant_threshold = timedelta(days=90)

    top_repos = []
    dormant_repos = []

    for repo, count in repo_commits.most_common():
        last = repo_last_commit.get(repo)
        first = repo_first_commit.get(repo)
        days_since = (now - last).days if last else 999
        is_dormant = days_since > 90

        entry = {
            "repo": repo,
            "commit_count": count,
            "last_commit": last.strftime("%Y-%m-%d") if last else "unknown",
            "first_commit": first.strftime("%Y-%m-%d") if first else "unknown",
            "days_since_last": days_since,
            "total_additions": repo_additions[repo],
            "total_deletions": repo_deletions[repo],
        }

        if is_dormant:
            dormant_repos.append(entry)
        else:
            top_repos.append(entry)

    return {
        "top_repos": top_repos,
        "dormant_repos": dormant_repos,
        "total_repos": len(repo_commits),
        "active_repos": len(top_repos),
    }


# ── Code Quality Trends ───────────────────────────────────────────────────────

CONVENTIONAL_TYPES = r"^(feat|fix|refactor|docs|style|test|chore|perf|ci|build|revert)(\(.+\))?!?:"
LAZY_PATTERNS = [
    r"^(wip|WIP)$",
    r"^update(d|s)?$",
    r"^fix(es|ed)?$",
    r"^change(s|d)?$",
    r"^misc$",
    r"^stuff$",
    r"^asdf",
    r"^\.$",
    r"^\.+$",
    r"^test$",
    r"^temp$",
]

def analyze_quality(commits: list[dict]) -> dict:
    messages = []
    conventional_count = 0
    lazy_count = 0
    msg_lengths = []

    # Split into early vs recent for trend
    sorted_commits = sorted(
        commits,
        key=lambda c: parse_date(
            c.get("date") or (c.get("author", {}).get("date", "") if isinstance(c.get("author"), dict) else "")
        ) or datetime.min.replace(tzinfo=timezone.utc)
    )

    half = max(len(sorted_commits) // 2, 1)
    early = sorted_commits[:half]
    recent = sorted_commits[half:]

    def score_batch(batch):
        conv = 0
        lazy = 0
        lengths = []
        for c in batch:
            msg = c.get("message", "").strip().split("\n")[0]  # first line only
            if not msg:
                continue
            lengths.append(len(msg))
            if re.match(CONVENTIONAL_TYPES, msg):
                conv += 1
            for pat in LAZY_PATTERNS:
                if re.match(pat, msg, re.IGNORECASE):
                    lazy += 1
                    break
        return conv, lazy, lengths

    early_conv, early_lazy, early_lens = score_batch(early)
    recent_conv, recent_lazy, recent_lens = score_batch(recent)

    total = len(commits)
    for c in commits:
        msg = c.get("message", "").strip().split("\n")[0]
        if not msg:
            continue
        messages.append(msg)
        msg_lengths.append(len(msg))
        if re.match(CONVENTIONAL_TYPES, msg):
            conventional_count += 1
        for pat in LAZY_PATTERNS:
            if re.match(pat, msg, re.IGNORECASE):
                lazy_count += 1
                break

    avg_len = round(sum(msg_lengths) / len(msg_lengths), 1) if msg_lengths else 0
    early_avg_len = round(sum(early_lens) / len(early_lens), 1) if early_lens else 0
    recent_avg_len = round(sum(recent_lens) / len(recent_lens), 1) if recent_lens else 0

    early_conv_pct = round(early_conv / len(early) * 100, 1) if early else 0
    recent_conv_pct = round(recent_conv / len(recent) * 100, 1) if recent else 0

    if recent_conv_pct > early_conv_pct + 5:
        quality_trend = "improving ↑"
    elif recent_conv_pct < early_conv_pct - 5:
        quality_trend = "declining ↓"
    else:
        quality_trend = "stable →"

    len_trend = "↑" if recent_avg_len > early_avg_len + 5 else ("↓" if recent_avg_len < early_avg_len - 5 else "→")

    return {
        "total_commits": total,
        "conventional_commits_pct": round(conventional_count / total * 100, 1) if total else 0,
        "lazy_messages_pct": round(lazy_count / total * 100, 1) if total else 0,
        "avg_message_length": avg_len,
        "message_length_trend": len_trend,
        "quality_trend": quality_trend,
        "early_conventional_pct": early_conv_pct,
        "recent_conventional_pct": recent_conv_pct,
        "sample_good_messages": [
            m for m in messages if re.match(CONVENTIONAL_TYPES, m)
        ][:5],
        "sample_lazy_messages": [
            m for m in messages
            if any(re.match(p, m, re.IGNORECASE) for p in LAZY_PATTERNS)
        ][:5],
    }


# ── Impact Analysis ───────────────────────────────────────────────────────────

def analyze_impact(commits: list[dict]) -> dict:
    scored = []
    for c in commits:
        stats = c.get("stats", {})
        additions = stats.get("additions", 0)
        deletions = stats.get("deletions", 0)
        total_changes = additions + deletions
        msg = c.get("message", "").strip().split("\n")[0]
        short_sha = c.get("short_sha") or c.get("sha", "")[:7]
        repo = c.get("_repo_short", "")

        raw_date = c.get("date") or (c.get("author", {}).get("date", "") if isinstance(c.get("author"), dict) else "")
        dt = parse_date(raw_date)

        scored.append({
            "sha": short_sha,
            "repo": repo,
            "message": msg,
            "additions": additions,
            "deletions": deletions,
            "total_changes": total_changes,
            "date": dt.strftime("%Y-%m-%d") if dt else "unknown",
        })

    scored.sort(key=lambda x: x["total_changes"], reverse=True)
    top_10 = scored[:10]

    # Total lines ever written
    total_additions = sum(c.get("stats", {}).get("additions", 0) for c in commits)
    total_deletions = sum(c.get("stats", {}).get("deletions", 0) for c in commits)

    return {
        "top_commits_by_impact": top_10,
        "total_lines_added": total_additions,
        "total_lines_deleted": total_deletions,
        "net_lines": total_additions - total_deletions,
    }


# ── Date Range ────────────────────────────────────────────────────────────────

def get_date_range(commits: list[dict]) -> tuple[str, str]:
    dates = []
    for c in commits:
        raw = c.get("date") or (c.get("author", {}).get("date", "") if isinstance(c.get("author"), dict) else "")
        dt = parse_date(raw)
        if dt:
            dates.append(dt)
    if not dates:
        return "unknown", "unknown"
    return min(dates).strftime("%Y-%m-%d"), max(dates).strftime("%Y-%m-%d")


# ── Markdown Report ───────────────────────────────────────────────────────────

def build_markdown(username: str, patterns: dict, projects: dict,
                   quality: dict, impact: dict,
                   date_from: str, date_to: str,
                   total_commits: int) -> str:

    lines = []
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines += [
        f"# GitHub Commit Analysis — @{username}",
        f"",
        f"**Generated:** {now_str}  ",
        f"**Date range:** {date_from} → {date_to}  ",
        f"**Total commits analyzed:** {total_commits}  ",
        f"**Repos covered:** {projects['total_repos']}",
        f"",
        "---",
        "",
        "## 🔥 Coding Patterns",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Most active day | **{patterns['most_active_day']}** ({patterns['most_active_day_count']} commits) |",
        f"| Most active hour | **{patterns['most_active_hour']}** ({patterns['most_active_hour_count']} commits) |",
        f"| Current streak | **{patterns['current_streak_days']} days** |",
        f"| Longest streak | **{patterns['longest_streak_days']} days** |",
        f"| Avg commits/week | **{patterns['avg_commits_per_week']}** |",
        f"| Total active days | {patterns['total_active_days']} |",
        "",
        "### Commits by Day of Week",
        "",
    ]

    # Bar chart for days
    max_day = max(patterns["day_distribution"].values()) if patterns["day_distribution"] else 1
    for day in DAYS:
        count = patterns["day_distribution"].get(day, 0)
        bar_len = int((count / max_day) * 20) if max_day else 0
        bar = "█" * bar_len
        lines.append(f"  {day:<12} {bar:<20} {count}")

    lines += [
        "",
        "### Monthly Activity",
        "",
    ]
    monthly = patterns.get("monthly_counts", {})
    if monthly:
        max_month = max(monthly.values()) if monthly else 1
        for month, count in sorted(monthly.items())[-12:]:  # last 12 months
            bar_len = int((count / max_month) * 20) if max_month else 0
            bar = "█" * bar_len
            lines.append(f"  {month}  {bar:<20} {count}")

    lines += [
        "",
        "---",
        "",
        "## 📁 Project Breakdown",
        "",
        f"**Active repos** (committed in last 90 days): {projects['active_repos']}  ",
        f"**Dormant repos** (no commits in 90+ days): {len(projects['dormant_repos'])}",
        "",
        "### Top Repos by Commit Count",
        "",
        "| Repo | Commits | Last Commit | Lines Added | Lines Deleted |",
        "|------|---------|-------------|-------------|---------------|",
    ]

    for r in projects["top_repos"][:10]:
        lines.append(
            f"| `{r['repo']}` | {r['commit_count']} | {r['last_commit']} "
            f"| +{r['total_additions']} | -{r['total_deletions']} |"
        )

    if projects["dormant_repos"]:
        lines += [
            "",
            "### Dormant Repos",
            "",
            "| Repo | Last Commit | Days Since |",
            "|------|-------------|------------|",
        ]
        for r in projects["dormant_repos"]:
            lines.append(f"| `{r['repo']}` | {r['last_commit']} | {r['days_since_last']} days |")

    lines += [
        "",
        "---",
        "",
        "## 📈 Code Quality Trends",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Overall quality trend | **{quality['quality_trend']}** |",
        f"| Conventional commits | **{quality['conventional_commits_pct']}%** of total |",
        f"| Lazy/vague messages | {quality['lazy_messages_pct']}% of total |",
        f"| Avg message length | {quality['avg_message_length']} chars ({quality['message_length_trend']}) |",
        f"| Early period conventional % | {quality['early_conventional_pct']}% |",
        f"| Recent period conventional % | {quality['recent_conventional_pct']}% |",
    ]

    if quality["sample_good_messages"]:
        lines += ["", "**Sample well-formed messages:**", ""]
        for m in quality["sample_good_messages"]:
            lines.append(f"- `{m}`")

    if quality["sample_lazy_messages"]:
        lines += ["", "**Sample messages to improve:**", ""]
        for m in quality["sample_lazy_messages"]:
            lines.append(f"- `{m}`")

    lines += [
        "",
        "---",
        "",
        "## 💥 Impact Analysis",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Total lines ever added | **+{impact['total_lines_added']:,}** |",
        f"| Total lines ever deleted | **-{impact['total_lines_deleted']:,}** |",
        f"| Net lines of code | **{impact['net_lines']:+,}** |",
        "",
        "### Top 10 Highest Impact Commits",
        "",
        "| SHA | Repo | Message | +Lines | -Lines |",
        "|-----|------|---------|--------|--------|",
    ]

    for c in impact["top_commits_by_impact"]:
        msg = c["message"][:55] + "…" if len(c["message"]) > 55 else c["message"]
        lines.append(
            f"| `{c['sha']}` | `{c['repo']}` | {msg} "
            f"| +{c['additions']} | -{c['deletions']} |"
        )

    lines += [
        "",
        "---",
        "",
        f"*Analysis generated by github-pilot skill*",
    ]

    return "\n".join(lines)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()
    commits_dir = Path(args.commits_dir)
    output_dir = Path(args.output_dir)
    username = args.username

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"📂 Loading commit files from {commits_dir}...")
    all_commits = load_all_commits(commits_dir, username)

    if not all_commits:
        print("❌ No commit data found. Run FLOW F first to collect commits.")
        sys.exit(1)

    print(f"✅ Loaded {len(all_commits)} commits")
    print("🔍 Running analysis...")

    patterns = analyze_patterns(all_commits)
    projects = analyze_projects(all_commits)
    quality  = analyze_quality(all_commits)
    impact   = analyze_impact(all_commits)
    date_from, date_to = get_date_range(all_commits)

    # Build full data object
    analysis_data = {
        "username": username,
        "generated_at": datetime.now().isoformat(),
        "date_range": {"from": date_from, "to": to},
        "total_commits": len(all_commits),
        "patterns": patterns,
        "projects": projects,
        "quality": quality,
        "impact": impact,
    }

    # Save JSON
    today = datetime.now().strftime("%Y-%m-%d")
    json_path = output_dir / f"analysis_{today}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(analysis_data, f, indent=2, default=str)

    # Save Markdown
    md_content = build_markdown(
        username, patterns, projects, quality, impact,
        date_from, date_to, len(all_commits)
    )
    md_path = output_dir / f"analysis_{today}.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    print(f"\n✅ Analysis complete")
    print(f"   📄 Markdown: {md_path}")
    print(f"   🗂  JSON:     {json_path}")


if __name__ == "__main__":
    main()
