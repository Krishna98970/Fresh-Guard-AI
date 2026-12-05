from contextlib import contextmanager

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import app
from core.database import get_db
from dependencies.auth import get_current_user
from routes.workflow import (
    CustomerFeedbackInput,
    allowed_dispatch_transitions,
    _require_role,
    _alert_role_filter,
    classify_transit_event,
    customer_tracking,
    recommend_packaging,
    serialize_order,
    submit_customer_feedback,
    validate_dispatch_eligibility,
)
from services.model_manager import model_manager


class _MemoryCursor(list):
    def sort(self, key, direction=1):
        if isinstance(key, list):
            key, direction = key[0]
        self[:] = sorted(self, key=lambda row: row.get(key) or '', reverse=direction < 0)
        return self

    def skip(self, count):
        self[:] = self[count:]
        return self

    def limit(self, count):
        self[:] = self[:count]
        return self


class _MemoryCollection:
    def __init__(self, rows):
        self.rows = rows

    @staticmethod
    def _matches(row, query):
        for key, expected in query.items():
            if key == '$or':
                if not any(_MemoryCollection._matches(row, clause) for clause in expected):
                    return False
            elif isinstance(expected, dict) and '$in' in expected:
                if row.get(key) not in expected['$in']:
                    return False
            elif row.get(key) != expected:
                return False
        return True

    def find(self, query, projection=None):
        return _MemoryCursor([row.copy() for row in self.rows if self._matches(row, query)])

    def find_one(self, query, **kwargs):
        return next((row.copy() for row in self.rows if self._matches(row, query)), None)

    def count_documents(self, query):
        return sum(self._matches(row, query) for row in self.rows)


class _WorkflowReadDatabase:
    def __init__(self):
        self.orders = _MemoryCollection([
            {
                'order_id': 'order-wh1',
                'order_number': 'FG-WH1',
                'warehouse_id': 'WH-1',
                'tracking_id': 'track-private',
                'customer_name': 'Customer One',
                'customer_address': 'One Private Street',
                'customer_phone': '555-0001',
                'destination': 'One Private Street',
                'items': [{'product_name': 'Apples', 'category': 'FRUITS', 'quantity': 1, 'unit': 'kg'}],
                'priority': 'NORMAL',
                'inspection_status': 'COMPLETED',
                'inspection_decision': 'ACCEPT',
                'inspection_confidence': 95,
                'inspection_id': 'inspection-wh1',
                'packing_status': 'COMPLETED',
                'dispatch_status': 'NOT_DISPATCHED',
                'created_at': '2026-01-01',
            },
            {
                'order_id': 'order-wh2',
                'order_number': 'FG-WH2',
                'warehouse_id': 'WH-2',
                'customer_name': 'Other Customer',
                'customer_address': 'Other Private Street',
                'customer_phone': '555-0002',
                'items': [{'product_name': 'Pears', 'category': 'FRUITS', 'quantity': 1, 'unit': 'kg'}],
                'priority': 'NORMAL',
                'inspection_status': 'COMPLETED',
                'inspection_decision': 'ACCEPT',
                'packing_status': 'COMPLETED',
                'dispatch_status': 'NOT_DISPATCHED',
                'created_at': '2026-01-02',
            },
        ])
        self.dispatches = _MemoryCollection([
            {
                'dispatch_id': 'dispatch-assigned',
                'order_id': 'order-wh1',
                'order_number': 'FG-WH1',
                'warehouse_id': 'WH-1',
                'rider_id': 'RDR-1',
                'rider_employee_id': 'EMP-RIDER-1',
                'rider_name': 'Assigned Rider',
                'route': 'North route',
                'priority': 'NORMAL',
                'status': 'IN_TRANSIT',
                'expected_delivery_at': '2026-01-03',
                'status_history': [{'changed_by': 'EMP-PRIVATE'}],
                'created_at': '2026-01-01',
            },
            {
                'dispatch_id': 'dispatch-unassigned',
                'order_id': 'order-wh1',
                'order_number': 'FG-WH1-2',
                'warehouse_id': 'WH-1',
                'rider_id': 'RDR-2',
                'rider_employee_id': 'EMP-RIDER-2',
                'rider_name': 'Other Rider',
                'route': 'South route',
                'priority': 'HIGH',
                'status': 'ASSIGNED',
                'created_at': '2026-01-02',
            },
            {
                'dispatch_id': 'dispatch-other-warehouse',
                'order_id': 'order-wh2',
                'order_number': 'FG-WH2',
                'warehouse_id': 'WH-2',
                'rider_id': 'RDR-1',
                'rider_employee_id': 'EMP-RIDER-1',
                'rider_name': 'Assigned Rider',
                'status': 'IN_TRANSIT',
                'created_at': '2026-01-03',
            },
        ])
        self.riders = _MemoryCollection([
            {
                'rider_id': 'RDR-1',
                'warehouse_id': 'WH-1',
                'name': 'Assigned Rider',
                'phone': '555-1001',
                'employee_id': 'EMP-RIDER-1',
                'availability': 'ON_DELIVERY',
                'is_active': True,
            },
            {
                'rider_id': 'RDR-2',
                'warehouse_id': 'WH-1',
                'name': 'Other Rider',
                'phone': '555-1002',
                'employee_id': 'EMP-RIDER-2',
                'availability': 'AVAILABLE',
                'is_active': True,
            },
            {
                'rider_id': 'RDR-3',
                'warehouse_id': 'WH-2',
                'name': 'Outside Rider',
                'phone': '555-1003',
                'employee_id': 'EMP-RIDER-3',
                'availability': 'AVAILABLE',
                'is_active': True,
            },
        ])
        self.delivery_tracking = _MemoryCollection([
            {
                'dispatch_id': 'dispatch-assigned',
                'warehouse_id': 'WH-1',
                'latitude': 27.5,
                'longitude': 77.7,
                'source': 'GPS',
                'submitted_by': 'EMP-PRIVATE',
                'created_at': '2026-01-03',
            },
        ])
        self.temperature_readings = _MemoryCollection([])
        self.transit_events = _MemoryCollection([])


