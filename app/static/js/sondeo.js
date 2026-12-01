// Actualiza cada 10 segundos el contenedor con `data-sondeo`: la bandeja (RF-17) y los
// reportes en tiempo real (RF-18). La cabecera X-Sondeo evita que la actualización
// automática cuente como actividad de la sesión (RF-22).
(function () {
  "use strict";
  var contenedor = document.querySelector("[data-sondeo]");
  var estado = document.getElementById("estado-sondeo");
  if (!contenedor || !window.fetch) return;
  var url = contenedor.getAttribute("data-sondeo");
  var ultimo = null;

  // Reemplaza el contenido sin mover la página: Safari (y todo navegador del iPhone) pierde la
  // posición del scroll al reemplazar un bloque grande, así que se fija el alto mientras se
  // cambia y se devuelve el scroll a donde estaba.
  function reemplazar(html) {
    var y = window.pageYOffset;
    contenedor.style.minHeight = contenedor.offsetHeight + "px";
    contenedor.innerHTML = html;
    window.scrollTo(0, y);
    window.requestAnimationFrame(function () {
      contenedor.style.minHeight = "";
      if (Math.abs(window.pageYOffset - y) > 1) window.scrollTo(0, y);
    });
  }

  function actualizar() {
    if (document.hidden) return;
    // No reemplazar el contenido mientras el usuario está sobre un botón o enlace del contenedor
    if (contenedor.contains(document.activeElement)) return;
    fetch(url, { headers: { "X-Sondeo": "1" }, credentials: "same-origin", cache: "no-store" })
      .then(function (respuesta) {
        if (respuesta.redirected || !respuesta.ok) {
          window.location.reload();  // sesión vencida o sin acceso: la página completa lo explica
          return null;
        }
        return respuesta.text();
      })
      .then(function (html) {
        if (html == null) return;
        if (html !== ultimo) reemplazar(html);
        ultimo = html;
        estado.textContent = "Se actualiza automáticamente cada 10 segundos. Última actualización: " +
          new Date().toLocaleTimeString("es-CL", { hour: "2-digit", minute: "2-digit", second: "2-digit" }) + ".";
      })
      .catch(function () {
        estado.textContent = "Sin conexión. Se reintentará en 10 segundos.";
      });
  }

  setInterval(actualizar, 10000);
})();
