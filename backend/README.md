# Backend

The server of the app, made with FastAPI. It receives a photo, asks both models and sends back one main answer, together with the answer of each model.

## Start it

The light models must be in `models/light/` ([how to make them](../models/README.md#light-models)). Then run this in the project folder:

```powershell
.venv\Scripts\python -m backend.main
```

| Address | What you see |
|---|---|
| http://127.0.0.1:8000 | The website. Build it first: `npm --prefix frontend ci`, then `npm --prefix frontend run build` |
| http://127.0.0.1:8000/docs | A list of all functions, made by FastAPI. It needs the internet |

Press `Ctrl+C` to stop the server. Only this computer can open it.

## Functions

| Function | What it does |
|---|---|
| `POST /api/accounts` | Creates an account and logs in. Returns the recovery code, only this one time |
| `POST /api/login`, `POST /api/logout` | Log in and out |
| `POST /api/recover` | Sets a new password with the recovery code, and returns a new code |
| `GET /api/account`, `PATCH /api/account` | Reads the name and email, or changes the name |
| `PUT /api/account/password` | Changes the password. The old one is needed |
| `POST /api/account/recovery-code` | Gives a new recovery code. The password is needed |
| `POST /api/account/delete` | Deletes the account with all checks and photos. The password is needed |
| `POST /api/checks` | Checks one photo, sent as `photo`, and saves the check. Returns the main answer, and the answer and confidence of each model |
| `GET /api/checks` | The history, newest first. `search` looks in the file names, `answer` is `ai`, `real` or `not_sure`, and `page` counts from 1 |
| `GET /api/checks/{id}` | Opens a saved check |
| `GET /api/checks/{id}/photo` | The photo of a saved check |
| `GET /api/checks/{id}/report` | Downloads the PDF report. `utc_minutes` is the time zone of the user, for example 330 for India |
| `PUT /api/checks/{id}/feedback` | Saves if the user thinks the answer was right. `feedback` is `right` or `wrong` |
| `DELETE /api/checks/{id}` | Deletes a check and its photo |
| `DELETE /api/checks` | Deletes the whole history of the user |
| `GET /api/checks/{id}/areas/{model}` | Marks the parts of a photo that affected one model most (`model` is `cnn` or `hybrid`). The first time it takes some seconds, so the website asks for it after the answer. Then the result is saved |
| `GET /api/scores` | The real scores of our tests, for everybody |
| `GET /api/health` | Says `ok` when the server is ready |

The photo functions work only for users who are logged in.

## Which files work

| File | What happens |
|---|---|
| JPG, PNG, WebP, HEIC (iPhone), AVIF, BMP, GIF without movement | Works |
| More than 10 MB, or more than 64 million pixels | Refused. The size is checked before the photo is opened |
| Less than 256 x 256 pixels | Refused |
| Moving pictures, videos, documents, damaged photos | Refused |

Each refused file gets a clear message and is not saved. Uploads that are much too big are stopped while they arrive, also before the login. The name of a photo is never written in the log. After an unexpected error the user sees a short text, and the technical details are only in the log.

## Accounts

The accounts are in `storage/app.db`, a small SQLite file that the server makes at the first start. It is private and never on GitHub.

| Danger | Protection |
|---|---|
| Somebody copies the database | Passwords are scrambled with Argon2id. Recovery codes and login keys are scrambled too |
| Somebody guesses a password or recovery code | After 5 wrong tries for one email, or 30 from one address, they must wait 15 minutes |
| Somebody wants to know who has an account | A wrong email and a wrong password get the same message, in the same time |
| Another website acts for a user | The login cookie works only on our own website, and requests from other websites are refused |
| A script in the page steals the login | Scripts cannot read the login cookie |
| Somebody knows the old password | After a new password, all other browsers are logged out |

- A password needs 8 to 128 characters. Very common passwords are refused.
- A login ends after 30 days, or after logging out.
- The recovery code has 20 random characters. It works once, and then the user gets a new one.
- The log has no names, emails, passwords or codes.
- Creating an account shows if an email has one already. Without an email service this cannot be avoided, so the number of new accounts from one address is limited.

## Saved checks

Each check belongs to one user. For everybody else it looks as if it does not exist.

The photos are in `storage/photos/`, with two files for each check:

- **A small copy** to look at, at most 1280 pixels wide or high. The original is not kept.
- **The square that the models saw,** so that the important parts are exactly right, also later.

Both files hold only the picture itself. Hidden details, such as the place where the photo was taken, are not saved. Deleting a check deletes its photo too.

## The PDF report

One A4 page with the photo, the main answer, both models and their important parts. Square, wide and tall photos all fit on it.

The report uses the fonts of Windows. File names in Indian languages, Chinese, Japanese and Korean show correctly. On a computer without these fonts, the report still works, but such letters are shown as "?".

## The main answer

| Models say | Main answer |
|---|---|
| Both the same, and Model 1 is at least 70% sure | That answer, with the confidence of Model 1 |
| Both the same, but Model 1 is less than 70% sure | Not sure |
| Different answers | Not sure |

"Not sure" comes with the reason and a tip. The rule is in `src/light/main_answer.py`. It is the same rule as in [our tests](../docs/test-proof.md#what-a-user-of-the-app-sees).

## The important parts of a photo

A grey square covers one part of the photo at a time, in 81 places. If a model is then much less sure of its answer, that part was important. The result is a grid of 10 x 10 cells, from 0 to 1.

- **It does not prove that a part is fake.** It only shows what the model used.
- **The models see only the middle of a photo:** a square with 83% of the shorter side. The website gets the position of this square.
- If no part changes the confidence by 5 points or more, `clear` is false and the website marks nothing.
- Only the strongest parts are marked: those with at least half of the strongest effect.

**Checked on 27 December 2026** with 20 validation photos and both models. For 23 of the 40 results one part was clearly important. In all 23, covering the marked parts changed the answer more than covering random parts of the same size. By eye, the marks are often on plain corners or edges, and not on something that a person would call a mistake.

## Files

| File | What it holds |
|---|---|
| `main.py` | Starts the server and loads the models once |
| `accounts.py` | Accounts, login and recovery code |
| `secret_values.py` | Makes and compares scrambled passwords, codes and keys |
| `safety.py` | Limits wrong tries and uploads, refuses other websites, tells the browser to be strict, and explains errors |
| `scores.py` | The scores of our tests |
| `database.py` | The tables of the database |
| `photo_check.py` | The photo check |
| `history.py` | The saved checks |
| `report.py` | The download of the PDF report |
| `report_page.py` | Draws the page of the report |
| `photo_store.py` | Saves and deletes the photos |
| `important_areas.py` | The important parts of a photo |
| `website.py` | Sends the finished website, so that the app has one address |

## Check that the answers are right

This starts the server with an empty database, sends 200 photos to it and compares the answers with the saved scores:

```powershell
.venv\Scripts\python -m scripts.check_server
```

## Check that many users can work at the same time

This starts a server with an empty database and 8 users. Each one signs up, checks photos, opens them, downloads a report and deletes the account. It looks for errors and for mix-ups between the users:

```powershell
.venv\Scripts\python -m scripts.check_many_users
```
