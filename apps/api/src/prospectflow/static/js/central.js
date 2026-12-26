import { bindActions } from "./events.js";
import { ui } from "./locale.js";

const table = document.getElementById("tabela-wrap");
const filterIds = { cidade: "f-cidade", prio: "f-prio", status: "f-status" };
const columns = ["Nome", "Nicho", "Cidade", "Prioridade", "Status", "Arquivo"];
let currentPage = 1;
let totalPages = 1;
let activeSearch;

function textElement(tag, text, className = "") {
	const element = document.createElement(tag);
	element.textContent = text;
	if (className) {
		element.className = className;
	}
	return element;
}

async function loadFilters() {
	const select = document.getElementById(filterIds.cidade);
	try {
		const response = await fetch("/api/leads/filtros");
		if (!response.ok) {
			throw new Error("City filters unavailable");
		}
		const { cidades } = await response.json();
		select.replaceChildren(
			new Option(ui("Todas"), ""),
			...cidades.map((city) => new Option(city, city)),
		);
	} catch {
		document.getElementById("catalog-filters-status").textContent = ui(
			"Não foi possível carregar as cidades.",
		);
	}
}

function filterParams(page) {
	const params = new URLSearchParams({ page, per: 50 });
	for (const [key, id] of Object.entries(filterIds)) {
		const value = document.getElementById(id).value;
		if (value) {
			params.set(key, value);
		}
	}
	return params;
}

function renderSummary(data) {
	currentPage = data.page;
	totalPages = data.pages;
	document.getElementById("paginacao").hidden = false;
	document.getElementById("pg-info").textContent = ui(
		"Página {page} de {pages} ({total} leads)",
		data,
	);
	document.getElementById("pg-prev").disabled = data.page <= 1;
	document.getElementById("pg-next").disabled = data.page >= data.pages;
	const sent = data.leads.filter((lead) => lead.enviado).length;
	const metrics = [
		[data.total, "total"],
		[sent, "enviados"],
	];
	const chips = metrics.map(([count, label]) => {
		const chip = textElement("div", "", "stat-chip");
		chip.append(textElement("strong", count), ` ${ui(label)}`);
		return chip;
	});
	document.getElementById("stats-bar").replaceChildren(...chips);
}

function leadRow(lead) {
	const row = document.createElement("tr");
	const name = textElement("span", lead.nome, "nome-cell");
	name.title = lead.nome;
	const priorityClass = lead.prio.includes("Alta")
		? "b-alta"
		: lead.prio.includes("edia")
			? "b-media"
			: "b-baixa";
	const priority = textElement("span", ui(lead.prio), `badge ${priorityClass}`);
	const status = textElement(
		"span",
		ui(lead.enviado ? "enviado" : "pendente"),
		`badge ${lead.enviado ? "b-enviado" : "b-nao"}`,
	);
	const workbook = textElement("span", lead.arquivo, "arquivo-cell");
	for (const value of [
		name,
		lead.nicho,
		lead.cidade,
		priority,
		status,
		workbook,
	]) {
		const cell = document.createElement("td");
		cell.append(value ?? "");
		row.append(cell);
	}
	return row;
}

function renderLeads(leads) {
	if (!leads.length) {
		table.replaceChildren(
			textElement("div", ui("Nenhum lead encontrado."), "loading"),
		);
		return;
	}
	const content = document.createElement("table");
	const header = content.createTHead().insertRow();
	for (const label of columns) {
		const column = textElement("th", ui(label));
		column.scope = "col";
		header.append(column);
	}
	content.createTBody().append(...leads.map(leadRow));
	table.replaceChildren(content);
}

async function findLeads(page) {
	activeSearch?.abort();
	const request = new AbortController();
	activeSearch = request;
	table.setAttribute("aria-busy", "true");
	try {
		const response = await fetch(`/api/leads/central?${filterParams(page)}`, {
			signal: request.signal,
		});
		const data = await response.json();
		if (!response.ok) {
			throw new Error(ui(data.error || "Não foi possível carregar os leads"));
		}
		if (!request.signal.aborted) {
			renderSummary(data);
			renderLeads(data.leads);
		}
	} catch (error) {
		if (!request.signal.aborted) {
			table.replaceChildren(
				textElement("div", `${ui("Erro")}: ${error.message}`, "loading"),
			);
		}
	} finally {
		if (!request.signal.aborted) {
			table.setAttribute("aria-busy", "false");
		}
	}
}

function goToPage(offset) {
	const destination = currentPage + offset;
	if (destination >= 1 && destination <= totalPages) {
		findLeads(destination);
	}
}

function resetFilters() {
	for (const id of Object.values(filterIds)) {
		document.getElementById(id).value = "";
	}
	findLeads(1);
}

bindActions(document, {
	buscar: () => findLeads(1),
	limpar: resetFilters,
	trocarPg: (element) => goToPage(Number(element.dataset.actionValue)),
});

loadFilters();
findLeads(1);
