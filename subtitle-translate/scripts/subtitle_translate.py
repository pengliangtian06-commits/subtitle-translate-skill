#!/usr/bin/env python3
"""Safe subtitle inspection, validation, JSON application, and OpenAI-compatible translation."""
from __future__ import annotations
import argparse, json, os, re, sys, urllib.request
from dataclasses import dataclass
from pathlib import Path

TIME = re.compile(r"^(\d{1,2}:\d{2}:\d{2}[,.]\d{3})\s+-->\s+(\d{1,2}:\d{2}:\d{2}[,.]\d{3})(.*)$")
PROTECTED = re.compile(r"(?:<[^>]+>|\{[^}]+\}|https?://\S+|%\w|\{\{[^}]+\}\}|\\N)")

@dataclass
class Cue:
    id: str
    text: str
    start: str = ""
    end: str = ""

def read_file(path):
    raw = Path(path).read_bytes()
    enc = "utf-8-sig"
    try: return raw.decode(enc), enc
    except UnicodeDecodeError:
        for candidate in ("utf-16", "cp1252"):
            try: return raw.decode(candidate), candidate
            except UnicodeDecodeError: pass
    raise ValueError("无法识别字幕编码")

def parse(path):
    data, enc = read_file(path); fmt = Path(path).suffix.lower().lstrip(".")
    if fmt in ("srt", "vtt"): cues = parse_srt_vtt(data, fmt)
    elif fmt in ("ass", "ssa"): cues = parse_ass(data)
    else: raise ValueError("仅支持 .srt/.vtt/.ass/.ssa")
    return data, enc, fmt, cues

def parse_srt_vtt(data, fmt):
    blocks = re.split(r"\n\s*\n", data.replace("\r\n", "\n").replace("\r", "\n")); out=[]; n=0
    for block in blocks:
        lines=block.split("\n"); ti=next((i for i,l in enumerate(lines) if TIME.match(l)), None)
        if ti is None: continue
        m=TIME.match(lines[ti]); n+=1; cid=lines[ti-1].strip() if ti and lines[ti-1].strip() and not TIME.match(lines[ti-1]) else str(n)
        out.append(Cue(cid,"\n".join(lines[ti+1:]),m.group(1),m.group(2)))
    return out

def parse_ass(data):
    out=[]; n=0
    for line in data.replace("\r\n","\n").split("\n"):
        if line.startswith("Dialogue:"):
            parts=line.split(",", 9)
            if len(parts)==10:
                n+=1; out.append(Cue(str(n),parts[9],parts[1],parts[2]))
    return out

def tokens(text): return PROTECTED.findall(text)
def norm_time(t): return t.replace(",", ".")
def validate_cues(source, translated):
    errors=[]; sm={c.id:c for c in source}; tm={c.id:c for c in translated}
    if set(sm)!=set(tm): errors.append(f"cue IDs differ: source={len(sm)} output={len(tm)}")
    for cid, s in sm.items():
        t=tm.get(cid)
        if not t: continue
        if s.start and (norm_time(s.start)!=norm_time(t.start) or norm_time(s.end)!=norm_time(t.end)): errors.append(f"{cid}: timestamp changed")
        if sorted(tokens(s.text)) != sorted(tokens(t.text)): errors.append(f"{cid}: protected token changed")
        if not t.text.strip(): errors.append(f"{cid}: empty translation")
    return errors

def apply_translations(path, trans, output):
    data, enc, fmt, cues=parse(path); by={str(k):str(v) for k,v in trans.items()}
    newline = "\r\n" if "\r\n" in data else "\n"
    if set(by)!={c.id for c in cues}: raise ValueError("translations JSON 必须且只能包含每个 cue ID")
    original=[Cue(c.id,by[c.id],c.start,c.end) for c in cues]; errors=validate_cues(cues,original)
    if errors: raise ValueError("; ".join(errors))
    if fmt in ("srt","vtt"):
        blocks=re.split(r"(\n\s*\n)",data.replace("\r\n","\n").replace("\r","\n")); idx=0
        for i,b in enumerate(blocks):
            lines=b.split("\n"); ti=next((j for j,l in enumerate(lines) if TIME.match(l)),None)
            if ti is not None: idx+=1; lines=lines[:ti+1]+by[cues[idx-1].id].split("\n"); blocks[i]="\n".join(lines)
        result="".join(blocks)
    else:
        idx=0; lines=[]
        for line in data.replace("\r\n","\n").split("\n"):
            if line.startswith("Dialogue:") and len(line.split(",",9))==10:
                idx+=1; p=line.split(",",9); p[9]=by[cues[idx-1].id]; line=",".join(p)
            lines.append(line)
        result="\n".join(lines)
    if newline != "\n": result = result.replace("\n", newline)
    Path(output).write_text(result,encoding="utf-8", newline="")

def api_translate(cues,target,glossary):
    key=os.environ.get("OPENAI_API_KEY");
    if not key: raise ValueError("translate 模式需要 OPENAI_API_KEY")
    base=os.environ.get("OPENAI_BASE_URL","https://api.openai.com/v1").rstrip("/"); model=os.environ.get("OPENAI_MODEL","gpt-4o-mini")
    prompt={"target_language":target,"glossary":glossary,"cues":[{"id":c.id,"text":c.text} for c in cues]}
    ins="Translate only cue text. Return a JSON object mapping every id to a string. Preserve protected markup, URLs, speaker labels, and literal \\N exactly. Do not add commentary.\n"+json.dumps(prompt,ensure_ascii=False)
    req=urllib.request.Request(base+"/chat/completions",data=json.dumps({"model":model,"temperature":0,"response_format":{"type":"json_object"},"messages":[{"role":"system","content":"You are a meticulous subtitle translator."},{"role":"user","content":ins}]}).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=120) as r: obj=json.load(r)
    content=obj["choices"][0]["message"]["content"]; content=re.sub(r"^```(?:json)?|```$","",content.strip()).strip(); return json.loads(content)

def main():
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest="cmd",required=True)
    for name in ("inspect","validate"): sub.add_parser(name)
    p=sub.choices["inspect"]; p.add_argument("input")
    p=sub.choices["validate"]; p.add_argument("source"); p.add_argument("output")
    p=sub.add_parser("apply"); p.add_argument("input"); p.add_argument("--translations",required=True); p.add_argument("--output",required=True)
    p=sub.add_parser("translate"); p.add_argument("input"); p.add_argument("--target",required=True); p.add_argument("--output",required=True); p.add_argument("--glossary",default="")
    a=ap.parse_args()
    try:
        if a.cmd=="inspect":
            _,enc,fmt,c=parse(a.input); print(json.dumps({"format":fmt,"encoding":enc,"cues":len(c),"protected_tokens":sum(map(lambda x:len(tokens(x.text)),c))},ensure_ascii=False,indent=2))
        elif a.cmd=="validate":
            _,_,_,s=parse(a.source); _,_,_,t=parse(a.output); e=validate_cues(s,t); print(json.dumps({"ok":not e,"errors":e},ensure_ascii=False,indent=2)); sys.exit(bool(e))
        elif a.cmd=="apply": apply_translations(a.input,json.loads(Path(a.translations).read_text()),a.output); print(a.output)
        else:
            _,_,_,c=parse(a.input); glossary=Path(a.glossary).read_text() if a.glossary else ""; apply_translations(a.input,api_translate(c,a.target,glossary),a.output); print(a.output)
    except Exception as e: print(f"error: {e}",file=sys.stderr); sys.exit(2)
if __name__=="__main__": main()
