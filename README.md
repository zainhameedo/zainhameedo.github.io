# zainhameedo.com

Static site, served by GitHub Pages from `main`. No build step for the pages themselves.

- `index.html`: home page. Its charts are drawn by `python _build/home_figures.py` from the project data.
- `projects/`: data write-ups. `_build/build_data.py` and `_build/plains_builders.py` download the sources and write `projects/data/`.
- `materiel/`: write-up for [materiel](https://github.com/zainhameedo/materiel), which exports `materiel.json`.
- `squeezed/`: prices after 39 supply cutoffs. Edit `template.html` and run `build.py`.
- `woody/`: 3D model of USS Hershel "Woody" Williams.

Run it with `python -m http.server`.
