import * as THREE from 'three';
import { OrbitControls } from 'three/addons/OrbitControls.js';
import { STLLoader } from 'three/addons/STLLoader.js';
import { ThreeMFLoader } from 'three/addons/3MFLoader.js';

const state = {
  tab: 'library',
  view: 'smart',
  q: '',
  creator: '',
  collection: '',
  support: '',
  troop_type: '',
  only_3mf: false,
  cover_filter: '',
  sort: 'name',
  offset: 0,
  limit: 60,
  meta: null,
  queueData: null,
  queueStatusFilter: '',
  queueSearch: '',
  currentModel: null,
};

// 3D Viewer state
let renderer, scene, camera, controls, activeMesh = null;
let viewerColor = '#64748b';
let wireframeOn = false;
let autoRotateOn = false;
let animFrameId = null;
let loadRequestId = 0;

function esc(str) {
  const d = document.createElement('div');
  d.textContent = str ?? '';
  return d.innerHTML;
}

async function fetchJson(url, opts) {
  const res = await fetch(url, opts);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// =========================================================
// NAVIGATION & META
// =========================================================
async function loadMeta() {
  const data = await fetchJson('/api/meta');
  state.meta = data;
  document.getElementById('modeBadge').textContent = data.local_library_online
    ? 'Solo-Lectura · Local Online'
    : 'Modo Portátil · Sin D:\\';
  document.getElementById('indexedTimestamp').textContent =
    `Indexado: ${data.meta?.indexed_at || '—'} (${data.meta?.elapsed_sec || '?'}s)`;
  renderFacets();
}

function renderFacets() {
  if (!state.meta) return;
  const viewData = state.meta.views[state.view];
  const stats = viewData.stats || {};

  document.getElementById('navLibCount').textContent = stats.total ?? 0;

  const creatorList = document.getElementById('creatorList');
  creatorList.innerHTML = '';
  const allBtn = document.createElement('button');
  allBtn.className = `creator-item ${state.creator === '' ? 'active' : ''}`;
  allBtn.innerHTML = `<span>Todos los estudios</span><span class="pill">${stats.total ?? 0}</span>`;
  allBtn.onclick = () => { state.creator = ''; state.offset = 0; renderFacets(); loadModels(); };
  creatorList.appendChild(allBtn);

  for (const c of viewData.creators) {
    const btn = document.createElement('button');
    btn.className = `creator-item ${state.creator === c.name ? 'active' : ''}`;
    btn.innerHTML = `<span>${esc(c.name)}</span><span class="pill">${c.count}</span>`;
    btn.onclick = () => {
      state.creator = state.creator === c.name ? '' : c.name;
      state.collection = '';
      state.offset = 0;
      renderFacets();
      loadModels();
    };
    creatorList.appendChild(btn);
  }

  const colSel = document.getElementById('collectionSelect');
  const filteredCols = viewData.collections.filter((col) => !state.creator || col.creator === state.creator);
  if (state.collection && !filteredCols.some((c) => c.name === state.collection)) {
    state.collection = '';
  }
  colSel.innerHTML = '<option value="">Todas las colecciones</option>';
  for (const col of filteredCols) {
    const opt = document.createElement('option');
    opt.value = col.name;
    opt.textContent = state.creator ? `${col.name} (${col.count})` : `${col.name} — ${col.creator} (${col.count})`;
    if (state.collection === col.name) opt.selected = true;
    colSel.appendChild(opt);
  }

  const typeSel = document.getElementById('typeSelect');
  typeSel.innerHTML = '<option value="">Todos los tipos</option>';
  for (const t of viewData.troop_types) {
    const opt = document.createElement('option');
    opt.value = t.name;
    opt.textContent = `${t.name} (${t.count})`;
    if (state.troop_type === t.name) opt.selected = true;
    typeSel.appendChild(opt);
  }

  const totalGb = ((stats.total_mb || 0) / 1024).toFixed(1);
  document.getElementById('libraryStatsStrip').innerHTML = `
    <span class="stat-pill">Vista: <strong>${state.view === 'smart' ? 'Árbol Inteligente' : 'Fichas Orynt3D'}</strong></span>
    <span class="stat-pill">Fichas: <strong>${stats.total ?? 0}</strong></span>
    <span class="stat-pill">Archivos 3D: <strong>${(stats.total_stls ?? 0).toLocaleString()}</strong></span>
    <span class="stat-pill">Volumen: <strong>${totalGb} GB</strong></span>
    <span class="stat-pill">Con .3mf: <strong>${stats.with_3mf ?? 0}</strong></span>
    <span class="stat-pill">Sin portada: <strong>${stats.missing_covers ?? 0}</strong></span>
  `;
}

// =========================================================
// MODELS GRID
// =========================================================
async function loadModels() {
  const params = new URLSearchParams({
    view: state.view,
    q: state.q,
    creator: state.creator,
    collection: state.collection,
    support: state.support,
    troop_type: state.troop_type,
    only_3mf: state.only_3mf ? 'true' : 'false',
    cover_filter: state.cover_filter,
    sort: state.sort,
    limit: String(state.limit),
    offset: String(state.offset),
  });
  const data = await fetchJson(`/api/models?${params.toString()}`);
  renderModelsGrid(data.items, data.total, data.collection_cards || []);
}

function renderModelsGrid(items, total, collectionCards = []) {
  const grid = document.getElementById('modelsGrid');
  if (!items.length && !collectionCards.length) {
    grid.innerHTML = '<div class="alert-box">No hay modelos que coincidan con los filtros actuales.</div>';
    document.getElementById('paginationBar').innerHTML = '';
    return;
  }

  const colHtml = collectionCards.map((col) => `
    <article class="model-card collection-card" data-col="${esc(col.name)}" data-creator="${esc(col.creator)}">
      <div class="card-thumb-wrap">
        ${col.cover_url
          ? `<img class="card-thumb" loading="lazy" src="${esc(col.cover_url)}" alt="${esc(col.name)}" />`
          : `<div class="card-no-thumb">Colección<br><small>${esc(col.creator)}</small></div>`}
        <div class="card-top-badges">
          <span class="mini-badge col">📦 COLECCIÓN</span>
          <span></span>
        </div>
      </div>
      <div class="card-body">
        <div class="card-creator">${esc(col.creator)}</div>
        <div class="card-title" title="${esc(col.name)}">${esc(col.name)}</div>
        <div class="card-meta">
          <span>${col.count} unidades</span>
          <span>${col.total_stls} STLs</span>
        </div>
      </div>
    </article>
  `).join('');

  const itemsHtml = items.map((m) => `
    <article class="model-card" data-id="${esc(m.id)}">
      <div class="card-thumb-wrap">
        ${m.cover_url
          ? `<img class="card-thumb" loading="lazy" src="${esc(m.cover_url)}" alt="${esc(m.name)}" />`
          : `<div class="card-no-thumb">Sin portada<br><small>${esc(m.creator)}</small></div>`}
        <div class="card-top-badges">
          ${m.has_3mf ? '<span class="mini-badge b3mf">.3MF</span>' : '<span></span>'}
          ${m.cover_is_shared ? '<span class="mini-badge warn" title="Portada compartida/comodín">Repetida</span>' : ''}
        </div>
      </div>
      <div class="card-body">
        <div class="card-creator">${esc(m.creator)}${m.collection_name ? ' · ' + esc(m.collection_name) : ''}</div>
        <div class="card-title" title="${esc(m.name)}">${esc(m.name)}</div>
        <div class="support-row">
          ${m.support_modes.map((s) => `<span class="sup-tag ${esc(s)}">${esc(s)}</span>`).join('')}
        </div>
        <div class="card-meta">
          <span>${m.stl_count} STLs</span>
          <span>${m.total_size_mb} MB</span>
        </div>
      </div>
    </article>
  `).join('');

  grid.innerHTML = colHtml + itemsHtml;

  grid.querySelectorAll('.collection-card').forEach((card) => {
    card.onclick = () => {
      state.creator = card.dataset.creator || '';
      state.collection = card.dataset.col || '';
      state.q = '';
      state.offset = 0;
      const searchEl = document.getElementById('searchInput');
      if (searchEl) searchEl.value = '';
      renderFacets();
      loadModels();
    };
  });

  grid.querySelectorAll('.model-card:not(.collection-card)').forEach((card) => {
    card.onclick = () => openModelModal(card.dataset.id);
  });

  const pag = document.getElementById('paginationBar');
  const page = Math.floor(state.offset / state.limit) + 1;
  const totalPages = Math.max(1, Math.ceil(total / state.limit));
  pag.innerHTML = `
    <button class="btn-secondary" id="prevPageBtn" ${state.offset === 0 ? 'disabled' : ''}>← Anterior</button>
    <span class="muted-small">Página ${page} de ${totalPages} (${total} fichas)</span>
    <button class="btn-secondary" id="nextPageBtn" ${state.offset + state.limit >= total ? 'disabled' : ''}>Siguiente →</button>
  `;
  document.getElementById('prevPageBtn').onclick = () => {
    state.offset = Math.max(0, state.offset - state.limit);
    loadModels();
    document.querySelector('.main-area').scrollTo(0, 0);
  };
  document.getElementById('nextPageBtn').onclick = () => {
    state.offset += state.limit;
    loadModels();
    document.querySelector('.main-area').scrollTo(0, 0);
  };
}

// =========================================================
// MODEL DETAIL & 3D VIEWER
// =========================================================
async function openModelModal(modelId) {
  const m = await fetchJson(`/api/models/${encodeURIComponent(modelId)}`);
  state.currentModel = m;

  document.getElementById('detailCreator').textContent = m.creator;
  document.getElementById('detailTitle').textContent = m.name;
  document.getElementById('detailCollection').textContent = m.collection_name || m.faction || '';
  document.getElementById('detailPath').textContent = m.abs_path || m.rel_path;

  const coverEl = document.getElementById('detailCover');
  if (m.cover_url) {
    coverEl.src = m.cover_url;
    coverEl.style.display = 'block';
  } else {
    coverEl.style.display = 'none';
  }

  const badges = [
    ...m.support_modes.map((s) => `<span class="sup-tag ${esc(s)}">${esc(s)}</span>`),
    ...m.tags.slice(0, 10).map((t) => `<span class="sup-tag">#${esc(t)}</span>`),
  ];
  document.getElementById('detailBadges').innerHTML = badges.join('');

  const copyBtn = document.getElementById('copyPathBtn');
  copyBtn.textContent = '📋 Copiar Ruta';
  copyBtn.onclick = async () => {
    const pathToCopy = m.abs_path || m.rel_path;
    try {
      await navigator.clipboard.writeText(pathToCopy);
      copyBtn.textContent = '✅ Ruta copiada';
      setTimeout(() => { copyBtn.textContent = '📋 Copiar Ruta'; }, 2000);
    } catch {
      copyBtn.textContent = '❌ No se pudo copiar';
    }
  };

  const openBtn = document.getElementById('openFolderBtn');
  openBtn.disabled = !state.meta?.local_library_online;
  openBtn.textContent = '📂 Abrir Carpeta en Windows';
  openBtn.onclick = async () => {
    try {
      await fetchJson('/api/open-folder', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ rel_path: m.rel_path }),
      });
      openBtn.textContent = '✅ Carpeta abierta';
      setTimeout(() => { openBtn.textContent = '📂 Abrir Carpeta en Windows'; }, 2000);
    } catch (err) {
      openBtn.textContent = `❌ Error: ${err.message}`;
    }
  };

  // Render variant groups
  const varList = document.getElementById('variantsList');
  let firstAutoFile = null;
  varList.innerHTML = m.variants.map((grp) => {
    const filesHtml = grp.files.map((f) => {
      if (!firstAutoFile && (f.ext === '.stl' || f.ext === '.3mf')) {
        firstAutoFile = f;
      }
      if (
        f.ext === '.3mf' ||
        /supportless|fdm|unsupported/i.test(grp.group + ' ' + f.name)
      ) {
        if (!firstAutoFile || firstAutoFile.ext !== '.3mf') {
          firstAutoFile = f;
        }
      }
      return `
        <button class="file-btn" data-rel="${esc(f.rel_path)}" data-name="${esc(f.name)}" data-ext="${esc(f.ext)}">
          <span>${esc(f.name)}</span>
          <span class="muted-small">${f.size_mb} MB</span>
        </button>
      `;
    }).join('');
    return `
      <div class="variant-group">
        <div class="variant-group-title">
          <span>📁 ${esc(grp.group)}</span>
          <span class="muted-small">${grp.files.length} archivos</span>
        </div>
        <div class="variant-files">${filesHtml}</div>
      </div>
    `;
  }).join('');

  state.default3DFile = firstAutoFile;
  state.loaded3DPath = null;

  varList.querySelectorAll('.file-btn').forEach((btn) => {
    btn.onclick = () => {
      varList.querySelectorAll('.file-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      switchModalStage('3d');
      load3DFile(btn.dataset.rel, btn.dataset.name, btn.dataset.ext);
    };
  });

  // Big cover default + multi-render gallery
  const bigCover = document.getElementById('viewerBigCover');
  const emptyCover = document.getElementById('coverEmptyMsg');
  const galleryEl = document.getElementById('coverGallery');
  galleryEl.innerHTML = '';
  const renders = Array.isArray(m.renders) ? m.renders : [];
  const bust = Date.now();
  state.selectedRender = renders.length > 0 ? renders[0] : null;
  state.selectedThumbBtn = null;

  if (m.cover_url || renders.length > 0) {
    bigCover.src = m.cover_url ? `/api/cover-full/${encodeURIComponent(m.id)}?t=${bust}` : `${renders[0].url}&t=${bust}`;
    bigCover.classList.remove('hidden');
    emptyCover.classList.add('hidden');
  } else {
    bigCover.removeAttribute('src');
    bigCover.classList.add('hidden');
    emptyCover.classList.remove('hidden');
  }

  if (renders.length > 1) {
    galleryEl.classList.remove('hidden');
    renders.forEach((r, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `cover-thumb-btn${idx === 0 ? ' active' : ''}`;
      btn.title = r.label || '';
      btn.innerHTML = `<img src="${esc(r.url)}&t=${bust}" alt="${esc(r.label || '')}" loading="lazy" /><span>${esc(r.label || `Render ${idx + 1}`)}</span>`;
      if (idx === 0) state.selectedThumbBtn = btn;
      btn.onclick = () => {
        galleryEl.querySelectorAll('.cover-thumb-btn').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        state.selectedRender = r;
        state.selectedThumbBtn = btn;
        bigCover.src = `${r.url}&t=${Date.now()}`;
        bigCover.classList.remove('hidden');
        emptyCover.classList.add('hidden');
        updateMmfTargetHint();
      };
      galleryEl.appendChild(btn);
    });
  } else {
    galleryEl.classList.add('hidden');
  }

  document.getElementById('modelModal').classList.remove('hidden');
  switchModalStage('cover');

  // Reset MMF search box
  const mmfBox = document.getElementById('mmfSearchBox');
  const mmfToggle = document.getElementById('mmfSearchToggleBtn');
  const mmfQuery = document.getElementById('mmfQueryInput');
  const mmfStatus = document.getElementById('mmfStatusMsg');
  const mmfGrid = document.getElementById('mmfResultsGrid');
  mmfBox.classList.add('hidden');
  mmfStatus.textContent = '';
  mmfGrid.innerHTML = '';
  mmfQuery.value = m.name || '';
  state.mmfMode = 'replace';

  mmfToggle.onclick = () => {
    state.mmfMode = 'replace';
    const isHidden = mmfBox.classList.toggle('hidden');
    updateMmfTargetHint();
    if (!isHidden && mmfGrid.children.length === 0) {
      runMmfSearch();
    }
  };

  document.getElementById('addExtraImgBtn').onclick = () => {
    state.mmfMode = 'add';
    mmfBox.classList.remove('hidden');
    mmfStatus.textContent = 'Destino seleccionado: ➕ Añadir como foto nueva (Renders/)';
    if (mmfGrid.children.length === 0) {
      runMmfSearch();
    } else {
      // Refresh click labels for add mode
      runMmfSearch();
    }
  };

  const delBtn = document.getElementById('deleteImgBtn');
  delBtn.classList.toggle('hidden', !state.selectedRender);
  delBtn.onclick = async () => {
    if (!state.selectedRender || !state.selectedRender.rel_path) return;
    delBtn.disabled = true;
    try {
      const res = await fetchJson('/api/images/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model_id: m.id, rel_path: state.selectedRender.rel_path }),
      });
      await openModelModal(m.id);
      if (res.cleared_main) loadModels();
    } catch (err) {
      alert(`Error eliminando imagen: ${err.message}`);
    } finally {
      delBtn.disabled = false;
    }
  };
}

