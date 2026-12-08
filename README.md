# MRI Ops Lab

A static learning site: nine guided data projects — eight data engineering
projects plus a Power BI report — built on a synthetic MRI operations dataset. Each project is a realistic brief — schedules,
scanners, protocols, reports, downtime — with the steps, code and checkpoints
needed to build it, so the result is a portfolio of projects rather than a folder
of finished notebooks.

The whole site is plain HTML, CSS and a small amount of JavaScript. There is no
build step, no package.json and no server: it is designed to be published
directly with GitHub Pages.

## Pages

| Page | What it is |
| --- | --- |
| `index.html` | The home page: how the lab works, the nine-project path, the dataset in brief. |
| `setup.html` | Install Python, git and the packages; create a virtual environment; download the data; smoke test. |
| `dataset.html` | Schema, column reference, deliberate data quirks, downloads and a glossary. |
| `projects/*.html` | The nine projects, from SQL foundations to the capstone dashboard and the Power BI report. |
| `powerbi/export_model.py` | Exports the warehouse as a star schema of CSVs for Power BI. |
| `powerbi/theme.json` | Power BI theme matching the site palette. |
| `data/*.csv` | The dataset itself (synthetic; no real patients or staff). |
| `datasets/generate_mri_ops_data.py` | Regenerates the dataset deterministically. |

## Preview locally

From this folder:

```bash
python -m http.server 8000
```

Then open `http://localhost:8000`. Opening `index.html` straight from disk mostly
works too, but a local server matches GitHub Pages and makes relative CSV links
behave.

## Publish on GitHub Pages

1. Create a repository and push this folder to its `main` branch.
2. In the repository, open **Settings → Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**.
4. Select the `main` branch and the `/ (root)` folder, then save.
5. Wait for the Pages deployment, then open the URL shown there.

The `.nojekyll` file stops GitHub from running Jekyll over the folder, so every
file and directory is served as-is.

## Power BI

Project 09 needs Power BI Desktop (free, Windows only). The report is built on a
star schema exported from the DuckDB warehouse:

```bash
python powerbi/export_model.py
```

That writes seven CSVs — a date table, three dimensions and three facts — into
`powerbi/exports/`. The page walks through loading them, the nine model
relationships, the DAX measures and the four report pages. The CSVs are
generated, so do not hand-edit them.

## Dataset

Six CSV files for one year of a fictional three-site MRI network: 8 scanners,
15 protocols, 1,820 scan rows (1,788 distinct scans) and 1,459 reports. The data
is synthetic and contains deliberate mess — duplicate rows, mixed date formats,
blank fields and impossible durations — because the cleaning and quality projects
need something real to fix.

Regenerate the files from the repository root:

```bash
python datasets/generate_mri_ops_data.py
```

## Note

The dataset is invented for practice. Nothing here is clinical advice, and no real
patient, scanner or radiologist data is used.
