Bus Jukebox
===========

To run it:

1. Copy .env.example to .env and fill in your MISTRAL_API_KEY, ADMIN_SECRET, and KOFI_URL
2. pip install -r requirements.txt
3. python app.py
4. Public: http://localhost:5000/
5. Admin upload: http://localhost:5000/admin/upload?key=YOUR_SECRET
6. Admin queue: http://localhost:5000/admin/queue?key=YOUR_SECRET

The SQLite database is auto-created on first run at instance/jukebox.db.
