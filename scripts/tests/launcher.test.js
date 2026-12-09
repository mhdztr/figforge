const { test } = require('node:test');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const path = require('node:path');
const launcher = path.resolve(__dirname, '../launcher-common.sh');

function launch(options = {}) {
  const probe = options.probe ?? 'printf "number of extensions: 1\\n    GLX (opcode: 150)\\n"';
  const output = execFileSync('bash', ['-c', `source "$1"
    log_message() { printf 'LOG:%s\\n' "$1"; }
    nvidia_kernel_module_version() { printf '%s' "\${TEST_NV_KERNEL:-}"; }
    nvidia_userspace_version() { printf '%s' "\${TEST_NV_USER:-}"; }
    meminfo_value() { case "$1" in
      MemAvailable) printf '%s' "\${TEST_MEM_AVAILABLE:-16777216}" ;;
      SwapTotal) printf '%s' "\${TEST_SWAP_TOTAL:-0}" ;;
    esac; }
    xdpyinfo() { ${probe}; }
    timeout() { shift; "$@"; }
    ${options.missingTools ? 'unset -f xdpyinfo timeout; PATH=/nonexistent' : ''}
    detect_display_backend
    build_electron_args "\${PACKAGE_TYPE:-appimage}" || exit 1
    printf 'ARG:%s\\n' "\${electron_args[@]}"`, 'test', launcher], {
    encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'],
    env: { ...process.env, DISPLAY: ':test', WAYLAND_DISPLAY: '', FIGMA_USE_X11: '',
      FIGMA_USE_WAYLAND: '', FIGMA_RENDERER: '', ...options.env },
  }).trim();
  const lines = output === '' ? [] : output.split('\n');
  return {
    args: lines.filter(line => line.startsWith('ARG:')).map(line => line.slice(4)),
    logs: lines.filter(line => line.startsWith('LOG:')).map(line => line.slice(4)),
  };
}

function launchArgs(options = {}) {
  return launch(options).args;
}

test('X11 with GLX retains Electron graphics defaults', () => {
  const args = launchArgs();
  assert.ok(args.includes('--no-sandbox'));
  assert.ok(!args.some(arg => arg.startsWith('--use-angle')));
  assert.ok(!args.some(arg => arg.startsWith('--ozone-platform')));
});

test('X11 without GLX selects SwiftShader and keeps WebGL enabled for every package', () => {
  for (const type of ['appimage', 'deb', 'rpm']) {
    const args = launchArgs({ probe: 'printf "number of extensions: 1\\n    RENDER\\n"', env: { PACKAGE_TYPE: type } });
    assert.ok(args.includes('--use-angle=swiftshader'));
    assert.ok(args.includes('--use-gl=angle'));
    assert.ok(!args.includes('--disable-gpu'));
  }
});

test('XWayland retains X11 compatibility backend and probes that display', () => {
  const args = launchArgs({ probe: 'printf "number of extensions: 0\\n"', env: { WAYLAND_DISPLAY: 'wayland-0' } });
  assert.ok(args.includes('--ozone-platform=x11'));
  assert.ok(args.includes('--use-angle=swiftshader'));
});

test('native Wayland opt-in bypasses X11 probe', () => {
  const args = launchArgs({ probe: 'echo "unexpected probe" >&2; exit 99', env: { WAYLAND_DISPLAY: 'wayland-0', FIGMA_USE_WAYLAND: '1' } });
  assert.ok(args.includes('--ozone-platform=wayland'));
  assert.ok(!args.includes('--use-angle=swiftshader'));
});

test('Wayland session without DISPLAY uses native Wayland automatically', () => {
  const args = launchArgs({ env: { DISPLAY: '', WAYLAND_DISPLAY: 'wayland-0' } });
  assert.ok(args.includes('--ozone-platform=wayland'));
});

test('explicit X11 preference takes precedence over native Wayland opt-in', () => {
  const args = launchArgs({ env: { WAYLAND_DISPLAY: 'wayland-0', FIGMA_USE_WAYLAND: '1', FIGMA_USE_X11: '1' } });
  assert.ok(args.includes('--ozone-platform=x11'));
});

