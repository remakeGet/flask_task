import atexit
import os
from datetime import datetime
from sqlalchemy import create_engine, Integer, String, Text, DateTime, func, ForeignKey
from sqlalchemy.orm import sessionmaker, DeclarativeBase, MappedColumn, mapped_column, relationship

# Конфигурация базы данных
POSTGRES_USER = os.getenv("POSTGRES_USER", "user")  
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")  #
POSTGRES_DB = os.getenv("POSTGRES_DB", "advertisements")  # База для объявлений
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")

PG_DSN = (
    f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@"
    f"{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

engine = create_engine(PG_DSN)
Session = sessionmaker(bind=engine)

class Base(DeclarativeBase):
    pass

class Advertisement(Base):
    __tablename__ = "advertisements"
    
    id: MappedColumn[int] = mapped_column(Integer, primary_key=True)
    title: MappedColumn[str] = mapped_column(String(200), nullable=False)
    description: MappedColumn[str] = mapped_column(Text, nullable=False)
    created_at: MappedColumn[datetime] = mapped_column(
        DateTime, default=func.now()
    )
    owner: MappedColumn[str] = mapped_column(String(100), nullable=False)
    
    @property
    def id_json(self):
        return {"id": self.id}
    
    @property
    def json(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "owner": self.owner
        }

# Создаем таблицы
Base.metadata.create_all(engine)
atexit.register(engine.dispose)