function updateMmfTargetHint() {
  const status = document.getElementById('mmfStatusMsg');
  const target = state.selectedRender;
  if (!status || document.getElementById('mmfResultsGrid').children.length > 0) return;
  if (state.mmfMode === 'add') {
    status.textContent = 'Destino seleccionado: ➕ Añadir como foto nueva (Renders/)';
  } else if (target && target.label && target.label.toLowerCase() !== 'cover') {
    status.textContent = `Destino seleccionado: slot "${target.label}"`;
  } else {
    status.textContent = 'Destino seleccionado: Portada principal (cover.jpg)';
  }
}

async function runMmfSearch() {
  const m = state.currentModel;
  if (!m) return;
  const q = document.getElementById('mmfQueryInput').value.trim();
  const status = document.getElementById('mmfStatusMsg');
  const grid = document.getElementById('mmfResultsGrid');
  if (q.length < 2) {
    status.textContent = 'Escribe al menos 2 caracteres.';
    return;
  }
  status.textContent = 'Buscando en MyMiniFactory...';
  grid.innerHTML = '';
  try {
    const res = await fetchJson(`/api/mmf/search?q=${encodeURIComponent(q)}&creator=${encodeURIComponent(m.creator || '')}`);
    const items = res.results || [];
    if (items.length === 0) {
      status.textContent = `Sin resultados para "${res.query}". Prueba acortando el nombre.`;
      return;
    }
    const target = state.selectedRender;
    const isAdd = state.mmfMode === 'add';
    const slotLabel = isAdd ? '➕ Nueva foto (Renders/)' : ((target && target.label) ? target.label : 'cover.jpg');
    status.textContent = `${items.length} resultados (clic para guardar en "${slotLabel}"):`;
    for (const item of items) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'mmf-item';
      btn.innerHTML = `<img src="${esc(item.thumb_url)}" alt="${esc(item.name)}" loading="lazy" /><span>${esc(item.name)}</span>`;
      btn.onclick = async () => {
        status.textContent = `Guardando en "${slotLabel}"...`;
        try {
          const saved = await fetchJson('/api/mmf/set-cover', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              model_id: m.id,
              image_url: item.image_url,
              target_rel_path: (!isAdd && target) ? target.rel_path : null,
              mode: isAdd ? 'add' : 'replace',
            }),
          });
          await openModelModal(m.id);
          if (saved.is_main_cover) loadModels();
        } catch (err) {
          status.textContent = `Error guardando portada: ${err.message}`;
        }
      };
      grid.appendChild(btn);
    }
  } catch (err) {
    status.textContent = `Error: ${err.message}`;
  }
}

