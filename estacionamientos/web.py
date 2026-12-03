"""Tres aplicaciones locales con acceso y paneles independientes."""

import json
import os
import re
from argparse import ArgumentParser
from collections import deque
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta
from html import escape
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from secrets import compare_digest, token_urlsafe
from time import monotonic
from urllib.parse import parse_qs, quote, urlsplit

from . import tarifa
from .acceso import autenticar, credencial
from .acciones import clp, leer_fecha, leer_id, texto_celda
from .avisos import iniciar_polling, notificar, notificar_solicitud
from .dashboard import html as dashboard_html, html_propietario
from .db import conectar, crear_solicitud, resolver_solicitud, sembrar
from .modelos import ReglaError
from .paneles import (
    ACCIONES_SIN_HORA,
    CAMPOS,
    CONFIRMAR,
    DESCRIPCIONES,
    DIAS,
    OPCIONES,
    ORDEN_ACCIONES,
    PAGINA_ACCION,
    PAGINAS,
    TITULOS,
    panel_data,
    procesar,
)
from .servicios import Sistema

PUERTOS = {"cliente": 8000, "propietario": 8001, "admin": 8002}
DEMO_ID = {"cliente": "3", "propietario": "2", "admin": "1"}
URLS_APP = {
    "Usuario": os.environ.get(
        "ESTACIONAMIENTOS_URL_USUARIO", f"http://localhost:{PUERTOS['cliente']}"
    ),
    "Propietario": os.environ.get(
        "ESTACIONAMIENTOS_URL_PROPIETARIO", f"http://localhost:{PUERTOS['propietario']}"
    ),
}
RUTAS = {"usuario": "cliente", "propietario": "propietario", "administrador": "admin"}
MAX_CUERPO = 64 * 1024
VIGENCIA = 8 * 60 * 60
MONEDA = {
    "Base",
    "Recargo",
    "Credito",
    "Crédito",
    "Total",
    "Valor",
    "Monto",
    "Saldo",
    "Garantía",
    "Cargo/Abono",
}
EVENTOS = {
    "creada": "Solicitud creada",
    "asignada": "Reserva asignada",
    "reasignada": "Reserva reasignada",
    "reubicada": "Reserva reubicada",
    "cancelada": "Reserva cancelada",
    "cerrada": "Reserva cerrada",
    "liberado": "Plaza ofrecida",
    "retirado": "Oferta retirada",
    "bloqueado": "Bloqueo creado",
    "bloqueo_retirado": "Bloqueo retirado",
    "vuelvo_ahora": "Vuelvo ahora",
    "llegada": "Llegada registrada",
    "no_presentacion": "No presentación",
    "plaza_creada": "Plaza vinculada",
    "horario_definido": "Horario del propietario",
    "horario_retirado": "Horario retirado",
    "plaza_editada": "Datos de la plaza",
    "reacomodada": "Reserva reacomodada",
    "cambio_plaza": "Cambio de plaza",
    "cliente_creado": "Cliente creado",
    "propietario_creado": "Propietario creado",
    "cuenta_creada": "Cuenta creada",
}
ESTADOS = {
    "pendiente": "Pendiente",
    "confirmada": "Confirmada",
    "reubicada": "Reubicada",
    "en_curso": "En curso",
    "en curso": "En curso",
    "sin salida": "Sin salida",
    "cerrada": "Finalizada",
    "cancelada": "Cancelada",
    "vencida": "Vencida",
    "aprobada": "Aprobada",
    "rechazada": "Rechazada",
    "ofrecida": "Ofrecida",
    "sin oferta": "Sin oferta",
    "bloqueo activo": "Bloqueo activo",
    "ocupada": "Ocupada",
    "liberado": "Ofrecida",
    "bloqueado": "Sin oferta",
    "con acceso": "Con acceso",
    "sin acceso": "Sin acceso",
}
TIPOS = {"normal": "Normal", "comodin": "Comodín"}
ACCIONES_PELIGRO = {
    "prever_cancelacion",
    "cancelar",
    "cancelar_reserva",
    "rechazar",
    "rechazar_solicitud",
    "vuelvo_ahora",
}
TONOS = {
    "confirmada": "ok",
    "en curso": "info",
    "reubicada": "info",
    "ocupada": "info",
    "pendiente": "warn",
    "vencida": "warn",
    "bloqueo activo": "warn",
    "cancelada": "bad",
    "rechazada": "bad",
    "cerrada": "neutral",
    "ofrecida": "ok",
    "sin oferta": "neutral",
    "con acceso": "ok",
    "sin acceso": "neutral",
    "aprobada": "ok",
}
MOVIMIENTOS = {
    "recarga": "Recarga de saldo",
    "pago_reserva": "Pago de reserva",
    "reembolso": "Reembolso",
    "garantia_devuelta": "Garantía devuelta",
    "credito_reubicacion": "Crédito por reubicación",
    "devolucion_monto": "Devolución del monto",
    "recargo": "Recargo por sobreestadía",
}
TARIFAS_JS = json.dumps(
    {
        "bandas": [
            {"nombre": nombre, "desde": desde, "hasta": hasta, "precio": precio}
            for nombre, desde, hasta, precio in tarifa.BANDAS
        ],
        "fuera": tarifa.FUERA_DE_BANDA,
        "bloque": tarifa.BLOQUE_MIN,
        "garantia": tarifa.GARANTIA_PORCENTAJE,
        "garantia_minima": tarifa.GARANTIA_MINIMA,
    },
    ensure_ascii=False,
    separators=(",", ":"),
)
CREDENCIALES = re.compile(
    r"^App (?P<app>[^.]+)\. ID: (?P<id>\d+)\. Clave: (?P<clave>[^ ]+)\. "
)
JS = """
document.addEventListener("click", async (evento) => {
  const boton = evento.target.closest("[data-copiar]");
  if (!boton) return;
  const campo = document.getElementById(boton.dataset.copiar);
  if (!campo) return;
  try {
    await navigator.clipboard.writeText(campo.value);
  } catch (error) {
    campo.select();
    document.execCommand("copy");
  }
  if (!boton.dataset.textoOriginal) {
    boton.dataset.textoOriginal = boton.textContent;
    boton.dataset.etiquetaOriginal = boton.getAttribute("aria-label") || boton.textContent;
  }
  boton.textContent = "Copiado";
  boton.setAttribute("aria-label", "Copiado");
  window.clearTimeout(boton._timer);
  boton._timer = window.setTimeout(() => {
    boton.textContent = boton.dataset.textoOriginal;
    boton.setAttribute("aria-label", boton.dataset.etiquetaOriginal);
  }, 2000);
});
document.addEventListener("submit", (evento) => {
  const formulario = evento.target.closest("form[data-confirmar]");
  if (formulario && !window.confirm(formulario.dataset.confirmar)) {
    evento.preventDefault();
  }
});
const tipoSolicitud = document.getElementById("tipo");
if (tipoSolicitud) {
  const bloquesAlta = document.querySelectorAll("[data-solo-alta]");
  const bloquesReset = document.querySelectorAll("[data-solo-reset]");
  const ajustarSolicitud = () => {
    const reset = tipoSolicitud.value === "reset";
    bloquesAlta.forEach((bloque) => {
      bloque.hidden = reset;
      bloque.querySelectorAll("input, select").forEach((campo) => {
        campo.disabled = reset;
        if (campo.id === "clave") campo.required = !reset;
      });
    });
    bloquesReset.forEach((bloque) => {
      bloque.hidden = !reset;
      bloque.querySelectorAll("input, select").forEach((campo) => {
        campo.disabled = !reset;
        if (campo.id === "usuario") campo.required = reset;
      });
    });
  };
  tipoSolicitud.addEventListener("change", ajustarSolicitud);
  ajustarSolicitud();
}

document.querySelectorAll("fieldset.dias").forEach((grupo) => {
  const todos = grupo.querySelector("input[name='todos']");
  const dias = [...grupo.querySelectorAll("input[name^='dia']")];
  if (!todos || !dias.length) return;
  todos.addEventListener("change", () => {
    dias.forEach((dia) => { dia.checked = todos.checked; });
  });
  dias.forEach((dia) => dia.addEventListener("change", () => {
    todos.checked = dias.every((d) => d.checked);
  }));
});

const clpJs = (valor) => "$" + Math.round(valor).toLocaleString("es-CL");
const precioBloque = (tarifas, minutos) => {
  const banda = tarifas.bandas.find((b) => minutos >= b.desde && minutos < b.hasta);
  return banda ? banda.precio : tarifas.fuera;
};
const estimarReserva = (form) => {
  const inicio = form.querySelector("input[name='inicio']");
  const fin = form.querySelector("input[name='fin']");
  const salida = document.getElementById("estimacion-" + form.dataset.accion);
  if (!inicio || !fin || !salida) return;
  if (!inicio.value || !fin.value) {
    salida.textContent = "Elige la franja para ver el costo.";
    return;
  }
  const a = new Date(inicio.value);
  const b = new Date(fin.value);
  const minutos = (b - a) / 60000;
  if (!(minutos >= 60 && minutos <= 120) || a.toDateString() !== b.toDateString()) {
    salida.textContent = "La reserva debe durar entre 1 y 2 horas y comenzar y terminar el mismo día.";
    salida.classList.add("error");
    return;
  }
  const tarifas = JSON.parse(form.dataset.tarifas);
  let monto = 0;
  for (let i = 0; i * tarifas.bloque < minutos; i += 1) {
    const momento = new Date(a.getTime() + i * tarifas.bloque * 60000);
    monto += precioBloque(tarifas, momento.getHours() * 60 + momento.getMinutes());
  }
  const garantia = Math.max(
    Math.ceil((monto * tarifas.garantia / 100) / 100) * 100,
    tarifas.garantia_minima
  );
  const saldo = Number(form.dataset.saldo || 0);
  const total = monto + garantia;
  salida.classList.toggle("error", total > saldo);
  salida.innerHTML = `<strong>${clpJs(monto)}</strong> de reserva + <strong>${clpJs(garantia)}</strong> de garantía = <strong>${clpJs(total)}</strong>.`;
  if (total > saldo) {
    salida.innerHTML += ` Tu saldo es ${clpJs(saldo)}: te faltan ${clpJs(total - saldo)}.`;
  }
};
document.querySelectorAll("form[data-tarifas]").forEach((form) => {
  const actualizar = () => estimarReserva(form);
  form.querySelectorAll("input[name='inicio'], input[name='fin']").forEach((campo) => {
    campo.addEventListener("input", actualizar);
    campo.addEventListener("change", actualizar);
  });
  actualizar();
});

const flashError = document.querySelector(".flash .error");
if (flashError) {
  requestAnimationFrame(() => flashError.scrollIntoView({ block: "center", behavior: "smooth" }));
}
window.__appListo = true;
"""
CSS = """
:root{color-scheme:light;--bg:#edf2f7;--panel:#fff;--panel-2:#f6f9fc;--tint:#eaf2f9;--line:#d6e0e9;--line-strong:#b8c7d5;--text:#142433;--muted:#52677a;--accent:#1f4e79;--accent-2:#2a6597;--accent-soft:#e7f0f8;--ring:rgba(31,78,121,.2);--shadow:0 1px 2px rgba(16,35,52,.04),0 12px 30px -24px rgba(16,35,52,.45);--radius:12px;--radius-sm:8px}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
header{display:flex;gap:.5rem 1rem;flex-wrap:wrap;justify-content:space-between;align-items:center;background:var(--panel);border-bottom:1px solid var(--line);padding:.65rem 1.25rem}
header form{margin:0}h1{font-size:1.1rem;margin:0;line-height:1.3}h1 .rol{white-space:nowrap}h2{font-size:1.02rem;margin:0 0 .55rem}p{margin:.45rem 0}
main,.flash{max-width:72rem;margin:0 auto;padding:1.1rem 1.25rem}
main{display:block}
main.login{display:block;max-width:26rem;margin:clamp(2rem,9vh,4.5rem) auto;padding:0 1.25rem}
main.login .card{padding:1.2rem;border-top:4px solid var(--accent);box-shadow:0 18px 40px -32px rgba(16,35,52,.55)}
main.login button{width:100%}
.card,.flash>div{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:1rem;box-shadow:var(--shadow)}
.card>p,.card li{max-width:70ch}
.flash{padding-bottom:0}.flash>div{overflow-wrap:anywhere}.flash .error{background:#fff7ec;color:#6b3a06;border-color:#e7c9a1}
.credenciales{max-width:46rem}.credenciales h2{font-size:1.05rem}
.credenciales .aviso-clave{background:#fff4e5;color:#703d04;border:1px solid #e5c9a6;border-radius:var(--radius-sm);padding:.5rem .6rem}
.campo-copia{display:flex;gap:.5rem;align-items:stretch;margin:.25rem 0 .7rem}
.campo-copia input{flex:1;min-width:0;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:1rem;background:var(--panel-2)}
.campo-copia button{margin:0;white-space:nowrap}
.precio-estimado{margin:.5rem 0 .1rem;padding:.55rem .65rem;background:var(--panel-2);border:1px solid var(--line);border-radius:var(--radius-sm);font-size:.9rem;line-height:1.45}
.precio-estimado.error{background:#fff7ec;border-color:#e7c9a1;color:#6b3a06}
.aviso-ayuda{margin:.5rem 0;padding:.6rem .7rem;background:#f2f7fc;border:1px solid #cbdbea;border-radius:var(--radius-sm);font-size:.9rem}
.aviso-ayuda strong{color:var(--accent)}
fieldset.dias{border:0;padding:0;margin:.3rem 0 .6rem}
fieldset.dias legend{font-weight:600;padding:0}
.dias{display:flex;flex-wrap:wrap;gap:.3rem .85rem}
.dias label.check{display:inline-flex;align-items:center;gap:.3rem;margin:0;font-weight:500}
.dias input{width:auto;min-width:0;margin:0}
.datos>.card+.card{margin-top:1rem}details+details{margin-top:.65rem}section>details{border-top:1px solid var(--line);padding-top:.5rem;margin-top:.4rem}
.acciones{margin:0 0 1.25rem}
.rotulo{display:flex;align-items:center;gap:.6rem;margin:0 0 .6rem;color:var(--muted);font-size:.72rem;font-weight:700;letter-spacing:.12em;text-transform:uppercase}
.rotulo::after{content:"";height:1px;flex:1;background:var(--line)}
.rejilla-acciones{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem;align-items:stretch}
.rejilla-acciones.acciones-una{grid-template-columns:minmax(0,44rem)}
.rejilla-acciones .accion:last-child:nth-child(odd){grid-column:1/-1}
.accion{display:flex;flex-direction:column;min-width:0;padding:1rem;background:var(--panel);border:1px solid var(--line);border-top:3px solid var(--accent);border-radius:var(--radius);box-shadow:var(--shadow)}
.accion.peligro{border-top-color:#b45309}.accion.peligro button{background:#9a4a12}.accion.peligro button:hover{background:#7c3a0e}
.accion h3{font-size:1rem;margin:0 0 .2rem;line-height:1.35;letter-spacing:-.01em}
.accion .muted{font-size:.84rem;line-height:1.45;margin:.2rem 0 .55rem}
.accion form{display:flex;flex-direction:column;flex:1;margin-top:.15rem}
.accion form button{width:100%;margin-top:auto}
.accion .precio-estimado{margin:.45rem 0 .1rem}
summary,label{font-weight:600}summary{cursor:pointer;color:var(--accent)}small,.muted{color:var(--muted)}
label{display:block;margin:.55rem 0 .25rem}
input,select,button{font:inherit;border:1px solid var(--line);border-radius:var(--radius-sm);padding:.5rem .65rem;max-width:100%}
input,select{width:100%;background:var(--panel);color:var(--text);min-height:44px;font-size:16px}input:disabled{opacity:.6}
input::placeholder{color:#7b8b99}
button{background:var(--accent);color:#fff;cursor:pointer;margin-top:.75rem;font-weight:600;transition:background .15s,transform .05s}
button:hover{background:var(--accent-2)}button:active{transform:translateY(1px)}button:disabled{opacity:.55;cursor:not-allowed}
header button{margin:0;background:var(--panel);color:var(--accent);font-size:.88rem;font-weight:600;border-color:var(--line-strong)}
header button:hover{background:var(--panel-2)}
nav.paginas{display:flex;gap:.15rem;flex-wrap:wrap;background:var(--panel);border-bottom:1px solid var(--line);padding:0 1.25rem}
nav.paginas a{padding:.6rem .75rem;text-decoration:none;color:var(--muted);font-weight:600;border-bottom:3px solid transparent;white-space:nowrap}
nav.paginas a:hover{color:var(--accent)}nav.paginas a[aria-current=page]{color:var(--accent);border-bottom-color:var(--accent)}
.intro{max-width:72rem;margin:0 auto;padding:1.35rem 1.25rem 0}.intro h2{font-size:1.5rem;line-height:1.2;margin:0;letter-spacing:-.025em}
.intro p{margin:.3rem 0 0;color:var(--muted);max-width:65ch}main{padding-top:.9rem}

.pasos{margin:.3rem 0 .6rem;padding-left:1.2rem}.pasos li{margin:.3rem 0}
a{color:var(--accent)}a:hover{text-decoration-thickness:2px}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
input:focus-visible,select:focus-visible{outline-offset:0;box-shadow:0 0 0 3px var(--ring)}
.tabla{overflow:auto;border-radius:8px}table{border-collapse:collapse;width:100%;font-size:.89rem}
th,td{text-align:left;padding:.5rem .6rem;border-bottom:1px solid var(--line)}
th{color:var(--muted);white-space:nowrap;background:var(--panel-2);font-size:.78rem;text-transform:uppercase;letter-spacing:.04em}
tbody tr:hover{background:#f9fbfd}tbody tr:last-child td{border-bottom:0}
td{white-space:nowrap}td.detalle{max-width:26ch;min-width:12ch;white-space:normal;overflow-wrap:anywhere}td.num{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.pill{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:.08rem .5rem;font-size:.76rem;font-weight:650;line-height:1.35;background:var(--panel-2);color:var(--muted)}
.pill-ok{background:#e9f5ee;border-color:#c9e2d3;color:#1d5b37}
.pill-info{background:#eaf2f9;border-color:#c9dbea;color:#1c4f76}
.pill-warn{background:#fff6e8;border-color:#ecd3ad;color:#6b4308}
.pill-bad{background:#fdeeee;border-color:#efc9c9;color:#7a2525}
.sin-datos{margin:.3rem 0;padding:.9rem;border:1px dashed var(--line-strong);border-radius:var(--radius-sm);background:var(--panel-2);text-align:center}
.salto{position:absolute;left:-1000px;top:.5rem}.salto:focus{left:.5rem;background:var(--panel);padding:.6rem;z-index:2}
.acceso-demo{margin-top:.9rem;border-top:1px solid var(--line);padding-top:.6rem;font-size:.9rem}
.acceso-demo summary{color:var(--muted);font-weight:600;padding:0}
.acceso-demo p{margin:.4rem 0 0;background:var(--panel-2);border:1px solid var(--line);border-radius:var(--radius-sm);padding:.5rem .6rem}
body.ingreso{display:flex;flex-direction:column;min-height:100vh}
body.ingreso main.login{flex:1;display:flex;align-items:center;justify-content:center;width:100%;margin:0 auto;padding:1.5rem 1.25rem}
body.ingreso main.login>.card{width:100%}
body.ingreso .flash{max-width:26rem;padding:1rem 1.25rem 0}
body.ingreso .flash>div{padding:.65rem .75rem;font-size:.9rem}
body.ingreso .flash+main.login{flex:0 1 auto;display:block;margin-top:1rem;padding-top:.5rem}
@media(max-width:780px){header{padding:.6rem .9rem;gap:.4rem .6rem}header h1{font-size:1.05rem;flex:1 1 12rem;min-width:0}header form{flex:0 0 auto;margin-left:auto}
header.con-cuenta h1{flex-basis:100%}header.con-cuenta form{margin-left:auto}
nav.paginas{flex-wrap:nowrap;overflow-x:auto;padding:0 .9rem;scrollbar-width:none}nav.paginas::-webkit-scrollbar{display:none}
nav.paginas a{padding:.55rem .45rem;font-size:.92rem}
main{display:flex;flex-direction:column;align-items:stretch;gap:1rem;padding:1rem .9rem}
.intro{padding:1.1rem .9rem 0}
main.datos-primero .acciones{order:2}main.datos-primero .datos{order:1}
.rejilla-acciones{grid-template-columns:1fr}.accion{padding:.9rem}
.filtros{flex-direction:column;align-items:stretch}.filtros input,.filtros select,.filtros button{width:100%}
main.login{padding:0 .9rem;margin-top:1.5rem}body.ingreso .flash{padding:1rem .9rem 0}body.ingreso .flash+main.login{flex:0 1 auto;display:block;margin-top:1rem;padding-top:.5rem}
.credenciales{max-width:none}
.tabla{overflow:visible;border-radius:0}table,thead,tbody,tr,td{display:block}thead{position:absolute;left:-9999px}
tbody tr{border-top:1px solid var(--line);padding:.5rem 0}tbody tr:first-child{border-top:0}tbody tr:hover{background:none}
td{display:grid;grid-template-columns:minmax(6.5rem,38%) minmax(0,1fr);gap:.5rem;border:0;padding:.2rem 0;white-space:normal;max-width:none;min-width:0;overflow-wrap:anywhere}
td::before{content:attr(data-label);font-weight:600;color:var(--muted)}td.num{text-align:left}
td.vacio{display:none}summary{padding:.7rem 0}
.campo-copia{flex-direction:column;align-items:stretch}.campo-copia button{width:100%}button{min-height:44px}}
@media(max-width:640px){.grafico{overflow-x:auto}.grafico svg{min-width:520px}}
@media(max-width:360px){.campo-copia input{font-size:.9rem}nav.paginas a{padding:.5rem .35rem;font-size:.82rem}}
@media(pointer:coarse){button,input,select{min-height:44px}summary{padding:.7rem 0}}
"""
CSS += """
.kpis{display:grid;gap:.7rem;grid-template-columns:repeat(auto-fit,minmax(190px,1fr))}
.kpi{border:1px solid var(--line);border-radius:8px;padding:.75rem;background:var(--panel-2)}
.kpi h3{font-size:.86rem;margin:0 0 .2rem;color:var(--muted)}
.kpi .cifra{font-size:1.5rem;font-weight:700;margin:0}
.kpi .cifra small{font-size:.75rem;font-weight:400;color:var(--muted);margin-left:.25rem}
.kpi dl{margin:.4rem 0 0;font-size:.78rem;display:grid;grid-template-columns:auto 1fr;gap:.1rem .4rem}
.kpi dt{font-weight:600;color:var(--muted)}.kpi dd{margin:0}
.kpi-detalle{margin-top:.45rem;font-size:.78rem}.kpi-detalle summary{color:var(--muted);font-weight:600}.kpi-detalle dl{margin-top:.3rem}
.filtros{display:flex;gap:.5rem;flex-wrap:wrap;align-items:end;margin:.6rem 0}
.filtros label{margin:0}.filtros input,.filtros select{width:auto;min-width:8.5rem}
.filtros button{margin:0}
.grafico{margin:.4rem 0 0}.grafico svg{width:100%;height:auto}
.grafico svg text{font-size:11px;fill:var(--muted)}
.grafico .eje{stroke:var(--line)}
.grafico rect,.grafico circle{fill:var(--accent)}
.grafico polyline{fill:none;stroke:var(--accent)}
.grafico figcaption{color:var(--muted);font-size:.82rem;margin-top:.2rem}
.aviso-ficticio{background:#fff4e5;color:#703d04;border:1px solid #e5c9a6;border-radius:var(--radius-sm);padding:.5rem .6rem}
@media(max-width:780px){.filtros{flex-direction:column;align-items:stretch}.filtros label{text-align:left}.filtros input,.filtros select,.filtros button{width:100%}}
@media(min-width:361px) and (max-width:640px){.kpis{grid-template-columns:repeat(2,minmax(0,1fr));gap:.6rem}.kpi{padding:.65rem}.kpi h3{font-size:.8rem}.kpi .cifra{font-size:1.35rem}.kpi .muted{font-size:.76rem}.kpis .kpi:last-child:nth-child(odd){grid-column:1/-1}}
"""
AYUDAS = {
    "reservar": "Elige una franja de 1 a 2 horas del mismo día. Al enviar se asigna sola la plaza de mejor ajuste y se descuentan el monto y la garantía. Si no hay plaza, no se cobra nada. Cancelación: 100% hasta 1 hora antes, 50% después y 0% al inicio.",
    "asignar": "Asigna una reserva pendiente a una plaza libre durante toda la franja.",
    "reasignar": "Mueve una reserva confirmada a otra plaza compatible; puede usar el comodín.",
    "salida": "Cierra la reserva desde su inicio. Si hay atraso, se cobra el recargo desde el minuto 6.",
    "crear_cliente": "Solo necesita el nombre. La app muestra el ID y la clave una sola vez.",
    "crear_propietario": "Solo necesita el nombre. La cuenta nace sin plazas; Administración las vincula.",
    "disponibilidad": "Consulta cuántas plazas admiten la franja, ya con el horario del propietario y el colchón de 30 minutos.",
    "prever_cancelacion": "Revisa el importe que se abonará como crédito antes de confirmar.",
    "publicar": "Habilita las reservas en esta plaza y conserva los bloqueos programados.",
    "retirar": "Deja de aceptar reservas nuevas. Las reservas ya confirmadas se mantienen.",
    "bloquear": "Las reservas afectadas se moverán a un comodín disponible o se cancelarán con reembolso.",
    "quitar_bloqueo": "Retira solamente la franja seleccionada.",
    "vuelvo_ahora": "Recupera tu plaza durante una reserva en curso. Si no hay reserva en curso, usa Bloquear por horario.",
    "rechazar": "Resuelve una solicitud pendiente a la que no se le puede asignar una plaza.",
    "cancelar_reserva": "Cancela la reserva y abona el crédito que corresponda; una solicitud pendiente no genera crédito.",
    "crear_plaza": "Indica un nombre y una ubicación para identificar la plaza. Quedará vinculada al propietario y empezará sin oferta.",
    "emitir_acceso": "Selecciona la cuenta. La nueva clave reemplaza la anterior y cierra sus sesiones. Si recargaste y perdiste los datos, emite una nueva.",
    "aprobar_solicitud": "Verifica que el solicitante sea el titular y luego crea la cuenta o restablece la clave. Los datos de acceso se muestran una sola vez.",
    "registrar_llegada": "Marca tu llegada dentro de los 20 minutos desde el inicio. La garantía vuelve a tu saldo como crédito. Si llegas antes del inicio también se devuelve.",
    "cambiar_plaza": "Cambia a la plaza de mejor ajuste sin costo, hasta 10 minutos antes del inicio. Después de ese plazo la plaza queda fija.",
    "cargar_saldo": "Registra una recarga a favor del cliente. Es el reemplazo del pago real mientras no hay pasarela.",
    "no_presentacion": "Se usa cuando el cliente no llega dentro de los 20 minutos. Retiene la garantía y devuelve el monto de la reserva como crédito.",
    "definir_horario": "Marca uno o varios días y escribe la ventana en que tu plaza se puede reservar. Puedes aplicar el mismo horario a toda la semana marcando Todos. Fuera de ella no se ofrecen ni se asignan reservas; sin horario declarado la plaza se ofrece las 24 horas.",
    "quitar_horario": "Retira la ventana de los días marcados. Si la plaza queda sin ningún día declarado, vuelve a ofrecerse las 24 horas; si quedan otros días, los retirados quedan cerrados.",
    "editar_plaza": "Corrige el nombre y la ubicación que verán los clientes. Si dejas un campo vacío, se conserva el valor actual.",
    "rechazar_solicitud": "Marca la solicitud como rechazada sin crear ni modificar cuentas.",
}

