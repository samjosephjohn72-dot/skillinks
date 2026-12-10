"""
SkillLink: A Graph-Based Peer Skill-Matching Network for College Students
Flask Web Server and RESTful API
"""
import os
import json
from flask import Flask, render_template, request, jsonify

import config
from core.student import Student
from core.graph_builder import GraphBuilder
from core.bipartite_matcher import BipartiteMatcher
from core.community_detector import CommunityDetector
from core.centrality_analyzer import CentralityAnalyzer
from core.benchmark import BenchmarkEvaluator
from core.generator import (
    generate_subject_catalog,
    generate_student_cohort,
    generate_single_random_student_data,
    generate_random_subject_profile,
    generate_single_random_student_profile
)

app = Flask(__name__)

# State storage in memory with persistence to sample_students.json
def load_students():
    with open(config.STUDENTS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [Student.from_dict(d) for d in data]

def save_students(students):
    data = [s.to_dict(anonymize=False) for s in students]
    with open(config.STUDENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def load_subjects():
    with open(config.SUBJECTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

# Global runtime cache
CURRENT_STUDENTS = load_students()
SUBJECT_CATALOG = load_subjects()

@app.route("/")
def index():
    """Renders the main SkillLink visual dashboard."""
    return render_template(
        "index.html",
        subjects=SUBJECT_CATALOG,
        default_weights=config.DEFAULT_WEIGHTS,
        default_threshold=config.DEFAULT_MATCH_THRESHOLD,
        default_fairness=config.DEFAULT_FAIRNESS_TOLERANCE
    )

@app.route("/api/summary", methods=["GET"])
def get_summary():
    """Returns overview statistics about the student network."""
    students = CURRENT_STUDENTS
    builder = GraphBuilder(students)
    g_collab = builder.build_general_graph()
    g_dir = builder.build_directed_graph()

    active_sub_ids = [sub["id"] for sub in SUBJECT_CATALOG]
    total_strengths = sum(sum(1 for sub_id in active_sub_ids if s.can_help(sub_id, min_strength=config.MIN_SKILL_FOR_HELPER)) for s in students)
    total_needs = sum(sum(1 for sub_id in active_sub_ids if s.needs_help(sub_id, max_score=config.MIN_SKILL_FOR_HELPER)) for s in students)

    return jsonify({
        "status": "success",
        "data": {
            "student_count": len(students),
            "subjects_count": len(SUBJECT_CATALOG),
            "tutoring_edges_count": g_dir.number_of_edges(),
            "collaboration_edges_count": g_collab.number_of_edges(),
            "total_declared_strengths": total_strengths,
            "total_declared_needs": total_needs,
            "batch_average_skill": round(sum(s.average_skill() for s in students) / max(1, len(students)), 2)
        }
    })

@app.route("/api/students", methods=["GET", "POST"])
def manage_students():
    """Lists all students or adds a new student profile."""
    global CURRENT_STUDENTS
    if request.method == "POST":
        data = request.json or {}
        new_id = f"S{100 + len(CURRENT_STUDENTS) + 1}"
        student = Student.from_dict({
            "id": data.get("id") or new_id,
            "name": data.get("name", "New Student"),
            "batch": data.get("batch", "S5 CSE(AI)"),
            "skills": data.get("skills", {}),
            "needs": data.get("needs", {}),
            "availability": data.get("availability", ["Mon_Eve", "Wed_Eve"]),
            "past_rating": float(data.get("past_rating", 4.5)),
            "courses": data.get("courses", list(data.get("skills", {}).keys())),
            "indirect_signals": data.get("indirect_signals", {})
        })
        CURRENT_STUDENTS.append(student)
        save_students(CURRENT_STUDENTS)
        return jsonify({"status": "success", "student": student.to_dict()})

    # GET
    anonymize = request.args.get("anonymize", "false").lower() == "true"
    return jsonify({
        "status": "success",
        "students": [s.to_dict(anonymize=anonymize) for s in CURRENT_STUDENTS]
    })

@app.route("/api/students/infer", methods=["POST"])
def infer_student():
    """Infers skill and need ratings from indirect non-intimidating survey signals."""
    data = request.json or {}
    student = Student.infer_from_survey(
        student_id=data.get("id", f"S{100 + len(CURRENT_STUDENTS) + 1}"),
        name=data.get("name", "Survey Respondent"),
        batch=data.get("batch", "S5 CSE(AI)"),
        course_grades=data.get("course_grades", {}),
        quiz_scores=data.get("quiz_scores", {}),
        past_projects=data.get("past_projects", []),
        aspirations=data.get("aspirations", []),
        availability=data.get("availability", ["Mon_Eve", "Wed_Eve"]),
        past_rating=float(data.get("past_rating", 4.5))
    )
    return jsonify({"status": "success", "inferred_profile": student.to_dict()})

@app.route("/api/graph", methods=["GET"])
def get_graph():
    """Returns nodes and edges formatted for Vis.js dynamic network visualization."""
    graph_type = request.args.get("type", "directed") # 'directed' or 'general'
    subject_filter = request.args.get("subject", None)
    if subject_filter == "ALL" or subject_filter == "":
        subject_filter = None

    threshold = float(request.args.get("threshold", config.DEFAULT_MATCH_THRESHOLD))
    w1 = float(request.args.get("w1", config.DEFAULT_WEIGHTS["skill_depth"]))
    w2 = float(request.args.get("w2", config.DEFAULT_WEIGHTS["availability_overlap"]))
    w3 = float(request.args.get("w3", config.DEFAULT_WEIGHTS["past_rating"]))

    custom_weights = {"skill_depth": w1, "availability_overlap": w2, "past_rating": w3}
    builder = GraphBuilder(CURRENT_STUDENTS, weights=custom_weights)

    # Get community and bridge information to color/highlight nodes
    detector = CommunityDetector(CURRENT_STUDENTS, weights=custom_weights)
    comm_res = detector.detect_communities()
    community_map = comm_res.get("community_map", {})

    analyzer = CentralityAnalyzer(CURRENT_STUDENTS, weights=custom_weights)
    cent_res = analyzer.analyze(community_map=community_map)
    bridge_ids = [c["student_id"] for c in cent_res.get("top_connectors", [])]

    vis_data = builder.to_vis_network_format(
        graph_type=graph_type,
        subject_filter=subject_filter,
        threshold=threshold,
        community_map=community_map,
        highlight_bridges=bridge_ids
    )

    return jsonify({"status": "success", "data": vis_data})

@app.route("/api/match/bipartite", methods=["GET", "POST"])
def run_bipartite_matching():
    """Runs 1-to-1 Hopcroft-Karp or Maximum-Weight Bipartite Matching."""
    params = request.json if request.method == "POST" else request.args

    subject = params.get("subject", "OS")
    algorithm = params.get("algorithm", "max_weight") # 'hopcroft_karp' or 'max_weight'
    threshold = float(params.get("threshold", config.DEFAULT_MATCH_THRESHOLD))
    capacity = int(params.get("capacity", 1))

    w1 = float(params.get("w1", config.DEFAULT_WEIGHTS["skill_depth"]))
    w2 = float(params.get("w2", config.DEFAULT_WEIGHTS["availability_overlap"]))
    w3 = float(params.get("w3", config.DEFAULT_WEIGHTS["past_rating"]))
    custom_weights = {"skill_depth": w1, "availability_overlap": w2, "past_rating": w3}

    matcher = BipartiteMatcher(CURRENT_STUDENTS, weights=custom_weights)

    if subject == "ALL":
        result = matcher.find_all_subject_matches(threshold=threshold, algorithm=algorithm)
    else:
        result = matcher.find_matches_for_subject(
            subject=subject,
            threshold=threshold,
            algorithm=algorithm,
            helper_capacity=capacity
        )

    return jsonify({"status": "success", "data": result})

@app.route("/api/communities/louvain", methods=["GET", "POST"])
def run_louvain_communities():
    """Runs Louvain community detection with fairness post-processing balancing across user-defined group count."""
    params = request.json if request.method == "POST" else request.args

    tolerance = float(params.get("tolerance", config.DEFAULT_FAIRNESS_TOLERANCE))
    max_swaps = int(params.get("max_swaps", config.MAX_FAIRNESS_SWAPS))
    
    num_groups_raw = params.get("num_groups")
    num_groups = None
    if num_groups_raw and str(num_groups_raw).strip().lower() not in ["auto", "", "null", "none"]:
        try:
            num_groups = int(num_groups_raw)
        except (ValueError, TypeError):
            num_groups = None

    detector = CommunityDetector(CURRENT_STUDENTS)
    result = detector.detect_communities(fairness_tolerance=tolerance, max_swaps=max_swaps, num_groups=num_groups)

    return jsonify({"status": "success", "data": result})

@app.route("/api/centrality", methods=["GET"])
def run_centrality_analysis():
    """Computes Betweenness and Degree Centrality, surfacing boundary connector students."""
    detector = CommunityDetector(CURRENT_STUDENTS)
    comm_res = detector.detect_communities()
    community_map = comm_res.get("community_map", {})

    analyzer = CentralityAnalyzer(CURRENT_STUDENTS)
    result = analyzer.analyze(community_map=community_map)

    return jsonify({"status": "success", "data": result})

@app.route("/api/benchmark", methods=["GET"])
def run_benchmark():
    """Compares SkillLink graph optimization against Ad-Hoc (Word of Mouth) and Greedy baselines."""
    subject = request.args.get("subject", "OS")
    evaluator = BenchmarkEvaluator(CURRENT_STUDENTS)

    bipartite_comp = evaluator.run_bipartite_comparison(subject=subject)
    fairness_comp = evaluator.run_study_group_fairness_comparison()

    return jsonify({
        "status": "success",
        "data": {
            "bipartite_benchmark": bipartite_comp,
            "fairness_benchmark": fairness_comp
        }
    })

@app.route("/api/subjects", methods=["GET", "POST"])
def manage_subjects():
    """Lists current subjects or dynamically registers a new subject in the catalog."""
    global SUBJECT_CATALOG
    if request.method == "POST":
        data = request.json or {}
        sub_id = data.get("id", "").strip().upper()
        if not sub_id:
            return jsonify({"status": "error", "message": "Subject ID is required"}), 400

        if any(s["id"] == sub_id for s in SUBJECT_CATALOG):
            return jsonify({"status": "error", "message": f"Subject '{sub_id}' already exists"}), 400

        new_sub = {
            "id": sub_id,
            "name": data.get("name", sub_id),
            "category": data.get("category", "Computer Science"),
            "icon": data.get("icon", "book"),
            "description": data.get("description", "")
        }
        SUBJECT_CATALOG.append(new_sub)
        return jsonify({"status": "success", "subject": new_sub, "subjects": SUBJECT_CATALOG})

    return jsonify({"status": "success", "subjects": SUBJECT_CATALOG})

@app.route("/api/random_subject", methods=["GET"])
def get_random_subject():
    """Generates a realistic random subject profile with ID, Name, Category, and Description."""
    existing_ids = [s["id"] for s in SUBJECT_CATALOG]
    random_sub = generate_random_subject_profile(existing_ids=existing_ids)
    return jsonify({"status": "success", "data": random_sub})

@app.route("/api/random_student", methods=["GET"])
def get_random_student():
    """Generates a random student profile with grades/quiz scores for the active subjects."""
    random_stu = generate_single_random_student_data(SUBJECT_CATALOG)
    return jsonify({"status": "success", "data": random_stu})

@app.route("/api/cohort/preview_random_subjects", methods=["GET", "POST"])
def preview_random_subjects():
    """Generates preview list of random subjects based on count parameter."""
    if request.method == "POST":
        data = request.json or {}
        count = int(data.get("count", 7))
    else:
        count = int(request.args.get("count", 7))
    count = max(2, min(count, 25))
    subjects = generate_subject_catalog(count)
    return jsonify({"status": "success", "subjects": subjects})

@app.route("/api/cohort/preview_random_students", methods=["POST"])
def preview_random_students():
    """Generates preview cohort of students matching the provided subjects."""
    data = request.json or {}
    count = int(data.get("count", 24))
    subjects = data.get("subjects", SUBJECT_CATALOG)
    count = max(4, min(count, 100))
    students = generate_student_cohort(count, subjects)
    return jsonify({
        "status": "success",
        "students": [s.to_dict() for s in students]
    })

@app.route("/api/cohort/random_single_student", methods=["POST"])
def random_single_student():
    """Generates a single student profile dict for custom cohort editor."""
    data = request.json or {}
    subjects = data.get("subjects", SUBJECT_CATALOG)
    student_id = data.get("student_id")
    existing_names = data.get("existing_names", [])
    profile = generate_single_random_student_profile(subjects, student_id=student_id, existing_names=existing_names)
    return jsonify({"status": "success", "student": profile})

@app.route("/api/cohort/custom", methods=["POST"])
def apply_custom_cohort():
    """
    Applies custom user-configured subjects and students cohort to the runtime network.
    Accepts full student details (manually filled or randomly generated) and subject catalog.
    """
    global CURRENT_STUDENTS, SUBJECT_CATALOG
    data = request.json or {}
    raw_subjects = data.get("subjects", [])
    raw_students = data.get("students", [])

    if not raw_subjects or not isinstance(raw_subjects, list) or len(raw_subjects) < 2:
        return jsonify({"status": "error", "message": "At least 2 subjects are required."}), 400
    if not raw_students or not isinstance(raw_students, list) or len(raw_students) < 4:
        return jsonify({"status": "error", "message": "At least 4 students are required."}), 400

    # Validate subjects
    cleaned_subjects = []
    seen_sub_ids = set()
    for idx, s in enumerate(raw_subjects):
        sub_id = str(s.get("id", f"SUB_{idx+1}")).strip().upper()
        if not sub_id:
            sub_id = f"SUB_{idx+1}"
        if sub_id in seen_sub_ids:
            return jsonify({"status": "error", "message": f"Duplicate subject code '{sub_id}' found."}), 400
        seen_sub_ids.add(sub_id)
        cleaned_subjects.append({
            "id": sub_id,
            "name": str(s.get("name", sub_id)).strip(),
            "category": str(s.get("category", "Computer Science")).strip(),
            "icon": str(s.get("icon", "book")).strip(),
            "description": str(s.get("description", "")).strip()
        })

    subject_ids = [s["id"] for s in cleaned_subjects]

    # Validate students
    cleaned_students = []
    for idx, d in enumerate(raw_students):
        stu_id = str(d.get("id", f"S{101+idx}")).strip().upper()
        if not stu_id:
            stu_id = f"S{101+idx}"
        name = str(d.get("name", f"Student {idx+1}")).strip()
        batch = str(d.get("batch", "S5 CSE(AI)")).strip()

        skills_raw = d.get("skills", {})
        needs_raw = d.get("needs", {})
        skills = {}
        needs = {}
        for sid in subject_ids:
            if sid in skills_raw:
                try:
                    val = float(skills_raw[sid])
                    if val > 0:
                        skills[sid] = round(max(0.0, min(10.0, val)), 1)
                except (ValueError, TypeError):
                    pass
            if sid in needs_raw:
                try:
                    nval = float(needs_raw[sid])
                    if nval > 0:
                        needs[sid] = round(max(0.0, min(10.0, nval)), 1)
                except (ValueError, TypeError):
                    pass

        avail = d.get("availability")
        if not avail or not isinstance(avail, list):
            avail = ["Mon_Eve", "Wed_Eve"]

        try:
            rating = float(d.get("past_rating", 4.5))
        except (ValueError, TypeError):
            rating = 4.5
        rating = round(max(1.0, min(5.0, rating)), 1)

        courses_val = d.get("courses")
        if not courses_val or not isinstance(courses_val, list):
            courses_val = list(set(list(skills.keys()) + list(needs.keys()))) or list(subject_ids)
        courses_val = [c for c in courses_val if c in subject_ids] or list(subject_ids)

        student = Student(
            student_id=stu_id,
            name=name,
            batch=batch,
            skills=skills,
            needs=needs,
            availability=avail,
            past_rating=rating,
            courses=courses_val,
            indirect_signals=d.get("indirect_signals", {})
        )
        cleaned_students.append(student)

    SUBJECT_CATALOG = cleaned_subjects
    CURRENT_STUDENTS = cleaned_students

    return jsonify({
        "status": "success",
        "message": f"Successfully configured cohort with {len(CURRENT_STUDENTS)} students and {len(SUBJECT_CATALOG)} subjects.",
        "student_count": len(CURRENT_STUDENTS),
        "subject_count": len(SUBJECT_CATALOG),
        "subjects": SUBJECT_CATALOG,
        "students": [s.to_dict() for s in CURRENT_STUDENTS]
    })

@app.route("/api/generate_cohort", methods=["POST"])
def generate_cohort():
    """
    Generates a new synthetic student and subject cohort based on user-specified numbers.
    """
    global CURRENT_STUDENTS, SUBJECT_CATALOG
    data = request.json or {}
    try:
        num_students = int(data.get("num_students", 24))
        num_subjects = int(data.get("num_subjects", 7))
    except (ValueError, TypeError):
        return jsonify({"status": "error", "message": "Invalid number of students or subjects"}), 400

    num_students = max(4, min(num_students, 100))
    num_subjects = max(2, min(num_subjects, 25))

    new_subjects = generate_subject_catalog(num_subjects)
    new_students = generate_student_cohort(num_students, new_subjects)

    SUBJECT_CATALOG = new_subjects
    CURRENT_STUDENTS = new_students

    return jsonify({
        "status": "success",
        "message": f"Successfully generated cohort of {len(CURRENT_STUDENTS)} students and {len(SUBJECT_CATALOG)} subjects.",
        "student_count": len(CURRENT_STUDENTS),
        "subject_count": len(SUBJECT_CATALOG),
        "subjects": SUBJECT_CATALOG,
        "students": [s.to_dict() for s in CURRENT_STUDENTS]
    })

@app.route("/api/reset", methods=["POST"])
def reset_dataset():
    """Resets the student cohort and subject catalog back to the benchmark sample dataset."""
    global CURRENT_STUDENTS, SUBJECT_CATALOG
    CURRENT_STUDENTS = load_students()
    SUBJECT_CATALOG = load_subjects()
    return jsonify({
        "status": "success",
        "message": "Dataset reset to standard benchmark cohort (24 students, 7 subjects).",
        "student_count": len(CURRENT_STUDENTS),
        "subject_count": len(SUBJECT_CATALOG),
        "subjects": SUBJECT_CATALOG
    })

if __name__ == "__main__":
    print(f"Starting SkillLink Dashboard on http://{config.SERVER_HOST}:{config.SERVER_PORT} ...")
    app.run(host=config.SERVER_HOST, port=config.SERVER_PORT, debug=config.DEBUG_MODE)
