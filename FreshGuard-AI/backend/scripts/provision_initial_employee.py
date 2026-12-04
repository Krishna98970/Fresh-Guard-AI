import os
from datetime import datetime, timezone
from typing import Any

from pymongo import ASCENDING
from pymongo.database import Database
from pymongo.errors import PyMongoError

from core.database import database
from core.security import hash_password

DATABASE_NAME = 'freshguard'
WAREHOUSE_ID = 'WH-MTH-001'
EMPLOYEE_ID = 'EMP-1001'
INITIAL_PASSWORD_ENV = 'FRESHGUARD_INITIAL_PASSWORD'


class ProvisioningConflictError(RuntimeError):
    pass


def _validate_existing_record(
    record: dict[str, Any] | None,
    expected: dict[str, object],
    record_type: str,
) -> None:
    if record is None:
        return

    conflicts = [key for key, value in expected.items() if record.get(key) != value]
    if record_type == 'employee' and not record.get('password_hash'):
        conflicts.append('password_hash')
    if conflicts:
        fields = ', '.join(sorted(set(conflicts)))
        raise ProvisioningConflictError(
            f'Existing {record_type} record conflicts in fields: {fields}; no records were modified.'
        )


def provision_initial_employee(
    password: str,
    db: Database[dict[str, object]] = database,
) -> tuple[bool, bool]:
    if db.name != DATABASE_NAME:
        raise ProvisioningConflictError(
            f'Refusing to provision: selected database must be {DATABASE_NAME}.'
        )

    now = datetime.now(timezone.utc)
    warehouse = {
        'warehouse_id': WAREHOUSE_ID,
        'name': 'FreshGuard Mathura Warehouse',
        'location': 'Mathura, Uttar Pradesh',
        'is_active': True,
        'created_at': now,
    }
    employee = {
        'employee_id': EMPLOYEE_ID,
        'warehouse_id': WAREHOUSE_ID,
        'name': 'Krishna Mishra',
        'email': 'krishna@freshguard.ai',
        'password_hash': hash_password(password),
        'role': 'WAREHOUSE_EMPLOYEE',
        'is_active': True,
        'created_at': now,
        'updated_at': now,
    }

    _validate_existing_record(
        db.warehouses.find_one({'warehouse_id': WAREHOUSE_ID}),
        {key: warehouse[key] for key in ('warehouse_id', 'name', 'location', 'is_active')},
        'warehouse',
    )
    _validate_existing_record(
        db.users.find_one({'employee_id': EMPLOYEE_ID}),
        {
            key: employee[key]
            for key in (
                'employee_id',
                'warehouse_id',
                'name',
                'email',
                'role',
                'is_active',
            )
        },
        'employee',
    )

    db.warehouses.create_index([('warehouse_id', ASCENDING)], unique=True)
    db.users.create_index([('employee_id', ASCENDING)], unique=True)

    warehouse_result = db.warehouses.update_one(
        {'warehouse_id': WAREHOUSE_ID},
        {'$setOnInsert': warehouse},
        upsert=True,
    )
    employee_result = db.users.update_one(
        {'employee_id': EMPLOYEE_ID},
        {'$setOnInsert': employee},
        upsert=True,
    )

    return warehouse_result.upserted_id is not None, employee_result.upserted_id is not None


def main() -> None:
    password = os.environ.get(INITIAL_PASSWORD_ENV)
    if password is None or not password.strip():
        raise SystemExit(f'{INITIAL_PASSWORD_ENV} must be set to a non-empty value.')
    if len(password.encode('utf-8')) > 72:
        raise SystemExit('Initial password exceeds the 72-byte bcrypt limit.')

    try:
        warehouse_created, employee_created = provision_initial_employee(password)
    except ProvisioningConflictError as exc:
        raise SystemExit(str(exc)) from None
    except PyMongoError as exc:
        raise SystemExit(
            f'Provisioning stopped after a database error ({type(exc).__name__}); '
            'no existing records were overwritten.'
        ) from None
    except ValueError:
        raise SystemExit('The initial password could not be hashed; no credentials were printed.') from None

    warehouse_status = 'created' if warehouse_created else 'already present and unchanged'
    employee_status = 'created' if employee_created else 'already present and unchanged'
    print(f'Warehouse {WAREHOUSE_ID}: {warehouse_status}.')
    print(f'Employee {EMPLOYEE_ID}: {employee_status}.')


if __name__ == '__main__':
    main()
