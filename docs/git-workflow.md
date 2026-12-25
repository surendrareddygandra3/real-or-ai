# Git workflow

`main` always holds reviewed, working code. Nobody commits to it directly.

## Branch names

| Type of work | Name | Example |
|---|---|---|
| New feature or important task | `feature/short-name` | `feature/project-setup` |
| Fixing a bug | `bug/short-name` | `bug/wrong-image-size` |

Use small letters and hyphens. One branch does one task.

## Steps

1. Update `main`: `git switch main`, then `git pull`
2. Create the branch: `git switch -c feature/short-name`
3. Work in small commits with clear messages, such as `Add logging with run IDs`
4. Run the tests and `ruff`
5. Push: `git push -u origin feature/short-name`
6. Raise a merge request (GitHub calls it a pull request) from the branch to `main`
7. Review it, then merge it
8. Delete the merged branch and go back to step 1

## Who does what

| Task | Who |
|---|---|
| Create branches, commit, push, pull | Whoever does the task, and says so each time |
| Raise, review and accept merge requests | Project owner |

## Never commit

Passwords, keys, `.env` files, images, trained models or logs. `.gitignore` blocks the usual ones.
