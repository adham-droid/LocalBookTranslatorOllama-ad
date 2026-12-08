"""Fork modification 2026-12-08; GPL-3.0. Offline book export adapters."""
import base64
import io
import re
import uuid
import zipfile
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from PIL import Image
from quality_checks import TEXT_TYPES, block_ready

CSS = "body{font-family:Tahoma,Arial,sans-serif;line-height:1.9;margin:2em auto;max-width:48em;padding:0 1em;color:#202020;background:#fff} p,h1,h2,h3,h4,h5,h6,figcaption{white-space:pre-wrap;overflow-wrap:anywhere} figure{margin:1em 0;break-inside:avoid} img{max-width:100%;height:auto} .page{border-top:1px solid #ccc;padding-top:1em} .note{font-size:.85em;color:#555} @media print{body{margin:0;max-width:none;padding:0} .page{break-before:page;border:0} .page:first-of-type{break-before:auto} @page{size:A4;margin:18mm}}"
ASSET_TYPES = {"image", "table", "formula", "formula_block"}
MAX_ASSETS = 48 * 1024 * 1024
MAX_TEXT = 12 * 1024 * 1024

def xml_text(value):
    # Reject illegal XML control characters rather than writing corrupt documents.
    if any(not (ord(c) in (9,10,13) or 32 <= ord(c) <= 0xd7ff or
                0xe000 <= ord(c) <= 0xfffd or 0x10000 <= ord(c) <= 0x10ffff) for c in value):
        raise ValueError("Text contains unsupported XML control characters")
    return escape(value, quote=True)

def language_info(language):
    value = language.strip().casefold()
    known = {"persian":"fa","farsi":"fa","فارسی":"fa","arabic":"ar","عربی":"ar",
             "hebrew":"he","urdu":"ur","english":"en","french":"fr","german":"de",
             "spanish":"es","russian":"ru","chinese":"zh","japanese":"ja"}
    code = known.get(value, value if re.fullmatch(r"[a-z]{2,3}(?:-[a-z0-9]{2,8})*",value) else "und")
    return code, code.split("-")[0] in {"fa","ar","he","ur","ps","sd","yi","dv","ckb"}

def prepare_book(pages, assets_dir, source_language, target_language, require_review=False):
    if not pages:
        raise ValueError("No structured pages")
    root = Path(assets_dir).resolve()
    assets, records, seen = {}, [], {}
    size, text_size, text_count, reviewed_count = 0, 0, 0, 0
    for number, page in sorted(pages.items()):
        blocks = []
        if page.page_number != number:
            raise ValueError("Page identity mismatch")
        if not page.elements:
            raise ValueError(f"Page {number} has no extracted elements")
        for el in sorted(page.elements,key=lambda e:e.order):
            if el.type in TEXT_TYPES:
                if not el.content.strip():
                    continue
                if not block_ready(el) or el.translation_source_language != source_language or el.translation_target_language != target_language:
                    raise ValueError(f"Page {number}, block {el.order}: translation missing or language not verified")
                if require_review and not el.reviewed:
                    raise ValueError(f"Page {number}, block {el.order}: human review required")
                text_count += 1
                reviewed_count += int(el.reviewed)
                value = el.translated
            else:
                value = el.content
            xml_text(value)
            text_size += len(value.encode("utf-8"))
            if text_size > MAX_TEXT:
                raise ValueError("Book text exceeds export size limit")
            asset = None
            if el.type in ASSET_TYPES and el.asset_path:
                path = (root / Path(el.asset_path).name).resolve()
                if path.parent != root or not path.is_file():
                    raise ValueError(f"Page {number}: missing or unsafe asset")
                if path not in seen:
                    if path.stat().st_size > MAX_ASSETS:
                        raise ValueError("Image exceeds export size limit")
                    with Image.open(path) as image:
                        if image.width * image.height > 20_000_000:
                            raise ValueError("Image dimensions exceed export limit")
                        image.load()
                        image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
                        buf = io.BytesIO()
                        image.save(buf,format="PNG")
                        data=buf.getvalue()
                        size += len(data)
                        if size > MAX_ASSETS:
                            raise ValueError("Embedded images exceed export size limit")
                        name=f"image-{len(assets)+1}.png"
                        assets[name]=(data,image.width,image.height)
                        seen[path]=name
                asset=seen[path]
            elif el.type in {"image","table"} or (el.type in {"formula","formula_block"} and not value.strip()):
                raise ValueError(f"Page {number}: missing visual content")
            blocks.append((el.type,value,el.level,asset))
        records.append((number,blocks))
    if not text_count:
        raise ValueError("No translated text blocks")
    return records,assets,reviewed_count,text_count

