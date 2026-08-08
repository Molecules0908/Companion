from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class RuntimeScopeType(str, Enum):
    USER = "user"
    TRIGGER_TYPE = "trigger_type"
    SUBJECT = "subject"


class DeliveryStatus(str, Enum):
    PENDING = "pending"
    READY = "ready"
    DELIVERING = "delivering"
    DELIVERED = "delivered"
    FAILED_RETRYABLE = "failed_retryable"
    FAILED_TERMINAL = "failed_terminal"
    EXPIRED = "expired"


@dataclass(frozen=True, slots=True)
class DeliveryCreateResult:
    created: bool
    record: "ProactiveDeliveryRecord"

    def __post_init__(self) -> None:
        if not isinstance(self.created, bool):
            raise TypeError("created must be a boolean")
        if not isinstance(self.record, ProactiveDeliveryRecord):
            raise TypeError("record must be a ProactiveDeliveryRecord")


def _required_text(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be non-empty text")
    return value.strip()


def _text_set(values: Iterable[str], name: str) -> frozenset[str]:
    if isinstance(values, (str, bytes)):
        raise TypeError(f"{name} must be an iterable of strings")
    normalized = frozenset(_required_text(value, name) for value in values)
    return normalized


def _aware_datetime(value: datetime | None, name: str) -> None:
    if value is not None and (
        not isinstance(value, datetime) or value.tzinfo is None
    ):
        raise ValueError(f"{name} must be timezone-aware")


@dataclass(frozen=True, slots=True, kw_only=True)
class ProactivePreference:
    user_id: str
    enabled: bool = False
    paused_until: datetime | None = None
    timezone: str = "UTC"
    quiet_hours: tuple[int, int] | None = None
    allowed_trigger_types: frozenset[str] = field(default_factory=frozenset)
    allowed_channels: frozenset[str] = field(default_factory=frozenset)
    minimum_cooldown: timedelta = timedelta(0)
    daily_budget: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "user_id", _required_text(self.user_id, "user_id"))
        if not isinstance(self.enabled, bool):
            raise TypeError("enabled must be a boolean")
        object.__setattr__(self, "timezone", _required_text(self.timezone, "timezone"))
        try:
            ZoneInfo(self.timezone)
        except ZoneInfoNotFoundError as error:
            raise ValueError("timezone must be a valid IANA timezone") from error
        _aware_datetime(self.paused_until, "paused_until")
        _aware_datetime(self.created_at, "created_at")
        _aware_datetime(self.updated_at, "updated_at")
        if self.quiet_hours is not None:
            if (
                not isinstance(self.quiet_hours, tuple)
                or len(self.quiet_hours) != 2
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, int)
                    or not 0 <= value <= 23
                    for value in self.quiet_hours
                )
            ):
                raise ValueError("quiet_hours must be a pair of hours from 0 to 23")
        object.__setattr__(
            self,
            "allowed_trigger_types",
            _text_set(self.allowed_trigger_types, "allowed_trigger_types"),
        )
        object.__setattr__(
            self,
            "allowed_channels",
            _text_set(self.allowed_channels, "allowed_channels"),
        )
        if (
            not isinstance(self.minimum_cooldown, timedelta)
            or self.minimum_cooldown < timedelta(0)
        ):
            raise ValueError("minimum_cooldown must be a non-negative duration")
        if (
            isinstance(self.daily_budget, bool)
            or not isinstance(self.daily_budget, int)
            or self.daily_budget < 0
        ):
            raise ValueError("daily_budget must be a non-negative integer")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 0:
            raise ValueError("version must be a non-negative integer")


