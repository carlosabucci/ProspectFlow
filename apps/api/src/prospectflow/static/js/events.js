const bindings = Object.freeze({
	click: "onClick",
	change: "onChange",
	input: "onInput",
});

export function bindActions(root, actions) {
	for (const [eventType, key] of Object.entries(bindings)) {
		root.addEventListener(eventType, (event) => {
			if (!(event.target instanceof Element)) {
				return;
			}
			const control = event.target.closest(`[data-on-${eventType}]`);
			const action = control?.dataset[key];
			if (action && Object.hasOwn(actions, action)) {
				actions[action](control, event);
			}
		});
	}
}
