"""Extract selected manifest facts from Android binary XML without exporting it."""
import argparse
import json
import struct
import zipfile

U16 = lambda b, o: struct.unpack_from('<H', b, o)[0]
U32 = lambda b, o: struct.unpack_from('<I', b, o)[0]
NONE = 0xFFFFFFFF


def string_pool(b, start):
    count, flags, data = U32(b, start + 8), U32(b, start + 16), U32(b, start + 20)
    header = U16(b, start + 2)
    result = []
    for i in range(count):
        p = start + data + U32(b, start + header + i * 4)
        if flags & 0x100:
            def length8(p):
                x = b[p]; p += 1
                return (((x & 127) << 8) | b[p], p + 1) if x & 128 else (x, p)
            _, p = length8(p)
            size, p = length8(p)
            result.append(b[p:p + size].decode('utf-8', 'replace'))
        else:
            size = U16(b, p); p += 2
            if size & 0x8000:
                size = ((size & 0x7fff) << 16) | U16(b, p); p += 2
            result.append(b[p:p + 2 * size].decode('utf-16le', 'replace'))
    return result


def facts(path):
    with zipfile.ZipFile(path) as z:
        b = z.read('AndroidManifest.xml')
    if U16(b, 0) != 3:
        raise ValueError('Expected Android binary XML')
    p, strings, result = U16(b, 2), [], {'permissions': [], 'providers': []}
    while p < len(b):
        tag, header, size = struct.unpack_from('<HHI', b, p)
        if size < header or header < 8 or p + size > len(b):
            raise ValueError('Invalid XML chunk')
        if tag == 1:
            strings = string_pool(b, p)
        elif tag == 0x102:
            name = strings[U32(b, p + 20)]
            offset, width, count = struct.unpack_from('<HHH', b, p + 24)
            attrs = {}
            for i in range(count):
                a = p + 16 + offset + i * width
                n, raw = U32(b, a + 4), U32(b, a + 8)
                kind, value = b[a + 15], U32(b, a + 16)
                attrs[strings[n]] = (strings[raw] if raw != NONE else
                                     strings[value] if kind == 3 else
                                     bool(value) if kind == 0x12 else value)
            if name == 'manifest':
                result.update({k: attrs.get(k) for k in ('package', 'versionCode', 'versionName')})
            elif name == 'uses-sdk':
                result.update({k: attrs.get(k) for k in ('minSdkVersion', 'targetSdkVersion')})
            elif name == 'application':
                result['extractNativeLibs'] = attrs.get('extractNativeLibs')
            elif name.startswith('uses-permission') and 'name' in attrs:
                result['permissions'].append(attrs['name'])
            elif name == 'provider' and 'name' in attrs:
                result['providers'].append(attrs['name'])
        p += size
    for key in ('permissions', 'providers'):
        result[key] = sorted(set(result[key]))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old')
    parser.add_argument('new')
    args = parser.parse_args()
    print(json.dumps({'207': facts(args.old), '212': facts(args.new)}, indent=2))
