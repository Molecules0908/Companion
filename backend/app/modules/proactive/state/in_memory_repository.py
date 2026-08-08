from threading import RLock

from app.modules.proactive.state.models import (
    DeliveryStatus,
    DeliveryCreateResult,
    ProactiveDeliveryRecord,
    ProactivePreference,
    ProactiveRuntimeState,
    RuntimeScopeType,
)


class InMemoryProactivePreferenceRepository:
    """Process-local preference adapter for explicit runtime composition."""

    def __init__(self) -> None:
        self._items: dict[str, ProactivePreference] = {}
        self._lock = RLock()

    def get(self, user_id: str) -> ProactivePreference | None:
        with self._lock:
            return self._items.get(user_id)

    def save(self, preference: ProactivePreference) -> None:
        with self._lock:
            self._items[preference.user_id] = preference

    def mutate(self, user_id, transition):
        with self._lock:
            result = transition(self._items.get(user_id))
            self._items[user_id] = result
            return result


class InMemoryProactiveRuntimeStateRepository:
    """Process-local atomic adapter for proactive runtime state."""

    def __init__(self) -> None:
        self._items: dict[
            tuple[str, RuntimeScopeType, str],
            ProactiveRuntimeState,
        ] = {}
        self._lock = RLock()
        self._accounted_deliveries: set[str] = set()

    def get(
        self,
        user_id: str,
        scope_type: RuntimeScopeType,
        scope_key: str,
    ) -> ProactiveRuntimeState | None:
        with self._lock:
            return self._items.get((user_id, scope_type, scope_key))

    def save(self, state: ProactiveRuntimeState) -> None:
        key = (state.user_id, state.scope_type, state.scope_key)
        with self._lock:
            self._items[key] = state

    def mutate(
        self,
        user_id: str,
        scope_type: RuntimeScopeType,
        scope_key: str,
        transition,
    ) -> ProactiveRuntimeState:
        key = (user_id, scope_type, scope_key)
        with self._lock:
            result = transition(self._items.get(key))
            self._items[key] = result
            return result

    def account_delivery(
        self,
        user_id: str,
        delivery_id: str,
        transition,
    ) -> ProactiveRuntimeState:
        key = (user_id, RuntimeScopeType.USER, user_id)
        with self._lock:
            current = self._items.get(key)
            if delivery_id in self._accounted_deliveries:
                if current is None:
                    raise RuntimeError("accounted delivery has no runtime state")
                return current
            result = transition(current)
            self._items[key] = result
            self._accounted_deliveries.add(delivery_id)
            return result


class InMemoryProactiveDeliveryRepository:
    """Process-local delivery state adapter with atomic idempotency."""

    def __init__(self) -> None:
        self._items: dict[str, ProactiveDeliveryRecord] = {}
        self._idempotency: dict[str, str] = {}
        self._lock = RLock()

    def get(self, delivery_id: str) -> ProactiveDeliveryRecord | None:
        with self._lock:
            return self._items.get(delivery_id)

    def get_by_idempotency_key(
        self,
        idempotency_key: str,
    ) -> ProactiveDeliveryRecord | None:
        with self._lock:
            delivery_id = self._idempotency.get(idempotency_key)
            return None if delivery_id is None else self._items[delivery_id]

    def list_delivered(
        self,
        user_id: str,
    ) -> tuple[ProactiveDeliveryRecord, ...]:
        with self._lock:
            return tuple(
                record
                for record in self._items.values()
                if record.user_id == user_id
                and record.status is DeliveryStatus.DELIVERED
            )

    def save(self, record: ProactiveDeliveryRecord) -> None:
        with self._lock:
            existing = self._idempotency.get(record.idempotency_key)
            if existing is not None and existing != record.delivery_id:
                raise ValueError("idempotency key already belongs to another delivery")
            self._items[record.delivery_id] = record
            self._idempotency[record.idempotency_key] = record.delivery_id

    def create_if_absent(
        self,
        record: ProactiveDeliveryRecord,
    ) -> DeliveryCreateResult:
        with self._lock:
            existing_id = self._idempotency.get(record.idempotency_key)
            if existing_id is not None:
                return DeliveryCreateResult(
                    created=False,
                    record=self._items[existing_id],
                )
            self._items[record.delivery_id] = record
            self._idempotency[record.idempotency_key] = record.delivery_id
            return DeliveryCreateResult(created=True, record=record)

    def mutate(self, delivery_id: str, transition) -> ProactiveDeliveryRecord:
        with self._lock:
            result = transition(self._items.get(delivery_id))
            self.save(result)
            return result
