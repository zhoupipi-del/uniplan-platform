"""请求与响应模型。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

from .enums import Category, EduLevel, IssueLevel, MaterialKind, Nature, PlanStatus, Role, SyllabusStatus

# --------------------------------------------------------------------------
# 登录
# --------------------------------------------------------------------------


class LoginIn(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    name: str
    role: Role
    college_id: int | None = None
    major_id: int | None = None

    model_config = {"from_attributes": True}


class LoginOut(BaseModel):
    token: str
    user: UserOut


class ChangePasswordIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, description="至少 8 位")


# --------------------------------------------------------------------------
# 排课
# --------------------------------------------------------------------------


class ScheduleIn(BaseModel):
    """一门课在某学期的排课。也可以直接传 `raw` 让后端解析。"""

    semester: int = Field(ge=1, le=6)
    weekly_hours: float | None = Field(default=None, ge=0)
    marks: str = ""
    start_week: int | None = Field(default=None, ge=1, le=30)
    end_week: int | None = Field(default=None, ge=1, le=30)
    weeks: int | None = Field(default=None, ge=0)
    #: 附表里的原文，例如 `2+※（2-19）`。给了就按它解析，其余字段忽略
    raw: str | None = None


class ScheduleOut(BaseModel):
    semester: int
    weekly_hours: float | None
    marks: str
    start_week: int | None
    end_week: int | None
    weeks: int | None
    #: 回写成附表里的写法，前端直接显示
    text: str


# --------------------------------------------------------------------------
# 进程表行
# --------------------------------------------------------------------------


class PlanCourseIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    code: str = ""
    category: Category
    nature: Nature
    credits: float = Field(default=0, ge=0)
    theory_hours: int = Field(default=0, ge=0)
    practice_hours: int = Field(default=0, ge=0)
    exam: str = ""
    remark: str = ""
    goal: str = ""
    content: str = ""
    requirement: str = ""
    schedules: list[ScheduleIn] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("课程名称不能为空")
        return stripped


class PlanCoursePatch(BaseModel):
    """局部更新。锁定课的受保护字段会被服务端忽略。"""

    name: str | None = None
    code: str | None = None
    category: Category | None = None
    nature: Nature | None = None
    credits: float | None = Field(default=None, ge=0)
    theory_hours: int | None = Field(default=None, ge=0)
    practice_hours: int | None = Field(default=None, ge=0)
    exam: str | None = None
    remark: str | None = None
    goal: str | None = None
    content: str | None = None
    requirement: str | None = None
    schedules: list[ScheduleIn] | None = None


class PlanCourseOut(BaseModel):
    id: int
    course_id: int | None
    name: str
    code: str
    category: Category
    nature: Nature
    credits: float
    theory_hours: int
    practice_hours: int
    total_hours: int
    exam: str
    remark: str
    locked: bool
    sort_order: int
    goal: str
    content: str
    requirement: str
    description_source: str
    marks: str
    schedules: list[ScheduleOut]


class AddLibraryCourseIn(BaseModel):
    course_id: int
    schedules: list[ScheduleIn] = Field(default_factory=list)


class ReorderIn(BaseModel):
    course_ids: list[int] = Field(min_length=1, description="按目标顺序排列的进程行 id")


# --------------------------------------------------------------------------
# 方案
# --------------------------------------------------------------------------


class PlanCreateIn(BaseModel):
    major_id: int
    grade_year: str = Field(pattern=r"^\d{4}$")
    #: blank 空白新建；copy 从上一年复制
    mode: str = Field(default="blank", pattern="^(blank|copy)$")


class PlanCloneIn(BaseModel):
    target_grade_year: str = Field(pattern=r"^\d{4}$", description="目标年级，如 2026")


class ChaptersIn(BaseModel):
    chapters: dict[str, str]


class PlanOut(BaseModel):
    id: int
    major_id: int
    major_name: str | None = None
    grade_year: str
    version: int
    status: PlanStatus
    chapters: dict[str, str]
    return_comment: str
    parent_id: int | None
    change_reason: str
    updated_at: str | None = None


class PlanDetailOut(PlanOut):
    courses: list[PlanCourseOut]
    abilities: list["AbilityOut"]
    certs: list["PlanCertOut"]
    files: list["PlanFileOut"]
    summary: dict[str, Any]


class ReturnPlanIn(BaseModel):
    comment: str = Field(min_length=1, description="退回意见必填")


class StartChangeIn(BaseModel):
    reason: str = Field(min_length=1, description="变更理由必填")


# --------------------------------------------------------------------------
# 能力链 / 证书 / 材料
# --------------------------------------------------------------------------


class AbilityIn(BaseModel):
    post: str = ""
    task: str = ""
    #: 模板表4 的三列
    quality: str = ""
    knowledge: str = ""
    ability: str = ""
    spec: str = ""
    course_names: list[str] = Field(default_factory=list)


class AbilityOut(AbilityIn):
    id: int
    model_config = {"from_attributes": True}


class PlanCertIn(BaseModel):
    certificate_id: int | None = None
    credits: float = Field(default=0, ge=0)
    exempt: str = ""


class PlanCertOut(PlanCertIn):
    id: int
    certificate_name: str | None = None
    model_config = {"from_attributes": True}


class PlanFileOut(BaseModel):
    id: int
    kind: MaterialKind
    course_name: str
    file_name: str
    size_bytes: int
    model_config = {"from_attributes": True}


# --------------------------------------------------------------------------
# 核查
# --------------------------------------------------------------------------


class IssueOut(BaseModel):
    code: str
    level: IssueLevel
    tab: str
    location: str
    message: str
    plan_course_id: int | None = None
    suggestion: str = ""


class CheckOut(BaseModel):
    plan_id: int
    total: int
    blocking: int
    can_submit: bool
    issues: list[IssueOut]


class DiffMetric(BaseModel):
    before: float | int
    after: float | int
    diff: float | int


class DiffCourseItem(BaseModel):
    name: str
    code: str = ""
    category: str = ""
    credits: float = 0.0
    total_hours: int = 0
    change_type: str  # "added" | "removed" | "modified"
    details: list[str] = []


class DiffChapterItem(BaseModel):
    key: str
    title: str
    changed: bool


class PlanDiffOut(BaseModel):
    plan_a: dict[str, Any]
    plan_b: dict[str, Any]
    summary_diff: dict[str, DiffMetric]
    courses_diff: dict[str, Any]
    chapters_diff: list[DiffChapterItem]


class AuditLogOut(BaseModel):
    id: int
    plan_id: int | None = None
    user_id: int | None = None
    user_name: str
    action: str
    detail: str
    created_at: datetime


class BatchActionIn(BaseModel):
    plan_ids: list[int] = Field(min_length=1)
    action: str = Field(description="'publish' or 'return'")
    comment: str = ""


class BatchActionResult(BaseModel):
    plan_id: int
    success: bool
    message: str


class BatchActionOut(BaseModel):
    success_count: int
    failed_count: int
    results: list[BatchActionResult]


class DuplicateItem(BaseModel):
    key: str
    count: int
    course_ids: list[int]
    course_names: list[str]
    details: list[dict[str, Any]]


class CourseAuditOut(BaseModel):
    total_courses: int
    duplicate_codes: list[DuplicateItem]
    duplicate_names: list[DuplicateItem]
    similar_names: list[dict[str, Any]]


# --------------------------------------------------------------------------
# 专家评审批注
# --------------------------------------------------------------------------


class PlanAnnotationOut(BaseModel):
    id: int
    plan_id: int
    user_id: int | None = None
    user_name: str
    user_role: str
    section: str
    quote: str = ""
    content: str
    status: str
    created_at: datetime
    resolved_at: datetime | None = None
    resolved_by: str | None = None

    model_config = {"from_attributes": True}


class PlanAnnotationCreateIn(BaseModel):
    section: str = "general"
    quote: str = ""
    content: str = Field(min_length=1)


class PlanAnnotationUpdateIn(BaseModel):
    status: str = Field(description="'open', 'resolved', or 'rejected'")


# --------------------------------------------------------------------------
# OBE 矩阵诊断
# --------------------------------------------------------------------------


class ObeMatrixItem(BaseModel):
    indicator_id: int
    indicator_name: str
    indicator_type: str
    task: str
    courses: list[str]
    supported_credits: float
    supported_hours: int
    course_count: int
    status: str  # dangling, weak, good, strong


class ObeMatrixOut(BaseModel):
    total_indicators: int
    covered_indicators: int
    coverage_rate: float
    indicators: list[ObeMatrixItem]
    unmapped_courses: list[str]
    issues: list[dict[str, Any]]


# --------------------------------------------------------------------------
# AI 智能生成与辅助
# --------------------------------------------------------------------------


class AiAssistIn(BaseModel):
    field: str = Field(description="'goal', 'quality', 'knowledge', 'ability', 'curriculum', 'course_desc'")
    course_name: str | None = None
    prompt_extra: str = ""


class AiAssistOut(BaseModel):
    field: str
    content: str
    suggestions: list[str] = []


# --------------------------------------------------------------------------
# 通用平台拓展：多租户、模板编排、规则公式与大纲/OBE
# --------------------------------------------------------------------------


class TenantOut(BaseModel):
    id: int
    code: str
    name: str
    edu_level: EduLevel
    domain: str
    logo_url: str
    settings: dict[str, Any]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TenantCreateIn(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=120)
    edu_level: EduLevel = EduLevel.VOCATIONAL
    domain: str = ""
    logo_url: str = ""
    settings: dict[str, Any] = Field(default_factory=dict)


class TenantUpdateIn(BaseModel):
    name: str | None = None
    edu_level: EduLevel | None = None
    domain: str | None = None
    logo_url: str | None = None
    settings: dict[str, Any] | None = None
    is_active: bool | None = None


class TemplateSectionOut(BaseModel):
    id: int
    template_id: int
    section_code: str
    title: str
    section_type: str
    order_index: int
    is_required: bool
    placeholder_text: str
    config: dict[str, Any]

    model_config = {"from_attributes": True}


class TemplateSectionCreateIn(BaseModel):
    section_code: str
    title: str
    section_type: str = "rich_text"
    order_index: int = 0
    is_required: bool = True
    placeholder_text: str = ""
    config: dict[str, Any] = Field(default_factory=dict)


class TemplateSectionUpdateIn(BaseModel):
    title: str | None = None
    section_type: str | None = None
    is_required: bool | None = None
    placeholder_text: str | None = None
    config: dict[str, Any] | None = None


class TemplateSectionReorderIn(BaseModel):
    section_ids: list[int] = Field(description="新顺序排列的章节ID列表")


class PlanTemplateOut(BaseModel):
    id: int
    tenant_id: int | None
    name: str
    edu_level: EduLevel
    is_default: bool
    description: str
    created_at: datetime
    sections: list[TemplateSectionOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class PlanTemplateCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    edu_level: EduLevel = EduLevel.VOCATIONAL
    is_default: bool = False
    description: str = ""


class FormulaRuleEvalIn(BaseModel):
    formula: str = Field(description="Python安全表达式，如 practice_hours / total_hours >= 0.50")
    context: dict[str, Any] = Field(description="变量上下文字典")


class FormulaRuleEvalOut(BaseModel):
    valid: bool
    result: Any
    passed: bool
    error: str | None = None


class ObjectiveAttainmentOut(BaseModel):
    id: int
    objective_id: int
    semester: str
    class_name: str
    student_count: int
    regular_score_avg: float
    practice_score_avg: float
    exam_score_avg: float
    calculated_attainment: float
    analysis: str
    improvements: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ObjectiveAttainmentIn(BaseModel):
    semester: str = "2025-2026-1"
    class_name: str = ""
    student_count: int = Field(default=40, ge=1)
    regular_score_avg: float = Field(default=80.0, ge=0, le=100)
    practice_score_avg: float = Field(default=80.0, ge=0, le=100)
    exam_score_avg: float = Field(default=80.0, ge=0, le=100)
    analysis: str = ""
    improvements: str = ""


class SyllabusObjectiveOut(BaseModel):
    id: int
    syllabus_id: int
    code: str
    title: str
    content: str
    bloom_level: str
    graduation_indicator: str
    target_attainment: float
    attainments: list[ObjectiveAttainmentOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class SyllabusObjectiveIn(BaseModel):
    code: str = "CO1"
    title: str
    content: str
    bloom_level: str = "apply"
    graduation_indicator: str = ""
    target_attainment: float = Field(default=0.68, ge=0.0, le=1.0)


class CourseSyllabusOut(BaseModel):
    id: int
    plan_id: int
    course_id: int | None
    course_code: str
    course_name: str
    credits: float
    total_hours: int
    theory_hours: int
    practice_hours: int
    author_id: int | None
    author_name: str
    status: SyllabusStatus
    version: int
    introduction: str
    prerequisites: str
    textbooks: str
    teaching_methods: str
    assessment_weights: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    objectives: list[SyllabusObjectiveOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class CourseSyllabusCreateIn(BaseModel):
    plan_id: int
    course_name: str
    course_code: str = ""
    course_id: int | None = None
    credits: float = 2.0
    total_hours: int = 32
    theory_hours: int = 16
    practice_hours: int = 16
    introduction: str = ""
    prerequisites: str = ""
    textbooks: str = ""
    teaching_methods: str = ""
    assessment_weights: dict[str, Any] = Field(default_factory=lambda: {"regular": 0.3, "practice": 0.2, "final": 0.5})


class CourseSyllabusUpdateIn(BaseModel):
    course_name: str | None = None
    credits: float | None = None
    total_hours: int | None = None
    theory_hours: int | None = None
    practice_hours: int | None = None
    introduction: str | None = None
    prerequisites: str | None = None
    textbooks: str | None = None
    teaching_methods: str | None = None
    assessment_weights: dict[str, Any] | None = None
    status: SyllabusStatus | None = None


class ObeAttainmentSummaryOut(BaseModel):
    syllabus_id: int
    course_name: str
    overall_attainment: float
    target_attainment: float
    is_attained: bool
    objective_evaluations: list[dict[str, Any]]


PlanDetailOut.model_rebuild()
