const catalog = JSON.parse(
	document.getElementById("workspace-translations").textContent,
);

export function ui(text, values = {}) {
	const message = Object.hasOwn(catalog, text) ? catalog[text] : text;
	return message.replace(/\{(\w+)\}/g, (marker, name) =>
		Object.hasOwn(values, name) ? String(values[name]) : marker,
	);
}
