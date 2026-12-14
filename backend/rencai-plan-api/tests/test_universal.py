"""通用平台三大阶段核心功能单测：
Phase 1: 多租户与四大办学层次基线模板
Phase 2: 低代码模板章节编排与安全规则公式引擎
Phase 3: 课程教学大纲与 OBE 达成度评价闭环
"""

from __future__ import annotations

import os

os.environ["AUTO_CREATE_TABLES"] = "1"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import enable_sqlite_foreign_keys, get_db
from app.enums import Category, EduLevel, Nature, Role, SyllabusStatus
from app.main import app
from app.models import Base, College, Major, MajorGroup, Plan, PlanCourse, User
from app.rules.formula import SafeFormulaEvaluator, evaluate_formula
from app.security import hash_password


@pytest.fixture()
def client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path/'test_universal.db'}", connect_args={"check_same_thread": False}
    )
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)
    db = Session()

    # 初始化测试基础数据
    college = College(name="人工智能学院", code="AI")
    db.add(college)
    db.flush()
    group = MajorGroup(college_id=college.id, name="软件技术群", code="CSG")
    db.add(group)
    db.flush()
    major = Major(group_id=group.id, name="人工智能应用技术", code="510209")
    db.add(major)
    db.flush()
    plan = Plan(major_id=major.id, grade_year="2026", version=1)
    db.add(plan)
    db.flush()

    # 创建测试排课
    pc = PlanCourse(
        plan_id=plan.id,
        name="机器学习实战",
        code="CS-201",
        category=Category.CORE,
        nature=Nature.REQUIRED,
        credits=4.0,
        theory_hours=32,
        practice_hours=32,
    )
    db.add(pc)
    db.commit()
    db.close()

    def override_get_db():
        session = Session()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    try:
        yield test_client
    finally:
        app.dependency_overrides.clear()


# ==============================================================================
# Phase 1: 多租户与四大办学层次基线模板
# ==============================================================================


def test_tenant_creation_and_baseline_templates(client: TestClient):
    """测试创建高校租户，自动初始化四大办学层次基线模板（高职、本科、职业本科、中职）。"""
    # 1. 创建本科高校租户
    resp = client.post(
        "/tenants",
        json={
            "code": "pku",
            "name": "北京示范大学",
            "edu_level": "undergraduate",
            "domain": "pku.edu.cn",
            "logo_url": "https://example.com/logo.png",
            "settings": {"semesters_count": 8, "practice_ratio_min": 0.35},
        },
    )
    assert resp.status_code == 200, resp.text
    tenant = resp.json()
    assert tenant["code"] == "pku"
    assert tenant["edu_level"] == "undergraduate"
    tenant_id = tenant["id"]

    # 2. 查询该租户自动初始化的模板
    tpl_resp = client.get(f"/tenants/{tenant_id}/templates")
    assert tpl_resp.status_code == 200
    templates = tpl_resp.json()
    assert len(templates) == 4

    levels = {t["edu_level"] for t in templates}
    assert levels == {"vocational", "undergraduate", "vocational_undergrad", "secondary"}

    # 检查本科模板的章节数与特征章节
    ug_tpl = next(t for t in templates if t["edu_level"] == "undergraduate")
    assert len(ug_tpl["sections"]) == 8
    sec_titles = [s["title"] for s in ug_tpl["sections"]]
    assert any("毕业要求与指标点分解" in t for t in sec_titles)
    assert any("支撑矩阵" in t for t in sec_titles)


def test_default_tenant_endpoint(client: TestClient):
    """测试获取默认系统租户。"""
    resp = client.get("/tenants/current")
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == "default"
    assert data["is_active"] is True


# ==============================================================================
# Phase 2: 低代码模板编排工作室与安全公式规则引擎
# ==============================================================================


