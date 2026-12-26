# Real-life set

100 phone photos and 100 new AI images. They are used only for the final test, never for training. The photos are private, so they are not on GitHub.

| Part | Images | Folder in `data/real-life/` |
|---|---|---|
| Phone photos, about 10 of each type | 100 | `phone/01-home` to `phone/10-random` |
| AI images, 50 prompts in Z-Image-Turbo and the same 50 in FLUX.2 klein | 100 | `ai/z-image-turbo`, `ai/flux2-klein` |
| The same 200 after sending them through WhatsApp | 200 | `whatsapp` |

New phone photos go to `phone/00-new` and are sorted by type later.

[Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) and [FLUX.2 klein](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) are free AI tools (Apache 2.0 licence) that are not in the training images. `notebooks/real_life_images.ipynb` makes the images on Kaggle. Images from ChatGPT or Gemini can be added in `ai/chatgpt` and `ai/gemini`.

To count the images and find problems:

```powershell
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
