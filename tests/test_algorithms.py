"""
Comprehensive Unit Tests for SkillLink Graph Algorithms
"""
import unittest
import json
import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.student import Student
from core.graph_builder import GraphBuilder
from core.bipartite_matcher import BipartiteMatcher
from core.community_detector import CommunityDetector
from core.centrality_analyzer import CentralityAnalyzer
from core.benchmark import BenchmarkEvaluator
import config

class TestSkillLinkAlgorithms(unittest.TestCase):

    def setUp(self):
        with open(config.STUDENTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.students = [Student.from_dict(d) for d in data]

    def test_student_model_non_binary_roles(self):
        """Validates Section 2 & 4.2: single student is helper in one subject, learner in another."""
        rafida = next(s for s in self.students if s.name.startswith("Rafida"))
        # ML: helper (skill >= 7.0)
        self.assertTrue(rafida.can_help("ML"))
        # OS: learner (need >= 6.0)
        self.assertTrue(rafida.needs_help("OS"))
        # Verify average skill calculation
        self.assertGreater(rafida.average_skill(), 7.0)

    def test_indirect_signal_inference(self):
        """Validates Section 5.4: Self-disclosure inference from grades, quizzes, and aspirations."""
        student = Student.infer_from_survey(
            student_id="TEST_01",
            name="Test User",
            batch="S5 CSE(AI)",
            course_grades={"OS": "A+", "ML": "C"},
            quiz_scores={"OS": 92, "ML": 45},
            past_projects=[{"subject": "OS", "title": "Mini OS"}],
            aspirations=["ML"],
            availability=["Mon_Eve", "Tue_Eve"]
        )
        self.assertGreaterEqual(student.get_skill("OS"), 8.0)
        self.assertGreaterEqual(student.get_need("ML"), 7.0)
        self.assertTrue(student.can_help("OS"))
        self.assertTrue(student.needs_help("ML"))

    def test_graph_builder_and_weights(self):
        """Validates Section 4.1: Edge weight formula W = w1*skill + w2*overlap + w3*rating."""
        builder = GraphBuilder(self.students)
        s1 = self.students[0] # Rafida (needs OS)
        s2 = self.students[1] # Srikanth (skills in OS)

        weight, breakdown = builder.compute_edge_weight(s1, s2, "OS")
        self.assertGreater(weight, 0.40)
        self.assertIn("skill_depth_score", breakdown)
        self.assertIn("availability_overlap_score", breakdown)
        self.assertIn("helper_rating_score", breakdown)

        g_dir = builder.build_directed_graph()
        self.assertGreater(g_dir.number_of_nodes(), 10)
        self.assertGreater(g_dir.number_of_edges(), 10)

        g_gen = builder.build_general_graph()
        self.assertGreater(g_gen.number_of_edges(), 10)

    def test_bipartite_matching(self):
        """Validates Section 5.1: Hopcroft-Karp and Maximum-Weight Bipartite Matching."""
        matcher = BipartiteMatcher(self.students)

        # Test Hopcroft-Karp
        hk_res = matcher.find_matches_for_subject("OS", algorithm="hopcroft_karp")
        self.assertIn("matches", hk_res)
        self.assertGreater(len(hk_res["matches"]), 0)

        # Test Maximum Weight Matching
        mw_res = matcher.find_matches_for_subject("OS", algorithm="max_weight")
        self.assertIn("matches", mw_res)
        self.assertGreater(len(mw_res["matches"]), 0)
        # Weights should be greater than or equal to threshold
        for m in mw_res["matches"]:
            self.assertGreaterEqual(m["weight"], config.DEFAULT_MATCH_THRESHOLD)

    def test_score_threshold_tutoring_logic(self):
        """
        Validates that students having score < 7.5 in respective subjects are considered needers,
        and students having score > 7.5 (>= 7.5) are considered helpers.
        """
        matcher = BipartiteMatcher(self.students)
        res = matcher.find_matches_for_subject("OS", algorithm="max_weight")

        # In every match, learner must have score < 7.5 and helper must have score >= 7.5
        for m in res["matches"]:
            self.assertLess(m["learner_score"], 7.5, f"Learner {m['learner']['name']} score should be < 7.5")
            self.assertGreaterEqual(m["helper_score"], 7.5, f"Helper {m['helper']['name']} score should be >= 7.5")
            # Seeker must only seek help from students with higher score
            self.assertGreater(m["helper_score"], m["learner_score"])
            self.assertGreater(m["score_differential"], 0.0)

        # Verify no overlap: a student cannot be both a learner and helper in OS
        os_needers = {s.id for s in self.students if s.needs_help("OS")}
        os_helpers = {s.id for s in self.students if s.can_help("OS")}
        self.assertEqual(len(os_needers.intersection(os_helpers)), 0)

    def test_seeker_comparatively_higher_score_rule(self):
        """
        Validates that a seeker can ONLY seek help from students with comparatively
        higher scores in that subject than the seeker itself (helper_score > seeker_score).
        """
        builder = GraphBuilder(self.students)
        matcher = BipartiteMatcher(self.students)

        # 1. Edge-weight rejection when helper score <= learner score
        stu_seeker = Student(
            student_id="S_SEEK",
            name="Seeker High",
            skills={"DSA": 6.5},
            needs={"DSA": 8.0}
        )
        stu_helper_equal = Student(
            student_id="S_HELP_EQ",
            name="Helper Equal",
            skills={"DSA": 6.5}
        )
        stu_helper_lower = Student(
            student_id="S_HELP_LOW",
            name="Helper Lower",
            skills={"DSA": 5.0}
        )
        stu_helper_higher = Student(
            student_id="S_HELP_HIGH",
            name="Helper Higher",
            skills={"DSA": 9.0}
        )

        w_eq, bk_eq = builder.compute_edge_weight(stu_seeker, stu_helper_equal, "DSA")
        self.assertEqual(w_eq, 0.0)
        self.assertFalse(bk_eq.get("eligible", True))
        self.assertLessEqual(bk_eq["score_differential"], 0.0)

        w_low, bk_low = builder.compute_edge_weight(stu_seeker, stu_helper_lower, "DSA")
        self.assertEqual(w_low, 0.0)
        self.assertFalse(bk_low.get("eligible", True))
        self.assertLess(bk_low["score_differential"], 0.0)

        w_high, bk_high = builder.compute_edge_weight(stu_seeker, stu_helper_higher, "DSA")
        self.assertGreater(w_high, 0.0)
        self.assertTrue(bk_high.get("eligible", False))
        self.assertEqual(bk_high["score_differential"], 2.5)

        # 2. Directed graph verification: all edges must satisfy helper_score > learner_score
        g_dir = builder.build_directed_graph()
        for u, v, data in g_dir.edges(data=True):
            subj = data["subject"]
            l_stu = builder.students[u]
            h_stu = builder.students[v]
            l_sc = l_stu.get_subject_score(subj)
            h_sc = h_stu.get_subject_score(subj)
            self.assertGreater(
                h_sc,
                l_sc,
                f"Edge {u} -> {v} for {subj} invalid: helper score {h_sc} is not strictly higher than seeker score {l_sc}"
            )
            self.assertGreater(data.get("score_differential", 0), 0)

        # 3. Across all subject matches: every match has helper_score > learner_score
        all_res = matcher.find_all_subject_matches()
        for subj, sub_data in all_res["by_subject"].items():
            for m in sub_data["matches"]:
                self.assertGreater(
                    m["helper_score"],
                    m["learner_score"],
                    f"Match in {subj} violated rule: helper {m['helper']['name']} ({m['helper_score']}) <= learner {m['learner']['name']} ({m['learner_score']})"
                )
                self.assertGreater(m["score_differential"], 0)

    def test_community_detection_and_fairness_swap(self):
        """Validates Section 5.2: Louvain detection and post-processing fairness balancing."""
        detector = CommunityDetector(self.students)
        res = detector.detect_communities()

        self.assertIn("raw_louvain", res)
        self.assertIn("fairness_balanced", res)
        self.assertIn("tradeoff_analysis", res)

        raw_std = res["raw_louvain"]["skill_disparity_std"]
        balanced_std = res["fairness_balanced"]["skill_disparity_std"]

        # Fairness balancing should reduce or maintain skill disparity
        self.assertLessEqual(balanced_std, raw_std)
        print(f"\n[Fairness Test] Raw Louvain std: {raw_std:.3f} -> Balanced std: {balanced_std:.3f} (Reduction: {res['tradeoff_analysis']['disparity_reduction_percent']}%)")

    def test_centrality_and_connectors(self):
        """Validates Section 5.3: Degree & Betweenness Centrality and boundary connectors."""
        analyzer = CentralityAnalyzer(self.students)
        res = analyzer.analyze()

        self.assertIn("top_connectors", res)
        self.assertIn("resilience_impact", res)
        self.assertGreater(len(res["top_connectors"]), 0)
        # Top connector betweenness should be positive
        top = res["top_connectors"][0]
        self.assertGreater(top["betweenness_centrality"], 0.0)
        print(f"\n[Centrality Test] Top connector: {top['name']} with betweenness {top['betweenness_centrality']}")

    def test_user_configurable_study_groups(self):
        """
        Validates user freedom to configure the number of study groups (k = 2, 3, 4, 5, etc.).
        Verifies exact k group partitioning, completeness, disjointness, and fairness balancing.
        """
        detector = CommunityDetector(self.students)
        total_students_count = len(self.students)
        all_student_ids = {s.id for s in self.students}

        for k in [2, 3, 4, 5]:
            res = detector.detect_communities(num_groups=k)
            raw_clusters = res["raw_louvain"]["clusters"]
            balanced_clusters = res["fairness_balanced"]["clusters"]

            # Exact k groups requested and produced
            self.assertEqual(len(raw_clusters), k, f"Expected {k} raw groups, got {len(raw_clusters)}")
            self.assertEqual(len(balanced_clusters), k, f"Expected {k} balanced groups, got {len(balanced_clusters)}")
            self.assertEqual(res.get("num_groups_requested"), k)
            self.assertEqual(res.get("num_groups_created"), k)

            # Completeness and disjointness check for balanced clusters
            assigned_ids = []
            for grp in balanced_clusters:
                self.assertGreater(grp["size"], 0, f"Group {grp['cluster_id']} should not be empty")
                self.assertEqual(grp["size"], len(grp["members"]))
                assigned_ids.extend([m["id"] for m in grp["members"]])

            self.assertEqual(len(assigned_ids), total_students_count, f"Every student must be assigned for k={k}")
            self.assertEqual(set(assigned_ids), all_student_ids, f"All cohort students must be accounted for for k={k}")
            self.assertEqual(len(set(assigned_ids)), total_students_count, f"No student should be in duplicate groups for k={k}")

            # Verify fairness stats exist
            raw_std = res["raw_louvain"]["skill_disparity_std"]
            bal_std = res["fairness_balanced"]["skill_disparity_std"]
            self.assertLessEqual(bal_std, raw_std + 0.05, f"Fairness balancing should not severely increase disparity for k={k}")

    def test_benchmark_evaluation(self):
        """Validates Section 8: Comparison against ad-hoc and greedy baselines."""
        evaluator = BenchmarkEvaluator(self.students)
        comp = evaluator.run_bipartite_comparison(subject="OS")

        self.assertIn("methods", comp)
        self.assertIn("skilllink_graph", comp["methods"])
        self.assertIn("adhoc_manual", comp["methods"])
        self.assertIn("greedy_fcfs", comp["methods"])

        sl_weight = comp["methods"]["skilllink_graph"]["total_weight"]
        adhoc_weight = comp["methods"]["adhoc_manual"]["total_weight"]
        self.assertGreaterEqual(sl_weight, adhoc_weight)
        print(f"\n[Benchmark Test] SkillLink weight: {sl_weight} vs Ad-Hoc: {adhoc_weight}")

if __name__ == "__main__":
    unittest.main()
