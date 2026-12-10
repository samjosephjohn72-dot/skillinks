/* global vis */
/**
 * SkillLink Dynamic Graph Visualizer (Vis.js Wrapper)
 */
class GraphVisualizer {
  constructor(containerId, inspectorId) {
    this.container = document.getElementById(containerId);
    this.inspector = document.getElementById(inspectorId);
    this.network = null;
    this.physicsEnabled = true;
    this.currentData = null;
  }

  render(graphData) {
    this.currentData = graphData;
    if (!this.container) return;

    // Convert node & edge titles to rich DOM elements so Vis.js renders styled cards
    const processedNodes = (graphData.nodes || []).map(node => {
      const nodeCopy = Object.assign({}, node);
      nodeCopy.title = this.createNodeTooltip(nodeCopy);
      return nodeCopy;
    });

    const processedEdges = (graphData.edges || []).map(edge => {
      const edgeCopy = Object.assign({}, edge);
      edgeCopy.title = this.createEdgeTooltip(edgeCopy);
      return edgeCopy;
    });

    const data = {
      nodes: new vis.DataSet(processedNodes),
      edges: new vis.DataSet(processedEdges)
    };

    const options = {
      nodes: {
        shape: 'dot',
        font: {
          color: '#f8fafc',
          size: 13,
          face: 'Outfit, sans-serif'
        },
        shadow: {
          enabled: true,
          color: 'rgba(0,0,0,0.5)',
          size: 8,
          x: 2,
          y: 2
        }
      },
      edges: {
        color: {
          color: 'rgba(99, 102, 241, 0.45)',
          highlight: '#38bdf8',
          hover: '#818cf8'
        },
        smooth: {
          type: 'curvedCW',
          roundness: 0.15
        },
        arrows: {
          to: { enabled: true, scaleFactor: 0.7 }
        }
      },
      physics: {
        enabled: this.physicsEnabled,
        barnesHut: {
          gravitationalConstant: -2800,
          centralGravity: 0.2,
          springLength: 120,
          springConstant: 0.04,
          damping: 0.09
        },
        stabilization: { iterations: 120 }
      },
      interaction: {
        hover: true,
        tooltipDelay: 80,
        zoomView: true,
        dragView: true
      }
    };

    if (this.network) {
      try {
        this.network.destroy();
      } catch (e) {
        console.warn('Network cleanup warning:', e);
      }
    }

    this.network = new vis.Network(this.container, data, options);
    this.patchTooltipHandler();

    // Event listener: Node selection
    this.network.on('click', (params) => {
      if (params.nodes && params.nodes.length > 0) {
        const nodeId = params.nodes[0];
        this.inspectNode(nodeId);
      }
    });
  }

  patchTooltipHandler() {
    if (!this.network) return;

    const setupPopup = () => {
      const ih = this.network.interactionHandler;
      if (ih && ih.popup && !ih.popup._patched) {
        ih.popup._patched = true;
        const origSetText = ih.popup.setText.bind(ih.popup);
        ih.popup.setText = (content) => {
          if (content instanceof Element) {
            while (ih.popup.frame.firstChild) {
              ih.popup.frame.removeChild(ih.popup.frame.firstChild);
            }
            ih.popup.frame.appendChild(content);
          } else if (typeof content === 'string' && content.includes('<')) {
            while (ih.popup.frame.firstChild) {
              ih.popup.frame.removeChild(ih.popup.frame.firstChild);
            }
            const wrapper = document.createElement('div');
            wrapper.innerHTML = content;
            ih.popup.frame.appendChild(wrapper);
          } else {
            origSetText(content);
          }
        };
      }
    };

    setupPopup();
    this.network.on('hoverNode', () => setupPopup());
    this.network.on('hoverEdge', () => setupPopup());
  }

