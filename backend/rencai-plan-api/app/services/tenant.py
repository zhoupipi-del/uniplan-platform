"""多租户（高校/机构主体）与多院校办学层次基线模板服务。"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..enums import EduLevel
from ..models import PlanTemplate, TemplateSection, Tenant


# --------------------------------------------------------------------------
# 四大办学层次官方基线模板章节定义
# --------------------------------------------------------------------------

VOCATIONAL_SECTIONS = [
    ("SEC-01", "第一章 专业名称与专业代码", "rich_text", 1, True, "含专业归属专业群、修业年限与招生对象"),
    ("SEC-02", "第二章 入学要求与修业年限", "rich_text", 2, True, "高中毕业/中职毕业，全日制三年"),
    ("SEC-03", "第三章 职业面向与培养目标", "rich_text", 3, True, "主要岗位群、职业技能等级证书与目标要求"),
    ("SEC-04", "第四章 培养规格与毕业要求", "rich_text", 4, True, "思想政治素质、职业素养、知识规格与能力规格"),
    ("SEC-05", "第五章 岗位典型任务与能力链", "ability", 5, True, "工作任务 → 素质/知识/能力映射矩阵（表3、表4）"),
    ("SEC-06", "第六章 课程设置与学分学时要求", "rich_text", 6, True, "公共基础课、专业核心课与集中实践要求"),
    ("SEC-07", "第七章 教学进程总体安排与进程表", "schedule", 7, True, "附表1教学进程全景大宽表"),
    ("SEC-08", "第八章 实施保障体系", "rich_text", 8, True, "师资队伍、实训条件、数字化资源与教学方法"),
    ("SEC-09", "第九章 毕业条件与学分毕业标准", "rich_text", 9, True, "最低毕业总学分与必修学分红线"),
    ("SEC-10", "第十章 编制说明与佐证材料", "materials", 10, False, "行业调研报告、课程标准与论证意见附件"),
]

UNDERGRADUATE_SECTIONS = [
    ("SEC-01", "第一章 专业培养目标", "rich_text", 1, True, "面向学科前沿与产业需求的德智体美劳全面发展高素质专门人才"),
    ("SEC-02", "第二章 毕业要求与指标点分解", "ability", 2, True, "工程教育认证/师范认证 12 条毕业要求分解指标点"),
    ("SEC-03", "第三章 学制与学士学位授予条件", "rich_text", 3, True, "标准学制四年，授予工学/理学/文学等学士学位"),
    ("SEC-04", "第四章 主干学科与专业核心课程", "rich_text", 4, True, "学科大类平台课、学科基础课与专业核心课"),
    ("SEC-05", "第五章 课程体系与培养目标支撑矩阵", "obe_matrix", 5, True, "课程对毕业要求指标点的支撑矩阵图（H/M/L）"),
    ("SEC-06", "第六章 指导性教学计划进程表", "schedule", 6, True, "八学期课程安排、学分学时与考核方式"),
    ("SEC-07", "第七章 集中综合实践教学与创新创业", "rich_text", 7, True, "毕业设计（论文）、专业实习与创新学分"),
    ("SEC-08", "第八章 最低毕业学分要求与毕业审核", "rich_text", 8, True, "通识必修、学科必修、专业选修与实践环节学分统计"),
]

VOCATIONAL_UNDERGRAD_SECTIONS = [
    ("SEC-01", "第一章 专业名称、招生对象与学制学位", "rich_text", 1, True, "全日制职业本科四年，授予相应专业学士学位"),
    ("SEC-02", "第二章 产业背景与高端技术技能人才培养目标", "rich_text", 2, True, "对接区域高端支柱产业与关键工艺技术研发"),
    ("SEC-03", "第三章 复合型工程技术素质与能力规格", "ability", 3, True, "系统工程思维、数字化设计与复杂工程问题解决能力"),
    ("SEC-04", "第四章 岗课赛证协同与模块化课程体系", "rich_text", 4, True, "产教融合平台课、职业资格高级证书置换"),
    ("SEC-05", "第五章 教学进程计划总体进度表", "schedule", 5, True, "理论与深度工程实训结合进程安排"),
    ("SEC-06", "第六章 OBE 毕业要求支撑矩阵拓扑图", "obe_matrix", 6, True, "职业本科毕业能力指标点与课程支撑关系"),
    ("SEC-07", "第七章 双师型师资与产教融合工程中心保障", "rich_text", 7, True, "工程实践工作站、校企双导师与联合研发项目"),
    ("SEC-08", "第八章 毕业设计（真实企业工程项目）与毕业条件", "rich_text", 8, True, "真题真做工程设计与毕业标准"),
]

SECONDARY_SECTIONS = [
    ("SEC-01", "第一章 专业名称与专业代码", "rich_text", 1, True, "中等职业学校专业规范目录"),
    ("SEC-02", "第二章 入学要求与修业年限", "rich_text", 2, True, "初中毕业，全日制三年"),
    ("SEC-03", "第三章 培养目标与职业技能方向", "rich_text", 3, True, "培养中级技能人才，兼顾高职单招与对口升学"),
    ("SEC-04", "第四章 综合素质与职业技能规格", "ability", 4, True, "文明礼貌、敬业奉献、工匠精神与基础实操技能"),
    ("SEC-05", "第五章 课程结构与教学进程表", "schedule", 5, True, "公共基础课程（语数英德育等）与专业技能课"),
    ("SEC-06", "第六章 顶岗实习与职业技能考证", "rich_text", 6, True, "跟岗顶岗实习与 1+X 证书要求"),
    ("SEC-07", "第七章 毕业标准与考核评价", "rich_text", 7, True, "学业成绩、实习鉴定与毕业要求"),
]


# --------------------------------------------------------------------------
# 租户 CRUD 与初始化
# --------------------------------------------------------------------------


def get_or_create_default_tenant(db: Session) -> Tenant:
    """获取或初始化系统默认主租户。"""
    tenant = db.scalar(select(Tenant).where(Tenant.code == "default"))
    if tenant is None:
        tenant = Tenant(
            code="default",
            name="国家示范性高等院校",
            edu_level=EduLevel.VOCATIONAL,
            domain="localhost",
            logo_url="/logo.png",
            settings={
                "semesters_count": 6,
                "credit_hour_ratio": 16,
                "practice_ratio_min": 0.50,
                "public_ratio_range": [0.25, 0.35],
                "core_courses_range": [6, 8],
                "credits_range": [120, 135],
            },
            is_active=True,
        )
        db.add(tenant)
        db.flush()
        # 为默认租户初始化模板
        init_templates_for_tenant(db, tenant.id)
    return tenant


def list_tenants(db: Session) -> list[Tenant]:
    return list(db.scalars(select(Tenant).order_by(Tenant.id.asc())).all())


def create_tenant(
    db: Session,
    code: str,
    name: str,
    edu_level: EduLevel = EduLevel.VOCATIONAL,
    domain: str = "",
    logo_url: str = "",
    settings: dict[str, Any] | None = None,
) -> Tenant:
    tenant = Tenant(
        code=code.strip().lower(),
        name=name.strip(),
        edu_level=edu_level,
        domain=domain.strip(),
        logo_url=logo_url.strip(),
        settings=settings or {
            "semesters_count": 8 if edu_level == EduLevel.UNDERGRADUATE else 6,
            "credit_hour_ratio": 16,
            "practice_ratio_min": 0.35 if edu_level == EduLevel.UNDERGRADUATE else 0.50,
        },
        is_active=True,
    )
    db.add(tenant)
    db.flush()
    init_templates_for_tenant(db, tenant.id)
    return tenant


def init_templates_for_tenant(db: Session, tenant_id: int) -> None:
    """为院校租户自动初始化四大办学层次官方基线模板。"""
    templates_info = [
        ("高职专科官方教学标准标准模板", EduLevel.VOCATIONAL, VOCATIONAL_SECTIONS, True),
        ("普通高等学校本科培养方案规范模板", EduLevel.UNDERGRADUATE, UNDERGRADUATE_SECTIONS, False),
        ("职业本科高层次工程技术技能模板", EduLevel.VOCATIONAL_UNDERGRAD, VOCATIONAL_UNDERGRAD_SECTIONS, False),
        ("中等职业学校人才培养方案指导模板", EduLevel.SECONDARY, SECONDARY_SECTIONS, False),
    ]

    for name, level, sec_list, is_def in templates_info:
        tpl = PlanTemplate(
            tenant_id=tenant_id,
            name=name,
            edu_level=level,
            is_default=is_def,
            description=f"对齐教育部《职业教育专业目录》及普通高校本科专业类教学质量国家标准的【{level.value}】规范模板",
        )
        db.add(tpl)
        db.flush()

        for code, title, stype, order_idx, req, placeholder in sec_list:
            sec = TemplateSection(
                template_id=tpl.id,
                section_code=code,
                title=title,
                section_type=stype,
                order_index=order_idx,
                is_required=req,
                placeholder_text=placeholder,
            )
            db.add(sec)
    db.flush()


def list_tenant_templates(db: Session, tenant_id: int | None = None) -> list[PlanTemplate]:
    query = select(PlanTemplate)
    if tenant_id is not None:
        query = query.where(PlanTemplate.tenant_id == tenant_id)
    return list(db.scalars(query.order_by(PlanTemplate.id.asc())).all())
