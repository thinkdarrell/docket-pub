"""Re-fetch the minutes links that did not return a PDF, two seconds apart, and say what they are."""
import glob, os, sys, time, json, hashlib, requests
cache = sys.argv[1]; listing = {r["external_id"]: r for r in json.load(open(sys.argv[2])) if r["external_id"].isdigit()}
out = open(os.path.join(cache, "nonpdf-minutes.tsv"), "w"); out.write("clip\tdate\tkind\tbytes\tsha256\n")
for f in sorted(glob.glob(os.path.join(cache, "minutes", "*.skip"))):
    clip = os.path.basename(f)[8:-5]; reason = open(f).read().strip()
    if reason.startswith("no minutes link"): continue
    r = listing[clip]
    try:
        resp = requests.get(r["minutes_url"], timeout=90, allow_redirects=True); body = resp.content
    except requests.RequestException as exc:
        out.write(f"{clip}\t{r['date']}\terror {exc.__class__.__name__}\t0\t\n"); time.sleep(2); continue
    time.sleep(2)
    head = body[:8]
    kind = ("pdf" if head.startswith(b"%PDF-") else "word-doc (OLE)" if head.startswith(b"\xd0\xcf\x11\xe0") else
            "docx (zip)" if head.startswith(b"PK\x03\x04") else "html" if b"<html" in body[:2000].lower() or b"<!doctype" in body[:2000].lower() else f"other {head!r}")
    open(os.path.join(cache, "minutes", f"minutes-{clip}.nonpdf.bin"), "wb").write(body)
    out.write(f"{clip}\t{r['date']}\t{kind}\t{len(body)}\t{hashlib.sha256(body).hexdigest()[:16]}\n"); out.flush()
    if kind == "pdf":
        from docket.analysis.minutes_parser import extract_text_from_pdf
        text = extract_text_from_pdf(body)
        if text:
            open(os.path.join(cache, "minutes", f"minutes-{clip}.txt"), "wb").write(text.encode()); os.unlink(f)
print("done")
