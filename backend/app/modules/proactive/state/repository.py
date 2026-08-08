from collections.abc import Callable
from typing import Protocol, runtime_checkable

from app.modules.proactive.state.models import (
    DeliveryCreateResult,
    ProactiveDeliveryRecord,
    ProactivePreference,
    ProactiveRuntimeState,
    RuntimeScopeType,
)


@runtime_checkable
class ProactivePreferenceRepository(Protocol):
    def get(self, user_id: str) -> ProactivePreference | None: ...

    def save(self, preference: ProactivePreference) -> None: ...

    def mutate(
        self,
        user_id: str,
        transition: Callable[
            [ProactivePreference | None],
            ProactivePreference,
        ],
    ) -> ProactivePreference: ...


@runtime_checkable
class ProactiveRuntimeStateRepository(Protocol):
    def get(
        self,
        user_id: str,
        scope_type: RuntimeScopeType,
        scope_key: str,
    ) -> ProactiveRuntimeState | None: ...

    def save(self, state: ProactiveRuntimeState) -> None: ...

    def mutate(
        self,
        user_id: str,
        scope_type: RuntimeScopeType,
        scope_key: str,
        transition: Callable[
            [ProactiveRuntimeState | None],
            ProactiveRuntimeState,
        ],
    ) -> ProactiveRuntimeState: ...

    def account_delivery(
        self,
        user_id: str,
        delivery_id: str,
        transition: Callable[
            [ProactiveRuntimeState | None],
            ProactiveRuntimeState,
        ],
    ) -> ProactiveRuntimeState: ...


@runtime_checkable
class ProactiveDeliveryRepository(Protocol):
    def get(self, delivery_id: str) -> ProactiveDeliveryRecord | None: ...

    def get_by_idempotency_key(
        self,
        idempotency_key: str,
    ) -> ProactiveDeliveryRecord | None: ...

    def list_delivered(
        self,
        user_id: str,
    ) -> tuple[ProactiveDeliveryRecord, ...]: ...

    def save(self, record: ProactiveDeliveryRecord) -> None: ...

    def create_if_absent(
        self,
        record: ProactiveDeliveryRecord,
    ) -> DeliveryCreateResult: ...

    def mutate(
        self,
        delivery_id: str,
        transition: Callable[
            [ProactiveDeliveryRecord | None],
            ProactiveDeliveryRecord,
        ],
    ) -> ProactiveDeliveryRecord: ...
