#!/usr/bin/env python3
"""
Generate ACVP KAT golden vectors from the embedded constexpr strings.

These vectors are used for cross-repo interop verification (WP-X3).
Source: NIST ACVP-Server, gen-val/json-files.
"""

import json
import subprocess
import sys
import os
from pathlib import Path

# Add the fc tests to path
sys.path.insert(0, '/workspace/repos/bitshares-core/libraries/fc/tests/crypto')

# Import the vectors from the header
# We'll parse the header file directly
import re

def parse_vector_file():
    """Parse the pq_acvp_vectors.hpp file to extract vectors."""
    vectors = {}
    filepath = '/workspace/repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_vectors.hpp'
    
    with open(filepath, 'r') as f:
        content = f.read()
    
    # Extract ML-DSA-87 vectors
    vectors['ML-DSA-87'] = {
        'keygen': {
            'seed': extract_hex(content, 'ML_DSA_87_KEYGEN_SEED'),
            'pk': extract_hex(content, 'ML_DSA_87_KEYGEN_PK'),
            'sk': extract_hex(content, 'ML_DSA_87_KEYGEN_SK'),
        },
        'sigver': {
            'pk': extract_hex(content, 'ML_DSA_87_SIGVER_PK'),
            'msg': extract_hex(content, 'ML_DSA_87_SIGVER_MSG'),
            'sig': extract_hex(content, 'ML_DSA_87_SIGVER_SIG'),
        }
    }
    
    # Extract ML-KEM-1024 vectors
    vectors['ML-KEM-1024'] = {
        'keygen': {
            'seed': extract_hex(content, 'ML_KEM_1024_KEYGEN_SEED'),
            'ek': extract_hex(content, 'ML_KEM_1024_KEYGEN_EK'),
            'dk': extract_hex(content, 'ML_KEM_1024_KEYGEN_DK'),
        },
        'decaps': {
            'dk': extract_hex(content, 'ML_KEM_1024_DECAPS_DK'),
            'ct': extract_hex(content, 'ML_KEM_1024_DECAPS_CT'),
            'ss': extract_hex(content, 'ML_KEM_1024_DECAPS_SS'),
        }
    }
    
    # Extract SLH-DSA vectors (if available)
    vectors['SLH-DSA-128s'] = {
        'keygen': {
            'pk': extract_hex(content, 'SLH_DSA_128S_KEYGEN_PK'),
            'sk': extract_hex(content, 'SLH_DSA_128S_KEYGEN_SK'),
        },
        'sigver': {
            'pk': extract_hex(content, 'SLH_DSA_128S_SIGVER_PK'),
            'msg': extract_hex(content, 'SLH_DSA_128S_SIGVER_MSG'),
            'sig': extract_hex(content, 'SLH_DSA_128S_SIGVER_SIG'),
        }
    }
    
    return vectors

def extract_hex(content, var_name):
    """Extract hex string from constexpr char array (handles multi-line concatenation)."""
    # Pattern matches: inline constexpr char VAR[] = "HEX..." "HEX..." ...;
    # C++ concatenates adjacent string literals
    pattern = rf'inline constexpr char {var_name}\[\]\s*=(?:\s*"[^"]*")+;'
    match = re.search(pattern, content, re.DOTALL)
    if not match:
        return None
    # Extract all quoted strings and concatenate
    full_match = match.group(0)
    # Find all quoted strings
    quoted = re.findall(r'"([^"]*)"', full_match)
    return ''.join(quoted)

def run_acvp_tests():
    """Run the ACVP KAT tests and capture output."""
    test_bin = '/workspace/repos/bitshares-core/build/libraries/fc/tests/all_tests'
    
    # Run all ACVP tests
    result = subprocess.run(
        [test_bin, '--run_test=acvp*'],
        capture_output=True,
        text=True,
        cwd='/workspace/repos/bitshares-core'
    )
    return result.stdout, result.stderr, result.returncode