def test_template_section_crud_and_reorder(client: TestClient):
    """测试模板章节增删改、克隆与可视化拖拽重排。"""
    # 1. 创建自定义模板
    resp = client.post(
        "/templates",
        json={
            "name": "特色中德双元制微专业模板",
            "edu_level": "vocational",
            "is_default": False,
            "description": "对标德国工商业联合会 (IHK) 培养标准",
        },
    )
    assert resp.status_code == 200
    tpl_id = resp.json()["id"]

    # 2. 添加章节
    s1 = client.post(
        f"/templates/{tpl_id}/sections",
        json={
            "section_code": "SEC-01",
            "title": "项目背景与校企合作企业群",
            "section_type": "rich_text",
            "order_index": 1,
            "is_required": True,
        },
    ).json()

    s2 = client.post(
        f"/templates/{tpl_id}/sections",
        json={
            "section_code": "SEC-02",
            "title": "典型工作任务行动导向课程开发",
            "section_type": "ability",
            "order_index": 2,
            "is_required": True,
        },
    ).json()

    s3 = client.post(
        f"/templates/{tpl_id}/sections",
        json={
            "section_code": "SEC-03",
            "title": "考核标准与 IHK 证书认定",
            "section_type": "rich_text",
            "order_index": 3,
            "is_required": False,
        },
    ).json()

    # 3. 拖拽调换章节顺序 (调换 3 和 1)
    reorder_resp = client.post(
        f"/templates/{tpl_id}/sections/reorder",
        json={"section_ids": [s3["id"], s2["id"], s1["id"]]},
    )
    assert reorder_resp.status_code == 200
    reordered = reorder_resp.json()
    assert reordered[0]["id"] == s3["id"]
    assert reordered[0]["order_index"] == 1
    assert reordered[2]["id"] == s1["id"]
    assert reordered[2]["order_index"] == 3

    # 4. 修改章节
    update_resp = client.put(
        f"/templates/sections/{s2['id']}",
        json={"title": "行动导向能力拓扑图", "is_required": False},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["title"] == "行动导向能力拓扑图"
    assert update_resp.json()["is_required"] is False

    # 5. 克隆模板
    clone_resp = client.post(f"/templates/{tpl_id}/clone?name=特色微专业复制版")
    assert clone_resp.status_code == 200
    clone_tpl = clone_resp.json()
    assert clone_tpl["name"] == "特色微专业复制版"
    assert len(clone_tpl["sections"]) == 3

    # 6. 删除章节
    del_resp = client.delete(f"/templates/sections/{s1['id']}")
    assert del_resp.status_code == 200


def test_safe_formula_rule_engine(client: TestClient):
    """测试低代码规则表达式安全求值与沙箱隔离。"""
    ctx = {
        "total_hours": 2400,
        "practice_hours": 1250,
        "theory_hours": 1150,
        "credits": 130,
        "core_courses": 7,
    }

    # 1. 满足实践学时比例 >= 50%
    passed, res, err = evaluate_formula("practice_hours / total_hours >= 0.50", ctx)
    assert err is None
    assert passed is True
    assert res is True

    # 2. 验证多条件逻辑与
    passed, res, err = evaluate_formula(
        "credits >= 120 and credits <= 135 and core_courses >= 6", ctx
    )
    assert err is None
    assert passed is True

    # 3. 验证不通过情况
    passed, res, err = evaluate_formula("practice_hours / total_hours >= 0.60", ctx)
    assert err is None
    assert passed is False

    # 4. API 接口测试
    resp = client.post(
        "/templates/rules/evaluate",
        json={
            "formula": "theory_hours + practice_hours == total_hours",
            "context": ctx,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["valid"] is True
    assert data["passed"] is True

    # 5. 安全拦截：禁止函数调用与注入攻击
    malicious_resp = client.post(
        "/templates/rules/evaluate",
        json={
            "formula": "__import__('os').system('echo hacked')",
            "context": {},
        },
    )
    assert malicious_resp.status_code == 200
    m_data = malicious_resp.json()
    assert m_data["valid"] is False
    assert "不允许" in m_data["error"] or "SyntaxError" in m_data["error"] or "未定义" in m_data["error"]


# ==============================================================================
# Phase 3: 课程大纲与 OBE 达成度评价闭环
# ==============================================================================


def test_syllabus_and_obe_attainment_flow(client: TestClient):
    """测试从方案课程自动生成教学大纲、设置 CO 目标、录入平时/实验/期末成绩并自动计算达成度。"""
    # 1. 从已排课程派生教学大纲
    resp = client.post(
        "/syllabuses/from-plan-course?plan_id=1&course_name=机器学习实战&author_name=张教授"
    )
    assert resp.status_code == 200, resp.text
    syllabus = resp.json()
    s_id = syllabus["id"]
    assert syllabus["course_name"] == "机器学习实战"
    assert syllabus["credits"] == 4.0
    assert syllabus["total_hours"] == 64
    assert len(syllabus["objectives"]) == 3  # 默认生成 CO1, CO2, CO3

    # 2. 修改大纲考核权重: 平时 30%, 实验 30%, 期末 40%
    client.put(
        f"/syllabuses/{s_id}",
        json={
            "assessment_weights": {"regular": 0.3, "practice": 0.3, "final": 0.4},
            "status": "submitted",
        },
    )

    # 3. 添加新的第四个课程目标 (CO4)
    co4_resp = client.post(
        f"/syllabuses/{s_id}/objectives",
        json={
            "code": "CO4",
            "title": "行业规范与前沿技术洞察",
            "content": "理解国内外大模型发展伦理与产业部署工程落地标准",
            "bloom_level": "analyze",
            "graduation_indicator": "毕业要求4-前沿创新",
            "target_attainment": 0.70,
        },
    )
    assert co4_resp.status_code == 200
    co4_id = co4_resp.json()["id"]

    # 4. 录入 CO4 两个班级的考核成绩
    # 班级 1: 平时 85, 实验 90, 期末 80
    # 加权得分: (0.3*85 + 0.3*90 + 0.4*80) / 100 = (25.5 + 27.0 + 32.0) / 100 = 84.5 / 100 = 0.845
    att1 = client.post(
        f"/syllabuses/objectives/{co4_id}/attainments",
        json={
            "semester": "2025-2026-1",
            "class_name": "人工智能2501班",
            "student_count": 35,
            "regular_score_avg": 85.0,
            "practice_score_avg": 90.0,
            "exam_score_avg": 80.0,
            "analysis": "实践作业表现优异",
            "improvements": "加强前沿论文阅读",
        },
    ).json()
    assert pytest.approx(att1["calculated_attainment"], 0.001) == 0.845

    # 班级 2: 平时 75, 实验 70, 期末 70
    # 加权得分: (0.3*75 + 0.3*70 + 0.4*70) / 100 = (22.5 + 21.0 + 28.0) / 100 = 71.5 / 100 = 0.715
    att2 = client.post(
        f"/syllabuses/objectives/{co4_id}/attainments",
        json={
            "semester": "2025-2026-1",
            "class_name": "人工智能2502班",
            "student_count": 38,
            "regular_score_avg": 75.0,
            "practice_score_avg": 70.0,
            "exam_score_avg": 70.0,
        },
    ).json()
    assert pytest.approx(att2["calculated_attainment"], 0.001) == 0.715

    # 5. 获取整门课程大纲的 OBE 综合达成度评价报告
    summary_resp = client.get(f"/syllabuses/{s_id}/obe-summary")
    assert summary_resp.status_code == 200
    summary = summary_resp.json()
    assert summary["syllabus_id"] == s_id
    assert summary["course_name"] == "机器学习实战"

    co4_eval = next(e for e in summary["objective_evaluations"] if e["objective_id"] == co4_id)
    # 均值: (0.845 + 0.715) / 2 = 0.780
    assert pytest.approx(co4_eval["actual_attainment"], 0.001) == 0.780
    assert co4_eval["is_met"] is True
    assert co4_eval["sample_count"] == 2
