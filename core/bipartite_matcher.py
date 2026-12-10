"""
Bipartite Matching Engine (Hopcroft-Karp and Maximum Weight Matching)
Implements Section 4.2 and Section 5.1 of the SkillLink Synopsis.
"""
from typing import List, Dict, Any, Optional, Set
import networkx as nx
from networkx.algorithms import bipartite
import numpy as np

def linear_sum_assignment(cost_matrix):
    """
    Solves the linear sum assignment problem using NetworkX
    without requiring scipy (which can be blocked by Windows Application Control policies).
    """
    cost_matrix = np.asarray(cost_matrix)
    n_rows, n_cols = cost_matrix.shape
    if n_rows == 0 or n_cols == 0:
        return np.array([], dtype=int), np.array([], dtype=int)
    transposed = False
    if n_rows > n_cols:
        cost_matrix = cost_matrix.T
        n_rows, n_cols = cost_matrix.shape
        transposed = True
    G = nx.Graph()
    for i in range(n_rows):
        G.add_node(f"r_{i}", bipartite=0)
    for j in range(n_cols):
        G.add_node(f"c_{j}", bipartite=1)
    for i in range(n_rows):
        for j in range(n_cols):
            G.add_edge(f"r_{i}", f"c_{j}", weight=float(cost_matrix[i, j]))
    top = [f"r_{i}" for i in range(n_rows)]
    matching = nx.bipartite.minimum_weight_full_matching(G, top, "weight")
    rows, cols = [], []
    for i in range(n_rows):
        r_node = f"r_{i}"
        c_node = matching[r_node]
        rows.append(i)
        cols.append(int(c_node.split("_")[1]))
    if transposed:
        return np.array(cols), np.array(rows)
    return np.array(rows), np.array(cols)

from core.student import Student
from core.graph_builder import GraphBuilder
from config import DEFAULT_MATCH_THRESHOLD, MIN_SKILL_FOR_HELPER, MIN_NEED_FOR_LEARNER

