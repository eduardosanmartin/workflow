// Comportamiento común: tablas que pasan a tarjetas cuando no caben, menú plegable en
// pantallas angostas y menús desplegables de la cabecera.
(function () {
  "use strict";

  // Una tabla apilable que no cabe en su recuadro se muestra como tarjetas (clase «apilada»),
  // así nunca hace falta desplazarse hacia el lado.
  function ajustarTablas() {
    var tablas = document.querySelectorAll("table.tabla-apilable");
    Array.prototype.forEach.call(tablas, function (tabla) { tabla.classList.remove("apilada"); });
    Array.prototype.forEach.call(tablas, function (tabla) {
      var caja = tabla.parentElement;
      if (tabla.scrollWidth > caja.clientWidth + 1 || caja.clientWidth < 560) tabla.classList.add("apilada");
    });
  }
  window.ajustarTablas = ajustarTablas;
  ajustarTablas();
  var espera = null;
  window.addEventListener("resize", function () { clearTimeout(espera); espera = setTimeout(ajustarTablas, 120); });
  if (window.MutationObserver) {  // la bandeja y los reportes en tiempo real reemplazan su contenido
    Array.prototype.forEach.call(document.querySelectorAll("[data-sondeo]"), function (zona) {
      new MutationObserver(ajustarTablas).observe(zona, { childList: true });
    });
  }
  var barra = document.getElementById("barra");
  if (!barra) return;  // páginas sin cabecera
  var boton = barra.querySelector(".menu-boton");
  var sesion = barra.querySelector(".sesion");

  function abrirMenu(abierto) {
    barra.classList.toggle("menu-abierto", abierto);
    if (boton) boton.setAttribute("aria-expanded", abierto ? "true" : "false");
  }

  if (boton) {
    boton.addEventListener("click", function () {
      abrirMenu(!barra.classList.contains("menu-abierto"));
      if (sesion) sesion.open = false;
    });
  }
  if (sesion) {
    sesion.addEventListener("toggle", function () { if (sesion.open) abrirMenu(false); });
  }

  // Los desplegables (sesión y Administración) se cierran con un clic fuera o con Escape
  var desplegables = Array.prototype.slice.call(barra.querySelectorAll("details"));
  document.addEventListener("click", function (evento) {
    if (!barra.contains(evento.target)) abrirMenu(false);
    desplegables.forEach(function (d) { if (d.open && !d.contains(evento.target)) d.open = false; });
  });
  document.addEventListener("keydown", function (evento) {
    if (evento.key !== "Escape") return;
    desplegables.forEach(function (d) {
      if (d.open) { d.open = false; d.querySelector("summary").focus(); }
    });
    if (barra.classList.contains("menu-abierto")) { abrirMenu(false); if (boton) boton.focus(); }
  });
})();