GUIA = {
    (
        "admin",
        "plazas",
    ): """<section class="card"><h2>Comod&iacute;n y plazas sin oferta</h2>
<p>El comod&iacute;n solo se usa para reubicar reservas; no se asigna directamente. Las plazas sin oferta no aparecen en Asignar.</p></section>""",
}


VACIOS = {
    "Reservas de tu cuenta": 'Aún no tienes reservas. <a href="/reservar">Reserva tu primera plaza</a>.',
    "Mi actividad": "Aún no hay movimientos en tu cuenta.",
    "Movimientos de saldo": (
        "Aún no hay movimientos. Al reservar verás aquí el pago, la garantía y los reembolsos."
    ),
    "Historial de reservas": "Aún no hay eventos de reservas.",
    "Reservas de mis plazas": "Aún no hay reservas en tus plazas.",
    "Bloqueos vigentes y futuros": (
        'No tienes bloqueos vigentes. <a href="/bloqueos">Crea uno en Bloqueos</a>.'
    ),
    "Bloqueos vigentes": "No tienes bloqueos vigentes.",
    "Historial": "Aún no hay operaciones registradas.",
    "Reservas registradas": "Aún no hay reservas. Cuando un usuario solicite una, aparecerá aquí.",
    "Estacionamientos": "Aún no hay plazas vinculadas. Usa Vincular nueva plaza.",
    "Cuentas registradas": "No hay cuentas todavía. Crea la primera desde Acciones.",
    "Solicitudes de acceso": "No hay solicitudes de acceso.",
    "Estado de tus plazas": "Administración aún no te vinculó una plaza.",
    "Próximas reservas": "No hay reservas próximas en tus plazas.",
}


