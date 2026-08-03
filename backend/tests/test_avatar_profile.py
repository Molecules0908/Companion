from dataclasses import FrozenInstanceError

import pytest

from app.modules.avatar.profile import AvatarProfile


def test_avatar_profile_is_immutable_static_definition() -> None:
    profile = AvatarProfile(
        avatar_id="avatar-a",
        name="Companion",
        avatar_type="sprite-2d",
        asset_reference="avatars/companion",
        expression_set=("idle", "happy"),
        animation_set=("idle", "talking"),
        companion_id="companion-a",
    )

    assert profile.expression_set == ("idle", "happy")
    assert profile.animation_set == ("idle", "talking")
    with pytest.raises(FrozenInstanceError):
        profile.name = "Other"


@pytest.mark.parametrize("field", ["avatar_id", "name", "avatar_type"])
def test_avatar_profile_rejects_blank_required_text(field) -> None:
    values = {
        "avatar_id": "avatar-a",
        "name": "Companion",
        "avatar_type": "sprite-2d",
        "asset_reference": "avatars/companion",
    }
    values[field] = " "
    with pytest.raises(ValueError, match=field):
        AvatarProfile(**values)

