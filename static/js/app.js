// State
const state = {
  query: "",
  platform: "all",
  industry: "all",
  bounty: "all",
  targetType: "all",
  sort: "name_asc",
  page: 1,
  perPage: 24,
  viewMode: "cards",
  isScraping: false,
  activeProgram: null,
  activeTargets: [],
  filteredModalTargets: []
};

let searchDebounceTimeout = null;
let statusPollInterval = null;

// Initialize
document.addEventListener("DOMContentLoaded", () => {
  loadStats();
  loadPrograms();
  checkScrapeStatus();
  statusPollInterval = setInterval(checkScrapeStatus, 3000);
});

// Toast notification helper
function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = `pointer-events-auto flex items-center gap-2.5 px-4 py-2.5 rounded-xl border text-xs font-medium shadow-xl backdrop-blur-md transition-all duration-300 animate-in fade-in slide-in-from-bottom-3 ${
    type === "success"
      ? "bg-emerald-950/90 border-emerald-500/40 text-emerald-200"
      : type === "error"
      ? "bg-rose-950/90 border-rose-500/40 text-rose-200"
      : "bg-slate-900/90 border-sky-500/40 text-sky-200"
  }`;

  const iconClass =
    type === "success"
      ? "fa-solid fa-check-circle text-emerald-400"
      : type === "error"
      ? "fa-solid fa-triangle-exclamation text-rose-400"
      : "fa-solid fa-info-circle text-sky-400";

  toast.innerHTML = `<i class="${iconClass}"></i><span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.classList.add("opacity-0", "translate-y-2");
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

// Industry domain icon & color mapping
function getIndustryInfo(ind) {
  const map = {
    "Agriculture & Food": { icon: "fa-wheat-awn", color: "text-lime-400" },
    "Finance & Banking": { icon: "fa-building-columns", color: "text-emerald-400" },
    "Crypto & Web3": { icon: "fa-coins", color: "text-amber-400" },
    "Healthcare & Pharma": { icon: "fa-heart-pulse", color: "text-rose-400" },
    "Government & Defense": { icon: "fa-landmark", color: "text-blue-400" },
    "E-Commerce & Retail": { icon: "fa-cart-shopping", color: "text-cyan-400" },
    "Automotive & Logistics": { icon: "fa-truck-fast", color: "text-orange-400" },
    "Telecommunications": { icon: "fa-tower-broadcast", color: "text-violet-400" },
    "Media & Entertainment": { icon: "fa-gamepad", color: "text-pink-400" },
    "Education & Research": { icon: "fa-graduation-cap", color: "text-yellow-400" },
    "Energy & Utilities": { icon: "fa-bolt", color: "text-amber-300" },
    "Technology & SaaS": { icon: "fa-microchip", color: "text-sky-400" }
  };
  return map[ind] || { icon: "fa-layer-group", color: "text-slate-400" };
}

// Fetch and render platform statistics
async function loadStats() {
  try {
    const res = await fetch("/api/stats");
    const data = await res.json();

    document.getElementById("stat-total-programs").innerText = (data.total_programs || 0).toLocaleString();
    document.getElementById("stat-paid-bounties").innerText = (data.paid_bounties || 0).toLocaleString();
    document.getElementById("stat-vdp-programs").innerText = (data.vdp_count || 0).toLocaleString();
    document.getElementById("stat-total-assets").innerText = (data.total_in_scope_targets || 0).toLocaleString();
    document.getElementById("stat-wildcards").innerText = (data.wildcard_targets || 0).toLocaleString();

    if (data.last_sync && data.last_sync.completed_at) {
      const syncDate = new Date(data.last_sync.completed_at);
      document.getElementById("last-sync-time").innerText = `Last synced: ${syncDate.toLocaleTimeString()}`;
    }
  } catch (err) {
    console.error("Failed to load stats:", err);
  }
}

// Check real-time scrape status
async function checkScrapeStatus() {
  try {
    const res = await fetch("/api/scrape/status");
    const status = await res.json();

    const pill = document.getElementById("scrape-status-pill");
    const dot = document.getElementById("status-dot");
    const text = document.getElementById("status-text");
    const banner = document.getElementById("sync-banner");
    const syncBtn = document.getElementById("btn-sync");
    const syncIcon = document.getElementById("sync-icon");
    const syncBtnText = document.getElementById("sync-btn-text");

    if (status.is_running) {
      state.isScraping = true;
      pill.classList.remove("hidden");
      dot.className = "w-2 h-2 rounded-full bg-amber-400 animate-ping";
      text.innerText = status.status || "Syncing...";

      banner.classList.remove("hidden");
      document.getElementById("banner-title").innerText = `Scraping: ${status.current_job}`;
      document.getElementById("banner-desc").innerText = status.status;

      const pct = status.total_tasks > 0 ? (status.progress / status.total_tasks) * 100 : 25;
      document.getElementById("banner-progress-bar").style.width = `${Math.min(pct, 95)}%`;

      syncBtn.disabled = true;
      syncBtn.classList.add("opacity-50", "cursor-not-allowed");
      syncIcon.classList.add("fa-spin");
      syncBtnText.innerText = "Syncing...";
    } else {
      if (state.isScraping) {
        // Just finished scraping
        state.isScraping = false;
        showToast("Bug bounty database successfully updated!", "success");
        loadStats();
        loadPrograms();
      }

      pill.classList.remove("hidden");
      dot.className = "w-2 h-2 rounded-full bg-emerald-400";
      text.innerText = "Synced";
      banner.classList.add("hidden");

      syncBtn.disabled = false;
      syncBtn.classList.remove("opacity-50", "cursor-not-allowed");
      syncIcon.classList.remove("fa-spin");
      syncBtnText.innerText = "Scrape Now";
    }
  } catch (err) {
    console.error("Failed to check scrape status:", err);
  }
}

// Trigger a scrape
async function triggerScrape() {
  if (state.isScraping) return;
  try {
    showToast("Launching background bug bounty scraper...", "info");
    const res = await fetch("/api/scrape/trigger", { method: "POST" });
    const data = await res.json();
    checkScrapeStatus();
  } catch (err) {
    showToast("Error triggering scrape: " + err.message, "error");
  }
}

// Fetch and render programs with active filters
async function loadPrograms() {
  const grid = document.getElementById("programs-grid");
  const tableBody = document.getElementById("programs-table-body");
  const emptyState = document.getElementById("empty-state");
  const countText = document.getElementById("results-count-text");

  const params = new URLSearchParams();
  if (state.query) params.append("q", state.query);
  if (state.platform && state.platform !== "all") params.append("platform", state.platform);
  if (state.industry && state.industry !== "all") params.append("industry", state.industry);
  if (state.bounty === "paid") params.append("bounties_only", "true");
  if (state.bounty === "vdp") params.append("bounties_only", "false");
  if (state.targetType && state.targetType !== "all") params.append("target_type", state.targetType);
  params.append("sort", state.sort);
  params.append("page", state.page);
  params.append("per_page", state.perPage);

  try {
    const res = await fetch(`/api/programs?${params.toString()}`);
    const data = await res.json();
    const items = data.items || [];
    const pagination = data.pagination || {};

    // Update pagination UI
    document.getElementById("current-page-num").innerText = pagination.page || 1;
    document.getElementById("total-pages-num").innerText = pagination.total_pages || 1;
    document.getElementById("btn-prev-page").disabled = !pagination.has_prev;
    document.getElementById("btn-next-page").disabled = !pagination.has_next;

    countText.innerText = `Showing ${items.length} of ${(pagination.total_items || 0).toLocaleString()} programs`;

    if (items.length === 0) {
      grid.innerHTML = "";
      tableBody.innerHTML = "";
      grid.classList.add("hidden");
      document.getElementById("programs-table-container").classList.add("hidden");
      emptyState.classList.remove("hidden");
      return;
    }

    emptyState.classList.add("hidden");

    if (state.viewMode === "cards") {
      grid.classList.remove("hidden");
      document.getElementById("programs-table-container").classList.add("hidden");
      renderCards(items);
    } else {
      grid.classList.add("hidden");
      document.getElementById("programs-table-container").classList.remove("hidden");
      renderTable(items);
    }
  } catch (err) {
    console.error("Failed to load programs:", err);
    countText.innerText = "Error loading programs";
  }
}

// Render Card Grid View
function renderCards(programs) {
  const container = document.getElementById("programs-grid");
  container.innerHTML = programs.map(p => {
    const platBadgeClass = `badge-${p.platform}`;
    const indInfo = getIndustryInfo(p.industry);
    const indBadge = `<span class="px-2 py-0.5 rounded text-[10px] font-medium bg-slate-800 text-slate-300 border border-white/10 flex items-center gap-1">
      <i class="fa-solid ${indInfo.icon} ${indInfo.color}"></i> ${escapeHtml(p.industry || "General")}
    </span>`;

    const bountyBadge = p.offers_bounties
      ? `<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 flex items-center gap-1">
           <i class="fa-solid fa-sack-dollar text-[9px]"></i> Cash Bounty
         </span>`
      : `<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30 flex items-center gap-1">
           <i class="fa-solid fa-medal text-[9px]"></i> VDP / Swag
         </span>`;

    const maxBountyDisplay = p.max_bounty > 0
      ? `<span class="text-xs font-semibold text-emerald-400">Up to $${p.max_bounty.toLocaleString()}</span>`
      : "";

    return `
      <div class="glass-panel p-5 rounded-xl border border-white/10 card-hover flex flex-col justify-between space-y-4">
        <div>
          <!-- Top Row: Platform, Industry & Bounty Type -->
          <div class="flex items-center justify-between gap-2 flex-wrap">
            <span class="px-2 py-0.5 rounded text-[10px] font-extrabold uppercase tracking-wider ${platBadgeClass}">
              ${p.platform}
            </span>
            <div class="flex items-center gap-1.5 flex-wrap">
              ${indBadge}
              ${bountyBadge}
            </div>
          </div>

          <!-- Title & Link -->
          <div class="mt-3">
            <h3 class="text-base font-bold text-white hover:text-sky-300 transition line-clamp-1" title="${escapeHtml(p.name)}">
              ${escapeHtml(p.name)}
            </h3>
            <p class="text-xs text-slate-400 font-mono mt-0.5">@${escapeHtml(p.handle)}</p>
          </div>
        </div>

        <!-- Scope & Rewards Info -->
        <div class="pt-3 border-t border-white/5 space-y-3">
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-400 flex items-center gap-1.5">
              <i class="fa-solid fa-bullseye text-sky-400 text-[11px]"></i>
              In-Scope Assets:
            </span>
            <span class="font-bold text-white px-2 py-0.5 bg-slate-800 rounded border border-white/10">
              ${(p.in_scope_count || 0).toLocaleString()}
            </span>
          </div>

          ${maxBountyDisplay ? `
          <div class="flex items-center justify-between text-xs">
            <span class="text-slate-400">Max Bounty:</span>
            ${maxBountyDisplay}
          </div>` : ""}

          <!-- Action buttons -->
          <div class="grid grid-cols-2 gap-2 pt-1">
            <button onclick="openScopeModal('${p.id}')" class="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-white/10 transition flex items-center justify-center gap-1.5 active:scale-95">
              <i class="fa-solid fa-magnifying-glass text-sky-400"></i>
              <span>View Scope</span>
            </button>
            <a href="${p.url}" target="_blank" rel="noopener noreferrer" class="px-3 py-1.5 rounded-lg text-xs font-medium bg-sky-500/10 hover:bg-sky-500/20 text-sky-300 border border-sky-500/20 transition flex items-center justify-center gap-1.5">
              <span>Program</span>
              <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
            </a>
          </div>
        </div>
      </div>
    `;
  }).join("");
}

// Render Table View
function renderTable(programs) {
  const tbody = document.getElementById("programs-table-body");
  tbody.innerHTML = programs.map(p => {
    const platBadgeClass = `badge-${p.platform}`;
    const bountyBadge = p.offers_bounties
      ? `<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">Cash Bounty</span>`
      : `<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30">VDP Only</span>`;

    return `
      <tr class="hover:bg-slate-800/40 transition">
        <td class="px-4 py-3 whitespace-nowrap">
          <span class="px-2 py-0.5 rounded text-[10px] font-extrabold uppercase ${platBadgeClass}">${p.platform}</span>
        </td>
        <td class="px-4 py-3">
          <div class="font-bold text-white text-xs">${escapeHtml(p.name)}</div>
          <div class="flex items-center gap-2 mt-0.5">
            <span class="text-[11px] text-slate-400 font-mono">@${escapeHtml(p.handle)}</span>
            <span class="text-[10px] text-slate-400 px-1.5 py-0.2 rounded bg-slate-800 border border-white/5 flex items-center gap-1">
              <i class="fa-solid ${getIndustryInfo(p.industry).icon} ${getIndustryInfo(p.industry).color} text-[9px]"></i>
              ${escapeHtml(p.industry || "General")}
            </span>
          </div>
        </td>
        <td class="px-4 py-3 whitespace-nowrap">
          <div class="flex items-center gap-2">
            ${bountyBadge}
            ${p.max_bounty > 0 ? `<span class="text-xs font-semibold text-emerald-400">Up to $${p.max_bounty.toLocaleString()}</span>` : ""}
          </div>
        </td>
        <td class="px-4 py-3 whitespace-nowrap text-center">
          <span class="font-bold text-white px-2.5 py-0.5 bg-slate-800 rounded border border-white/10 text-xs">
            ${(p.in_scope_count || 0).toLocaleString()}
          </span>
        </td>
        <td class="px-4 py-3 whitespace-nowrap text-right space-x-1">
          <button onclick="openScopeModal('${p.id}')" class="px-2.5 py-1 rounded text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-white/10 transition">
            Scope
          </button>
          <a href="${p.url}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1 rounded text-xs font-medium bg-sky-500/20 hover:bg-sky-500/30 text-sky-300 border border-sky-500/30 transition inline-block">
            <i class="fa-solid fa-arrow-up-right-from-square"></i>
          </a>
        </td>
      </tr>
    `;
  }).join("");
}

