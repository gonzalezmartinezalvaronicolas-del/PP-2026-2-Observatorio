"""Crea portada integrada y módulo ENIGH (ponderado) del PP 2026-2.

No altera HTML de ENASIC ni ENUT. Solo incorpora agregados de
estimar_economia_enigh_2024_R.R (diseño INEGI: upm, est_dis, factor), cuya
validación R/Python y controles nacionales se exigen antes de generar.
Montos: pesos TRIMESTRALES por hogar (INEGI, Descripción BD ENIGH 2024 NS, p. 12).
Uso en Windows CMD:
  .venv\\Scripts\\python.exe 03_ETL/integrar_observatorio_pp_2026_2.py
  .venv\\Scripts\\python.exe 03_ETL/integrar_observatorio_pp_2026_2.py --overwrite
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import math
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "06_OBSERVATORIO"
AUDIT = ROOT / "08_DOCUMENTACION/auditorias/ENIGH_2024"
SOURCE = AUDIT / "economia_hogares_ponderada_enigh_2024.csv"
VALIDATION = AUDIT / "validacion_economia_python_R_enigh_2024.json"
ENIGH = OUT / "enigh_2024_economia.html"
PORTAL = OUT / "index.html"
SIGNATURE = "<!-- PP2026_GENERADO_INTEGRACION -->"

GROUPS = {
    "alguna_dificultad_grave": "Alguna dificultad funcional grave (cualquiera de las tres)",
    "dificultad_grave_recordar_concentrarse": "Dificultad grave para recordar o concentrarse",
    "dificultad_grave_hablar_comunicarse": "Dificultad grave para hablar o comunicarse",
    "dificultad_grave_actividades_cotidianas": "Dificultad grave para realizar actividades cotidianas",
}
VARIABLES = {
    "ingreso_corriente": "Ingreso corriente",
    "ingreso_corriente_por_integrante": "Ingreso corriente por integrante",
    "gasto_monetario": "Gasto corriente monetario",
    "gasto_salud": "Gasto en cuidados de la salud",
    "gasto_alimentacion": "Gasto en alimentación",
    "gasto_cuidados_casa": "Gasto en cuidados de la casa (vivienda)",
}
METRICS = {"media_trimestral": "Media", "mediana_trimestral": "Mediana",
           "razon_trimestral": "Razón de totales"}
CONTROLS = {"hogares": "Hogares", "ingreso_corriente": "Ingreso corriente promedio trimestral",
            "gasto_monetario": "Gasto corriente monetario promedio trimestral"}

CSS = r"""
:root{--navy:#17283f;--ink:#203047;--muted:#5b6d83;--line:#dce4ee;--bg:#f4f6fa;--gold:#c99a53;--blue:#4478ab}
*{box-sizing:border-box}body{margin:0;background:var(--bg);font:15px/1.55 system-ui,"Segoe UI",sans-serif;color:var(--ink)}
a{color:#245b9b}.wrap{max-width:1100px;margin:auto;padding:0 24px}header{background:var(--navy);color:#f9fcff;padding:30px 0 42px}
.kicker{color:#edcb92;letter-spacing:.16em;text-transform:uppercase;font-weight:750;font-size:.76rem}
h1{font-size:clamp(1.9rem,4.3vw,3rem);letter-spacing:-.035em;line-height:1.17;margin:11px 0}
h2{font-size:1.27rem;letter-spacing:-.02em;margin:0 0 9px}h3{font-size:1.05rem;margin:0 0 6px}
p{margin-top:0}.lead{color:var(--muted);font-size:.92rem}.intro{max-width:780px;color:#cdd7e7}
nav{display:flex;justify-content:space-between;align-items:center;gap:20px;font-size:.82rem}
nav a{color:#e7c68d;text-decoration:none}.row{display:grid;grid-template-columns:1fr 1fr;gap:18px}
section{margin:25px auto}.panel,.card,.stat{background:white;border:1px solid var(--line);border-radius:13px;box-shadow:0 6px 18px #16284008}
.panel{padding:24px}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.card{padding:23px;display:flex;flex-direction:column;gap:10px}
.card a{margin-top:auto;font-weight:750;text-decoration:none}.tag{font-size:.77rem;color:#596b7e;background:#eef3f8;border-radius:30px;padding:5px 10px;align-self:flex-start}
.gridstats{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:-24px;position:relative}
.stat{padding:18px}.big{font-size:1.63rem;font-weight:750;letter-spacing:-.03em}.label{font-size:.8rem;color:var(--muted)}
.warning{background:#fff9ef;border-left:3px solid #d5a35c;color:#745734;padding:12px 15px;border-radius:4px;font-size:.89rem}
.controls{display:grid;grid-template-columns:1.4fr .7fr;gap:14px;margin:16px 0}
label{font-weight:700;font-size:.84rem;color:var(--muted);display:flex;flex-direction:column;gap:5px}
select{background:white;border:1px solid #c9d5e4;border-radius:8px;padding:11px;font:inherit;color:var(--ink);max-width:100%}
.bars{margin-top:23px}.barrow{margin:17px 0}.barname{display:flex;justify-content:space-between;gap:15px;font-size:.92rem;font-weight:650}
.track{background:#e9eef4;height:26px;border-radius:6px;margin:6px 0;overflow:hidden}
.fill{height:100%;background:var(--blue);border-radius:6px}.fill.gold{background:var(--gold)}
.note{font-size:.79rem;color:var(--muted)}
table{width:100%;border-collapse:collapse}th,td{padding:12px;border-bottom:1px solid var(--line);text-align:left}
th{background:#f4f7fb;color:var(--muted)}td.num{text-align:right;font-variant-numeric:tabular-nums}
footer{padding:32px 0 40px;color:#63748a;font-size:.82rem}
code{overflow-wrap:anywhere}
.pending{display:inline-block;background:#fff1dc;color:#7a4f12;border:1px solid #e3b26b;border-radius:30px;padding:3px 10px;font-size:.78rem;font-weight:700}
.levels{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:12px}.levels div{border-left:3px solid var(--line);padding-left:12px}
@media(max-width:750px){.levels,.cards,.row,.gridstats{grid-template-columns:1fr}.controls{grid-template-columns:1fr}}
"""

def safe_json(payload: object) -> str:
    s = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return s.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")

def _num(x: str) -> float | None:
    return None if x in ("", "NA") else float(x)

def source_data() -> dict:
    if not SOURCE.is_file():
        raise SystemExit("Falta el CSV ponderado de ENIGH: " + str(SOURCE))
    if not VALIDATION.is_file():
        raise SystemExit("Falta la validacion R/Python de ENIGH: " + str(VALIDATION))
    val = json.loads(VALIDATION.read_text(encoding="utf-8"))
    if not str(val.get("estado", "")).startswith("COINCIDENCIA_NUMERICA_"):
        raise ValueError("La validacion R/Python de ENIGH no acredita coincidencia")
    with SOURCE.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 135:
        raise ValueError(f"Se esperaban 135 filas ponderadas; hay {len(rows)}")
    controls, groups, contrasts = {}, {}, {}
    for r in rows:
        est, se = _num(r["estimacion"]), _num(r["error_estandar"])
        if est is None or se is None or not math.isfinite(est) or se < 0:
            raise ValueError("Estimacion o EE invalido")
        item = {"est": est, "se": se, "lo": _num(r["lim_inf_95"]), "hi": _num(r["lim_sup_95"]),
                "cv": _num(r["cv"]), "p_holm": _num(r["p_valor_holm"])}
        if r["bloque"] == "control_nacional":
            ref = _num(r["referencia_publicada"])
            if ref is None or abs(est - ref) / ref > 0.005:
                raise ValueError("Control nacional fuera de tolerancia: " + r["variable"])
            controls[r["variable"]] = dict(item, ref=ref)
        elif r["bloque"] == "grupo":
            key = f'{r["grupo"]}|{r["variable"]}|{r["medida"]}|{int(float(r["valor_grupo"]))}'
            groups[key] = item
        elif r["bloque"] == "contraste":
            contrasts[f'{r["grupo"]}|{r["variable"]}|{r["medida"]}'] = item
    if set(controls) != set(CONTROLS):
        raise ValueError("Faltan controles nacionales")
    df = int(float(rows[0]["grados_libertad"]))
    return {"controls": controls, "groups": groups, "contrasts": contrasts,
            "labels": GROUPS, "variables": VARIABLES, "metrics": METRICS,
            "control_labels": CONTROLS, "gl": df,
            "validacion": val.get("estado"),
            "fecha_generacion_utc": datetime.now(timezone.utc).isoformat()}

def page(body: str, title: str, payload: dict | None = None) -> str:
    embedded = (f'<script type="application/json" id="evidence">{safe_json(payload)}</script>'
                if payload is not None else "")
    return f"""<!DOCTYPE html>
{SIGNATURE}
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>{CSS}</style></head><body>
{body}{embedded}
</body></html>"""

def enigh_page(payload: dict) -> str:
    c = payload["controls"]
    body = r"""
<header><div class="wrap"><nav><span>PP 2026-2 · Observatorio</span>
<a href="index.html">← Volver al Observatorio</a></nav>
<div class="kicker" style="margin-top:30px">ENIGH 2024 · Sostenibilidad económica</div>
<h1>Condiciones económicas y dificultades funcionales</h1>
<p class="intro">Estimaciones propias ponderadas con el diseño muestral de la ENIGH 2024 Nueva Serie (factor de expansión, estratos y UPM). Montos en <b>pesos trimestrales por hogar</b>.</p>
</div></header>
<main class="wrap">
<div class="gridstats">
<div class="stat"><div class="big">__HOG__ M</div><div class="label">Hogares estimados (INEGI publica 38.83 M)</div></div>
<div class="stat"><div class="big">3/3</div><div class="label">Controles nacionales reproducidos: hogares, ingreso y gasto monetario</div></div>
<div class="stat"><div class="big">R + Python</div><div class="label">Medias, diferencias y errores estándar cotejados en dos herramientas</div></div>
</div>
<section class="panel"><h2>Hogares con y sin dificultad funcional grave</h2>
<p class="lead">Elige el tipo de dificultad, la variable y la medida. Se muestran la estimación y su intervalo de confianza del 95 %. La diferencia entre grupos se evalúa con un contraste bajo el diseño muestral y ajuste de Holm.</p>
<div class="warning"><strong>Interpretación obligatoria:</strong> las dificultades para recordar/concentrarse, hablar o realizar actividades cotidianas NO identifican discapacidad intelectual o síndrome de Down. Las diferencias son descriptivas, no causales. El rubro «cuidados de la casa» es gasto en cuidado de la vivienda, NO cuidado de personas.</div>
<div class="controls" style="grid-template-columns:1.3fr 1fr .7fr">
<label>Tipo de dificultad<select id="group"></select></label>
<label>Variable económica<select id="variable"></select></label>
<label>Medida<select id="metric"><option value="media_trimestral">Media</option><option value="mediana_trimestral">Mediana</option></select></label>
</div>
<div class="bars" id="bars"></div>
<div class="panel" style="margin-top:14px;background:#f9fafc" id="contrast"></div>
<p class="note" id="explain"></p>
</section>
<section class="row">
<div class="panel"><h2>Controles contra cifras publicadas</h2><p class="lead">El cálculo se detiene si alguna cifra difiere más de 0.5 % de lo publicado por INEGI.</p>
<table><thead><tr><th>Indicador</th><th>Estimado</th><th>INEGI</th></tr></thead><tbody id="controlsRows"></tbody></table>
<p class="note">INEGI, ENIGH 2024 Nueva Serie, presentación de resultados (2025).</p></div>
<div class="panel"><h2>Cómo leer estas cifras</h2>
<ul><li>Montos <b>trimestrales</b> por hogar (INEGI, <i>Descripción de la base de datos ENIGH 2024 NS</i>, p. 12). El equivalente mensual es el monto entre 3.</li>
<li>Un hogar entra al grupo si al menos una persona reporta mucha dificultad o no puede hacer la actividad (códigos 3 o 4).</li>
<li>Los tipos de dificultad se superponen: no se suman.</li>
<li>El ingreso por integrante controla el tamaño del hogar; otros factores (edad, composición) no están controlados.</li>
<li>Son estimaciones propias, no cifras publicadas por INEGI, salvo los controles.</li></ul>
<p>Fuente primaria: <a href="https://www.inegi.org.mx/programas/enigh/nc/2024/" target="_blank" rel="noopener noreferrer">INEGI, ENIGH 2024 Nueva Serie ↗</a>.</p>
</div></section>
</main><footer class="wrap">PP 2026-2 · Módulo ENIGH · Estimaciones propias con diseño muestral; no son cifras oficiales del INEGI salvo las identificadas como control.</footer>
<script>
(function(){
"use strict";
const d=JSON.parse(document.getElementById("evidence").textContent);
const g=document.getElementById("group"),v=document.getElementById("variable"),m=document.getElementById("metric");
const money=new Intl.NumberFormat("es-MX",{maximumFractionDigits:0});
const two=new Intl.NumberFormat("es-MX",{maximumFractionDigits:2,minimumFractionDigits:2});
const fm=n=>(n<0?"−$":"$")+money.format(Math.abs(n));
function esc(s){return String(s).replace(/[&<>"']/g,x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[x]));}
Object.keys(d.labels).forEach(k=>{g.insertAdjacentHTML("beforeend",'<option value="'+k+'">'+esc(d.labels[k])+'</option>');});
Object.keys(d.variables).forEach(k=>{v.insertAdjacentHTML("beforeend",'<option value="'+k+'">'+esc(d.variables[k])+'</option>');});
document.getElementById("controlsRows").innerHTML=Object.keys(d.control_labels).map(k=>{const x=d.controls[k];
 const f=k==="hogares"?(n=>money.format(n)):(n=>"$"+money.format(n));
 return "<tr><td>"+esc(d.control_labels[k])+"</td><td class='num'>"+f(x.est)+"</td><td class='num'>"+f(x.ref)+"</td></tr>";}).join("");
function render(){
 const perCap=v.value==="ingreso_corriente_por_integrante";
 m.disabled=perCap; const measure=perCap?"razon_trimestral":m.value;
 const rows=[1,0].map(k=>d.groups[g.value+"|"+v.value+"|"+measure+"|"+k]);
 const max=Math.max(...rows.map(r=>r.hi))*1.1;
 const names=["Con dificultad grave","Sin dificultad grave"];
 document.getElementById("bars").innerHTML=rows.map((r,i)=>'<div class="barrow"><div class="barname"><span>'+names[i]+
  '</span><span>$'+money.format(r.est)+' <small style="color:#5b6d83;font-weight:400">($'+money.format(r.est/3)+' al mes)</small></span></div><div class="track"><div class="fill '+(i===0?"gold":"")+
  '" style="width:'+Math.max(0,Math.min(100,r.est/max*100))+'%"></div></div><div class="note">IC 95 %: $'+money.format(r.lo)+' a $'+money.format(r.hi)+' · CV '+two.format(r.cv*100)+' %</div></div>').join("");
 const box=document.getElementById("contrast");
 if(measure==="mediana_trimestral"){
  const overlap=!(rows[0].hi<rows[1].lo||rows[1].hi<rows[0].lo);
  box.innerHTML="<b>Medianas:</b> sin contraste formal. Los intervalos "+(overlap?"se traslapan; no se afirma diferencia.":"no se traslapan.")+" Para la prueba de diferencia usa la media.";
 }else{
  const dk=g.value+"|"+v.value+"|"+(perCap?"diferencia_razon_con_menos_sin":"diferencia_media_con_menos_sin");
  const c=d.contrasts[dk], rk=d.contrasts[g.value+"|"+v.value+"|razon_media_con_sobre_sin"];
  const sig=c.p_holm<0.05;
  box.innerHTML="<b>Diferencia (con − sin):</b> "+(c.est>=0?"+":"−")+"$"+money.format(Math.abs(c.est))+" trimestrales (IC 95 %: "+fm(c.lo)+" a "+fm(c.hi)+")"+
   (rk?" · razón "+two.format(rk.est)+" (IC "+two.format(rk.lo)+"–"+two.format(rk.hi)+")":"")+
   "<br><b>"+(sig?"Diferencia estadísticamente significativa":"Sin diferencia estadísticamente significativa")+"</b> · p ajustado (Holm) "+(c.p_holm<0.001?"< 0.001":two.format(c.p_holm));
 }
 document.getElementById("explain").textContent="Estimaciones propias con diseño muestral (gl = "+d.gl+"). Montos en pesos trimestrales por hogar"+(perCap?"; ingreso por integrante como razón de totales.":".");
}
[g,v,m].forEach(e=>e.addEventListener("change",render));render();
})();
</script>
""".replace("__HOG__", f'{c["hogares"]["est"]/1e6:.2f}')
    script_start = body.find("<script>\n(function(){")
    embedded = f'<script type="application/json" id="evidence">{safe_json(payload)}</script>\n'
    return page(body[:script_start]+embedded+body[script_start:], "ENIGH 2024 | Economía y condiciones funcionales")

def portal_page() -> str:
    modules = [
        ("ENASIC 2022","Personas cuidadoras y carga de cuidados",
         "Indicadores muestrales sin ponderar. El factor FAC_CUI se confirmó contra INEGI, pero el grupo analizado no coincide con el universo publicado de cuidadoras principales; por eso no se presentan cifras poblacionales.",
         "enasic_2022_cuidados.html","Exploratorio · validación numérica parcial"),
        ("ENIGH 2024","Sostenibilidad económica de los hogares",
         "Estimaciones ponderadas en pesos trimestrales; reproduce las cifras nacionales de INEGI y compara hogares con y sin dificultad funcional grave.",
         "enigh_2024_economia.html","Ponderado, con validación numérica"),
        ("ENUT 2024","Tiempo, cuidados y trabajo no remunerado",
         "24 indicadores ponderados y 8 contrastes mujeres−hombres con diseño muestral, cotejados en R y Python; contraste puntual con INEGI.",
         "enut_2024_cuidados.html","Ponderado, con validación numérica")
    ]
    cards = ""
    for heading,subtitle,detail,filename,status in modules:
        if (OUT/filename).is_file() or filename == ENIGH.name:
            link=f'<a href="{html.escape(filename)}">Abrir módulo →</a>'
        else:
            link='<span class="note">Pendiente: generar primero el HTML local</span>'
        cards += (f'<article class="card"><span class="tag">{html.escape(status)}</span><h2>{html.escape(heading)}</h2>'
                  f'<h3>{html.escape(subtitle)}</h3><p class="lead">{html.escape(detail)}</p>{link}</article>')
    body = f"""
<header><div class="wrap"><nav><span>PP · 2026-2</span><span>Observatorio de autonomía y cuidados</span></nav>
<div class="kicker" style="margin-top:40px">DATOS → EVIDENCIA → DECISIÓN → PROGRAMA</div>
<h1>Tres fuentes. Tres perspectivas.<br>Una propuesta social basada en evidencia.</h1>
<p class="intro">Punto de entrada a los análisis de ENASIC 2022, ENIGH 2024 y ENUT 2024. Cada encuesta conserva su universo, sus unidades y su nivel de validación. El territorio y el trabajo con la asociación están pendientes de confirmación.</p>
</div></header>
<main class="wrap">
<section><div class="cards">{cards}</div></section>
<section class="panel"><h2>Niveles de evidencia</h2>
<p class="lead">Cada módulo indica en su etiqueta qué tan lejos llega su respaldo estadístico. Los niveles no son intercambiables y no se comparan cifras entre módulos.</p>
<div class="levels"><div><h3>Ponderado, con validación numérica</h3><p class="lead">Usa factores de expansión y diseño muestral; estimaciones y errores reproducidos entre R y Python. Admite lectura poblacional dentro de su universo.</p></div>
<div><h3>Exploratorio · validación numérica parcial</h3><p class="lead">Indicadores muestrales sin ponderar; los estimadores ponderados se comprobaron numéricamente pero aún no se publican.</p></div>
<div><h3>Exploratorio</h3><p class="lead">Comparaciones descriptivas de la muestra, sin factor ni diseño. No describen a la población. (Ningún módulo está hoy en este nivel.)</p></div></div>
</section>
<section class="panel"><h2>Cómo se conectan las dimensiones</h2>
<div class="row"><div><h3>Preguntas que estamos investigando</h3><p>¿Qué necesidades y consecuencias enfrentan las personas cuidadoras? ¿Cómo se reflejan algunas dificultades funcionales en condiciones económicas? ¿Cómo se distribuye el tiempo dedicado al cuidado?</p></div>
<div><h3>Del análisis a la intervención</h3><p>La evidencia cuantitativa ayuda a orientar preguntas. Para diseñar un programa social necesitamos además validar necesidades con la organización aliada y acordar territorio, consentimiento y protección de datos.</p></div></div>
<div class="warning">Ninguna de estas encuestas identifica de forma exclusiva a personas con discapacidad intelectual o síndrome de Down. Las conclusiones no pueden extrapolarse automáticamente a una asociación específica.</div>
</section>
<section class="panel"><h2>Fuente y transparencia</h2>
<p>Referencia institucional: <a href="https://www.inegi.org.mx/" target="_blank" rel="noopener noreferrer">INEGI</a>. Las estadísticas oficiales que usemos en diapositivas deberán citar el documento, fecha y página; los cálculos del equipo se identifican por separado.</p>
<p>El Observatorio no fusiona registros individuales de encuestas diferentes ni publica los microdatos locales.</p>
</section></main>
<footer class="wrap">Proyecto académico PP 2026-2 · Versión local para revisión y presentación.</footer>
"""
    return page(body, "Observatorio PP 2026-2 | Inicio")

def write_generated(path: Path, content: str, overwrite: bool):
    if path.exists():
        previous = path.read_text(encoding="utf-8")
        if SIGNATURE not in previous[:200]:
            raise SystemExit("Se protege un archivo HTML ajeno al generador: " + str(path))
        if not overwrite:
            raise SystemExit("La página ya existe. Para regenerar usa --overwrite: " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print("GENERADO:", path)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--overwrite", action="store_true",
                        help="Regenerar solo los HTML creados por este script")
    args=parser.parse_args()
    payload=source_data()
    # Prever conflictos antes de escribir para evitar un estado a medias.
    for path in (ENIGH, PORTAL):
        if path.exists():
            previous=path.read_text(encoding="utf-8")
            if SIGNATURE not in previous[:200] or not args.overwrite:
                raise SystemExit("Archivo destino protegido o ya existente: "+str(path))
    write_generated(ENIGH, enigh_page(payload), args.overwrite)
    write_generated(PORTAL, portal_page(), args.overwrite)
    print("OBSERVATORIO: portada y modulo ENIGH creados.")
    print("ENASIC y ENUT permanecen INTACTOS.")
    print("ENIGH PONDERADO (estimaciones propias, montos trimestrales).")

if __name__ == "__main__":
    main()
