import { loadCRM } from "./crm.js";
import {
	noteProspectingActivity,
	renderActivityEntry,
	resetProspectingActivity,
	updateProspectingMetrics,
} from "./dashboard.js";
import { confirmAction } from "./dialogs.js";
import { bindActions } from "./events.js";
import { ui } from "./locale.js";

// Estado
const settings = document.getElementById("prospecting-settings");
const settingsButton = document.getElementById("prospecting-settings-button");
settingsButton.addEventListener("click", () => {
	settings.open = !settings.open;
	if (settings.open) {
		settings.querySelector("summary").focus();
	}
});
settings.addEventListener("toggle", () => {
	settingsButton.setAttribute("aria-expanded", String(settings.open));
});
document
	.getElementById("prospecting-spreadsheets")
	.addEventListener("click", () => {
		switchTab("planilhas");
		document.getElementById("files-heading").focus();
	});

const S = {
	modo: "brasil",
	moeda: "BRL",
	allCidades: [],
	allNichos: {},
	precos: {},
	filter: { cidade: "", nicho: "" },
	retypePrios: ["Alta"],
};

function toggleRetype(el) {
	toggleSwitch(el);
	document.getElementById("retypeOpts").style.display = el.classList.contains(
		"on",
	)
		? "block"
		: "none";
}

function setRetypePrio(val) {
	const idx = S.retypePrios.indexOf(val);
	if (idx === -1) {
		S.retypePrios.push(val);
	} else {
		// Garante que pelo menos uma opção fique selecionada
		if (S.retypePrios.length > 1) {
			S.retypePrios.splice(idx, 1);
		}
	}
	for (const p of ["Alta", "Média", "Baixa"]) {
		const button = document.getElementById(`rp-${p}`);
		const selected = S.retypePrios.includes(p);
		button.setAttribute("aria-pressed", String(selected));
		button.classList.toggle("active", selected);
	}
}

// SVG Icons
const ICONS = {
	file: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><line x1="10" y1="9" x2="8" y2="9"/></svg>`,
	eye: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>`,
	dl: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
};

// Init
window.addEventListener("DOMContentLoaded", async () => {
	for (const link of document.querySelectorAll(".topbar .locale-switcher a")) {
		link.addEventListener("click", () => {
			const target = new URL(link.href);
			target.searchParams.set(
				"tab",
				document.querySelector(".layout").dataset.page,
			);
			link.href = target.href;
		});
	}
	const startTab = new URLSearchParams(location.search).get("tab");
	if (
		["dashboard", "planilhas", "enviar", "enriquecimento", "crm"].includes(
			startTab,
		)
	) {
		switchTab(startTab);
	}
	for (const button of document.querySelectorAll("[data-workspace-tab]")) {
		button.addEventListener("click", () => {
			switchTab(button.dataset.workspaceTab);
			document
				.querySelector(".page.active .workspace-heading :is(h1,h2)")
				.focus();
		});
	}
	await loadData();
	if (!document.body.dataset.demo) {
		connectSSE();
	}
});

async function loadData() {
	const r = await fetch("/api/data");
	const d = await r.json();
	S.precos = d.precos;

	// Estados
	const sel = document.getElementById("estadoSel");
	const states = d.states_br;
	sel.innerHTML = states
		.map((s) => `<option value="${s}">${s}</option>`)
		.join("");
	sel.value = "PR";

	S.allNichos = d.nichos_br;
	renderNichos(S.allNichos);
	await loadCities();
}

async function loadCities() {
	const estado = document.getElementById("estadoSel").value;
	const r = await fetch(`/api/cities?modo=${S.modo}&estado=${estado}`);
	const d = await r.json();
	S.allCidades = d.cities;
	renderCidades(S.allCidades);
}

// Modo / Moeda
async function setModo(modo, btn) {
	S.modo = modo;
	for (const b of document.querySelectorAll("#modoSeg .seg-btn")) {
		b.classList.remove("active");
	}
	btn.classList.add("active");

	// Atualiza estados
	const r = await fetch("/api/data");
	const d = await r.json();
	const states = modo === "brasil" ? d.states_br : d.states_us;
	const sel = document.getElementById("estadoSel");
	sel.innerHTML = states
		.map((s) => `<option value="${s}">${s}</option>`)
		.join("");
	sel.value = states[0] || "";

	S.allNichos = modo === "brasil" ? d.nichos_br : d.nichos_us;
	renderNichos(S.allNichos);
	await loadCities();

	// CNPJ só no Brasil
	const tc = document.getElementById("tCnpj");
	if (modo !== "brasil") {
		tc.classList.remove("on");
		tc.setAttribute("aria-checked", "false");
	}
}

function setMoeda(m, btn) {
	S.moeda = m;
	for (const b of document.querySelectorAll("#moedaSeg .seg-btn")) {
		b.classList.remove("active");
	}
	btn.classList.add("active");
	updatePrecosUI();
}

// Toggle Switch
function toggleSwitch(el) {
	el.setAttribute("aria-checked", String(el.classList.toggle("on")));
}

