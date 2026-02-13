import os
import sys
import json
import glob
import shutil
import datetime
import subprocess

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_from_directory,
    abort,
)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JOURNEYS_ROOT = os.path.join(BASE_DIR, "journeys")
os.makedirs(JOURNEYS_ROOT, exist_ok=True)


def create_app():
    app = Flask(__name__)
    # Simple dev secret key; for production use env var
    app.secret_key = "dev-secret-key-change-me"

    @app.route("/")
    def index():
        return redirect(url_for("main"))

    @app.route("/main")
    def main():
        journeys_list = load_all_journeys()
        total = len(journeys_list)
        completed = sum(1 for j in journeys_list if j.get("status") == "completed")
        pending = total - completed

        stats = {
            "total": total,
            "completed": completed,
            "pending": pending,
        }

        return render_template("main.html", stats=stats, journeys=journeys_list)

    @app.route("/journeys")
    def journeys():
        journeys_list = load_all_journeys()
        return render_template("journeys_list.html", journeys=journeys_list)

    @app.route("/journeys/new", methods=["GET", "POST"])
    def new_journey():
        if request.method == "POST":
            name = (request.form.get("name") or "").strip()
            if not name:
                flash("Bitte geben Sie einen Journeynamen ein.", "danger")
                return redirect(url_for("new_journey"))

            journey_id = generate_journey_id(name)
            folder = os.path.join(JOURNEYS_ROOT, journey_id)

            try:
                os.makedirs(folder, exist_ok=False)
            except FileExistsError:
                # Extremely unlikely because of timestamp, but handle anyway
                flash("Journey-Ordner existiert bereits, bitte erneut versuchen.", "danger")
                return redirect(url_for("new_journey"))

            meta = {
                "id": journey_id,
                "name": name,
                "created_at": datetime.datetime.now().isoformat(),
            }
            meta_path = os.path.join(folder, "meta.json")
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=4, ensure_ascii=False)

            # Start scaner2.py in background so user can define the journey
            started = start_scaner2(folder)
            if started:
                flash(
                    "Journey erstellt. Das Mapping-Fenster wurde gestartet – "
                    "definieren Sie dort die Schritte und kehren Sie dann hierher zurück.",
                    "success",
                )
            else:
                flash(
                    "Journey-Ordner erstellt, aber scaner2.py konnte nicht gestartet werden. "
                    "Bitte prüfen Sie das Terminal.",
                    "danger",
                )

            return redirect(url_for("journey_detail", journey_id=journey_id))

        return render_template("new_journey.html")

    @app.route("/journeys/<journey_id>", methods=["GET", "POST"])
    def journey_detail(journey_id):
        journey = load_journey(journey_id)
        if journey is None:
            abort(404)

        json_data = None
        json_text = ""

        json_file = journey.get("json_file")
        folder = journey.get("folder")

        if json_file and folder:
            json_path = os.path.join(folder, json_file)
            if os.path.exists(json_path):
                with open(json_path, "r", encoding="utf-8") as f:
                    json_data = json.load(f)
                json_text = json.dumps(json_data, indent=4, ensure_ascii=False)

        if request.method == "POST":
            # User edited JSON in textarea
            new_content = request.form.get("json_content", "")
            try:
                parsed = json.loads(new_content)
            except json.JSONDecodeError as e:
                flash(f"JSON-Fehler: {e}", "danger")
                # Redisplay entered content
                return render_template(
                    "journey_detail.html",
                    journey=journey,
                    json_data=json_data,
                    json_text=new_content,
                )

            if not json_file or not folder:
                flash(
                    "Es wurde noch keine Journey-JSON-Datei erstellt. "
                    "Bitte schließen Sie zuerst die Aufnahme im Mapping-Fenster ab.",
                    "warning",
                )
            else:
                json_path = os.path.join(folder, json_file)
                with open(json_path, "w", encoding="utf-8") as f:
                    json.dump(parsed, f, indent=4, ensure_ascii=False)
                flash("Journey-JSON wurde erfolgreich aktualisiert.", "success")
                json_data = parsed
                json_text = json.dumps(json_data, indent=4, ensure_ascii=False)

        return render_template(
            "journey_detail.html",
            journey=journey,
            json_data=json_data,
            json_text=json_text,
        )

    @app.route("/journeys/<journey_id>/delete", methods=["POST"])
    def delete_journey(journey_id):
        folder = os.path.join(JOURNEYS_ROOT, journey_id)
        if not os.path.isdir(folder):
            abort(404)

        try:
            shutil.rmtree(folder)
            flash("Journey wurde gelöscht.", "info")
        except Exception as e:
            flash(f"Journey konnte nicht gelöscht werden: {e}", "danger")

        return redirect(url_for("journeys"))

    @app.route("/journeys/<journey_id>/files/<path:filename>")
    def journey_file(journey_id, filename):
        folder = os.path.join(JOURNEYS_ROOT, journey_id)
        if not os.path.isdir(folder):
            abort(404)
        return send_from_directory(folder, filename)

    return app