// Scope Modal Operations
async function openScopeModal(programId) {
  const modal = document.getElementById("scope-modal");
  const list = document.getElementById("modal-targets-list");
  list.innerHTML = `<div class="p-8 text-center text-slate-400 text-xs"><i class="fa-solid fa-circle-notch fa-spin text-sky-400 text-lg mb-2"></i><p>Loading targets scope...</p></div>`;
  modal.classList.remove("hidden");

  try {
    const res = await fetch(`/api/programs/${programId}`);
    if (!res.ok) throw new Error("Program not found");
    const prog = await res.json();

    state.activeProgram = prog;
    state.activeTargets = prog.targets || [];
    state.filteredModalTargets = [...state.activeTargets];

    document.getElementById("modal-program-name").innerText = prog.name;
    document.getElementById("modal-program-link").href = prog.url;
    document.getElementById("modal-platform-badge").className = `px-2 py-0.5 rounded text-[11px] font-bold uppercase tracking-wider badge-${prog.platform}`;
    document.getElementById("modal-platform-badge").innerText = prog.platform === "independent" ? "Independent (Self-Hosted)" : prog.platform;

    const indInfo = getIndustryInfo(prog.industry);
    const indBadge = document.getElementById("modal-industry-badge");
    if (indBadge) {
      indBadge.innerHTML = `<i class="fa-solid ${indInfo.icon} ${indInfo.color}"></i> ${escapeHtml(prog.industry || "General")}`;
    }

    const bBadge = document.getElementById("modal-bounty-badge");
    if (prog.offers_bounties) {
      bBadge.className = "px-2 py-0.5 rounded text-[11px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30";
      bBadge.innerText = prog.max_bounty > 0 ? `Bounty (Up to $${prog.max_bounty.toLocaleString()})` : "Cash Bounty";
    } else {
      bBadge.className = "px-2 py-0.5 rounded text-[11px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30";
      bBadge.innerText = "VDP / Swag Only";
    }

    document.getElementById("modal-scope-search").value = "";
    renderModalTargets();
  } catch (err) {
    list.innerHTML = `<div class="p-8 text-center text-rose-400 text-xs">Error loading program scope: ${err.message}</div>`;
  }
}

