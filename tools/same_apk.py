"""Exit 0 if two APKs contain the same files (names and CRCs), ignoring signature files. Usage: same_apk.py a.apk b.apk"""
import sys, zipfile
def entries(p):
    return {i.filename: (i.CRC, i.file_size) for i in zipfile.ZipFile(p).infolist() if not i.filename.startswith('META-INF/') or i.filename.startswith('META-INF/com/') or i.filename.endswith('.version')}
a, b = entries(sys.argv[1]), entries(sys.argv[2])
if a == b: print('same build:', len(a), 'files'); sys.exit(0)
diff = sorted(set(a.items()) ^ set(b.items()))[:10]
print('different builds:', diff); sys.exit(1)