// Sections collapse
function toggleSection(header) {
	header.setAttribute("aria-expanded", String(header.classList.toggle("open")));
	const body = header.nextElementSibling;
	body.classList.toggle("hidden");
}

// Render Cidades
function renderCidades(cidades) {
	const container = document.getElementById("cidadeList");
	const filter = S.filter.cidade.toLowerCase();
	const filtered = cidades.filter((c) => c.toLowerCase().includes(filter));
	container.innerHTML = filtered
		.map(
			(c) => `
    <label class="check-item">
      <input type="checkbox" value="${esc(c)}" data-on-change="updateCounts"> ${esc(c)}
    </label>`,
		)
		.join("");
	updateCounts();
}

function filterList(type, val) {
	S.filter[type] = val;
	if (type === "cidade") {
		renderCidades(S.allCidades);
	} else {
		renderNichos(S.allNichos);
	}
}

// Render Nichos
function renderNichos(nichos) {
	const container = document.getElementById("nichoList");
	const filter = S.filter.nicho.toLowerCase();
	let html = "";
	for (const [cat, items] of Object.entries(nichos)) {
		const filtered = items.filter((i) => i.toLowerCase().includes(filter));
		if (!filtered.length) {
			continue;
		}
		html += `<div class="check-group-label">${esc(cat)}</div>`;
		for (const i of filtered) {
			html += `<label class="check-item"><input type="checkbox" value="${esc(i)}" data-on-change="onNichoChange"> ${esc(i)}</label>`;
		}
	}
	container.innerHTML =
		html || '<div class="check-group-label">Nenhum resultado</div>';
	updateCounts();
}

function onNichoChange() {
	updateCounts();
	updatePrecosUI();
}

// Select All / Clear
function selectAll(type) {
	const id = type === "cidade" ? "cidadeList" : "nichoList";
	for (const cb of document.querySelectorAll(`#${id} input[type="checkbox"]`)) {
		cb.checked = true;
	}
	if (type === "nicho") {
		updatePrecosUI();
	}
	updateCounts();
}
function clearAll(type) {
	const id = type === "cidade" ? "cidadeList" : "nichoList";
	for (const cb of document.querySelectorAll(`#${id} input[type="checkbox"]`)) {
		cb.checked = false;
	}
	if (type === "nicho") {
		updatePrecosUI();
	}
	updateCounts();
}

function updateCounts() {
	const c = document.querySelectorAll("#cidadeList input:checked").length;
	const n = document.querySelectorAll("#nichoList input:checked").length;
	document.getElementById("cidadeCount").textContent =
		`${c} selecionada${c !== 1 ? "s" : ""}`;
	document.getElementById("nichoCount").textContent =
		`${n} selecionado${n !== 1 ? "s" : ""}`;
}

function getSelected(listId) {
	return [...document.querySelectorAll(`#${listId} input:checked`)].map(
		(cb) => cb.value,
	);
}

// Precos UI
const PRECOS_BR = {
	dentista: 2500,
	"clínica odontológica": 3000,
	ortodontista: 2800,
	fisioterapeuta: 1800,
	psicólogo: 2000,
	nutricionista: 1800,
	médico: 3000,
	"clínica médica": 3000,
	dermatologista: 2800,
	oftalmologista: 2500,
	pediatra: 2800,
	veterinário: 2200,
	"clínica veterinária": 2500,
	"pet shop": 1500,
	barbearia: 1200,
	"salão de beleza": 1500,
	cabeleireiro: 1400,
	manicure: 900,
	spa: 2000,
	estética: 1800,
	academia: 2000,
	crossfit: 2000,
	pilates: 1800,
	yoga: 1500,
	restaurante: 1800,
	lanchonete: 1200,
	pizzaria: 1500,
	padaria: 1300,
	cafeteria: 1200,
	hamburgueria: 1300,
	advogado: 3500,
	contador: 2800,
	imobiliária: 3000,
	arquiteto: 3000,
	escola: 2500,
	cursinho: 2000,
	construtora: 3000,
	eletricista: 1500,
	mecânica: 1800,
};
const PRECOS_US = {
	dentist: 800,
	barbershop: 500,
	restaurant: 600,
	gym: 600,
	salon: 500,
	law: 1200,
	accountant: 800,
	photographer: 600,
};

function getRecomendado(nicho) {
	const db = S.moeda === "BRL" ? PRECOS_BR : PRECOS_US;
	const nl = nicho.toLowerCase();
	if (db[nl]) {
		return db[nl];
	}
	for (const [k, v] of Object.entries(db)) {
		if (nl.includes(k) || k.includes(nl)) {
			return v;
		}
	}
	return S.moeda === "BRL" ? 2000 : 700;
}

