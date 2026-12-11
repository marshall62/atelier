# Atelier

Desktop app that simulates a timed figure-drawing class from zip files of pose photos.

## Setup

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt -r requirements-dev.txt

## Run

    python -m atelier

In VS Code: open this folder, select the `.venv` interpreter, press F5.

## Zip files

Put model zips in `zips/` (or pass `--zips DIR`). They are git-ignored. For development,
`python tools/make_dummy_zips.py` generates placeholder zips.