def generate_journey_id(name: str) -> str:
    """Create a filesystem-safe journey id based on the user name and a timestamp."""
    import re

    slug = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    if not slug:
        slug = "journey"
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{slug}_{timestamp}"


def start_scaner2(output_folder: str) -> bool:
    """
    Start scaner2.py in a background process, pointing it at the given output folder.
    """
    try:
        subprocess.Popen(
            [sys.executable, "scaner2.py", "--output-folder", output_folder],
            cwd=BASE_DIR,
        )
        return True
    except Exception as e:
        print(f"Fehler beim Starten von scaner2.py: {e}")
        return False


def load_all_journeys():
    """Load metadata for all journeys based on subfolders in JOURNEYS_ROOT."""
    journeys = []

    if not os.path.isdir(JOURNEYS_ROOT):
        return journeys

    for entry in os.listdir(JOURNEYS_ROOT):
        folder = os.path.join(JOURNEYS_ROOT, entry)
        if not os.path.isdir(folder):
            continue

        meta_path = os.path.join(folder, "meta.json")
        meta = {"id": entry, "name": entry, "created_at": None}

        if os.path.exists(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                meta.update(loaded)
            except Exception:
                # Ignore broken meta files, keep minimal info
                pass

        json_file, map_file = find_journey_files(folder)
        meta["folder"] = folder
        meta["json_file"] = json_file
        meta["map_file"] = map_file
        meta["status"] = "completed" if json_file else "pending"

        journeys.append(meta)

    # Sort newest first by created_at (if available)
    journeys.sort(
        key=lambda j: j.get("created_at") or "",
        reverse=True,
    )
    return journeys


def load_journey(journey_id: str):
    """Load a single journey including its meta and file information."""
    folder = os.path.join(JOURNEYS_ROOT, journey_id)
    if not os.path.isdir(folder):
        return None

    meta_path = os.path.join(folder, "meta.json")
    meta = {"id": journey_id, "name": journey_id, "created_at": None}

    if os.path.exists(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            meta.update(loaded)
        except Exception:
            pass

    json_file, map_file = find_journey_files(folder)
    meta["folder"] = folder
    meta["json_file"] = json_file
    meta["map_file"] = map_file
    meta["status"] = "completed" if json_file else "pending"

    return meta


def find_journey_files(folder: str):
    """Find the latest JSON and visual map file inside a journey folder."""
    json_files = sorted(glob.glob(os.path.join(folder, "journey_data_*.json")))
    map_files = sorted(glob.glob(os.path.join(folder, "journey_map_*.png")))

    json_file = os.path.basename(json_files[-1]) if json_files else None
    map_file = os.path.basename(map_files[-1]) if map_files else None

    return json_file, map_file


if __name__ == "__main__":
    app = create_app()
    # For local development; adjust host/port as needed
    app.run(host="127.0.0.1", port=5020, debug=True)

