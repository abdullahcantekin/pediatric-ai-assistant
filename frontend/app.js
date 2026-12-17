/* ==========================================================================
   Pediatrik AI CDSS — Frontend Uygulama Mantığı (Hekim Kokpiti & Ebeveyn Portalı)
   ========================================================================== */

const API_BASE = '/api/v1';
const PRESET_SYMPTOMS = [
  'yüksek ateş',
  'öksürük',
  'havlar tarzda öksürük',
  'stridor',
  'hışıltı',
  'takipne',
  'göğüs çekilmesi',
  'boğaz ağrısı',
  'kulak ağrısı',
  'kusma',
  'ishal',
  'nöbet',
];

const state = {
  token: localStorage.getItem('pedi_access_token') || null,
  profile: JSON.parse(localStorage.getItem('pedi_user_profile') || 'null'),
  patients: [],
  demoScenarios: [],
  selectedPatient: null,
  selectedTimeline: null,
  activeConsultationId: null,
  selectedSymptoms: new Set(),
  lastCDSReport: null,
  lastFhirBundle: null,
  activeCDSTab: 'diff',
  parentPortalData: null,
};

/* ------------------------- Yardımcı Fonksiyonlar ------------------------- */

function escapeHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function formatDateTR(isoStr) {
  if (!isoStr) return '—';
  try {
    return new Date(isoStr).toLocaleString('tr-TR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return isoStr;
  }
}

function showLoader(text = 'İşleniyor...') {
  const el = document.getElementById('globalLoader');
  const txt = document.getElementById('globalLoaderText');
  if (txt) txt.textContent = text;
  if (el) el.classList.remove('hidden');
}

function hideLoader() {
  const el = document.getElementById('globalLoader');
  if (el) el.classList.add('hidden');
}

function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;
  const styles = {
    success: 'bg-[#111827] border-[#10B981]/60 text-[#10B981]',
    error: 'bg-[#111827] border-[#EF4444]/60 text-[#EF4444]',
    warning: 'bg-[#111827] border-[#F59E0B]/60 text-[#F59E0B]',
    info: 'bg-[#111827] border-[#38BDF8]/60 text-[#38BDF8]',
  };
  const toast = document.createElement('div');
  toast.className = `pointer-events-auto border rounded-xl px-4 py-3 text-xs font-medium shadow-2xl flex items-center justify-between gap-3 ${styles[type] || styles.info}`;
  toast.innerHTML = `<span class="text-slate-100">${escapeHtml(message)}</span>`;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 4200);
}

async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (state.token) {
    headers['Authorization'] = `Bearer ${state.token}`;
  }
  const isFormData = options.body instanceof FormData;
  if (!isFormData && options.body && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  let data = null;
  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    data = await res.json();
  } else {
    data = await res.text();
  }
  if (!res.ok) {
    const detail = (data && data.detail) ? data.detail : `HTTP ${res.status} hatası`;
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail));
  }
  return data;
}

function refreshIcons() {
  if (window.lucide && typeof window.lucide.createIcons === 'function') {
    window.lucide.createIcons();
  }
}

/* ------------------------- Başlangıç & Sağlık Kontrolü ------------------- */

async function checkSystemHealth() {
  try {
    const h = await apiFetch('/health');
    const html = `<span class="w-2 h-2 rounded-full bg-[#10B981] inline-block"></span> Sistem Aktif · ${h.chroma_guidelines_count} Kılavuz`;
    const authB = document.getElementById('authHealthBadge');
    const docB = document.getElementById('doctorHealthBadge');
    if (authB) authB.innerHTML = html;
    if (docB) docB.innerHTML = `PG + Neo4j + Chroma (${h.chroma_guidelines_count})`;
  } catch {
    const authB = document.getElementById('authHealthBadge');
    const docB = document.getElementById('doctorHealthBadge');
    if (authB) authB.innerHTML = `<span class="w-2 h-2 rounded-full bg-[#EF4444] inline-block"></span> Backend Bağlantı Hatası`;
    if (docB) docB.textContent = 'Bağlantı Yok';
  }
}

/* ------------------------- RBAC Giriş Ekranı ----------------------------- */

function switchAuthTab(role) {
  const isDoc = role === 'doctor';
  document.getElementById('doctorLoginForm').classList.toggle('hidden', !isDoc);
  document.getElementById('parentLoginForm').classList.toggle('hidden', isDoc);

  const tabDoc = document.getElementById('tabAuthDoctor');
  const tabPar = document.getElementById('tabAuthParent');

  if (isDoc) {
    tabDoc.className = 'py-2.5 px-4 rounded-lg text-sm font-semibold transition flex items-center justify-center gap-2 bg-[#1F2937] text-[#38BDF8] border border-[#38BDF8]/40';
    tabPar.className = 'py-2.5 px-4 rounded-lg text-sm font-semibold transition flex items-center justify-center gap-2 text-slate-400 hover:text-slate-200';
  } else {
    tabPar.className = 'py-2.5 px-4 rounded-lg text-sm font-semibold transition flex items-center justify-center gap-2 bg-[#1F2937] text-[#10B981] border border-[#10B981]/40';
    tabDoc.className = 'py-2.5 px-4 rounded-lg text-sm font-semibold transition flex items-center justify-center gap-2 text-slate-400 hover:text-slate-200';
  }
}

async function loadDemoAccounts() {
  const wrap = document.getElementById('demoAccountCards');
  if (!wrap) return;
  try {
    const data = await apiFetch('/auth/demo-accounts');
    const cards = [];

    (data.doctor_accounts || []).forEach((d) => {
      cards.push(`
        <button type="button" onclick="quickDemoLogin('doctor', '${escapeHtml(d.email)}', '${escapeHtml(d.password)}', null)"
          class="text-left p-3 rounded-xl bg-[#0B0F17] hover:bg-[#1F2937] border border-[#38BDF8]/35 transition">
          <div class="flex items-center justify-between">
            <span class="text-xs font-bold text-[#38BDF8]">${escapeHtml(d.label)}</span>
            <span class="text-[10px] mono px-1.5 py-0.5 rounded bg-sky-500/15 text-sky-300">HEKİM</span>
          </div>
          <p class="text-[11px] text-slate-400 mt-1">${escapeHtml(d.description)}</p>
        </button>
      `);
    });

    (data.parent_accounts || []).slice(0, 3).forEach((p) => {
      const code = p.access_code || 'DENIZ-18';
      cards.push(`
        <button type="button" onclick="quickDemoLogin('parent', null, null, '${escapeHtml(code)}')"
          class="text-left p-3 rounded-xl bg-[#0B0F17] hover:bg-[#1F2937] border border-[#10B981]/35 transition">
          <div class="flex items-center justify-between">
            <span class="text-xs font-bold text-[#10B981]">${escapeHtml(p.label)}</span>
            <span class="text-[10px] mono px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-300">${escapeHtml(code)}</span>
          </div>
          <p class="text-[11px] text-slate-400 mt-1">${escapeHtml(p.description)}</p>
        </button>
      `);
    });

    wrap.innerHTML = cards.join('');
    refreshIcons();
  } catch (err) {
    wrap.innerHTML = `<div class="text-xs text-red-400 p-3 rounded-lg bg-[#0B0F17] border border-red-500/30">Demo hesaplar yüklenemedi: ${escapeHtml(err.message)}</div>`;
  }
}

