export function confirmAction(dialog, message) {
	if (dialog.open) {
		return Promise.resolve(false);
	}
	dialog.querySelector("[data-confirm-message]").textContent = message;
	dialog.returnValue = "cancel";
	return new Promise((resolve) => {
		dialog.addEventListener(
			"close",
			() => resolve(dialog.returnValue === "confirm"),
			{ once: true },
		);
		dialog.showModal();
	});
}
