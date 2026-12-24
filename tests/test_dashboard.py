from datetime import date, timedelta
from http.client import HTTPConnection
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlencode

from dashboard import model, views


TODAY = date(2026, 1, 30)
KEY = "Data Structures & Algorithms/two-integer-sum"


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.add(KEY + "/submission-0.py")

    def add(self, path):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("raise Exception('<script>')", encoding="utf-8")
        return file

    def test_exact_paths_and_unknown_metadata(self):
        for path in ("submission-2.py", "topic/submission-3.cpp", ".private/x/submission-0.py",
                     "a/b/c/submission-0.py", "a/b/submission-a.rs", "a/b/submission-0.py.bak",
                     "a/b/submission-1", "a/b/other.py"):
            self.add(path)
        self.add("Other/two-integer-sum/submission-12.xyz")
        items = model.scan(self.root)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[KEY].languages, ["Python"])
        self.assertEqual(items["Other/two-integer-sum"].languages, ["Unknown"])
        self.assertEqual((items[KEY].status, items[KEY].difficulty), ("Unknown", "Unknown"))

    def test_skip_symlinks(self):
        self.file.with_name("submission-1.py").symlink_to(self.file)
        (self.root / "linked").symlink_to(self.file.parent.parent, target_is_directory=True)
        self.assertEqual(model.scan(self.root), {KEY: model.Problem(KEY, [self.file])})

    def test_repeated_attempts_and_languages(self):
        self.add(KEY + "/submission-1.py")
        self.add(KEY + "/submission-2.java")
        items = model.scan(self.root)
        self.assertEqual(list(items), [KEY])
        self.assertEqual(items[KEY].languages, ["Java", "Python"])
        self.assertEqual(len(items[KEY].files), 3)
        html = views.dashboard(items, {}, TODAY, "All")
        self.assertIn("3 submissions", html)
        self.assertIn("3 undated", html)
        self.assertIn("Python <b>1</b>", html)

    @unittest.skipUnless(shutil.which("git"), "Git unavailable")
    def test_git_bulk_sync_edits_and_untracked_files(self):
        def git(*args):
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                            "-c", "commit.gpgSign=false", *args], check=True, cwd=self.root,
                           stdout=subprocess.DEVNULL)

        git("init", "-q")
        self.add("Ünicode/another/submission-0.js")
        git("add", ".")
        git("commit", "-m", "bulk", "--date=2025-01-05T00:30:00+10:00")
        self.file.write_text("edited")
        git("commit", "-am", "edit", "--date=2025-01-08T12:00:00Z")
        self.add(KEY + "/submission-1.py")
        days = model.archive_days(self.root, model.scan(self.root))
        self.assertEqual(list(days.values()), [date(2025, 1, 5)] * 2)

    def connect(self):
        db = model.open_db(self.root)
        self.addCleanup(db.close)
        return db

    def test_persistence_correction_and_undo(self):
        db = self.connect()
        p = model.load(self.root, db)[KEY]
        model.save(db, p, TODAY, "Solved", "Medium", "Good")
        db.close()
        db = self.connect()
        reread = model.load(self.root, db)[KEY]
        self.assertEqual((reread.status, reread.difficulty), ("Solved", "Medium"))
        self.assertEqual(reread.due, date(2026, 2, 2))
        model.save(db, p, TODAY, "Solved", "Hard", "Easy")
        p = model.load(self.root, db)[KEY]
        self.assertEqual(p.history, [(TODAY, "Easy")])
        self.assertEqual(p.due, date(2026, 2, 6))
        model.save(db, p, TODAY, "Solved", "Hard", "Undo")
        self.assertIsNone(model.load(self.root, db)[KEY].due)
        self.assertEqual(model.load(self.root, db)[KEY].difficulty, "Hard")

    def test_invalid_input_and_missing_problem_preserve_state(self):
        db = self.connect()
        p = model.load(self.root, db)[KEY]
        model.save(db, p, TODAY, "Unsolved", "Easy", "Save")
        for labels in (("bad", "Easy", "Easy"), ("Solved", "bad", "Save"), ("Solved", "Easy", "bad")):
            with self.assertRaises(ValueError):
                model.save(db, p, TODAY, *labels)
        self.file.unlink()
        self.assertEqual(model.load(self.root, db), {})
        self.add(KEY + "/submission-99.ts")
        p = model.load(self.root, db)[KEY]
        self.assertEqual(p.status, "Unsolved")
        self.assertFalse(p.history)

    def test_module_entry_point(self):
        shutil.copytree(Path(model.__file__).parent, self.root / "dashboard")
        server = subprocess.Popen([sys.executable, "-m", "dashboard", "--port", "0"],
                                  cwd=self.root, stdout=subprocess.PIPE, text=True)
        self.addCleanup(server.stdout.close)
        self.addCleanup(server.wait, timeout=5)
        self.addCleanup(server.terminate)
        url = server.stdout.readline().split()[1].rstrip("/")
        conn = HTTPConnection(url.removeprefix("http://"), timeout=5)
        self.addCleanup(conn.close)

        def request(path, data=None, origin=url):
            conn.request("POST" if data else "GET", path, data,
                         {"Origin": origin, "Content-Type": "application/x-www-form-urlencoded"})
            res = conn.getresponse()
            return res.status, res.read().decode()

        target = views.link(model.Problem(KEY))
        self.assertIn("Start review", request("/")[1])
        self.assertIn("&lt;script&gt;", request(target)[1])
        body = urlencode(dict(status="Solved", difficulty="Easy", action="Good"))
        self.assertEqual(request(target, body, "https://example.org")[0], 403)
        self.assertEqual(request("/problem?id=missing", body)[0], 404)
        self.assertEqual(request(target, body)[0], 303)
        self.assertIn("Upcoming 1", request("/")[1])
        self.add("Another/new/submission-0.rs")
        self.assertIn("2 submissions", request("/")[1])


class ScheduleTests(unittest.TestCase):
    def test_intervals_reset_hold_advance_and_cap(self):
        p = model.Problem(KEY)
        for i, (rating, expected) in enumerate([
            ("Good", 3), ("Hard", 3), ("Good", 7), ("Easy", 30),
            ("Good", 60), ("Easy", 60), ("Again", 1),
        ]):
            day = TODAY + timedelta(days=i)
            p.history.append((day, rating))
            self.assertEqual(p.due, day + timedelta(days=expected))

    def test_due_boundary_and_order(self):
        items = {name: model.Problem(name) for name in ("later", "today", "new", "late")}
        items["later"].history = [(TODAY, "Again")]
        items["today"].history = [(TODAY - timedelta(days=3), "Good")]
        items["late"].history = [(TODAY - timedelta(days=7), "Hard")]
        groups = model.queue(items, TODAY)
        self.assertEqual(groups["Due"], [items["late"], items["today"]])
        self.assertEqual(groups["New"], [items["new"]])
        self.assertEqual(groups["Upcoming"], [items["later"]])
