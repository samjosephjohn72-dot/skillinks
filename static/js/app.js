/* global GraphVisualizer */
/**
 * SkillLink Main Frontend Controller
 */
const SkillLinkApp = {
  students: [],
  subjects: [],
  visualizer: null,
  activeTab: 'tab-graph',

  init() {
    this.visualizer = new GraphVisualizer('network-canvas-container', 'node-inspector-panel');
    this.bindEvents();
    this.loadInitialData();
  },

  bindEvents() {
    // Tab switching
    const tabButtons = document.querySelectorAll('.nav-tab-btn');
    tabButtons.forEach(btn => {
      btn.addEventListener('click', () => {
        tabButtons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');

        const targetTab = btn.getAttribute('data-tab');
        this.switchTab(targetTab);
      });
    });

    // Cohort Generator Controls: Students input <-> slider sync
    const sliderStudents = document.getElementById('cohort-slider-students');
    const numStudents = document.getElementById('cohort-num-students');
    if (sliderStudents && numStudents) {
      sliderStudents.addEventListener('input', (e) => {
        numStudents.value = e.target.value;
      });
      numStudents.addEventListener('input', (e) => {
        let val = parseInt(e.target.value, 10);
        if (!isNaN(val)) {
          val = Math.max(4, Math.min(val, 100));
          sliderStudents.value = Math.min(val, 60);
        }
      });
    }

    // Cohort Generator Controls: Subjects input <-> slider sync
    const sliderSubjects = document.getElementById('cohort-slider-subjects');
    const numSubjects = document.getElementById('cohort-num-subjects');
    if (sliderSubjects && numSubjects) {
      sliderSubjects.addEventListener('input', (e) => {
        numSubjects.value = e.target.value;
      });
      numSubjects.addEventListener('input', (e) => {
        let val = parseInt(e.target.value, 10);
        if (!isNaN(val)) {
          val = Math.max(2, Math.min(val, 25));
          sliderSubjects.value = Math.min(val, 12);
        }
      });
    }

    // Cohort Presets
    document.querySelectorAll('.cohort-presets-group .btn-chip').forEach(chip => {
      chip.addEventListener('click', () => {
        const sVal = chip.getAttribute('data-students');
        const subVal = chip.getAttribute('data-subjects');
        if (sVal && subVal) {
          if (sliderStudents) sliderStudents.value = sVal;
          if (numStudents) numStudents.value = sVal;
          if (sliderSubjects) sliderSubjects.value = subVal;
          if (numSubjects) numSubjects.value = subVal;
          this.generateCohort();
        }
      });
    });

    // Generate Cohort button
    const btnGenCohort = document.getElementById('btn-generate-cohort');
    if (btnGenCohort) {
      btnGenCohort.addEventListener('click', () => this.generateCohort());
    }

    const btnQuickReset = document.getElementById('btn-quick-reset');
    if (btnQuickReset) {
      btnQuickReset.addEventListener('click', () => this.resetDataset());
    }

    // Graph controls
    const graphTypeSelect = document.getElementById('graph-type-select');
    if (graphTypeSelect) {
      graphTypeSelect.addEventListener('change', () => this.refreshGraph());
    }

    const graphSubjectFilter = document.getElementById('graph-subject-filter');
    if (graphSubjectFilter) {
      graphSubjectFilter.addEventListener('change', () => this.refreshGraph());
    }

    const thresholdSlider = document.getElementById('graph-threshold-slider');
    const thresholdVal = document.getElementById('graph-threshold-val');
    if (thresholdSlider && thresholdVal) {
      thresholdSlider.addEventListener('input', (e) => {
        thresholdVal.innerText = parseFloat(e.target.value).toFixed(2);
        this.refreshGraph();
      });
    }

    const btnPhysics = document.getElementById('btn-physics-toggle');
    if (btnPhysics) {
      btnPhysics.addEventListener('click', () => {
        const isPhysics = this.visualizer.togglePhysics();
        btnPhysics.innerText = isPhysics ? '⚡ Physics: ON' : '⏸️ Physics: OFF';
      });
    }

    const btnFit = document.getElementById('btn-fit-graph');
    if (btnFit) {
      btnFit.addEventListener('click', () => this.visualizer.fit());
    }

    // Matching Tab Controls
    const btnRunMatching = document.getElementById('btn-run-matching');
    if (btnRunMatching) {
      btnRunMatching.addEventListener('click', () => this.loadMatching());
    }
    const matchSubSelect = document.getElementById('match-subject-select');
    if (matchSubSelect) {
      matchSubSelect.addEventListener('change', () => this.loadMatching());
    }
    const matchAlgoSelect = document.getElementById('match-algo-select');
    if (matchAlgoSelect) {
      matchAlgoSelect.addEventListener('change', () => this.loadMatching());
    }

    // Louvain Tab Controls
    const btnRunLouvain = document.getElementById('btn-run-louvain');
    if (btnRunLouvain) {
      btnRunLouvain.addEventListener('click', () => this.loadCommunities());
    }
    const fairnessSlider = document.getElementById('fairness-tolerance-input');
    const fairnessVal = document.getElementById('fairness-tolerance-val');
    if (fairnessSlider && fairnessVal) {
      fairnessSlider.addEventListener('input', (e) => {
        fairnessVal.innerText = parseFloat(e.target.value).toFixed(2);
      });
      fairnessSlider.addEventListener('change', () => {
        this.loadCommunities();
      });
    }

    // Study Groups Count Controls (User freedom to decide number of study groups)
    const groupsSlider = document.getElementById('groups-count-slider');
    const groupsVal = document.getElementById('groups-count-val');
    const groupChips = document.querySelectorAll('.group-count-chip');

    if (groupsSlider && groupsVal) {
      groupsSlider.addEventListener('input', (e) => {
        const val = e.target.value;
        groupsVal.innerText = `${val} Groups`;
        groupChips.forEach(c => {
          c.classList.toggle('active', c.getAttribute('data-groups') === val);
        });
        this.loadCommunities();
      });
    }

    groupChips.forEach(chip => {
      chip.addEventListener('click', () => {
        groupChips.forEach(c => c.classList.remove('active'));
        chip.classList.add('active');
        const gVal = chip.getAttribute('data-groups');
        if (gVal === 'auto') {
          if (groupsVal) groupsVal.innerText = 'Auto (Louvain)';
        } else {
          if (groupsSlider) groupsSlider.value = gVal;
          if (groupsVal) groupsVal.innerText = `${gVal} Groups`;
        }
        this.loadCommunities();
      });
    });
  },

  switchTab(tabId) {
    this.activeTab = tabId;
    document.querySelectorAll('.tab-panel').forEach(panel => panel.classList.remove('active'));
    const activePanel = document.getElementById(tabId);
    if (activePanel) activePanel.classList.add('active');

    // Trigger tab specific data loaders
    if (tabId === 'tab-graph') {
      this.refreshGraph();
    } else if (tabId === 'tab-matching') {
      this.loadMatching();
    } else if (tabId === 'tab-communities') {
      this.loadCommunities();
    } else if (tabId === 'tab-centrality') {
      this.loadCentrality();
    }
  },

  async loadInitialData() {
    try {
      const [studentsRes, summaryRes, subjectsRes] = await Promise.all([
        fetch('/api/students'),
        fetch('/api/summary'),
        fetch('/api/subjects')
      ]);

      const studentsData = await studentsRes.json();
      const summaryData = await summaryRes.json();
      const subjectsData = await subjectsRes.json();

      if (subjectsData.status === 'success') {
        this.subjects = subjectsData.subjects;
        this.updateSubjectDropdowns();
      }

      if (studentsData.status === 'success') {
        this.students = studentsData.students;
      }

      if (summaryData.status === 'success') {
        this.updateHeaderMetrics(summaryData.data);
      }

      this.refreshGraph();
    } catch (err) {
      console.error('Error loading initial data:', err);
    }
  },

  async refreshGraph() {
    const graphType = document.getElementById('graph-type-select').value;
    const subject = document.getElementById('graph-subject-filter').value;
    const threshold = document.getElementById('graph-threshold-slider').value;

    const w1 = 0.50;
    const w2 = 0.30;
    const w3 = 0.20;

    const url = `/api/graph?type=${graphType}&subject=${subject}&threshold=${threshold}&w1=${w1}&w2=${w2}&w3=${w3}`;
    try {
      const res = await fetch(url);
      const data = await res.json();
      if (data.status === 'success') {
        this.visualizer.render(data.data);
      }
    } catch (err) {
      console.error('Error fetching graph:', err);
    }
  },

  async loadMatching() {
    const subject = document.getElementById('match-subject-select').value;
    const algorithm = document.getElementById('match-algo-select').value;
    const capacity = document.getElementById('match-capacity-select').value;

    const w1 = 0.50;
    const w2 = 0.30;
    const w3 = 0.20;
    const threshold = 0.40;

    const url = `/api/match/bipartite?subject=${subject}&algorithm=${algorithm}&capacity=${capacity}&w1=${w1}&w2=${w2}&w3=${w3}&threshold=${threshold}`;
    try {
      const res = await fetch(url);
      const json = await res.json();
      if (json.status === 'success') {
        this.renderMatchingResults(json.data);
      }
    } catch (err) {
      console.error('Error running bipartite matching:', err);
    }
  },

  renderMatchingResults(data) {
    const stats = data.stats;
    document.getElementById('match-stat-learners').innerText = stats.total_learners;
    document.getElementById('match-stat-helpers').innerText = stats.total_helpers;
    document.getElementById('match-stat-count').innerText = stats.matched_count;
    document.getElementById('match-stat-coverage').innerText = `${stats.coverage_rate}%`;

    const container = document.getElementById('matches-cards-container');
    if (!data.matches || data.matches.length === 0) {
      container.innerHTML = `
        <div class="glass-card" style="text-align: center; color: var(--text-sub); padding: 2.5rem;">
          <p>No compatible peer pairings found above weight threshold for <b>${data.subject}</b>.</p>
        </div>`;
    } else {
      container.innerHTML = data.matches.map(m => {
        const bk = m.breakdown || {};
        const availList = (m.common_availability || []).map(a => `<span class="skill-tag-pill neutral">${a}</span>`).join('');
        const diff = m.score_differential !== undefined 
          ? m.score_differential 
          : (m.helper_score !== undefined && m.learner_score !== undefined ? (m.helper_score - m.learner_score).toFixed(1) : 0);
        const lScore = m.learner_score !== undefined ? m.learner_score : '< 7.5';
        const hScore = m.helper_score !== undefined ? m.helper_score : '> 7.5';

        return `
          <div class="match-card">
            <div class="match-header">
              <div style="display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap;">
                <span class="match-score-badge">Match Score: ${m.weight.toFixed(2)}</span>
                <span class="score-advantage-badge" title="Tutor has a strictly higher subject score than seeker">
                  ⚡ +${diff} pts advantage
                </span>
              </div>
              <span class="tag-badge">${m.subject}</span>
            </div>

            <div class="match-pair-row">
              <div class="student-match-col">
                <div class="role-label">Seeker / Needer (&lt; 7.5)</div>
                <div class="s-name">🧑‍🎓 ${m.learner.name}</div>
                <div style="font-size: 0.78rem; color: var(--accent-rose); font-weight: 500;">
                  Score: <b>${lScore}</b>/10 • ${m.learner.batch}
                </div>
              </div>

              <div class="match-arrow-wrap">
                <div class="match-arrow-icon">➜</div>
                <div class="match-diff-pill" title="Comparative Score Advantage">
                  +${diff} pts
                </div>
              </div>

              <div class="student-match-col" style="text-align: right;">
                <div class="role-label">Helper Tutor (&gt; 7.5)</div>
                <div class="s-name">👨‍🏫 ${m.helper.name}</div>
                <div style="font-size: 0.78rem; color: var(--accent-emerald); font-weight: 500;">
                  Score: <b>${hScore}</b>/10 • Rating: ${m.helper.past_rating} ★
                </div>
              </div>
            </div>

            <div style="font-size: 0.78rem; color: var(--text-muted); margin-top: 0.4rem;">
              Matching Free Time: ${availList || 'Flexible'}
            </div>

            <div class="breakdown-bars">
              <div class="bar-item">
                <span>Skill Depth: ${((bk.skill_depth_score || 0) * 10).toFixed(1)}/10</span>
                <div class="progress-track"><div class="progress-fill" style="width: ${(bk.skill_depth_score || 0) * 100}%;"></div></div>
              </div>
              <div class="bar-item">
                <span>Schedule Fit: ${((bk.availability_overlap_score || 0) * 100).toFixed(0)}%</span>
                <div class="progress-track"><div class="progress-fill" style="width: ${(bk.availability_overlap_score || 0) * 100}%; background: var(--accent-cyan);"></div></div>
              </div>
              <div class="bar-item">
                <span>Past Rating: ${((bk.helper_rating_score || 0) * 5).toFixed(1)}★</span>
                <div class="progress-track"><div class="progress-fill" style="width: ${(bk.helper_rating_score || 0) * 100}%; background: var(--accent-amber);"></div></div>
              </div>
              <div class="bar-item">
                <span>Score Advantage: +${diff} pts</span>
                <div class="progress-track"><div class="progress-fill" style="width: ${Math.min(100, Math.max(15, (parseFloat(diff) / 10) * 100))}%; background: var(--accent-emerald);"></div></div>
              </div>
            </div>
          </div>
        `;
      }).join('');
    }

    // Render unmatched students
    const unmatchedBox = document.getElementById('unmatched-container');
    const uLearners = data.unmatched_learners || [];
    const uHelpers = data.unmatched_helpers || [];

    unmatchedBox.innerHTML = `
      <div style="margin-bottom: 1.2rem;">
        <h4 style="font-size: 0.85rem; color: var(--accent-rose); margin-bottom: 0.4rem;">
          Unmatched Needers (&lt; 7.5) (${uLearners.length})
        </h4>
        ${uLearners.length === 0 ? '<p style="font-size: 0.8rem; color: var(--accent-emerald);">All students needing tutoring are paired!</p>' :
          uLearners.map(l => {
            const sc = l.subject_score !== undefined ? l.subject_score : (l.skills[data.subject] || (10 - l.needs[data.subject]) || '< 7.5');
            return `<div class="member-row"><span>${l.name}</span><span class="skill-tag-pill learner">Score: ${sc}/10</span></div>`;
          }).join('')}
      </div>

      <div>
        <h4 style="font-size: 0.85rem; color: var(--accent-emerald); margin-bottom: 0.4rem;">
          Available Helpers on Standby (&gt; 7.5) (${uHelpers.length})
        </h4>
        ${uHelpers.length === 0 ? '<p style="font-size: 0.8rem; color: var(--text-sub);">All helpers fully booked.</p>' :
          uHelpers.map(h => {
            const sc = h.subject_score !== undefined ? h.subject_score : (h.skills[data.subject] || '> 7.5');
            return `<div class="member-row"><span>${h.name}</span><span class="skill-tag-pill helper">Score: ${sc}/10</span></div>`;
          }).join('')}
      </div>
    `;
  },

  async loadCommunities() {
    const tolerance = document.getElementById('fairness-tolerance-input')?.value || 0.25;

    // Check active preset chip or slider
    let numGroups = 'auto';
    const activeChip = document.querySelector('.group-count-chip.active');
    if (activeChip) {
      numGroups = activeChip.getAttribute('data-groups') || 'auto';
    } else {
      const slider = document.getElementById('groups-count-slider');
      if (slider) numGroups = slider.value;
    }

    try {
      const url = `/api/communities/louvain?tolerance=${tolerance}&num_groups=${encodeURIComponent(numGroups)}`;
      const res = await fetch(url);
      const json = await res.json();
      if (json.status === 'success') {
        this.renderCommunities(json.data);
      }
    } catch (err) {
      console.error('Error running Louvain communities:', err);
    }
  },

  renderCommunities(data) {
    const raw = data.raw_louvain;
    const balanced = data.fairness_balanced;
    const tradeoff = data.tradeoff_analysis;

    document.getElementById('fairness-disparity-reduction').innerText = `${tradeoff.disparity_reduction_percent}%`;
    document.getElementById('fairness-swaps-count').innerText = balanced.swaps_executed;
    document.getElementById('fairness-modularity-cost').innerText = `${tradeoff.modularity_cost_percent}%`;

    const rawCount = raw.clusters.length;
    const balCount = balanced.clusters.length;
    document.getElementById('raw-modularity-badge').innerText = `${rawCount} Groups | Modularity Q = ${raw.modularity}`;
    document.getElementById('balanced-modularity-badge').innerText = `${balCount} Groups | Modularity Q = ${balanced.modularity}`;

    const clusterPalette = [
      { border: '#6366f1', bg: 'rgba(99, 102, 241, 0.2)', text: '#a5b4fc' },
      { border: '#06b6d4', bg: 'rgba(6, 182, 212, 0.2)',  text: '#67e8f9' },
      { border: '#10b981', bg: 'rgba(16, 185, 129, 0.2)', text: '#6ee7b7' },
      { border: '#f59e0b', bg: 'rgba(245, 158, 11, 0.2)', text: '#fcd34d' },
      { border: '#ec4899', bg: 'rgba(236, 72, 153, 0.2)', text: '#f472b6' },
      { border: '#8b5cf6', bg: 'rgba(139, 92, 246, 0.2)', text: '#c4b5fd' },
      { border: '#14b8a6', bg: 'rgba(20, 184, 166, 0.2)', text: '#5eead4' },
      { border: '#f97316', bg: 'rgba(249, 115, 22, 0.2)', text: '#fdba74' },
      { border: '#3b82f6', bg: 'rgba(59, 130, 246, 0.2)', text: '#93c5fd' },
      { border: '#84cc16', bg: 'rgba(132, 204, 22, 0.2)', text: '#bef264' }
    ];

    const renderClusterList = (clusters, targetId) => {
      const container = document.getElementById(targetId);
      container.innerHTML = clusters.map(c => {
        const theme = clusterPalette[(c.cluster_id - 1) % clusterPalette.length];
        return `
        <div class="cluster-card" style="border-top: 3px solid ${theme.border};">
          <div class="cluster-header">
            <span class="cluster-tag" style="background: ${theme.bg}; color: ${theme.text}; border: 1px solid ${theme.border}55;">
              Group ${c.cluster_id} (${c.size} Students)
            </span>
            <span style="font-family: var(--font-mono); font-size: 0.85rem; color: var(--accent-cyan);">
              Avg Skill: ${c.stats.mean_skill}
            </span>
          </div>

          <div style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 0.4rem;">
            Deviation from global: 
            <b style="color: ${Math.abs(c.deviation_from_global) > 0.3 ? 'var(--accent-rose)' : 'var(--accent-emerald)'};">
              ${c.deviation_from_global > 0 ? '+' : ''}${c.deviation_from_global}
            </b>
          </div>

          <div class="cluster-member-list">
            ${c.members.map(m => `
              <div class="member-row">
                <span>${m.name}</span>
                <span style="font-family: var(--font-mono); color: var(--text-muted);">${m.average_skill}</span>
              </div>
            `).join('')}
          </div>
        </div>
      `;
      }).join('');
    };

    renderClusterList(raw.clusters, 'raw-clusters-container');
    renderClusterList(balanced.clusters, 'balanced-clusters-container');

    // Render swap log
    const swapLogBox = document.getElementById('swap-audit-log-container');
    if (!balanced.swap_log || balanced.swap_log.length === 0) {
      swapLogBox.innerHTML = `
        <p style="color: var(--accent-emerald); font-size: 0.85rem;">
          No swaps required! Initial Louvain clusters were already within the &plusmn;${document.getElementById('fairness-tolerance-input').value} fairness tolerance.
        </p>`;
    } else {
      swapLogBox.innerHTML = balanced.swap_log.map(s => `
        <div class="swap-timeline-item">
          <span class="swap-badge">Swap #${s.swap_number}</span>
          <div>
            Exchanged <b>${s.transferred_to_low.name}</b> (Skill: ${s.transferred_to_low.skill}) from Group ${s.high_cluster_id} with
            <b>${s.transferred_to_high.name}</b> (Skill: ${s.transferred_to_high.skill}) from Group ${s.low_cluster_id}.
            <span style="color: var(--accent-emerald); margin-left: 0.5rem;">(Reduced gap by ${s.gap_reduction})</span>
          </div>
        </div>
      `).join('');
    }
  },

  async loadCentrality() {
    try {
      const res = await fetch('/api/centrality');
      const json = await res.json();
      if (json.status === 'success') {
        this.renderCentrality(json.data);
      }
    } catch (err) {
      console.error('Error running centrality analysis:', err);
    }
  },

  renderCentrality(data) {
    const podiumBox = document.getElementById('connector-podium-cards');
    const topConnectors = data.top_connectors || [];

    podiumBox.innerHTML = topConnectors.slice(0, 3).map((c, i) => `
      <div class="connector-card">
        <div class="connector-rank-badge">#${i + 1}</div>
        <div class="student-avatar" style="margin: 0 auto 0.8rem auto;">${c.name.charAt(0)}</div>
        <h4 style="font-size: 1.1rem; color: #fff;">${c.name}</h4>
        <p style="font-size: 0.78rem; color: var(--text-muted); margin-bottom: 0.8rem;">${c.batch}</p>

        <div style="display: flex; justify-content: space-around; font-size: 0.8rem; margin-bottom: 0.8rem;">
          <div>
            <div style="color: var(--text-sub);">Betweenness</div>
            <div style="font-family: var(--font-mono); font-weight: 700; color: var(--accent-cyan); font-size: 1rem;">
              ${c.betweenness_centrality}
            </div>
          </div>
          <div>
            <div style="color: var(--text-sub);">Degree</div>
            <div style="font-family: var(--font-mono); font-weight: 700; color: var(--accent-amber); font-size: 1rem;">
              ${c.degree_centrality}
            </div>
          </div>
        </div>

        <div style="font-size: 0.75rem; color: var(--text-muted); border-top: 1px solid rgba(255,255,255,0.05); padding-top: 0.6rem;">
          Key bridge student on critical peer communication paths.
        </div>
      </div>
    `).join('');

    // Table rows
    const tbody = document.getElementById('centrality-tbody');
    tbody.innerHTML = (data.ranked_students || []).map((s, idx) => `
      <tr class="${s.is_connector ? 'highlight-row' : ''}">
        <td style="font-family: var(--font-mono);">${idx + 1}</td>
        <td><b>${s.name}</b> <span style="font-size:0.75rem; color:var(--text-sub);">(${s.student_id})</span></td>
        <td style="font-family: var(--font-mono); color: var(--accent-cyan);">${s.betweenness_centrality}</td>
        <td style="font-family: var(--font-mono);">${s.degree_centrality}</td>
        <td>${s.is_connector ? '<span class="tag-badge" style="border-color: var(--accent-rose); color: var(--accent-rose);">Key Bridge</span>' : '<span style="color:var(--text-sub); font-size:0.8rem;">Peer Node</span>'}</td>
      </tr>
    `).join('');

    // Resilience Simulation
    const resilienceBox = document.getElementById('resilience-simulation-container');
    const simList = data.resilience_impact || [];
    resilienceBox.innerHTML = simList.map(sim => `
      <div style="padding: 0.9rem; background: rgba(30, 41, 59, 0.5); border-radius: var(--radius-sm); margin-bottom: 0.8rem;">
        <div style="font-weight: 600; color: #fff; margin-bottom: 0.3rem;">
          Simulated Removal of Connector: <span style="color: var(--accent-rose);">${sim.removed_connector.name}</span>
        </div>
        <div style="display: flex; gap: 1.5rem; font-size: 0.82rem; color: var(--text-muted);">
          <span>Connected Components: <b style="color: var(--text-main);">${sim.components_after_removal}</b> (+${sim.fragmentation_increase})</span>
          <span>Avg Path Length: <b style="color: var(--accent-amber);">${sim.avg_path_length_after}</b> (+${sim.path_length_increase_pct}%)</span>
        </div>
        <p style="font-size: 0.76rem; color: var(--text-sub); margin-top: 0.4rem;">
          Demonstrates critical network vulnerability: connector student removal significantly increases communication distances.
        </p>
      </div>
    `).join('');
  },

  updateHeaderMetrics(stats) {
    if (!stats) return;
    const sCount = document.getElementById('header-student-count');
    const subCount = document.getElementById('header-subject-count');
    const eCount = document.getElementById('header-edges-count');
    const bSkill = document.getElementById('header-batch-skill');
    if (sCount) sCount.innerText = stats.student_count;
    if (subCount) subCount.innerText = stats.subjects_count;
    if (eCount) eCount.innerText = stats.tutoring_edges_count;
    if (bSkill) bSkill.innerText = `${stats.batch_average_skill}/10`;
  },

  updateSubjectDropdowns() {
    if (!this.subjects || this.subjects.length === 0) return;

    // 1. Graph Filter
    const graphFilter = document.getElementById('graph-subject-filter');
    if (graphFilter) {
      const currVal = graphFilter.value;
      let html = '<option value="ALL">All Subjects</option>';
      this.subjects.forEach(s => {
        html += `<option value="${s.id}">${s.name} (${s.id})</option>`;
      });
      graphFilter.innerHTML = html;
      if (currVal && (currVal === 'ALL' || this.subjects.some(s => s.id === currVal))) {
        graphFilter.value = currVal;
      } else {
        graphFilter.value = 'ALL';
      }
    }

    // 2. Matching Target Subject
    const matchSelect = document.getElementById('match-subject-select');
    if (matchSelect) {
      const currVal = matchSelect.value;
      let html = '';
      this.subjects.forEach(s => {
        html += `<option value="${s.id}">${s.name} (${s.id})</option>`;
      });
      matchSelect.innerHTML = html;
      if (currVal && this.subjects.some(s => s.id === currVal)) {
        matchSelect.value = currVal;
      } else {
        matchSelect.value = this.subjects[0]?.id || '';
      }
    }
  },

  async generateCohort() {
    const sInput = document.getElementById('cohort-num-students');
    const subInput = document.getElementById('cohort-num-subjects');
    const numStudents = parseInt(sInput.value, 10) || 24;
    const numSubjects = parseInt(subInput.value, 10) || 7;

    const btn = document.getElementById('btn-generate-cohort');
    const originalText = btn.innerHTML;
    btn.innerHTML = '⏳ Generating...';
    btn.disabled = true;

    try {
      const res = await fetch('/api/generate_cohort', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          num_students: numStudents,
          num_subjects: numSubjects
        })
      });

      const data = await res.json();
      if (data.status === 'success') {
        this.students = data.students;
        this.subjects = data.subjects;

        // Synchronize inputs/sliders
        const sliderS = document.getElementById('cohort-slider-students');
        const numS = document.getElementById('cohort-num-students');
        const sliderSub = document.getElementById('cohort-slider-subjects');
        const numSub = document.getElementById('cohort-num-subjects');
        if (sliderS) sliderS.value = data.student_count;
        if (numS) numS.value = data.student_count;
        if (sliderSub) sliderSub.value = data.subject_count;
        if (numSub) numSub.value = data.subject_count;

        this.updateSubjectDropdowns();

        // Refresh Summary & Live Header Metrics
        const sumRes = await fetch('/api/summary');
        const sumData = await sumRes.json();
        if (sumData.status === 'success') {
          this.updateHeaderMetrics(sumData.data);
        }

        // Refresh current active view
        if (window.CohortBuilder) {
          window.CohortBuilder.subjects = [];
          window.CohortBuilder.students = [];
        }
        this.switchTab(this.activeTab);
        this.showToast(`✨ Generated ${data.student_count} students & ${data.subject_count} subjects!`);
      } else {
        alert('Failed to generate cohort: ' + (data.message || 'Unknown error'));
      }
    } catch (err) {
      console.error('Error generating cohort:', err);
      alert('Network error while generating cohort.');
    } finally {
      btn.innerHTML = originalText;
      btn.disabled = false;
    }
  },

  showToast(msg) {
    let toast = document.querySelector('.toast-notification');
    if (!toast) {
      toast = document.createElement('div');
      toast.className = 'toast-notification';
      document.body.appendChild(toast);
    }
    toast.innerHTML = `<span>⚡</span><span>${msg}</span>`;
    toast.style.display = 'flex';

    if (this._toastTimer) clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      toast.style.display = 'none';
    }, 3200);
  },

  async resetDataset() {
    if (!confirm('Reset student dataset back to the standard Group 14 benchmark cohort (24 students, 7 subjects)?')) return;
    try {
      const res = await fetch('/api/reset', { method: 'POST' });
      const json = await res.json();

      if (json.subjects) {
        this.subjects = json.subjects;
      }
      const sliderS = document.getElementById('cohort-slider-students');
      const numS = document.getElementById('cohort-num-students');
      const sliderSub = document.getElementById('cohort-slider-subjects');
      const numSub = document.getElementById('cohort-num-subjects');
      if (sliderS) sliderS.value = json.student_count || 24;
      if (numS) numS.value = json.student_count || 24;
      if (sliderSub) sliderSub.value = json.subject_count || 7;
      if (numSub) numSub.value = json.subject_count || 7;

      this.updateSubjectDropdowns();
      await this.loadInitialData();
      if (window.CohortBuilder) {
        window.CohortBuilder.subjects = [];
        window.CohortBuilder.students = [];
      }
      this.showToast('🔄 Dataset reset to benchmark standard (24 students, 7 subjects).');
    } catch (err) {
      console.error('Error resetting dataset:', err);
    }
  }
};

window.SkillLinkApp = SkillLinkApp;
document.addEventListener('DOMContentLoaded', () => {
  SkillLinkApp.init();
});