function updatePrecosUI() {
	const nichos = getSelected("nichoList");
	const container = document.getElementById("precosContainer");
	const sym = S.moeda === "BRL" ? "R$" : "$";

	if (!nichos.length) {
		container.innerHTML =
			'<div class="preco-empty">Selecione nichos para configurar precos.</div>';
		return;
	}

	container.innerHTML = nichos
		.map((n) => {
			const rec = getRecomendado(n);
			const cur =
				container.querySelector(`[data-nicho="${esc(n)}"]`)?.value || rec;
			return `
      <div class="preco-row">
        <span class="preco-nicho" title="${esc(n)}">${esc(n)}</span>
        <span class="preco-rec">${sym}${rec}</span>
        <input class="preco-input" type="number" data-nicho="${esc(n)}" value="${cur}" min="0" placeholder="${rec}">
      </div>`;
		})
		.join("");
}

function getPrecos() {
	const result = {};
	for (const e of document.querySelectorAll(".preco-input[data-nicho]")) {
		result[e.dataset.nicho] =
			parseInt(e.value, 10) || getRecomendado(e.dataset.nicho);
	}
	return result;
}

// Tabs
function switchTab(tab) {
	document.querySelector(".layout").dataset.page = tab;
	for (const b of document.querySelectorAll(".tab-btn")) {
		b.classList.toggle("active", b.dataset.workspaceTab === tab);
		if (b.dataset.workspaceTab === tab) {
			b.setAttribute("aria-current", "page");
		} else {
			b.removeAttribute("aria-current");
		}
	}
	for (const p of document.querySelectorAll(".page")) {
		p.classList.remove("active");
	}
	document.getElementById(`page-${tab}`).classList.add("active");
	if (tab === "planilhas") {
		loadFiles();
	}
	if (tab === "enviar" && !document.body.dataset.demo) {
		loadSendFiles();
	}
	if (tab === "crm") {
		loadCRM();
	}
}

// Scraping
function requestedSearch() {
	return {
		cidades: getSelected("cidadeList"),
		nichos: getSelected("nichoList"),
		max_leads: parseInt(document.getElementById("maxLeads").value, 10) || 30,
		auto_save: parseInt(document.getElementById("autoSave").value, 10) || 5,
		cnpj: document.getElementById("tCnpj").classList.contains("on"),
		gerar_email: document.getElementById("tEmail").classList.contains("on"),
		moeda: S.moeda,
		precos: getPrecos(),
		retype: document.getElementById("tRetype").classList.contains("on"),
		retype_prioridades: S.retypePrios,
	};
}

function searchSummary(search) {
	const { cidades, nichos, max_leads, cnpj, retype, retype_prioridades } =
		search;
	const summary = ui(
		"{total} buscas: {cities} cidades × {industries} nichos.\nAté {limit} leads por busca. CNPJ: {cnpj}.",
		{
			total: cidades.length * nichos.length,
			cities: cidades.length,
			industries: nichos.length,
			limit: max_leads,
			cnpj: ui(cnpj ? "Sim" : "Não"),
		},
	);
	return retype
		? `${summary}\nRetype: ${retype_prioridades.map((priority) => ui(priority)).join(" + ")}`
		: summary;
}

async function startScraping() {
	const search = requestedSearch();
	if (!(search.cidades.length && search.nichos.length)) {
		const msg = search.cidades.length
			? "Selecione pelo menos um nicho."
			: "Selecione pelo menos uma cidade.";
		noteProspectingActivity({ msg: ui(msg), level: "warn" });
		settings.open = true;
		settings.querySelector("summary").focus();
		return;
	}
	const dialog = document.getElementById("prospecting-confirm");
	if (!(await confirmAction(dialog, searchSummary(search)))) {
		return;
	}
	resetProspectingActivity();
	setRunning(true);
	try {
		const r = await fetch("/api/start", {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify(search),
		});
		const d = await r.json();
		if (!r.ok || d.error) {
			setRunning(false);
			noteProspectingActivity({
				msg: d.error || ui("Não foi possível iniciar a busca."),
				level: "error",
			});
		}
	} catch {
		noteProspectingActivity({
			msg: ui(
				"Não foi possível confirmar se a busca iniciou. Verifique a conexão.",
			),
			level: "error",
		});
	}
}

async function stopScraping() {
	await fetch("/api/stop", { method: "POST" });
	document.getElementById("btnStop").disabled = true;
}

// The browser reconnects EventSource on its own. Preserve the last confirmed status while it retries.
function initializeProspecting(message) {
	resetProspectingActivity();
	updateProspectingMetrics(message.stats, true);
	setRunning(message.running);
	applyProgress(message.progress);
}

function refreshOpenSpreadsheets() {
	if (document.getElementById("page-planilhas").classList.contains("active")) {
		loadFiles();
	}
}

const prospectingEvents = {
	init: initializeProspecting,
	log: noteProspectingActivity,
	stats: (message) => updateProspectingMetrics(message.data),
	progress: (message) => applyProgress(message.data),
	running: (message) => setRunning(message.data),
	file_added: refreshOpenSpreadsheets,
};

