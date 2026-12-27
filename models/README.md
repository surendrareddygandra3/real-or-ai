# Trained models

Trained files from Kaggle go here. They are not on GitHub, so keep a second copy on a pen drive or Google Drive.

| Folder or file | What it holds |
|---|---|
| `cnn.pt`, `hybrid.pt` | The two models in the app, since 27 December 2026 from the second round |
| `light/` | The same two models in a light format (ONNX) for the backend |
| `first-round/` | The app models before that, as a backup |
| `second-round/` | The new models that took the new exam. The same files as in the app |
| `trained-20-rounds/` | All 6 trainings of the first round |
| `mixed-second-round/` | All 6 trainings of the second round, mixed with 60% |

To go back to the old models, copy both files from `first-round/` to this folder and make the light models again.

## Light models

The backend uses the light models, because they need no training tools (PyTorch). To make them and compare them with the saved scores:

```powershell
.venv\Scripts\python -m scripts.convert_models
```

```powershell
.venv\Scripts\python -m scripts.check_light_models
```

Checked on 27 December 2026 with 1,186 photos, compressed copies included: all 2,372 answers are the same, and the largest difference in a score is 0.00003.

| Measured on the laptop, without a GPU | Trained models | Light models |
|---|---|---|
| Start and first answer | 7.3 s | **0.7 s** |
| One photo, both models | 0.17 s | **0.11 s** |
| Memory | 450 MB | **240 MB** |
| Size of both files | 40 MB | 40 MB |

The files are not smaller, because they hold the same numbers. What becomes smaller is everything around them. The colour preparation and the corrected confidence are inside each file, and so is the fingerprint of the model that it was made from.

The code that defines the models is in `src/models/`.
