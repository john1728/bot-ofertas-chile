import requests, time, json, re, os
from datetime import datetime
from bs4 import BeautifulSoup

BOT_TOKEN = "5911920332:AAHDrKgrLL97Q0zIHAdFCKQNtRnd-Lkx7jc"
CHAT_ID   = "864269306"
HEADERS   = {"User-Agent":"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36","Accept-Language":"es-CL,es;q=0.9"}
vistos    = set()

def clp(n): return f"${int(n):,}".replace(",",".")
def desc(p,o): return round((1-p/o)*100) if o>0 and p<o else 0
def es_error(d,p): return d>=70 and p<50000

def tg(msg):
    try:
        r=requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id":CHAT_ID,"text":msg,"parse_mode":"HTML","disable_web_page_preview":False},timeout=10)
        return r.json().get("ok",False)
    except: return False

def fmt(p):
    err="🚨 <b>ERROR DE PRECIO</b> 🚨\n" if es_error(p["d"],p["precio"]) else ""
    return(f"{err}🛒 <b>{p['nombre']}</b>\n\n"
           f"💰 <b>{clp(p['precio'])}</b>  🔥 <b>-{p['d']}%</b>\n"
           f"🏷 Antes: {clp(p['orig'])}\n"
           f"🏪 {p['tienda']}\n\n"
           f"🔗 <a href='{p['url']}'>Ver producto →</a>")

def ml(kw, pct_min, precio_min):
    out=[]
    for url in [
        f"https://api.mercadolibre.com/sites/MLC/search?q={requests.utils.quote(kw)}&sort=price_asc&limit=50",
        f"https://api.mercadolibre.com/sites/MLC/search?q={requests.utils.quote(kw)}&sort=price_asc&limit=50&promotions=price_discount",
    ]:
        try:
            items=requests.get(url,timeout=15).json().get("results",[])
            for i in items:
                p=float(i.get("price",0))
                o=float(i.get("original_price") or 0)
                if not o:
                    sp=i.get("sale_price") or {}
                    o=float(sp.get("regular_amount") or 0)
                if not o or o<=p or p<precio_min: continue
                d=desc(p,o)
                if d<pct_min: continue
                out.append({"id":i.get("id"),"nombre":i.get("title",""),"precio":int(p),"orig":int(o),"d":d,"url":i.get("permalink","#"),"tienda":"MercadoLibre"})
        except: pass
    return out

def ripley(kw, pct_min, precio_min):
    out=[]
    try:
        r=requests.get(f"https://simple.ripley.cl/search?s={requests.utils.quote(kw)}",headers=HEADERS,timeout=15)
        soup=BeautifulSoup(r.text,"html.parser")
        for item in soup.select(".catalog-product-item")[:20]:
            try:
                nom=item.select_one(".catalog-product-details__name")
                pr=item.select_one(".catalog-prices__offer-price")
                pro=item.select_one(".catalog-prices__list-price")
                lnk=item.select_one("a")
                if not nom or not pr or not pro: continue
                p=int(re.sub(r"[^\d]","",pr.get_text()))
                o=int(re.sub(r"[^\d]","",pro.get_text()))
                if o<=p or p<precio_min: continue
                d=desc(p,o)
                if d<pct_min: continue
                href=lnk.get("href","") if lnk else ""
                url=f"https://simple.ripley.cl{href}" if href.startswith("/") else href
                out.append({"id":f"R_{href}","nombre":nom.get_text(strip=True),"precio":p,"orig":o,"d":d,"url":url,"tienda":"Ripley"})
            except: continue
    except Exception as e: print(f"    Ripley: {e}")
    return out

def hites(kw, pct_min, precio_min):
    out=[]
    try:
        r=requests.get(f"https://www.hites.com/search?q={requests.utils.quote(kw)}",headers=HEADERS,timeout=15)
        soup=BeautifulSoup(r.text,"html.parser")
        for item in soup.select(".product-item")[:20]:
            try:
                nom=item.select_one(".product-item-name")
                pr=item.select_one(".price-wrapper .price")
                pro=item.select_one(".old-price .price")
                lnk=item.select_one("a.product-item-link")
                if not nom or not pr or not pro: continue
                p=int(re.sub(r"[^\d]","",pr.get_text()))
                o=int(re.sub(r"[^\d]","",pro.get_text()))
                if o<=p or p<precio_min: continue
                d=desc(p,o)
                if d<pct_min: continue
                url=lnk.get("href","#") if lnk else "#"
                out.append({"id":f"H_{url}","nombre":nom.get_text(strip=True),"precio":p,"orig":o,"d":d,"url":url,"tienda":"Hites"})
            except: continue
    except Exception as e: print(f"    Hites: {e}")
    return out