class BipartiteMatcher:
    """
    Executes bipartite matching between Learners (seeking help)
    and Helpers (capable of tutoring), supporting both Hopcroft-Karp
    and Maximum-Weight Bipartite Optimization.
    """

    def __init__(self, students: List[Student], weights: Optional[Dict[str, float]] = None):
        self.students = {s.id: s for s in students}
        self.graph_builder = GraphBuilder(students, weights=weights)

    def find_matches_for_subject(
        self,
        subject: str,
        threshold: float = DEFAULT_MATCH_THRESHOLD,
        algorithm: str = "max_weight", # 'hopcroft_karp' or 'max_weight'
        helper_capacity: int = 1
    ) -> Dict[str, Any]:
        """
        Solves the bipartite matching problem for a given subject.
        Partition U: Students with need in subject
        Partition V: Students with strength in subject
        """
        learners = [s for s in self.students.values() if s.needs_help(subject, max_score=MIN_SKILL_FOR_HELPER)]
        helpers = [s for s in self.students.values() if s.can_help(subject, min_strength=MIN_SKILL_FOR_HELPER)]

        def _format_unmatched(stu_list):
            res = []
            for s in stu_list:
                d = s.to_dict()
                sc = s.get_subject_score(subject)
                d["subject_score"] = round(sc, 1)
                res.append(d)
            return res

        # If no learners or helpers, return empty report
        if not learners or not helpers:
            return {
                "subject": subject,
                "algorithm": algorithm,
                "matches": [],
                "unmatched_learners": _format_unmatched(learners),
                "unmatched_helpers": _format_unmatched(helpers),
                "stats": {
                    "total_learners": len(learners),
                    "total_helpers": len(helpers),
                    "matched_count": 0,
                    "coverage_rate": 0.0,
                    "total_weight": 0.0,
                    "avg_weight": 0.0
                }
            }

        # Build candidate bipartite graph
        B = nx.Graph()
        top_nodes = set()
        bottom_nodes = set()

        for learner in learners:
            u_id = f"L_{learner.id}"
            B.add_node(u_id, bipartite=0, student_id=learner.id, role="learner")
            top_nodes.add(u_id)

        # To accommodate capacity > 1, create helper capacity slots
        helper_slots_map = {}
        for h in helpers:
            for slot_idx in range(helper_capacity):
                v_id = f"H_{h.id}_slot{slot_idx}"
                B.add_node(v_id, bipartite=1, student_id=h.id, role="helper", slot=slot_idx)
                bottom_nodes.add(v_id)
                helper_slots_map[v_id] = h.id

        # Compute candidate edges above threshold with comparative score advantage
        candidate_edges = []
        for learner in learners:
            l_score = learner.get_subject_score(subject)
            for h in helpers:
                if learner.id == h.id:
                    continue  # A student cannot tutor themselves
                h_score = h.get_subject_score(subject)
                # Enforce: seeker can only seek help from students with comparatively higher score
                if h_score <= l_score:
                    continue
                weight, breakdown = self.graph_builder.compute_edge_weight(learner, h, subject)
                if weight >= threshold:
                    u_id = f"L_{learner.id}"
                    for slot_idx in range(helper_capacity):
                        v_id = f"H_{h.id}_slot{slot_idx}"
                        B.add_edge(u_id, v_id, weight=weight, breakdown=breakdown)
                        candidate_edges.append((learner.id, h.id, weight, breakdown))

        matches = []
        matched_learner_ids = set()
        matched_helper_ids = set()

        if algorithm == "hopcroft_karp":
            # Unweighted maximum cardinality matching using Hopcroft-Karp algorithm
            # O(E * sqrt(V))
            matching_dict = bipartite.hopcroft_karp_matching(B, top_nodes)
            for u_id in top_nodes:
                if u_id in matching_dict:
                    v_id = matching_dict[u_id]
                    edge_data = B.get_edge_data(u_id, v_id)
                    l_id = B.nodes[u_id]["student_id"]
                    h_id = B.nodes[v_id]["student_id"]
                    learner = self.students[l_id]
                    helper = self.students[h_id]

                    l_score = learner.get_subject_score(subject)
                    h_score = helper.get_subject_score(subject)
                    score_diff = round(h_score - l_score, 1)
                    matches.append({
                        "learner": learner.to_dict(),
                        "helper": helper.to_dict(),
                        "learner_score": round(l_score, 1),
                        "helper_score": round(h_score, 1),
                        "score_differential": score_diff,
                        "subject": subject,
                        "weight": edge_data["weight"],
                        "breakdown": edge_data["breakdown"],
                        "common_availability": list(set(learner.availability).intersection(set(helper.availability))),
                        "algorithm_used": "Hopcroft-Karp (Maximum Cardinality)"
                    })
                    matched_learner_ids.add(l_id)
                    matched_helper_ids.add(h_id)

        else:
            # Maximum-Weight Bipartite Matching
            # Implements Hopcroft-Karp weighting preference via Maximum Weight Matching
            # Maximizes total pairing quality while avoiding helper collisions
            matching = nx.max_weight_matching(B, maxcardinality=False, weight="weight")

            for node1, node2 in matching:
                if node1 in top_nodes:
                    u, v = node1, node2
                else:
                    u, v = node2, node1

                edge_data = B[u][v]
                l_id = B.nodes[u]["student_id"]
                h_id = B.nodes[v]["student_id"]
                learner = self.students[l_id]
                helper = self.students[h_id]

                l_score = learner.get_subject_score(subject)
                h_score = helper.get_subject_score(subject)
                score_diff = round(h_score - l_score, 1)
                matches.append({
                    "learner": learner.to_dict(),
                    "helper": helper.to_dict(),
                    "learner_score": round(l_score, 1),
                    "helper_score": round(h_score, 1),
                    "score_differential": score_diff,
                    "subject": subject,
                    "weight": edge_data["weight"],
                    "breakdown": edge_data["breakdown"],
                    "common_availability": list(set(learner.availability).intersection(set(helper.availability))),
                    "algorithm_used": "Maximum-Weight Bipartite Optimization"
                })
                matched_learner_ids.add(l_id)
                matched_helper_ids.add(h_id)

        # Sort matches by weight descending
        matches.sort(key=lambda m: m["weight"], reverse=True)

        unmatched_learners = []
        for learner in learners:
            if learner.id not in matched_learner_ids:
                d = learner.to_dict()
                sc = learner.get_subject_score(subject)
                d["subject_score"] = round(sc, 1)
                unmatched_learners.append(d)

        unmatched_helpers = []
        for h in helpers:
            if h.id not in matched_helper_ids:
                d = h.to_dict()
                sc = h.get_subject_score(subject)
                d["subject_score"] = round(sc, 1)
                unmatched_helpers.append(d)

        total_weight = sum(m["weight"] for m in matches)
        avg_weight = round(total_weight / len(matches), 3) if matches else 0.0
        coverage = round((len(matches) / len(learners)) * 100, 1) if learners else 100.0

        return {
            "subject": subject,
            "algorithm": algorithm,
            "matches": matches,
            "unmatched_learners": unmatched_learners,
            "unmatched_helpers": unmatched_helpers,
            "stats": {
                "total_learners": len(learners),
                "total_helpers": len(helpers),
                "matched_count": len(matches),
                "coverage_rate": coverage,
                "total_weight": round(total_weight, 3),
                "avg_weight": avg_weight
            }
        }

    def find_all_subject_matches(
        self,
        threshold: float = DEFAULT_MATCH_THRESHOLD,
        algorithm: str = "max_weight"
    ) -> Dict[str, Any]:
        """
        Runs bipartite matching across all subjects in the curriculum.
        """
        all_subjects: Set[str] = set()
        for s in self.students.values():
            all_subjects.update(s.needs.keys())
            all_subjects.update(s.skills.keys())

        results = {}
        total_matched = 0
        total_weight = 0.0

        for subj in sorted(list(all_subjects)):
            res = self.find_matches_for_subject(subj, threshold=threshold, algorithm=algorithm)
            results[subj] = res
            total_matched += res["stats"]["matched_count"]
            total_weight += res["stats"]["total_weight"]

        return {
            "by_subject": results,
            "overall_stats": {
                "subjects_evaluated": len(results),
                "total_matches_generated": total_matched,
                "aggregate_satisfaction_weight": round(total_weight, 3)
            }
        }
