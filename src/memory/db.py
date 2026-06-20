from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

Base = declarative_base()

class AlphaLog(Base):
    __tablename__ = 'alpha_logs'

    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    alpha_expression = Column(String, nullable=False)
    status = Column(String, nullable=False) # 'success', 'error', 'timeout'
    sharpe_ratio = Column(String, nullable=True)
    returns = Column(String, nullable=True)
    error_message = Column(String, nullable=True)
    iteration_count = Column(Integer, default=1)

class Database:
    def __init__(self, db_path="sqlite:///memory.db"):
        self.engine = create_engine(db_path)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

    def log_attempt(self, expression: str, result: dict, iteration: int):
        log = AlphaLog(
            alpha_expression=expression,
            status=result.get("status", "unknown"),
            sharpe_ratio=result.get("sharpe"),
            returns=result.get("returns"),
            error_message=result.get("message"),
            iteration_count=iteration
        )
        self.session.add(log)
        self.session.commit()
