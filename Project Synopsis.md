## Page 1

GROUPNO: 14

PROJECT SYNOPSIS

SEM & DEPT: $5 CSE(Al) SUBMITTEDBY:

RAFIDACM
SRIKANTHS
ADARSHCR
SAMJOSEPH JOHN

---

## Page 2

SkillLink: A Graph-Based Peer Skill-

Project Title Matching Network for College Students

Graph Theory / Data Structures &

Domain Algorithms Application

1. Introduction

Within any college campus, students possess a wide and often untapped range of academic and
technical skills, yet there is no structured system to connect a student who needs help in a
subject with a peer who already has strength in it. Currently, this connection happens
informally and inefficiently, relying mainly on word-of-mouth, personal friend circles, or
scattered WhatsApp groups, so many potentially valuable peer connections for tutoring,
project teams, or study groups are simply never made.

This project proposes to model the student community as a network, or graph, and apply
established graph theory algorithms to systematically discover useful peer connections that
would otherwise be missed. Every student is represented as a node carrying their own profile of
skills, needs, and interests, and meaningful relationships between students are represented as
edges. The graph is not hand-drawn or manually curated; it is constructed programmatically by
cross-referencing every student's stored profile against every other student's, so that
connections emerge from evidence rather than assumption. The project also accounts for a
social dimension often overlooked in technical solutions: students are typically hesitant to
openly declare either their weaknesses or their strengths, so the data-collection approach is
deliberately built around this hesitation.

2. Problem Statement

To design and develop a system that models students, their skills, and their learning needs as a
graph, and applies graph-based algorithms to recommend one-to-one peer tutoring or help
matches, automatically detect natural study-group or project-team clusters within a batch, and
identify key connector students who bridge multiple skill communities.

A key design constraint is that students are often reluctant to publicly disclose their
weaknesses, out of fear of judgment, or their strengths, out of fear of being over-requested for
help. Skill and need are also not binary: a single student may be strong in one subject and weak
in another, so the system cannot classify students into fixed helper and learner categories. It
must instead maintain a per-subject profile for every student, allowing each individual to
occupy both roles at once depending on the subject.

3. Objectives
To model student skills, needs, and relationships as a weighted graph structure.

To implement a bipartite matching algorithm to pair students seeking help with
suitable peer tutors.

+ To implement a community detection algorithm to identify natural clusters suited for
study groups or project teams.
To identify high-centrality connector students whose skills bridge otherwise separate
groups.

---

## Page 3

To design the data-collection process in a way that minimizes the social discomfort of
self-reporting skills or gaps.

To build a simple visual dashboard that displays matches, groups, and the underlying
network.

4. Concepts Used

4.1 Nodes, Edges, and Weighted Edges

Each student is a node holding their own multi-subject profile of strengths and needs; this data
is never split across an edge. An edge is drawn between two students only when a meaningful
relationship exists, and it carries a weight, a derived numeric score combining the helper's skill
depth, availability overlap, and any past interaction rating, which lets the algorithms
distinguish a strong match from a weak one.

4.2 Directed and Bipartite Structure

Because a student can be strong in one subject and weak in another, the graph is directed: an
edge from A to B means A needs a skill B has, and a separate reverse edge can exist for a
different subject, each with its own weight. For matching, students are additionally viewed as a
bipartite graph, split into a needing set and a helping set, where edges only cross between the
two sets. This places no limit on how many edges a single node may have; it only restricts
which pairs may connect. Similarity edges, such as shared courses between two helpers, are
kept in a separate general graph used for clustering and centrality.

4.3 Modularity and Centrality

Community detection relies on modularity, a measure of how much denser connections are
within a proposed group than random chance would predict, used to discover natural groups
without manually defining them. Centrality is a family of measures describing how structurally
important a node is within the network as a whole, used here to surface students who connect
otherwise separate skill communities.

5. Methodology

The system uses three complementary graph algorithms on the same student graph: bipartite
matching for one-to-one pairs, community detection for many-to-many groups, and centrality
analysis for individually significant nodes.

