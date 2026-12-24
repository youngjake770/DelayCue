"""Keep bootstrap tests away from any persistent demo database."""
import os

import pytest


@pytest.fixture(scope="module", autouse=True)
def clean_database():
    from delaycue.db import SOCKET, TEST_SOCKET
    if os.environ.get("DELAYCUE_SOCKET") != TEST_SOCKET or SOCKET != TEST_SOCKET:
        raise RuntimeError("Bootstrap tests require the disposable test profile")