def _aviso_html(aviso: str, error: bool = False) -> str:
    if not error:
        datos = CREDENCIALES.match(aviso)
        if datos:
            app = datos.group("app")
            ident = datos.group("id")
            clave = datos.group("clave")
            resto = aviso[datos.end() :].strip()
            direccion = URLS_APP.get(app)
            if direccion:
                enlace = (
                    f"<p>App {escape(app)}:</p>"
                    f'<div class="campo-copia"><input id="cred-url" readonly value="{escape(direccion, quote=True)}">'
                    '<button type="button" data-copiar="cred-url" '
                    'aria-label="Copiar enlace de la app">Copiar enlace</button></div>'
                    '<p class="muted">Abre esta dirección en el equipo donde está funcionando la app.</p>'
                )
            else:
                enlace = f"<p>App {escape(app)}</p>"
            resto_html = f'<p class="muted">{escape(resto)}</p>' if resto else ""
            return (
                f'<div class="flash"><div class="credenciales" role="status">'
                "<h2>Datos de acceso</h2>"
                '<p class="aviso-clave"><strong>Guarda estos datos ahora.</strong> '
                "La clave no se vuelve a mostrar.</p>"
                '<label for="cred-id">ID de la cuenta</label>'
                f'<div class="campo-copia"><input id="cred-id" readonly value="{ident}">'
                '<button type="button" data-copiar="cred-id" aria-label="Copiar ID">Copiar ID</button></div>'
                '<label for="cred-clave">Clave</label>'
                f'<div class="campo-copia"><input id="cred-clave" readonly value="{escape(clave, quote=True)}">'
                '<button type="button" data-copiar="cred-clave" aria-label="Copiar clave">Copiar clave</button></div>'
                f"{enlace}{resto_html}</div></div>"
            )
    tipo = ' class="error" role="alert"' if error else ' role="status"'
    return f'<div class="flash"><div{tipo}>{escape(aviso)}</div></div>'


