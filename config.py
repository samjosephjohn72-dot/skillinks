"""
Configuration settings for SkillLink peer matching network.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
STUDENTS_FILE = os.path.join(DATA_DIR, "sample_students.json")
SUBJECTS_FILE = os.path.join(DATA_DIR, "subjects.json")

# Matching Algorithm Hyperparameters (Section 4.1 & 5.1 of Synopsis)
DEFAULT_WEIGHTS = {
    "skill_depth": 0.50,         # w1: weight for helper's skill depth
    "availability_overlap": 0.30,# w2: weight for overlapping free time slots
    "past_rating": 0.20          # w3: weight for helper's past peer rating
}

MIN_SKILL_FOR_HELPER = 7.5       # Threshold on a 1-10 scale for a student to qualify as tutor (> 7.5)
TUTORING_SCORE_THRESHOLD = 7.5   # Students with score < 7.5 are needers of tutoring; score > 7.5 are helpers
MIN_NEED_FOR_LEARNER = 6.0       # Threshold for declaring a need
DEFAULT_MATCH_THRESHOLD = 0.40   # Minimum composite edge weight to consider a viable match
DEFAULT_COLLABORATION_THRESHOLD = 0.45 # Minimum composite weight for general collaboration graph edge
MAX_STUDENTS_PER_HELPER = 1      # 1-to-1 matching constraint (or configurable capacity)

# Louvain & Fairness Swap Hyperparameters (Section 5.2 of Synopsis)
DEFAULT_FAIRNESS_TOLERANCE = 0.65 # Acceptable deviation from global mean skill in a study group
MAX_FAIRNESS_SWAPS = 25           # Maximum post-processing iterative swaps to balance groups

# Server Settings
SERVER_HOST = "127.0.0.1"
SERVER_PORT = 5000
DEBUG_MODE = True