def generate_golden_vectors():
    """Generate the golden vectors JSON file."""
    print("Generating ACVP KAT golden vectors...")
    
    # Parse vectors from header
    vectors = parse_vector_file()
    
    # Add metadata
    output = {
        'version': '1.0',
        'source': 'NIST ACVP-Server, gen-val/json-files',
        'retrieved': '2026-12-13',
        'algorithms': {}
    }
    
    def safe_get(d, *keys, default=None):
        """Safely get nested dict value."""
        for k in keys:
            if isinstance(d, dict) and k in d:
                d = d[k]
            else:
                return default
        return d
    
    def add_alg(name, standard, variant, vectors_dict):
        alg = {'standard': standard, 'variant': variant}
        kg = safe_get(vectors_dict, 'keygen')
        if kg:
            alg['keygen'] = {k: v for k, v in kg.items() if v}
        sv = safe_get(vectors_dict, 'sigver')
        if sv:
            alg['sigver'] = {k: v for k, v in sv.items() if v}
        dc = safe_get(vectors_dict, 'decaps')
        if dc:
            alg['decaps'] = {k: v for k, v in dc.items() if v}
        if alg.get('keygen') or alg.get('sigver') or alg.get('decaps'):
            output['algorithms'][name] = alg
    
    # ML-DSA-87
    add_alg('ML-DSA-87', 'FIPS 204', 'ML-DSA-87', vectors.get('ML-DSA-87', {}))
    
    # ML-KEM-1024
    add_alg('ML-KEM-1024', 'FIPS 203', 'ML-KEM-1024', vectors.get('ML-KEM-1024', {}))
    
    # SLH-DSA-128s
    add_alg('SLH-DSA-128s', 'FIPS 205', 'SHA-256-128s', vectors.get('SLH-DSA-128s', {}))
    
    # Run actual tests to get dynamic results
    print("Running ACVP KAT tests...")
    stdout, stderr, rc = run_acvp_tests()
    if rc != 0:
        print(f"Warning: Tests exited with code {rc}")
        print(stderr)
    else:
        print("ACVP tests passed successfully")
    
    # Write golden vectors
    output_dir = Path('/workspace/repos/bitshares-core/build/fixtures/core')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / 'acvp_golden_vectors.json'
    with open(output_file, 'w') as f:
        json.dump(output, f, indent=2)
    
    print(f"Golden vectors written to {output_file}")
    
    # Also create a human-readable summary
    summary_file = output_dir / 'acvp_golden_vectors_summary.md'
    with open(summary_file, 'w') as f:
        f.write("# ACVP KAT Golden Vectors\n\n")
        f.write(f"**Generated:** 2026-12-13\n")
        f.write(f"**Source:** NIST ACVP-Server, gen-val/json-files\n\n")
        
        for alg_name, alg_data in output['algorithms'].items():
            f.write(f"## {alg_name} ({alg_data['standard']})\n\n")
            if 'keygen' in alg_data:
                f.write("### Key Generation\n\n")
                for k, v in alg_data['keygen'].items():
                    if v:
                        f.write(f"- **{k}**: `{v[:64]}...` ({len(v)//2} bytes)\n")
                f.write("\n")
            if 'sigver' in alg_data:
                f.write("### Signature Verification\n\n")
                for k, v in alg_data['sigver'].items():
                    if v:
                        f.write(f"- **{k}**: `{v[:64]}...` ({len(v)//2} bytes)\n")
                f.write("\n")
            if 'encap_decap' in alg_data:
                f.write("### Encapsulation/Decapsulation\n\n")
                for k, v in alg_data['encap_decap'].items():
                    if v:
                        f.write(f"- **{k}**: `{v[:64]}...` ({len(v)//2} bytes)\n")
                f.write("\n")
    
    print(f"Summary written to {summary_file}")

if __name__ == '__main__':
    generate_golden_vectors()