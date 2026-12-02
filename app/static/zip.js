// EPUBs are already compressed. Store each finished file once in a UTF-8 ZIP.
const crcTable = new Uint32Array(256);
for (let index = 0; index < 256; index++) {
  let value = index;
  for (let bit = 0; bit < 8; bit++) {
    value = (value >>> 1) ^ ((value & 1) ? 0xedb88320 : 0);
  }
  crcTable[index] = value;
}

async function checksum(blob) {
  let crc = 0xffffffff;
  for (let offset = 0; offset < blob.size; offset += 1024 * 1024) {
    const bytes = new Uint8Array(await blob.slice(offset, offset + 1024 * 1024).arrayBuffer());
    for (const byte of bytes) crc = (crc >>> 8) ^ crcTable[(crc ^ byte) & 255];
  }
  return (crc ^ 0xffffffff) >>> 0;
}

function uniqueFilename(name, used) {
  const leaf = name.replaceAll('\\', '/').split('/').at(-1);
  const extension = leaf.match(/(?:\.kepub)?\.epub$/i)?.[0];
  const suffix = extension || '.epub';
  const base = extension ? leaf.slice(0, leaf.length - extension.length) : leaf;
  const stem = base.replace(/[\x00-\x1f\x7f<>:"|?*]/g, '_').replace(/-kunye$/i, '').trim() || 'kitap';
  let candidate = stem + '-kunye' + suffix;
  let number = 2;
  while (used.has(candidate.normalize('NFC').toLocaleLowerCase('en'))) {
    candidate = stem + ' (' + number++ + ')-kunye' + suffix;
  }
  used.add(candidate.normalize('NFC').toLocaleLowerCase('en'));
  return candidate;
}

export async function createBookZip(files, progress = () => {}) {
  if (!files.length) throw new Error('ZIP için en az bir hazır kitap seç.');
  if (files.length > 65535) throw new Error('Bu ZIP için daha az kitap seç.');
  const encoder = new TextEncoder();
  const used = new Set();
  const parts = [];
  const directory = [];
  let offset = 0;
  let centralSize = 0;
  for (const [index, file] of files.entries()) {
    const name = encoder.encode(uniqueFilename(file.name, used));
    if (file.blob.size > 0xffffffff || offset + file.blob.size + name.length + 30 > 0xffffffff) {
      throw new Error('ZIP çok büyük. Daha az kitap seçerek indir.');
    }
    const crc = await checksum(file.blob);
    const header = new Uint8Array(30);
    const local = new DataView(header.buffer);
    local.setUint32(0, 0x04034b50, true);
    local.setUint16(4, 20, true);
    local.setUint16(6, 0x0800, true);
    local.setUint16(12, 33, true); // 1980-01-01, a valid deterministic DOS date.
    local.setUint32(14, crc, true);
    local.setUint32(18, file.blob.size, true);
    local.setUint32(22, file.blob.size, true);
    local.setUint16(26, name.length, true);
    parts.push(header, name, file.blob);
    const record = new Uint8Array(46);
    const central = new DataView(record.buffer);
    central.setUint32(0, 0x02014b50, true);
    central.setUint16(4, 20, true);
    central.setUint16(6, 20, true);
    central.setUint16(8, 0x0800, true);
    central.setUint16(14, 33, true);
    central.setUint32(16, crc, true);
    central.setUint32(20, file.blob.size, true);
    central.setUint32(24, file.blob.size, true);
    central.setUint16(28, name.length, true);
    central.setUint32(42, offset, true);
    directory.push(record, name);
    offset += header.length + name.length + file.blob.size;
    centralSize += record.length + name.length;
    progress(index + 1, files.length);
  }
  if (offset + centralSize + 22 > 0xffffffff) {
    throw new Error('ZIP çok büyük. Daha az kitap seçerek indir.');
  }
  const end = new Uint8Array(22);
  const footer = new DataView(end.buffer);
  footer.setUint32(0, 0x06054b50, true);
  footer.setUint16(8, files.length, true);
  footer.setUint16(10, files.length, true);
  footer.setUint32(12, centralSize, true);
  footer.setUint32(16, offset, true);
  return new Blob([...parts, ...directory, end], {type: 'application/zip'});
}