def _pagina(
    rol: str,
    contenido: str,
    encabezado: str = "",
    aviso: str = "",
    error: bool = False,
    pagina: str = "",
    titulo: str | None = None,
) -> str:
    nombre = titulo or TITULOS[rol]
    etiqueta = dict(PAGINAS[rol]).get(pagina, "")
    sufijo = f" · {etiqueta}" if etiqueta else ""
    nav = ""
    if pagina:
        enlaces = "".join(
            f'<a href="/{slug}"'
            + (' aria-current="page"' if slug == pagina else "")
            + f">{escape(texto)}</a>"
            for slug, texto in PAGINAS[rol]
        )
        nav = f'<nav class="paginas" aria-label="Secciones de {nombre}">{enlaces}</nav>'
    alerta = _aviso_html(aviso, error) if aviso else ""
    cuerpo = '<body class="ingreso">' if 'class="login"' in contenido else "<body>"
    clase_cuenta = ' class="con-cuenta"' if rol != "admin" else ""
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#f2f5f9">
<title>Estacionamientos compartidos · {nombre}{sufijo}</title><style>{CSS}</style></head>{cuerpo}
<a class="salto" href="#contenido">Saltar al contenido</a>
<header{clase_cuenta}><h1>Estacionamientos compartidos <span class="rol">· {escape(nombre)}</span></h1>{encabezado}</header>
{nav}
{alerta}{contenido}<script src="/app.js" defer></script></body></html>"""


def pagina_ingreso(rol: str, aviso: str = "", usuario: str = "") -> str:
    ayuda = (
        "Ingresa con el número de cuenta y la clave que te entregó Administración."
        if rol != "admin"
        else "Ingresa con tu número de cuenta y clave de Administración."
    )
    enlace = (
        ""
        if rol == "admin"
        else '<p class="muted">¿No tienes cuenta o perdiste tu clave?</p>'
        '<p><a href="/solicitar">Solicita acceso</a></p>'
    )
    demo = (
        f'<details class="acceso-demo"><summary>Acceso de demostración</summary>'
        f"<p>ID <strong>{DEMO_ID[rol]}</strong> · clave <strong>1234</strong></p></details>"
    )
    como_funciona = (
        ""
        if rol == "admin"
        else """<details class="acceso-demo"><summary>¿Cómo funciona?</summary>
<ol class="pasos"><li>Reserva una plaza de 1 o 2 horas y paga con el saldo de tu cuenta.</li>
<li>La garantía se devuelve cuando registras tu llegada dentro de los primeros 20 minutos.</li>
<li>Puedes cancelar: 100% hasta 1 hora antes, 50% después y 0% al inicio.</li></ol>
<p class="muted">¿Necesitas saldo? Pídele a Administración que cargue tu cuenta.</p></details>"""
    )
    ingreso = f"""<main class="login" id="contenido"><section class="card"><h2>Iniciar sesión</h2>
<p>{ayuda}</p>
<form method="post" action="/ingresar">
<label for="usuario">Número de cuenta (ID)</label><input id="usuario" name="usuario" inputmode="numeric" pattern="[0-9]*" maxlength="19" autocomplete="username" aria-describedby="ayuda-id" value="{escape(usuario, quote=True)}" required>
<small id="ayuda-id" class="muted">Aparece en la tarjeta que te entregó Administración.</small>
<label for="clave">Clave</label><input id="clave" type="password" name="clave" autocomplete="current-password" maxlength="128" required>
<button>Entrar</button></form>
{enlace}{demo}{como_funciona}</section></main>"""
    return _pagina(rol, ingreso, aviso=aviso, error=bool(aviso))


def pagina_error(codigo: int, mensaje: str, rol: str = "cliente") -> str:
    contenido = f"""<main class="login" id="contenido"><section class="card">
