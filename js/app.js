/* Career AI Navigator - Main App JS */
const API = '/api';
let currentAnalysis = null;
let scoreChartInst = null;

// ---- AUTH ----
function getToken() { return localStorage.getItem('token'); }
function authHeaders() { return {'Content-Type':'application/json','Authorization':'Bearer '+getToken()}; }

async function apiFetch(path, opts={}) {
  const res = await fetch(API+path, {
    credentials: 'include', ...opts,
    headers: {...authHeaders(), ...(opts.headers||{})}
  });
  if (res.status === 401) { logout(); return null; }
  return res;
}

function logout() {
  localStorage.clear();
  fetch(API+'/auth/logout',{method:'POST',credentials:'include'});
  window.location.href='/login.html';
}

// ---- INIT ----
document.addEventListener('DOMContentLoaded', async function() {
  if (!getToken()) { window.location.href='/login.html'; return; }
  applyTheme();
  const name = localStorage.getItem('userName') || 'User';
  document.getElementById('userNameEl').textContent = name;
  document.getElementById('welcomeName').textContent = name;
  document.getElementById('avatarEl').textContent = name[0].toUpperCase();
  document.getElementById('settingName').value = name;
  document.getElementById('settingEmail').value = localStorage.getItem('userEmail') || '';
  loadStats();
  loadRecentAnalyses();
  loadBlogs();
});

// ---- THEME ----
function applyTheme() {
  if (localStorage.getItem('darkMode')==='false') document.body.classList.remove('dark-off');
  const icon = document.getElementById('themeIcon');
  if (icon) icon.className = 'fa-solid fa-moon';
}
function toggleTheme() {
  const icon = document.getElementById('themeIcon');
  const isDark = document.body.style.getPropertyValue('--bg') === '#f8fafc';
  if (isDark) {
    document.body.style.removeProperty('--bg');document.body.style.removeProperty('--bg2');document.body.style.removeProperty('--bg3');document.body.style.removeProperty('--text');document.body.style.removeProperty('--text2');
    if(icon) icon.className='fa-solid fa-moon';
    localStorage.setItem('darkMode','true');
  } else {
    document.body.style.setProperty('--bg','#f8fafc');document.body.style.setProperty('--bg2','#ffffff');document.body.style.setProperty('--bg3','#e2e8f0');document.body.style.setProperty('--text','#0f172a');document.body.style.setProperty('--text2','#64748b');
    if(icon) icon.className='fa-solid fa-sun';
    localStorage.setItem('darkMode','false');
  }
}

// ---- NAVIGATION ----
function showSection(id) {
  document.querySelectorAll('.section').forEach(s=>s.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n=>n.classList.remove('active'));
  document.getElementById('sec-'+id).classList.add('active');
  document.querySelectorAll('.nav-item').forEach(n=>{ if(n.getAttribute('onclick')&&n.getAttribute('onclick').includes("'"+id+"'")) n.classList.add('active'); });
  const titles = {dashboard:'Dashboard',analyzer:'Resume Analyzer',skillgap:'Skill Gap',analytics:'Analytics',blogs:'Blog',settings:'Settings'};
  document.getElementById('pageTitle').textContent = titles[id]||id;
  document.getElementById('profileMenu').classList.remove('open');
  document.getElementById('notifyBox').classList.remove('open');
  if (id==='analytics') loadAnalytics();
  if (id==='blogs') loadBlogs();
}

function toggleSidebar() {
  const sb = document.getElementById('sidebar');
  const mc = document.getElementById('mainContent');
  sb.classList.toggle('collapsed');
  mc.classList.toggle('expanded');
}
function toggleMenu() { document.getElementById('profileMenu').classList.toggle('open'); document.getElementById('notifyBox').classList.remove('open'); }
function toggleNotify() { document.getElementById('notifyBox').classList.toggle('open'); document.getElementById('profileMenu').classList.remove('open'); }
function clearNotify() { document.getElementById('notifyList').innerHTML='<div class="notify-empty">No notifications yet</div>'; document.getElementById('notifyBadge').style.display='none'; }
document.addEventListener('click', function(e){ if(!e.target.closest('.profile-menu')&&!e.target.closest('.notify-wrapper')){ document.getElementById('profileMenu').classList.remove('open'); document.getElementById('notifyBox').classList.remove('open'); } });