test('failed, malformed, or unavailable X11 probe preserves graphics defaults', () => {
  for (const options of [{ probe: 'return 1' }, { probe: 'echo incomplete' }, { missingTools: true }]) {
    assert.ok(!launchArgs(options).includes('--use-angle=swiftshader'));
  }
});

test('hardware override bypasses automatic software selection', () => {
  const args = launchArgs({ probe: 'echo "unexpected probe" >&2; exit 99', env: { FIGMA_RENDERER: 'hardware' } });
  assert.ok(!args.includes('--use-angle=swiftshader'));
});

test('software override works without probe tools, including native Wayland', () => {
  const args = launchArgs({ missingTools: true, env: { FIGMA_RENDERER: 'software', WAYLAND_DISPLAY: 'wayland-0', FIGMA_USE_WAYLAND: '1' } });
  assert.ok(args.includes('--ozone-platform=wayland'));
  assert.ok(args.includes('--use-angle=swiftshader'));
});

test('invalid renderer is rejected instead of silently changing rendering', () => {
  assert.throws(() => launchArgs({ env: { FIGMA_RENDERER: 'typo' } }), /Invalid FIGMA_RENDERER/);
});

test('NVIDIA driver mismatch forces software rendering instead of crashing', () => {
  const { args, logs } = launch({ env: { TEST_NV_KERNEL: '620.73.04', TEST_NV_USER: '620.85.02' } });
  assert.ok(args.includes('--use-gl=angle'));
  assert.ok(args.includes('--use-angle=swiftshader'));
  assert.ok(args.includes('--enable-unsafe-swiftshader'));
  assert.ok(!args.includes('--disable-gpu'));
  assert.ok(logs.some(line => /NVIDIA driver mismatch: loaded kernel module 620\.73\.04, userspace 620\.85\.02/.test(line)));
  assert.ok(logs.some(line => /software rendering until a reboot loads the matching NVIDIA module/.test(line)));
});

test('matching NVIDIA versions keep the requested renderer', () => {
  const { args, logs } = launch({ env: { TEST_NV_KERNEL: '620.85.02', TEST_NV_USER: '620.85.02' } });
  assert.ok(!args.includes('--use-angle=swiftshader'));
  assert.ok(!logs.some(line => /NVIDIA driver mismatch/.test(line)));
});

test('missing NVIDIA information does not change rendering', () => {
  const { args } = launch({ env: { TEST_NV_KERNEL: '', TEST_NV_USER: '' } });
  assert.ok(!args.includes('--use-angle=swiftshader'));
});

test('driver mismatch override keeps hardware rendering when explicitly requested', () => {
  const { args, logs } = launch({ env: {
    TEST_NV_KERNEL: '620.73.04', TEST_NV_USER: '620.85.02', FIGMA_IGNORE_DRIVER_MISMATCH: '1',
  } });
  assert.ok(!args.includes('--use-angle=swiftshader'));
  assert.ok(logs.some(line => /ignoring NVIDIA mismatch/.test(line)));
});

test('low memory without swap logs a warning and warns about renderer kills', () => {
  const { logs } = launch({ env: { TEST_MEM_AVAILABLE: String(512 * 1024), TEST_SWAP_TOTAL: '0' } });
  assert.ok(logs.some(line => /Memory pressure warning: 524288 KiB available/.test(line)));
  assert.ok(logs.some(line => /no swap configured, so the kernel reclaims by killing renderers/.test(line)));
});

test('low memory with swap logs a warning without claiming there is no swap', () => {
  const { logs } = launch({ env: { TEST_MEM_AVAILABLE: String(512 * 1024), TEST_SWAP_TOTAL: String(1024 * 1024) } });
  assert.ok(logs.some(line => /Memory pressure warning: 524288 KiB available/.test(line)));
  assert.ok(!logs.some(line => /no swap configured/.test(line)));
});

test('healthy memory leaves no memory warning', () => {
  const { logs } = launch({ env: { TEST_MEM_AVAILABLE: String(8 * 1024 * 1024), TEST_SWAP_TOTAL: '0' } });
  assert.ok(!logs.some(line => /Memory pressure warning/.test(line)));
});
