"""课程教学大纲与 OBE 达成度评价闭环接口。"""

from __future__ import annotations

from fastapi import APIRouter

from ..deps import Db
from ..schemas import (
    CourseSyllabusCreateIn,
    CourseSyllabusOut,
    CourseSyllabusUpdateIn,
    ObjectiveAttainmentIn,
    ObjectiveAttainmentOut,
    ObeAttainmentSummaryOut,
    SyllabusObjectiveIn,
    SyllabusObjectiveOut,
)
from ..services import syllabus as svc

router = APIRouter(prefix="/syllabuses", tags=["课程大纲与OBE达成度"])


@router.get("/plan/{plan_id}", response_model=list[CourseSyllabusOut])
def list_plan_syllabuses(plan_id: int, db: Db) -> list[CourseSyllabusOut]:
    """获取方案关联的所有课程大纲列表。"""
    return svc.list_syllabuses_for_plan(db, plan_id)  # type: ignore[return-value]


@router.post("/from-plan-course", response_model=CourseSyllabusOut)
def generate_from_plan_course(
    plan_id: int,
    course_name: str,
    db: Db,
    author_name: str = "骨干骨干教师",
) -> CourseSyllabusOut:
    """从培养方案已排课程一键派生生成大纲草稿。"""
    s = svc.generate_syllabus_from_plan_course(
        db=db,
        plan_id=plan_id,
        course_name=course_name,
        author_name=author_name,
    )
    db.commit()
    db.refresh(s)
    return s  # type: ignore[return-value]


@router.post("", response_model=CourseSyllabusOut)
def create_syllabus(payload: CourseSyllabusCreateIn, db: Db) -> CourseSyllabusOut:
    """新建课程教学大纲。"""
    s = svc.create_syllabus(
        db=db,
        plan_id=payload.plan_id,
        course_name=payload.course_name,
        course_code=payload.course_code,
        course_id=payload.course_id,
        credits=payload.credits,
        total_hours=payload.total_hours,
        theory_hours=payload.theory_hours,
        practice_hours=payload.practice_hours,
        introduction=payload.introduction,
        prerequisites=payload.prerequisites,
        textbooks=payload.textbooks,
        teaching_methods=payload.teaching_methods,
        assessment_weights=payload.assessment_weights,
    )
    db.commit()
    db.refresh(s)
    return s  # type: ignore[return-value]


@router.get("/{syllabus_id}", response_model=CourseSyllabusOut)
def get_syllabus(syllabus_id: int, db: Db) -> CourseSyllabusOut:
    """获取单门课程大纲详情（包含 CO 目标与达成度评测）。"""
    return svc.get_syllabus(db, syllabus_id)  # type: ignore[return-value]


@router.put("/{syllabus_id}", response_model=CourseSyllabusOut)
def update_syllabus(syllabus_id: int, payload: CourseSyllabusUpdateIn, db: Db) -> CourseSyllabusOut:
    """修改课程教学大纲内容、考核评价权重或审核状态。"""
    s = svc.update_syllabus(
        db=db,
        syllabus_id=syllabus_id,
        course_name=payload.course_name,
        credits=payload.credits,
        total_hours=payload.total_hours,
        theory_hours=payload.theory_hours,
        practice_hours=payload.practice_hours,
        introduction=payload.introduction,
        prerequisites=payload.prerequisites,
        textbooks=payload.textbooks,
        teaching_methods=payload.teaching_methods,
        assessment_weights=payload.assessment_weights,
        status=payload.status,
    )
    db.commit()
    db.refresh(s)
    return s  # type: ignore[return-value]


@router.post("/{syllabus_id}/objectives", response_model=SyllabusObjectiveOut)
def add_objective(syllabus_id: int, payload: SyllabusObjectiveIn, db: Db) -> SyllabusObjectiveOut:
    """添加课程目标 (CO) 并关联毕业要求指标点与目标达成阈值。"""
    obj = svc.add_objective(
        db=db,
        syllabus_id=syllabus_id,
        code=payload.code,
        title=payload.title,
        content=payload.content,
        bloom_level=payload.bloom_level,
        graduation_indicator=payload.graduation_indicator,
        target_attainment=payload.target_attainment,
    )
    db.commit()
    db.refresh(obj)
    return obj  # type: ignore[return-value]


@router.post("/objectives/{objective_id}/attainments", response_model=ObjectiveAttainmentOut)
def record_attainment(objective_id: int, payload: ObjectiveAttainmentIn, db: Db) -> ObjectiveAttainmentOut:
    """录入教学班平时、实验与期末考核均分，系统根据考核权重自动计算达成度。"""
    att = svc.record_attainment(
        db=db,
        objective_id=objective_id,
        semester=payload.semester,
        class_name=payload.class_name,
        student_count=payload.student_count,
        regular_score_avg=payload.regular_score_avg,
        practice_score_avg=payload.practice_score_avg,
        exam_score_avg=payload.exam_score_avg,
        analysis=payload.analysis,
        improvements=payload.improvements,
    )
    db.commit()
    db.refresh(att)
    return att  # type: ignore[return-value]


@router.get("/{syllabus_id}/obe-summary", response_model=ObeAttainmentSummaryOut)
def get_obe_summary(syllabus_id: int, db: Db) -> ObeAttainmentSummaryOut:
    """获取课程 OBE 综合达成度评价报告与分析改进。"""
    return svc.calculate_obe_summary(db, syllabus_id)  # type: ignore[return-value]
