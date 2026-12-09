from app.models.activity_log import ActivityLog
from app.models.employee import Employee


def can_view_employee(current_user: Employee,target_employee: Employee,) -> bool:
    if current_user.role == "HR_ADMIN":
        return True

    if current_user.id == target_employee.id:
        return True

    if (
        current_user.role == "MANAGER"
        and target_employee.manager_id == current_user.id
    ):
        return True

    return False



# ..................GET /activity-logs/{log_id}............
def can_view_log(current_user: Employee,log: ActivityLog,owner: Employee | None,) -> bool:
    if current_user.role == "HR_ADMIN":
        return True

    if log.employee_id == current_user.id:
        return True

    if (
        current_user.role == "MANAGER"
        and owner is not None
        and owner.manager_id == current_user.id
    ):
        return True

    return False