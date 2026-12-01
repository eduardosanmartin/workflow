// "Finalizar y derivar" en Admisión: la opción "El postulante tiene dudas" la controlan las casillas
// de temas de duda (RF-14). Se marca al elegir un tema y se desmarca al quitarlos todos; el
// usuario no la marca directamente. Elegir otra opción de "¿Cómo sigue?" limpia los temas.
(function () {
  "use strict";
  var opcion = document.querySelector('input[name="accion"][value="dudas"]');
  if (!opcion) return;
  var temas = Array.prototype.slice.call(document.querySelectorAll('input[name="dudas"]'));
  var otras = Array.prototype.slice.call(document.querySelectorAll('input[name="accion"]'))
    .filter(function (radio) { return radio !== opcion; });
  var anterior = otras.filter(function (radio) { return radio.checked; })[0] || otras[0];

  function algunTema() {
    return temas.some(function (casilla) { return casilla.checked; });
  }

  function sincronizar() {
    if (algunTema()) {
      if (!opcion.checked) {
        anterior = otras.filter(function (radio) { return radio.checked; })[0] || anterior;
        opcion.checked = true;
      }
    } else if (opcion.checked) {
      opcion.checked = false;
      if (anterior) anterior.checked = true;
    }
  }

  // El usuario no la acciona: un clic (o las flechas del teclado) no cambia su estado
  opcion.addEventListener("click", function (evento) { evento.preventDefault(); });
  temas.forEach(function (casilla) { casilla.addEventListener("change", sincronizar); });
  otras.forEach(function (radio) {
    radio.addEventListener("change", function () {
      if (!radio.checked) return;
      anterior = radio;
      temas.forEach(function (casilla) { casilla.checked = false; });
    });
  });
  sincronizar();
})();