function renderModalTargets() {
  const list = document.getElementById("modal-targets-list");
  const targets = state.filteredModalTargets;
  document.getElementById("modal-targets-count").innerText = `${targets.length} targets shown`;

  if (targets.length === 0) {
    list.innerHTML = `<div class="p-8 text-center text-slate-500 text-xs">No targets match your filter.</div>`;
    return;
  }

  list.innerHTML = targets.map((t, index) => {
    const inScope = t.in_scope;
    const typeColor = {
      wildcard: "bg-cyan-500/20 text-cyan-300 border-cyan-500/30",
      domain: "bg-blue-500/20 text-blue-300 border-blue-500/30",
      url: "bg-indigo-500/20 text-indigo-300 border-indigo-500/30",
      cidr: "bg-purple-500/20 text-purple-300 border-purple-500/30",
      android: "bg-emerald-500/20 text-emerald-300 border-emerald-500/30",
      ios: "bg-slate-500/20 text-slate-300 border-slate-500/30",
      source_code: "bg-orange-500/20 text-orange-300 border-orange-500/30"
    }[t.target_type] || "bg-slate-700/50 text-slate-300 border-white/10";

    return `
      <div class="flex items-center justify-between p-2.5 rounded-lg bg-slate-950/70 border ${inScope ? 'border-white/5' : 'border-rose-500/20 opacity-70'} hover:border-sky-500/30 transition group">
        <div class="flex items-center gap-2 overflow-hidden flex-1 mr-2">
          <span class="px-2 py-0.5 rounded text-[10px] font-mono font-bold uppercase border ${typeColor}">
            ${t.target_type}
          </span>
          <span class="font-mono text-xs text-slate-200 select-all truncate ${!inScope ? 'line-through text-slate-400' : ''}" title="${escapeHtml(t.target)}">
            ${escapeHtml(t.target)}
          </span>
          ${!inScope ? '<span class="text-[10px] text-rose-400 font-bold ml-1">(Out of Scope)</span>' : ''}
          ${inScope && !t.eligible_for_bounty ? '<span class="text-[10px] text-amber-400 font-medium ml-1">(No Bounty)</span>' : ''}
        </div>
        <button onclick="copyToClipboard('${escapeJs(t.target)}')" class="opacity-0 group-hover:opacity-100 px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs transition" title="Copy target">
          <i class="fa-regular fa-copy"></i>
        </button>
      </div>
    `;
  }).join("");
}