@dataclass(frozen=True, slots=True, kw_only=True)
class ProactiveRuntimeState:
    user_id: str
    scope_type: RuntimeScopeType
    scope_key: str
    last_evaluated_at: datetime | None = None
    last_allowed_at: datetime | None = None
    last_delivered_at: datetime | None = None
    budget_window_start: datetime | None = None
    delivered_count: int = 0
    cooldown_until: datetime | None = None
    lease_id: str | None = None
    lease_expires_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "user_id", _required_text(self.user_id, "user_id"))
        if not isinstance(self.scope_type, RuntimeScopeType):
            raise TypeError("scope_type must be a RuntimeScopeType")
        object.__setattr__(self, "scope_key", _required_text(self.scope_key, "scope_key"))
        for name in (
            "last_evaluated_at",
            "last_allowed_at",
            "last_delivered_at",
            "budget_window_start",
            "cooldown_until",
            "lease_expires_at",
            "updated_at",
        ):
            _aware_datetime(getattr(self, name), name)
        if (
            isinstance(self.delivered_count, bool)
            or not isinstance(self.delivered_count, int)
            or self.delivered_count < 0
        ):
            raise ValueError("delivered_count must be a non-negative integer")
        if (self.lease_id is None) != (self.lease_expires_at is None):
            raise ValueError("lease_id and lease_expires_at must be provided together")
        if self.lease_id is not None:
            object.__setattr__(self, "lease_id", _required_text(self.lease_id, "lease_id"))
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 0:
            raise ValueError("version must be a non-negative integer")


@dataclass(frozen=True, slots=True)
class LeaseClaimResult:
    acquired: bool
    state: ProactiveRuntimeState

    def __post_init__(self) -> None:
        if not isinstance(self.acquired, bool):
            raise TypeError("acquired must be a boolean")
        if not isinstance(self.state, ProactiveRuntimeState):
            raise TypeError("state must be a ProactiveRuntimeState")


@dataclass(frozen=True, slots=True, kw_only=True)
class ProactiveDeliveryRecord:
    delivery_id: str
    signal_id: str
    idempotency_key: str
    user_id: str
    trigger_type: str
    reason_code: str
    channel: str
    created_at: datetime
    expires_at: datetime
    updated_at: datetime
    status: DeliveryStatus = DeliveryStatus.PENDING
    subject_type: str | None = None
    subject_id: str | None = None
    attempt_count: int = 0
    next_attempt_at: datetime | None = None
    delivered_at: datetime | None = None
    provider_message_id: str | None = None
    error_code: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "delivery_id",
            "signal_id",
            "idempotency_key",
            "user_id",
            "trigger_type",
            "reason_code",
            "channel",
        ):
            object.__setattr__(self, name, _required_text(getattr(self, name), name))
        if not isinstance(self.status, DeliveryStatus):
            raise TypeError("status must be a DeliveryStatus")
        for name in (
            "created_at",
            "expires_at",
            "updated_at",
            "next_attempt_at",
            "delivered_at",
        ):
            _aware_datetime(getattr(self, name), name)
        if self.expires_at <= self.created_at:
            raise ValueError("expires_at must be after created_at")
        if self.updated_at < self.created_at:
            raise ValueError("updated_at must not be before created_at")
        if (
            isinstance(self.attempt_count, bool)
            or not isinstance(self.attempt_count, int)
            or self.attempt_count < 0
        ):
            raise ValueError("attempt_count must be a non-negative integer")
        for name in (
            "subject_type",
            "subject_id",
            "provider_message_id",
            "error_code",
        ):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _required_text(value, name))
        if (self.subject_type is None) != (self.subject_id is None):
            raise ValueError("subject_type and subject_id must be provided together")
        if self.status is DeliveryStatus.DELIVERED:
            if self.delivered_at is None:
                raise ValueError("delivered_at is required for delivered status")
        elif self.delivered_at is not None:
            raise ValueError("delivered_at is only valid for delivered status")
        if self.provider_message_id is not None and self.status is not DeliveryStatus.DELIVERED:
            raise ValueError("provider_message_id is only valid for delivered status")
        if self.next_attempt_at is not None:
            if self.status not in {
                DeliveryStatus.READY,
                DeliveryStatus.FAILED_RETRYABLE,
            }:
                raise ValueError("next_attempt_at is only valid for retryable delivery")
            if self.next_attempt_at < self.updated_at:
                raise ValueError("next_attempt_at must not be before updated_at")
        if self.status is DeliveryStatus.FAILED_RETRYABLE:
            if self.next_attempt_at is None:
                raise ValueError("next_attempt_at is required for retryable delivery")
            if self.error_code is None:
                raise ValueError("error_code is required for retryable delivery")
