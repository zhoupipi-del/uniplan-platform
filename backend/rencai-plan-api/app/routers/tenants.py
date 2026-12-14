"""多租户管理接口。"""

from __future__ import annotations

from fastapi import APIRouter

from ..deps import Db
from ..schemas import PlanTemplateOut, TenantCreateIn, TenantOut, TenantUpdateIn
from ..services import tenant as svc

router = APIRouter(prefix="/tenants", tags=["多租户管理"])


@router.get("", response_model=list[TenantOut])
def list_tenants(db: Db) -> list[TenantOut]:
    """获取所有院校租户列表。"""
    return svc.list_tenants(db)  # type: ignore[return-value]


@router.post("", response_model=TenantOut)
def create_tenant(payload: TenantCreateIn, db: Db) -> TenantOut:
    """创建新院校主体并自动初始化四大办学层次基线模板。"""
    tenant = svc.create_tenant(
        db=db,
        code=payload.code,
        name=payload.name,
        edu_level=payload.edu_level,
        domain=payload.domain,
        logo_url=payload.logo_url,
        settings=payload.settings,
    )
    db.commit()
    db.refresh(tenant)
    return tenant  # type: ignore[return-value]


@router.get("/current", response_model=TenantOut)
def get_current_tenant(db: Db) -> TenantOut:
    """获取或初始化系统默认租户。"""
    tenant = svc.get_or_create_default_tenant(db)
    db.commit()
    db.refresh(tenant)
    return tenant  # type: ignore[return-value]


@router.get("/{tenant_id}/templates", response_model=list[PlanTemplateOut])
def list_tenant_templates(tenant_id: int, db: Db) -> list[PlanTemplateOut]:
    """获取指定租户下的所有培养方案编排模板。"""
    return svc.list_tenant_templates(db, tenant_id=tenant_id)  # type: ignore[return-value]
