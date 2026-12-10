"""
Synthetic Student and Subject Cohort Generator
Provides realistic synthetic student profiles and computer science subject catalogs
for testing and demonstrating the SkillLink peer matching network with configurable scale.
"""
import random
from typing import List, Dict, Any, Optional
from core.student import Student

# Comprehensive pool of realistic academic subjects with department categories and icons
SUBJECT_CATALOG_POOL: List[Dict[str, Any]] = [
    {
        "id": "DSA",
        "name": "Data Structures & Algorithms",
        "category": "Core CS",
        "icon": "binary",
        "description": "Trees, graphs, dynamic programming, algorithmic complexity."
    },
    {
        "id": "ML",
        "name": "Machine Learning & AI",
        "category": "Artificial Intelligence",
        "icon": "cpu",
        "description": "Supervised & unsupervised learning, gradient descent, neural networks."
    },
    {
        "id": "OS",
        "name": "Operating Systems",
        "category": "Systems",
        "icon": "terminal",
        "description": "Process scheduling, virtual memory, concurrency, system calls."
    },
    {
        "id": "CN",
        "name": "Computer Networks",
        "category": "Systems",
        "icon": "network",
        "description": "TCP/IP stack, routing protocols, socket programming, network security."
    },
    {
        "id": "DBMS",
        "name": "Database Management Systems",
        "category": "Core CS",
        "icon": "database",
        "description": "SQL queries, relational schema normalization, indexing, transactions."
    },
    {
        "id": "LA",
        "name": "Linear Algebra & Optimization",
        "category": "Mathematics",
        "icon": "matrix",
        "description": "Matrix decompositions, eigenvalues, vector spaces, convex optimization."
    },
    {
        "id": "WEB",
        "name": "Web Engineering & Full-Stack",
        "category": "Applied CS",
        "icon": "globe",
        "description": "Modern frontend, REST APIs, asynchronous backend architectures."
    },
    {
        "id": "CLOUD",
        "name": "Cloud Computing & DevOps",
        "category": "Systems",
        "icon": "cloud",
        "description": "Containerization, microservices, Kubernetes, CI/CD deployment pipelines."
    },
    {
        "id": "CYBER",
        "name": "Cybersecurity & Cryptography",
        "category": "Security",
        "icon": "shield",
        "description": "Public-key cryptography, penetration testing, threat analysis, authentication."
    },
    {
        "id": "NLP",
        "name": "Natural Language Processing",
        "category": "Artificial Intelligence",
        "icon": "message",
        "description": "Transformers, tokenization, sequence-to-sequence models, LLMs."
    },
    {
        "id": "CV",
        "name": "Computer Vision & Image Processing",
        "category": "Artificial Intelligence",
        "icon": "eye",
        "description": "Convolutional architectures, feature extraction, object detection, segmentation."
    },
    {
        "id": "SE",
        "name": "Software Engineering & Agile Design",
        "category": "Applied CS",
        "icon": "code",
        "description": "Design patterns, architecture smells, UML modeling, refactoring strategies."
    },
    {
        "id": "COMP",
        "name": "Compiler Design & Automata Theory",
        "category": "Core CS",
        "icon": "layers",
        "description": "Lexical analysis, CFGs, syntax trees, intermediate code generation."
    },
    {
        "id": "IOT",
        "name": "Embedded Systems & IoT",
        "category": "Hardware",
        "icon": "wifi",
        "description": "Microcontroller interfacing, sensor telemetry, edge computing, MQTT."
    },
    {
        "id": "STATS",
        "name": "Probability & Statistical Inference",
        "category": "Mathematics",
        "icon": "chart",
        "description": "Bayesian inference, hypothesis testing, random variables, Monte Carlo."
    }
]

# Diverse realistic student name rosters
FIRST_NAMES = [
    "Rafida", "Srikanth", "Adarsh", "Sam", "Ananya", "Rohan", "Priya", "Dev",
    "Sneha", "Arjun", "Kavya", "Siddharth", "Meera", "Rahul", "Pooja", "Vikram",
    "Neha", "Aditya", "Divya", "Aman", "Tanvi", "Varun", "Shruti", "Nikhil",
    "Ishaan", "Tara", "Karan", "Rhea", "Manish", "Anjali", "Gaurav", "Simran",
    "Abhishek", "Deepika", "Kunal", "Swati", "Harsh", "Bhavna", "Pranav", "Nandini"
]

