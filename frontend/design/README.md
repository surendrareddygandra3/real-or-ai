# Design of the website

A clickable design of the main screens: welcome, check, result and several photos. It shows the look and the motion before the real website is built. The answers are real answers of our two models, saved in `answers.js`. Nothing is checked here.

To open it, run this in the project folder and open http://127.0.0.1:5500:

```powershell
.venv\Scripts\python -m http.server 5500 --bind 127.0.0.1 -d frontend/design
```

## The idea

Photographers marked the good pictures on paper prints with a coloured wax pencil. Here every photo is a print, and the pencil draws the answer.

| Part | Choice |
|---|---|
| Colours | Yellow and plum. Green for real, raspberry for AI, blue-violet for not sure. A sign and a word always come with the colour |
| Font | Mona Sans, saved in `font/` (SIL Open Font License) |
| Motion | The photo develops while it is checked, the marks slide to their place, and the pencil circles the answer. It is off for users who turned off motion |

## Pictures

| File | Source |
|---|---|
| `face-ai` | Made by AI, public domain |
| `face-real` | Public domain |
| `rickshaw`, `desk`, `road` | Made by AI, by us |
| `temple` | [Freelanceer, CC0](https://commons.wikimedia.org/wiki/File:Bhaktapur_Temple_(Naythpola).jpg) |
| `boats` | [Syauqani, CC0](https://commons.wikimedia.org/wiki/File:Sungai_Martapura_dan_Kelotok_Wisata_melintasi_dikampung_hijau.jpg) |
| `shore` | [Promo2024, CC0](https://commons.wikimedia.org/wiki/File:Lac_Sahariaka_au_Parc_Antrema_08.jpg) |
| `evening` | [Promo2024, CC0](https://commons.wikimedia.org/wiki/File:Bureau_kolikoly.jpg) |
| `night` | [Carlos.altmnt, CC0](https://commons.wikimedia.org/wiki/File:Calavera_dia_de_muertos.jpg) |
| `carving` | [Wikimedia Commons, CC0](https://commons.wikimedia.org/wiki/File:%D0%A0%D0%B0%D0%B7%D1%80%D1%83%D1%88%D0%B5%D0%BD%D0%BD%D1%8B%D0%B9_%D0%B4%D0%BE%D0%BB%D1%8C%D0%BC%D0%B5%D0%BD.jpg) |
