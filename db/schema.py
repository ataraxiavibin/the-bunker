# schema.py

from sqlmodel import Field, SQLModel
from sqlalchemy import Column, JSON
from typing import Any
from datetime import datetime, timezone

# helpers

def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

# the system

class Node(SQLModel, table=True):
    name: str = Field(primary_key=True)             # agent:aixarata
    url: str
    last_heartbeat: datetime | None = None
    online: bool = False

class Service(SQLModel, table=True):
    name: str = Field(primary_key=True)             # service:pods_connect
    node_name: str = Field(foreign_key="node.name") # where the service lives; note: in future, multiple agents could have the same service.
    type: str                                       # oneshot/daemon
    online: bool = False

# the logic

class Rule(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    source: str                                     # can be agent:..., service:... or anything else.
    event: str                                      # I'll have to think about that more.
    action: str                                     # here also.
    enabled: bool = False

class Schedule(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)

    service_name: str = Field(foreign_key="service.name")
    action: str

    cron: str | None = None                         # won't be used for some time, but will be useful some day
    interval_sec: int | None = None
    next_run_at: datetime | None = None
    last_run_at: datetime | None = None

    catch_up: bool = True                           # if the deadline was missed, should we execute it immediately?
    enabled: bool = False

class State(SQLModel, table=True):
    name: str = Field(primary_key=True)
    value: Any = Field(default=None, sa_column=Column(JSON))
    updated_at: datetime | None = None              # maybe, even add a link to the journal?

# the journal

class Journal(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    req_id: str = Field(index=True)                         # tracing id (#a1b2c3)

    source: str                                             # ui:telegram, ui:agent (agent can be used as ui in CLI mode), core:processor
    kind: str                                               # event/call
    lifecycle: str                                          # event = done, call can be multiple at different stages

    target: str | None = None                               # events have no target
    action: str                                             # for now, events and calls and replies have action, but events will lose that (due to renaming since it's confusing)
    status: str | None = Field(default=None, index=True)    # although everything must have a status, unfinished calls may not have one

    payload: Any = Field(default=None, sa_column=Column(JSON))
    stderr: str = ""
    returncode: int | None = None
    duration_ms: int | None = None

    created_at: datetime = Field(default_factory=utcnow, index=True)
