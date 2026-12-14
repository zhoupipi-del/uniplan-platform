"""培养方案编排模板与章节低代码工作室服务。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..enums import EduLevel
from ..models import PlanTemplate, TemplateSection


def get_template(db: Session, template_id: int) -> PlanTemplate:
    template = db.get(PlanTemplate, template_id)
    if template is None:
        raise HTTPException(status_code=404, detail=f"模板不存在: ID={template_id}")
    return template


def create_template(
    db: Session,
    name: str,
    edu_level: EduLevel = EduLevel.VOCATIONAL,
    tenant_id: int | None = None,
    is_default: bool = False,
    description: str = "",
) -> PlanTemplate:
    template = PlanTemplate(
        name=name.strip(),
        edu_level=edu_level,
        tenant_id=tenant_id,
        is_default=is_default,
        description=description.strip(),
    )
    db.add(template)
    db.flush()
    return template


def add_section(
    db: Session,
    template_id: int,
    section_code: str,
    title: str,
    section_type: str = "rich_text",
    order_index: int = 0,
    is_required: bool = True,
    placeholder_text: str = "",
    config: dict[str, Any] | None = None,
) -> TemplateSection:
    template = get_template(db, template_id)
    if order_index <= 0:
        order_index = len(template.sections) + 1

    section = TemplateSection(
        template_id=template.id,
        section_code=section_code.strip(),
        title=title.strip(),
        section_type=section_type.strip(),
        order_index=order_index,
        is_required=is_required,
        placeholder_text=placeholder_text.strip(),
        config=config or {},
    )
    db.add(section)
    db.flush()
    return section


def update_section(
    db: Session,
    section_id: int,
    title: str | None = None,
    section_type: str | None = None,
    is_required: bool | None = None,
    placeholder_text: str | None = None,
    config: dict[str, Any] | None = None,
) -> TemplateSection:
    section = db.get(TemplateSection, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail=f"模板章节不存在: ID={section_id}")

    if title is not None:
        section.title = title.strip()
    if section_type is not None:
        section.section_type = section_type.strip()
    if is_required is not None:
        section.is_required = is_required
    if placeholder_text is not None:
        section.placeholder_text = placeholder_text.strip()
    if config is not None:
        section.config = config

    db.flush()
    return section


def delete_section(db: Session, section_id: int) -> None:
    section = db.get(TemplateSection, section_id)
    if section is None:
        raise HTTPException(status_code=404, detail=f"模板章节不存在: ID={section_id}")
    db.delete(section)
    db.flush()


def reorder_sections(db: Session, template_id: int, section_ids: list[int]) -> list[TemplateSection]:
    """根据前端拖拽结果重排模板章节序号。"""
    template = get_template(db, template_id)
    section_map = {sec.id: sec for sec in template.sections}

    for idx, sec_id in enumerate(section_ids, start=1):
        if sec_id in section_map:
            section_map[sec_id].order_index = idx

    db.flush()
    db.refresh(template)
    return sorted(template.sections, key=lambda s: s.order_index)


def clone_template(db: Session, template_id: int, new_name: str, tenant_id: int | None = None) -> PlanTemplate:
    """复制一个已有模板作为自定义基础版本。"""
    src = get_template(db, template_id)
    new_template = PlanTemplate(
        name=new_name.strip(),
        edu_level=src.edu_level,
        tenant_id=tenant_id or src.tenant_id,
        is_default=False,
        description=f"复制自模板【{src.name}】",
    )
    db.add(new_template)
    db.flush()

    for sec in src.sections:
        new_sec = TemplateSection(
            template_id=new_template.id,
            section_code=sec.section_code,
            title=sec.title,
            section_type=sec.section_type,
            order_index=sec.order_index,
            is_required=sec.is_required,
            placeholder_text=sec.placeholder_text,
            config=dict(sec.config),
        )
        db.add(new_sec)

    db.flush()
    db.refresh(new_template)
    return new_template
