"""Gera um .syso (COFF) com o icone e o manifesto do .exe."""
import struct, sys
ico = open(sys.argv[1], 'rb').read()
count = struct.unpack_from('<H', ico, 4)[0]
icons, group = [], struct.pack('<HHH', 0, 1, count)
for i in range(count):
    w, h, c, r, planes, bits, size, offset = struct.unpack_from('<BBBBHHII', ico, 6 + 16 * i)
    icons.append(ico[offset:offset + size])
    group += struct.pack('<BBBBHHIH', w, h, c, r, planes, bits, size, i + 1)
manifest = b'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
<trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"><security><requestedPrivileges>
<requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security></trustInfo>
<compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1"><application>
<supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/></application></compatibility>
<application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings>
<dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true</dpiAware></windowsSettings></application>
</assembly>'''
VERSAO = (1, 0, 0, 0)


# um bloco da estrutura de informacoes de versao do Windows
def bloco(chave, valor=b'', filhos=(), texto=False):
    corpo = (chave + '\0').encode('utf-16le')
    corpo += b'\0' * (-(6 + len(corpo)) % 4) + valor
    for filho in filhos:
        corpo += b'\0' * (-(6 + len(corpo)) % 4) + filho
    tamanho_valor = len(valor) // 2 if texto else len(valor)
    return struct.pack('<HHH', 6 + len(corpo), tamanho_valor, int(texto or not valor)) + corpo


alta, baixa = VERSAO[0] << 16 | VERSAO[1], VERSAO[2] << 16 | VERSAO[3]
fixo = struct.pack('<13I', 0xFEEF04BD, 0x10000, alta, baixa, alta, baixa, 0x3F, 0, 0x40004, 1, 0, 0, 0)
numero = '.'.join(map(str, VERSAO))
campos = {'ProductName': 'Monitor do PC', 'ProductVersion': numero, 'FileVersion': numero,
          'FileDescription': 'Instalador do Monitor do PC', 'OriginalFilename': 'Monitor Installer.exe'}
tabela = bloco('041604b0', filhos=[bloco(k, (v + '\0').encode('utf-16le'), texto=True) for k, v in campos.items()])
versao = bloco('VS_VERSION_INFO', fixo, [
    bloco('StringFileInfo', filhos=[tabela]),
    bloco('VarFileInfo', filhos=[bloco('Translation', struct.pack('<HH', 0x0416, 1200))])])
tree = {3: {i + 1: d for i, d in enumerate(icons)}, 14: {1: group}, 16: {1: versao}, 24: {1: manifest}}

# tamanho de um diretorio de recursos com n entradas
def dirsize(n): return 16 + 8 * n
names = sum(len(v) for v in tree.values())
type_at, pos = {}, dirsize(len(tree))
for t in sorted(tree):
    type_at[t] = pos; pos += dirsize(len(tree[t]))
lang_at = {}
for t in sorted(tree):
    for n in sorted(tree[t]):
        lang_at[t, n] = pos; pos += dirsize(1)
entry_at = {}
for k in lang_at:
    entry_at[k] = pos; pos += 16
data_at = {}
for t, n in lang_at:
    pos = (pos + 7) & ~7; data_at[t, n] = pos; pos += len(tree[t][n])
sec = bytearray((pos + 7) & ~7)

# escreve um diretorio de recursos na posicao indicada
def put_dir(at, entries):
    struct.pack_into('<IIHHHH', sec, at, 0, 0, 0, 0, 0, len(entries))
    for i, (ident, target) in enumerate(entries):
        struct.pack_into('<II', sec, at + 16 + 8 * i, ident, target)

put_dir(0, [(t, 0x80000000 | type_at[t]) for t in sorted(tree)])
for t in sorted(tree):
    put_dir(type_at[t], [(n, 0x80000000 | lang_at[t, n]) for n in sorted(tree[t])])
relocs = b''
for t, n in lang_at:
    put_dir(lang_at[t, n], [(0x0416, entry_at[t, n])])
    struct.pack_into('<IIII', sec, entry_at[t, n], data_at[t, n], len(tree[t][n]), 0, 0)
    sec[data_at[t, n]:data_at[t, n] + len(tree[t][n])] = tree[t][n]
    relocs += struct.pack('<IIH', entry_at[t, n], 0, 3)  # ADDR32NB
raw = 20 + 40
rel = raw + len(sec)
sym = rel + len(relocs)
out = struct.pack('<HHIIIHH', 0x8664, 1, 0, sym, 1, 0, 0)
out += struct.pack('<8sIIIIIIHHI', b'.rsrc', 0, 0, len(sec), raw, rel, 0, len(relocs) // 10, 0, 0x40000040)
out += bytes(sec) + relocs + struct.pack('<8sIhHBB', b'.rsrc', 0, 1, 0, 3, 0) + struct.pack('<I', 4)
open(sys.argv[2], 'wb').write(out)
print('icones:', count)