<h2>No pudimos abrir esa página</h2>
<p>{escape(mensaje)}</p>
<p class="muted">Código {codigo}.</p>
<p><a href="/">Volver al inicio</a></p></section></main>"""
    return _pagina(rol, contenido, titulo=f"Error {codigo}")


def _opcion(valor: str, texto: str, actual: str) -> str:
    seleccionado = " selected" if valor == actual else ""
    return f'<option value="{valor}"{seleccionado}>{texto}</option>'


def _fecha_corta(iso: str) -> str:
    return f"{iso[8:10]}-{iso[5:7]} {iso[11:16]}"


def _contacto_valido(texto: str) -> bool:
    if "@" in texto:
        return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", texto) is not None
    digitos = sum(c.isdigit() for c in texto)
    return digitos >= 6 and all(c.isdigit() or c in " +-()" for c in texto)


def pagina_solicitud(
    rol_app: str = "cliente",
    aviso: str = "",
    error: bool = False,
    ok: bool = False,
    valores=None,
    solicitud=None,
) -> str:
    if solicitud:
        tipo = (
            "Alta de cuenta" if solicitud["tipo"] == "alta" else "Recuperación de clave"
        )
        rol = "Propietario" if solicitud["rol"] == "propietario" else "Usuario"
        estado = solicitud["estado"]
        estado_texto = {
            "pendiente": "Pendiente de revisión",
            "aprobada": "Aprobada",
            "rechazada": "Rechazada",
        }.get(estado, estado)
        if estado == "aprobada" and solicitud["tipo"] == "alta":
            mensaje = (
                f"Tu cuenta quedó creada con el ID <strong>{solicitud['usuario_id']}</strong>. "
                "Entra con la clave que elegiste. La cuenta no trae plazas: si eres "
                "propietario, Administración vinculará tu estacionamiento."
            )
            acceso = f'<p><a href="/?usuario={solicitud["usuario_id"]}">Ir a iniciar sesión con mi ID</a></p>'
        elif estado == "pendiente":
            mensaje = (
                "Administración revisará la solicitud y se pondrá en contacto contigo."
            )
            acceso = ""
        elif estado == "aprobada":
            mensaje = (
                "La solicitud fue aprobada. Administración te entregará la nueva clave "
                "por el contacto indicado."
            )
            acceso = '<p><a href="/">Volver al ingreso</a></p>'
        else:
            mensaje = (
                "La solicitud fue rechazada. Si necesitas más información, contacta a "
                "Administración."
            )
            acceso = '<p><a href="/">Volver al ingreso</a></p>'
        enlace_estado = f"/solicitar?accion=ok-{solicitud['id']}-{solicitud['token']}"
        contenido = f"""<main class="login" id="contenido"><section class="card">
<h2>Solicitud enviada</h2>
<p><strong>Solicitud #{solicitud["id"]}</strong> · {tipo} · {rol}</p>
<p>Nombre: {escape(solicitud["nombre"])}<br>Contacto: {escape(solicitud["contacto"])}</p>
<p>Estado: <strong>{escape(estado_texto)}</strong>. {mensaje}</p>
<label for="enlace-solicitud">Enlace para consultar el estado</label>
<div class="campo-copia"><input id="enlace-solicitud" readonly value="{escape(enlace_estado, quote=True)}">
<button type="button" data-copiar="enlace-solicitud" aria-label="Copiar enlace de la solicitud">Copiar enlace</button></div>
{acceso}</section></main>"""
        return _pagina(rol_app, contenido, titulo="Solicitud enviada")
    if ok:
        contenido = """<main class="login" id="contenido"><section class="card"><h2>Solicitud enviada</h2>
<p>Administración revisará tu solicitud y se pondrá en contacto contigo.</p>
<p><a href="/">Volver al ingreso</a></p></section></main>"""
        return _pagina(rol_app, contenido, titulo="Solicitud enviada")
    valores = valores or {}
    tipo = valores.get("tipo", "alta")
    defecto = "propietario" if rol_app == "propietario" else "cliente"
    rol = valores.get("rol", defecto)
    nombre = escape(valores.get("nombre", ""), quote=True)
    usuario = escape(valores.get("usuario", ""), quote=True)
    contacto = escape(valores.get("contacto", ""), quote=True)
    detalle = escape(valores.get("detalle", ""), quote=True)
    rol_texto = "Propietario" if rol == "propietario" else "Usuario"
    otra_app = URLS_APP.get("Usuario" if rol == "propietario" else "Propietario", "")
    nota_rol = (
        f"<p class='muted'>Estás solicitando una cuenta de <strong>{rol_texto}</strong>."
        + (
            f" Para ofrecer una plaza, entra desde <a href='{escape(otra_app, quote=True)}'>"
            f"la app de {escape('Usuario' if rol == 'propietario' else 'Propietario')}</a>."
            if otra_app
            else ""
        )
        + "</p>"
    )
    alta_oculto = " hidden" if tipo == "reset" else ""
    reset_oculto = "" if tipo == "reset" else " hidden"
    contenido = f"""<main class="login" id="contenido"><section class="card"><h2>Solicitar acceso</h2>