// ---- SEARCH ----
document.getElementById('searchInput').addEventListener('input', function() {
  const q = this.value.trim().toLowerCase();
  if (!q) return;
  const map = {
    'dashboard':'dashboard','resume':'analyzer','analyze':'analyzer','analyzer':'analyzer',
    'skill':'skillgap','gap':'skillgap','analytics':'analytics','chart':'analytics',
    'blog':'blogs','write':'blogs','settings':'settings','profile':'settings'
  };
  for (const [key, section] of Object.entries(map)) {
    if (q.includes(key)) { showSection(section); this.value=''; return; }
  }
});
document.getElementById('searchInput').addEventListener('keydown', function(e) {
  if (e.key === 'Escape') this.value = '';
});

// ---- STATS ----
async function loadStats() {
  const res = await apiFetch('/analysis/stats');
  if (!res) return;
  const d = await res.json();
  document.getElementById('statTotal').textContent = d.total||0;
  document.getElementById('statBest').textContent = d.bestScore||0;
  document.getElementById('statAvg').textContent = d.avgScore||0;
  const br = await apiFetch('/blogs');
  if (br) { const bd=await br.json(); document.getElementById('statBlogs').textContent=bd.blogs?.length||0; }
}

async function loadRecentAnalyses() {
  const res = await apiFetch('/analysis/history');
  if (!res) return;
  const d = await res.json();
  const el = document.getElementById('recentList');
  if (!d.analyses||!d.analyses.length) { el.innerHTML='<div style="color:var(--text2);font-size:14px">No analyses yet.</div>'; return; }
  el.innerHTML = d.analyses.slice(0,5).map(a=>`
    <div style="display:flex;align-items:center;justify-content:space-between;padding:10px 0;border-bottom:1px solid var(--bg3)">
      <div><div style="font-size:14px;font-weight:500">${a.targetRole||'General'} — ${a.targetIndustry||''}</div><div style="font-size:12px;color:var(--text2)">${new Date(a.createdAt).toLocaleDateString()}</div></div>
      <div style="font-size:22px;font-weight:700;color:${a.overallScore>=70?'var(--green)':a.overallScore>=50?'var(--yellow)':'var(--red)'}">${a.overallScore}</div>
    </div>`).join('');
}

// ---- RESUME ANALYZER ----
let resumeText = '';

function handleFile(file) {
  if (!file) return;
  const info = document.getElementById('fileInfo');
  info.style.display='block';
  info.innerHTML=`<i class="fa-solid fa-file"></i> ${file.name} (${(file.size/1024).toFixed(1)} KB) <span style="color:var(--yellow)">Extracting text...</span>`;
  if (file.name.endsWith('.txt')) {
    const reader = new FileReader();
    reader.onload = e => { resumeText=e.target.result; info.innerHTML=`<i class="fa-solid fa-check" style="color:var(--green)"></i> ${file.name} — Ready`; document.getElementById('analyzeBtn').disabled=false; };
    reader.readAsText(file);
  } else if (file.name.endsWith('.pdf')) {
    const reader = new FileReader();
    reader.onload = async e => {
      try {
        pdfjsLib.GlobalWorkerOptions.workerSrc='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
        const pdf = await pdfjsLib.getDocument({data:e.target.result}).promise;
        let text='';
        for (let i=1;i<=pdf.numPages;i++) { const page=await pdf.getPage(i); const content=await page.getTextContent(); text+=content.items.map(s=>s.str).join(' ')+'\n'; }
        resumeText=text;
        info.innerHTML=`<i class="fa-solid fa-check" style="color:var(--green)"></i> ${file.name} — ${pdf.numPages} pages extracted`;
        document.getElementById('analyzeBtn').disabled=false;
      } catch(err) { info.innerHTML=`<i class="fa-solid fa-xmark" style="color:var(--red)"></i> PDF error: ${err.message}`; }
    };
    reader.readAsArrayBuffer(file);
  } else if (file.name.endsWith('.docx')) {
    const reader = new FileReader();
    reader.onload = e => {
      mammoth.extractRawText({arrayBuffer:e.target.result}).then(r=>{ resumeText=r.value; info.innerHTML=`<i class="fa-solid fa-check" style="color:var(--green)"></i> ${file.name} — Ready`; document.getElementById('analyzeBtn').disabled=false; }).catch(err=>{ info.innerHTML=`<i class="fa-solid fa-xmark" style="color:var(--red)"></i> DOCX error`; });
    };
    reader.readAsArrayBuffer(file);
  } else { info.innerHTML='<i class="fa-solid fa-xmark" style="color:var(--red)"></i> Unsupported format. Use PDF, DOCX or TXT.'; }
}

function handleDrop(e) {
  e.preventDefault();
  document.getElementById('uploadArea').classList.remove('drag');
  const file = e.dataTransfer.files[0];
  if (file) handleFile(file);
}

