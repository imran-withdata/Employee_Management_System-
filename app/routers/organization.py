from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Employee
from app.schemas.organization import OrgNode
from app.services.organization_service import build_org_tree

router = APIRouter(
    prefix="/organization",
    tags=["Organization"],
)


@router.get("/tree", response_model=list[OrgNode])
def get_organization_tree(
    db: Session = Depends(get_db),
    current_user: Employee = Depends(get_current_user),
) -> list[dict]:
    return build_org_tree(db, current_user)