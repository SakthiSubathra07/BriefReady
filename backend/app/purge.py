"""Schedule python -m app.purge for cleanup even when idle."""

from app.database import engine
from app.routes.private import purge

if __name__ == "__main__":
    with engine().begin() as db:
        purge(db)
