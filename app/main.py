from fastapi import FastAPI




app = FastAPI(title="Employee Management System(EMS)")



# .................connect routers/heath.py.......... 
from app.routers.health import router as health_router
# Added a health router with the /api/v1 prefix
app.include_router(health_router, prefix = "/api/v1")

# .................connect routers/auth.py..........
from app.routers.auth import router as auth_router
app.include_router(auth_router,prefix="/api/v1")


# .................connect routers/employee.py..........
from app.routers.employee import router as employees_router
app.include_router(employees_router,prefix="/api/v1")

# .................connect routers/departmrnts.py..........
from app.routers import departments
app.include_router(departments.router, prefix="/api/v1")

# ...................connect routers/organization.py
from app.routers import organization
app.include_router(organization.router, prefix="/api/v1")

# ...................connect routers/managers.py
from app.routers import managers
app.include_router(managers.router, prefix="/api/v1")

# ...................connect routers/activity_losg.py
from app.routers import activity_logs
app.include_router(activity_logs.router, prefix="/api/v1")


# .........................connect routers/notification.py
from app.routers import notifications
app.include_router(notifications.router, prefix="/api/v1")

# ............................connect routers/admin.py............
from app.routers import admin
app.include_router(admin.router, prefix="/api/v1")


# app.include_router(admin.router, prefix="/api/v1")
"""
Verification
uvicorn app.main:app --reload
"""