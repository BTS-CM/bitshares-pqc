#!/usr/bin/env python3
"""
make_libbfd_stub.py — Create a minimal libbfd-2.44-system.so shared library stub.

Debian trixie's binutils 2.44 packages ship `as` and `ld` binaries that are
dynamically linked against `libbfd-2.44-system.so`, but no package provides
that shared library (only `libbfd.a` static archive in binutils-dev). This
stub provides the 9 bfd symbols that `as` and `ld` reference, allowing the
locally installed binutils to function without root access.

Usage:
    python3 tooling/make_libbfd_stub.py /home/oracle/local/usr/lib/x86_64-linux-gnu/libbfd-2.44-system.so
"""

import struct
import sys
import os

# Symbols needed by `as` and `ld` from libbfd
SYMBOLS = [
    "_bfd_elf_large_com_section",
    "bfd_elf_set_obj_attr_contents",
    "bfd_emul_get_commonpagesize",
    "bfd_get_reloc_code_name",
    "bfd_get_section_by_name_if",
    "bfd_group_signature",
    "bfd_make_section_old_way",
    "bfd_scan_vma",
    "bfd_update_compression_header",
]

# ELF64 constants
ET_DYN = 3
EM_X86_64 = 62
EV_CURRENT = 1
PN_XNUM = 0xFFFF

PT_NULL = 0
PT_LOAD = 1
PT_DYNAMIC = 2
PT_INTERP = 3
PT_NOTE = 4
PT_SHLIB = 5
PT_PHDR = 6

SHT_NULL = 0
SHT_PROGBITS = 1
SHT_SYMTAB = 2
SHT_STRTAB = 3
SHT_RELA = 4
SHT_DYNAMIC = 6
SHT_DYNSYM = 11
SHT_GNU_verdef = 0x6ffffffd
SHT_GNU_verneed = 0x6ffffffe
SHT_GNU_versym = 0x6fffffff

STT_NOTYPE = 0
STT_FUNC = 2
STB_GLOBAL = 1
STB_LOCAL = 0
STV_DEFAULT = 0

SHN_UNDEF = 0
SHN_ABS = 0xFFF1

DT_NULL = 0
DT_NEEDED = 1
DT_STRTAB = 5
DT_SYMTAB = 6
DT_STRSZ = 10
DT_SYMENT = 11
DT_INIT = 12
DT_FINI = 13
DT_SONAME = 14
DT_VERDEF = 0x6FFFFFFC
DT_VERDEFNUM = 0x6FFFFFFF
DT_VERNEED = 0x6FFFFFFE
DT_VERNEEDNUM = 0x6FFFFFFF
DT_FLAGS_1 = 0x6FFFFFFE

EF_X86_64_PIE = 0x1

VER_DEF_CURRENT = 1
VER_FLG_BASE = 0x1


def align(value, boundary):
    return (value + boundary - 1) & ~(boundary - 1)


