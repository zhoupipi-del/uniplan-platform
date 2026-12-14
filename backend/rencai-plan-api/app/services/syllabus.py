"""课程大纲 (Syllabus) 管理与 OBE 达成度评价计算闭环服务。"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..enums import SyllabusStatus
from ..models import CourseSyllabus, ObjectiveAttainment, PlanCourse, SyllabusObjective


def get_syllabus(db: Session, syllabus_id: int) -> CourseSyllabus:
    syllabus = db.get(CourseSyllabus, syllabus_id)
    if syllabus is None:
        raise HTTPException(status_code=404, detail=f"课程教学大纲不存在: ID={syllabus_id}")
    return syllabus


def list_syllabuses_for_plan(db: Session, plan_id: int) -> list[CourseSyllabus]:
    return list(
        db.scalars(
            select(CourseSyllabus).where(CourseSyllabus.plan_id == plan_id).order_by(CourseSyllabus.id.asc())
        ).all()
    )


def create_syllabus(
    db: Session,
    plan_id: int,
    course_name: str,
    course_code: str = "",
    course_id: int | None = None,
    credits: float = 2.0,
    total_hours: int = 32,
    theory_hours: int = 16,
    practice_hours: int = 16,
    author_id: int | None = None,
    author_name: str = "",
    introduction: str = "",
    prerequisites: str = "",
    textbooks: str = "",
    teaching_methods: str = "",
    assessment_weights: dict[str, Any] | None = None,
) -> CourseSyllabus:
    weights = assessment_weights or {"regular": 0.3, "practice": 0.2, "final": 0.5}

    syllabus = CourseSyllabus(
        plan_id=plan_id,
        course_name=course_name.strip(),
        course_code=course_code.strip(),
        course_id=course_id,
        credits=credits,
        total_hours=total_hours,
        theory_hours=theory_hours,
        practice_hours=practice_hours,
        author_id=author_id,
        author_name=author_name.strip(),
        status=SyllabusStatus.DRAFT,
        version=1,
        introduction=introduction.strip(),
        prerequisites=prerequisites.strip(),
        textbooks=textbooks.strip(),
        teaching_methods=teaching_methods.strip(),
        assessment_weights=weights,
    )
    db.add(syllabus)
    db.flush()

    # 默认初始化三维课程目标 (CO1: 知识, CO2: 技能, CO3: 素养)
    default_cos = [
        ("CO1", "基础理论与专业知识目标", f"掌握《{course_name}》核心概念、原理与基础业务规范", "understand", "毕业要求1-知识规格", 0.68),
        ("CO2", "实践应用与综合技能目标", f"具备《{course_name}》综合业务实操、故障诊断与复杂工程实践能力", "apply", "毕业要求2-能力规格", 0.70),
        ("CO3", "职业素养与工匠精神目标", f"具备良好的团队协作、工程伦理、工匠精神与安全规范意识", "affective", "毕业要求3-素养规格", 0.75),
    ]
    for code, title, content, bloom, ind, target in default_cos:
        obj = SyllabusObjective(
            syllabus_id=syllabus.id,
            code=code,
            title=title,
            content=content,
            bloom_level=bloom,
            graduation_indicator=ind,
            target_attainment=target,
        )
        db.add(obj)

    db.flush()
    db.refresh(syllabus)
    return syllabus


def generate_syllabus_from_plan_course(
    db: Session,
    plan_id: int,
    course_name: str,
    author_id: int | None = None,
    author_name: str = "",
) -> CourseSyllabus:
    """从培养方案已有的课程行自动派生生成教学大纲草稿。"""
    pc = db.scalar(
        select(PlanCourse).where(PlanCourse.plan_id == plan_id, PlanCourse.name == course_name.strip())
    )
    credits = pc.credits if pc else 2.0
    theory_hours = pc.theory_hours if pc else 16
    practice_hours = pc.practice_hours if pc else 16
    total_hours = theory_hours + practice_hours
    code = pc.code if pc else ""

    return create_syllabus(
        db=db,
        plan_id=plan_id,
        course_name=course_name,
        course_code=code,
        course_id=pc.course_id if pc else None,
        credits=credits,
        total_hours=total_hours,
        theory_hours=theory_hours,
        practice_hours=practice_hours,
        author_id=author_id,
        author_name=author_name or "教研室骨干教师",
        introduction=pc.goal if pc and pc.goal else f"《{course_name}》是本专业核心课程。",
    )


def update_syllabus(
    db: Session,
    syllabus_id: int,
    course_name: str | None = None,
    credits: float | None = None,
    total_hours: int | None = None,
    theory_hours: int | None = None,
    practice_hours: int | None = None,
    introduction: str | None = None,
    prerequisites: str | None = None,
    textbooks: str | None = None,
    teaching_methods: str | None = None,
    assessment_weights: dict[str, Any] | None = None,
    status: SyllabusStatus | None = None,
) -> CourseSyllabus:
    syllabus = get_syllabus(db, syllabus_id)
    if course_name is not None:
        syllabus.course_name = course_name.strip()
    if credits is not None:
        syllabus.credits = credits
    if total_hours is not None:
        syllabus.total_hours = total_hours
    if theory_hours is not None:
        syllabus.theory_hours = theory_hours
    if practice_hours is not None:
        syllabus.practice_hours = practice_hours
    if introduction is not None:
        syllabus.introduction = introduction.strip()
    if prerequisites is not None:
        syllabus.prerequisites = prerequisites.strip()
    if textbooks is not None:
        syllabus.textbooks = textbooks.strip()
    if teaching_methods is not None:
        syllabus.teaching_methods = teaching_methods.strip()
    if assessment_weights is not None:
        syllabus.assessment_weights = assessment_weights
    if status is not None:
        syllabus.status = status

    db.flush()
    return syllabus


def add_objective(
    db: Session,
    syllabus_id: int,
    code: str,
    title: str,
    content: str,
    bloom_level: str = "apply",
    graduation_indicator: str = "",
    target_attainment: float = 0.68,
) -> SyllabusObjective:
    get_syllabus(db, syllabus_id)
    obj = SyllabusObjective(
        syllabus_id=syllabus_id,
        code=code.strip(),
        title=title.strip(),
        content=content.strip(),
        bloom_level=bloom_level.strip(),
        graduation_indicator=graduation_indicator.strip(),
        target_attainment=target_attainment,
    )
    db.add(obj)
    db.flush()
    return obj


def record_attainment(
    db: Session,
    objective_id: int,
    semester: str = "2025-2026-1",
    class_name: str = "",
    student_count: int = 40,
    regular_score_avg: float = 80.0,
    practice_score_avg: float = 80.0,
    exam_score_avg: float = 80.0,
    analysis: str = "",
    improvements: str = "",
) -> ObjectiveAttainment:
    """录入班级考核成绩并依据大纲考核权重公式自动计算达成度。"""
    obj = db.get(SyllabusObjective, objective_id)
    if obj is None:
        raise HTTPException(status_code=404, detail=f"课程目标不存在: ID={objective_id}")

    weights = obj.syllabus.assessment_weights or {"regular": 0.3, "practice": 0.2, "final": 0.5}
    w_regular = float(weights.get("regular", 0.3))
    w_practice = float(weights.get("practice", 0.2))
    w_final = float(weights.get("final", 0.5))
    total_w = w_regular + w_practice + w_final or 1.0

    # 规范化考核权重达成度计算: (w1*s1 + w2*s2 + w3*s3) / (total_w * 100)
    calculated = (
        (w_regular * regular_score_avg) + (w_practice * practice_score_avg) + (w_final * exam_score_avg)
    ) / (total_w * 100.0)

    attainment = ObjectiveAttainment(
        objective_id=objective_id,
        semester=semester.strip(),
        class_name=class_name.strip(),
        student_count=student_count,
        regular_score_avg=regular_score_avg,
        practice_score_avg=practice_score_avg,
        exam_score_avg=exam_score_avg,
        calculated_attainment=round(calculated, 4),
        analysis=analysis.strip(),
        improvements=improvements.strip(),
    )
    db.add(attainment)
    db.flush()
    return attainment


def calculate_obe_summary(db: Session, syllabus_id: int) -> dict[str, Any]:
    """计算整门大纲的 OBE 综合达成度评价报告。"""
    syllabus = get_syllabus(db, syllabus_id)
    obj_reports = []
    total_attainment = 0.0
    total_target = 0.0
    count = len(syllabus.objectives)

    for obj in syllabus.objectives:
        if obj.attainments:
            avg_attainment = sum(a.calculated_attainment for a in obj.attainments) / len(obj.attainments)
        else:
            avg_attainment = 0.0

        is_met = avg_attainment >= obj.target_attainment
        obj_reports.append(
            {
                "objective_id": obj.id,
                "code": obj.code,
                "title": obj.title,
                "target_attainment": obj.target_attainment,
                "actual_attainment": round(avg_attainment, 4),
                "is_met": is_met,
                "sample_count": len(obj.attainments),
                "graduation_indicator": obj.graduation_indicator,
            }
        )
        total_attainment += avg_attainment
        total_target += obj.target_attainment

    overall_actual = round(total_attainment / count, 4) if count > 0 else 0.0
    overall_target = round(total_target / count, 4) if count > 0 else 0.68

    return {
        "syllabus_id": syllabus.id,
        "course_name": syllabus.course_name,
        "overall_attainment": overall_actual,
        "target_attainment": overall_target,
        "is_attained": overall_actual >= overall_target,
        "objective_evaluations": obj_reports,
    }
