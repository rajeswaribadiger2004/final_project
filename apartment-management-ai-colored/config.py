
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "change-this-in-prod")
DATABASE_URL = os.environ.get("DATABASE_URL", os.path.join(BASE_DIR, "app.db"))
DEBUG = True

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
QR_FOLDER = os.path.join(BASE_DIR, "static", "qrcodes")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(QR_FOLDER, exist_ok=True)
