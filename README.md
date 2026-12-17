# Surf Studio for Counter-Strike 2

Open this folder in a local AI client with file, Python and MCP access. Paste your **Source 2** prompt from Surf Studio including the Project JSON. Attach the named images. If your client skips repository instructions, ask it to read [AGENTS.md](AGENTS.md) and the [surf mapping guide](surf-mapping/SKILL.md) first.

## Try a layout offline

Use Python 3.11 or newer in an active virtual environment. Run from the repository root with fresh output folders for each revision.

    python -m pip install -r requirements.txt
    python map_review.py draft "Tier 2 linear 25 seconds expressive flow" --name surf_sample --seed 17 --out artifacts/review

Open **artifacts/review/preview.html**. Review the route, select banks, annotate changes and adjust transfers and elevation. Save edits as **artifacts/review/edited-plan.json**. Use --sketch route.json on a fresh draft for a redrawn route.

After approval, substitute the latest edited plan for plan.json if applicable.

    python map_review.py package artifacts/review/plan.json --name surf_sample --out artifacts/build

Add **--studio project.json** to both commands for art direction from a downloaded Studio project. Keep projects, prompts, images and outputs private. The assistant must translate the sketch and custom instructions into the reviewed plan. The sample commands generate a blockout.

## Build in CS2

Planning and packaging use Python. Hammer, compilation and game checks require Windows with the game tools.

1. Install CS2 and the Counter-Strike 2 Workshop Tools DLC on Windows. Open Hammer once. Install Git and Python following the [CS2 Map MCP installer guide](https://github.com/Rmgs123/cs2-map-mcp/blob/main/docs/INSTALL.md).
2. In PowerShell, beside this folder, run `git clone https://github.com/Rmgs123/cs2-map-mcp.git`, then `cd cs2-map-mcp`. Review the installer and run `.\setup.ps1` to check paths. Run `.\setup.ps1 -Apply` to install and register the server. For manual stdio registration follow the installer guide.
3. Restart the client. Ask it to call `cs2map` status and read_guide without editing. Check the game, Workshop Tools and active addon before building.
4. Have the assistant inspect artifacts/build/operations.json against the installed server's supported operations. Follow [the checklist](AGENTS.md) to adapt geometry, install materials, create an editable VMAP, compile and playtest. Packaging alone does not install or launch a map.

## Optional Blender studies

```
python studio_gallery.py gallery.json --studio project.json
blender --background --factory-startup --python studio_blender.py -- gallery.json gallery.blend
```

Install [Blender](https://www.blender.org/download/) for the second command. Use fresh filenames. Inspect scale, composition and silhouette in the gallery before adapting objects to the course. Run `python -m unittest discover` for local material and object checks.