document.getElementById('mmfRunSearchBtn').addEventListener('click', runMmfSearch);
document.getElementById('mmfQueryInput').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') runMmfSearch();
});

function switchModalStage(mode) {
  const is3d = mode === '3d';
  document.getElementById('modeCoverBtn').classList.toggle('active', !is3d);
  document.getElementById('mode3dBtn').classList.toggle('active', is3d);
  document.getElementById('coverStage').classList.toggle('hidden', is3d);
  document.getElementById('viewerCanvasWrap').classList.toggle('hidden', !is3d);
  document.getElementById('viewer3dControls').style.display = is3d ? 'flex' : 'none';

  if (!is3d) {
    stopViewerLoop();
    document.getElementById('viewerFileName').textContent = state.currentModel?.name || 'Portada';
    return;
  }

  initViewerIfNeeded();
  startViewerLoop();
  resizeViewer();

  if (!state.meta?.local_library_online) {
    setViewerOverlay('Biblioteca local D:\\ desconectada — Vista previa 3D no disponible.');
  } else if (!state.loaded3DPath && state.default3DFile) {
    const f = state.default3DFile;
    const firstBtn = document.querySelector(`#variantsList .file-btn[data-rel="${CSS.escape(f.rel_path)}"]`);
    if (firstBtn) firstBtn.classList.add('active');
    load3DFile(f.rel_path, f.name, f.ext);
  } else if (!state.default3DFile) {
    setViewerOverlay('No se encontraron archivos .stl / .3mf en esta carpeta.');
  }
}

