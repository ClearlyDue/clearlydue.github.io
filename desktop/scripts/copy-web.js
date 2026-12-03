// Copy the shared web app (../web) next to main.js so it is packaged with the desktop app.
const fs = require('fs'), path = require('path');
const src = path.join(__dirname, '..', '..', 'web'), dest = path.join(__dirname, '..', 'web');
fs.rmSync(dest, { recursive: true, force: true });
fs.cpSync(src, dest, { recursive: true });
console.log('web app copied to', dest);