@contextmanager
def _workflow_read_client(monkeypatch, database, user):
    monkeypatch.setattr(
        model_manager,
        'load',
        lambda: setattr(model_manager, 'status', {'produce_model': 'loaded'}),
    )
    app.dependency_overrides[get_db] = lambda: database
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def test_in_transit_dispatch_cannot_be_cancelled():
    assert 'CANCELLED' not in allowed_dispatch_transitions('IN_TRANSIT')
    assert allowed_dispatch_transitions('IN_TRANSIT') == {'DELAYED', 'DELIVERED', 'FAILED'}


def test_packaging_recommendation_separates_mixed_categories():
    recommendation = recommend_packaging({
        'items': [
            {'category': 'FRUITS'},
            {'category': 'VEGETABLES'},
        ],
    })

    assert recommendation['packaging_type'] == 'SEPARATED_CORRUGATED'
    assert recommendation['source'] == 'RULE_BASED'


def test_packaging_recommendation_uses_protective_tray_for_delicate_produce():
    recommendation = recommend_packaging({'items': [{'category': 'BERRIES'}]})

    assert recommendation['packaging_type'] == 'VENTILATED_CUSHIONED_TRAY'


def test_order_serialization_does_not_expose_customer_tracking_token():
    serialized = serialize_order({'order_id': 'order-1', 'tracking_id': 'secret-token'})

    assert serialized == {'order_id': 'order-1'}


def test_role_guard_rejects_unauthorized_user():
    with pytest.raises(HTTPException) as error:
        _require_role({'role': 'WAREHOUSE_EMPLOYEE'}, 'DISPATCH_MANAGER')

    assert error.value.status_code == 403


