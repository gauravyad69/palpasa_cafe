import json
import os
import zipfile
import uuid
from datetime import datetime
import glob

EPUB_DIR = 'epub'
METADATA_FILE = os.path.join(EPUB_DIR, 'metadata.json')
OUTPUT_FILE = 'palpasa_cafe.epub'

def create_epub():
    # 1. Load Metadata
    with open(METADATA_FILE, 'r', encoding='utf-8') as f:
        metadata = json.load(f)

    title = metadata['book_info']['title']
    author = metadata['book_info']['author']
    language = metadata['book_info']['language'] # Nepali usually 'ne' code
    
    chapters_meta = metadata['structure']['chapters']
    section_breaks = {item['file']: item['symbol'] for item in metadata['structure']['section_breaks']}
    
    # Map start_file to chapter info for easy lookup
    # Normalize paths to match glob output structure if needed, but here relative to epub/ is consistent
    start_file_map = {c['start_file']: c for c in chapters_meta}
    
    # 2. Get all text files
    all_files = sorted(glob.glob(os.path.join(EPUB_DIR, 'batch_*', 'page_*.txt')))
    
    chapters_content = []
    current_chapter = {
        'title': 'Front Matter',
        'id': 'front',
        'content': []
    }
    
    # 3. Process files
    for file_path in all_files:
        # Get relative path for metadata lookup: batch_XXX/page_XXX.txt
        rel_path = os.path.relpath(file_path, EPUB_DIR)
        
        # Check if this file starts a new chapter
        if rel_path in start_file_map:
            # Save previous chapter if it has content
            if current_chapter['content']:
                chapters_content.append(current_chapter)
            
            # Start new chapter
            meta = start_file_map[rel_path]
            current_chapter = {
                'title': meta['title'],
                'id': f"chapter_{meta['id']}",
                'content': []
            }

        # Read content
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
            
        # Clean up text (optional trimming)
        # Assuming plain text paragraphs separated by logic (e.g. newlines)
        # We will wrap lines in <p> tags later
        
        # Remove the page number or header if it exists looking like "१" or "Palpasa Cafe" top lines?
        # Based on sampled files, page_124.txt starts with "१६" (Chapter number). 
        # But wait, the chapter start file HAS the chapter title/number in formatting usually.
        # page_032.txt starts with "४".
        # We should preserve text generally, but maybe wrap the first line in <h3> or similar if it is short and matches chapter title?
        # For now, simplistic approach: text -> paragraphs.
        
        current_chapter['content'].append({'text': text, 'file': rel_path})

    # Append the last chapter
    if current_chapter['content']:
        chapters_content.append(current_chapter)

    # 4. Generate XHTML for each chapter
    xhtml_chapters = []
    
    for i, chapter in enumerate(chapters_content):
        html_content = ['<?xml version="1.0" encoding="utf-8"?>',
                        '<!DOCTYPE html>',
                        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">',
                        '<head>',
                        f'<title>{chapter["title"]}</title>',
                        '<link href="../Styles/style.css" rel="stylesheet" type="text/css"/>',
                        '</head>',
                        '<body>']
        
        # Add Chapter Title Heading
        # html_content.append(f'<h1>{chapter["title"]}</h1>')
        # Actually, let's look at content. If the text already contains the chapter number/title, formatting it might be double.
        # Looking at page_032.txt: "४\n\nबरन्डाबाट..."
        # So the text file contains the chapter number.
        # We will parse paragraphs.
        
        for item in chapter['content']:
            text = item['text']
            lines = text.split('\n')
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Heuristic: if line is very short and matches chapter title, make it H2
                if line == chapter['title'].strip():
                    html_content.append(f'<h2>{line}</h2>')
                else:
                    html_content.append(f'<p>{line}</p>')
            
            # Check for section break
            if item['file'] in section_breaks:
                html_content.append('<hr class="section-break" />')
        
        html_content.append('</body></html>')
        
        # Use a unique filename based on index to avoid ID collisions from metadata
        # We can still use the ID in the title or internal ref if needed, but for filename safe is better.
        # But we are iterating, so we can't easily get index without enumerate.
        # Let's fix it by using a counter in the loop or generating filenames later.
        pass

    # 4b. Assign filenames
    for i, chapter in enumerate(chapters_content):
        filename = f"chapter_{i:03d}.xhtml"
        xhtml_chapters.append({
            'filename': filename,
            'title': chapter['title'],
            'content': None # we need to generate content again or store it differently
        })
        
        # Wait, I already generated content in the loop above.
        # Let's refactor step 4 to use enumerate.
    
    xhtml_chapters = []
    for i, chapter in enumerate(chapters_content):
        html_content = ['<?xml version="1.0" encoding="utf-8"?>',
                        '<!DOCTYPE html>',
                        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">',
                        '<head>',
                        f'<title>{chapter["title"]}</title>',
                        '<link href="../Styles/style.css" rel="stylesheet" type="text/css"/>',
                        '</head>',
                        '<body>']
        
        for item in chapter['content']:
            text = item['text']
            lines = text.split('\n')
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Heuristic: if line is very short and matches chapter title, make it H2
                # Also check against English title if available, but here we only have Nepali.
                if line == chapter['title'].strip():
                    html_content.append(f'<h2>{line}</h2>')
                else:
                    html_content.append(f'<p>{line}</p>')
            
            if item['file'] in section_breaks:
                html_content.append('<hr class="section-break" />')
        
        html_content.append('</body></html>')
        
        filename = f"chapter_{i:03d}.xhtml"
        xhtml_chapters.append({
            'filename': filename,
            'title': chapter['title'],
            'content': '\n'.join(html_content)
        })

    # 5. Create EPUB structure
    
    # container.xml
    container_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
    <rootfiles>
        <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
    </rootfiles>
