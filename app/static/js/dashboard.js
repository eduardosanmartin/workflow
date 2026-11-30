// Dashboard (RF-18): tooltips de los gráficos, filtros que se aplican al cambiar y
// actualización automática opcional (se recuerda en este navegador).
(function () {
  "use strict";
  var tip = document.getElementById("tooltip");

  function mostrar(elemento, x, y) {
    tip.textContent = elemento.getAttribute("data-tip");
    tip.hidden = false;
    var ancho = tip.offsetWidth, alto = tip.offsetHeight;
    var izquierda = Math.min(x + 14, window.innerWidth - ancho - 8);
    var arriba = y - alto - 12 < 0 ? y + 16 : y - alto - 12;
    tip.style.left = Math.max(8, izquierda) + window.scrollX + "px";
    tip.style.top = arriba + window.scrollY + "px";
  }

  function ocultar() { if (tip) tip.hidden = true; }

  if (tip) {
    document.addEventListener("mousemove", function (evento) {
      var marca = evento.target.closest && evento.target.closest("[data-tip]");
      if (marca) mostrar(marca, evento.clientX, evento.clientY); else ocultar();
    });
    document.addEventListener("focusin", function (evento) {
      var marca = evento.target.closest && evento.target.closest("[data-tip]");
      if (!marca) return ocultar();
      var caja = marca.getBoundingClientRect();
      mostrar(marca, caja.left + caja.width / 2, caja.top);
    });
    document.addEventListener("focusout", ocultar);
    document.addEventListener("keydown", function (evento) { if (evento.key === "Escape") ocultar(); });
    window.addEventListener("scroll", ocultar, { passive: true });
  }

  // Los filtros se aplican al cambiar (el botón «Aplicar» queda para quien no usa el mouse)
  var formulario = document.getElementById("filtros-dashboard");
  if (formulario) {
    formulario.addEventListener("change", function (evento) {
      if (evento.target.matches("select")) formulario.submit();
    });
  }

  // Actualización automática cada minuto, opcional
  var casilla = document.getElementById("auto-actualizar");
  var CLAVE = "dashboard-auto-actualizar";
  function leer() { try { return localStorage.getItem(CLAVE) === "1"; } catch (e) { return false; } }
  function guardar(valor) { try { localStorage.setItem(CLAVE, valor ? "1" : "0"); } catch (e) { /* sin almacenamiento */ } }
  var temporizador = null;
  function programar() {
    clearTimeout(temporizador);
    if (casilla && casilla.checked) temporizador = setTimeout(function () { window.location.reload(); }, 60000);
  }
  if (casilla) {
    casilla.checked = leer();
    casilla.addEventListener("change", function () { guardar(casilla.checked); programar(); });
    programar();
  }
})();
