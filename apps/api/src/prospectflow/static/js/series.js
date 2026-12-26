const plotWidth = 320;
const plotHeight = 64;
const inset = 2;
const maxSamples = 24;

export function recordSample(history, value) {
	if (!Number.isSafeInteger(value) || value < 0 || history.at(-1) === value) {
		return history;
	}
	return [...history, value].slice(-maxSamples);
}

export function seriesPaths(history) {
	if (history.length < 2) {
		return null;
	}
	const min = Math.min(...history);
	const range = Math.max(...history) - min;
	if (range === 0) {
		return null;
	}
	const points = history.map((value, index) => {
		const x = inset + (index / (history.length - 1)) * (plotWidth - inset * 2);
		const y =
			plotHeight - inset - ((value - min) / range) * (plotHeight - inset * 2);
		return `${x.toFixed(2)} ${y.toFixed(2)}`;
	});
	const line = `M${points.join(" L")}`;
	return {
		line,
		area: `${line} L${plotWidth - inset} ${plotHeight} L${inset} ${plotHeight} Z`,
	};
}

export function drawSeries(svg, history) {
	if (!svg) {
		return;
	}
	const paths = seriesPaths(history);
	svg.toggleAttribute("hidden", !paths);
	svg.querySelector(".ui-series-line").setAttribute("d", paths?.line ?? "");
	svg.querySelector(".ui-series-area").setAttribute("d", paths?.area ?? "");
}
