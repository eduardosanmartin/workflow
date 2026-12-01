// Actualiza la vista de seguimiento del postulante cada 10 segundos (RF-20). Envía la firma
// del estado que ya muestra: si nada cambió, el servidor responde 304 sin contenido (RNF-04).
(function () {
  "use strict";
  var contenedor = document.getElementById("seguimiento");
  if (!contenedor || !window.fetch) return;
  var url = contenedor.getAttribute("data-sondeo");
  var firma = contenedor.getAttribute("data-firma") || "";
  var estado = document.getElementById("estado-sondeo");
  var anuncio = document.getElementById("anuncio");
  var temporizador = null;

  function textoAnuncio() {
    var marca = contenedor.querySelector("[data-anuncio]");
    return marca ? marca.getAttribute("data-anuncio") : "";
  }

  function debeAvisar() {
    return !!contenedor.querySelector("[data-avisar]");
  }

  // ── Aviso con campanita y vibración ──
  // El navegador solo permite sonido después de un toque: el postulante lo activa con un botón.
  // Mientras está activo se pide que la pantalla no se apague, para que el sondeo siga.
  // (iPhone no permite vibrar desde una página web: allí solo suena.)
  var cajaAviso = document.getElementById("aviso-sonoro");
  var audio = null;
  var avisoActivo = false;
  var bloqueoPantalla = null;

  function campana() {
    // Tres notas suaves (do–mi–sol), como en la pantalla del hall, repetidas dos veces
    if (!audio) return;
    if (audio.state === "suspended" && audio.resume) audio.resume();
    var t = audio.currentTime + 0.05;
    [0, 1.3].forEach(function (desfase) {
      [523.25, 659.25, 783.99].forEach(function (frecuencia, i) {
        var osc = audio.createOscillator();
        var vol = audio.createGain();
        osc.type = "sine";
        osc.frequency.value = frecuencia;
        var inicio = t + desfase + i * 0.22;
        vol.gain.setValueAtTime(0.0001, inicio);
        vol.gain.exponentialRampToValueAtTime(0.5, inicio + 0.02);
        vol.gain.exponentialRampToValueAtTime(0.0001, inicio + 1);
        osc.connect(vol).connect(audio.destination);
        osc.start(inicio);
        osc.stop(inicio + 1.1);
      });
    });
  }

  function vibrar(patron) {
    if (navigator.vibrate) {
      try { navigator.vibrate(patron); } catch (e) { /* sin vibración */ }
    }
  }

  function mantenerEncendida() {
    if (!avisoActivo || bloqueoPantalla || !navigator.wakeLock || !navigator.wakeLock.request) return;
    navigator.wakeLock.request("screen").then(function (bloqueo) {
      bloqueoPantalla = bloqueo;
      bloqueo.addEventListener("release", function () { bloqueoPantalla = null; });
    }).catch(function () {});
  }

  function avisoFuerte() {
    if (avisoActivo) campana();
    vibrar([400, 150, 400, 150, 400]);
  }

  function activarAviso() {
    var Contexto = window.AudioContext || window.webkitAudioContext;
    if (Contexto && !audio) {
      try { audio = new Contexto(); } catch (e) { audio = null; }
    }
    avisoActivo = true;
    campana();  // confirma que suena (y en iPhone desbloquea el audio dentro del toque)
    vibrar(200);
    mantenerEncendida();
    document.getElementById("aviso-inactivo").hidden = true;
    document.getElementById("aviso-activo").hidden = false;
  }

  if (cajaAviso && !contenedor.querySelector("[data-finalizado]")) {
    cajaAviso.hidden = false;
    document.getElementById("activar-aviso").addEventListener("click", activarAviso);
    document.getElementById("probar-aviso").addEventListener("click", function () {
      campana();
      vibrar(200);
    });
  }

  function avisar(texto) {
    if (estado) estado.textContent = texto;
  }

  function detener() {
    clearInterval(temporizador);
    temporizador = null;
  }

  function actualizar() {
    if (document.hidden) return;
    fetch(url, { headers: { "If-None-Match": '"' + firma + '"' }, cache: "no-store", credentials: "omit" })
      .then(function (respuesta) {
        if (respuesta.status === 304) return null;
        if (!respuesta.ok) {
          window.location.reload();  // enlace inválido u otro error: la página completa lo explica
          return null;
        }
        firma = (respuesta.headers.get("ETag") || "").replace(/^W\//, "").replace(/"/g, "");
        return respuesta.text();
      })
      .then(function (html) {
        avisar("Esta página se actualiza sola cada 10 segundos. Última actualización: " +
          new Date().toLocaleTimeString("es-CL", { hour: "2-digit", minute: "2-digit" }) + ".");
        if (html == null) return;
        var antes = textoAnuncio();
        contenedor.innerHTML = html;
        var ahora = textoAnuncio();
        if (ahora && ahora !== antes) {
          anuncio.textContent = ahora;
          contenedor.classList.remove("recien-cambiado");
          void contenedor.offsetWidth;  // reinicia la animación de resalte
          contenedor.classList.add("recien-cambiado");
          if (debeAvisar()) avisoFuerte();  // «Serás llamado desde…» o «Dirígete a…»
          else vibrar(200);
        }
        if (contenedor.querySelector("[data-finalizado]")) {
          detener();
          if (estado) estado.remove();
          if (cajaAviso) cajaAviso.hidden = true;
        }
      })
      .catch(function () {
        avisar("Sin conexión. Se reintentará en 10 segundos.");
      });
  }

  // Tiempos en curso: avanzan cada 15 s desde los segundos que informó el servidor al armar
  // la vista (no depende de la hora del teléfono). Mismo formato que tiempo.duracion.
  var armadoEn = Date.now();

  function duracion(segundos) {
    var minutos = Math.floor(Math.max(0, segundos) / 60);
    if (minutos < 1) return "menos de 1 min";
    if (minutos < 60) return minutos + " min";
    var resto = minutos % 60;
    return Math.floor(minutos / 60) + " h " + (resto < 10 ? "0" : "") + resto + " min";
  }

  function avanzarTiempos() {
    var extra = (Date.now() - armadoEn) / 1000;
    var relojes = contenedor.querySelectorAll("[data-segundos]");
    for (var i = 0; i < relojes.length; i++) {
      relojes[i].textContent = duracion(Number(relojes[i].getAttribute("data-segundos")) + extra);
    }
  }

  new MutationObserver(function () { armadoEn = Date.now(); })
    .observe(contenedor, { childList: true });
  setInterval(avanzarTiempos, 15000);

  if (contenedor.querySelector("[data-finalizado]")) return;
  temporizador = setInterval(actualizar, 10000);
  // Al volver a la pestaña o desbloquear el teléfono, actualiza de inmediato
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) return;
    mantenerEncendida();  // el bloqueo de pantalla se suelta al salir de la página
    if (temporizador) actualizar();
  });
})();