@pytest.mark.parametrize(
    ('role', 'expected_statuses'),
    [
        ('ADMIN', (200, 200, 200, 200)),
        ('WAREHOUSE_EMPLOYEE', (200, 403, 403, 403)),
        ('QUALITY_MANAGER', (200, 200, 403, 403)),
        ('PACKING_OPERATOR', (200, 403, 403, 403)),
        ('DISPATCH_MANAGER', (403, 200, 200, 200)),
        ('RIDER', (403, 200, 403, 403)),
    ],
)
def test_workflow_read_endpoints_enforce_role_matrix(monkeypatch, role, expected_statuses):
    database = _WorkflowReadDatabase()
    user = {'role': role, 'warehouse_id': 'WH-1', 'employee_id': 'EMP-RIDER-1'}

    with _workflow_read_client(monkeypatch, database, user) as client:
        orders = client.get('/api/orders?limit=100')
        dispatches = client.get('/api/dispatch')
        eligible = client.get('/api/dispatch/eligible')
        riders = client.get('/api/riders')

    assert (
        orders.status_code,
        dispatches.status_code,
        eligible.status_code,
        riders.status_code,
    ) == expected_statuses
    if orders.status_code == 200:
        order_rows = orders.json()['data']
        assert {row['order_id'] for row in order_rows} == {'order-wh1'}
        if role == 'ADMIN':
            assert order_rows[0]['customer_name'] == 'Customer One'
            assert 'tracking_id' not in order_rows[0]
        else:
            assert not {'customer_name', 'customer_address', 'customer_phone', 'destination', 'tracking_id'} & order_rows[0].keys()
        if role == 'QUALITY_MANAGER':
            assert set(order_rows[0]) == {
                'order_id', 'order_number', 'items', 'inspection_status', 'inspection_decision',
                'inspection_confidence', 'inspection_id', 'created_at',
            }
    if dispatches.status_code == 200:
        dispatch_rows = dispatches.json()['data']
        assert 'dispatch-other-warehouse' not in {row['dispatch_id'] for row in dispatch_rows}
        if role == 'RIDER':
            assert {row['dispatch_id'] for row in dispatch_rows} == {'dispatch-assigned'}
            assert 'rider_employee_id' not in dispatch_rows[0]
            assert 'status_history' not in dispatch_rows[0]
        elif role == 'QUALITY_MANAGER':
            quality_fields = {'dispatch_id', 'order_number', 'status', 'expected_delivery_at'}
            assert all(
                {'dispatch_id', 'order_number', 'status'} <= row.keys()
                and row.keys() <= quality_fields
                for row in dispatch_rows
            )
    if eligible.status_code == 200:
        eligible_row = eligible.json()['data'][0]
        assert set(eligible_row) == {'order_id', 'order_number', 'priority'}
    if riders.status_code == 200:
        rider_rows = riders.json()['data']
        assert {row['rider_id'] for row in rider_rows} == {'RDR-1', 'RDR-2'}
        if role == 'DISPATCH_MANAGER':
            assert all('employee_id' not in row for row in rider_rows)


def test_rider_can_read_only_assigned_delivery_details(monkeypatch):
    database = _WorkflowReadDatabase()
    user = {'role': 'RIDER', 'warehouse_id': 'WH-1', 'employee_id': 'EMP-RIDER-1'}

    with _workflow_read_client(monkeypatch, database, user) as client:
        assigned = client.get('/api/delivery/dispatch-assigned/history')
        unassigned = client.get('/api/delivery/dispatch-unassigned/history')
        other_warehouse = client.get('/api/delivery/dispatch-other-warehouse/history')
        single_unassigned = client.get('/api/dispatch/dispatch-unassigned')

    assert assigned.status_code == 200
    assert 'submitted_by' not in assigned.json()['locations'][0]
    assert unassigned.status_code == 403
    assert other_warehouse.status_code == 404
    assert single_unassigned.status_code == 403


def test_quality_manager_delivery_history_contains_only_quality_data(monkeypatch):
    database = _WorkflowReadDatabase()
    user = {'role': 'QUALITY_MANAGER', 'warehouse_id': 'WH-1', 'employee_id': 'EMP-QUALITY'}

    with _workflow_read_client(monkeypatch, database, user) as client:
        history = client.get('/api/delivery/dispatch-assigned/history')

    assert history.status_code == 200
    assert history.json()['locations'] == []


def test_admin_workflow_reads_remain_warehouse_scoped(monkeypatch):
    database = _WorkflowReadDatabase()
    user = {'role': 'ADMIN', 'warehouse_id': 'WH-1', 'employee_id': 'EMP-ADMIN'}

    with _workflow_read_client(monkeypatch, database, user) as client:
        orders = client.get('/api/orders?limit=100').json()['data']
        dispatches = client.get('/api/dispatch').json()['data']
        eligible = client.get('/api/dispatch/eligible').json()['data']
        riders = client.get('/api/riders').json()['data']

    assert {row['order_id'] for row in orders} == {'order-wh1'}
    assert {row['dispatch_id'] for row in dispatches} == {'dispatch-assigned', 'dispatch-unassigned'}
    assert {row['order_id'] for row in eligible} == {'order-wh1'}
    assert {row['rider_id'] for row in riders} == {'RDR-1', 'RDR-2'}


