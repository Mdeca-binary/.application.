import os
import uuid
from datetime import datetime, timezone

from sqlalchemy import (String, 
                        Uuid, 
                        UUID, 
                        Boolean, 
                        DateTime, 
                        Integer, 
                        ForeignKey
                        ) 
from sqlalchemy.orm import (DeclarativeBase, 
                            Mapped,
                            mapped_column, 
                            relationship, 
                        )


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
        primary_key=True, 
        default=uuid.uuid4(), 
        )
    email: Mapped[str] = mapped_column(
        String(50), 
        unique=True, 
        nullable=False
        )
    username: Mapped[str] = mapped_column(
        String(100), 
        unique=True, 
        nullable=False,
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
        default=timezone.utc, 
        onupdate=timezone.utc
        )
    is_active: Mapped[bool] = mapped_column(
        Boolean, 
        default=True
        )
    is_superuser: Mapped[bool] = mapped_column(
        Boolean, 
        default=False
    )
    is_anonymous: Mapped[bool] = mapped_column(
        Boolean, 
        default=False
        )
    avatar: Mapped[list["AvatarModel"]] = relationship(
        "AvatarModel", 
        back_populates="user", 
        uselist=False, 
        cascade="all, delete-orphan", 
        lazy="selectin",
    )
    images: Mapped[list["ImagePostingModel"]] = relationship(
            "ImagePostingModel", 
            back_populates="user", 
            uselist=True,
            cascade="all, delete-orphan", 
            lazy="selectin",
    )
    
    # user presentation
    def __repr__(self) -> str:
        return f"-> user_id: {self.user_id} name: {self.username}"

class AvatarModel(Base):
    __tablename__ = "avatar"
    
    id: Mapped[int] = mapped_column(
        Integer, 
        primary_key=True, 
        index=True   
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey(
            "users.user_id", 
            ondelete="CASCADE"
        ), 
        unique=True, 
        nullable=True, 
    )
    image_url: Mapped[str] = mapped_column(
        String(500), 
        nullable=False
    )
    filename: Mapped[str] = mapped_column(
        String(200), 
        nullable=True
    )
    content_type: Mapped[str] = mapped_column(
        String(500), 
        nullable=True
    )
    uploaded_at: Mapped[DateTime] = mapped_column(
        DateTime, 
        default=datetime.now(), 
        onupdate=datetime.now()
    )
    user = relationship(
        "UserModel", 
        back_populates="avatar"
    )
    
class RevokedToken(Base):
    __tablename__ = "revoked_tokens"
    
    jti: Mapped[str] = mapped_column(
        String(64), 
        primary_key=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        index=True
    )     

class ImagePostingModel(Base):
    
    __tablename__ = "images"
    
    id: Mapped[int] = mapped_column(
        Integer, 
        primary_key=True, 
        index=True
    )
    user_id: Mapped[UUID] = mapped_column(
            UUID(as_uuid=True), 
            ForeignKey(
                "users.user_id", 
                ondelete="CASCADE"
            ), 
            unique=False, 
            nullable=False
    )
    image_url: Mapped[str] = mapped_column(
        String(500), 
        nullable=False
    )
    filename: Mapped[str] = mapped_column(
        String(200), 
        nullable=True
    )
    content_type: Mapped[str] = mapped_column(
        String(500), 
        nullable=True
    )
    uploaded_at: Mapped[str] = mapped_column(
        DateTime, 
        default=datetime.now(), 
    )
    user = relationship(
        "UserModel", 
        back_populates="images"
    )
    