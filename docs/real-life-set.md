# Real-life set

Everyday images like the ones users upload. They are used only for the final test, never for training.

| Part | Folder in `data/real-life/` |
|---|---|
| 93 public phone photos: 10 of each type, but only 3 photos of people | `phone/01-home` to `phone/10-random` |
| AI images, 50 prompts in Z-Image-Turbo and the same 50 in FLUX.2 klein | `ai/z-image-turbo`, `ai/flux2-klein` |
| Compressed copies of all of them | `shared` |

- The phone photos come from [Wikimedia Commons](https://commons.wikimedia.org). `data/phone_photos.csv` lists the page, photographer, licence and phone of each photo. The original file of each photo names the phone, and photos from editing programs were left out. The versions with a width of up to 1920 pixels are used, because the website asks programs not to take the originals.
- [Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) and [FLUX.2 klein](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) are free AI tools (Apache 2.0 licence) that are not in the training images. `notebooks/real_life_images.ipynb` makes the images on Kaggle.
- The compressed copies are made by a program: at most 1600 pixels on the longest side, JPG quality 70. This is similar to what chat apps do, but the copies were not sent through a real chat app.
- Own photos can be added in `phone/00-new`, and images from ChatGPT or Gemini in `ai/chatgpt` and `ai/gemini`. The images are not on GitHub.

Download the photos, then make the copies and check everything:

```powershell
.venv\Scripts\python -m scripts.get_phone_photos
.venv\Scripts\python -m scripts.check_real_life
```

## Prompts for the AI images

### Home and rooms
1. Casual phone photo of a small Indian living room with a brown sofa, a ceiling fan and afternoon light from the window
2. Phone photo of a slightly messy bedroom with an unmade bed, a phone charger and clothes on a chair
3. Phone photo of a simple home kitchen with steel vessels on the shelf and a gas stove
4. Phone photo of a study table in a student hostel room with books, a laptop and a water bottle
5. Phone photo of a house balcony with clothes drying on a rope and two plant pots

### Plain things
1. Phone photo of a plain cream-coloured wall with a small crack, normal indoor light
2. Close phone photo of a grey tiled floor with a little dust
3. Phone photo of a closed brown wooden door with a steel handle
4. Phone photo of a clear blue sky with one small cloud
5. Phone photo of a plain white ceiling with a tube light

### Streets and buildings
1. Phone photo of a busy Indian street with auto rickshaws, shops and electric wires
2. Phone photo of a three-floor college building with trees in front, cloudy day
3. Phone photo of an empty village road with fields on both sides
4. Phone photo of a bus stop with a few people standing far away
5. Phone photo of an apartment building taken from the street below

### Food
1. Phone photo of a plate of dosa with chutney and sambar on a steel plate
2. Phone photo of chicken biryani in a restaurant bowl, taken from above
3. Phone photo of a cup of tea and biscuits on a small table
4. Phone photo of cut fruit on a white plate, kitchen light
5. Phone photo of a half-eaten pizza in an open box

### Pets, plants and nature
1. Phone photo of a brown street dog sleeping on the ground in the shade
2. Phone photo of a cat sitting on a motorcycle seat
3. Phone photo of a hibiscus flower in a home garden, close view
4. Phone photo of coconut trees near a river in the evening
5. Phone photo of a cow standing beside a road

### Selfies
1. Casual selfie of a young Indian man with short hair in a classroom, not looking perfect
2. Casual selfie of a young Indian woman with glasses outdoors, bright sunlight
3. Mirror selfie of a man in a t-shirt holding a phone, home bathroom
4. Selfie of an adult man wearing a helmet pushed up, sitting on a scooter
5. Selfie of a middle-aged woman in a saree at a family function

### Objects on a table
1. Phone photo of keys, a wallet and earphones on a wooden table
2. Phone photo of an old laptop and a mouse on a desk, taken from the side
3. Phone photo of a steel water bottle and a notebook on a bench
4. Phone photo of a pair of used white sports shoes on the floor
5. Phone photo of medicine strips and a glass of water on a table

### Dark and night
1. Phone photo of a street at night with one yellow street light, grainy
2. Phone photo of a dark room with light coming only from a TV
3. Phone photo of a night market with small bulbs, slightly noisy
4. Phone photo of the moon above houses at night
5. Phone photo of a parked car at night with weak light

### Blurry or moving
1. Blurry phone photo of a motorcycle passing on a road, motion blur
2. Phone photo of a child's toy car moving on the floor, out of focus
3. Shaky phone photo taken from a moving bus window
4. Blurry phone photo of a ceiling fan spinning
5. Phone photo of people dancing at a wedding, motion blur, low light

### Random
1. Phone photo of a handwritten notebook page on a desk
2. Phone photo of a temple entrance with shoes left outside
3. Phone photo of a railway platform with a train arriving
4. Phone photo of a cricket bat and ball on dry grass
5. Phone photo of a puddle on the road after rain
