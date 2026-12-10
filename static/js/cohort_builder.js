/**
 * SkillLink Cohort & Subject Studio
 * Interactive controller for custom manual & random generation of subjects and students.
 */
const CohortBuilder = {
  isOpen: false,
  currentStep: 1,
  subjects: [],
  students: [],
  allTimeSlots: [
    "Mon_Eve", "Tue_Eve", "Wed_Eve", "Thu_Eve", "Fri_Eve",
    "Sat_Morn", "Sat_Eve", "Sun_Morn", "Sun_Eve"
  ],
  commonCategories: [
    "Core CS", "Artificial Intelligence", "Systems",
    "Mathematics", "Applied CS", "Security", "Hardware"
  ],
  searchQuery: "",

  init() {
    this.bindEvents();
  },

  bindEvents() {
    // Open modal button in cohort generator bar
    const btnOpen = document.getElementById('btn-open-cohort-builder');
    if (btnOpen) {
      btnOpen.addEventListener('click', () => this.open());
    }

    // Close buttons
    const btnClose = document.getElementById('btn-close-cohort-modal');
    if (btnClose) {
      btnClose.addEventListener('click', () => this.close());
    }
    const btnCancel = document.getElementById('btn-wizard-cancel');
    if (btnCancel) {
      btnCancel.addEventListener('click', () => this.close());
    }

    // Modal backdrop click to close
    const modal = document.getElementById('cohort-builder-modal');
    if (modal) {
      modal.addEventListener('click', (e) => {
        if (e.target === modal) this.close();
      });
    }

    // Stepper navigation buttons
    const navSubjects = document.getElementById('step-nav-subjects');
    const navStudents = document.getElementById('step-nav-students');
    const navReview = document.getElementById('step-nav-review');
    if (navSubjects) navSubjects.addEventListener('click', () => this.goToStep(1));
    if (navStudents) navStudents.addEventListener('click', () => {
      if (this.validateSubjects()) this.goToStep(2);
    });
    if (navReview) navReview.addEventListener('click', () => {
      if (this.validateSubjects() && this.validateStudents()) this.goToStep(3);
    });

    // Wizard Next & Prev buttons
    const btnNext = document.getElementById('btn-wizard-next');
    if (btnNext) {
      btnNext.addEventListener('click', () => {
        if (this.currentStep === 1) {
          if (this.validateSubjects()) this.goToStep(2);
        } else if (this.currentStep === 2) {
          if (this.validateStudents()) this.goToStep(3);
        }
      });
    }

    const btnPrev = document.getElementById('btn-wizard-prev');
    if (btnPrev) {
      btnPrev.addEventListener('click', () => {
        if (this.currentStep > 1) this.goToStep(this.currentStep - 1);
      });
    }

    // Wizard Apply button
    const btnApply = document.getElementById('btn-wizard-apply');
    if (btnApply) {
      btnApply.addEventListener('click', () => this.applyCohort());
    }

    // Step 1: Subjects actions
    const btnAddSub = document.getElementById('btn-wizard-add-subject');
    if (btnAddSub) {
      btnAddSub.addEventListener('click', () => this.addSubject());
    }
    const btnRandAllSubs = document.getElementById('btn-wizard-randomize-all-subjects');
    if (btnRandAllSubs) {
      btnRandAllSubs.addEventListener('click', () => this.randomizeAllSubjects());
    }

    // Step 2: Students actions
    const btnAddStu = document.getElementById('btn-wizard-add-student');
    if (btnAddStu) {
      btnAddStu.addEventListener('click', () => this.addStudent());
    }
    const btnRandAllStus = document.getElementById('btn-wizard-randomize-all-students');
    if (btnRandAllStus) {
      btnRandAllStus.addEventListener('click', () => this.randomizeAllStudents());
    }

    // Search filter
    const searchInput = document.getElementById('wizard-student-search');
    if (searchInput) {
      searchInput.addEventListener('input', (e) => {
        this.searchQuery = e.target.value.toLowerCase().trim();
        this.renderStudents();
      });
    }
  },

  async open() {
    const modal = document.getElementById('cohort-builder-modal');
    if (!modal) return;

    modal.style.display = 'flex';
    this.isOpen = true;

    // Read requested student and subject counts from generator bar
    const sInput = document.getElementById('cohort-num-students');
    const subInput = document.getElementById('cohort-num-subjects');
    const targetStudentCount = Math.max(4, Math.min(parseInt(sInput?.value, 10) || 24, 60));
    const targetSubjectCount = Math.max(2, Math.min(parseInt(subInput?.value, 10) || 7, 15));

    // If draft subjects or count don't match, initialize draft
    if (this.subjects.length === 0 || this.subjects.length !== targetSubjectCount || this.students.length !== targetStudentCount) {
      await this.initializeDraft(targetSubjectCount, targetStudentCount);
    }

    this.goToStep(1);
  },

  close() {
    const modal = document.getElementById('cohort-builder-modal');
    if (modal) modal.style.display = 'none';
    this.isOpen = false;
  },

  async initializeDraft(numSubjects, numStudents) {
    try {
      // 1. Fetch preview subjects
      const subRes = await fetch(`/api/cohort/preview_random_subjects?count=${numSubjects}`);
      const subData = await subRes.json();
      if (subData.status === 'success') {
        this.subjects = subData.subjects;
      }

      // 2. Fetch preview students matching these subjects
      const stuRes = await fetch('/api/cohort/preview_random_students', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          count: numStudents,
          subjects: this.subjects
        })
      });
      const stuData = await stuRes.json();
      if (stuData.status === 'success') {
        this.students = stuData.students;
      }
    } catch (err) {
      console.error('Error initializing draft cohort:', err);
    }
  },

  goToStep(stepNumber) {
    this.currentStep = stepNumber;

    // Update Step panels
    document.querySelectorAll('.wizard-step-panel').forEach(p => p.classList.remove('active'));
    const targetPanel = document.getElementById(`wizard-step-${stepNumber}`);
    if (targetPanel) targetPanel.classList.add('active');

    // Update Stepper buttons
    const navSubs = document.getElementById('step-nav-subjects');
    const navStus = document.getElementById('step-nav-students');
    const navRev = document.getElementById('step-nav-review');

    [navSubs, navStus, navRev].forEach((btn, idx) => {
      if (!btn) return;
      btn.classList.remove('active', 'completed');
      if (idx + 1 === stepNumber) {
        btn.classList.add('active');
      } else if (idx + 1 < stepNumber) {
        btn.classList.add('completed');
      }
    });

    // Update Footer buttons
    const btnPrev = document.getElementById('btn-wizard-prev');
    const btnNext = document.getElementById('btn-wizard-next');
    const btnApply = document.getElementById('btn-wizard-apply');

    if (btnPrev) btnPrev.style.display = stepNumber > 1 ? 'inline-block' : 'none';

    if (stepNumber === 1) {
      if (btnNext) {
        btnNext.style.display = 'inline-block';
        btnNext.innerHTML = 'Next: Students Profiles ➡️';
      }
      if (btnApply) btnApply.style.display = 'none';
      this.renderSubjects();
    } else if (stepNumber === 2) {
      if (btnNext) {
        btnNext.style.display = 'inline-block';
        btnNext.innerHTML = 'Next: Review & Launch ➡️';
      }
      if (btnApply) btnApply.style.display = 'none';
      this.syncStudentsWithSubjects();
      this.renderStudents();
    } else if (stepNumber === 3) {
      if (btnNext) btnNext.style.display = 'none';
      if (btnApply) btnApply.style.display = 'inline-block';
      this.renderReview();
    }

    this.updateBadges();
  },

  updateBadges() {
    const subBadge = document.getElementById('badge-subjects-count');
    const stuBadge = document.getElementById('badge-students-count');
    if (subBadge) subBadge.innerText = `${this.subjects.length} Subjects`;
    if (stuBadge) stuBadge.innerText = `${this.students.length} Students`;
  },

  /* ==========================================================================
     Step 1: Subjects Methods
     ========================================================================== */
  renderSubjects() {
    const container = document.getElementById('subjects-editor-list');
    if (!container) return;

    container.innerHTML = this.subjects.map((sub, idx) => `
      <div class="subject-edit-card" data-idx="${idx}">
        <div class="subject-card-header">
          <div style="display: flex; align-items: center; gap: 0.5rem;">
            <span class="subject-idx-badge">#${idx + 1}</span>
            <span style="font-family: var(--font-mono); font-weight: 700; color: var(--accent-cyan); font-size: 0.88rem;">${this.escapeHtml(sub.id)}</span>
          </div>
          <div class="subject-card-actions">
            <button type="button" class="btn-icon-action" onclick="CohortBuilder.randomizeSubject(${idx})" title="Generate random details for this subject">
              🎲 Randomize
            </button>
            <button type="button" class="btn-icon-action danger" onclick="CohortBuilder.deleteSubject(${idx})" title="Remove this subject">
              🗑️
            </button>
          </div>
        </div>

        <div class="subject-form-grid">
          <div class="field-group">
            <label class="field-label">Subject Code / ID:</label>
            <input type="text" class="text-input-sm code-input" value="${this.escapeHtml(sub.id)}"
              maxlength="8" onchange="CohortBuilder.onSubjectFieldChange(${idx}, 'id', this.value)">
          </div>

          <div class="field-group">
            <label class="field-label">Category / Domain:</label>
            <input type="text" class="text-input-sm" list="categories-list" value="${this.escapeHtml(sub.category || 'Core CS')}"
              onchange="CohortBuilder.onSubjectFieldChange(${idx}, 'category', this.value)">
          </div>

          <div class="field-group full-width">
            <label class="field-label">Subject Full Name:</label>
            <input type="text" class="text-input-sm" value="${this.escapeHtml(sub.name || '')}"
              placeholder="e.g. Operating Systems" onchange="CohortBuilder.onSubjectFieldChange(${idx}, 'name', this.value)">
          </div>

          <div class="field-group full-width">
            <label class="field-label">Description / Topics:</label>
            <input type="text" class="text-input-sm" value="${this.escapeHtml(sub.description || '')}"
              placeholder="Core syllabus topics..." onchange="CohortBuilder.onSubjectFieldChange(${idx}, 'description', this.value)">
          </div>
        </div>
      </div>
    `).join('');

    this.updateBadges();
  },

  onSubjectFieldChange(idx, field, value) {
    if (!this.subjects[idx]) return;
    if (field === 'id') {
      const oldId = this.subjects[idx].id;
      const newId = value.trim().toUpperCase() || `SUB_${idx + 1}`;
      this.subjects[idx].id = newId;

      // Update student skills/needs mappings from oldId to newId
      this.students.forEach(stu => {
        if (stu.skills && stu.skills[oldId] !== undefined) {
          stu.skills[newId] = stu.skills[oldId];
          delete stu.skills[oldId];
        }
        if (stu.needs && stu.needs[oldId] !== undefined) {
          stu.needs[newId] = stu.needs[oldId];
          delete stu.needs[oldId];
        }
      });
    } else {
      this.subjects[idx][field] = value.trim();
    }
  },

  async randomizeSubject(idx) {
    try {
      const existingIds = this.subjects.map((s, i) => i !== idx ? s.id : null).filter(Boolean);
      const res = await fetch('/api/random_subject');
      const data = await res.json();
      if (data.status === 'success' && data.data) {
        const oldId = this.subjects[idx].id;
        const newSub = data.data;

        // Ensure unique ID
        if (existingIds.includes(newSub.id)) {
          newSub.id = `${newSub.id}_${idx + 1}`;
        }

        this.subjects[idx] = newSub;

        // Re-map student ratings
        this.students.forEach(stu => {
          if (stu.skills && stu.skills[oldId] !== undefined) {
            stu.skills[newSub.id] = stu.skills[oldId];
            delete stu.skills[oldId];
          }
          if (stu.needs && stu.needs[oldId] !== undefined) {
            stu.needs[newSub.id] = stu.needs[oldId];
            delete stu.needs[oldId];
          }
        });

        this.renderSubjects();
      }
    } catch (err) {
      console.error('Error randomizing subject:', err);
    }
  },

  async randomizeAllSubjects() {
    const btn = document.getElementById('btn-wizard-randomize-all-subjects');
    const origText = btn.innerText;
    btn.innerText = '⏳ Randomizing...';
    btn.disabled = true;

    try {
      const res = await fetch(`/api/cohort/preview_random_subjects?count=${this.subjects.length}`);
      const data = await res.json();
      if (data.status === 'success') {
        this.subjects = data.subjects;
        this.syncStudentsWithSubjects();
        this.renderSubjects();
      }
    } catch (err) {
      console.error('Error randomizing all subjects:', err);
    } finally {
      btn.innerText = origText;
      btn.disabled = false;
    }
  },

  addSubject() {
    const nextIdx = this.subjects.length + 1;
    this.subjects.push({
      id: `SUB_${nextIdx}`,
      name: `New Subject ${nextIdx}`,
      category: "Computer Science",
      icon: "book",
      description: "Custom subject profile"
    });
    this.syncStudentsWithSubjects();
    this.renderSubjects();
  },

  deleteSubject(idx) {
    if (this.subjects.length <= 2) {
      alert("A minimum of 2 subjects is required for the peer network.");
      return;
    }
    const removedId = this.subjects[idx].id;
    this.subjects.splice(idx, 1);

    // Clean up student skills/needs
    this.students.forEach(s => {
      if (s.skills) delete s.skills[removedId];
      if (s.needs) delete s.needs[removedId];
    });

    this.renderSubjects();
  },

  validateSubjects() {
    if (this.subjects.length < 2) {
      alert("Please configure at least 2 subjects.");
      return false;
    }

    const seen = new Set();
    for (let i = 0; i < this.subjects.length; i++) {
      const s = this.subjects[i];
      const id = (s.id || '').trim().toUpperCase();
      const name = (s.name || '').trim();

      if (!id) {
        alert(`Subject #${i + 1} has an empty subject code.`);
        return false;
      }
      if (!name) {
        alert(`Subject #${i + 1} (${id}) has an empty full name.`);
        return false;
      }
      if (seen.has(id)) {
        alert(`Duplicate subject code "${id}" found. Each subject must have a unique code.`);
        return false;
      }
      seen.add(id);
      s.id = id;
      s.name = name;
    }
    return true;
  },

  syncStudentsWithSubjects() {
    const activeSubIds = this.subjects.map(s => s.id);
    this.students.forEach(stu => {
      stu.skills = stu.skills || {};
      stu.needs = stu.needs || {};

      // Remove orphaned subject ratings
      Object.keys(stu.skills).forEach(sid => {
        if (!activeSubIds.includes(sid)) delete stu.skills[sid];
      });
      Object.keys(stu.needs).forEach(sid => {
        if (!activeSubIds.includes(sid)) delete stu.needs[sid];
      });

      // Populate missing subject ratings with default neutral values
      activeSubIds.forEach(sid => {
        if (stu.skills[sid] === undefined && stu.needs[sid] === undefined) {
          stu.skills[sid] = 5.5;
          stu.needs[sid] = 0.0;
        }
      });
      if (!stu.courses || !Array.isArray(stu.courses) || stu.courses.length === 0) {
        const ratedSubs = activeSubIds.filter(sid => (stu.skills && stu.skills[sid] > 0) || (stu.needs && stu.needs[sid] > 0));
        stu.courses = ratedSubs.length > 0 ? ratedSubs : [...activeSubIds];
      } else {
        stu.courses = stu.courses.filter(sid => activeSubIds.includes(sid));
        if (stu.courses.length === 0) stu.courses = [...activeSubIds];
      }
    });
  },

  /* ==========================================================================
     Step 2: Students Methods
     ========================================================================== */
  renderStudents() {
    const container = document.getElementById('students-editor-list');
    if (!container) return;

    let filtered = this.students;
    if (this.searchQuery) {
      filtered = this.students.filter(s =>
        (s.name || '').toLowerCase().includes(this.searchQuery) ||
        (s.id || '').toLowerCase().includes(this.searchQuery) ||
        (s.batch || '').toLowerCase().includes(this.searchQuery)
      );
    }

    // Compute live mini-stats
    let helperCount = 0;
    let learnerCount = 0;
    this.students.forEach(s => {
      this.subjects.forEach(sub => {
        const sc = parseFloat(s.skills?.[sub.id] !== undefined ? s.skills[sub.id] : (s.needs?.[sub.id] ? (10 - s.needs[sub.id]) : 5.0));
        if (sc >= 7.5) helperCount++;
        else learnerCount++;
      });
    });

    const statTot = document.getElementById('wizard-student-stat-total');
    const statHelp = document.getElementById('wizard-student-stat-helpers');
    const statLearn = document.getElementById('wizard-student-stat-learners');
    if (statTot) statTot.innerText = this.students.length;
    if (statHelp) statHelp.innerText = `${helperCount} Helpers (>7.5)`;
    if (statLearn) statLearn.innerText = `${learnerCount} Needers (<7.5)`;

    if (filtered.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; padding: 3rem; color: var(--text-sub);">
          <p>No students match query "<b>${this.escapeHtml(this.searchQuery)}</b>".</p>
        </div>`;
      return;
    }

    container.innerHTML = filtered.map((stu) => {
      const realIdx = this.students.indexOf(stu);
      const initials = (stu.name || 'S').split(' ').map(n => n.charAt(0)).slice(0, 2).join('');
      const avail = stu.availability || [];

      return `
        <div class="student-edit-card" data-idx="${realIdx}">
          <!-- Top Row: Avatar, ID, Name, Batch, Rating, Actions -->
          <div class="student-card-top">
            <div class="student-avatar-badge">${initials}</div>

            <div class="student-id-field">
              <label class="field-label">ID:</label>
              <input type="text" class="text-input-sm code-input" value="${this.escapeHtml(stu.id)}"
                onchange="CohortBuilder.onStudentFieldChange(${realIdx}, 'id', this.value)">
            </div>

            <div class="student-name-field">
              <label class="field-label">Student Full Name:</label>
              <input type="text" class="text-input-sm" value="${this.escapeHtml(stu.name)}"
                placeholder="Full Name" onchange="CohortBuilder.onStudentFieldChange(${realIdx}, 'name', this.value)">
            </div>

            <div class="student-batch-field">
              <label class="field-label">Batch:</label>
              <input type="text" class="text-input-sm" value="${this.escapeHtml(stu.batch || 'S5 CSE(AI)')}"
                onchange="CohortBuilder.onStudentFieldChange(${realIdx}, 'batch', this.value)">
            </div>

            <div class="student-rating-box">
              <span style="font-size: 0.72rem; color: var(--text-sub);">Peer Rating:</span>
              <input type="number" min="1.0" max="5.0" step="0.1" class="text-input-sm" style="width: 52px; text-align: center;"
                value="${stu.past_rating || 4.5}" onchange="CohortBuilder.onStudentFieldChange(${realIdx}, 'past_rating', this.value)">
              <span style="font-size: 0.72rem; color: var(--accent-amber);">★</span>
            </div>

            <div style="display: flex; gap: 0.35rem; margin-left: auto;">
              <button type="button" class="btn-icon-action" onclick="CohortBuilder.randomizeStudent(${realIdx})" title="Randomly regenerate this student's profile & roles">
                🎲 Randomize
              </button>
              <button type="button" class="btn-icon-action danger" onclick="CohortBuilder.deleteStudent(${realIdx})" title="Remove student">
                🗑️
              </button>
            </div>
          </div>

          <!-- Mid Row: Free Time Slots Chips -->
          <div class="student-card-mid">
            <span class="slots-label">Availability Time Slots (Click to toggle):</span>
            <div class="slots-chips-group">
              ${this.allTimeSlots.map(slot => `
                <div class="slot-chip ${avail.includes(slot) ? 'active' : ''}"
                  onclick="CohortBuilder.toggleAvailability(${realIdx}, '${slot}')">
                  ${slot.replace('_', ' ')}
                </div>
              `).join('')}
            </div>
          </div>

          <!-- Bottom Row: Per-Subject Strengths (Helper) and Needs (Learner) -->
          <div class="student-card-bottom">
            <div class="roles-matrix-title">Per-Subject Scores & Peer Tutoring Roles (&gt; 7.5 Helper, &lt; 7.5 Needer):</div>
            <div class="subject-roles-grid">
              ${this.subjects.map(sub => {
                const sid = sub.id;
                const skill = parseFloat(stu.skills?.[sid] !== undefined ? stu.skills[sid] : (stu.needs?.[sid] ? (10 - stu.needs[sid]) : 5.0));
                const isHelper = skill >= 7.5;
                const isNeeder = skill < 7.5;

                let roleBadge = '<span class="role-badge-status learner">🆘 Needer (&lt; 7.5)</span>';
                if (isHelper) roleBadge = '<span class="role-badge-status helper">💪 Helper (&gt; 7.5)</span>';

                return `
                  <div class="subject-role-item">
                    <div class="role-item-header">
                      <div>
                        <span class="role-sub-code">${sid}</span>
                        <span style="font-size: 0.72rem; color: var(--text-muted); margin-left: 0.3rem;">${this.escapeHtml(sub.name)}</span>
                      </div>
                      ${roleBadge}
                    </div>

                    <!-- Quick Role Toggle Buttons -->
                    <div class="role-toggle-group">
                      <button type="button" class="role-toggle-btn ${isHelper ? 'active helper' : ''}"
                        onclick="CohortBuilder.setSubjectRole(${realIdx}, '${sid}', 'helper')" title="Set as Helper (Score 8.5 > 7.5)">
                        💪 Helper (&gt;7.5)
                      </button>
                      <button type="button" class="role-toggle-btn ${isNeeder ? 'active learner' : ''}"
                        onclick="CohortBuilder.setSubjectRole(${realIdx}, '${sid}', 'learner')" title="Set as Needer (Score 5.0 < 7.5)">
                        🆘 Needer (&lt;7.5)
                      </button>
                    </div>

                    <!-- Fine-tuning Slider for Skill Level -->
                    <div class="role-slider-fine">
                      <span>Subject Score:</span>
                      <input type="range" min="1.0" max="10.0" step="0.5" value="${skill}"
                        oninput="CohortBuilder.onSkillSliderChange(${realIdx}, '${sid}', this.value)">
                      <b style="font-family: var(--font-mono); color: ${isHelper ? 'var(--accent-emerald)' : 'var(--accent-rose)'}; width: 28px; text-align: right;">${skill.toFixed(1)}</b>
                    </div>
                  </div>
                `;
              }).join('')}
            </div>
          </div>
        </div>
      `;
    }).join('');

    this.updateBadges();
  },

  onStudentFieldChange(idx, field, value) {
    if (!this.students[idx]) return;
    if (field === 'past_rating') {
      this.students[idx].past_rating = Math.max(1.0, Math.min(5.0, parseFloat(value) || 4.5));
    } else {
      this.students[idx][field] = value.trim();
    }
  },

  toggleAvailability(idx, slot) {
    if (!this.students[idx]) return;
    this.students[idx].availability = this.students[idx].availability || [];
    const pos = this.students[idx].availability.indexOf(slot);
    if (pos >= 0) {
      this.students[idx].availability.splice(pos, 1);
    } else {
      this.students[idx].availability.push(slot);
    }
    this.renderStudents();
  },

  setSubjectRole(idx, subId, role) {
    if (!this.students[idx]) return;
    this.students[idx].skills = this.students[idx].skills || {};
    this.students[idx].needs = this.students[idx].needs || {};

    if (role === 'helper') {
      this.students[idx].skills[subId] = 8.5; // > 7.5
      this.students[idx].needs[subId] = 0.0;
    } else {
      this.students[idx].skills[subId] = 5.0; // < 7.5
      this.students[idx].needs[subId] = 8.0;
    }
    this.renderStudents();
  },

  onSkillSliderChange(idx, subId, val) {
    if (!this.students[idx]) return;
    const num = parseFloat(val);
    this.students[idx].skills[subId] = num;
    if (num >= 7.5) {
      this.students[idx].needs[subId] = 0.0;
    } else {
      this.students[idx].needs[subId] = Math.max(6.0, 10.0 - num);
    }
    this.renderStudents();
  },

  async randomizeStudent(idx) {
    if (!this.students[idx]) return;
    try {
      const res = await fetch('/api/cohort/random_single_student', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          subjects: this.subjects,
          student_id: this.students[idx].id,
          existing_names: this.students.map((s, i) => i !== idx ? s.name : null).filter(Boolean)
        })
      });
      const data = await res.json();
      if (data.status === 'success' && data.student) {
        this.students[idx] = data.student;
        this.renderStudents();
      }
    } catch (err) {
      console.error('Error randomizing student:', err);
    }
  },

  async randomizeAllStudents() {
    const btn = document.getElementById('btn-wizard-randomize-all-students');
    const origText = btn.innerText;
    btn.innerText = '⏳ Randomizing...';
    btn.disabled = true;

    try {
      const res = await fetch('/api/cohort/preview_random_students', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          count: this.students.length,
          subjects: this.subjects
        })
      });
      const data = await res.json();
      if (data.status === 'success') {
        this.students = data.students;
        this.renderStudents();
      }
    } catch (err) {
      console.error('Error randomizing all students:', err);
    } finally {
      btn.innerText = origText;
      btn.disabled = false;
    }
  },

  async addStudent() {
    const nextId = `S${101 + this.students.length}`;
    try {
      const res = await fetch('/api/cohort/random_single_student', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          subjects: this.subjects,
          student_id: nextId,
          existing_names: this.students.map(s => s.name)
        })
      });
      const data = await res.json();
      if (data.status === 'success' && data.student) {
        this.students.push(data.student);
        this.renderStudents();
      }
    } catch (err) {
      console.error('Error adding student:', err);
    }
  },

  deleteStudent(idx) {
    if (this.students.length <= 4) {
      alert("A minimum of 4 students is required for graph matching and community detection.");
      return;
    }
    this.students.splice(idx, 1);
    this.renderStudents();
  },

  validateStudents() {
    if (this.students.length < 4) {
      alert("Please configure at least 4 students.");
      return false;
    }

    const seenIds = new Set();
    for (let i = 0; i < this.students.length; i++) {
      const s = this.students[i];
      const id = (s.id || '').trim().toUpperCase();
      const name = (s.name || '').trim();

      if (!id) {
        alert(`Student #${i + 1} has an empty ID.`);
        return false;
      }
      if (!name) {
        alert(`Student #${i + 1} (${id}) has an empty name.`);
        return false;
      }
      if (seenIds.has(id)) {
        alert(`Duplicate student ID "${id}" found. Each student must have a unique ID.`);
        return false;
      }
      seenIds.add(id);
      s.id = id;
      s.name = name;
    }
    return true;
  },

  /* ==========================================================================
     Step 3: Review Methods
     ========================================================================== */
  renderReview() {
    document.getElementById('review-stat-subjects-count').innerText = this.subjects.length;
    document.getElementById('review-stat-students-count').innerText = this.students.length;

    let totalHelpers = 0;
    let totalLearners = 0;

    // Per subject statistics based on 7.5 score threshold
    const subjectStats = this.subjects.map(sub => {
      let helpers = 0;
      let learners = 0;
      this.students.forEach(s => {
        const sc = parseFloat(s.skills?.[sub.id] !== undefined ? s.skills[sub.id] : (s.needs?.[sub.id] ? (10 - s.needs[sub.id]) : 5.0));
        if (sc >= 7.5) helpers++;
        else learners++;
      });
      totalHelpers += helpers;
      totalLearners += learners;

      let statusTag = '<span class="coverage-status-tag balanced">Balanced Tutoring</span>';
      if (helpers === 0 && learners > 0) {
        statusTag = '<span class="coverage-status-tag deficit">⚠️ High Demand (0 Helpers)</span>';
      } else if (helpers > 0 && learners === 0) {
        statusTag = '<span class="coverage-status-tag surplus">ℹ️ Helper Surplus (0 Learners)</span>';
      } else if (helpers === 0 && learners === 0) {
        statusTag = '<span class="coverage-status-tag surplus">Neutral / Inactive</span>';
      }

      return {
        id: sub.id,
        name: sub.name,
        category: sub.category,
        helpers,
        learners,
        statusTag
      };
    });

    document.getElementById('review-stat-strengths-count').innerText = totalHelpers;
    document.getElementById('review-stat-needs-count').innerText = totalLearners;

    const tbody = document.getElementById('review-coverage-tbody');
    if (tbody) {
      tbody.innerHTML = subjectStats.map(s => `
        <tr>
          <td><b>${this.escapeHtml(s.name)}</b> <span style="font-family: var(--font-mono); font-size: 0.75rem; color: var(--accent-cyan);">(${s.id})</span></td>
          <td style="color: var(--text-muted);">${this.escapeHtml(s.category)}</td>
          <td style="font-family: var(--font-mono); font-weight: 700; color: var(--accent-emerald);">${s.helpers} Helpers (&gt;7.5)</td>
          <td style="font-family: var(--font-mono); font-weight: 700; color: var(--accent-rose);">${s.learners} Needers (&lt;7.5)</td>
          <td>${s.statusTag}</td>
        </tr>
      `).join('');
    }
  },

  async applyCohort() {
    const btn = document.getElementById('btn-wizard-apply');
    const origText = btn.innerHTML;
    btn.innerHTML = '⏳ Building Network...';
    btn.disabled = true;

    try {
      const res = await fetch('/api/cohort/custom', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          subjects: this.subjects,
          students: this.students
        })
      });

      const data = await res.json();
      if (data.status === 'success') {
        // Synchronize main application state
        if (window.SkillLinkApp) {
          window.SkillLinkApp.students = data.students;
          window.SkillLinkApp.subjects = data.subjects;

          // Update generator bar sliders & inputs
          const sInput = document.getElementById('cohort-num-students');
          const subInput = document.getElementById('cohort-num-subjects');
          const sSlider = document.getElementById('cohort-slider-students');
          const subSlider = document.getElementById('cohort-slider-subjects');
          if (sInput) sInput.value = data.student_count;
          if (subInput) subInput.value = data.subject_count;
          if (sSlider) sSlider.value = data.student_count;
          if (subSlider) subSlider.value = data.subject_count;

          window.SkillLinkApp.updateSubjectDropdowns();

          // Refresh live summary metrics & graph
          const sumRes = await fetch('/api/summary');
          const sumData = await sumRes.json();
          if (sumData.status === 'success') {
            window.SkillLinkApp.updateHeaderMetrics(sumData.data);
          }

          window.SkillLinkApp.switchTab(window.SkillLinkApp.activeTab);
          window.SkillLinkApp.showToast(`✨ Network successfully launched with ${data.student_count} students & ${data.subject_count} subjects!`);
        }

        this.close();
      } else {
        alert('Failed to configure cohort: ' + (data.message || 'Unknown error'));
      }
    } catch (err) {
      console.error('Error applying cohort:', err);
      alert('Network error while applying cohort.');
    } finally {
      btn.innerHTML = origText;
      btn.disabled = false;
    }
  },

  escapeHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }
};

window.CohortBuilder = CohortBuilder;
document.addEventListener('DOMContentLoaded', () => {
  CohortBuilder.init();
});
