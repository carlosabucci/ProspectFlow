import assert from "node:assert/strict";
import test from "node:test";
import {
	recordSample,
	seriesPaths,
} from "../../apps/api/src/prospectflow/static/js/series.js";

test("retains at most 24 changes from valid counts and skips duplicate updates", () => {
	const counts = Array.from({ length: 60 }, (_, index) => index);
	const history = counts.reduce(recordSample, []);
	assert.deepEqual(history, counts.slice(-24));
	assert.equal(recordSample(history, 59), history);
	assert.equal(recordSample(history, -1), history);
	assert.equal(recordSample(history, 1.2), history);
	assert.equal(recordSample(history, "123"), history);
});

test("does not invent a trend from a missing or flat series", () => {
	for (const history of [[], [0], [3, 3]]) {
		assert.equal(seriesPaths(history), null);
	}
});

test("produces a bounded monochrome path from the exact sample order", () => {
	const paths = seriesPaths([5, 9, 7]);
	assert.equal(paths.line, "M2.00 62.00 L160.00 2.00 L318.00 32.00");
	assert.equal(paths.area, `${paths.line} L318 64 L2 64 Z`);
});
