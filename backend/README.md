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
| `POST /api/areas` | Marks the parts of a photo that affected one model most (`model` is `cnn` or `hybrid`). It takes some seconds, so the website asks for it after the answer |
| `GET /api/health` | Says `ok` when the server is ready |

A file that is not a photo, is damaged, is larger than 10 MB or is smaller than 256 x 256 pixels gets a clear message. The photo is not saved, and its name is not written in the log.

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
| `photo_check.py` | The photo check |
| `important_areas.py` | The important parts of a photo |
| `static/test-page.html` | The test page, until the real website is ready |

## Check that the answers are right

With the server running, this sends 200 photos to it and compares the answers with the saved scores:

```powershell
.venv\Scripts\python -m scripts.check_server
```
