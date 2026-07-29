from dataclasses import FrozenInstanceError
from datetime import UTC
from uuid import UUID

import pytest

from app.core.user import User


def test_user_defaults_are_uuid_and_utc():
    user = User(display_name="Ada")

    assert UUID(user.user_id).version == 4
    assert user.display_name == "Ada"
    assert user.created_at.tzinfo is UTC


def test_user_is_frozen_and_keyword_only():
    user = User(display_name="Ada")

    with pytest.raises(FrozenInstanceError):
        user.display_name = "Grace"
    with pytest.raises(TypeError):
        User("Ada")
