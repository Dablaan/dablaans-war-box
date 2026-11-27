(() => {
  const PAGE_SIZE = 60;

  const state = {
    items: [],
    filtered: [],
    renderedCount: 0,
    viewMode: 1, // 1 = Árbol Inteligente, 0 = Orynt3D
    search: "",
    creator: "",
    collection: "",
    sort: "name",
    chips: new Set(),
  };

  const els = {
    metaSubtitle: document.getElementById("metaSubtitle"),
    btnViewSmart: document.getElementById("btnViewSmart"),
    btnViewOrynt: document.getElementById("btnViewOrynt"),
    searchInput: document.getElementById("searchInput"),
    clearSearchBtn: document.getElementById("clearSearchBtn"),
    toggleFiltersBtn: document.getElementById("toggleFiltersBtn"),
    filtersPanel: document.getElementById("filtersPanel"),
    creatorSelect: document.getElementById("creatorSelect"),
    collectionSelect: document.getElementById("collectionSelect"),
    sortSelect: document.getElementById("sortSelect"),
    chipsRow: document.getElementById("chipsRow"),
    resetFiltersBtn: document.getElementById("resetFiltersBtn"),
    resultsCount: document.getElementById("resultsCount"),
    generatedAt: document.getElementById("generatedAt"),
    catalogGrid: document.getElementById("catalogGrid"),
    emptyState: document.getElementById("emptyState"),
    emptyResetBtn: document.getElementById("emptyResetBtn"),
    loadMoreWrap: document.getElementById("loadMoreWrap"),
    loadMoreBtn: document.getElementById("loadMoreBtn"),
    detailModal: document.getElementById("detailModal"),
    modalBackdrop: document.getElementById("modalBackdrop"),
    modalCloseBtn: document.getElementById("modalCloseBtn"),
    modalCover: document.getElementById("modalCover"),
    modalNoCover: document.getElementById("modalNoCover"),
    modalCreator: document.getElementById("modalCreator"),
    modalTitle: document.getElementById("modalTitle"),
    modalBadges: document.getElementById("modalBadges"),
    modalCollection: document.getElementById("modalCollection"),
    modalFaction: document.getElementById("modalFaction"),
    modalTroop: document.getElementById("modalTroop"),
    modalStlCount: document.getElementById("modalStlCount"),
    modalSize: document.getElementById("modalSize"),
    modalTagsWrap: document.getElementById("modalTagsWrap"),
    modalTags: document.getElementById("modalTags"),
  };

  function norm(s) {
    return (s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }

  function populateSelects() {
    const viewItems = state.items.filter((x) => x.v === state.viewMode);
    const creators = [...new Set(viewItems.map((x) => x.c).filter(Boolean))].sort((a, b) => a.localeCompare(b));
    const prevCreator = state.creator;

    els.creatorSelect.innerHTML = '<option value="">Todos los estudios</option>';
    for (const c of creators) {
      const opt = document.createElement("option");
      opt.value = c;
      opt.textContent = c;
      els.creatorSelect.appendChild(opt);
    }
    els.creatorSelect.value = creators.includes(prevCreator) ? prevCreator : "";
    state.creator = els.creatorSelect.value;

    populateCollections();
  }

  function populateCollections() {
    const viewItems = state.items.filter(
      (x) => x.v === state.viewMode && (!state.creator || x.c === state.creator)
    );
    const cols = [...new Set(viewItems.map((x) => x.col).filter(Boolean))].sort((a, b) => a.localeCompare(b));
    const prevCol = state.collection;

    els.collectionSelect.innerHTML = '<option value="">Todas las colecciones</option>';
    for (const col of cols) {
      const opt = document.createElement("option");
      opt.value = col;
      opt.textContent = col;
      els.collectionSelect.appendChild(opt);
    }
    els.collectionSelect.value = cols.includes(prevCol) ? prevCol : "";
    state.collection = els.collectionSelect.value;
  }

  function applyFilters() {
    const q = norm(state.search.trim());
    const hasFilters = Boolean(q || state.creator || state.collection || state.chips.size > 0);
    els.resetFiltersBtn.classList.toggle("hidden", !hasFilters);
    els.toggleFiltersBtn.classList.toggle("has-active", Boolean(state.creator || state.collection || state.chips.size > 0));

    let list = state.items.filter((item) => {
      if (item.v !== state.viewMode) return false;
      if (state.creator && item.c !== state.creator) return false;
      if (state.collection && item.col !== state.collection) return false;

      for (const chip of state.chips) {
        if (chip === "3MF" && !item.m3f) return false;
        else if (chip === "HasCover" && !item.img) return false;
        else if (chip !== "3MF" && chip !== "HasCover" && !item.sup.includes(chip)) return false;
      }

      if (q) {
        const hay = norm(`${item.n} ${item.c} ${item.col} ${item.f} ${item.t} ${item.tags.join(" ")}`);
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    if (state.sort === "stl_desc") {
      list.sort((a, b) => b.stl - a.stl || a.n.localeCompare(b.n));
    } else if (state.sort === "size_desc") {
      list.sort((a, b) => b.mb - a.mb || a.n.localeCompare(b.n));
    } else {
      list.sort((a, b) => a.c.localeCompare(b.c) || a.n.localeCompare(b.n));
    }

    state.filtered = list;
    state.renderedCount = 0;
    els.catalogGrid.innerHTML = "";
    els.resultsCount.textContent = `${list.length.toLocaleString("es-ES")} modelos`;
    els.emptyState.classList.toggle("hidden", list.length > 0);

    renderMore();
  }

  function createCard(item) {
    const card = document.createElement("article");
    card.className = "card";
    card.tabIndex = 0;

    const thumb = document.createElement("div");
    thumb.className = "card-thumb";
    if (item.img) {
      const img = document.createElement("img");
      img.src = item.img;
      img.alt = item.n;
      img.loading = "lazy";
      img.decoding = "async";
      thumb.appendChild(img);
    } else {
      const ph = document.createElement("div");
      ph.className = "card-placeholder";
      ph.textContent = "Sin portada";
      thumb.appendChild(ph);
    }

    const stlPill = document.createElement("span");
    stlPill.className = "card-stl-pill";
    stlPill.textContent = `${item.stl} STL`;
    thumb.appendChild(stlPill);

    const body = document.createElement("div");
    body.className = "card-body";

    const creator = document.createElement("div");
    creator.className = "card-creator";
    creator.textContent = item.c;

    const title = document.createElement("h3");
    title.className = "card-title";
    title.textContent = item.n;

    const badges = document.createElement("div");
    badges.className = "card-badges";
    for (const s of item.sup.slice(0, 2)) {
      const b = document.createElement("span");
      b.className = `badge ${s === "Supportless" || s === "Presupported" ? "sup" : s === "FDM" ? "fdm" : ""}`;
      b.textContent = s;
      badges.appendChild(b);
    }
    if (item.m3f) {
      const b = document.createElement("span");
      b.className = "badge fdm";
      b.textContent = ".3MF";
      badges.appendChild(b);
    }

    body.append(creator, title, badges);
    card.append(thumb, body);

    card.addEventListener("click", () => openModal(item));
    card.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openModal(item);
      }
    });
    return card;
  }

  function renderMore() {
    const nextSlice = state.filtered.slice(state.renderedCount, state.renderedCount + PAGE_SIZE);
    const frag = document.createDocumentFragment();
    for (const item of nextSlice) {
      frag.appendChild(createCard(item));
    }
    els.catalogGrid.appendChild(frag);
    state.renderedCount += nextSlice.length;

    const remaining = state.filtered.length - state.renderedCount;
    els.loadMoreWrap.classList.toggle("hidden", remaining <= 0);
    if (remaining > 0) {
      els.loadMoreBtn.textContent = `Cargar más (${remaining} restantes)`;
    }
  }

  function openModal(item) {
    if (item.img) {
      els.modalCover.src = item.img;
      els.modalCover.alt = item.n;
      els.modalCover.classList.remove("hidden");
      els.modalNoCover.classList.add("hidden");
    } else {
      els.modalCover.classList.add("hidden");
      els.modalNoCover.classList.remove("hidden");
    }

    els.modalCreator.textContent = item.c || "—";
    els.modalTitle.textContent = item.n || "Sin título";
    els.modalCollection.textContent = item.col || "—";
    els.modalFaction.textContent = item.f || "—";
    els.modalTroop.textContent = item.t || "—";
    els.modalStlCount.textContent = String(item.stl || 0);
    els.modalSize.textContent = `${item.mb} MB`;

    els.modalBadges.innerHTML = "";
    for (const s of item.sup) {
      const b = document.createElement("span");
      b.className = `badge ${s === "Supportless" || s === "Presupported" ? "sup" : s === "FDM" ? "fdm" : ""}`;
      b.textContent = s;
      els.modalBadges.appendChild(b);
    }
    if (item.m3f) {
      const b = document.createElement("span");
      b.className = "badge fdm";
      b.textContent = ".3MF";
      els.modalBadges.appendChild(b);
    }

    els.modalTags.innerHTML = "";
    if (item.tags && item.tags.length > 0) {
      els.modalTagsWrap.classList.remove("hidden");
      for (const tag of item.tags) {
        const t = document.createElement("span");
        t.className = "badge";
        t.textContent = tag;
        els.modalTags.appendChild(t);
      }
    } else {
      els.modalTagsWrap.classList.add("hidden");
    }

    els.detailModal.classList.remove("hidden");
    document.body.style.overflow = "hidden";
  }

  function closeModal() {
    els.detailModal.classList.add("hidden");
    document.body.style.overflow = "";
  }

  function resetAllFilters() {
    state.search = "";
    state.creator = "";
    state.collection = "";
    state.chips.clear();
    els.searchInput.value = "";
    els.clearSearchBtn.classList.add("hidden");
    els.creatorSelect.value = "";
    populateCollections();
    document.querySelectorAll(".chip[data-chip]").forEach((c) => c.classList.remove("active"));
    applyFilters();
  }

  // Event listeners
  [els.btnViewSmart, els.btnViewOrynt].forEach((btn) => {
    btn.addEventListener("click", () => {
      const v = Number(btn.dataset.view);
      if (v === state.viewMode) return;
      state.viewMode = v;
      els.btnViewSmart.classList.toggle("active", v === 1);
      els.btnViewOrynt.classList.toggle("active", v === 0);
      populateSelects();
      applyFilters();
    });
  });

  let searchTimer = null;
  els.searchInput.addEventListener("input", () => {
    els.clearSearchBtn.classList.toggle("hidden", !els.searchInput.value);
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.search = els.searchInput.value;
      applyFilters();
    }, 140);
  });

  els.clearSearchBtn.addEventListener("click", () => {
    els.searchInput.value = "";
    els.clearSearchBtn.classList.add("hidden");
    state.search = "";
    applyFilters();
  });

  els.toggleFiltersBtn.addEventListener("click", () => {
    const open = els.filtersPanel.classList.toggle("open");
    els.toggleFiltersBtn.setAttribute("aria-expanded", String(open));
  });

  els.creatorSelect.addEventListener("change", () => {
    state.creator = els.creatorSelect.value;
    populateCollections();
    applyFilters();
  });

  els.collectionSelect.addEventListener("change", () => {
    state.collection = els.collectionSelect.value;
    applyFilters();
  });

  els.sortSelect.addEventListener("change", () => {
    state.sort = els.sortSelect.value;
    applyFilters();
  });

  els.chipsRow.addEventListener("click", (e) => {
    const chipBtn = e.target.closest(".chip[data-chip]");
    if (!chipBtn) return;
    const key = chipBtn.dataset.chip;
    if (state.chips.has(key)) {
      state.chips.delete(key);
      chipBtn.classList.remove("active");
    } else {
      state.chips.add(key);
      chipBtn.classList.add("active");
    }
    applyFilters();
  });

  els.resetFiltersBtn.addEventListener("click", resetAllFilters);
  els.emptyResetBtn.addEventListener("click", resetAllFilters);
  els.loadMoreBtn.addEventListener("click", renderMore);
  els.modalCloseBtn.addEventListener("click", closeModal);
  els.modalBackdrop.addEventListener("click", closeModal);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeModal();
  });

  // Load catalog
  fetch("data/catalog.json")
    .then((r) => r.json())
    .then((data) => {
      state.items = data.items || [];
      els.metaSubtitle.textContent = `${data.counts.smart} fichas Árbol · ${data.counts.orynt} Orynt3D`;
      els.generatedAt.textContent = `Actualizado: ${data.generated_at}`;
      populateSelects();
      applyFilters();
    })
    .catch((err) => {
      els.metaSubtitle.textContent = "Error al cargar el catálogo";
      console.error(err);
    });
})();
