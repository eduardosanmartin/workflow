// Ventana «Postulaciones» de la bandeja (RF-17): el ícono de información de cada fila abre la
// tabla de carreras del postulante. La ventana está fuera de la zona que se actualiza cada
// 10 segundos, así que sigue abierta aunque la lista cambie. Sin JavaScript, el ícono es un
// enlace a la página equivalente.
(function () {
  "use strict";
  var dialogo = document.getElementById("dialogo-postulaciones");
  if (!dialogo || typeof dialogo.showModal !== "function" || !window.fetch) return;
  var titulo = document.getElementById("dialogo-postulaciones-titulo");
  var cuerpo = document.getElementById("dialogo-postulaciones-cuerpo");

  document.addEventListener("click", function (evento) {
    var enlace = evento.target.closest ? evento.target.closest("a[data-postulaciones]") : null;
    if (!enlace) return;
    evento.preventDefault();
    titulo.textContent = "Postulaciones de " + enlace.getAttribute("data-nombre") + " ";
    var modalidad = enlace.getAttribute("data-modalidad");
    var etiqueta = document.createElement("span");  // DEMRE (verde) o ESPECIAL (azul), como en la columna «Tipo»
    etiqueta.className = "insignia etiqueta-modalidad " + (modalidad === "DEMRE" ? "insignia-demre" : "insignia-especial");
    etiqueta.textContent = modalidad;
    titulo.appendChild(etiqueta);
    cuerpo.innerHTML = '<p class="nota">Cargando…</p>';
    dialogo.showModal();
    var url = enlace.getAttribute("href");
    fetch(url + (url.indexOf("?") < 0 ? "?" : "&") + "parcial=1", { credentials: "same-origin", cache: "no-store" })
      .then(function (respuesta) {
        if (respuesta.redirected) { window.location.reload(); return null; }  // sesión vencida
        return respuesta.text();
      })
      .then(function (html) {
        if (html == null) return;
        cuerpo.innerHTML = html;
        if (window.ajustarTablas) window.ajustarTablas();
      })
      .catch(function () {
        cuerpo.innerHTML = '<p class="mensaje mensaje-error" role="alert">No se pudieron cargar las postulaciones. Intente de nuevo.</p>';
      });
  });

  // Clic en el fondo oscuro cierra la ventana
  dialogo.addEventListener("click", function (evento) { if (evento.target === dialogo) dialogo.close(); });
  dialogo.addEventListener("close", function () { cuerpo.innerHTML = ""; });
})();
