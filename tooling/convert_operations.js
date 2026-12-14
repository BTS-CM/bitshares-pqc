#!/usr/bin/env node
const fs = require('fs');
const path = require('path');

// Read the generated CoffeeScript
const generated = fs.readFileSync('/tmp/operations_generated.coffee', 'utf8');

// Convert CoffeeScript to JavaScript
let js = generated
    // Replace :: with .
    .replace(/::/g, '.')
    // Replace export const with const (remove export for now, we'll add module.exports later)
    .replace(/^export const /gm, 'const ')
    // Fix the ChainTypes.operations to be valid JS object
    .replace(/^ChainTypes\.operations=/m, 'const ChainTypes = { operations: ');

// Now we need to wrap the whole thing properly
// The generated code has: const ChainTypes = { operations: { ... } };
// Then many: const graphene_protocol_X_operation_fee_params = new Serializer(...)
// Then: operation.st_operations = [ ... ]

// Let's write a proper conversion
fs.writeFileSync('/tmp/operations_converted.js', js);
console.log('Converted written to /tmp/operations_converted.js');
console.log('First 200 chars:', js.substring(0, 200));