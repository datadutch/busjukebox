from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

db = SQLAlchemy()


class Record(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    artist = db.Column(db.String(200), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    cover_photo = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    tracks = db.relationship("Track", backref="record", cascade="all, delete-orphan")


class Track(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(db.Integer, db.ForeignKey("record.id"), nullable=False)
    name = db.Column(db.String(300), nullable=False)
    side = db.Column(db.String(10))
    position = db.Column(db.Integer)
    requests = db.relationship("TrackRequest", backref="track", cascade="all, delete-orphan")


class TrackRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    track_id = db.Column(db.Integer, db.ForeignKey("track.id"), nullable=False)
    requested_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    status = db.Column(db.String(20), default="pending")
