# Backend

The server of the app, made with FastAPI. It receives a photo, asks both models and sends back one main answer, together with the answer of each model.

## Start it

The light models must be in `models/light/` ([how to make them](../models/README.md#light-models)). Then run this in the project folder:

```powershell
.venv\Scripts\python -m backend.main
```

| Address | What you see |
|---|---|
| http://127.0.0.1:8000 | A plain test page: choose a photo and see the answer |
| http://127.0.0.1:8000/docs | A list of all functions, made by FastAPI. It needs the internet |

Press `Ctrl+C` to stop the server. Only this computer can open it.

## Functions

| Function | What it does |
|---|---|
| `POST /api/checks` | Checks one photo, sent as `photo`. Returns the main answer, and the answer and confidence of each model |
| `GET /api/health` | Says `ok` when the server is ready |

A file that is not a photo, is damaged, is larger than 10 MB or is smaller than 256 x 256 pixels gets a clear message. The photo is not saved, and its name is not written in the log.

## The main answer

| Models say | Main answer |
|---|---|
| Both the same, and Model 1 is at least 70% sure | That answer, with the confidence of Model 1 |
| Both the same, but Model 1 is less than 70% sure | Not sure |
| Different answers | Not sure |

"Not sure" comes with the reason and a tip. The rule is in `src/light/main_answer.py`. It is the same rule as in [our tests](../docs/test-proof.md#what-a-user-of-the-app-sees).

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
