#!/usr/bin/env node
const fs = require('fs');
const path = require('path');

// Read the generated operations from core
const generated = fs.readFileSync('/tmp/operations_generated.js', 'utf8');

// Read the current operations.js
const current = fs.readFileSync('/workspace/repos/bitshares-js/lib/serializer/src/operations.js', 'utf8');

// Find the "Generated code follows" marker
const marker = "// ##  Generated code follows";
const endMarker = "//# -------------------------------\n//#  Generated code end\n//# -------------------------------";

const startIdx = current.indexOf(marker);
if (startIdx === -1) {
    console.error("Could not find generated code marker");
    process.exit(1);
}

// Find the end marker
const endIdx = current.indexOf(endMarker);
if (endIdx === -1) {
    console.error("Could not find generated code end marker");
    process.exit(1);
}

// Replace from after the marker to the end marker
const beforeGenerated = current.substring(0, startIdx + marker.length + 1); // include the marker line
const afterGenerated = current.substring(endIdx);

// Combine: before + generated + after
const newContent = beforeGenerated + "\n" + generated + "\n" + afterGenerated;

fs.writeFileSync('/workspace/repos/bitshares-js/lib/serializer/src/operations.js', newContent);
console.log("operations.js updated successfully");