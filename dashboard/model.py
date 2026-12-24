"""Read the archive and keep personal annotations separate from sync files."""

from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
import re
import sqlite3
import subprocess

LANGUAGES = {
    "py": "Python", "js": "JavaScript", "ts": "TypeScript", "java": "Java",
    "cpp": "C++", "cs": "C#", "go": "Go", "rs": "Rust", "kt": "Kotlin",
    "swift": "Swift", "sql": "SQL",
}
SUBMISSION = re.compile(r"submission-[0-9]+\.[a-zA-Z0-9]+")
STATUSES = ("Unknown", "Solved", "Unsolved")
DIFFICULTIES = ("Unknown", "Easy", "Medium", "Hard")
RATINGS = ("Again", "Hard", "Good", "Easy")
INTERVALS = (1, 3, 7, 14, 30, 60)


def advance(step, rating):
    if rating == "Again":
        return 0
    delta = {"Hard": 0, "Good": 1, "Easy": 2}[rating]
    return min(step + delta, len(INTERVALS) - 1)


@dataclass
class Problem:
    key: str
    files: list[Path] = field(default_factory=list)
    status: str = "Unknown"
    difficulty: str = "Unknown"
    history: list[tuple[date, str]] = field(default_factory=list)

    @property
    def topic(self):
        return self.key.split("/")[0]

    @property
    def title(self):
        return self.key.split("/")[1].replace("-", " ").title()

    @property
    def languages(self):
        return sorted({LANGUAGES.get(f.suffix[1:].lower(), "Unknown") for f in self.files})

    def step(self, before=None):
        step = 0
        for day, rating in self.history:
            if before is None or day < before:
                step = advance(step, rating)
        return step

    @property
    def due(self):
        if self.history:
            return self.history[-1][0] + timedelta(days=INTERVALS[self.step()])
        return None


def scan(root):
    problems = {}
    for path in sorted(root.glob("*/*/submission-*")):
        relative = path.relative_to(root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        if not SUBMISSION.fullmatch(path.name) or not path.is_file():
            continue
        if path.is_symlink() or path.parent.is_symlink() or path.parent.parent.is_symlink():
            continue
        key = relative.parent.as_posix()
        problems.setdefault(key, Problem(key)).files.append(path)
    return problems


def archive_days(root, problems):
    """First Git addition per current path. A bulk sync can cover older work."""
    paths = {f.relative_to(root).as_posix() for p in problems.values() for f in p.files}
    try:
        # A shallow boundary looks like a commit adding every file.
        def git(*args):
            return subprocess.check_output(
                ["git", *args], cwd=root, stderr=subprocess.DEVNULL
            ).decode("utf-8", errors="replace")

        if git("rev-parse", "--is-shallow-repository").strip() != "false":
            return {}
        log = git("log", "--reverse", "--no-renames", "--diff-filter=A",
                  "--format=%as", "--name-only", "-z", "--", ".")
    except (OSError, subprocess.CalledProcessError):
        return {}

    days = {}
    # Each commit begins with its ISO author date. -z keeps paths unquoted.
    for token in log.split("\0"):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", token):
            day = date.fromisoformat(token)
        elif (path := token.removeprefix("\n")) in paths:
            days.setdefault(path, day)
    return days


def open_db(root):
    folder = root / ".practice"
    folder.mkdir(mode=0o700, exist_ok=True)
    path = folder / "progress.sqlite3"
    if folder.is_symlink() or path.is_symlink():
        raise ValueError("Refusing to store private progress through a symlink.")
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS labels (
            problem TEXT PRIMARY KEY, status TEXT NOT NULL, difficulty TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reviews (
            problem TEXT NOT NULL, day TEXT NOT NULL, rating TEXT NOT NULL,
            PRIMARY KEY (problem, day)
        );
    """)
    return db


def load(root, db):
    problems = scan(root)
    for key, status, difficulty in db.execute("SELECT problem, status, difficulty FROM labels"):
        if key in problems:
            problems[key].status = status
            problems[key].difficulty = difficulty
    for key, day, rating in db.execute("SELECT problem, day, rating FROM reviews ORDER BY day"):
        if key in problems:
            problems[key].history.append((date.fromisoformat(day), rating))
    return problems


def save(db, problem, today, status, difficulty, action):
    if status not in STATUSES or difficulty not in DIFFICULTIES:
        raise ValueError("Invalid problem labels")
    if action not in (*RATINGS, "Save", "Undo"):
        raise ValueError("Invalid action")
    with db:
        if action == "Undo":
            db.execute("DELETE FROM reviews WHERE problem=? AND day=?",
                       (problem.key, today.isoformat()))
            return
        db.execute("INSERT OR REPLACE INTO labels VALUES (?, ?, ?)",
                   (problem.key, status, difficulty))
        if action in RATINGS:
            db.execute("INSERT OR REPLACE INTO reviews VALUES (?, ?, ?)",
                       (problem.key, today.isoformat(), action))


def queue(problems, today):
    groups = {"Due": [], "New": [], "Upcoming": []}
    for p in sorted(problems.values(), key=lambda p: (p.due or date.min, p.key)):
        if p.due is None:
            groups["New"].append(p)
        elif p.due <= today:
            groups["Due"].append(p)
        else:
            groups["Upcoming"].append(p)
    return groups
