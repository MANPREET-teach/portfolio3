const fs = require('fs');
const path = require('path');

const filePath = path.join(__dirname, 'scripts', 'build-data.mjs');
let code = fs.readFileSync(filePath, 'utf8');

code = code.replace(/\? \?/g, '??');
code = code.replace(/\? \./g, '?.');
code = code.replace(/\. \./g, '..');

fs.writeFileSync(filePath, code, 'utf8');
console.log('✅ build-data.mjs fixed successfully!');
console.log('Ab aap chala sakte ho: node scripts/build-data.mjs');