"""Set the admin password from a terminal: docker exec -it RegistryBoard python -m app.password"""
import os
import sys
from getpass import getpass
from werkzeug.security import generate_password_hash
from . import config

if __name__ == "__main__":
    pw = getpass("New admin password (8 or more characters): ")
    if len(pw) < 8 or pw != getpass("Type it again: "):
        sys.exit("Nothing changed: it was too short, or the two didn't match.")
    cfg = config.load()
    cfg["admin"] = generate_password_hash(pw)
    config.save(cfg)
    if os.getuid() == 0:  # docker exec runs as root, the app doesn't
        os.chown(config.path("config.json"), int(os.environ.get("PUID", 99)), int(os.environ.get("PGID", 100)))
    print("Password saved. Sign in at /admin.")
