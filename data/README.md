# Data

| Item | What it holds |
|---|---|
| `original/` | Images exactly as downloaded. Never edited |
| `prepared/` | Cleaned images, all 256 x 256 JPG, in `train/`, `validation/` and `test/`. `images.csv` lists them |
| `sources.csv` | One row per image: `file_name`, `label` (`real` or `ai`), `source_or_tool`, `link`, `licence` |

Images are not on GitHub because they are too big. Only `sources.csv` is.

## Get the trial images

Run these from the project folder. The first one downloads 500 images (about 17 MB):

```powershell
.venv\Scripts\python -m scripts.get_trial_images
.venv\Scripts\python -m scripts.prepare_images
```

The second one leaves out damaged, too-small and repeated images, cuts out the middle square, and splits the images 70 / 15 / 15. A real photo and the AI image made from the same description always go to the same part.