LAST_NAMES = [
    "C M", "S", "C R", "Joseph John", "Rao", "Verma", "Nair", "Patel",
    "Menon", "Mehta", "Iyer", "Joshi", "Krishnan", "Sharma", "Hegde", "Das",
    "Gupta", "Kumar", "Pillai", "Singh", "Reddy", "Nambiar", "Varma", "Prabhu",
    "Bansal", "Chopra", "Kulkarni", "Deshmukh", "Choudhury", "Bose", "Saxena", "Malhotra"
]

BATCHES = [
    "S5 CSE(AI)", "S5 CSE", "S5 AI-DS", "S5 Data Science", "S6 CSE(AI)"
]

TIME_SLOTS = [
    "Mon_Eve", "Tue_Eve", "Wed_Eve", "Thu_Eve", "Fri_Eve",
    "Sat_Morn", "Sat_Eve", "Sun_Morn", "Sun_Eve"
]

PROJECT_TEMPLATES = [
    "{sub} Performance Profiler",
    "{sub} Optimization Engine",
    "Interactive {sub} Visualizer",
    "Automated {sub} Benchmark Suite",
    "{sub} Distributed Framework",
    "Neural {sub} Predictor",
    "{sub} Analytics Dashboard"
]

ASPIRATION_TEMPLATES = [
    "Master core theory and applications in {sub}",
    "Conquer difficult problem sets in {sub}",
    "Build a production-grade capstone in {sub}",
    "Improve test scores and lab performance in {sub}"
]


def generate_subject_catalog(num_subjects: int) -> List[Dict[str, Any]]:
    """
    Selects or generates a list of `num_subjects` distinct subjects.
    Falls back to generating synthesized subjects if num_subjects exceeds standard pool.
    """
    num_subjects = max(2, min(num_subjects, 25))
    if num_subjects <= len(SUBJECT_CATALOG_POOL):
        return [dict(s) for s in SUBJECT_CATALOG_POOL[:num_subjects]]

    catalog = [dict(s) for s in SUBJECT_CATALOG_POOL]
    extra_count = num_subjects - len(catalog)
    for i in range(1, extra_count + 1):
        catalog.append({
            "id": f"ELECT_{i}",
            "name": f"Advanced CS Elective {i}",
            "category": "Specialization",
            "icon": "book",
            "description": f"Specialized advanced topics in computer science domain {i}."
        })
    return catalog


def generate_random_subject_profile(existing_ids: Optional[List[str]] = None) -> Dict[str, Any]:
    """Generates a single random subject not already in existing_ids if possible."""
    existing_ids = existing_ids or []
    # Try finding an unused one from the pool
    unused = [s for s in SUBJECT_CATALOG_POOL if s["id"] not in existing_ids]
    if unused:
        return dict(random.choice(unused))

    # Synthesize one
    idx = len(existing_ids) + 1
    topics = [
        ("QUANTUM", "Quantum Computing & Information", "Core CS", "atom", "Qubits, quantum gates, Shor algorithm, teleportation."),
        ("ROBO", "Autonomous Robotics & Control", "Hardware & AI", "cpu", "Kinematics, SLAM, ROS, PID controllers, sensor fusion."),
        ("BIO", "Bioinformatics & Computational Biology", "Interdisciplinary", "activity", "Sequence alignment, genome assembly, protein folding."),
        ("FINTECH", "Algorithmic Trading & FinTech", "Applied CS", "dollar-sign", "Quantitative analysis, high-frequency execution, risk modeling."),
        ("VR", "Virtual Reality & Spatial Computing", "Graphics", "box", "3D scene graphs, stereoscopic rendering, spatial audio, haptics.")
    ]
    for tid, tname, tcat, ticon, tdesc in topics:
        if tid not in existing_ids:
            return {
                "id": tid,
                "name": tname,
                "category": tcat,
                "icon": ticon,
                "description": tdesc
            }

    return {
        "id": f"SUB_{idx}",
        "name": f"Special Topics in Computing {idx}",
        "category": "Elective",
        "icon": "code",
        "description": f"Contemporary developments in algorithmic foundations {idx}."
    }