def lapolar(kw, pct_min, precio_min):
    out=[]
    try:
        r=requests.get(f"https://www.lapolar.cl/search?q={requests.utils.quote(kw)}",headers=HEADERS,timeout=15)
        soup=BeautifulSoup(r.text,"html.parser")
        for item in soup.select(".product-card")[:20]:
            try:
                nom=item.select_one(".product-card__name")
                pr=item.select_one(".product-card__price--offer")
                pro=item.select_one(".product-card__price--normal")
                lnk=item.select_one("a")
                if not nom or not pr or not pro: continue
                p=int(re.sub(r"[^\d]","",pr.get_text()))
                o=int(re.sub(r"[^\d]","",pro.get_text()))
                if o<=p or p<precio_min: continue
                d=desc(p,o)
                if d<pct_min: continue
                href=lnk.get("href","") if lnk else ""
                url=f"https://www.lapolar.cl{href}" if href.startswith("/") else href
                out.append({"id":f"LP_{href}","nombre":nom.get_text(strip=True),"precio":p,"orig":o,"d":d,"url":url,"tienda":"La Polar"})
            except: continue
    except Exception as e: print(f"    La Polar: {e}")
    return out

def buscar(keywords, pct_min, precio_min):
    todos=[]
    for kw in keywords:
        print(f"\n  🔍 '{kw}'")
        for nombre,fn in [("ML",ml),("Ripley",ripley),("Hites",hites),("La Polar",lapolar)]:
            print(f"    → {nombre}...",end=" ",flush=True)
            try:
                res=fn(kw,pct_min,precio_min)
                print(f"✅ {len(res)}" if res else "─ 0")
                todos.extend(res)
            except Exception as e:
                print(f"⚠️ {e}")
            time.sleep(0.8)
    # Deduplicar
    unicos,ids=[],set()
    for p in todos:
        if p["id"] not in vistos and p["id"] not in ids:
            ids.add(p["id"]); unicos.append(p)
    unicos.sort(key=lambda x:x["d"],reverse=True)
    for p in unicos: vistos.add(p["id"])
    return unicos

def main():
    print("\n🔥 BOT OFERTAS CHILE — MercadoLibre + Ripley + Hites + La Polar\n")
    entrada=input("  Productos a buscar (separados por coma): ").strip()
    keywords=[k.strip() for k in entrada.split(",") if k.strip()] if entrada else ["liquidacion","oferta","notebook","celular"]
    pct=input(f"  Descuento mínimo % (recomendado 10-20, Enter=15): ").strip()
    pct_min=int(pct) if pct.isdigit() else 15
    precio=input(f"  Precio mínimo CLP (Enter=3000): ").strip()
    precio_min=int(precio) if precio.isdigit() else 3000
    modo=input("  Modo: 1=única vez, 2=continuo cada X min (Enter=1): ").strip()

    print(f"\n  ✅ Buscando: {keywords}")
    print(f"  ✅ Descuento mínimo: {pct_min}%")
    print(f"  ✅ Precio mínimo: {clp(precio_min)}\n")

    print("  Verificando Telegram...",end=" ")
    ok=tg(f"🤖 <b>Bot activo</b>\n🔍 {', '.join(keywords[:3])}\n🎯 Descuento ≥{pct_min}%")
    print("✅" if ok else "❌")
    if not ok: return

    if modo=="2":
        mins=input("  ¿Cada cuántos minutos?: ").strip()
        intervalo=int(mins) if mins.isdigit() else 30
        n=1
        while True:
            try:
                print(f"\n{'═'*50}\n  CICLO {n} — {datetime.now().strftime('%H:%M:%S')}\n{'═'*50}")
                prods=buscar(keywords,pct_min,precio_min)
                print(f"\n  📊 {len(prods)} productos nuevos encontrados")
                if prods:
                    errs=sum(1 for p in prods if es_error(p["d"],p["precio"]))
                    tg(f"🔍 <b>Ciclo {n}</b> — {len(prods)} ofertas ≥{pct_min}%"+(f"\n🚨 {errs} errores de precio" if errs else ""))
                    for p in prods[:50]:
                        tg(fmt(p)); print(f"  ✅ -{p['d']}% {clp(p['precio'])} {p['nombre'][:40]}"); time.sleep(0.7)
                print(f"\n  ⏳ Próximo en {intervalo} min (Ctrl+C para detener)")
                time.sleep(intervalo*60); n+=1
            except KeyboardInterrupt:
                print("\n  🛑 Detenido."); break
            except Exception as e:
                print(f"\n  ❌ {e}"); time.sleep(60)
    else:
        prods=buscar(keywords,pct_min,precio_min)
        print(f"\n  📊 {len(prods)} productos encontrados")
        if not prods:
            print("  ⚠️  Sin resultados. Prueba bajar el % mínimo a 5 o 10")
            return
        errs=sum(1 for p in prods if es_error(p["d"],p["precio"]))
        tg(f"🔍 <b>Resultados</b> — {len(prods)} ofertas ≥{pct_min}%"+(f"\n🚨 {errs} errores de precio" if errs else ""))
        for p in prods[:50]:
            tg(fmt(p)); print(f"  ✅ -{p['d']}% {clp(p['precio'])} {p['nombre'][:40]}"); time.sleep(0.7)
        print("\n  ✅ Listo. Revisa tu Telegram.")

if __name__=="__main__":
    main()
