"""低代码模板编排工作室与规则公式沙箱接口。"""

from __future__ import annotations

from fastapi import APIRouter

from ..deps import Db
from ..rules.formula import evaluate_formula
from ..schemas import (
    FormulaRuleEvalIn,
    FormulaRuleEvalOut,
    PlanTemplateCreateIn,
    PlanTemplateOut,
    TemplateSectionCreateIn,
    TemplateSectionOut,
    TemplateSectionReorderIn,
    TemplateSectionUpdateIn,
)
from ..services import template_editor as svc
from ..services import tenant as tenant_svc

router = APIRouter(prefix="/templates", tags=["模板编排工作室"])


@router.get("", response_model=list[PlanTemplateOut])
def list_templates(db: Db, tenant_id: int | None = None) -> list[PlanTemplateOut]:
    """获取所有培养方案编排模板。"""
    return tenant_svc.list_tenant_templates(db, tenant_id=tenant_id)  # type: ignore[return-value]


@router.post("", response_model=PlanTemplateOut)
def create_template(payload: PlanTemplateCreateIn, db: Db) -> PlanTemplateOut:
    """新建自定义方案模板。"""
    tpl = svc.create_template(
        db=db,
        name=payload.name,
        edu_level=payload.edu_level,
        is_default=payload.is_default,
        description=payload.description,
    )
    db.commit()
    db.refresh(tpl)
    return tpl  # type: ignore[return-value]


@router.get("/{template_id}", response_model=PlanTemplateOut)
def get_template(template_id: int, db: Db) -> PlanTemplateOut:
    """获取单个方案模板详情（含完整排序章节）。"""
    return svc.get_template(db, template_id)  # type: ignore[return-value]


@router.post("/{template_id}/clone", response_model=PlanTemplateOut)
def clone_template(template_id: int, name: str, db: Db) -> PlanTemplateOut:
    """克隆已有模板为自定义新模板。"""
    cloned = svc.clone_template(db, template_id, name)
    db.commit()
    db.refresh(cloned)
    return cloned  # type: ignore[return-value]


@router.post("/{template_id}/sections", response_model=TemplateSectionOut)
def add_section(template_id: int, payload: TemplateSectionCreateIn, db: Db) -> TemplateSectionOut:
    """为模板添加新章节。"""
    sec = svc.add_section(
        db=db,
        template_id=template_id,
        section_code=payload.section_code,
        title=payload.title,
        section_type=payload.section_type,
        order_index=payload.order_index,
        is_required=payload.is_required,
        placeholder_text=payload.placeholder_text,
        config=payload.config,
    )
    db.commit()
    db.refresh(sec)
    return sec  # type: ignore[return-value]


@router.put("/sections/{section_id}", response_model=TemplateSectionOut)
def update_section(section_id: int, payload: TemplateSectionUpdateIn, db: Db) -> TemplateSectionOut:
    """修改模板章节配置。"""
    sec = svc.update_section(
        db=db,
        section_id=section_id,
        title=payload.title,
        section_type=payload.section_type,
        is_required=payload.is_required,
        placeholder_text=payload.placeholder_text,
        config=payload.config,
    )
    db.commit()
    db.refresh(sec)
    return sec  # type: ignore[return-value]


@router.delete("/sections/{section_id}")
def delete_section(section_id: int, db: Db) -> dict[str, bool]:
    """删除指定模板章节。"""
    svc.delete_section(db, section_id)
    db.commit()
    return {"success": True}


@router.post("/{template_id}/sections/reorder", response_model=list[TemplateSectionOut])
def reorder_sections(template_id: int, payload: TemplateSectionReorderIn, db: Db) -> list[TemplateSectionOut]:
    """可视化拖拽重排章节顺序。"""
    secs = svc.reorder_sections(db, template_id, payload.section_ids)
    db.commit()
    return secs  # type: ignore[return-value]


@router.post("/rules/evaluate", response_model=FormulaRuleEvalOut)
def evaluate_rule_formula(payload: FormulaRuleEvalIn) -> FormulaRuleEvalOut:
    """低代码规则公式沙箱试算。用于配置规则时即时验证表达式与数据。"""
    passed, result, error = evaluate_formula(payload.formula, payload.context)
    return FormulaRuleEvalOut(
        valid=(error is None),
        result=result,
        passed=passed,
        error=error,
    )
