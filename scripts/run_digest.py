import argparse
import sys

from app.database import SessionLocal
from app.models.employee import Employee
from app.services.digest_service import run_digests


def main() -> int:
    parser = argparse.ArgumentParser(description="Run daily email digests.")
    parser.add_argument("--hr-email", required=True, help="Email of an active HR user.")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        actor = (
            db.query(Employee)
            .filter(Employee.email == args.hr_email, Employee.is_active.is_(True))
            .first()
        )
        if actor is None:
            print(f"Active HR user not found: {args.hr_email}", file=sys.stderr)
            return 1

        result = run_digests(db=db, actor=actor, log_date=None)
        print(result.model_dump_json(indent=2))
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())