function connectSSE() {
	const stream = new EventSource("/api/stream");
	stream.onmessage = ({ data }) => {
		const message = JSON.parse(data);
		if (Object.hasOwn(prospectingEvents, message.type)) {
			prospectingEvents[message.type](message);
		}
	};
}

function applyProgress(p) {
	const wrap = document.getElementById("progressWrap");
	if (!p?.label) {
		wrap.classList.remove("visible");
		return;
	}
	wrap.classList.add("visible");
	const pct = p.percent || 0;
	document.getElementById("progressFill").style.width = `${pct}%`;
	document.getElementById("progressPct").textContent = `${pct}%`;
	document.getElementById("progressLabel").textContent =
		p.label || `${p.current} de ${p.total} buscas`;
	document.getElementById("s-prog").textContent = ui(
		"{current}/{total} buscas",
		p,
	);
	document
		.getElementById("progressBar")
		.setAttribute("aria-valuenow", String(pct));
}

function setRunning(running) {
	const dot = document.getElementById("statusDot");
	const txt = document.getElementById("statusText");
	const btnS = document.getElementById("btnStart");
	const btnP = document.getElementById("btnStop");
	dot.className = `status-dot${running ? " running" : ""}`;
	txt.textContent = running ? ui("Rodando...") : ui("Pronto");
	document.getElementById("prospecting-state").textContent = txt.textContent;
	btnS.disabled = running;
	btnP.disabled = !running;
	if (!running) {
		document.getElementById("progressWrap").classList.remove("visible");
	}
}

// Files
async function loadFiles() {
	const r = await fetch("/api/leads");
	const d = await r.json();
	const container = document.getElementById("filesContainer");
	if (!d.files.length) {
		container.innerHTML = `<div class="empty-state">${ICONS.file}<h3>${esc(ui("Nenhuma planilha ainda"))}</h3><p>${esc(ui("Execute um scraping para gerar as primeiras planilhas."))}</p></div>`;
		return;
	}
	container.innerHTML = d.files
		.map(
			(f) => `
    <div class="file-card">
      <span class="file-icon">${ICONS.file}</span>
      <div class="file-info">
        <div class="file-name" title="${esc(f.name)}">${esc(f.name)}</div>
        <div class="file-meta">
          <span>${esc(f.date)}</span>
          ${f.nicho ? `<span>${esc(f.nicho)}</span>` : ""}
          ${f.cidade ? `<span>${esc(f.cidade)}</span>` : ""}
          <span>${esc(f.size)}</span>
        </div>
      </div>
      <span class="file-badge badge-leads">${esc(String(f.rows))} leads</span>
      <div class="file-actions">
        <button class="btn-icon" title="${esc(ui("Visualizar"))}" data-on-click="previewFile" data-action-value="${esc(f.name)}">${ICONS.eye}</button>
        <button class="btn-icon download" title="${esc(ui("Baixar"))}" data-on-click="downloadFile" data-action-value="${esc(f.name)}">${ICONS.dl}</button>
      </div>
    </div>`,
		)
		.join("");
}

function downloadFile(name) {
	window.location.href = `/api/leads/download/${encodeURIComponent(name)}`;
}

const spreadsheetDialog = document.getElementById("previewModal");
const spreadsheetTable = document.getElementById("modalTable");
let previewRequest;

function priorityColor(priority) {
	if (priority.includes("Alta")) {
		return "site-alta";
	}
	return priority.includes("Média") ? "site-media" : "site-baixa";
}

function previewTable(headers, rows) {
	const columns = headers.slice(0, 14);
	const priority = headers.indexOf("Prioridade");
	const table = document.createElement("table");
	const header = table.createTHead().insertRow();
	for (const name of columns) {
		const th = document.createElement("th");
		th.textContent = ui(name || "");
		th.scope = "col";
		header.append(th);
	}
	const body = table.createTBody();
	for (const entry of rows) {
		const row = body.insertRow();
		for (const [index] of columns.entries()) {
			const value = String(entry[index] || "");
			const cell = row.insertCell();
			cell.title = value;
			cell.textContent = value.length > 60 ? `${value.slice(0, 57)}...` : value;
			if (index === priority) {
				cell.className = priorityColor(value);
			}
		}
	}
	return table;
}

async function previewFile(name) {
	previewRequest?.abort();
	const request = new AbortController();
	previewRequest = request;
	document.getElementById("modalTitle").textContent = name;
	const subtitle = document.getElementById("modalSub");
	subtitle.textContent = "";
	spreadsheetTable.textContent = ui("Carregando...");
	spreadsheetDialog.showModal();
	try {
		const response = await fetch(
			`/api/leads/preview/${encodeURIComponent(name)}`,
			{ signal: request.signal },
		);
		const data = await response.json();
		if (!response.ok || data.error) {
			throw new Error(data.error || ui("Não foi possível abrir a planilha."));
		}
		if (!request.signal.aborted) {
			subtitle.textContent = ui("Mostrando {shown} de {total} leads", {
				shown: data.rows.length,
				total: data.total,
			});
			spreadsheetTable.replaceChildren(previewTable(data.headers, data.rows));
		}
	} catch (error) {
		if (!request.signal.aborted) {
			spreadsheetTable.textContent = error.message;
		}
	}
}

