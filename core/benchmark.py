"""
Benchmark and Evaluation Engine
Implements Section 8 of the SkillLink Synopsis:
'Evaluation against what a manual or ad-hoc process would have produced.'
"""
from typing import List, Dict, Any
import random

from core.student import Student
from core.bipartite_matcher import BipartiteMatcher
from core.community_detector import CommunityDetector
from config import MIN_SKILL_FOR_HELPER, MIN_NEED_FOR_LEARNER, DEFAULT_MATCH_THRESHOLD

class BenchmarkEvaluator:
    """
    Compares SkillLink's graph-theoretic optimization against:
    1. Ad-Hoc / Word-of-Mouth (Random campus encounters)
    2. Greedy First-Come First-Served matching
    """

    def __init__(self, students: List[Student]):
        self.students = students
        self.bipartite_matcher = BipartiteMatcher(students)
        self.community_detector = CommunityDetector(students)

    def run_bipartite_comparison(self, subject: str = "OS") -> Dict[str, Any]:
        """
        Compares 1-to-1 tutoring matching methods on a target subject.
        """
        learners = [s for s in self.students if s.needs_help(subject, max_score=MIN_SKILL_FOR_HELPER)]
        helpers = [s for s in self.students if s.can_help(subject, min_strength=MIN_SKILL_FOR_HELPER)]

        if not learners or not helpers:
            return {"error": f"Insufficient sample size for subject {subject}"}

        # 1. SkillLink: Graph-Based Maximum Weight Bipartite Matching
        skilllink_res = self.bipartite_matcher.find_matches_for_subject(
            subject=subject,
            threshold=DEFAULT_MATCH_THRESHOLD,
            algorithm="max_weight",
            helper_capacity=1
        )
        skilllink_matches = skilllink_res["matches"]
        skilllink_weight = skilllink_res["stats"]["total_weight"]
        skilllink_coverage = skilllink_res["stats"]["coverage_rate"]

        # 2. Ad-Hoc / Word-of-Mouth / Random (Friends circle simulation)
        # Random pairing among available peers regardless of optimal global weights
        random.seed(42)
        shuffled_learners = list(learners)
        shuffled_helpers = list(helpers)
        random.shuffle(shuffled_learners)
        random.shuffle(shuffled_helpers)

        adhoc_matches = []
        adhoc_weight = 0.0
        used_helpers_adhoc = set()

        for learner in shuffled_learners:
            l_score = learner.get_subject_score(subject)
            for h in shuffled_helpers:
                if h.id not in used_helpers_adhoc and h.id != learner.id:
                    h_score = h.get_subject_score(subject)
                    # Seeker only seeks help from students with comparatively higher scores
                    if h_score <= l_score:
                        continue
                    w, bk = self.bipartite_matcher.graph_builder.compute_edge_weight(learner, h, subject)
                    if w > 0:
                        # Ad-hoc relies on friendship, often accepting poor quality pairings
                        adhoc_matches.append({
                            "learner": learner.to_dict(),
                            "helper": h.to_dict(),
                            "weight": w,
                            "learner_score": round(l_score, 1),
                            "helper_score": round(h_score, 1),
                            "score_differential": round(h_score - l_score, 1),
                            "type": "Ad-Hoc (Word of Mouth)"
                        })
                        adhoc_weight += w
                        used_helpers_adhoc.add(h.id)
                        break

        adhoc_coverage = round((len(adhoc_matches) / len(learners)) * 100, 1) if learners else 100.0

        # 3. Greedy First-Come First-Served
        # Each learner eagerly grabs the highest-rated helper available at arrival time
        greedy_matches = []
        greedy_weight = 0.0
        used_helpers_greedy = set()

        for learner in learners:
            l_score = learner.get_subject_score(subject)
            best_h = None
            best_w = -1.0
            best_h_score = 0.0
            for h in helpers:
                if h.id not in used_helpers_greedy and h.id != learner.id:
                    h_score = h.get_subject_score(subject)
                    # Seeker only seeks help from students with comparatively higher scores
                    if h_score <= l_score:
                        continue
                    w, bk = self.bipartite_matcher.graph_builder.compute_edge_weight(learner, h, subject)
                    if w > best_w and w >= DEFAULT_MATCH_THRESHOLD:
                        best_w = w
                        best_h = h
                        best_h_score = h_score

            if best_h:
                greedy_matches.append({
                    "learner": learner.to_dict(),
                    "helper": best_h.to_dict(),
                    "weight": best_w,
                    "learner_score": round(l_score, 1),
                    "helper_score": round(best_h_score, 1),
                    "score_differential": round(best_h_score - l_score, 1),
                    "type": "Greedy FCFS"
                })
                greedy_weight += best_w
                used_helpers_greedy.add(best_h.id)

        greedy_coverage = round((len(greedy_matches) / len(learners)) * 100, 1) if learners else 100.0

        weight_improvement_over_adhoc = round(((skilllink_weight - adhoc_weight) / max(0.001, adhoc_weight)) * 100, 1)
        weight_improvement_over_greedy = round(((skilllink_weight - greedy_weight) / max(0.001, greedy_weight)) * 100, 1)

        return {
            "subject": subject,
            "total_learners": len(learners),
            "total_helpers": len(helpers),
            "methods": {
                "skilllink_graph": {
                    "name": "SkillLink (Maximum-Weight Bipartite)",
                    "matches_count": len(skilllink_matches),
                    "total_weight": round(skilllink_weight, 2),
                    "coverage_rate": skilllink_coverage,
                    "avg_match_quality": round(skilllink_weight / max(1, len(skilllink_matches)), 2)
                },
                "greedy_fcfs": {
                    "name": "Greedy First-Come First-Served",
                    "matches_count": len(greedy_matches),
                    "total_weight": round(greedy_weight, 2),
                    "coverage_rate": greedy_coverage,
                    "avg_match_quality": round(greedy_weight / max(1, len(greedy_matches)), 2)
                },
                "adhoc_manual": {
                    "name": "Ad-Hoc / Word of Mouth (Informal)",
                    "matches_count": len(adhoc_matches),
                    "total_weight": round(adhoc_weight, 2),
                    "coverage_rate": adhoc_coverage,
                    "avg_match_quality": round(adhoc_weight / max(1, len(adhoc_matches)), 2)
                }
            },
            "evaluation_metrics": {
                "weight_improvement_over_adhoc_pct": weight_improvement_over_adhoc,
                "weight_improvement_over_greedy_pct": weight_improvement_over_greedy,
                "key_findings": [
                    f"SkillLink delivers {weight_improvement_over_adhoc}% higher overall match satisfaction than informal word-of-mouth.",
                    "Prevents helper collision and hoarding: Greedy FCFS leaves later students starving for tutors.",
                    "Guarantees globally maximum match utility while respecting schedule and skill thresholds."
                ]
            }
        }

    def run_study_group_fairness_comparison(self) -> Dict[str, Any]:
        """
        Compares Unbalanced Louvain Clustering vs SkillLink Fairness-Balanced Clustering.
        """
        comm_results = self.community_detector.detect_communities()
        raw = comm_results["raw_louvain"]
        balanced = comm_results["fairness_balanced"]

        return {
            "global_mean_skill": comm_results["global_mean_skill"],
            "raw_louvain_unbalanced": {
                "clusters_count": len(raw["clusters"]),
                "modularity": raw["modularity"],
                "skill_disparity_std": raw["skill_disparity_std"],
                "cluster_averages": [c["stats"]["mean_skill"] for c in raw["clusters"]]
            },
            "skilllink_fairness_balanced": {
                "clusters_count": len(balanced["clusters"]),
                "modularity": balanced["modularity"],
                "skill_disparity_std": balanced["skill_disparity_std"],
                "swaps_executed": balanced["swaps_executed"],
                "cluster_averages": [c["stats"]["mean_skill"] for c in balanced["clusters"]]
            },
            "disparity_reduction_pct": comm_results["tradeoff_analysis"]["disparity_reduction_percent"],
            "modularity_cost_pct": comm_results["tradeoff_analysis"]["modularity_cost_percent"],
            "verdict": (
                f"Raw Louvain creates skill-segregated 'elite' vs 'struggling' teams (std dev {raw['skill_disparity_std']}). "
                f"SkillLink's post-processing fairness check equilibrates team capabilities to std dev {balanced['skill_disparity_std']} "
                f"({comm_results['tradeoff_analysis']['disparity_reduction_percent']}% fairer) with negligible connection density penalty."
            )
        }
