# Dataset report

The dataset has **16,213 images**: 8,151 real photos and 8,062 AI images from 7 tools. We collected 20,000 and left out 3,787. A separate **real-life set** shows how the app will do with everyday phone photos.

![Bar charts of the images from each source and in each group](images/dataset-images.png)

- **Training** (10,189 images) teaches the models, **validation** helps us choose the best one, and **test** gives the final score.
- **Hidden tool** is Kandinsky 2.2 with matching real photos. The models never see this tool before the final test.
- A real photo and the AI image of the same scene are always in the same group, so no answer leaks into the test.

## What was left out

| Reason | Images |
|---|---|
| Drawings and cartoons | 802 |
| Black frame around the picture | 172 |
| Almost empty | 21 |
| Copies of another image | 21 |
| Good images, removed to balance sharp and soft images between real and AI | 2,771 |
| **Total** | **3,787** |

All images then got the same form: middle square, 384 x 384 pixels, same JPG quality, no hidden data.

## Is the dataset fair?

A simple program guessed "real" or "AI" without seeing the picture, only from simple numbers about it. **A score of 50 is pure guessing, so close to 50 is good.**

![Bar charts of the guessing scores for the test group and the hidden tool](images/dataset-cheat-test.png)

- No single number gives the answer away in the test group.
- **Fine detail is a weak point: 75.4.** Many real photos were enlarged before we got them, so their finest details are weaker.
- In training, every image is resized and most are compressed at random. This lowers the fine-detail score to 62.6.
- The models must score far above these numbers to prove that they look at the picture.

## Real-life set

| Part | Images |
|---|---|
| Public phone photos: homes, walls, streets, food, pets, objects, dark and blurry photos | 93 |
| New AI images from FLUX.2 klein and Z-Image-Turbo, which are not in the training images | 100 |
| Compressed copies of all of them, similar to photos from chat apps | 193 |

![Six real phone photos above six AI images of similar things](images/dataset-examples.jpg)

These images are only for the final test, never for training.

## Limits

- **No face swaps.** The AI images are made completely by AI. Videos and photos where only the face was changed are not covered.
- **The AI face photos in training come from StyleGAN**, an older tool. The other tools were not chosen for faces. Faces from newer tools may be harder to detect.
- **Few people in the real-life set.** Only 3 of the 93 phone photos are photos of a person, so the score for that type will say little.
- **The compressed copies were made by a program**, not sent through a real chat app.
- **Study and research only.** Some collections do not allow commercial use.

## Sources

Links, licences and all steps are in the [data guide](../data/README.md) and the [real-life set guide](real-life-set.md). Every image has its link in `data/sources.csv` or `data/phone_photos.csv`.

Real photos in the examples, cut to a square: [street](https://commons.wikimedia.org/wiki/File:West_maitland_street,_Edinburgh.jpg) by Rose Abrams ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)), [food](https://commons.wikimedia.org/wiki/File:Dennys.jpg) by Jamie Davies ([CC BY 2.0](https://creativecommons.org/licenses/by/2.0/)), [door](https://commons.wikimedia.org/wiki/File:Las_Vegas,_Nevada_-_Silver_Sevens_exit_door_to_stairs.jpg) by Alexis Jazz ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [object](https://commons.wikimedia.org/wiki/File:Okinawa_Tea_Factory_Assam.jpg) by Daiji Hirata ([CC BY 2.0](https://creativecommons.org/licenses/by/2.0/)), [train](https://commons.wikimedia.org/wiki/File:RZD_ET2M-143_2023-10_Torzhok_railway_station_1696180927.jpg) by Artyom Svetlov ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [temple](https://commons.wikimedia.org/wiki/File:Bhaktapur_Temple_%28Naythpola%29.jpg) by Freelanceer ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)).

To make the charts again: `.venv\Scripts\python -m scripts.make_dataset_charts`
