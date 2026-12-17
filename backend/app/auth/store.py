import os
from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

import psycopg
from psycopg import Connection
from psycopg.rows import dict_row


class Role(StrEnum):
    CUSTOMER = "customer"
    EMPLOYEE = "employee"
    MANAGER = "manager"


@dataclass(frozen=True)
class Account:
    id: UUID
    email: str
    display_name: str
    role: Role


def connect_db() -> Connection:
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def get_db():
    with connect_db() as db:
        yield db
