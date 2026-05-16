"""Pydantic-модели GitHub API."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: int
    login: str


class Label(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: int
    name: str
    color: str | None = None


class Issue(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: int
    number: int
    title: str
    state: Literal["open", "closed"]
    user: User
    labels: list[Label] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None
    body: str | None = None
    html_url: HttpUrl
