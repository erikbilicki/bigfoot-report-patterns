// Run with: node scripts/missing_remains_test.js
// Checks the math behind docs/missing-remains.html. The same checks run in the page under "Built-in checks".
const RM = require('./missing_remains_math.js');
const tests = RM.selfTest();
let failed = 0;
for (const t of tests) { if (!t.pass) failed++; console.log((t.pass ? 'pass  ' : 'FAIL  ') + t.name + (t.pass ? '' : '  -> ' + t.detail)); }
console.log(`${tests.length - failed} of ${tests.length} checks passed`);
process.exit(failed ? 1 : 0);
