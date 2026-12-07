# CLAUDE.md

Guidance for Claude when working in this repository of Wear OS watch faces. The owner tests on a **Galaxy Watch 6** and installs from **Android Studio on Windows**.

## Layout
- `faces/<slug>/` holds one self-contained Android Studio project per face. The README describes the face; a GUIDE.md, if present, explains how it works; `tools/` holds the scripts that generate it.
- `tools/` holds shared scripts: `validate_wff.py` (official schema), `wff_lint.py` (semantic checks), `wff_sim.py` (renders a face from its XML), `new_face.py` (starts a face from `templates/analog`).
- `docs/` holds the general guides. Read `docs/agentic-wear-os-watch-faces.md` before starting a new face.

## Rules
- **Watch Face Format v1** unless the owner asks otherwise. It runs on Wear OS 4+, so it's safe on the Galaxy Watch 6. Check the schema in `external/watchface/third_party/wff/specification/documents/<version>/` (fetched by `validate_wff.py`) rather than relying on memory.
- **Never nest a configuration inside another configuration's option** (List, Boolean or Color inside a `ListOption`/`BooleanOption`). Before v5 this makes the watch's Customise screen close. Combine settings with top-level configurations and `tintColor="[CONFIGURATION.<color>.0]"` instead.
- **Tinted artwork must be pure white.** Put shading and lume in a separate untinted layer above it, because how tinting blends isn't documented.
- **Prefer numeric data sources** (`[DAY_OF_WEEK]`, `[DAY]`, `[MONTH]`) over locale-dependent strings. Use integer arithmetic and exact matches rather than `==` on floats.
- **Every `Condition` must have exactly one true `Compare` at any time.** WFF shows *every* true `Compare`, so don't rely on order, overlapping ranges or `Default`. Overlapping tens-digit ranges showed 31 OCT on 21 October in v1.2. Test this with `wff_sim.py`'s `condition_hits`.
- **Generate, don't hand-edit.** Change a face's scripts and run its `tools/build.py`, never the generated XML, strings or PNGs.
- **Before handing over a build:**
  1. `python tools/validate_wff.py <xml> --version 1`
  2. `python tools/wff_lint.py <xml> <res>`
  3. render previews with `tools/wff_sim.py` and look at them
  4. increase `versionCode` and `versionName`
  5. update the face's README and GUIDE, including the version history
- Extend `wff_sim.py` when a face uses an element it doesn't support yet. It raises an error on unknown elements by design.
- **Work through pull requests.** `main` is protected: no direct pushes or force-pushes. Push a `claude/<topic>` branch, open a PR through the REST API (`gh pr create` uses GraphQL, which this environment blocks), and wait for the **Checks** workflow to pass before merging.
  - Merge only when the owner has asked for the change to go in. Otherwise leave the PR open for them.
  - Never call the merge endpoint on a PR you meant to close. GitHub merges closed PRs.
- **Commit generated files with the scripts that made them.** CI rebuilds each face and fails if the committed images, XML or strings differ from a fresh build. CI pins `numpy` and `pillow` in `tools/requirements.txt`, so use the same versions locally.
- Sandboxes usually can't reach Gradle or Maven, so the owner builds and installs. Ask for `logcat` output (see `docs/install-on-galaxy-watch.md`) when something fails on the watch.

- **Keep the Gradle setup identical** in `templates/analog` and every face (`gradle/` and the `plugins` block of `settings.gradle.kts`). `tools/check_gradle_versions.py` enforces it in CI. When you bump versions, use the latest Android Gradle plugin and the latest Gradle release (https://services.gradle.org/versions/current), not just the minimum the plugin needs, because Android Studio recommends upgrading to the latest Gradle minor version.

## Adding a face
1. Run `python tools/new_face.py <slug> "<Name>"`.
2. Build it out with its own `tools/` scripts.
3. Add a row to the faces table in `README.md`, with its preview image.
