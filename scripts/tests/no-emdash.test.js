'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '../..');
const selfRelPath = path.relative(root, __filename);
const forbidden = [
	['literal em dash', /\u2014/],
	['HTML named em dash', /&mdash;/i],
	['HTML decimal em dash', /&#8212;/],
	['HTML hex em dash', /&#x2014;/i],
];

test('no tracked files contain em dashes', () => {
	const list = execFileSync('git', ['ls-files', '-z'], { cwd: root, encoding: 'utf8' });
	const files = list.split('\0').filter(Boolean).filter((f) => f !== selfRelPath);
	const violations = [];

	for (const rel of files) {
		const full = path.join(root, rel);
		let buf;
		try {
			buf = fs.readFileSync(full);
		} catch {
			continue;
		}
		if (buf.includes(0)) continue; // skip binary files
		const text = buf.toString('utf8');
		for (const [label, re] of forbidden) {
			if (re.test(text)) {
				violations.push(`${rel} (${label})`);
			}
		}
	}

	assert.deepEqual(violations, [], `Found em dashes in: ${violations.join(', ')}`);
});
