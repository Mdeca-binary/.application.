import os
import uuid
from datetime import datetime

from sqlalchemy import (String, 
                        Uuid, 
                        UUID, 
                        Boolean, 
                        DateTime) 
from sqlalchemy.orm import (DeclarativeBase, 
                            Mapped,
                            mapped_column)


#  CLASS THAT CREATE DATABASE TABLES & MANAGES BLUEPRINTS / 
# SCHEMA METADATA 
class Base(DeclarativeBase):
    pass

# TABLES FOR USER TO REGISTER/ TO BE ADDED TO THE DATABASE
class UserModel(Base):
    __tablename__ = "users"
    # DATABASE FIELDS / TABLES BELOW
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        default=uuid.uuid4()
        )
    email: Mapped[str] = mapped_column(
        String(50), 
        unique=True, 
        nullable=False
        )
    username: Mapped[str] = mapped_column(
        String(100), 
        unique=True, 
        nullable=False
        )
    hashed_pwd: Mapped[str] = mapped_column(
        String(150), 
        nullable=False)
    account_created: Mapped[str] = mapped_column(
        DateTime, 
        default=datetime.now()
        )
    last_active: Mapped[str] = mapped_column(
        DateTime, 
        default=datetime.now()
        )
    is_active: Mapped[bool] = mapped_column(
        Boolean, 
        default=True
        )
    is_anonymous: Mapped[bool] = mapped_column(
        Boolean, 
        default=False
        )
    
    # user presentation
    def __repr__(self) -> str:
        return f"-> user_id: {self.user_id} name: {self.username}"
     

# METADATA FOR PROFILE IMAGE
class ProfileImageModel(Base):
    __tablename__ = "ProfileModel"
    pass