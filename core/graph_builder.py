"""
Graph Modeling and Construction Engine
Implements Sections 4.1, 4.2, and 4.3 of the SkillLink Synopsis.
"""
from typing import List, Dict, Any, Tuple, Optional
import networkx as nx
from core.student import Student
from config import (
    DEFAULT_WEIGHTS,
    MIN_SKILL_FOR_HELPER,
    MIN_NEED_FOR_LEARNER,
    DEFAULT_MATCH_THRESHOLD,
    DEFAULT_COLLABORATION_THRESHOLD
)

class GraphBuilder:
    """
    Constructs both the Directed Skill-Need Graph (for tutoring)
    and the General Undirected Graph (for study group clustering & centrality).
    """

    def __init__(
        self,
        students: List[Student],
        weights: Optional[Dict[str, float]] = None,
        collab_threshold: Optional[float] = None
    ):
        self.students = {s.id: s for s in students}
        self.weights = weights or DEFAULT_WEIGHTS
        self.w1 = self.weights.get("skill_depth", 0.50)
        self.w2 = self.weights.get("availability_overlap", 0.30)
        self.w3 = self.weights.get("past_rating", 0.20)
        self.collab_threshold = collab_threshold if collab_threshold is not None else DEFAULT_COLLABORATION_THRESHOLD

    def compute_edge_weight(self, learner: Student, helper: Student, subject: str) -> Tuple[float, Dict[str, Any]]:
        """
        Computes composite edge weight W(learner -> helper, subject)
        W = w1 * (skill/10) + w2 * availability_overlap + w3 * (rating/5)

        Condition: The seeker should ONLY seek help from students which have
        comparatively higher scores in the subject than the seeker itself (helper_score > learner_score).
        If helper_score <= learner_score, weight is 0.0.
        """
        helper_score = helper.get_subject_score(subject)
        learner_score = learner.get_subject_score(subject)
        score_diff = round(helper_score - learner_score, 2)

        # Enforce comparative score advantage: helper score must be strictly higher than seeker score
        if helper_score <= learner_score:
            breakdown = {
                "skill_depth_score": 0.0,
                "availability_overlap_score": 0.0,
                "helper_rating_score": 0.0,
                "score_differential": score_diff,
                "learner_score": round(learner_score, 1),
                "helper_score": round(helper_score, 1),
                "eligible": False,
                "disqualified_reason": "Helper score must be strictly higher than seeker score",
                "total_weight": 0.0
            }
            return 0.0, breakdown

        skill_depth = (helper_score / 10.0) if helper_score > 0 else (helper.get_skill(subject) / 10.0)
        avail_overlap = learner.calculate_availability_overlap(helper)
        rating_norm = helper.past_rating / 5.0

        weight = (self.w1 * skill_depth) + (self.w2 * avail_overlap) + (self.w3 * rating_norm)
        weight = round(min(1.0, max(0.0, weight)), 3)

        breakdown = {
            "skill_depth_score": round(skill_depth, 3),
            "availability_overlap_score": round(avail_overlap, 3),
            "helper_rating_score": round(rating_norm, 3),
            "score_differential": score_diff,
            "learner_score": round(learner_score, 1),
            "helper_score": round(helper_score, 1),
            "eligible": True,
            "total_weight": weight
        }
        return weight, breakdown

    def build_directed_graph(
        self,
        subject_filter: Optional[str] = None,
        threshold: float = DEFAULT_MATCH_THRESHOLD,
        min_helper_skill: float = MIN_SKILL_FOR_HELPER,
        max_needer_score: float = MIN_SKILL_FOR_HELPER,
        min_need: Optional[float] = None
    ) -> nx.DiGraph:
        """
        Builds directed MultiDiGraph / DiGraph where edge A -> B signifies:
        Student A (Needer: score < 7.5 in subject S) seeks assistance
        from Student B (Helper: score >= 7.5 in subject S),
        strictly ensuring helper has a comparatively higher score than the seeker.
        """
        g = nx.DiGraph()

        # Add all student nodes
        for s_id, student in self.students.items():
            g.add_node(
                s_id,
                name=student.name,
                batch=student.batch,
                skills=student.skills,
                needs=student.needs,
                availability=student.availability,
                past_rating=student.past_rating,
                avg_skill=student.average_skill()
            )

        # Collect subjects to evaluate
        all_subjects = set()
        if subject_filter:
            all_subjects.add(subject_filter)
        else:
            for s in self.students.values():
                all_subjects.update(s.skills.keys())
                all_subjects.update(s.needs.keys())
                all_subjects.update(s.courses)

        for subject in sorted(list(all_subjects)):
            needers = [s for s in self.students.values() if s.needs_help(subject, max_score=max_needer_score)]
            helpers = [s for s in self.students.values() if s.can_help(subject, min_strength=min_helper_skill)]

            for learner in needers:
                l_score = learner.get_subject_score(subject)
                for helper in helpers:
                    if learner.id == helper.id:
                        continue
                    h_score = helper.get_subject_score(subject)
                    # Enforce: seeker only seeks help from students with comparatively higher score
                    if h_score <= l_score:
                        continue
                    weight, breakdown = self.compute_edge_weight(learner, helper, subject)
                    if weight >= threshold:
                        # Edge points from learner to helper
                        g.add_edge(
                            learner.id,
                            helper.id,
                            subject=subject,
                            weight=weight,
                            breakdown=breakdown,
                            score_differential=round(h_score - l_score, 1),
                            learner_score=round(l_score, 1),
                            helper_score=round(h_score, 1),
                            key=f"{learner.id}->{helper.id}:{subject}"
                        )

        return g

    def build_general_graph(self) -> nx.Graph:
        """
        Builds undirected general similarity/collaboration graph for
        Louvain community detection and centrality analysis (Section 4.2 of Synopsis).
        Combines shared courses, complementary skill-needs, and availability overlap.
        """
        g = nx.Graph()

        for s_id, student in self.students.items():
            g.add_node(
                s_id,
                name=student.name,
                batch=student.batch,
                avg_skill=student.average_skill(),
                skills=student.skills,
                needs=student.needs
            )

        student_list = list(self.students.values())
        n = len(student_list)

        for i in range(n):
            for j in range(i + 1, n):
                s1 = student_list[i]
                s2 = student_list[j]

                # 1. Shared courses Jaccard
                set_c1 = set(s1.courses or list(s1.skills.keys()))
                set_c2 = set(s2.courses or list(s2.skills.keys()))
                union_c = set_c1.union(set_c2)
                course_sim = len(set_c1.intersection(set_c2)) / len(union_c) if union_c else 0.0

                # 2. Complementary skill-need synergy
                synergy_count = 0
                for sub, need_val in s1.needs.items():
                    if s2.get_skill(sub) >= MIN_SKILL_FOR_HELPER:
                        synergy_count += 1
                for sub, need_val in s2.needs.items():
                    if s1.get_skill(sub) >= MIN_SKILL_FOR_HELPER:
                        synergy_count += 1

                # 3. Availability overlap
                avail_sim = s1.calculate_availability_overlap(s2)

                # Composite collaboration weight
                collab_weight = (0.40 * course_sim) + (0.35 * min(1.0, synergy_count / 2.0)) + (0.25 * avail_sim)

                # Minimum threshold for meaningful relationship edge (Section 4.1)
                if collab_weight >= self.collab_threshold:
                    g.add_edge(
                        s1.id,
                        s2.id,
                        weight=round(collab_weight, 3),
                        course_sim=round(course_sim, 2),
                        synergy_count=synergy_count,
                        avail_sim=round(avail_sim, 2)
                    )

        return g

    def to_vis_network_format(
        self,
        graph_type: str = "directed",
        subject_filter: Optional[str] = None,
        threshold: float = DEFAULT_MATCH_THRESHOLD,
        community_map: Optional[Dict[str, int]] = None,
        highlight_bridges: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Converts graph structure into Vis.js network format for dynamic frontend rendering.
        """
        if graph_type == "directed":
            g = self.build_directed_graph(subject_filter=subject_filter, threshold=threshold)
            is_directed = True
        else:
            g = self.build_general_graph()
            is_directed = False

        community_colors = [
            "#4f46e5", "#06b6d4", "#10b981", "#f59e0b",
            "#ec4899", "#8b5cf6", "#14b8a6", "#f97316"
        ]

        nodes = []
        for node_id, data in g.nodes(data=True):
            student = self.students.get(node_id)
            if not student:
                continue

            # Node color determined by community if mapped, or role
            color = "#6366f1"
            border_color = "#4338ca"
            if community_map and node_id in community_map:
                cid = community_map[node_id] % len(community_colors)
                color = community_colors[cid]
                border_color = "#ffffff"

            # Connector bridge highlighting
            is_bridge = highlight_bridges and (node_id in highlight_bridges)
            if is_bridge:
                border_color = "#f43f5e"

            # Per-subject scores and active subject banner
            active_sub_banner = ""
            if subject_filter:
                sub_score = student.get_subject_score(subject_filter)
                is_sub_helper = student.can_help(subject_filter)
                role_label = "👨‍🏫 Helper Tutor (Score ≥ 7.5)" if is_sub_helper else "🧑‍🎓 Seeker / Needer (Score < 7.5)"
                role_color = "#34d399" if is_sub_helper else "#f43f5e"
                role_bg = "rgba(16, 185, 129, 0.15)" if is_sub_helper else "rgba(244, 63, 94, 0.15)"
                role_border = "rgba(16, 185, 129, 0.35)" if is_sub_helper else "rgba(244, 63, 94, 0.35)"
                active_sub_banner = (
                    f"<div class='hover-active-subject-card' style='background:rgba(15,23,42,0.88);border:1px solid {role_border};border-radius:8px;padding:0.55rem;margin-bottom:0.6rem;'>"
                    f"  <div style='font-size:0.7rem;color:#94a3b8;text-transform:uppercase;letter-spacing:0.04em;display:flex;justify-content:space-between;align-items:center;'>"
                    f"    <span>🎯 Active Subject: <b style='color:#fff;'>{subject_filter}</b></span>"
                    f"    <span style='background:{role_bg};color:{role_color};font-weight:700;padding:0.12rem 0.5rem;border-radius:999px;border:1px solid {role_border};font-size:0.72rem;'>Score: {sub_score:.1f} / 10</span>"
                    f"  </div>"
                    f"  <div style='font-size:0.76rem;font-weight:600;color:{role_color};margin-top:0.3rem;'>"
                    f"    {role_label}"
                    f"  </div>"
                    f"</div>"
                )

            # Strengths (score >= 7.5) and needs (score < 7.5) with explicit scores
            strengths = {k: student.get_subject_score(k) for k in (student.courses or list(student.skills.keys())) if student.get_subject_score(k) >= 7.5}
            needs = {k: student.get_subject_score(k) for k in student.needs.keys() if student.get_subject_score(k) < 7.5}

            str_badges = "".join([f"<span class='hover-pill pill-strength'><span class='pill-name'>{k}</span><span class='pill-score'>{v:.1f} / 10</span></span>" for k, v in strengths.items()]) or "<span class='hover-empty-pill'>None (&ge;7.5)</span>"
            need_badges = "".join([f"<span class='hover-pill pill-need'><span class='pill-name'>{k}</span><span class='pill-score'>Score: {v:.1f} / 10</span></span>" for k, v in needs.items()]) or "<span class='hover-empty-pill'>None (&lt;7.5)</span>"
            bridge_banner = "<div class='hover-bridge-banner'><span class='bridge-bolt'>⚡</span><span>Key Bridge Connector</span></div>" if is_bridge else ""
            avail_badges = "".join([f"<span class='hover-avail-pill'>🕒 {a}</span>" for a in student.availability[:3]]) or "<span class='hover-avail-pill'>🕒 Flexible</span>"
            skill_pct = min(100, max(0, int(student.average_skill() * 10)))

            tooltip_html = (
                f"<div class='node-hover-card'>"
                f"  <div class='hover-card-header'>"
                f"    <div class='hover-avatar-badge'>{student.name[:1].upper()}</div>"
                f"    <div class='hover-header-info'>"
                f"      <div class='hover-name-line'>"
                f"        <span class='hover-student-name'>{student.name}</span>"
                f"        <span class='hover-id-chip'>{student.id}</span>"
                f"      </div>"
                f"      <div class='hover-meta-line'>"
                f"        <span class='hover-batch-label'>{student.batch}</span>"
                f"        <span class='hover-rating-chip'>★ {student.past_rating:.1f}</span>"
                f"      </div>"
                f"    </div>"
                f"  </div>"
                f"  {bridge_banner}"
                f"  {active_sub_banner}"
                f"  <div class='hover-metric-box'>"
                f"    <div class='hover-metric-header'>"
                f"      <span class='hover-metric-title'>Average Skill Depth</span>"
                f"      <span class='hover-metric-val'><strong>{student.average_skill():.1f}</strong> / 10</span>"
                f"    </div>"
                f"    <div class='hover-bar-track'><div class='hover-bar-fill' style='width: {skill_pct}%;'></div></div>"
                f"  </div>"
                f"  <div class='hover-skills-block'>"
                f"    <div class='hover-section-header strength-header'><span class='header-icon'>💪</span><span class='header-text'>Can Tutor (Score &ge; 7.5)</span></div>"
                f"    <div class='hover-pill-wrap'>{str_badges}</div>"
                f"  </div>"
                f"  <div class='hover-skills-block'>"
                f"    <div class='hover-section-header need-header'><span class='header-icon'>🎯</span><span class='header-text'>Seeking Help (Score &lt; 7.5)</span></div>"
                f"    <div class='hover-pill-wrap'>{need_badges}</div>"
                f"  </div>"
                f"  <div class='hover-card-footer'>"
                f"    <div class='hover-avail-list'>{avail_badges}</div>"
                f"    <div class='hover-footer-hint'><span class='hint-icon'>👆</span><span>Click node for full profile</span></div>"
                f"  </div>"
                f"</div>"
            )

            nodes.append({
                "id": node_id,
                "label": student.name,
                "title": tooltip_html,
                "shape": "dot",
                "size": 24 if is_bridge else 18,
                "color": {
                    "background": color,
                    "border": border_color,
                    "highlight": {"background": "#ffffff", "border": "#6366f1"}
                },
                "borderWidth": 3 if is_bridge else 1.5,
                "shadow": True,
                "font": {"color": "#f8fafc", "face": "Outfit, Inter, sans-serif", "size": 13},
                "is_bridge": is_bridge,
                "student_profile": {
                    "id": student.id,
                    "name": student.name,
                    "batch": student.batch,
                    "avg_skill": round(student.average_skill(), 1),
                    "skills": student.skills,
                    "needs": student.needs,
                    "availability": student.availability,
                    "past_rating": student.past_rating,
                    "is_bridge": is_bridge,
                    "subject_scores": {s: round(student.get_subject_score(s), 1) for s in (student.courses or list(student.skills.keys()))},
                    "active_subject": subject_filter,
                    "active_subject_score": round(student.get_subject_score(subject_filter), 1) if subject_filter else None,
                    "active_subject_is_helper": student.can_help(subject_filter) if subject_filter else None
                }
            })

        edges = []
        for u, v, data in g.edges(data=True):
            weight = data.get("weight", 0.5)
            subj = data.get("subject", "")
            u_student = self.students.get(u)
            v_student = self.students.get(v)
            u_name = u_student.name if u_student else u
            v_name = v_student.name if v_student else v
            l_sc = data.get("learner_score", round(u_student.get_subject_score(subj), 1) if (u_student and subj) else 0.0)
            h_sc = data.get("helper_score", round(v_student.get_subject_score(subj), 1) if (v_student and subj) else 0.0)
            score_diff = data.get("score_differential", round(h_sc - l_sc, 1))

            edge_tooltip_html = (
                f"<div class='edge-hover-card' style='padding:0.6rem;min-width:220px;background:rgba(15,23,42,0.95);border:1px solid rgba(255,255,255,0.1);border-radius:8px;'>"
                f"  <div class='edge-hover-header' style='display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;'>"
                f"    <span class='edge-title' style='font-weight:700;color:#e2e8f0;font-size:0.82rem;'>🤝 {subj} Tutoring Connection</span>"
                f"    <span class='edge-weight-badge' style='background:rgba(99,102,241,0.25);color:#a5b4fc;padding:0.1rem 0.4rem;border-radius:4px;font-size:0.7rem;'>W: {weight:.2f}</span>"
                f"  </div>"
                f"  <div style='font-size:0.75rem;line-height:1.45;background:rgba(0,0,0,0.3);padding:0.45rem;border-radius:6px;'>"
                f"    <div style='color:#f43f5e;'>🧑‍🎓 <b>Seeker:</b> {u_name} (Score: <b>{l_sc:.1f}</b>/10)</div>"
                f"    <div style='color:#94a3b8;font-size:0.7rem;margin:1px 0 1px 14px;'>⬇ <i>seeks tutoring from</i></div>"
                f"    <div style='color:#34d399;'>👨‍🏫 <b>Helper:</b> {v_name} (Score: <b>{h_sc:.1f}</b>/10)</div>"
                f"  </div>"
                f"  <div style='display:flex;justify-content:space-between;align-items:center;margin-top:0.4rem;padding-top:0.35rem;border-top:1px solid rgba(255,255,255,0.08);font-size:0.72rem;'>"
                f"    <span style='color:#94a3b8;'>Score Advantage:</span>"
                f"    <span style='background:rgba(16,185,129,0.2);color:#34d399;font-weight:700;padding:0.1rem 0.5rem;border-radius:999px;'>+{score_diff:.1f} pts higher</span>"
                f"  </div>"
                f"</div>"
            )

            edge_obj = {
                "from": u,
                "to": v,
                "value": max(1, int(weight * 5)),
                "title": edge_tooltip_html,
                "color": {"color": "rgba(99, 102, 241, 0.45)", "highlight": "#38bdf8"},
                "smooth": {"type": "curvedCW", "roundness": 0.15}
            }
            if is_directed:
                edge_obj["arrows"] = "to"
                edge_obj["label"] = subj
                edge_obj["font"] = {"size": 9, "color": "#94a3b8", "align": "middle"}

            edges.append(edge_obj)

        return {
            "nodes": nodes,
            "edges": edges,
            "stats": {
                "node_count": len(nodes),
                "edge_count": len(edges),
                "density": round(nx.density(g), 4) if len(nodes) > 1 else 0.0
            }
        }
