const toggle = document.getElementById("workspace-rail-toggle");
const railPreference = "prospectflow:compact-rail";

if (toggle) {
	function updateRail(compact) {
		document.body.classList.toggle("pf-rail-compact", compact);
		toggle.setAttribute("aria-expanded", String(!compact));
		const label = compact ? toggle.dataset.expand : toggle.dataset.collapse;
		toggle.setAttribute("aria-label", label);
		toggle.title = label;
	}

	try {
		updateRail(localStorage.getItem(railPreference) === "true");
	} catch {
		updateRail(false);
	}
	toggle.hidden = false;
	toggle.addEventListener("click", () => {
		const compact = toggle.getAttribute("aria-expanded") === "true";
		updateRail(compact);
		try {
			localStorage.setItem(railPreference, String(compact));
		} catch {
			// Navigation still works when storage is unavailable.
		}
	});
}
