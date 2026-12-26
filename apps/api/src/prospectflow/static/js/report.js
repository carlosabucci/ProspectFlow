import { ui } from "./locale.js";

const lvlClass = {
	success: "lvl-success",
	error: "lvl-error",
	warn: "lvl-warn",
	info: "lvl-info",
};
async function refresh() {
	try {
		const r = await fetch("/api/send/relatorio");
		const d = await r.json();
		const st = d.stats || {};
		document.getElementById("c-total").textContent =
			(st.whatsapp || 0) + (st.emails || 0);
		document.getElementById("c-wa").textContent = st.whatsapp || 0;
		document.getElementById("c-email").textContent = st.emails || 0;
		document.getElementById("c-err").textContent = st.errors || 0;
		const logs = d.logs || [];
		const cont = document.getElementById("logs-container");
		cont.replaceChildren();
		const empty = document.getElementById("report-empty");
		empty.hidden = logs.length > 0;
		empty.textContent = empty.dataset.emptyMessage;
		for (let i = logs.length - 1; i >= 0; i--) {
			const l = logs[i];
			const div = document.createElement("li");
			div.className = "ui-timeline-entry";
			const timestamp = document.createElement("span");
			timestamp.className = "report-log-ts";
			timestamp.textContent = l.ts;
			const message = document.createElement("span");
			message.className =
				"log-msg " +
				(Object.hasOwn(lvlClass, l.level) ? lvlClass[l.level] : "lvl-info");
			message.textContent = l.msg;
			div.append(timestamp, message);
			cont.appendChild(div);
		}
		document.getElementById("last-ts").textContent = d.ts;
	} catch (e) {
		document.getElementById("last-ts").textContent =
			`${ui("Erro")}: ${e.message}`;
	}
}
refresh();
setInterval(refresh, 5000);
