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
from app.routers.employee import router as employee_router
app.include_router(employee_router,prefix="/api/v1")
"""
Verification
uvicorn app.main:app --reload
"""