// macOS: give the finished universal app a valid ad-hoc signature, so Gatekeeper offers "Open Anyway"
// instead of calling the download "damaged". Replaced by a Developer ID signature once the company has an Apple account.
const { execFileSync } = require('child_process');
const path = require('path');
exports.default = async function (ctx) {
  if (ctx.electronPlatformName !== 'darwin') return;
  if (process.env.CSC_LINK) return; // a Developer ID certificate is configured: electron-builder signs and notarises instead
  if (ctx.arch !== 4) return; // electron-builder Arch.universal: sign only the merged app
  const app = path.join(ctx.appOutDir, ctx.packager.appInfo.productFilename + '.app');
  execFileSync('codesign', ['--force', '--deep', '--sign', '-', app], { stdio: 'inherit' });
  execFileSync('codesign', ['--verify', '--deep', '--strict', '--verbose=2', app], { stdio: 'inherit' });
};