function closePreview() {
	spreadsheetDialog.close();
}

spreadsheetDialog.addEventListener("close", () => previewRequest?.abort());

// Utils
function esc(s) {
	return String(s)
		.replace(/&/g, "&amp;")
		.replace(/</g, "&lt;")
		.replace(/>/g, "&gt;")
		.replace(/"/g, "&quot;")
		.replace(/'/g, "&#39;");
}

// Send Page
const SS = { project: "xiiter" };

function setProj(proj, btn) {
	SS.project = proj;
	for (const b of document.querySelectorAll(".proj-btn")) {
		b.classList.remove("active");
	}
	btn.classList.add("active");
}

async function loadSendFiles() {
	const r = await fetch("/api/send/files");
	const d = await r.json();
	const container = document.getElementById("sendFilesList");
	if (!d.files.length) {
		container.innerHTML =
			'<div style="color:#8e8e93;font-size:12px;padding:8px 0">' +
			esc(ui("Nenhuma planilha encontrada.")) +
			"</div>";
		return;
	}
	container.innerHTML = d.files
		.map(
			(f) =>
				`<label class="send-file-item">
      <input type="checkbox" value="${esc(f.path)}" checked>
      <span class="send-file-name" title="${esc(f.name)}">${esc(f.name)}</span>
      <span class="send-file-dir">${esc(f.dir)}</span>
    </label>`,
		)
		.join("");
}

function selectAllSendFiles() {
	for (const cb of document.querySelectorAll("#sendFilesList input")) {
		cb.checked = true;
	}
}
function clearAllSendFiles() {
	for (const cb of document.querySelectorAll("#sendFilesList input")) {
		cb.checked = false;
	}
}

function showSendNotice(message) {
	const notice = document.getElementById("send-notice");
	notice.hidden = !message;
	notice.textContent = message;
}

function outreachRequest() {
	const files = [
		...document.querySelectorAll("#sendFilesList input:checked"),
	].map((checkbox) => checkbox.value);
	const channels = [
		["tSendEmail", "email"],
		["tSendWpp", "whatsapp"],
	].flatMap(([id, name]) =>
		document.getElementById(id).classList.contains("on") ? [name] : [],
	);
	const priorities = [
		["prioAlta", "Alta"],
		["prioMedia", "Media"],
		["prioBaixa", "Baixa"],
	].flatMap(([id, priority]) =>
		document.getElementById(id).checked ? [priority] : [],
	);
	return {
		files,
		channels,
		project: SS.project,
		priorities,
		max_sends: parseInt(document.getElementById("maxSends").value, 10) || 20,
		templates: {
			email_subject: document.getElementById("tmplEmailSubj").value.trim(),
			email_body: document.getElementById("tmplEmailBody").value.trim(),
			wpp_body: document.getElementById("tmplWppBody").value.trim(),
		},
		auto_conversa: document
			.getElementById("tAutoConv")
			.classList.contains("on"),
		ac_modelo: document.getElementById("acModelo").value.trim() || "llama3",
		ac_intervalo:
			parseInt(document.getElementById("acIntervalo").value, 10) || 30,
		ac_pausa: parseInt(document.getElementById("acPausa").value, 10) || 5,
	};
}

async function startSend() {
	const body = outreachRequest();
	const rules = [
		[body.files, "Selecione pelo menos uma planilha."],
		[body.channels, "Ative pelo menos um canal (Email ou WhatsApp)."],
		[body.priorities, "Selecione pelo menos uma prioridade."],
	];
	const invalid = rules.find(([list]) => list.length === 0);
	if (invalid) {
		showSendNotice(ui(invalid[1]));
		return;
	}
	showSendNotice("");
	try {
		const r = await fetch("/api/send/start", {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify(body),
		});
		const d = await r.json();
		if (!r.ok || d.error) {
			showSendNotice(d.error || ui("Não foi possível iniciar o envio."));
			return;
		}
		setSendRunning(true);
	} catch {
		showSendNotice(ui("Não foi possível confirmar se o envio iniciou."));
	}
}

async function stopSend() {
	await fetch("/api/send/stop", { method: "POST" });
	document.getElementById("sendBtnStop").disabled = true;
}

function setSendRunning(running) {
	document.getElementById("sendBtnStart").disabled = running;
	document.getElementById("sendBtnStop").disabled = !running;
}

// Auto Conversa
let _acSSE = null;

async function startAutoConv() {
	const modelo = document.getElementById("acModelo").value.trim() || "llama3";
	const intervalo =
		parseInt(document.getElementById("acIntervalo").value, 10) || 30;
	const pausa = parseInt(document.getElementById("acPausa").value, 10) || 5;
	const r = await fetch("/api/autoconversa/start", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({ modelo, intervalo, pausa }),
	});
	const d = await r.json();
	if (d.error) {
		showSendNotice(d.error);
		return;
	}
	setAcRunning(true);
	connectAcSSE();
}

async function stopAutoConv() {
	await fetch("/api/autoconversa/stop", { method: "POST" });
	setAcRunning(false);
}

function setAcRunning(running) {
	document.getElementById("acBtnStart").disabled = running;
	document.getElementById("acBtnStop").disabled = !running;
	const badge = document.getElementById("acBadge");
	badge.textContent = running ? "🟢 Rodando" : "⚫ Parado";
	badge.className = `ac-badge ${running ? "on" : "off"}`;
}

function connectAcSSE() {
	if (_acSSE) {
		_acSSE.close();
	}
	_acSSE = new EventSource("/api/autoconversa/stream");
	_acSSE.onmessage = (e) => {
		const d = JSON.parse(e.data);
		if (d.type === "ping") {
			return;
		}
		if (d.type === "init") {
			setAcRunning(d.running);
			if (d.stats) {
				applyAcStats(d.stats);
			}
		} else if (d.type === "log") {
			appendAcLog(d);
		} else if (d.type === "running") {
			setAcRunning(d.data);
		} else if (d.type === "stats") {
			applyAcStats(d.data);
		}
	};
}

function applyAcStats(s) {
	const m = {
		respondidos: "acs-resp",
		bots_ignorados: "acs-bot",
		sem_interesse: "acs-sem",
	};
	for (const [k, id] of Object.entries(m)) {
		const el = document.getElementById(id);
		if (el) {
			el.textContent = s[k] ?? 0;
		}
	}
}

function appendAcLog({ ts, msg, level }) {
	const body = document.getElementById("acLogBody");
	if (body.children.length > 300) {
		body.removeChild(body.firstChild);
	}
	const d = document.createElement("div");
	d.className = "log-entry";
	renderActivityEntry(d, ts, msg, level);
	body.appendChild(d);
	body.scrollTop = body.scrollHeight;
}

async function loadAcConversas() {
	const r = await fetch("/api/autoconversa/historico");
	const d = await r.json();
	const modal = document.getElementById("acConvModal");
	const list = document.getElementById("acConvList");
	const sub = document.getElementById("acConvSub");
	document.getElementById("acConvCount").textContent = d.total
		? `${d.total} conversa(s)`
		: "";
	sub.textContent = `${d.total} conversa(s) registrada(s)`;
	const STATUS = { ativo: "🟢", sem_interesse: "🔴", fechado: "⚫" };
	list.innerHTML = d.conversas.length
		? d.conversas
				.map(
					(c) => `
      <div style="background:#f9f9fb;border:0.5px solid rgba(0,0,0,.08);border-radius:10px;padding:12px 14px">
        <div style="display:flex;align-items:center;justify-content:space-between">
          <div style="font-size:13px;font-weight:600;color:#1d1d1f">${esc(STATUS[c.status] || "🟡")} ${esc(c.nome)}</div>
          <div style="font-size:10px;color:#8e8e93">${esc(c.ultima_ts)}</div>
        </div>
        <div style="font-size:11px;color:#8e8e93;margin-top:3px">${esc(c.nicho)} · ${esc(c.cidade)} · ${esc(c.numero)}</div>
        <div style="font-size:12px;color:#3c3c43;margin-top:6px;font-style:italic">
          ${c.ultima_de === "nos" ? "📤 Nós: " : "📥 Eles: "}"${esc(c.ultima_msg)}"
        </div>
        <div style="font-size:10px;color:#8e8e93;margin-top:4px">
          ${esc(c.total_eles)} mensagem(ns) deles · ${esc(c.total_nos)} resposta(s) nossas
        </div>
      </div>`,
				)
				.join("")
		: '<div style="color:#8e8e93;font-size:13px;padding:12px">Nenhuma conversa registrada ainda.</div>';
	if (!modal.open) {
		modal.showModal();
	}
}

// Configurar Agente
function switchCfgTab(tab) {
	for (const t of ["basico", "servicos", "prompt"]) {
		const panel = document.getElementById(
			`cfgPanel${t.charAt(0).toUpperCase()}${t.slice(1)}`,
		);
		const btn = document.getElementById(
			`tab${t.charAt(0).toUpperCase()}${t.slice(1)}`,
		);
		const active = t === tab;
		if (panel) {
			panel.hidden = !active;
		}
		if (btn) {
			btn.setAttribute("aria-pressed", String(active));
		}
	}
}

async function openAcConfig() {
	try {
		const r = await fetch("/api/autoconversa/config");
		const cfg = await r.json();
		document.getElementById("cfgNomeAgente").value = cfg.nome_agente || "";
		document.getElementById("cfgEmpresa").value = cfg.empresa || "";
		document.getElementById("cfgObjetivo").value = cfg.objetivo || "";
		document.getElementById("cfgRegrasExtras").value = cfg.regras_extras || "";
		document.getElementById("cfgServicos").value = cfg.servicos || "";
		document.getElementById("cfgPromptCustom").value =
			cfg.system_prompt_custom || "";
	} catch {
		showSendNotice(ui("Não foi possível carregar a configuração."));
		return;
	}
	switchCfgTab("basico");
	document.getElementById("acCfgMsg").hidden = true;
	const modal = document.getElementById("acCfgModal");
	if (!modal.open) {
		modal.showModal();
	}
}

async function saveAcConfig() {
	const btn = document.getElementById("smart-config-save");
	const msg = document.getElementById("acCfgMsg");
	btn.disabled = true;
	const label = btn.textContent;
	btn.textContent = ui("Salvando…");
	try {
		const r = await fetch("/api/autoconversa/config", {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({
				nome_agente: document.getElementById("cfgNomeAgente").value,
				empresa: document.getElementById("cfgEmpresa").value,
				objetivo: document.getElementById("cfgObjetivo").value,
				regras_extras: document.getElementById("cfgRegrasExtras").value,
				servicos: document.getElementById("cfgServicos").value,
				system_prompt_custom: document.getElementById("cfgPromptCustom").value,
			}),
		});
		const d = await r.json();
		if (d.ok) {
			msg.hidden = false;
			msg.dataset.tone = "success";
			msg.textContent = ui("Configuração salva com sucesso.");
		} else {
			msg.hidden = false;
			msg.dataset.tone = "danger";
			msg.textContent = `❌ Erro ao salvar: ${d.error || "desconhecido"}`;
		}
	} catch (e) {
		msg.hidden = false;
		msg.dataset.tone = "danger";
		msg.textContent = `❌ Falha de rede: ${e.message}`;
	}
	btn.disabled = false;
	btn.textContent = label;
}

// Conecta SSE do auto-conversa ao carregar a página (verifica se já está rodando)
fetch("/api/autoconversa/status")
	.then((r) => r.json())
	.then((d) => {
		if (d.running) {
			setAcRunning(true);
			connectAcSSE();
		}
		if (d.stats) {
			applyAcStats(d.stats);
		}
	})
	.catch(() => {
		showSendNotice(ui("Não foi possível carregar o status do Auto Conversa."));
	});

function applySendStats(s) {
	const m = {
		total: "ss-total",
		emails: "ss-emails",
		whatsapp: "ss-wpp",
		errors: "ss-err",
	};
	for (const [k, id] of Object.entries(m)) {
		const el = document.getElementById(id);
		if (el) {
			el.textContent = s[k] ?? 0;
		}
	}
}

function appendSendLog({ ts, msg, level }) {
	const body = document.getElementById("sendLogBody");
	if (body.children.length > 400) {
		body.removeChild(body.firstChild);
	}
	const d = document.createElement("div");
	d.className = "log-entry";
	renderActivityEntry(d, ts, msg, level);
	body.appendChild(d);
	body.scrollTop = body.scrollHeight;
}

function clearSendLog() {
	document.getElementById("sendLogBody").innerHTML =
		'<div class="log-entry"><span class="log-ts">--:--:--</span><span class="log-msg dim">Log limpo.</span></div>';
}

let _sendEs = null;
function connectSendSSE() {
	if (_sendEs) {
		_sendEs.close();
	}
	_sendEs = new EventSource("/api/send/stream");
	_sendEs.onmessage = (e) => {
		const msg = JSON.parse(e.data);
		if (msg.type === "ping") {
			return;
		}
		if (msg.type === "init") {
			applySendStats(msg.stats);
			setSendRunning(msg.running);
		} else if (msg.type === "log") {
			appendSendLog(msg);
		} else if (msg.type === "stats") {
			applySendStats(msg.data);
		} else if (msg.type === "running") {
			setSendRunning(msg.data);
		}
	};
	_sendEs.onerror = () => setTimeout(connectSendSSE, 3000);
}

// Drag-to-scroll na tabela de planilha
(() => {
	let isDown = false,
		startX,
		startY,
		sLeft,
		sTop,
		tw = null;
	document.addEventListener("mousedown", (e) => {
		const el = e.target.closest(".table-wrap");
		if (!el) {
			return;
		}
		isDown = true;
		tw = el;
		tw.classList.add("dragging");
		startX = e.pageX;
		startY = e.pageY;
		sLeft = tw.scrollLeft;
		sTop = tw.scrollTop;
		e.preventDefault();
	});
	document.addEventListener("mousemove", (e) => {
		if (!(isDown && tw)) {
			return;
		}
		tw.scrollLeft = sLeft - (e.pageX - startX);
		tw.scrollTop = sTop - (e.pageY - startY);
	});
	document.addEventListener("mouseup", () => {
		isDown = false;
		if (tw) {
			tw.classList.remove("dragging");
			tw = null;
		}
	});
})();

// init send SSE + files on page load
window.addEventListener("DOMContentLoaded", () => {
	if (document.body.dataset.demo) {
		return;
	}
	connectSendSSE();
	pollCaptcha();
});

// CAPTCHA polling
function pollCaptcha() {
	setInterval(async () => {
		try {
			const r = await fetch("/api/captcha/status");
			const d = await r.json();
			const banner = document.getElementById("captchaBanner");
			const msg = document.getElementById("captchaMsg");
			if (d.pendente) {
				msg.textContent = d.mensagem || "Resolva o CAPTCHA no navegador.";
				banner.style.display = "flex";
			} else {
				banner.style.display = "none";
			}
		} catch {
			// The next poll will retry without replacing existing CAPTCHA feedback.
		}
	}, 4000);
}

async function captchaResolvido() {
	await fetch("/api/captcha/resolvido", { method: "POST" });
	document.getElementById("captchaBanner").style.display = "none";
}

const enrichment = Object.freeze({
	site: {
		id: "Site",
		fields: { url: "SiteUrl" },
		missing: "Informe a URL do site.",
		pending: "Analisando...",
	},
	seo: {
		id: "SEO",
		fields: { url: "SEOUrl" },
		missing: "Informe a URL.",
		pending: "Analisando SEO...",
	},
	redes: {
		id: "Redes",
		fields: { nome: "RedesNome", site: "RedesSite" },
		missing: "Informe o nome da empresa.",
		pending: "Buscando redes...",
	},
	emails: {
		id: "Emails",
		fields: { dominio: "EmailsDominio" },
		missing: "Informe o domínio.",
		pending: "Buscando emails...",
	},
	telefone: {
		id: "Telefone",
		fields: { telefone: "Telefone" },
		missing: "Informe o telefone.",
		pending: "Buscando...",
	},
	cnpj: {
		id: "CNPJ",
		fields: { cnpj: "CNPJ" },
		missing: "Informe o CNPJ.",
		pending: "Consultando...",
	},
});

async function enrich(operation) {
	const { id, fields, missing, pending } = enrichment[operation];
	const inputs = Object.entries(fields).map(([key, suffix]) => [
		key,
		document.getElementById(`enrich${suffix}`),
	]);
	const requiredInput = inputs[0][1];
	const result = `enrich${id}Result`;
	if (!requiredInput.value.trim()) {
		setEnrichResult(result, ui(missing));
		requiredInput.focus();
		return;
	}
	setEnrichResult(result, ui(pending));
	const request = Object.fromEntries(
		inputs.map(([key, input]) => [key, input.value.trim()]),
	);
	try {
		const response = await fetch(`/api/enrich/${operation}`, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify(request),
		});
		const data = await response.json();
		setEnrichResult(result, data);
	} catch {
		setEnrichResult(result, ui("Não foi possível consultar os dados."));
	}
}

