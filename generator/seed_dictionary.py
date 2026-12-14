#!/usr/bin/env python3
"""One-time, idempotent enrichment of existing Notion vocabulary cards."""
import json
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from generate_calendar import NOTION_TOKEN, NOTION_VERSION, query_all_pages, property_value

ROOT = Path(__file__).resolve().parents[1]
PROP = "Dictionary Article"
PERSONS = "yo, tú, él/ella/usted, nosotros/as, vosotros/as, ellos/ellas/ustedes"
IMPERATIVE_PERSONS = "tú, usted, nosotros/as, vosotros/as, ustedes"
REGULAR = {
    5:"descargar", 6:"guardar", 7:"conservar", 8:"guardar", 9:"subir",
    10:"portarse", 12:"comportarse", 59:"acariciar", 60:"adoptar",
    61:"cuidar", 62:"pasear", 63:"recorrer", 142:"pagar", 148:"llevarse",
    154:"ganar", 158:"levantar", 159:"flexionar", 160:"apoyar", 161:"tocarse",
    163:"tumbarse", 164:"estirar", 165:"formar", 166:"aguantar",
    167:"colocarse", 168:"rotar", 170:"inclinar", 172:"girar", 173:"cruzar",
    191:"subir", 193:"colocar", 194:"meter", 196:"sacar", 197:"quedarse",
    198:"ayudar", 199:"aumentar", 200:"permitir", 202:"tocar", 203:"correr",
}
PRONOUNS = ["me","te","se","nos","os","se"]
REFLEXIVE_IMP = {
    "portarse":"pórtate, pórtese, portémonos, portaos, pórtense",
    "comportarse":"compórtate, compórtese, comportémonos, comportaos, compórtense",
    "llevarse":"llévate, llévese, llevémonos, llevaos, llévense",
    "tocarse":"tócate, tóquese, toquémonos, tocaos, tóquense",
    "tumbarse":"túmbate, túmbese, tumbémonos, tumbaos, túmbense",
    "colocarse":"colócate, colóquese, coloquémonos, colocaos, colóquense",
    "quedarse":"quédate, quédese, quedémonos, quedaos, quédense",
}
def regular_forms(verb):
    reflexive = verb.endswith("se")
    inf = verb[:-2] if reflexive else verb
    stem, end = inf[:-2], inf[-2:]
    present_end = {"ar":["o","as","a","amos","áis","an"],"er":["o","es","e","emos","éis","en"],"ir":["o","es","e","imos","ís","en"]}[end]
    preterite_end = ["é","aste","ó","amos","asteis","aron"] if end == "ar" else ["í","iste","ió","imos","isteis","ieron"]
    imperfect_end = ["aba","abas","aba","ábamos","abais","aban"] if end == "ar" else ["ía","ías","ía","íamos","íais","ían"]
    subj_end = ["e","es","e","emos","éis","en"] if end == "ar" else ["a","as","a","amos","áis","an"]
    changed = stem
    if end == "ar":
        if stem.endswith("c"): changed = stem[:-1]+"qu"
        elif stem.endswith("g"): changed = stem+"u"
        elif stem.endswith("z"): changed = stem[:-1]+"c"
    present = [stem+x for x in present_end]
    pret = [stem+x for x in preterite_end]
    pret[0] = changed + preterite_end[0]
    imperfect = [stem+x for x in imperfect_end]
    subj = [changed+x for x in subj_end]
    future = [inf+x for x in ["é","ás","á","emos","éis","án"]]
    def format_forms(vals):
        return ", ".join(f"{p} {v}" for p,v in zip(PRONOUNS,vals)) if reflexive else ", ".join(vals)
    imperative = REFLEXIVE_IMP[verb] if reflexive else ", ".join([present[2],subj[2],subj[3],inf[:-1]+"d",subj[5]])
    gerund = stem+("ando" if end=="ar" else "iendo")
    if reflexive: gerund=stem+("ándose" if end=="ar" else "iéndose")
    participle=stem+("ado" if end=="ar" else "ido")
    return [f"Presente: {format_forms(present)}", f"Pretérito: {format_forms(pret)}",
            f"Imperfecto: {format_forms(imperfect)}", f"Futuro: {format_forms(future)}",
            f"Subjuntivo presente: {format_forms(subj)}", f"Imperativo afirmativo: {imperative}",
            f"Gerundio: {gerund}; participio: {participle}"]

