# Backend

The server of the app, made with FastAPI. It receives a photo, asks both models and sends back both answers.

## Start it

The light models must be in `models/light/` ([how to make them](../models/README.md#light-models)). Then run this in the project folder:

```powershell
.venv\Scripts\python -m backend.main
```

| Address | What you see |
|---|---|
| http://127.0.0.1:8000 | A plain test page: choose a photo and see both answers |
| http://127.0.0.1:8000/docs | A list of all functions, made by FastAPI. It needs the internet |

Press `Ctrl+C` to stop the server. Only this computer can open it.

## Functions

| Function | What it does |
|---|---|
| `POST /api/checks` | Checks one photo, sent as `photo`. Returns the answer and confidence of each model |
| `GET /api/health` | Says `ok` when the server is ready |

A file that is not a photo, is damaged, is larger than 10 MB or is smaller than 256 x 256 pixels gets a clear message. The photo is not saved, and its name is not written in the log.

## Files

| File | What it holds |
|---|---|
| `main.py` | Starts the server and loads the models once |
| `photo_check.py` | The photo check |
| `static/test-page.html` | The test page, until the real website is ready |

## Check that the answers are right

With the server running, this sends 200 photos to it and compares the answers with the saved scores:

```powershell
.venv\Scripts\python -m scripts.check_server
```
