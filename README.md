# zainhameedo.com

Static site, served by GitHub Pages from `main`. No build step for the pages themselves.

- `index.html`: home page. Its charts are drawn by `python _build/home_figures.py` from the project data.
- `projects/`: data write-ups. `_build/build_data.py` and `_build/plains_builders.py` download the sources and write `projects/data/`.
- `materiel/`: write-up for [materiel](https://github.com/zainhameedo/materiel), which exports `materiel.json`.
- `woody/`: sends old links to the fleet explorer.

Three projects on the site have their own repos and are served from them: [squeezed](https://github.com/zainhameedo/squeezed), [us-navy-fleet-explorer](https://github.com/zainhameedo/us-navy-fleet-explorer) and [philosopher-showdown](https://github.com/zainhameedo/philosopher-showdown).

Run it with `python -m http.server`.
