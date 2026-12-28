# Frontend

The website of the app, made with React and TypeScript. `design/` shows the first clickable design of the look and the motion.

The backend sends the finished website from `frontend/dist`, so users need only one address: http://127.0.0.1:8000.

## Start it while building

This way, each change is visible at once, without a new build.

Start the backend in one terminal, in the project folder:

```powershell
.venv\Scripts\python -m backend.main
```

Start the website in a second terminal, then open http://127.0.0.1:5173:

```powershell
npm --prefix frontend run dev
```

The first time, run `npm --prefix frontend ci` to install the packages.

## Check it

| Command | What it does |
|---|---|
| `npm --prefix frontend run check` | Looks for mistakes in the types and in the code |
| `npm --prefix frontend test` | Runs the tests. They need no server |
| `npm --prefix frontend run build` | Makes the small, finished website in `frontend/dist` |

## Where things are

| Folder in `src/` | What it holds |
|---|---|
| `routes.tsx` | All addresses of the website, and which screen each one shows |
| `screens/` | One file for each screen. The folders beside them hold the parts of one screen |
| `parts/` | Parts that several screens use: photo print, pencil, text field, menu |
| `api/` | Everything that talks to the backend |
| `texts/` | All texts that users read. The name of the app is in `common.ts` |
| `styles/base.css` | Colours, font, buttons and prints. Light and dark mode are here |

## Rules

- The look: yellow and plum, photos as paper prints, and a pencil that draws the answer. Green is real, raspberry is AI, and blue-violet is not sure. A word always comes with the colour
- Motion shows what changed, and is off for users who turned off motion on their device
- Every screen works with the keyboard, on phones, and in light and dark mode