5.1 Bipartite Matching (Hopcroft—Karp Algorithm)

A candidate weight is computed for every possible needer-helper pair, and an edge is created
only if a genuine match exists above a minimum threshold. Hopcroft—Karp then finds the
maximum matching on this bipartite graph, pairing as many students as possible while
favouring higher-weight pairings, so a student with multiple incoming requests is matched
optimally rather than manually.

5.2 Community Detection (Louvain Algorithm)

Louvain starts with every student as an individual cluster and repeatedly moves students into
neighbouring clusters whenever doing so increases modularity, then collapses and repeats the
process until modularity stops improving. Since Louvain optimizes only for connection
density, it can produce skill-homogeneous clusters, for instance grouping strong students
together while isolating weaker ones. To correct this, a post-processing fairness check

---

## Page 4

calculates each cluster's average skill score and swaps members between clusters when it falls
outside an acceptable range, trading a small amount of connection strength for balance.

5.3 Centrality Measures

Degree centrality counts each node's direct connections, identifying the most active helpers.
Betweenness centrality measures how often a student's node lies on the shortest path between
two other students, identifying connector students whose removal would fragment the network
into more isolated communities.

5.4 Addressing the Self-Disclosure Problem

Skill and need data is collected indirectly wherever possible: signals are inferred from course
performance, past project topics, or optional quiz scores rather than self-declared ratings.
Profiles remain private, with a connection revealed only after a match is computed, and inputs
are framed positively, such as topics one wants to learn, to reduce the social risk of
participation.

6. Study Conducted

A small conceptual study using a hand-built simulated dataset validated the design before full
implementation. Sample students were assigned subject-wise skill scores and needs, including
cases of a single student being strong in one subject and weak in another, to confirm the
directed-edge design correctly captured both roles. The bipartite graph, run through Hopcroft—
Karp, consistently preferred higher-weight pairs and produced no duplicate matches. A general
graph combining need-skill and shared-course edges, run through Louvain, initially
reproduced the predicted skill-imbalance problem, confirming the need for the fairness check.
Degree and betweenness centrality were then computed on the same graph, and the highest-
betweenness students were confirmed to sit along cluster boundaries rather than at cluster
centres, validating the connector-identification approach.

7. Tools and Technologies
Python, the core language for graph construction and algorithm implementation.

NetworkX, for graph modelling and built-in algorithm support (matching, community
detection, centrality).

A simulated or anonymized survey dataset collected from a sample student group.

A lightweight web dashboard, using D3.js or a Python visualization library, to display
matches and network visualizations.

8. Expected Outcome

A working prototype that, given a sample set of student skill and need profiles, generates
ranked one-to-one tutor matches, automatically proposes study-group or project-team clusters,
and highlights key connector students, along with a short evaluation against what a manual or
ad-hoc process would have produced.

9. Scope for Future Work
Deploying the system as an opt-in tool within the college for real usage and feedback.
Extending the matching logic to include scheduling and availability constraints.
Adding a feedback loop where match outcomes refine future recommendations.

3

---

## Page 5

Incorporating a fairness-constrained variant of community detection directly into the
clustering step.

10. Conclusion

SkillLink demonstrates that a problem currently handled only through informal, word-of-
mouth methods on college campuses can be meaningfully restructured as a graph theory
problem and solved with established algorithmic techniques. By representing each student as a
node with a multi-subject profile, and deriving weighted, directed edges from the relationships
between these profiles, the project supports one-to-one matching through Hopcroft—Karp,
group formation through Louvain, and connector identification through centrality measures.

The project's attention to social realities, preferring inferred skill signals over self-labelling,
keeping match details private, and correcting for unfair clustering, distinguishes it from a
purely technical exercise and keeps its outputs equitable as well as optimal. The preliminary
study on a simulated dataset already confirms the soundness of these design choices and
provides a solid foundation for a full prototype to be developed and evaluated against real, ad-
hoc campus matching.