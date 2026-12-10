# SkillLink: A Graph-Based Peer Skill-Matching Network for College Students

**Group No:** 14  
**Semester & Dept:** S5 CSE(AI)  
**Submitted By:** Sam Joseph John  
**Domain:** Graph Theory / Data Structures & Algorithms Application  

---

## 📌 Executive Summary & Motivation

Within college campuses, students possess complementary academic strengths and learning gaps. Currently, peer study groups and tutoring connections happen informally, inefficiently, and inequitably—relying on word-of-mouth or scattered group chats. 

Furthermore, students face a **social hesitation barrier**: they fear judgment when publicly disclosing weaknesses, or worry about being overwhelmed with requests if they declare strengths. Crucially, academic competence is **non-binary**: a student can excel at Machine Learning (helper role) while struggling with Operating Systems (learner role).

**SkillLink** models the student body as a **weighted, directed graph**, applying established graph algorithms to:
1. **Discover optimal 1-to-1 peer tutoring matches** using **Hopcroft-Karp & Maximum-Weight Bipartite Matching**.
2. **Detect natural study groups and project teams** using **Louvain Modularity**, augmented with an innovative **Post-Processing Fairness Check & Swap** that eliminates skill-homogeneous clustering.
3. **Identify structural connector students** bridging otherwise isolated skill communities using **Degree and Betweenness Centrality**.
4. **Alleviate social hesitation** through **indirect skill signal inference** (course grades, quiz scores, project topics, and positively framed learning aspirations) while keeping individual profiles private until matched.

---

## 🏗️ Architecture & Component Design

```
c:\Maths\
├── app.py                     # Flask web server & REST API endpoints
├── config.py                  # System hyperparameters & edge weight coefficients
├── run.py                     # One-click dashboard launcher
├── Project Synopsis.md        # Original project specification
├── core/
│   ├── student.py             # Multi-subject student model & indirect signal inference
│   ├── graph_builder.py       # Directed tutoring graph & undirected collaboration graph
│   ├── bipartite_matcher.py   # Hopcroft-Karp & Maximum Weight bipartite matching
│   ├── community_detector.py  # Louvain modularity + post-processing fairness swap
│   ├── centrality_analyzer.py # Degree & Betweenness centrality + bridge detection
│   └── benchmark.py           # Evaluation against ad-hoc / random / greedy baselines
├── data/
│   ├── sample_students.json   # 24 realistic student profiles (S5 CSE AI)
│   └── subjects.json          # Curriculum catalog (DSA, ML, OS, CN, DBMS, LA, WEB)
├── static/
│   ├── css/style.css          # Glassmorphic dark theme design system
│   └── js/
│       ├── app.js             # Main frontend controller & reactive state
│       ├── graph_visualizer.js # Vis.js dynamic network visualization wrapper
│       └── vis-network.min.js # Offline-capable network visualization engine
├── templates/
│   └── index.html             # Multi-tab visual dashboard
└── tests/
    └── test_algorithms.py     # Comprehensive automated test suite
```

---

## 📐 Mathematical Formulations & Graph Algorithms

### 1. Multi-Subject Directed Weight Formula (Section 4.1 & 4.2)
For a learner $A$ needing subject $S$ and a helper $B$ qualified in $S$:
$$W(A \to B, S) = w_1 \cdot \left(\frac{\text{Skill}_B(S)}{10}\right) + w_2 \cdot \text{AvailabilityOverlap}(A, B) + w_3 \cdot \left(\frac{\text{Rating}_B}{5}\right)$$
- Defaults: $w_1 = 0.50$ (helper skill depth), $w_2 = 0.30$ (schedule fit), $w_3 = 0.20$ (peer rating).
- An edge is created only if $W(A \to B, S) \ge \text{threshold}$ (default $0.40$).

### 2. Bipartite Matching (Hopcroft-Karp & Maximum Weight Matching) (Section 5.1)
- Bipartite graph $G = (U, V, E)$, where $U$ represents students with a verified need in subject $S$, and $V$ represents qualified helpers.
- **Hopcroft-Karp**: Finds maximum cardinality matching in $O(E \sqrt{V})$ using alternating BFS level graphs and augmenting DFS paths.
- **Maximum-Weight Bipartite Optimization**: Solves the assignment problem to maximize the sum of composite weights $\sum W(u, v)$ without overloading helpers.

### 3. Louvain Modularity with Fairness Balancing (Section 5.2)
- **Phase 1: Raw Louvain**: Maximizes modularity $Q$:
  $$Q = \frac{1}{2m} \sum_{i,j} \left[ A_{ij} - \frac{k_i k_j}{2m} \right] \delta(c_i, c_j)$$
  *Notice:* Optimizing purely for link density segregates students into high-skill vs low-skill clusters.
- **Phase 2: Fairness Check & Swaps**: Computes global mean $\mu_{all}$ and cluster means $\mu(C_k)$.
  If $|\mu(C_k) - \mu_{all}| > \Delta$, strategic swaps are executed between the highest-skill and lowest-skill clusters, dramatically reducing skill disparity ($\approx 50-100\%$) with negligible modularity cost.

### 4. Centrality & Bridge Connectors (Section 5.3 & 6)
- **Degree Centrality**: $C_D(v) = \frac{\text{deg}(v)}{n - 1}$ (identifies active helpers).
- **Betweenness Centrality**:
  $$C_B(v) = \sum_{s \ne v \ne t} \frac{\sigma_{st}(v)}{\sigma_{st}}$$
  Identifies key connector students who sit on critical shortest paths, bridging distinct peer cohorts.
- **Network Resilience**: Measures component fragmentation and path length inflation when top connector nodes are removed.

---

## 🚀 Quickstart Guide

### Prerequisites
- Python 3.10+ (tested with Python 3.12)
- Installed dependencies: `pip install flask networkx numpy scipy`

### 1. Launching the Web Dashboard
```powershell
python run.py
```
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

### 2. Running Automated Unit Tests
```powershell
python tests/test_algorithms.py
```
Expected output:
```
.......
----------------------------------------------------------------------
Ran 7 tests in 0.037s

OK
```

---

## 📊 Evaluation & Empirical Comparison (Section 8)

| Metric | SkillLink (Graph Matching) | Greedy (First-Come First-Served) | Ad-Hoc (Word-of-Mouth / Random) |
|---|---|---|---|
| **Matching Paradigm** | Global Bipartite Optimization | Local greedy assignment | Informal / Random acquaintance |
| **Total Match Satisfaction** | **5.69** *(Highest)* | 4.88 | 5.24 |
| **Coverage Rate** | **100%** | Starves later students | Suboptimal pairings |
| **Helper Overload Collision** | **Guaranteed 0 collisions** | Severe tutor hoarding | Uncoordinated |
| **Cluster Skill Disparity (Std)** | **Equilibrated (Fairness Swap)** | Imbalanced | Random disparity |

---

## 👥 Author
- **Sam Joseph John**
Department of Computer Science & Engineering (Artificial Intelligence), Semester 5.