function setViewerOverlay(text) {
  const ov = document.getElementById('viewerOverlay');
  if (!text) {
    ov.classList.add('hidden');
  } else {
    ov.textContent = text;
    ov.classList.remove('hidden');
  }
}

function initViewerIfNeeded() {
  if (renderer) return;
  const wrap = document.getElementById('viewerCanvasWrap');
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.25));
  renderer.setClearColor(0x0b0e13, 1);
  wrap.appendChild(renderer.domElement);

  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(45, 1, 0.1, 5000);
  camera.position.set(80, 70, 90);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;

  const hemi = new THREE.HemisphereLight(0xffffff, 0x222733, 1.15);
  scene.add(hemi);
  const dir1 = new THREE.DirectionalLight(0xffffff, 1.4);
  dir1.position.set(100, 180, 120);
  scene.add(dir1);
  const dir2 = new THREE.DirectionalLight(0x93c5fd, 0.65);
  dir2.position.set(-120, -60, -90);
  scene.add(dir2);

  const grid = new THREE.GridHelper(180, 18, 0x2a3240, 0x1b212b);
  scene.add(grid);

  window.addEventListener('resize', resizeViewer);
}

function startViewerLoop() {
  if (animFrameId !== null) return;
  const tick = () => {
    animFrameId = requestAnimationFrame(tick);
    if (controls) {
      controls.autoRotate = autoRotateOn;
      controls.update();
    }
    if (renderer && scene && camera) {
      renderer.render(scene, camera);
    }
  };
  tick();
}