function filterModalScope(query) {
  const q = query.trim().toLowerCase();
  if (!q) {
    state.filteredModalTargets = [...state.activeTargets];
  } else {
    state.filteredModalTargets = state.activeTargets.filter(t =>
      t.target.toLowerCase().includes(q) || t.target_type.toLowerCase().includes(q)
    );
  }
  renderModalTargets();
}

function copyAllModalTargets() {
  const inScope = state.activeTargets.filter(t => t.in_scope).map(t => t.target);
  if (inScope.length === 0) {
    showToast("No in-scope targets to copy", "error");
    return;
  }
  copyToClipboard(inScope.join("\n"));
  showToast(`Copied ${inScope.length} in-scope targets to clipboard!`, "success");
}

function closeScopeModal() {
  document.getElementById("scope-modal").classList.add("hidden");
  state.activeProgram = null;
  state.activeTargets = [];
}

// Recon Export Operations
function openExportModal() {
  document.getElementById("export-modal").classList.remove("hidden");
}

function closeExportModal() {
  document.getElementById("export-modal").classList.add("hidden");
}

// Google Dork & RFC 9116 Scanner Operations
async function openDorkModal() {
  const modal = document.getElementById("dork-modal");
  modal.classList.remove("hidden");
  loadDorkPresets();
}

