"""TaskSet variants whose ``user`` attribute carries the concrete user type."""

from __future__ import annotations

from typing import cast

from locust import SequentialTaskSet, TaskSet, User


class TypedTaskSet[UserT: User](TaskSet):
    """``TaskSet`` with a typed ``user``; bind it to a protocol base, e.g. ``TypedTaskSet[HttpBaseUser]``."""

    @property
    def user(self) -> UserT:
        """The user running this task set."""
        return cast("UserT", self._user)


class TypedSequentialTaskSet[UserT: User](SequentialTaskSet):
    """``SequentialTaskSet`` with a typed ``user``."""

    @property
    def user(self) -> UserT:
        """The user running this task set."""
        return cast("UserT", self._user)