function stopViewerLoop() {
  if (animFrameId !== null) {
    cancelAnimationFrame(animFrameId);
    animFrameId = null;
  }
}

function closeModelModal() {
  loadRequestId++;
  stopViewerLoop();
  clearActiveMesh();
  document.getElementById('modelModal').classList.add('hidden');
}

function resizeViewer() {
  if (!renderer) return;
  const wrap = document.getElementById('viewerCanvasWrap');
  const w = wrap.clientWidth || 600;
  const h = wrap.clientHeight || 500;
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
}

function clearActiveMesh() {
  if (!activeMesh) return;
  scene.remove(activeMesh);
  activeMesh.traverse((obj) => {
    if (obj.geometry) obj.geometry.dispose();
    if (obj.material) {
      if (Array.isArray(obj.material)) obj.material.forEach((m) => m.dispose());
      else obj.material.dispose();
    }
  });
  activeMesh = null;
}

function fitCameraToObject(obj) {
  const box = new THREE.Box3().setFromObject(obj);
  const size = new THREE.Vector3();
  const center = new THREE.Vector3();
  box.getSize(size);
  box.getCenter(center);

  // Move bottom of model to y = 0 on the build plate grid
  obj.position.x -= center.x;
  obj.position.z -= center.z;
  obj.position.y -= box.min.y;

  const maxDim = Math.max(size.x, size.y, size.z, 1);
  const scale = 60 / maxDim;
  obj.scale.multiplyScalar(scale);

  // Recenter after scaling
  const scaledBox = new THREE.Box3().setFromObject(obj);
  const scaledCenter = new THREE.Vector3();
  scaledBox.getCenter(scaledCenter);
  obj.position.x -= scaledCenter.x;
  obj.position.z -= scaledCenter.z;
  obj.position.y -= scaledBox.min.y;

  controls.target.set(0, (scaledBox.max.y - scaledBox.min.y) * 0.45, 0);
  camera.position.set(70, 55, 85);
  controls.update();
}