def markup(records, assets, embedded=False, link_prefix=""):
    parts=[]
    for number,blocks in records:
        parts.append(f'<section class="page" id="page-{number}"><h2 class="note">Page {number}</h2>')
        for kind,value,level,asset in blocks:
            text=xml_text(value)
            if asset:
                src=("data:image/png;base64,"+base64.b64encode(assets[asset][0]).decode("ascii")) if embedded else link_prefix+asset
                parts.append(f'<figure><img src="{src}" alt="{xml_text(kind)}" />')
                if text and kind in {"image","table"}:
                    parts.append(f'<figcaption dir="auto">{text}</figcaption>')
                parts.append("</figure>")
            elif kind=="heading":
                tag=f"h{min(6,max(2,int(level or 1)+1))}"
                parts.append(f'<{tag} dir="auto">{text}</{tag}>')
            else:
                parts.append(f'<p dir="auto" class="{kind}">{text}</p>')
        parts.append("</section>")
    return "".join(parts)

def note(reviewed,total):
    return f"AI-assisted translation draft — human reviewed: {reviewed}/{total} text blocks."

def html_export(title,language,records,assets,reviewed,total):
    code,rtl=language_info(language)
    direction="rtl" if rtl else "ltr"
    safe=xml_text(title)
    content=markup(records,assets,embedded=True)
    return (f'<!DOCTYPE html><html lang="{code}" dir="{direction}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta http-equiv="Content-Security-Policy" content="default-src \x27none\x27; img-src data:; style-src \x27unsafe-inline\x27">'
            f'<title>{safe}</title><style>{CSS}</style></head><body><h1>{safe}</h1>'
            f'<p class="note">{note(reviewed,total)}</p>{content}</body></html>').encode("utf-8")

def epub_export(title,language,records,assets,reviewed,total):
    code,rtl=language_info(language)
    direction="rtl" if rtl else "ltr"
    safe=xml_text(title)
    ident="urn:uuid:"+str(uuid.uuid4())
    stamp=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ns='xmlns="http://www.w3.org/1999/xhtml"'
    book=f'<?xml version="1.0" encoding="UTF-8"?><html {ns} xml:lang="{code}" lang="{code}" dir="{direction}"><head><title>{safe}</title><link rel="stylesheet" href="style.css" /></head><body><h1>{safe}</h1><p class="note">{note(reviewed,total)}</p>{markup(records,assets,link_prefix="images/")}</body></html>'
    navitems="".join(f'<li><a href="book.xhtml#page-{n}">Page {n}</a></li>' for n,_ in records)
    nav=f'<?xml version="1.0" encoding="UTF-8"?><html {ns} xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{code}"><head><title>Contents</title></head><body><nav epub:type="toc" id="toc"><h1>Contents</h1><ol>{navitems}</ol></nav></body></html>'
    manifest="".join(f'<item id="img{i}" href="images/{name}" media-type="image/png"/>' for i,name in enumerate(assets,1))
    package=f'<?xml version="1.0" encoding="UTF-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="bookid">{ident}</dc:identifier><dc:title>{safe}</dc:title><dc:language>{code}</dc:language><meta property="dcterms:modified">{stamp}</meta></metadata><manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="book" href="book.xhtml" media-type="application/xhtml+xml"/><item id="css" href="style.css" media-type="text/css"/>{manifest}</manifest><spine page-progression-direction="{direction}"><itemref idref="book"/></spine></package>'
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype","application/epub+zip",compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml",'<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        for name,value in (("package.opf",package),("book.xhtml",book),("nav.xhtml",nav),("style.css",CSS)):
            z.writestr("EPUB/"+name,value.encode("utf-8"))
        for name,(data,_,_) in assets.items():
            z.writestr("EPUB/images/"+name,data)
    return buf.getvalue()

