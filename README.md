# NeetCode Solutions — @vmemphis1

> Synced automatically from [NeetCode.io](https://neetcode.io) · Repository: `neetcode-submissions`

---

## Local progress dashboard

Run this from the repository root with Python 3.10+ (standard library only).

```sh
python3 -m dashboard
```

Open **http://127.0.0.1:8765/** in your browser. Use the printed address
exactly, including `127.0.0.1`. If the port is busy, run
`python3 -m dashboard --port 8766`. Stop with Ctrl+C. No login, API key,
package installation or separate data refresh command is needed.

### Read the dashboard

- **Problems** counts distinct `<topic-folder>/<problem-id>` paths in the
  working tree. **Submissions** counts matching files under those paths,
  including uncommitted files. Refresh after syncing or adding files.
  Hidden directories, symlinks and other filename patterns are ignored.
- Topic comes from the folder. A problem counts once per language, so
  language totals can exceed the problem count. Unrecognized extensions
  appear as **Unknown**. To add an extension, update `LANGUAGES` in
  [dashboard/model.py](dashboard/model.py) and the table below.
- Synced source files don't establish acceptance or difficulty. Both start
  **Unknown**. Open a problem and use **Save labels** to set them without
  logging a review. Only problems marked **Solved** count as solved.
- **Activity** shows 14 days, with a full table under **Full history**.
  Git additions use the first addition's author date for each current
  submission path. Bulk sync dates may be later than practice. Missing
  history, shallow clones and untracked paths show as undated. Reviews
  use the computer's local calendar day.

### Review from memory

**Start review** chooses the oldest due problem, then a new one, breaking
ties by path. You can also open any queue entry and expand a submission
to check your code. The dashboard displays source as text and never runs it.

Rate recall to save the labels and schedule a review from today.
The intervals are **1, 3, 7, 14, 30, 60 days**, starting at the 1-day step.
**Again** resets to 1 day, **Hard** keeps the step, **Good** advances one,
and **Easy** advances two, capped at 60 days. The buttons show the resulting
interval. A second rating on the same day replaces the first.
**Undo today's review** removes that rating and keeps the saved labels.

### Keep progress private

The dashboard listens only on IPv4 loopback. Use it on a trusted machine.
Local applications and other users on that machine could access the running
server. Don't expose or forward the port.

Labels and reviews live in `.practice/progress.sqlite3` in this checkout.
Git ignores the entire `.practice/` folder. Stop the server before copying it
to a private backup or restoring it. A fresh clone starts empty. To reset,
stop the server and move the folder outside the repository. Records for a
removed path stay in the database and reappear if that path returns.
Renaming a problem folder gives it a new identity.

Run the tests with `python3 -m unittest discover -s tests -v`. They use
temporary archives and databases.

---

## What is this?

[NeetCode.io](https://neetcode.io) is a coding interview preparation platform featuring curated problems, video solutions, and an in-browser code editor. This repository is automatically populated with your accepted (or all) solutions using the **GitHub Sync** feature.

---

## How GitHub Sync works

1. **Connect your GitHub account** on [neetcode.io/profile/github](https://neetcode.io/profile/github).
2. **Auto-commit** — every time you submit a solution on NeetCode, it is pushed here automatically (configurable by status).
3. **Bulk Sync** — push all your past solutions at once from the GitHub settings page.
4. **Manual sync** — from the submission history panel on any problem page, sync or remove individual submissions.

---

## Repository structure

Solutions are organized by topic folder, then problem ID. Each submission is stored as a separate file:

```
<topic-folder>/
  <problem-id>/
    submission-0.<ext>   ← first submission
    submission-1.<ext>   ← second submission
    ...
```

**Example:**
```
Data Structures & Algorithms/two-integer-sum/submission-0.py
Data Structures & Algorithms/binary-search/submission-0.ts
Python For Beginners/python-hello-world/submission-0.py
```

---

## Supported languages

| Language | Extension |
|---|---|
| Python | `.py` |
| JavaScript | `.js` |
| TypeScript | `.ts` |
| Java | `.java` |
| C++ | `.cpp` |
| C# | `.cs` |
| Go | `.go` |
| Rust | `.rs` |
| Kotlin | `.kt` |
| Swift | `.swift` |
| SQL | `.sql` |

---

## Settings

Manage your sync preferences at [neetcode.io/profile/github](https://neetcode.io/profile/github):

- **Auto-commit toggle** — enable or disable automatic commits on submission
- **Status filter** — sync all submissions or accepted only
- **Rename repository** — rename this repo or start fresh with a new one
- **Bulk Sync** — push all past solutions at once (rate-limited)

---

*Generated by [NeetCode GitHub Integration](https://neetcode.io)*