function setEnrichResult(id, data) {
	const el = document.getElementById(id);
	if (!el) {
		return;
	}
	if (typeof data === "string") {
		el.textContent = data;
		return;
	}
	const pre = document.createElement("pre");
	pre.textContent = JSON.stringify(data, null, 2);
	el.replaceChildren(pre);
}

bindActions(document, {
	captchaResolvido,
	clearAll: (el) => clearAll(el.dataset.actionValue),
	clearAllSendFiles,
	clearSendLog,
	clearSmartActivity: () => {
		document.getElementById("acLogBody").replaceChildren();
	},
	closeAcCfgModal: (el, event) => {
		if (el === event.target) {
			el.close();
		}
	},
	closeAcModal: (el, event) => {
		if (el === event.target) {
			el.close();
		}
	},
	closeModal: (el, event) => {
		if (el === event.target) {
			closePreview();
		}
	},
	closePreview,
	dismissSmartConfig: () => document.getElementById("acCfgModal").close(),
	dismissSmartHistory: () => document.getElementById("acConvModal").close(),
	downloadFile: (el) => downloadFile(el.dataset.actionValue),
	enrichCNPJ: () => enrich("cnpj"),
	enrichEmails: () => enrich("emails"),
	enrichRedes: () => enrich("redes"),
	enrichSEO: () => enrich("seo"),
	enrichSite: () => enrich("site"),
	enrichTelefone: () => enrich("telefone"),
	filterList: (el) => filterList(el.dataset.actionValue, el.value),
	loadAcConversas,
	loadCities,
	loadFiles,
	loadSendFiles,
	onNichoChange,
	openAcConfig,
	previewFile: (el) => previewFile(el.dataset.actionValue),
	saveAcConfig,
	selectAll: (el) => selectAll(el.dataset.actionValue),
	selectAllSendFiles,
	setModo: (el) => setModo(el.dataset.actionValue, el),
	setMoeda: (el) => setMoeda(el.dataset.actionValue, el),
	setProj: (el) => setProj(el.dataset.actionValue, el),
	setRetypePrio: (el) => setRetypePrio(el.dataset.actionValue),
	startAutoConv,
	startScraping,
	startSend,
	stopAutoConv,
	stopScraping,
	stopSend,
	switchCfgTab: (el) => switchCfgTab(el.dataset.actionValue),
	toggleRetype,
	toggleSection,
	toggleSwitch,
	updateCounts,
});