  createNodeTooltip(node) {
    const profile = node.student_profile || 
      (window.SkillLinkApp && window.SkillLinkApp.students 
        ? window.SkillLinkApp.students.find(s => s.id === node.id) 
        : null);

    const el = document.createElement('div');
    el.className = 'node-hover-card';

    const name = profile ? profile.name : (node.label || node.id);
    const id = profile ? profile.id : node.id;
    const batch = profile ? (profile.batch || 'S5 CSE(AI)') : 'S5 CSE(AI)';
    const rating = profile && profile.past_rating !== undefined ? Number(profile.past_rating).toFixed(1) : '4.5';

    let avgSkill = '0.0';
    if (profile) {
      if (typeof profile.average_skill === 'function') {
        avgSkill = profile.average_skill().toFixed(1);
      } else if (profile.avg_skill !== undefined) {
        avgSkill = Number(profile.avg_skill).toFixed(1);
      } else if (profile.skills) {
        const vals = Object.values(profile.skills);
        avgSkill = vals.length ? (vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(1) : '0.0';
      }
    }
    const avgSkillNum = parseFloat(avgSkill) || 0;
    const avgSkillPercent = Math.min(100, Math.max(0, avgSkillNum * 10));

    // Check active subject filter
    const activeSub = (profile && profile.active_subject) || document.getElementById('graph-subject-filter')?.value;
    let focusBanner = '';
    if (activeSub && activeSub !== 'ALL') {
      let subScore = 5.0;
      if (profile && profile.active_subject_score !== undefined && profile.active_subject_score !== null) {
        subScore = Number(profile.active_subject_score);
      } else if (profile && profile.subject_scores && profile.subject_scores[activeSub] !== undefined) {
        subScore = Number(profile.subject_scores[activeSub]);
      } else if (profile && profile.skills && profile.skills[activeSub] !== undefined) {
        subScore = Number(profile.skills[activeSub]);
      }
      const isHelper = subScore >= 7.5;
      const roleText = isHelper ? '👨‍🏫 Helper Tutor (Score ≥ 7.5)' : '🧑‍🎓 Seeker of Tutoring (Score < 7.5)';
      const roleColor = isHelper ? '#34d399' : '#f43f5e';
      const roleBg = isHelper ? 'rgba(16,185,129,0.18)' : 'rgba(244,63,94,0.18)';
      const roleBorder = isHelper ? 'rgba(16,185,129,0.4)' : 'rgba(244,63,94,0.4)';

      focusBanner = `
        <div style="background: rgba(15,23,42,0.92); border: 1px solid ${roleBorder}; border-radius: 8px; padding: 0.55rem; margin-bottom: 0.6rem;">
          <div style="font-size: 0.68rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.04em; display: flex; justify-content: space-between; align-items: center;">
            <span>🎯 Active Subject: <b style="color: #fff;">${activeSub}</b></span>
            <span style="background: ${roleBg}; color: ${roleColor}; font-weight: 700; padding: 0.12rem 0.5rem; border-radius: 999px; border: 1px solid ${roleBorder}; font-size: 0.72rem;">
              Score: ${subScore.toFixed(1)} / 10
            </span>
          </div>
          <div style="font-size: 0.76rem; font-weight: 600; color: ${roleColor}; margin-top: 0.3rem;">
            ${roleText}
          </div>
        </div>
      `;
    }

    // Strengths (scores >= 7.5)
    const skillsObj = (profile && profile.skills) || {};
    const strengths = Object.entries(skillsObj).filter(([_, v]) => Number(v) >= 7.5);
    let strengthsHtml = '';
    if (strengths.length > 0) {
      strengthsHtml = strengths.map(([s, v]) => 
        `<span class="hover-pill pill-strength">
          <span class="pill-name">${s}</span>
          <span class="pill-score">${Number(v).toFixed(1)} / 10</span>
        </span>`
      ).join('');
    } else {
      strengthsHtml = `<span class="hover-empty-pill">No helper subjects (≥ 7.5)</span>`;
    }

    // Needs (scores < 7.5)
    const needsObj = (profile && profile.needs) || {};
    const needSubjects = Object.keys(needsObj);
    let needsHtml = '';
    if (needSubjects.length > 0) {
      needsHtml = needSubjects.map(s => {
        let subScore = (skillsObj[s] !== undefined) ? Number(skillsObj[s]) : (10.0 - Number(needsObj[s]));
        return `
          <span class="hover-pill pill-need">
            <span class="pill-name">${s}</span>
            <span class="pill-score">Score: ${subScore.toFixed(1)} / 10</span>
          </span>
        `;
      }).join('');
    } else {
      needsHtml = `<span class="hover-empty-pill">No subjects needing tutoring (< 7.5)</span>`;
    }

    // Availability
    const availList = (profile && profile.availability && profile.availability.length > 0)
      ? profile.availability.slice(0, 3).map(a => `<span class="hover-avail-pill">🕒 ${a}</span>`).join('')
      : '<span class="hover-avail-pill">🕒 Flexible</span>';

    const isBridge = node.is_bridge || (profile && profile.is_bridge);
    const bridgeHtml = isBridge ? `
      <div class="hover-bridge-banner">
        <span class="bridge-bolt">⚡</span>
        <span>Key Bridge Connector</span>
      </div>
    ` : '';

    const initial = (name || 'S').charAt(0).toUpperCase();

    el.innerHTML = `
      <div class="hover-card-inner">
        <!-- Header -->
        <div class="hover-card-header">
          <div class="hover-avatar-badge">${initial}</div>
          <div class="hover-header-info">
            <div class="hover-name-line">
              <span class="hover-student-name" title="${name}">${name}</span>
              <span class="hover-id-chip">${id}</span>
            </div>
            <div class="hover-meta-line">
              <span class="hover-batch-label">${batch}</span>
              <span class="hover-rating-chip">★ ${rating}</span>
            </div>
          </div>
        </div>

        ${bridgeHtml}
        ${focusBanner}

        <!-- Skill Depth Bar -->
        <div class="hover-metric-box">
          <div class="hover-metric-header">
            <span class="hover-metric-title">Average Skill Depth</span>
            <span class="hover-metric-val"><strong>${avgSkill}</strong> / 10</span>
          </div>
          <div class="hover-bar-track">
            <div class="hover-bar-fill" style="width: ${avgSkillPercent}%;"></div>
          </div>
        </div>

        <!-- Strengths Section -->
        <div class="hover-skills-block">
          <div class="hover-section-header strength-header">
            <span class="header-icon">💪</span>
            <span class="header-text">Can Tutor (Score &ge; 7.5)</span>
          </div>
          <div class="hover-pill-wrap">
            ${strengthsHtml}
          </div>
        </div>

        <!-- Needs Section -->
        <div class="hover-skills-block">
          <div class="hover-section-header need-header">
            <span class="header-icon">🎯</span>
            <span class="header-text">Seeking Help (Score &lt; 7.5)</span>
          </div>
          <div class="hover-pill-wrap">
            ${needsHtml}
          </div>
        </div>

        <!-- Availability & Hint Footer -->
        <div class="hover-card-footer">
          <div class="hover-avail-list">
            ${availList}
          </div>
          <div class="hover-footer-hint">
            <span class="hint-icon">👆</span>
            <span>Click node for full profile</span>
          </div>
        </div>
      </div>
    `;

    return el;
  }

  createEdgeTooltip(edge) {
    const el = document.createElement('div');
    el.className = 'edge-hover-card';

    // If edge.title contains formatted HTML from backend, use it directly
    if (typeof edge.title === 'string' && edge.title.includes('<')) {
      el.innerHTML = edge.title;
      return el;
    }

    let subject = edge.label || '';
    let weight = (edge.value ? (edge.value / 5).toFixed(2) : '0.50');

    if (typeof edge.title === 'string') {
      if (edge.title.includes('Subject:')) {
        const match = edge.title.match(/Subject:\s*([^|<]+)/);
        if (match) subject = match[1].trim();
      }
      if (edge.title.includes('Weight:')) {
        const match = edge.title.match(/Weight:\s*([0-9.]+)/);
        if (match) weight = parseFloat(match[1]).toFixed(2);
      }
    }

    el.innerHTML = `
      <div class="edge-hover-inner">
        <div class="edge-hover-header">
          <span class="edge-title">🤝 Tutoring Affinity</span>
          <span class="edge-weight-badge">${weight}</span>
        </div>
        ${subject ? `
          <div class="edge-hover-detail">
            <span class="edge-detail-label">Subject:</span>
            <span class="edge-subject-pill">${subject}</span>
          </div>` : ''}
      </div>
    `;
    return el;
  }

  inspectNode(nodeId) {
    if (!window.SkillLinkApp || !window.SkillLinkApp.students) return;
    const student = window.SkillLinkApp.students.find(s => s.id === nodeId);
    if (!student) return;

    const inspectorContent = document.getElementById('inspector-content');
    if (!inspectorContent) return;
    const badge = document.getElementById('inspector-badge');
    if (badge) badge.innerText = student.id;

    const activeSub = document.getElementById('graph-subject-filter')?.value;

    let strengthsHtml = '';
    for (const [subj, val] of Object.entries(student.skills || {})) {
      if (val >= 7.5) {
        const isCurrent = (activeSub && activeSub === subj);
        strengthsHtml += `<span class="skill-tag-pill helper" style="${isCurrent ? 'border: 2px solid #34d399; font-weight:700;' : ''}">💪 ${subj}: Score ${val}/10 (Helper &ge; 7.5)</span>`;
      }
    }
    if (!strengthsHtml) strengthsHtml = '<span style="color:var(--text-sub); font-size:0.8rem;">None (No subject score &ge; 7.5)</span>';

    let needsHtml = '';
    for (const [subj, needVal] of Object.entries(student.needs || {})) {
      const score = (student.skills && student.skills[subj] !== undefined) ? student.skills[subj] : (10.0 - needVal);
      if (score < 7.5) {
        const isCurrent = (activeSub && activeSub === subj);
        needsHtml += `<span class="skill-tag-pill learner" style="${isCurrent ? 'border: 2px solid #f43f5e; font-weight:700;' : ''}">🆘 ${subj}: Score ${Number(score).toFixed(1)}/10 (Seeker &lt; 7.5)</span>`;
      }
    }
    if (!needsHtml) needsHtml = '<span style="color:var(--text-sub); font-size:0.8rem;">None (No subject score &lt; 7.5)</span>';

    let availHtml = (student.availability || []).map(a => `<span class="skill-tag-pill neutral">🕒 ${a}</span>`).join('');

    inspectorContent.innerHTML = `
      <div class="student-avatar-header">
        <div class="student-avatar">${student.name.charAt(0)}</div>
        <div>
          <h3 style="font-size: 1.1rem; color: #fff;">${student.name}</h3>
          <p style="font-size: 0.78rem; color: var(--text-muted);">${student.batch} • Rating: ${student.past_rating} ★</p>
        </div>
      </div>

      <div style="margin-bottom: 1rem; padding: 0.7rem; background: rgba(255,255,255,0.03); border-radius: var(--radius-sm);">
        <div style="display: flex; justify-content: space-between; font-size: 0.8rem; margin-bottom: 0.25rem;">
          <span style="color: var(--text-muted);">Average Skill Depth:</span>
          <span style="color: var(--accent-cyan); font-weight: 600;">${student.average_skill}/10</span>
        </div>
        <div class="progress-track">
          <div class="progress-fill" style="width: ${student.average_skill * 10}%;"></div>
        </div>
      </div>

      <div style="margin-bottom: 0.9rem;">
        <h4 style="font-size: 0.82rem; color: var(--text-muted); text-transform: uppercase; margin-bottom: 0.3rem;">
          Can Tutor (Strengths):
        </h4>
        <div>${strengthsHtml}</div>
      </div>

      <div style="margin-bottom: 0.9rem;">
        <h4 style="font-size: 0.82rem; color: var(--text-muted); text-transform: uppercase; margin-bottom: 0.3rem;">
          Seeking Help (Needs):
        </h4>
        <div>${needsHtml}</div>
      </div>

      <div style="margin-bottom: 0.9rem;">
        <h4 style="font-size: 0.82rem; color: var(--text-muted); text-transform: uppercase; margin-bottom: 0.3rem;">
          Availability Schedule:
        </h4>
        <div style="display: flex; flex-wrap: wrap;">${availHtml || 'Flexible'}</div>
      </div>

      ${student.indirect_signals && student.indirect_signals.past_projects ? `
      <div style="margin-top: 0.8rem; padding-top: 0.8rem; border-top: 1px solid rgba(255,255,255,0.05);">
        <h4 style="font-size: 0.78rem; color: var(--text-sub); text-transform: uppercase; margin-bottom: 0.3rem;">
          Inferred Signals:
        </h4>
        <p style="font-size: 0.78rem; color: var(--text-muted);">
          Projects: ${student.indirect_signals.past_projects.join(', ') || 'N/A'}
        </p>
      </div>` : ''}
    `;
  }

  togglePhysics() {
    this.physicsEnabled = !this.physicsEnabled;
    if (this.network) {
      this.network.setOptions({ physics: { enabled: this.physicsEnabled } });
    }
    return this.physicsEnabled;
  }

  fit() {
    if (this.network) {
      this.network.fit({ animation: { duration: 500, easingFunction: 'easeInOutQuad' } });
    }
  }
}

window.GraphVisualizer = GraphVisualizer;
