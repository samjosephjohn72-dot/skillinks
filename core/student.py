"""
Student Profile Model and Indirect Skill Signal Inference
Implements Section 4.1, 4.2, and 5.4 of the SkillLink Synopsis.
"""
from typing import Dict, List, Any, Optional

GRADE_MAP = {
    "A+": 9.5,
    "A": 8.8,
    "A-": 8.2,
    "B+": 7.6,
    "B": 6.8,
    "B-": 6.0,
    "C+": 5.2,
    "C": 4.5,
    "D": 3.0,
    "F": 1.5
}

class Student:
    """
    Represents an individual student node with multi-subject strengths,
    needs, availability, and privacy-preserving indirect signals.
    """
    def __init__(
        self,
        student_id: str,
        name: str,
        batch: str = "S5 CSE(AI)",
        skills: Optional[Dict[str, float]] = None,
        needs: Optional[Dict[str, float]] = None,
        availability: Optional[List[str]] = None,
        past_rating: float = 4.5,
        courses: Optional[List[str]] = None,
        indirect_signals: Optional[Dict[str, Any]] = None
    ):
        self.id = student_id
        self.name = name
        self.batch = batch
        self.skills = skills or {}
        self.needs = needs or {}
        self.availability = availability or []
        self.past_rating = min(5.0, max(1.0, float(past_rating)))
        self.courses = courses or []
        self.indirect_signals = indirect_signals or {}

    def get_skill(self, subject: str) -> float:
        """Returns skill strength in a subject (0.0 to 10.0 scale)."""
        return float(self.skills.get(subject, 0.0))

    def get_need(self, subject: str) -> float:
        """Returns need urgency in a subject (0.0 to 10.0 scale)."""
        return float(self.needs.get(subject, 0.0))

    def get_score(self, subject: str) -> Optional[float]:
        """
        Returns the student's score in the respective subject (0.0 to 10.0 scale).
        - If explicitly recorded in skills, returns that skill score.
        - If explicitly recorded in needs, returns inferred score (< 7.5).
        - If student has course grade/quiz signals, uses them.
        - Returns None if student is not enrolled / associated with this subject.
        """
        if subject in self.skills:
            return float(self.skills[subject])
        if subject in self.needs:
            need_val = float(self.needs[subject])
            grade = self.indirect_signals.get("course_grades", {}).get(subject)
            if grade and grade.upper() in GRADE_MAP:
                return GRADE_MAP[grade.upper()]
            quiz = self.indirect_signals.get("quiz_scores", {}).get(subject) or self.indirect_signals.get("diagnostic_quiz", {}).get(subject)
            if quiz is not None:
                return round(float(quiz) / 10.0, 1)
            return round(max(1.0, min(6.0, 10.0 - need_val)), 1)
        if self.courses and subject in self.courses:
            grade = self.indirect_signals.get("course_grades", {}).get(subject)
            if grade and grade.upper() in GRADE_MAP:
                return GRADE_MAP[grade.upper()]
            return 5.0
        return None

    def get_subject_score(self, subject: str) -> float:
        """
        Returns the definite numeric subject score (0.0 to 10.0 scale).
        Uses explicit score, inferred score, or skill strength.
        """
        score = self.get_score(subject)
        if score is not None:
            return round(float(score), 1)
        return round(float(self.get_skill(subject)), 1)

    def can_help(self, subject: str, min_strength: float = 7.5) -> bool:
        """
        Determines if student qualifies as a peer helper in a subject.
        Students having score more than 7.5 in respective subjects are considered helpers.
        """
        return self.get_subject_score(subject) >= min_strength

    def needs_help(self, subject: str, max_score: float = 7.5, min_need: Optional[float] = None) -> bool:
        """
        Determines if student is considered a needer of tutoring in a subject.
        Students having score less than 7.5 in the respective subjects are considered needers of tutoring.
        """
        # If student has a declared need or enrolled, check if score < max_score
        if subject in self.needs and float(self.needs[subject]) > 0:
            return self.get_subject_score(subject) < max_score
        score = self.get_score(subject)
        if score is not None:
            return score < max_score
        return False

    def average_skill(self) -> float:
        """Returns average skill across all non-zero subjects."""
        if not self.skills:
            return 5.0
        return sum(self.skills.values()) / len(self.skills)

    def calculate_availability_overlap(self, other: "Student") -> float:
        """
        Calculates Jaccard-like or min-normalized overlap between time slots.
        Returns a float between 0.0 and 1.0.
        """
        if not self.availability or not other.availability:
            return 0.2  # baseline default assumption if unstated
        set_a = set(self.availability)
        set_b = set(other.availability)
        intersection = set_a.intersection(set_b)
        min_slots = max(1, min(len(set_a), len(set_b)))
        return min(1.0, len(intersection) / min_slots)

    @classmethod
    def infer_from_survey(
        cls,
        student_id: str,
        name: str,
        batch: str,
        course_grades: Dict[str, str],
        quiz_scores: Dict[str, float],
        past_projects: List[Dict[str, str]],
        aspirations: List[str],
        availability: List[str],
        past_rating: float = 4.5
    ) -> "Student":
        """
        Implements Section 5.4 'Addressing the Self-Disclosure Problem':
        Infers skills and needs from indirect, non-intimidating signals
        such as grades, quizzes, past projects, and positive aspirations.
        """
        inferred_skills: Dict[str, float] = {}
        inferred_needs: Dict[str, float] = {}

        # 1. Infer from course grades
        for subject, grade in course_grades.items():
            base_skill = GRADE_MAP.get(grade.upper(), 5.0)
            inferred_skills[subject] = base_skill
            if base_skill < 6.5:
                # Grade <= B indicates a potential need
                inferred_needs[subject] = max(7.0, 10.0 - base_skill)

        # 2. Adjust using diagnostic quiz scores (0 to 100)
        for subject, quiz_val in quiz_scores.items():
            normalized_quiz = quiz_val / 10.0
            if subject in inferred_skills:
                # Blend 60% grade + 40% quiz
                inferred_skills[subject] = round(0.6 * inferred_skills[subject] + 0.4 * normalized_quiz, 1)
            else:
                inferred_skills[subject] = round(normalized_quiz, 1)

            if normalized_quiz < 6.0:
                inferred_needs[subject] = max(inferred_needs.get(subject, 0.0), round(10.0 - normalized_quiz, 1))

        # 3. Project topics augment skill
        for project in past_projects:
            sub = project.get("subject")
            if sub and sub in inferred_skills:
                inferred_skills[sub] = min(10.0, inferred_skills[sub] + 0.5)

        # 4. Positive aspirations indicate learning interests/needs without negative labeling
        for subj in aspirations:
            if subj not in inferred_needs or inferred_needs[subj] < 7.0:
                inferred_needs[subj] = 8.0

        courses_list = list(set(list(inferred_skills.keys()) + list(inferred_needs.keys())))

        return cls(
            student_id=student_id,
            name=name,
            batch=batch,
            skills=inferred_skills,
            needs=inferred_needs,
            availability=availability,
            past_rating=past_rating,
            courses=courses_list,
            indirect_signals={
                "course_grades": course_grades,
                "quiz_scores": quiz_scores,
                "past_projects": [p.get("title", "") for p in past_projects],
                "learning_aspirations": aspirations
            }
        )

    def to_dict(self, anonymize: bool = False) -> Dict[str, Any]:
        """Serializes student profile to dictionary with optional privacy masking."""
        display_name = f"Student-{self.id}" if anonymize else self.name
        return {
            "id": self.id,
            "name": display_name,
            "real_name": self.name,
            "batch": self.batch,
            "skills": self.skills,
            "needs": self.needs,
            "availability": self.availability,
            "past_rating": self.past_rating,
            "courses": self.courses,
            "average_skill": round(self.average_skill(), 2),
            "indirect_signals": self.indirect_signals
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Student":
        """Instantiates student profile from dictionary."""
        return cls(
            student_id=data.get("id", ""),
            name=data.get("name", ""),
            batch=data.get("batch", "S5 CSE(AI)"),
            skills=data.get("skills", {}),
            needs=data.get("needs", {}),
            availability=data.get("availability", []),
            past_rating=float(data.get("past_rating", 4.5)),
            courses=data.get("courses", []),
            indirect_signals=data.get("indirect_signals", {})
        )
