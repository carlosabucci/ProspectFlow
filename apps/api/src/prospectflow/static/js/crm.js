import { ui } from "./locale.js";

const crmStatuses = new Map([
	["prospectado", ui("Prospectados")],
	["contatado", ui("Contatados")],
	["interessado", ui("Interessados")],
	["proposta_enviada", ui("Proposta enviada")],
	["fechado", ui("Fechados")],
	["perdido", ui("Perdidos")],
]);
function crmNode(id) {
	return document.getElementById(id);
}
let crmLeads = [];
let crmSelected = null;
let crmLoading = false;
let crmFocusTarget = null;
const crmNumber = new Intl.NumberFormat(document.documentElement.lang);

function crmText(tag, className, text) {
	const element = document.createElement(tag);
	if (className) {
		element.className = className;
	}
	element.textContent = text;
	return element;
}

function crmMatches() {
	const filter = crmNode("crmFilter").value;
	const search = crmNode("crmSearch")
		.value.trim()
		.toLocaleLowerCase(document.documentElement.lang);
	const matching = crmLeads.filter(
		(lead) =>
			(!filter || lead.status === filter) &&
			[lead.nome, lead.cidade, lead.email, lead.nicho].some((value) =>
				value
					?.toLocaleLowerCase(document.documentElement.lang)
					.includes(search),
			),
	);
	return { filter, matching };
}

function leadCard(lead) {
	const card = crmText("button", "crm-card", "");
	card.type = "button";
	card.dataset.lead = lead.id;
	card.append(crmText("strong", "", lead.nome || ui("Lead sem nome")));
	const details = [lead.cidade, lead.nicho].filter(Boolean).join(" · ");
	if (details) {
		card.append(crmText("span", "crm-meta", details));
	}
	if (lead.notas) {
		card.append(crmText("span", "crm-note", lead.notas));
	}
	card.addEventListener("click", () => openCRMLead(lead, card));
	return card;
}

function crmColumn(status, label, leads) {
	const column = crmText("section", "crm-column", "");
	column.dataset.status = status;
	const header = crmText("header", "", "");
	header.append(
		crmText("h3", "", label),
		crmText("span", "crm-count", crmNumber.format(leads.length)),
	);
	column.append(header);
	if (!leads.length) {
		column.append(crmText("p", "crm-empty", ui("Sem leads nesta etapa")));
	} else {
		column.append(...leads.map(leadCard));
	}
	return column;
}

function renderCRM() {
	const { filter, matching } = crmMatches();
	const board = crmNode("kanbanBoard");
	board.replaceChildren();
	for (const [status, label] of crmStatuses) {
		if (filter && filter !== status) {
			continue;
		}
		const columnLeads = matching.filter(
			(lead) =>
				lead.status === status ||
				(status === "prospectado" && !crmStatuses.has(lead.status)),
		);
		board.append(crmColumn(status, label, columnLeads));
	}
	if (!crmLoading) {
		crmNode("crmMessage").textContent = matching.length
			? ""
			: crmLeads.length
				? ui("Nenhum lead corresponde aos filtros")
				: ui("Nenhum lead nas planilhas");
	}
}

export async function loadCRM() {
	if (crmLoading) {
		return;
	}
	crmLoading = true;
	const refresh = crmNode("crmRefresh");
	refresh.disabled = true;
	crmNode("crmMessage").textContent = ui("Carregando leads…");
	try {
		const response = await fetch("/api/crm");
		if (!response.ok) {
			throw new Error(ui("CRM indisponível"));
		}
		const data = await response.json();
		if (!Array.isArray(data.leads)) {
			throw new Error(ui("Resposta do CRM inválida"));
		}
		crmLeads = data.leads;
		const closed = crmLeads.filter((lead) => lead.status === "fechado").length;
		const lost = crmLeads.filter((lead) => lead.status === "perdido").length;
		crmNode("crmStatTotal").textContent = crmNumber.format(crmLeads.length);
		crmNode("crmStatGanhos").textContent = crmNumber.format(closed);
		crmNode("crmStatPerdidos").textContent = crmNumber.format(lost);
		crmNode("crmStatAndamento").textContent = crmNumber.format(
			crmLeads.length - closed - lost,
		);
		crmLoading = false;
		renderCRM();
	} catch {
		crmNode("crmMessage").textContent = ui(
			"Não foi possível carregar os leads. Tente atualizar",
		);
	} finally {
		crmLoading = false;
		refresh.disabled = false;
	}
}

function openCRMLead(lead, card) {
	crmSelected = lead;
	crmFocusTarget = card;
	crmNode("crmLeadNome").textContent = lead.nome || ui("Lead sem nome");
	crmNode("crmLeadDetails").textContent = [lead.cidade, lead.email, lead.wpp]
		.filter(Boolean)
		.join(" · ");
	crmNode("crmLeadStatus").value = crmStatuses.has(lead.status)
		? lead.status
		: "prospectado";
	crmNode("crmLeadNota").value = lead.notas || "";
	crmNode("crmSaveMessage").textContent = "";
	const save = crmNode("crmSave");
	if (save) {
		save.disabled = !lead.id;
	}
	if (!lead.id && save) {
		crmNode("crmSaveMessage").textContent = ui(
			"A planilha não tem um e-mail ou telefone para este lead",
		);
	}
	crmNode("crmModal").showModal();
}

async function saveCRMLead(event) {
	event.preventDefault();
	const save = crmNode("crmSave");
	if (!save || save.disabled || !crmSelected?.id) {
		return;
	}
	const id = crmSelected.id;
	const message = crmNode("crmSaveMessage");
	const close = crmNode("crmModal").querySelector("[data-close-crm]");
	save.disabled = true;
	close.disabled = true;
	message.textContent = ui("Salvando…");
	try {
		const response = await fetch("/api/crm/status", {
			method: "PATCH",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({
				id,
				status: crmNode("crmLeadStatus").value,
				notas: crmNode("crmLeadNota").value,
			}),
		});
		if (!(response.ok && (await response.json()).ok)) {
			throw new Error(ui("Alteração não salva"));
		}
		crmNode("crmModal").close();
		await loadCRM();
		const refreshed = [
			...crmNode("kanbanBoard").querySelectorAll("button"),
		].find((card) => card.dataset.lead === id);
		(refreshed || crmNode("crmRefresh")).focus();
	} catch {
		message.textContent = ui(
			"Não foi possível salvar. Confira sua conexão e tente novamente",
		);
	} finally {
		save.disabled = false;
		close.disabled = false;
	}
}

for (const [status, label] of crmStatuses) {
	crmNode("crmFilter").append(new Option(label, status));
	crmNode("crmLeadStatus").append(new Option(label, status));
}
crmNode("crmSearch").addEventListener("input", renderCRM);
crmNode("crmFilter").addEventListener("change", renderCRM);
crmNode("crmRefresh").addEventListener("click", loadCRM);
crmNode("crmLeadForm").addEventListener("submit", saveCRMLead);
crmNode("crmModal")
	.querySelector("[data-close-crm]")
	.addEventListener("click", () => crmNode("crmModal").close());
crmNode("crmModal").addEventListener("cancel", (event) => {
	if (crmNode("crmModal").querySelector("[data-close-crm]").disabled) {
		event.preventDefault();
	}
});
crmNode("crmModal").addEventListener("close", () => {
	if (crmFocusTarget?.isConnected) {
		crmFocusTarget.focus();
	}
	crmSelected = null;
	crmFocusTarget = null;
});
