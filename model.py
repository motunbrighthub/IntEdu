from sqlalchemy import create_engine, Column, Integer, String, Float, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "sqlite:///./intedu.db"

# Safely apply check_same_thread only for local SQLite testing
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)


# DATABASE_URL = "mysql+pymysql://root:pass@localhost:3306/N_atlas"
# engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ChatHistory(Base):
    __tablename__ = "chat_history"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String, index=True)
    role = Column(String)  # "user" or "assistant"
    content = Column(Text)

class PerformanceMetric(Base):
    __tablename__ = "performance_metrics"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String, index=True)
    subject = Column(String)
    understanding_score = Column(Float)  # Scale of 1-10
    engagement_level = Column(String)    # High, Medium, Low
    mistakes_made = Column(Text)         # JSON format or text list
    feedback = Column(Text)

Base.metadata.create_all(bind=engine)
