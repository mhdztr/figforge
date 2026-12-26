'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const path = require('node:path');

const stubPath = path.resolve(__dirname, '../figma-native-stub.js');

const EXPECTED_BINDING_METHODS = [
	'AddWord',
	'CheckSpelling',
	'GetAvailableDictionaries',
	'GetCorrectionsForMisspelling',
	'IgnoreWord',
	'SetDictionary',
	'disableWindowAnimations',
	'forceFocusWindow',
	'generateSubjectMaskForImage',
	'getActiveNSScreens',
	'getAppPathForProtocol',
	'getAppleIntelligenceStatus',
	'getBundleVersion',
	'getCodeSigningStatus',
	'getCurrentKeyboardLayout',
	'getExecutableVersion',
	'getGpu3dUsageAsync',
	'getGpuProcessMemoryDedicatedUsageMB',
	'getGpuProcessMemorySharedUsageMB',
	'getOSNotificationsEnabled',
	'getWindowScreenshot',
	'getWindowUnderCursor',
	'getWindowsGPUStats',
	'hasEyedropperPermission',
	'hideWindowFromAccessibility',
	'isLowPowerModeEnabled',
	'isP3ColorSpaceCapable',
	'isSystemDarkMode',
	'isWindowUnderPoint',
	'launchApp',
	'moveMouseTo',
	'registerFileTypes',
	'removeAgentRegistryLoginItem',
	'removeBundleDirectory',
	'requestEyedropperPermission',
	'sampleEyedropperAtPoint',
	'setDefaultCursor',
	'setEyedropperCursor',
	'setMenuShortcuts',
	'startCursorTracker',
	'startEyedropperSession',
	'startMemoryPressureListener',
	'stopEyedropperSession',
	'triggerHaptic',
	'unregisterFileTypes',
	'updateEyedropperColorSpace',
];

const EXPECTED_RUST_METHODS = [
	'getFonts',
	'getFontsModifiedAt',
	'getModifiedFonts',
	'getFontPreview',
	'getMacOsGpuData',
];

test('native stub exposes all 126.13.7 bindings and desktop_rust methods with safe shapes', async () => {
	const out = execFileSync(process.execPath, ['-e', `
		const stub = require(${JSON.stringify(stubPath)});
		const missingBindings = ${JSON.stringify(EXPECTED_BINDING_METHODS)}.filter(k => typeof stub[k] !== 'function');
		const missingRust = ${JSON.stringify(EXPECTED_RUST_METHODS)}.filter(k => typeof stub.desktop_rust[k] !== 'function');
		const cursorCleanup = stub.startCursorTracker(() => {});
		const memCleanup = stub.startMemoryPressureListener(() => {});
		const eyedropper = stub.startEyedropperSession();
		const screens = JSON.parse(stub.getActiveNSScreens());
		const gpuStats = stub.getWindowsGPUStats();
		console.log(JSON.stringify({
			missingBindings,
			missingRust,
			cursorCleanupType: typeof cursorCleanup,
			memCleanupType: typeof memCleanup,
			eyedropperHandle: eyedropper.__eyedropperSessionHandle,
			screensIsArray: Array.isArray(screens),
			gpuStatsIsArray: Array.isArray(gpuStats),
			fontPreview: stub.desktop_rust.getFontPreview(),
			codeSigning: stub.getCodeSigningStatus(),
		}));
	`], {
		encoding: 'utf8',
		env: { ...process.env, FIGMA_BUILTIN_FONT_AGENT_DISABLED: '1', FIGMA_FONT_AGENT_DISABLED: '1' },
	});
	const result = JSON.parse(out.trim());
	assert.deepEqual(result.missingBindings, []);
	assert.deepEqual(result.missingRust, []);
	assert.equal(result.cursorCleanupType, 'function');
	assert.equal(result.memCleanupType, 'function');
	assert.equal(result.eyedropperHandle, true);
	assert.equal(result.screensIsArray, true);
	assert.equal(result.gpuStatsIsArray, true);
	assert.equal(result.fontPreview, '');
	assert.equal(result.codeSigning, 'not_applicable');
});

test('utility process mode skips HTTP server bind and loopback self-polling', () => {
	const out = execFileSync(process.execPath, ['-e', `
		const http = require('http');
		let listenCalled = false;
		let getCalled = false;
		http.createServer = () => { listenCalled = true; throw new Error('unexpected server'); };
		http.get = () => { getCalled = true; throw new Error('unexpected http.get'); };
		process.parentPort = { on() {}, postMessage() {} };
		const stub = require(${JSON.stringify(stubPath)});
		console.log(JSON.stringify({ listenCalled, getCalled, hasFontsFn: typeof stub.desktop_rust.getFonts === 'function' }));
	`], {
		encoding: 'utf8',
		env: {
			...process.env,
			FIGMA_BUILTIN_FONT_AGENT_DISABLED: '',
			FIGMA_FONT_AGENT_DISABLED: '',
			FIGMA_FONT_AGENT_URL: '',
		},
	});
	const result = JSON.parse(out.trim());
	assert.equal(result.listenCalled, false);
	assert.equal(result.getCalled, false);
	assert.equal(result.hasFontsFn, true);
});