W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR="http://schemas.openxmlformats.org/package/2006/relationships"
WP="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A="http://schemas.openxmlformats.org/drawingml/2006/main"
PIC="http://schemas.openxmlformats.org/drawingml/2006/picture"

def word_paragraph(value,rtl,heading=None):
    properties=('<w:bidi/><w:jc w:val="right"/>' if rtl else '<w:jc w:val="left"/>')
    if heading is not None:
        properties+=f'<w:outlineLvl w:val="{min(8,max(0,heading))}"/>'
    runprops=('<w:rtl/>' if rtl else '')+('<w:b/><w:sz w:val="32"/><w:szCs w:val="32"/>' if heading is not None else '')
    lines=re.split(r"\r\n|\r|\n",value)
    runs="<w:br/>".join('<w:t xml:space="preserve">'+xml_text(line)+'</w:t>' for line in lines)
    return f'<w:p><w:pPr>{properties}</w:pPr><w:r><w:rPr>{runprops}</w:rPr>{runs}</w:r></w:p>'

def word_picture(name,index,rid,width,height):
    factor=min(1.0, 5_700_000/(width*9525), 7_000_000/(height*9525))
    cx,cy=max(1,int(width*9525*factor)),max(1,int(height*9525*factor))
    return f'<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{index}" name="Image {index}"/><a:graphic><a:graphicData uri="{PIC}"><pic:pic><pic:nvPicPr><pic:cNvPr id="{index}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'

def docx_export(title,language,records,assets,reviewed,total):
    _,rtl=language_info(language)
    paragraphs=[word_paragraph(title,rtl,0),word_paragraph(note(reviewed,total),False)]
    ids={name:f"rId{i}" for i,name in enumerate(assets,1)}
    index=0
    for number,blocks in records:
        paragraphs.append(word_paragraph(f"Page {number}",False,1))
        for kind,value,level,asset in blocks:
            if asset:
                index+=1
                _,width,height=assets[asset]
                paragraphs.append(word_picture(asset,index,ids[asset],width,height))
                if value and kind in {"image","table"}:
                    paragraphs.append(word_paragraph(value,rtl))
            else:
                paragraphs.append(word_paragraph(value,rtl,int(level or 1) if kind=="heading" else None))
    document=f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{W}" xmlns:r="{R}" xmlns:wp="{WP}" xmlns:a="{A}" xmlns:pic="{PIC}"><w:body>{"".join(paragraphs)}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>'
    rels=f'<Relationships xmlns="{PR}">'+ "".join(f'<Relationship Id="{rid}" Type="{R}/image" Target="media/{name}"/>' for name,rid in ids.items())+"</Relationships>"
    types='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",types)
        z.writestr("_rels/.rels",f'<Relationships xmlns="{PR}"><Relationship Id="rId1" Type="{R}/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml",document.encode("utf-8"))
        z.writestr("word/_rels/document.xml.rels",rels)
        for name,(data,_,_) in assets.items():
            z.writestr("word/media/"+name,data)
    return buf.getvalue()

EXPORT_TYPES={"html":"text/html; charset=utf-8","epub":"application/epub+zip","pdf":"application/pdf",
              "docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document"}

def render_book(fmt,title,target_language,snapshot,*,paper="a4",margin_mm=18,font_size=12):
    if fmt=="pdf":
        from .pdf_export import pdf_export
        return pdf_export(title,target_language,*snapshot,paper=paper,margin_mm=margin_mm,font_size=font_size)
    writers={"html":html_export,"epub":epub_export,"docx":docx_export}
    if fmt not in writers:
        raise ValueError("Unsupported export format")
    return writers[fmt](title,target_language,*snapshot)

def export_book(fmt,pages,assets_dir,title,source_language,target_language,require_review=False,**options):
    if fmt not in EXPORT_TYPES:
        raise ValueError("Unsupported export format")
    snapshot=prepare_book(pages,assets_dir,source_language,target_language,require_review)
    return render_book(fmt,title,target_language,snapshot,**options)
