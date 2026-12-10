"""
Community Detection with Fairness Post-Processing Swaps
Implements Section 4.3 and Section 5.2 of the SkillLink Synopsis.
"""
from typing import List, Dict, Any, Optional
from networkx.algorithms.community import louvain_communities, modularity
import numpy as np

from core.student import Student
from core.graph_builder import GraphBuilder
from config import DEFAULT_FAIRNESS_TOLERANCE, MAX_FAIRNESS_SWAPS

class CommunityDetector:
    """
    Identifies natural study groups and project teams using Louvain modularity,
    followed by a fairness post-processing balancing algorithm to eliminate
    skill-homogeneous segregation.
    """

    def __init__(self, students: List[Student], weights: Optional[Dict[str, float]] = None):
        self.students = {s.id: s for s in students}
        self.graph_builder = GraphBuilder(students, weights=weights)
        self.graph = self.graph_builder.build_general_graph()

    def get_cluster_stats(self, cluster_nodes: List[str]) -> Dict[str, Any]:
        """Calculates internal skill statistics for a cluster."""
        skills = [self.students[n].average_skill() for n in cluster_nodes if n in self.students]
        if not skills:
            return {"mean_skill": 0.0, "min_skill": 0.0, "max_skill": 0.0, "std_skill": 0.0}
        return {
            "mean_skill": round(float(np.mean(skills)), 2),
            "min_skill": round(float(np.min(skills)), 2),
            "max_skill": round(float(np.max(skills)), 2),
            "std_skill": round(float(np.std(skills)), 2)
        }

    def partition_into_k_groups(self, k: int, seed: int = 42) -> List[List[str]]:
        """
        Partitions the collaboration graph into exactly k study groups,
        optimizing for graph modularity, academic synergy, and size balance.
        """
        G = self.graph
        total_nodes = len(G.nodes)
        if total_nodes == 0:
            return []
        k = max(1, min(k, total_nodes))
        if k == 1:
            return [list(G.nodes)]
        if k == total_nodes:
            return [[n] for n in G.nodes]

        target_size = total_nodes / k

        # Search for a resolution yielding >= k communities in Louvain
        best_comms = None
        for res in [1.0, 1.1, 1.2, 1.3, 1.5, 1.8, 2.0, 2.5, 3.0, 4.0]:
            comm = [list(c) for c in louvain_communities(G, weight="weight", resolution=res, seed=seed)]
            if len(comm) >= k:
                best_comms = comm
                break
        if not best_comms:
            best_comms = [[n] for n in G.nodes]

        curr_clusters = [list(c) for c in best_comms]

        # Iteratively merge the pair with highest cross-group collaboration affinity
        while len(curr_clusters) > k:
            best_pair = None
            best_score = -1e9

            for i in range(len(curr_clusters)):
                c_i = set(curr_clusters[i])
                len_i = len(c_i)
                for j in range(i + 1, len(curr_clusters)):
                    c_j = set(curr_clusters[j])
                    len_j = len(c_j)

                    # Total cross-community collaboration edge weight
                    total_w = 0.0
                    for u in c_i:
                        for v in c_j:
                            if G.has_edge(u, v):
                                total_w += G[u][v].get("weight", 0.5)

                    density = total_w / (len_i * len_j) if (len_i * len_j > 0) else 0.0

                    # Balanced group size regularization
                    combined_size = len_i + len_j
                    size_penalty = max(0.0, (combined_size - target_size) / max(1.0, target_size))
                    small_boost = 1.6 if (len_i <= 2 or len_j <= 2) else 1.0

                    score = (density * small_boost) - (0.35 * size_penalty)

                    if score > best_score:
                        best_score = score
                        best_pair = (i, j)

            if best_pair:
                i, j = best_pair
                curr_clusters[i].extend(curr_clusters[j])
                del curr_clusters[j]
            else:
                curr_clusters.sort(key=len)
                curr_clusters[0].extend(curr_clusters[1])
                del curr_clusters[1]

        # In case we have fewer than k clusters, split the largest
        while len(curr_clusters) < k:
            curr_clusters.sort(key=len, reverse=True)
            largest = curr_clusters[0]
            if len(largest) <= 1:
                break
            half = len(largest) // 2
            curr_clusters[0] = largest[:half]
            curr_clusters.append(largest[half:])

        return curr_clusters

    def detect_communities(
        self,
        fairness_tolerance: float = DEFAULT_FAIRNESS_TOLERANCE,
        max_swaps: int = MAX_FAIRNESS_SWAPS,
        num_groups: Optional[int] = None,
        seed: int = 42
    ) -> Dict[str, Any]:
        """
        Discovers study groups (either automatically via Louvain or partitioned into
        exactly num_groups requested by the user), then applies the synopsis
        post-processing fairness check and member swaps.
        """
        G = self.graph
        if len(G.nodes) == 0:
            return {"error": "Empty graph"}

        # 1. Community Partitioning (Exact k groups if requested, else natural Louvain)
        if num_groups is not None and int(num_groups) > 0:
            raw_clusters = self.partition_into_k_groups(k=int(num_groups), seed=seed)
            raw_communities_set = [set(c) for c in raw_clusters]
        else:
            raw_communities_set = louvain_communities(G, weight="weight", seed=seed)
            raw_clusters = [list(c) for c in raw_communities_set]

        # Calculate global student average skill
        all_skills = [s.average_skill() for s in self.students.values()]
        global_mean_skill = round(float(np.mean(all_skills)), 2)

        # Evaluate initial modularity and initial cluster metrics
        initial_modularity = round(float(modularity(G, raw_communities_set, weight="weight")), 4)

        initial_clusters_data = []
        initial_means = []
        for idx, cluster in enumerate(raw_clusters):
            stats = self.get_cluster_stats(cluster)
            initial_means.append(stats["mean_skill"])
            initial_clusters_data.append({
                "cluster_id": idx + 1,
                "members": [self.students[n].to_dict() for n in cluster],
                "size": len(cluster),
                "stats": stats,
                "deviation_from_global": round(stats["mean_skill"] - global_mean_skill, 2)
            })

        initial_disparity_std = round(float(np.std(initial_means)), 3)

        # 2. Post-Processing Fairness Balancing Check & Swap (Section 5.2)
        # Deep copy clusters for swapping
        balanced_clusters = [list(c) for c in raw_clusters]
        swap_log = []
        swaps_done = 0

        for _ in range(max_swaps):
            # Recalculate means for each cluster
            cluster_means = [np.mean([self.students[n].average_skill() for n in c]) for c in balanced_clusters]
            max_idx = int(np.argmax(cluster_means))
            min_idx = int(np.argmin(cluster_means))

            gap = cluster_means[max_idx] - cluster_means[min_idx]
            if gap <= fairness_tolerance:
                break  # Groups are sufficiently balanced within acceptable range

            high_cluster = balanced_clusters[max_idx]
            low_cluster = balanced_clusters[min_idx]

            # Find best swap candidate pair (u in high_cluster, v in low_cluster)
            # such that skill(u) > skill(v) and swapping them minimizes the gap
            best_swap = None
            best_gap_reduction = 0.0

            for u_id in high_cluster:
                skill_u = self.students[u_id].average_skill()
                for v_id in low_cluster:
                    skill_v = self.students[v_id].average_skill()
                    if skill_u > skill_v:
                        # Simulated new means
                        diff = skill_u - skill_v
                        new_high_mean = (sum([self.students[n].average_skill() for n in high_cluster]) - diff) / len(high_cluster)
                        new_low_mean = (sum([self.students[n].average_skill() for n in low_cluster]) + diff) / len(low_cluster)
                        new_gap = abs(new_high_mean - new_low_mean)

                        reduction = gap - new_gap
                        if reduction > best_gap_reduction:
                            best_gap_reduction = reduction
                            best_swap = (u_id, v_id, max_idx, min_idx, skill_u, skill_v, reduction)

            if not best_swap or best_gap_reduction <= 0.01:
                break  # No further beneficial swap possible

            # Perform the swap
            u_id, v_id, h_idx, l_idx, s_u, s_v, red = best_swap
            balanced_clusters[h_idx].remove(u_id)
            balanced_clusters[h_idx].append(v_id)
            balanced_clusters[l_idx].remove(v_id)
            balanced_clusters[l_idx].append(u_id)

            swaps_done += 1
            swap_log.append({
                "swap_number": swaps_done,
                "high_cluster_id": h_idx + 1,
                "low_cluster_id": l_idx + 1,
                "transferred_to_low": {
                    "id": u_id,
                    "name": self.students[u_id].name,
                    "skill": s_u
                },
                "transferred_to_high": {
                    "id": v_id,
                    "name": self.students[v_id].name,
                    "skill": s_v
                },
                "gap_reduction": round(red, 3),
                "new_high_mean": round(float(np.mean([self.students[n].average_skill() for n in balanced_clusters[h_idx]])), 2),
                "new_low_mean": round(float(np.mean([self.students[n].average_skill() for n in balanced_clusters[l_idx]])), 2)
            })

        # Calculate final balanced metrics
        balanced_communities_set = [set(c) for c in balanced_clusters]
        balanced_modularity = round(float(modularity(G, balanced_communities_set, weight="weight")), 4)

        balanced_clusters_data = []
        balanced_means = []
        community_membership_map = {}

        for idx, cluster in enumerate(balanced_clusters):
            stats = self.get_cluster_stats(cluster)
            balanced_means.append(stats["mean_skill"])
            for node_id in cluster:
                community_membership_map[node_id] = idx

            balanced_clusters_data.append({
                "cluster_id": idx + 1,
                "members": [self.students[n].to_dict() for n in cluster],
                "size": len(cluster),
                "stats": stats,
                "deviation_from_global": round(stats["mean_skill"] - global_mean_skill, 2)
            })

        balanced_disparity_std = round(float(np.std(balanced_means)), 3)
        disparity_reduction_pct = round(((initial_disparity_std - balanced_disparity_std) / max(0.001, initial_disparity_std)) * 100, 1)
        modularity_tradeoff_pct = round(((initial_modularity - balanced_modularity) / max(0.001, initial_modularity)) * 100, 2)

        return {
            "global_mean_skill": global_mean_skill,
            "num_groups_requested": num_groups,
            "num_groups_created": len(balanced_clusters),
            "raw_louvain": {
                "clusters": initial_clusters_data,
                "modularity": initial_modularity,
                "skill_disparity_std": initial_disparity_std
            },
            "fairness_balanced": {
                "clusters": balanced_clusters_data,
                "modularity": balanced_modularity,
                "skill_disparity_std": balanced_disparity_std,
                "swaps_executed": swaps_done,
                "swap_log": swap_log
            },
            "tradeoff_analysis": {
                "disparity_reduction_percent": disparity_reduction_pct,
                "modularity_cost_percent": modularity_tradeoff_pct,
                "explanation": (
                    f"Successfully partitioned cohort into {len(balanced_clusters)} study groups and reduced skill imbalance across groups by {disparity_reduction_pct}% "
                    f"at a minor modularity trade-off of only {modularity_tradeoff_pct}%. "
                    f"This prevents weaker students from being segregated into underperforming groups."
                )
            },
            "community_map": community_membership_map
        }
