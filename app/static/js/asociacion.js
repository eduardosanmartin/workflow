// Asociación de columnas de la carga masiva (RF-08): al cambiar las columnas o el separador de un
// campo se recalcula su resultado con las primeras filas, se avisa si una columna se usa dos veces
// y se actualiza la lista de columnas que no se cargarán. Sin JavaScript, el servidor valida lo mismo.
(function () {
  "use strict";
  var formulario = document.getElementById("form-asociacion");
  if (!formulario) return;
  var filas = Array.prototype.slice.call(formulario.querySelectorAll("tr[data-campo]"));
  var listas = Array.prototype.slice.call(formulario.querySelectorAll("select[data-asociacion]"));
  var descartadas = document.getElementById("descartadas");
  var plantilla = document.getElementById("nombres-columnas");
  var nombres = plantilla ? Array.prototype.slice.call(plantilla.content.querySelectorAll("code")) : [];

  function muestra(lista) {
    var opcion = lista.options[lista.selectedIndex];
    try { return JSON.parse(opcion.getAttribute("data-muestra") || "[]"); } catch (e) { return []; }
  }

  function resultado(fila) {
    var elegidas = Array.prototype.slice.call(fila.querySelectorAll("select[data-asociacion]"))
      .filter(function (lista) { return lista.value !== ""; });
    if (!elegidas.length) return "—";
    var separador = fila.querySelector("select[data-separador]").value;
    var valores = elegidas.map(muestra);
    var unidos = [];
    for (var i = 0; i < valores[0].length; i++) {
      var partes = valores.map(function (v) { return (v[i] || "").trim(); }).filter(Boolean);
      if (partes.length) unidos.push(partes.join(separador));
    }
    return unidos.length ? unidos.join(" · ") : "(vacío)";
  }

  function actualizar() {
    var usos = {};
    listas.forEach(function (lista) {
      if (lista.value !== "") usos[lista.value] = (usos[lista.value] || 0) + 1;
    });
    filas.forEach(function (fila) {
      var celda = fila.querySelector("[data-resultado]");
      if (celda) celda.textContent = resultado(fila);
      var repetida = false;
      fila.querySelectorAll("select[data-asociacion]").forEach(function (lista) {
        var doble = lista.value !== "" && usos[lista.value] > 1;
        lista.setCustomValidity(doble ? "Esta columna ya está elegida en otro lugar" : "");
        repetida = repetida || doble;
      });
      fila.classList.toggle("fila-repetida", repetida);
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

  formulario.addEventListener("change", function (evento) {
    if (evento.target.matches("select[data-asociacion], select[data-separador]")) actualizar();
  });
  actualizar();
})();
