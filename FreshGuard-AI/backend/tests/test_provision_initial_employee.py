from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.security import hash_password, verify_password
from scripts.provision_initial_employee import (
    EMPLOYEE_ID,
    INITIAL_PASSWORD_ENV,
    WAREHOUSE_ID,
    ProvisioningConflictError,
    main,
    provision_initial_employee,
)


def make_database():
    db = Mock()
    db.name = 'freshguard'
    db.warehouses.find_one.return_value = None
    db.users.find_one.return_value = None
    db.warehouses.update_one.return_value = SimpleNamespace(upserted_id='warehouse-id')
    db.users.update_one.return_value = SimpleNamespace(upserted_id='employee-id')
    return db


def test_provisioning_creates_expected_records_with_hashed_password():
    db = make_database()

    warehouse_created, employee_created = provision_initial_employee('initial-secret', db)

    assert warehouse_created
    assert employee_created
    warehouse_update = db.warehouses.update_one.call_args
    assert warehouse_update.args[0] == {'warehouse_id': WAREHOUSE_ID}
    assert warehouse_update.kwargs['upsert'] is True
    warehouse_doc = warehouse_update.args[1]['$setOnInsert']
    assert warehouse_doc['name'] == 'FreshGuard Mathura Warehouse'
    assert warehouse_doc['location'] == 'Mathura, Uttar Pradesh'
    assert warehouse_doc['is_active'] is True

    employee_update = db.users.update_one.call_args
    assert employee_update.args[0] == {'employee_id': EMPLOYEE_ID}
    assert employee_update.kwargs['upsert'] is True
    employee_doc = employee_update.args[1]['$setOnInsert']
    assert employee_doc['warehouse_id'] == WAREHOUSE_ID
    assert employee_doc['role'] == 'WAREHOUSE_EMPLOYEE'
    assert employee_doc['is_active'] is True
    assert employee_doc['password_hash'] != 'initial-secret'
    assert verify_password('initial-secret', employee_doc['password_hash'])


def test_rerun_does_not_overwrite_existing_records():
    db = make_database()
    existing_warehouse = {
        'warehouse_id': WAREHOUSE_ID,
        'name': 'FreshGuard Mathura Warehouse',
        'location': 'Mathura, Uttar Pradesh',
        'is_active': True,
    }
    existing_hash = hash_password('original-secret')
    existing_user = {
        'employee_id': EMPLOYEE_ID,
        'warehouse_id': WAREHOUSE_ID,
        'name': 'Krishna Mishra',
        'email': 'krishna@freshguard.ai',
        'role': 'WAREHOUSE_EMPLOYEE',
        'is_active': True,
        'password_hash': existing_hash,
    }
    db.warehouses.find_one.return_value = existing_warehouse
    db.users.find_one.return_value = existing_user
    db.warehouses.update_one.return_value = SimpleNamespace(upserted_id=None)
    db.users.update_one.return_value = SimpleNamespace(upserted_id=None)

    warehouse_created, employee_created = provision_initial_employee('new-secret', db)

    assert not warehouse_created
    assert not employee_created
    assert existing_user['password_hash'] == existing_hash
    assert 'password_hash' not in db.users.update_one.call_args.args[1].get('$set', {})
    assert 'role' not in db.users.update_one.call_args.args[1].get('$set', {})
    assert set(db.users.update_one.call_args.args[1]) == {'$setOnInsert'}


def test_conflicting_existing_user_aborts_without_writes():
    db = make_database()
    db.users.find_one.return_value = {
        'employee_id': EMPLOYEE_ID,
        'warehouse_id': WAREHOUSE_ID,
        'name': 'Krishna Mishra',
        'email': 'krishna@freshguard.ai',
        'role': 'DISPATCH_MANAGER',
        'is_active': True,
        'password_hash': 'existing-hash',
    }

    with pytest.raises(ProvisioningConflictError, match='role'):
        provision_initial_employee('initial-secret', db)

    db.warehouses.update_one.assert_not_called()
    db.users.update_one.assert_not_called()


def test_main_requires_password_environment_variable(monkeypatch, capsys):
    monkeypatch.delenv(INITIAL_PASSWORD_ENV, raising=False)

    with pytest.raises(SystemExit, match=INITIAL_PASSWORD_ENV):
        main()

    assert 'initial-secret' not in capsys.readouterr().out
