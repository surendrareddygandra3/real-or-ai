# Data

| Item | What it holds |
|---|---|
| `original/` | Images exactly as they were in the collections. Never edited |
| `prepared/` | Cleaned images, all 256 x 256 JPG. `images.csv` lists them |
| `sources.csv` | One row per image: `file_name`, `label` (`real` or `ai`), `source_or_tool`, `link`, `licence` |
| `trial/` | The 500 images of the small trial (Phase 2) |

Images are not on GitHub because they are too big. Only `sources.csv` is.

## The 20,000 images

| Real photos | Images | AI images | Images |
|---|---|---|---|
| COCO (everyday scenes) | 4,500 | Stable Diffusion 1.5 and XL | 2,000 |
| ImageNet (animals, objects, places) | 3,500 | Flux | 1,500 |
| FFHQ (faces) | 2,000 | Midjourney v6 | 1,500 |
| | | DALL-E 3 | 1,500 |
| | | StyleGAN (faces) | 2,000 |
| | | Kandinsky 2.2 (hidden tool, only for the final test) | 1,500 |

| Collection on Hugging Face | Used for | Licence |
|---|---|---|
| [ai-detection-dataset-v2](https://huggingface.co/datasets/Shanmuk4622/ai-detection-dataset-v2) | COCO, ImageNet, Stable Diffusion, Flux, Kandinsky | Non-commercial |
| [140k-Real-and-Fake-Faces](https://huggingface.co/datasets/TheKernel01/140k-Real-and-Fake-Faces) | FFHQ, StyleGAN | CC. FFHQ is non-commercial |
| [midjourney-v6-llava](https://huggingface.co/datasets/brivangl/midjourney-v6-llava) | Midjourney | MIT |
| [dalle-3-dataset](https://huggingface.co/datasets/OpenDatasets/dalle-3-dataset) | DALL-E 3 | CC0 |

Because of these licences, the images are for study and research only, not for a product that is sold.

## How the images were chosen

- Real photos from COCO and ImageNet have a shorter side of at least 320 pixels.
- 5,000 AI images have a real partner photo of the same scene. The file names show it: `real/coco-000123.png` and `ai/coco-000123-flux.png`.
- Midjourney and DALL-E images are photo-like, not drawings. At most 2 (Midjourney) or 3 (DALL-E) show the same scene.
- Images with the same first two name parts, such as `coco-000123`, belong together and must go to the same part of the dataset.

## Get the images

Run this from the project folder. It downloads 18.7 GB and keeps only the images in the list. If it stops, run it again and it continues:

```powershell
.venv\Scripts\python -m scripts.get_images
```

`sources.csv` is already in the project. To make it again from the collections (about 3 minutes):

```powershell
.venv\Scripts\python -m scripts.choose_images
```

## Seen in samples after the download

To check and fix in the next steps:

| Step | What was seen |
|---|---|
| 3.3 | Some DALL-E 3 images are fantasy scenes or look like drawings, although their descriptions ask for a photo |
| 3.3 | Some Stable Diffusion XL images are blurred or almost empty |
| 3.3 | Some real photos have black borders |
| 3.4 | Sizes differ: faces are 256 x 256, DALL-E and Midjourney 1024 or more, the others 512 x 512 |
| 3.6 | Stable Diffusion XL images often have pale colours. Check that colour or sharpness alone does not give the answer |
