from sqlalchemy import Column, Float, ForeignKey, Integer, String
from database.db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String, nullable=False)

    email = Column(String, unique=True, nullable=False)

    password = Column(String, nullable=False)


class File(Base):
    __tablename__ = "files"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"))

    title = Column(String)

    file_name = Column(String)

    file_path = Column(String)

    file_type = Column(String)

    summary = Column(String)

    subject = Column(String)

    tags = Column(String)

class Goal(Base):
    __tablename__ = "goals"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id")
    )

    title = Column(String)

    description = Column(String)

    category = Column(String)

    priority = Column(String)

    deadline = Column(String)

    progress = Column(Integer, default=0)

    status = Column(
        String,
        default="In Progress"
    )
    
class WaterTracker(Base):
    __tablename__ = "water_tracker"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id")
    )

    date = Column(String)

    water_intake = Column(
        Integer,
        default=0
    )

    daily_goal = Column(
        Integer,
        default=3000
    )

class BloomTracker(Base):
    __tablename__ = "bloom_tracker"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id")
    )

    date = Column(String)

    height = Column(Integer)

    weight = Column(Integer)

    goal_weight = Column(Integer)

    bmi = Column(String)

    fitness_goal = Column(String)

    steps = Column(
        Integer,
        default=0
    )

    step_goal = Column(
        Integer,
        default=10000
    )

    # Kept separately from steps so walking distance can be displayed later.
    distance_km = Column(
        Float,
        default=0.0
    )


class CloudhavenEntry(Base):
    __tablename__ = "cloudhaven_entries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    date = Column(String)
    mood = Column(String)
    stress = Column(Integer, default=5)
    energy = Column(Integer, default=5)
    reflection = Column(String, default="")
    wellness_score = Column(Integer, default=0)
