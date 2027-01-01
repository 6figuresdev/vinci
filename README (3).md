# Vinci

Gets your job, scholarship or visa documents ready to send.

**Live site:** https://vinci-cavl3.sprites.app
The landing page is public. The app is password protected.

## What it does
- Takes a preset, your own list, or a pasted advert.
- Uses Google's Gemini to read the documents in a Box folder, so a file called `scan001.pdf` can still be recognised.
- Flags documents as ready, missing, expired or expiring within 180 days.
- After you approve, puts the usable files and a to-do summary in a new Box folder. Originals are not changed.

## How it works
- Runs on a Fly.io Sprite as a service.
- Reaches Box through the Sprites Box connector, so no Box token is stored in the app.
- If Gemini is unavailable, it falls back to matching file names.

## Setup
1. Add the Box connector in the Fly dashboard and grant your Sprite access.
2. Save a Gemini API key on the Sprite in `~/.gemini_key`.
3. Start the web app:

```
sprite-env services create vinci --cmd "$(which python3)" --args /home/sprite/vinci/web.py --env BOX_FOLDER=YOUR_FOLDER_ID,VINCI_PASSWORD=YOUR_PASSWORD --http-port 8080
```

There is also a terminal version, `vinci.py`, which matches file names.

## Privacy and limits
- Document contents are sent to Google's Gemini. This demo uses sample documents only.
- Reads up to 12 PDF, PNG or JPG files, up to 3 MB each, from one folder.
- AI results can be wrong, so check your pack before sending it.
