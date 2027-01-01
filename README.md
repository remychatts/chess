# Percy Jackson chess set

## Athanatoi · Chess of Olympus

![The interactive summit board in the browser](docs/images/athanatoi.jpg)

Run `npm ci` and `npm run dev` with Node 22 or newer. Open the URL Vite prints in a modern browser with WebGL 2 and gzip DecompressionStream support. For an iPad on a trusted local network, run `npm run dev -- --host` and open the network URL in Safari.

- **Play** — Take turns on one screen. Tap a piece and a marked square. Tap the same piece, × or Escape to cancel. Undo restores the previous position, including any captured piece.
- **Opera Game** — Watch Morphy’s 1858 game through 17. Rd8#. Pause, restart or cycle through half, normal and double speed. Play returns to your local match. Reloading clears it.
- **Gallery** — Swipe or use the arrows to browse 13 rotating sculptures. Close to resume.
- Drag or swipe to orbit. Pinch or scroll to zoom. The frame button resets the camera. Audio starts on interaction. Adjust music and effects separately with the speaker button.

### Build and verify

The browser code and bundled assets live in `src/`. Vite serves the models, texture and sound effects from `public/`. Rule tests live in `tests/`, browser and Blender tools in `scripts/`, and README images in `docs/images/`.

Run `npm run build` and serve the resulting `dist/` directory over HTTP. Use `npm run preview` to check the build locally. Serve the model files as binary data without an extra Content-Encoding header. Their internal gzip stream is decoded by the app.

Run `npm test` for rules and move planning. With the dev server on port 5173, run `npx playwright install chromium` or set `CHROMIUM` to an installed Chromium executable, then run `npm run smoke`. This advances the browser game clock with rasterization skipped to check capture, undo, replay and match restoration. Check rendering, audio and multi-touch separately on target devices.

### Models and performance

The app uses shared summit meshes, two instanced batches for the 256 hatch leaves, cached shadows, adaptive pixel resolution and a reduced idle refresh rate. The renderer targets 60 fps during interaction. The gallery replaces the summit preview with one detailed portrait at a time.

The compressed meshes in `public/models` are ready to serve. To regenerate after editing the Blender scenes, run `blender -b chess.blend -P scripts/export.py` from the repository root with Blender 4.3.2. Keep the scene and collection order described below. The browser builds its own cloud deck and distant ridgelines. The music comes from `src/assets/music.mp3`. Sound generated the stone scrape, impact and fire effects in `public/`.

## Blender scenes

[Open the Blender file](chess.blend) in Blender 4.3 or later. Use the scene selector to switch between the thirteen piece portraits, the tabletop board and the summit. Press F12 to render the active scene.

## Black pawn · Cyclops

![Obsidian cyclops with a gold eye, spiral armour and a stepped base](docs/images/black-pawn.png)

The cyclops stands about 46 mm tall on a 30 mm base. Edit the **Black pawn • Cyclops** collection in the first scene to update all eight pawns on the board.

## Black rook · Minotaur

![Obsidian Minotaur with sweeping horns, spiral pauldrons and cloven hooves](docs/images/black-rook.png)

The Minotaur stands about 83 mm tall and shares the Cyclops’s 30 mm base. Edit the **Black rook • Minotaur** collection in the rook portrait to update both rooks on a8 and h8.

## Black knight · Hellhound

![Obsidian hellhound with gold eyes, a flame-shaped mane and spiral shoulder armour](docs/images/black-knight.png)

The crouching hellhound measures about 44 mm tall and shares the 30 mm base with the Cyclops and Minotaur. Edit the **Black knight • Hellhound** collection in the knight portrait to update both knights on b8 and g8.

## Black bishop · Harpy

![Obsidian harpy with gold eyes, a hooked beak, folded wings and curved talons](docs/images/black-bishop.png)

The harpy stands about 64 mm tall on the shared 30 mm base. Edit the **Black bishop • Harpy** collection in the bishop portrait to update both bishops on c8 and f8.

## Black queen · Gaia

![Obsidian Gaia wearing a pointed diadem and holding a gold seedling above a root-covered gown](docs/images/black-queen.png)

Gaia stands about 73 mm tall on the shared 30 mm base. Edit the **Black queen • Gaia** collection in the queen portrait to update her on d8.

