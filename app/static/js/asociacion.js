// Asociación de columnas de la carga masiva (RF-08): al cambiar la columna de un campo se
// actualizan sus ejemplos, se avisa si la columna ya está usada por otro campo y se recalcula
// la lista de columnas que no se cargarán. Sin JavaScript, el servidor valida lo mismo.
(function () {
  "use strict";
  var formulario = document.getElementById("form-asociacion");
  if (!formulario) return;
  var listas = Array.prototype.slice.call(formulario.querySelectorAll("select[data-asociacion]"));
  var descartadas = document.getElementById("descartadas");
  var plantilla = document.getElementById("nombres-columnas");
  var nombres = plantilla ? Array.prototype.slice.call(plantilla.content.querySelectorAll("code")) : [];

  function actualizar() {
    var usos = {};
    listas.forEach(function (lista) {
      if (lista.value !== "") usos[lista.value] = (usos[lista.value] || 0) + 1;
    });
    listas.forEach(function (lista) {
      var celda = document.getElementById(lista.id.replace("columna_", "ejemplos_"));
      var opcion = lista.options[lista.selectedIndex];
      if (celda) {
        celda.textContent = lista.value === "" ? "—" : (opcion.getAttribute("data-ejemplos") || "(vacía)");
      }
      var repetida = lista.value !== "" && usos[lista.value] > 1;
      lista.setCustomValidity(repetida ? "Esta columna ya está asociada a otro campo" : "");
      lista.closest("tr").classList.toggle("fila-repetida", repetida);
    });
    if (descartadas) {
      var libres = nombres.filter(function (codigo) { return !usos[codigo.getAttribute("data-indice")]; });
      descartadas.textContent = "";
      if (!libres.length) { descartadas.textContent = "Ninguna."; return; }
      libres.forEach(function (codigo, i) {
        if (i) descartadas.appendChild(document.createTextNode(" · "));
        descartadas.appendChild(codigo.cloneNode(true));
      });
    }
  }

  listas.forEach(function (lista) { lista.addEventListener("change", actualizar); });
  actualizar();
})();
