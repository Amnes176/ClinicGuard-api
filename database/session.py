import os

from dotenv import load_dotenv
from sqlmodel import Session, SQLModel, create_engine

# Load environment variables
load_dotenv()

# Get the database URL from the .env file
DATABASE_URL = os.getenv("DATABASE_URL")

# Create the database engine
engine = create_engine(DATABASE_URL, echo=True)


# Dependency to get a database session
def get_session():
    with Session(engine) as session:
        yield session


# Create database tables (run once)
def create_tables():
    SQLModel.metadata.create_all(engine)