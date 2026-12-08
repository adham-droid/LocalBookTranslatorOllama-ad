"""Fork modification 2026-12-08; GPL-3.0. Offline flowing PDF."""
import io
import tempfile
from pathlib import Path
import fitz

def pdf_options(paper="a4", margin_mm=18, font_size=12):
    if paper not in {"a4","a5","letter"}:
        raise ValueError("Unsupported paper size")
    if type(margin_mm) is not int or not 12 <= margin_mm <= 30:
        raise ValueError("PDF margin must be 12-30 mm")
    if type(font_size) is not int or not 9 <= font_size <= 18:
        raise ValueError("PDF font size must be 9-18 pt")
    return paper,margin_mm,font_size

def pdf_export(title,language,records,assets,reviewed,total,*,paper="a4",margin_mm=18,font_size=12):
    from .exporter import xml_text, language_info, note
    paper,margin_mm,font_size=pdf_options(paper,margin_mm,font_size)
    code,rtl=language_info(language)
    direction="rtl" if rtl else "ltr"
    align="right" if rtl else "left"
    rect=fitz.paper_rect(paper)
    margin=margin_mm*72/25.4
    body=fitz.Rect(margin,margin,rect.width-margin,rect.height-margin-14)
    css=(f"body{{font-family:sans-serif;font-size:{font_size}pt;line-height:1.55;margin:0;text-align:{align}}}"
         "p{white-space:pre-wrap;margin:0 0 .7em} h1,h2,h3,h4,h5,h6{margin:.5em 0}"
         "img{vertical-align:middle}")
    buf=io.BytesIO()
    toc=[]
    count=0
    with tempfile.TemporaryDirectory(prefix="book-pdf-") as folder:
        root=Path(folder)
        for name,(data,_,_) in assets.items():
            (root/name).write_bytes(data)
        archive=fitz.Archive(str(root))
        writer=fitz.DocumentWriter(buf)
        try:
            for number,blocks in records:
                parts=[]
                if count==0:
                    parts.append(f'<h1 dir="{direction}">{xml_text(title)}</h1><p dir="ltr">{xml_text(note(reviewed,total))}</p>')
                label=f"Page {number}"
                toc.append([1,label,count+1])
                parts.append(f'<h2 dir="ltr">{label}</h2>')
                for kind,value,level,asset in blocks:
                    text=xml_text(value)
                    if asset:
                        _,width,height=assets[asset]
                        scale=min(.75,(body.width-12)/width,(body.height*.65)/height)
                        w,h=max(1,width*scale),max(1,height*scale)
                        parts.append(f'<p style="text-align:center"><img src="{asset}" style="width:{w:.2f}pt;height:{h:.2f}pt" /></p>')
                        if text and kind in {"image","table"}:
                            parts.append(f'<p dir="{direction}">{text}</p>')
                    elif kind=="heading":
                        tag=f"h{min(6,max(2,int(level or 1)+1))}"
                        parts.append(f'<{tag} dir="{direction}">{text}</{tag}>')
                    else:
                        parts.append(f'<p dir="{direction}">{text}</p>')
                story=fitz.Story(html=f'<html lang="{code}"><body dir="{direction}">{"".join(parts)}</body></html>',
                                 user_css=css,archive=archive)
                more=1
                while more:
                    if count>=3000:
                        raise ValueError("PDF page limit exceeded")
                    device=writer.begin_page(rect)
                    more,filled=story.place(body)
                    used=fitz.Rect(filled)
                    if more and used.height<=0:
                        writer.end_page()
                        raise ValueError("PDF content does not fit; use a larger page or smaller text")
                    story.draw(device)
                    writer.end_page()
                    count+=1
        finally:
            writer.close()
    with fitz.open(stream=buf.getvalue(),filetype="pdf") as doc:
        if not doc.page_count or doc.page_count!=count:
            raise ValueError("PDF generation incomplete")
        for i,page in enumerate(doc,1):
            page.insert_text((margin,rect.height-margin+2),f"{i} / {count}",fontsize=9)
        doc.set_toc(toc)
        doc.set_metadata({"title":title,"subject":"AI-assisted translation draft"})
        return doc.tobytes(garbage=4,deflate=True)