## Black king · Kronos

![Obsidian Kronos in a spiked crown and spiral armour, holding a sceptre topped with a gold orb](docs/images/black-king.png)

Kronos stands about 85 mm tall to the tip of his sceptre on the shared 30 mm base. Edit the **Black king • Kronos** collection in the king portrait to update him on e8.

## White pawn · Centaur

![Ivory centaur archer with a diamond-shaped diadem, windswept hair and a lowered gold bow](docs/images/white-pawn.png)

The centaur stands about 45 mm tall on the shared 30 mm base. Edit the **White pawn • Centaur** collection in the seventh scene to update all eight white pawns on the board.

## White rook · Onager

![Ivory onager with a raised throwing cup, twisted rope and gold scrollwork](docs/images/white-rook.png)

The onager stands about 53 mm tall on the shared 30 mm base. Edit the **White rook • Onager** collection in the eighth scene to update both rooks on a1 and h1.

## White knight · Pegasus

![Ivory Pegasus with a raised foreleg, layered wings and gold scrollwork](docs/images/white-knight.png)

Pegasus stands about 50 mm tall on the shared 30 mm base. Edit the **White knight • Pegasus** collection in the ninth scene to update both knights on b1 and g1.

## White bishop · Hazel

![Ivory Hazel with a diamond diadem, flowing curls, a gold-trimmed coat and a faceted gem in her palm](docs/images/white-bishop-hazel.png)

Hazel stands about 64 mm tall on the shared 30 mm base. Edit the **White bishop • Hazel** collection in the tenth scene to update her on c1.

## White bishop · Nico

![Ivory Nico with swept hair, a raised jacket collar, a gold skull and crossbones, clasped hands and high-tops](docs/images/white-bishop-nico.png)

Nico stands about 64 mm tall on the shared 30 mm base. Edit the **White bishop • Nico** collection in the eleventh scene to update him on f1.

## White queen · Annabeth

![Ivory Annabeth stands with one foot forward, her hair sweeping over one shoulder and a bronze dagger angled outward](docs/images/white-queen.png)

Annabeth stands about 73 mm tall on the shared 30 mm base. Edit the **White queen • Annabeth** collection in the twelfth scene to update her on d1.

## White king · Percy

![Ivory Percy stands with his feet planted wide, chin raised and Riptide angled down. A gold crown and trident mark him as the son of Poseidon.](docs/images/white-king.png)

Percy stands about 85 mm tall to the tip of his crown on the shared 30 mm base. Edit the **White king • Percy** collection in the thirteenth scene to update him on e1.

## Board

![Percy, Annabeth, Hazel, Nico, winged horses, onagers and centaurs facing the full obsidian army](docs/images/board.png)

The board has 45 mm squares. All 32 pieces are in their starting positions.

## ΑΘΑΝΑΤΟΙ · The Immortals

![The ivory and obsidian armies on a marble board above the clouds, surrounded by stone seating and pines](docs/images/summit.png)

Open **15 • ΑΘΑΝΑΤΟΙ | Summit** for the mountain arena. The scene opens on the wide **Approach** camera. For a higher playing angle, select **Summit camera** in the Outliner and press **Ctrl + Numpad 0**. Rotate **Orbit • rotate Z** about Z to circle the board and adjust the active camera’s focal length to zoom.

The playing surface is 22.4 m across, at Z = 1.32 m. Each square is 2.8 m wide. White starts at negative Y with a1 on the left. The two kings stand about 4 m tall. The summit uses simplified copies of the portrait models. Repeated pieces share mesh data. Editing a portrait does not regenerate its summit copy.

Each square has four separate leaves. Select the four objects named `Hatch_e4_S`, `Hatch_e4_E`, `Hatch_e4_N` and `Hatch_e4_W` to try e4. Set each object's **local X rotation** to −90° to open it and 0° to close. Keep the original Z rotations. The wells extend down to Z = −8 m, leaving room for the captured piece and future effects.

Collection **07** contains the cloud deck and distant peaks for Blender renders. Omit this collection and the camera rig when exporting the playable geometry.

## Original concept art

### White

![White chess pieces](docs/images/white-pieces.jpg)

From left to right:
 - pawn (centaur) - roughly half the height of the main pieces
 - onager (rook)
 - knight (pegasus)
 - bishop (Hazel and Nico as separate pieces)
 - queen (Annabeth)
 - king (Percy)