async function load3DFile(relPath, fileName, ext) {
  const reqId = ++loadRequestId;
  state.loaded3DPath = relPath;
  document.getElementById('viewerFileName').textContent = fileName;
  if (ext === '.obj') {
    clearActiveMesh();
    setViewerOverlay('Vista previa directa disponible para .stl y .3mf (este archivo es .obj).');
    return;
  }
  setViewerOverlay(`Cargando ${fileName}...`);
  clearActiveMesh();

  const url = `/api/file3d?path=${encodeURIComponent(relPath)}`;
  try {
    let loadedObj = null;
    if (ext === '.stl') {
      const loader = new STLLoader();
      const geom = await loader.loadAsync(url);
      if (reqId !== loadRequestId) {
        geom.dispose();
        return;
      }
      geom.computeVertexNormals();
      geom.rotateX(-Math.PI / 2);
      const mat = new THREE.MeshStandardMaterial({
        color: viewerColor,
        roughness: 0.45,
        metalness: 0.12,
        wireframe: wireframeOn,
      });
      loadedObj = new THREE.Mesh(geom, mat);
    } else if (ext === '.3mf') {
      const loader = new ThreeMFLoader();
      const group = await loader.loadAsync(url);
      if (reqId !== loadRequestId) {
        group.traverse((c) => {
          if (c.geometry) c.geometry.dispose();
        });
        return;
      }
      group.rotation.x = -Math.PI / 2;
      group.traverse((child) => {
        if (child.isMesh) {
          child.material = new THREE.MeshStandardMaterial({
            color: viewerColor,
            roughness: 0.45,
            metalness: 0.12,
            wireframe: wireframeOn,
          });
        }
      });
      loadedObj = group;
    }

    if (loadedObj) {
      clearActiveMesh();
      activeMesh = loadedObj;
      scene.add(activeMesh);
      fitCameraToObject(activeMesh);
    }
    setViewerOverlay(null);
  } catch (err) {
    if (reqId === loadRequestId) {
      setViewerOverlay(`No se pudo renderizar ${fileName}: ${err.message}`);
    }
  }
}