</container>'''

    # style.css
    style_css = '''
body { font-family: sans-serif; margin: 5% 5%; text-align: justify;}
h1, h2 { text-align: center; }
p { margin-top: 0.5em; margin-bottom: 0.5em; line-height: 1.5; }
.section-break { margin-top: 2em; margin-bottom: 2em; border: 0; text-align: center; }
.section-break:after { content: "* * *"; display: block; font-size: 1.5em; }
'''

    # content.opf
    uid = str(uuid.uuid4())
    opf_content = ['<?xml version="1.0" encoding="UTF-8"?>',
                   '<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="BookId" version="3.0">',
                   '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">',
                   f'<dc:title>{title}</dc:title>',
                   f'<dc:creator>{author}</dc:creator>',
                   f'<dc:language>ne</dc:language>',
                   f'<dc:identifier id="BookId">urn:uuid:{uid}</dc:identifier>',
                   f'<meta property="dcterms:modified">{datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")}</meta>',
                   '</metadata>',
                   '<manifest>',
                   '<item id="toc" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
                   '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                   '<item id="style" href="Styles/style.css" media-type="text/css"/>']
    
    for i, ch in enumerate(xhtml_chapters):
        opf_content.append(f'<item id="ch_{i}" href="Text/{ch["filename"]}" media-type="application/xhtml+xml"/>')
        
    opf_content.append('</manifest>')
    opf_content.append('<spine toc="toc">')
    # opf_content.append('<itemref idref="nav"/>') # Usually nav is not in spine unless we want it shown
    for i, ch in enumerate(xhtml_chapters):
        opf_content.append(f'<itemref idref="ch_{i}"/>')
    opf_content.append('</spine>')
    opf_content.append('</package>')
    
    # toc.ncx (EPUB 2 compatibility)
    ncx_content = ['<?xml version="1.0" encoding="UTF-8"?>',
                   '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">',
                   '<head>',
                   f'<meta name="dtb:uid" content="urn:uuid:{uid}"/>',
                   '<meta name="dtb:depth" content="1"/>',
                   '<meta name="dtb:totalPageCount" content="0"/>',
                   '<meta name="dtb:maxPageNumber" content="0"/>',
                   '</head>',
                   f'<docTitle><text>{title}</text></docTitle>',
                   '<navMap>']
    
    for i, ch in enumerate(xhtml_chapters):
        ncx_content.append(f'<navPoint id="navPoint-{i+1}" playOrder="{i+1}">')
        ncx_content.append(f'<navLabel><text>{ch["title"]}</text></navLabel>')
        ncx_content.append(f'<content src="Text/{ch["filename"]}"/>')
        ncx_content.append('</navPoint>')
    
    ncx_content.append('</navMap>')
    ncx_content.append('</ncx>')

    # nav.xhtml (EPUB 3)
    nav_content = ['<?xml version="1.0" encoding="utf-8"?>',
                   '<!DOCTYPE html>',
                   '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">',
                   '<head><title>Table of Contents</title></head>',
                   '<body>',
                   '<nav epub:type="toc" id="toc">',
                   '<h1>Table of Contents</h1>',
                   '<ol>']
    
    for ch in xhtml_chapters:
        nav_content.append(f'<li><a href="Text/{ch["filename"]}">{ch["title"]}</a></li>')
        
    nav_content.append('</ol></nav></body></html>')


    # 6. Write Zip File
    with zipfile.ZipFile(OUTPUT_FILE, 'w', zipfile.ZIP_DEFLATED) as zf:
        # mimetype must be first and uncompressed
        zf.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        
        zf.writestr('META-INF/container.xml', container_xml)
        zf.writestr('OEBPS/content.opf', '\n'.join(opf_content))
        zf.writestr('OEBPS/toc.ncx', '\n'.join(ncx_content))
        zf.writestr('OEBPS/nav.xhtml', '\n'.join(nav_content))
        zf.writestr('OEBPS/Styles/style.css', style_css)
        
        for ch in xhtml_chapters:
            zf.writestr(f'OEBPS/Text/{ch["filename"]}', ch['content'])

    print(f"Successfully created {OUTPUT_FILE}")

if __name__ == "__main__":
    create_epub()