### Black

![Black chess pieces](docs/images/black-pieces.jpg)

From left to right:

 - pawn (cyclops) - roughly half the height of the main pieces
 - rook (minotaur)
 - knight (hellhound)
 - bishop (harpy)
 - queen (Gaia)
 - king (Kronos)

## Dragon and magic chess set

[Open the alternative set](dragon-magic-chess.blend) in Blender 4.3 or later. Use the scene selector to switch between the board and the white king, queen, rook, knight, bishop and pawn portraits. Press F12 to render the active scene.

### White king · Poseidon

![Ivory porcelain Poseidon with swept pearl hair, a flowing beard, a sapphire coronet, and a gilt trident](docs/images/dragon-white-king.png)

Poseidon stands about 85 mm tall to the trident tip on the shared 30 mm pedestal. Edit **White king • Poseidon** in the king portrait or switch to **Poseidon three-quarter inspection** to see the layers of his cobalt mantle. Run `blender -b -P scripts/dragon_king.py` from the repository root to regenerate the king scene and portrait.

### White queen · Elven sorceress

![Porcelain elven queen with amethyst eyes, a sapphire diadem and a gold-trimmed cobalt mantle](docs/images/dragon-white-queen.png)

The queen stands about 73 mm tall on a 30 mm turned base. Her portrait, hair, cloak, jewelry and foot are organized in separate collections under **White queen • Elven sorceress**. Switch to the three-quarter camera to inspect her side profile. Run `blender -b -P scripts/dragon_queen.py` from the repository root to regenerate the queen scene and portrait.

### White pawn · Bunny rabbit

![Ivory porcelain bunny with gilt-edged pearl ears, amethyst eyes and a sapphire clasp on a cobalt collar](docs/images/dragon-white-pawn.png)

The bunny stands about 50 mm tall on the shared 30 mm pedestal. Edit **White pawn • Bunny** in the white pawn scene. Run `blender -b -P scripts/dragon_pawn.py` from the repository root to regenerate the pawn scene and portrait.

### White rook · Archer

![Ivory porcelain archer with a pearl braid and a gold-trimmed cobalt cape, drawing an ivory recurve bow](docs/images/dragon-white-rook.png)

The archer stands about 64 mm tall to the bow tip on the shared 30 mm pedestal. Edit **White rook • Archer** in the white rook scene. The **Archer side inspection** camera shows the quiver and the layers of the cape. Run `blender -b -P scripts/dragon_rook.py` from the repository root to regenerate the rook scene and portrait.

### White knight · Snake elf enchantress

![Ivory porcelain elf with pointed ears, a pearl bob and a cobalt serpent coiled around her bare forearm](docs/images/dragon-white-knight.png)

The enchantress stands about 60 mm tall on the shared 30 mm pedestal. Edit **White knight • Snake elf enchantress** to update the knights on b1 and g1. Switch to **Serpent close-up** to inspect the coils and scales. Run `blender -b -P scripts/dragon_knight.py` from the repository root to regenerate the knight scene and portrait.

### White bishops · Porcelain and cobalt dragons

![Snow-white porcelain dragon with glacier-blue eyes, a raised chest and outstretched scalloped wings](docs/images/dragon-bishop-porcelain.png)

![Cobalt-backed dragon with amber eyes, a porcelain throat and a curled tail ending in a fan of fins](docs/images/dragon-bishop-cobalt.png)

The porcelain dragon starts on c1 and the cobalt dragon on f1. Both stand about 58 mm tall on the shared 30 mm pedestal. Each portrait has a **Bishop back and wing inspection** camera. Run `blender -b -P scripts/dragon_bishop.py` from the repository root to regenerate the two bishops and their portraits.

### Dragon and magic board

![The faces of Poseidon, the elven queen, two archer rooks, two snake elf knights, two dragon bishops and eight bunny pawns viewed from Black’s side of the ivory and blue board](docs/images/dragon-board.png)

The camera looks across the board from Black’s side toward all sixteen white pieces on their 45 mm starting squares. The board uses the same piece collections as the portraits. Run `blender -b dragon-magic-chess.blend -P scripts/dragon_board.py` from the repository root to regenerate the board scene and 2160 × 1620 render.
