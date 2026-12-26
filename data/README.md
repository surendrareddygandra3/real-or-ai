# Data

| Item | What it holds |
|---|---|
| `original/` | Images exactly as they were in the collections. Never edited |
| `prepared/` | The good images in one form, in `real/` and `ai/`. Made from `original/` by a program |
| `sources.csv` | One row per image: `file_name`, `label` (`real` or `ai`), `source_or_tool`, `link`, `licence` |
| `left_out.csv` | Images that are not used, each with its reason |
| `trial/` | The 500 images of the small trial (Phase 2) |

Images are not on GitHub because they are too big. Only the two lists, `sources.csv` and `left_out.csv`, are.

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

## Clean the images

The rules are the same for real and AI images, and no file is deleted. Run these in this order:

```powershell
.venv\Scripts\python -m scripts.measure_images
.venv\Scripts\python -m scripts.describe_images
.venv\Scripts\python -m scripts.find_bad_images
```

They take about 4, 21 and 2 minutes on the laptop.

| Reason | How it is found | Left out |
|---|---|---|
| Drawing | CLIP, a free model, finds the image closer to "an oil painting" or "a cartoon" than to "a photo" | 802 |
| Black frame | A black bar with a straight edge at one side | 172 |
| Almost empty | Nearly no details (sharpness below 40) | 21 |
| Copy | Similar fingerprint, and then almost the same pixels | 21 |

Plain scenes, such as a wall or the sky, are kept if they have some detail, because users will upload them too.

| | Downloaded | Kept |
|---|---|---|
| Real | 10,000 | 9,829 |
| AI | 10,000 | 9,155 |

## Give all images the same form

```powershell
.venv\Scripts\python -m scripts.prepare_images
```

The originals differ: faces are 256 x 256 JPG, DALL-E images are PNG files of 1024 x 1024 or more. A model could learn this instead of the signs of AI. So every image is turned into the same form:

1. Turned the right way up, in normal colours.
2. Only the middle square is kept, and made 256 x 256 pixels.
3. Hidden data, such as the camera name, is removed.
4. Saved as JPG with the same quality (95).

The program opens every saved file again and checks all of this. The app prepares a user's photo with the same code.

## Split the images

```powershell
.venv\Scripts\python -m scripts.split_images
```

| Group | Used for | Images | Real | AI |
|---|---|---|---|---|
| `train` | The models learn from these | 11,314 | 5,899 | 5,415 |
| `validation` | Progress after each round, and choosing the best model | 2,418 | 1,267 | 1,151 |
| `test` | The final score | 2,428 | 1,263 | 1,165 |
| `hidden` | Kandinsky 2.2, an AI tool that the models never see, and the matching real photos | 2,824 | 1,400 | 1,424 |

- A real photo and its AI partner are always in the same group. So are images with the same description.
- Every AI tool, except the hidden one, is in `train`, `validation` and `test`.
- The same images give the same split every time. The list is saved in `prepared/images.csv`.
- The closest pictures in different groups were also compared by eye. They are different pictures, not copies.

## Still to fix

| Step | What was seen |
|---|---|
| 3.6 | Stable Diffusion XL images are much softer than the others and have pale colours. Sharpness alone can point them out |
| 3.6 | Most images with little detail are AI images. Balance them, so that a plain photo is not called AI |
