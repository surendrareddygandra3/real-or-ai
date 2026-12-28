# Tests of the complete app

Done on 28 December 2026, on a laptop with an Intel i5-1035G1, 8 GB of memory and no graphics card.

## Trying to break the app

`python -m scripts.break_app` starts a real server with an empty database and uses it in wrong ways. The last run had 198 good results and no wrong one.

| Group | Examples | Good results |
|---|---|---|
| Wrong files are refused | Word file, program, video, half of a JPG, moving picture, 26 MB, 65 million pixels, a tiny file that opens very big | 22 of 22 |
| Unusual photos are checked | 60 million pixels, very long, all black, see-through, 16 bits, turned by the camera | 20 of 20 |
| Strange file names | Emoji, Telugu, a path, a script, a database command | 24 of 24 |
| Wrong requests are refused | No photo, broken form, huge page number, another website | 20 of 20 |
| Strange searches | `%`, `_`, quotes, an invisible letter | 8 of 8 |
| Our own files stay secret | Paths to the code, the database and Windows | 7 of 7 |
| Photos of other users stay secret | Open, PDF, important parts, delete | 10 of 10 |
| Lost connections | 20 uploads that end in the middle | 2 of 2 |
| Things at the same moment | Delete the account during a check, delete a check twice | 10 of 10 |
| 50 photos in a row | Same answers, all in the history | 52 of 52 |
| Nothing is left over | No photo stays after deleting the account | 3 of 3 |
| Wrong logins and forms | Guessing a password, broken letters, very long texts | 20 of 20 |

## Speed

`python -m scripts.measure_app_speed` measures from sending a photo to getting the answer. The server and the user are on the same laptop, so sending over the internet is not included. All numbers are in [app-speed.csv](../results/app-speed.csv).

| What | Tries | Average | Slowest |
|---|---|---|---|
| Check a shared photo, with both models | 50 | 0.17 s | 0.26 s |
| Check a phone photo with 12 million pixels | 10 | 0.61 s | 0.74 s |
| Important parts of Model 1, the first time | 6 | 2.20 s | 2.82 s |
| Important parts of Model 2, the first time | 6 | 2.59 s | 2.87 s |
| PDF, after the important parts | 6 | 0.31 s | 0.38 s |
| Open the history | 6 | 0.01 s | 0.02 s |

## Problems that were found

All are fixed. "High" means that a user could lose something or see something wrong about another account.

| No. | Problem | How serious |
|---|---|---|
| 1 | Deleting one of several photos stopped the check of the others | High |
| 2 | After a login with another account in a second tab, the first tab still showed the old name | High |
| 3 | A photo dropped on any screen except Check replaced the whole website | High |
| 4 | No warning before closing the page while photos were being checked | Middle |
| 5 | A result that got ready while the user was on another screen was not shown | Middle |
| 6 | Deleting an account during a check gave a general error | Middle |
| 7 | Deleting the same check twice at the same moment gave an error | Middle |
| 8 | A broken letter in a name or password gave a general error | Low |
| 9 | A photo deleted in the history was a broken picture on the photo sheet | Middle |
| 10 | The camera window froze if the camera was unplugged | Middle |
| 11 | The Copy button of the recovery code did nothing in browsers without a clipboard | Low |
| 12 | The title said "All done" when no photo could be checked | Low |
| 13 | Photos were empty for 0.2 seconds after going back to the photo sheet | Look |
| 14 | Members could see the menu for visitors for a moment after a reload | Look |
| 15 | Everything moved 15 pixels sideways between long and short screens | Look |
| 16 | The text could change its font a moment after the first visit started | Look |
| 17 | The titles of History and Account were smaller than the others | Look |
| 18 | The logo and the footer were not in line with the content | Look |
| 19 | The button of the photo sheet jumped down when all photos were ready | Look |
| 20 | In dark mode, the empty area of a print had another colour tone than its paper | Look |
| 21 | A long file name could not be read in full on the result screen | Look |

## Look, in light and dark mode

- 10 screens with 561 texts were measured at laptop and phone size, in light and dark mode. All texts have enough contrast.
- On all screens, the logo, title and footer start at the same line. This was measured at 360, 1366 and 1920 pixels.
- The title of the start page has 3 lines at 8 widths, from 360 to 2560 pixels.
- No screen can be moved sideways, also with a name of 57 letters and a file name of 120 letters.

## Not tested yet

- A real camera. The tests use a simulated one.
- Other browsers than Chrome and its relatives, and real phones. This comes with the delivery.