def test_dispatch_manager_can_manage_dispatches_but_not_warehouse_work():
    dispatch_user = {'role': 'DISPATCH_MANAGER'}

    _require_role(dispatch_user, 'ADMIN', 'DISPATCH_MANAGER')

    for permitted_roles in (
        ('ADMIN', 'WAREHOUSE_EMPLOYEE', 'QUALITY_MANAGER'),
        ('ADMIN', 'WAREHOUSE_EMPLOYEE', 'PACKING_OPERATOR'),
    ):
        with pytest.raises(HTTPException) as error:
            _require_role(dispatch_user, *permitted_roles)
        assert error.value.status_code == 403


def test_dispatch_manager_alert_scope_excludes_quality_alerts():
    assert _alert_role_filter({'role': 'DISPATCH_MANAGER'}) == {
        'category': {'$in': ['DELIVERY', 'TEMPERATURE', 'TRANSIT']},
    }
    assert _alert_role_filter({'role': 'ADMIN'}) == {}


@pytest.mark.parametrize(
    ('event_type', 'magnitude', 'expected'),
    [
        ('SHOCK', 0.4, 'INFO'),
        ('SHOCK', 1.0, 'WARNING'),
        ('SHOCK', 1.8, 'CRITICAL'),
        ('TILT', 50, 'CRITICAL'),
    ],
)
def test_transit_severity_comes_from_threshold_rules(event_type, magnitude, expected):
    assert classify_transit_event(event_type, magnitude) == expected


@pytest.mark.parametrize(
    ('order', 'expected_message'),
    [
        ({'inspection_decision': 'REJECT', 'packing_status': 'COMPLETED', 'dispatch_status': 'NOT_DISPATCHED'}, 'accepted'),
        ({'inspection_decision': 'ACCEPT', 'packing_status': 'IN_PROGRESS', 'dispatch_status': 'NOT_DISPATCHED'}, 'completed packing'),
        ({'inspection_decision': 'ACCEPT', 'packing_status': 'COMPLETED', 'dispatch_status': 'ASSIGNED'}, 'already dispatched'),
    ],
)
def test_dispatch_eligibility_rejects_orders_that_have_not_passed_all_gates(order, expected_message):
    with pytest.raises(HTTPException, match=expected_message) as error:
        validate_dispatch_eligibility(order)

    assert error.value.status_code == 409


def test_dispatch_eligibility_allows_authorized_review_after_complete_packing():
    validate_dispatch_eligibility({
        'inspection_decision': 'REJECT',
        'review_approved': True,
        'packing_status': 'COMPLETED',
        'dispatch_status': 'NOT_DISPATCHED',
    })


def test_customer_feedback_rejects_duplicate_submission():
    class Collection:
        def __init__(self, record):
            self.record = record

        def find_one(self, query):
            return self.record

    class Database:
        orders = Collection({'order_id': 'order-1', 'dispatch_status': 'DELIVERED'})
        customer_feedback = Collection({'order_id': 'order-1'})

    with pytest.raises(HTTPException, match='already been submitted') as error:
        submit_customer_feedback(
            CustomerFeedbackInput(tracking_id='private-token', rating=5),
            Database(),
        )

    assert error.value.status_code == 409


def test_customer_tracking_returns_only_safe_order_progress_fields():
    class Collection:
        def __init__(self, record=None):
            self.record = record

        def find_one(self, query, **kwargs):
            return self.record

    class Database:
        orders = Collection({
            'order_id': 'order-1',
            'order_number': 'FG-123',
            'tracking_id': 'private-token',
            'dispatch_status': 'NOT_DISPATCHED',
            'inspection_status': 'COMPLETED',
            'packing_status': 'PENDING',
            'customer_name': 'Customer',
            'customer_address': 'Private address',
            'customer_phone': 'Private phone',
        })
        dispatches = Collection()
        delivery_tracking = Collection()
        customer_feedback = Collection()

    projection = customer_tracking('private-token', Database())

    assert projection['inspection_status'] == 'COMPLETED'
    assert projection['packing_status'] == 'PENDING'
    assert 'customer_name' not in projection
    assert 'customer_address' not in projection
    assert 'customer_phone' not in projection
    assert 'tracking_id' not in projection