def load_seed():
    entries = {}
    for path in sorted((ROOT/"migration").glob("dictionary-*.txt")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip(): continue
            fields=line.split("|")
            if len(fields) not in (7,8): raise ValueError(f"Invalid record in {path.name}: {fields[0]}")
            id_=int(fields[0])
            if id_ in entries: raise ValueError(f"Duplicate card {id_}")
            _, head, definition, collocations, *rest = fields
            examples=rest[:3]
            if not all(x.strip() for x in [head,definition,collocations,*examples]): raise ValueError(f"Incomplete card {id_}")
            if len(rest)==4:
                forms=rest[3].split("~")
            elif id_ in REGULAR:
                forms=regular_forms(REGULAR[id_])
            else: forms=[]
            article = "SIGNIFICADOS Y USO\n"+definition+"\n\nCOMBINACIONES HABITUALES\n"+collocations+"\n\nEJEMPLOS EN CONTEXTO\n• Conversación: "+examples[0]+"\n• Contexto general o especializado: "+examples[1]+"\n• Narrativo / figurado: "+examples[2]
            if forms:
                conjugation_head="CONJUGACIÓN"+(" — "+REGULAR[id_] if id_ in REGULAR else "")
                article += "\n\n"+conjugation_head+"\nOrden: "+PERSONS+".\nImperativo: "+IMPERATIVE_PERSONS+".\n"+"\n".join(forms)
            entries[id_]=(head,article)
    if set(entries)!=set(range(1,204)): raise ValueError(f"Expected cards 1–203; found {len(entries)}")
    # Selected irregular verbs also appear in fixed expressions: retain the
    # exact conjugation of the underlying verb instead of making up regular forms.
    for target,source in {157:114,162:117,201:114}.items():
        head,article=entries[target]
        base=entries[source][1].split("\n\nCONJUGACIÓN",1)[1]
        if target in (157,201):
            article+="\n\nCONJUGACIÓN — mantener (mantenerse: añade me/te/se/nos/os/se antes de las formas conjugadas; imperativo: mantente, manténgase, mantengámonos, manteneos, manténganse).\n"+base.split("\n",1)[1].replace("Imperativo: mantén, mantenga, mantengamos, mantened, mantengan\n","")
        else: article+="\n\nCONJUGACIÓN — perder\n"+base.split("\n",1)[1]
        entries[target]=(head,article)
    return entries

lock=threading.Lock()
next_request=0.0
def throttle():
    global next_request
    with lock:
        now=time.monotonic()
        delay=max(0,next_request-now)
        if delay: time.sleep(delay)
        next_request=time.monotonic()+0.36

def write_article(page_id, article):
    # Notion rich-text objects allow up to 2,000 characters apiece.
    items=[{"type":"text","text":{"content":article[i:i+1800]}} for i in range(0,len(article),1800)]
    payload={"properties":{PROP:{"rich_text":items}}}
    request=urllib.request.Request(
        "https://api.notion.com/v1/pages/"+page_id,
        data=json.dumps(payload,ensure_ascii=False).encode("utf-8"),
        method="PATCH",
        headers={"Authorization":"Bearer "+NOTION_TOKEN,"Content-Type":"application/json","Notion-Version":NOTION_VERSION},
    )
    for attempt in range(6):
        throttle()
        try:
            with urllib.request.urlopen(request,timeout=30) as response:
                result=json.loads(response.read().decode("utf-8"))
            if property_value(result.get("properties",{}).get(PROP)) != article:
                raise RuntimeError("Notion returned unexpected article text for page "+page_id)
            return
        except urllib.error.HTTPError as error:
            if error.code not in (429,500,502,503,504) or attempt==5:
                raise RuntimeError(f"Notion article update failed: HTTP {error.code}, page {page_id}") from error
            time.sleep(max(float(error.headers.get("Retry-After","1")),2**attempt))

def card_number(props):
    prop=props.get("Card ID",{})
    return (prop.get("unique_id") or {}).get("number")

def main():
    entries=load_seed()
    pages=query_all_pages()
    matches={}
    before={}
    for page in pages:
        props=page.get("properties",{})
        number=card_number(props)
        if number not in entries: continue
        if number in matches: raise RuntimeError(f"Duplicate Notion card {number}")
        expected,article=entries[number]
        actual=property_value(props.get("Spanish"))
        if actual!=expected: raise RuntimeError(f"Card {number} headword changed: {actual!r}")
        if PROP not in props: raise RuntimeError("Notion Dictionary Article property is missing")
        matches[number]=page
        before[number]=property_value(props.get("Retention"))
    if set(matches)!=set(entries): raise RuntimeError("Notion cards do not match all 203 seed articles")
    pending=[(n,p["id"],entries[n][1]) for n,p in matches.items() if not property_value(p["properties"].get(PROP))]
    print(f"Matched {len(matches)} existing cards; writing {len(pending)} empty articles.",flush=True)
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures=[executor.submit(write_article,pid,article) for _,pid,article in pending]
        for i,future in enumerate(futures,1):
            future.result()
            if i%25==0: print(f"Saved {i}/{len(pending)} articles.",flush=True)
    after={card_number(p.get("properties",{})):p for p in query_all_pages()}
    for n in entries:
        props=after[n]["properties"]
        if not property_value(props.get(PROP)): raise RuntimeError(f"Missing article {n}")
        if property_value(props.get("Retention"))!=before[n]:
            raise RuntimeError(f"Retention changed during migration for card {n}")
    print(f"Verified {len(entries)} dictionary articles and unchanged Retention values.",flush=True)

if __name__=="__main__":
    main()