def generate_student_cohort(
    num_students: int,
    subjects: List[Dict[str, Any]],
    base_id_start: int = 101,
    random_seed: Optional[int] = None
) -> List[Student]:
    """
    Generates a realistic student cohort with realistic skill/need distribution
    ensuring active peer tutoring opportunities and meaningful community clusters.
    """
    if random_seed is not None:
        random.seed(random_seed)

    num_students = max(4, min(num_students, 100))
    subject_ids = [s["id"] for s in subjects]
    if not subject_ids:
        subject_ids = ["DSA", "ML", "OS", "CN"]

    students: List[Student] = []
    used_names = set()

    for i in range(num_students):
        student_id = f"S{base_id_start + i}"

        # Generate unique realistic name
        for _ in range(50):
            fn = random.choice(FIRST_NAMES)
            ln = random.choice(LAST_NAMES)
            full_name = f"{fn} {ln}"
            if full_name not in used_names:
                used_names.add(full_name)
                break
        else:
            full_name = f"Student {i + 1}"

        batch = random.choice(BATCHES)

        # Distribute strengths and needs realistically:
        # In a realistic cohort:
        # - Helper count per subject: ~20% - 40% of cohort
        # - Learner count per subject: ~20% - 40% of cohort
        # - Balance roles so students aren't purely one-sided
        skills: Dict[str, float] = {}
        needs: Dict[str, float] = {}
        course_grades: Dict[str, str] = {}
        quiz_scores: Dict[str, float] = {}
        aspirations: List[str] = []

        # Determine 1-3 strong subjects for this student
        num_strengths = min(len(subject_ids), random.randint(1, max(1, len(subject_ids) // 2)))
        strong_subjects = set(random.sample(subject_ids, num_strengths))

        # Determine 1-2 need subjects (disjoint from strong subjects where possible)
        potential_needs = [sid for sid in subject_ids if sid not in strong_subjects]
        if not potential_needs:
            potential_needs = subject_ids
        num_needs = min(len(potential_needs), random.randint(1, max(1, len(subject_ids) // 3 + 1)))
        need_subjects = set(random.sample(potential_needs, num_needs))

        # Enrolled courses: strong subjects + need subjects + realistic subset of remaining
        enrolled_courses = set(strong_subjects | need_subjects)
        remaining_subs = [sid for sid in subject_ids if sid not in enrolled_courses]
        if remaining_subs:
            num_extra = random.randint(0, min(len(remaining_subs), 2))
            if num_extra > 0:
                enrolled_courses.update(random.sample(remaining_subs, num_extra))
        student_courses = sorted(list(enrolled_courses))

        for sid in student_courses:
            if sid in strong_subjects:
                # Helper skill: strictly > 7.5 (7.6 to 9.8)
                skill_val = round(random.uniform(7.6, 9.8), 1)
                skills[sid] = skill_val
                course_grades[sid] = random.choice(["A+", "A", "A-"])
                quiz_scores[sid] = round(random.uniform(82, 98), 1)
            elif sid in need_subjects:
                # Needer skill: < 7.5 (3.5 to 6.0) with high need urgency
                skill_val = round(random.uniform(3.5, 6.0), 1)
                skills[sid] = skill_val
                need_val = round(random.uniform(6.5, 9.5), 1)
                needs[sid] = need_val
                course_grades[sid] = random.choice(["B-", "C+", "C", "D"])
                quiz_scores[sid] = round(random.uniform(40, 64), 1)
                aspirations.append(sid)
            else:
                # Intermediate/average: < 7.5 (5.5 to 7.3)
                skill_val = round(random.uniform(5.5, 7.3), 1)
                skills[sid] = skill_val
                course_grades[sid] = random.choice(["B+", "B"])
                quiz_scores[sid] = round(random.uniform(65, 80), 1)

        # Availability slots (sample 2-4 slots)
        num_slots = random.randint(2, 4)
        availability = sorted(random.sample(TIME_SLOTS, num_slots))

        # Past peer rating (3.8 to 5.0)
        past_rating = round(random.uniform(3.8, 5.0), 1)

        # Past projects (pick 1-2 from strong subjects)
        past_projects = []
        for s_sub in list(strong_subjects)[:2]:
            title_tpl = random.choice(PROJECT_TEMPLATES)
            past_projects.append({
                "subject": s_sub,
                "title": title_tpl.format(sub=s_sub)
            })

        # Aspirations text
        aspiration_texts = [
            random.choice(ASPIRATION_TEMPLATES).format(sub=sid)
            for sid in aspirations
        ]

        student = Student(
            student_id=student_id,
            name=full_name,
            batch=batch,
            skills=skills,
            needs=needs,
            availability=availability,
            past_rating=past_rating,
            courses=student_courses,
            indirect_signals={
                "course_grades": course_grades,
                "quiz_scores": quiz_scores,
                "past_projects": [p["title"] for p in past_projects],
                "learning_aspirations": aspiration_texts
            }
        )
        students.append(student)

    return students


def generate_single_random_student_data(subjects: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generates a single random student intake dictionary.
    Used by the UI 'Random Fill Student & Subject Fields' button in the intake form.
    """
    subject_ids = [s["id"] for s in subjects] if subjects else ["DSA", "ML", "OS", "CN"]

    fn = random.choice(FIRST_NAMES)
    ln = random.choice(LAST_NAMES)
    name = f"{fn} {ln}"
    batch = random.choice(BATCHES)

    # Pick 1-2 strong subjects and 1-2 need subjects
    num_strong = max(1, len(subject_ids) // 2)
    strong = set(random.sample(subject_ids, num_strong))
    remaining = [s for s in subject_ids if s not in strong] or subject_ids
    num_need = max(1, len(remaining) // 2)
    needs = set(random.sample(remaining, num_need))

    course_grades: Dict[str, str] = {}
    quiz_scores: Dict[str, float] = {}
    for sid in subject_ids:
        if sid in strong:
            course_grades[sid] = random.choice(["A+", "A"])
            quiz_scores[sid] = random.randint(85, 98)
        elif sid in needs:
            course_grades[sid] = random.choice(["B-", "C+", "C"])
            quiz_scores[sid] = random.randint(45, 62)
        else:
            course_grades[sid] = random.choice(["B+", "B"])
            quiz_scores[sid] = random.randint(68, 80)

    # Availability
    availability = sorted(random.sample(TIME_SLOTS, random.randint(2, 4)))
    past_rating = round(random.uniform(4.0, 5.0), 1)

    strong_list = list(strong)
    project_sub = strong_list[0] if strong_list else subject_ids[0]
    past_projects = [{
        "subject": project_sub,
        "title": f"Autonomous {project_sub} Optimization System"
    }]

    return {
        "name": name,
        "batch": batch,
        "course_grades": course_grades,
        "quiz_scores": quiz_scores,
        "aspirations": list(needs),
        "availability": availability,
        "past_rating": past_rating,
        "past_projects": past_projects
    }


def generate_single_random_student_profile(
    subjects: List[Dict[str, Any]],
    student_id: Optional[str] = None,
    existing_names: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Generates a single comprehensive student profile dict for custom cohort creation,
    including strengths (>= 7.0), needs (>= 6.0), availability, and past peer rating.
    """
    existing_names_set = set(existing_names or [])
    subject_ids = [s["id"] for s in subjects] if subjects else ["DSA", "ML", "OS", "CN"]

    full_name = None
    for _ in range(50):
        fn = random.choice(FIRST_NAMES)
        ln = random.choice(LAST_NAMES)
        candidate = f"{fn} {ln}"
        if candidate not in existing_names_set:
            full_name = candidate
            break
    if not full_name:
        full_name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

    batch = random.choice(BATCHES)
    availability = sorted(random.sample(TIME_SLOTS, random.randint(2, 4)))
    past_rating = round(random.uniform(3.8, 5.0), 1)

    skills: Dict[str, float] = {}
    needs: Dict[str, float] = {}

    num_strong = min(len(subject_ids), max(1, random.randint(1, max(1, len(subject_ids) // 2))))
    strong_subjects = set(random.sample(subject_ids, num_strong))

    potential_needs = [s for s in subject_ids if s not in strong_subjects] or subject_ids
    num_needs = min(len(potential_needs), max(1, random.randint(1, max(1, len(subject_ids) // 3 + 1))))
    need_subjects = set(random.sample(potential_needs, num_needs))
    enrolled_courses = set(strong_subjects | need_subjects)
    remaining_subs = [sid for sid in subject_ids if sid not in enrolled_courses]
    if remaining_subs:
        num_extra = random.randint(0, min(len(remaining_subs), 2))
        if num_extra > 0:
            enrolled_courses.update(random.sample(remaining_subs, num_extra))
    student_courses = sorted(list(enrolled_courses))

    for sid in student_courses:
        if sid in strong_subjects:
            skills[sid] = round(random.uniform(7.6, 9.8), 1)
            needs[sid] = 0.0
        elif sid in need_subjects:
            skills[sid] = round(random.uniform(3.5, 5.8), 1)
            needs[sid] = round(random.uniform(6.5, 9.5), 1)
        else:
            skills[sid] = round(random.uniform(5.5, 7.3), 1)
            needs[sid] = 0.0

    return {
        "id": student_id or f"S{random.randint(101, 999)}",
        "name": full_name,
        "batch": batch,
        "skills": skills,
        "needs": needs,
        "availability": availability,
        "past_rating": past_rating,
        "courses": student_courses
    }

