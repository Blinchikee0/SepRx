"""The program at the bed: takes the lines of the rig, asks for cuff tests, watches the recovery time, shows a screen.

    python -m seprx live --sim            the firmware on a simulated arm
    python -m seprx live --port COM5      the real rig
"""
from .plan import TestPlan
from .session import BedsideSession, TestRow
from .store import SessionStore

__all__ = ["BedsideSession", "SessionStore", "TestPlan", "TestRow"]
