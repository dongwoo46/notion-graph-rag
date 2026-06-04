"""pytest 공통 설정.

- test-harness 디렉터리를 import 경로에 올려 `meeting_room` 패키지를 찾게 한다.
- 매 테스트 전 인메모리 저장소를 초기화해 테스트 격리를 보장한다.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))

from meeting_room import storage  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_storage():
    storage.reset()
    yield