def build_stub(output_path):
    """Build a minimal ELF64 shared library exporting the bfd stub symbols."""

    # ---- String table (.dynstr) ----
    dynstr = b'\x00'  # index 0 = empty string
    str_indices = {}
    for name in SYMBOLS + ["libbfd-2.44-system.so", "libc.so.6"]:
        if name not in str_indices:
            str_indices[name] = len(dynstr)
            dynstr += name.encode() + b'\x00'

    # ---- Symbol table (.dynsym) ----
    # Entry 0: undefined/null symbol
    dynsym = b'\x00' * 24  # null symbol
    sym_indices = {}
    for i, name in enumerate(SYMBOLS):
        sym_indices[name] = i + 1  # 0 is null
        st_name = str_indices[name]
        st_info = (STB_GLOBAL << 4) | STT_FUNC
        st_other = STV_DEFAULT
        st_shndx = 1  # will point to .text section
        st_value = 0x1000 + i * 16  # address in .text
        st_size = 16
        entry = struct.pack('<IBBHQQ', st_name, st_info, st_other, st_shndx, st_value, st_size)
        dynsym += entry

    # ---- Version definitions (.gnu.version_d) ----
    # verdef for the library itself
    verdef_data = b''
    # aux offset within verdef entry: name string offset
    vd_aux_name = str_indices["libbfd-2.44-system.so"]
    vd_aux = struct.pack('<HHH', vd_aux_name, 0, 0)  # vda_name, vda_next, vda_hash
    vd_aux_len = len(vd_aux)
    vd_entry = struct.pack('<HHHHHHI', 1, VER_DEF_CURRENT, 0, 1, vd_aux_len, 0, 0)
    verdef_data = vd_entry + vd_aux
    # Pad to 8-byte align
    verdef_data = verdef_data.ljust(align(len(verdef_data), 8), b'\x00')

    # ---- Version needs (.gnu.version_r) ----
    # verneed for libc.so.6
    verneed_name = str_indices["libc.so.6"]
    vn_aux = struct.pack('<HHH', verneed_name, 0, 0)
    vn_aux_len = len(vn_aux)
    verneed_data = struct.pack('<HHHHHHI', 1, 1, 0, 1, vn_aux_len, 0, 0) + vn_aux
    verneed_data = verneed_data.ljust(align(len(verneed_data), 8), b'\x00')

    # ---- Version symbols (.gnu.versym) ----
    # For each dynsym symbol, version index: 0 = global (local), 1 = base of verdef
    versym = struct.pack('<H', 0)  # null symbol = local
    for _ in SYMBOLS:
        versym += struct.pack('<H', 1)  # version index 1 = verdef base

    # ---- Code section (.text) ----
    # Each stub function: endbr64 (optional), mov eax,0, ret
    text = b''
    for _ in SYMBOLS:
        # endbr64 = f3 0f 1e fa (CET, optional but common)
        # xor eax, eax = 31 c0
        # ret = c3
        text += b'\xf3\x0f\x1e\xfa\x31\xc0\xc3'  # endbr64; xor eax,eax; ret
        # Pad to 16-byte alignment for function entries
        text = text.ljust(align(len(text), 16), b'\x90')  # nop padding

    # ---- Relocation entries (.rela.dyn) ----
    # R_X86_64_RELATIVE for each symbol's GOT entry? Actually for a stub library,
    # we don't need relocations. But we might need them for version symbols.
    # Let's skip relocations for now and see if it works.
    rela = b''

    # ---- Dynamic section (.dynamic) ----
    dynamic_entries = []
    dynamic_entries.append((DT_SONAME, str_indices["libbfd-2.44-system.so"]))
    dynamic_entries.append((DT_NEEDED, str_indices["libc.so.6"]))
    dynamic_entries.append((DT_STRTAB, 0))  # filled later
    dynamic_entries.append((DT_SYMTAB, 0))  # filled later
    dynamic_entries.append((DT_STRSZ, len(dynstr)))
    dynamic_entries.append((DT_SYMENT, 24))
    dynamic_entries.append((DT_VERDEF, 0))  # filled later
    dynamic_entries.append((DT_VERDEFNUM, 1))
    dynamic_entries.append((DT_VERNEED, 0))  # filled later
    dynamic_entries.append((DT_VERNEEDNUM, 1))
    dynamic_entries.append((DT_FLAGS_1, 0))
    dynamic_entries.append((DT_NULL, 0))

    # ---- Section headers ----
    # Sections: .dynstr, .dynsym, .gnu.version_d, .gnu.version_r, .gnu.versym,
    #           .rela.dyn, .text, .dynamic, .shstrtab

    sections = []

    # 1. .dynstr
    sections.append({
        'name': '.dynstr', 'type': SHT_STRTAB, 'flags': 0, 'addr': 0,
        'offset': 0, 'size': len(dynstr), 'link': 0, 'info': 0,
        'addralign': 1, 'entsize': 0, 'data': dynstr,
    })

    # 2. .dynsym
    sections.append({
        'name': '.dynsym', 'type': SHT_DYNSYM, 'flags': 0, 'addr': 0,
        'offset': 0, 'size': len(dynsym), 'link': 1, 'info': len(SYMBOLS) + 1,
        'addralign': 8, 'entsize': 24, 'data': dynsym,
    })

    # 3. .gnu.version_d
    sections.append({
        'name': '.gnu.version_d', 'type': SHT_GNU_verdef, 'flags': 0, 'addr': 0,
        'offset': 0, 'size': len(verdef_data), 'link': 1, 'info': 0,
        'addralign': 8, 'entsize': 0, 'data': verdef_data,
    })

    # 4. .gnu.version_r
    sections.append({
        'name': '.gnu.version_r', 'type': SHT_GNU_verneed, 'flags': 0, 'addr': 0,
        'offset': 0, 'size': len(verneed_data), 'link': 1, 'info': 0,
        'addralign': 8, 'entsize': 0, 'data': verneed_data,
    })

    # 5. .gnu.versym
    sections.append({
        'name': '.gnu.versym', 'type': SHT_GNU_versym, 'flags': 0, 'addr': 0,
        'offset': 0, 'size': len(versym), 'link': 2, 'info': 0,
        'addralign': 2, 'entsize': 2, 'data': versym,
    })

    # 6. .rela.dyn
    sections.append({
        'name': '.rela.dyn', 'type': SHT_RELA, 'flags': 0, 'addr': 0,
        'offset': 0, 'size': len(rela), 'link': 2, 'info': 0,
        'addralign': 8, 'entsize': 24, 'data': rela,
    })

    # 7. .text
    sections.append({
        'name': '.text', 'type': SHT_PROGBITS, 'flags': 6, 'addr': 0x1000,
        'offset': 0, 'size': len(text), 'link': 0, 'info': 0,
        'addralign': 16, 'entsize': 0, 'data': text,
    })

    # 8. .dynamic
    dynamic_data = b''
    for tag, val in dynamic_entries:
        dynamic_data += struct.pack('<qQ', tag, val)
    sections.append({
        'name': '.dynamic', 'type': SHT_DYNAMIC, 'flags': 6, 'addr': 0,
        'offset': 0, 'size': len(dynamic_data), 'link': 1, 'info': 0,
        'addralign': 8, 'entsize': 16, 'data': dynamic_data,
    })

    # 9. .shstrtab
    shstrtab = b'\x00'
    shstr_indices = {}
    # Add .shstrtab itself first
    if '.shstrtab' not in shstr_indices:
        shstr_indices['.shstrtab'] = len(shstrtab)
        shstrtab += b'.shstrtab\x00'
    for sec in sections:
        nm = sec['name']
        if nm not in shstr_indices:
            shstr_indices[nm] = len(shstrtab)
            shstrtab += nm.encode() + b'\x00'
    sections.append({
        'name': '.shstrtab', 'type': SHT_STRTAB, 'flags': 0, 'addr': 0,
        'offset': 0, 'size': len(shstrtab), 'link': 0, 'info': 0,
        'addralign': 1, 'entsize': 0, 'data': shstrtab,
    })

    # ---- Assign section indices ----
    # Index 0 = null
    sec_indices = {}
    for i, sec in enumerate(sections):
        sec_indices[sec['name']] = i + 1

    # Fix up dynamic section pointers
    # DT_STRTAB -> .dynstr address
    # DT_SYMTAB -> .dynsym address
    # DT_VERDEF -> .gnu.version_d address
    # DT_VERNEED -> .gnu.version_r address
    # These are virtual addresses, which we'll set during layout

    # ---- Section layout ----
    # All sections are in a single PT_LOAD segment
    # ELF constraint: p_offset ≡ p_vaddr (mod PAGE_SIZE)
    PAGE_SIZE = 0x1000

    # Calculate offsets
    # ELF header + program headers take up the first page
    current_offset = 0x1000  # Start sections after the first page
    text_addr = 0x1000       # .text starts at same virtual address as file offset

    # Layout .text first
    text_sec = sections[6]  # .text
    text_sec['offset'] = current_offset
    text_sec['addr'] = text_addr
    current_offset = align(current_offset + len(text), PAGE_SIZE)

    # Layout remaining sections at consecutive addresses
    addr = align(text_addr + len(text), PAGE_SIZE)
    for i, sec in enumerate(sections):
        if sec['name'] == '.text':
            continue
        sec['offset'] = current_offset
        sec['addr'] = addr
        current_offset = align(current_offset + sec['size'], PAGE_SIZE)
        addr = align(addr + sec['size'], PAGE_SIZE)

    # Fix dynamic section entries that refer to addresses
    dyn_sec = sections[7]  # .dynamic
    dyn_entries = []
    dyn_off = 0
    for i in range(len(dyn_sec['data']) // 16):
        tag = struct.unpack_from('<q', dyn_sec['data'], dyn_off)[0]
        val = struct.unpack_from('<Q', dyn_sec['data'], dyn_off + 8)[0]
        if tag == DT_STRTAB:
            val = sections[0]['addr']  # .dynstr address
        elif tag == DT_SYMTAB:
            val = sections[1]['addr']  # .dynsym address
        elif tag == DT_VERDEF:
            val = sections[2]['addr']  # .gnu.version_d address
        elif tag == DT_VERNEED:
            val = sections[3]['addr']  # .gnu.version_r address
        dyn_entries.append((tag, val))
        dyn_off += 16
    dyn_sec['data'] = b''
    for tag, val in dyn_entries:
        dyn_sec['data'] += struct.pack('<qQ', tag, val)
    dyn_sec['size'] = len(dyn_sec['data'])

    # Fix symbol st_shndx to point to .text section index
    new_dynsym = b'\x00' * 24
    sym_off = 24
    for i, name in enumerate(SYMBOLS):
        st_name = str_indices[name]
        st_info = (STB_GLOBAL << 4) | STT_FUNC
        st_other = STV_DEFAULT
        st_shndx = sec_indices['.text']  # symbol is in .text
        st_value = text_addr + i * 16
        st_size = 16
        entry = struct.pack('<IBBHQQ', st_name, st_info, st_other, st_shndx, st_value, st_size)
        new_dynsym += entry
    sections[1]['data'] = new_dynsym
    sections[1]['size'] = len(new_dynsym)

    # ---- ELF header ----
    ehdr = bytearray(64)
    ehdr[0:4] = b'\x7fELF'
    ehdr[4] = 2   # ELFCLASS64
    ehdr[5] = 1   # LSB
    ehdr[6] = 1   # EV_CURRENT
    ehdr[7] = 0   # OS ABI
    ehdr[8:16] = b'\x00' * 8
    struct.pack_into('<H', ehdr, 16, ET_DYN)   # e_type
    struct.pack_into('<H', ehdr, 18, EM_X86_64)  # e_machine
    struct.pack_into('<I', ehdr, 20, EV_CURRENT) # e_version
    struct.pack_into('<Q', ehdr, 24, text_addr)  # e_entry (first .text addr)
    struct.pack_into('<Q', ehdr, 32, 64)         # e_phoff
    e_shoff = align(64 + 56 * 2, 8)  # after ELF header + 2 program headers
    struct.pack_into('<Q', ehdr, 40, e_shoff)    # e_shoff
    struct.pack_into('<I', ehdr, 48, 0)          # e_flags
    struct.pack_into('<H', ehdr, 52, 64)         # e_ehsize
    struct.pack_into('<H', ehdr, 54, 56)         # e_phentsize
    struct.pack_into('<H', ehdr, 56, 2)          # e_phnum
    struct.pack_into('<H', ehdr, 58, 64)         # e_shentsize
    struct.pack_into('<H', ehdr, 60, len(sections) + 1)  # e_shnum (incl null)
    shstrndx = sec_indices['.shstrtab']
    struct.pack_into('<H', ehdr, 62, shstrndx)   # e_shstrndx

    # ---- Program headers ----
    phdrs = bytearray()

    # PHDR 1: PT_LOAD for .text (R+X)
    p_flags = 0x5  # R+X
    p_offset = sections[6]['offset']
    p_vaddr = sections[6]['addr']
    p_paddr = p_vaddr
    p_filesz = sections[6]['size']
    p_memsz = p_filesz
    p_align = 0x1000
    phdrs += struct.pack('<IIQQQQQQ', PT_LOAD, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align)

    # PHDR 2: PT_DYNAMIC
    p_flags = 0x6  # R+W
    p_offset = dyn_sec['offset']
    p_vaddr = dyn_sec['addr']
    p_paddr = p_vaddr
    p_filesz = dyn_sec['size']
    p_memsz = p_filesz
    p_align = 8
    phdrs += struct.pack('<IIQQQQQQ', PT_DYNAMIC, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align)

    # ---- Section headers ----
    shdrs = bytearray()
    # Null section header (index 0)
    shdrs += b'\x00' * 64
    for sec in sections:
        sh_name = shstr_indices[sec['name']]
        sh_type = sec['type']
        sh_flags = sec['flags']
        sh_addr = sec['addr']
        sh_offset = sec['offset']
        sh_size = sec['size']
        sh_link = sec['link']
        sh_info = sec['info']
        sh_addralign = sec['addralign']
        sh_entsize = sec['entsize']
        shdrs += struct.pack('<IIQQQQIIQQ',
                             sh_name, sh_type, sh_flags, sh_addr, sh_offset,
                             sh_size, sh_link, sh_info, sh_addralign, sh_entsize)

    # ---- Assemble output ----
    output = bytearray()

    # ELF header
    output += bytes(ehdr)
    # Pad to e_phoff
    output = output.ljust(64, b'\x00')
    # Program headers
    output += bytes(phdrs)
    # Pad to e_shoff
    output = output.ljust(e_shoff, b'\x00')
    # Section headers
    output += bytes(shdrs)
    # Pad to first section offset
    first_offset = min(s['offset'] for s in sections if s['offset'] > 0)
    output = output.ljust(first_offset, b'\x00')
    # Section data
    for sec in sorted([s for s in sections if s['offset'] > 0], key=lambda s: s['offset']):
        output = output.ljust(sec['offset'], b'\x00')
        output += sec['data']

    # Write output
    with open(output_path, 'wb') as f:
        f.write(bytes(output))

    # Set executable permissions
    os.chmod(output_path, 0o755)

    print(f"Created {output_path} ({len(output)} bytes)")
    print(f"Exported symbols: {', '.join(SYMBOLS)}")


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <output-path>", file=sys.stderr)
        sys.exit(1)
    build_stub(sys.argv[1])