<p>Completa tus datos. Las cuentas nuevas se crean al instante con la clave que elijas.
Las recuperaciones de clave las revisa Administración.</p>
<form method="post" action="/solicitar">
<input type="hidden" name="rol" value="{escape(rol, quote=True)}">
<label for="tipo">¿Qué necesitas?</label><select id="tipo" name="tipo" required>
{_opcion("alta", "Quiero una cuenta nueva", tipo)}{_opcion("reset", "Perdí mi clave", tipo)}
</select>
<div data-solo-alta{alta_oculto}>
<label for="clave">Crea tu clave (4 a 64 caracteres)</label><input id="clave" name="clave" type="password" maxlength="64" autocomplete="new-password">
</div>
<div data-solo-reset{reset_oculto}>
<label for="usuario">Número de cuenta (ID)</label><input id="usuario" name="usuario" inputmode="numeric" pattern="[0-9]*" maxlength="19" value="{usuario}">
</div>
<label for="nombre">Nombre completo</label><input id="nombre" name="nombre" maxlength="80" value="{nombre}" required>
<label for="contacto">Correo o teléfono de contacto</label><input id="contacto" name="contacto" maxlength="120" aria-describedby="ayuda-contacto" value="{contacto}" required>
<small id="ayuda-contacto" class="muted">Administración lo usará para entregarte la clave si la recuperas.</small>
<label for="detalle">Mensaje (opcional)</label><input id="detalle" name="detalle" maxlength="300" value="{detalle}">
<button>Enviar solicitud</button></form>
{nota_rol}
<p><a href="/">Volver al ingreso</a></p></section></main>"""
    return _pagina(
        rol_app, contenido, aviso=aviso, error=error, titulo="Solicitar acceso"
    )


def _tabla(titulo, columnas, filas) -> str:
    nombre = escape(titulo)
    if not filas:
        return f'<p class="muted sin-datos">{VACIOS.get(titulo, "Sin registros.")}</p>'
    cabecera = "".join(f'<th scope="col">{escape(c)}</th>' for c in columnas)
    cuerpo = []
    for fila in filas:
        celdas = []
        for valor, columna in zip(fila, columnas):
            dinero = columna in MONEDA and valor is not None
            html_texto = False
            if dinero and columna == "Cargo/Abono":
                signo = "+" if valor > 0 else "−" if valor < 0 else ""
                texto = f"{signo}{clp(abs(valor))}"
            else:
                texto = clp(valor) if dinero else texto_celda(valor, columna)
            if columna == "Evento":
                texto = EVENTOS.get(str(valor), texto)
            elif columna == "Movimiento":
                texto = MOVIMIENTOS.get(str(valor), texto)
            elif columna in {"Estado", "Estado actual"}:
                texto = ESTADOS.get(str(valor), texto)
            elif columna == "Tipo":
                texto = TIPOS.get(str(valor), texto)
            elif columna == "Acceso":
                texto = ESTADOS.get(str(valor).lower(), texto)
            if columna in {"Estado", "Estado actual", "Acceso"} and valor is not None:
                tono = TONOS.get(str(valor).lower(), "neutral")
                texto = f'<span class="pill pill-{tono}">{escape(texto)}</span>'
                html_texto = True
            clases = []
            if dinero:
                clases.append("num")
            elif columna in {"Detalle", "Motivo"}:
                clases.append("detalle")
            elif columna in {"Estado", "Estado actual"}:
                clases.append("estado")
            if valor is None or texto == "-":
                clases.append("vacio")
            clase = f' class="{" ".join(clases)}"' if clases else ""
            contenido = texto if html_texto else escape(texto)
            celdas.append(
                f'<td{clase} data-label="{escape(columna, quote=True)}">{contenido}</td>'
            )
        cuerpo.append(f"<tr>{''.join(celdas)}</tr>")
    return (
        f'<div class="tabla" role="region" aria-label="{nombre}" tabindex="0">'
        f"<table><thead><tr>{cabecera}</tr></thead><tbody>{''.join(cuerpo)}</tbody></table></div>"
    )


def _oculto(nombre: str, valor: str) -> str:
    return f'<input type="hidden" name="{nombre}" value="{escape(str(valor), quote=True)}">'


def _sugerencia_periodo(ahora):
    """Una franja razonable para no obligar a escribir cuatro campos a mano."""
    inicio = (ahora + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    if inicio.hour < 7:
        inicio = inicio.replace(hour=8)
    elif inicio.hour >= 22:
        inicio = (inicio + timedelta(days=1)).replace(hour=8, minute=0)
    return inicio, inicio + timedelta(hours=1)


def _campo(accion, campo, valores, opciones, ahora=None) -> str:
    etiqueta, tipo = CAMPOS.get(campo, ("Hora de la operación", "datetime-local"))
    id_campo = f"{accion}-{campo}"
    valor = valores.get(campo, "")
    opcional = campo in {"motivo", "hora"} or (
        accion == "editar_plaza" and campo in {"plaza_nombre", "plaza_ubicacion"}
    )
    obligatorio = "" if opcional else " required"
    label = f'<label for="{id_campo}">{etiqueta}</label>'
    if tipo == "dias":
        casillas = [
            '<label class="check"><input type="checkbox" name="todos" value="1"'
            + (" checked" if valores.get("todos") else "")
            + "> Todos</label>"
        ]
        for indice, nombre in enumerate(DIAS):
            marca = " checked" if valores.get(f"dia{indice}") else ""
            casillas.append(
                f'<label class="check"><input type="checkbox" name="dia{indice}"'
                f' value="1"{marca}> {nombre}</label>'
            )
        return (
            f'<fieldset class="dias" id="{id_campo}"><legend>{etiqueta}</legend>'
            f"{''.join(casillas)}</fieldset>"
        )
    if tipo == "select":
        elementos = ['<option value="">Selecciona</option>']
        opciones_campo = list(
            opciones.get(f"{accion}_{campo}", opciones.get(campo, ()))
        )
        if not valor and len(opciones_campo) == 1:
            valor = str(opciones_campo[0][0])
        for ident, texto in opciones_campo:
            ident = str(ident)
            selecto = " selected" if ident == valor else ""
            elementos.append(
                f'<option value="{escape(ident)}"{selecto}>{escape(texto)}</option>'
            )
        return f'{label}<select id="{id_campo}" name="{campo}"{obligatorio}>{"".join(elementos)}</select>'
    if tipo == "datetime-local" and ahora is not None and not valor:
        if accion in {"reservar", "disponibilidad"}:
            inicio, fin = _sugerencia_periodo(ahora)
            valor = (inicio if campo == "inicio" else fin).isoformat(timespec="minutes")
        elif accion == "bloquear":
            inicio = (ahora + timedelta(hours=1)).replace(
                minute=0, second=0, microsecond=0
            )
            valor = (
                inicio if campo == "inicio" else inicio + timedelta(hours=1)
            ).isoformat(timespec="minutes")
        elif campo == "hora":
            valor = ahora.isoformat(timespec="minutes")
    if tipo == "time" and not valor:
        valor = "08:00" if campo == "desde" else "18:00"
    if accion == "generar_ficticio" and campo == "dias" and not valor:
        valor = "30"
    limites = ""
    if tipo == "datetime-local" and ahora is not None:
        if accion == "reservar":
            limites = (
                f' min="{(ahora + timedelta(minutes=15)).isoformat(timespec="minutes")}"'
                f' max="{(ahora + timedelta(days=7)).isoformat(timespec="minutes")}"'
            )
        elif accion == "disponibilidad":
            limites = f' min="{ahora.isoformat(timespec="minutes")}"'
    extra = ""
    if tipo == "number":
        extra = ' min="1" step="1" inputmode="numeric"'
    elif tipo == "time":
        extra = ' step="60"'
    placeholders = {
        "nombre": "Nombre y apellido",
        "plaza_nombre": "Ej.: Estacionamiento 2B",
        "plaza_ubicacion": "Ej.: Nivel -1, acceso por calle principal",
        "motivo": "Ej.: mantención, viaje, trámite",
    }
    placeholder = (
        f' placeholder="{escape(placeholders[campo], quote=True)}"'
        if campo in placeholders
        else ""
    )
    return (
        f'{label}<input id="{id_campo}" name="{campo}" type="{tipo}"'
        f' value="{escape(valor, quote=True)}"{obligatorio}{extra}{limites}{placeholder}>'
    )


def _falta_opcion(accion: str, campos, opciones) -> bool:
    for campo in campos:
        if CAMPOS.get(campo, ("", ""))[1] != "select":
            continue
        if not opciones.get(f"{accion}_{campo}", opciones.get(campo, ())):
            return True
    return False


def pagina_panel(
    con,
    rol,
    usuario,
    csrf,
    ahora,
    pagina,
    accion="",
    aviso="",
    valores=None,
    cancelar=None,
    simulacion=False,
    filtros=None,
):
    paginas = dict(PAGINAS[rol])
    if pagina not in paginas:
        pagina = next(iter(paginas))
    if PAGINA_ACCION[rol].get(accion) != pagina:
        accion = ""
    cuenta, tablas, opciones = panel_data(con, rol, usuario, ahora, pagina)
    identidad = f"<span>{escape(cuenta)}</span>" if rol != "admin" else ""
    encabezado = (
        f'{identidad}<form method="post" action="/salir">'
        f"{_oculto('csrf', csrf)}<button>Cerrar sesi&oacute;n</button></form>"
    )
    formularios, vistas, herramientas = [], [], []
    claves_visibles = set()
    posicion_accion = {
        clave: indice
        for indice, clave in enumerate(ORDEN_ACCIONES.get((rol, pagina), ()))
    }
    saldo = None
    if rol == "cliente" and pagina == "reservar":
        fila_saldo = con.execute(
            "SELECT credito FROM clientes WHERE id=?", (usuario,)
        ).fetchone()
        saldo = fila_saldo[0] if fila_saldo else 0
    if rol == "admin" and pagina == "dashboard":
        vistas.append(dashboard_html(con, ahora, filtros or {}))
    if rol == "propietario" and pagina == "dashboard":
        vistas.append(html_propietario(con, usuario, ahora, filtros or {}))
    if rol == "propietario" and not opciones["plaza"]:
        aviso = (
            aviso or "Administración debe vincular una plaza para que puedas ofrecerla."
        )
    for clave, (titulo, campos) in OPCIONES[rol].items():
        if PAGINA_ACCION[rol].get(clave) != pagina:
            continue
        if cancelar and clave == "prever_cancelacion":
            continue
        if _falta_opcion(clave, campos, opciones):
            continue
        seleccionado = clave == accion
        if simulacion and clave not in ACCIONES_SIN_HORA:
            campos = (*campos, "hora")
        contenido = "".join(
            _campo(clave, c, (valores or {}) if seleccionado else {}, opciones, ahora)
            for c in campos
        )
        ayuda = (
            f'<p class="muted">{escape(AYUDAS[clave])}</p>' if clave in AYUDAS else ""
        )
        confirmar = CONFIRMAR.get((rol, clave))
        atributo = (
            f' data-confirmar="{escape(confirmar, quote=True)}"' if confirmar else ""
        )
        if clave == "reservar":
            atributo += (
                f' data-accion="reservar" data-tarifas="{escape(TARIFAS_JS, quote=True)}"'
                f' data-saldo="{saldo or 0}"'
            )
            contenido += (
                '<p class="precio-estimado" id="estimacion-reservar" aria-live="polite">'
                "Elige la franja para ver el costo.</p>"
            )
            if saldo is not None and saldo < 1300:
                contenido += (
                    '<p class="aviso-ayuda"><strong>Saldo insuficiente para reservar.</strong> '
                    f"Pide a Administración que cargue saldo a tu cuenta. Tu ID es "
                    f"<strong>{usuario}</strong>.</p>"
                )
        form_html = (
            f'<form method="post" action="/{clave}"{atributo} aria-label="{titulo}">'
            f"{_oculto('csrf', csrf)}{contenido}<button>{titulo}</button></form>"
        )
        if rol == "admin" and pagina == "dashboard" and clave == "generar_ficticio":
            herramientas.append(
                f"<details><summary>{titulo}</summary>{ayuda}{form_html}</details>"
            )
        else:
            clase_accion = "accion peligro" if clave in ACCIONES_PELIGRO else "accion"
            formularios.append(
                (
                    posicion_accion.get(clave, len(posicion_accion)),
                    f'<section class="{clase_accion}"><h3>{titulo}</h3>{ayuda}{form_html}</section>',
                )
            )
            claves_visibles.add(clave)
    formularios.sort(key=lambda fila: fila[0])
    formularios = [html for _, html in formularios]
    if cancelar:
        reserva, importe = cancelar
        detalle = con.execute(
            "SELECT parking_id, inicio, fin, monto, garantia FROM reservas WHERE id=?",
            (reserva,),
        ).fetchone()
        if detalle:
            plaza = (
                f"Plaza {detalle['parking_id']}"
                if detalle["parking_id"]
                else "sin plaza"
            )
            inicio = _fecha_corta(detalle["inicio"])
            fin = detalle["fin"][11:16]
            garantia = detalle["garantia"] or 0
            parte_monto = max(0, importe - garantia)
            porcentaje = (
                round(parte_monto * 100 / detalle["monto"]) if detalle["monto"] else 0
            )
            detalle_texto = (
                f"Reserva {reserva} · {plaza} · {inicio} a {fin}. "
                f"Se abonará {clp(importe)} como crédito: {porcentaje}% del monto "
                f"({clp(detalle['monto'])})"
                + (f" + garantía ({clp(garantia)})" if garantia else "")
                + "."
            )
        else:
            detalle_texto = (
                f"Reserva {reserva}. Se abonará {clp(importe)} como crédito."
            )
        formularios.insert(
            0,
            f'<section class="accion"><h3>Confirmar cancelación</h3>'
            f"<p>{detalle_texto}</p>"
            '<p class="muted">Política: 100% hasta 1 hora antes, 50% después y 0% al inicio.</p>'
            f'<form method="post" action="/cancelar">{_oculto("csrf", csrf)}'
            f"{_oculto('reserva', reserva)}{_oculto('importe', importe)}"
            f"{_oculto('hora', (valores or {}).get('hora', ''))}"
            f'<button>Confirmar cancelaci&oacute;n</button></form><a href="/{pagina}">Volver</a></section>',
        )
    guia = GUIA.get((rol, pagina))
    if guia:
        vistas.append(guia)
    if rol == "admin" and pagina == "cuentas" and opciones.get("solicitud"):
        pendientes = len(opciones["solicitud"])
        vistas.append(
            f'<p class="aviso-ayuda"><strong>{pendientes} solicitud(es) pendiente(s).</strong> '
            "Abre <em>Aprobar solicitud</em> o <em>Rechazar solicitud</em> en Acciones.</p>"
        )
    for titulo, columnas, filas in tablas:
        vistas.append(
            f'<section class="card"><h2>{titulo}</h2>{_tabla(titulo, columnas, filas)}</section>'
        )
    if herramientas:
        vistas.append(
            '<section class="card"><h2>Herramientas de demostración</h2>'
            '<p class="muted">Solo para preparar una presentación. Las reservas generadas '
            "quedan marcadas como ficticias y el dashboard puede separarlas.</p>"
            f"{''.join(herramientas)}</section>"
        )
    demo = (
        "<p><small>Simulación de horario habilitada.</small></p>" if simulacion else ""
    )
    intro = (
        f'<div class="intro"><h2>{escape(paginas[pagina])}</h2>'
        f"<p>{escape(DESCRIPCIONES[rol][pagina])}</p></div>"
    )
    acciones = ""
    if formularios:
        clase_rejilla = (
            "rejilla-acciones acciones-una"
            if len(formularios) == 1
            else "rejilla-acciones"
        )
        acciones = (
            '<section class="acciones" aria-labelledby="acciones-titulo">'
            '<h2 class="rotulo" id="acciones-titulo">Acciones</h2>'
            f'{demo}<div class="{clase_rejilla}">{"".join(formularios)}</div>'
            "</section>"
        )
    datos_primero = (
        (rol, pagina)
        in {
            ("cliente", "reservas"),
            ("cliente", "actividad"),
            ("propietario", "plazas"),
            ("propietario", "actividad"),
            ("propietario", "dashboard"),
            ("admin", "plazas"),
            ("admin", "dashboard"),
        }
        and cancelar is None
        and not aviso.startswith("No se pudo:")
    )
    if (
        rol == "cliente"
        and pagina == "reservas"
        and "registrar_llegada" in claves_visibles
    ):
        # La llegada es urgente: en móvil la acción va antes que la tabla.
        datos_primero = False
    clases = []
    if not formularios:
        clases.append("sin-acciones")
    if datos_primero:
        clases.append("datos-primero")
    clase = f' class="{" ".join(clases)}"' if clases else ""
    contenido = (
        f'{intro}<main id="contenido"{clase}>{acciones}'
        f'<div class="datos">{"".join(vistas)}</div></main>'
    )
    return _pagina(
        rol, contenido, encabezado, aviso, aviso.startswith("No se pudo:"), pagina
    )


@dataclass
class Sesion:
    usuario: int
    sello: tuple
    csrf: str
    vence: float
    aviso: str = ""


class Servidor(HTTPServer):
    allow_reuse_address = True

    def __init__(self, direccion, rol: str, con, simulacion: bool = False, reloj=None):
        self.rol = rol
        self.con = con
        self.simulacion = simulacion
        self.reloj = reloj or datetime.now
        self.sesiones: dict[str, Sesion] = {}
        self.intentos: deque = deque()
        self.solicitudes: deque = deque()
        self.cookie = f"panel_{rol}"
        super().__init__(direccion, Manejador)
        self.origenes = {
            f"http://{host}:{self.server_port}" for host in ("127.0.0.1", "localhost")
        }

    def ahora(self):
        return self.reloj().replace(second=0, microsecond=0)


class Manejador(BaseHTTPRequestHandler):
    timeout = 10

    def _cabeceras(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; script-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
        )

    def _html(self, contenido, codigo=200):
        cuerpo = contenido.encode("utf-8")
        self.send_response(codigo)
        self._cabeceras()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _js(self, contenido):
        cuerpo = contenido.encode("utf-8")
        self.send_response(200)
        self._cabeceras()
        self.send_header("Content-Type", "application/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def send_error(self, code, message=None, explain=None):
        if code in {400, 403, 404}:
            mensajes = {
                400: "El formulario no se pudo leer. Vuelve a intentarlo.",
                403: "La solicitud no es válida o expiró. Vuelve a iniciar sesión.",
                404: "La dirección no existe en esta aplicación o pertenece a otra app.",
            }
            self._html(
                pagina_error(
                    code, mensajes.get(code, message or "Error"), self.server.rol
                ),
                code,
            )
            return
        super().send_error(code, message, explain)

    def _volver_login(self, codigo: str, usuario: str = ""):
        destino = f"/?error={codigo}"
        if usuario:
            destino += "&usuario=" + quote(str(usuario), safe="")
        self.send_response(303)
        self._cabeceras()
        self.send_header("Location", destino)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _volver(self, pagina="", accion="", cookie=None):
        destino = f"/{pagina}" if pagina else "/"
        if accion:
            destino += f"?accion={accion}"
        self.send_response(303)
        self._cabeceras()
        self.send_header("Location", destino)
        if cookie is not None:
            self.send_header(
                "Set-Cookie",
                f"{self.server.cookie}={cookie}; Path=/; HttpOnly; SameSite=Strict",
            )
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _host(self):
        return f"http://{self.headers.get('Host', '')}" in self.server.origenes

    def _sesion(self):
        ahora = monotonic()
        for id_sesion, sesion in tuple(self.server.sesiones.items()):
            if sesion.vence <= ahora:
                del self.server.sesiones[id_sesion]
        try:
            valor = SimpleCookie(self.headers.get("Cookie", "")).get(self.server.cookie)
        except CookieError:
            valor = None
        token = valor.value if valor else ""
        sesion = self.server.sesiones.get(token)
        if (
            sesion
            and credencial(self.server.con, self.server.rol, sesion.usuario)
            != sesion.sello
        ):
            self.server.sesiones.pop(token, None)
            sesion = None
        return token, sesion

    def _panel(
        self,
        sesion,
        pagina,
        accion="",
        aviso="",
        valores=None,
        cancelar=None,
        codigo=200,
        filtros=None,
    ):
        self._html(
            pagina_panel(
                self.server.con,
                self.server.rol,
                sesion.usuario,
                sesion.csrf,
                self.server.ahora(),
                pagina,
                accion,
                aviso,
                valores,
                cancelar,
                self.server.simulacion,
                filtros,
            ),
            codigo,
        )

    def do_GET(self):
        if not self._host():
            self.send_error(400)
            return
        url = urlsplit(self.path)
        ruta = url.path.strip("/")
        if ruta == "app.js":
            self._js(JS)
            return
        if ruta == "favicon.ico":
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if ruta == "ingresar":
            self._volver()
            return
        if ruta == "solicitar":
            if self.server.rol == "admin":
                self.send_error(404)
                return
            parametros = parse_qs(url.query)
            accion = parametros.get("accion", [""])[0]
            solicitud = None
            if accion.startswith("ok-"):
                resto = accion[3:]
                partes = resto.split("-", 1)
                try:
                    solicitud_id = leer_id(partes[0])
                    token = partes[1] if len(partes) > 1 else ""
                except ValueError:
                    solicitud_id, token = None, ""
                if solicitud_id and token:
                    solicitud = self.server.con.execute(
                        "SELECT * FROM solicitudes_acceso WHERE id=? AND token=?",
                        (solicitud_id, token),
                    ).fetchone()
                if solicitud is None:
                    self._html(
                        pagina_solicitud(
                            self.server.rol,
                            "El enlace no es válido o expiró.",
                            True,
                        ),
                        404,
                    )
                    return
            self._html(
                pagina_solicitud(
                    self.server.rol, solicitud=solicitud, ok=accion == "ok"
                )
            )
            return
        if ruta and ruta not in {slug for slug, _ in PAGINAS[self.server.rol]}:
            self.send_error(404)
            return
        _, sesion = self._sesion()
        if sesion is None:
            parametros = parse_qs(url.query)
            error = parametros.get("error", [""])[0]
            usuario = parametros.get("usuario", [""])[0]
            mensajes = {
                "credenciales": "ID o clave incorrectos.",
                "limite": "Espera un minuto para intentar de nuevo.",
            }
            self._html(
                pagina_ingreso(self.server.rol, mensajes.get(error, ""), usuario)
            )
            return
        if not ruta:
            self._volver(PAGINAS[self.server.rol][0][0])
            return
        parametros = {
            clave: valores[0] for clave, valores in parse_qs(url.query).items()
        }
        aviso, sesion.aviso = sesion.aviso, ""
        self._panel(
            sesion, ruta, parametros.get("accion", ""), aviso, filtros=parametros
        )

    def _form(self):
        try:
            largo = int(self.headers.get("Content-Length", "-1"))
            if (
                not 0 <= largo <= MAX_CUERPO
                or self.headers.get_content_type()
                != "application/x-www-form-urlencoded"
            ):
                raise ValueError()
            cuerpo = self.rfile.read(largo).decode("utf-8")
            return {
                k: v[0]
                for k, v in parse_qs(
                    cuerpo, keep_blank_values=True, max_num_fields=40
                ).items()
            }
        except (UnicodeDecodeError, ValueError):
            self.send_error(400, "Formulario inválido")
            return None

    def _solicitar(self, form):
        ahora = monotonic()
        recientes = self.server.solicitudes
        while recientes and recientes[0] < ahora - 60:
            recientes.popleft()
        if len(recientes) >= 5:
            self._html(
                pagina_solicitud(
                    self.server.rol,
                    "Espera un minuto antes de enviar otra solicitud.",
                    True,
                    valores=form,
                ),
                429,
            )
            return
        try:
            tipo = form.get("tipo", "alta")
            rol = form.get("rol", "cliente")
            nombre = form.get("nombre", "").strip()
            contacto = form.get("contacto", "").strip()
            detalle = form.get("detalle", "").strip()
            if tipo not in {"alta", "reset"}:
                raise ValueError("Selecciona un motivo válido.")
            if rol not in {"cliente", "propietario"}:
                raise ValueError("Selecciona un tipo de cuenta válido.")
            if not 2 <= len(nombre) <= 80 or not any(c.isalpha() for c in nombre):
                raise ValueError("Escribe tu nombre completo.")
            if not 3 <= len(contacto) <= 120 or not _contacto_valido(contacto):
                raise ValueError(
                    "Escribe un correo válido o un teléfono de al menos 6 dígitos."
                )
            if len(detalle) > 300:
                raise ValueError("El mensaje es demasiado largo.")
            usuario = leer_id(form.get("usuario", "")) if tipo == "reset" else None
            if tipo == "reset":
                tabla = "clientes" if rol == "cliente" else "propietarios"
                existe = self.server.con.execute(
                    f"SELECT 1 FROM {tabla} WHERE id=?", (usuario,)
                ).fetchone()
                if not existe:
                    raise ValueError(
                        "No encontramos una cuenta con ese número. Revisa el ID o "
                        "solicita una cuenta nueva."
                    )
            clave = (form.get("clave") or "").strip()
            if tipo == "alta" and not 4 <= len(clave) <= 64:
                raise ValueError("Elige una clave de 4 a 64 caracteres.")
            solicitud_id, token = crear_solicitud(
                self.server.con,
                tipo,
                rol,
                nombre,
                contacto,
                detalle,
                self.server.ahora(),
                usuario,
            )
            if tipo == "alta":
                sistema = Sistema(self.server.con, autoconfirmar=False)
                usuario = sistema.alta_automatica(
                    rol, nombre, clave, self.server.ahora()
                )
                resolver_solicitud(
                    self.server.con,
                    solicitud_id,
                    "aprobada",
                    self.server.ahora(),
                    usuario,
                )
                self.server.con.commit()
        except (ValueError, TypeError, ReglaError) as error:
            self._html(
                pagina_solicitud(
                    self.server.rol, f"No se pudo: {error}", True, valores=form
                ),
                422,
            )
            return
        recientes.append(ahora)
        if tipo == "reset":
            notificar_solicitud(
                solicitud_id, tipo, rol, nombre, contacto, detalle, token
            )
        self._volver("solicitar", f"ok-{solicitud_id}-{token}")

    def _ingresar(self, form):
        ahora = monotonic()
        intentos = self.server.intentos
        while intentos and intentos[0] < ahora - 60:
            intentos.popleft()
        if len(intentos) >= 12:
            self._volver_login("limite")
            return
        try:
            usuario = leer_id(form.get("usuario", ""))
            sello = autenticar(
                self.server.con, self.server.rol, usuario, form.get("clave", "")
            )
        except ValueError:
            sello = None
        if sello is None:
            intentos.append(ahora)
            self._volver_login("credenciales", form.get("usuario", ""))
            return
        anterior, _ = self._sesion()
        self.server.sesiones.pop(anterior, None)
        token = token_urlsafe(32)
        self.server.sesiones[token] = Sesion(
            usuario, sello, token_urlsafe(32), ahora + VIGENCIA
        )
        self._volver(PAGINAS[self.server.rol][0][0], cookie=token)

    def do_POST(self):
        if (
            not self._host()
            or self.headers.get("Origin") != f"http://{self.headers['Host']}"
        ):
            self.send_error(403)
            return
        accion = urlsplit(self.path).path.strip("/")
        if accion == "solicitar":
            form = self._form()
            if form is not None:
                self._solicitar(form)
            return
        if accion == "ingresar":
            form = self._form()
            if form is not None:
                self._ingresar(form)
            return
        token, sesion = self._sesion()
        if sesion is None:
            self._html(
                pagina_ingreso(self.server.rol, "Inicia sesión para continuar."), 401
            )
            return
        if (
            accion not in OPCIONES[self.server.rol]
            and accion != "salir"
            and (self.server.rol, accion) != ("cliente", "cancelar")
        ):
            self.send_error(404)
            return
        form = self._form()
        if form is None:
            return
        if not compare_digest(
            form.get("csrf", "").encode("utf-8"), sesion.csrf.encode("ascii")
        ):
            self.send_error(403)
            return
        if accion == "salir":
            del self.server.sesiones[token]
            self._volver(cookie="; Max-Age=0")
            return

        pagina = PAGINA_ACCION[self.server.rol][accion]
        con, rol = self.server.con, self.server.rol
        try:
            ahora = self.server.ahora()
            if (
                self.server.simulacion
                and accion not in ACCIONES_SIN_HORA
                and form.get("hora")
            ):
                ahora = leer_fecha(form["hora"])
            with con:
                con.execute("BEGIN IMMEDIATE")
                if credencial(con, rol, sesion.usuario) != sesion.sello:
                    raise ReglaError("El acceso cambió. Inicia sesión de nuevo.")
                aviso, vista_previa = procesar(
                    con, rol, sesion.usuario, accion, form, ahora
                )
        except ReglaError as error:
            destino = "prever_cancelacion" if accion == "cancelar" else accion
            self._panel(
                sesion, pagina, destino, f"No se pudo: {error}", form, codigo=422
            )
            return
        except (ValueError, KeyError):
            self._panel(
                sesion,
                pagina,
                accion,
                "No se pudo: revisa los campos e ingresa fechas y horas locales válidas.",
                form,
                codigo=422,
            )
            return
        if vista_previa:
            self._panel(sesion, pagina, accion, valores=form, cancelar=vista_previa)
            return
        notificar(rol, sesion.usuario, accion, aviso, form, con)
        sesion.aviso = aviso
        if rol == "cliente" and accion in {
            "reservar",
            "cancelar",
            "registrar_llegada",
            "cambiar_plaza",
        }:
            self._volver("reservas")
        else:
            self._volver(
                pagina, accion if accion != "cancelar" else "prever_cancelacion"
            )

    def log_message(self, *_):
        pass


def serve(
    rol: str, puerto: int | None = None, simulacion: bool = False, avisar: bool = True
) -> None:
    if rol == "admin" and (puerto is None or puerto == PUERTOS["admin"]):
        iniciar_polling()
    with closing(conectar()) as con:
        sembrar(con)
        with Servidor(
            ("127.0.0.1", PUERTOS[rol] if puerto is None else puerto),
            rol,
            con,
            simulacion,
        ) as servidor:
            if avisar:
                print(
                    f"{TITULOS[rol]}: http://localhost:{servidor.server_port}",
                    flush=True,
                )
            servidor.serve_forever()


if __name__ == "__main__":
    parser = ArgumentParser(
        description="Inicia una aplicacion local de estacionamientos."
    )
    parser.add_argument("app", choices=RUTAS)
    parser.add_argument("--puerto", type=int)
    parser.add_argument(
        "--simulacion",
        action="store_true",
        help="Habilita un reloj editable para ensayar.",
    )
    args = parser.parse_args()
    serve(RUTAS[args.app], args.puerto, args.simulacion)