async function analyzeResume() {
  if (!resumeText) return;
  const btn = document.getElementById('analyzeBtn');
  btn.disabled=true; btn.innerHTML='<i class="fa-solid fa-spinner fa-spin"></i> Analyzing...';
  try {
    const res = await apiFetch('/ai-analysis/analyze',{
      method:'POST',
      body: JSON.stringify({
        resumeText, targetRole:document.getElementById('targetRole').value||'General',
        targetIndustry:document.getElementById('targetIndustry').value||'General',
        expLevel:document.getElementById('expLevel').value
      })
    });
    if (!res) return;
    const d = await res.json();
    if (!res.ok) { alert(d.detail||'Analysis failed'); btn.disabled=false; btn.innerHTML='<i class="fa-solid fa-wand-magic-sparkles"></i> Analyze with AI'; return; }
    currentAnalysis = d.result;
    renderResults(d.result);
    document.getElementById('analysisResults').style.display='block';
    document.getElementById('analysisResults').scrollIntoView({behavior:'smooth'});
    updateSkillGapSection(d.result);
  } catch(err) { alert('Error: '+err.message); }
  btn.disabled=false; btn.innerHTML='<i class="fa-solid fa-wand-magic-sparkles"></i> Analyze with AI';
}

function renderResults(r) {
  // Score circle
  const score = r.overall_score||0;
  document.getElementById('scoreNum').textContent=score;
  const arc = document.getElementById('scoreArc');
  const circumference = 314;
  arc.style.strokeDashoffset = circumference - (score/100)*circumference;
  arc.style.stroke = score>=70?'var(--green)':score>=50?'var(--yellow)':'var(--red)';
  document.getElementById('scoreSummary').textContent = r.summary||'';

  // Breakdown
  const bg = document.getElementById('breakdownGrid');
  bg.innerHTML = (r.score_breakdown||[]).map(b=>`
    <div class="breakdown-item">
      <div class="breakdown-name">${b.category}</div>
      <div class="breakdown-score">${b.score}<span style="font-size:13px;color:var(--text2)">/${b.max}</span></div>
      <div class="progress-bar"><div class="progress-fill" style="width:${b.score}%"></div></div>
    </div>`).join('');

  // Issues
  document.getElementById('issuesList').innerHTML = (r.top_issues||[]).map(i=>`
    <div class="issue-item ${i.severity}">
      <div class="issue-title">${i.title}<span class="severity-badge sev-${i.severity}">${i.severity}</span></div>
      <div class="issue-detail">${i.detail}</div>
      ${i.fix_time?`<div style="font-size:12px;color:var(--text2);margin-top:4px"><i class="fa-solid fa-clock"></i> ${i.fix_time}</div>`:''}
    </div>`).join('');

  // ATS
  const ats = r.ats_report||{};
  document.getElementById('atsReport').innerHTML=`
    <div style="margin-bottom:12px"><div style="font-size:28px;font-weight:700;color:${ats.keyword_coverage_pct>=70?'var(--green)':ats.keyword_coverage_pct>=50?'var(--yellow)':'var(--red)'}">${ats.keyword_coverage_pct||0}%</div><div style="font-size:13px;color:var(--text2)">ATS Coverage</div></div>
    <div class="progress-bar" style="margin-bottom:12px"><div class="progress-fill" style="width:${ats.keyword_coverage_pct||0}%"></div></div>
    <div style="font-size:13px;color:var(--text2);margin-bottom:8px">${ats.advice||''}</div>
    <div style="font-size:12px;color:var(--green);margin-bottom:4px">Present: ${(ats.keywords_present||[]).slice(0,5).join(', ')}</div>
    <div style="font-size:12px;color:var(--red)">Missing: ${(ats.keywords_missing||[]).slice(0,5).join(', ')}</div>`;

  // Improvements
  const imp = r.improvements||{};
  const cats = Object.entries(imp).filter(([k,v])=>Array.isArray(v)&&v.length);
  document.getElementById('improvementsList').innerHTML = cats.map(([k,v])=>`
    <div style="margin-bottom:14px">
      <div style="font-size:13px;font-weight:600;color:var(--accent);text-transform:capitalize;margin-bottom:6px">${k}</div>
      <ul style="padding-left:18px">${v.map(i=>`<li style="font-size:13px;color:var(--text2);margin-bottom:4px">${i}</li>`).join('')}</ul>
    </div>`).join('');
}

