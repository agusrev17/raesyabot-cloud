from sqlalchemy import func

from ..core.db import SessionLocal
from ..models.bot import Bot
from ..models.event import Event

MAX_EVENTS = 1000  # riwayat dibatasi, tidak tumbuh tanpa batas


def add_event(message, level="info", bot_id=None, bot_name=None):
    with SessionLocal() as db:
        if bot_id and not bot_name:
            b = db.get(Bot, bot_id)
            bot_name = b.name if b else None
        db.add(Event(message=str(message)[:300], level=level, bot_id=bot_id, bot_name=bot_name))
        db.commit()
        if db.query(func.count(Event.id)).scalar() > MAX_EVENTS:
            cutoff = db.query(Event.id).order_by(Event.id.desc()).offset(MAX_EVENTS - 1).limit(1).scalar()
            db.query(Event).filter(Event.id < cutoff).delete()
            db.commit()