async function seedDemoAndReloadAuth() {
  showLoader('Örnek pediatrik acil vakaları yükleniyor...');
  try {
    const res = await apiFetch('/demo/seed-cases', { method: 'POST' });
    showToast(`Demo vakaları hazır (${res.created_patients} yeni, ${res.existing_patients} mevcut).`, 'success');
    await loadDemoAccounts();
  } catch (err) {
    showToast(`Demo seed hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

async function performLogin(payload) {
  showLoader('Oturum açılıyor...');
  try {
    const res = await apiFetch('/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    state.token = res.access_token;
    state.profile = res.profile;
    localStorage.setItem('pedi_access_token', state.token);
    localStorage.setItem('pedi_user_profile', JSON.stringify(state.profile));
    showToast(`Hoş geldiniz, ${state.profile.full_name}`, 'success');
    await routeByRole();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    hideLoader();
  }
}

async function quickDemoLogin(role, email, password, accessCode) {
  if (role === 'doctor') {
    await performLogin({ role: 'doctor', email, password });
  } else {
    // Ebeveyn demo girişinde hasta henüz seed edilmemişse önce seed-cases çağır
    try {
      await apiFetch('/demo/seed-cases', { method: 'POST' });
    } catch {
      // Seed başarısız olsa da mevcut kayıtla giriş dene
    }
    await performLogin({ role: 'parent', access_code: accessCode });
  }
}

async function handleDoctorLogin(event) {
  event.preventDefault();
  const email = document.getElementById('docEmail').value.trim();
  const password = document.getElementById('docPassword').value;
  await performLogin({ role: 'doctor', email, password });
}

async function handleParentLogin(event) {
  event.preventDefault();
  const access_code = document.getElementById('parentAccessCode').value.trim().toUpperCase();
  await performLogin({ role: 'parent', access_code });
}

function logoutToAuth() {
  state.token = null;
  state.profile = null;
  state.selectedPatient = null;
  state.activeConsultationId = null;
  state.lastCDSReport = null;
  localStorage.removeItem('pedi_access_token');
  localStorage.removeItem('pedi_user_profile');

  document.getElementById('doctorView').classList.add('hidden');
  document.getElementById('parentView').classList.add('hidden');
  document.getElementById('authView').classList.remove('hidden');
  loadDemoAccounts();
  checkSystemHealth();
  refreshIcons();
}

async function routeByRole() {
  const authView = document.getElementById('authView');
  const doctorView = document.getElementById('doctorView');
  const parentView = document.getElementById('parentView');

  if (!state.token || !state.profile) {
    authView.classList.remove('hidden');
    doctorView.classList.add('hidden');
    parentView.classList.add('hidden');
    await loadDemoAccounts();
    return;
  }

  authView.classList.add('hidden');
  if (state.profile.role === 'doctor') {
    parentView.classList.add('hidden');
    doctorView.classList.remove('hidden');
    document.getElementById('doctorProfileLabel').textContent = `${state.profile.full_name} · ${state.profile.title}`;
    await initDoctorCockpit();
  } else {
    // Ebeveyn oturumunda Hekim Kokpiti kesinlikle gizli/erişilemez
    doctorView.classList.add('hidden');
    parentView.classList.remove('hidden');
    await loadParentPortalData();
  }
  refreshIcons();
}

/* ==========================================================================
   GÖRÜNÜM 1: HEKİM KOKPİTİ
   ========================================================================== */

async function initDoctorCockpit() {
  renderPresetSymptoms();
  checkSystemHealth();
  await Promise.all([loadPatientsList(), loadDemoScenariosMetadata()]);
  if (state.patients.length > 0 && !state.selectedPatient) {
    await selectPatient(state.patients[0].id);
  }
  recalcLivePews();
}

async function loadDemoScenariosMetadata() {
  try {
    const res = await apiFetch('/demo/scenarios');
    state.demoScenarios = res.scenarios || [];
  } catch {
    state.demoScenarios = [];
  }
}

function togglePatientDrawer(open) {
  document.getElementById('patientDrawerBackdrop').classList.toggle('hidden', !open);
  document.getElementById('patientDrawer').classList.toggle('hidden', !open);
  if (open) refreshIcons();
}

async function loadPatientsList() {
  const listEl = document.getElementById('drawerPatientList');
  try {
    const patients = await apiFetch('/patients/');
    state.patients = patients || [];
    const hasAnyUrgent = state.patients.some((p) => p.has_urgent_home_flag);
    document.getElementById('urgentPatientsBadge').classList.toggle('hidden', !hasAnyUrgent);

    if (state.patients.length === 0) {
      listEl.innerHTML = `<div class="text-xs text-slate-400 p-3 rounded-lg bg-[#0B0F17] border border-[#263244]">Henüz kayıtlı hasta yok. "3 Demo Vakayı Yükle" veya "+ Yeni Hasta" ile başlayın.</div>`;
      return;
    }

    listEl.innerHTML = state.patients
      .map((p) => {
        const active = state.selectedPatient && state.selectedPatient.id === p.id;
        const hasAllergy = p.known_allergies && !['yok', 'none', '-'].includes(p.known_allergies.trim().toLowerCase());
        return `
          <button type="button" onclick="selectPatient(${p.id}); togglePatientDrawer(false);"
            class="w-full text-left p-3 rounded-xl border transition ${
              active
                ? 'bg-[#1F2937] border-[#38BDF8]'
                : 'bg-[#0B0F17] hover:bg-[#1F2937]/70 border-[#263244]'
            }">
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-2">
                ${p.has_urgent_home_flag ? '<span class="w-2.5 h-2.5 rounded-full bg-[#EF4444] animate-pulse shrink-0" title="Evde acil belirti bildirimi"></span>' : ''}
                <span class="text-sm font-semibold text-white">${escapeHtml(p.first_name)} ${escapeHtml(p.last_name)}</span>
              </div>
              <span class="text-[11px] mono text-slate-400">#${p.id}</span>
            </div>
            <div class="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-slate-400 mono">
              <span>${p.age_months} ay</span>
              <span>·</span>
              <span>${p.weight_kg ? `${p.weight_kg} kg` : 'Kilo yok'}</span>
              ${hasAllergy ? `<span class="px-1.5 py-0.5 rounded bg-red-500/20 text-[#EF4444] font-bold">ALERJİ: ${escapeHtml(p.known_allergies)}</span>` : ''}
            </div>
          </button>
        `;
      })
      .join('');
  } catch (err) {
    showToast(`Hasta listesi alınamadı: ${err.message}`, 'error');
  }
}

async function seedDemoFromDoctor() {
  showLoader('3 gerçekçi pediatrik vaka yükleniyor...');
  try {
    const res = await apiFetch('/demo/seed-cases', { method: 'POST' });
    showToast(`Demo vakaları hazır (${res.created_patients} yeni hasta).`, 'success');
    await Promise.all([loadPatientsList(), loadDemoScenariosMetadata()]);
    if (res.scenarios && res.scenarios[0] && res.scenarios[0].patient_id) {
      await selectPatient(res.scenarios[0].patient_id);
      togglePatientDrawer(false);
    }
  } catch (err) {
    showToast(`Demo yükleme hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

async function selectPatient(patientId) {
  showLoader('Hasta klinik geçmişi yükleniyor...');
  try {
    const timeline = await apiFetch(`/patients/${patientId}/clinical-timeline`);
    state.selectedTimeline = timeline;
    state.selectedPatient = state.patients.find((p) => p.id === patientId) || {
      id: timeline.safety_banner.patient_id,
      age_months: timeline.safety_banner.age_months,
      weight_kg: timeline.safety_banner.weight_kg,
    };

    renderSafetyBanner(timeline);
    renderDrawerTimeline(timeline);

    // En son konsültasyonu aktif yap
    if (timeline.consultations && timeline.consultations.length > 0) {
      const latest = timeline.consultations[timeline.consultations.length - 1];
      state.activeConsultationId = latest.consultation_id;
      document.getElementById('activeConsultLabel').textContent = `Konsültasyon #${latest.consultation_id} · ${formatDateTR(latest.created_at)}`;
      document.getElementById('inputChiefComplaint').value = latest.chief_complaint || '';
      document.getElementById('inputClinicalNotes').value = latest.clinical_notes || '';
      await Promise.all([
        loadLatestMultimodalForConsultation(latest.consultation_id),
        loadLatestCDSForConsultation(latest.consultation_id),
      ]);
    } else {
      state.activeConsultationId = null;
      document.getElementById('activeConsultLabel').textContent = 'Aktif muayene yok — Yeni Muayene Başlatın';
      document.getElementById('inputChiefComplaint').value = '';
      document.getElementById('inputClinicalNotes').value = '';
      resetCDSPanels();
    }

    await Promise.all([
      loadDoctorParentTrackingTab(patientId),
      loadGrowthAndVaccineTab(patientId),
    ]);
    recalcLivePews();
    loadPatientsList();
  } catch (err) {
    showToast(`Hasta seçilemedi: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

function renderSafetyBanner(timeline) {
  const sb = timeline.safety_banner;
  document.getElementById('sbName').textContent = sb.full_name;
  document.getElementById('sbDemographics').textContent =
    `${sb.age_display} · ${sb.gender} · ${sb.weight_kg ? `${sb.weight_kg} kg` : 'Kilo eksik'} · ${sb.height_cm ? `${sb.height_cm} cm` : 'Boy —'}`;

  document.getElementById('sbUrgentFlag').classList.toggle('hidden', !sb.has_urgent_home_flag);

  const allergyEl = document.getElementById('sbAllergyBadge');
  if (sb.has_allergy_alert && sb.known_allergies.length > 0) {
    document.getElementById('sbAllergyText').textContent = `ALERJİ: ${sb.known_allergies.join(', ').toUpperCase()}`;
    allergyEl.classList.remove('hidden');
  } else {
    allergyEl.classList.add('hidden');
  }

  const chronicEl = document.getElementById('sbChronicBadge');
  if (sb.chronic_conditions && !['yok', 'none', '-'].includes(sb.chronic_conditions.trim().toLowerCase())) {
    document.getElementById('sbChronicText').textContent = sb.chronic_conditions;
    chronicEl.classList.remove('hidden');
  } else {
    chronicEl.classList.add('hidden');
  }

  const trendMap = {
    worsening: '↑ Artış',
    improving: '↓ İyileşme',
    stable: '→ Stabil',
    insufficient_data: '',
  };
  document.getElementById('sbPewsTrend').textContent = trendMap[timeline.pews_trend_direction] || '';
}

function renderDrawerTimeline(timeline) {
  const container = document.getElementById('drawerTimelineContainer');
  if (!timeline.consultations || timeline.consultations.length === 0) {
    container.innerHTML = `<p class="text-xs text-slate-400">Bu hasta için henüz muayene kaydı bulunmuyor.</p>`;
    return;
  }

  const trendPills = (timeline.pews_trend || [])
    .map((pt) => {
      const colorCls =
        pt.triage_color === 'Kırmızı'
          ? 'bg-red-500/20 text-[#EF4444] border-red-500/40'
          : pt.triage_color === 'Sarı'
          ? 'bg-amber-500/20 text-[#F59E0B] border-amber-500/40'
          : 'bg-emerald-500/20 text-[#10B981] border-emerald-500/40';
      return `<span class="mono text-[11px] px-2 py-0.5 rounded border ${colorCls}">#${pt.consultation_id}: ${pt.pews_score}</span>`;
    })
    .join(' <span class="text-slate-500">→</span> ');

  const rows = [...timeline.consultations]
    .reverse()
    .map((c) => {
      const cds = c.latest_cds_summary;
      return `
        <div class="p-2.5 rounded-lg bg-[#0B0F17] border border-[#263244] space-y-1">
          <div class="flex items-center justify-between">
            <span class="mono text-[11px] font-bold text-white">Muayene #${c.consultation_id}</span>
            <span class="text-[10px] text-slate-400">${formatDateTR(c.created_at)}</span>
          </div>
          <p class="text-xs text-slate-300">${escapeHtml(c.chief_complaint || 'Şikayet girilmemiş')}</p>
          <div class="flex items-center gap-2 text-[11px] mono">
            <span>PEWS: ${c.pews_score ?? 0} (${escapeHtml(c.triage_color)})</span>
            ${cds && cds.top_diagnosis ? `<span class="text-[#38BDF8]">· ${escapeHtml(cds.top_diagnosis)}</span>` : ''}
          </div>
        </div>
      `;
    })
    .join('');

  container.innerHTML = `
    <div class="p-2.5 rounded-lg bg-[#0B0F17] border border-[#263244] mb-2">
      <p class="text-[10px] uppercase text-slate-400 mb-1">PEWS Trendi (${escapeHtml(timeline.pews_trend_direction)})</p>
      <div class="flex flex-wrap items-center gap-1">${trendPills}</div>
    </div>
    ${rows}
  `;
}

/* ------------------------- Yeni Hasta & Yeni Muayene --------------------- */

function openNewPatientModal() {
  document.getElementById('newPatientModal').classList.remove('hidden');
}

function closeNewPatientModal() {
  document.getElementById('newPatientModal').classList.add('hidden');
}

async function handleCreatePatient(event) {
  event.preventDefault();
  showLoader('Yeni hasta kaydediliyor...');
  try {
    const payload = {
      first_name: document.getElementById('npFirstName').value.trim(),
      last_name: document.getElementById('npLastName').value.trim(),
      age_months: parseInt(document.getElementById('npAgeMonths').value, 10),
      gender: document.getElementById('npGender').value,
      weight_kg: parseFloat(document.getElementById('npWeightKg').value) || null,
      height_cm: parseFloat(document.getElementById('npHeightCm').value) || null,
      known_allergies: document.getElementById('npAllergies').value.trim() || 'Yok',
      chronic_conditions: document.getElementById('npChronic').value.trim() || 'Yok',
    };
    const created = await apiFetch('/patients/', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    closeNewPatientModal();
    showToast(`Hasta kaydedildi: ${created.first_name} ${created.last_name}`, 'success');
    await loadPatientsList();
    await selectPatient(created.id);
  } catch (err) {
    showToast(`Hasta kayıt hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

async function startNewConsultationForSelected() {
  if (!state.selectedPatient) {
    showToast('Önce bir hasta seçiniz.', 'warning');
    return;
  }
  showLoader('Yeni muayene kaydı açılıyor...');
  try {
    const chief = document.getElementById('inputChiefComplaint').value.trim() || 'Yeni pediatrik acil değerlendirmesi';
    const notes = document.getElementById('inputClinicalNotes').value.trim() || '';
    const pews = computeLocalPews();
    const created = await apiFetch('/consultations/', {
      method: 'POST',
      body: JSON.stringify({
        patient_id: state.selectedPatient.id,
        chief_complaint: chief,
        clinical_notes: notes,
        pews_score: pews.score,
        triage_color: pews.color,
      }),
    });
    state.activeConsultationId = created.id;
    document.getElementById('activeConsultLabel').textContent = `Konsültasyon #${created.id} · Yeni Muayene`;
    resetMultimodalSlots();
    resetCDSPanels();
    showToast(`Yeni muayene açıldı (#${created.id}).`, 'success');
    const timeline = await apiFetch(`/patients/${state.selectedPatient.id}/clinical-timeline`);
    state.selectedTimeline = timeline;
    renderDrawerTimeline(timeline);
  } catch (err) {
    showToast(`Muayene açılamadı: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

/* ------------------------- Semptom Etiketleri ---------------------------- */

function renderPresetSymptoms() {
  const wrap = document.getElementById('presetSymptomsWrap');
  if (!wrap) return;
  wrap.innerHTML = PRESET_SYMPTOMS.map((sym) => {
    const active = state.selectedSymptoms.has(sym);
    return `
      <button type="button" onclick="toggleSymptomTag('${escapeHtml(sym)}')"
        class="px-2.5 py-1 rounded-full text-[11px] font-medium border transition ${
          active
            ? 'bg-[#38BDF8]/20 border-[#38BDF8] text-[#38BDF8]'
            : 'bg-[#0B0F17] border-[#263244] text-slate-400 hover:text-white'
        }">
        ${active ? '✓ ' : '+ '}${escapeHtml(sym)}
      </button>
    `;
  }).join('');

  const selWrap = document.getElementById('selectedSymptomsWrap');
  if (selWrap) {
    const customTags = [...state.selectedSymptoms].filter((s) => !PRESET_SYMPTOMS.includes(s));
    selWrap.innerHTML = customTags
      .map(
        (sym) => `
      <span class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] bg-sky-500/20 border border-sky-500/40 text-sky-200">
        ${escapeHtml(sym)}
        <button type="button" onclick="toggleSymptomTag('${escapeHtml(sym)}')" class="hover:text-red-400">&times;</button>
      </span>`
      )
      .join('');
  }
}

function toggleSymptomTag(sym) {
  if (state.selectedSymptoms.has(sym)) {
    state.selectedSymptoms.delete(sym);
  } else {
    state.selectedSymptoms.add(sym);
  }
  renderPresetSymptoms();
}

function handleCustomSymptomKey(event) {
  if (event.key === 'Enter') {
    event.preventDefault();
    addCustomSymptomFromInput();
  }
}

function addCustomSymptomFromInput() {
  const inp = document.getElementById('customSymptomInput');
  const val = inp.value.trim();
  if (!val) return;
  state.selectedSymptoms.add(val);
  inp.value = '';
  renderPresetSymptoms();
}

/* ------------------------- Canlı PEWS Hesabı ----------------------------- */

function computeLocalPews() {
  const ageMonths = state.selectedPatient ? state.selectedPatient.age_months : 18;
  const hr = parseInt(document.getElementById('vitalHr').value, 10) || 110;
  const spo2 = parseInt(document.getElementById('vitalSpo2').value, 10) || 98;
  const crt = parseInt(document.getElementById('vitalCrt').value, 10) || 2;
  const effort = document.getElementById('vitalEffort').value;
  const behavior = document.getElementById('vitalBehavior').value;
  const reqO2 = document.getElementById('vitalO2').checked;

  let score = 0;
  if (behavior === 'sleeping') score += 1;
  else if (behavior === 'irritable') score += 2;
  else if (behavior === 'lethargic') score += 3;

  if (crt === 3 || crt === 4) score += 1;
  else if (crt >= 5) score += 2;

  if (ageMonths <= 12) {
    if (hr > 160 || hr < 100) score += 1;
    if (hr > 180 || hr < 80) score += 2;
  } else {
    if (hr > 130 || hr < 70) score += 1;
    if (hr > 150 || hr < 60) score += 2;
  }

  if (effort === 'mild') score += 1;
  else if (effort === 'moderate') score += 2;
  else if (effort === 'severe') score += 3;

  if (reqO2 || spo2 < 92) score += 2;

  if (score <= 2) {
    return {
      score,
      color: 'Yeşil',
      risk: 'Düşük Risk',
      msg: 'Rutin klinik izlem ve poliklinik takibi yeterli.',
    };
  }
  if (score <= 5) {
    return {
      score,
      color: 'Sarı',
      risk: 'Orta Risk',
      msg: 'Kıdemli hekim değerlendirmesi gerekir. 30-60 dakikada bir vital bulgu takibi önerilir.',
    };
  }
  return {
    score,
    color: 'Kırmızı',
    risk: 'Yüksek / Kritik Risk',
    msg: 'Acil resüsitasyon/yoğun bakım konsültasyonu. Sürekli monitörizasyon ve acil müdahale.',
  };
}

function recalcLivePews() {
  const p = computeLocalPews();
  const badge = document.getElementById('livePewsBadge');
  const bar = document.getElementById('livePewsBar');
  const sbScore = document.getElementById('sbPewsScore');

  const clsMap = {
    Yeşil: {
      badge: 'mono text-xs font-bold px-2.5 py-1 rounded-full bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/40',
      bar: 'p-3 rounded-lg bg-[#10B981]/10 border border-[#10B981]/40 text-xs text-[#10B981]',
      sb: 'mono font-bold text-[#10B981]',
    },
    Sarı: {
      badge: 'mono text-xs font-bold px-2.5 py-1 rounded-full bg-[#F59E0B]/15 text-[#F59E0B] border border-[#F59E0B]/40',
      bar: 'p-3 rounded-lg bg-[#F59E0B]/10 border border-[#F59E0B]/40 text-xs text-[#F59E0B]',
      sb: 'mono font-bold text-[#F59E0B]',
    },
    Kırmızı: {
      badge: 'mono text-xs font-bold px-2.5 py-1 rounded-full bg-[#EF4444]/15 text-[#EF4444] border border-[#EF4444]/40',
      bar: 'p-3 rounded-lg bg-[#EF4444]/15 border border-[#EF4444]/50 text-xs text-[#EF4444]',
      sb: 'mono font-bold text-[#EF4444]',
    },
  };

  const st = clsMap[p.color];
  if (badge) {
    badge.className = st.badge;
    badge.textContent = `PEWS: ${p.score} (${p.color})`;
  }
  if (bar) {
    bar.className = st.bar;
    bar.innerHTML = `<strong>${p.risk} (${p.color}):</strong> ${p.msg}`;
  }
  if (sbScore) {
    sbScore.className = st.sb;
    sbScore.textContent = `${p.score} (${p.color})`;
  }
}

function applyDemoVitalsIfAvailable() {
  if (!state.selectedPatient) {
    showToast('Önce bir hasta seçiniz.', 'warning');
    return;
  }
  const match = state.demoScenarios.find((s) => s.patient_id === state.selectedPatient.id) || state.demoScenarios[0];
  if (!match || !match.sample_cds_payload) {
    showToast('Bu hasta için hazır demo vital şablonu bulunamadı.', 'info');
    return;
  }
  const v = match.sample_cds_payload.vitals;
  if (v) {
    document.getElementById('vitalHr').value = v.heart_rate;
    document.getElementById('vitalRr').value = v.respiratory_rate;
    document.getElementById('vitalSpo2').value = v.oxygen_saturation ?? 98;
    document.getElementById('vitalCrt').value = v.capillary_refill_seconds;
    document.getElementById('vitalEffort').value = v.respiratory_effort;
    document.getElementById('vitalBehavior').value = v.behavior === 'sleeping' ? 'normal' : v.behavior;
    document.getElementById('vitalO2').checked = Boolean(v.requires_oxygen);
  }
  state.selectedSymptoms = new Set(match.sample_cds_payload.additional_symptoms || []);
  renderPresetSymptoms();
  recalcLivePews();
  showToast(`Demo vital şablonu uygulandı: ${match.title}`, 'success');
}

/* ------------------------- 3 Slotlu Çok Modlu Analiz --------------------- */

function resetMultimodalSlots() {
  document.getElementById('slotAudioResult').textContent = 'Henüz ses kaydı analiz edilmedi.';
  document.getElementById('slotPhotoResult').textContent = 'Henüz klinik fotoğraf analiz edilmedi.';
  document.getElementById('slotRadiologyResult').textContent = 'Henüz radyoloji görüntüsü analiz edilmedi.';
  const xaiCard = document.getElementById('xaiPreviewCard');
  if (xaiCard) xaiCard.classList.add('hidden');
}

function renderXAIPreview(imgFinding) {
  const card = document.getElementById('xaiPreviewCard');
  if (!card) return;
  if (!imgFinding || !imgFinding.heatmap_base64) {
    card.classList.add('hidden');
    return;
  }

  document.getElementById('xaiHeatmapImg').src = imgFinding.heatmap_base64;
  const inf = imgFinding.inference_info || {};
  const engineLabel = inf.inference_engine === 'onnx_runtime' ? 'ONNX Runtime' : 'Hybrid Signal Fallback';
  document.getElementById('xaiEngineBadge').textContent = `${engineLabel}${inf.model_file ? ` · ${inf.model_file}` : ''}`;

  const regions = imgFinding.focus_regions || [];
  document.getElementById('xaiFocusRegions').innerHTML =
    regions.length > 0
      ? regions.map((r) => `<li>${escapeHtml(r)}</li>`).join('')
      : '<li>Odak bölgesi bilgisi yok.</li>';

  const probs = inf.probabilities || {};
  const pPneumo = Math.round((probs.pneumonia_prob || 0) * 100);
  const pCroup = Math.round((probs.croup_stridor_prob || 0) * 100);
  const pNorm = Math.round((probs.normal_prob || 0) * 100);

  document.getElementById('xaiProbabilitiesWrap').innerHTML = `
    <p class="text-[10px] uppercase tracking-wider text-slate-400 font-semibold">AI Patoloji Olasılık Profili</p>
    <div class="grid grid-cols-3 gap-1.5 text-[10px] mono">
      <div class="p-1.5 rounded bg-[#111827] border border-[#263244] text-center">
        <div class="text-slate-400">Pnömoni</div>
        <div class="font-bold text-[#EF4444]">%${pPneumo}</div>
      </div>
      <div class="p-1.5 rounded bg-[#111827] border border-[#263244] text-center">
        <div class="text-slate-400">Krup/Str.</div>
        <div class="font-bold text-[#F59E0B]">%${pCroup}</div>
      </div>
      <div class="p-1.5 rounded bg-[#111827] border border-[#263244] text-center">
        <div class="text-slate-400">Normal</div>
        <div class="font-bold text-[#10B981]">%${pNorm}</div>
      </div>
    </div>
  `;

  card.classList.remove('hidden');
  refreshIcons();
}

function renderMultimodalResults(data) {
  resetMultimodalSlots();
  if (!data) return;

  if (data.audio_findings && data.audio_findings.length > 0) {
    const a = data.audio_findings[data.audio_findings.length - 1];
    const m = a.metrics || {};
    document.getElementById('slotAudioResult').innerHTML = `
      <div class="text-sky-300 font-medium mono">${escapeHtml(a.filename)} · ${m.duration_seconds ?? 0} sn · ${m.dominant_frequency_hz ? `${m.dominant_frequency_hz} Hz` : a.decoder_mode}</div>
      <div class="text-slate-300 mt-0.5">${escapeHtml(a.clinical_note)}</div>
    `;
  }

  const photos = (data.image_findings || []).filter((i) => i.modality_subtype !== 'radiology');
  if (photos.length > 0) {
    const p = photos[photos.length - 1];
    const m = p.metrics || {};
    document.getElementById('slotPhotoResult').innerHTML = `
      <div class="text-amber-300 font-medium mono">${escapeHtml(p.filename)} · Eritem: %${m.erythema_area_percent ?? 0} (${escapeHtml(p.erythema_level)}) · Kontrast: ${m.contrast_score ?? 0}</div>
      <div class="text-slate-300 mt-0.5">${escapeHtml(p.clinical_note)}</div>
    `;
  }

  const rads = (data.image_findings || []).filter((i) => i.modality_subtype === 'radiology');
  if (rads.length > 0) {
    const r = rads[rads.length - 1];
    const rm = r.radiology_metrics || {};
    document.getElementById('slotRadiologyResult').innerHTML = `
      <div class="text-purple-300 font-medium mono">${escapeHtml(r.filename)} · Yoğunluk: ${rm.mean_density ?? '—'} · Opasite: %${rm.opacity_area_percent ?? 0} (${escapeHtml(rm.dominant_region || '')})</div>
      <div class="text-slate-300 mt-0.5">${escapeHtml(r.clinical_note)}</div>
    `;
  }

  // En son analiz edilen radyoloji (öncelikli) veya klinik fotoğraf için XAI ısı haritasını göster
  const latestWithHeatmap = [...(rads.length > 0 ? rads : photos)].reverse().find((x) => x.heatmap_base64);
  if (latestWithHeatmap) {
    renderXAIPreview(latestWithHeatmap);
  }
}

async function loadLatestMultimodalForConsultation(consultationId) {
  try {
    const res = await apiFetch(`/multimodal/analysis/${consultationId}`);
    renderMultimodalResults(res);
  } catch {
    resetMultimodalSlots();
  }
}

async function handleDoctorMediaUpload(event, slotType) {
  const file = event.target.files[0];
  event.target.value = '';
  if (!file) return;

  if (!state.activeConsultationId) {
    await startNewConsultationForSelected();
    if (!state.activeConsultationId) return;
  }

  showLoader('Dosya yükleniyor ve analiz ediliyor...');
  try {
    const fd = new FormData();
    fd.append('consultation_id', String(state.activeConsultationId));
    fd.append('file', file);

    if (slotType === 'audio') {
      await apiFetch('/multimodal/upload-audio', { method: 'POST', body: fd });
    } else {
      fd.append('modality_subtype', slotType);
      await apiFetch('/multimodal/upload-image', { method: 'POST', body: fd });
    }

    const analysis = await apiFetch(`/multimodal/analyze/${state.activeConsultationId}`, {
      method: 'POST',
    });
    renderMultimodalResults(analysis);
    showToast('Dosya yüklendi ve çok modlu analiz tamamlandı.', 'success');
  } catch (err) {
    showToast(`Medya analiz hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

async function runMultimodalAnalysis() {
  if (!state.activeConsultationId) {
    showToast('Önce aktif bir muayene seçiniz.', 'warning');
    return;
  }
  showLoader('Yüklü dosyalar analiz ediliyor...');
  try {
    const analysis = await apiFetch(`/multimodal/analyze/${state.activeConsultationId}`, {
      method: 'POST',
    });
    renderMultimodalResults(analysis);
    showToast('Çok modlu analiz güncellendi.', 'success');
  } catch (err) {
    showToast(err.message, 'warning');
  } finally {
    hideLoader();
  }
}

/* ------------------------- CDS Karar Sentezi & 4 Sekme ------------------- */

function switchCDSTab(tabKey) {
  state.activeCDSTab = tabKey;
  ['diff', 'dosage', 'soap', 'growth', 'parent'].forEach((k) => {
    const el = document.getElementById(`cdsTab-${k}`);
    if (el) el.classList.toggle('hidden', k !== tabKey);
  });
  document.querySelectorAll('.cds-tab-btn').forEach((btn) => {
    const active = btn.dataset.cdsTab === tabKey;
    btn.className = active
      ? 'cds-tab-btn px-2.5 py-3 text-xs font-semibold text-[#38BDF8] border-b-2 border-[#38BDF8] bg-[#111827]'
      : 'cds-tab-btn px-2.5 py-3 text-xs font-semibold text-slate-400 hover:text-white border-b-2 border-transparent';
  });
}

function resetCDSPanels() {
  state.lastCDSReport = null;
  document.getElementById('btnApproveCarePlan').disabled = true;
  document.getElementById('cdsRedFlagsContainer').innerHTML =
    `<div class="text-xs text-slate-400 p-3 rounded-lg bg-[#0B0F17] border border-[#263244]">Henüz karar raporu oluşturulmadı.</div>`;
  document.getElementById('cdsTab-diff').innerHTML = `<p class="text-xs text-slate-400">Henüz karar raporu oluşturulmadı.</p>`;
  document.getElementById('cdsTab-dosage').innerHTML = `<p class="text-xs text-slate-400">Henüz dozaj hesabı oluşturulmadı.</p>`;
  document.getElementById('cdsTab-soap').innerHTML = `<p class="text-xs text-slate-400">Henüz kılavuz referansı ve SOAP notu oluşturulmadı.</p>`;
}

async function loadLatestCDSForConsultation(consultationId) {
  try {
    const rep = await apiFetch(`/cds/report/${consultationId}`);
    renderCDSReport(rep);
  } catch {
    resetCDSPanels();
  }
}

async function runCDSEvaluation() {
  if (!state.selectedPatient) {
    showToast('Önce bir hasta seçiniz.', 'warning');
    return;
  }
  if (!state.activeConsultationId) {
    await startNewConsultationForSelected();
    if (!state.activeConsultationId) return;
  }

  showLoader('ChromaDB kılavuzları + Neo4j dozaj grafı + PEWS sentezleniyor...');
  try {
    const payload = {
      vitals: {
        heart_rate: parseInt(document.getElementById('vitalHr').value, 10) || 120,
        respiratory_rate: parseInt(document.getElementById('vitalRr').value, 10) || 30,
        respiratory_effort: document.getElementById('vitalEffort').value,
        capillary_refill_seconds: parseInt(document.getElementById('vitalCrt').value, 10) || 2,
        behavior: document.getElementById('vitalBehavior').value,
        oxygen_saturation: parseInt(document.getElementById('vitalSpo2').value, 10) || 98,
        requires_oxygen: document.getElementById('vitalO2').checked,
      },
      additional_symptoms: [...state.selectedSymptoms],
      top_k_guidelines: 4,
      max_differentials: 3,
    };

    const report = await apiFetch(`/cds/evaluate/${state.activeConsultationId}`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });

    renderCDSReport(report);
    showToast(`Klinik karar raporu oluşturuldu (#${report.report_id}).`, 'success');

    // Timeline ve PEWS trendini güncelle
    const timeline = await apiFetch(`/patients/${state.selectedPatient.id}/clinical-timeline`);
    state.selectedTimeline = timeline;
    renderSafetyBanner(timeline);
    renderDrawerTimeline(timeline);
  } catch (err) {
    showToast(`CDS değerlendirme hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

function renderCDSReport(rep) {
  state.lastCDSReport = rep;
  document.getElementById('btnApproveCarePlan').disabled = false;

  // 1. Kırmızı Bayrak Kartları
  const rfWrap = document.getElementById('cdsRedFlagsContainer');
  const flags = rep.red_flags || [];
  if (flags.length === 0) {
    rfWrap.innerHTML = `<div class="p-3 rounded-lg bg-[#10B981]/10 border border-[#10B981]/40 text-xs text-[#10B981]">Kritik kırmızı bayrak uyarısı saptanmadı.</div>`;
  } else {
    rfWrap.innerHTML = flags
      .slice(0, 6)
      .map((f) => {
        const isCrit = f.severity === 'CRITICAL';
        const cls = isCrit
          ? 'bg-[#EF4444]/15 border-[#EF4444]/60 text-red-200'
          : f.severity === 'HIGH'
          ? 'bg-[#F59E0B]/15 border-[#F59E0B]/50 text-amber-200'
          : 'bg-[#1F2937] border-[#263244] text-slate-200';
        return `
          <div class="p-3 rounded-lg border ${cls}">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-bold">${escapeHtml(f.title)}</span>
              <span class="mono text-[10px] px-1.5 py-0.5 rounded bg-black/30">${escapeHtml(f.severity)} · ${escapeHtml(f.category)}</span>
            </div>
            <p class="text-[11px] mt-1 opacity-90">${escapeHtml(f.detail)}</p>
          </div>
        `;
      })
      .join('');
  }

  // 2. Sekme 1: Karar & Ayırıcı Tanı
  const diffs = rep.differential_diagnoses || [];
  const topGuide = (rep.guideline_references || [])[0];
  document.getElementById('cdsTab-diff').innerHTML = `
    <div class="space-y-3">
      ${
        diffs.length === 0
          ? '<p class="text-xs text-slate-400">Eşleşen ayırıcı tanı bulunamadı.</p>'
          : diffs
              .map((d) => {
                const pct = Math.round((d.confidence_score || 0) * 100);
                return `
                  <div class="p-4 rounded-xl bg-[#0B0F17] border border-[#263244] space-y-2">
                    <div class="flex items-center justify-between gap-2">
                      <div>
                        <span class="text-sm font-bold text-white">${escapeHtml(d.disease_name)}</span>
                        ${d.icd10 ? `<span class="ml-2 mono text-[11px] px-1.5 py-0.5 rounded bg-[#1F2937] text-[#38BDF8]">${escapeHtml(d.icd10)}</span>` : ''}
                      </div>
                      <span class="mono text-sm font-bold text-[#38BDF8]">%${pct}</span>
                    </div>
                    <div class="w-full h-2 rounded-full bg-[#1F2937] overflow-hidden">
                      <div class="h-full bg-[#38BDF8] rounded-full" style="width:${pct}%"></div>
                    </div>
                    <div class="flex flex-wrap gap-1.5 text-[11px] text-slate-400">
                      ${(d.matched_symptoms || []).map((s) => `<span class="px-2 py-0.5 rounded bg-[#1F2937] text-slate-200">${escapeHtml(s)}</span>`).join('')}
                    </div>
                    <p class="text-[11px] text-slate-400">Kaynaklar: ${(d.supporting_sources || []).map(escapeHtml).join(' · ')}</p>
                  </div>
                `;
              })
              .join('')
      }
      ${
        topGuide
          ? `
            <div class="p-4 rounded-xl bg-sky-500/5 border border-sky-500/30">
              <div class="flex items-center justify-between text-[11px] text-[#38BDF8] font-semibold mb-1">
                <span>Öne Çıkan Kılavuz Dayanağı — ${escapeHtml(topGuide.source || 'ChromaDB')}</span>
                <span class="mono">Kanıt: ${escapeHtml(topGuide.evidence_level || 'A')}</span>
              </div>
              <p class="text-xs text-slate-200 leading-relaxed">${escapeHtml(topGuide.content)}</p>
            </div>
          `
          : ''
      }
    </div>
  `;

  // 3. Sekme 2: İlaç & Dozaj (Neo4j)
  const dosages = rep.dosage_recommendations || [];
  if (dosages.length === 0) {
    document.getElementById('cdsTab-dosage').innerHTML = `<p class="text-xs text-slate-400">Kilo bilgisi eksik veya eşleşen dozaj önerisi bulunamadı.</p>`;
  } else {
    document.getElementById('cdsTab-dosage').innerHTML = dosages
      .map((dRec) => {
        const recRows = (dRec.recommended_treatments || [])
          .map((t) => {
            const dos = t.dosage || {};
            const doseSummary =
              dos.calculation_type === 'fixed'
                ? dos.fixed_instruction
                : `${dos.daily_dose_min}${dos.daily_dose_max !== dos.daily_dose_min ? `-${dos.daily_dose_max}` : ''} ${dos.unit}/gün (${dos.doses_per_day}x ${dos.single_dose_min}${dos.single_dose_max !== dos.single_dose_min ? `-${dos.single_dose_max}` : ''} ${dos.unit})`;
            return `
              <tr class="border-t border-[#263244]">
                <td class="py-2.5 pr-3 font-semibold text-white">${escapeHtml(t.drug_name)}<div class="text-[10px] text-slate-400 font-normal">${escapeHtml(t.line)} · ${escapeHtml(t.route || '')}</div></td>
                <td class="py-2.5 pr-3 mono text-xs text-[#10B981]">${escapeHtml(doseSummary)}${dos.max_dose_capped ? ' <span class="text-amber-400">(Tavan)</span>' : ''}</td>
                <td class="py-2.5 text-[11px] text-slate-300">${escapeHtml(t.duration_days || '—')}</td>
              </tr>
            `;
          })
          .join('');

        const contraCards = (dRec.contraindicated_treatments || [])
          .map((c) => {
            const reasons = (c.contraindication_alerts || []).map((a) => `${a.title}: ${a.reason}`).join(' | ');
            return `
              <div class="p-3 rounded-lg bg-[#EF4444]/15 border border-[#EF4444]/60 text-xs">
                <div class="font-bold text-[#EF4444]">KONTRENDİKE (CRITICAL): ${escapeHtml(c.drug_name)}</div>
                <p class="text-red-200 mt-0.5 text-[11px]">${escapeHtml(reasons)}</p>
              </div>
            `;
          })
          .join('');

        return `
          <div class="p-4 rounded-xl bg-[#0B0F17] border border-[#263244] space-y-3">
            <div class="flex items-center justify-between">
              <h4 class="text-sm font-bold text-white">${escapeHtml(dRec.disease_name)} — Kilo Bazlı Dozaj</h4>
              <span class="mono text-[11px] text-slate-400">${dRec.patient_context.weight_kg} kg · ${dRec.patient_context.age_months} ay</span>
            </div>
            ${contraCards}
            <div class="overflow-x-auto">
              <table class="w-full text-left text-xs">
                <thead>
                  <tr class="text-[11px] uppercase text-slate-400">
                    <th class="pb-2">Etken Madde</th>
                    <th class="pb-2">Hesaplanan Güvenli Doz</th>
                    <th class="pb-2">Süre</th>
                  </tr>
                </thead>
                <tbody>${recRows || '<tr><td colspan="3" class="py-2 text-slate-400">Güvenli seçenek bulunamadı.</td></tr>'}</tbody>
              </table>
            </div>
          </div>
        `;
      })
      .join('');
  }

  // 4. Sekme 3: Kılavuzlar & SOAP
  const soap = rep.soap_note;
  const guidesHtml = (rep.guideline_references || [])
    .map(
      (g) => `
      <div class="p-3.5 rounded-xl bg-[#0B0F17] border border-[#263244]">
        <div class="flex flex-wrap items-center justify-between gap-2 text-[11px] mb-1">
          <span class="font-bold text-[#38BDF8]">${escapeHtml(g.disease_name || g.disease_id)} · ${escapeHtml(g.section || '')}</span>
          <span class="mono text-slate-400">${escapeHtml(g.source || '')} · Kanıt ${escapeHtml(g.evidence_level || 'A')} · Skor ${g.relevance_score}</span>
        </div>
        <p class="text-xs text-slate-300 leading-relaxed">${escapeHtml(g.content)}</p>
      </div>
    `
    )
    .join('');

  document.getElementById('cdsTab-soap').innerHTML = `
    ${
      soap
        ? `
          <div class="p-4 rounded-xl bg-[#0B0F17] border border-[#38BDF8]/40 space-y-2.5">
            <div class="flex items-center justify-between">
              <h4 class="text-xs font-bold uppercase tracking-wider text-[#38BDF8]">Otomatik SOAP Epikriz Notu</h4>
              <button type="button" onclick="copySoapPlainText()"
                class="px-2.5 py-1 rounded-lg bg-[#1F2937] hover:bg-slate-700 border border-[#263244] text-[11px] font-semibold text-white inline-flex items-center gap-1">
                <i data-lucide="copy" class="w-3 h-3 text-[#38BDF8]"></i>
                Panoya Kopyala
              </button>
            </div>
            <pre id="soapPlainPre" class="whitespace-pre-wrap text-xs mono text-slate-200 bg-[#111827] p-3 rounded-lg border border-[#263244] max-h-64 overflow-y-auto">${escapeHtml(soap.soap_plain_text)}</pre>
          </div>
        `
        : ''
    }
    <div class="space-y-2.5">
      <h4 class="text-xs font-bold uppercase tracking-wider text-slate-400">ChromaDB Pediatrik Kılavuz Dayanakları</h4>
      ${guidesHtml || '<p class="text-xs text-slate-400">Kılavuz sonucu bulunamadı.</p>'}
    </div>
  `;
  refreshIcons();
}

async function copySoapPlainText() {
  if (!state.lastCDSReport || !state.lastCDSReport.soap_note) return;
  try {
    await navigator.clipboard.writeText(state.lastCDSReport.soap_note.soap_plain_text);
    showToast('SOAP epikriz metni panoya kopyalandı.', 'success');
  } catch {
    showToast('Panoya kopyalama tarayıcı tarafından engellendi.', 'warning');
  }
}

/* ------------------------- Reçete Onayı & Ebeveyn Mesajları (Hekim) ------ */

function openApprovePlanModal() {
  document.getElementById('approvePlanModal').classList.remove('hidden');
}

function closeApprovePlanModal() {
  document.getElementById('approvePlanModal').classList.add('hidden');
}

async function submitApproveCarePlan() {
  if (!state.activeConsultationId) return;
  showLoader('Bakım planı hasta portalında yayınlanıyor...');
  try {
    const notes = document.getElementById('approveDoctorNotes').value.trim();
    await apiFetch(`/patient-portal/approve-plan/${state.activeConsultationId}`, {
      method: 'POST',
      body: JSON.stringify({
        doctor_notes: notes || null,
        is_published: true,
      }),
    });
    closeApprovePlanModal();
    showToast('Reçete ve bakım planı Hasta/Ebeveyn Portalında yayınlandı!', 'success');
  } catch (err) {
    showToast(`Onay hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

async function loadDoctorParentTrackingTab(patientId) {
  const wrap = document.getElementById('cdsTab-parent');
  try {
    const portal = await apiFetch(`/patient-portal/${patientId}`);
    const logsHtml = (portal.recent_home_logs || [])
      .map(
        (lg) => `
        <div class="p-3 rounded-lg bg-[#0B0F17] border ${lg.is_urgent_flag ? 'border-[#EF4444]/60' : 'border-[#263244]'} text-xs">
          <div class="flex items-center justify-between">
            <span class="font-semibold text-white">
              ${lg.log_type === 'temperature' ? `Ateş: ${lg.temperature_c}°C` : lg.log_type === 'medication_given' ? `İlaç: ${escapeHtml(lg.medication_name || '')} ${lg.dose_slot ? `(${escapeHtml(lg.dose_slot)})` : ''}` : `Durum: ${escapeHtml(lg.symptom_status || '')}`}
            </span>
            <span class="text-[10px] mono text-slate-400">${formatDateTR(lg.recorded_at)}</span>
          </div>
          ${lg.is_urgent_flag ? '<span class="inline-block mt-1 text-[10px] font-bold text-[#EF4444]">⚠ EVDE ACİL BELİRTİ İŞARETLENDİ</span>' : ''}
          ${lg.parent_note ? `<p class="text-slate-400 mt-1">${escapeHtml(lg.parent_note)}</p>` : ''}
        </div>
      `
      )
      .join('');

    const msgsHtml = (portal.messages || [])
      .map(
        (m) => `
        <div class="p-3.5 rounded-xl bg-[#0B0F17] border ${m.is_urgent_flag && !m.doctor_reply ? 'border-[#EF4444]/60' : 'border-[#263244]'} space-y-2 text-xs">
          <div class="flex items-center justify-between">
            <span class="font-semibold text-sky-300">Ebeveyn Sorusu ${m.is_urgent_flag ? '<span class="text-[#EF4444]">(ACİL)</span>' : ''}</span>
            <span class="text-[10px] mono text-slate-400">${formatDateTR(m.created_at)}</span>
          </div>
          <p class="text-slate-200">${escapeHtml(m.message_text)}</p>
          ${
            m.doctor_reply
              ? `<div class="p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-200"><strong>Hekim Yanıtı:</strong> ${escapeHtml(m.doctor_reply)}</div>`
              : `
                <div class="flex gap-2 pt-1">
                  <input id="replyInput-${m.id}" type="text" placeholder="Ebeveyne yanıtınızı yazın..."
                    class="flex-1 px-2.5 py-1.5 rounded-lg bg-[#111827] border border-[#263244] text-xs text-white" />
                  <button type="button" onclick="sendDoctorReply(${m.id})"
                    class="px-3 py-1.5 rounded-lg bg-[#10B981] text-[#0B0F17] font-bold text-xs">Yanıtla</button>
                </div>
              `
          }
        </div>
      `
      )
      .join('');

    wrap.innerHTML = `
      <div class="space-y-4">
        <div>
          <h4 class="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">Ebeveyn Mesajları &amp; Hekim Yanıtları</h4>
          <div class="space-y-2">${msgsHtml || '<p class="text-xs text-slate-400">Henüz ebeveyn mesajı yok.</p>'}</div>
        </div>
        <div class="pt-3 border-t border-[#263244]">
          <h4 class="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">Evde Ateş &amp; İlaç Takip Kayıtları</h4>
          <div class="space-y-2">${logsHtml || '<p class="text-xs text-slate-400">Henüz evde takip kaydı yok.</p>'}</div>
        </div>
      </div>
    `;
  } catch (err) {
    wrap.innerHTML = `<p class="text-xs text-red-400">Ebeveyn verileri alınamadı: ${escapeHtml(err.message)}</p>`;
  }
}

async function sendDoctorReply(messageId) {
  const inp = document.getElementById(`replyInput-${messageId}`);
  const text = inp ? inp.value.trim() : '';
  if (!text) return;
  showLoader('Yanıt gönderiliyor...');
  try {
    await apiFetch(`/patient-portal/messages/${messageId}/reply`, {
      method: 'POST',
      body: JSON.stringify({ doctor_reply: text }),
    });
    showToast('Yanıtınız ebeveyn portalına iletildi.', 'success');
    if (state.selectedPatient) {
      await loadDoctorParentTrackingTab(state.selectedPatient.id);
      await loadPatientsList();
    }
  } catch (err) {
    showToast(`Yanıt gönderilemedi: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

/* ------------------------- HL7 FHIR R4 & Büyüme/Aşı Modülü --------------- */

async function openFhirExportModal() {
  if (!state.selectedPatient) {
    showToast('FHIR dışa aktarımı için önce bir hasta seçiniz.', 'warning');
    return;
  }
  showLoader('HL7 FHIR R4 Bundle oluşturuluyor...');
  try {
    const bundle = await apiFetch(`/fhir/patients/${state.selectedPatient.id}/bundle`);
    state.lastFhirBundle = bundle;
    document.getElementById('fhirJsonPre').textContent = JSON.stringify(bundle, null, 2);
    document.getElementById('fhirExportModal').classList.remove('hidden');
    refreshIcons();
  } catch (err) {
    showToast(`FHIR dışa aktarım hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

function closeFhirExportModal() {
  document.getElementById('fhirExportModal').classList.add('hidden');
}

async function copyFhirJson() {
  if (!state.lastFhirBundle) return;
  try {
    await navigator.clipboard.writeText(JSON.stringify(state.lastFhirBundle, null, 2));
    showToast('HL7 FHIR R4 JSON panoya kopyalandı.', 'success');
  } catch {
    showToast('Panoya kopyalama engellendi.', 'warning');
  }
}

function downloadFhirJson() {
  if (!state.lastFhirBundle) return;
  const pid = state.selectedPatient ? state.selectedPatient.id : 'patient';
  const blob = new Blob([JSON.stringify(state.lastFhirBundle, null, 2)], { type: 'application/fhir+json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `pediatric-fhir-r4-patient-${pid}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  showToast('HL7 FHIR R4 .json dosyası indirildi.', 'success');
}

async function loadGrowthAndVaccineTab(patientId) {
  const wrap = document.getElementById('cdsTab-growth');
  if (!wrap) return;
  try {
    const g = await apiFetch(`/growth/patients/${patientId}/summary`);
    const pct = g.percentiles || {};
    const m = g.measurements || {};
    const vac = g.vaccines || {};

    const wRisk = (pct.weight_percentile_short === '<3' || pct.weight_percentile_short === '>97');
    const hRisk = (pct.height_percentile_short === '<3');

    const dueHtml = (vac.due_now || [])
      .map(
        (v) => `
        <div class="p-2.5 rounded-lg bg-amber-500/15 border border-amber-500/40 text-xs flex items-center justify-between gap-2">
          <div>
            <span class="font-bold text-amber-200">${escapeHtml(v.name)}</span>
            <p class="text-[11px] text-amber-100/80">${escapeHtml(v.notes)}</p>
          </div>
          <span class="mono text-[10px] px-2 py-0.5 rounded bg-amber-500/20 text-amber-200 shrink-0">${v.due_month}. ay</span>
        </div>
      `
      )
      .join('');

    const upcomingHtml = (vac.upcoming || [])
      .map(
        (v) => `
        <div class="p-2.5 rounded-lg bg-[#0B0F17] border border-[#263244] text-xs flex items-center justify-between gap-2">
          <div>
            <span class="font-semibold text-white">${escapeHtml(v.name)}</span>
            <p class="text-[11px] text-slate-400">${escapeHtml(v.notes)}</p>
          </div>
          <span class="mono text-[10px] px-2 py-0.5 rounded bg-[#1F2937] text-[#38BDF8] shrink-0">${v.due_month}. ay</span>
        </div>
      `
      )
      .join('');

    const completedHtml = (vac.completed_expected || [])
      .map(
        (v) => `<span class="px-2 py-1 rounded-md bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-[11px] mono">✓ ${escapeHtml(v.code)} (${v.due_month}. ay)</span>`
      )
      .join('');

    wrap.innerHTML = `
      <div class="space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div class="p-4 rounded-xl bg-[#0B0F17] border ${wRisk ? 'border-[#EF4444]/60' : 'border-[#263244]'}">
            <p class="text-[11px] uppercase text-slate-400 font-semibold">Yaşa Göre Ağırlık (WHO / Neyzi)</p>
            <p class="text-lg font-bold mono text-white mt-1">${m.weight_kg ? `${m.weight_kg} kg` : 'Ölçüm yok'} <span class="text-xs font-normal text-slate-400">(P50: ${pct.weight_reference_p50_kg} kg)</span></p>
            <p class="text-xs font-semibold mt-1 ${wRisk ? 'text-[#EF4444]' : 'text-[#10B981]'}">${escapeHtml(pct.weight_percentile_band)}</p>
          </div>
          <div class="p-4 rounded-xl bg-[#0B0F17] border ${hRisk ? 'border-[#F59E0B]/60' : 'border-[#263244]'}">
            <p class="text-[11px] uppercase text-slate-400 font-semibold">Yaşa Göre Boy (WHO / Neyzi)</p>
            <p class="text-lg font-bold mono text-white mt-1">${m.height_cm ? `${m.height_cm} cm` : 'Ölçüm yok'} <span class="text-xs font-normal text-slate-400">(P50: ${pct.height_reference_p50_cm} cm)</span></p>
            <p class="text-xs font-semibold mt-1 ${hRisk ? 'text-[#F59E0B]' : 'text-[#10B981]'}">${escapeHtml(pct.height_percentile_band)}</p>
          </div>
        </div>

        <div class="p-3.5 rounded-xl bg-sky-500/10 border border-sky-500/30 text-xs text-sky-100">
          <strong>Gelişim Değerlendirmesi${m.bmi ? ` (VKİ: ${m.bmi})` : ''}:</strong> ${escapeHtml(g.growth_alert)}
        </div>

        <div class="space-y-2">
          <h4 class="text-xs font-bold uppercase tracking-wider text-amber-300">Bu Dönem Kontrol / Yapılması Gereken Aşılar</h4>
          ${dueHtml || '<p class="text-xs text-slate-400">Bu ay için acil aşı dozu görünmüyor.</p>'}
        </div>

        <div class="space-y-2">
          <h4 class="text-xs font-bold uppercase tracking-wider text-slate-400">Yaklaşan Aşılar (T.C. Sağlık Bakanlığı Takvimi)</h4>
          <div class="space-y-1.5">${upcomingHtml || '<p class="text-xs text-slate-400">Yaklaşan rutin pediatrik aşı bulunmuyor.</p>'}</div>
        </div>

        <div class="space-y-2 pt-2 border-t border-[#263244]">
          <h4 class="text-xs font-bold uppercase tracking-wider text-slate-400">Tamamlanmış Olması Beklenen Aşılar (Karttan Doğrulayın)</h4>
          <div class="flex flex-wrap gap-1.5">${completedHtml || '<span class="text-xs text-slate-400">—</span>'}</div>
        </div>
      </div>
    `;
  } catch (err) {
    wrap.innerHTML = `<p class="text-xs text-red-400">Büyüme ve aşı verisi alınamadı: ${escapeHtml(err.message)}</p>`;
  }
}

/* ==========================================================================
   GÖRÜNÜM 2: HASTA & EBEVEYN PORTALI (SADECE YETKİLİ HASTA)
   ========================================================================== */

async function loadParentPortalData() {
  if (!state.profile || !state.profile.allowed_patient_id) {
    showToast('Geçersiz ebeveyn oturumu.', 'error');
    logoutToAuth();
    return;
  }

  const pid = state.profile.allowed_patient_id;
  showLoader('Hasta portalı verileri yükleniyor...');
  try {
    const data = await apiFetch(`/patient-portal/${pid}`);
    state.parentPortalData = data;
    renderParentPortal(data);
  } catch (err) {
    showToast(`Portal yüklenemedi: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

function renderParentPortal(data) {
  const p = data.patient;
  const c = data.latest_consultation_summary;
  const plan = data.approved_care_plan;

  document.getElementById('parentHeaderSub').textContent =
    `${p.full_name} · ${p.age_display} · Erişim Kodu: ${state.profile.access_code || '#' + p.patient_id}`;

  // 1. Özet Kartı
  const triageBadge = c
    ? c.triage_color === 'Kırmızı'
      ? 'bg-red-500/20 border-red-500/50 text-[#EF4444]'
      : c.triage_color === 'Sarı'
      ? 'bg-amber-500/20 border-amber-500/50 text-[#F59E0B]'
      : 'bg-emerald-500/20 border-emerald-500/50 text-[#10B981]'
    : 'bg-[#1F2937] border-[#263244] text-slate-300';

  document.getElementById('parentSummaryCard').innerHTML = `
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div class="space-y-1.5">
        <div class="flex flex-wrap items-center gap-2">
          <h2 class="text-xl font-bold text-white">${escapeHtml(p.full_name)}</h2>
          <span class="mono text-xs px-2.5 py-0.5 rounded-full bg-[#1F2937] border border-[#263244] text-slate-300">${escapeHtml(p.age_display)} · ${p.weight_kg ? `${p.weight_kg} kg` : 'Kilo belirtilmemiş'}</span>
          ${p.has_allergy_alert ? `<span class="text-xs font-bold px-2.5 py-0.5 rounded-full bg-red-500/20 border border-red-500/50 text-[#EF4444]">ALERJİ: ${escapeHtml(p.known_allergies.join(', '))}</span>` : ''}
        </div>
        ${
          c
            ? `
              <p class="text-sm text-slate-300"><strong>Son Muayene (${formatDateTR(c.date)}):</strong> ${escapeHtml(c.chief_complaint || '')}</p>
              <p class="text-xs text-slate-400 leading-relaxed">${escapeHtml(c.triage_parent_message)}</p>
              ${c.multimodal_parent_summary ? `<p class="text-xs text-[#38BDF8]">${escapeHtml(c.multimodal_parent_summary)}</p>` : ''}
            `
            : '<p class="text-xs text-slate-400">Henüz kayıtlı muayene özeti bulunmuyor.</p>'
        }
      </div>
      ${
        c
          ? `<div class="px-3.5 py-2 rounded-xl border ${triageBadge} text-xs font-bold">${escapeHtml(c.triage_status_label)}</div>`
          : ''
      }
    </div>
  `;

  // 2. Onaylı Reçete & Etkileşimli İlaç Takvimi
  const planWrap = document.getElementById('parentCarePlanContainer');
  if (!plan) {
    planWrap.innerHTML = `<div class="p-4 rounded-xl bg-[#0B0F17] border border-[#263244] text-xs text-slate-400">Doktorunuz henüz bu muayene için onaylı bakım planı yayınlamadı.</div>`;
  } else {
    const medsHtml = (plan.approved_medications || [])
      .map(
        (m) => `
        <div class="p-4 rounded-xl bg-[#0B0F17] border border-[#263244] space-y-2.5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h4 class="text-sm font-bold text-white">${escapeHtml(m.drug_name)}</h4>
              <p class="text-xs mono text-[#10B981]">${escapeHtml(m.daily_dose)} · Tek Doz: ${escapeHtml(m.single_dose)} (${escapeHtml(m.route)})</p>
            </div>
            <div class="flex flex-wrap gap-1.5">
              <button type="button" onclick="logMedicationGiven('${escapeHtml(m.drug_name)}', 'Sabah')"
                class="px-2.5 py-1.5 rounded-lg bg-[#10B981]/15 hover:bg-[#10B981]/30 border border-[#10B981]/50 text-[#10B981] text-[11px] font-bold transition">
                ✓ İçirildi — Sabah
              </button>
              <button type="button" onclick="logMedicationGiven('${escapeHtml(m.drug_name)}', 'Akşam')"
                class="px-2.5 py-1.5 rounded-lg bg-[#38BDF8]/15 hover:bg-[#38BDF8]/30 border border-[#38BDF8]/50 text-[#38BDF8] text-[11px] font-bold transition">
                ✓ İçirildi — Akşam
              </button>
            </div>
          </div>
          <p class="text-xs text-slate-300">${escapeHtml(m.parent_instruction)}</p>
        </div>
      `
      )
      .join('');

    const contraHtml = (plan.contraindication_warnings || [])
      .map(
        (cw) => `
        <div class="p-3.5 rounded-xl bg-[#EF4444]/15 border border-[#EF4444]/60 text-xs">
          <div class="font-bold text-[#EF4444]">KESİNLİKLE KULLANILMAMALI: ${escapeHtml(cw.drug_name)}</div>
          <p class="text-red-200 mt-0.5">${escapeHtml(cw.reason)}</p>
        </div>
      `
      )
      .join('');

    planWrap.innerHTML = `
      ${plan.doctor_notes ? `<div class="p-3.5 rounded-xl bg-sky-500/10 border border-sky-500/30 text-xs text-sky-100"><strong>Doktor Notu:</strong> ${escapeHtml(plan.doctor_notes)}</div>` : ''}
      ${contraHtml}
      <div class="space-y-2.5">${medsHtml}</div>
    `;
  }

  // 3. Acil Uyarılar
  document.getElementById('parentWarningSignsList').innerHTML = (data.emergency_warning_signs || [])
    .map((w) => `<li>${escapeHtml(w)}</li>`)
    .join('');

  // 4. Evde Takip Kayıtları
  const logsEl = document.getElementById('parentRecentLogsList');
  const logs = data.recent_home_logs || [];
  logsEl.innerHTML =
    logs.length === 0
      ? '<p class="text-xs text-slate-400">Henüz evde kayıt eklenmedi.</p>'
      : logs
          .map(
            (lg) => `
          <div class="p-2.5 rounded-lg bg-[#0B0F17] border ${lg.is_urgent_flag ? 'border-[#EF4444]/60' : 'border-[#263244]'} text-xs">
            <div class="flex items-center justify-between">
              <span class="font-semibold text-white">
                ${lg.log_type === 'temperature' ? `🌡 Ateş: ${lg.temperature_c}°C` : lg.log_type === 'medication_given' ? `💊 ${escapeHtml(lg.medication_name || '')} ${lg.dose_slot ? `(${escapeHtml(lg.dose_slot)})` : ''}` : `📋 Durum: ${escapeHtml(lg.symptom_status || '')}`}
              </span>
              <span class="text-[10px] mono text-slate-400">${formatDateTR(lg.recorded_at)}</span>
            </div>
            ${lg.parent_note ? `<p class="text-[11px] text-slate-400 mt-0.5">${escapeHtml(lg.parent_note)}</p>` : ''}
          </div>
        `
          )
          .join('');

  // 5. Mesajlar
  const msgsEl = document.getElementById('parentMessagesList');
  const msgs = data.messages || [];
  msgsEl.innerHTML =
    msgs.length === 0
      ? '<p class="text-xs text-slate-400">Henüz doktorunuza mesaj göndermediniz.</p>'
      : msgs
          .map(
            (m) => `
          <div class="p-3 rounded-lg bg-[#0B0F17] border border-[#263244] text-xs space-y-1.5">
            <div class="flex items-center justify-between">
              <span class="font-semibold text-slate-200">Sorunuz</span>
              <span class="text-[10px] mono text-slate-400">${formatDateTR(m.created_at)}</span>
            </div>
            <p class="text-slate-300">${escapeHtml(m.message_text)}</p>
            ${
              m.doctor_reply
                ? `<div class="p-2 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-200"><strong>Doktor Yanıtı:</strong> ${escapeHtml(m.doctor_reply)}</div>`
                : '<span class="text-[10px] text-amber-400">Doktor yanıtı bekleniyor...</span>'
            }
          </div>
        `
          )
          .join('');

  refreshIcons();
}

async function logMedicationGiven(drugName, doseSlot) {
  const pid = state.profile.allowed_patient_id;
  const cid = state.parentPortalData?.latest_consultation_summary?.consultation_id || null;
  showLoader('İlaç dozu kaydediliyor...');
  try {
    await apiFetch(`/patient-portal/${pid}/home-logs`, {
      method: 'POST',
      body: JSON.stringify({
        consultation_id: cid,
        log_type: 'medication_given',
        medication_name: drugName,
        dose_slot: doseSlot,
        symptom_status: 'same',
        parent_note: `${doseSlot} dozu ebeveyn tarafından işaretlendi.`,
      }),
    });
    showToast(`${drugName} (${doseSlot}) içirildi olarak kaydedildi.`, 'success');
    await loadParentPortalData();
  } catch (err) {
    showToast(`Kayıt hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

async function sendUrgentHomeFlag() {
  const pid = state.profile.allowed_patient_id;
  const cid = state.parentPortalData?.latest_consultation_summary?.consultation_id || null;
  const checked = document.getElementById('parentUrgentToggle').checked;
  if (!checked) {
    showToast('Önce "Evde Acil Belirti Var" kutusunu işaretleyiniz.', 'warning');
    return;
  }
  showLoader('Acil durum doktor ekranına bildiriliyor...');
  try {
    await apiFetch(`/patient-portal/${pid}/home-logs`, {
      method: 'POST',
      body: JSON.stringify({
        consultation_id: cid,
        log_type: 'symptom_update',
        symptom_status: 'worsening',
        is_urgent_flag: true,
        parent_note: 'Ebeveyn evde acil uyarı belirtisi bildirdi!',
      }),
    });
    document.getElementById('parentUrgentToggle').checked = false;
    showToast('Acil bildirim doktorun ekranına kırmızı uyarı olarak iletildi.', 'warning');
    await loadParentPortalData();
  } catch (err) {
    showToast(`Bildirim hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

async function handleParentFeverLog(event) {
  event.preventDefault();
  const pid = state.profile.allowed_patient_id;
  const cid = state.parentPortalData?.latest_consultation_summary?.consultation_id || null;
  const temp = parseFloat(document.getElementById('parentTempInput').value);
  const statusVal = document.getElementById('parentStatusInput').value;
  const note = document.getElementById('parentLogNoteInput').value.trim();

  showLoader('Ateş kaydı ekleniyor...');
  try {
    await apiFetch(`/patient-portal/${pid}/home-logs`, {
      method: 'POST',
      body: JSON.stringify({
        consultation_id: cid,
        log_type: 'temperature',
        temperature_c: temp,
        symptom_status: statusVal,
        is_urgent_flag: temp >= 39.5 || statusVal === 'worsening',
        parent_note: note || null,
      }),
    });
    document.getElementById('parentLogNoteInput').value = '';
    showToast(`Ateş kaydı (${temp}°C) eklendi.`, 'success');
    await loadParentPortalData();
  } catch (err) {
    showToast(`Kayıt hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

async function handleParentMediaUpload(event) {
  event.preventDefault();
  const pid = state.profile.allowed_patient_id;
  const subtype = document.getElementById('parentMediaSubtype').value;
  const fileInp = document.getElementById('parentMediaFile');
  const file = fileInp.files[0];
  if (!file) return;

  showLoader('Medya doktorun ekranına yükleniyor...');
  try {
    const fd = new FormData();
    fd.append('modality_subtype', subtype);
    fd.append('file', file);
    const res = await apiFetch(`/patient-portal/${pid}/upload-media`, {
      method: 'POST',
      body: fd,
    });
    fileInp.value = '';
    showToast(`Dosya yüklendi ve Konsültasyon #${res.consultation_id} kaydına bağlandı.`, 'success');
    await loadParentPortalData();
  } catch (err) {
    showToast(`Yükleme hatası: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

async function handleParentSendMessage(event) {
  event.preventDefault();
  const pid = state.profile.allowed_patient_id;
  const cid = state.parentPortalData?.latest_consultation_summary?.consultation_id || null;
  const inp = document.getElementById('parentMessageInput');
  const text = inp.value.trim();
  if (!text) return;

  showLoader('Mesaj gönderiliyor...');
  try {
    await apiFetch(`/patient-portal/${pid}/messages`, {
      method: 'POST',
      body: JSON.stringify({
        consultation_id: cid,
        message_text: text,
        is_urgent_flag: false,
      }),
    });
    inp.value = '';
    showToast('Sorunuz doktorunuza iletildi.', 'success');
    await loadParentPortalData();
  } catch (err) {
    showToast(`Mesaj gönderilemedi: ${err.message}`, 'error');
  } finally {
    hideLoader();
  }
}

/* ------------------------- Uygulama Başlangıcı --------------------------- */

document.addEventListener('DOMContentLoaded', async () => {
  refreshIcons();
  await checkSystemHealth();
  await routeByRole();
});
