import { ui } from "./locale.js";
import { drawSeries, recordSample } from "./series.js";

const metricByField = Object.freeze({
	total: "s-total",
	wpp: "s-wpp",
	cnpj: "s-cnpj",
	email: "s-email",
	insta: "s-insta",
	sem_site: "s-sem",
	social: "s-social",
	site: "s-site",
});
const countFormat = new Intl.NumberFormat(document.documentElement.lang);
const activityLevels = new Set(["info", "success", "warn", "error"]);
let metricBaseline = null;
const metricHistory = new Map();

function validMetric(value) {
	return Number.isSafeInteger(value) && value >= 0;
}

export function updateProspectingMetrics(stats, initial = false) {
	const entries = Object.entries(metricByField);
	const valid = entries.every(([name]) => validMetric(stats?.[name]));
	if (!valid) {
		return;
	}
	if (
		initial ||
		metricBaseline === null ||
		entries.some(([name]) => stats[name] < metricBaseline[name])
	) {
		metricBaseline = { ...stats };
		metricHistory.clear();
	}
	for (const [name, id] of entries) {
		updateMetricSeries(name, id, stats[name]);
		const value = document.getElementById(id);
		const badge = document.getElementById(`${id}-delta`);
		const change = stats[name] - metricBaseline[name];
		value.textContent = countFormat.format(stats[name]);
		badge.hidden = change <= 0;
		badge.textContent = change > 0 ? `+${countFormat.format(change)}` : "";
		badge.title =
			change > 0 ? ui("Aumento desde a conexão ou o início da busca", {}) : "";
	}
}

function updateMetricSeries(name, id, value) {
	const history = recordSample(metricHistory.get(name) ?? [], value);
	metricHistory.set(name, history);
	drawSeries(document.getElementById(`${id}-trend`), history);
	if (name === "total") {
		const chart = document.getElementById("dashboard-chart");
		chart.hidden = history.length < 2;
		drawSeries(document.getElementById("dashboard-leads-trend"), history);
	}
}

export function noteProspectingActivity({ ts, msg, level }) {
	const panel = document.getElementById("prospecting-update");
	const text = document.getElementById("prospecting-message");
	const time = document.getElementById("prospecting-time");
	if (
		!activityLevels.has(level) ||
		typeof msg !== "string" ||
		msg.trim() === ""
	) {
		return;
	}
	if (level === "info" && ["warn", "error"].includes(panel.dataset.level)) {
		return;
	}
	panel.dataset.level = level;
	text.textContent = msg;
	time.hidden = !ts;
	time.textContent = ts ?? "";
}

export function resetProspectingActivity() {
	const panel = document.getElementById("prospecting-update");
	const time = document.getElementById("prospecting-time");
	Reflect.deleteProperty(panel.dataset, "level");
	document.getElementById("prospecting-message").textContent =
		panel.dataset.emptyMessage;
	time.hidden = true;
	time.textContent = "";
}

export function renderActivityEntry(entry, timestamp, message, level) {
	const time = document.createElement("span");
	time.className = "log-ts";
	time.textContent = timestamp;
	const text = document.createElement("span");
	text.classList.add("log-msg", activityLevels.has(level) ? level : "info");
	text.textContent = message;
	entry.append(time, text);
}
