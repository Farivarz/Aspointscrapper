## Aspointscrapper (Clickbot2)

This project is a small Flask web application plus Windows desktop automation tools for recording and replaying “journeys” (sequences of clicks and key presses) on another application.

The web UI lets you:

- Create journeys and see their status
- Inspect and edit the generated JSON steps for each journey
- View screenshots / maps produced by the automation tools

The Windows tools (e.g. `scaner2.py`, `Scaner.py`, `analyzer.py`, `extract.py`) run on your local desktop and talk directly to the operating system and GUI; they are **not** designed to run inside Docker or on headless servers.

### Quick start (local)

1. Create and activate a virtual environment
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the Flask app:

```bash
python webapp.py
```

Then open `http://127.0.0.1:5020/main` in your browser.

### Quick start with Docker

Build and run using Docker Compose:

```bash
docker compose build
docker compose up
```

Open `http://localhost:5020/main` in your browser.

The `journeys/` folder is mounted as a volume into the container so that Windows automation tools can write journey data which the web UI will then display.

