"""Deterministic original test sheet for an offline, document-bound demo."""
def demo_bytes(custom=None):
    lines = custom or [
        'STUDIO TEST   /   HD SPOT                                      01',
        'Fictional training specification. For software testing only.',
        '',
        '01    PICTURE',
        'Self-contained QuickTime MOV. DVCPRO HD 1080i60, 100-120 Mbps.',
        '1280x1080 stored, pixel aspect 3:2, display 16:9. 4:2:2 or 4:2:0.',
        '30000/1001 frames per second. Upper field first. Check motion by eye.',
        '',
        '02    SOUND',
        'One stereo PCM stream, 24 bit at 48 kHz. Prefer original lossless audio.',
        'Integrated target -24 LKFS +/- 2. Screen momentary and short-term',
        'readings against -26 to -22 LKFS. Review exceptions by ear.',
        '',
        '03    EDITORIAL REVIEW',
        '30 seconds of active program. Verify first and last active frames and',
        'confirm field rounding with the editor. Do not pad or trim automatically.',
        'Inspect safe areas, complete subtitles, sync and legal signal levels.',
        'Conversion cannot recover missing detail or undo lossy compression.',
        '',
        'Human approval required. This sheet has no broadcaster affiliation.'
    ]
    stream = b'0.04 0.19 0.23 rg 0 705 612 87 re f\n'
    for i, line in enumerate(lines):
        color = '1 1 1' if i < 2 else '0.04 0.19 0.23'
        size = 17 if i == 0 else 12
        stream += f'BT {color} rg /F1 {size} Tf 44 {751-29*i} Td ({line}) Tj ET\n'.encode()
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>',
               b'<< /Type /Pages /Count 1 /Kids [3 0 R] >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
               b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
               b'<< /Length %d >>\nstream\n'%len(stream)+stream+b'endstream']
    pdf = b'%PDF-1.4\n'
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b'%d 0 obj\n'%i + obj + b'\nendobj\n'
    pos = len(pdf)
    pdf += b'xref\n0 6\n0000000000 65535 f \n'
    pdf += b''.join(b'%010d 00000 n \n'%n for n in offsets)
    return pdf + b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n'%pos

