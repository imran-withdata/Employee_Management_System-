from app.models import Employee


def can_view_employee(current_user: Employee, target: Employee) -> bool:
    # Verifies whether the `current_user` has the right to view the information of the target user.
    if current_user.role == "HR_ADMIN":
        return True

    if current_user.role == "MANAGER":
        return target.id == current_user.id or target.manager_id == current_user.id

    return target.id == current_user.id