function updateSkillGapSection(r) {
  const sg = r.skill_gap||{};
  const el = document.getElementById('skillGapFull');
  el.innerHTML=`
    <div class="card"><div class="card-title"><i class="fa-solid fa-check-circle" style="color:var(--green)"></i> Skills You Have</div><div class="skill-tags">${(sg.have||[]).map(s=>`<span class="skill-tag skill-have">${s}</span>`).join('')||'<span style="color:var(--text2);font-size:13px">None detected</span>'}</div></div>
    <div class="card"><div class="card-title"><i class="fa-solid fa-xmark-circle" style="color:var(--red)"></i> Missing Skills</div><div class="skill-tags">${(sg.missing||[]).map(s=>`<span class="skill-tag skill-miss">${s}</span>`).join('')||'<span style="color:var(--text2);font-size:13px">None — Great!</span>'}</div></div>
    <div class="card"><div class="card-title"><i class="fa-solid fa-graduation-cap" style="color:var(--yellow)"></i> Recommended Learning</div><div class="skill-tags">${(sg.recommended_courses||[]).map(s=>`<span class="skill-tag skill-rec">${s}</span>`).join('')||'<span style="color:var(--text2);font-size:13px">Keep building!</span>'}</div></div>`;
}

async function saveAnalysis() {
  if (!currentAnalysis) return;
  const btn = document.querySelector('[onclick="saveAnalysis()"]');
  if (btn) { btn.disabled=true; btn.innerHTML='<i class="fa-solid fa-spinner fa-spin"></i> Saving...'; }
  const res = await apiFetch('/analysis',{
    method:'POST',
    body: JSON.stringify({
      resumeText, result:currentAnalysis,
      targetRole:document.getElementById('targetRole').value||'General',
      targetIndustry:document.getElementById('targetIndustry').value||'General',
      expLevel:document.getElementById('expLevel').value
    })
  });
  if (btn) { btn.disabled=false; btn.innerHTML='<i class="fa-solid fa-floppy-disk"></i> Save Analysis'; }
  if (res&&res.ok) {
    alert('Analysis saved! Check Analytics section to see your progress.');
    loadStats();
    loadRecentAnalyses();
  } else {
    alert('Save failed. Please try again.');
  }
}

// ---- ANALYTICS ----
async function loadAnalytics() {
  const [sr, hr] = await Promise.all([apiFetch('/analysis/stats'), apiFetch('/analysis/history')]);
  if (!sr||!hr) return;
  const stats=await sr.json(); const hist=await hr.json();
  document.getElementById('aTotal').textContent=stats.total||0;
  document.getElementById('aBest').textContent=stats.bestScore||0;
  document.getElementById('aAvg').textContent=stats.avgScore||0;
  const analyses = hist.analyses||[];
  if (analyses.length) {
    const labels=analyses.map(a=>new Date(a.createdAt).toLocaleDateString()).reverse();
    const scores=analyses.map(a=>a.overallScore).reverse();
    if (scoreChartInst) scoreChartInst.destroy();
    const ctx=document.getElementById('scoreChart').getContext('2d');
    scoreChartInst=new Chart(ctx,{type:'line',data:{labels,datasets:[{label:'Score',data:scores,borderColor:'#818cf8',backgroundColor:'rgba(129,140,248,0.1)',fill:true,tension:0.4,pointBackgroundColor:'#818cf8'}]},options:{responsive:true,scales:{y:{min:0,max:100,grid:{color:'rgba(255,255,255,0.05)'},ticks:{color:'#94a3b8'}},x:{grid:{color:'rgba(255,255,255,0.05)'},ticks:{color:'#94a3b8'}}},plugins:{legend:{labels:{color:'#94a3b8'}}}}});
    document.getElementById('allAnalyses').innerHTML=analyses.map(a=>`
      <div style="display:flex;align-items:center;justify-content:space-between;padding:12px 0;border-bottom:1px solid var(--bg3)">
        <div><div style="font-size:14px;font-weight:500">${a.targetRole||'General'}</div><div style="font-size:12px;color:var(--text2)">${new Date(a.createdAt).toLocaleString()}</div></div>
        <div style="font-size:22px;font-weight:700;color:${a.overallScore>=70?'var(--green)':a.overallScore>=50?'var(--yellow)':'var(--red)'}">${a.overallScore}</div>
      </div>`).join('');
  }
}

