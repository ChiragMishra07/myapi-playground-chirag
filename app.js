const views = {
  profile: document.getElementById('profile'),
  projects: document.getElementById('projects'),
  work: document.getElementById('work'),
  search: document.getElementById('search'),
};
const tabs = {
  profile: document.getElementById('tab-profile'),
  projects: document.getElementById('tab-projects'),
  work: document.getElementById('tab-work'),
  search: document.getElementById('tab-search'),
};

function show(tab) {
  Object.values(views).forEach(v => v.classList.add('hidden'));
  Object.values(tabs).forEach(t => t.classList.remove('active'));
  views[tab].classList.remove('hidden');
  tabs[tab].classList.add('active');
}

tabs.profile.onclick = (e) => { e.preventDefault(); show('profile'); };
tabs.projects.onclick = (e) => { e.preventDefault(); show('projects'); };
tabs.work.onclick = (e) => { e.preventDefault(); show('work'); };
tabs.search.onclick = (e) => { e.preventDefault(); show('search'); };

async function getJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

async function init() {
  // Health
  try {
    const h = await getJSON('/health');
    document.getElementById('health').textContent = h.status === 'ok' ? 'ok' : 'error';
  } catch (e) {
    document.getElementById('health').textContent = 'error';
  }

  // Profile
  try {
    const p = await getJSON('/profile');
    const skills = (p.skills || []).map(s => `<span class="badge">${s}</span>`).join(' ');
    const linksEl = document.getElementById('links');
    let linksTxt = '';
    if (p.links) {
      const pairs = Object.entries(p.links).map(([k,v]) => `${k}: ${v}`);
      linksTxt = pairs.join(' • ');
      linksEl.textContent = linksTxt;
    }
    document.getElementById('profile-content').innerHTML = `
      <div><strong>Name:</strong> ${p.name}</div>
      <div><strong>Email:</strong> ${p.email}</div>
      <div><strong>Education:</strong> ${p.education || ''}</div>
      <div><strong>Skills:</strong> ${skills}</div>
    `;
  } catch (e) {
    document.getElementById('profile-content').textContent = 'Profile not found. Seed the DB.';
  }

  // Skills top
  try {
    const top = await getJSON('/skills/top?limit=12');
    document.getElementById('skills-top').innerHTML = top.map(({skill, count}) => `<li>${skill} <span class="badge">${count}</span></li>`).join('');
  } catch {}

  // Projects
  async function loadProjects(skill=null) {
    const url = skill ? `/projects?skill=${encodeURIComponent(skill)}` : '/projects';
    const data = await getJSON(url);
    document.getElementById('projects-list').innerHTML = data.map(p => `
      <li class="card">
        <div><strong>${p.title}</strong></div>
        <div>${p.description || ''}</div>
        <div>${(p.skills||[]).map(s => `<span class="badge">${s}</span>`).join(' ')}</div>
      </li>
    `).join('');
  }
  await loadProjects();

  document.getElementById('filter-btn').onclick = async () => {
    const v = document.getElementById('skill-filter').value.trim();
    await loadProjects(v || null);
  };

  // Work
  try {
    const w = await getJSON('/work');
    document.getElementById('work-list').innerHTML = w.map(i => `
      <li class="card">
        <div><strong>${i.title}</strong> — ${i.company || ''}</div>
        <div>${i.description || ''}</div>
      </li>
    `).join('');
  } catch {}

  // Search
  document.getElementById('search-btn').onclick = async () => {
    const q = document.getElementById('search-input').value.trim();
    if (!q) return;
    const r = await getJSON(`/search?q=${encodeURIComponent(q)}`);
    document.getElementById('search-results').textContent = JSON.stringify(r, null, 2);
  };
}

init();