function closeDorkModal() {
  document.getElementById("dork-modal").classList.add("hidden");
  document.getElementById("probe-result-box").classList.add("hidden");
}

async function loadDorkPresets() {
  const container = document.getElementById("dorks-preset-list");
  try {
    const res = await fetch("/api/dork/presets");
    const data = await res.json();
    const presets = data.presets || [];

    container.innerHTML = presets.map(p => `
      <div class="p-3.5 rounded-xl bg-slate-950/80 border border-white/5 hover:border-purple-500/30 transition space-y-2 group">
        <div class="flex items-center justify-between">
          <div class="font-bold text-white text-xs flex items-center gap-1.5">
            <span class="w-1.5 h-1.5 rounded-full bg-purple-400"></span>
            ${escapeHtml(p.title)}
          </div>
          <div class="flex items-center gap-1.5">
            <button onclick="copyToClipboard('${escapeJs(p.dork)}')" class="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] transition flex items-center gap-1" title="Copy Google Dork">
              <i class="fa-regular fa-copy"></i>
              <span>Copy</span>
            </button>
            <a href="https://www.google.com/search?q=${encodeURIComponent(p.dork)}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1 rounded bg-purple-500/20 hover:bg-purple-500/30 text-purple-300 border border-purple-500/30 text-[11px] font-semibold transition flex items-center gap-1">
              <i class="fa-solid fa-arrow-up-right-from-square text-[9px]"></i>
              <span>Search Google</span>
            </a>
          </div>
        </div>
        <div class="p-2 rounded bg-slate-900 border border-white/5 font-mono text-[11px] text-purple-200 select-all break-all">
          ${escapeHtml(p.dork)}
        </div>
        <p class="text-[11px] text-slate-400">${escapeHtml(p.description)}</p>
      </div>
    `).join("");
  } catch (err) {
    container.innerHTML = `<div class="p-4 text-xs text-rose-400">Failed to load Google Dorks: ${err.message}</div>`;
  }
}