// ---- BLOGS ----
async function loadBlogs() {
  const res = await apiFetch('/blogs');
  if (!res) return;
  const d = await res.json();
  _blogsCache = d.blogs || [];
  const grid = document.getElementById('blogGrid');
  if (!_blogsCache.length) { grid.innerHTML='<div style="color:var(--text2)">No blogs yet. Be the first to write one!</div>'; return; }
  grid.innerHTML = _blogsCache.map(b=>`
    <div class="blog-card" onclick="openBlog('${b._id}')" style="cursor:pointer">
      <div class="blog-cat">${b.category||'General'}</div>
      <div class="blog-title">${b.title}</div>
      <div class="blog-excerpt">${b.content.substring(0,120)}...</div>
      <div class="blog-footer">
        <span><i class="fa-solid fa-user"></i> ${b.authorName}</span>
        <div style="display:flex;gap:10px;align-items:center">
          <span style="cursor:pointer" onclick="event.stopPropagation();likeBlog('${b._id}',this)"><i class="fa-solid fa-heart" style="color:var(--red)"></i> ${b.likes?.length||0}</span>
          ${b.authorId===localStorage.getItem('userId')?`<span style="cursor:pointer;color:var(--red)" onclick="event.stopPropagation();deleteBlog('${b._id}')"><i class="fa-solid fa-trash"></i></span>`:''}
          <span style="color:var(--accent);font-size:12px"><i class="fa-solid fa-book-open"></i> Read</span>
        </div>
      </div>
    </div>`).join('');
}

async function publishBlog() {
  const title=document.getElementById('blogTitle').value.trim();
  const content=document.getElementById('blogContent').value.trim();
  const category=document.getElementById('blogCategory').value;
  const errEl=document.getElementById('blogErr');
  if (!title||!content) { errEl.textContent='Title and content required'; errEl.style.display='block'; return; }
  errEl.style.display='none';
  const res=await apiFetch('/blogs',{method:'POST',body:JSON.stringify({title,content,category})});
  if (res&&res.ok) { document.getElementById('blogTitle').value=''; document.getElementById('blogContent').value=''; loadBlogs(); }
  else { const d=await res?.json(); errEl.textContent=d?.detail||'Publish failed'; errEl.style.display='block'; }
}

async function generateBlogAI() {
  const title=document.getElementById('blogTitle').value.trim();
  const category=document.getElementById('blogCategory').value;
  const errEl=document.getElementById('blogErr');
  if (!title) { errEl.textContent='Enter a title first'; errEl.style.display='block'; return; }
  errEl.style.display='none';
  const btn=document.getElementById('blogAIBtn');
  btn.disabled=true; btn.innerHTML='<i class="fa-solid fa-spinner fa-spin"></i> Generating...';
  const res=await apiFetch('/ai-analysis/generate-blog',{method:'POST',body:JSON.stringify({title,category})});
  if (res&&res.ok) { const d=await res.json(); document.getElementById('blogContent').value=d.content||''; }
  else { const d=await res?.json(); errEl.textContent=d?.detail||'AI generation failed'; errEl.style.display='block'; }
  btn.disabled=false; btn.innerHTML='<i class="fa-solid fa-wand-magic-sparkles"></i> Generate with AI';
}

async function likeBlog(id, el) {
  const res=await apiFetch('/blogs/'+id+'/like',{method:'POST'});
  if (res&&res.ok) loadBlogs();
}

async function deleteBlog(id) {
  if (!confirm('Delete this blog?')) return;
  const res=await apiFetch('/blogs/'+id,{method:'DELETE'});
  if (res&&res.ok) loadBlogs();
}

// ---- SETTINGS ----
async function saveProfile() {
  const name=document.getElementById('settingName').value.trim();
  if (!name) { alert('Name required'); return; }
  const res=await apiFetch('/user/profile',{method:'PUT',body:JSON.stringify({name})});
  if (res&&res.ok) { localStorage.setItem('userName',name); document.getElementById('userNameEl').textContent=name; document.getElementById('welcomeName').textContent=name; document.getElementById('avatarEl').textContent=name[0].toUpperCase(); alert('Profile saved!'); }
}

async function saveSettings() {
  const settings={ats:document.getElementById('toggleAts').checked, skillGap:document.getElementById('toggleSkill').checked};
  const res=await apiFetch('/user/settings',{method:'PUT',body:JSON.stringify(settings)});
  if (res&&res.ok) alert('Settings saved!');
}

// ---- BLOG MODAL ----
let _blogsCache = [];

function openBlog(id) {
  const b = _blogsCache.find(x => x._id === id);
  if (!b) return;
  document.getElementById('blogModalTitle').textContent = b.title;
  document.getElementById('blogModalCat').textContent = b.category || 'General';
  document.getElementById('blogModalAuthor').textContent = b.authorName;
  document.getElementById('blogModalBody').textContent = b.content;
  document.getElementById('blogModal').style.display = 'flex';
}

function closeBlogModal() {
  document.getElementById('blogModal').style.display = 'none';
}
