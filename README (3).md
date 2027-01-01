# Vinci
A personal agent on a Fly.io Sprite that builds application packs (jobs, scholarships, visas) from your Box files.
It matches a checklist against file names, flags missing and expired documents, and copies the rest into a new folder after you approve.
The Box credential stays in the Sprites connector.

## Run
1. Fly dashboard: add the Box connector and grant this Sprite access.
2. Upload documents to one Box folder. Mark expiry in names, e.g. `passport exp-2031-05-01.pdf`.
3. Edit `checklist.txt`, then:

    export BOX_FOLDER=<folder id from the Box URL>
    python3 vinci.py probe
    python3 vinci.py check
    python3 vinci.py build

## Limits
Reads file names, not file contents. Looks in one folder, up to 1,000 items.

## Web page
On the Sprite: `python3 web.py`. On your computer: `sprite proxy -s vinci 8080`, then open http://localhost:8080.