// =========================================================
// TELEGRAM QUEUE TAB
// =========================================================
async function loadQueue() {
  const data = await fetchJson('/api/queue');
  state.queueData = data;
  const sc = data.status_counts || {};
  const pend = sc['PENDIENTE'] || 0;
  const comp = sc['COMPLETADO'] || 0;
  const errs = Object.entries(sc)
    .filter(([k]) => k.startsWith('ERROR'))
    .reduce((acc, [, v]) => acc + v, 0);

  document.getElementById('navQueueCount').textContent = pend;

  document.getElementById('queueKpis').innerHTML = `
    <div class="kpi-card"><div class="kpi-label">Pendientes</div><div class="kpi-value" style="color:var(--amber)">${pend}</div></div>
    <div class="kpi-card"><div class="kpi-label">Completados</div><div class="kpi-value" style="color:var(--accent)">${comp}</div></div>
    <div class="kpi-card"><div class="kpi-label">Errores</div><div class="kpi-value" style="color:var(--red)">${errs}</div></div>
    <div class="kpi-card"><div class="kpi-label">Volumen Pendiente</div><div class="kpi-value">${data.pending_gb} GB</div></div>
    <div class="kpi-card"><div class="kpi-label">En descargas/</div><div class="kpi-value">${data.downloads_count} arch.</div></div>
  `;

  const alerts = [];
  if (data.active_parts?.length) {
    alerts.push(`⏳ Descargando ahora (.part): ${data.active_parts.map((p) => esc(p.name)).join(', ')}`);
  }
  if (data.suspicious_small_files?.length) {
    alerts.push(`⚠️ Archivos sospechosos &lt;1 MB en descargas/: ${data.suspicious_small_files.map((s) => `${esc(s.name)} (${s.size_mb} MB)`).join(', ')}`);
  }
  document.getElementById('queueAlerts').innerHTML = alerts.length
    ? `<div class="alert-box">${alerts.join('<br>')}</div>`
    : '';

  renderQueueTable();
}