async function probeCompanyDomain() {
  const input = document.getElementById("probe-domain-input");
  const resultBox = document.getElementById("probe-result-box");
  const btn = document.getElementById("btn-probe");
  const icon = document.getElementById("probe-icon");
  const domain = input.value.trim();

  if (!domain) {
    showToast("Please enter a domain to scan (e.g. stripe.com)", "error");
    return;
  }

  btn.disabled = true;
  btn.classList.add("opacity-50", "cursor-not-allowed");
  icon.className = "fa-solid fa-circle-notch fa-spin";
  resultBox.className = "p-3 rounded-lg border text-xs bg-slate-950 border-sky-500/30 text-sky-300 flex items-center gap-2";
  resultBox.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin"></i><span>Scanning RFC 9116 security.txt on ${escapeHtml(domain)}...</span>`;
  resultBox.classList.remove("hidden");

  try {
    const res = await fetch(`/api/dork/probe?domain=${encodeURIComponent(domain)}&auto_ingest=true`, {
      method: "POST"
    });
    const data = await res.json();

    if (data.found) {
      resultBox.className = "p-3 rounded-lg border text-xs bg-emerald-950/80 border-emerald-500/40 text-emerald-200 space-y-2";
      resultBox.innerHTML = `
        <div class="font-bold flex items-center gap-1.5 text-emerald-300">
          <i class="fa-solid fa-check-circle"></i>
          <span>Success! Discovered security disclosure policy on ${escapeHtml(domain)}</span>
        </div>
        <div class="space-y-1 text-slate-300 text-[11px]">
          <div><strong class="text-white">Policy URL:</strong> <a href="${data.program.url}" target="_blank" class="text-sky-400 hover:underline">${escapeHtml(data.program.url)}</a></div>
          <div><strong class="text-white">Bounty Status:</strong> ${data.program.offers_bounties ? '<span class="text-emerald-400 font-bold">Offers Cash Rewards / Bounty</span>' : '<span class="text-amber-400">VDP / Responsible Disclosure</span>'}</div>
          <div><strong class="text-white">In-Scope Assets:</strong> ${data.targets_count} assets ingested (*.${escapeHtml(domain)})</div>
        </div>
      `;
      showToast(`Added ${domain} bug bounty program to database!`, "success");
      loadStats();
      loadPrograms();
    } else {
      resultBox.className = "p-3 rounded-lg border text-xs bg-amber-950/80 border-amber-500/40 text-amber-200 space-y-1";
      resultBox.innerHTML = `
        <div class="font-bold flex items-center gap-1.5">
          <i class="fa-solid fa-triangle-exclamation"></i>
          <span>No RFC 9116 security.txt discovered on ${escapeHtml(domain)}</span>
        </div>
        <div class="text-[11px] text-slate-400">
          The domain either hosts their disclosure policy on an unstandardized path or uses a third-party platform. Try running one of the Google Dorks below!
        </div>
      `;
    }
  } catch (err) {
    resultBox.className = "p-3 rounded-lg border text-xs bg-rose-950/80 border-rose-500/40 text-rose-200";
    resultBox.innerHTML = `Error probing domain: ${err.message}`;
  } finally {
    btn.disabled = false;
    btn.classList.remove("opacity-50", "cursor-not-allowed");
    icon.className = "fa-solid fa-magnifying-glass";
  }
}

