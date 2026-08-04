import os
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, abort, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename

from models import Record, Track, TrackRequest, db
from vision import extract_record_info

load_dotenv()

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///jukebox.db"
app.config["UPLOAD_FOLDER"] = os.path.join(app.static_folder, "uploads")
app.config["ADMIN_SECRET"] = os.environ.get("ADMIN_SECRET", "changeme")
app.config["KOFI_URL"] = os.environ.get("KOFI_URL", "https://ko-fi.com/")

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
db.init_app(app)

with app.app_context():
    db.create_all()

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if request.args.get("key") != app.config["ADMIN_SECRET"]:
            abort(403)
        return f(*args, **kwargs)
    return decorated


# --- Public routes ---

@app.route("/")
def index():
    records = Record.query.order_by(Record.created_at.desc()).all()
    return render_template("index.html", records=records)


@app.route("/record/<int:record_id>")
def view_record(record_id):
    record = Record.query.get_or_404(record_id)
    return render_template("record.html", record=record)


@app.route("/record/<int:record_id>/request", methods=["POST"])
def request_track(record_id):
    Record.query.get_or_404(record_id)
    track_ids = request.form.getlist("track_ids")
    for tid in track_ids:
        track = Track.query.get(int(tid))
        if track and track.record_id == record_id:
            db.session.add(TrackRequest(track_id=track.id))
    db.session.commit()
    return redirect(url_for("view_record", record_id=record_id, submitted=1))


# --- Admin routes ---

@app.route("/admin/upload", methods=["GET"])
@admin_required
def upload_form():
    return render_template("upload.html", key=app.config["ADMIN_SECRET"])


@app.route("/admin/upload", methods=["POST"])
@admin_required
def upload_record():
    file = request.files.get("photo")
    if not file or not allowed_file(file.filename):
        return redirect(url_for("upload_form", key=app.config["ADMIN_SECRET"], error="invalid"))

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    try:
        info = extract_record_info(filepath)
    except Exception as e:
        return render_template("upload.html", key=app.config["ADMIN_SECRET"], error=str(e))

    record = Record(
        artist=info.get("artist") or "Unknown Artist",
        title=info.get("title") or "Unknown Album",
        cover_photo=f"uploads/{filename}",
    )
    db.session.add(record)
    db.session.flush()

    for t in info.get("tracks") or []:
        track = Track(
            record_id=record.id,
            name=t.get("name", "Untitled"),
            side=t.get("side"),
            position=t.get("position"),
        )
        db.session.add(track)

    db.session.commit()
    return redirect(url_for("view_record", record_id=record.id))


@app.route("/admin/queue")
@admin_required
def admin_queue():
    pending = TrackRequest.query.filter_by(status="pending").order_by(TrackRequest.requested_at).all()
    played = TrackRequest.query.filter_by(status="played").order_by(TrackRequest.requested_at.desc()).limit(20).all()
    return render_template("queue.html", pending=pending, played=played, key=app.config["ADMIN_SECRET"])


@app.route("/admin/queue/<int:request_id>/done", methods=["POST"])
@admin_required
def mark_played(request_id):
    tr = TrackRequest.query.get_or_404(request_id)
    tr.status = "played"
    db.session.commit()
    return redirect(url_for("admin_queue", key=app.config["ADMIN_SECRET"]))


@app.context_processor
def inject_globals():
    return {"kofi_url": app.config["KOFI_URL"]}


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