function renderQueueTable() {
  if (!state.queueData) return;
  const tbody = document.getElementById('queueTableBody');
  const q = state.queueSearch.trim().toLowerCase();
  const stFilter = state.queueStatusFilter;

  const filtered = state.queueData.items.filter((it) => {
    const st = it.status || '';
    if (stFilter === 'ERROR' && !st.startsWith('ERROR')) return false;
    if (stFilter && stFilter !== 'ERROR' && st !== stFilter) return false;
    if (q) {
      const hay = `${it.title || ''} ${it.category || ''} ${it.channel || ''} ${it.custom_filename || it.filename || ''}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  tbody.innerHTML = filtered.map((it) => {
    const st = it.status || 'DESCONOCIDO';
    const cls = st.startsWith('ERROR') ? 'ERROR' : st;
    const fname = it.custom_filename || it.filename || '—';
    return `
      <tr>
        <td><span class="status-badge status-${esc(cls)}">${esc(st)}</span></td>
        <td><strong>${esc(it.title)}</strong></td>
        <td>${esc(it.category || '—')}</td>
        <td>@${esc(it.channel)}</td>
        <td><code>${esc(fname)}</code></td>
        <td>${it.size_mb ?? '—'} MB</td>
        <td>${it.in_downloads_dir ? '✅ Sí' : '—'}</td>
      </tr>
    `;
  }).join('');
}

// =========================================================
// STORAGE & NAS TAB
// =========================================================
async function loadStorage() {
  const data = await fetchJson('/api/storage');
  document.getElementById('navNasState').textContent = data.nas_online ? 'Online' : 'Offline';

  document.getElementById('diskGrid').innerHTML = data.disks.map((d) => {
    if (!d.online) {
      return `
        <div class="disk-card">
          <div class="kpi-label">${esc(d.label)}</div>
          <div class="kpi-value" style="color:var(--red);font-size:18px;">Desconectado</div>
        </div>
      `;
    }
    const barCls = d.free_gb < 25 ? 'danger' : d.used_pct > 85 ? 'warn' : '';
    return `
      <div class="disk-card">
        <div class="kpi-label">${esc(d.label)}</div>
        <div class="kpi-value">${d.free_gb} GB libres</div>
        <div class="progress-track"><div class="progress-fill ${barCls}" style="width:${d.used_pct}%"></div></div>
        <div class="muted-small">${d.used_gb} GB usados de ${d.total_gb} GB (${d.used_pct}%)</div>
      </div>
    `;
  }).join('');

  const pendingBox = document.getElementById('pendingNasBox');
  pendingBox.innerHTML = data.pending_nas_count > 0
    ? `<div class="alert-box">📦 Hay <strong>${data.pending_nas_count} archivos (${data.pending_nas_gb} GB)</strong> en espera en <code>D:\\Backup_Impresiones_3D_Pendiente_NAS</code> para subir al Synology.</div>`
    : '';

  document.getElementById('nasTableBody').innerHTML = data.nas_folders.map((f) => `
    <tr>
      <td><strong>${esc(f.name)}</strong></td>
      <td>${f.file_count}</td>
      <td>${f.total_gb} GB</td>
      <td>${f.from_cached_audit ? 'Auditoría guardada (NAS offline)' : 'Lectura en vivo (Z:)'}</td>
    </tr>
  `).join('');
}

// =========================================================
// EVENTS & INIT
// =========================================================
function bindEvents() {
  document.querySelectorAll('.nav-btn').forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll('.nav-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      state.tab = btn.dataset.tab;
      document.querySelectorAll('.tab-panel').forEach((p) => p.classList.remove('active'));
      document.getElementById(`tab-${state.tab}`).classList.add('active');
      document.getElementById('librarySidebarControls').style.display = state.tab === 'library' ? 'flex' : 'none';
      if (state.tab === 'queue') loadQueue();
      if (state.tab === 'storage') loadStorage();
    };
  });

  document.querySelectorAll('#viewSwitch .seg-btn').forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll('#viewSwitch .seg-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      state.view = btn.dataset.view;
      state.creator = '';
      state.collection = '';
      state.offset = 0;
      renderFacets();
      loadModels();
    };
  });

  document.querySelectorAll('#supportChips .chip').forEach((chip) => {
    chip.onclick = () => {
      document.querySelectorAll('#supportChips .chip').forEach((c) => c.classList.remove('active'));
      chip.classList.add('active');
      state.support = chip.dataset.support;
      state.offset = 0;
      loadModels();
    };
  });

  let searchTimer = null;
  document.getElementById('searchInput').oninput = (e) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.q = e.target.value;
      state.offset = 0;
      loadModels();
    }, 200);
  };

  document.getElementById('collectionSelect').onchange = (e) => {
    state.collection = e.target.value;
    state.offset = 0;
    loadModels();
  };
  document.getElementById('typeSelect').onchange = (e) => {
    state.troop_type = e.target.value;
    state.offset = 0;
    loadModels();
  };
  document.getElementById('sortSelect').onchange = (e) => {
    state.sort = e.target.value;
    state.offset = 0;
    loadModels();
  };
  document.getElementById('only3mfCheck').onchange = (e) => {
    state.only_3mf = e.target.checked;
    state.offset = 0;
    loadModels();
  };
  document.getElementById('coverFilterSelect').onchange = (e) => {
    state.cover_filter = e.target.value;
    state.offset = 0;
    loadModels();
  };

  document.getElementById('reindexBtn').onclick = async () => {
    const btn = document.getElementById('reindexBtn');
    btn.disabled = true;
    btn.textContent = '⏳ Reindexando...';
    try {
      await fetchJson('/api/reindex', { method: 'POST' });
      await loadMeta();
      await loadModels();
    } finally {
      btn.disabled = false;
      btn.textContent = '🔄 Reindexar Biblioteca';
    }
  };

  // Queue filters
  document.querySelectorAll('#queueStatusChips .chip').forEach((chip) => {
    chip.onclick = () => {
      document.querySelectorAll('#queueStatusChips .chip').forEach((c) => c.classList.remove('active'));
      chip.classList.add('active');
      state.queueStatusFilter = chip.dataset.qstatus;
      renderQueueTable();
    };
  });
  document.getElementById('queueSearchInput').oninput = (e) => {
    state.queueSearch = e.target.value;
    renderQueueTable();
  };
  document.getElementById('refreshQueueBtn').onclick = loadQueue;
  document.getElementById('refreshStorageBtn').onclick = loadStorage;

  // Modal & 3D controls
  document.getElementById('modeCoverBtn').onclick = () => switchModalStage('cover');
  document.getElementById('mode3dBtn').onclick = () => switchModalStage('3d');
  document.getElementById('closeModalBtn').onclick = closeModelModal;
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeModelModal();
  });

  document.querySelectorAll('.swatch').forEach((sw) => {
    sw.onclick = () => {
      document.querySelectorAll('.swatch').forEach((s) => s.classList.remove('active'));
      sw.classList.add('active');
      viewerColor = sw.dataset.color;
      if (activeMesh) {
        activeMesh.traverse((c) => {
          if (c.isMesh && c.material) c.material.color.set(viewerColor);
        });
      }
    };
  });

  document.getElementById('wireframeBtn').onclick = (e) => {
    wireframeOn = !wireframeOn;
    e.target.classList.toggle('active', wireframeOn);
    if (activeMesh) {
      activeMesh.traverse((c) => {
        if (c.isMesh && c.material) c.material.wireframe = wireframeOn;
      });
    }
  };

  document.getElementById('autoRotateBtn').onclick = (e) => {
    autoRotateOn = !autoRotateOn;
    e.target.classList.toggle('active', autoRotateOn);
  };

  document.getElementById('resetCamBtn').onclick = () => {
    if (activeMesh) fitCameraToObject(activeMesh);
  };

  setInterval(() => {
    if (state.tab === 'queue' && document.getElementById('queueAutoRefresh').checked) {
      loadQueue();
    }
  }, 10000);
}

async function init() {
  bindEvents();
  await loadMeta();
  await loadModels();
  loadQueue();
  loadStorage();
}

init();