function downloadExport() {
  const platform = document.getElementById("export-platform").value;
  const targetType = document.getElementById("export-type").value;
  const format = document.querySelector('input[name="export-format"]:checked').value;

  const params = new URLSearchParams({
    format: format,
    platform: platform,
    target_type: targetType
  });

  const url = `/api/export?${params.toString()}`;
  window.open(url, "_blank");
  closeExportModal();
  showToast(`Downloading scope targets (${targetType} - ${format})...`, "success");
}

// Filter and Navigation Handlers
function handleSearch(val) {
  clearTimeout(searchDebounceTimeout);
  const clearBtn = document.getElementById("clear-search");
  if (val.trim()) {
    clearBtn.classList.remove("hidden");
  } else {
    clearBtn.classList.add("hidden");
  }

  searchDebounceTimeout = setTimeout(() => {
    state.query = val.trim();
    state.page = 1;
    loadPrograms();
  }, 350);
}

function clearSearch() {
  document.getElementById("search-input").value = "";
  document.getElementById("clear-search").classList.add("hidden");
  state.query = "";
  state.page = 1;
  loadPrograms();
}

function setPlatform(platform) {
  state.platform = platform;
  state.page = 1;

  document.querySelectorAll(".platform-tab").forEach(tab => {
    if (tab.dataset.platform === platform) {
      tab.className = "platform-tab px-2.5 py-1 rounded-md text-xs font-semibold bg-sky-500 text-white border border-sky-400/30";
    } else {
      tab.className = "platform-tab px-2.5 py-1 rounded-md text-xs font-semibold bg-slate-800 text-slate-300 hover:text-white border border-white/10";
    }
  });

  loadPrograms();
}

function handleFilterChange() {
  state.industry = document.getElementById("filter-industry").value;
  state.bounty = document.getElementById("filter-bounty").value;
  state.targetType = document.getElementById("filter-target-type").value;
  state.sort = document.getElementById("sort-select").value;
  state.page = 1;
  loadPrograms();
}

function clearAllFilters() {
  document.getElementById("search-input").value = "";
  document.getElementById("clear-search").classList.add("hidden");
  document.getElementById("filter-industry").value = "all";
  document.getElementById("filter-bounty").value = "all";
  document.getElementById("filter-target-type").value = "all";
  document.getElementById("sort-select").value = "name_asc";
  state.query = "";
  state.industry = "all";
  state.bounty = "all";
  state.targetType = "all";
  state.sort = "name_asc";
  setPlatform("all");
}

function setViewMode(mode) {
  state.viewMode = mode;
  const cardsBtn = document.getElementById("view-cards-btn");
  const tableBtn = document.getElementById("view-table-btn");

  if (mode === "cards") {
    cardsBtn.className = "px-2.5 py-1 rounded text-xs font-medium bg-sky-500 text-white";
    tableBtn.className = "px-2.5 py-1 rounded text-xs font-medium text-slate-400 hover:text-white";
  } else {
    cardsBtn.className = "px-2.5 py-1 rounded text-xs font-medium text-slate-400 hover:text-white";
    tableBtn.className = "px-2.5 py-1 rounded text-xs font-medium bg-sky-500 text-white";
  }

  loadPrograms();
}

function prevPage() {
  if (state.page > 1) {
    state.page--;
    loadPrograms();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

function nextPage() {
  state.page++;
  loadPrograms();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// Utilities
function copyToClipboard(text) {
  navigator.clipboard.writeText(text).then(() => {
    showToast("Copied to clipboard!", "success");
  }).catch(() => {
    showToast("Failed to copy", "error");
  });
}

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function escapeJs(str) {
  if (!str) return "";
  return String(str).replace(/'/g, "\\'").replace(/"/g, '\\"');
}
